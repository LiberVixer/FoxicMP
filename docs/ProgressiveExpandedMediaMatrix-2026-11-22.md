# Расширенная матрица FX-02, 22 ноября 2026

Работа **P02.FX02.01**: конечный план приёмки трёх редакций, revision 1.
Машинные определения: [JSON](ProgressiveExpandedMediaMatrix-2026-11-22.json).
Это фиксация объёма, без нового воспроизведения, сборок, установки и изменений Harvester.

Зафиксировано **619 строк**: 600 положительных тестовых строк и 19 отрицательных/waiting контролей; **1857 ячеек** LQ/WQ/WC.
Прежние **143 bounded-профиля** сохранены отдельным срезом с исходными evidence и admission, без выдачи их за все новые варианты.

## Правила чтения

Каждая строка ссылается на полностью заданные video/audio profiles: codec, profile/level, bit depth/chroma, fps, rate, channels/layout, sample-entry/CodecID, index и clock policy. Level в каталоге — точная цель будущего fixture, а не утверждение о уже испытанном level. Для неприменимого параметра указана причина, а не wildcard.
Частоты/каналы и контейнеры не перемножаются автоматически. Варианты B-frames, VFR, alt-ref, hidden frames, priming, pre-skip, DiscardPadding и layout/downmix названы отдельными строками. Остальные неизвестные варианты не получают PASS по сходству.
Видео 320×180 выбрано для воспроизводимого codec/reference теста. Объявленный level не обещает производительность на максимально разрешённом этим level разрешении; длительные и нагрузочные прогоны остаются отдельными задачами. H.264 High10 и более широкие chroma/profile-наборы вне этого frozen объёма не объявляются универсально unsupported.
Матрица — локальный артефакт; она не отправляется одной IPC-командой. Лимит командного JSON 65 536 bytes сохраняется.
Кандидат capability означает только наличие связанного пути в исходниках. Точные guards остаются в прежнем контракте. У не принятых строк target path — задача разработки через confirmed local I/O, без второго скачивания/перекодирования.
Rows являются тестами существующих work IDs; они не добавляют сотни задач в реестр. Новый профиль приёмки не равен новой advertised capability.

## Форматы

| Группа | Строк | Назначение |
|---|---:|---|
| FMP4 | 38 | Фрагментированный MP4 |
| MP4 | 38 | Обычный MP4 |
| MOV | 16 | QuickTime MOV |
| WEBM | 49 | WebM |
| MKV | 95 | Matroska |
| TS | 19 | MPEG-TS |
| M4A | 20 | M4A AAC / MP4 audio |
| ADTS | 10 | ADTS AAC |
| MP3 | 36 | MPEG audio |
| OGG | 24 | Ogg Opus/Vorbis |
| FLAC | 40 | FLAC |
| WAVE | 100 | WAV/RF64 |
| AC3 | 21 | AC-3/E-AC-3 |
| LEGACY | 14 | Локальные AVI/FLV/MPEG |
| SEGMENTS | 24 | Конечные локальные HLS/DASH segments |
| VARIANTS | 56 | Отдельные временные/структурные профили |
| NEGATIVE | 19 | Отрицательные и waiting-контроли |

## Результаты редакций

| Редакция | Исторический точный PASS | NOT_TESTED | FAIL / BLOCKED |
|---|---:|---:|---:|
| linux-qt | 5 | 614 | 0 / 0 |
| windows-qt | 5 | 614 | 0 / 0 |
| windows-classic | 5 | 614 | 0 / 0 |

Импортированы только пять точных обычных M4A case IDs из отчёта SDK1.107: 48000-1-2-head, 44100-2-2-tail, 48000-1-5-tail, 44100-2-5-head, 48000-2-29-tail. У каждой ОС собственные main/native pointers, gates, exit=0 и SHA256 испытанного EXE. Это не повторная проверка нынешних бинарников. Остальные старые тесты сохранены в inheritedProfiles/evidence, без расширения их области.
NOT_TESTED означает отсутствие полного доказательства именно этой frozen строки. Это не утверждение, что похожий файл сейчас не играет. Отсутствие decoder/fixture/ОС при будущей проверке отмечается BLOCKED с причиной, а не N/A у обязательного положительного профиля.
Ни один новый запуск плеера или downloader этим документом не заявляется. Числа PASS — перенос старых точных доказательств, не прогресс реализации текущего задания.

## Приёмка строки

Metadata admission → native/worker → реальный decoder/player. Для положительного профиля нужны не менее 10 s до writer complete, физически неполные необходимые ресурсы и новые подтверждённые bytes во время просмотра. Отдельно сравнить compressed payload/PTS/DTS и decoded frame/PCM windows; проверить pause/seek/wait/reopen/EOF/release и limits. Ни worker-only, ни наличие декодера в библиотеке не закрывают строку.
Сохранять exact test ID, edition/OS, fixture SHA, commit+dirty diff, EXE/worker/backend hashes, ожидаемое/фактическое поведение и exit. Release и physical A/V — отдельные доказательства. Существующие physical/hardware/network/removable ограничения сохранены, Wayland исключён; live/event остаётся отдельным E5.
M4A строка включает .m4a/.mp4 с явным адаптером m4a; это не допуск всех ordinary MP4 audio codecs. MPEG legacy/AVI/FLV требуют валидного локального reference fixture. Поддержка определяется байтами/дорожками, а не расширением или доменом.

## Каталог видео

Это точные цели reference fixture, а не перечень уже доказанных уровней. При videoOverrides применяется указанная в строке частота/VFR/B-frame схема. Для VP9 level задаёт ограничения/metadata binding, а не выдуманное поле внутри каждого кадра.

| ID | Codec / profile / level | Bits / chroma | CFR fps | Размер |
|---|---|---|---|---|
| AVC8 | h264 / High / 4.1 | 8 / 4:2:0 | 25/1 | 320×180 |
| AVCBASE | h264 / Baseline / 3.1 | 8 / 4:2:0 | 30/1 | 320×180 |
| AVCMAIN | h264 / Main / 3.1 | 8 / 4:2:0 | 30/1 | 320×180 |
| HEVC8 | hevc / Main / 4.0 | 8 / 4:2:0 | 25/1 | 320×180 |
| HEVC10 | hevc / Main10 / 4.0 | 10 / 4:2:0 | 30000/1001 | 320×180 |
| VP8 | vp8 / bitstream-version-0 / не определён кодеком | 8 / 4:2:0 | 30/1 | 320×180 |
| VP9P0 | vp9 / 0 / 3.1 | 8 / 4:2:0 | 25/1 | 320×180 |
| VP9P2 | vp9 / 2 / 3.1 | 10 / 4:2:0 | 30000/1001 | 320×180 |
| AV18 | av1 / Main / 3.1 | 8 / 4:2:0 | 25/1 | 320×180 |
| AV110 | av1 / Main / 3.1 | 10 / 4:2:0 | 30000/1001 | 320×180 |
| MP2V | mpeg2video / Main / Main | 8 / 4:2:0 | 25/1 | 720×576 |
| MP4V | mpeg4-part2 / Advanced-Simple / 5 | 8 / 4:2:0 | 25/1 | 320×180 |

## Каталог аудио

Прочерк в coded bits означает неприменимость фиксированной PCM разрядности к perceptual codec. AAC AOT/core rate, Opus mapping/pre-skip, FLAC blocks, PCM mask/alignment и MPEG version находятся в соответствующем объекте JSON; это обязательные параметры определения, не свободные wildcards.

| ID | Codec / profile | Output Hz | Channels / layout | Coded bits |
|---|---|---:|---|---:|
| AAC44100-1 | aac-lc / AAC-LC | 44100 | 1 / mono | — |
| HE44100-1 | he-aac / HE-AACv1 | 44100 | 1 / mono | — |
| AAC44100-2 | aac-lc / AAC-LC | 44100 | 2 / stereo | — |
| HE44100-2 | he-aac / HE-AACv1 | 44100 | 2 / stereo | — |
| PS44100-2 | he-aac / HE-AACv2 | 44100 | 2 / stereo | — |
| AAC48000-1 | aac-lc / AAC-LC | 48000 | 1 / mono | — |
| HE48000-1 | he-aac / HE-AACv1 | 48000 | 1 / mono | — |
| AAC48000-2 | aac-lc / AAC-LC | 48000 | 2 / stereo | — |
| HE48000-2 | he-aac / HE-AACv1 | 48000 | 2 / stereo | — |
| PS48000-2 | he-aac / HE-AACv2 | 48000 | 2 / stereo | — |
| AAC48000-6 | aac-lc / AAC-LC | 48000 | 6 / 5.1 | — |
| AAC48000-8 | aac-lc / AAC-LC | 48000 | 8 / 7.1 | — |
| OPUS1 | opus / Opus | 48000 | 1 / mono | — |
| OPUS2 | opus / Opus | 48000 | 2 / stereo | — |
| OPUS6 | opus / Opus | 48000 | 6 / 5.1 | — |
| OPUS8 | opus / Opus | 48000 | 8 / 7.1 | — |
| VORBIS44100-1 | vorbis / Vorbis-I | 44100 | 1 / mono | — |
| VORBIS44100-2 | vorbis / Vorbis-I | 44100 | 2 / stereo | — |
| VORBIS48000-1 | vorbis / Vorbis-I | 48000 | 1 / mono | — |
| VORBIS48000-2 | vorbis / Vorbis-I | 48000 | 2 / stereo | — |
| VORBIS96000-1 | vorbis / Vorbis-I | 96000 | 1 / mono | — |
| VORBIS96000-2 | vorbis / Vorbis-I | 96000 | 2 / stereo | — |
| VORBIS48000-6 | vorbis / Vorbis-I | 48000 | 6 / 5.1 | — |
| VORBIS48000-8 | vorbis / Vorbis-I | 48000 | 8 / 7.1 | — |
| FLAC44100-1-16 | flac / FLAC | 44100 | 1 / mono | 16 |
| FLAC44100-1-24 | flac / FLAC | 44100 | 1 / mono | 24 |
| FLAC44100-2-16 | flac / FLAC | 44100 | 2 / stereo | 16 |
| FLAC44100-2-24 | flac / FLAC | 44100 | 2 / stereo | 24 |
| FLAC48000-1-16 | flac / FLAC | 48000 | 1 / mono | 16 |
| FLAC48000-1-24 | flac / FLAC | 48000 | 1 / mono | 24 |
| FLAC48000-2-16 | flac / FLAC | 48000 | 2 / stereo | 16 |
| FLAC48000-2-24 | flac / FLAC | 48000 | 2 / stereo | 24 |
| FLAC48000-6-16 | flac / FLAC | 48000 | 6 / 5.1 | 16 |
| FLAC48000-6-24 | flac / FLAC | 48000 | 6 / 5.1 | 24 |
| FLAC48000-8-16 | flac / FLAC | 48000 | 8 / 7.1 | 16 |
| FLAC48000-8-24 | flac / FLAC | 48000 | 8 / 7.1 | 24 |
| FLAC88200-1-16 | flac / FLAC | 88200 | 1 / mono | 16 |
| FLAC88200-1-24 | flac / FLAC | 88200 | 1 / mono | 24 |
| FLAC88200-2-16 | flac / FLAC | 88200 | 2 / stereo | 16 |
| FLAC88200-2-24 | flac / FLAC | 88200 | 2 / stereo | 24 |
| FLAC96000-1-16 | flac / FLAC | 96000 | 1 / mono | 16 |
| FLAC96000-1-24 | flac / FLAC | 96000 | 1 / mono | 24 |
| FLAC96000-2-16 | flac / FLAC | 96000 | 2 / stereo | 16 |
| FLAC96000-2-24 | flac / FLAC | 96000 | 2 / stereo | 24 |
| MP3-1-32000-1 | mp3 / MPEG-1-Layer-III | 32000 | 1 / mono | — |
| MP3-1-32000-2 | mp3 / MPEG-1-Layer-III | 32000 | 2 / stereo | — |
| MP3-1-44100-1 | mp3 / MPEG-1-Layer-III | 44100 | 1 / mono | — |
| MP3-1-44100-2 | mp3 / MPEG-1-Layer-III | 44100 | 2 / stereo | — |
| MP3-1-48000-1 | mp3 / MPEG-1-Layer-III | 48000 | 1 / mono | — |
| MP3-1-48000-2 | mp3 / MPEG-1-Layer-III | 48000 | 2 / stereo | — |
| MP3-2-16000-1 | mp3 / MPEG-2-Layer-III | 16000 | 1 / mono | — |
| MP3-2-16000-2 | mp3 / MPEG-2-Layer-III | 16000 | 2 / stereo | — |
| MP3-2-22050-1 | mp3 / MPEG-2-Layer-III | 22050 | 1 / mono | — |
| MP3-2-22050-2 | mp3 / MPEG-2-Layer-III | 22050 | 2 / stereo | — |
| MP3-2-24000-1 | mp3 / MPEG-2-Layer-III | 24000 | 1 / mono | — |
| MP3-2-24000-2 | mp3 / MPEG-2-Layer-III | 24000 | 2 / stereo | — |
| MP3-2.5-8000-1 | mp3 / MPEG-2.5-Layer-III | 8000 | 1 / mono | — |
| MP3-2.5-8000-2 | mp3 / MPEG-2.5-Layer-III | 8000 | 2 / stereo | — |
| MP3-2.5-11025-1 | mp3 / MPEG-2.5-Layer-III | 11025 | 1 / mono | — |
| MP3-2.5-11025-2 | mp3 / MPEG-2.5-Layer-III | 11025 | 2 / stereo | — |
| MP3-2.5-12000-1 | mp3 / MPEG-2.5-Layer-III | 12000 | 1 / mono | — |
| MP3-2.5-12000-2 | mp3 / MPEG-2.5-Layer-III | 12000 | 2 / stereo | — |
| MP1-48000-2 | mp1 / MPEG-1-Layer-1 | 48000 | 2 / stereo | — |
| MP2-44100-2 | mp2 / MPEG-1-Layer-2 | 44100 | 2 / stereo | — |
| MP2-48000-2 | mp2 / MPEG-1-Layer-2 | 48000 | 2 / stereo | — |
| AC332000-1 | ac3 / AC-3 | 32000 | 1 / mono | — |
| AC332000-2 | ac3 / AC-3 | 32000 | 2 / stereo | — |
| AC332000-6 | ac3 / AC-3 | 32000 | 6 / 5.1 | — |
| AC344100-1 | ac3 / AC-3 | 44100 | 1 / mono | — |
| AC344100-2 | ac3 / AC-3 | 44100 | 2 / stereo | — |
| AC344100-6 | ac3 / AC-3 | 44100 | 6 / 5.1 | — |
| AC348000-1 | ac3 / AC-3 | 48000 | 1 / mono | — |
| AC348000-2 | ac3 / AC-3 | 48000 | 2 / stereo | — |
| AC348000-6 | ac3 / AC-3 | 48000 | 6 / 5.1 | — |
| EAC332000-1 | eac3 / E-AC-3 | 32000 | 1 / mono | — |
| EAC332000-2 | eac3 / E-AC-3 | 32000 | 2 / stereo | — |
| EAC332000-6 | eac3 / E-AC-3 | 32000 | 6 / 5.1 | — |
| EAC332000-8 | eac3 / E-AC-3 | 32000 | 8 / 7.1 | — |
| EAC344100-1 | eac3 / E-AC-3 | 44100 | 1 / mono | — |
| EAC344100-2 | eac3 / E-AC-3 | 44100 | 2 / stereo | — |
| EAC344100-6 | eac3 / E-AC-3 | 44100 | 6 / 5.1 | — |
| EAC344100-8 | eac3 / E-AC-3 | 44100 | 8 / 7.1 | — |
| EAC348000-1 | eac3 / E-AC-3 | 48000 | 1 / mono | — |
| EAC348000-2 | eac3 / E-AC-3 | 48000 | 2 / stereo | — |
| EAC348000-6 | eac3 / E-AC-3 | 48000 | 6 / 5.1 | — |
| EAC348000-8 | eac3 / E-AC-3 | 48000 | 8 / 7.1 | — |
| PCM-u8-44100-1 | pcm-u8 / integer-PCM | 44100 | 1 / mono | 8 |
| PCM-u8-44100-2 | pcm-u8 / integer-PCM | 44100 | 2 / stereo | 8 |
| PCM-u8-48000-1 | pcm-u8 / integer-PCM | 48000 | 1 / mono | 8 |
| PCM-u8-48000-2 | pcm-u8 / integer-PCM | 48000 | 2 / stereo | 8 |
| PCM-u8-96000-1 | pcm-u8 / integer-PCM | 96000 | 1 / mono | 8 |
| PCM-u8-96000-2 | pcm-u8 / integer-PCM | 96000 | 2 / stereo | 8 |
| PCM-u8-48000-6 | pcm-u8 / integer-PCM | 48000 | 6 / 5.1 | 8 |
| PCM-u8-48000-8 | pcm-u8 / integer-PCM | 48000 | 8 / 7.1 | 8 |
| PCM-s16le-44100-1 | pcm-s16le / integer-PCM | 44100 | 1 / mono | 16 |
| PCM-s16le-44100-2 | pcm-s16le / integer-PCM | 44100 | 2 / stereo | 16 |
| PCM-s16le-48000-1 | pcm-s16le / integer-PCM | 48000 | 1 / mono | 16 |
| PCM-s16le-48000-2 | pcm-s16le / integer-PCM | 48000 | 2 / stereo | 16 |
| PCM-s16le-96000-1 | pcm-s16le / integer-PCM | 96000 | 1 / mono | 16 |
| PCM-s16le-96000-2 | pcm-s16le / integer-PCM | 96000 | 2 / stereo | 16 |
| PCM-s16le-48000-6 | pcm-s16le / integer-PCM | 48000 | 6 / 5.1 | 16 |
| PCM-s16le-48000-8 | pcm-s16le / integer-PCM | 48000 | 8 / 7.1 | 16 |
| PCM-s24le-44100-1 | pcm-s24le / integer-PCM | 44100 | 1 / mono | 24 |
| PCM-s24le-44100-2 | pcm-s24le / integer-PCM | 44100 | 2 / stereo | 24 |
| PCM-s24le-48000-1 | pcm-s24le / integer-PCM | 48000 | 1 / mono | 24 |
| PCM-s24le-48000-2 | pcm-s24le / integer-PCM | 48000 | 2 / stereo | 24 |
| PCM-s24le-96000-1 | pcm-s24le / integer-PCM | 96000 | 1 / mono | 24 |
| PCM-s24le-96000-2 | pcm-s24le / integer-PCM | 96000 | 2 / stereo | 24 |
| PCM-s24le-48000-6 | pcm-s24le / integer-PCM | 48000 | 6 / 5.1 | 24 |
| PCM-s24le-48000-8 | pcm-s24le / integer-PCM | 48000 | 8 / 7.1 | 24 |
| PCM-s32le-44100-1 | pcm-s32le / integer-PCM | 44100 | 1 / mono | 32 |
| PCM-s32le-44100-2 | pcm-s32le / integer-PCM | 44100 | 2 / stereo | 32 |
| PCM-s32le-48000-1 | pcm-s32le / integer-PCM | 48000 | 1 / mono | 32 |
| PCM-s32le-48000-2 | pcm-s32le / integer-PCM | 48000 | 2 / stereo | 32 |
| PCM-s32le-96000-1 | pcm-s32le / integer-PCM | 96000 | 1 / mono | 32 |
| PCM-s32le-96000-2 | pcm-s32le / integer-PCM | 96000 | 2 / stereo | 32 |
| PCM-s32le-48000-6 | pcm-s32le / integer-PCM | 48000 | 6 / 5.1 | 32 |
| PCM-s32le-48000-8 | pcm-s32le / integer-PCM | 48000 | 8 / 7.1 | 32 |
| PCM-f32le-44100-1 | pcm-f32le / IEEE-float | 44100 | 1 / mono | 32 |
| PCM-f32le-44100-2 | pcm-f32le / IEEE-float | 44100 | 2 / stereo | 32 |
| PCM-f32le-48000-1 | pcm-f32le / IEEE-float | 48000 | 1 / mono | 32 |
| PCM-f32le-48000-2 | pcm-f32le / IEEE-float | 48000 | 2 / stereo | 32 |
| PCM-f32le-96000-1 | pcm-f32le / IEEE-float | 96000 | 1 / mono | 32 |
| PCM-f32le-96000-2 | pcm-f32le / IEEE-float | 96000 | 2 / stereo | 32 |
| PCM-f32le-48000-6 | pcm-f32le / IEEE-float | 48000 | 6 / 5.1 | 32 |
| PCM-f32le-48000-8 | pcm-f32le / IEEE-float | 48000 | 8 / 7.1 | 32 |
| PCM-f64le-44100-1 | pcm-f64le / IEEE-float | 44100 | 1 / mono | 64 |
| PCM-f64le-44100-2 | pcm-f64le / IEEE-float | 44100 | 2 / stereo | 64 |
| PCM-f64le-48000-1 | pcm-f64le / IEEE-float | 48000 | 1 / mono | 64 |
| PCM-f64le-48000-2 | pcm-f64le / IEEE-float | 48000 | 2 / stereo | 64 |
| PCM-f64le-96000-1 | pcm-f64le / IEEE-float | 96000 | 1 / mono | 64 |
| PCM-f64le-96000-2 | pcm-f64le / IEEE-float | 96000 | 2 / stereo | 64 |
| PCM-f64le-48000-6 | pcm-f64le / IEEE-float | 48000 | 6 / 5.1 | 64 |
| PCM-f64le-48000-8 | pcm-f64le / IEEE-float | 48000 | 8 / 7.1 | 64 |

## Все строки

| ID | Container / topology | Video | Audio | Index / features | LQ / WQ / WC |
|---|---|---|---|---|---|
| FMP4-separate-AVC8-aac-lc | fmp4 / separate-av | AVC8 | AAC48000-2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-growing-muxed-AVC8-aac-lc | fmp4 / muxed-av | AVC8 | AAC48000-2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-AVC8-aac-lc-head-index | mp4 / muxed-av | AVC8 | AAC48000-2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-AVC8-aac-lc-confirmed-tail-index | mp4 / muxed-av | AVC8 | AAC48000-2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-separate-AVC8-opus | fmp4 / separate-av | AVC8 | OPUS2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-growing-muxed-AVC8-opus | fmp4 / muxed-av | AVC8 | OPUS2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-AVC8-opus-head-index | mp4 / muxed-av | AVC8 | OPUS2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-AVC8-opus-confirmed-tail-index | mp4 / muxed-av | AVC8 | OPUS2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-video-AVC8 | fmp4 / video-only | AVC8 | — | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-separate-HEVC8-aac-lc | fmp4 / separate-av | HEVC8 | AAC48000-2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-growing-muxed-HEVC8-aac-lc | fmp4 / muxed-av | HEVC8 | AAC48000-2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-HEVC8-aac-lc-head-index | mp4 / muxed-av | HEVC8 | AAC48000-2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-HEVC8-aac-lc-confirmed-tail-index | mp4 / muxed-av | HEVC8 | AAC48000-2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-separate-HEVC8-opus | fmp4 / separate-av | HEVC8 | OPUS2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-growing-muxed-HEVC8-opus | fmp4 / muxed-av | HEVC8 | OPUS2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-HEVC8-opus-head-index | mp4 / muxed-av | HEVC8 | OPUS2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-HEVC8-opus-confirmed-tail-index | mp4 / muxed-av | HEVC8 | OPUS2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-video-HEVC8 | fmp4 / video-only | HEVC8 | — | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-separate-HEVC10-aac-lc | fmp4 / separate-av | HEVC10 | AAC48000-2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-growing-muxed-HEVC10-aac-lc | fmp4 / muxed-av | HEVC10 | AAC48000-2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-HEVC10-aac-lc-head-index | mp4 / muxed-av | HEVC10 | AAC48000-2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-HEVC10-aac-lc-confirmed-tail-index | mp4 / muxed-av | HEVC10 | AAC48000-2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-separate-HEVC10-opus | fmp4 / separate-av | HEVC10 | OPUS2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-growing-muxed-HEVC10-opus | fmp4 / muxed-av | HEVC10 | OPUS2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-HEVC10-opus-head-index | mp4 / muxed-av | HEVC10 | OPUS2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-HEVC10-opus-confirmed-tail-index | mp4 / muxed-av | HEVC10 | OPUS2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-video-HEVC10 | fmp4 / video-only | HEVC10 | — | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-separate-VP9P0-aac-lc | fmp4 / separate-av | VP9P0 | AAC48000-2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-growing-muxed-VP9P0-aac-lc | fmp4 / muxed-av | VP9P0 | AAC48000-2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-VP9P0-aac-lc-head-index | mp4 / muxed-av | VP9P0 | AAC48000-2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-VP9P0-aac-lc-confirmed-tail-index | mp4 / muxed-av | VP9P0 | AAC48000-2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-separate-VP9P0-opus | fmp4 / separate-av | VP9P0 | OPUS2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-growing-muxed-VP9P0-opus | fmp4 / muxed-av | VP9P0 | OPUS2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-VP9P0-opus-head-index | mp4 / muxed-av | VP9P0 | OPUS2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-VP9P0-opus-confirmed-tail-index | mp4 / muxed-av | VP9P0 | OPUS2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-video-VP9P0 | fmp4 / video-only | VP9P0 | — | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-separate-VP9P2-aac-lc | fmp4 / separate-av | VP9P2 | AAC48000-2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-growing-muxed-VP9P2-aac-lc | fmp4 / muxed-av | VP9P2 | AAC48000-2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-VP9P2-aac-lc-head-index | mp4 / muxed-av | VP9P2 | AAC48000-2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-VP9P2-aac-lc-confirmed-tail-index | mp4 / muxed-av | VP9P2 | AAC48000-2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-separate-VP9P2-opus | fmp4 / separate-av | VP9P2 | OPUS2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-growing-muxed-VP9P2-opus | fmp4 / muxed-av | VP9P2 | OPUS2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-VP9P2-opus-head-index | mp4 / muxed-av | VP9P2 | OPUS2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-VP9P2-opus-confirmed-tail-index | mp4 / muxed-av | VP9P2 | OPUS2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-video-VP9P2 | fmp4 / video-only | VP9P2 | — | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-separate-AV18-aac-lc | fmp4 / separate-av | AV18 | AAC48000-2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-growing-muxed-AV18-aac-lc | fmp4 / muxed-av | AV18 | AAC48000-2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-AV18-aac-lc-head-index | mp4 / muxed-av | AV18 | AAC48000-2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-AV18-aac-lc-confirmed-tail-index | mp4 / muxed-av | AV18 | AAC48000-2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-separate-AV18-opus | fmp4 / separate-av | AV18 | OPUS2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-growing-muxed-AV18-opus | fmp4 / muxed-av | AV18 | OPUS2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-AV18-opus-head-index | mp4 / muxed-av | AV18 | OPUS2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-AV18-opus-confirmed-tail-index | mp4 / muxed-av | AV18 | OPUS2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-video-AV18 | fmp4 / video-only | AV18 | — | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-separate-AV110-aac-lc | fmp4 / separate-av | AV110 | AAC48000-2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-growing-muxed-AV110-aac-lc | fmp4 / muxed-av | AV110 | AAC48000-2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-AV110-aac-lc-head-index | mp4 / muxed-av | AV110 | AAC48000-2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-AV110-aac-lc-confirmed-tail-index | mp4 / muxed-av | AV110 | AAC48000-2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-separate-AV110-opus | fmp4 / separate-av | AV110 | OPUS2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-growing-muxed-AV110-opus | fmp4 / muxed-av | AV110 | OPUS2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-AV110-opus-head-index | mp4 / muxed-av | AV110 | OPUS2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-AV110-opus-confirmed-tail-index | mp4 / muxed-av | AV110 | OPUS2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-video-AV110 | fmp4 / video-only | AV110 | — | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-audio-AAC48000-2 | fmp4 / audio-only | — | AAC48000-2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-audio-OPUS2 | fmp4 / audio-only | — | OPUS2 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FMP4-audio-FLAC48000-2-24 | fmp4 / audio-only | — | FLAC48000-2-24 | moof-mdat;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MOV-AVC8-0-head-index | mov / video-only | AVC8 | — | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MOV-AVC8-1-head-index | mov / muxed-av | AVC8 | AAC48000-2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MOV-AVC8-0-confirmed-tail-index | mov / video-only | AVC8 | — | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MOV-AVC8-1-confirmed-tail-index | mov / muxed-av | AVC8 | AAC48000-2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MOV-HEVC8-0-head-index | mov / video-only | HEVC8 | — | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MOV-HEVC8-1-head-index | mov / muxed-av | HEVC8 | AAC48000-2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MOV-HEVC8-0-confirmed-tail-index | mov / video-only | HEVC8 | — | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MOV-HEVC8-1-confirmed-tail-index | mov / muxed-av | HEVC8 | AAC48000-2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MOV-HEVC10-0-head-index | mov / video-only | HEVC10 | — | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MOV-HEVC10-1-head-index | mov / muxed-av | HEVC10 | AAC48000-2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MOV-HEVC10-0-confirmed-tail-index | mov / video-only | HEVC10 | — | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MOV-HEVC10-1-confirmed-tail-index | mov / muxed-av | HEVC10 | AAC48000-2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MOV-MP4V-0-head-index | mov / video-only | MP4V | — | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MOV-MP4V-1-head-index | mov / muxed-av | MP4V | AAC48000-2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MOV-MP4V-0-confirmed-tail-index | mov / video-only | MP4V | — | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MOV-MP4V-1-confirmed-tail-index | mov / muxed-av | MP4V | AAC48000-2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP8-opus-separate-finite-clusters | webm / separate-av | VP8 | OPUS2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP8-opus-separate-unknown-clusters | webm / separate-av | VP8 | OPUS2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP8-opus-growing-muxed-finite-clusters | webm / muxed-av | VP8 | OPUS2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP8-opus-growing-muxed-unknown-clusters | webm / muxed-av | VP8 | OPUS2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP8-vorbis-separate-finite-clusters | webm / separate-av | VP8 | VORBIS48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP8-vorbis-separate-unknown-clusters | webm / separate-av | VP8 | VORBIS48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP8-vorbis-growing-muxed-finite-clusters | webm / muxed-av | VP8 | VORBIS48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP8-vorbis-growing-muxed-unknown-clusters | webm / muxed-av | VP8 | VORBIS48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-video-VP8 | webm / video-only | VP8 | — | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP9P0-opus-separate-finite-clusters | webm / separate-av | VP9P0 | OPUS2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP9P0-opus-separate-unknown-clusters | webm / separate-av | VP9P0 | OPUS2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP9P0-opus-growing-muxed-finite-clusters | webm / muxed-av | VP9P0 | OPUS2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP9P0-opus-growing-muxed-unknown-clusters | webm / muxed-av | VP9P0 | OPUS2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP9P0-vorbis-separate-finite-clusters | webm / separate-av | VP9P0 | VORBIS48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP9P0-vorbis-separate-unknown-clusters | webm / separate-av | VP9P0 | VORBIS48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP9P0-vorbis-growing-muxed-finite-clusters | webm / muxed-av | VP9P0 | VORBIS48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP9P0-vorbis-growing-muxed-unknown-clusters | webm / muxed-av | VP9P0 | VORBIS48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-video-VP9P0 | webm / video-only | VP9P0 | — | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP9P2-opus-separate-finite-clusters | webm / separate-av | VP9P2 | OPUS2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP9P2-opus-separate-unknown-clusters | webm / separate-av | VP9P2 | OPUS2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP9P2-opus-growing-muxed-finite-clusters | webm / muxed-av | VP9P2 | OPUS2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP9P2-opus-growing-muxed-unknown-clusters | webm / muxed-av | VP9P2 | OPUS2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP9P2-vorbis-separate-finite-clusters | webm / separate-av | VP9P2 | VORBIS48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP9P2-vorbis-separate-unknown-clusters | webm / separate-av | VP9P2 | VORBIS48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP9P2-vorbis-growing-muxed-finite-clusters | webm / muxed-av | VP9P2 | VORBIS48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-VP9P2-vorbis-growing-muxed-unknown-clusters | webm / muxed-av | VP9P2 | VORBIS48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-video-VP9P2 | webm / video-only | VP9P2 | — | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-AV18-opus-separate-finite-clusters | webm / separate-av | AV18 | OPUS2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-AV18-opus-separate-unknown-clusters | webm / separate-av | AV18 | OPUS2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-AV18-opus-growing-muxed-finite-clusters | webm / muxed-av | AV18 | OPUS2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-AV18-opus-growing-muxed-unknown-clusters | webm / muxed-av | AV18 | OPUS2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-AV18-vorbis-separate-finite-clusters | webm / separate-av | AV18 | VORBIS48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-AV18-vorbis-separate-unknown-clusters | webm / separate-av | AV18 | VORBIS48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-AV18-vorbis-growing-muxed-finite-clusters | webm / muxed-av | AV18 | VORBIS48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-AV18-vorbis-growing-muxed-unknown-clusters | webm / muxed-av | AV18 | VORBIS48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-video-AV18 | webm / video-only | AV18 | — | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-AV110-opus-separate-finite-clusters | webm / separate-av | AV110 | OPUS2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-AV110-opus-separate-unknown-clusters | webm / separate-av | AV110 | OPUS2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-AV110-opus-growing-muxed-finite-clusters | webm / muxed-av | AV110 | OPUS2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-AV110-opus-growing-muxed-unknown-clusters | webm / muxed-av | AV110 | OPUS2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-AV110-vorbis-separate-finite-clusters | webm / separate-av | AV110 | VORBIS48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-AV110-vorbis-separate-unknown-clusters | webm / separate-av | AV110 | VORBIS48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-AV110-vorbis-growing-muxed-finite-clusters | webm / muxed-av | AV110 | VORBIS48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-AV110-vorbis-growing-muxed-unknown-clusters | webm / muxed-av | AV110 | VORBIS48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-video-AV110 | webm / video-only | AV110 | — | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AVC8-AAC48000-2-finite-clusters | matroska / muxed-av | AVC8 | AAC48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AVC8-AAC48000-2-unknown-clusters | matroska / muxed-av | AVC8 | AAC48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AVC8-OPUS2-finite-clusters | matroska / muxed-av | AVC8 | OPUS2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AVC8-OPUS2-unknown-clusters | matroska / muxed-av | AVC8 | OPUS2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AVC8-VORBIS48000-2-finite-clusters | matroska / muxed-av | AVC8 | VORBIS48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AVC8-VORBIS48000-2-unknown-clusters | matroska / muxed-av | AVC8 | VORBIS48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AVC8-FLAC48000-2-24-finite-clusters | matroska / muxed-av | AVC8 | FLAC48000-2-24 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AVC8-FLAC48000-2-24-unknown-clusters | matroska / muxed-av | AVC8 | FLAC48000-2-24 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AVC8-AC348000-2-finite-clusters | matroska / muxed-av | AVC8 | AC348000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AVC8-AC348000-2-unknown-clusters | matroska / muxed-av | AVC8 | AC348000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AVC8-EAC348000-2-finite-clusters | matroska / muxed-av | AVC8 | EAC348000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AVC8-EAC348000-2-unknown-clusters | matroska / muxed-av | AVC8 | EAC348000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-video-AVC8 | matroska / video-only | AVC8 | — | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC8-AAC48000-2-finite-clusters | matroska / muxed-av | HEVC8 | AAC48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC8-AAC48000-2-unknown-clusters | matroska / muxed-av | HEVC8 | AAC48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC8-OPUS2-finite-clusters | matroska / muxed-av | HEVC8 | OPUS2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC8-OPUS2-unknown-clusters | matroska / muxed-av | HEVC8 | OPUS2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC8-VORBIS48000-2-finite-clusters | matroska / muxed-av | HEVC8 | VORBIS48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC8-VORBIS48000-2-unknown-clusters | matroska / muxed-av | HEVC8 | VORBIS48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC8-FLAC48000-2-24-finite-clusters | matroska / muxed-av | HEVC8 | FLAC48000-2-24 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC8-FLAC48000-2-24-unknown-clusters | matroska / muxed-av | HEVC8 | FLAC48000-2-24 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC8-AC348000-2-finite-clusters | matroska / muxed-av | HEVC8 | AC348000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC8-AC348000-2-unknown-clusters | matroska / muxed-av | HEVC8 | AC348000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC8-EAC348000-2-finite-clusters | matroska / muxed-av | HEVC8 | EAC348000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC8-EAC348000-2-unknown-clusters | matroska / muxed-av | HEVC8 | EAC348000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-video-HEVC8 | matroska / video-only | HEVC8 | — | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC10-AAC48000-2-finite-clusters | matroska / muxed-av | HEVC10 | AAC48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC10-AAC48000-2-unknown-clusters | matroska / muxed-av | HEVC10 | AAC48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC10-OPUS2-finite-clusters | matroska / muxed-av | HEVC10 | OPUS2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC10-OPUS2-unknown-clusters | matroska / muxed-av | HEVC10 | OPUS2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC10-VORBIS48000-2-finite-clusters | matroska / muxed-av | HEVC10 | VORBIS48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC10-VORBIS48000-2-unknown-clusters | matroska / muxed-av | HEVC10 | VORBIS48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC10-FLAC48000-2-24-finite-clusters | matroska / muxed-av | HEVC10 | FLAC48000-2-24 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC10-FLAC48000-2-24-unknown-clusters | matroska / muxed-av | HEVC10 | FLAC48000-2-24 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC10-AC348000-2-finite-clusters | matroska / muxed-av | HEVC10 | AC348000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC10-AC348000-2-unknown-clusters | matroska / muxed-av | HEVC10 | AC348000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC10-EAC348000-2-finite-clusters | matroska / muxed-av | HEVC10 | EAC348000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-HEVC10-EAC348000-2-unknown-clusters | matroska / muxed-av | HEVC10 | EAC348000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-video-HEVC10 | matroska / video-only | HEVC10 | — | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P0-AAC48000-2-finite-clusters | matroska / muxed-av | VP9P0 | AAC48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P0-AAC48000-2-unknown-clusters | matroska / muxed-av | VP9P0 | AAC48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P0-OPUS2-finite-clusters | matroska / muxed-av | VP9P0 | OPUS2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P0-OPUS2-unknown-clusters | matroska / muxed-av | VP9P0 | OPUS2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P0-VORBIS48000-2-finite-clusters | matroska / muxed-av | VP9P0 | VORBIS48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P0-VORBIS48000-2-unknown-clusters | matroska / muxed-av | VP9P0 | VORBIS48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P0-FLAC48000-2-24-finite-clusters | matroska / muxed-av | VP9P0 | FLAC48000-2-24 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P0-FLAC48000-2-24-unknown-clusters | matroska / muxed-av | VP9P0 | FLAC48000-2-24 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P0-AC348000-2-finite-clusters | matroska / muxed-av | VP9P0 | AC348000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P0-AC348000-2-unknown-clusters | matroska / muxed-av | VP9P0 | AC348000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P0-EAC348000-2-finite-clusters | matroska / muxed-av | VP9P0 | EAC348000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P0-EAC348000-2-unknown-clusters | matroska / muxed-av | VP9P0 | EAC348000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-video-VP9P0 | matroska / video-only | VP9P0 | — | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P2-AAC48000-2-finite-clusters | matroska / muxed-av | VP9P2 | AAC48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P2-AAC48000-2-unknown-clusters | matroska / muxed-av | VP9P2 | AAC48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P2-OPUS2-finite-clusters | matroska / muxed-av | VP9P2 | OPUS2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P2-OPUS2-unknown-clusters | matroska / muxed-av | VP9P2 | OPUS2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P2-VORBIS48000-2-finite-clusters | matroska / muxed-av | VP9P2 | VORBIS48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P2-VORBIS48000-2-unknown-clusters | matroska / muxed-av | VP9P2 | VORBIS48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P2-FLAC48000-2-24-finite-clusters | matroska / muxed-av | VP9P2 | FLAC48000-2-24 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P2-FLAC48000-2-24-unknown-clusters | matroska / muxed-av | VP9P2 | FLAC48000-2-24 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P2-AC348000-2-finite-clusters | matroska / muxed-av | VP9P2 | AC348000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P2-AC348000-2-unknown-clusters | matroska / muxed-av | VP9P2 | AC348000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P2-EAC348000-2-finite-clusters | matroska / muxed-av | VP9P2 | EAC348000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-VP9P2-EAC348000-2-unknown-clusters | matroska / muxed-av | VP9P2 | EAC348000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-video-VP9P2 | matroska / video-only | VP9P2 | — | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV18-AAC48000-2-finite-clusters | matroska / muxed-av | AV18 | AAC48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV18-AAC48000-2-unknown-clusters | matroska / muxed-av | AV18 | AAC48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV18-OPUS2-finite-clusters | matroska / muxed-av | AV18 | OPUS2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV18-OPUS2-unknown-clusters | matroska / muxed-av | AV18 | OPUS2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV18-VORBIS48000-2-finite-clusters | matroska / muxed-av | AV18 | VORBIS48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV18-VORBIS48000-2-unknown-clusters | matroska / muxed-av | AV18 | VORBIS48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV18-FLAC48000-2-24-finite-clusters | matroska / muxed-av | AV18 | FLAC48000-2-24 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV18-FLAC48000-2-24-unknown-clusters | matroska / muxed-av | AV18 | FLAC48000-2-24 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV18-AC348000-2-finite-clusters | matroska / muxed-av | AV18 | AC348000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV18-AC348000-2-unknown-clusters | matroska / muxed-av | AV18 | AC348000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV18-EAC348000-2-finite-clusters | matroska / muxed-av | AV18 | EAC348000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV18-EAC348000-2-unknown-clusters | matroska / muxed-av | AV18 | EAC348000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-video-AV18 | matroska / video-only | AV18 | — | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV110-AAC48000-2-finite-clusters | matroska / muxed-av | AV110 | AAC48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV110-AAC48000-2-unknown-clusters | matroska / muxed-av | AV110 | AAC48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV110-OPUS2-finite-clusters | matroska / muxed-av | AV110 | OPUS2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV110-OPUS2-unknown-clusters | matroska / muxed-av | AV110 | OPUS2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV110-VORBIS48000-2-finite-clusters | matroska / muxed-av | AV110 | VORBIS48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV110-VORBIS48000-2-unknown-clusters | matroska / muxed-av | AV110 | VORBIS48000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV110-FLAC48000-2-24-finite-clusters | matroska / muxed-av | AV110 | FLAC48000-2-24 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV110-FLAC48000-2-24-unknown-clusters | matroska / muxed-av | AV110 | FLAC48000-2-24 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV110-AC348000-2-finite-clusters | matroska / muxed-av | AV110 | AC348000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV110-AC348000-2-unknown-clusters | matroska / muxed-av | AV110 | AC348000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV110-EAC348000-2-finite-clusters | matroska / muxed-av | AV110 | EAC348000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-AV110-EAC348000-2-unknown-clusters | matroska / muxed-av | AV110 | EAC348000-2 | unknown-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-video-AV110 | matroska / video-only | AV110 | — | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-extra-AVC8-HE48000-2 | matroska / muxed-av | AVC8 | HE48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-extra-HEVC8-HE48000-2 | matroska / muxed-av | HEVC8 | HE48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-extra-AVC8-MP3-1-48000-2 | matroska / muxed-av | AVC8 | MP3-1-48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MKV-extra-AVC8-PCM-s16le-48000-2 | matroska / muxed-av | AVC8 | PCM-s16le-48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| TS-AVC8-AAC48000-2 | mpegts / muxed-av | AVC8 | AAC48000-2 | inline-PAT-PMT-PES;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| TS-AVC8-HE48000-2 | mpegts / muxed-av | AVC8 | HE48000-2 | inline-PAT-PMT-PES;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| TS-AVC8-PS48000-2 | mpegts / muxed-av | AVC8 | PS48000-2 | inline-PAT-PMT-PES;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| TS-AVC8-AC348000-2 | mpegts / muxed-av | AVC8 | AC348000-2 | inline-PAT-PMT-PES;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| TS-AVC8-EAC348000-2 | mpegts / muxed-av | AVC8 | EAC348000-2 | inline-PAT-PMT-PES;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| TS-video-AVC8 | mpegts / video-only | AVC8 | — | inline-PAT-PMT-PES;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| TS-HEVC8-AAC48000-2 | mpegts / muxed-av | HEVC8 | AAC48000-2 | inline-PAT-PMT-PES;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| TS-HEVC8-HE48000-2 | mpegts / muxed-av | HEVC8 | HE48000-2 | inline-PAT-PMT-PES;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| TS-HEVC8-PS48000-2 | mpegts / muxed-av | HEVC8 | PS48000-2 | inline-PAT-PMT-PES;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| TS-HEVC8-AC348000-2 | mpegts / muxed-av | HEVC8 | AC348000-2 | inline-PAT-PMT-PES;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| TS-HEVC8-EAC348000-2 | mpegts / muxed-av | HEVC8 | EAC348000-2 | inline-PAT-PMT-PES;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| TS-video-HEVC8 | mpegts / video-only | HEVC8 | — | inline-PAT-PMT-PES;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| TS-HEVC10-AAC48000-2 | mpegts / muxed-av | HEVC10 | AAC48000-2 | inline-PAT-PMT-PES;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| TS-HEVC10-HE48000-2 | mpegts / muxed-av | HEVC10 | HE48000-2 | inline-PAT-PMT-PES;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| TS-HEVC10-PS48000-2 | mpegts / muxed-av | HEVC10 | PS48000-2 | inline-PAT-PMT-PES;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| TS-HEVC10-AC348000-2 | mpegts / muxed-av | HEVC10 | AC348000-2 | inline-PAT-PMT-PES;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| TS-HEVC10-EAC348000-2 | mpegts / muxed-av | HEVC10 | EAC348000-2 | inline-PAT-PMT-PES;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| TS-video-HEVC10 | mpegts / video-only | HEVC10 | — | inline-PAT-PMT-PES;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| TS-separate-AVC8-AAC | mpegts / separate-av | AVC8 | AAC48000-2 | inline-PAT-PMT-PES;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| M4A-AAC44100-1-head-index | mp4 / audio-only | — | AAC44100-1 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| M4A-AAC44100-1-confirmed-tail-index | mp4 / audio-only | — | AAC44100-1 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| ADTS-AAC44100-1 | adts / audio-only | — | AAC44100-1 | ADTS-frame-headers;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| M4A-HE44100-1-head-index | mp4 / audio-only | — | HE44100-1 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| M4A-HE44100-1-confirmed-tail-index | mp4 / audio-only | — | HE44100-1 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| ADTS-HE44100-1 | adts / audio-only | — | HE44100-1 | ADTS-frame-headers;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| M4A-AAC44100-2-head-index | mp4 / audio-only | — | AAC44100-2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| M4A-AAC44100-2-confirmed-tail-index | mp4 / audio-only | — | AAC44100-2 | confirmed-tail-index;  | PASS / PASS / PASS |
| ADTS-AAC44100-2 | adts / audio-only | — | AAC44100-2 | ADTS-frame-headers;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| M4A-HE44100-2-head-index | mp4 / audio-only | — | HE44100-2 | head-index;  | PASS / PASS / PASS |
| M4A-HE44100-2-confirmed-tail-index | mp4 / audio-only | — | HE44100-2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| ADTS-HE44100-2 | adts / audio-only | — | HE44100-2 | ADTS-frame-headers;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| M4A-PS44100-2-head-index | mp4 / audio-only | — | PS44100-2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| M4A-PS44100-2-confirmed-tail-index | mp4 / audio-only | — | PS44100-2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| ADTS-PS44100-2 | adts / audio-only | — | PS44100-2 | ADTS-frame-headers;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| M4A-AAC48000-1-head-index | mp4 / audio-only | — | AAC48000-1 | head-index;  | PASS / PASS / PASS |
| M4A-AAC48000-1-confirmed-tail-index | mp4 / audio-only | — | AAC48000-1 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| ADTS-AAC48000-1 | adts / audio-only | — | AAC48000-1 | ADTS-frame-headers;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| M4A-HE48000-1-head-index | mp4 / audio-only | — | HE48000-1 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| M4A-HE48000-1-confirmed-tail-index | mp4 / audio-only | — | HE48000-1 | confirmed-tail-index;  | PASS / PASS / PASS |
| ADTS-HE48000-1 | adts / audio-only | — | HE48000-1 | ADTS-frame-headers;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| M4A-AAC48000-2-head-index | mp4 / audio-only | — | AAC48000-2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| M4A-AAC48000-2-confirmed-tail-index | mp4 / audio-only | — | AAC48000-2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| ADTS-AAC48000-2 | adts / audio-only | — | AAC48000-2 | ADTS-frame-headers;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| M4A-HE48000-2-head-index | mp4 / audio-only | — | HE48000-2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| M4A-HE48000-2-confirmed-tail-index | mp4 / audio-only | — | HE48000-2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| ADTS-HE48000-2 | adts / audio-only | — | HE48000-2 | ADTS-frame-headers;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| M4A-PS48000-2-head-index | mp4 / audio-only | — | PS48000-2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| M4A-PS48000-2-confirmed-tail-index | mp4 / audio-only | — | PS48000-2 | confirmed-tail-index;  | PASS / PASS / PASS |
| ADTS-PS48000-2 | adts / audio-only | — | PS48000-2 | ADTS-frame-headers;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-audio-OPUS2-head-index | mp4 / audio-only | — | OPUS2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-audio-OPUS2-confirmed-tail-index | mp4 / audio-only | — | OPUS2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-audio-FLAC48000-2-24-head-index | mp4 / audio-only | — | FLAC48000-2-24 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-audio-FLAC48000-2-24-confirmed-tail-index | mp4 / audio-only | — | FLAC48000-2-24 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-audio-MP3-1-48000-2-head-index | mp4 / audio-only | — | MP3-1-48000-2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-audio-MP3-1-48000-2-confirmed-tail-index | mp4 / audio-only | — | MP3-1-48000-2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-audio-AC348000-2-head-index | mp4 / audio-only | — | AC348000-2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-audio-AC348000-2-confirmed-tail-index | mp4 / audio-only | — | AC348000-2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-audio-EAC348000-2-head-index | mp4 / audio-only | — | EAC348000-2 | head-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP4-audio-EAC348000-2-confirmed-tail-index | mp4 / audio-only | — | EAC348000-2 | confirmed-tail-index;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-OPUS1-single-logical-stream | ogg / audio-only | — | OPUS1 | single-logical-stream;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-OPUS1-chained-logical-streams | ogg / audio-only | — | OPUS1 | chained-logical-streams;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-audio-OPUS1 | webm / audio-only | — | OPUS1 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-OPUS2-single-logical-stream | ogg / audio-only | — | OPUS2 | single-logical-stream;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-OPUS2-chained-logical-streams | ogg / audio-only | — | OPUS2 | chained-logical-streams;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-audio-OPUS2 | webm / audio-only | — | OPUS2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-OPUS6-single-logical-stream | ogg / audio-only | — | OPUS6 | single-logical-stream; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-OPUS6-chained-logical-streams | ogg / audio-only | — | OPUS6 | chained-logical-streams; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-OPUS8-single-logical-stream | ogg / audio-only | — | OPUS8 | single-logical-stream; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-OPUS8-chained-logical-streams | ogg / audio-only | — | OPUS8 | chained-logical-streams; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-VORBIS44100-1-single-logical-stream | ogg / audio-only | — | VORBIS44100-1 | single-logical-stream;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-VORBIS44100-1-chained-logical-streams | ogg / audio-only | — | VORBIS44100-1 | chained-logical-streams;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-VORBIS44100-2-single-logical-stream | ogg / audio-only | — | VORBIS44100-2 | single-logical-stream;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-VORBIS44100-2-chained-logical-streams | ogg / audio-only | — | VORBIS44100-2 | chained-logical-streams;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-VORBIS48000-1-single-logical-stream | ogg / audio-only | — | VORBIS48000-1 | single-logical-stream;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-VORBIS48000-1-chained-logical-streams | ogg / audio-only | — | VORBIS48000-1 | chained-logical-streams;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-audio-VORBIS48000-1 | webm / audio-only | — | VORBIS48000-1 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-VORBIS48000-2-single-logical-stream | ogg / audio-only | — | VORBIS48000-2 | single-logical-stream;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-VORBIS48000-2-chained-logical-streams | ogg / audio-only | — | VORBIS48000-2 | chained-logical-streams;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WEBM-audio-VORBIS48000-2 | webm / audio-only | — | VORBIS48000-2 | finite-clusters;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-VORBIS96000-1-single-logical-stream | ogg / audio-only | — | VORBIS96000-1 | single-logical-stream;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-VORBIS96000-1-chained-logical-streams | ogg / audio-only | — | VORBIS96000-1 | chained-logical-streams;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-VORBIS96000-2-single-logical-stream | ogg / audio-only | — | VORBIS96000-2 | single-logical-stream;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-VORBIS96000-2-chained-logical-streams | ogg / audio-only | — | VORBIS96000-2 | chained-logical-streams;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-VORBIS48000-6-single-logical-stream | ogg / audio-only | — | VORBIS48000-6 | single-logical-stream; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-VORBIS48000-6-chained-logical-streams | ogg / audio-only | — | VORBIS48000-6 | chained-logical-streams; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-VORBIS48000-8-single-logical-stream | ogg / audio-only | — | VORBIS48000-8 | single-logical-stream; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| OGG-VORBIS48000-8-chained-logical-streams | ogg / audio-only | — | VORBIS48000-8 | chained-logical-streams; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC44100-1-16-fixed-block | flac / audio-only | — | FLAC44100-1-16 | fixed-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC44100-1-16-variable-block | flac / audio-only | — | FLAC44100-1-16 | variable-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC44100-1-24-fixed-block | flac / audio-only | — | FLAC44100-1-24 | fixed-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC44100-1-24-variable-block | flac / audio-only | — | FLAC44100-1-24 | variable-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC44100-2-16-fixed-block | flac / audio-only | — | FLAC44100-2-16 | fixed-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC44100-2-16-variable-block | flac / audio-only | — | FLAC44100-2-16 | variable-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC44100-2-24-fixed-block | flac / audio-only | — | FLAC44100-2-24 | fixed-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC44100-2-24-variable-block | flac / audio-only | — | FLAC44100-2-24 | variable-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC48000-1-16-fixed-block | flac / audio-only | — | FLAC48000-1-16 | fixed-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC48000-1-16-variable-block | flac / audio-only | — | FLAC48000-1-16 | variable-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC48000-1-24-fixed-block | flac / audio-only | — | FLAC48000-1-24 | fixed-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC48000-1-24-variable-block | flac / audio-only | — | FLAC48000-1-24 | variable-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC48000-2-16-fixed-block | flac / audio-only | — | FLAC48000-2-16 | fixed-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC48000-2-16-variable-block | flac / audio-only | — | FLAC48000-2-16 | variable-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC48000-2-24-fixed-block | flac / audio-only | — | FLAC48000-2-24 | fixed-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC48000-2-24-variable-block | flac / audio-only | — | FLAC48000-2-24 | variable-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC48000-6-16-fixed-block | flac / audio-only | — | FLAC48000-6-16 | fixed-block; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC48000-6-16-variable-block | flac / audio-only | — | FLAC48000-6-16 | variable-block; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC48000-6-24-fixed-block | flac / audio-only | — | FLAC48000-6-24 | fixed-block; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC48000-6-24-variable-block | flac / audio-only | — | FLAC48000-6-24 | variable-block; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC48000-8-16-fixed-block | flac / audio-only | — | FLAC48000-8-16 | fixed-block; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC48000-8-16-variable-block | flac / audio-only | — | FLAC48000-8-16 | variable-block; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC48000-8-24-fixed-block | flac / audio-only | — | FLAC48000-8-24 | fixed-block; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC48000-8-24-variable-block | flac / audio-only | — | FLAC48000-8-24 | variable-block; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC88200-1-16-fixed-block | flac / audio-only | — | FLAC88200-1-16 | fixed-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC88200-1-16-variable-block | flac / audio-only | — | FLAC88200-1-16 | variable-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC88200-1-24-fixed-block | flac / audio-only | — | FLAC88200-1-24 | fixed-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC88200-1-24-variable-block | flac / audio-only | — | FLAC88200-1-24 | variable-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC88200-2-16-fixed-block | flac / audio-only | — | FLAC88200-2-16 | fixed-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC88200-2-16-variable-block | flac / audio-only | — | FLAC88200-2-16 | variable-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC88200-2-24-fixed-block | flac / audio-only | — | FLAC88200-2-24 | fixed-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC88200-2-24-variable-block | flac / audio-only | — | FLAC88200-2-24 | variable-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC96000-1-16-fixed-block | flac / audio-only | — | FLAC96000-1-16 | fixed-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC96000-1-16-variable-block | flac / audio-only | — | FLAC96000-1-16 | variable-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC96000-1-24-fixed-block | flac / audio-only | — | FLAC96000-1-24 | fixed-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC96000-1-24-variable-block | flac / audio-only | — | FLAC96000-1-24 | variable-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC96000-2-16-fixed-block | flac / audio-only | — | FLAC96000-2-16 | fixed-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC96000-2-16-variable-block | flac / audio-only | — | FLAC96000-2-16 | variable-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC96000-2-24-fixed-block | flac / audio-only | — | FLAC96000-2-24 | fixed-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| FLAC-FLAC96000-2-24-variable-block | flac / audio-only | — | FLAC96000-2-24 | variable-block;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-1-32000-1-cbr | mp3 / audio-only | — | MP3-1-32000-1 | cbr;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-1-32000-1-vbr-xing-vbri | mp3 / audio-only | — | MP3-1-32000-1 | vbr-xing-vbri;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-1-32000-2-cbr | mp3 / audio-only | — | MP3-1-32000-2 | cbr;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-1-32000-2-vbr-xing-vbri | mp3 / audio-only | — | MP3-1-32000-2 | vbr-xing-vbri;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-1-44100-1-cbr | mp3 / audio-only | — | MP3-1-44100-1 | cbr;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-1-44100-1-vbr-xing-vbri | mp3 / audio-only | — | MP3-1-44100-1 | vbr-xing-vbri;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-1-44100-2-cbr | mp3 / audio-only | — | MP3-1-44100-2 | cbr;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-1-44100-2-vbr-xing-vbri | mp3 / audio-only | — | MP3-1-44100-2 | vbr-xing-vbri;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-1-48000-1-cbr | mp3 / audio-only | — | MP3-1-48000-1 | cbr;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-1-48000-1-vbr-xing-vbri | mp3 / audio-only | — | MP3-1-48000-1 | vbr-xing-vbri;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-1-48000-2-cbr | mp3 / audio-only | — | MP3-1-48000-2 | cbr;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-1-48000-2-vbr-xing-vbri | mp3 / audio-only | — | MP3-1-48000-2 | vbr-xing-vbri;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2-16000-1-cbr | mp3 / audio-only | — | MP3-2-16000-1 | cbr;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2-16000-1-vbr-xing-vbri | mp3 / audio-only | — | MP3-2-16000-1 | vbr-xing-vbri;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2-16000-2-cbr | mp3 / audio-only | — | MP3-2-16000-2 | cbr;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2-16000-2-vbr-xing-vbri | mp3 / audio-only | — | MP3-2-16000-2 | vbr-xing-vbri;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2-22050-1-cbr | mp3 / audio-only | — | MP3-2-22050-1 | cbr;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2-22050-1-vbr-xing-vbri | mp3 / audio-only | — | MP3-2-22050-1 | vbr-xing-vbri;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2-22050-2-cbr | mp3 / audio-only | — | MP3-2-22050-2 | cbr;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2-22050-2-vbr-xing-vbri | mp3 / audio-only | — | MP3-2-22050-2 | vbr-xing-vbri;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2-24000-1-cbr | mp3 / audio-only | — | MP3-2-24000-1 | cbr;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2-24000-1-vbr-xing-vbri | mp3 / audio-only | — | MP3-2-24000-1 | vbr-xing-vbri;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2-24000-2-cbr | mp3 / audio-only | — | MP3-2-24000-2 | cbr;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2-24000-2-vbr-xing-vbri | mp3 / audio-only | — | MP3-2-24000-2 | vbr-xing-vbri;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2.5-8000-1-cbr | mp3 / audio-only | — | MP3-2.5-8000-1 | cbr;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2.5-8000-1-vbr-xing-vbri | mp3 / audio-only | — | MP3-2.5-8000-1 | vbr-xing-vbri;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2.5-8000-2-cbr | mp3 / audio-only | — | MP3-2.5-8000-2 | cbr;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2.5-8000-2-vbr-xing-vbri | mp3 / audio-only | — | MP3-2.5-8000-2 | vbr-xing-vbri;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2.5-11025-1-cbr | mp3 / audio-only | — | MP3-2.5-11025-1 | cbr;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2.5-11025-1-vbr-xing-vbri | mp3 / audio-only | — | MP3-2.5-11025-1 | vbr-xing-vbri;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2.5-11025-2-cbr | mp3 / audio-only | — | MP3-2.5-11025-2 | cbr;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2.5-11025-2-vbr-xing-vbri | mp3 / audio-only | — | MP3-2.5-11025-2 | vbr-xing-vbri;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2.5-12000-1-cbr | mp3 / audio-only | — | MP3-2.5-12000-1 | cbr;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2.5-12000-1-vbr-xing-vbri | mp3 / audio-only | — | MP3-2.5-12000-1 | vbr-xing-vbri;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2.5-12000-2-cbr | mp3 / audio-only | — | MP3-2.5-12000-2 | cbr;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MP3-MP3-2.5-12000-2-vbr-xing-vbri | mp3 / audio-only | — | MP3-2.5-12000-2 | vbr-xing-vbri;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-AC332000-1 | ac3 / audio-only | — | AC332000-1 | syncframe;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-AC332000-2 | ac3 / audio-only | — | AC332000-2 | syncframe;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-AC332000-6 | ac3 / audio-only | — | AC332000-6 | syncframe; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-AC344100-1 | ac3 / audio-only | — | AC344100-1 | syncframe;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-AC344100-2 | ac3 / audio-only | — | AC344100-2 | syncframe;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-AC344100-6 | ac3 / audio-only | — | AC344100-6 | syncframe; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-AC348000-1 | ac3 / audio-only | — | AC348000-1 | syncframe;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-AC348000-2 | ac3 / audio-only | — | AC348000-2 | syncframe;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-AC348000-6 | ac3 / audio-only | — | AC348000-6 | syncframe; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-EAC332000-1 | eac3 / audio-only | — | EAC332000-1 | syncframe;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-EAC332000-2 | eac3 / audio-only | — | EAC332000-2 | syncframe;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-EAC332000-6 | eac3 / audio-only | — | EAC332000-6 | syncframe; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-EAC332000-8 | eac3 / audio-only | — | EAC332000-8 | syncframe; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-EAC344100-1 | eac3 / audio-only | — | EAC344100-1 | syncframe;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-EAC344100-2 | eac3 / audio-only | — | EAC344100-2 | syncframe;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-EAC344100-6 | eac3 / audio-only | — | EAC344100-6 | syncframe; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-EAC344100-8 | eac3 / audio-only | — | EAC344100-8 | syncframe; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-EAC348000-1 | eac3 / audio-only | — | EAC348000-1 | syncframe;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-EAC348000-2 | eac3 / audio-only | — | EAC348000-2 | syncframe;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-EAC348000-6 | eac3 / audio-only | — | EAC348000-6 | syncframe; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| AC3-EAC348000-8 | eac3 / audio-only | — | EAC348000-8 | syncframe; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-u8-44100-1 | wav / audio-only | — | PCM-u8-44100-1 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-u8-44100-1 | rf64 / audio-only | — | PCM-u8-44100-1 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-u8-44100-2 | wav / audio-only | — | PCM-u8-44100-2 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-u8-44100-2 | rf64 / audio-only | — | PCM-u8-44100-2 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-u8-48000-1 | wav / audio-only | — | PCM-u8-48000-1 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-u8-48000-1 | rf64 / audio-only | — | PCM-u8-48000-1 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-u8-48000-2 | wav / audio-only | — | PCM-u8-48000-2 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-u8-48000-2 | rf64 / audio-only | — | PCM-u8-48000-2 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-u8-96000-1 | wav / audio-only | — | PCM-u8-96000-1 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-u8-96000-1 | rf64 / audio-only | — | PCM-u8-96000-1 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-u8-96000-2 | wav / audio-only | — | PCM-u8-96000-2 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-u8-96000-2 | rf64 / audio-only | — | PCM-u8-96000-2 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-u8-48000-6 | wav / audio-only | — | PCM-u8-48000-6 | RIFF-data; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-u8-48000-6 | rf64 / audio-only | — | PCM-u8-48000-6 | ds64-64bit; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-u8-48000-8 | wav / audio-only | — | PCM-u8-48000-8 | RIFF-data; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-u8-48000-8 | rf64 / audio-only | — | PCM-u8-48000-8 | ds64-64bit; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s16le-44100-1 | wav / audio-only | — | PCM-s16le-44100-1 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s16le-44100-1 | rf64 / audio-only | — | PCM-s16le-44100-1 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s16le-44100-2 | wav / audio-only | — | PCM-s16le-44100-2 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s16le-44100-2 | rf64 / audio-only | — | PCM-s16le-44100-2 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s16le-48000-1 | wav / audio-only | — | PCM-s16le-48000-1 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s16le-48000-1 | rf64 / audio-only | — | PCM-s16le-48000-1 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s16le-48000-2 | wav / audio-only | — | PCM-s16le-48000-2 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s16le-48000-2 | rf64 / audio-only | — | PCM-s16le-48000-2 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s16le-96000-1 | wav / audio-only | — | PCM-s16le-96000-1 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s16le-96000-1 | rf64 / audio-only | — | PCM-s16le-96000-1 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s16le-96000-2 | wav / audio-only | — | PCM-s16le-96000-2 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s16le-96000-2 | rf64 / audio-only | — | PCM-s16le-96000-2 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s16le-48000-6 | wav / audio-only | — | PCM-s16le-48000-6 | RIFF-data; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s16le-48000-6 | rf64 / audio-only | — | PCM-s16le-48000-6 | ds64-64bit; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s16le-48000-8 | wav / audio-only | — | PCM-s16le-48000-8 | RIFF-data; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s16le-48000-8 | rf64 / audio-only | — | PCM-s16le-48000-8 | ds64-64bit; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s24le-44100-1 | wav / audio-only | — | PCM-s24le-44100-1 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s24le-44100-1 | rf64 / audio-only | — | PCM-s24le-44100-1 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s24le-44100-2 | wav / audio-only | — | PCM-s24le-44100-2 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s24le-44100-2 | rf64 / audio-only | — | PCM-s24le-44100-2 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s24le-48000-1 | wav / audio-only | — | PCM-s24le-48000-1 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s24le-48000-1 | rf64 / audio-only | — | PCM-s24le-48000-1 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s24le-48000-2 | wav / audio-only | — | PCM-s24le-48000-2 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s24le-48000-2 | rf64 / audio-only | — | PCM-s24le-48000-2 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s24le-96000-1 | wav / audio-only | — | PCM-s24le-96000-1 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s24le-96000-1 | rf64 / audio-only | — | PCM-s24le-96000-1 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s24le-96000-2 | wav / audio-only | — | PCM-s24le-96000-2 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s24le-96000-2 | rf64 / audio-only | — | PCM-s24le-96000-2 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s24le-48000-6 | wav / audio-only | — | PCM-s24le-48000-6 | RIFF-data; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s24le-48000-6 | rf64 / audio-only | — | PCM-s24le-48000-6 | ds64-64bit; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s24le-48000-8 | wav / audio-only | — | PCM-s24le-48000-8 | RIFF-data; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s24le-48000-8 | rf64 / audio-only | — | PCM-s24le-48000-8 | ds64-64bit; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s32le-44100-1 | wav / audio-only | — | PCM-s32le-44100-1 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s32le-44100-1 | rf64 / audio-only | — | PCM-s32le-44100-1 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s32le-44100-2 | wav / audio-only | — | PCM-s32le-44100-2 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s32le-44100-2 | rf64 / audio-only | — | PCM-s32le-44100-2 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s32le-48000-1 | wav / audio-only | — | PCM-s32le-48000-1 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s32le-48000-1 | rf64 / audio-only | — | PCM-s32le-48000-1 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s32le-48000-2 | wav / audio-only | — | PCM-s32le-48000-2 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s32le-48000-2 | rf64 / audio-only | — | PCM-s32le-48000-2 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s32le-96000-1 | wav / audio-only | — | PCM-s32le-96000-1 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s32le-96000-1 | rf64 / audio-only | — | PCM-s32le-96000-1 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s32le-96000-2 | wav / audio-only | — | PCM-s32le-96000-2 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s32le-96000-2 | rf64 / audio-only | — | PCM-s32le-96000-2 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s32le-48000-6 | wav / audio-only | — | PCM-s32le-48000-6 | RIFF-data; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s32le-48000-6 | rf64 / audio-only | — | PCM-s32le-48000-6 | ds64-64bit; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-s32le-48000-8 | wav / audio-only | — | PCM-s32le-48000-8 | RIFF-data; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-s32le-48000-8 | rf64 / audio-only | — | PCM-s32le-48000-8 | ds64-64bit; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-f32le-44100-1 | wav / audio-only | — | PCM-f32le-44100-1 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-f32le-44100-1 | rf64 / audio-only | — | PCM-f32le-44100-1 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-f32le-44100-2 | wav / audio-only | — | PCM-f32le-44100-2 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-f32le-44100-2 | rf64 / audio-only | — | PCM-f32le-44100-2 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-f32le-48000-1 | wav / audio-only | — | PCM-f32le-48000-1 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-f32le-48000-1 | rf64 / audio-only | — | PCM-f32le-48000-1 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-f32le-48000-2 | wav / audio-only | — | PCM-f32le-48000-2 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-f32le-48000-2 | rf64 / audio-only | — | PCM-f32le-48000-2 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-f32le-96000-1 | wav / audio-only | — | PCM-f32le-96000-1 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-f32le-96000-1 | rf64 / audio-only | — | PCM-f32le-96000-1 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-f32le-96000-2 | wav / audio-only | — | PCM-f32le-96000-2 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-f32le-96000-2 | rf64 / audio-only | — | PCM-f32le-96000-2 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-f32le-48000-6 | wav / audio-only | — | PCM-f32le-48000-6 | RIFF-data; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-f32le-48000-6 | rf64 / audio-only | — | PCM-f32le-48000-6 | ds64-64bit; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-f32le-48000-8 | wav / audio-only | — | PCM-f32le-48000-8 | RIFF-data; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-f32le-48000-8 | rf64 / audio-only | — | PCM-f32le-48000-8 | ds64-64bit; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-f64le-44100-1 | wav / audio-only | — | PCM-f64le-44100-1 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-f64le-44100-1 | rf64 / audio-only | — | PCM-f64le-44100-1 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-f64le-44100-2 | wav / audio-only | — | PCM-f64le-44100-2 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-f64le-44100-2 | rf64 / audio-only | — | PCM-f64le-44100-2 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-f64le-48000-1 | wav / audio-only | — | PCM-f64le-48000-1 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-f64le-48000-1 | rf64 / audio-only | — | PCM-f64le-48000-1 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-f64le-48000-2 | wav / audio-only | — | PCM-f64le-48000-2 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-f64le-48000-2 | rf64 / audio-only | — | PCM-f64le-48000-2 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-f64le-96000-1 | wav / audio-only | — | PCM-f64le-96000-1 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-f64le-96000-1 | rf64 / audio-only | — | PCM-f64le-96000-1 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-f64le-96000-2 | wav / audio-only | — | PCM-f64le-96000-2 | RIFF-data;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-f64le-96000-2 | rf64 / audio-only | — | PCM-f64le-96000-2 | ds64-64bit;  | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-f64le-48000-6 | wav / audio-only | — | PCM-f64le-48000-6 | RIFF-data; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-f64le-48000-6 | rf64 / audio-only | — | PCM-f64le-48000-6 | ds64-64bit; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-wav-PCM-f64le-48000-8 | wav / audio-only | — | PCM-f64le-48000-8 | RIFF-data; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-rf64-PCM-f64le-48000-8 | rf64 / audio-only | — | PCM-f64le-48000-8 | ds64-64bit; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-extensible-PCM-s24le-44100-1 | wav / audio-only | — | PCM-s24le-44100-1 | RIFF-data; WAVEFORMATEXTENSIBLE | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-extensible-PCM-s24le-44100-2 | wav / audio-only | — | PCM-s24le-44100-2 | RIFF-data; WAVEFORMATEXTENSIBLE | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-extensible-PCM-s24le-48000-1 | wav / audio-only | — | PCM-s24le-48000-1 | RIFF-data; WAVEFORMATEXTENSIBLE | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| WAVE-extensible-PCM-s24le-48000-2 | wav / audio-only | — | PCM-s24le-48000-2 | RIFF-data; WAVEFORMATEXTENSIBLE | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MULTI-fmp4-AVC8-AAC48000-6 | fmp4 / muxed-av | AVC8 | AAC48000-6 | container-native-index; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MULTI-mp4-HEVC10-AAC48000-8 | mp4 / muxed-av | HEVC10 | AAC48000-8 | container-native-index; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MULTI-webm-VP9P0-OPUS6 | webm / muxed-av | VP9P0 | OPUS6 | container-native-index; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MULTI-webm-AV110-OPUS8 | webm / muxed-av | AV110 | OPUS8 | container-native-index; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MULTI-webm-VP9P0-VORBIS48000-6 | webm / muxed-av | VP9P0 | VORBIS48000-6 | container-native-index; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MULTI-webm-AV110-VORBIS48000-8 | webm / muxed-av | AV110 | VORBIS48000-8 | container-native-index; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MULTI-matroska-HEVC10-FLAC48000-8-24 | matroska / muxed-av | HEVC10 | FLAC48000-8-24 | container-native-index; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MULTI-matroska-AVC8-AC348000-6 | matroska / muxed-av | AVC8 | AC348000-6 | container-native-index; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MULTI-matroska-HEVC10-EAC348000-8 | matroska / muxed-av | HEVC10 | EAC348000-8 | container-native-index; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MULTI-mpegts-AVC8-AC348000-6 | mpegts / muxed-av | AVC8 | AC348000-6 | container-native-index; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| MULTI-mpegts-HEVC10-EAC348000-8 | mpegts / muxed-av | HEVC10 | EAC348000-8 | container-native-index; layout-preservation, explicit-stereo-downmix-control | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-AVC-baseline30 | mp4 / muxed-av | AVCBASE | AAC44100-1 | head-index; CFR-30 | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-AVC-main30 | fmp4 / muxed-av | AVCMAIN | AAC48000-2 | moof-mdat; CFR-30 | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-AVC-fractional | mp4 / muxed-av | AVC8 | AAC48000-2 | head-index; CFR-30000/1001 | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-AVC-bframes | mp4 / muxed-av | AVC8 | AAC48000-2 | head-index; B-frames-2, negative-decode-preroll | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-AVC-vfr | mp4 / muxed-av | AVC8 | AAC44100-2 | head-index; VFR-explicit-durations | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-HEVC8-fractional | mp4 / muxed-av | HEVC8 | AAC48000-2 | confirmed-tail-index; CFR-30000/1001 | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-HEVC10-hev1 | fmp4 / muxed-av | HEVC10 | AAC48000-2 | moof-mdat; sample-entry-hev1 | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-AVC-avc3 | fmp4 / muxed-av | AVC8 | AAC48000-2 | moof-mdat; sample-entry-avc3 | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-AV1-hidden8 | webm / muxed-av | AV18 | OPUS2 | finite-clusters; AV1-hidden-show-existing | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-AV1-hidden10 | fmp4 / muxed-av | AV110 | OPUS2 | moof-mdat; AV1-hidden-show-existing | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-VP9-superframe8 | webm / muxed-av | VP9P0 | OPUS2 | finite-clusters; VP9-superframe, VP9-alt-ref | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-VP9-superframe10 | mp4 / muxed-av | VP9P2 | AAC48000-2 | head-index; VP9-superframe, VP9-alt-ref | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-editlist | mp4 / muxed-av | AVC8 | AAC48000-2 | head-index; edit-list, AAC-priming-end-padding | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-opus-trim | webm / muxed-av | VP9P0 | OPUS2 | finite-clusters; Opus-pre-skip, DiscardPadding, Opus-variable-packet-duration | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-audio-short | fmp4 / muxed-av | AVC8 | AAC48000-2 | moof-mdat; audio-3s-video-20s, short-audio-confirmed-end | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-audio-leads | matroska / muxed-av | HEVC8 | OPUS2 | unknown-clusters; audio-leads-video-100ms, common-origin | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-negative-origin | mp4 / muxed-av | AVC8 | AAC48000-2 | head-index; negative-preroll, nonzero-origin | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-co64 | mp4 / muxed-av | HEVC10 | AAC48000-2 | head-index; co64, extended-atoms, multiple-mdat | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-large-index | mp4 / muxed-av | AVC8 | AAC48000-2 | confirmed-tail-index; bounded-large-sample-table, unknown-final-size | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-mkv-xiph | matroska / muxed-av | AVC8 | AAC48000-2 | finite-clusters; xiph-lacing | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-mkv-fixed | matroska / muxed-av | HEVC8 | OPUS2 | finite-clusters; fixed-lacing | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-mkv-ebml | matroska / muxed-av | HEVC10 | OPUS2 | unknown-clusters; ebml-lacing, BlockDuration | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-mkv-state | matroska / muxed-av | HEVC8 | OPUS2 | unknown-clusters; CodecState-at-safe-point, late-Cues | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-ts-wrap | mpegts / muxed-av | AVC8 | AAC48000-2 | inline-PAT-PMT-PES; PTS-DTS-wrap33 | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-ts-discontinuity | mpegts / muxed-av | HEVC8 | AAC48000-2 | inline-PAT-PMT-PES; discontinuity, PAT-PMT-program-change | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-fmp4-AVC8-vfr | fmp4 / muxed-av | AVC8 | AAC48000-2 | moof-mdat; VFR-explicit-durations | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-fmp4-HEVC8-vfr | fmp4 / muxed-av | HEVC8 | AAC48000-2 | moof-mdat; VFR-explicit-durations | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-fmp4-VP9P0-vfr | fmp4 / muxed-av | VP9P0 | AAC48000-2 | moof-mdat; VFR-explicit-durations | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-fmp4-AV18-vfr | fmp4 / muxed-av | AV18 | AAC48000-2 | moof-mdat; VFR-explicit-durations | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-mp4-HEVC8-vfr | mp4 / muxed-av | HEVC8 | AAC48000-2 | head-index; VFR-explicit-durations | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-mp4-VP9P0-vfr | mp4 / muxed-av | VP9P0 | AAC48000-2 | head-index; VFR-explicit-durations | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-mp4-AV18-vfr | mp4 / muxed-av | AV18 | AAC48000-2 | head-index; VFR-explicit-durations | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-mov-AVC8-vfr | mov / muxed-av | AVC8 | AAC48000-2 | head-index; VFR-explicit-durations | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-mov-HEVC8-vfr | mov / muxed-av | HEVC8 | AAC48000-2 | head-index; VFR-explicit-durations | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-webm-VP8-vfr | webm / muxed-av | VP8 | OPUS2 | finite-clusters; VFR-explicit-durations | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-webm-VP9P0-vfr | webm / muxed-av | VP9P0 | OPUS2 | finite-clusters; VFR-explicit-durations | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-webm-AV18-vfr | webm / muxed-av | AV18 | OPUS2 | finite-clusters; VFR-explicit-durations | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-matroska-AVC8-vfr | matroska / muxed-av | AVC8 | OPUS2 | finite-clusters; VFR-explicit-durations | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-matroska-HEVC10-vfr | matroska / muxed-av | HEVC10 | OPUS2 | finite-clusters; VFR-explicit-durations | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-matroska-VP9P2-vfr | matroska / muxed-av | VP9P2 | OPUS2 | finite-clusters; VFR-explicit-durations | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-matroska-AV110-vfr | matroska / muxed-av | AV110 | OPUS2 | finite-clusters; VFR-explicit-durations | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-opus-preskip0 | webm / muxed-av | VP9P0 | OPUS2 | finite-clusters; Opus-pre-skip-0 | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-opus-preskip65535 | webm / muxed-av | VP9P0 | OPUS2 | finite-clusters; Opus-pre-skip-65535 | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-opus-one-packet | webm / muxed-av | VP9P0 | OPUS2 | finite-clusters; one-packet-audio, audio-confirmed-end-before-video | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| VAR-opus-one-sample | webm / muxed-av | VP9P0 | OPUS2 | finite-clusters; one-presentation-sample, audio-confirmed-end-before-video | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| LOCAL-layer-mpegts-MP2V-MP2-48000-2 | mpegts / muxed-av | MP2V | MP2-48000-2 | container-native-index; lawful-local-fixture-required, explicit-MPEG-layer | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| LOCAL-layer-mpegts-AVC8-MP2-48000-2 | mpegts / muxed-av | AVC8 | MP2-48000-2 | container-native-index; lawful-local-fixture-required, explicit-MPEG-layer | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| LOCAL-layer-matroska-MP2V-MP2-44100-2 | matroska / muxed-av | MP2V | MP2-44100-2 | container-native-index; lawful-local-fixture-required, explicit-MPEG-layer | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| LOCAL-layer-matroska-MP4V-MP1-48000-2 | matroska / muxed-av | MP4V | MP1-48000-2 | container-native-index; lawful-local-fixture-required, explicit-MPEG-layer | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| LOCAL-avi-MP4V-MP3-1-48000-2 | avi / muxed-av | MP4V | MP3-1-48000-2 | container-native-index; lawful-local-fixture-required | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| LOCAL-avi-MP4V-PCM-s16le-48000-2 | avi / muxed-av | MP4V | PCM-s16le-48000-2 | container-native-index; lawful-local-fixture-required | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| LOCAL-avi-AVC8-MP3-1-48000-2 | avi / muxed-av | AVC8 | MP3-1-48000-2 | container-native-index; lawful-local-fixture-required | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| LOCAL-avi-AVC8-PCM-s16le-48000-2 | avi / muxed-av | AVC8 | PCM-s16le-48000-2 | container-native-index; lawful-local-fixture-required | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| LOCAL-flv-AVC8-AAC48000-2 | flv / muxed-av | AVC8 | AAC48000-2 | container-native-index; lawful-local-fixture-required | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| LOCAL-flv-AVC8-MP3-1-44100-2 | flv / muxed-av | AVC8 | MP3-1-44100-2 | container-native-index; lawful-local-fixture-required | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| LOCAL-mpegts-MP2V-AAC48000-2 | mpegts / muxed-av | MP2V | AAC48000-2 | container-native-index; lawful-local-fixture-required | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| LOCAL-matroska-MP2V-AC348000-2 | matroska / muxed-av | MP2V | AC348000-2 | container-native-index; lawful-local-fixture-required | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| LOCAL-matroska-MP4V-MP3-1-48000-2 | matroska / muxed-av | MP4V | MP3-1-48000-2 | container-native-index; lawful-local-fixture-required | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| LOCAL-mp4-MP4V-AAC48000-2 | mp4 / muxed-av | MP4V | AAC48000-2 | container-native-index; lawful-local-fixture-required | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-fmp4-AVC8-AAC48000-2-parallel-gap | fmp4 / local-init-media-segments | AVC8 | AAC48000-2 | paged-segment-index; parallel-gap, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-fmp4-AVC8-AAC48000-2-new-init-discontinuity | fmp4 / local-init-media-segments | AVC8 | AAC48000-2 | paged-segment-index; new-init-discontinuity, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-fmp4-HEVC10-AAC48000-2-parallel-gap | fmp4 / local-init-media-segments | HEVC10 | AAC48000-2 | paged-segment-index; parallel-gap, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-fmp4-HEVC10-AAC48000-2-new-init-discontinuity | fmp4 / local-init-media-segments | HEVC10 | AAC48000-2 | paged-segment-index; new-init-discontinuity, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-fmp4-AV18-AAC48000-2-parallel-gap | fmp4 / local-init-media-segments | AV18 | AAC48000-2 | paged-segment-index; parallel-gap, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-fmp4-AV18-AAC48000-2-new-init-discontinuity | fmp4 / local-init-media-segments | AV18 | AAC48000-2 | paged-segment-index; new-init-discontinuity, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-fmp4-VP9P2-OPUS2-parallel-gap | fmp4 / local-init-media-segments | VP9P2 | OPUS2 | paged-segment-index; parallel-gap, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-fmp4-VP9P2-OPUS2-new-init-discontinuity | fmp4 / local-init-media-segments | VP9P2 | OPUS2 | paged-segment-index; new-init-discontinuity, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-webm-VP8-OPUS2-parallel-gap | webm / local-init-media-segments | VP8 | OPUS2 | paged-segment-index; parallel-gap, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-webm-VP8-OPUS2-new-init-discontinuity | webm / local-init-media-segments | VP8 | OPUS2 | paged-segment-index; new-init-discontinuity, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-webm-VP9P0-OPUS2-parallel-gap | webm / local-init-media-segments | VP9P0 | OPUS2 | paged-segment-index; parallel-gap, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-webm-VP9P0-OPUS2-new-init-discontinuity | webm / local-init-media-segments | VP9P0 | OPUS2 | paged-segment-index; new-init-discontinuity, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-webm-AV110-OPUS2-parallel-gap | webm / local-init-media-segments | AV110 | OPUS2 | paged-segment-index; parallel-gap, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-webm-AV110-OPUS2-new-init-discontinuity | webm / local-init-media-segments | AV110 | OPUS2 | paged-segment-index; new-init-discontinuity, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-webm-VP8-VORBIS48000-2-parallel-gap | webm / local-init-media-segments | VP8 | VORBIS48000-2 | paged-segment-index; parallel-gap, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-webm-VP8-VORBIS48000-2-new-init-discontinuity | webm / local-init-media-segments | VP8 | VORBIS48000-2 | paged-segment-index; new-init-discontinuity, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-webm-VP9P0-VORBIS48000-2-parallel-gap | webm / local-init-media-segments | VP9P0 | VORBIS48000-2 | paged-segment-index; parallel-gap, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-webm-VP9P0-VORBIS48000-2-new-init-discontinuity | webm / local-init-media-segments | VP9P0 | VORBIS48000-2 | paged-segment-index; new-init-discontinuity, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-webm-AV18-VORBIS48000-2-parallel-gap | webm / local-init-media-segments | AV18 | VORBIS48000-2 | paged-segment-index; parallel-gap, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-webm-AV18-VORBIS48000-2-new-init-discontinuity | webm / local-init-media-segments | AV18 | VORBIS48000-2 | paged-segment-index; new-init-discontinuity, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-mpegts-AVC8-AAC48000-2-parallel-gap | mpegts / local-init-media-segments | AVC8 | AAC48000-2 | paged-segment-index; parallel-gap, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-mpegts-AVC8-AAC48000-2-new-init-discontinuity | mpegts / local-init-media-segments | AVC8 | AAC48000-2 | paged-segment-index; new-init-discontinuity, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-mpegts-HEVC10-AAC48000-2-parallel-gap | mpegts / local-init-media-segments | HEVC10 | AAC48000-2 | paged-segment-index; parallel-gap, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| SEG-mpegts-HEVC10-AAC48000-2-new-init-discontinuity | mpegts / local-init-media-segments | HEVC10 | AAC48000-2 | paged-segment-index; new-init-discontinuity, DASH-Period-common-clock, no-quadratic-rescan | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| NEG-N01 | mp4 / muxed-av | AVC8 | AAC48000-2 | head-index; encrypted-source | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| NEG-N02 | mp4 / muxed-av | AVC8 | AAC48000-2 | head-index; corrupt-source | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| NEG-N03 | mp4 / muxed-av | AVC8 | AAC48000-2 | head-index; missing-decoder | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| NEG-N04 | mp4 / muxed-av | AVC8 | AAC48000-2 | head-index; waiting-initialization | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| NEG-N05 | mp4 / muxed-av | AVC8 | AAC48000-2 | head-index; waiting-index | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| NEG-N06 | mp4 / muxed-av | AVC8 | AAC48000-2 | head-index; waiting-keyframe | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| NEG-N07 | mp4 / muxed-av | AVC8 | AAC48000-2 | head-index; waiting-range | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| NEG-N08 | mp4 / muxed-av | AVC8 | AAC48000-2 | head-index; source-identity-error | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| NEG-N09 | mp4 / muxed-av | AVC8 | AAC48000-2 | head-index; resource-limit | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| NEG-N10 | mp4 / muxed-av | AVC8 | AAC48000-2 | head-index; unsupported-layout | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| NEG-N11 | mp4 / muxed-av | AVC8 | AAC48000-2 | head-index; writer-error-not-eof | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| NEG-N12 | mp4 / muxed-av | AVC8 | AAC48000-2 | head-index; post-download | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| INVALID-webm-h264 | webm / muxed-av | AVC8 | OPUS2 | head-index; invalid-container-codec | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| INVALID-webm-aac | webm / muxed-av | VP9P0 | AAC48000-2 | head-index; invalid-container-codec | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| INVALID-ac3-7.1 | ac3 / muxed-av | — | AC348000-6 | head-index; invalid-codec-channel-layout | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| INVALID-mp3-5.1 | mp3 / muxed-av | — | MP3-1-48000-2 | head-index; invalid-codec-channel-layout | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| INVALID-mp3-mpeg1-16000 | mp3 / muxed-av | — | MP3-1-32000-2 | head-index; invalid-mpeg-version-rate | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| INVALID-mp4-wrong-sample-entry | mp4 / muxed-av | HEVC8 | AAC48000-2 | head-index; sample-entry-codec-mismatch | NOT_TESTED / NOT_TESTED / NOT_TESTED |
| INVALID-pcm-wrong-block-align | wav / muxed-av | — | PCM-s24le-48000-2 | head-index; invalid-frame-alignment | NOT_TESTED / NOT_TESTED / NOT_TESTED |

## Источники и воспроизведение проверки

Связанные ТЗ, прежняя матрица, registry owners и source contract hashes находятся в JSON. Коды упаковки сверены по первичным справочникам; регистрация sample entry сама по себе не доказывает допустимость произвольного сочетания или поддержку в плеере:

- [Matroska codec mappings](https://www.matroska.org/technical/codec_specs.html)
- [MP4 sample-entry registry (registration does not grant usage in every context)](https://mp4ra.org/registered-types/codecs)
- [WebM container guidelines](https://www.webmproject.org/docs/container/)
- [Ogg Opus channel mapping and trim](https://www.rfc-editor.org/rfc/rfc7845.html)

[Отчёт проверки определения матрицы и отрицательных контролей](ProgressiveExpandedMediaMatrixValidation-2026-11-22.json).

Проверка: `python3 -B tools/progressive_expanded_media_matrix.py`.
Перегенерация при сознательном изменении спецификации: `python3 -B tools/progressive_expanded_media_matrix.py --write`; новую revision/изменение знаменателя объяснять явно, прежние IDs не переиспользовать для другого профиля.
