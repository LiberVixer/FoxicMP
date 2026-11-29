#!/usr/bin/env python3
"""Verify the unpacked private handoff; no GUI, installation, download or settings writes."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import os


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=Path(__file__).resolve().parent)
    a = p.parse_args(); root = a.root.resolve()
    manifest = json.loads((root / 'MANIFEST.json').read_text())
    for name, digest in manifest['files'].items():
        relative = Path(name)
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError('Unsafe package path')
        path = root / relative
        if path.is_symlink() or not path.is_file():
            raise ValueError('Missing or linked package member: ' + name)
        with path.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
                raise ValueError('Package digest mismatch: ' + name)
    binary = root / 'player/foxicmp-qt'
    dependencies = subprocess.run(['ldd', str(binary)], capture_output=True, text=True, timeout=10)
    if dependencies.returncode or 'not found' in dependencies.stdout + dependencies.stderr:
        raise RuntimeError('Required system libraries are missing; see dependencies.txt')
    with tempfile.TemporaryDirectory(prefix='fxdoctor-') as profile:
        proc = subprocess.run([str(binary), '--profile', profile, '--progressive-api-info'],
            capture_output=True, timeout=10, env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen'})
        if proc.returncode or len(proc.stdout) > 65536:
            raise RuntimeError('Player API discovery failed')
        capabilities = json.loads(proc.stdout)
        if 2 not in capabilities.get('playbackSchemaVersions', []) or capabilities.get('readerLeaseProtocol') != 1:
            raise RuntimeError('Required schema-2/reader protocol missing')
    print(json.dumps(dict(result='PASS', files=len(manifest['files']),
                         platform=manifest['platform'], playerSha256=manifest['files']['player/foxicmp-qt'],
                         guiStarted=False, settingsChanged=False), indent=2))


if __name__ == '__main__':
    main()
