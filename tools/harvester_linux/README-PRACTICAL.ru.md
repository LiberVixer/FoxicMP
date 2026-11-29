# FoxiqMP Linux: пакет практического preview для Harvester

Начните с **HANDOFF-PRACTICAL.ru.md**: это готовое задание для другого чата.
Содержимое: проверенный Linux EXE с matching workers, Python SDK и serial
publisher, четыре original generated fixtures, тесты, лицензия и snapshot
исходников. Harvester в проекте плеера не менялся. Настоящий Harvester E2E
остаётся отдельной проверкой после подключения.

## Проверка после распаковки

Нужны Linux x86-64, Python 3.11+, системные библиотеки Qt6/libmpv и обычная
графическая сессия. EXE использует системные shared libraries, они не вложены
в архив. Точный список тестовой системы — `dependencies.txt`. Новая установка
пакетов/изменение микшера или системной сети этим архивом не выполняется.
FFmpeg/ffprobe нужны только для самостоятельной генерации fixtures.

```sh
python3 -B verify_package.py
chmod +x player/foxicmp-qt player/foxicmp-demux-worker player/foxicmp-remux-stream-worker
python3 -B test_practical_preview.py --player "$PWD/player/foxicmp-qt" \
  --corpus "$PWD/fixtures" --report /tmp/foxiqmp-preview-report --cycles 3
python3 -B test_publisher_recovery.py --player "$PWD/player/foxicmp-qt" \
  --corpus "$PWD/fixtures" --report /tmp/foxiqmp-recovery-report
```

Вторая проверка намеренно теряет настоящие ответы start/update/error после
их принятия и проверяет reader identity, ревизии и filesClosed.

В ZIP сохранён executable mode; `chmod` нужен, если архиватор его потерял.
Тест создаёт короткий отдельный профиль в /tmp, muted/software-rendered instance,
работает через настоящий Unix API и публичные CLI controls. Он не использует
профиль установленного плеера, сетевые источники или код Harvester. Для тестов
репозитория используется `qt/tests/run_tests.sh` с private X11/D-Bus/PulseAudio;
не запускайте приёмку в рабочем сеансе с общим микшером.

Проверяются все четыре пути: играют ≥20 s до complete, buffering, сохранение
manual pause при append, resume, backward seek, complete, end seek/natural EOF,
filesClosed; затем reopen/cancel/error. Все операции относятся только к owned
тестовому экземпляру; в конце он штатно завершается с exit 0. Принудительное
завершение допускается только как cleanup после FAIL и отдельно отражено.
`youtube-h264` также загружает длинный complete SRT и изолирует невалидный
optional SRT. Fixture имена youtube/rutube/vk обозначают пути, не настоящий
сеанс соответствующего сервиса.

Корпус создан локально; никаких скачанных чужих роликов, cookies или CDN URLs
в нём нет. В проекте отдельно проверяются сохранённые исходные Rutube/VK bytes;
это offline replay исторических загрузок, не свежая сетевая приёмка.

## Длинный тест и самостоятельная генерация

```sh
python3 -B make_test_corpus.py /tmp/foxiqmp-generated --long
python3 -B test_practical_preview.py --player "$PWD/player/foxicmp-qt" \
  --corpus /tmp/foxiqmp-generated --report /tmp/foxiqmp-long-report \
  --stage lifecycle --cycles 20 --soak-seconds 1800
```

30 минут — один progressive reader, один PID, без loop готового файла и без
перезапуска приложения. Источник длиннее просмотра и физически неполон;
публикуется с опережением. Графики/сырой sample report сохраняются локально.
Генерация использует FFmpeg как **тестовый** encoder/stream-copy инструмент,
не как скрытый production transcoder или вторую загрузку.

## Публикация из Harvester

Перенесите весь `client/` и используйте `ConfirmedPreview`. Сначала write+flush,
затем publish нового schema-2 snapshot; сохраняйте объект между revisions.
Источник загрузки, proxy/cookies и выбранное качество принадлежат Harvester.
Единичное обновление публикует ≤8 MiB на ресурс, JSON snapshot ≤60000 bytes.
Heartbeat не является append и не добавляет SHA blocks.

Существующий video API не обещает external digest indexes. При слишком большом
JSON helper выдаёт понятный отказ preview, download должен продолжаться.
Не снижать качество ради прохождения admission. Расширения WebM/Live/HEVC,
Windows Harvester, priority-range downloading и полная форматная матрица
этим пакетом не заявляются.

## Состав и происхождение

- `MANIFEST.json`: SHA256 каждого member, source commit/dirty state, четыре
  профиля. Dirty source snapshot указан явно; чистый release tag не выдумывается.
- `player/`: только EXE, два worker, shader helper и штатные переводы. Личные INI,
  история, backups и screenshots установленного плеера исключены.
- `client/`: существующие compatible SDK modules и небольшой practical publisher.
- `fixtures/`: только generated offline media и bounded byte checkpoints.
- `source/foxicmp-linux-source.tar.gz`: Qt/shared/DSUtil/includes/tools snapshot
  текущего дерева, включая test code; system Qt/mpv/FFmpeg libraries не вложены.
  Сборка описана в `qt/README.md` исходного snapshot; нужны dev-зависимости
  соответствующих версий. Для production: `cmake -S qt -B build -DBUILD_TESTING=OFF`.
  Heavy media fixtures генерируются отдельно. Архивный source snapshot здесь
  заново не компилировался; проверенный EXE собран из рабочего дерева.
- `validation/`, если включён: точные результаты приёмки и ограничения. Отчёт
  helper/writer не является подтверждением настоящего Harvester E2E.
- `LICENSE.txt`: лицензия проекта. Архив предназначен для частной передачи
  интеграции; публикация GitHub release отдельно не выполнялась.

Не переносите пользовательский INI в комплект Harvester. Для первого запуска
используйте отдельный профиль, а настройки пользователя сохраняйте.
