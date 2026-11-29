# Qt: противоречащие друг другу главы MP4

27 ноября 2026. Обычные локальные файлы Windows Qt и Linux Qt; не интеграция
Harvester. Classic не изменялся.

## Причина

В указанном пользователем `IpOY8WZpf4k` MP4 находятся две таблицы глав:
QuickTime text track и независимая Nero `moov/udta/chpl`. QuickTime clock
повреждён: после 242 секунд следующие 38 sample durations равны одному тику
при timescale 5644800. Decoder chapter-list сжимает многие главы к 00:04:02
и смешивает title/time. Ошибка воспроизводится отдельным ffprobe вне UI.

Nero содержит 44 упорядоченные главы, пятая — 00:05:34 «Когда вы узнали,
что ваш командир – преступник?», последняя — 02:39:10 «В чем сила?».
Длительность файла — 9580.831927 секунды; отличаются 38 записей из 44.

Дополнительно прочитаны метаданные четырёх MP4 из `T:\!\DWN\Смотреть`:

| ID | Главы decoder / Nero | Отличающиеся записи |
| --- | ---: | ---: |
| IpOY8WZpf4k | 44 / 44 | 38 |
| 5Rl6vvrdhwc | 13 / 13 | 11 |
| 7mvg7Ymj1qk | 15 / 15 | 3 |
| nsQIB49hrnA | 18 / 18 | 0 |

Это локальное чтение, не новые загрузки. Для остальных файлов не утверждается
одинаковая причина каждой отличающейся записи.

## Исправление

`qt/src/mp4chapters.cpp` читает только заголовки boxes и bounded `chpl`:
версии 0/1, обычные/64-bit размеры, UTF-8, монотонные времена внутри известной
длительности. Обход ограничен 4096 boxes, payload — 68 KiB. `mdat` пропускается
seek; полный `moov` или видео в память не загружаются. Только локальные обычные
файлы, ReadOnly. Формат сверялся с
[официальным MOV demuxer FFmpeg](https://github.com/FFmpeg/FFmpeg/blob/master/libavformat/mov.c).

Валидная независимая таблица используется для линий таймлайна, меню,
hover/status и предыдущей/следующей главы. Отсутствующий/повреждённый `chpl`
сохраняет decoder fallback. Более длинный decoder список также сохраняется:
нельзя обрезать QuickTime-книгу с более чем 255 главами до лимита Nero.
Явные главы плейлиста имеют прежний приоритет. Progressive/writer, stdin,
prepared streams и сетевые источники на этот reader не переключаются.
Кэш очищается при смене/закрытии файла. Видео и профиль не переписываются.

## Проверки и установка

`generate_chapter_regression.py` создаёт маленький dual-table MP4 с намеренно
повреждёнными QuickTime durations и правильным Nero, а также контрольные
QuickTime-only и no-chapter файлы. `foxicmp-chapters-tests` проверяет:

- v0/v1, расширенные размеры, усечения, UTF-8/clock/count/bounds;
- хвостовой moov за 64 MiB mdat без чтения media payload;
- decoder/исправленный UI, menu seek, next/previous, hover и линии RGB 94/99/104;
- приоритет плейлиста и отсутствие старых меток после смены файла;
- все 44 главы пользовательского ролика и реальную перемотку к 334 секундам.

Обе ОС: **6 QtTest PASS, 0 FAIL, 0 SKIP**, включая init/cleanup; native exit 0.
Linux: CTest embedded-chapters 1/1, exit 0, частные X11/D-Bus/PulseAudio через
`qt/tests/run_tests.sh`. Windows: native QtTest EXE через SSH, отдельный профиль,
те же DLL, что у установленного Qt-плеера. Mute/software output; физический
звук и A/V sync этим не измерялись. Hover проверяется прямым Qt mouse event,
без перемещения пользовательского курсора.

Первый Windows-прогон сохранил exit 1: OS mouseMove в SSH-сеансе не доставился,
при этом пользовательский ролик прошёл. Тест исправлен на deterministic event.
Отдельный отказ подготовки повторного стенда из-за неверного пути сохранён
в журнале; это не результат проверки плеера. Итоговый стенд прошёл полностью.

Точные логи, JUnit, скриншоты и отчёты установки — `_bin/chapters-20261127/`;
сводка `validation.json`. Установки обновляются только после PASS, с backup
EXE и сравнением всех остальных файлов. Версия CLI остаётся 0.2.0, это исправленная
сборка; новый release tag/публикация не выполнялись.

Для воспроизведения с подготовленным общим корпусом:

```sh
python3 qt/tests/generate_chapter_regression.py /tmp/foxiqmp-chapter-fixtures
cmake --build _bin/release-build-0.2.0 --target foxicmp-chapters-tests
FOXICMP_CHAPTER_FIXTURES=/tmp/foxiqmp-chapter-fixtures \
  bash qt/tests/run_tests.sh _bin/release-build-0.2.0 _bin/qt-test-media \
  -R '^embedded-chapters$'
```

`FOXICMP_CHAPTER_REAL_MEDIA` добавляет отдельную проверку данного пользовательского
ролика; без переменной сценарий явно SKIP. В текущих проверках обеих ОС путь
передан. Harvester, Classic и Windows Qt progressive-приёмка не запускались.
