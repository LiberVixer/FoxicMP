#!/usr/bin/env python3
"""Drop real API replies after acceptance; verify publisher identity/release recovery."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import traceback
import wave
from test_practical_preview import Writer, ProgressiveClient, require, save, sha, active_playing


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--player', type=Path, required=True)
    p.add_argument('--corpus', type=Path, required=True)
    p.add_argument('--report', type=Path, required=True)
    a = p.parse_args(); a.report.mkdir(parents=True, exist_ok=True)
    result = dict(result='FAIL', actualPlayer=True, networkRequests=0, scenarios=[])
    proc = None; writer = None; endpoint = None
    with tempfile.TemporaryDirectory(prefix='fxrecovery-') as temporary:
        root = Path(temporary); root.chmod(0o700); profile = root / 'p'; profile.mkdir(mode=0o700)
        (profile / 'FoxicMPQt.ini').write_text('[profile]\nversion=1\n[integration]\nprompted=true\ncheckOnStartup=false\n[input]\nmpris=false\n[audio]\nmute=true\nvolume=0\n[playback]\nhardwareDecoding=false\n[video]\noutput=software\n')
        client = ProgressiveClient(str(a.player), str(profile)); original = client.request
        endpoint = Path(client.endpoint)
        with (a.report / 'player.log').open('wb') as log:
            try:
                proc = subprocess.Popen([client.player, '--profile', str(profile), '--no-activate'],
                    stdin=subprocess.DEVNULL, stdout=log, stderr=log)
                for _ in range(100):
                    require(proc.poll() is None, 'Owned player exited at startup')
                    try:
                        cap = original(dict(version=1, action='capabilities'), timeout=.5)
                    except (OSError, RuntimeError):
                        time.sleep(.1); continue
                    require(cap['pid'] == proc.pid, 'Unexpected API owner'); break
                else:
                    raise RuntimeError('API not available')
                corpus = a.corpus.resolve(); catalog = json.loads((corpus / 'corpus.json').read_text())
                row = next(r for r in catalog['rows'] if r['id'] == 'youtube-h264')
                writer = Writer(client, root / 'data', row, corpus)
                def drop_once(action):
                    dropped = []
                    def request(message, *args, **kwargs):
                        response = original(message, *args, **kwargs)
                        if message.get('action') == action and not dropped:
                            dropped.append(response)
                            raise TimeoutError('Deliberately lost accepted reply')
                        return response
                    client.request = request
                    return dropped
                def live_ids():
                    return {r['readerId'] for r in client.readers(writer.model['sessionId'], 1) if not r['released']}
                for action, seconds, state in [('start', 14, 'downloading'), ('update', 38, 'downloading'), ('error', None, 'failed')]:
                    dropped = drop_once(action)
                    try:
                        try:
                            writer.publish(seconds, state)
                        except TimeoutError:
                            pass
                        else:
                            raise RuntimeError('Reply was not dropped')
                    finally:
                        client.request = original
                    require(len(dropped) == 1 and writer.preview.pending is not None, 'Missing uncertain publication')
                    draft = copy.deepcopy(writer.model)
                    if state == 'downloading':
                        before = live_ids(); require(before, 'No actual reader after accepted command')
                        changed = copy.deepcopy(draft); changed['revision'] = str(int(draft['revision']) + 1)
                        try:
                            writer.preview.publish(changed)
                        except RuntimeError as error:
                            require('uncertain' in str(error), 'Wrong uncertain-revision rejection')
                        else:
                            raise RuntimeError('Uncertain revision was silently superseded')
                        reply = writer.preview.publish(draft)
                        require(before == live_ids(), 'Retry allocated another reader')
                        require(reply['revision'] == draft['revision'], 'Recovered wrong revision')
                        writer.until(active_playing, 'A/V after lost reply')
                        result['scenarios'].append(dict(action=action, sameReaders=True, revision=reply['revision']))
                    else:
                        receipt = writer.preview.publish(draft)
                        require(receipt.get('released') and receipt.get('reader', {}).get('filesClosed'), 'Uncertain error did not recover release')
                        result['scenarios'].append(dict(action=action, released=True, receipt=receipt))
                require(writer.check_sources(), 'Source media changed')
                silence = root / 'exit.wav'
                with wave.open(str(silence), 'wb') as out:
                    out.setnchannels(1); out.setsampwidth(2); out.setframerate(8000); out.writeframes(b'\0\0' * 800)
                end = subprocess.run([client.player, '--profile', str(profile), '--reuse-instance', '--no-activate', '--after', 'exit', str(silence)], capture_output=True, timeout=10)
                require(end.returncode == 0, 'Exit command failed')
                result['normalPlayerExitCode'] = proc.wait(timeout=20)
                require(result['normalPlayerExitCode'] == 0, 'Player exited abnormally')
                result.update(result='PASS', playerSha256=sha(a.player), sourceUnchanged=True)
            except BaseException:
                result['traceback'] = traceback.format_exc()
                raise
            finally:
                client.request = original
                if writer is not None:
                    try:
                        writer.preview.close(timeout=8)
                    except (OSError, RuntimeError):
                        pass
                if proc is not None and proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill(); proc.wait(timeout=5)
                    result['failureCleanupExitCode'] = proc.returncode
                if endpoint is not None:
                    for path in (endpoint, Path(str(endpoint) + '.lock'), Path(str(endpoint).removesuffix('.progressive')), Path(str(endpoint).removesuffix('.progressive') + '.lock')):
                        path.unlink(missing_ok=True)
                    registry = Path(str(endpoint) + '.readers')
                    if registry.exists():shutil.rmtree(registry)
                save(a.report / 'result.json', result)


if __name__ == '__main__':
    main()
