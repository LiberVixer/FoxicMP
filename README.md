# FoxicMP

Свободный аудио- и видеоплеер в трёх самостоятельных редакциях. Classic использует MFC и DirectShow на основе [MPC-BE](https://github.com/Aleksoid1978/MPC-BE). Обе редакции FoxiqMP qt используют Qt 6 Widgets и libmpv. У каждой редакции свой каталог и профиль.

## Скачать 0.2.3

| Редакция | Установщики x64 | Portable x64 |
| --- | --- | --- |
| **FoxicMP Classic** · Windows | [MSI](https://github.com/LiberVixer/FoxicMP/releases/download/v0.2.3/FoxicMPClassic-0.2.3-windows-x64.msi) · [EXE](https://github.com/LiberVixer/FoxicMP/releases/download/v0.2.3/FoxicMPClassic-0.2.3-windows-x64-setup.exe) | [ZIP](https://github.com/LiberVixer/FoxicMP/releases/download/v0.2.3/FoxicMPClassic-0.2.3-windows-x64.zip) |
| **FoxiqMP qt** · Windows | [MSI](https://github.com/LiberVixer/FoxicMP/releases/download/v0.2.3/FoxicMPQt-0.2.3-windows-x64.msi) · [EXE](https://github.com/LiberVixer/FoxicMP/releases/download/v0.2.3/FoxicMPQt-0.2.3-windows-x64-setup.exe) | [ZIP](https://github.com/LiberVixer/FoxicMP/releases/download/v0.2.3/FoxicMPQt-0.2.3-windows-x64.zip) |
| **FoxiqMP qt** · Linux Mint 22.x | [DEB](https://github.com/LiberVixer/FoxicMP/releases/download/v0.2.3/foxiqmp-qt_0.2.3-1_amd64.deb) | [TAR.GZ](https://github.com/LiberVixer/FoxicMP/releases/download/v0.2.3/FoxicMPQt-0.2.3-linux-x64.tar.gz) |

[Страница выпуска](https://github.com/LiberVixer/FoxicMP/releases/tag/v0.2.3) · [SHA-256](https://github.com/LiberVixer/FoxicMP/releases/download/v0.2.3/SHA256SUMS.txt) · [Аудит и заметки выпуска](docs/ReleaseNotes-0.2.3.md)

### Изменения

- **Windows Qt** сохраняет размер и положение окна при выходе из полноэкранного режима. Если окно было развёрнуто, команда Windows «Восстановить» возвращает его прежнюю геометрию. EXE-установщик учитывает папку прежней установки.
- **Linux Qt** выпускается под общим номером 0.2.3 и включает исправление, при котором старый локальный провайдер дочитывает подтверждение освобождения файлов после закрытия сокета.
- **Windows Classic** повторно проверен на обычных и растущих файлах. Номер пакетов — 0.2.3, встроенная версия движка — 1.9.1.75.

## Скриншоты интерфейса

Кадры сняты с релизных сборок. [Галерея всех 35 снимков, включая 31 язык Windows Classic](docs/FoxicMPScreenshots.md).

| Редакция | Русский | English |
| --- | --- | --- |
| **Windows Classic** | <a href="docs/images/release-0.2.3/classic-ru.png"><img src="docs/images/release-0.2.3/classic-ru.png" width="440" alt="FoxicMP Classic, русский"></a> | <a href="docs/images/release-0.2.3/classic-en.png"><img src="docs/images/release-0.2.3/classic-en.png" width="440" alt="FoxicMP Classic, English"></a> |
| **Windows Qt** | <a href="docs/images/release-0.2.3/windows-qt-ru.png"><img src="docs/images/release-0.2.3/windows-qt-ru.png" width="440" alt="FoxiqMP qt Windows, русский"></a> | <a href="docs/images/release-0.2.3/windows-qt-en.png"><img src="docs/images/release-0.2.3/windows-qt-en.png" width="440" alt="FoxiqMP qt Windows, English"></a> |
| **Linux Qt** | <a href="docs/images/release-0.2.3/linux-qt-ru.png"><img src="docs/images/release-0.2.3/linux-qt-ru.png" width="440" alt="FoxiqMP qt Linux, русский"></a> | <a href="docs/images/release-0.2.3/linux-qt-en.png"><img src="docs/images/release-0.2.3/linux-qt-en.png" width="440" alt="FoxiqMP qt Linux, English"></a> |

## Установка и профиль

- На Windows выберите один установщик своей редакции. EXE содержит MSI. Для запуска без установки распакуйте ZIP и откройте `FoxicMP64.exe` (Classic) или `FoxicMPq.exe` (Qt).
- На Linux Mint установите пакет командой `sudo apt install ./foxiqmp-qt_0.2.3-1_amd64.deb` либо распакуйте TAR.GZ и запустите `./foxicmp-qt`. [Зависимости и запуск Linux Qt](qt/README.md).
- Classic хранит настройки в `FoxicMP64.ini`, Qt — в `FoxicMPQt.ini`. Профиль portable-сборки хранится рядом с плеером. DEB держит рабочую копию и профиль в `~/.local/opt/FoxiqMP-qt`.

## Возможности

Главы на таймлайне, внешние субтитры, переключение аудиодорожек, плейлисты, история и избранное. Полноэкранная панель появляется поверх видео при наведении на нижний край. Громкость можно менять колесом над панелью и за пределами активного окна. [Сравнение возможностей трёх редакций](docs/FoxicMPFamilyMatrix.md).

### Предпросмотр во время скачивания

Для подключения YouTubeHarvester используются **Windows Classic** и **Linux Qt**. Возможность начать просмотр зависит от формата и подтверждённых диапазонов скачанного файла. [Инструкция подключения и проверенные сценарии](docs/FoxicMPHarvester-0.2.1.ru.md) · [Матрица форматов](docs/ProgressiveRequiredMediaMatrix.json) · [Комплект Harvester](https://github.com/LiberVixer/FoxicMP/releases/tag/v0.2.1).

## Исходники

| Редакция | Инструкция по сборке |
| --- | --- |
| Windows Classic | [Исходники Classic](src/apps/mplayerc) · [MSVC и зависимости](docs/Compilation.txt) |
| Windows Qt | [Общие исходники Qt](qt/src) · [Сборка и упаковка Windows Qt](qt/packaging/windows/README.ru.md) |
| Linux Qt | [Сборка и тесты Qt](qt/README.md) · [Упаковка для Linux](qt/packaging/README.ru.md) |

    git clone --recurse-submodules https://github.com/LiberVixer/FoxicMP.git

[Тег исходников 0.2.3](https://github.com/LiberVixer/FoxicMP/tree/v0.2.3) · [План трёх редакций](docs/FoxicMPFamilyPlan.md) · [Чеклист](docs/FoxicMPWorkChecklist.md) · [История выпусков](https://github.com/LiberVixer/FoxicMP/releases).

FoxicMP распространяется под [GNU GPL v3](LICENSE.txt). У Classic оранжево-синяя лиса, у Qt — оранжево-зелёная. [Логотипы и подпись #LiberVixer](branding/README.md).
