"""Real compressed packets/configs over confirmed I/O; no decoder/Harvester claim."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time

from progressive_backend_demux_conformance import ApiRpc, snapshot, wait, forget
from progressive_integrity import protect_snapshot
from progressive_mux_ts_conformance import Rpc


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unhex(text):
    return bytes.fromhex(''.join(line.split(': ', 1)[1].split('  ', 1)[0]
                               for line in text.splitlines() if ': ' in line))


def prepare(folder):
    folder.mkdir(parents=True, exist_ok=True)
    base = folder / 'base.mp4'
    def ff(*args):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', *map(str, args)],
                       check=True, capture_output=True, timeout=90)
    ff('-f', 'lavfi', '-i', 'testsrc2=size=160x90:rate=25:duration=8',
       '-f', 'lavfi', '-i', 'sine=frequency=440:sample_rate=48000:duration=8',
       '-c:v', 'libx264', '-threads', '2', '-preset', 'ultrafast', '-bf', '2',
       '-c:a', 'aac', '-movflags', '+faststart', base)
    cases = []
    def case(name, hint, ext, args):
        path = folder / (name + '.' + ext)
        ff('-i', base, *args, path)
        oracle = json.loads(subprocess.check_output(['ffprobe', '-v', 'error',
            '-probesize', '1048576', '-analyzeduration', '1000000', '-max_probe_packets', '128', '-skip_estimate_duration_from_pts', '1', '-show_packets', '-show_streams', '-show_data', '-of', 'json', str(path)], timeout=30))
        (folder / (name + '.oracle.json')).write_text(json.dumps(oracle) + '\n')
        cases.append(dict(id=name, hint=hint, file=path.name, sha256=sha(path.read_bytes()),
                          packets=len(oracle['packets']), payloadSha256=sha(b''.join(
                              unhex(p['data']) for p in oracle['packets']))))
    for name, hint, ext, args in [
        ('mp4', 'mp4', 'mp4', ['-c', 'copy', '-movflags', '+faststart']),
        ('fmp4', 'fmp4', 'mp4', ['-c', 'copy', '-movflags', '+empty_moov+frag_keyframe']),
        ('m4a', 'm4a', 'm4a', ['-vn', '-c:a', 'copy']),
        ('mov', 'mov', 'mov', ['-c', 'copy', '-movflags', '+faststart']),
        ('mp4-opus', 'mp4', 'mp4', ['-c:v', 'copy', '-c:a', 'libopus', '-movflags', '+faststart']),
        ('mov-alac', 'mov', 'mov', ['-vn', '-c:a', 'alac']),
        ('webm', 'webm', 'webm', ['-c:v', 'libvpx-vp9', '-threads', '2', '-deadline', 'realtime', '-cpu-used', '8', '-c:a', 'libopus']),
        ('matroska', 'matroska', 'mkv', ['-c:v', 'libx265', '-threads', '2', '-x265-params', 'pools=1:frame-threads=1', '-preset', 'ultrafast', '-c:a', 'eac3']),
        ('mpegts', 'mpegts', 'ts', ['-c:v', 'copy', '-c:a', 'eac3']),
        ('adts', 'adts', 'aac', ['-vn', '-c:a', 'aac']),
        ('mp3', 'mp3', 'mp3', ['-vn', '-c:a', 'libmp3lame']),
        ('ogg', 'ogg', 'ogg', ['-vn', '-c:a', 'libvorbis']),
        ('flac', 'flac', 'flac', ['-vn', '-c:a', 'flac']),
        ('wav', 'wav', 'wav', ['-vn', '-c:a', 'pcm_s24le']),
        ('rf64', 'rf64', 'wav', ['-vn', '-c:a', 'pcm_s16le', '-rf64', 'always']),
        ('ac3', 'ac3', 'ac3', ['-vn', '-c:a', 'ac3']),
        ('eac3', 'eac3', 'eac3', ['-vn', '-c:a', 'eac3']),
        ('avi', 'avi', 'avi', ['-c:v', 'mpeg4', '-threads', '2', '-c:a', 'libmp3lame']),
        ('flv', 'flv', 'flv', ['-c:v', 'flv1', '-threads', '2', '-c:a', 'libmp3lame']),
    ]:
        case(name, hint, ext, args)
    (folder / 'manifest.json').write_text(json.dumps(dict(cases=cases), indent=2) + '\n')


def start(rpc, value, folder, hint, limit=50000):
    v = rpc('resourceProbe', version=1, session=value, sessionDirectory=str(folder),
            reads=[], media=dict(resourceId='clip', formatHint=hint,
                                 packetLimit=limit, demux='packet-demux-v1'))
    assert v['ok'], v
    return v['probeId']


def verify_artifact(actual, oracle):
    assert actual['retained'], actual
    streams = [e for e in actual['events'] if e['kind'] == 'stream']
    packets = [e for e in actual['events'] if e['kind'] == 'packet']
    assert len(streams) == len(oracle['streams']) and len(packets) == len(oracle['packets'])
    for got, ref in zip(streams, oracle['streams']):
        m = got['metadata']
        assert m['index'] == ref['index'] and m['codec'] == ref['codec_name']
        assert f"{m['timebaseNumerator']}/{m['timebaseDenominator']}" == ref['time_base']
        assert bytes.fromhex(got['blobs'][0]) == unhex(ref.get('extradata', ''))
    side_checks = 0
    unknown_durations = 0
    for got, ref in zip(packets, oracle['packets']):
        m = got['metadata']
        assert m['stream'] == ref['stream_index']
        assert bytes.fromhex(got['blobs'][0]) == unhex(ref['data'])
        for field in ['pts', 'dts', 'duration', 'position']:
            key = 'pos' if field == 'position' else field
            if key in ref:
                assert m[field] == str(ref[key]), (field, m, ref)
        assert m['durationKnown'] == (int(m['duration']) > 0)
        if not m['durationKnown']:
            unknown_durations += 1
            assert 'duration' not in ref or int(ref['duration']) == 0
        for side in ref.get('side_data_list', []):
            if side['side_data_type'] == 'Skip Samples':
                blobs = [bytes.fromhex(b) for b in got['blobs'][1:]]
                assert any(len(b) == 10 and int.from_bytes(b[:4], 'little') == side['skip_samples']
                           and int.from_bytes(b[4:8], 'little') == side['discard_padding'] for b in blobs)
                side_checks += 1
    return dict(packets=len(packets), streams=len(streams), skipDiscardSideDataChecks=side_checks, unknownDurations=unknown_durations)


def exercise(corpus, runner=None, client=None):
    corpus = Path(corpus)
    manifest = json.loads((corpus / 'manifest.json').read_text())
    checks, rows = [], []
    with tempfile.TemporaryDirectory(prefix='foxicmp-packet-demux-') as tmp:
        root = Path(tmp)
        rpc = ApiRpc(client) if client else Rpc([str(Path(runner).resolve()), '--registry', str(root / 'receipts')])
        try:
            for case in manifest['cases']:
                folder = root / case['id']; folder.mkdir()
                raw = (corpus / case['file']).read_bytes(); assert sha(raw) == case['sha256']
                value = snapshot(folder / 'input.part', raw)
                id = start(rpc, value, folder, case['hint'])
                result = wait(rpc, id)
                assert result['state'] == 'finished' and result['allReadable'], result
                m = result['media']
                assert m['mode'] == 'packet-demux-v1' and not m['analysisOnly'] and not m['playbackSupported']
                assert m['demuxEof'] and m['packets'] == case['packets'] and m['retained'], m
                assert m['packetPayloadSha256'] == case['payloadSha256'], (case, m)
                row = dict(id=case['id'], **m)
                if not client:
                    dump = folder / 'packets.json'
                    assert rpc('dumpPackets', probeId=id, path=str(dump))['ok']
                    try:
                        row['exactPacketProof'] = verify_artifact(json.loads(dump.read_text()),
                            json.loads((corpus / (case['id'] + '.oracle.json')).read_text()))
                    except AssertionError as error:
                        raise AssertionError((case['id'], str(error))) from error
                assert result['released'], result
                forget(rpc, id)
                assert (folder / 'input.part').read_bytes() == raw
                rows.append(row)
            checks.append('nineteen-format-codec-inputs-through-production-packet-consumer')
            raw = (corpus / 'mp4.mp4').read_bytes()
            folder = root / 'growing'; folder.mkdir(); path = folder / 'input.part'
            value = snapshot(path, raw, complete=False, prefix=len(raw)*3//4)
            id = start(rpc, value, folder, 'mp4', limit=8)
            result = wait(rpc, id)
            assert result['media']['code'] == 'data' and result['media']['packets'] == 8 and not result['media']['demuxEof'], result
            assert path.stat().st_size < len(raw)
            forget(rpc, id); checks.append('actual-packets-before-source-complete')
            value = snapshot(path, raw, complete=False, prefix=4)
            # Full physical tail exists, but remains unpublished while AVIO waits.
            path.write_bytes(raw)
            id = start(rpc, value, folder, 'mp4', limit=8)
            time.sleep(.15)
            state = rpc('resourceProbeStatus', version=1, probeId=id)
            assert state['state'] in ('queued', 'running') and not state['allReadable'], state
            changed = copy.deepcopy(value); changed['revision'] = '2'
            changed['resources'][0]['ranges'] = [dict(offset='0', length=str(len(raw)))]
            changed = protect_snapshot(changed, folder, previous=value)
            assert rpc('resourceProbeUpdate', version=1, probeId=id, session=changed)['ok']
            result = wait(rpc, id)
            assert result['media']['code'] == 'data' and result['media']['packets'] == 8, result
            forget(rpc, id); checks.append('pending-avio-read-resumes-only-after-confirmed-update')
            value = snapshot(path, raw, complete=False, prefix=4)
            id = start(rpc, value, folder, 'mp4')
            time.sleep(.1); began = time.monotonic()
            assert rpc('resourceProbeCancel', version=1, probeId=id)['ok']
            result = wait(rpc, id); elapsed = time.monotonic()-began
            assert result['state'] == 'cancelled' and result['released'] and elapsed < 2, result
            assert not result['media'].get('retained'), result
            forget(rpc, id); checks.append('cancel-blocked-avio-closes-reader-without-artifact')
            value = snapshot(path, raw)
            for hint in ['http', 'hls', 'concat', 'lavfi']:
                result = rpc('resourceProbe', version=1, session=value, sessionDirectory=str(folder), reads=[],
                    media=dict(resourceId='clip', formatHint=hint, demux='packet-demux-v1'))
                assert not result['ok'] and result['code'] == 'invalid_request', result
            checks.append('external-demux-protocols-rejected')
            value = snapshot(path, b'not a media file')
            id = start(rpc, value, folder, 'mp4')
            result = wait(rpc, id)
            assert result['state'] == 'error' and result['released'] and not result['media']['retained'], result
            forget(rpc, id); checks.append('corrupt-complete-input-is-not-a-packet-artifact')
            value = snapshot(path, raw)
            damaged = bytearray(raw); damaged[0] ^= 1; path.write_bytes(damaged)
            id = start(rpc, value, folder, 'mp4')
            result = wait(rpc, id)
            assert result['media']['code'] == 'integrity-mismatch' and not result['media']['retained'] and result['released'], result
            forget(rpc, id); checks.append('integrity-failure-rejects-packets-and-closes-reader')

        finally:
            rpc.close()
    return dict(result='PASS', rows=rows, checks=checks, cancelSeconds=elapsed,
                playbackTested=False, decoderConnected=False, harvesterChanged=False,
                exactPacketsTested=client is None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--corpus', type=Path, required=True)
    parser.add_argument('--prepare', action='store_true')
    parser.add_argument('--prepare-and-run', action='store_true')
    parser.add_argument('--runner')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    if args.prepare or args.prepare_and_run:
        prepare(args.corpus)
    if not args.prepare or args.prepare_and_run:
        result = exercise(args.corpus, runner=args.runner)
        if args.report:
            args.report.write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(dict(result=result['result'], inputs=len(result['rows']), checks=result['checks'])))
