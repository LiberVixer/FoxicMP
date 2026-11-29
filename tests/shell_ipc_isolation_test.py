"""Run independent real players on private profiles/copies; no downloader edits."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import uuid

from progressive_player_crash_recovery import Peer, wait, ApiError
from progressive_rf64_limits_fixture import geometry, header, pcm
from progressive_integrity import protect_snapshot
from progressive_v2 import V2PreviewSession


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qt-player', type=Path, required=True)
    parser.add_argument('--classic-player', type=Path)
    parser.add_argument('--reader-runner', type=Path, required=True)
    parser.add_argument('--exit-media', type=Path, required=True)
    parser.add_argument('--report-directory', type=Path, required=True)
    args = parser.parse_args()
    report = args.report_directory.resolve(); report.mkdir(parents=True, exist_ok=True)
    peers, previews, outcomes, events = [], [], [], []
    def event(name, **fields):
        events.append(dict(name=name, **fields))
        (report/'progress.json').write_text(json.dumps(events, indent=2), encoding='utf-8')
    def status(i):
        value = previews[i].heartbeat()
        assert value['ok'] and not value.get('error'), value
        return value
    def control(i, name):
        peer = peers[i]
        if peer.edition == 'qt':
            command = [peer.player, '--profile', str(peer.profile), '--command', name, '--no-activate']
            child = subprocess.run(command, capture_output=True, timeout=10)
            outcomes.append(dict(kind='qt-cli-'+name, peer=i, exitCode=child.returncode))
            assert child.returncode == 0, child.stderr
        else:
            from windows.progressive_family_test import post_command
            post_command(peer.process.pid, 888 if name == 'pause' else 887)
    def close_player(peer, index):
        if peer.process is None or peer.process.poll() is not None:
            return
        if peer.edition == 'qt':
            child = subprocess.run([peer.player, '--profile', str(peer.profile), '--reuse-instance',
                '--no-activate', '--after', 'exit', str(args.exit_media.resolve())], capture_output=True, timeout=10)
            outcomes.append(dict(kind='qt-cli-exit-file', peer=index, exitCode=child.returncode))
            assert child.returncode == 0, child.stderr
        else:
            from windows.progressive_family_test import post_command
            post_command(peer.process.pid, 0)
        code = peer.process.wait(timeout=20)
        outcomes.append(dict(kind='player-normal-exit', peer=index, exitCode=code))
        assert code == 0, code
    result = None
    temporary = None
    try:
        temporary = tempfile.TemporaryDirectory(prefix='foxicmp-shell-ipc-')
        root = Path(temporary.name)
        for edition in ['qt', 'qt'] + (['classic', 'classic'] if args.classic_player else []):
            index = len(peers); directory = root/('peer-'+str(index)); directory.mkdir()
            player = args.qt_player.resolve()
            if edition == 'classic':
                player = directory/args.classic_player.name
                shutil.copy2(args.classic_player.resolve(), player)
                for dll in args.classic_player.resolve().parent.glob('*.dll'):
                    shutil.copy2(dll, directory/dll.name)
                player.with_suffix('.ini').write_text('[Settings]\nContextMenuPrompted=1\nContextMenuEnabled=0\nMultipleInstances=1\n'
                    '[Audio]\nVolume=0\nAudioRenderer=Null Audio Renderer (Uncompressed)\n[Video]\nVideoRenderer=11\n', encoding='utf-16')
            peer = Peer(edition, player, directory/'profile' if edition == 'qt' else directory, directory, args.reader_runner.resolve())
            peers.append(peer); previews.append(None)
            info = peer.launch()
            event('launched', peer=index, edition=edition, pid=peer.process.pid, endpoint=peer.client.endpoint,
                  profile=peer.client.profile, executableSha256=sha(player), capabilityPid=info['pid'])
        assert len({p.process.pid for p in peers}) == len(peers)
        assert len({p.client.endpoint for p in peers}) == len(peers)
        assert len({str(p.profile) for p in peers}) == len(peers)
        source = root/'source'; source.mkdir(); g = geometry(16, 2, 48000, 40*48000)
        data = header(g)+pcm(g, 0, g['frames']*g['align']); path = source/'audio.part'; path.write_bytes(data)
        digest = sha(path)
        model = dict(schemaVersion=2, sessionId=uuid.uuid4().hex, generation='1', revision='1',
            writer=dict(instanceId=uuid.uuid4().hex, state='complete'),
            timeline=dict(timebase=dict(numerator=1, denominator=10000000), live=False, duration=str(g['duration']), timestampOffset='0'),
            resources=[dict(id='audio', name=path.name, length=str(len(data)), state='complete', ranges=[dict(offset='0', length=str(len(data)))])],
            tracks=[dict(id='main', kind='audio', required=True, codecHint='pcm-s16le', containerHint='rf64-pcm16',
                state='complete', initializationReady=True, source=dict(resourceId='audio'))])
        model = protect_snapshot(model, source)
        for i, peer in enumerate(peers):
            previews[i] = V2PreviewSession(peer.client, str(source), title='Private endpoint isolation')
            previews[i].publish(model)
            wait(lambda i=i: status(i) if status(i)['state']=='playing' and status(i).get('positionSeconds',0)>.15 else None, 'independent decoder '+str(i), 20)
        event('independent-playback', states=[status(i) for i in range(len(peers))])
        readers = [p.reader_id for p in previews]
        assert len(set(readers)) == len(readers)
        rejected = []
        for i, peer in enumerate(peers):
            for j, reader in enumerate(readers):
                if i == j: continue
                try: peer.client.reader_status(reader)
                except ApiError as error:
                    assert error.code == 'unknown_reader', error.reply
                    rejected.append(dict(caller=i, owner=j, code=error.code))
                else: raise AssertionError('Another profile reader was accepted')
        event('cross-reader-queries-rejected', rows=rejected)
        for index in [0] + ([2] if args.classic_player else []):
            control(index, 'pause')
            wait(lambda: status(index)['state']=='paused', 'targeted pause')
            first = [status(i).get('positionSeconds',0) for i in range(len(peers))]
            time.sleep(.25)
            second = [status(i) for i in range(len(peers))]
            for i, value in enumerate(second):
                if i == index: assert value['state']=='paused' and abs(value.get('positionSeconds',0)-first[i])<.08, value
                else: assert value['state']=='playing' and value.get('positionSeconds',0)>first[i], value
            event('pause-isolated', peer=index, states=second)
            control(index, 'play')
            wait(lambda: status(index)['state']=='playing', 'targeted resume')
        for i in range(len(peers)):
            receipt = previews[i].close(timeout=10); previews[i] = None
            assert receipt['released'], receipt
            close_player(peers[i], i)
            # One edition may exit while all surviving endpoints/readers keep working.
            for j in range(i+1, len(peers)):
                value = status(j); assert value['state']=='playing', value
                assert peers[j].client.request(dict(version=1, action='capabilities'))['pid'] == peers[j].process.pid
            event('exit-isolated', peer=i, released=receipt['released'])
        assert sha(path) == digest
        result = dict(result='PASS', editions=['windows-qt','windows-classic'] if args.classic_player else ['linux-qt'],
            simultaneousPlayers=len(peers), distinctEndpoints=len(peers), independentReaders=len(readers),
            crossReaderRejections=rejected, normalProcessReceipts=outcomes, events=events, sourceUnchanged=True)
    except BaseException:
        result = dict(result='FAIL', error=traceback.format_exc(), normalProcessReceipts=outcomes, events=events)
    finally:
        for peer in peers:
            if peer.process is not None and peer.process.poll() is None:
                peer.process.kill(); peer.process.wait()
                result.setdefault('failureCleanup', []).append(dict(pid=peer.process.pid, exitCode=peer.process.returncode))
            try: peer.cleanup()
            except BaseException: result.setdefault('cleanupErrors', []).append(traceback.format_exc())
        if temporary is not None:
            temporary.cleanup()
        (report/'report.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    return int(result['result'] != 'PASS' or bool(result.get('cleanupErrors')))


if __name__ == '__main__':
    raise SystemExit(main())
