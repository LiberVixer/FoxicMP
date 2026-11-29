# Разбор всего реестра для практического preview

23 ноября 2026. Планирование: код плеера, Harvester и статусы исходного реестра не менялись.
[Ограниченное ТЗ](FoxicMPPracticalPreviewSpec-2026-11-23.ru.md) · [Все IDs в JSON](FoxicMPPracticalScope-2026-11-23.json).

Проверены все 655 IDs: 26 верхних задач, 268 подзадач, 361 подподзадача. Без двойного счёта родителей — 545 конечных пунктов.
Распределение ниже — решение об объёме, не новый статус done. Широкие IDs остаются открыты, если принята только их часть.

| Решение | Конечных пунктов |
| --- | ---: |
| Сохранить готовое | 329 |
| Историческое условие | 8 |
| Расширение после выпуска | 140 |
| Ограниченная приёмка | 51 |
| Внешний расширенный случай | 1 |
| Прежняя отсрочка | 12 |
| Внешнее Linux-подключение | 2 |
| Следующее Windows-подключение | 2 |

## Выводы по 26 направлениям

| ID | Направление | Готово / всего конечных | Решение |
| --- | --- | ---: | --- |
| P00 | Основа протокола и совместимость | 13 / 13 | Совместимость schema 2, SHA256, leases и существующие native paths — основа; не переписывать. |
| P01 | Общий растущий fMP4 | 5 / 5 | Использовать уже реализованные H.264/AV1 fMP4; прочие codecs сохранить без полной новой квалификации. |
| P02 | Demux и непрерывный remux контейнеров | 69 / 81 | Универсальные новые demux paths отложить. Честные states/admission проверить только R1–R6. |
| P03 | Обычный MP4 и индексы | 4 / 4 | R5 использует готовый индексированный MP4; произвольные индексы не добавлять. |
| P04 | Аудиокодеки и самостоятельные потоки | 21 / 36 | AAC-LC и Opus выбранных маршрутов; rare audio/multichannel/audio-only не расширять. |
| P05 | Непоследовательная запись и большие ресурсы | 6 / 16 | Confirmed bytes, hashes и запрет чтения holes обязательны; out-of-order и огромные каталоги отложить. |
| P06 | Временная шкала и буферизация | 104 / 118 | В выбранных маршрутах сохранить A/V, waiting и manual pause; adaptive buffer и весь fractional/VFR корпус не gate. |
| P07 | Конечные HLS/DASH | 8 / 20 | R6 получает от writer последовательный growing TS; общий HLS/DASH catalog/Period/gaps не требуется. |
| P08 | Смена качества и конфигурации | 0 / 6 | Не менять качество/config во время одного preview; исходный выбор качества сохраняется. |
| P09 | Динамические аудиодорожки | 4 / 13 | Одна исходная выбранная audio; late/multiple tracks не gate. |
| P10 | Субтитры и вложения | 1 / 20 | Complete UTF-8 SRT и безопасность optional ресурсов; растущие/embedded/styles/шрифты отложить. |
| P11 | Главы и метаданные | 3 / 10 | Сохранить title/известные главы; нет требования обложки, live chapters или HDR metadata расширения. |
| P12 | Live/event HLS и dynamic DASH | 0 / 8 | Live/event/dynamic DASH вне первого выпуска. |
| P13 | Жизненный цикл, I/O и безопасность | 24 / 49 | Local leases/release/cancel/error/security в R1–R6 обязательны; seamless final/history/full long-path matrix не gate. |
| P14 | API, интерфейс и диагностика | 8 / 19 | Правдивые capability/status и основные controls; paging/range requests/новый UI не gate. |
| P15 | Приёмка, ресурсы и задержки | 18 / 43 | Переиспользовать доказательства, повторить целевой corpus и практическую нагрузку; полную расширенную приёмку отложить. |
| P16 | Внешняя интеграция Harvester | 0 / 4 | Настоящий Linux Harvester обязателен отдельной задачей; Windows UI интеграция следующая. |
| P17 | Итоговые пакеты и GitHub release | 5 / 18 | Matching portable binaries+SDK+fixtures+licenses; MSI/new DEB/GitHub automation отдельная поставка. |
| H | Атрибуция четырёх исторических сбоев | 0 / 8 | Историю не переписывать; старые attribution условия не превращать в отсутствие нового воспроизведения. |
| F0 | Общая архитектура и три независимые редакции | 3 / 3 | Сохранить независимые три продукта и общий Qt. |
| F1 | Общие команды, defaults и профили | 5 / 5 | Профили/defaults/API совместимость сохранить, новые defaults не нормализуют старые INI. |
| F2 | Обе Qt-платформы и автоматическая проверка | 2 / 6 | Адресные проверки двух Qt OS; расширение CI/окружений не gate preview. |
| F3 | Интерфейс и управление семейства | 6 / 6 | Существующие интерфейс/управление сохранить; не открывать повторную переделку. |
| F5 | Мастер переноса библиотеки и предпочтений | 0 / 3 | Миграция библиотек не входит; прежняя отсрочка. |
| F6 | Мультимедиа и платформенные ограничения | 18 / 27 | Оборудование/Wayland/диски/ТВ сохраняют границы; новые устройства не искать. |
| F7 | Общий цикл сборки и версии семейства | 2 / 4 | Использовать действующие сборки; весь CI/package/release framework не gate. |

## Каждый конечный пункт

Глобальный статус отражает текущий реестр. G1–G10 — ссылки на ограниченные проверки, не добавленные work IDs.

### P00: Основа протокола и совместимость

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| P00.C028 | done | Сохранить готовое | Совместимые v1 start/update/complete и исправление sessionDirectory Classic — проверки. |
| P00.C029 | done | Сохранить готовое | Общий SDK/client, OS discovery/IPC и Windows Qt legacy/provider adapter в ограниченном профиле — проверки. |
| P00.C030 | done | Сохранить готовое | Модель v2, подтверждённые ranges, resource I/O и reader receipts — контракт. |
| P00.C031 | done | Сохранить готовое | Объявленные SHA-256 blocks и проверка перед чтением — контракт и границы. |
| P00.NATIVE.01 | done | Сохранить готовое; G1 | Первый separate fMP4 H.264/AAC-LC playback schema2 |
| P00.NATIVE.02 | done | Сохранить готовое | Separate HEVC Main/Main10 fMP4 + AAC-LC |
| P00.NATIVE.03 | done | Сохранить готовое; G1 | Separate AV1 Main8/10 fMP4 + AAC-LC |
| P00.NATIVE.04 | done | Сохранить готовое | Separate VP9p0/p2 fMP4 + AAC-LC |
| P00.NATIVE.05 | done | Сохранить готовое | Opus fMP4 с четырьмя разрешёнными video codecs |
| P00.NATIVE.06 | done | Сохранить готовое; G1 | Separate WebM VP9/Opus |
| P00.NATIVE.07 | done | Сохранить готовое; G1 | Separate WebM AV1/Opus |
| P00.NATIVE.08 | done | Сохранить готовое | Смешанные separate fMP4/WebM в обоих направлениях |
| P00.NATIVE.09 | done | Сохранить готовое | Separate VP8 и Vorbis в WebM |

### P01: Общий растущий fMP4

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| P01.C039 | done | Сохранить готовое | HEVC Main/Main10 + AAC: 8/10-bit, hvc1/hev1, B-frames, fractional fps, edit lists, partial fragments — SDK 1.47 и проверки трёх редакций. |
| P01.C040 | done | Сохранить готовое | AV1 Main 8/10-bit + AAC: fractional fps, edit lists, partial fragments, SHA/leases — SDK 1.48 и проверки трёх редакций. |
| P01.C041 | done | Сохранить готовое | VP9 Profile 0/2 8/10-bit + AAC: fractional fps, edit lists, partial fragments, SHA/leases — SDK 1.49 и проверки трёх редакций. |
| P01.C042 | done | Сохранить готовое | H.264/HEVC/VP9/AV1 + Opus mono/stereo 48 kHz, 8/10-bit и fractional profiles — SDK 1.50 и проверки трёх редакций. |
| P01.AVC | done | Сохранить готовое | Shared growing H.264/AAC fMP4 |

### P02: Demux и непрерывный remux контейнеров

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| P02.C051 | done | Сохранить готовое | SDK 1.88: ordinary MP4 → continuous HEVC Main/Main10 video-only, явный mode, hvc1/hev1, 8/10-bit 4:2:0, B-frames; worker/cache/decoder/Classic bridge и SDK. 54 worker checks, 30 public API rows, 78 регрессий, ≥ |
| P02.C052 | done | Сохранить готовое | SDK 1.89: HEVC + AAC-LC в ordinary MP4, отдельный mode, exact AAC PCM-window 44.1/48 kHz mono/stereo, Main/Main10, audio-first и one-sample/short audio. 36 worker, 36 PCM consumer, 39 API rows и 112 регрессий п |
| P02.C054 | done | Сохранить готовое | SDK 1.90: AV1 Main8/Main10 video-only из ordinary MP4, отдельный mode, av01, single-layer, PTS=DTS и один displayed Frame OBU/sample. 51 worker, 30 public API rows, exact packets/clocks/frame hashes, ≥10 s play |
| P02.C056 | done | Сохранить готовое | SDK 1.91: AV1 + AAC-LC из ordinary MP4, explicit paired mode, Main8/Main10 av01, mono/stereo 44.1/48 kHz, exact PCM-window, audio-first/one-sample/short audio. 48 worker, 48 PCM consumer, 39 API rows и 192 регр |
| P02.C058 | done | Сохранить готовое | SDK 1.92: VP9 video-only из ordinary MP4, explicit mode, vp09 Profile0/8-bit или 2/10-bit, head moov ≤1 MiB, один displayed frame/sample, PTS=DTS и fixed coded/render size. 93 worker, 30 API rows, 231 регрессия |
| P02.C060 | done | Сохранить готовое | SDK 1.93: VP9 + AAC-LC из ordinary MP4, explicit paired mode, Profile0/8-bit или Profile2/10-bit vp09, mono/stereo 44.1/48 kHz, immutable exact PCM-window и audio-first/one-sample/short audio. 48 worker, 48 PCM |
| P02.C062 | done | Сохранить готовое | SDK 1.94: VP9 indexed superframes/alt-ref video-only, отдельный mode, Profile0/8-bit или Profile2/10-bit, 1–8 кадров/sample, hidden inter prefixes и один displayed last, PTS=DTS/fixed size. 108 worker, 30 новых |
| P02.C064 | done | Сохранить готовое | SDK 1.95: VP9 indexed superframes/alt-ref + AAC-LC, explicit paired mode, Profile0/8-bit или Profile2/10-bit, mono/stereo 44.1/48 kHz, immutable exact PCM-window, audio-first/one-sample/short audio. 66 worker,  |
| P02.C066 | done | Сохранить готовое | Подготовка continuous WebM/VP9, без bump версии/API SDK 1.95 или изменения продукта: 36 fixture/index/copy-reference строк трёх worker builds. 25 fps finite/unknown Clusters сохраняют payload/clocks/video на fu |
| P02.C068 | done | Сохранить готовое | SDK 1.96: continuous WebM/VP9 video-only 25 fps, Profile0/8-bit или Profile2/10-bit, finite/unknown Clusters, структурные границы и expected sample count из timeline. 87 worker, 39 новых API rows, 66 прежних MP |
| P02.C070 | done | Сохранить готовое | SDK 1.97: WebM VP9 indexed superframes/alt-ref video-only, отдельный mode, 25 fps, Profile0/8-bit или Profile2/10-bit, finite/unknown Clusters, до семи hidden inter frames перед одним показанным. 99 worker, 39  |
| P02.C072 | done | Сохранить готовое | Подготовка continuous WebM VP9/Opus, без нового mode или bump SDK1.97: 36 characterization rows трёх compiler/native стендов.30 точных PCM-window rows,60 точных native full/prefix projections,72 MP4 copy refere |
| P02.C074 | done | Сохранить готовое | SDK1.98: continuous WebM VP9/Opus: bounded structural sealer, finite/unknown Clusters, защищённый WebM cache и обе обязательные decoder views в трёх редакциях; VP9p0/p2 indexed25fps, Opus48k mono/stereo20ms/pre |
| P02.C076 | done | Сохранить готовое | SDK1.99: continuous WebM VP9/Opus30000/1001fps: rational frame clock, exact frame count по timeline, nearest-ms packets и bounded coverage без ложных дыр. 87 новых/78 прежних worker cases,9 новых/9 прежних ordi |
| P02.C082 | done | Сохранить готовое | Первый этап: bounded FFmpeg AVIO **диагностика** подтверждённых ресурсов, |
| P02.C087 | done | Сохранить готовое | SDK 1.52: copy-remux ограниченного MP4-фрагмента в памяти, |
| P02.C092 | done | Сохранить готовое | SDK 1.53: явный playback подготовленного RAM MP4-фрагмента |
| P02.C097 | done | Сохранить готовое | Первый внутренний компонент непрерывного remux: один persistent FFmpeg worker H.264 video-only → fMP4, две 24 s фикстуры по 600/720 packets, incremental output до source complete, ожидания с тем же demux contex |
| P02.C099 | done | Сохранить готовое | Внутренний управляемый continuous-remux parent: отдельный поток, ResourceSource/SHA/ranges, writer/session identity, heartbeat/errors, Windows Job, раздельные lifetime/pipe deadlines и source leases. По 17 nati |
| P02.C101 | done | Сохранить готовое | Ограниченный внутренний output store непрерывного remux: private disk cache/shared budget, atomic moov/moof+mdat visibility, FragmentIndex, SHA on read, original/output reader leases и cleanup после подтверждён |
| P02.C103 | done | Сохранить готовое | Ограниченное восстановление private cache после смерти owner: immutable atomic journal, PID/birth + locks, physical/creation identities, source/output reader proofs, quarantine и startup admission до нового bud |
| P02.C105 | done | Сохранить готовое | Первые внутренние decoder views: блокирующий cache cursor, настоящий libmpv callback adapter и Classic FragmentIndex/sample view. По 11 сценариев GCC/MinGW/MSVC/ASan-UBSan; по 600 кадров совпали с completed-sou |
| P02.C107 | done | Сохранить готовое | Внутренние playback entry points continuous-remux в настоящем Qt Player/MpvLifetime и Classic CHarvesterSession/DirectShow. По пять сценариев Qt каждой ОС и пять Classic graph; 600 NV12 кадров совпали с независ |
| P02.C109 | done | Сохранить готовое | Общий внутренний async controller continuous-remux: replay/fences, отдельные accepted/applied revision/heartbeat, очередь ≤8 pending updates, быстрые status/cancel/destruction и удержание cache/root до настояще |
| P02.C113 | done | Сохранить готовое | Ограниченный continuous output `readerRelease` adapter всех трёх редакций: точная привязка квитанции к output resource/file identity и попытке просмотра, остановка при playing/pause/ожидании хвоста, EOF/replay  |
| P02.C115 | done | Сохранить готовое | Ограниченный публичный continuous SDK waiting/replay срез: реальные паузы writer 10/30/60 s, тот же worker и decoder readers, ручная пауза при append, complete forward/reverse seek и EOF, Stop/Cancel у хвоста и |
| P02.C120 | done | Сохранить готовое | Неблокирующее закрытие output readers при занятом registry: bounded pending receipts, независимый cache mutex, retry существующим worker без ложного release; отчёт. Linux обновлён с backup/неизменным профилем;  |
| P02.C121 | done | Сохранить готовое | Закрытие original source вне mutex continuous-remux: все native media pins закрываются до receipt persistence, status/cancel остаются доступны, late heartbeat при EOF безопасен. Приёмка: GCC/ASan/MinGW/MSVC, тр |
| P02.C122 | done | Сохранить готовое | Ограниченное закрытие/crash continuous player и явный повторный запуск: по восемь сценариев каждой редакции при preparation/playing/paused/buffering, реальный выход worker, сохранение независимого просмотра, фи |
| P02.C123 | done | Сохранить готовое | Ограниченная очистка continuous cache при нормальном выходе: общий final-exit wait ≤1500 ms после уничтожения GUI/API/decoder; по восемь усиленных сценариев каждой редакции, все двенадцать нормальных выходов бе |
| P02.C124 | done | Сохранить готовое | Ограниченная авария continuous worker через публичный SDK: по четыре сценария каждой редакции при preparation/playing/paused/buffering. Только identity-checked дочерний worker, OS exit, status-only automatic re |
| P02.C125 | done | Сохранить готовое | Ограниченные гонки public continuous-команд и замены просмотра: по 16 сценариев каждой редакции, публикация/Stop, публикация/замена, readerRelease/замена, cancel/замена; поздние старые команды не прерывают новы |
| P02.C126 | done | Сохранить готовое | Ограниченные faults незавершённого pipe I/O: по 12 native сценариев GCC/MinGW/MSVC/ASan-UBSan, всего 48, все exit 0. Перед смертью child, cancel и timeout доказан partial receive или backpressure send; filesClo |
| P02.C127 | done | Сохранить готовое | Ограниченные аварии настоящего FFmpeg внутри AVIO: по восемь SDK сценариев трёх редакций, всего 24. Instrumented test worker останавливается внутри real read/write callback после начала playing/manual pause; в  |
| P02.C128 | done | Сохранить готовое | Ограниченные syscall-result faults parent I/O: 14 GCC/Linux, 11 MinGW/Windows, 11 MSVC/Windows, 14 ASan/UBSan; source read error/short read, cache error/disk-full/physical partial write, внешние readers и POSIX |
| P02.C130 | done | Сохранить готовое | Диагностический срез пассивного наблюдения: 680 Classic cycles в восьми сериях, два реальных resource-budget FAIL с ростом Event на пути внешнего MPCVR; EVR/Null контроли без роста. Захват исходной ошибки, типо |
| P02.C131 | done | Сохранить готовое | Исправлен конкретный воспроизводимый рост DWM Event в Classic: первый MPCVR redraw перенесён до Run/Pause в постоянный UI-поток. Три исходных instrumented FAIL с 104 сохраняющимися Event, затем три успешных 100 |
| P02.C132 | done | Сохранить готовое | Убрана зависимость освобождения файлов декодера от libmpv close callback. Native baseline удерживает cursor после ошибки и падает по 2 s; фоновый контроллер теперь закрывает только decoder readers, сохраняя ind |
| P02.C133 | done | Сохранить готовое | Ограниченный sustained growing stress одного файла и двух viewers: по 129–131 s каждой редакции, физический append-only writer, настоящий 60 s stall с heartbeat, ручная пауза, закрытие/replay первого endpoint б |
| P02.C134 | done | Сохранить готовое | Первый внутренний continuous worker с H.264 B-frames: дополнительный частный mode, delay_moov/edit list с точными рациональными PTS/DTS, четыре 24 s профиля включая fractional/VFR, по 3239 packet/frame comparis |
| P02.C135 | done | Сохранить готовое | Внутренний managed continuous B-frame профиль и настоящие декодеры: явный opt-in в parent/cache, четыре physical growing профиля GCC/MinGW/MSVC/ASan-UBSan, по 3239 полных и 1889 seek-кадров, точные packet/PNG c |
| P02.C136 | done | Сохранить готовое | Внутренний B-frame controller/Player/API срез: явный start mode, неизменяемые job/source/ticket mode, replay conflict и возвращение к прежнему default. По 18 новых и 17 прежних playback-сценариев и пять SDK-сце |
| P02.C141 | done | Сохранить готовое | Первый внутренний H.264/AAC aligned worker: две дорожки в любом порядке, AAC-LC mono/stereo 44,1/48 kHz с окончанием на границе 1024 samples, точные общие clocks и начальный skip, copy-remux без фильтров/переко |
| P02.C142 | done | Сохранить готовое | Внутреннее точное PCM-окно обычного AAC: частный worker требует подтверждения raw/presentation границ до медиабайтов. Общая целочисленная геометрия, реальный Qt Player на обеих ОС и внутренний AAC decoder Class |
| P02.C143 | done | Сохранить готовое | Внутренний managed AAC parent/cache/index: SHA-подтверждение PCM-плана до bytes, immutable cache binding, два проверяемых индекса и точное количество AAC packets до complete. Короткая аудиодорожка может закончи |
| P02.C144 | done | Сохранить готовое | Внутренние continuous AAC decoder adapters: immutable PCM-план через явный opt-in, Qt Player обеих ОС и две Classic fMP4-проекции с отдельным AAC COM control/re-arm после flush/seek. По 31 Qt + 37 Classic сцена |
| P02.C148.01 | done | Сохранить готовое | Подключить production demux через confirmed local I/O для ещё не поддержанных входов |
| P02.C148.02 | done | Сохранить готовое | Подключить оставшиеся Qt/Classic decoder adapters без открытия частичного файла как обычного |
| P02.C148.03 | todo | Расширение после выпуска | Проверить limits/cancel/malformed/EOF для каждого вновь подключённого demux path |
| P02.C149.01 | done | Сохранить готовое | Зафиксировать конечный перечень обязательных положительных container/codec/layout строк и точные исключения |
| P02.C149.02 | done | Сохранить готовое | Обычный M4A: audio-only admission и progressive playback |
| P02.C149.03 | done | Сохранить готовое | MOV: sample entries, edit lists и отличия структуры от MP4 |
| P02.C149.04 | done | Сохранить готовое | WebM VP8/AV1: continuous пути за пределами native профилей |
| P02.C149.05 | done | Сохранить готовое | WebM/Vorbis: continuous путь за пределами native профиля |
| P02.C149.06 | done | Сохранить готовое | Matroska H.264/HEVC и допустимые пары аудио |
| P02.C149.07 | done | Сохранить готовое | Matroska: lacing/CodecPrivate/Cues и track identity за пределами WebM |
| P02.C149.08 | done | Сохранить готовое | MPEG-TS: continuous remux HEVC и предусмотренных MPEG-вариантов |
| P02.C149.09 | done | Сохранить готовое | Separate/multi-input remux и обязательные ещё не покрытые muxed сочетания |
| P02.C149.10 | done | Сохранить готовое | Иные допустимые MP4/WebM layouts за пределами опубликованных строгих профилей; перечень заморозить до реализации |
| P02.C150.01 | todo | Ограниченная приёмка; G1 | Различать native-progressive и progressive-remux по фактически выполненному path |
| P02.C150.02 | todo | Ограниченная приёмка; G1 | Различать временное waiting и окончательные unsupported/corrupt/encrypted/missing-decoder |
| P02.C150.03 | todo | Ограниченная приёмка; G1 | Выдавать post-download как ограничение, а не успешную progressive строку |
| P02.C151.01 | todo | Расширение после выпуска | Для каждой новой positive строки подтвердить чтение только опубликованных диапазонов |
| P02.C151.02 | todo | Расширение после выпуска | Сравнить compressed payload и исходные PTS/DTS до и после remux |
| P02.C151.03 | todo | Расширение после выпуска | Подтвердить отсутствие транскодирования и изменения оригиналов во всей новой матрице |
| P02.C159 | done | Сохранить готовое | Classic: происхождение transient threads и дополнительный idle-критерий: строгий cold-baseline 7→10 снова воспроизведён (exit 1), три добавленных TppWorkerThread определены по точным Microsoft PDB symbols, EXE- |
| P02.C160 | done | Сохранить готовое | Шесть AAC-профилей и независимость Classic history: по 30 функциональных cases трёх редакций +2 обычной истории, native exits 0. Classic больше не возобновляет новый continuous job с позиции другого под общим a |
| P02.C163 | done | Сохранить готовое | Qt: восстановление после краткой registry busy и обязательный звук: точный повтор поймал `reader_registry_busy`; только decoder admission использует окно повторов 250 ms, raw/API busy сохранён. Постоянный отказ |
| P02.C169 | done | Сохранить готовое | Очередь: ограниченный commit/reentrancy-срез: общая транзакция сохраняет cancel/новую revision после старой команды; guard перед decoder handoff, защита от вложенного poll и резерв последнего слота. Общий тест  |
| P02.C178.01 | todo | Расширение после выпуска | Проверить отмену original-source/worker disk I/O на реальной OS границе |
| P02.C178.02 | todo | Расширение после выпуска | Расширить AAC projection и второй v2 bridge на детерминированных seek границах |
| P02.C178.03 | todo | Расширение после выпуска | Проверить COM/renderer/CMainFrame reentry при growing seek |
| P02.C178.04 | todo | Расширение после выпуска | Проверить supersede/replacement/crash для оставшихся codec paths |
| P02.C178.05 | todo | Расширение после выпуска | Определить и проверить расширенные receipt retention/квоты за пределами bounded v1 |
| P02.C186 | done | Сохранить готовое | SDK 1.100: явный WebM VP9/Opus CFR, восемь канонических частот 23.976–60 fps; immutable start.videoRate, точный frame timeline, исходные packet clocks, допуск DefaultDuration вниз 1 ns для FFmpeg. Проверки трёх |
| P02.NATIVE_TS | done | Сохранить готовое; G1 | Shared growing H.264/AAC MPEG-TS |
| P02.MUXWEBM.01 | done | Сохранить готовое | Muxed WebM VP9/Opus |
| P02.MUXWEBM.02 | done | Сохранить готовое | Muxed WebM VP8/Opus |
| P02.MUXWEBM.03 | done | Сохранить готовое | Muxed WebM AV1/Opus |
| P02.MUXWEBM.04 | done | Сохранить готовое | Muxed WebM VP8/VP9/AV1 с Vorbis |
| P02.FX02.01 | done | Сохранить готовое | Заморозить расширенную конечную FX-02 матрицу с параметрами профилей и независимыми результатами LQ/WQ/WC |

### P03: Обычный MP4 и индексы

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| P03.C203 | done | Сохранить готовое; G1 | SDK 1.54: ограниченный fast-start MP4 с обычными sample tables, H.264/AAC-LC, один ресурс/две дорожки; проверки. |
| P03.C204 | done | Сохранить готовое | SDK 1.55: ограниченный tail-moov MP4 H.264/AAC-LC, ожидание индекса и advisory ranges через metadata-only API; проверки трёх редакций. Произвольные sparse media остаются в пункте 5. |
| P03.C205 | done | Сохранить готовое; G4 | В указанном профиле SDK 1.54: старт до complete, ожидание неполного sample, resume с тем же readerId; отсутствие готового head index не становится успешным fallback. Прочие MP4 layouts остаются открытыми. |
| P03.C206 | done | Сохранить готовое; G4 | SDK 1.56: перемотка после complete в активной сессии H.264/AAC-LC: отдельные fMP4 и обычный head/tail MP4; тот же reader, pause/speed/volume/mute/основная audio сохранены. Проверки трёх редакций. Остальные layo |

### P04: Аудиокодеки и самостоятельные потоки

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| P04.C210.01 | todo | Расширение после выпуска | HE-AAC: применимые контейнеры, SBR/PS и правильные PCM clocks |
| P04.C210.02 | todo | Расширение после выпуска | Opus: оставшиеся one-packet/priming/mapping/chaining layouts за пределами SDK1.106 |
| P04.C210.03 | todo | Расширение после выпуска | Vorbis: дополнительные setup/rates/layouts/chaining |
| P04.C210.04 | todo | Расширение после выпуска | AAC-LC/MP3/FLAC/PCM/AC-3/E-AC-3: завершить согласованную codec/container матрицу |
| P04.C211.01 | todo | Расширение после выпуска | ADTS AAC: оставшиеся rates/layouts |
| P04.C211.02 | todo | Расширение после выпуска | MP3: оставшиеся MPEG versions/layers и clocks |
| P04.C211.03 | todo | Расширение после выпуска | Ogg Opus/Vorbis: оставшиеся chaining/origin layouts |
| P04.C211.04 | todo | Расширение после выпуска | Raw FLAC: дополнительные rates/layouts/block strategies |
| P04.C211.05 | todo | Расширение после выпуска | WAV/RF64: float/иные depths/rates/channel masks |
| P04.C211.06 | todo | Расширение после выпуска | Многоканальный AAC/Opus/Vorbis/FLAC/PCM/AC-3/E-AC-3 в допустимых контейнерах |
| P04.C212 | done | Сохранить готовое | SDK 1.57: самостоятельные AAC-LC и H.264 в scalar fMP4, один настоящий required track/resource без ожидания второго; проверки трёх редакций. Прочие standalone codec/container profiles остаются открытыми. |
| P04.C213 | done | Сохранить готовое | SDK 1.58: standalone Opus mono/stereo fMP4; dOps/edit list, buffering/pause/seek/complete/release проверены отдельно на трёх редакциях. WebM/Vorbis и полная codec matrix остаются открытыми. |
| P04.C214 | done | Сохранить готовое | SDK 1.59: standalone WebM Opus/Vorbis mono/stereo, отдельная вложенная capability, packet/header validation и испытания трёх редакций. Standalone WebM video и полная codec matrix остаются открытыми. |
| P04.C215 | done | Сохранить готовое | SDK 1.60: standalone WebM VP8/VP9/AV1 video, шесть 8/10-bit и fractional profiles на трёх редакциях. Остальные codec/container combinations остаются открытыми. |
| P04.C216 | done | Сохранить готовое | SDK 1.61: standalone HEVC/AV1/VP9 fMP4 video, шесть 8/10-bit/fractional profiles на трёх редакциях; остальные codec/container combinations остаются открытыми. |
| P04.C217 | done | Сохранить готовое | SDK 1.62: standalone FLAC fMP4, восемь mono/stereo, 16/24-bit, 44.1/48-kHz profiles; PCM bit-exact после bridge. Raw FLAC и остальные audio containers/matrix остаются открытыми. |
| P04.C218 | done | Сохранить готовое | SDK 1.63: native standalone FLAC, fixed blocks, mono/stereo, 16/24-bit, 44.1/48-kHz; CRC/SHA, точные packet clocks и PCM, восемь runtime profiles каждой редакции. Остальные audio containers и layouts остаются о |
| P04.C219 | done | Сохранить готовое | SDK 1.64: standalone ADTS AAC-LC, MPEG-4 без CRC, один raw block/frame, mono/stereo, 44.1/48 kHz; pause/seek/tail/update/EOF/release на трёх редакциях. Payload/clocks и декодированный PCM сохранены; остальные A |
| P04.C220 | done | Сохранить готовое | SDK 1.65: standalone MPEG-1 Layer III MP3, CBR/VBR mono/stereo 44.1/48 kHz без CRC, bounded ID3, reservoir/preroll; восемь runtime profiles трёх редакций. Xing/gapless и другие MPEG audio variants открыты. |
| P04.C221 | done | Сохранить готовое | SDK 1.66: Xing/Info/VBRI standalone MP3, отдельный encoded-sample профиль с counters и сохранением raw delay/padding; 12 runtime profiles на редакцию. VBRI fixtures независимо собраны; реальный VBRI корпус и ga |
| P04.C224 | done | Сохранить готовое | SDK 1.67: LAME Info Tag CRC и анализ границ PCM, общее ядро Qt/Classic, 72 новые native checks и диагностика при growing playback. Это проверка метаданных без применения trim; gapless controller/Classic output  |
| P04.C225 | done | Сохранить готовое | SDK 1.68: gapless MP3 в Qt, audible timeline, проверенный CRC, PCM trim/seek и ожидание writer complete. По 31 new native checks, четыре growing profiles и 16 controller PCM windows на Qt ОС; Classic явно отказ |
| P04.C228 | done | Сохранить готовое | SDK 1.69: обычный API Classic для gapless MP3, принудительный проверенный decoder, фактический PCM status, четыре growing profiles и Stop/cancel/reopen. Повторная Qt-проверка на обеих ОС; остальные MPEG/audio p |
| P04.C229 | done | Сохранить готовое | SDK 1.70: растущий WAV PCM16, RIFF, mono/stereo 44.1/48 kHz, известные RIFF/data sizes, побайтное сохранение PCM, partial packets и четыре runtime profiles трёх редакций. RF64/float/24-bit и остальная audio mat |
| P04.C230 | done | Сохранить готовое | SDK 1.71: растущий Ogg Opus, один logical stream mono/stereo 48 kHz, page CRC/continuations, pre-skip/gain и end trim, четыре growing profiles трёх редакций. Ogg Vorbis, chaining/multiplexing, live и остальная  |
| P04.C231 | done | Сохранить готовое | SDK 1.72: растущий Ogg Vorbis, Vorbis I mono/stereo 48 kHz, granule origin 0 без initial trim, page CRC/continuations и EOS trim, четыре growing profiles трёх редакций. Initial trim/nonzero origin, chaining/mul |
| P04.C232 | done | Сохранить готовое | SDK 1.73: растущий AC-3, bsid 8, mono/stereo 48 kHz, CRC1/CRC2, неизменная конфигурация, 96 native checks и четыре growing profiles трёх редакций. Остальные layouts/rates/bsid и общая audio matrix открыты. |
| P04.C233 | done | Сохранить готовое | SDK 1.74: растущий E-AC-3, независимый substream 0, bsid 16, mono/stereo 48 kHz, шесть блоков и CRC. Проверяются шесть битрейтов, 80 native checks и четыре growing profiles каждой редакции; dependent substreams |
| P04.C234 | done | Сохранить готовое | SDK 1.75: растущий WAV PCM24, legacy RIFF tag 1, mono/stereo 44.1/48 kHz, отдельная capability и in24/enda adapter. По 65 native checks и четыре growing profiles каждой редакции; все три байта PCM, clocks и RIF |
| P04.C235 | done | Сохранить готовое | SDK 1.76: растущий WAVEFORMATEXTENSIBLE PCM24, mono/stereo 44.1/48 kHz, PCM GUID, 24 container/valid bits и явные маски 4/3. По 83 native checks с FFmpeg и независимым struct writer, четыре growing profiles каж |
| P04.C236 | done | Сохранить готовое | SDK 1.77: растущий RF64 PCM16/PCM24, mono/stereo 44.1/48 kHz, обязательный ds64 и согласованные 64-bit sizes/sampleCount. По 161 native checks, восемь growing profiles каждой редакции и восемь синтетических сце |
| P04.C237.01 | todo | Расширение после выпуска | Проверить валидное video-only воспроизведение без аудиоустройства в Linux Qt |
| P04.C237.02 | todo | Расширение после выпуска | Проверить тот же сценарий Windows Qt и Classic, включая ошибку backend AO |
| P04.C238.01 | todo | Расширение после выпуска | MPEG-2 video: progressive reader/remux и decoder admission |
| P04.C238.02 | todo | Расширение после выпуска | MPEG-4 Part2: configuration/B-frames и progressive playback |
| P04.C238.03 | todo | Расширение после выпуска | Подтвердить соответствующие реальные/локальные входы из ТЗ и отрицательные случаи |

### P05: Непоследовательная запись и большие ресурсы

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| P05.C242 | done | Сохранить готовое | Дополнительная проверка SDK 1.81: предельные RF64: восемь native profiles на ОС на эффективной границе 250000 packets  / 16 GiB, отказ при превышении, по два фактических предельных playback profiles каждой реда |
| P05.C243 | done | Сохранить готовое | Дополнительная проверка SDK 1.81: физические sparse RF64 >4 GiB, PCM16/PCM24 stereo 48 kHz во всех трёх редакциях. Настоящие незаписанные дыры, дальний индексный seek без сканирования 4 GiB, обратный переход, о |
| P05.C244 | done | Сохранить готовое | SDK 1.81: отдельный sparse RF64 audio playback, стабильные offsets, фактический seek в островок и обратно, ожидание/заполнение дыр, pause/EOF/release и cancel-at-hole. По 272 native checks на ОС и четыре runtim |
| P05.C245 | done | Сохранить готовое | SDK 1.80: геометрическая RF64 packet map, точные интервалы готовых пакетов в том числе за дырой; по 242 native checks, 1608 synthetic geometry cases и actual status трёх редакций — проверки. Это диагностика без |
| P05.C246 | done | Сохранить готовое | SDK 1.79: RF64 publication вне порядка, непрерывный head prefix, ожидание дыр и same-reader resume с сохранением ручной паузы. По 229 native checks на ОС и четыре runtime profiles каждой редакции; отчёт. Seek в |
| P05.C247 | done | Сохранить готовое | SDK 1.78: внешний digest index для RF64 и физические PCM16/PCM24 stereo 48 kHz больше 4 GiB во всех трёх редакциях — контракт, сценарий, проверки. Это ограниченный результат; следующие общие пункты остаются отк |
| P05.C248.01 | todo | Расширение после выпуска | Sparse holes в ещё не покрытых playback modes |
| P05.C248.02 | todo | Расширение после выпуска | Out-of-order публикация диапазонов и отдельные доступные островки |
| P05.C248.03 | todo | Расширение после выпуска | Seek и готовность по фактической карте диапазонов, а не по сплошному размеру файла |
| P05.C249.01 | todo | Ограниченная приёмка; G7 | Незаписанные holes не выдаются декодеру как нули во всех допущенных путях |
| P05.C249.02 | todo | Ограниченная приёмка; G7 | Физический размер файла не заменяет опубликованные ranges/integrity |
| P05.C250.01 | todo | Расширение после выпуска | Масштабировать media indices до согласованного большого корпуса |
| P05.C250.02 | todo | Расширение после выпуска | Расширить внешний digest index за пределами уже проверенного RF64 среза |
| P05.C250.03 | todo | Расширение после выпуска | Передавать большие наборы без огромного JSON и проверить память/дисковый кэш |
| P05.C251.01 | todo | Расширение после выпуска | Старт большого каталога сегментов без полного предварительного сканирования |
| P05.C251.02 | todo | Расширение после выпуска | Быстрый seek и reopen большого каталога с ограниченным числом handles |

### P06: Временная шкала и буферизация

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| P06.C140 | done | Сохранить готовое | SDK 1.83, публичные fractional/VFR SDK и обычные плееры: по четыре физически растущих H.264/B-frame профиля каждой редакции (25, 30000/1001, 60000/1001 и VFR), 9717 точных packet records/декодированных кадров m |
| P06.C161 | done | Сохранить готовое | Внутреннее временное покрытие continuous cache: объединение подтверждённых PTS-интервалов без перескакивания B-frame holes, точный конечный AAC не ограничивает длинное видео, ошибка/cleanup обнуляют покрытие. П |
| P06.C162 | done | Сохранить готовое | Старт с позиции 1 s в растущем AAC-кэше: шесть профилей трёх редакций, 18 новых +99 прежних Player/graph сценариев, Qt PCM/file oracle и Classic fresh-PNS/raw oracle/NV12 hashes. Только начальная позиция до пер |
| P06.C165 | done | Сохранить готовое | SDK-кандидат 1.86: bounded повторные переходы: `control(seek, allow_growing=True)`, 16 попыток до complete, подтверждённый prefix, непринятый target сохраняет playback; Qt reload того же protected cache/URI, Cl |
| P06.C166 | done | Сохранить готовое | SDK-кандидат 1.87: одна ожидающая цель: opt-in `wait_for_range=True`, latest-target superseding, `cancelSeek`, применение таймером приложения без playback polling; прежнее воспроизведение до commit. Невалидный  |
| P06.C167 | done | Сохранить готовое | Ожидающий переход на таймлайне: Qt/Classic, отдельная метка, ПКМ для отмены, superseding, очистка после Stop/replacement/error; фактическая позиция отделена от цели. Проверки: 222 main cases, 40 Qt Window cases |
| P06.C255.01 | todo | Расширение после выпуска | Ненулевые и отрицательные origins/offsets в оставшейся матрице |
| P06.C255.02 | todo | Расширение после выпуска | Разные timebase и fractional clocks в ещё не покрытых сочетаниях |
| P06.C255.03 | todo | Расширение после выпуска | Preroll/edit lists/gapless за пределами известных AAC/Opus профилей |
| P06.C255.04 | todo | Расширение после выпуска | VFR/endpoint semantics и неизвестные длина/конечная точка за пределами опубликованных MP4/WebM режимов |
| P06.C256.01 | todo | Расширение после выпуска | TS access units для предусмотренных ещё не покрытых кодеков |
| P06.C256.02 | todo | Расширение после выпуска | TS discontinuity без ложного EOF/скачка общей шкалы |
| P06.C256.03 | todo | Расширение после выпуска | Rollover транспортных часов и восстановление после seek |
| P06.C257.01 | todo | Ограниченная приёмка; G3 | Общая доступная граница обязательных выбранных потоков во всей матрице |
| P06.C257.02 | todo | Ограниченная приёмка; G3 | Сохранение относительных PTS/DTS при разных началах дорожек |
| P06.C258.01 | todo | Ограниченная приёмка; G3 | Проверить start10s/restart5s/low-water1s и короткие законченные источники во всей матрице |
| P06.C258.02 | todo | Ограниченная приёмка; G3 | Сохранить ручную паузу при append/complete во всём корпусе |
| P06.C258.03 | todo | Ограниченная приёмка; G3 | Восстановить A/V sync после ожидания/seek без постоянного offset workaround |
| P06.VFR.VFR-01 | done | Сохранить готовое | Реализовать отдельный режим и неизменяемые videoSamples/audioSamples. |
| P06.VFR.VFR-02 | done | Сохранить готовое | Реализовать структурную обработку finite/unknown Clusters, проверку BlockDuration, PTS, endpoints и references. |
| P06.VFR.VFR-03 | done | Сохранить готовое | Реализовать разрешение отсутствующего DefaultDuration только для явно выбранного VFR-пути. |
| P06.VFR.VFR-04 | done | Сохранить готовое | Подключить проверку фактических интервалов к кэшу и состоянию готовности. |
| P06.VFR.VFR-05 | done | Сохранить готовое | Подключить SDK/capabilities и проверить типы, идентичность и совместимость модулей: 53 + 19 + 63 unit tests. |
| P06.VFR.VFR-06 | done | Сохранить готовое | Реализовать передачу VFR-флага в повторный FragmentIndex Classic; финальный функциональный прогон учитывается отдельно. |
| P06.VFR.VFR-07 | done | Сохранить готовое | Выполнить первичный Linux Qt прогон: 6 ordinary-main сценариев и 6 PCM captures, с отдельными профилями. |
| P06.VFR.VFR-08 | done | Сохранить готовое | Выполнить первичный Windows Qt ordinary-main прогон: 6 сценариев. |
| P06.VFR.VFR-09 | done | Сохранить готовое | Проверить окончательный ordinary-main VFR-профиль всех трёх редакций, включая исправленный Classic. |
| P06.VFR.VFR-10 | done | Сохранить готовое | Проверить PCM окончательных Qt/Classic сборок во всех трёх редакциях. |
| P06.VFR.VFR-11 | done | Сохранить готовое | Завершить финальные worker/fault/negative проверки, sanitizer gates и прежние CFR/NTSC/25fps/AAC регрессии. |
| P06.VFR.VFR-12 | done | Сохранить готовое | Свести результаты трёх редакций, точные exits, SHA и контроль сохранности установок/регистрации. |
| P06.VFR.VFR-13 | done | Сохранить готовое | Атомарно обновить установленный Linux с backup и неизменным профилем; проверить его собственный SDK. |
| P06.VFR.VFR-14 | done | Сохранить готовое | Обновить инструкции/матрицу, проверить чистый SDK, сохранить commit и push. |
| P06.SIMPLE.SVP-01 | done | Сохранить готовое | Подготовить SimpleBlock VFR fixtures без DefaultDuration: VP9 p0/p2, fractional cadence, Opus mono/stereo, finite/unknown Clusters. |
| P06.SIMPLE.SVP-02 | done | Сохранить готовое | Реализовать тестовый incremental parser, читающий только подтверждённые bytes и соблюдающий bounds. |
| P06.SIMPLE.SVP-03 | done | Сохранить готовое | Проверить next-PTS lookahead, удержание последнего кадра и подтверждённый EOF без ложного complete. |
| P06.SIMPLE.SVP-04 | done | Сохранить готовое | Проверить перепаковку BlockDuration и удаление устаревших SeekHead/Cues/Position/PrevSize/CRC без изменения packets/clocks/trim. |
| P06.SIMPLE.SVP-05 | done | Сохранить готовое | Проверить partial headers/payloads, clock/count/EOF errors и лимиты pending buffers. |
| P06.SIMPLE.SVP-06 | done | Сохранить готовое | Проверить canonical output через существующий VFR worker и настоящие PCM-декодеры трёх редакций. |
| P06.SIMPLE.SVP-07 | done | Сохранить готовое | Свести exits, SHA, packet/PCM/video сравнения, сохранность исходников, установок и HKCU. |
| P06.SIMPLE.SVP-08 | done | Сохранить готовое | Обновить контракт следующего production-режима, воспроизводимые тесты и опубликовать результаты. |
| P06.SIMPLE.SVC-01 | done | Сохранить готовое | Зафиксировать отдельный source mode и границы без изменения старого VFR admission. |
| P06.SIMPLE.SVC-02 | done | Сохранить готовое | Подключить bounded C++ incremental scanner и next-PTS lookahead. |
| P06.SIMPLE.SVC-03 | done | Сохранить готовое | Подключить динамический canonical output к worker/cache без final-size oracle. |
| P06.SIMPLE.SVC-04 | done | Сохранить готовое | Согласовать mode identity, frame/audio plan и decoder adapters Qt/Classic. |
| P06.SIMPLE.SVC-05 | done | Сохранить готовое | Добавить SDK/capabilities и отрицательные проверки контракта. |
| P06.SIMPLE.SVC-06 | done | Сохранить готовое | Проверить worker, partial structures/EOF, metadata, packets/clocks/video/PCM на Linux. |
| P06.SIMPLE.SVC-07 | done | Сохранить готовое | Проверить Windows Qt worker и PCM. |
| P06.SIMPLE.SVC-08 | done | Сохранить готовое | Проверить Classic worker и PCM с отдельным INI и неизменным HKCU. |
| P06.SIMPLE.SVC-09 | done | Сохранить готовое | Проверить ordinary Linux Qt: ≥10 s до complete, pause/seek/queued target/EOF/release. |
| P06.SIMPLE.SVC-10 | done | Сохранить готовое | Проверить те же ordinary-main сценарии Windows Qt. |
| P06.SIMPLE.SVC-11 | done | Сохранить готовое | Проверить те же ordinary-main сценарии Classic. |
| P06.SIMPLE.SVC-12 | done | Сохранить готовое | Проверить регрессии старых VFR/CFR/NTSC/25fps/AAC и sanitizer bounds. |
| P06.SIMPLE.SVC-13 | done | Сохранить готовое | Свести отчёт, обновить матрицу/план, проверить профили/установки. |
| P06.SIMPLE.SVC-14 | done | Сохранить готовое | Опубликовать исходники/clean SDK и атомарно обновить Linux с backup и неизменным INI. |
| P06.AUTO.VAC-01 | done | Сохранить готовое | Зафиксировать отдельный source mode и границы без изменения старого VFR admission. |
| P06.AUTO.VAC-02 | done | Сохранить готовое | Подключить bounded C++ scanner с ограниченным производным счётчиком и next-PTS lookahead. |
| P06.AUTO.VAC-03 | done | Сохранить готовое | Подключить динамический canonical output к worker/cache без final-size oracle. |
| P06.AUTO.VAC-04 | done | Сохранить готовое | Согласовать mode identity, производный video count и заданный audio plan и decoder adapters Qt/Classic. |
| P06.AUTO.VAC-05 | done | Сохранить готовое | Добавить SDK/capabilities и отрицательные проверки контракта. |
| P06.AUTO.VAC-06 | done | Сохранить готовое | Проверить worker, partial structures/EOF, metadata, packets/clocks/video/PCM на Linux. |
| P06.AUTO.VAC-07 | done | Сохранить готовое | Проверить Windows Qt worker и PCM. |
| P06.AUTO.VAC-08 | done | Сохранить готовое | Проверить Classic worker и PCM с отдельным INI и неизменным HKCU. |
| P06.AUTO.VAC-09 | done | Сохранить готовое | Проверить ordinary Linux Qt: ≥10 s до complete, pause/seek/queued target/EOF/release. |
| P06.AUTO.VAC-10 | done | Сохранить готовое | Проверить те же ordinary-main сценарии Windows Qt. |
| P06.AUTO.VAC-11 | done | Сохранить готовое | Проверить те же ordinary-main сценарии Classic. |
| P06.AUTO.VAC-12 | done | Сохранить готовое | Проверить регрессии старых VFR/CFR/NTSC/25fps/AAC и sanitizer bounds. |
| P06.AUTO.VAC-13 | done | Сохранить готовое | Свести отчёт, обновить матрицу/план, проверить профили/установки. |
| P06.AUTO.VAC-14 | done | Сохранить готовое | Опубликовать исходники/clean SDK и атомарно обновить Linux с backup и неизменным INI. |
| P06.NOMINAL.NVF-01 | done | Сохранить готовое | Зафиксировать отдельный source mode и границы без изменения старого VFR admission. |
| P06.NOMINAL.NVF-02 | done | Сохранить готовое | Подключить bounded C++ admission номинального DefaultDuration, без изменения next-PTS интервалов. |
| P06.NOMINAL.NVF-03 | done | Сохранить готовое | Подключить динамический canonical output к worker/cache без final-size oracle. |
| P06.NOMINAL.NVF-04 | done | Сохранить готовое | Согласовать mode identity, производный video count и заданный audio plan и decoder adapters Qt/Classic. |
| P06.NOMINAL.NVF-05 | done | Сохранить готовое | Добавить SDK/capabilities и отрицательные проверки контракта. |
| P06.NOMINAL.NVF-06 | done | Сохранить готовое | Проверить worker, partial structures/EOF, metadata, packets/clocks/video/PCM на Linux. |
| P06.NOMINAL.NVF-07 | done | Сохранить готовое | Проверить Windows Qt worker и PCM. |
| P06.NOMINAL.NVF-08 | done | Сохранить готовое | Проверить Classic worker и PCM с отдельным INI и неизменным HKCU. |
| P06.NOMINAL.NVF-09 | done | Сохранить готовое | Проверить ordinary Linux Qt: ≥10 s до complete, pause/seek/queued target/EOF/release. |
| P06.NOMINAL.NVF-10 | done | Сохранить готовое | Проверить те же ordinary-main сценарии Windows Qt. |
| P06.NOMINAL.NVF-11 | done | Сохранить готовое | Проверить те же ordinary-main сценарии Classic. |
| P06.NOMINAL.NVF-12 | done | Сохранить готовое | Проверить регрессии старых VFR/CFR/NTSC/25fps/AAC и sanitizer bounds. |
| P06.NOMINAL.NVF-13 | done | Сохранить готовое | Свести отчёт, обновить матрицу/план, проверить профили/установки. |
| P06.NOMINAL.NVF-14 | done | Сохранить готовое | Опубликовать исходники/clean SDK и атомарно обновить Linux с backup и неизменным INI. |
| P06.AUDIO.ADC-01 | done | Сохранить готовое | Зафиксировать семантику EOF, pre-skip/end-trim и границу потери целого пакета. |
| P06.AUDIO.ADC-02 | done | Сохранить готовое | Проверить bounded incremental prototype без внешнего audioSamples. |
| P06.AUDIO.ADC-03 | done | Сохранить готовое | Проверить partial packet, premature EOF, clocks/trim/framing и budgets. |
| P06.AUDIO.ADC-04 | done | Сохранить готовое | Сверить derived count с независимым decoded PCM для full/short/zero-trim/minimal/VFR fixtures. |
| P06.AUDIO.ADC-05 | done | Сохранить готовое | Проверить canonical output через существующие worker/PCM adapters трёх редакций, явно передавая известный count только после prototype EOF. |
| P06.AUDIO.ADC-06 | done | Сохранить готовое | Подтвердить неизменность SDK/capabilities, установок/профилей и HKCU; не объявлять preflight новым playback mode. |
| P06.AUDIO.ADC-07 | done | Сохранить готовое | Опубликовать воспроизводимые тесты, отчёт и production план. |
| P06.AUDIO.ADC-08 | done | Сохранить готовое | Перенести bounded derived-audio state machine в рабочий C++ scanner. |
| P06.AUDIO.ADC-09 | done | Сохранить готовое | Подключить worker/start/result без внешнего audioSamples и с точной mode identity. |
| P06.AUDIO.ADC-10 | done | Сохранить готовое | Подключить независимую проверку cache count/trim/coverage; отделить provisional track end от writer EOF. |
| P06.AUDIO.ADC-11 | done | Сохранить готовое | Подключить decoder adapters Qt/Classic, включая short audio, pause/seek и repeat indexing. |
| P06.AUDIO.ADC-12 | done | Сохранить готовое | Добавить совместимый SDK/capabilities и отрицательные проверки, сохранив старые known-plan modes. |
| P06.AUDIO.ADC-13 | done | Сохранить готовое | Проверить ordinary Linux Qt ≥10 s до complete, pause/growing/queued seek/EOF/release. |
| P06.AUDIO.ADC-14 | done | Сохранить готовое | Проверить те же ordinary-main сценарии Windows Qt. |
| P06.AUDIO.ADC-15 | done | Сохранить готовое | Проверить те же ordinary-main сценарии Classic, прежние modes и неизменность HKCU. |
| P06.AUDIO.ADC-16 | done | Сохранить готовое | Проверить sanitizer/resource bounds; clean SDK, три сборки и атомарное обновление Linux с backup/неизменным профилем. |
| P06.OPUS.OPG-01 | done | Сохранить готовое | Зафиксировать TOC/framing, packet duration, pre-skip и end-trim без внешнего audioSamples. |
| P06.OPUS.OPG-02 | done | Сохранить готовое | Проверить bounded incremental test-only clock: confirmed bytes, partial packets, count final только после writer EOF. |
| P06.OPUS.OPG-03 | done | Сохранить готовое | Подготовить реальные Opus-пакеты2.5/5/10/20/40/60/80/100/120ms, mono/stereo и finite/unknown Clusters. |
| P06.OPUS.OPG-04 | done | Сохранить готовое | Подготовить чередующиеся20–120ms packets одного непрерывного codec state; сверить compressed packets/PTS/DTS, decoded video/PCM до/после canonical conversion. |
| P06.OPUS.OPG-05 | done | Сохранить готовое | Проверить framing/clock/trim, premature EOF и sample/packet budgets; сохранить отказы старого режима. |
| P06.OPUS.OPG-06 | done | Сохранить готовое | Проверить production TOC parser GNU/MinGW/MSVC и bounded sanitizer mutations. |
| P06.OPUS.OPG-07 | done | Сохранить готовое | Измерить completed-file PCM реальных Qt/Classic decoder paths; явно сохранить расхождения и не выдавать file controls за progressive playback. |
| P06.OPUS.OPG-08 | done | Сохранить готовое | Опубликовать отчёт, матрицу и production план; подтвердить неизменность SDK, установок/профилей и HKCU. |
| P06.OPUS.OPG-09 | done | Сохранить готовое | Реализовать отдельную production clock/profile identity с длительностью из packet bytes и явным pre-skip. |
| P06.OPUS.OPG-10 | done | Сохранить готовое | Подключить scanner/sealer/worker, сохранив bounded audio/video lookahead и прежний960-sample mode. |
| P06.OPUS.OPG-11 | done | Сохранить готовое | Подключить независимый cache recount, variable PCM coverage и final-counter verification без угадывания EOF. |
| P06.OPUS.OPG-12 | done | Сохранить готовое | Подключить Qt/Classic adapters с точными pre-skip/end-trim и seek по сумме длительностей; сохранить старый ABI/admission. |
| P06.OPUS.OPG-13 | done | Сохранить готовое | Добавить совместимый API/SDK/capabilities и точные отрицательные reason codes после runtime подключения. |
| P06.OPUS.OPG-14 | done | Сохранить готовое | Проверить ordinary Linux Qt ≥10s до complete, pause/growing/queued seek/EOF/release и growing PCM. |
| P06.OPUS.OPG-15 | done | Сохранить готовое | Проверить те же сценарии Windows Qt. |
| P06.OPUS.OPG-16 | done | Сохранить готовое | Проверить те же сценарии Classic с private INI и HKCU before/after. |
| P06.OPUS.OPG-17 | done | Сохранить готовое | Проверить прежние modes, sanitizer/resource bounds и неодинаковые длительности при short/zero-trim audio. |
| P06.OPUS.OPG-18 | done | Сохранить готовое | Подготовить три проверенные сборки/clean SDK и атомарно обновить Linux с backup/неизменным профилем. |
| P06.C258.04 | todo | Расширение после выпуска | Спроектировать совместимую adaptive-buffer capability и ограниченные настройки с сохранением базового режима 10/5/1 s |
| P06.C258.05 | todo | Расширение после выпуска | Подключить и проверить adaptive buffer по bitrate/rate/stall history с min/max, без смены качества/дорожки и снятия ручной паузы |

### P07: Конечные HLS/DASH

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| P07.C262.01 | todo | Расширение после выпуска | Локальные init/media HLS/DASH segments вне текущего узкого admission |
| P07.C262.02 | todo | Расширение после выпуска | Параллельное получение сегментов и gaps |
| P07.C262.03 | todo | Расширение после выпуска | Discontinuity/rebasing общей сегментной шкалы |
| P07.C263.01 | todo | Расширение после выпуска | Зафиксировать конечную расширенную segmented codec/container матрицу |
| P07.C263.02 | todo | Расширение после выпуска | Подключить и проверить недостающие video/audio пары |
| P07.C263.03 | todo | Расширение после выпуска | Vorbis в допустимых сегментных входах |
| P07.C264.01 | todo | Расширение после выпуска | Сохранить audio decoder state между сегментами |
| P07.C264.02 | todo | Расширение после выпуска | Обработать смену init/config на безопасной decode point |
| P07.C264.03 | todo | Расширение после выпуска | Не открывать ещё недоступный keyframe/инициализацию |
| P07.C265.01 | todo | Расширение после выпуска | Длинные сегментные каталоги и Unicode |
| P07.C265.02 | todo | Расширение после выпуска | Bounded handles/cache при большом числе ресурсов |
| P07.C265.03 | todo | Расширение после выпуска | Retire/reopen ресурсов без потери identity |
| P07.BASE.01 | done | Сохранить готовое | Сегментный timeline/schema и диагностический probe |
| P07.BASE.02 | done | Сохранить готовое | Безопасный bounded segment staging |
| P07.BASE.03 | done | Сохранить готовое | Segmented H.264/AAC-LC fMP4 playback |
| P07.BASE.04 | done | Сохранить готовое | Segmented HEVC fMP4 playback |
| P07.BASE.05 | done | Сохранить готовое | Segmented AV1 fMP4 playback |
| P07.BASE.06 | done | Сохранить готовое | Segmented VP9/Opus fMP4 playback |
| P07.BASE.07 | done | Сохранить готовое | Ограниченные WebM segments |
| P07.BASE.08 | done | Сохранить готовое | Каталог сегментов и ограниченный cache/handles профиль |

### P08: Смена качества и конфигурации

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| P08.C269.01 | todo | Расширение после выпуска | Найти допустимую decode point новой конфигурации |
| P08.C269.02 | todo | Расширение после выпуска | Переинициализировать decoder и проверить old/new isolation |
| P08.C270.01 | todo | Расширение после выпуска | Сохранить позицию и ручную паузу при смене качества |
| P08.C270.02 | todo | Расширение после выпуска | Сохранить speed/volume и выбранные audio/subtitle tracks |
| P08.C271.01 | todo | Расширение после выпуска | Ожидать недостающие initialization/configuration bytes |
| P08.C271.02 | todo | Расширение после выпуска | Выдать точную причину и продолжить после публикации без второго скачивания |

### P09: Динамические аудиодорожки

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| P09.C275.01 | todo | Расширение после выпуска | Несколько audio в muxed источнике за пределами текущего admission |
| P09.C275.02 | todo | Расширение после выпуска | Несколько audio в segmented источнике |
| P09.C275.03 | todo | Расширение после выпуска | Позднее добавление и удаление audio без перезапуска загрузки |
| P09.C276.01 | todo | Расширение после выпуска | Стабильные track IDs при revisions/reconnect |
| P09.C276.02 | todo | Расширение после выпуска | Сохранять language/label/default/forced и пользовательский выбор |
| P09.C277.01 | todo | Расширение после выпуска | Невыбранные optional audio не ограничивают primary |
| P09.C277.02 | todo | Расширение после выпуска | Выбранная partial audio ждёт только необходимые диапазоны без молчаливой замены языка |
| P09.C278.01 | todo | Расширение после выпуска | Изоляция optional audio errors на новых paths |
| P09.C278.02 | todo | Расширение после выпуска | Показывать причину и дать явный выбор восстановления |
| P09.BASE.01 | done | Сохранить готовое | Несколько required audio с выбором языка |
| P09.BASE.02 | done | Сохранить готовое | Поздняя полная optional audio |
| P09.BASE.03 | done | Сохранить готовое | Выбор частично скачанной optional audio и ожидание данных |
| P09.BASE.04 | done | Сохранить готовое | Изоляция ошибок активной optional audio |

### P10: Субтитры и вложения

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| P10.C282.01 | todo | Расширение после выпуска | Растущий SRT за пределами complete-only текущего профиля |
| P10.C282.02 | todo | Расширение после выпуска | Растущий WebVTT |
| P10.C282.03 | todo | Расширение после выпуска | Растущий ASS/SSA |
| P10.C282.04 | todo | Расширение после выпуска | Растущий TTML |
| P10.C282.05 | todo | Расширение после выпуска | Документированные JSON3/SRV адаптеры |
| P10.C283.01 | todo | Расширение после выпуска | UTF-8/UTF-16/BOM на границах обновления bytes |
| P10.C283.02 | todo | Расширение после выпуска | Отбрасывать неполный cue до подтверждения |
| P10.C283.03 | todo | Расширение после выпуска | Повторные revisions не дублируют subtitle events |
| P10.C284.01 | todo | Расширение после выпуска | Embedded mov_text и WebVTT |
| P10.C284.02 | todo | Расширение после выпуска | Embedded ASS и SubRip |
| P10.C284.03 | todo | Расширение после выпуска | Локальные PGS с обязательными headers/palettes |
| P10.C284.04 | todo | Расширение после выпуска | Локальные DVD subtitle с обязательными headers/palettes |
| P10.C285.01 | todo | Расширение после выпуска | ASS styles и WebVTT settings |
| P10.C285.02 | todo | Расширение после выпуска | Поддержанная часть TTML styling с явными ограничениями |
| P10.C285.03 | todo | Ограниченная приёмка; G6 | Language/default/forced и выбор subtitle track без потери при update |
| P10.C286.01 | todo | Расширение после выпуска | Bounded font/attachment parser без установки в систему |
| P10.C286.02 | todo | Расширение после выпуска | Запрет внешних XML entities/HTML resources |
| P10.C286.03 | todo | Расширение после выпуска | Негативные size/path/malformed проверки attachments |
| P10.BASE | done | Сохранить готовое | Поздние полные UTF-8 SRT и изоляция optional errors |
| P10.C283.04 | todo | Расширение после выпуска | Реализовать отдельный bounded indexed/paged subtitle профиль сверх 4 МиБ / 65536 событий без ослабления текущего complete-SRT профиля |

### P11: Главы и метаданные

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| P11.C290.01 | todo | Расширение после выпуска | Согласовать container и writer главы по стабильным IDs |
| P11.C290.02 | todo | Ограниченная приёмка; G6 | Late chapter updates без сброса позиции и дубликатов |
| P11.C291.01 | todo | Расширение после выпуска | Работа глав при неизвестной конечной duration |
| P11.C291.02 | todo | Расширение после выпуска | Переход к ещё недоступной главе через общие availability rules |
| P11.C292.01 | done | Сохранить готовое; G6 | Covers/preview не блокируют required A/V |
| P11.C292.02 | todo | Расширение после выпуска | Названия дорожек и сохранение metadata при remux/finalize |
| P11.C292.03 | todo | Расширение после выпуска | Rotation/aspect ratio из контейнера/writer |
| P11.C292.04 | todo | Расширение после выпуска | Сохранить и диагностировать HDR/color metadata; physical output отдельно |
| P11.BASE.01 | done | Сохранить готовое | Поздние metadata с revision/stable chapter IDs |
| P11.BASE.02 | done | Сохранить готовое | Реальные главы/title в UI, очистка и смена сеанса |

### P12: Live/event HLS и dynamic DASH

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| P12.C296.01 | todo | Расширение после выпуска | Live/event HLS через локальный writer |
| P12.C296.02 | todo | Расширение после выпуска | Dynamic DASH через локальный writer |
| P12.C297.01 | todo | Расширение после выпуска | Неизвестная duration и движущееся live окно |
| P12.C297.02 | todo | Расширение после выпуска | Целевая задержка, reconnect и восстановление reader state |
| P12.C298.01 | todo | Расширение после выпуска | Пропавший сегмент/heartbeat переводит в waiting, не EOF |
| P12.C298.02 | todo | Расширение после выпуска | Только явный writer end завершает live |
| P12.C299.01 | todo | Расширение после выпуска | Retirement вышедших ресурсов после release всех readers |
| P12.C299.02 | todo | Расширение после выпуска | Явный reason для seek вне live окна |

### P13: Жизненный цикл, I/O и безопасность

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| P13.C170 | done | Сохранить готовое | Детерминированные cache I/O-границы: четыре private compile-only barrier, interrupt/close/source cancel/seek, порча/усечение, публикация, EOF/probe и filesClosed/forget/budget. По 25 native cases/505 checks в G |
| P13.C171 | done | Сохранить готовое | Classic SyncRead/ReadV2 и ограниченный graph reentry: исправлены пропущенная отмена последнего блока и потерянный полный flush cycle; 31 native case после 19/31 pre-fix FAIL. Настоящий DirectShow graph прошёл 1 |
| P13.C172 | done | Сохранить готовое | Classic native I/O: ограниченный pending-read срез: исправлена потеря полного flush cycle при ожидающем ReadFile; по 38 native cases до/после, два red FAIL требуют rescue, fixed PASS без rescue. Настоящий Windo |
| P13.C173 | done | Сохранить готовое | Classic missing-range/sample/complete waits: поколение flush передаётся внутрь WaitRange; WaitForSample записывает caller output после final guard; completionWaiters снимается при выходе. 38 native cases: 17 pr |
| P13.C174 | done | Сохранить готовое | Classic v2/AAC payload boundaries: SyncRead сохраняет E_FAIL после ReadV2Guarded::Fail, не превращая собственную остановку сессии в E_ABORT. 240 cases двух профилей (48 kHz mono/BF2 и 44.1 kHz stereo/BF3): pair |
| P13.C175 | done | Сохранить готовое | Classic CMainFrame/MAINSTA + public IPC reentry, ограниченный срез: 16 сочетаний frame/graph before/after × cancel/new target/same target/nested poll. Настоящие CMainFrame, splitter SetPositions и named-pipe re |
| P13.C176 | done | Сохранить готовое | Classic Stop/replace/window close внутри seek, ограниченный срез: 12 сочетаний четырёх frame/graph boundaries и трёх реальных действий; повтор на двух private EXE, все native main exits 0. Новый regular source  |
| P13.C177 | done | Сохранить готовое | Classic AAC teardown внутри seek, ограниченный срез: 24 cases на 48000 Hz mono/BF2 и 44100 Hz stereo/BF3 — Stop, A/V replacement и WM_CLOSE в четырёх frame/graph boundaries; ещё 12 video regression и smoke. До  |
| P13.C179 | done | Сохранить готовое | Авария worker внутри Classic seek и общий post-handoff guard: после принятия graph seek backend error больше не превращает pending intent в applied; квота принятой операции сохранена, новый intent не стирается  |
| P13.C183 | done | Сохранить готовое | Linux Qt: причина роста private memory и исправление: glibc удерживала освобождённые крупные блоки в native arenas; Linux-only статический mmap threshold и reuse индексных buffers. Приёмка 12 ноября: два final  |
| P13.C303.01 | todo | Расширение после выпуска | Оставшиеся blocking probe/index/remux/read paths вне UI |
| P13.C303.02 | todo | Расширение после выпуска | Qt OpenGL cleanup без зависания UI |
| P13.C303.03 | todo | Расширение после выпуска | Обычные UI-owned Classic graph/COM teardown |
| P13.C304.01 | todo | Ограниченная приёмка; G5 | Отмена управляемых ожиданий при Stop/Close/Cancel |
| P13.C304.02 | todo | Ограниченная приёмка; G5 | Bounded остановка зависшего внешнего worker |
| P13.C304.03 | todo | Ограниченная приёмка; G5 | FilesClosed/release receipts отражают реальное закрытие, включая registry contention |
| P13.C304.04 | todo | Ограниченная приёмка; G5 | Проверить deadline ≤2s на всём поддержанном корпусе; device-stalled I/O отделён явно |
| P13.C305 | done | Сохранить готовое | Ограниченный player-crash срез: четыре RF64-профиля каждой редакции, два самостоятельных процесса, принудительное завершение при playing/buffering, подтверждение выхода ОС для старых readers, сохранение второго |
| P13.C306 | done | Сохранить готовое | Ограниченный writer-failure срез: RF64 PCM16/24, crash после неполного кадра и инъекция ENOSPC, восемь сценариев каждой редакции. ≥16 s без heartbeat не дают EOF/release живого reader; новый writer проверяет ба |
| P13.C307 | done | Сохранить готовое | Ограниченный final-file срез: rename RF64 при активных readers и complete после rename, четыре SHA-защищённых профиля каждой редакции, неизменное логическое имя, отказ подменённому пути, по восемь natural EOF и |
| P13.C308.01 | todo | Ограниченная приёмка; G5 | Resume после writer/player/worker crash по identity bytes |
| P13.C308.02 | todo | Ограниченная приёмка; G5 | Изоляция нескольких readers при crash/Stop/reopen |
| P13.C308.03 | todo | Расширение после выпуска | Rename/finalize для всех допущенных контейнеров |
| P13.C308.04 | todo | Расширение после выпуска | Переход к итоговому файлу с сохранением позиции/паузы |
| P13.C309.01 | todo | Ограниченная приёмка; G5 | Preview error не отменяет загрузку и не меняет архив |
| P13.C309.02 | todo | Ограниченная приёмка; G5 | Writer/merge failure не становится successful EOF |
| P13.C310 | done | Сохранить готовое | Schema 1: длинные локальные пути трёх редакций: 40 финальных случаев (14 Classic /14 Windows Qt /12 Linux Qt), точные exit 0. В Windows общий Unicode/extended-path helper; Classic снял 240-char/MAX_PATH и отдел |
| P13.C311 | done | Сохранить готовое | Schema 2 и continuous-remux: длинные source roots: 18 новых playback cases трёх редакций с каталогами 220/320/1100 chars, append/complete, decoder I/O, положительными filesClosed и worker OS exit; точные Python |
| P13.C312 | done | Сохранить готовое | Ограниченный private registry/cache и legacy-манифест срез: 3 native длины каждой ОС (до registry/cache 1120/1117 Linux и 1148/1145 Windows), реальные reads/worker/complete/filesClosed/очистка/forget; reader co |
| P13.C313 | done | Сохранить готовое | Ограниченный writable Qt profile и runtime-path срез: full main/CLI обычный/320/1100 в Windows и Linux; atomic INI sync и concurrent merge без orphan lock. Частная исправленная QtCore Windows сохраняет atomic s |
| P13.C314 | done | Сохранить готовое | Ограниченный Classic TEMP120/240 срез: 4 indexed/fragmented growing playback случая, реальные clock/append/complete, opt-in reader receipts и explicit filesClosed/forget, два normal main exit 0. Native Windows  |
| P13.C315 | done | Сохранить готовое | Устранён блокирующий GetTempPathW при выборе Classic reader registry: matched longPathAware native control локализовал timeout, новый bounded environment resolver сохраняет TMP/TEMP/USERPROFILE/Windows preceden |
| P13.C316 | done | Сохранить готовое | Ограниченный Classic full-main long-TEMP playback: snapshot локализовал ожидание GetTempPathW внутри D3D9/driver→DbgHelp; process-local adapter сохраняет short native path/buffer semantics и корректно возвращае |
| P13.C317 | done | Сохранить готовое | Ограниченный Windows Qt exact-TEMP runtime/Player срез: частная QtCore сохраняет длинный user TMP/TEMP/USERPROFILE, короткий TMP приоритетен, пустые переменные пропускаются; SYSTEM делегирован штатному API и ре |
| P13.C318 | done | Сохранить готовое | Classic: пустой TMP→длинный TEMP: capacity1 пустой environment variable больше не считается нестабильным непустым значением. Старый native helper дал retained exit1; новый resolver19, real Detours6 и full main1 |
| P13.C319.01 | done | Сохранить готовое | Сохранить normal-parent-TEMP маршрут и child-only long TEMP в инструкции |
| P13.C319.02 | blocked | Внешний расширенный случай | Проверить внешний Python CreateProcess с собственным long parent TEMP без изменения Harvester/Python/Windows |
| P13.C320 | done | Сохранить готовое | Qt literal `--harvester-session`, полный main/CLI: 10 случаев (по пять Linux/Windows): source roots 0/320/1100 со Stop, отдельно short-root natural EOF и writer failed; реальные IPC buffering/playing/paused/err |
| P13.C321.01 | todo | Расширение после выпуска | Предельная длина компонентов и полного пути |
| P13.C321.02 | todo | Расширение после выпуска | Unicode private CLI argv на Windows и Linux |
| P13.C321.03 | todo | Расширение после выпуска | Полная long-path rename/substitution матрица |
| P13.C321.04 | todo | Расширение после выпуска | Natural EOF/error на длинных source roots за пределами короткого CLI контроля |
| P13.C322.01 | todo | Ограниченная приёмка; G7 | Owner/permissions/current-user IPC для всех новых путей |
| P13.C322.02 | todo | Ограниченная приёмка; G7 | Reparse/symlink/traversal/substitution для всех новых путей |
| P13.C322.03 | todo | Ограниченная приёмка; G7 | Проверить отсутствие cookies/tokens/signed URLs в обычных и diagnostic logs |
| P13.C323.01 | deferred | Прежняя отсрочка | Network filesystem: отдельные identity/read/write/disconnect доказательства |
| P13.C323.02 | deferred | Прежняя отсрочка | Removable filesystem: отдельные identity/read/write/disconnect доказательства |
| P13.C308.05 | todo | Расширение после выпуска | Определить устойчивую media identity, формат обмена позицией и срок хранения progressive-истории |
| P13.C308.06 | todo | Расширение после выпуска | Сохранять и восстанавливать progressive-историю по media identity при reopen/final handoff с независимыми профилями |

### P14: API, интерфейс и диагностика

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| P14.C111 | done | Сохранить готовое | Шесть внутренних команд подготовки continuous-remux через обычный IPC всех трёх редакций, без playback commit и без изменения advertised capabilities/SDK. По шесть IPC сценариев на редакцию, прежние 24 preparat |
| P14.C112 | done | Сохранить готовое | Внутренний continuous-remux playback commit/control/status через обычный IPC, intent fencing при Stop/замене/закрытии: по 14 сценариев Qt ОС и 15 Classic, две Qt Window/API lifecycle проверки на ОС, 11 native d |
| P14.C114 | done | Сохранить готовое | SDK 1.82: публичный ограниченный `continuousRemux` contract, явный `ContinuousRemux` helper, read-only восстановление job/playback после потери ответа и поставка worker/runtime. По пять SDK IPC сценариев каждой |
| P14.C116 | done | Сохранить готовое | Qt continuous buffering status/UI: реальный `paused-for-cache` учитывается в API; ручная пауза приоритетна в API/строке состояния/шаблоне заголовка; дополнительный optional `reasonCode` различает ожидание/загру |
| P14.C117 | done | Сохранить готовое | Ограниченная heartbeat-семантика публичного continuous SDK: по пять сценариев трёх редакций, настоящий срок 30000 ms, status не продлевает writer, timeout не EOF, late events отклоняются, complete не требует he |
| P14.C138 | done | Сохранить готовое | SDK 1.83: публичный opt-in H.264 B-frame профиль, общие capability profiles, keyword-only `mode=REORDERED_MODE` и строгая проверка объявленного профиля/ответов. 23 unit checks; по шесть новых, пять legacy, пять |
| P14.C153 | done | Сохранить готовое | Continuous AAC API и SDK-кандидат 1.84: явный вложенный profile, отложенный до PCM-плана commit, 27 IPC сценариев трёх редакций, подключение обязательного audio в Classic и независимый короткий AAC EOF. Qt пров |
| P14.C164 | done | Сохранить готовое | SDK-кандидат 1.85: публичная начальная позиция: `continuousRemuxPlay.startSeconds`, helper `play(start_seconds=...)`, явная capability, status indexedEnd/duration/start. Неподтверждённый target даёт waiting-ran |
| P14.C327.01 | todo | Ограниченная приёмка; G1 | Общие точные states/reasonCodes во всех новых режимах |
| P14.C327.02 | todo | Ограниченная приёмка; G1 | Разделять command accepted, preparation, waiting, playing и terminal outcome |
| P14.C328.01 | todo | Расширение после выпуска | Название/источник/выбранные дорожки во всех новых modes |
| P14.C328.02 | todo | Расширение после выпуска | Показывать доступную границу/буфер/конкретную причину waiting |
| P14.C329.01 | todo | Ограниченная приёмка; G4 | Отзывчивые Pause/Stop/Seek/track menus/главы во всей матрице |
| P14.C329.02 | todo | Расширение после выпуска | Проверить activate=false и отсутствие захвата фокуса |
| P14.C330.01 | todo | Ограниченная приёмка; G1 | Сверить фактические shipped EXE/worker/decoder capabilities |
| P14.C330.02 | todo | Ограниченная приёмка; G1 | Проверить v1/client/legacy migration corpus на итоговых сборках |
| P14.RANGE.01 | todo | Расширение после выпуска | Согласовать capability запроса диапазона/приоритета и точный player/client ответ |
| P14.RANGE.02 | todo | Расширение после выпуска | Передать запрос через SDK-клиент; writer без этой capability оставляет просмотр в честном waiting |
| P14.RANGE.03 | todo | Расширение после выпуска | Передавать большие главы/субтитры ограниченными порциями или локальными ресурсами без увеличения JSON лимита |

### P15: Приёмка, ресурсы и задержки

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| P15.C146.01 | done | Сохранить готовое | Свести waiting/replay/replacement/re-arm/failure сценарии всего поддержанного continuous корпуса |
| P15.C146.02 | todo | Расширение после выпуска | Проверить worker/player crash и shutdown всего поддержанного корпуса |
| P15.C146.03 | todo | Расширение после выпуска | Проверить длительный и циклический stress всего корпуса без замены немедленных budget поздним idle |
| P15.C146.04 | todo | Расширение после выпуска | Повторить release latency и реальные OS-I/O cancellation границы отдельно от успешных file/null тестов |
| P15.C156 | done | Сохранить готовое | Ограниченный AAC resilience-срез 1.84: 99 сценариев трёх редакций, реальные 10/30/60 s, Stop/Cancel/replay, concurrent replacement, worker death, normal/player crash и cache recovery/явный retry; stereo 48 kHz  |
| P15.C157 | done | Сохранить готовое | Ограниченный AAC cyclic/growing stress 1.84: по 100 измеряемых +4 warmup cycles и один 128 s append-only / 60 s writer-pause сценарий каждой редакции; 300+12 циклов, три growing cases, прежние бюджеты CPU/RSS/p |
| P15.C168 | done | Сохранить готовое | Конкурентные команды очереди и 100 циклов: 36 парных сценариев и 100 измеряемых +4 warmup цикла каждой редакции; 408 основных cases/12 warmup, 5100 конкурентных пар с warmup, конечные drivers exit 0. Последняя  |
| P15.C180 | done | Сохранить готовое | Дополнительные AAC-профили queue/race/stress: 48 kHz mono/BF2/25 fps и 44.1 kHz stereo/BF3/30000/1001, по 36 races и 100 измеряемых циклов каждого профиля на каждой редакции. Всего 216 races +600 циклов +24 war |
| P15.C181 | done | Сохранить готовое | AAC shutdown/recovery с queued seek: normal/crash при ожидающей цели 19 s и после её применения, physical writer append, новый job с начальной позицией и отказ поздним старым Stop/cancelSeek/seek. 12 новых +24  |
| P15.C182 | done | Сохранить готовое | Длительный continuous A/V-прогон, ограниченный срез: три полных 600 s jobs в тех же двух main processes каждой редакции, ≥31 min elapsed и 18 natural-EOF viewer jobs. 10/30/60 s writer pauses, manual pause, enc |
| P15.C334.01 | done | Сохранить готовое | Зафиксировать каждую обязательную positive/negative строку и её expected result |
| P15.C334.02 | todo | Ограниченная приёмка; G2 | Positive playback ≥10s до complete во всех трёх редакциях |
| P15.C334.03 | todo | Ограниченная приёмка; G2 | Проверить неполученные bytes/ложный EOF/исходники/metadata на всём корпусе |
| P15.C334.04 | todo | Ограниченная приёмка; G2 | У каждой negative/SKIP строки точная причина и подтверждённая ОС; запрет collector-only PASS |
| P15.C335.01 | todo | Ограниченная приёмка; G3 | Неравномерные скорости обязательных потоков |
| P15.C335.02 | todo | Ограниченная приёмка; G3 | Writer pauses 10/30/60s с корректным heartbeat |
| P15.C335.03 | todo | Ограниченная приёмка; G7 | Partial headers/packets, holes и out-of-order запись |
| P15.C335.04 | todo | Ограниченная приёмка; G7 | Disk full, cancel и crash на границах ввода/вывода |
| P15.C336.01 | todo | Ограниченная приёмка; G10 | YouTube direct/HLS/DASH там, где фактически доступно |
| P15.C336.02 | todo | Ограниченная приёмка; G10 | VK direct/HLS/DASH там, где фактически доступно |
| P15.C336.03 | todo | Ограниченная приёмка; G10 | Rutube direct/HLS/DASH там, где фактически доступно |
| P15.C336.04 | todo | Ограниченная приёмка; G10 | Сохранить protocol/format IDs и воспроизводимые offline fixtures без секретных URL |
| P15.C337 | done | Сохранить готовое | Ограниченный срез: 100 native core open/cancel/release cycles на каждой ОС с предельными RF64, реальными sparse resources и RSS/private/handle measurements. Это не 100 полных GUI/decoder cycles; следующий общий |
| P15.C338 | done | Сохранить готовое | Ограниченный GUI/decoder срез: 100 start/toolbar-Stop/release циклов каждой редакции, 300 измеряемых и 12 прогревочных, четыре RF64 режима; pause/seek, реальный decoder I/O, filesClosed, SHA/удаление и budgets  |
| P15.C339 | done | Сохранить готовое | Ограниченный concurrent RF64 срез: два playback endpoints и дополнительное чтение общего файла, максимум пять квитанций, четыре профиля каждой редакции, изолированные cancel/Stop/reopen и общий release перед уд |
| P15.C340 | done | Сохранить готовое | Ограниченный длительный срез: 600 s растущего RF64 каждой редакции, два самостоятельных процесса PCM16 ordinary / PCM24 sparse hint, последовательный префикс. Паузы writer 10/30/60 s с heartbeat, buffering/resu |
| P15.C341 | done | Сохранить готовое | Ограниченный длительный видеосрез: 600 s H.264/AAC fMP4 и MPEG-TS каждой редакции, два процесса, inline SHA, прежние паузы/бюджеты и положительный filesClosed. Найден и исправлен общий отказ при 129 inline SHA- |
| P15.C343 | done | Сохранить готовое | Текущая Classic: строгие 100 циклов +12 paused expiry, native exit 0. Проверена отдельная сборка с DWM/history fixes и bundled SDK 1.84, те же два PID, прежние немедленные resource/release budgets; baseline и в |
| P15.C344.01 | todo | Ограниченная приёмка; G8 | Длительные runs на расширенном codec/container корпусе |
| P15.C344.02 | todo | Ограниченная приёмка; G8 | Минимум100 start/cancel циклов остальных modes |
| P15.C344.03 | todo | Расширение после выпуска | Несколько readers и смешанные редакции |
| P15.C344.04 | todo | Ограниченная приёмка; G8 | Проверить RAM/cache/temp/CPU/handles/threads budgets без нарастающих утечек |
| P15.C345.01 | done | Сохранить готовое | Регрессия обычного completed-file corpus |
| P15.C345.02 | done | Сохранить готовое | Сохранность пользовательских профилей и соседних установок |
| P15.C345.03 | done | Сохранить готовое | Shell registration/HKCU до/после и независимость IPC/EXE/INI |
| P15.C368.01 | todo | Расширение после выпуска | Согласовать эталонный ПК и измерительную методику start/resume |
| P15.C368.02 | todo | Ограниченная приёмка; G8 | Измерить ready-buffer start ≤3s и resume ≤2s во всей матрице |
| P15.C368.03 | todo | Расширение после выпуска | Измерить remux preparation отдельно от ready-start |
| P15.C369.01 | deferred | Прежняя отсрочка | Согласовать физический flash/beep стенд и latency устройства |
| P15.C369.02 | deferred | Прежняя отсрочка | Измерить абсолютную A/V ошибку ≤80ms |
| P15.C369.03 | deferred | Прежняя отсрочка | Измерить накопленный drift за30min ≤40ms |
| P15.C368.04 | todo | Ограниченная приёмка; G8 | Измерить принятие Pause/Stop/Cancel интерфейсом ≤200 ms при медленном I/O отдельно от фактического release во всех трёх редакциях |
| P15.C344.05 | done | Сохранить готовое | До stress/soak зафиксировать численные RAM/cache/handles/threads/workers/queue/time budgets по обязательным профилям |

### P16: Внешняя интеграция Harvester

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| P16.C349.01 | blocked | Внешнее Linux-подключение; G10 | Получить отдельную задачу/разрешение на реальные Harvester events/button |
| P16.C350.01 | blocked | Внешнее Linux-подключение; G10 | Реальный Harvester → Linux Qt: start/update/complete/error/cancel/release |
| P16.C350.02 | blocked | Следующее Windows-подключение | Реальный Harvester → Windows Qt: тот же conformance |
| P16.C350.03 | blocked | Следующее Windows-подключение | Реальный Harvester → Classic: тот же conformance |

### P17: Итоговые пакеты и GitHub release

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| P17.C139 | done | Сохранить готовое | SDK 1.83: clean SDK ZIP (318 SHA), portable трёх редакций и Linux `.deb`; 39 сценариев распакованных пакетов и 11 установленного Linux. Опубликованный prerelease: SHA-256/size всех семи assets сверены с GitHub  |
| P17.C154 | done | Сохранить готовое | Ordinary main/пакетная приёмка AAC 1.84: 107 финальных сценариев с десятью SDK-модулями из пакета, ещё 90 повторов исправленной Classic и 4 controlled-index-lag сценария; Linux обновлён с backup/сохранением INI |
| P17.C155 | done | Сохранить готовое | Экспериментальная поставка SDK/runtime 1.84: source-clean SDK ZIP, отдельные portable трёх редакций и .deb, tag/commit d920adcfe, серверные SHA-256 и полная обратная загрузка семи assets, Linux backup/неизменны |
| P17.C358 | done | Сохранить готовое | Ограниченный кандидат AAC 1.84: ordinary main, чистый .deb и portable, атомарное обновление Linux и сохранность профиля. |
| P17.C359 | done | Сохранить готовое | Локализован и исправлен Classic completed-seek race: parent cache complete опережал локальный fragment index. Старый код отказал с задержкой 800 ms, исправленный прошёл на том же MP4; подтверждены обычный EXE и |
| P17.C361.01 | todo | Ограниченная приёмка; G9 | Три окончательные проверенные сборки из одного commit |
| P17.C361.02 | todo | Расширение после выпуска | Windows Classic EXE и MSI |
| P17.C361.03 | todo | Расширение после выпуска | Windows Qt EXE и MSI |
| P17.C361.04 | todo | Расширение после выпуска | Linux DEB и portable |
| P17.C361.05 | todo | Ограниченная приёмка; G9 | Совместимый SDK, writer/client и инструкции интеграции |
| P17.C362.01 | todo | Ограниченная приёмка; G9 | Исходники и воспроизводимые test fixtures с происхождением |
| P17.C362.02 | todo | Ограниченная приёмка; G9 | Backend versions/build options/licenses |
| P17.C362.03 | todo | Ограниченная приёмка; G9 | Итоговая matrix с точными native exit codes |
| P17.C363.01 | todo | Расширение после выпуска | Clean install/upgrade Windows Classic и Qt без смешения профилей |
| P17.C363.02 | todo | Ограниченная приёмка; G9 | Clean install/upgrade Linux с backup и сохранением INI |
| P17.C363.03 | todo | Ограниченная приёмка; G9 | Проверка независимости регистраций/IPC и соседних MPC/MPMY установок |
| P17.C364.01 | todo | Расширение после выпуска | Опубликовать окончательный GitHub release после итоговых gates |
| P17.C364.02 | todo | Расширение после выпуска | Скачать опубликованные assets и проверить checksums/source commit |

### H: Атрибуция четырёх исторических сбоев

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| H.C119.01 | blocked | Историческое условие | Сохранить close-stage/PID/TID/lock/native-I/O данные при новом естественном Linux release >2s |
| H.C119.02 | blocked | Историческое условие | Установить причину по захваченному естественному отказу; не приписывать ему искусственный registry lock |
| H.C129.01 | blocked | Историческое условие | Сохранить baseline и failed resource snapshot до assert при новом Classic heartbeat-12 отказе |
| H.C129.02 | blocked | Историческое условие | При воспроизведении установить инициатора; не считать DWM-fix доказательством причины старого события |
| H.C137.01 | blocked | Историческое условие | Сохранять первый JSON/receipt и точное время неуспешного Windows Qt наблюдения |
| H.C137.02 | blocked | Историческое условие | При воспроизведении атрибутировать старый reader-release assertion отдельно от времени закрытия окна |
| H.C158.01 | blocked | Историческое условие | Захватить origin/callback временных TppWorkerThread при превышении строгого AAC budget |
| H.C158.02 | blocked | Историческое условие | Установить инициирующий callback и проверить исходный немедленный resource gate |

### F0: Общая архитектура и три независимые редакции

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| F0.01 | done | Сохранить готовое | Сравнение возможностей и правила Classic↔Qt переноса |
| F0.02 | done | Сохранить готовое | Раздельные branding/логотипы/#LiberVixer и названия трёх редакций |
| F0.03 | done | Сохранить готовое | Независимые EXE/INI/IPC endpoints/ProgID и portable данные |

### F1: Общие команды, defaults и профили

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| F1.01 | done | Сохранить готовое | Общий каталог43 команд и адаптеры с постоянными IDs |
| F1.02 | done | Сохранить готовое | Общие Qt defaults; сохранённый профиль выше defaults |
| F1.03 | done | Сохранить готовое | Сохранить native defaults/клавиши Classic после отката |
| F1.04 | done | Сохранить готовое | OSD off, запоминание окна и отключённое ограничение пропорций окна по кадру |
| F1.05 | done | Сохранить готовое | Проверки новых/изменённых профилей, клавиш и сохранности установок |

### F2: Обе Qt-платформы и автоматическая проверка

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| F2.01 | done | Сохранить готовое | Общие CMake группы Qt и отдельные native OS tests |
| F2.02 | done | Сохранить готовое | Win32 APPCOMMAND и Linux MPRIS адаптеры |
| F2.03 | todo | Расширение после выпуска | Классифицировать весь Qt-корпус: общий/OS-adapter/Linux-only/Windows-only |
| F2.04 | todo | Расширение после выпуска | Подключить самостоятельный Windows Qt CI workflow |
| F2.05 | todo | Расширение после выпуска | Проверять portable Windows Qt на системном PATH без developer SDK |
| F2.06 | todo | Расширение после выпуска | Убрать Linux-only backend варианты из Windows Qt и показывать реальный fallback |

### F3: Интерфейс и управление семейства

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| F3.01 | done | Сохранить готовое | Девять общих Qt меню, контекстные действия, дерево/вкладки/поиск/загрузка настроек |
| F3.02 | done | Сохранить готовое | Classic: только порядок родных меню/страниц с сохранением переводов и темы |
| F3.03 | done | Сохранить готовое | Classic dark settings: рамки/scrollbars/checkboxes/встроенные фильтры |
| F3.04 | done | Сохранить готовое | Панель Classic↔Qt: hover/pressed, Previous/Next, Open/Frame ПКМ |
| F3.05 | done | Сохранить готовое | Заголовок/нижняя строка/громкость/цвет линий глав и светлая тема |
| F3.06 | done | Сохранить готовое | Плейлисты, история, избранное и собственные форматы каждой редакции |

### F5: Мастер переноса библиотеки и предпочтений

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| F5.01 | deferred | Прежняя отсрочка | Нейтральный формат истории/избранного и общих предпочтений Classic↔Qt |
| F5.02 | deferred | Прежняя отсрочка | Предпросмотр импорта с несовместимыми полями и Windows/Linux paths |
| F5.03 | deferred | Прежняя отсрочка | Проверить перенос без изменения исходной установки/файлов |

### F6: Мультимедиа и платформенные ограничения

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| F6.02 | done | Сохранить готовое | Qt Windows/Linux: два PCM выхода и собственные audio adapters |
| F6.03 | todo | Расширение после выпуска | Общие сценарии SRT/ASS, оформления и сохранения subtitle editor |
| F6.04 | todo | Расширение после выпуска | Сравнить семантику audio delay/gain/mixer/filter диапазонов трёх редакций |
| F6.05 | todo | Расширение после выпуска | Общие пресеты crop/pan/цвет/скейлеры и диагностика фактического decoder/renderer/AO |
| F6.06 | todo | Расширение после выпуска | WinLIRC/SMTC/global hotkeys: определить применимую платформенную совместимость без требования одинакового backend |
| F6.07 | todo | Расширение после выпуска | Расширенный безопасный GLSL hook importer за пределами текущего ограниченного профиля |
| F6.08 | deferred | Прежняя отсрочка | Физические мониторы/GPU/HDR/стерео/HDMI/S-PDIF/ресиверы/пульты |
| F6.09 | deferred | Прежняя отсрочка | Меню дисков |
| F6.10 | deferred | Прежняя отсрочка | Аналоговое ТВ |
| F6.11 | deferred | Прежняя отсрочка | Физические устройства захвата/ТВ |
| F6.01.L05 | done | Сохранить готовое | Действия после окончания — только описанная программная часть |
| F6.01.L01 | done | Сохранить готовое | Открытие файлов и источников — только описанная программная часть |
| F6.01.L02 | done | Сохранить готовое | Онлайн-видео и сеть — только описанная программная часть |
| F6.01.L03 | done | Сохранить готовое | Диски и устройства — только описанная программная часть |
| F6.01.L04 | done | Сохранить готовое | Управление воспроизведением — только описанная программная часть |
| F6.01.L06 | done | Сохранить готовое | Плейлист — расширенные возможности — только описанная программная часть |
| F6.01.L07 | done | Сохранить готовое | Форматы и поведение плейлиста — только описанная программная часть |
| F6.01.L08 | done | Сохранить готовое | История и избранное — только описанная программная часть |
| F6.01.L09 | done | Сохранить готовое | Окно и полный экран — только описанная программная часть |
| F6.01.L10 | done | Сохранить готовое | Оформление, OSD и превью — только описанная программная часть |
| F6.01.L11 | done | Сохранить готовое | Клавиатура, мышь, внешнее управление — только описанная программная часть |
| F6.01.L12 | done | Сохранить готовое | Pan&Scan и преобразования — только описанная программная часть |
| F6.01.L13 | done | Сохранить готовое | Расширенные субтитры — только описанная программная часть |
| F6.01.L14 | done | Сохранить готовое | Расширенный звук — только описанная программная часть |
| F6.01.L15 | done | Сохранить готовое | Видеовывод и обработка — только описанная программная часть |
| F6.01.L16 | done | Сохранить готовое | Свойства, диагностика, сохранение — только описанная программная часть |
| F6.01.L17 | done | Сохранить готовое | Интеграция, профиль, обслуживание — только описанная программная часть |

### F7: Общий цикл сборки и версии семейства

| ID | Глобальный статус | Объём первого выпуска | Пункт |
| --- | --- | --- | --- |
| F7.01 | done | Сохранить готовое | 0.2.0: три portable, Windows MSI/EXE и Linux DEB опубликованы |
| F7.02 | done | Сохранить готовое | Общий family release manifest с commit/versions/hashes |
| F7.03 | todo | Расширение после выпуска | Общий CI цикл трёх редакций с aggregate report |
| F7.04 | todo | Расширение после выпуска | Один процесс сборки пакетов из одного commit и общий release gate |

## Следующее действие

После принятия ограниченного ТЗ начать G1/G2 с текущих native routes. Прежний nextWork P02.C148.03 сохранён в глобальном реестре и не является автоматически первым gate пилота.
Во время подготовки этого разбора не закрыт ни один implementation ID; новые playback/Harvester PASS не объявлены.
