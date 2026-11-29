#!/usr/bin/python3
"""Materialize the .deb payload as a writable portable application for this user."""
import fcntl
import os
from pathlib import Path
import shutil
import sys
import tempfile

# Installed as /usr/bin/foxiqmp-qt. Relative discovery also permits testing a
# fully extracted .deb without writing to the system's /usr or installing it.
PAYLOAD = Path(__file__).resolve().parents[1] / 'lib/foxiqmp-qt'

def stage_payload(source, destination):
    """Replace shipped files atomically; never remove or copy user profiles."""
    destination.mkdir(parents=True, exist_ok=True)
    stamp = (source / '.payload-id').read_bytes()
    with (destination / '.package-update.lock').open('a+b') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        marker = destination / '.payload-id'
        same_payload = marker.is_file() and marker.read_bytes() == stamp
        files = [p for p in source.rglob('*') if p.is_file() and p != source / '.payload-id']
        if any(p.name == 'FoxicMPQt.ini' for p in files):
            raise RuntimeError('A Debian payload must not contain a personal profile')
        if same_payload:
            files = [p for p in files if not (destination / p.relative_to(source)).is_file()]
            if not files:
                return
        # Publish dependencies/helpers before the new capability-bearing EXE.
        # Existing viewers keep their old inode; no process is stopped here.
        for original in sorted(files, key=lambda p: (p == source/'foxicmp-qt', p.as_posix())):
            relative = original.relative_to(source)
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            fd, temp = tempfile.mkstemp(prefix='.package-', dir=target.parent)
            try:
                with os.fdopen(fd, 'wb') as stream, original.open('rb') as reader:
                    shutil.copyfileobj(reader, stream)
                os.chmod(temp, original.stat().st_mode & 0o777)
                os.replace(temp, target)
            finally:
                Path(temp).unlink(missing_ok=True)
        fd, temp = tempfile.mkstemp(prefix='.package-', dir=destination)
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(stamp)
            os.replace(temp, marker)
        finally:
            Path(temp).unlink(missing_ok=True)


def main():
    home = Path.home()
    destination = home / '.local/opt/FoxiqMP-qt'
    stage_payload(PAYLOAD, destination)
    executable = destination / 'foxicmp-qt'
    os.execv(str(executable), [str(executable), *sys.argv[1:]])

if __name__ == '__main__':
    main()
