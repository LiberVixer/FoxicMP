"""Packet preparation in a genuine player, isolated from installed profiles."""
import argparse
import json
from pathlib import Path
import subprocess
import time
import traceback
import uuid
import tempfile
import shutil

from progressive_packet_demux_conformance import exercise
from progressive_player_crash_recovery import Peer


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--edition', choices=['qt', 'classic'], required=True)
    p.add_argument('--player', type=Path, required=True)
    p.add_argument('--reader-runner', type=Path, required=True)
    p.add_argument('--corpus', type=Path, required=True)
    p.add_argument('--report-directory', type=Path, required=True)
    args = p.parse_args()
    directory = args.report_directory.resolve(); directory.mkdir(parents=True, exist_ok=True)
    session = Path(tempfile.mkdtemp(prefix='foxicmp-packet-'))
    peer = Peer(args.edition, args.player, session / 'profile', session, args.reader_runner)
    result = dict(result='FAIL', edition=args.edition)
    try:
        caps = peer.launch()
        c = peer.client.request(dict(version=1, action='resourceProbe', capabilities='packet-demux-v1'))
        assert c['productionDemux'] and not c['decoderConnected'] and not c['playbackSupported'], c
        result = exercise(args.corpus, client=peer.client)
        result['capabilities'] = c
        if args.edition == 'qt':
            child = subprocess.run([peer.player, '--profile', str(peer.profile), '--reuse-instance',
                '--no-activate', '--after', 'exit', str((args.corpus / 'wav.wav').resolve())],
                capture_output=True, timeout=10)
            result['exitCommandExitCode'] = child.returncode
            assert child.returncode == 0, child.stderr
        else:
            from windows.progressive_family_test import post_command
            post_command(peer.process.pid, 0)
        result['nativeExitCode'] = peer.process.wait(timeout=25)
        assert result['nativeExitCode'] == 0, result
        result['cleanup'] = peer.cleanup()
        shutil.copytree(session, directory / ('session-' + uuid.uuid4().hex))
        shutil.rmtree(session)
    except BaseException:
        result['result'] = 'FAIL'; result['traceback'] = traceback.format_exc()
        if peer.process is not None and peer.process.poll() is None:
            peer.process.kill(); peer.process.wait(timeout=5)
            result['failureCleanupExitCode'] = peer.process.returncode
        raise
    finally:
        (directory / 'result.json').write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
