#!/usr/bin/env python3
"""Validate bounded packet decoder adapter evidence without granting continuous acceptance."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def validate(r):
    assert r['workId'] == 'P02.C148.02' and r['result'] == 'PASS'
    assert r['productionChanged'] and r['decoderAdaptersConnected']
    assert not any(r[k] for k in ('harvesterChanged', 'newWorkIds',
        'newNamedPlaybackProfiles', 'expandedMatrixAccepted', 'genericContinuousPlayback'))
    assert set(r['editions']) == {'linux-qt', 'windows-qt', 'windows-classic'}
    ids = {'mp4', 'fmp4', 'm4a', 'mov', 'mp4-opus', 'mov-alac', 'webm',
           'matroska', 'mpegts', 'adts', 'mp3', 'ogg', 'flac', 'wav', 'rf64',
           'ac3', 'eac3', 'avi', 'flv', 'partial'}
    video = {'mp4', 'fmp4', 'mov', 'mp4-opus', 'webm', 'matroska', 'mpegts', 'avi', 'flv', 'partial'}
    for edition, v in r['editions'].items():
        assert v['result'] == 'PASS' and v['nativeExitCode'] == 0
        assert v['fullInputs'] == 19 and v['partialInputs'] == 1
        cap = v['capabilities']
        assert cap['decoderConnected'] and cap['playbackSupported'] and cap['boundedClip']
        assert not cap['continuousPlayback'] and cap['maxOutputBytes'] == 67108864
        assert set(cap['decoderContainers']) == {'mp4', 'matroska', 'mp3'}
        assert len(v['rows']) == 20 and {row['id'] for row in v['rows']} == ids
        for row in v['rows']:
            incomplete = row['id'] == 'partial'
            assert row['sourcePhysicallyIncomplete'] == incomplete
            p = row['prepared']
            assert p['mode'] == 'packet-copy-v1' and not p['transcoded']
            assert p['container'] in cap['decoderContainers'] and 0 < int(p['bytes']) <= 67108864
            assert len(p['sha256']) == 64 and p['sourceEof'] != incomplete
            playing, paused, resumed, closed = [row[k] for k in ('playing', 'paused', 'resumed', 'closed')]
            for state in (playing, paused, resumed, closed):
                assert state['ok'] and state['mode'] == 'prepared-packet-copy'
                assert state['boundedClip'] and not state['continuousPlayback']
                assert state['sourceComplete'] != incomplete and int(state['decoderBytesRead']) > 0
            assert playing['state'] == resumed['state'] == 'playing'
            assert playing['positionSeconds'] >= .25 and resumed['positionSeconds'] > .65
            assert paused['state'] == 'paused'
            assert abs(paused['positionSeconds'] - playing['positionSeconds']) < .15
            assert closed['state'] == 'closed' and closed['readerCount'] == 0 and closed['released']
            if edition == 'windows-classic':
                assert playing['decodedAudioLinks'] > 0
                assert (playing['decodedVideoLinks'] > 0) == (row['id'] in video)
            else:
                assert playing['audioCodec'] and bool(playing['videoCodec']) == (row['id'] in video)
    assert set(r['nativeDecodeReference']) == {'linux', 'windows'}
    for v in r['nativeDecodeReference'].values():
        assert v['exitCode'] == 0 and v['inputs'] == 19 and v['videoInputs'] == 9
        assert len(v['rows']) == 19 and {row['id'] for row in v['rows']} == ids - {'partial'}
        assert v['videoFrames'] == 1800 and v['pcmBytes'] > 0
        for row in v['rows']:
            assert row['pcmExact'] and row['pcmBytes'] > 0
            if row['id'] in video:
                assert row['videoFramesExact'] and row['videoFrames'] > 0
    assert set(r['qtHostDecode']) == {'linux-qt', 'windows-qt'}
    for v in r['qtHostDecode'].values():
        assert v['exitCode'] == 0 and v['changingDecodedFrames'] and v['decodedAudioClocks']
        assert v['uiTicks'] > 0
    t = r['tests']
    assert t['linuxCtestExitCode'] == t['windowsDriverExitCode'] == 0
    assert t['linuxCtestCases'] == 9 and len(t['windowsProcesses']) == 6
    assert all(v['exitCode'] == 0 and v['proofRoute'] for v in t['windowsProcesses'])
    assert t['windowsLegacyPreviewInputs'] == 4 and t['windowsLegacyPreviewExitCode'] == 0
    assert t['windowsTaskCleanup']['exitCode'] == 0
    assert t['installedLinuxInputs'] == 20 and t['installedLinuxCtestExitCode'] == t['installedLinuxNativeExitCode'] == 0
    i = r['installation']
    assert i['result'] == 'PASS' and i['profileUnchanged'] and not i['viewingInterrupted']
    assert i['protectedFiles'] == 726 and i['versionExitCode'] == 0
    assert {v['path'] for v in i['changed']} == {'foxicmp-qt', 'foxicmp-demux-worker', 'foxicmp-remux-stream-worker'}
    p = r['preservation']
    assert all(p[k] for k in ('lastSuccessfulAllInstalledFilesUnchanged',
                             'protectedProgramsAndSettingsUnchanged', 'registryUnchanged'))
    attempts = r['originalAttempts']
    assert not attempts[0]['accepted'] and attempts[0]['processExitCode'] == 0
    assert attempts[1]['qtTestExitCode'] == 1 and attempts[1]['driverExitCode'] == 2
    assert attempts[2]['nativeLaunchExitCode'] == 3221226505 and attempts[3]['driverExitCode'] == 1
    for item in r['sources']:
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256'], item['path']
    assert r['nextWorkId'] == 'P02.C148.03'
    return dict(result='PASS', editions=3, fullInputsPerEdition=19, partialInputsPerEdition=1,
                decoderAdaptersConnected=True, genericContinuousPlayback=False, harvesterChanged=False)


if __name__ == '__main__':
    print(json.dumps(validate(json.loads((ROOT / 'docs/ProgressivePacketDecoderAdaptersValidation-2026-11-22.json').read_text())), indent=2))
