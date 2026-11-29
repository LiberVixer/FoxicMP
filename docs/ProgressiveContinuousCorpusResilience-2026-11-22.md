# Continuous: ожидание, повторное открытие, замена и сбои — 22 ноября 2026

**P15.C146.01.** Проверены 29 существующих public continuous mode IDs в Linux Qt, Windows Qt и Classic: по 6 сценариев на mode,522 принятых сценария. Это mode-level lifecycle срез, не приёмка всех параметров/619 расширенных строк медиа.

[Машинный отчёт](ProgressiveContinuousCorpusResilienceValidation-2026-11-22.json) сохраняет конкретные fixtures, SHA, states, реальные leases/receipts, потерянные replies, исходные native exit codes и ограничения. Harvester не менялся.

## Что проверено

| Сценарий | Ожидаемый и подтверждённый результат |
|---|---|
| Неполный header и хвост | Физически частичный файл; ожидание без EOF. После пополнения выбранного декодируемого интервала≥5 s — resume <2 s с теми же readers; подготовка remux измеряется отдельно |
| Manual pause | Append и complete не сбрасывают паузу; source и decoder реально освобождаются |
| Re-arm той же загрузки | Тот же session/generation/writer, sessionDirectory и file identity; writer дописывает после закрытия reader. Только explicit Play создаёт новый reader |
| Потеря ответа | Настоящий start/play принят сервером, reply намеренно потерян; read-only query по requestId и точный replay не создают дубликат |
| Замена | Public native start(replace=true) заменяет continuous; старые stop/cancel не трогают новый reader. Одновременные два continuous producer на endpoint не обещаются |
| Сбои | Required-track/resource failures и identity-checked worker kill: error вместо EOF, decoder readers=0, filesClosed/released, writer bytes сохранены |

## Исправления

- Worker мог отвергнуть корректный конец WebM, когда complete приходил одновременно с последними bytes. Добавлен явный отменяемый handshake у известной byte boundary. Старый worker воспроизводит unconfirmed-eof; новый сохраняет 600 payload/PTS/DTS и декодированных кадров, отклоняет ранний EOF и обрабатывает cancel.
- Pipe может закрыться раньше OS-exit notification. Наблюдение ограничено 50 ms на worker thread, с отменой/deadline. Подтверждённый выход и живой child с закрытым каналом имеют разные причины; native transport tests проверяют обе ветки и сохранность handles.
- Стенд ожидает готовность cache/декодера, а не только producer index. Исходный 18s fixture исправлен так, чтобы после starvation оставалось≥5 s пополнения; настройки буфера 10/5/1 не менялись.

## Результаты по mode

| Public mode | Linux Qt | Windows Qt | Classic |
|---|---|---|---|
| continuous-h264-video-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-h264-reordered-video-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-h264-aac-window-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-hevc-reordered-video-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-hevc-aac-window-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-av1-video-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-av1-aac-window-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-vp9-video-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-vp9-aac-window-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-vp9-superframe-video-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-vp9-superframe-aac-window-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-webm-vp9-video-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-webm-vp9-superframe-video-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-webm-vp9-opus-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-webm-vp9-opus-ntsc-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-webm-vp9-opus-cfr-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-webm-vp9-opus-vfr-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-webm-vp9-opus-simple-vfr-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-webm-vp9-opus-simple-vfr-auto-count-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-webm-vp9-opus-simple-vfr-nominal-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-webm-vp9-opus-simple-vfr-derived-av-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-webm-vp9-opus-packet-clock-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-webm-av1-opus-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-webm-av1-video-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-webm-vp8-opus-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-webm-vp8-video-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-webm-av1-vorbis-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-webm-vp8-vorbis-v1 |6/6, exit0|6/6, exit0|6/6, exit0|
| continuous-webm-vp9-vorbis-v1 |6/6, exit0|6/6, exit0|6/6, exit0|

Linux CTest:29/29, native exit0. Windows сохраняет прямой subprocess.returncode каждого профиля. Исходный общий Windows driver завершился кодом 1: Qt профиль 11 принял кратковременное buffering во время ещё работающего producer за устойчивый конец данных. Остальные 28 Qt и 29 Classic прошли; целевой повтор Qt11 после ожидания quiescence завершился 0 на тех же бинарниках. Это не замена исходного exit1 на выдуманный общий 0; оба запуска и все 87 принятых per-profile exits есть в JSON.

## Установка и границы

Установленный Linux EXE и worker заменены атомарно, предыдущие сохранены в backup. Все 727 остальных файлов, включая INI, сохранились; private installed smoke WebM/VP9 прошёл 6/6. Просмотр пользователя не прерывался. Windows проверена на независимых тестовых копиях; их HKCU команды/иконки и установленные EXE/INI не изменены. Одноразовая задача удалена.

Classic использовал Null Video/Audio Renderer и проверял DirectShow source/decoder lifecycle. Qt — libmpv со своим профилем, Linux private X11/D-Bus/PulseAudio и Windows offscreen/WASAPI. Физический/видимый/слышимый вывод этим срезом не принимается.

Открыты normal-window shutdown/player crash matrix,100cycles/2h soak, полная расширенная media acceptance, реальные public-source/Harvester E2E. Пауза writer1 s в корпусе не закрывает 10/30/60s всего расширенного набора. Новых задач реестра нет; закрывается только P15.C146.01.

Проверка отчёта: `python3 -B tools/verify_continuous_corpus_resilience.py`. Повторение: `tests/progressive_continuous_corpus_resilience.py --prepare --corpus DIR`, затем отдельные `--edition`, `--player`, `--reader-runner`, `--report-directory`, `--mode` из manifest. Linux UI/audio запускать через `qt/tests/run_tests.sh`; Classic — только guarded private INI до первого запуска.

Следующий пункт по priorityOrder — P15.C345.01: обычное воспроизведение завершённых файлов и регрессии.
