#!/usr/bin/env python3
"""Verify bounded production-demux evidence; do not grant decoder/media acceptance."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def validate(r):
    assert r['workId'] == 'P02.C148.01' and r['result'] == 'PASS'
    assert r['productionChanged'] and not any(r[k] for k in
        ['harvesterChanged', 'newWorkIds', 'newPlaybackProfiles', 'decoderConnected', 'mediaMatrixAcceptance'])
    hints = {'mp4', 'fmp4', 'm4a', 'mov', 'webm', 'matroska', 'mpegts',
             'adts', 'mp3', 'ogg', 'flac', 'wav', 'rf64', 'ac3', 'eac3', 'avi', 'flv'}
    assert set(r['formatHints']) == hints
    ids = hints | {'mp4-opus', 'mov-alac'}
    assert set(r['editions']) == {'linux-qt', 'windows-qt', 'windows-classic'}
    for result in r['editions'].values():
        assert result['result'] == 'PASS' and result['nativeExitCode'] == 0
        assert not result['playbackTested'] and result['cancelSeconds'] < 2
        cap = result['capabilities']
        assert cap['productionDemux'] and not cap['decoderConnected'] and not cap['playbackSupported']
        assert cap['maxPackets'] == 50000 and cap['maxOutputBytes'] == 67108864
        assert set(cap['formatHints']) == hints
        rows = result['rows']
        assert len(rows) == len(ids) and {row['id'] for row in rows} == ids
        for row in rows:
            assert row['code'] == 'data' and row['mode'] == 'packet-demux-v1'
            assert row['packets'] > 0 and row['demuxEof'] and row['retained']
            assert not row['analysisOnly'] and not row['playbackSupported']
            assert len(row['packetPayloadSha256']) == 64
        assert len(result['checks']) == 7
    assert set(r['nativePacketProof']) == {'linux', 'windows-mingw'}
    for result in r['nativePacketProof'].values():
        assert result['exitCode'] == 0 and len(result['rows']) == 19
        assert result['totalPackets'] == sum(row['exactPacketProof']['packets'] for row in result['rows'])
        assert result['skipDiscardSideDataChecks'] > 0
        assert result['unknownDurations'] == sum(row['exactPacketProof']['unknownDurations'] for row in result['rows'])
    t = r['tests']
    assert t['linuxCtestExitCode'] == t['windowsDriverExitCode'] == t['installedLinuxCtestExitCode'] == 0
    assert t['linuxCtestCases'] == 7 and len(t['windowsProcesses']) == 3
    assert all(row['exitCode'] == 0 for row in t['windowsProcesses'])
    assert t['windowsTaskCleanup']['exitCode'] == 0
    assert r['preservation']['windowsInstalledTreesUnchanged'] and r['preservation']['windowsRegistryUnchanged']
    i = r['installation']
    assert i['result'] == 'PASS' and i['profileUnchanged'] and not i['viewingInterrupted']
    assert i['protectedFiles'] == 727 and i['versionExitCode'] == 0
    assert {v['path'] for v in i['changed']} == {'foxicmp-qt', 'foxicmp-demux-worker'}
    assert [v['exitCode'] for v in r['originalAttempts']] == [1, 2, 8, 1]
    assert r['nextWorkId'] == 'P02.C148.02'
    return dict(result='PASS', editions=3, inputsPerEdition=19,
                nativePacketCounts={k: v['totalPackets'] for k, v in r['nativePacketProof'].items()},
                decoderConnected=False, mediaMatrixAcceptance=False, harvesterChanged=False)


if __name__ == '__main__':
    print(json.dumps(validate(json.loads((ROOT / 'docs/ProgressivePacketDemuxValidation-2026-11-22.json').read_text())), indent=2))
