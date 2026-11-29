#!/usr/bin/env python3
"""Validate frozen acceptance definitions, not playback or Harvester integration."""
import argparse
from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
CATALOG = 'docs/ProgressiveAcceptanceScenarios-2026-11-22.json'
FROZEN_SHA256 = '11f806ada489f0d3f7b6e91eb4ff59d2532a95911e26c88bf874ee7aab387a81'
EDITIONS = {'linux-qt', 'windows-qt', 'windows-classic'}
INVARIANTS = {'confirmed-bytes-only', 'temporary-starvation-is-not-eof',
              'no-second-download', 'writer-inputs-immutable',
              'no-implicit-transcode-or-track-change', 'manual-pause-survives-data',
              'ack-is-not-playing-or-release', 'independent-edition-evidence'}
GATES = {'player-sdk', 'public-service', 'harvester-integration',
         'separate-live-approval', 'deferred-physical', 'deferred-filesystem',
         'release-authorization'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, 'Duplicate JSON key: ' + key)
        result[key] = value
    return result


def read(path):
    return json.loads((ROOT / path).read_text(), object_pairs_hook=pairs)


def sha(path):
    p = Path(path)
    require(not p.is_absolute() and '..' not in p.parts, 'Unsafe local reference')
    return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()


def definition_hash(catalog):
    value = {k: v for k, v in catalog.items() if k != 'frozenDefinitionSha256'}
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
        separators=(',', ':')).encode()).hexdigest()


def validate(catalog, registry, trace, check_frozen=True):
    c = catalog
    require(c['schemaVersion'] == 1 and c['revision'] == 1 and
            c['workId'] == 'P15.C334.01', 'Wrong schema/work scope')
    require(c['planningOnly'] and not any(c[k] for k in
            ['newRuntimeEvidence', 'harvesterChanged', 'productChanged']),
            'Scenario definitions must not claim a new runtime/product change')
    require(set(c['editions']) == EDITIONS and len(c['editions']) == 3,
            'Three independent editions required')
    nodes = {n['id']: n for n in registry['nodes']}
    parents = {n['parent'] for n in registry['nodes']}
    retired = {id for id, reason in registry.get('retired', {}).items()
               if isinstance(reason, str) and reason.strip()}
    expected_groups = {a['id']: a for a in trace['acceptance']}
    require(set(c['groups']) == set(expected_groups) ==
            {f'AT-{i:02d}' for i in range(1, 17)}, 'Missing AT group')
    all_fx = set()
    for group, value in c['groups'].items():
        require(value['requirements'] == expected_groups[group]['requirements'],
                'AT/FX dependency changed: ' + group)
        all_fx.update(value['requirements'])
    require(set(c['frameworkRequirements']) == {'FX-14'}, 'Missing acceptance framework FX-14')
    all_fx.update(c['frameworkRequirements'])
    require(all_fx == {f'FX-{i:02d}' for i in range(1, 15)}, 'Incomplete FX coverage')

    scenarios = c['scenarios']
    by_id = {s['id']: s for s in scenarios}
    require(len(by_id) == len(scenarios) == c['scenarioCount'] == 106,
            'Missing/duplicate frozen scenario')
    require(sum(len(s['variants']) for s in scenarios) == c['variantCount'] == 369,
            'Variant scope changed')
    require(set(s['group'] for s in scenarios) == set(c['groups']), 'Empty AT group')
    variant_cells = 0
    for s in scenarios:
        id = s['id']
        require(re.fullmatch(r'AT-\d{2}\.[A-Z0-9-]+', id) and
                id.startswith(s['group'] + '.'), 'Bad scenario ID')
        require(s['requirements'] == c['groups'][s['group']]['requirements'],
                'Scenario/FX mismatch: ' + id)
        require(s['registryOwners'] and len(s['registryOwners']) ==
                len(set(s['registryOwners'])) and all(
                    (o in nodes and o not in parents) or o in retired for o in s['registryOwners']),
                'Unknown/duplicate/non-terminal owner: ' + id)
        require(s['kind'] in {'positive', 'negative', 'transition', 'stress', 'delivery'}
                and s['executionGate'] in GATES, 'Invalid scenario classification')
        require(set(s['applicability']['editions']) == EDITIONS and
                s['applicability']['storage'] == 'local-fixed-drive',
                'Scope must retain three editions and fixed-drive baseline')
        require(len(s['preconditions']) >= 3 and len(s['actions']) >= 2 and
                len(s['expected']) >= 2 and all(isinstance(t, str) and t.strip()
                for t in s['preconditions'] + s['actions'] + s['expected']),
                'Missing setup/actions/expected result: ' + id)
        require(s['evidenceKinds'] and len(s['evidenceKinds']) ==
                len(set(s['evidenceKinds'])), 'Missing/duplicate evidence kinds')
        require(set(s['invariants']) == INVARIANTS, 'Lost safety/EOF/ack invariant')
        require(s['variants'] and len(s['variants']) == len(set(s['variants'])) and
                set(s['variantApplicability']) == set(s['variants']),
                'Missing/duplicate variant/application: ' + id)
        for variant, app in s['variantApplicability'].items():
            require(app['editions'] and set(app['editions']) <= EDITIONS and
                    len(app['editions']) == len(set(app['editions'])) and app['reason'],
                    'Invalid variant platform boundary')
            variant_cells += len(app['editions'])
        require(set(s['editionResults']) == EDITIONS, 'Missing edition result: ' + id)
        for e, result in s['editionResults'].items():
            require(result['status'] == 'NOT_TESTED' and result['exitCode'] is None
                    and result['evidence'] == [] and result['reason'],
                    'Planning catalog cannot import unproven PASS/exit: ' + id + '/' + e)
    require(variant_cells == c['variantEditionCells'], 'Wrong per-variant edition count')
    for variant, editions in {
        'posix-symlink': {'linux-qt'},
        'windows-reparse': {'windows-qt', 'windows-classic'},
        'qt-cleanup': {'linux-qt', 'windows-qt'},
        'classic-graph': {'windows-classic'},
        'classic-exe-msi': {'windows-classic'},
        'windows-qt-exe-msi': {'windows-qt'},
        'linux-deb-portable': {'linux-qt'},
        'classic-hkcu-before-after': {'windows-classic'},
    }.items():
        apps = [s['variantApplicability'][variant] for s in scenarios
                if variant in s['variantApplicability']]
        require(apps and all(set(a['editions']) == editions for a in apps),
                'Platform-specific evidence extrapolated: ' + variant)
    require(by_id['AT-06.PHYSICAL-AV']['executionGate'] == 'deferred-physical' and
            by_id['AT-12.DEFERRED-FILESYSTEM']['executionGate'] == 'deferred-filesystem'
            and by_id['AT-13.HARVESTER-E2E']['executionGate'] == 'harvester-integration'
            and by_id['AT-14.RELEASE-GATE']['executionGate'] == 'release-authorization'
            and all(s['executionGate'] == 'separate-live-approval' for s in scenarios
                    if s['group'] == 'AT-16'), 'External/deferred gate removed')
    require('physical-av' in by_id['AT-06.PHYSICAL-AV']['evidenceKinds'] and
            {'confirmed-io', 'packet-copy', 'decoder-timeline', 'os-output'} <=
            set(by_id['AT-01.FORMAT-MATRIX']['evidenceKinds']) and
            'harvester-e2e' in by_id['AT-13.HARVESTER-E2E']['evidenceKinds'],
            'Distinct decoder/output/physical/E2E evidence missing')

    require(len(c['sources']) == 2, 'Missing original or expansion specification')
    covered = set()
    for source, sections in zip(c['sources'], [14, 13]):
        require(sha(source['path']) == source['sha256'], 'Specification changed')
        lines = (ROOT / source['path']).read_text().splitlines()
        headings = [(i + 1, int(m.group(1))) for i, line in enumerate(lines)
                    if (m := re.match(r'^## (\d+)\. ', line))]
        require([s['number'] for s in source['sections']] == list(range(1, sections + 1)),
                'Missing normative specification section')
        for section in source['sections']:
            number, start, end = section['number'], section['line'], section['endLine']
            idx = next(i for i, (_, num) in enumerate(headings) if num == number)
            require(start == headings[idx][0] and end == (headings[idx + 1][0] - 1
                if idx + 1 < len(headings) else len(lines)), 'Section span mismatch')
            block = ('\n'.join(lines[start - 1:end]) + '\n').encode()
            require(hashlib.sha256(block).hexdigest() == section['sha256'],
                    'Source section hash mismatch')
            refs = section['scenarioIds']
            require(refs and len(refs) == len(set(refs)) and set(refs) <= set(by_id),
                    'Section lacks valid expected-result scenarios')
            covered.update(refs)
    require(covered == set(by_id), 'Orphan scenario outside specification coverage')
    require(set(c['auditCoverage']) == {f'F-{i:02d}' for i in range(1, 5)},
            'Missing original audit F-01..04')
    require(set(c['finalCriteriaCoverage']) ==
            {f'{v}-13.{i}' for v in ['old', 'new'] for i in range(1, 11)},
            'Missing original/expanded acceptance criterion')
    for refs in (list(c['auditCoverage'].values()) + list(c['finalCriteriaCoverage'].values()) +
                 list(c['frameworkRequirements'].values())):
        require(refs and len(refs) == len(set(refs)) and set(refs) <= set(by_id),
                'Invalid criterion/scenario reference')

    require(len(c['mediaMatrices']) == 2, 'Media matrix must be referenced, not replaced')
    for matrix in c['mediaMatrices']:
        require(sha(matrix['path']) == matrix['sha256'], 'Referenced media matrix changed')
    media = read(c['mediaMatrices'][1]['path'])
    require(len(media['rows']) == 619 and media['frozenDefinitionSha256'] ==
            '21b366278395c6aacd64078f12c2c60e1a9b048c103be4eb0064425a7046d7b0',
            'Frozen codec matrix scope changed')
    require(all(set(s['applicability']['mediaGroups']) <= set(media['groups'])
                for s in scenarios), 'Unknown codec-matrix group selector')
    metrics = c['acceptanceMetrics']
    for key, value in dict(readyStartMaximumMs=3000, resumeMaximumMs=2000,
        uiAckMaximumMs=200, localNormalReleaseMaximumMs=2000, minimumCycles=100,
        minimumSoakSeconds=7200, minimumProgressiveSecondsBeforeComplete=10,
        commandJsonMaximumBytes=65536).items():
        require(metrics[key] == value, 'Acceptance target weakened: ' + key)
    require(metrics['physicalAv'] == dict(state='deferred', absoluteMaximumMs=80,
        driftMaximumMsPer1800Seconds=40, softwareProofSubstitutes=False),
        'Physical evidence replaced or undeferred')
    budgets = metrics['resourceBudgets']
    require(budgets['state'] == 'required-before-run' and budgets['values'] is None and
        budgets['workId'] == 'P15.C344.05' and
        budgets['passWithoutDeclaredFiniteBudgets'] is False and
        len(budgets['fields']) == 13, 'Budgets cannot be invented or waived by planning')
    require({'nativeExitCode', 'dirtyDiffSha256', 'exeSha256', 'monotonicTimings',
             'confirmedRangesAndPhysicalSizes', 'decoderObservations',
             'readerReleaseReceipts', 'observationStage'} <= set(c['requiredRunEvidence']),
            'Missing exact native/runtime/release proof fields')
    require(len(c['executionPolicy']['phases']) == 5 and
            len(c['executionPolicy']['noPassBy']) == 7, 'Acceptance stage guard missing')
    if check_frozen:
        require(definition_hash(c) == c['frozenDefinitionSha256'] == FROZEN_SHA256,
                'Frozen definitions changed; explicit reviewed revision required')
    return dict(planningOnly=True, newRuntimeTests=False, scenarios=len(scenarios),
        variants=c['variantCount'], scenarioEditionCells=len(scenarios)*3,
        variantEditionCells=variant_cells, acceptanceGroups=len(c['groups']),
        requirements=len(all_fx), normativeSections=27, originalAuditItems=4,
        finalCriteria=20, referencedMediaRows=619, addedRegistryIds=0,
        groups=dict(Counter(s['group'] for s in scenarios)),
        executionGates=dict(Counter(s['executionGate'] for s in scenarios)),
        definitionSha256=FROZEN_SHA256)


def negative_controls(catalog, registry, trace):
    controls = [
        ('missing-scenario', lambda c: c['scenarios'].pop()),
        ('duplicate-scenario', lambda c: c['scenarios'].append(c['scenarios'][0])),
        ('missing-at', lambda c: c['groups'].pop('AT-16')),
        ('unknown-owner', lambda c: c['scenarios'][0]['registryOwners'].append('P99.MISSING')),
        ('parent-as-owner', lambda c: c['scenarios'][0]['registryOwners'].append('P15')),
        ('missing-edition', lambda c: c['scenarios'][0]['editionResults'].pop('windows-classic')),
        ('invented-pass', lambda c: c['scenarios'][0]['editionResults']['linux-qt'].update(status='PASS', exitCode=0)),
        ('lost-eof-invariant', lambda c: c['scenarios'][0]['invariants'].remove('temporary-starvation-is-not-eof')),
        ('ack-used-as-release', lambda c: c['acceptanceMetrics'].update(localNormalReleaseMaximumMs=200)),
        ('software-as-physical', lambda c: c['acceptanceMetrics']['physicalAv'].update(softwareProofSubstitutes=True)),
        ('waived-budget', lambda c: c['acceptanceMetrics']['resourceBudgets'].update(passWithoutDeclaredFiniteBudgets=True)),
        ('missing-spec-section', lambda c: c['sources'][0]['sections'].pop()),
        ('missing-acceptance-criterion', lambda c: c['finalCriteriaCoverage'].pop('old-13.9')),
        ('missing-audit-f03', lambda c: c['auditCoverage'].pop('F-03')),
        ('changed-source-sha', lambda c: c['sources'][0].update(sha256='0'*64)),
        ('media-matrix-replaced', lambda c: c['mediaMatrices'].pop()),
        ('harvester-changed', lambda c: c.update(harvesterChanged=True)),
        ('missing-native-exit', lambda c: c['requiredRunEvidence'].remove('nativeExitCode')),
        ('empty-expected', lambda c: c['scenarios'][0].update(expected=[])),
        ('platform-extrapolation', lambda c: next(s for s in c['scenarios'] if s['id'] ==
            'AT-12.PATH-ESCAPE')['variantApplicability']['windows-reparse'].update(editions=['linux-qt'])),
        ('live-enabled-without-gate', lambda c: next(s for s in c['scenarios'] if s['id'] ==
            'AT-16.LIVE-WINDOW').update(executionGate='player-sdk')),
    ]
    for name, mutate in controls:
        altered = copy.deepcopy(catalog)
        mutate(altered)
        try:
            # Exercise semantic checks, not merely the frozen-content checksum.
            validate(altered, registry, trace, check_frozen=False)
        except ValueError:
            continue
        raise ValueError('Negative control not rejected: ' + name)
    changed = copy.deepcopy(catalog)
    changed['scenarios'][0]['expected'][0] += ' weakened definition'
    try:
        validate(changed, registry, trace)
    except ValueError:
        return [name for name, _ in controls] + ['unreviewed-definition-change']
    raise ValueError('Frozen definition change not detected')


def render(c, summary):
    lines = ['# Обязательные сценарии progressive: оба ТЗ, 22 ноября 2026', '',
        '**P15.C334.01, revision 1.** Это каталог ожидаемых результатов, не отчёт о воспроизведении.',
        'Машинный каталог: [JSON](ProgressiveAcceptanceScenarios-2026-11-22.json); '
        '[проверка полноты](ProgressiveAcceptanceScenariosValidation-2026-11-22.json).', '',
        f"Зафиксировано **{summary['scenarios']} сценариев / {summary['variants']} вариантов условий** в AT-01…16. "
        f"У сценариев {summary['scenarioEditionCells']} отдельных ячеек LQ/WQ/WC, у вариантов — "
        f"{summary['variantEditionCells']} применимых ячеек с учётом платформы. Все новые результаты **NOT_TESTED**.",
        'Форматные строки остаются в [619-row матрице](ProgressiveExpandedMediaMatrix-2026-11-22.md): '
        '600 positive и 19 negative/waiting; прежние 143 bounded-профиля и их доказательства сохранены. '
        'Они не скопированы сюда и не перемножены автоматически на 369 условий.', '',
        'Это определения тестов существующих work IDs, **не новые задачи реестра и не выполненные runtime-тесты**. '
        'Закрывается только фиксация плана P15.C334.01; реализация и приёмка P15.C334.02…04 остаются открыты.', '',
        '## Как выполнять и читать результаты', '',
        'Каждый сценарий/вариант проверяется для применимого exact media profile и конкретной редакции. '
        'Один representative fixture не закрывает остальные строки. В отчёте обязательны scenario ID, variant ID, '
        'media row/fixture ID и edition. Нет capability — честный открытый результат, а не N/A положительного требования.',
        'Общие предпосылки: частный профиль, нормальный локальный fixed drive, точные generation/reader/resource IDs, '
        'подтверждённые диапазоны и версии компонентов. Плеер читает только опубликованные данные, '
        'не переписывает/удаляет writer inputs, не получает cookies и не скачивает источник повторно. '
        'Нет неявного transcode, смены языка или качества; manual pause выше автопродолжения.',
        c['executionPolicy']['incompleteProof'],
        'Этапы доказательств: контракт/admission → native/worker I/O → реальный decoder до complete → '
        'отдельный видимый/слышимый вывод на ОС → отдельный разрешённый Harvester E2E. '
        'Null renderer, screenshot, успешный collector, SHA файла или корректный JSON не заменяют следующие этапы.',
        'Три независимые оси status: playback (accepted/preparing/ready/playing/paused/waiting/error), '
        'processing mode (native-progressive/progressive-remux/post-download/unsupported), release state '
        '(активен/ожидается/реально освобождён). Названия здесь семантические; точные новые wire reasonCodes '
        'ещё должны быть согласованы по P14.C327.01. Ack не равен playing, playing не равен visible output, '
        'ack Stop не равен закрытию handles.', '',
        '## Метрики и условия допуска', '',
        '| Проверка | Требование |', '|---|---|',
        '| Старт при достаточном буфере / resume | ≤3 s / ≤2 s на объявленном reference profile; cold launch и подготовка отдельно |',
        '| Pause/Stop/Cancel UI ack / real local release | ≤200 ms / ≤2 s; при stalled OS I/O не выдавать false released |',
        '| Стабильность | ≥100 циклов; ≥2 h soak; series RAM/CPU/cache/handles/threads/readers/stalls/dropped frames |',
        '| RAM, очереди, workers, cache/temp, scan, retention | Численные budgets заранее по профилю, P15.C344.05 открыт; этот каталог не выдумывает значения |',
        '| Software A/V | Reference frame/PCM windows и рациональные timestamps; без накопленного drift |',
        '| Физический A/V | Отложено: ≤80 ms absolute, ≤40 ms drift/30 min после согласования стенда |',
        '| JSON / старый буфер | ≤65536 bytes; legacy 10/5/1 s, короткий completed запускается сразу; adaptive только opt-in bounded |', '',
        'Новые player/SDK сценарии выполняются эталонным writer. **Harvester не меняется**; '
        'его full E2E — внешнее условие P16, прежний узкий рабочий Linux preview сохраняет свой статус. '
        'Публичные сервисы проверяются только на законных доступных входах, иначе BLOCKED с реальной причиной. '
        'E5 live/event требует отдельного согласования. Физическое оборудование, network/removable FS '
        'остаются отложенными; Wayland, analog TV и дисковые меню исключены текущими указаниями. '
        'Этот каталог не разрешает запуск этих испытаний или публикацию релиза.',
        'Тесты не меняют микшер/desktop session. Classic до первого тестового запуска: '
        '`ContextMenuPrompted=1`, `ContextMenuEnabled=0`, сравнение HKCU commands/icons до/после. '
        'После создания страницы Formats не Apply/OK. INI и личные файлы установленных приложений сохраняются.', '',
        '## Полнота исходного ТЗ и дополнения', '',
        'Оба неизменённых текста покрыты по нормативным разделам: 14 старых и 13 новых; '
        'раздел 14 дополнения содержит справочные ссылки. В JSON у каждого раздела SHA256, '
        'точный line span и scenario IDs. Отдельно привязаны F-01…04, все FX-01…14, AT-01…16 '
        'и по десять итоговых критериев каждого ТЗ.', '',
        '| Документ / раздел | Сценарии групп |', '|---|---|']
    for source in c['sources']:
        for section in source['sections']:
            groups = sorted({id.split('.')[0] for id in section['scenarioIds']})
            lines.append(f"| [{Path(source['path']).name}]({Path(source['path']).name}) §{section['number']}: "
                f"{section['title']} | {', '.join(groups)} |")
    lines += ['', '| Пункт аудита | Контроль |', '|---|---|']
    for key, refs in c['auditCoverage'].items():
        lines.append(f"| {key} | {', '.join(refs)} |")
    lines += ['', 'FX-14 (общие этапы доказательств): ' +
        ', '.join(c['frameworkRequirements']['FX-14']) + '.', '',
        '| Итоговый критерий §13 (old — 25 октября; new — 22 ноября) | Контроль |',
        '|---|---|']
    for key, refs in c['finalCriteriaCoverage'].items():
        lines.append(f"| {key} | {', '.join(refs)} |")
    lines += ['', '## Каталог сценариев', '',
        'В каждой строке **все** варианты обязательны отдельно; ожидаемый результат применяется '
        'к каждому. Платформенные исключения перечислены явно. По всем строкам LQ/WQ/WC — '
        'NOT_TESTED этого нового определения, не отрицание прежних ограниченных runtime-доказательств.']
    for group, info in c['groups'].items():
        lines += ['', f"### {group}: {info['title']}", '',
            'Требования: ' + ', '.join(info['requirements']) + '.', '',
            '| ID / владелец | Условия и действия | Ожидаемый результат / доказательство |', '|---|---|---|']
        for s in c['scenarios']:
            if s['group'] != group:
                continue
            variants = []
            for v in s['variants']:
                app = s['variantApplicability'][v]['editions']
                suffix = '' if set(app) == EDITIONS else ' [' + ', '.join(app) + ']'
                variants.append(v + suffix)
            cells = [s['id'] + '<br>' + ', '.join(s['registryOwners']),
                ' → '.join(s['actions']) + '<br>Варианты: ' + ', '.join(variants),
                '<br>'.join(s['expected']) + '<br>Evidence: ' + ', '.join(s['evidenceKinds']) +
                '<br>Допуск: ' + s['executionGate']]
            lines.append('| ' + ' | '.join(v.replace('|', '\\|').replace('\n', ' ') for v in cells) + ' |')
    lines += ['', '## Пакет доказательств одного запуска', '',
        ', '.join('`' + f + '`' for f in c['requiredRunEvidence']) + '.',
        'Пропуски неприменимых полей объясняются, обязательные для конкретного этапа поля не подменяются нулями. '
        'В положительном media-run фиксируются физически неполные размеры на старте, реальные append, '
        'decoder progression ≥10 s до complete. В negative-run проверяется точная ожидаемая причина, '
        'безопасность I/O, отсутствие падения и ложного playing/released. У source/service — реальные '
        'format/protocol IDs без секретов. У failed/SKIP/BLOCKED — причина, native exit и фактическая ОС.',
        'Результат validator ниже подтверждает только согласованность этого плана. '
        'Последующее добавление доказательств привязывается к тем же IDs, не создаёт новую задачу за каждый повтор.', '',
        '## Проверка и следующий шаг', '',
        '`python3 -B tools/verify_progressive_acceptance_scenarios.py --self-test`',
        '`python3 -B tools/progressive_expanded_media_matrix.py`',
        '`python3 -B tools/verify_progressive_media_matrix.py`',
        'Проверяются источники/матрицы, все связи/редакции, expected results, terminal work IDs, '
        'платформенные границы, метрики и разделение видов доказательств. Замороженный SHA не даёт '
        'незаметно убрать вариант; изменение объёма требует явной revision.',
        'Следующий пункт из реестра — **P15.C146.01**: свести и проверить waiting/replay/replacement/re-arm/failure '
        'сценарии поддержанного continuous корпуса. Начать со сценариев AT-04.HEARTBEAT-LOSS, '
        'AT-10.STOP-CLOSE/REARM-REPLAY/REPLACEMENT-LOST-START и AT-11.* на существующих admitted profiles; '
        'не повторять реализацию всех контейнеров ради одного прогона.', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true', help='Reject malformed plan controls')
    parser.add_argument('--write-doc', action='store_true', help='Render readable Markdown only')
    args = parser.parse_args()
    c = read(CATALOG)
    registry = read('docs/FoxicMPWorkRegistry.json')
    trace = read('docs/FoxicMPExpansionTraceability-2026-11-22.json')
    summary = validate(c, registry, trace)
    if args.self_test:
        summary['negativeControlsRejected'] = negative_controls(c, registry, trace)
    rendered = render(c, summary)
    path = (ROOT / CATALOG).with_suffix('.md')
    if args.write_doc:
        path.write_text(rendered)
    else:
        require(path.read_text() == rendered, 'Readable catalog differs; review and render --write-doc')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
