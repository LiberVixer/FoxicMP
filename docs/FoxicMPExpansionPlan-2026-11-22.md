# Расширение progressive: принятый план от 22 ноября 2026

## Изменение объёма 23 ноября 2026

Для просмотра загрузок Harvester действуют только Linux Qt и Windows Classic.
Актуальное [ТЗ 1.1](foxicmp-expansion-spec-20261123-ru.md) и
[машинный пересчёт](foxicmp-integration-scope-20261123.json) имеют приоритет
над прежними требованиями трёх редакций ниже. Windows Qt больше не запускается
для этой приёмки; прежние результаты сохранены как история. Его standalone
функции, установку и пользовательские настройки эта поправка не отменяет.

619 строк дают 1238 активных ячеек вместо 1857; профили 143 — 286 вместо 429;
поведенческие варианты — 729 ячеек вместо 1093 (368 применимых вариантов,
106 шаблонов). Это разные знаменатели, не новые задачи и не новые PASS.
P16.C350.02 снят с явной причиной, а не выполнен. Frozen-каталоги и исходное
ТЗ 1.0 не переписаны. Проверка: `python3 -B tools/verify_harvester_integration_scope.py`.

## Историческая база и выполненные этапы

Основание — [полученное ТЗ 1.0](foxicmp-expansion-spec-20261122-ru.md).
Это уточнение общего плана FoxicMP, а не новый независимый проект.
Цель: смотреть исходные дорожки во время скачивания, до склейки, без второй
загрузки, с корректными ожиданием, звуком, главами и выбранными субтитрами.
Применимость: Linux Qt (LQ), Windows Qt (WQ), Windows Classic (WC).
Harvester в этой задаче не меняется.

## Выполнено после принятия плана

22 ноября: [P11.C292.01 завершён](ProgressiveOptionalCover.md).
[Отчёт LQ/WQ/WC](ProgressiveOptionalCoverValidation-2026-11-22.json): по шесть
runtime сценариев, включая H.264/AAC и AV1/AAC, без блокировки A/V обложкой;
Linux обновлён с backup и неизменным INI. Обложка принимается как metadata-only
ресурс, её файл не открывается и image rendering не заявляется. Это закрытие
адресного blocker, не всего FX-09.
Ни одного нового ID при этом исправлении не добавлено.

Также завершён **P02.FX02.01**:
[frozen матрица](ProgressiveExpandedMediaMatrix-2026-11-22.md),
[JSON](ProgressiveExpandedMediaMatrix-2026-11-22.json),
[проверка](ProgressiveExpandedMediaMatrixValidation-2026-11-22.json).
Зафиксированы 619 тестовых строк и 1857 ячеек редакций; параметры video/audio,
упаковка, индексы, clocks, ограничения и существующие владельцы работ явные.
Пять точных M4A PASS каждой редакции перенесены из SDK1.107 с отдельными
доказательствами; остальные строки не принимаются по сходству или одному probe.
Прежняя матрица не изменена, новых work IDs не добавлено, runtime не запускался.
Также завершён **P15.C334.01**:
[каталог остальных сценариев](ProgressiveAcceptanceScenarios-2026-11-22.md),
[машинное определение](ProgressiveAcceptanceScenarios-2026-11-22.json),
[проверка](ProgressiveAcceptanceScenariosValidation-2026-11-22.json).
Зафиксированы 106 сценариев / 369 вариантов условий по обоим ТЗ:
все FX-01…14 и AT-01…16, F-01…04 и 20 итоговых критериев приёмки.
Expected results, evidence, terminal work IDs и платформенные границы явные;
619 форматных строк остаются в прежней матрице, без её изменения или
автоматического перемножения. Все новые scenario outcomes — NOT_TESTED.
Новых задач реестра нет; закрыто определение сценариев, не их выполнение.
Также завершён **P15.C146.01**:
[canonical lifecycle-регрессия](ProgressiveContinuousCorpusResilience-2026-11-22.md),
[доказательства трёх редакций](ProgressiveContinuousCorpusResilienceValidation-2026-11-22.json).
Для всех 29 существующих continuous modes проверено по шесть сценариев на
редакцию: ожидание/пополнение/manual pause, та же загрузка с новым reader,
lost replies и replay, замена, required-track/resource failure и worker death.
Исправлены EOF/complete race и ограниченное наблюдение OS-exit после pipe failure.
Положительные результаты — 522 distinct сценария; native exits принятых
профилей 0. Исходный общий Windows driver 1 и целевой повтор Qt 0 сохранены
с явным объяснением тестового transient-buffering, без смены бинарников.
Linux обновлён атомарно, Windows installations и HKCU сохранены.
Это не приёмка всех guard-параметров, физического вывода, shutdown/soak или
расширенной media matrix. Полный E0 baseline ещё открыт.
P15.C345.01…03 завершены в отдельных отчётах:
[completed files](ProgressiveCompletedFiles-2026-11-22.md),
[пользовательские профили](ProgressiveProfilePreservation-2026-11-22.md),
[shell/IPC изоляция](ProgressiveShellIpcIsolation-2026-11-22.md).

P15.C344.05: [численные бюджеты перед stress/soak](ProgressiveResourceBudgets-2026-11-22.md)
зафиксированы в [JSON](ProgressiveResourceBudgets-2026-11-22.json): 143+619 строк,
2286 отдельных ячеек LQ/WQ/WC, RAM/cache/temp/handles/threads/workers/очереди,
CPU и задержки. Уточнены 32/8 MiB growth, прогрев,100 циклов,≥7200 s playing
и late idle; все runtime outcomes NOT_MEASURED. Нынешние continuous caps
не допускают приёмку одного двухчасового reader; aggregate same-PID серия
учитывается отдельно. Production/Harvester не менялись, новых work IDs нет.
C344.01…04 и полная expanded приёмка открыты.

P02.C148.01: [production packet demux](ProgressivePacketDemux-2026-11-22.md)
подключён к общему confirmed ResourceSource и asynchronous preparation LQ/WQ/WC.
17 hints / 19 входов каждой редакции, compressed payload/config/side data;
7512 Linux и7230 Windows native packets сверены с собственными bounded ffprobe.
Normal app exits0; [отчёт](ProgressivePacketDemuxValidation-2026-11-22.json)
сохраняет исходные duration/discovery/transport отказы и точные коды.
Лимиты не повышены, старый root capabilities не расширен; новый opt-in
capability запрашивается отдельно. Linux обновлён с backup,727 остальных файлов
и Windows installed trees/HKCU сохранены. Это подготовка пакетов, **не** новые
playback-профили или619-row acceptance. Harvester не менялся, новых IDs нет.
P02.C148.02: [decoder adapters](ProgressivePacketDecoderAdapters-2026-11-22.md)
подключены в LQ/WQ/WC: confirmed packets → memory MP4/Matroska/MP3 → штатные
libmpv/DirectShow decoders, без открытия частичного исходника обычным файлом.
19 полных входов и1 физически неполный MP4 каждой редакции, pause/seek/resume/cancel,
normal app exits0; native PCM/frame proof и отдельные Qt host/Classic graph проверки.
Новый путь — bounded clip, continuousPlayback=false; generic append и расширенная
619-row приёмка остаются открытыми. Linux EXE+2workers обновлены с backup,
726 остальных файлов и профиль сохранены. Harvester не менялся, новых IDs нет.
Следующий пункт — **P02.C148.03: limits/cancel/malformed/EOF каждого нового пути**.

## Что установлено при анализе

1. Большинство требований уже есть в реестре. Новые формулировки FX/AT привязаны
   к прежним IDs в [машиночитаемой трассировке](FoxicMPExpansionTraceability-2026-11-22.json).
   Повторная проверка добавляет доказательство к существующему ID.
2. В `shared/progressivefmp4bridge.h`, `Fmp4V2Bridge::map`, проверяется равенство
   числа ресурсов и дорожек. Это подтверждает описанный в ТЗ блокер: отдельный
   cover resource может отклонить весь separate A/V сеанс. Снять только эту
   проверку недостаточно: optional-вложения должны остаться ограниченными,
   безопасными и изолированными от required A/V.
3. [Новый отчёт разработчика Harvester](foxicmp-linux-integration-20261121.md)
   сообщает о действующем Linux preview: H.264/AV1 + AAC, главы, полные SRT,
   повторное открытие. Это более позднее состояние, чем ранняя проверка
   отключённого Linux-адаптера. Результаты отчёта приняты как внешнее
   доказательство в указанных границах, без нового runtime PASS этого анализа.
4. Реальный YouTube H.264/AAC и длинные SRT проверялись на Linux частичным
   просмотром. AV1/reopen — также на сгенерированном HTTP-материале.
   Это не полная загрузка двухчасового ролика, не Windows-приёмка и не
   подтверждение всех сочетаний контейнеров.
5. Лимит полных SRT 4 МиБ / 65 536 событий уже реализован в общем коде;
   новые Windows-бинарники с этим изменением ещё не проверены. Растущие
   субтитры и отдельный профиль сверх лимита остаются работой.
6. Узкий admission Harvester не равен возможностям FoxicMP. Уже реализованные
   native/continuous профили сохраняются; расширение начинается с их
   инвентаризации, а не повторной разработки.

Полученные документы скопированы без изменения текста. Их SHA256, HEAD,
хеши исходного dirty дерева и путь к локальному diff сохранены в
[снимке исходного состояния](FoxicMPExpansionBaseline-2026-11-22.json).
Старое ТЗ по ссылке `foxicmp-progressive-technical-spec-ru.md` в полученном
документе соответствует местному
[ProgressiveTechnicalSpec-2026-10-25.ru.md](ProgressiveTechnicalSpec-2026-10-25.ru.md).
Снимок исходников не заменяет регрессионный прогон E0.

Проверка согласованности плана:
`python3 -B tools/verify_foxicmp_expansion_plan.py`;
прежней медиаматрицы: `python3 -B tools/verify_progressive_media_matrix.py`;
иерархии и счётчиков: `python3 -B tools/foxicmp_work_status.py`.
Проверяются FX/AT, ссылки на IDs, исходный SHA256, зависимости этапов и
отсутствие неподтверждённого PASS. Отрицательные контроли отдельно проверяют
пропуски FX/AT, неизвестный ID, изменение источника, цикл этапов, выдуманный PASS
и выход пути за корень. Результаты: [отчёт планирования](FoxicMPExpansionValidation-2026-11-22.json).

При проверке устранена старая рассинхронизация `contractDigests` в медиаматрице:
строго подтверждено, что три хеша common/Qt/Classic отличаются только сменой
`subtitles.sizeLimitBytes` с 524288 на 4194304. Синхронизированы только эти
хеши с уже изменённым кодом. Перечни profiles/families/layouts и их статусы
не расширены; Windows long-SRT runtime остаётся NOT_TESTED.

## Инвентаризация требований

«Ограничено» означает наличие проверенных узких профилей, но не готовность
всего FX. «Не проверено» не означает, что функция отсутствует. Ни один FX
целиком не закрывается только этим документом.

| Требование | Текущее состояние | Оставшаяся работа |
|---|---|---|
| FX-01: чтение/demux | Ограничено: native и managed continuous paths | Общий backend через confirmed I/O для оставшихся входов, EAGAIN/reopen, отмена, независимая сверка payload и timestamps |
| FX-02: форматы | Прежняя матрица сохранена; 619 расширенных строк frozen по P02.FX02.01 | Реализовать и проверить открытые exact rows; определение профиля не равно playback PASS |
| FX-03: неполные структуры | Ограничено: head/tail MP4, WebM/MKV, TS в опубликованных профилях | Оставшиеся индексы, partial structures, codec-state, PAT/PMT/discontinuity, пределы сканирования и identity |
| FX-04: HLS/DASH | Ограничено: конечные сегментные профили | VOD gaps/Period/init/rebasing, сохранение audio state, длинные каталоги; live отдельно E5 |
| FX-05: буфер | Имеется базовая политика 10/5/1 s в ограниченных путях | Общий required-stream interval во всей матрице; capability и ограниченная адаптивная политика, асимметрия и паузы writer |
| FX-06: seek | Имеются growing/queued seek и UI ожидающей цели в ограниченных путях | Остальные пути, keyframe/preroll, SDK range requests с отменой/deadline и безопасное ожидание без writer capability |
| FX-07: A/V | Проверены отдельные CFR/VFR/Opus/AAC профили | Остальные clocks/offsets/priming, скорости и смены; decoded frames/PCM; физический стенд остаётся отложенным |
| FX-08: субтитры | Полные UTF-8 SRT; новый long-SRT runtime подтверждён только LQ | Растущие/embedded/JSON3/SRV, UTF-16, styles, indexed профиль сверх лимита; WQ/WC long-SRT regression |
| FX-09: metadata | Writer title/chapters работают; extra-cover metadata-only admission исправлен по P11.C292.01 | Отдельно проверить bounded image rendering/attachments, late revisions, приоритет container/writer, rotation/color metadata; metadata-only proof не закрывает renderer |
| FX-10: audio tracks | Ограниченные multi-audio пути | Muxed/segmented и late optional tracks, выбор нужных данных, ошибки и синхронизация без скрытой смены языка |
| FX-11: lifecycle | Есть leases/receipts/reopen в ограниченных путях | Остальной корпус crash/replacement/finalization, проверенный final handoff; история по media identity с явным сроком хранения |
| FX-12: ресурсы/безопасность | Есть ограниченные guards и частные stress-прогоны | Остальные UI-blocking пути, численные бюджеты, ownership/IPC/logs, actual decoder fallback, ≥2 h измерений |
| FX-13: SDK/status | Есть публичный SDK, legacy и schema 2 | Совместимые новые capabilities; три независимые оси состояния; SDK examples, ranges, paging и достоверные shipped capabilities |
| FX-14: приёмка | Есть прежние частные доказательства | AT-01…16 по применимости, отдельные LQ/WQ/WC результаты, offline fixtures, длительные/негативные/реальные прогоны |

Для каждого точного профиля E0 зафиксировать независимо: реализацию
`имеется / ограничено / отсутствует`, доступность в SDK, доступность в Harvester
и доказательства LQ/WQ/WC. Пока расширенная конечная матрица не заморожена,
обобщённое перечисление семейств не является допуском новых profiles.

## Порядок исполнения и зависимости

Сроки задаются проверяемыми этапами, без выдуманных календарных оценок.
Точный следующий исполнимый ID выдаёт `tools/foxicmp_work_status.py`.
Новая приоритетная очередь явно записана в `priorityOrder`; прежние IDs
и доказательства не удаляются.

| Очередь | Пункт / этап | Условие завершения |
|---|---|---|
| 1 | P11.C292.01: extra cover не ломает separate A/V | Валидный сеанс с cover проходит; повреждённый/растущий cover даёт изолированное предупреждение/ожидание; required A/V и проверка identity не ослаблены; LQ/WQ/WC отдельно |
| 2 | P02.FX02.01 и P15.C334.01: определения E0 завершены | 619 media rows и 106 остальных сценариев / 369 вариантов frozen; expected results и правила доказательств определены, фактический E0 regression baseline остаётся этапом 3 |
| 3 | P15.C146.01, P15.C345.01…03: E0/E1 regression baseline | Waiting/replay/replacement/re-arm/failure прежнего корпуса, обычные файлы, новые long-SRT Windows, INI/HKCU/IPC — отдельные результаты трёх редакций |
| 4 | E1: безопасная основа FX-01/03/05/07/11/12/13 | Confirmed I/O без holes bypass, waiting не EOF, bounded cancel/reopen; непротиворечивые states и совместимый SDK. У каждого нового пути есть отрицательные тесты и числа лимитов |
| 5 | E2: массовые интернет-профили | Конкретные MP4/WebM/MKV/TS строки, VOD HLS/DASH и seek; минимум 10 s реального воспроизведения до complete, новые bytes поступают во время просмотра |
| 6 | E3: FX-08/09/10 и локальные варианты | Растущие/embedded субтитры, chapters/covers/fonts, multi-audio; затем оставшиеся MOV/audio/AVI/FLV/MPEG-2/MPEG-4 Part 2 после инвентаризации |
| 7 | E4: ресурсы и окончательная приёмка | ≥100 циклов, ≥2 h просмотра, A/V frame/PCM, RAM/CPU/cache/handles/threads; SDK и три сборки; E2E Harvester отдельно от player-only |
| 8 | E5: live/event | Отдельно определённые обязательные live rows/window/edge/retirement/reconnect. Не включать capability до доказательства; не блокировать конечный VOD выпуск неподтверждённым обещанием live |

Приоритет extra-cover — адресное исправление уже воспроизводимого блокера
текущего Linux-подключения, а не перенос всего FX-09 перед E1. После него
идёт матрица и регрессии; массовые форматы раньше редких. Реализация общего
Qt-кода одна, но испытания каждой ОС отдельные. В Classic сохраняются
DirectShow/MFC, штатный интерфейс, тёмная тема, переводы и клавиши.

Не начинать отдельный самописный demux для каждого расширения. Для каждого
нового пути сначала определить confirmed-resource adapter к существующему
backend и характер временного недостатка данных. Continuous remux допустим
в управляемом worker без перекодирования и изменения оригиналов.

## Условия приёмки, которые нельзя заменить счётчиком

На каждую новую строку: metadata admission, native/worker, затем реальный
плеер и decoder I/O. Нужно ≥10 s монотонного просмотра с неполными required
ресурсами и пополнением подтверждённых данных в это время. Полностью скачанный
файл, которому искусственно урезали манифест, не является единственным
доказательством. PASS одной ОС не переносится на другую.

В матрице сохраняются отдельные `PASS / FAIL / BLOCKED / NOT_TESTED` по LQ/WQ/WC.
N/A допустим для физически невалидной комбинации с обоснованием; отсутствие
декодера у обязательного профиля — ограничение, не N/A. Видимый/слышимый вывод
и software frame/PCM сравнение фиксируются раздельно.

Численные цели: ready-start ≤3 s, resume ≤2 s, UI acknowledgment Pause/Stop/Cancel
≤200 ms, стандартный local reader release ≤2 s. Cold launch/remux preparation
и реальное закрытие дескрипторов измеряются отдельно. Для каждого профиля
до прогона использовать [зафиксированные RAM/cache/handles/workers/queue/time budgets](ProgressiveResourceBudgets-2026-11-22.md)
и записать конфигурацию эталонного ПК. Неподтверждённая отмена системного I/O не означает `released`.
Снимать пики сразу после Stop и поздний idle, а не только конечную память.

Каждое доказательство содержит commit + dirty diff, SHA256 EXE/worker/backend,
fixture hash, test ID, редакцию/ОС, expected/actual, точный exit code,
monotonic timings и receipts. Signed URLs/cookies/credentials исключены.
Скриншоты не заменяют byte/timeline/decode proof. Старые отчёты сохраняются.

API сохраняет CLI/v1/schema 2/sessionDirectory/leases, предел JSON 65 536 bytes.
Дополнения — через capabilities; большие индексы, главы, SRT — локальные
проверенные ресурсы или paging. Playback, processing mode и release — разные
оси. Range-request acknowledgment не публикует bytes; без writer capability
плеер ждёт, не начинает собственную загрузку. Adaptive buffer не меняет
качество/дорожку и не снимает ручную паузу. Финальный файл принимается только
по проверенной identity, а история связывается с media identity, не CDN URL.

## Что добавлено в реестр

| ID | Тип добавления | Основание |
|---|---|---|
| P02.FX02 | decomposition | Отдельная ветвь расширения, чтобы не переоткрывать уже принятую прежнюю матрицу P02.C149 |
| P02.FX02.01 | decomposition | Отдельно заморозить расширенную матрицу FX-02; прежняя frozen matrix не объявляется неверной или незавершённой |
| P06.C258.04 | new-requirement | Совместимый adaptive capability и ограниченные настройки при сохранении 10/5/1 s |
| P06.C258.05 | new-requirement | Реализовать и проверить адаптивную политику bitrate/rate/stall history/min/max без смены качества и ручной паузы |
| P10.C283.04 | new-requirement | Проверяемый indexed/paged subtitle профиль сверх 4 МиБ / 65 536 событий без снятия прежних лимитов |
| P13.C308.05 | new-requirement | Согласовать устойчивую media identity, обмен позицией и retention истории |
| P13.C308.06 | new-requirement | Сохранять/восстанавливать историю по этому контракту независимо от temporary path/CDN URL, с независимыми профилями |
| P15.C368.04 | new-requirement | Измерить UI acknowledgement ≤200 ms отдельно от release |
| P15.C344.05 | decomposition | Зафиксировать численные resource budgets по профилям до stress/soak |

Все новые листья остаются открытыми. Работа extra-cover, fonts, JSON3/SRV,
range requests, финальный handoff и основная матрица уже учитывались — новых
дублирующих задач для них нет. Дочерние строки медиакорпуса являются тестами
существующего требования, а не автоматически новыми задачами. Новая функция
или забытая часть расширения добавляется явно с причиной.

## Внешние условия и поставка

Harvester не редактировать. Его новые range/final-handoff возможности передаются
как SDK + reference writer + инструкция в чат загрузчика. Известные Linux
E2E результаты сохраняются; недостающий E2E объём и Windows-интеграция остаются
отдельными внешними условиями P16. Наличие Linux bridge не закрывает весь P16.

Физический A/V стенд (80 ms absolute / 40 ms drift за 30 min), HDR/оборудование,
network/removable admission остаются отдельно отложенными, Wayland исключён.
Приватный local-cache fallback не даёт допуска к network FS с ослабленными
правами. Live E5 запланирован отдельно и не считается готовым.

Итог: три проверенные сборки из одного зафиксированного состояния исходников,
SDK, fixtures/матрица/AT-отчёты, версии и лицензии backend, инструкции установки
и отката. После каждой новой проверенной версии Linux — атомарное обновление
с backup и неизменным INI. Изменения этого плана — документационные: сейчас
не требуют сборки, переустановки и публикации релиза.
