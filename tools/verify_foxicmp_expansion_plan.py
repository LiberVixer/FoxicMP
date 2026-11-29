#!/usr/bin/env python3
"""Validate the imported expansion scope without touching players or Harvester."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def validate(trace, registry, root=ROOT):
    def require(condition, message):
        if not condition:
            raise ValueError(message)

    def local(path):
        p = Path(path)
        require(not p.is_absolute() and '..' not in p.parts,
                'Unsafe document reference: ' + path)
        require((root / p).is_file(), 'Missing document: ' + path)
        return root / p

    ids = {n['id'] for n in registry['nodes']}
    # Frozen imports may reference explicitly withdrawn work, never unknown IDs.
    ids.update(id for id, reason in registry.get('retired', {}).items()
               if isinstance(reason, str) and reason.strip())
    source = local(trace['source']['path']).read_bytes()
    require(hashlib.sha256(source).hexdigest() == trace['source']['sha256'],
            'Received specification changed: review traceability')
    lines = source.decode('utf-8').splitlines()
    require(trace['planningOnly'] and not trace['newRuntimeEvidence'],
            'Planning import must not claim runtime evidence')
    fx = trace['requirements']
    at = trace['acceptance']
    require(len(fx) == 14 and {x['id'] for x in fx} ==
            set(re.findall(r'^### (FX-\d+)\.', source.decode(), re.M)),
            'Incomplete/duplicate FX mappings')
    require(len(at) == 16 and {x['id'] for x in at} ==
            set(re.findall(r'^\| (AT-\d+) \|', source.decode(), re.M)),
            'Incomplete/duplicate AT mappings')

    def refs(item, key):
        values = item[key]
        require(values and len(values) == len(set(values)) and
                all(value in ids for value in values),
                'Missing/duplicate/unknown registry references: ' + str(item))

    for item in fx:
        refs(item, 'registryIds')
        s = item['source']
        require(s['path'] == trace['source']['path'], 'Unexpected FX source')
        start, end = s['line'], s['endLine']
        require(1 <= start <= end <= len(lines), 'Invalid FX span')
        require(lines[start - 1].startswith('### ' + item['id'] + '.'),
                'FX heading mismatch: ' + item['id'])
        block = ('\n'.join(lines[start - 1:end]) + '\n').encode()
        require(hashlib.sha256(block).hexdigest() == s['sha256'],
                'FX text changed: ' + item['id'])
        require(set(item['newAcceptance']) == {'LQ', 'WQ', 'WC'},
                'Missing edition result')
        require(all(v['status'] == 'NOT_TESTED' for v in
                    item['newAcceptance'].values()), 'Unproven planning PASS')
    fx_ids = {x['id'] for x in fx}
    for item in at:
        refs(item, 'registryIds')
        require(set(item['requirements']) <= fx_ids, 'Unknown AT dependency')
        s = item['source']
        require(s['path'] == trace['source']['path'] and
                lines[s['line'] - 1].startswith('| ' + item['id'] + ' |'),
                'AT source mismatch')
        require(set(item['results']) == {'LQ', 'WQ', 'WC'} and
                all(x['status'] == 'NOT_TESTED' for x in item['results'].values()),
                'Missing/unproven AT edition result')
    stages = trace['stages']
    stage_ids = {x['id'] for x in stages}
    require(len(stages) == 6 and stage_ids == {f'E{i}' for i in range(6)},
            'Incomplete implementation stages')
    visited, visiting = set(), set()
    by_stage = {x['id']: x for x in stages}

    def visit(id):
        require(id in stage_ids and id not in visiting, 'Invalid stage dependency')
        if id in visited:
            return
        visiting.add(id)
        for dependency in by_stage[id].get('dependsOn', []):
            visit(dependency)
        visiting.remove(id)
        visited.add(id)

    for stage in stages:
        refs(stage, 'workIds')
        visit(stage['id'])
    for metric in trace['performanceTargets']:
        refs(metric, 'workIds')
    for key in ['addedWorkIds', 'externalWorkIds', 'deliveryWorkIds']:
        refs(trace, key)
    for key in ['baseline', 'plan', 'registry', 'mediaMatrix']:
        local(trace[key])
    require(trace['expandedMediaMatrixWorkId'] in ids, 'Missing matrix task')
    require(registry['priorityOrder'][0] == trace['nextRuntimeWorkId'],
            'Next work no longer matches accepted priority; update the plan')
    catalog = json.loads(local(trace['acceptanceScenarioCatalog']).read_text())
    require(catalog['workId'] == 'P15.C334.01' and catalog['planningOnly'] and
            not catalog['newRuntimeEvidence'] and
            catalog['frozenDefinitionSha256'] == trace['acceptanceScenarioDefinitionSha256'],
            'Acceptance scenario catalog/trace mismatch')
    return {'requirements': len(fx), 'acceptanceGroups': len(at),
            'stages': len(stages), 'addedNodes': len(trace['addedWorkIds']),
            'nextWork': trace['nextRuntimeWorkId'], 'newRuntimeEvidence': False}


if __name__ == '__main__':
    trace = json.loads((ROOT / 'docs/FoxicMPExpansionTraceability-2026-11-22.json').read_text())
    registry = json.loads((ROOT / 'docs/FoxicMPWorkRegistry.json').read_text())
    print(json.dumps(validate(trace, registry), ensure_ascii=False, indent=2))
