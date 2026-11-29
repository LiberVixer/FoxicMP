# Decoder adapters подтверждённых пакетов

22 ноября 2026. **P02.C148.02**. Linux Qt, Windows Qt и Windows Classic.
[Машинный отчёт](ProgressivePacketDecoderAdaptersValidation-2026-11-22.json),
[проверка отчёта](../tools/verify_packet_decoder_adapters.py).

Подключён рабочий путь от production demux к штатным декодерам трёх редакций.
Подтверждённые пакеты собираются без перекодирования в ограниченный фрагмент
в памяти; libmpv и внутренние DirectShow splitters читают его через callbacks.
Частичный исходник не открывается декодером как обычный файл, путь или URL
исходника не передаётся worker. Harvester не менялся.

**Граница этого этапа — bounded fragment playback.** Новый adapter явно сообщает
`boundedClip=true`, `continuousPlayback=false`. Автоматическое продолжение нового
универсального пути при поступлении следующих пакетов, вся расширенная матрица
619 профилей и полная проверка каждого входа не объявляются готовыми. Ранее
проверенные 143 native/continuous профиля этим этапом не расширяются.

## Рабочий путь

1. Существующий confirmed local I/O выдаёт worker только разрешённые bytes.
   `packet-demux-v1` продолжает возвращать прежние packets/config/side data.
2. Явный opt-in `packet-copy-v1` дополнительно копирует packets через libavformat
   muxer в память. AAC использует MP4 с edit lists, одиночный MP3 — MP3 с Xing,
   остальные проверенные сочетания — Matroska. Codec parameters и side data
   сохраняются; encoding, файловый и сетевой fallback отсутствуют.
3. Для всех дорожек выбирается единое начало presentation timeline, учитывая
   исходное начало и первые PTS со Skip Samples. Независимое обнуление дорожек
   не применяется. Это устраняет потерю 3840 PCM samples в тестовом fMP4.
   Выбор MP4/MP3 сохраняет priming/end padding, терявшиеся в пробном общем
   Matroska wrapper для AAC/MP3.
4. Общий consumer проверяет границы, offset, SHA256, terminal descriptor и
   штатное завершение worker. Только затем публикуется immutable decoder stage.
   Ошибка/отмена не публикует поздний успешный результат.
5. Qt передаёт stage libmpv через существующий memory-stream callback.
   Classic выбирает внутренний MP4, Matroska или MPA splitter поверх
   `IAsyncReader`. В обоих случаях действуют штатные decoder adapters.
6. При cancel закрывается playback reader. Данные освобождаются после последнего
   активного reader без гонки с копированием; статус подтверждает readerCount=0
   и released=true. Удерживаемый preparation stage отдельно удаляется через Forget.

В Classic исправлен seek bounded memory-reader: сигнал ожидающей команды
`CMD_SEEK` ошибочно обрывал синхронное чтение cue metadata Matroska до ответа
splitter на команду. Проверки реальной отмены источника и flushing сохранены.
Смысл синхронного чтения и flush описан в документации Microsoft:
[IAsyncReader::SyncRead](https://learn.microsoft.com/en-us/windows/win32/api/strmif/nf-strmif-iasyncreader-syncread),
[IAsyncReader::BeginFlush](https://learn.microsoft.com/en-us/windows/win32/api/strmif/nf-strmif-iasyncreader-beginflush).

## Совместимый API

Большой каталог не добавляется в прежний root discovery, ограниченный 64 KiB.
Возможности запрашиваются отдельно:

```json
{"version":1,"action":"resourceProbe","capabilities":"packet-copy-v1"}
```

Ответ сообщает decoderConnected/playbackSupported, boundedClip,
continuousPlayback=false, availability=checked-per-request, допустимые внутренние
контейнеры и maxOutputBytes=67108864. Это наличие adapter, а не обещание
декодирования любого кодека установленными библиотеками.

В существующий `resourceProbe` с объектом session schema 2, абсолютным
sessionDirectory и `reads:[]` добавляются media-параметры:

```json
{
  "resourceId":"clip",
  "formatHint":"matroska",
  "demux":"packet-demux-v1",
  "decoderAdapter":"packet-copy-v1",
  "packetLimit":128
}
```

Затем опрашивается прежний `resourceProbeStatus`. После успешного завершения
подготовки playback запускается существующей командой с явным source:

```json
{
  "version":1,
  "action":"previewRemux",
  "probeId":"<ID завершённой подготовки>",
  "requestId":"<32 hex символа>",
  "source":"packet-copy-v1",
  "replace":true
}
```

Применяются прежние previewStatus/Control/Cancel; status нового режима содержит
`mode=prepared-packet-copy`, decoderContainer и отдельный sourceComplete.
Конец подготовленного фрагмента не означает завершение исходной загрузки.
Cancel playback и Forget preparation имеют разные сроки хранения. Media bytes
в публичном IPC отсутствуют. Запросы без нового opt-in сохраняют прежнюю семантику;
обычный MP4 clip сохраняет лимит 16 MiB.

Пределы нового stage: 64 MiB выходных bytes, 50000 packets, 32 streams,
128 MiB входного чтения, 16 MiB metadata, 10 s подготовки. Лимиты не увеличены
для обхода отказов. Детальная негативная матрица limits/cancel/malformed/EOF
для каждого вновь подключённого пути — следующий **P02.C148.03**.

## Что проверено

Корпус из 19 файлов: MP4, fMP4, M4A, MOV, MP4/Opus, MOV/ALAC,
WebM VP9/Opus, Matroska HEVC/E-AC-3, TS H.264/E-AC-3, ADTS, MP3,
Ogg/Vorbis, FLAC, WAV, RF64, AC-3, E-AC-3, AVI MPEG-4/MP3, FLV FLV1/MP3.
Дополнительно воспроизводился физически неполный MP4: 128 packets,
sourceComplete=false. Fixtures локальные; это не новый прогон реальных сервисов.

| Проверка | Результат |
| --- | --- |
| Native Linux: декодирование исходника и decoder artifact независимым FFmpeg | 19/19, точный PCM; 1800 точных video frames в 9 входах; exit 0 |
| Native Windows MinGW: тот же тест с собственным ABI | 19/19, точный PCM и video frames; exit 0 |
| Настоящий Linux Qt | 19 полных + 1 неполный, pause/seek/resume/cancel; normal exit 0 |
| Настоящий Windows Qt | те же 20 сценариев; normal exit 0 |
| Настоящий Windows Classic | те же 20 сценариев; raw decoded audio/video links, position/controls; normal exit 0 |
| Qt host Linux и Windows | меняющиеся decoded frame hashes, audio clocks, работающий UI; exit 0 на каждой ОС |
| Linux CTest: новые и прежние demux/preview/reader проверки | 9/9, exit 0 |
| Старый preview API Classic | 4/4, normal exit 0 |
| Установленный Linux, private X11/D-Bus/PulseAudio | 20/20, normal exit 0 |

Native PCM/frame сравнение относится к подготовленному artifact и FFmpeg.
Qt host отдельно подтверждает реальное декодирование кадров и audio clock.
В Classic подтверждены raw decoder links и работа playback/controls; точный
захват PCM именно из Classic, физический звук и lip-sync здесь не измерялись.

Первые отказы сохранены в отчёте: prototype fMP4 записал mismatch при exit 0
и не принят; Qt fixture setup дал exit 1 (driver 2); Classic со старым MainFrm.obj
дал 3221226505; первоначальный Matroska seek — driver 1. После исправления общего
presentation origin, настройки fixture, пересборки зависимого объекта и memory
seek все итоговые проверки прошли. Отказы не скрыты повторным прогоном.

## Установка и сохранность

Linux обновлён атомарно: EXE, demux-worker и stream-remux-worker. Backup:
`_bin/FoxicMPQt-linux-backup-before-packet-decode-20261122T181305Z`.
726 остальных файлов, включая профиль, сохранены. Просмотр не прерывался.
Установленная версия дополнительно проверена в частном тестовом сеансе.

Windows проверялся отдельными guarded копиями: установленный Classic/Qt
не заменялись, 1772 HKCU keys и файлы соседних установок в финальном снимке
совпали. Одноразовая задача удалена (exit 0). В раннем снимке изменились только
два volatile файла уже работавшего MPC-BE; кто именно записал их, не трассировалось.
Тесты их не записывали и не восстанавливали; исходный снимок сохранён.

Нет изменений Harvester, hardware/Wayland, двухчасовой или 100-cycle приёмки.
Следующий пункт реестра: **P02.C148.03**.
