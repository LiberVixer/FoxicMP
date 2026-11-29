# Задание для чата YouTube Harvester: полезный Linux preview

Подключить Linux Qt FoxiqMP к текущему штатному скачиванию. Код плеера и личный
профиль не менять. Windows-адаптер не переделывать в этой задаче. Этот пакет
подготовлен в проекте FoxicMP: изменения самого Harvester здесь не делались.
Проверки пакета используют самостоятельного writer, не настоящий Harvester.

## Объём первой поставки

| Полученные дорожки | Schema-2 tracks | Профиль |
| --- | --- | --- |
| Отдельные fMP4 H.264/AAC-LC | `fmp4`, video `h264`, audio `aac-lc`, разные resourceId | YouTube и подходящие direct-пары |
| Отдельные fMP4 AV1/AAC-LC | `fmp4`, video `av1`, audio `aac-lc`, разные resourceId | Сохранение выбранного AV1 без понижения качества |
| Один обычный MP4 H.264/AAC-LC | `mp4-indexed` для проверенного расширенного indexed пути; оба трека ссылаются на один resourceId | Проверенный тип прямого VK, head moov ≤4 MiB |
| Один последовательный MPEG-TS H.264/AAC-LC | `mpegts-growing`, оба трека ссылаются на один resourceId | Конечный Rutube HLS VOD; TS публикуется в порядке сегментов |

Сайт и расширение файла не доказывают профиль. Действительные configuration,
index и codec проверяет плеер. Не подменять WebM/Opus на MP4/AAC через hints.
WebM, HEVC, Live, multiple audio, смены config и HLS discontinuity пока не
подключать этим адаптером. Обычные загрузки вне матрицы продолжаются без preview;
пользователю объяснить причину. Не выбирать более низкое качество автоматически.

## Шаги подключения

1. Сначала запустить из распакованного пакета `test_practical_preview.py` с
   `--player` на проверенный бинарник и отдельным corpus. Прочитать ограничения
   и результаты в `validation/`. Номер 0.2.0 сам по себе недостаточен: сверить
   MANIFEST, SHA256, `--progressive-api-info` и фактический probe.
2. Перенести **все файлы `client/` вместе**. Это стандартный Python без сторонних
   runtime-зависимостей. `ConfirmedPreview` — небольшой serial publisher поверх
   существующего `V2PreviewSession`; загрузку он не выполняет.
3. При explicit Play клиента создать/подключить текущий Linux-плеер с отдельным
   коротким приватным профилем (например локальный cache/foxiqmp-preview; не deep
   source path). Если он занят, показывать отказ; `replace=False` по умолчанию.
   Скачивание, player discovery/probe/publication и ожидание release выполнять
   вне GUI-потока. Не запускать GUI плеера без действия пользователя.
4. Использовать bytes штатной загрузки, её cookies/proxy/выбор качества. Один
   writer на исходный ресурс; не начинать второе скачивание ради preview.
   Preview files и service сокеты хранить на приватной локальной FS. Если папка
   назначения VirtualBox/shared не обеспечивает owner/mode, применять отдельный
   локальный cache без изменения системных прав или настроек.
5. Для пары — два обязательных A/V track и два ресурса; для muxed — два logical
   track на один ресурс. Timeline конечный, timebase=1/10000000; точные счётчики,
   ranges и revisions — канонические десятичные строки. Для TS передать исходный
   timestampOffset по PTS, не обнулять видео и аудио независимо. Timeline duration
   не должна быть короче конца обязательной audio: AAC priming/padding может
   давать хвост после video. Для fixture учитываются rational PTS/duration обоих
   потоков, а не округлённая длительность video из ffprobe stream summary.
6. Writer сначала пишет и flush, затем публикует доступные ranges. Только уже
   записанные bytes могут попасть в SHA256. Сохранять sessionId/generation и
   writer.instanceId; увеличивать revision только для новой публикации.
7. Каждый native append ≤16 MiB новых muxed bytes. Использовать порции ≤8 MiB
   на ресурс, heartbeat независимо от порций. Большой accumulated хвост перед
   complete также публиковать порциями `downloading`; только последняя версия
   переводит ресурсы/дорожки/writer в complete.
8. Общий IPC JSON ≤65536 bytes. Включённый helper ограничивает snapshot 60000
   bytes с запасом на envelope. Сохранять immutable SHA blocks и serial state.
   Не публиковать каждые 64 KiB как новый маленький digest: объединять записанные
   bytes в разумные порции и обновлять ranges реже, пока play buffer достаточен.
   Для длинного теста публикация идёт раз в 15 s с достаточным опережением.
   Heartbeat (примерно раз в секунду) не добавляет digest blocks.
9. **External integrity index у этой сборки объявлен только для RF64.** Он не
   является обходом лимита JSON для fMP4/TS/MP4. Helper применяет его только при
   точной capability, для выбранных video путей сохраняет inline. При превышении
   объёма остановить только preview, подтвердить release и продолжить обычную
   загрузку; не повышать лимит или обрезать карту SHA. Это известная граница,
   которую следует показать в UI/журнале без подписанных URLs.
10. Title/известные главы передать до A/V. Complete UTF-8 SRT можно добавить
    действующим SDK в пределах 4 MiB/65536 events. Обложка optional metadata-only;
    отсутствие/ошибка optional sidecar не прерывает основную загрузку/просмотр.

## Минимальный код

```python
from progressive_client import ProgressiveClient
from practical_preview import ConfirmedPreview

client = ProgressiveClient(player_path, profile=private_preview_profile)
client.ensure_running()
preview = ConfirmedPreview(client, session_dir, title=title,
                           activate=False, replace=False)

# draft — schema 2 snapshot. Media files уже записаны и flushed.
# Никаких network URLs/headers в draft; только plain local resource names.
reply = preview.publish(draft)
# Сохранить объект preview между update; не создавать новый на каждый chunk.
# Во время паузы скачивания регулярно:
status = preview.heartbeat()
# При закрытии preview:
receipt = preview.close(timeout=8)
# Только receipt.released и reader.filesClosed разрешают дальнейшую очистку.
```

См. `session-example.json` для формы schema 2 и `test_practical_preview.py` для
всех четырёх writer snapshots. Не копировать control/fixture code теста в
Downloader: использовать существующий штатный механизм записи Harvester.

## Ошибки, повтор и освобождение

- При таймауте `publish` версия могла быть принята. Helper удерживает pending
  draft: повторить **тот же** draft/revision через helper. Для update helper сначала
  сверяет принятую revision/status; принятый update не отправляется повторно.
  Нельзя считать таймаут отказом,
  увеличить revision или запустить второй reader вслепую.
- Зафиксированная смена session/generation/config требует явного нового preview.
  Исчезновение API или окна не означает filesClosed. Сохранять reader identity
  для запросов readerStatus/release; в неопределённом состоянии files удерживать.
- `complete`: все bytes записаны, известные длины совпадают, все required tracks
  complete. Дать плееру дойти до естественного EOF. Финальный FFmpeg merge пишет
  другой файл и не заменяет открытые ресурсы.
- `cancelled`: публикуется terminal state, затем дождаться close/release.
- `failed`: ответ на error может иметь `ok=true`, `released=false`. Это принятие
  события, **не** подтверждение закрытия. После него вызвать `close(timeout=8)`
  или продолжать readerStatus/release до filesClosed. Не записывать частичный
  файл как successful final и не добавлять successful archive entry.
- Preview error не отменяет download. Закрытие предпросмотра сохраняет Play для
  явного reopen с новым reader. Никакого автоматического запуска новой GUI.
- Helper не удаляет media/индексы. Удаление разрешено только после release **всех**
  readers текущего session/generation. При unknown state оставить recovery data.

## Приёмка в чате Harvester

1. Реальное нажатие Play запускает просмотр выбранного исходного качества до
   complete, видео меняется и звук декодируется. Проверить неравные скорости A/V.
2. Пауза сети → buffering → пополнение → продолжение. Ручная Pause остаётся Pause.
3. Close/reopen во время одной загрузки, без второго download. Cancel и network
   failure дают корректный release. Preview error не повреждает final/archive.
4. Для каждого сервиса минимум один реальный VOD довести до завершения загрузки,
   проверить итоговый файл и естественное завершение preview.
5. Пилот: девять заранее выбранных доступных VOD (три на сервис), без подбора по
   удобству формата. Не менее 7/9 successful preview, минимум один на сервис.
   Неподдержанный выбранный формат — неуспех preview, при этом download работает.
   DNS/auth/DRM/live помечать отдельно; не менять системную сеть ради PASS.
6. В отчёте разделить player/reference-writer PASS, настоящее Harvester E2E и
   недоступные случаи. Записать exact exit codes, format IDs и hashes; не писать
   cookies, tokens, signed CDN URLs. Сетевой источник может измениться, поэтому
   134+140 — контрольный пример, не обязательная пара каждого YouTube.

Результаты Windows/новых WebM форматов в этом пакете не заявляются.
