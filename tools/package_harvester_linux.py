#!/usr/bin/env python3
"""Build the Linux-only FoxicMP integration handoff for YouTube Harvester."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
HANDOFF = ROOT / 'tools/harvester_linux'
CLIENT = ('progressive_client', 'progressive_schema', 'progressive_integrity', 'progressive_v2')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()

    files = {
        'LICENSE.txt': (ROOT / 'LICENSE.txt').read_bytes(),
        **{name: (HANDOFF / name).read_bytes() for name in
           ('README.ru.md', 'HANDOFF.ru.md', 'session-example.json', 'test_youtube_134_140.py')},
        **{'client/' + name + '.py': (ROOT / 'qt/tools' / (name + '.py')).read_bytes()
           for name in CLIENT},
    }
    manifest = dict(package='foxicmp-harvester-linux', packageVersion=1,
                    sourceCommit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                    sourceDirty=bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT)),
                    platform='linux', sessionSchema=2, transport='unix-json-lines',
                    testFormatIds=['134', '140'],
                    files={name: hashlib.sha256(data).hexdigest() for name, data in sorted(files.items())})
    files['MANIFEST.json'] = (json.dumps(manifest, indent=2) + '\n').encode()
    with ZipFile(args.output, 'x') as archive:
        for name, data in sorted(files.items()):
            info = ZipInfo(name)
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    print(hashlib.sha256(args.output.read_bytes()).hexdigest(), args.output.resolve())


if __name__ == '__main__':
    main()
