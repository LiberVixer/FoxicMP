#!/usr/bin/env python3
"""Check bounded Linux release evidence; keep Harvester and global matrix separate."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def validate(r):
    assert r['result'] == 'PASS' and not r['harvesterChanged']
    assert r['harvesterE2E'] == 'EXTERNAL-NOT-TESTED'
    assert not any(r[k] for k in ('windowsTested', 'liveTested', 'physicalAvMeasured', 'expandedMatrixAccepted', 'newNamedPlaybackProfiles'))
    p = r['packageProfiles']
    assert p['result'] == 'PASS' and p['inputs'] == 4 and p['nativeExitCode'] == 0
    assert {x['id'] for x in p['rows']} == {'youtube-h264', 'youtube-av1', 'rutube', 'vk'}
    for row in p['rows']:
        assert row['sourceUnchanged'] and row['incompleteProgress']['positionSeconds'] >= 20
        assert not row['incompleteProgress']['complete'] and row['playing']['confirmedByteSeek']
        assert row['manualPause']['state'] == 'paused' and row['resumed']['state'] == 'playing'
        assert row['backwardSeek']['positionSeconds'] < 5 and row['finished']['state'] == 'finished'
        assert row['release']['receipt']['released'] and row['release']['receipt']['reader']['filesClosed']
    srt = next(x for x in p['rows'] if x['id'] == 'youtube-h264')['incompleteProgress']
    subs = {x['id']: x for x in srt['subtitleTracks']}
    assert subs['captions']['ready'] and subs['captions']['loaded'] and not subs['bad-captions']['ready']
    assert len(srt['appliedMetadata']['chapters']) == 2
    assert r['originalSourceReplay']['inputs'] == 2 and r['originalSourceReplay']['nativeExitCode'] == 0
    assert r['originalSourceReplay']['networkDownloads'] == 0
    assert r['qtHost']['nativeExitCode'] == 0 and r['qtHost']['decodedFramesAndAudioAssertions']
    recovery = r['publisherRecovery']
    assert recovery['nativeExitCode'] == 0 and {v['action'] for v in recovery['scenarios']} == {'start', 'update', 'error'}
    assert r['lifecycle']['cycles'] == 20 and r['lifecycle']['sameMainPid']
    s = r['soak']
    assert s['elapsedSeconds'] >= 1800 and s['playingSeconds'] >= 1800 and s['samples'] >= 900 and s['maxObserverGapSeconds'] <= 2
    assert s['singleReader'] and not s['sourceComplete'] and s['nativeExitCode'] == 0
    assert s['backwardToStart']['positionSeconds'] < 5
    assert s['backwardToStart']['readerId'] == s['release']['receipt']['readerId']
    assert {v['release']['receipt']['reader']['pid'] for v in r['lifecycle']['rows']} == {s['sameMainPid']}
    assert all(s['growthBytes'][k] <= limit for k, limit in s['growthBudgets'].items())
    assert s['peak']['rssBytes'] <= 1024**3 and s['peak']['privateBytes'] <= 1024**3
    assert s['peak']['threads'] <= 128 and s['peak']['handles'] <= 256 and s['lastMinuteAverageCores'] <= 2
    assert r['resourceAndIpc']['maxReleaseSeconds'] <= 2 and s['maxWireBytes'] < 65536
    i = r['installation'];assert i['result'] == 'PASS' and i['profileUnchanged'] and i['workersUnchanged'] and not i['viewingInterrupted']
    assert i['updated'] == ['foxicmp-qt'] and i['versionExitCode'] == 0 and i['afterSha256'] == r['playerSha256']
    assert r['integrity']['nativeExitCode'] == 0 and len(r['integrity']['checks']) == 10
    for item in r['sources']:
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256'], item['path']
    assert r['originalAttempts'] and all(not x['accepted'] for x in r['originalAttempts'])
    return dict(result='PASS', scope='linux-four-route-player-only', profiles=4, longProgressiveSeconds=s['elapsedSeconds'],
                sourcePreserved=True, harvesterChanged=False, harvesterE2E='EXTERNAL-NOT-TESTED')


if __name__ == '__main__':
    print(json.dumps(validate(json.loads((ROOT / 'docs/ProgressivePracticalLinuxValidation-2026-11-23.json').read_text())), indent=2))
