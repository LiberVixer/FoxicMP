#!/usr/bin/env python3
"""Verify saved P15.C345.02 evidence; never open a live profile or launch an app."""
import argparse
import json
from pathlib import Path


def verify(report):
    assert report['workId'] == 'P15.C345.02' and report['result'] == 'PASS'
    assert report['harvesterChanged'] is False and report['productionChanged'] is False
    assert set(report['editions']) == {'linux-qt', 'windows-qt', 'windows-classic'}
    total = 0
    for edition, evidence in report['editions'].items():
        assert evidence['process']['exitCode'] == 0
        result = evidence['profileRuns']
        assert result['result'] == 'PASS' and result['sourceProfileUnchanged']
        cases = {r['case']: r for r in result['results']}
        expected = {'current-copy', 'legacy-custom'}
        if edition != 'windows-classic':
            expected.add('version1-custom')
            assert evidence['nativeProcess']['exitCode'] == 0
            assert evidence['nativeLibraryAndPreferencesPassed']
            assert evidence['nativeCasePasses'] == {
                'retainedPreferences(unversioned)': True,
                'retainedPreferences(version-1)': True,
                'librarySurvivesNormalOpenAndReopen()': True}
        else:
            assert result['registrationUnchanged']
        assert set(cases) == expected
        for case, row in cases.items():
            assert row['passed'] and len(row['cycles']) == 2
            assert row['initialKeyCount'] > 10
            if case == 'current-copy':
                assert row['inputProfileSha256'] == result['profileSourceSha256']
                assert row['initialKeyCount'] >= 500
            for cycle in row['cycles']:
                assert cycle['exitCode'] == 0 and cycle['unexpectedChanges'] == []
                assert cycle['comparedExistingKeys'] >= row['initialKeyCount']
                assert cycle['personalAssetUnchanged'] and cycle['neighborUnchanged']
                assert not cycle['orphanIniLock']
                total += 1
    assert total == 16
    p = report['preservation']
    assert all(p[key] for key in ['linuxInstalledTreeUnchanged', 'linuxInstalledMatchesBuild',
        'windowsInstalledTreesUnchanged', 'windowsRegistrationUnchanged',
        'windowsTestSourcesUnchanged', 'temporaryWindowsTaskRemoved'])
    assert p['windowsDriverExitCode'] == 0 and p['linuxDriverExitCode'] == 0
    assert p['windowsTaskCleanupExitCode'] == 0
    for neighbor in p['windowsNeighbors']:
        assert neighbor['unchanged']
        if not neighbor['existedBefore']:
            assert not neighbor['existsAfter']
    assert report['previousAttempts']['pathComparisonWindows']['driverExitCode'] == 1
    assert report['previousAttempts']['pathComparisonWindows']['nativeExitCode'] == 1
    assert report['full143MediaProfileAcceptance'] is False
    assert report['fullShellIpcAcceptance'] is False
    return dict(result='PASS', workId=report['workId'], editions=3, profileVariants=8,
                actualPlayerCycles=total, nativeQtLibraryAndPreferencesEditions=2,
                addedRegistryIds=0, productionChanged=False, harvesterChanged=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, default=Path(__file__).resolve().parents[1]/
                        'docs/ProgressiveProfilePreservationValidation-2026-11-22.json')
    args = parser.parse_args()
    print(json.dumps(verify(json.loads(args.report.read_text(encoding='utf-8'))), indent=2))
