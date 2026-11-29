#!/usr/bin/env python3
"""Generate four small, original offline VOD fixtures; never a production transcoder."""
import argparse
import hashlib
import json
from fractions import Fraction
from pathlib import Path
import subprocess


def command(args):
    p = subprocess.run(args, capture_output=True)
    if p.returncode:
        raise RuntimeError('Fixture command failed: ' + p.stderr.decode(errors='replace')[-2000:])
    return p.stdout


def describe(path, hint, duration, origin=0):
    packets = json.loads(command(['ffprobe', '-v', 'error', '-show_packets', '-show_entries',
        'packet=codec_type,stream_index,pts,duration,pos,size:stream=index,time_base', '-show_streams', '-of', 'json', str(path)]))
    scales = {stream['index']: Fraction(stream['time_base']) for stream in packets['streams']}
    exact = [((int(p['pts']) + int(p.get('duration', 0))) * scales[p['stream_index']] - Fraction(str(origin)),
              int(p['pos']) + int(p['size']) if 'pos' in p else None) for p in packets['packets']
             if 'pts' in p and p['codec_type'] in ('video', 'audio')]
    endpoint = max(t for t, _ in exact) * 10000000
    end_ticks = (endpoint.numerator + endpoint.denominator - 1) // endpoint.denominator
    pts = [(float(t), end) for t, end in exact if end is not None]
    if hint == 'fmp4':
        data = path.read_bytes(); at = 0; ends = []
        while at + 8 <= len(data):
            n = int.from_bytes(data[at:at + 4], 'big'); tag = data[at + 4:at + 8]
            if n == 1:
                n = int.from_bytes(data[at + 8:at + 16], 'big')
            if n < 8 or at + n > len(data):
                raise RuntimeError('Bad fixture fragment')
            at += n
            if tag == b'mdat':
                ends.append(at)
        points = []; j = 0; latest = 0
        for end in ends:
            while j < len(pts) and pts[j][1] <= end:
                latest = max(latest, pts[j][0]); j += 1
            points.append([latest, end])
    else:
        pts.sort(); points = []; end = 0; j = 0
        for t in range(1, int(duration) + 1):
            while j < len(pts) and pts[j][0] <= t:
                end = max(end, pts[j][1]); j += 1
            if hint == 'mpegts-growing':
                end = min(path.stat().st_size, ((end + 187) // 188) * 188)
            if end:
                points.append([t, end])
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    return dict(name=path.name, length=path.stat().st_size, sha256=digest, points=points, presentationEndTicks=str(end_ticks))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('output', type=Path)
    p.add_argument('--seconds', type=int, default=70)
    p.add_argument('--long', action='store_true', help='Also generate one 1840-second stream-copy fixture')
    a = p.parse_args()
    if not 45 <= a.seconds <= 300:
        raise ValueError('Fixture duration must be 45..300 seconds')
    root = a.output.resolve(); root.mkdir(parents=True, exist_ok=False); rows = []
    encode = ['ffmpeg', '-v', 'error', '-y']
    for id, codec in [('youtube-h264', 'h264'), ('youtube-av1', 'av1')]:
        folder = root / id; folder.mkdir()
        extra = (['-c:v', 'libx264', '-preset', 'veryfast', '-profile:v', 'main', '-x264-params',
                  'force-cfr=1:repeat-headers=1:keyint=25:min-keyint=25:scenecut=0:open-gop=0:bframes=2']
                 if codec == 'h264' else ['-c:v', 'libaom-av1', '-cpu-used', '8', '-row-mt', '1',
                                          '-crf', '40', '-b:v', '0', '-lag-in-frames', '0'])
        command(encode + ['-f', 'lavfi', '-i', 'testsrc2=size=320x180:rate=25', '-t', str(a.seconds),
            '-an', '-threads', '2', '-filter_threads', '1', '-pix_fmt', 'yuv420p', *extra,
            '-g', '25', '-keyint_min', '25', '-movflags', '+delay_moov+default_base_moof+frag_keyframe', str(folder / 'video.mp4')])
        command(encode + ['-f', 'lavfi', '-i', 'sine=frequency=880:sample_rate=48000', '-t', str(a.seconds),
            '-vn', '-c:a', 'aac', '-ac', '2', '-movflags', '+empty_moov+default_base_moof+frag_keyframe',
            '-frag_duration', '1000000', str(folder / 'audio.mp4')])
        files = []
        for kind in ('video', 'audio'):
            path = folder / (kind + '.mp4'); f = describe(path, 'fmp4', a.seconds)
            f.update(id=kind, path=str(path.relative_to(root))); files.append(f)
        rows.append(dict(id=id, kind='separate', hint='fmp4', videoCodec=codec, duration=a.seconds,
                         origin=0, files=files, provenance='generated offline fixture, not a real service extraction'))
    for id, hint in [('rutube', 'mpegts-growing'), ('vk', 'mp4-muxed')]:
        folder = root / id; folder.mkdir(); source = root / 'youtube-h264'
        path = folder / ('source.ts' if id == 'rutube' else 'source.mp4')
        options = (['-bsf:v', 'h264_mp4toannexb', '-muxdelay', '0.3', '-f', 'mpegts']
                   if id == 'rutube' else ['-movflags', '+faststart'])
        command(encode + ['-i', str(source / 'video.mp4'), '-i', str(source / 'audio.mp4'),
            '-map', '0:v:0', '-map', '1:a:0', '-c', 'copy', *options, str(path)])
        streams = json.loads(command(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)]))
        origin = (float(next(s for s in streams['streams'] if s['codec_type'] == 'audio')['start_time'])
                  if id == 'rutube' else 0)
        duration = max(float(s.get('duration', 0)) for s in streams['streams']) or a.seconds
        f = describe(path, hint, duration, origin); duration = int(f['presentationEndTicks']) / 10000000; f.update(id='mux', path=str(path.relative_to(root)))
        rows.append(dict(id=id, kind='muxed', hint=hint, videoCodec='h264', duration=duration,
                         origin=origin, files=[f], provenance='generated offline fixture, not a real service extraction'))
    if a.long:
        folder = root / 'long-h264'; folder.mkdir(); files = []
        for kind in ('video', 'audio'):
            path = folder / (kind + '.mp4')
            command(encode + ['-stream_loop', '100', '-i', str(root / 'youtube-h264' / path.name),
                '-t', '1840', '-c', 'copy', '-movflags', '+delay_moov+default_base_moof+frag_keyframe',
                '-frag_duration', '1000000', str(path)])
            f = describe(path, 'fmp4', 1840); f.update(id=kind, path=str(path.relative_to(root))); files.append(f)
        rows.append(dict(id='long-h264', kind='separate', hint='fmp4', videoCodec='h264', duration=1840,
                         origin=0, files=files, provenance='generated long fixture, never a production remux'))
    (root / 'corpus.json').write_text(json.dumps(dict(schemaVersion=1, rows=rows), indent=2) + '\n')
    print(json.dumps(dict(result='PASS', profiles=len(rows), bytes=sum(f['length'] for r in rows for f in r['files'])), indent=2))


if __name__ == '__main__':
    main()
