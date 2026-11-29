# Production demux через confirmed local I/O

22 ноября 2026. **P02.C148.01**. Linux Qt, Windows Qt и Windows Classic.
[Доказательства и исходные отказы](ProgressivePacketDemuxValidation-2026-11-22.json).

Подключён общий рабочий путь libavformat → сжатые пакеты, codec configuration
и side data → ограниченный внутренний consumer. В настоящих приложениях
он доступен как явная подготовка пакетов, отдельно от прежней диагностики.
**Подключение новых decoder adapters P02.C148.02 ещё не выполнено.**
Этот этап не добавляет playback-профили и не принимает 619 строк расширенной
матрицы. Действующие проверенные native/continuous-пути сохранены.
Harvester, установленные Windows-плееры и их настройки не менялись.

## Что изменилось

- [Общий компонент](../shared/progressivepacketdemux.h) читает ResourceSource,
  проверяет wire protocol, границы и SHA256 и передаёт целые проверенные события
  consumer на рабочем потоке. `BackendPacketArtifact` сохраняет immutable stage
  для следующих Qt/Classic adapters; `stagedPackets()` выдаёт его отдельно от
  MP4-clip `stagedRemux()`. Сжатые байты через публичный IPC не возвращаются.
- [Worker](../tools/progressive_packet_demux.h) использует существующий
  libavformat и custom AVIO. Он не получает путь или URL исходника, не открывает
  его как обычный файл и отклоняет внешнее I/O через `io_open`.
- Codec extradata, stream timebase, PTS/DTS, исходные duration/position,
  packet flags, side data, channel layout, padding/preroll и основные video
  parameters сохраняются. Численные codec/pixel/side-data enum относятся к ABI
  worker; backend versions записаны в результате. Адаптер обязан сопоставить
  codec/configuration со своим декодером, а не слепо передать чужой ABI.
- `duration=0` от libavformat означает неизвестную длительность;
  `durationKnown=false` делает это явным. Не подставляются постоянный fps или
  выдуманная длительность аудио. Вывод presentation/PCM clock — отдельная
  задача decoder/timeline adapters.
- Недостаток confirmed bytes удерживает конкретный AVIO read на рабочем
  потоке; publisher update применяется через pump. Sparse/unpublished tail
  не читается. Универсальное продолжение после EAGAIN не предполагается.
- Если подготовка истекла до пополнения, возвращается waiting с нужным
  диапазоном, worker закрывается, успешный artifact не публикуется. EOF
  принимается только после подтверждения complete текущего ресурса.
  Повторное открытие/позиционирование будущего decoder adapter должно
  сохранять timeline и исключать повторную выдачу уже принятых пакетов.
- Системный pipe ограничивает передачу и обеспечивает backpressure.
  Убраны лишние ready/data/accepted round trips каждого пакета; consumer
  принимает событие лишь после целого payload и проверки hashes/commit.
  При отмене или ошибке worker прекращается, поздний stage не принимается.

Поддержанные demux hints: `mp4`, `fmp4`, `m4a`, `mov`, `webm`, `matroska`,
`mpegts`, `adts`, `mp3`, `ogg`, `flac`, `wav`, `rf64`, `ac3`, `eac3`, `avi`, `flv`.
`fmp4`/`m4a` используют mov demuxer, `rf64` — wav demuxer.
Наличие hint не означает приёмку всех вариантов контейнера или декодирование.

## Совместимый opt-in API

Старые root capabilities и CLI discovery не расширяются большим каталогом:
они уже близки к 64 KiB. Новые сведения запрашиваются отдельно, без создания
reader, job или изменения воспроизведения:

```json
{"version":1,"action":"resourceProbe","capabilities":"packet-demux-v1"}
```

Ответ: `ok=true`, `mode=packet-demux-v1`, `productionDemux=true`,
`availability=checked-per-request`, `decoderConnected=false`,
`playbackSupported=false`, список hints и численные guards. Наличие worker
и библиотек проверяется при запросе. Старый плеер может вернуть invalid_request;
это отсутствие расширения, а не повод открыть частичный файл обычным способом.

Подготовка через существующий asynchronous resource API:

```json
{
  "version": 1,
  "action": "resourceProbe",
  "session": "<объект session schema 2>",
  "sessionDirectory": "<абсолютная локальная папка>",
  "reads": [],
  "media": {
    "resourceId": "clip",
    "formatHint": "matroska",
    "demux": "packet-demux-v1",
    "packetLimit": 128
  }
}
```

В примере `session` нужно заменить настоящим объектом. `demux` несовместим
с `remux`, index, segment и raw reads. Управление по прежнему probeId:
`resourceProbeUpdate/Status/Cancel/Forget`. По умолчанию packetLimit=32,
допустимо 1…50000. Старые media-запросы без `demux` остаются analysis-only
с прежним максимумом 128; mp4-clip также не меняется.

Успешный status содержит `media.mode=packet-demux-v1`, `analysisOnly=false`,
`preparationOnly=true`, `playbackSupported=false`, packets/outputBytes,
packetPayloadSha256, demuxEof и retained. Packet count/hash — свидетельство
подготовки, не playing. Cancel/ошибка/forget удаляют stage; реальные source
handles закрываются до подтверждения release. Обычный `previewRemux` не
сможет принять packet stage за MP4-файл.

## Границы

| Ресурс одной подготовки | Предел |
| --- | ---: |
| Активная подготовка и жизнь worker | 10 s |
| Прочитанные входные bytes, включая повторные seek/read | 128 MiB |
| Все output blobs | 64 MiB |
| Metadata | 16 MiB |
| Streams / packets | 32 / 50000 |
| Один packet/blob / codec extradata | 16 MiB / 1 MiB |
| Side-data blobs одного пакета | 32 |
| Один read/chunk / wire line | 65536 / 140000 bytes |

Worker transport line — внутренний ограниченный hex-протокол; обычный API
по-прежнему ограничен 65536 bytes. Статический контракт не доказывает
выполнение всех [resource budgets](ProgressiveResourceBudgets-2026-11-22.md).
Это bounded preparation, а не один долгоживущий двухчасовой reader.
Общий EOF/limits/cancel/malformed корпус каждого demux path остаётся
P02.C148.03. Длинные произвольные пути профиля для прежнего near-64-KiB
discovery этим срезом не квалифицированы; тесты используют короткие private
temp-профили. Новый большой capability каталог в прежний ответ не добавлен.

## Проверки

Корпус: 19 файлов на 17 hints. Помимо обычных MP4/MOV/M4A — H.264/Opus MP4,
ALAC MOV, VP9/Opus WebM, HEVC/E-AC-3 Matroska, H.264/E-AC-3 TS,
ADTS, MP3, Ogg/Vorbis, FLAC, PCM WAV/RF64, AC-3/E-AC-3, MPEG-4/MP3 AVI,
FLV1/MP3 FLV. Fixtures сгенерированы локально, исходные hashes сохранены.

| Проверка | Результат |
| --- | --- |
| Linux native: payload/config/PTS/DTS/side data против bounded ffprobe | 19 входов, 7512 пакетов; exit 0 |
| Windows MinGW native: то же, собственный ffprobe того же ABI | 19 входов, 7230 пакетов; exit 0 |
| Настоящий Linux Qt | 19 preparations + 6 адресных сценариев; normal exit 0 |
| Настоящий Windows Qt | 19 preparations + 6 адресных сценариев; normal exit 0 |
| Настоящий MSVC Classic | 19 preparations + 6 адресных сценариев; normal exit 0 |
| Linux CTest, новые и прежние demux/remux проверки | 7/7, exit 0 |
| Установленный Linux, отдельный private сеанс | 19 preparations + адресные проверки; exit 0 |

Адресные сценарии: packets до complete; физически существующий unpublished
tail ждёт подтверждения и продолжается после update; отмена pending AVIO;
отказ http/hls/concat/lavfi; повреждённый complete input; SHA256 mismatch.
В настоящих приложениях проверяются packet counts, aggregate payload SHA,
отсутствие false EOF, сохранность исходников, cancel/release и cleanup.
Побайтовые blobs/configs и packet timestamps отдельно проверены native
consumer; это не DirectShow/libmpv decode proof новых adapters.

7512/7230 — разные разбиения raw audio в FFmpeg 6/8, не потеря данных:
каждая платформа сравнивается со своим независимым oracle на тех же bytes.
Обрезка Skip Samples/DiscardPadding проверена в 8/10 packet side-data случаях.
Неизвестные duration (402/26) сверены с тем же bounded probe; они остаются
неизвестными. Точное воспроизведение/PCM ещё не заявляется.

В отчёте сохранены первые exit 1 (duration oracle), exit 2 (private Xvfb PATH),
CTest exit 8 (discovery), Windows driver exit 1 (10 s transport timeout).
Параметры ffprobe выровнены: probesize=1048576, analyzeduration=1000000,
max_probe_packets=128, skip_estimate_duration_from_pts=1. Лимиты не увеличены.

Linux EXE и demux-worker установлены атомарно с backup; 727 остальных файлов,
включая INI/integration, сохранены. Continuous worker побайтово не менялся.
Windows: 1772 HKCU keys и все файлы соседних установок сохранены, Classic
запускался только из guarded private copy; одноразовая задача удалена.
Нет Harvester, hardware, Wayland, physical A/V, 100-cycle или 2 h приёмки.

Следующий пункт: **P02.C148.02 — Qt/Classic decoder adapters**.
