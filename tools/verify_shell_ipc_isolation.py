#!/usr/bin/env python3
"""Validate saved C345.03 evidence without reading HKCU or starting players."""
import argparse
import json
from pathlib import Path


def verify(report):
    assert report['workId']=='P15.C345.03' and report['result']=='PASS'
    assert not report['productionChanged'] and not report['harvesterChanged']
    for name, count in [('linux',2),('windows',4)]:
        runtime=report['runtime'][name]
        assert runtime['process']['exitCode']==0
        result=runtime['report']
        assert result['result']=='PASS' and result['sourceUnchanged']
        assert result['simultaneousPlayers']==result['distinctEndpoints']==result['independentReaders']==count
        assert len(result['crossReaderRejections'])==count*(count-1)
        assert all(r['code']=='unknown_reader' for r in result['crossReaderRejections'])
        launched=[r for r in result['events'] if r['name']=='launched']
        assert len({r['pid'] for r in launched})==count
        assert all(r['pid']==r['capabilityPid'] for r in launched)
        assert len({r['endpoint'] for r in launched})==count
        assert len({r['profile'] for r in launched})==count
        exited=[r for r in result['normalProcessReceipts'] if r['kind']=='player-normal-exit']
        assert len(exited)==count and all(r['exitCode']==0 for r in result['normalProcessReceipts'])
        assert len([r for r in result['events'] if r['name']=='exit-isolated'])==count
        assert len([r for r in result['events'] if r['name']=='pause-isolated'])==(1 if name=='linux' else 2)
        assert not result.get('failureCleanup') and not result.get('cleanupErrors')
    for record in report['nativeProcesses']:
        assert record['exitCode']==0
    for edition in ['qt','classic']:
        native=report['privateRegistry'][edition]
        assert native['result']=='PASS' and native['privateRootRemoved'] and native['cleanupCode']==0
    assert report['privateRegistry']['classic']['scope']=='exact-classic-source-with-private-profile-format-inputs'
    assert report['installedCommands'] and all(r['valid'] for r in report['installedCommands'])
    p=report['preservation']
    assert all(p[k] for k in ['linuxUnchanged','windowsInstalledTreesUnchanged','windowsRegistryUnchanged',
        'windowsTestSourcesUnchanged','windowsTaskRemoved','linuxInstalledMatchesBuild'])
    assert p['windowsDriverExitCode']==0 and p['windowsTaskCleanupExitCode']==0
    assert report['previousAttempts']['bootstrap']['taskLastResult']==1
    return dict(result='PASS',workId='P15.C345.03',simultaneousWindowsPlayers=4,
                simultaneousLinuxPlayers=2,normalPlayerExits=6,crossReaderRejections=14,
                newRegistryWorkIds=0,productionChanged=False,harvesterChanged=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report',type=Path,default=Path(__file__).resolve().parents[1]/
                        'docs/ProgressiveShellIpcIsolationValidation-2026-11-22.json')
    args=parser.parse_args()
    print(json.dumps(verify(json.loads(args.report.read_text(encoding='utf-8'))),indent=2))
