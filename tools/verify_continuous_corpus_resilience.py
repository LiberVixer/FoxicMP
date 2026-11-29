#!/usr/bin/env python3
"""Check attributed P15.C146.01 runtime evidence, without starting any player."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = 'docs/ProgressiveContinuousCorpusResilienceValidation-2026-11-22.json'
SCENARIOS = {'waiting-resume-manual-pause', 'explicit-reopen-old-events',
             'replace-and-stale-controls', 'required-track', 'resource', 'worker-exit'}


def require(value, message):
    if not value:
        raise ValueError(message)


def released(value):
    require(value['release']['released'] and value['release']['sourceFilesClosed'],
            'Release without real filesClosed')
    require(value['readers'] and all(r['released'] and r['filesClosed']
            for r in value['readers']), 'Missing actual reader receipts')
    require(value['originalWriterBytesUnchanged'], 'Writer inputs changed')


def verify(report):
    require(report['workId'] == 'P15.C146.01' and report['result'] == 'PASS', 'Wrong scope/result')
    require(not report['harvesterChanged'] and not report['physicalAvMeasured'] and
            not report['expandedMediaMatrixAccepted'], 'Unproven expansion of acceptance')
    require(len(report['modeIds']) == len(set(report['modeIds'])) == 29, 'Mode coverage changed')
    require(set(report['editions']) == {'linux-qt', 'windows-qt', 'windows-classic'},
            'Three independent editions required')
    total = 0
    for edition, data in report['editions'].items():
        require(len(data['profiles']) == 29 and data['caseLevelExitCodesPreserved'],
                'Incomplete/unattributed edition: ' + edition)
        if edition == 'linux-qt':
            require(data['nativeExitCode'] == 0, 'Linux CTest failed')
        else:
            require(data['nativeExitCode'] is None and report['windowsSuiteRuns'],
                    'Do not relabel a combined Windows driver as a per-edition native exit')
        require({p['mode'] for p in data['profiles']} == set(report['modeIds']),
                'Missing or duplicate profile: ' + edition)
        for profile in data['profiles']:
            require(profile['nativeExitCode'] == 0 and profile['result']['result'] == 'PASS',
                    'Failed native case: ' + profile['mode'])
            result = profile['result']
            require(result['playerSha256'] == [data['playerSha256']]*2 and
                    result['workerSha256'] == [data['workerSha256']]*2,
                    'Evidence belongs to another executable/worker')
            require(profile['runtimeIdentity']['playerSha256'] == result['playerSha256'] and
                    profile['runtimeIdentity']['workerSha256'] == result['workerSha256'] and
                    profile['runtimeIdentity']['testSourceSha256'] == result['testSourceSha256'] and
                    profile['runtimeIdentity']['os'] == ('posix' if edition == 'linux-qt' else 'nt'),
                    'Start/end image identity differs')
            rows = result['rows']
            require(result['count'] == len(rows) == 6 and
                    {r['scenario'] for r in rows} == SCENARIOS and
                    all(r['result'] == 'PASS' and r['mode'] == profile['mode'] for r in rows),
                    'Missing lifecycle scenario')
            by = {r['scenario']: r for r in rows}
            wait = by['waiting-resume-manual-pause']
            require(not wait['initial']['playbackReady'] and not wait['initial']['outputComplete']
                    and int(wait['initial']['maximumReadEnd']) <= 4, 'Partial header not waiting')
            require(wait['stalled']['state'] == 'buffering' and
                    not wait['stalled']['outputComplete'] and wait['waitSeconds'] >= 1,
                    'No real tail starvation observation')
            require(wait['resumed']['state'] == 'playing' and
                    wait['resumed']['readerIds'] == wait['stalled']['readerIds'] and
                    0 <= wait['resumeSeconds'] < 2, 'Resume changed reader or exceeded bound')
            require(wait['pause']['state'] == 'paused' and wait['complete']['outputComplete'],
                    'Complete discarded manual pause')
            released(wait['release'])
            rearm = by['explicit-reopen-old-events']
            require(all(rearm[k] for k in ['sameSessionDirectory','sameSessionGenerationWriter',
                    'sameSourceFileIdentity','writerAppendedAfterReaderClose']), 'Not the same download')
            for key in ['sessionId', 'generation', 'writerInstanceId']:
                require(rearm['before'][key] == rearm['playback'][key], 'Writer identity changed')
            require(rearm['before']['playbackId'] != rearm['playback']['playbackId'] and
                    not set(rearm['before']['readerIds']) & set(rearm['playback']['readerIds']),
                    'Reopen reused the retired reader')
            lost = rearm['lostReplyRecoveryAndIdempotentReplays']
            require(len(lost) == 2 and {r['message']['action'] for r in lost} ==
                    {'continuousRemuxStart','continuousRemuxPlay'} and
                    all(r['reply']['ok'] for r in lost), 'No accepted lost-reply/recovery proof')
            released(rearm['previousRelease']); released(rearm['release'])
            replacement = by['replace-and-stale-controls']
            require(replacement['replacement']['active'] and
                    replacement['replacement']['state'] == 'playing' and
                    replacement['terminal']['released'], 'Replacement stopped or old reader remained')
            released(replacement['oldRelease'])
            require(replacement['newRelease'] and all(r['released'] and r['filesClosed']
                    for r in replacement['newRelease']), 'Replacement files still open')
            for name, reason in [('required-track','writer-failed'),('resource','resource-failed'),
                                 ('worker-exit','backend-worker-exited')]:
                failure = by[name]
                require(failure['terminal']['errorCode'] == reason and
                        not failure['terminal']['outputComplete'] and
                        failure['decoderTerminal']['state'] == 'error' and
                        failure['decoderTerminal']['decoderReaders'] == 0,
                        'Failure hidden as EOF/another reason: ' + name)
                released(failure['release'])
            for history in result['processHistory']:
                require(history and all(h['reason'] == 'cleanup-owned-idle-process' and
                        h['exitCode'] == (-9 if edition == 'linux-qt' else 1) for h in history),
                        'Unexpected player exit or unrecorded cleanup')
            total += len(rows)
    require(total == report['counts']['runtimeScenarios'] == 522, 'Wrong aggregate count')
    require(report['windowsPreservation']['registrationUnchanged'] and
            report['windowsPreservation']['protectedUnchanged'] and
            report['windowsPreservation']['testSourceUnchanged'], 'Installed Windows files/settings changed')
    require(report['windowsTaskCleanup']['exitCode'] == 0, 'One-shot task not removed')
    require(all(report['windowsFullRunPreservation'][k] for k in
            ['registrationUnchanged','protectedUnchanged','testSourceUnchanged']),
            'Original full Windows run changed protected state')
    require(report['linuxInstall']['result'] == 'PASS' and
            report['linuxInstall']['profilesAndOtherFilesUnchanged'] and
            report['linuxInstalledSmoke']['result'] == 'PASS' and
            report['linuxInstalledSmoke']['count'] == 6, 'Linux install/smoke incomplete')
    return dict(result='PASS', profilesPerEdition=29, editionProfileRuns=87,
                runtimeScenarios=total, harvesterChanged=False,
                physicalAvMeasured=False, newRegistryIds=0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, default=ROOT/REPORT)
    args = parser.parse_args()
    print(json.dumps(verify(json.loads(args.report.read_text(encoding='utf-8'))),
                     ensure_ascii=False, indent=2))
