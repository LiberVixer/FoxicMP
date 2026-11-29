# Полезный Linux preview: результат проверки

23 ноября 2026. Первая сокращённая поставка, Linux Qt. Harvester не менялся.
[Машинный отчёт](ProgressivePracticalLinuxValidation-2026-11-23.json),
[принятый план](FoxicMPLinuxPreviewPlan-2026-11-23.md),
[контрольные блоки](FoxicMPLinuxPreviewRelease-2026-11-23.json).

## Что готово

Четыре native пути: separate fMP4 H.264/AAC-LC и AV1/AAC-LC, indexed MP4
H.264/AAC-LC и growing MPEG-TS H.264/AAC-LC. В распакованном комплекте прошли
≥20 s до complete, buffering, manual pause при append, resume, backward seek,
complete, end seek/natural EOF и filesClosed. Нормальный exit плеера — 0.

Отдельно исходные Rutube TS и VK MP4 от 21 ноября воспроизведены порциями
без нормализации контейнера; два normal exits 0. Это offline replay, не новая
сетевая загрузка. Qt host на текущем коде проверил changing video/audio и главы:
пять функциональных случаев, семь QtTest результатов с init/cleanup, exit 0.
Загружен complete SRT с 5251 cues, invalid optional SRT не остановил A/V.

Python ConfirmedPreview проверен с потерей реально принятых start/update/error
ответов. У update API требует возрастающую revision: helper сначала сверяет
status/identity/revision и не повторяет принятый update. Повтор не создаёт
другого reader. Error acceptance отделён от последующего filesClosed.

## Память и перемотка

У двух separate fMP4 tracks Linux раньше оставлял включённым большой packet
back-cache libmpv. Такие данные уже доступны через verified fragment indexes.
Теперь H.264/AV1 + AAC используют существующий confirmed-source byte seek и
чтение по потребности, как ранее multi-track. Проприетарного декодера,
перекодирования, ослабления SHA и новых пользовательских defaults нет.
Поведение Windows этим Linux guard не изменено; Windows здесь не проверялся.

Один непрерывный progressive reader: **1802.52 s**, тот же PID,
источник физически неполон и не complete. 1747 samples,
максимальный интервал 1.224 s.

| Показатель | Результат | Допуск |
| --- | ---: | ---: |
| Рост RSS, позднее окно относительно прогретого | 10.95 MiB | 32 MiB |
| Рост private/RssAnon | 10.69 MiB | 32 MiB |
| Рост fd / threads | 1 / 0 | 8 / 2 |
| Средний CPU последней минуты | 0.361 core | 2 cores |
| Наибольший release выбранных проверок | 0.501 s | 2 s |

После измерения плеер вернулся к 2 s по исходным подтверждённым bytes, сохранив
reader identity; кэш прошлых пакетов для этого не нужен. Дополнительно прошли
20 start/close/cancel/error циклов одного private main, normal exit 0.
Утилита не применяла allocator trim, перезапуск приложения или loop готового
файла вместо progressive. Измерялся native player; тестовый writer и private
X11/Pulse отдельно. Физический A/V и отдельное измерение 30-minute drift здесь
не заявляются.

## Установка и пакет

Установленный `_bin/FoxicMPQt-linux-x64/foxicmp-qt` заменён атомарно.
Backup: `FoxicMPQt-linux-backup-before-practical-preview-20261123T054427Z`. Сохранены INI и 728
остальных файлов; workers побайтно прежние. Просмотр не останавливался.
SHA256 EXE: `c1f73f224fd40eaf368d2be0d675e63caab2b9026c45fbd8c612b803c094a366`.

Пакет содержит EXE/workers, compatible Python client, practical publisher,
четыре generated fixtures, тесты, инструкции другому чату, source snapshot,
лицензию, hashes и результаты. System Qt/mpv/FFmpeg shared libraries не вложены;
список зависимостей и проверка окружения включены. Личный INI/история/backups
плеера и скачанные чужие ролики исключены.

## Границы

Первая поставка готовит player-side подключение. Настоящие кнопка/события,
final merge/archive и пилот 9 VOD в Harvester выполняются отдельным чатом.
Windows/WebM/Live/вся 619-row матрица и hardware/Wayland не квалифицированы.
Материалы — generated CFR25 small-frame fixtures и cached originals, без
обещания всех разрешений, профилей или VFR. UI ack ≤200 ms отдельно не измерялся.
Старые широкие IDs не закрываются приёмкой их Linux-подмножества.

Все исходные неудачи сохранены: IPC sandbox, reference append >16 MiB,
диагностический /proc parser, premature terminal-release assertion, неверное
subtitle field, недооценённый generated TS audio tail, lost-update replay и
прерванные long runs. Общий candidate CTest driver имел exit 8 из-за старой TS
fixture. Он не считается полным успешным прогоном; его real replay/long tests
прошли индивидуально, а исправленные 4 fixture cases и recovery прошли отдельной
полностью успешной проверкой распакованного пакета.

Финальный архив: `_bin/FoxicMP-Harvester-Linux-preview-20261123.zip` (19 824 500 bytes).
SHA256: `94a771006c8e16058db8e42782d1ce413a1c5f1798c9999a0970c3b4e8f33edd`. После распаковки проверены все members/hashes и
совпадение runtime payload с прошедшим приёмку комплектом. Дополнительный
installed-player smoke с клиентом финального архива прошёл, normal exit 0.
