#!/usr/bin/env python3
"""Private Linux-only handoff: exact player, compatible client, generated corpus and sources."""
import argparse
import gzip
import hashlib
import io
import json
import platform
from pathlib import Path
import subprocess
import tarfile
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
HANDOFF = ROOT / 'tools/harvester_linux'
CLIENT = ('progressive_client', 'progressive_schema', 'progressive_integrity', 'progressive_v2')
BINARIES = ('foxicmp-qt', 'foxicmp-demux-worker', 'foxicmp-remux-stream-worker', 'foxicmp-shader-check')


def source_snapshot():
    paths = []
    extensions = {'.h', '.hpp', '.c', '.cpp', '.cc', '.cxx', '.py', '.sh', '.cmake', '.txt',
                  '.qrc', '.ui', '.ts', '.qm', '.svg', '.png', '.ico', '.md', '.json', '.qss', '.frag', '.glsl'}
    for directory in ('qt', 'shared', 'include', 'src/DSUtil', 'tests', 'tools/harvester_linux'):
        for path in (ROOT / directory).rglob('*'):
            if (path.is_file() and not path.is_symlink() and (path.suffix in extensions or path.name.upper().startswith(('LICENSE', 'COPYING', 'NOTICE')))
                    and not any(p in ('__pycache__', '.git', 'node_modules', 'build') for p in path.parts)):
                paths.append(path)
    # QRC embeds factory defaults and web assets too. These are build inputs,
    # distinct from the installed user's INI which must never be copied.
    for qrc in (ROOT / 'qt').rglob('*.qrc'):
        for member in ET.parse(qrc).getroot().iter('file'):
            path = (qrc.parent / member.text).resolve()
            if ROOT not in path.parents or not path.is_file():
                raise ValueError('Unresolved/outside source resource')
            paths.append(path)
    paths += list((ROOT / 'tools').glob('progressive_*.h'))
    paths += list((ROOT / 'tools').glob('progressive_*.cpp'))
    paths += [ROOT / 'LICENSE.txt']
    buffer = io.BytesIO()
    with gzip.GzipFile(filename='', fileobj=buffer, mode='wb', mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode='w|') as tar:
            for path in sorted(set(paths)):
                data = path.read_bytes(); item = tarfile.TarInfo(str(path.relative_to(ROOT)))
                item.size = len(data); item.mode = 0o644; item.mtime = 0
                tar.addfile(item, io.BytesIO(data))
    return buffer.getvalue(), len(set(paths))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--player-directory', type=Path, required=True)
    parser.add_argument('--corpus', type=Path, required=True)
    parser.add_argument('--validation', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    player = args.player_directory.resolve(); corpus = args.corpus.resolve()
    files = {}; executable = set()
    def add(name, path):
        if name in files:
            raise ValueError('Duplicate package member: ' + name)
        files[name] = path.read_bytes()
    add('README.ru.md', HANDOFF / 'README-PRACTICAL.ru.md')
    add('HANDOFF-PRACTICAL.ru.md', HANDOFF / 'HANDOFF-PRACTICAL.ru.md')
    for name in ('test_practical_preview.py', 'test_publisher_recovery.py', 'make_test_corpus.py', 'verify_package.py', 'session-example.json'):
        add(name, HANDOFF / name)
    for name in CLIENT:
        add('client/' + name + '.py', ROOT / 'qt/tools' / (name + '.py'))
    add('client/practical_preview.py', HANDOFF / 'practical_preview.py')
    # The test imports the same publisher; keep one canonical client module.
    files['practical_preview.py'] = files['client/practical_preview.py']
    for name in BINARIES:
        add('player/' + name, player / name); executable.add('player/' + name)
    translations = player / 'translations'
    if translations.is_dir():
        for path in sorted(translations.glob('*.qm')):
            add('player/translations/' + path.name, path)
    add('LICENSE.txt', ROOT / 'LICENSE.txt')
    catalog = json.loads((corpus / 'corpus.json').read_text())
    if {r['id'] for r in catalog['rows']} != {'youtube-h264', 'youtube-av1', 'rutube', 'vk'}:
        raise ValueError('Expected exactly four distributable short profiles')
    for row in catalog['rows']:
        if not row['provenance'].startswith('generated '):
            raise ValueError('Only original generated media may be packaged')
        for item in row['files']:
            path = Path(item['path'])
            if path.is_absolute() or '..' in path.parts:
                raise ValueError('Corpus must use relative paths')
            raw = (corpus / path).read_bytes()
            if len(raw) != item['length'] or hashlib.sha256(raw).hexdigest() != item['sha256']:
                raise ValueError('Corpus mismatch')
            files['fixtures/' + str(path)] = raw
    add('fixtures/corpus.json', corpus / 'corpus.json')
    sources, source_count = source_snapshot()
    files['source/foxicmp-linux-source.tar.gz'] = sources
    dependencies = subprocess.run(['ldd', str(player / 'foxicmp-qt')], capture_output=True, text=True, timeout=10)
    if dependencies.returncode or 'not found' in dependencies.stdout:
        raise RuntimeError('Player dependencies unavailable on build host')
    files['dependencies.txt'] = dependencies.stdout.encode()
    qualification = 'DRAFT-NOT-QUALIFIED'
    if args.validation:
        summary = json.loads((args.validation / 'LinuxPreviewValidation.json').read_text())
        if summary.get('result') != 'PASS' or summary.get('harvesterE2E') != 'EXTERNAL-NOT-TESTED':
            raise ValueError('A final player-only PASS report is required')
        for path in sorted(args.validation.glob('*')):
            if path.is_file() and path.suffix in ('.json', '.md', '.xml'):
                add('validation/' + path.name, path)
        qualification = 'PLAYER-READY-HARVESTER-E2E-EXTERNAL'
    manifest = dict(package='foxicmp-harvester-practical-linux', packageVersion=2,
        date='2026-11-23', platform='linux-x86_64', sessionSchema=2, readerLeaseProtocol=1,
        sourceCommit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        sourceDirty=bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT)),
        sourceSnapshotFiles=source_count, sharedLibrariesBundled=False,
        pythonMinimum='3.11', testedSystem=dict(system=platform.system(),machine=platform.machine(),libc=platform.libc_ver()),
        qualification=qualification, harvesterChanged=False,
        profiles=['separate-fmp4-h264-aac-lc','separate-fmp4-av1-aac-lc',
                  'indexed-mp4-h264-aac-lc','growing-mpegts-h264-aac-lc'],
        exclusions=['WebM integration','Windows Harvester','live/DRM','all-container acceptance'],
        files={name: hashlib.sha256(data).hexdigest() for name, data in sorted(files.items())})
    files['MANIFEST.json'] = (json.dumps(manifest, indent=2) + '\n').encode()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(args.output, 'x') as archive:
        for name, raw in sorted(files.items()):
            info = ZipInfo(name); info.compress_type = ZIP_DEFLATED
            info.external_attr = ((0o100755 if name in executable else 0o100644) << 16)
            archive.writestr(info, raw)
    print(json.dumps(dict(result='PASS', archive=str(args.output.resolve()), bytes=args.output.stat().st_size,
                         sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
                         files=len(files), qualification=qualification), indent=2))


if __name__ == '__main__':
    main()
