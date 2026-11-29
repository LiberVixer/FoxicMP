#!/usr/bin/env python3
"""Actual Linux player acceptance using a private local writer, not Harvester.

Offline corpus rows contain hashes and time/byte cut points. No network access,
user profile changes or global desktop/audio changes are performed by this test.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import uuid
import wave

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'client' if (HERE / 'client').is_dir() else HERE.parents[1] / 'qt/tools'))
from progressive_client import ProgressiveClient, ApiError
from practical_preview import ConfirmedPreview, profile_of


def require(value, message):
    if not value:
        raise RuntimeError(message)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def save(path, value):
    tmp = path.with_suffix('.pending')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    tmp.replace(path)


def metrics(pid):
    base = Path('/proc') / str(pid)
    fields = {a: b.strip().split()[0] for a, b in
              (line.split(':', 1) for line in (base / 'status').read_text().splitlines() if ':' in line and line.split(':', 1)[0] in ('VmRSS', 'RssAnon', 'Threads'))}
    stat = (base / 'stat').read_text().rsplit(')', 1)[1].split()
    return dict(rssBytes=int(fields['VmRSS']) * 1024, privateBytes=int(fields['RssAnon']) * 1024,
                handles=len(list((base / 'fd').iterdir())), threads=int(fields['Threads']),
                cpuSeconds=(int(stat[11]) + int(stat[12])) / os.sysconf('SC_CLK_TCK'))


class Writer:
    def __init__(self, client, root, row, corpus):
        root.mkdir(mode=0o700)
        self.root = root
        self.row = row
        self.inputs = []
        resources = []
        for f in row['files']:
            source = Path(f['path'])
            if not source.is_absolute():
                source = corpus / source
            require(source.stat().st_size == f['length'] and sha(source) == f['sha256'], 'Source corpus mismatch')
            target = root / (f['id'] + '.part')
            target.touch(mode=0o600)
            self.inputs.append((source, target, f))
            resources.append(dict(id=f['id'], name=target.name, length=str(f['length']), state='downloading', ranges=[]))
        tracks = [dict(id=kind, kind=kind, required=True,
                       codecHint=row['videoCodec'] if kind == 'video' else 'aac-lc',
                       containerHint=row['hint'], initializationReady=True, state='downloading',
                       source=dict(resourceId=kind if row['kind'] == 'separate' else 'mux'))
                  for kind in ('video', 'audio')]
        self.model = dict(schemaVersion=2, sessionId=uuid.uuid4().hex, generation='1', revision='1',
                          writer=dict(instanceId=uuid.uuid4().hex, state='downloading'),
                          timeline=dict(timebase=dict(numerator=1, denominator=10000000), live=False,
                                        duration=row.get('durationTicks', str(round(row['duration'] * 10000000))),
                                        timestampOffset=str(round(row.get('origin', 0) * 10000000))),
                          resources=resources, tracks=tracks,
                          metadata=dict(revision='1', title='Linux practical preview ' + row['id'],
                                        chapters=[dict(id='intro', time='0', title='Начало'),
                                                  dict(id='next', time='100000000', title='Вторая глава')]))
        self.preview = ConfirmedPreview(client, root, title=self.model['metadata']['title'])
        self.max_wire_bytes = 0
        self.calls = []

    def attach_subtitles(self):
        def stamp(ms):
            return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
        cues = ''.join(f'{i+1}\n{stamp(i*13)} --> {stamp(i*13+12)}\nСубтитры {i+1}\n\n' for i in range(5251)).encode()
        for id, data, default in [('captions', cues, True), ('bad-captions', b'\xff', False)]:
            path = self.root / (id + '.srt'); path.write_bytes(data)
            self.model['resources'].append(dict(id=id, name=path.name, length=str(len(data)), state='complete',
                ranges=[dict(offset='0', length=str(len(data)))]))
            self.model['tracks'].append(dict(id=id, kind='subtitle', required=False, codecHint='srt',
                containerHint='srt', initializationReady=True, state='complete', source=dict(resourceId=id),
                label=id, language='rus', default=default))

    def publish(self, seconds=None, state='downloading'):
        for source, target, f in self.inputs:
            if seconds is not None:
                end = (f['length'] if state == 'complete' else
                       next((n for t, n in f['points'] if t >= seconds), f['length']))
                before = target.stat().st_size
                require(before <= end, 'Writer prefix cannot shrink')
                with source.open('rb') as src, target.open('ab') as out:
                    src.seek(before)
                    while out.tell() < end:
                        data = src.read(min(65536, end - out.tell()))
                        require(data, 'Source became shorter')
                        out.write(data)
                        # Existing native muxed paths bound each newly published
                        # append to 16 MiB. Flush and publish modest chunks.
                        if out.tell() < end and out.tell() - before >= 8 * 1024 * 1024:
                            out.flush()
                            self.publish(state='downloading')
                            before = out.tell()
                    out.flush()
        self.model['revision'] = str(int(self.model['revision']) + 1)
        self.model['writer']['state'] = state
        for r, (_, target, _) in zip(self.model['resources'], self.inputs):
            r.update(state=state, ranges=[dict(offset='0', length=str(target.stat().st_size))])
        for t in self.model['tracks']:
            if t['kind'] != 'subtitle':
                t['state'] = state
        began = time.monotonic()
        try:
            result = self.preview.publish(self.model)
        finally:
            self.calls.append(dict(state=state, seconds=time.monotonic() - began))
        self.max_wire_bytes = max(self.max_wire_bytes, len(json.dumps(self.preview.session.last, ensure_ascii=False, separators=(',', ':')).encode()))
        return result

    def status(self):
        s = self.preview.heartbeat()
        require(not s.get('error') and s.get('state') != 'error', 'Playback reported error: ' + str(s.get('error')))
        return s

    def until(self, predicate, name, timeout=20):
        deadline = time.monotonic() + timeout
        last = None
        while time.monotonic() < deadline:
            last = self.status()
            if predicate(last):
                return last
            time.sleep(.1)
        raise RuntimeError('Timeout: ' + name + '; last=' + str(last)[:1800])

    def close(self):
        began = time.monotonic()
        reply = self.preview.close(timeout=8)
        seconds = time.monotonic() - began
        require(reply.get('released') and reply.get('reader', {}).get('filesClosed'), 'No filesClosed receipt')
        require(reply['reader']['reason'] == 'files-closed', 'Unexpected release reason')
        return dict(seconds=seconds, receipt=reply)

    def check_sources(self):
        return all(sha(source) == f['sha256'] for source, _, f in self.inputs)


def active_playing(s):
    return s.get('state') == 'playing' and not s.get('complete') and s.get('positionSeconds', 0) >= .3 and all(int(s.get('decoderIoBytes', {}).get(k, 0)) > 0 for k in ('video', 'audio'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--player', type=Path, required=True)
    p.add_argument('--corpus', type=Path, required=True)
    p.add_argument('--report', type=Path, required=True)
    p.add_argument('--soak-seconds', type=int, default=0)
    p.add_argument('--cycles', type=int, default=3)
    p.add_argument('--only', nargs='+')
    p.add_argument('--stage', choices=('all', 'lifecycle'), default='all')
    args = p.parse_args()
    require(sys.platform.startswith('linux'), 'Linux-only acceptance')
    require(0 <= args.soak_seconds <= 1800 and 0 <= args.cycles <= 20, 'Invalid bounded test duration/cycles')
    args.report = args.report.resolve(); args.report.mkdir(parents=True, exist_ok=True)
    corpus = args.corpus.resolve(); catalog = json.loads((corpus / 'corpus.json').read_text())
    rows = [r for r in catalog['rows'] if r['id'] != 'long-h264' and (not args.only or r['id'] in args.only)] if args.stage == 'all' else []
    result = dict(result='RUNNING', harvesterChanged=False, edition='linux-qt', rows=[], sourceMode='offline-controlled-writer',
                  physicalAvMeasured=False, normalPlayerExitCode=None)
    player = None; writer = None; endpoint = None
    with tempfile.TemporaryDirectory(prefix='fxp-') as temporary:
        root = Path(temporary); root.chmod(0o700); profile = root / 'p'; profile.mkdir(mode=0o700)
        (profile / 'FoxicMPQt.ini').write_text('[profile]\nversion=1\n[integration]\nprompted=true\ncheckOnStartup=false\n[input]\nmpris=false\n[audio]\nmute=true\nvolume=0\n[playback]\nhardwareDecoding=false\nrememberPosition=false\n[video]\noutput=software\n[ui]\nosd=false\n')
        client = ProgressiveClient(str(args.player), str(profile))
        endpoint = Path(client.endpoint)
        log = (args.report / 'player.log').open('wb')
        def control(*options):
            process = subprocess.run([client.player, '--profile', str(profile), '--reuse-instance', '--no-activate', *options],
                                     capture_output=True, timeout=10)
            require(process.returncode == 0, 'CLI control failed')
        try:
            player = subprocess.Popen([client.player, '--profile', str(profile), '--no-activate'],
                                      cwd=args.player.resolve().parent, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
            for _ in range(100):
                require(player.poll() is None, 'Player exited during startup')
                try:
                    cap = client.request(dict(version=1, action='capabilities'), timeout=.5)
                except (OSError, RuntimeError):
                    time.sleep(.1); continue
                require(cap.get('pid') == player.pid, 'Unexpected API process owner')
                break
            else:
                raise RuntimeError('API startup deadline')
            result.update(playerSha256=sha(args.player), capabilities=cap)
            for row in rows:
                save(args.report / 'progress.json', dict(phase='profile', id=row['id']))
                writer = Writer(client, root / row['id'], row, corpus)
                if row['id'] == 'youtube-h264':
                    writer.attach_subtitles()
                writer.publish(14)
                first = writer.until(active_playing, 'initial real A/V')
                require(first.get('confirmedByteSeek'), 'Selected Linux source lacks confirmed source seek')
                require(all(target.stat().st_size < f['length'] for _, target, f in writer.inputs), 'Source is not physically incomplete')
                blocked = writer.until(lambda s: s.get('state') == 'buffering' and not s.get('complete') and s.get('positionSeconds', 0) > 3, 'buffer exhaustion', 30)
                time.sleep(.5); still = writer.status()
                require(abs(still['positionSeconds'] - blocked['positionSeconds']) < .25, 'Clock progressed without bytes')
                control('--command', 'pause')
                writer.publish(min(38, row['duration'] - 2))
                time.sleep(.5); paused = writer.status()
                require(paused['state'] == 'paused', 'Append removed manual pause')
                control('--command', 'play')
                resumed = writer.until(lambda s: active_playing(s) and s['positionSeconds'] > blocked['positionSeconds'] + .3, 'refill resume')
                progress = writer.until(lambda s: active_playing(s) and s['positionSeconds'] >= 20, '20 seconds before complete', 25)
                if row['id'] == 'youtube-h264':
                    subs = {v['id']: v for v in progress.get('subtitleTracks', [])}
                    require(subs.get('captions', {}).get('ready') and not subs.get('bad-captions', {}).get('ready'), 'Optional subtitle isolation')
                    require(subs.get('captions', {}).get('loaded'), 'Complete SRT was not loaded')
                    require(len(progress.get('appliedMetadata', {}).get('chapters', [])) == 2, 'Chapters not applied')
                control('--start', '2')
                sought = writer.until(lambda s: s.get('state') == 'playing' and 1.5 <= s['positionSeconds'] < 5, 'backward seek')
                writer.publish(row['duration'], 'complete')
                writer.until(lambda s: s.get('complete'), 'writer complete')
                control('--start', str(max(0, row['duration'] - 1)))
                finished = writer.until(lambda s: s.get('state') == 'finished', 'natural EOF after end seek', 15)
                release = writer.close()
                require(writer.check_sources(), 'Original source changed')
                result['rows'].append(dict(id=row['id'], profile=profile_of(writer.model), provenance=row['provenance'],
                    playing=first, buffering=blocked, manualPause=paused, resumed=resumed,
                    incompleteProgress=progress, backwardSeek=sought, finished=finished, release=release,
                    maxWireBytes=writer.max_wire_bytes, publicationCalls=writer.calls, sourceUnchanged=True))
                writer = None
                save(args.report / 'result.json', result)
            # Reopen and terminal events use the same source bytes and one private player.
            base = next(r for r in catalog['rows'] if r['id'] == 'youtube-h264')
            cycles = []
            for i in range(args.cycles):
                save(args.report / 'progress.json', dict(phase='lifecycle', cycle=i, total=args.cycles))
                writer = Writer(client, root / ('cycle-' + str(i)), base, corpus); writer.publish(14)
                writer.until(active_playing, 'reopen A/V')
                if i == 0:
                    control('--start', '2')
                    writer.until(lambda s: s.get('state') == 'playing' and 1.5 <= s['positionSeconds'] < 5, 'two-track confirmed source seek')
                if i % 3:
                    state = 'cancelled' if i % 3 == 1 else 'failed'
                    terminal = writer.publish(state=state)
                    require(terminal.get('ok'), 'Terminal event was not accepted')
                else:
                    terminal = None
                released = writer.close()
                cycles.append(dict(index=i, readerId=writer.preview.reader_id, terminal=terminal, release=released, metrics=metrics(player.pid)))
                writer = None
                save(args.report / 'cycles-progress.json', cycles)
            result['cycles'] = cycles
            if args.soak_seconds:
                long_row = next(r for r in catalog['rows'] if r['id'] == 'long-h264')
                require(long_row['duration'] > args.soak_seconds + 20, 'Long fixture too short')
                writer = Writer(client, root / 'long', long_row, corpus); writer.publish(45)
                writer.until(active_playing, 'long progressive start')
                samples = []; began = time.monotonic(); last_publish = began; next_sample = began
                result['soak'] = dict(state='RUNNING', samples=samples, singleReader=True, samePid=player.pid)
                while True:
                    now = time.monotonic(); s = writer.status()
                    require(active_playing(s), 'Unexpected long playback stall')
                    require(player.poll() is None, 'Long player exited')
                    elapsed = now - began
                    if now - last_publish >= 15:
                        writer.publish(min(long_row['duration'] - 5, s['positionSeconds'] + 45))
                        last_publish = now
                    if now >= next_sample:
                        samples.append(dict(seconds=elapsed, position=s['positionSeconds'], metrics=metrics(player.pid)))
                        next_sample = now + 1
                        if len(samples) % 10 == 0:
                            save(args.report / 'soak-observations.json', dict(requested=args.soak_seconds, samples=samples))
                        save(args.report / 'soak-progress.json', dict(seconds=elapsed, requested=args.soak_seconds, samples=len(samples), last=samples[-1]))
                    if elapsed >= args.soak_seconds and s['positionSeconds'] >= args.soak_seconds:
                        break
                    time.sleep(.2)
                save(args.report / 'soak-observations.json', dict(requested=args.soak_seconds, samples=samples))
                for item in samples:
                    m = item['metrics']
                    require(m['rssBytes'] <= 1024**3 and m['privateBytes'] <= 1024**3 and m['handles'] <= 256 and m['threads'] <= 128, 'Absolute native Linux resource budget')
                early = [r['metrics'] for r in samples if 60 <= r['seconds'] <= 120]
                late = [r['metrics'] for r in samples if r['seconds'] >= samples[-1]['seconds'] - 60]
                if args.soak_seconds >= 180:
                    require(early and late, 'Missing equal-phase memory windows')
                    for key, budget in [('rssBytes', 32 * 1024**2), ('privateBytes', 32 * 1024**2), ('handles', 8), ('threads', 2)]:
                        require(max(v[key] for v in late) - min(v[key] for v in early) <= budget, 'Growth budget: ' + key)
                control('--start', '2')
                back_to_start = writer.until(lambda s: s.get('state') == 'playing' and 1.5 <= s['positionSeconds'] < 5 and s.get('readerId') == writer.preview.reader_id, 'long source backward seek outside cache')
                result['soak'] = dict(backwardToStart=back_to_start, seconds=elapsed, playingSeconds=s['positionSeconds'], singleReader=True,
                                      sourceComplete=False, samePid=player.pid, maxWireBytes=writer.max_wire_bytes,
                                      samples=samples, release=writer.close())
                require(writer.check_sources(), 'Long fixture changed')
                writer = None
            silence = root / 'exit.wav'
            with wave.open(str(silence), 'wb') as out:
                out.setnchannels(1); out.setsampwidth(2); out.setframerate(8000); out.writeframes(b'\0\0' * 800)
            control('--after', 'exit', str(silence))
            result['normalPlayerExitCode'] = player.wait(timeout=20)
            require(result['normalPlayerExitCode'] == 0, 'Nonzero player exit')
            result['result'] = 'PASS'
        except BaseException:
            result['result'] = 'FAIL'
            result['traceback'] = traceback.format_exc()
            if writer is not None:
                try:
                    result['failureRelease'] = writer.close()
                except BaseException as error:
                    result['failureReleaseError'] = type(error).__name__
            raise
        finally:
            if player is not None and player.poll() is None:
                player.terminate()
                try:
                    player.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    player.kill(); player.wait(timeout=5)
                result['failureCleanupExitCode'] = player.returncode
            if player is not None:
                result['observedPlayerExitCode'] = player.poll()
            log.close()
            if endpoint is not None:
                for path in (endpoint, Path(str(endpoint) + '.lock'), Path(str(endpoint).removesuffix('.progressive')),
                             Path(str(endpoint).removesuffix('.progressive') + '.lock')):
                    path.unlink(missing_ok=True)
                registry = Path(str(endpoint) + '.readers')
                if registry.exists():
                    shutil.rmtree(registry)
            save(args.report / 'result.json', result)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
