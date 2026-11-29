# Progressive: численные бюджеты перед длительными тестами

22 ноября 2026. **P15.C344.05, редакция бюджета 1.**
Область: Linux Qt (LQ), Windows Qt (WQ), Windows Classic (WC).
Основание: [ТЗ, §10.1](foxicmp-expansion-spec-20261122-ru.md), FX-12 и AT-15.

Это утверждённые до измерений **критерии приёмки**, а не новые runtime-квоты
или результаты тестирования. У всех трёх редакций результат по этому бюджету
**NOT_MEASURED**. Код плееров, установки и Harvester не меняются. Поэтому
сборка, установка и повторное изменение пользовательских профилей не нужны.

Нормативное определение: [JSON](ProgressiveResourceBudgets-2026-11-22.json).
Его canonical SHA256:
`938c601d449368e3515721a3fe7f4a4f32ef7c1567ee663f1b82424c6825f148`.
[Валидатор](../tools/verify_progressive_resource_budgets.py) проверяет определения,
полноту и отрицательные контроли; [отчёт](ProgressiveResourceBudgetsValidation-2026-11-22.json)
не является свидетельством воспроизведения.

## Привязка к профилям

Каждая из **143** строк прежней bounded-матрицы и **619** строк расширенной
матрицы имеет явную запись namespace/ID → класс бюджета → три редакции.
Итого 762 записи, 2286 ячеек бюджетов. Это строки корпуса, **новых work IDs нет**.
Старые и новые строки остаются в отдельных пространствах имён; они не
объединяются и не подменяют доказательства друг друга.

Классы: audio, video, heavy-video; для каждого есть native и remux вариант.
Heavy-video включает HEVC, AV1 и 10-bit video. Прежние standalone-профили —
audio; остальные прежние профили — video/heavy-video по явному codec ID.
Расширенные строки используют зафиксированный videoProfile; отрицательная
строка получает тот же бюджет ресурсов, но ожидаемый отказ вместо playing.

Бюджеты не доказывают поддержку ещё не реализованной строки. Её исходный
NOT_TESTED, processingPath и workOwners сохраняются. Frozen definitions
проверяются независимо от editionResults: будущий FAIL/PASS добавляет
доказательство, а не меняет задним числом лимиты. В JSON сохранены также
SHA256 исходных снимков документов для аудита.

## Стенд и условия измерения

До запуска записать CPU/model/logical count, RAM, ОС/build, путь/тип диска,
свободное место, decoder/backend/driver/output versions, commit и dirty diff,
хеши EXE/workers/backend, профиль и fixture manifests, codec/размер/fps,
частоту/каналы звука, точные confirmed ranges и process birth IDs.

Референсная область: локальный SSD, не менее 4 GiB свободного места сверх
корпуса загрузчика, RAM ≥8 GiB, 4–32 logical CPU, программный декодер.
За пределами области — NOT_TESTED с причиной, а не автоматическое увеличение
бюджета. Расширенная матрица задаёт video 320×180 или 720×576, до 30 fps,
8/10 bit. У прежних профилей сохраняется точная конфигурация их fixture.
Эти пределы не означают приёмку произвольных UHD/HDR/GPU входов.

Тесты используют частные профили и рабочие каталоги; Linux — частные X11,
D-Bus и PulseAudio. Настройки установленного плеера, микшер, мониторы,
регистрация и соседние установки защищены прежними правилами. Wayland,
физический A/V, диски/ТВ/оборудование и network/removable FS остаются отложены.

## Память: абсолютный предел и рост

Все значения в таблице — **MiB = 1048576 bytes**, отдельно для RSS и private
метрики главного процесса. Каждый предел применяется и к native, и к remux.

| Класс | LQ | WQ | WC |
| --- | ---: | ---: | ---: |
| Audio | 512 | 640 | 512 |
| Video | 1024 | 1024 | 768 |
| Heavy-video | 1280 | 1280 | 1024 |

Это консервативные верхние границы для GUI/backend/буферов, выбранные до
прогона, без заявления о текущем потреблении. Отличие audio/Qt/Classic
учитывает разные backend и загрузку библиотек; одинаковый предел роста
сохраняется для всех классов и редакций.

- Каждый дочерний процесс: RSS ≤512 MiB и private ≤512 MiB.
- Не более четырёх одновременно принадлежащих плееру дочерних процессов,
  включая probe, remux, ещё завершающиеся workers и их потомков.
- Предел дерева: main limit + 4×512 MiB; все owned descendants учитываются,
  даже если основной процесс выглядит стабильным. Это верхняя граница,
  а не разрешение создавать четыре worker на каждый вход.
- После прогрева рост RSS и private ≤32 MiB; между равными окнами второго
  и третьего повторных сеансов ≤8 MiB. У долгоживущего дочернего worker
  рост каждого показателя ≤8 MiB. Короткоживущие children проверяются по
  пику каждого запуска и обязательному исчезновению, а не по разнице PID.
- Нельзя применять старый общий допуск 256 MiB вместо строгого 32/8 MiB
  [Linux gate](../tests/progressive_av_memory_acceptance.py). Прежние
  [Linux замеры](ProgressiveLinuxMemory.md) и [Classic замеры](ProgressiveClassicCurrentResources.md)
  дают основание для выбора метода, но не новый PASS для текущего бюджета.

Linux: `/proc` VmRSS/RssAnon, fd, Threads, CPU. Windows: WorkingSetSize,
PrivateUsage, GetProcessHandleCount, threads и CPU times. RssAnon — resident
anonymous, PrivateUsage — private commit: эти величины не взаимозаменяемы.
Сумма RSS дерева консервативна и может повторно учитывать shared pages.
Внешний загрузчик, test host и desktop/compositor записываются отдельно.

## Handles, threads, workers и очереди

| Предел на главный процесс | LQ | WQ | WC |
| --- | ---: | ---: | ---: |
| fd / handles | 256 fd | 2048 handles | 2048 handles |
| Threads | 128 | 128 | 96 |
| fd / handles каждого child | 128 fd | 256 handles | 256 handles |
| Threads каждого child | 32 | 32 | 32 |
| fd / handles дерева, максимум | 768 fd | 3072 handles | 3072 handles |
| Threads дерева, максимум | 256 | 256 | 224 |

После прогрева: рост handles/fd ≤8 и threads ≤2 относительно равной фазы.
Это дополнительные проверки к абсолютным пределам. Нельзя скрыть утечку
одного процесса общей суммой участников теста.

| Очередь / владелец | Численный предел |
| --- | ---: |
| Активное воспроизведение одного main | 1 |
| Pending seek одного playback, новые запросы заменяют прежний | 1 |
| Continuous update queue одного job | 8 |
| Owned child processes одновременно, включая retiring | 4 |
| Reader receipts одного session | 128 |
| Qt pending listen backlog | 16 |
| Classic pipe instances | 1 |
| Connected API clients одного main, цель приёмки | 16 |
| Source retirement slots / workers | 32 / 2 |
| Continuous retirement slots / workers | 8 / 2 |
| Qt engine retirement slots / workers | 16 / 2 |

Classic не имеет Qt engine pool: его DirectShow release проверяется через
собственные handles/threads/reader gates. Постоянные прогретые pool threads
могут оставаться, но занятые jobs/readers/children после нормального закрытия
и terminal cleanup должны стать нулём. Переполнение очереди должно дать
backpressure/отказ; недопустима незаметная неограниченная очередь.

## Cache и временные данные

| Ресурс | Предел |
| --- | ---: |
| Суммарный remux output одного controller | 64 MiB |
| Вход одного continuous job | 128 MiB |
| Пакеты одного continuous job | 50000 |
| Все owned temporary данные одного main | 128 MiB |
| Diagnostic logs одного main, входят в temp budget | 16 MiB |
| Catalog snapshot | 16 MiB |
| Выбранный SRT | 4 MiB |
| Cache roots / stores одного owner | 16 / 16 |
| Обычная IPC JSON line / read block | 65536 / 65536 bytes |

64 MiB — общий output бюджет controller, а не умножаемый лимит на reader.
Общий temp включает cache, scratch, journals и диагностические логи.
Файлы загрузчика и большой тестовый отчёт учитываются отдельно. Cache не
равен RSS; decoder buffers и индекс также входят в память процессов.

После закрытия всех readers и явного forget/owned cleanup: за ≤60 s нет
owned media cache bytes, занятых retirement jobs и unreleased child processes.
После одного Stop может оставаться bounded cache для повторного открытия.
Unknown/orphan roots сохраняют fences; удалять их или исходники загрузчика
ради прохождения теста нельзя. Зависший OS I/O не считается filesClosed.

## Задержки, CPU и качество

| Измеряемое событие | Верхний предел |
| --- | ---: |
| Достаточный confirmed playable buffer → фактический playing | 3000 ms |
| Достаточное пополнение → resume, если нет manual pause | 2000 ms |
| UI принял Pause / Stop / Cancel | 200 ms |
| Stop/cancel → доказанное local reader filesClosed | 2000 ms |
| API round trip, отдельно от UI ack | 2000 ms |
| Cold launch → API ready | 10000 ms |
| Активная init/probe/remux preparation, отдельно от ready | 10000 ms |
| Probe operation | 4000 ms |
| Continuous worker operation / heartbeat / lifetime | 10000 / 30000 / 3600000 ms |
| Достаточная metadata → ожидаемый negative reject | 4000 ms |

Точка старта ready/resume подтверждается независимо доступностью init и
декодируемого буфера, а не поздним флагом самого плеера. Playing доказывается
frame/PCM progression. UI ack и реальное filesClosed — разные события;
отсутствие UI-трассы не заменяется быстрым RPC. Ожидание исходных байтов,
manual pause и cold preparation записываются отдельно; неизвестную задержку
нельзя вычесть из времени release или назвать успешным закрытием.

CPU дерева, среднее за каждое 60 s окно: audio ≤1 core, video ≤2 cores,
heavy-video ≤4 cores; в любом 1 s окне ≤8 cores. Один core — одна CPU-second
на wall-second. Неожиданные stalls при достаточном буфере — 0,
необъяснённые dropped frames — 0. Преднамеренное starvation/failure не
маскирует отдельные resource/latency нарушения.

Программное сравнение с рациональным reference timeline: ошибка ≤2 ms,
накопленный drift ≤2 ms за 1800 s; отдельно frame order и PCM sample accounting
с codec delay/DiscardPadding. Это не физическая синхронизация speaker/screen.
Физические 80 ms/40 ms за 30 min остаются отложенным требованием.

## Как проводить длительный прогон

1. До старта закрепить SHA политики и manifest стенда/fixture, доказать, что
   количество пакетов, входные и выходные bytes укладываются в job caps.
   Недостаточная поддержка/ёмкость — NOT_TESTED/BLOCKED, не успешный smoke.
2. Прогреть 10 циклов, затем 60 s idle. Записать baseline каждого PID.
   Провести минимум 100 измеряемых start/cancel циклов в тех же процессах.
   Сравнить окна циклов 1–10, 31–40 и 91–100 в одинаковой фазе.
3. Основная выборка ≤1 s, максимально допустимый разрыв 2 s; вокруг Stop
   первые 2 s выборка ≤100 ms. Отдельные окна: immediate 0–2 s, settling
   2–30 s, late idle 30–60 s. Все абсолютные пики учитываются.
4. Для growth использовать max позднего окна минус min опорного окна.
   Сравнивать одинаковую фазу и объём fixture. Долгое воспроизведение:
   опорное playing окно 60–120 s после прогрева, позднее — последние 60 s.
   Повторные jobs сравнивать на одинаковом offset/объёме в 60–120 s playing.
   Для коротких циклов обязательно дождаться late idle 30–60 s.
5. Записать минимум 7200 s **playing**, ожидания и переходы отдельно. Сохранять
   samples, память main/children/tree, cache/temp, CPU, очереди, stalls,
   dropped frames, timestamps, release receipts и точные native exit codes.
   Недоступные счётчики/потерянные окна — NOT_MEASURED, не нулевые ресурсы.
6. Отдельно провести multi-reader: LQ×2 и WQ×2+WC×2, с индивидуальными
   бюджетами каждого main/tree и их суммой. Нельзя заменить это одним reader.

**Двухчасовой один сеанс и двухчасовая серия сеансов — разные результаты.**
Нынешний continuous worker ограничен одним часом, 50000 пакетами, 128 MiB
входа и 64 MiB выхода. Byte/packet caps могут сработать раньше часа.
Поэтому нынешний continuous путь не квалифицируется как один двухчасовой
reader. Для aggregate-прогона допускаются несколько bounded jobs в том же
main PID, каждый внутри исходных caps, с полным учётом промежутков и late idle.
Перезапуск приложения, allocator trim или backend reset ради стирания роста
не допускается. Короткая frozen fixture сама по себе не обеспечивает 2 h;
потребуется точный длительный производный fixture с теми же codec/profile
параметрами и проверкой ёмкости. Loop completed-file не заменяет progressive.

Это существующие работы P15.C344.01…04 и latency/release work IDs из JSON.
Их готовность, полная E0/media-приёмка и single-session ограничение не закрыты
фиксацией бюджета. Зависшее освобождение не становится PASS по таймауту.

## Что уже ограничено кодом, а что пока цель

`sourceGuards` JSON содержит пути и проверяемые anchors существующих guards:
input/output/packet caps, shared cache, reader/update/retirement bounds,
probe/continuous deadlines и Windows child Job memory limit.

Windows worker Job уже ограничен **1 GiB private commit на child**. Новый
acceptance ceiling 512 MiB строже; он не меняет Job quota. Для Linux здесь
не доказана эквивалентная OS memory quota. Общие main/tree RAM, CPU, active
clients, абсолютные threads/handles и весь temp budget — **цели измерений**,
а не уже существующие OS guards. Qt listen backlog 16 также не доказывает
квоту 16 на все активные соединения. Тест должен наблюдать эти границы;
отсутствующая телеметрия не даёт PASS.

Любой выход за лимит сохраняется как FAIL с raw samples и временем.
Нельзя задним числом ослабить бюджет и переписать отказ успешным результатом.
Новая revision требует причины, сохранения старой политики/SHA и исходных
измерений. Новые результаты не увеличивают число задач автоматически.

Проверка без запуска приложений:

```sh
python3 -B tools/verify_progressive_resource_budgets.py --write-report
```
