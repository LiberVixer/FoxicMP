#!/usr/bin/env python3
"""Exercise Linux Qt's actual progressive endpoint with the YouTube 134/140 pair."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import uuid
# The archive keeps client modules together for easy vendoring.
if (Path(__file__).resolve().parent / "client").is_dir():
    sys.path.insert(0, str(Path(__file__).resolve().parent / "client"))

from progressive_client import ApiError, ProgressiveClient
from progressive_integrity import protect_snapshot
from progressive_v2 import V2PreviewSession

SOURCE = 'https://www.youtube.com/watch?v=aqz-KE-bpKQ'
PAIR = (
    ('video', '134', 'h264', 'video.mp4', 18294110,
     'db5a41f2cb58a46ad1e47acb8854d1cc6b21d190a86f54a9fd33519bb3df260c'),
    ('audio', '140', 'aac-lc', 'audio.mp4', 10271496,
     'a38931b7ade66f99fdca01a1bf8383321142d6673544cd9a0309cc0851c336f0'),
)
TICKS = 10_000_000
BATCH = 2 * 1024 * 1024
LIMIT = 128 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def youtube_formats(extractor):
    command = [extractor, '--ignore-config', '--no-playlist', '--socket-timeout', '12',
               '--extractor-retries', '1', '-J', '-f', '134+140', SOURCE]
    reply = subprocess.run(command, capture_output=True, timeout=65)
    require(reply.returncode == 0, f'yt-dlp did not resolve the pair (exit {reply.returncode})')
    info = json.loads(reply.stdout)
    formats = info.get('requested_formats') or []
    require(not info.get('is_live') and [str(x['format_id']) for x in formats] == ['134', '140'],
            'Expected the exact 134 + 140 VOD pair')
    video, audio = formats
    require(str(video.get('vcodec')).startswith('avc1') and video.get('acodec') == 'none'
            and str(audio.get('acodec')).lower() == 'mp4a.40.2' and audio.get('vcodec') == 'none',
            'Expected separate AVC and AAC-LC tracks')
    for row in formats:
        require(urlsplit(row['url']).scheme == 'https' and not row.get('has_drm')
                and row.get('protocol') == 'https' and not row.get('fragments'),
                'Expected a direct HTTPS track')
    duration = float(info['duration'])
    require(math.isfinite(duration) and 35 < duration < 1800, 'Unexpected test video duration')
    # Extractor duration is in whole seconds. The CDN timelines include final
    # audio/video packets after the rounded duration.
    return formats, math.ceil(duration) + 1


def byte_range(fmt, start, stop, length=None):
    headers = {name: value for name, value in fmt.get('http_headers', {}).items()
               if name.lower() not in ('accept-encoding', 'range')}
    headers.update({'Accept-Encoding': 'identity', 'Range': f'bytes={start}-{stop-1}'})
    try:
        with urlopen(Request(fmt['url'], headers=headers), timeout=18) as response:
            envelope = re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)', response.headers.get('Content-Range', ''))
            require(response.status == 206 and envelope, 'Expected HTTP 206 with Content-Range')
            first, last, total = map(int, envelope.groups())
            require(0 < total <= LIMIT and first == start and last + 1 == min(stop, total)
                    and (length is None or total == length), 'Unexpected CDN range or resource length')
            size = last + 1 - first
            data = response.read(size + 1)
            require(len(data) == size, 'Incomplete CDN range')
            return data, total
    except URLError as error:
        code = getattr(error, 'code', None)
        raise RuntimeError(f'CDN request failed (HTTP {code})' if code else 'CDN connection failed') from None


def segment_ends(header, length):
    at = 0
    while at + 8 <= len(header):
        size, tag = struct.unpack_from('>I4s', header, at)
        if size < 8 or at + size > len(header):
            break
        if tag == b'sidx':
            payload = header[at + 8:at + size]
            require(len(payload) >= 24 and payload[0] in (0, 1), 'Invalid head sidx')
            scale = struct.unpack_from('>I', payload, 8)[0]
            timing = '>IIHH' if payload[0] == 0 else '>QQHH'
            first, offset, _, count = struct.unpack_from(timing, payload, 12)
            cursor = 12 + struct.calcsize(timing)
            require(scale > 0 and count > 0 and cursor + 12 * count == len(payload),
                    'Invalid sidx reference table')
            end = at + size + offset
            result = []
            for index in range(count):
                segment_bytes, ticks, _ = struct.unpack_from('>III', payload, cursor + index * 12)
                require(0 < segment_bytes < (1 << 31) and ticks > 0, 'Invalid or nested sidx reference')
                end += segment_bytes
                first += ticks
                require(end <= length, 'sidx reference extends beyond resource')
                result.append((first / scale, end))
            return result
        at += size
    raise RuntimeError('No complete head sidx in the first 256 KiB')


class InputTrack:
    def __init__(self, name, *, fmt=None, local=None, expected_size=None, digest=None):
        self.name = name
        self.fmt = fmt
        self.local = local
        if local is not None:
            self.length = local.stat().st_size
            require(self.length == expected_size, f'Unexpected offline length for {name}')
            with local.open('rb') as stream:
                require(hashlib.file_digest(stream, 'sha256').hexdigest() == digest,
                        f'Offline SHA-256 mismatch for {name}')
                stream.seek(0)
                self.header = stream.read(262144)
        else:
            self.header, self.length = byte_range(fmt, 0, 262144)
        self.ends = segment_ends(self.header, self.length)

    def prefix(self, seconds):
        return next((offset for time, offset in self.ends if time >= seconds), self.length)

    def write(self, reader_path, end):
        start = reader_path.stat().st_size if reader_path.exists() else 0
        require(start <= end <= self.length, 'Published prefix must grow monotonically')
        with reader_path.open('ab') as output:
            while start < end:
                stop = min(end, start + BATCH)
                if start < len(self.header):
                    data = self.header[start:stop]
                elif self.local is not None:
                    with self.local.open('rb') as original:
                        original.seek(start)
                        data = original.read(stop - start)
                    require(len(data) == stop - start, 'Offline media changed during playback')
                else:
                    data, _ = byte_range(self.fmt, start, stop, self.length)
                output.write(data)
                start += len(data)


class Trial:
    def __init__(self, client, directory, inputs, duration):
        directory.mkdir(mode=0o700)
        self.directory = directory
        self.paths = [directory / item.name for item in inputs]
        self.inputs = inputs
        self.session = V2PreviewSession(client, str(directory), title='YouTube 134 + 140 test')
        self.previous = None
        self.model = dict(
            schemaVersion=2, sessionId=uuid.uuid4().hex, generation='1', revision='1',
            writer=dict(instanceId=uuid.uuid4().hex, state='downloading'),
            timeline=dict(timebase=dict(numerator=1, denominator=TICKS), live=False,
                          duration=str(TICKS * duration), timestampOffset='0'),
            resources=[dict(id=k, name=item.name, length=str(item.length), state='downloading', ranges=[])
                       for (k, *_), item in zip(PAIR, inputs)],
            tracks=[dict(id=k, kind=k, required=True, codecHint=codec, containerHint='fmp4',
                         initializationReady=True, state='downloading', source=dict(resourceId=k))
                    for k, _, codec, *_ in PAIR])

    def publish(self, state):
        self.model['revision'] = str(1 + (int(self.previous['revision']) if self.previous else 0))
        self.model['writer']['state'] = state
        for path, resource, track in zip(self.paths, self.model['resources'], self.model['tracks']):
            track['state'] = resource['state'] = state
            size = path.stat().st_size
            resource['ranges'] = [dict(offset='0', length=str(size))]
        current = protect_snapshot(self.model, self.directory, previous=self.previous, block_bytes=1024 * 1024)
        if self.previous is None:
            probe = self.session.client.probe(current, str(self.directory))
            require(probe.get('supported'), f"Player refused media: {probe.get('reasonCode', 'unknown')}")
        result = self.session.publish(current)
        self.previous = current
        return result

    def wait(self, phase, condition, timeout):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            status = self.session.heartbeat()
            require(not status.get('error'), f'Player reported an error during {phase}')
            if condition(status):
                return status
            time.sleep(.2)
        raise RuntimeError(f'Timeout waiting for {phase}')

    def initial(self):
        for item, path in zip(self.inputs, self.paths):
            item.write(path, item.prefix(14))
        self.publish('downloading')
        return self.wait('both decoders before complete', lambda s: s.get('state') == 'playing'
                         and not s.get('complete') and s.get('positionSeconds', 0) >= 2
                         and all(int(s.get('decoderIoBytes', {}).get(track, 0)) > 0
                                 for track in ('video', 'audio')), 24)

    def complete(self):
        while any(path.stat().st_size < item.length for path, item in zip(self.paths, self.inputs)):
            for item, path in zip(self.inputs, self.paths):
                item.write(path, min(item.length, path.stat().st_size + BATCH))
                if self.session.started:
                    self.session.heartbeat()
            self.publish('downloading')
        self.publish('complete')
        return self.wait('complete', lambda s: s.get('complete') is True, 8)

    def release(self):
        receipt = self.session.close(timeout=8)
        require(receipt.get('released') is True and receipt.get('reader', {}).get('reason') == 'files-closed',
                'No explicit files-closed receipt')
        return receipt['reader']['reason']


def progress_row(result, stage, status):
    result['steps'].append(dict(stage=stage, **{k:status[k] for k in
        ('state', 'positionSeconds', 'availableSeconds', 'durationSeconds', 'complete', 'decoderIoBytes') if k in status}))


def run(args, result):
    if args.offline:
        inputs = [InputTrack(name, local=args.offline / name, expected_size=size, digest=digest)
                  for _, _, _, name, size, digest in PAIR]
        duration = 636
    else:
        formats, duration = youtube_formats(args.yt_dlp)
        inputs = [InputTrack(row[3], fmt=fmt) for row, fmt in zip(PAIR, formats)]

    with tempfile.TemporaryDirectory(prefix='fx-hv-') as temporary:
        root = Path(temporary)
        profile = root / 'profile'
        profile.mkdir(mode=0o700)
        (profile / 'FoxicMPQt.ini').write_text('[integration]\nprompted=true\n[audio]\nmute=true\n'
                                              '[video]\noutput=software\n', encoding='utf-8')
        client = ProgressiveClient(args.player, str(profile))
        require(client.info.get('transport') == 'unix-json-lines', 'Expected Linux local API')
        player = subprocess.Popen([client.player, '--profile', str(profile), '--no-activate'],
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL)
        try:
            for _ in range(50):
                require(player.poll() is None, 'Test player did not start')
                try:
                    caps = client.request(dict(version=1, action='capabilities'), timeout=.5)
                    require(caps.get('pid') == player.pid, 'Unexpected endpoint owner')
                    break
                except (OSError, TimeoutError):
                    time.sleep(.1)
            else:
                raise RuntimeError('Test player socket unavailable')
            trial = Trial(client, root / 'completion', inputs, duration)
            progress_row(result, 'playing-before-complete', trial.initial())
            blocked = trial.wait('buffer exhaustion', lambda s: s.get('state') == 'buffering'
                                 and not s.get('complete') and s.get('positionSeconds', 0) > 3, 30)
            time.sleep(1)
            waiting = trial.session.heartbeat()
            require(waiting.get('state') == 'buffering' and not waiting.get('complete')
                    and abs(waiting['positionSeconds'] - blocked['positionSeconds']) < .25,
                    'Position advanced without confirmed bytes')
            progress_row(result, 'waiting-without-new-bytes', waiting)
            for item, path in zip(inputs, trial.paths):
                item.write(path, item.prefix(28))
            trial.publish('downloading')
            progress_row(result, 'resumed-after-append', trial.wait(
                'resume', lambda s: s.get('state') == 'playing' and not s.get('complete')
                and s.get('positionSeconds', 0) > blocked['positionSeconds'] + .3, 18))
            progress_row(result, 'writer-complete', trial.complete())
            result['steps'].append(dict(stage='release-after-complete', reason=trial.release()))
            # A new reader gets separate files. Replay only already obtained
            # confirmed prefixes so cancellation does not require a new CDN request.
            cancelled = Trial(client, root / 'cancellation', inputs, duration)
            for item, source_path, target_path in zip(inputs, trial.paths, cancelled.paths):
                with source_path.open('rb') as source, target_path.open('wb') as output:
                    output.write(source.read(item.prefix(14)))
            cancelled.publish('downloading')
            started = cancelled.wait('second reader', lambda s: s.get('state') == 'playing'
                                     and not s.get('complete') and s.get('positionSeconds', 0) >= .5, 16)
            progress_row(result, 'second-reader-playing', started)
            reply = cancelled.publish('cancelled')
            require(reply.get('released') is True, 'Cancellation did not acknowledge release')
            result['steps'].append(dict(stage='release-after-cancel', reason=cancelled.release()))
            result['sourceBytes'] = [item.length for item in inputs]
        finally:
            # The test owns this process and the entire private profile.
            if player.poll() is None:
                player.terminate()
                try:
                    player.wait(5)
                except subprocess.TimeoutExpired:
                    player.kill()
                    player.wait()
            result['playerExitCode'] = player.returncode
            endpoint = Path(client.endpoint)
            for path in (endpoint, Path(str(endpoint)+'.lock'),
                         Path(str(endpoint).removesuffix('.progressive')),
                         Path(str(endpoint).removesuffix('.progressive')+'.lock')):
                path.unlink(missing_ok=True)
            registry = Path(str(endpoint)+'.readers')
            if registry.exists():
                shutil.rmtree(registry)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--player', required=True, help='Linux executable path or command name')
    parser.add_argument('--yt-dlp', default='yt-dlp', help='Path to a working yt-dlp executable')
    parser.add_argument('--offline', type=Path, help='Directory containing the exact video.mp4 and audio.mp4')
    args = parser.parse_args()
    result = dict(result='FAIL', source=SOURCE, mode='offline-replay' if args.offline else 'live-cdn',
                  formatIds=['134', '140'], steps=[])
    try:
        run(args, result)
    except ApiError as error:
        result['error'] = f'FoxicMP API: {error.code}'
    except (OSError, ValueError, RuntimeError, struct.error, subprocess.SubprocessError) as error:
        # Do not print signed CDN URLs, request headers or extractor stderr.
        result['error'] = re.sub(r'https?://[^\s\'"]+', '[URL]', str(error))[:300]
    else:
        result['result'] = 'PASS'
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['result'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
