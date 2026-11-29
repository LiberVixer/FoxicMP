#!/usr/bin/env python3
"""Validate the two-edition Harvester scope without rewriting frozen evidence."""
import copy
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def validate(scope, root=ROOT):
    required = {'linux-qt', 'windows-classic'}
    assert set(scope['requiredEditions']) == required
    assert set(scope['excludedEditions']) == {'windows-qt'}
    assert scope['newRuntimePassesFromScopeChange'] == 0
    assert not scope['uninstallAuthorized'] and not scope['userSettingsChangesAuthorized']
    assert not scope['standaloneWindowsQtProductCancelled']
    inputs = {}
    for source in scope['frozenInputs']:
        path = Path(source['path'])
        assert not path.is_absolute() and '..' not in path.parts
        raw = (root / path).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == source['sha256'], path
        inputs[path.name] = json.loads(raw)
    old = inputs['ProgressiveRequiredMediaMatrix.json']
    media = inputs['ProgressiveExpandedMediaMatrix-2026-11-22.json']
    scenarios = inputs['ProgressiveAcceptanceScenarios-2026-11-22.json']
    rows, profiles = media['rows'], old['existingProfiles']
    cells, active_variants, excluded = Counter(), 0, []
    before_cells = 0
    for scenario in scenarios['scenarios']:
        for variant in scenario['variants']:
            editions = scenario['variantApplicability'][variant]['editions']
            before_cells += len(editions)
            active = required.intersection(editions)
            cells.update(active)
            active_variants += bool(active)
            if not active:
                excluded.append(dict(scenarioId=scenario['id'], variant=variant))
    statuses = Counter(row['editionResults'][edition]['status']
                       for row in rows for edition in required)
    positive = sum(row['expected']['outcome'] == 'progressive-playback' for row in rows)
    expected = dict(inheritedProfileDefinitions=len(profiles),
        inheritedEditionCellsBefore=sum(len(p['declaredEditions']) for p in profiles),
        inheritedEditionCellsActive=sum(len(required.intersection(p['declaredEditions'])) for p in profiles),
        expandedRows=len(rows), expandedPositiveRows=positive, expandedOtherRows=len(rows)-positive,
        expandedEditionCellsBefore=sum(len(row['editionResults']) for row in rows),
        expandedEditionCellsActive=sum(len(required.intersection(row['editionResults'])) for row in rows),
        expandedHistoricalPassCellsActive=statuses['PASS'], expandedNotTestedCellsActive=statuses['NOT_TESTED'],
        resourceBudgetCellsBefore=(len(profiles)+len(rows))*3,
        resourceBudgetCellsActive=(len(profiles)+len(rows))*2,
        scenarioTemplates=len(scenarios['scenarios']),
        variantsBefore=sum(len(s['variants']) for s in scenarios['scenarios']), variantsActive=active_variants,
        variantEditionCellsBefore=before_cells, variantEditionCellsActive=sum(cells.values()),
        variantEditionCellsActiveByEdition=dict(cells))
    assert scope['counts'] == expected, (scope['counts'], expected)
    assert scope['excludedVariants'] == excluded
    registry = json.loads((root/'docs/FoxicMPWorkRegistry.json').read_text())
    ids = {n['id'] for n in registry['nodes']}
    assert scope['retiredWorkIds'] == ['P16.C350.02']
    assert all(id not in ids and registry.get('retired', {}).get(id, '').strip()
               for id in scope['retiredWorkIds'])
    assert registry['harvesterIntegrationScope']['requiredEditions'] == scope['requiredEditions']
    return expected


if __name__ == '__main__':
    scope = json.loads((ROOT/'docs/foxicmp-integration-scope-20261123.json').read_text())
    counts = validate(scope)
    controls = []
    for name, mutate in (
        ('windows-qt-reactivated', lambda s: s['requiredEditions'].append('windows-qt')),
        ('invented-pass', lambda s: s.__setitem__('newRuntimePassesFromScopeChange', 1)),
        ('wrong-variant-count', lambda s: s['counts'].__setitem__('variantEditionCellsActive', 738)),
        ('changed-frozen-digest', lambda s: s['frozenInputs'][0].__setitem__('sha256', '0'*64)),
        ('unexplained-retirement', lambda s: s['retiredWorkIds'].append('P99.MISSING')),
    ):
        changed = copy.deepcopy(scope)
        mutate(changed)
        try:
            validate(changed)
        except AssertionError:
            controls.append(name)
        else:
            raise AssertionError('Invalid scope accepted: '+name)
    print(json.dumps(dict(planningOnly=True, newRuntimePasses=0,
        counts=counts, negativeControlsRejected=controls), ensure_ascii=False, indent=2))
