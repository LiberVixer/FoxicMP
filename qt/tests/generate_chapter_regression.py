#!/usr/bin/env python3
"""Small local dual-chapter MP4 reproducer; never edits a user's video."""
import argparse
from pathlib import Path
import struct
import subprocess


def boxes(data, begin=0, end=None):
    end = len(data) if end is None else end
    while begin + 8 <= end:
        size, kind = struct.unpack_from('>I4s', data, begin)
        width = 8
        if size == 1:
            size = struct.unpack_from('>Q', data, begin + 8)[0]
            width = 16
        if size == 0:
            size = end - begin
        assert width <= size <= end - begin
        yield kind, begin + width, begin + size
        begin += size


def generate(root):
    root.mkdir(parents=True, exist_ok=True)
    metadata = root / 'chapters.ffmeta'
    text = ';FFMETADATA1\n'
    for start, end, title in [(0, 2, 'Начало'), (2, 5, 'Вторая'),
                              (5, 9, 'Третья'), (9, 13, 'Четвёртая'),
                              (13, 16, 'Финал')]:
        text += f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={start*1000}\nEND={end*1000}\ntitle={title}\n'
    metadata.write_text(text, encoding='utf-8')
    original = root / 'correct.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i',
                    'testsrc2=size=160x90:rate=10', '-f', 'lavfi', '-i',
                    'sine=frequency=440:sample_rate=44100', '-i', str(metadata),
                    '-map', '0:v', '-map', '1:a', '-map_chapters', '2',
                    '-t', '16', '-c:v', 'libx264', '-threads', '2',
                    '-preset', 'ultrafast', '-g', '10', '-c:a', 'aac',
                    '-movflags', '+faststart', str(original)], check=True)
    raw = bytearray(original.read_bytes())

    def find(parent, kind):
        return next((b, e) for k, b, e in boxes(raw, *parent) if k == kind)

    moov = find((0, len(raw)), b'moov')
    for kind, begin, end in boxes(raw, *moov):
        if kind != b'trak':
            continue
        mdia = find((begin, end), b'mdia')
        hb, _ = find(mdia, b'hdlr')
        if raw[hb + 8:hb + 12] != b'text':
            continue
        stbl = find(find(mdia, b'minf'), b'stbl')
        at, _ = find(stbl, b'stts')
        count = struct.unpack_from('>I', raw, at + 4)[0]
        assert count > 1
        for i in range(1, count):
            struct.pack_into('>I', raw, at + 8 + i * 8 + 4, 1)
        break
    else:
        raise AssertionError('No QuickTime chapter track')
    (root / 'broken-quicktime.mp4').write_bytes(raw)

    for name, extra in [('quicktime-only.mp4', ['-movflags', '+disable_chpl']),
                         ('no-chapters.mp4', ['-map_chapters', '-1'])]:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(original),
                        '-map', '0:v', '-map', '0:a', '-c', 'copy', *extra,
                        str(root / name)], check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=Path)
    generate(parser.parse_args().directory)
