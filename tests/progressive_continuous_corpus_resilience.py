"""P15.C146.01: exact supported continuous modes, real private player lifecycle.

This is a bounded lifecycle regression, not expanded format qualification,
physical A/V measurement, shutdown/soak acceptance, or a Harvester test.
"""
import argparse
import configparser
import copy
import importlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'qt/tools'))
from progressive_continuous import ContinuousRemux, EXTENDED_WEBM_PROFILES
from progressive_continuous_api_test import run
from progressive_backend_demux_conformance import snapshot
from progressive_integrity import protect_snapshot
from progressive_player_crash_recovery import ApiError, sha, wait
from progressive_stream_remux_worker_test import probe
from progressive_continuous_worker_crash_conformance import OwnedWorker

ROOT = Path(__file__).resolve().parents[1]
MATRIX = ROOT / 'docs/ProgressiveRequiredMediaMatrix.json'


class LostReplyClient:
    """Discard one real accepted reply; recovery must query, never blind-start."""
    def __init__(self, client):
        self.client = client
        self.drop = {'continuousRemuxStart', 'continuousRemuxPlay'}
        self.lost = []

    def request(self, message, timeout=5):
        reply = self.client.request(message, timeout=timeout)
        if message['action'] in self.drop:
            self.drop.remove(message['action'])
            self.lost.append(dict(message=copy.deepcopy(message), reply=reply))
            raise OSError('test-only accepted reply was lost')
        return reply


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def modes():
    return [p['id'] for p in json.loads(MATRIX.read_text(encoding='utf-8'))['existingProfiles']
            if p['path'] == 'progressive-remux']


def prepare(corpus):
    """Reuse the admitted fixture generators; retain bytes/hashes and exact plans."""
    corpus.mkdir(parents=True, exist_ok=True)
    rows = []
    extended = corpus / 'extended'
    from progressive_continuous_webm_video_test import prepare as webm_prepare, cases
    webm_prepare(extended)
    webm_prepare(extended, vorbis=True)
    extra = {mode: (path, audio, duration) for vorbis in (False, True)
             for name, mode, path, video, audio, duration in cases(extended, None, vorbis)
             if name.endswith('-simple')}
    for number, mode in enumerate(modes()):
        folder = corpus / ('%02d' % number)
        folder.mkdir(exist_ok=True)
        fields = dict(mode=mode)
        duration = 240000000
        audio = ''
        video = 'h264'
        container = 'mp4'
        if mode in EXTENDED_WEBM_PROFILES:
            source, audio, duration = extra[mode]
            video = EXTENDED_WEBM_PROFILES[mode]['videoCodec']
            container = 'webm'
        elif mode.startswith('continuous-webm-vp9-opus'):
            from progressive_webm_opus_remux_preflight import fixture, PROFILES
            video, audio, container = 'vp9', 'opus', 'webm'
            if mode.endswith('opus-v1') or '-ntsc-' in mode:
                source, _ = fixture(folder, PROFILES[0], **(
                    dict(rate='30000/1001') if '-ntsc-' in mode else {}))
                fields['audio_samples'] = PROFILES[0][5]
                if '-ntsc-' in mode:
                    duration = 240240000
            else:
                suffix = mode.removeprefix('continuous-webm-vp9-opus-').removesuffix('-v1')
                module = {'cfr':'progressive_webm_cfr_fixtures',
                    'vfr':'progressive_webm_vfr_fixtures',
                    'simple-vfr':'progressive_webm_simple_vfr_fixtures',
                    'simple-vfr-auto-count':'progressive_webm_simple_vfr_fixtures',
                    'simple-vfr-nominal':'progressive_webm_nominal_vfr_fixtures',
                    'simple-vfr-derived-av':'progressive_webm_derived_av_fixtures',
                    'packet-clock':'progressive_webm_packet_opus_fixtures'}[suffix]
                module = importlib.import_module(module)
                case = module.CASES[0]
                result = module.media(folder, case)
                source, _, frame_count, duration = result[:4]
                profile = case[3] if suffix == 'cfr' else result[5]
                if suffix == 'cfr':
                    fields['video_rate'] = list(case[1:3])
                if suffix in ('vfr', 'simple-vfr'):
                    fields['video_samples'] = frame_count
                if suffix not in ('simple-vfr-derived-av', 'packet-clock'):
                    fields['audio_samples'] = profile[5]
        elif mode.startswith('continuous-webm-vp9'):
            name = ('progressive_stream_webm_vp9_superframe_test' if 'superframe' in mode
                    else 'progressive_stream_webm_vp9_test')
            source = importlib.import_module(name).fixture(folder, 'source')
            video, container = 'vp9', 'webm'
        elif mode.startswith('continuous-h264'):
            if 'aac' in mode:
                from progressive_stream_aac_aligned_test import fixture
                source, _ = fixture(folder, 'source', 48000, 2, '30000/1001', 3,
                    False, False, seconds=24, samples=48000*24-137)
                duration, audio = 243000000, 'aac-lc'
            else:
                from progressive_stream_remux_worker_test import fixture
                source = fixture(folder, 'source', bframes=3 if 'reordered' in mode else 0)
        else:
            video = 'hevc' if 'hevc' in mode else 'av1' if 'av1' in mode else 'vp9'
            family = video + ('_superframe' if 'superframe' in mode else '')
            module = importlib.import_module('progressive_stream_' + family +
                ('_aac_test' if 'aac' in mode else '_test'))
            if 'aac' in mode:
                if not hasattr(module, 'PROFILES'):
                    profiles = importlib.import_module('progressive_stream_vp9_aac_test').PROFILES
                else:
                    profiles = module.PROFILES
                source, _ = module.fixture(folder, profiles[0])
                audio = 'aac-lc'
            else:
                source = module.fixture(folder, 'source')
        meta = probe(source)
        video_packets = [p for p in meta['packets'] if p['codec_type'] == 'video']
        # Keep >5 s of refill after the low-water stop, also in 18 s fixtures.
        cut_second = 12 if int(duration)<200000000 else 14
        cut_packet = next(p for p in video_packets if float(p['pts_time']) >= cut_second)
        cut = int(cut_packet['pos']) + min(5, int(cut_packet['size']) - 1)
        assert 4 < cut < source.stat().st_size - 1
        row = dict(mode=mode, source=str(source.relative_to(corpus)),
            sha256=sha(source), bytes=source.stat().st_size, partialCut=cut,
            duration=str(duration), video=video, audio=audio, container=container,
            sdkFields=fields, videoPackets=len(video_packets),
            generatorPolicy='Existing exact admitted fixture generator; one named boundary fixture per public mode')
        rows.append(row)
        dump(corpus / 'manifest.json', dict(schemaVersion=1, mediaMatrixSha256=sha(MATRIX), rows=rows))
        print(json.dumps(dict(prepared=mode, bytes=row['bytes'])), flush=True)
    assert len(rows) == 29 and {r['mode'] for r in rows} == set(modes())
    replacement = corpus/'replacement.fmp4'
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(corpus/rows[0]['source']),
        '-map','0:v','-c','copy','-movflags','+frag_keyframe+empty_moov+default_base_moof',
        '-f','mp4',str(replacement)],check=True,capture_output=True)


def exercise(peers, root, report, corpus, selected):
    manifest = json.loads((corpus / 'manifest.json').read_text(encoding='utf-8'))
    assert manifest['mediaMatrixSha256'] == sha(MATRIX)
    definitions = [r for r in manifest['rows'] if not selected or r['mode'] in selected]
    rows, owned, watches, regular_sessions = [], [], [], []
    events = []
    peer = peers[0]
    dump(report/'runtime-identity.json',dict(
        playerSha256=[sha(p.player) for p in peers],
        workerSha256=[sha(Path(p.player).parent/('foxicmp-remux-stream-worker.exe' if os.name=='nt' else 'foxicmp-remux-stream-worker')) for p in peers],
        testSourceSha256=sha(__file__),os=os.name,
        pids=[p.process.pid for p in peers]))
    def event(kind, **fields):
        events.append(dict(event=kind, monotonic=time.monotonic(), **fields))
        dump(report / 'events.json', events)
    def tick(sdk, predicate, label, playback=False, timeout=20, allow_error=False):
        last = None
        def poll():
            nonlocal last
            state = sdk.playback_status() if playback else sdk.status()
            last = state
            dump(report / 'last-state.json', dict(label=label, state=state))
            if not allow_error:
                assert not state.get('errorCode') and state.get('state') != 'error', state
            result = predicate(state)
            if result:
                return state
            if not state.get('released') and not state.get('outputComplete'):
                try:
                    sdk.heartbeat()
                except ApiError as error:
                    assert error.code == 'continuous-closed', error.reply
            return None
        try:
            return wait(poll, label, timeout)
        except BaseException:
            event('failed-observation', label=label, last=last)
            raise
    def create(definition, name, prefix=4, model=None):
        folder = root / name
        folder.mkdir()
        raw = (corpus / definition['source']).read_bytes()
        assert sha(corpus / definition['source']) == definition['sha256']
        path = folder / 'input.part'
        value = snapshot(path, raw, complete=False, prefix=prefix)
        value['timeline']['duration'] = definition['duration']
        value['tracks'][0].update(codecHint=definition['video'], containerHint=definition['container'])
        if definition['audio']:
            value['tracks'].append(dict(value['tracks'][0], id='sound', kind='audio', codecHint=definition['audio']))
        value = protect_snapshot(value, folder)
        fields = dict(definition['sdkFields'])
        if 'video_rate' in fields:
            fields['video_rate'] = tuple(fields['video_rate'])
        sdk = ContinuousRemux(peer.client, str(folder), **fields)
        owned.append(sdk)
        sdk.prepare(value, 'clip')
        return dict(sdk=sdk, model=value, path=path, raw=raw, folder=folder, definition=definition)
    def publish(item, count=None, complete=False, failed=None):
        previous = item['model']
        value = copy.deepcopy(previous)
        if count is not None:
            current = item['path'].stat().st_size
            assert count >= current
            with item['path'].open('ab') as stream:
                stream.write(item['raw'][current:count]); stream.flush(); os.fsync(stream.fileno())
            value['resources'][0]['ranges'] = [dict(offset='0', length=str(count))]
        value['revision'] = str(int(value['revision']) + 1)
        if complete:
            value['writer']['state'] = value['resources'][0]['state'] = 'complete'
            for track in value['tracks']:
                track['state'] = 'complete'
        if failed:
            value['tracks' if failed == 'required-track' else 'resources'][0]['state'] = 'failed'
        value = protect_snapshot(value, item['folder'], previous=previous)
        item['sdk'].publish(value)
        item['model'] = value
        return value
    def ready(item):
        return tick(item['sdk'], lambda s:s['playbackReady'], 'decoder input ready')
    def playing(item, minimum=.15):
        s = tick(item['sdk'], lambda s:s['state']=='playing' and s['positionSeconds']>minimum
                 and s['decoderReaders']>0, 'real playback', playback=True)
        assert s['mode'] == item['definition']['mode'] and s['audio'] is bool(item['definition']['audio'])
        if item['definition']['audio']=='aac-lc':
            assert s['pcmWindowApplied'],s
        if item['definition']['audio'] and peer.edition == 'qt':
            assert s['audioCodec'] == ('aac' if item['definition']['audio']=='aac-lc' else item['definition']['audio']), s
            assert s['audioOutput'] == ('wasapi' if os.name == 'nt' else 'pulse'), s
        if peer.edition == 'classic':
            assert s['sourceConnected'], s
        return s
    def finish(item):
        sdk = item['sdk']
        began = time.monotonic()
        receipt = sdk.close(timeout=2)
        assert receipt['released'] and receipt['sourceFilesClosed'], receipt
        receipts = peer.client.readers(item['model']['sessionId'], 1)
        assert receipts and all(r['released'] and r['filesClosed'] for r in receipts), receipts
        forgotten = sdk.forget(timeout=2)
        assert forgotten['forgotten'], forgotten
        data = item['path'].read_bytes()
        assert data == item['raw'][:len(data)]
        return dict(closeSeconds=time.monotonic()-began, release=receipt,
                    readers=receipts, originalWriterBytesUnchanged=True)
    def record(definition, scenario, **proof):
        rows.append(dict(mode=definition['mode'], scenario=scenario, result='PASS', **proof))
        dump(report / 'progress.json', dict(completed=len(rows), rows=rows))
        print(json.dumps(dict(mode=definition['mode'], scenario=scenario, result='PASS')), flush=True)
    def regular_state(value, minimum=.15):
        def check():
            s=peer.client.request(dict(version=1,action='heartbeat',sessionId=value['sessionId']))
            assert not s.get('error'),s
            return s if s.get('active') and s['state']=='playing' and s['positionSeconds']>minimum else None
        return wait(check,'ordinary replacement decoder advances')
    def stop_regular(value):
        peer.client.request(dict(version=1,action='cancel',sessionId=value['sessionId']))
        receipts=wait(lambda:(lambda rs:dict(readers=rs) if all(r['released'] and r['filesClosed'] for r in rs) else None)(
            peer.client.readers(value['sessionId'],1)),'replacement actual release',2)['readers']
        for receipt in receipts:
            assert peer.client.forget_reader(receipt['readerId'])['forgotten']
        regular_sessions.remove(value)
        return receipts
    try:
        for n, definition in enumerate(definitions):
            event('profile-start', mode=definition['mode'])
            item = create(definition, f'{n}-waiting')
            sdk = item['sdk']
            waiting = tick(sdk, lambda s:s['producerCode']=='waiting', 'partial header')
            assert not waiting['playbackReady'] and not waiting['outputComplete'] and int(waiting['maximumReadEnd'])<=4
            publish(item, definition['partialCut'])
            prepared = ready(item)
            sdk.play(title='Private corpus waiting')
            initial = playing(item)
            # Producer/cache indices can become visible in different callbacks.
            # Use the public queued-seek contract, not a stale producer boundary.
            sdk.control('seek', seconds=9, allow_growing=True, wait_for_range=True)
            tail_position = -1
            stable_since = time.monotonic()
            def quiet_tail(state):
                nonlocal tail_position, stable_since
                job=sdk.status()
                qualified=(state['state']=='buffering' and state['positionSeconds']>9.1
                    and state.get('pendingSeekSeconds') is None and job['producerCode']=='waiting')
                if not qualified or abs(state['positionSeconds']-tail_position)>.02:
                    stable_since=time.monotonic()
                    tail_position=state['positionSeconds']
                return qualified and time.monotonic()-stable_since>=.75
            stalled = tick(sdk, quiet_tail, 'quiescent producer and real decoder tail', playback=True)
            held = time.monotonic()
            for _ in range(4):
                time.sleep(.25)
                current = sdk.playback_status(); job = sdk.status(); sdk.heartbeat()
                assert current['state']=='buffering' and not job['outputComplete'], (current,job)
                assert job['producerCode']=='waiting' and abs(current['positionSeconds']-stalled['positionSeconds'])<.15,(current,job)
                assert current['readerIds']==stalled['readerIds'] and job['workerId']==prepared['workerId']
                assert int(job['maximumReadEnd'])<=definition['partialCut'], job
            held_seconds = time.monotonic()-held
            published_at = time.monotonic()
            publish(item, len(item['raw'])-1)
            # Start the resume clock only after the selected decoder's common
            # interval has the specified five seconds; remux preparation differs.
            refill = tick(sdk, lambda s:s.get('readyEndSeconds',s.get('indexedEndSeconds',0))
                          -stalled['positionSeconds']>=5,
                          'confirmed five-second refill',playback=True)
            began = time.monotonic()
            refill_preparation = began-published_at
            resumed = playing(item, stalled['positionSeconds']+.1)
            resume_seconds = time.monotonic()-began
            assert resume_seconds < 2 and resumed['readerIds']==stalled['readerIds'], resumed
            sdk.control('pause')
            paused = tick(sdk, lambda s:s['state']=='paused', 'manual pause', playback=True)
            publish(item, len(item['raw']))
            publish(item, complete=True)
            completed = tick(sdk, lambda s:s['outputComplete'], 'writer complete')
            time.sleep(.3)
            manual = sdk.playback_status()
            assert manual['state']=='paused' and abs(manual['positionSeconds']-paused['positionSeconds'])<.15, manual
            final = finish(item)
            record(definition, 'waiting-resume-manual-pause', initial=waiting, stalled=stalled,
                resumed=resumed, pause=manual, waitSeconds=held_seconds,
                refillReady=refill,refillPreparationSeconds=refill_preparation,
                resumeSeconds=resume_seconds, complete=completed, release=final)

            # New job and reader IDs; no implicit Play from a late old event.
            reopened = create(definition, f'{n}-reopen', prefix=definition['partialCut'])
            ready(reopened)
            assert not sdk.playback_status()['active']
            for message in (
                dict(version=1, action='continuousRemuxHeartbeat', jobId=sdk.job_id, **sdk.identity),
                dict(version=1, action='continuousRemuxUpdate', jobId=sdk.job_id, session=item['model'])):
                try: peer.client.request(message)
                except ApiError as error: assert error.code in ('continuous-closed','unknown-continuous-job'), error.reply
                else: raise AssertionError('Closed job accepted a writer event')
            reopened['sdk'].play(title='Reader before explicit reopen')
            before_rearm = playing(reopened)
            old_job = reopened['sdk']
            before_identity = (reopened['path'].stat().st_dev, reopened['path'].stat().st_ino)
            previous_release = finish(reopened)
            # The same writer can keep appending after its viewer closes.
            previous = reopened['model']
            revised = copy.deepcopy(previous)
            count = min(len(reopened['raw'])-1, reopened['path'].stat().st_size+65536)
            with reopened['path'].open('ab') as stream:
                stream.write(reopened['raw'][stream.tell():count]);stream.flush();os.fsync(stream.fileno())
            revised['revision'] = str(int(previous['revision'])+1)
            revised['resources'][0]['ranges'] = [dict(offset='0',length=str(count))]
            revised = protect_snapshot(revised,reopened['folder'],previous=previous)
            lossy = LostReplyClient(peer.client)
            fields = dict(definition['sdkFields'])
            if 'video_rate' in fields: fields['video_rate']=tuple(fields['video_rate'])
            recovered = dict(reopened,model=revised,
                sdk=ContinuousRemux(lossy,str(reopened['folder']),**fields))
            owned.append(recovered['sdk'])
            try: recovered['sdk'].prepare(revised,'clip')
            except OSError as error: assert str(error)=='test-only accepted reply was lost'
            else: raise AssertionError('Start reply injection was not reached')
            observed = ready(recovered)  # Resolves requestId to the real job.
            replay = peer.client.request(lossy.lost[0]['message'])
            assert replay['jobId']==observed['jobId']==lossy.lost[0]['reply']['jobId']
            assert not old_job.playback_status()['active']
            try: recovered['sdk'].play(title='Explicit reopen after lost replies')
            except OSError as error: assert str(error)=='test-only accepted reply was lost'
            else: raise AssertionError('Play reply injection was not reached')
            after = playing(recovered)
            play_replay = peer.client.request(lossy.lost[1]['message'])
            assert play_replay['playbackId']==after['playbackId']==lossy.lost[1]['reply']['playbackId']
            assert after['playbackId'] != before_rearm['playbackId'] and not set(after['readerIds']) & set(before_rearm['readerIds'])
            assert len(recovered['sdk'].status()['readerIds'])==len(observed['readerIds'])+len(after['readerIds'])
            assert recovered['sdk'].identity==old_job.identity
            assert (reopened['path'].stat().st_dev,reopened['path'].stat().st_ino)==before_identity
            record(definition, 'explicit-reopen-old-events', playback=after, before=before_rearm,
                sameSessionDirectory=True,sameSessionGenerationWriter=True,sameSourceFileIdentity=True,
                writerAppendedAfterReaderClose=True,lostReplyRecoveryAndIdempotentReplays=lossy.lost,
                previousRelease=previous_release,release=finish(recovered))

            old = create(definition, f'{n}-old', prefix=definition['partialCut'])
            ready(old); old['sdk'].play(title='Old session'); old_play = playing(old)
            # One continuous producer is admitted per endpoint. The public native
            # start(replace=true) is the actual cross-path replacement operation;
            # preparing a second concurrent producer is deliberately rejected.
            folder=root/f'{n}-replacement';folder.mkdir()
            replacement_bytes=(corpus/'replacement.fmp4').read_bytes()
            replacement=snapshot(folder/'replacement.fmp4',replacement_bytes,complete=True)
            replacement['timeline']['duration']='240000000'
            replacement['tracks'][0].update(containerHint='fmp4',codecHint='h264',initializationReady=True)
            regular_sessions.append(replacement)
            deadline=time.monotonic()+2
            while True:
                try:
                    peer.client.request(dict(version=1,action='start',session=replacement,sessionDirectory=str(folder),replace=True))
                    break
                except ApiError as error:
                    assert error.code in ('preparation_cancelled','reader_registry_busy') and time.monotonic()<deadline,error.reply
                    time.sleep(.025)
            new_play = regular_state(replacement)
            terminal = tick(old['sdk'], lambda s:s['released'] and s['sourceFilesClosed'], 'replaced source release', allow_error=True)
            peer.client.request(dict(version=1,action='continuousPlaybackControl',playbackId=old_play['playbackId'],command='stop'))
            peer.client.request(dict(version=1,action='continuousRemuxCancel',jobId=old['sdk'].job_id,**old['sdk'].identity))
            live = regular_state(replacement, new_play['positionSeconds']+.1)
            assert live['readerId']==new_play['readerId']
            record(definition, 'replace-and-stale-controls', old=old_play, replacement=live,
                terminal=terminal, oldRelease=finish(old), newRelease=stop_regular(replacement))

            for failure in ('required-track','resource','worker-exit'):
                broken = create(definition, f'{n}-{failure}', prefix=definition['partialCut'])
                status = ready(broken)
                broken['sdk'].play(title='Private fault '+failure)
                actual = playing(broken)
                if failure == 'worker-exit':
                    watch = OwnedWorker(peer, status['workerId']); watches.append(watch)
                    injection = watch.terminate()
                    expected = 'backend-worker-exited'
                else:
                    publish(broken, failed=failure)
                    expected = 'writer-failed' if failure=='required-track' else 'resource-failed'
                    injection = dict(publishedFailure=failure)
                began = time.monotonic()
                error = tick(broken['sdk'], lambda s:s['released'] and s['sourceFilesClosed'],
                    'failure releases real reader', timeout=2, allow_error=True)
                assert error['errorCode']==expected and not error['outputComplete'], error
                ended = tick(broken['sdk'], lambda s:s['state']=='error' and s['decoderReaders']==0,
                    'failure retires decoder', playback=True, timeout=2, allow_error=True)
                record(definition, failure, before=actual, injection=injection, terminal=error,
                    decoderTerminal=ended, releaseSeconds=time.monotonic()-began, release=finish(broken))
                if failure == 'worker-exit':
                    watch.close(); watches.remove(watch)
            assert peer.process.poll() is None
            event('profile-complete', mode=definition['mode'])
        return dict(result='PASS', count=len(rows), profiles=len(definitions), rows=rows,
            exactPublicModes=[r['mode'] for r in definitions], corpusManifestSha256=sha(corpus/'manifest.json'),
            realDecoderPlayback=True, physicalOutputMeasured=False, harvesterChanged=False,
            soakAccepted=False, shutdownAccepted=False, extendedMediaMatrixAccepted=False)
    finally:
        primary = sys.exc_info()[0] is not None
        errors = []
        for value in list(regular_sessions):
            try:
                stop_regular(value)
            except Exception:
                errors.append(traceback.format_exc())
        for sdk in reversed(owned):
            if sdk.forgotten:
                continue
            try:
                sdk.close(timeout=3); sdk.forget(timeout=3)
            except Exception:
                errors.append(traceback.format_exc())
        for watch in watches:
            watch.close()
        if errors:
            dump(report/'cleanup-errors.json', errors)
            if not primary:
                raise AssertionError(errors)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--corpus', type=Path, required=True)
    p.add_argument('--prepare', action='store_true')
    p.add_argument('--edition', choices=['qt','classic'])
    p.add_argument('--player', type=Path)
    p.add_argument('--reader-runner', type=Path)
    p.add_argument('--report-directory', type=Path)
    p.add_argument('--mode', action='append')
    a = p.parse_args()
    a.corpus = a.corpus.resolve()
    if a.prepare:
        prepare(a.corpus)
        return
    assert a.edition and a.player and a.reader_runner and a.report_directory
    a.report_directory = a.report_directory.resolve()
    a.report_directory.mkdir(parents=True, exist_ok=True)
    assert not a.mode or set(a.mode) <= set(modes())
    # Never launch Classic until both private copies have guarded INIs.
    with tempfile.TemporaryDirectory(prefix='foxicmp-corpus-peers-') as name:
        players = [str(a.player.resolve())]
        if a.edition == 'classic':
            players = []
            for i in range(2):
                dest = Path(name)/str(i)
                shutil.copytree(a.player.resolve().parent, dest)
                player = dest/a.player.name
                cfg = configparser.ConfigParser(); cfg.optionxform = str
                raw = player.with_suffix('.ini').read_bytes()
                cfg.read_string(raw.decode('utf-16') if raw.startswith(b'\xff\xfe') else raw.decode('utf-8-sig'))
                for section in ['Settings','Audio','Video']:
                    if not cfg.has_section(section): cfg.add_section(section)
                cfg.set('Settings','ContextMenuPrompted','1'); cfg.set('Settings','ContextMenuEnabled','0')
                cfg.set('Audio','AudioRenderer','Null Audio Renderer (Uncompressed)')
                cfg.set('Video','VideoRenderer','11')
                with player.with_suffix('.ini').open('w',encoding='utf-16') as stream:
                    cfg.write(stream,space_around_delimiters=False)
                players.append(str(player))
        try:
            result = run(SimpleNamespace(edition=a.edition, player=players,
                reader_runner=str(a.reader_runner.resolve()), report_directory=str(a.report_directory)),
                lambda peers,root:exercise(peers,root,a.report_directory,a.corpus,a.mode),__file__)
            print(json.dumps(dict(result=result['result'],count=result['count'],profiles=result['profiles'])),flush=True)
        except BaseException:
            (a.report_directory/'error.txt').write_text(traceback.format_exc(),encoding='utf-8')
            raise


if __name__ == '__main__':
    main()
