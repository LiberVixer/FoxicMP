"""Smoke the shipped Qt executable's normal-file CLI and natural EOF exit."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--player', type=Path, required=True)
    parser.add_argument('--corpus', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    player, corpus = args.player.resolve(), args.corpus.resolve()
    report = args.report.resolve()
    report.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for index, name in enumerate(['Русский H264.mp4', 'multi-track.mkv']):
        source = corpus/name
        original = sha(source)
        with tempfile.TemporaryDirectory(prefix='foxicmp-completed-cli-') as directory:
            profile = Path(directory)
            (profile/'FoxicMPQt.ini').write_text(
                '[profile]\nversion=1\n[integration]\nprompted=true\ncheckOnStartup=false\n'
                '[input]\nmpris=false\n[audio]\nmute=true\nvolume=0\n'
                '[playback]\nhardwareDecoding=false\nrememberPosition=false\n'
                '[video]\noutput=software\n[ui]\nosd=false\n', encoding='utf-8')
            command = [str(player), '--profile', str(profile), '--new-instance',
                       '--no-activate', '--volume', '0', '--after', 'exit', str(source)]
            began = time.monotonic()
            with report.with_name(report.stem + '-%d.log' % index).open('wb') as log:
                process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log,
                                           stderr=subprocess.STDOUT, cwd=player.parent)
                try:
                    code = process.wait(timeout=25)
                    timed_out = False
                except subprocess.TimeoutExpired:
                    process.kill()
                    code = process.wait(timeout=10)
                    timed_out = True
            elapsed = time.monotonic() - began
            rows.append(dict(file=name, exitCode=code, timeout=timed_out, elapsedSeconds=elapsed,
                             sourceSha256=original, sourceUnchanged=sha(source) == original,
                             passed=code == 0 and not timed_out and elapsed >= 2 and sha(source) == original))
    result = dict(schema=1, playerSha256=sha(player), normalFile=True, progressiveApiUsed=False,
                  results=rows, result='PASS' if all(r['passed'] for r in rows) else 'FAIL',
                  limit='EOF-exit smoke complements the decoder/Window corpus test; not physical A/V evidence.')
    report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return int(result['result'] != 'PASS')


if __name__ == '__main__':
    raise SystemExit(main())
