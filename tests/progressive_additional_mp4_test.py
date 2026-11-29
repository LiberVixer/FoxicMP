"""Additional ordinary MP4 layouts under the confirmed-byte playback contract."""
import argparse
import copy
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import tempfile
import uuid

from progressive_growing_ts_fixture import publish
from progressive_indexed_mov_test import controls, native, ordinary, probe
from progressive_mux_mp4_fixture import boxes
from progressive_mux_ts_conformance import Rpc
from progressive_tail_mp4_fixture import publish as publish_tail


ENCODERS = {'h264': 'libx264', 'hevc': 'libx265', 'vp9': 'libvpx-vp9', 'av1': 'libaom-av1'}


def prepare(root):
    for codec, encoder in ENCODERS.items():
        for layout in ('head', 'tail'):
            folder = root/f'{codec}-{layout}'
            folder.mkdir(parents=True, exist_ok=True)
            path = folder/'source.mp4'
            options = {
                'h264': ['-preset', 'veryfast'],
                'hevc': ['-preset', 'ultrafast', '-x265-params',
                         'pools=1:frame-threads=1:open-gop=0:log-level=error', '-tag:v', 'hvc1'],
                'vp9': ['-deadline', 'realtime', '-cpu-used', '7', '-lag-in-frames', '0'],
                'av1': ['-cpu-used', '8', '-lag-in-frames', '0'],
            }[codec]
            subprocess.run([
                'ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=size=160x96:rate=25:duration=16',
                '-f', 'lavfi', '-i', 'sine=frequency=697:sample_rate=48000:duration=11',
                '-c:v', encoder, '-threads', '2', '-g', '25', '-pix_fmt', 'yuv420p', *options,
                '-c:a', 'aac', '-ac', '2', '-movflags', '+faststart' if layout=='head' else '0',
                str(path),
            ], check=True, capture_output=True)
            reference = probe(path)
            model = dict(
                schemaVersion=2, sessionId=uuid.uuid4().hex, generation='1', revision='1',
                writer=dict(instanceId=uuid.uuid4().hex, state='downloading'),
                timeline=dict(timebase=dict(numerator=1, denominator=10000000), live=False,
                              duration=None, timestampOffset='0'),
                resources=[dict(id='mux', name='source.part', length=None if layout=='head' else
                                str(path.stat().st_size), state='downloading', ranges=[])],
                tracks=[dict(id=kind, kind=kind, required=True, codecHint=hint, containerHint='mp4-indexed',
                             state='downloading', source=dict(resourceId='mux'), initializationReady=True)
                        for kind, hint in [('video', codec), ('audio', 'aac-lc')]],
            )
            (folder/'model.json').write_text(json.dumps(model))
            (folder/'reference.json').write_text(json.dumps(reference))


def corpus(root, cases):
    for folder in sorted(root.iterdir()):
        if not (folder/'model.json').is_file() or (cases and folder.name not in cases):
            continue
        source = folder/'source.mp4'
        model = json.loads((folder/'model.json').read_text())
        ref = json.loads((folder/'reference.json').read_text())
        groups = [[p for p in ref['packets'] if p['codec_type']==kind] for kind in ('video', 'audio')]
        scales = [Fraction(s['time_base']) for s in ref['streams']]
        publisher = publish_tail if folder.name.endswith('-tail') else publish
        yield folder.name, source, source.read_bytes(), model, groups, scales, publisher


def bounds(args):
    results = []
    for name, _, raw, model, groups, _, publisher in corpus(args.corpus, args.case):
        with tempfile.TemporaryDirectory(prefix='foxicmp-indexed-mp4-bounds-') as tmp:
            root = Path(tmp)
            data = root/'data'
            data.mkdir()
            rpc = Rpc([args.runner, '--registry', str(root/'readers')])
            try:
                if publisher is publish:
                    start, size, _, _ = next(box for box in boxes(raw) if box[2]==b'moov')
                    partial = publisher(model, raw, data, start+size-1)
                    source = data/model['resources'][0]['name']
                    source.write_bytes(raw)
                    answer = rpc('open', directory=str(data), session=partial)
                    assert answer.get('code')=='waiting-index', (name, answer)
                    assert not rpc('readers',version=1,sessionId=model['sessionId'],generation='1')['readers']
                    with source.open('r+b') as file:
                        file.truncate(start+size-1)
                else:
                    partial = None
                cut = max(int(p['pos'])+int(p['size']) for p in groups[1])
                value = publisher(model, raw, data, cut, previous=partial)
                answer = rpc('open', directory=str(data), session=value)
                assert answer['ok'], (name, answer)
                layout = rpc('layout')
                assert int(layout['duration100ns'])==160000000, (name, layout)
                video, audio = layout['tracks']
                for track, item, expected in [(0, video, -1), (1, audio, 0)]:
                    read = rpc('read', decoder=True, track=track, offset=item['available'], length='1')
                    assert read['bytesRead']==expected, (name, track, read)
                if publisher is publish:
                    wrong = publisher(model, raw, data, len(raw), previous=value)
                    wrong['resources'][0]['length'] = str(len(raw)+1)
                    answer = rpc('publish', session=wrong)
                    assert answer.get('code')=='unsupported_media', (name, answer)
                rpc('release')
                assert not rpc('readers',version=1,sessionId=model['sessionId'],generation='1')['readers']
                results.append(name)
            finally:
                rpc.close()
    return results


def index_metadata_limits(runner, raw, model, groups):
    start, size, _, header = next(box for box in boxes(raw) if box[2] == b'moov')
    assert start + size == len(raw) and header == 8
    cut = max(int(group[0]['pos']) + int(group[0]['size']) for group in groups)
    checks = []
    for extra, expected in ((2*1024*1024, 'waiting-index'), (4*1024*1024, 'unsupported_media')):
        padding = extra.to_bytes(4, 'big') + b'free' + bytes(extra-8)
        padded = raw[:start] + (size+extra).to_bytes(4, 'big') + raw[start+4:] + padding
        plan = copy.deepcopy(model)
        plan['resources'][0]['length'] = str(len(padded))
        with tempfile.TemporaryDirectory(prefix='foxicmp-large-mp4-index-') as directory:
            root = Path(directory)
            data = root/'data'
            data.mkdir()
            rpc = Rpc([runner, '--registry', str(root/'readers')])
            try:
                partial = publish_tail(plan, padded, data, cut, tail_bytes=size+extra-1)
                answer = rpc('open', directory=str(data), session=partial)
                assert answer['code'] == expected, answer
                readers = lambda: rpc('readers', version=1, sessionId=plan['sessionId'], generation='1')['readers']
                assert not readers()
                if expected == 'waiting-index':
                    value = publish_tail(plan, padded, data, cut, previous=partial)
                    assert rpc('open', directory=str(data), session=value)['ok']
                    assert len(readers()) == 1
                    rpc('release')
                    assert not readers()
                checks.append(expected)
            finally:
                rpc.close()
    return checks


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--prepare', action='store_true')
    parser.add_argument('--corpus', type=Path, required=True)
    parser.add_argument('--runner')
    parser.add_argument('--controls')
    parser.add_argument('--case', action='append')
    parser.add_argument('--edition', choices=('qt', 'classic'))
    parser.add_argument('--player')
    parser.add_argument('--reader-runner')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    if args.prepare:
        prepare(args.corpus)
    else:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        if args.player:
            result = dict(rows=ordinary(args, corpus, 'indexed MP4'))
        elif args.controls:
            result = dict(rows=controls(args, corpus))
        else:
            result = dict(rows=native(args, corpus), bounds=bounds(args))
            for name, _, raw, plan, groups, _, _ in corpus(args.corpus, args.case):
                if name == 'h264-tail':
                    result['indexMetadataLimits'] = index_metadata_limits(args.runner, raw, plan, groups)
        args.report.write_text(json.dumps(dict(result='PASS', **result), indent=2)+'\n')
