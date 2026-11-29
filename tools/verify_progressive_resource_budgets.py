#!/usr/bin/env python3
"""Check frozen pre-run budgets and coverage, without launching any player."""
import argparse
from collections import Counter
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY = 'docs/ProgressiveResourceBudgets-2026-11-22.json'
REPORT = 'docs/ProgressiveResourceBudgetsValidation-2026-11-22.json'
FROZEN_SHA256 = '938c601d449368e3515721a3fe7f4a4f32ef7c1567ee663f1b82424c6825f148'
EDITIONS = {'linux-qt', 'windows-qt', 'windows-classic'}
MIB = 1024 ** 2


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, 'Duplicate JSON key: ' + key)
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_text(), object_pairs_hook=unique_pairs)


def definition_hash(policy):
    value = {k: v for k, v in policy.items() if k != 'frozenDefinitionSha256'}
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def binding_hash(key, matrix):
    # Results/evidence can be appended without silently revising pre-run limits.
    if key == 'requiredMedia':
        value = [{k: row[k] for k in ('id', 'path', 'declaredEditions')}
                 for row in matrix['existingProfiles']]
    elif key == 'expandedMedia':
        value = dict(videoProfiles=matrix['videoProfiles'], audioProfiles=matrix['audioProfiles'],
                     rows=[{k: v for k, v in row.items() if k != 'editionResults'}
                           for row in matrix['rows']])
    else:
        return definition_hash(matrix)
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def local(path, root):
    value = Path(path)
    require(not value.is_absolute() and '..' not in value.parts, 'Unsafe reference')
    require((root / value).is_file(), 'Missing file: ' + path)
    return root / value


def classify(row, videos=None):
    if videos is None:
        kind = ('audio' if row['id'].startswith('standalone-') else
                'heavy-video' if any(c in row['id'] for c in ('hevc', 'av1'))
                else 'video')
        path = row['path']
    else:
        video = videos.get(row['videoProfile'])
        kind = ('audio' if video is None else 'heavy-video'
                if video['codec'] in ('hevc', 'av1') or video['bitDepth'] > 8
                else 'video')
        path = row['processingPath']['target']
    require(path in {'native-progressive', 'progressive-remux'}, 'Unknown path')
    return kind + ('/remux' if path == 'progressive-remux' else '/native')


def validate(p, root=ROOT, check_frozen=True):
    require(p['schemaVersion'] == p['revision'] == 1 and
            p['workId'] == 'P15.C344.05', 'Wrong policy scope/revision')
    require(p['planningOnly'] and not any(p[k] for k in
            ['newRuntimeEvidence', 'productChanged', 'harvesterChanged']),
            'Budget planning is not runtime evidence or a product change')
    require(set(p['editions']) == EDITIONS and len(p['editions']) == 3,
            'Missing/duplicate edition')
    references = {}
    for key, ref in p['references'].items():
        file = local(ref['path'], root)
        if key != 'spec':
            references[key] = read(file)
        if 'definitionSha256' in ref:
            require(binding_hash(key, references[key]) == ref['definitionSha256'],
                    'Source definition scope changed: ' + key)
        else:
            require(hashlib.sha256(file.read_bytes()).hexdigest() == ref['snapshotSha256'],
                    'Source scope changed: ' + key)
    required, expanded = references['requiredMedia'], references['expandedMedia']
    require(len(required['existingProfiles']) == 143 and len(expanded['rows']) == 619,
            'Unreviewed matrix scope')
    expected = {}
    for row in required['existingProfiles']:
        expected[('bounded', row['id'])] = classify(row)
    for row in expanded['rows']:
        expected[('expanded', row['id'])] = classify(row, expanded['videoProfiles'])
    assignments = p['assignments']
    actual = {(r['namespace'], r['id']): r for r in assignments}
    require(len(actual) == len(assignments) and set(actual) == set(expected),
            'Missing/duplicate/unexpected profile budget')
    for key, row in actual.items():
        require(row['resourceClass'] == expected[key], 'Incorrect resource class: ' + str(key))
        require(set(row['editions']) == EDITIONS and len(row['editions']) == 3,
                'Incomplete edition cells: ' + str(key))
        require(row['outcome'] == 'NOT_MEASURED', 'Unproven measured result')
    expected_classes = {kind + '/' + path for kind in
                        ['audio', 'video', 'heavy-video'] for path in ['native', 'remux']}
    require(set(p['classes']) == expected_classes, 'Incomplete resource classes')
    expected_memory = {'audio': [512, 640, 512], 'video': [1024, 1024, 768],
                       'heavy-video': [1280, 1280, 1024]}
    for name, cls in p['classes'].items():
        require(set(cls['editionLimits']) == EDITIONS, 'Missing edition limits')
        for edition, memory in zip(p['editions'], expected_memory[cls['kind']]):
            limits = cls['editionLimits'][edition]
            require(all(type(v) is int and v > 0 for v in limits.values()),
                    'Nonfinite/unbounded quota')
            require(limits['mainRssBytes'] == limits['mainPrivateBytes'] == memory * MIB,
                    'Unreviewed absolute memory ceiling')
            require(limits['childRssBytes'] == limits['childPrivateBytes'] == 512 * MIB,
                    'Unreviewed child memory ceiling')
            for metric in ['RssBytes', 'PrivateBytes', 'HandlesOrFds', 'Threads']:
                require(limits['tree' + metric] == limits['main' + metric] +
                        p['queues']['simultaneousOwnedChildProcesses'] * limits['child' + metric],
                        'Process-tree sum is not bounded')
    g, l, c, q, m = (p[k] for k in ['growth', 'latency', 'cache', 'queues', 'measurement'])
    require(g['rssBytes'] == g['privateBytes'] == 32 * MIB and
            g['warmRepeatRssBytes'] == g['warmRepeatPrivateBytes'] == 8 * MIB and
            g['handles'] == 8 and g['threads'] == 2, 'Existing strict growth gates weakened')
    for key, value in {'readyToPlayingMs': 3000, 'resumeAfterConfirmedDataMs': 2000,
                       'uiAcceptPauseStopCancelMs': 200, 'localReaderFilesClosedMs': 2000,
                       'continuousWorkerLifetimeMs': 3600000}.items():
        require(l[key] == value, 'Specification latency changed: ' + key)
    require(c['remuxOutputBytesPerController'] == 64 * MIB and
            c['inputBytesPerContinuousJob'] == 128 * MIB and
            c['packetsPerContinuousJob'] == 50000 and
            c['ownedTemporaryBytesPerMain'] == 128 * MIB, 'Cache/session guard mismatch')
    require(q['simultaneousOwnedChildProcesses'] == 4 and
            q['activePlaybackPerMain'] == q['pendingSeekPerPlayback'] == 1 and
            q['continuousUpdatesPerJob'] == 8, 'Unreviewed queue/worker ceiling')
    require(m['status'] == 'NOT_MEASURED' and set(m['allEditionOutcomes']) == EDITIONS and
            set(m['allEditionOutcomes'].values()) == {'NOT_MEASURED'}, 'Unproven edition PASS')
    require(m['measuredCyclesMin'] == 100 and m['soakPlayingSecondsMin'] == 7200 and
            m['sampleIntervalMs'] == 1000 and m['maxSampleGapMs'] == 2000 and
            m['windows']['lateIdleSeconds'] == [30, 60], 'Incomplete measurement protocol')
    require(p['duration']['singleSessionMinPlayingSeconds'] ==
            p['duration']['sameProcessMultiSessionMinPlayingSeconds'] == 7200 and
            p['duration']['continuousJobLifetimeSeconds'] == 3600,
            'Single-session and aggregate soak must remain separate')
    for guard in p['sourceGuards']:
        require(guard['anchor'] in local(guard['path'], root).read_text(),
                'Compiled guard changed: ' + guard['name'])
    require(p['counts'] == dict(boundedProfiles=143, expandedRows=619, assignedRows=762,
                               editionBudgetCells=2286, resourceClasses=6,
                               newWorkIds=0, newRuntimeTests=0), 'Counts mismatch')
    digest = definition_hash(p)
    if check_frozen:
        require(digest == p['frozenDefinitionSha256'] == FROZEN_SHA256,
                'Frozen budgets changed: explicitly review a new revision, retain old runs')
    return dict(result='PASS', scope='definition-and-coverage-only',
                policySha256=digest, **p['counts'],
                classes=dict(Counter(r['resourceClass'] for r in assignments)),
                runtimeResults=m['allEditionOutcomes'], newRuntimeEvidence=False,
                productChanged=False, harvesterChanged=False)


def negative_controls(policy):
    controls = {
        'missing-row': lambda p: p['assignments'].pop(),
        'duplicate-row': lambda p: p['assignments'].append(copy.deepcopy(p['assignments'][0])),
        'missing-row-edition': lambda p: p['assignments'][0]['editions'].pop(),
        'wrong-codec-class': lambda p: p['assignments'][0].update(resourceClass='audio/native'),
        'missing-class-edition': lambda p: p['classes']['audio/native']['editionLimits'].pop('windows-classic'),
        'unbounded-memory': lambda p: p['classes']['audio/native']['editionLimits']['linux-qt'].update(mainRssBytes=0),
        'relaxed-growth': lambda p: p['growth'].update(rssBytes=256 * MIB),
        'relaxed-ui-ack': lambda p: p['latency'].update(uiAcceptPauseStopCancelMs=2000),
        'expanded-cache': lambda p: p['cache'].update(remuxOutputBytesPerController=128 * MIB),
        'unproven-runtime': lambda p: p.update(newRuntimeEvidence=True),
        'unproven-row-pass': lambda p: p['assignments'][0].update(outcome='PASS'),
        'unproven-edition-pass': lambda p: p['measurement']['allEditionOutcomes'].update(**{'linux-qt': 'PASS'}),
        'source-changed': lambda p: p['references']['expandedMedia'].update(definitionSha256='0' * 64),
        'aggregate-as-single-session': lambda p: p['duration'].update(continuousJobLifetimeSeconds=7200),
        'short-smoke-as-soak': lambda p: p['measurement'].update(soakPlayingSecondsMin=60),
        'wrong-frozen-hash': lambda p: p.update(frozenDefinitionSha256='0' * 64),
    }
    rejected = []
    for name, mutate in controls.items():
        changed = copy.deepcopy(policy)
        mutate(changed)
        try:
            # Most controls check semantic guards independently of the hash.
            validate(changed, check_frozen=name == 'wrong-frozen-hash')
        except ValueError:
            rejected.append(name)
        else:
            raise ValueError('Negative control incorrectly accepted: ' + name)
    try:
        json.loads('{"a":1,"a":2}', object_pairs_hook=unique_pairs)
    except ValueError:
        rejected.append('duplicate-json-key')
    require(len(rejected) == len(controls) + 1, 'Negative controls incomplete')
    expanded = read(ROOT / policy['references']['expandedMedia']['path'])
    before = binding_hash('expandedMedia', expanded)
    expanded['rows'][0]['editionResults']['linux-qt']['status'] = 'FAIL'
    require(binding_hash('expandedMedia', expanded) == before,
            'Recording a runtime failure must not revise pre-run budgets')
    expanded['rows'][0]['videoProfile'] = None
    require(binding_hash('expandedMedia', expanded) != before,
            'Format definition change must require budget re-review')
    return rejected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write-report', action='store_true')
    args = parser.parse_args()
    policy = read(ROOT / POLICY)
    result = validate(policy)
    result['negativeControlsRejected'] = negative_controls(policy)
    result['positiveControls'] = ['runtime-result-does-not-revise-budget',
                                  'format-definition-change-requires-review']
    result['validatorExitCode'] = 0
    if args.write_report:
        (ROOT / REPORT).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
