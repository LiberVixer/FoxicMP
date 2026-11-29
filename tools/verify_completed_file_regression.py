#!/usr/bin/env python3
"""Validate saved P15.C345.01 evidence without launching a player."""
import argparse
import json
from pathlib import Path


def verify(report):
    assert report['workId'] == 'P15.C345.01' and report['result'] == 'PASS'
    corpus = report['corpus']['cases']
    expected = {row['file']: row for row in corpus}
    assert len(expected) == len(corpus) == 29
    assert sum(row['expected'] == 'play' for row in corpus) == 26
    assert sum(row['expected'] == 'reject' for row in corpus) == 3
    editions = report['editions']
    assert set(editions) == {'linux-qt', 'windows-qt', 'windows-classic'}
    accepted = 0
    for edition, evidence in editions.items():
        assert evidence['nativeProcess']['exitCode'] == 0, edition
        assert len(evidence['playerSha256']) == 64, edition
        rows = evidence['results']
        routes = ['Classic normal CLI + slave'] if edition == 'windows-classic' else [
            'Player::loadSource', 'Window::openFiles']
        assert len(rows) == len(corpus) * len(routes), edition
        for route in routes:
            selected = [r for r in rows if r['route'] == route]
            assert len(selected) == len(corpus) and {r['file'] for r in selected} == set(expected), (edition, route)
            for row in selected:
                assert row['passed'] and row['expected'] == expected[row['file']]['expected'], (edition, row)
                if row['expected'] == 'reject':
                    assert row['rejected'] and row['recovered'], (edition, row)
                else:
                    assert row['pauseStable'] and row['naturalEnd'], (edition, row)
                    tolerance = .18 if edition == 'windows-classic' else .15
                    assert abs(row['seekActual'] - 1.25) < tolerance, (edition, row)
                    if edition == 'windows-classic':
                        assert row['stopPlay'] and row['playerExitCode'] == 0, row
                    else:
                        assert row['seekQuiescentAfterResume'], row
                        if route == 'Player::loadSource':
                            if expected[row['file']]['video']:
                                assert row['videoCodec'], row
                            if expected[row['file']]['audio']:
                                assert row['audioCodec'] and row['audioParams']['samplerate'] > 0, row
                accepted += 1
        if edition != 'windows-classic':
            assert evidence['cliProcess']['exitCode'] == 0
            assert evidence['cli']['result'] == 'PASS' and len(evidence['cli']['results']) == 2
            assert evidence['cli']['playerSha256'] == evidence['playerSha256']
            for row in evidence['cli']['results']:
                assert row['passed'] and row['exitCode'] == 0 and row['sourceUnchanged'] and not row['timeout']
                assert row['elapsedSeconds'] >= 2
        else:
            assert evidence['registrationUnchanged'] and evidence['sourcesUnchanged']
            assert all(row['playerExitCode'] == 0 for row in rows)
    preservation = report['preservation']
    assert all(preservation[key] for key in ['windowsProfilesAndExecutablesUnchanged',
        'windowsRegistrationUnchanged', 'linuxInstalledTreeUnchanged', 'linuxInstalledMatchesBuild',
        'corpusUnchanged', 'temporaryWindowsTaskRemoved'])
    assert report['harvesterChanged'] is False and report['progressiveApiUsed'] is False
    assert report['physicalAvMeasured'] is False and report['fullExpandedMatrixAccepted'] is False
    # Failed and interrupted attempts remain visible; only the final runs are accepted.
    assert report['previousAttempts']['initialLinux']['ctestExitCode'] == 8
    assert report['previousAttempts']['initialWindows']['driverExitCode'] == 1
    assert report['previousAttempts']['secondWindows']['driverExitCode'] == 1
    assert report['previousAttempts']['interruptedLinux']['nativeExitCode'] is None
    return dict(result='PASS', workId=report['workId'], corpusFiles=29, editions=3,
                acceptedRouteResults=accepted, ordinaryExecutableCliSmokes=4,
                newWorkIds=0, physicalAvMeasured=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path,
                        default=Path(__file__).resolve().parents[1]/'docs/ProgressiveCompletedFilesValidation-2026-11-22.json')
    args = parser.parse_args()
    print(json.dumps(verify(json.loads(args.report.read_text(encoding='utf-8'))), indent=2))


if __name__ == '__main__':
    main()
