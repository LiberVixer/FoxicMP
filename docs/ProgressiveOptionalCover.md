# Optional cover не блокирует отдельные A/V дорожки

P11.C292.01, 22 ноября 2026. Изменение общего медиамоста Classic/Windows Qt/Linux Qt.
Harvester не изменяется. Применимость: действующие separate fMP4/WebM/mixed
профили с обязательными video/audio и допустимыми optional audio/SRT.
Это не расширение admission muxed/standalone/segmented/continuous профилей.

## Контракт

Дополнительная capability `schema2Playback.coverMetadataOnly=true` означает:
мост допускает одну отдельную обложку, явно указанную в
`metadata.coverResourceId`, без фиктивной media track. Размер описания capability
ограничен: прежний предел JSON/SDK 65 536 bytes не увеличивается.

Writer публикует обложку обычным schema-2 resource с безопасным локальным именем,
состоянием и подтверждёнными ranges; `metadata.coverResourceId` указывает его ID.
Video/audio/subtitle tracks не должны ссылаться на этот же ресурс. Любой другой
лишний ресурс по-прежнему отклоняется. Строгая проверка структуры JSON, имён,
ID, integrity descriptors, поколений, revisions и immutable ranges сохраняется.

Полная модель остаётся в мосте для проверки `Advance` и передачи метаданных.
В resource reader передаётся производная модель только его медиаресурсов:
обложка и её ссылка в metadata исключаются из этой копии. Поэтому отсутствие
изображения, повреждённые байты, symlink, большой размер или отсутствующий
внешний integrity sidecar обложки не становятся отказом обязательных A/V.
Проверка внешнего индекса у настоящей медиадорожки не ослаблена.

## Честная граница реализации

Этот профиль **принимает метаданные обложки, но не открывает и не декодирует
изображение**. Форматы изображений и отрисовка cover не объявлены поддержанными.
Выделение decoded pixel buffer отсутствует, количество открытых cover files равно
нулю; image/decompression bombs не попадают в декодер. Это исправление изоляции
воспроизведения, а не готовность всего FX-09 с image renderer/fonts/attachments.

Status содержит отдельный объект `cover`:

| Поле | Значение |
|---|---|
| resourceId | ID optional-обложки |
| required / rendered / fileOpened | Всегда false для этого профиля |
| state=waiting | Writer ещё не завершил изображение; A/V не ждут его |
| state=ignored | Complete metadata приняты, изображение не отображается |
| warningCode=cover-display-unavailable | Отрисовка изображения отсутствует; это не ошибка медиасессии |
| warningCode=cover-size-limit | Описанный объём превышает 4 МиБ; файл не открывается |
| warningCode=cover-resource-failed | Writer отметил cover failed/cancelled/retired; A/V продолжаются |

Поле `error` основной сессии из-за этих состояний не заполняется.
При полном завершении writer все ресурсы по прежнему контракту должны быть
terminal; незавершённую optional-обложку writer отмечает failed/cancelled,
а не подделывает successful complete. Невалидный snapshot (traversal в имени,
несуществующий ID и т. п.) остаётся ошибкой протокола.

Изменения metadata revision и прогресса cover того же ID не переоткрывают media,
не сбрасывают главы/позицию, не снимают паузу и не создают cover reader lease.
Неограниченный набор новых covers или смена ролей внутри reader не поддержаны.

## SDK и проверка

`V2PreviewSession` проверяет capability, не удаляет обложку из snapshot writer
и не читает её файл. Cover sidecar не требует RF64 playback capability;
медиаиндексы и совпадения cover/media/initialization остаются защищены.
Действующие клиенты без cover продолжают прежнюю работу.

Нативный корпус `tests/progressive_cover_conformance.py`: обычная, отсутствующая,
растущая, oversized, failed и corrupt image; missing sidecar; chapters revision;
multi-audio/SRT; negative role alias/traversal/unknown ID/unreferenced resource;
повреждённое required audio и внешний media index не маскируются cover.

Runtime использует реальные 20-second fixtures H.264/AAC и AV1/AAC:
закрытие/reopen с новым reader, ≥10 s просмотра, decoder I/O обеих дорожек,
физически неполные файлы, дополнительный append во время playing, late metadata
и cover completion, natural EOF и release. Qt дополнительно сверяет меняющиеся
декодированные изображения и AAC 48 kHz. Classic проверяется отдельным EXE/INI
и настоящим DirectShow-графом, с HKCU до/после. Профили установок не используются.

Команды Linux:

```sh
python3 -B tests/progressive_cover_conformance.py --runner _bin/release-build-0.2.0/foxicmp-progressive-media-tests --fixtures _bin/qt-test-media
qt/tests/run_tests.sh _bin/release-build-0.2.0 _bin/qt-test-media -R '^progressive-optional-cover$'
python3 -B tests/progressive_v2_sdk_test.py
```

Отчёт трёх редакций и установка:
[ProgressiveOptionalCoverValidation-2026-11-22.json](ProgressiveOptionalCoverValidation-2026-11-22.json).
