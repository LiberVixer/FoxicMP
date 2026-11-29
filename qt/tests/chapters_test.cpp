#include "mp4chapters.h"
#include "player.h"
#include "playlistpanel.h"
#include "profile.h"
#include "timeline.h"
#include "window.h"
#ifdef Q_OS_WIN
#include "windowsruntime.h"
#endif
#include <QtTest>
#include <QtWidgets>
#include <QtEndian>

namespace {
QByteArray box(const char *type, const QByteArray &data, bool large = false) {
  QByteArray bytes(large ? 16 : 8, 0);
  qToBigEndian<quint32>(large ? 1 : bytes.size() + data.size(), bytes.data());
  memcpy(bytes.data() + 4, type, 4);
  if (large) qToBigEndian<quint64>(16 + data.size(), bytes.data() + 8);
  return bytes + data;
}
QByteArray table(int version = 1) {
  QByteArray data(version ? 9 : 5, 0);
  data[0] = char(version);
  data[data.size() - 1] = 2;
  for (auto entry : {qMakePair(0., QString("Начало")),
                     qMakePair(42., QString("Вторая глава"))}) {
    QByteArray ticks(8, 0);
    qToBigEndian<quint64>(quint64(entry.first * 10000000), ticks.data());
    const auto title = entry.second.toUtf8();
    data += ticks + char(title.size()) + title;
  }
  return data;
}
}

class ChaptersTest : public QObject {
  Q_OBJECT
  QString fixture(const QString &name) {
    return QDir(qEnvironmentVariable("FOXICMP_CHAPTER_FIXTURES")).filePath(name);
  }
  QVariantList readTable(const QByteArray &data, bool large = false) {
    QTemporaryFile file;
    if (!file.open()) return {};
    file.write(box("ftyp", "isom0000") + box("moov", box("udta", box("chpl", data, large))));
    file.flush();
    return Mp4Chapters::read(file.fileName(), 100.);
  }
private slots:
  void versionsAndBounds() {
    for (int version : {0, 1}) {
      const auto chapters = readTable(table(version), version == 1);
      QCOMPARE(chapters.size(), 2);
      QCOMPARE(chapters[1].toMap().value("time").toDouble(), 42.);
      QCOMPARE(chapters[1].toMap().value("title").toString(), QString("Вторая глава"));
    }
    auto valid = table();
    for (qsizetype n = 0; n < valid.size(); ++n)
      QVERIFY(readTable(valid.left(n)).isEmpty());
    auto bad = valid; bad[0] = 2; QVERIFY(readTable(bad).isEmpty());
    bad = valid; bad[8] = 3; QVERIFY(readTable(bad).isEmpty());
    bad = valid; bad[17] = char(255); QVERIFY(readTable(bad).isEmpty());
    bad = valid; bad[18] = char(255); QVERIFY(readTable(bad).isEmpty());
    bad = valid; qToBigEndian<quint64>(1000000000, bad.data() + 9);
    QVERIFY(readTable(bad).isEmpty()); // Outside duration, no partial override.
    QVERIFY(readTable(valid + 'x').isEmpty());
    QTemporaryFile malformed;
    QVERIFY(malformed.open());
    malformed.write(QByteArray::fromHex("000000016d6f6f76ffffffffffffffff"));
    malformed.flush();
    QVERIFY(Mp4Chapters::read(malformed.fileName(), 100).isEmpty());
  }
  void tailMoovSkipsMedia() {
    QTemporaryFile file;
    QVERIFY(file.open());
    const qint64 mediaBytes = 64 * 1024 * 1024;
    QByteArray header(8, 0);
    qToBigEndian<quint32>(mediaBytes, header.data());
    memcpy(header.data() + 4, "mdat", 4);
    file.write(header);
    QVERIFY(file.seek(mediaBytes));
    file.write(box("moov", box("udta", box("chpl", table()))));
    file.flush();
    QCOMPARE(Mp4Chapters::read(file.fileName(), 100).size(), 2);
  }
  void menuMarkersHoverAndNavigation() {
    QVERIFY2(QFileInfo::exists(fixture("broken-quicktime.mp4")),
             "Generate FOXICMP_CHAPTER_FIXTURES using generate_chapter_regression.py");
    QTemporaryDir temp;
    Profile profile(temp.path());
    profile.settings.setValue("integration/prompted", true);
    profile.settings.setValue("audio/mute", true);
    profile.settings.setValue("playback/hardwareDecoding", false);
    profile.settings.setValue("video/output", "software");
    profile.settings.setValue("ui/previews", false);
    profile.settings.setValue("playlist/determineDuration", false);
    Window window(profile);
    window.show();
    auto *player = window.findChild<Player *>();
    auto *timeline = window.findChild<Timeline *>();
    auto *menu = window.findChild<QMenu *>("chaptersMenu");
    QVERIFY(player && timeline && menu);
    connect(player, &Player::loaded, player, [player] { player->set("pause", true); });
    QSignalSpy loaded(player, &Player::loaded);
    window.openFiles({fixture("broken-quicktime.mp4")});
    QTRY_COMPARE_WITH_TIMEOUT(loaded.size(), 1, 15000);
    const auto raw = player->get("chapter-list").toList();
    QCOMPARE(raw.size(), 5);
    QVERIFY(raw.last().toMap().value("time").toDouble() < 3);
    QCOMPARE(timeline->chapters.size(), 5);
    QCOMPARE(timeline->chapters[4].toMap().value("time").toDouble(), 13.);
    QCOMPARE(menu->actions().size(), 5);
    QCOMPARE(menu->actions()[3]->text(), QString("00:00:09  Четвёртая"));
    menu->actions()[3]->trigger();
    QTRY_VERIFY(std::abs(player->get("time-pos").toDouble() - 9.) < .3);
    auto *next = window.findChild<QAction *>("action_chapterNext");
    auto *previous = window.findChild<QAction *>("action_chapterPrevious");
    QVERIFY(next && previous);
    next->trigger();
    QTRY_VERIFY(std::abs(player->get("time-pos").toDouble() - 13.) < .3);
    previous->trigger();
    QTRY_VERIFY(std::abs(player->get("time-pos").toDouble() - 9.) < .3);
    timeline->position = 0;
    timeline->chapterMarkers = true;
    const auto image = timeline->grab().toImage();
    const int x = qRound(9. / timeline->duration * (timeline->width() - 1));
    QCOMPARE(image.pixelColor(x, 0), QColor(94, 99, 104));
    QCOMPARE(image.pixelColor(x, image.height() - 1), QColor(94, 99, 104));
    QSignalSpy hover(timeline, &Timeline::chapterHovered);
    // SSH test sessions may have no OS cursor. Deliver the same Qt mouse event
    // directly so hover behaviour is tested without moving the user's mouse.
    const QPoint point(qRound(10. / timeline->duration * (timeline->width() - 1)), 5);
    QMouseEvent move(QEvent::MouseMove, QPointF(point), QPointF(timeline->mapToGlobal(point)),
                     Qt::NoButton, Qt::NoButton, Qt::NoModifier);
    QApplication::sendEvent(timeline, &move);
    QTRY_VERIFY(!hover.isEmpty());
    QVERIFY(hover.last()[0].toString().contains("Четвёртая"));

    // A playlist's explicit chapters remain above embedded metadata.
    auto *panel = window.findChild<PlaylistPanel *>();
    auto *item = panel->activeList()->item(0);
    auto metadata = item->data(PlaylistPanel::Metadata).toMap();
    metadata["chapters"] = QVariantList{QVariantMap{{"time", 1.}, {"title", "Playlist chapter"}}};
    item->setData(PlaylistPanel::Metadata, metadata);
    window.reopenCurrent();
    QTRY_COMPARE_WITH_TIMEOUT(loaded.size(), 2, 15000);
    QCOMPARE(timeline->chapters.size(), 1);
    QCOMPARE(timeline->chapters[0].toMap().value("title").toString(), QString("Playlist chapter"));

    window.openFiles({fixture("quicktime-only.mp4")});
    QTRY_COMPARE_WITH_TIMEOUT(loaded.size(), 3, 15000);
    QCOMPARE(timeline->chapters.size(), 5);
    QCOMPARE(timeline->chapters[4].toMap().value("time").toDouble(), 13.);
    window.openFiles({fixture("no-chapters.mp4")});
    QTRY_COMPARE_WITH_TIMEOUT(loaded.size(), 4, 15000);
    QTRY_VERIFY(timeline->chapters.isEmpty());
    QCOMPARE(menu->actions().size(), 1);
    QVERIFY(!menu->actions()[0]->isEnabled());
    window.close();
  }
  void reportedVideo() {
    const auto source = qEnvironmentVariable("FOXICMP_CHAPTER_REAL_MEDIA");
    if (source.isEmpty()) QSKIP("Optional user-file regression path not provided");
    const auto expected = Mp4Chapters::read(source, 9580.831927);
    QCOMPARE(expected.size(), 44);
    QCOMPARE(expected[4].toMap().value("time").toDouble(), 334.);
    QCOMPARE(expected[4].toMap().value("title").toString(), QString("Когда вы узнали, что ваш командир – преступник?"));
    QTemporaryDir temp;
    Profile profile(temp.path());
    profile.settings.setValue("integration/prompted", true);
    profile.settings.setValue("audio/mute", true);
    profile.settings.setValue("playback/hardwareDecoding", false);
    profile.settings.setValue("video/output", "software");
    profile.settings.setValue("playlist/determineDuration", false);
    profile.settings.setValue("ui/previews", false);
    Window window(profile);
    window.show();
    auto *player = window.findChild<Player *>();
    connect(player, &Player::loaded, player, [player] { player->set("pause", true); });
    QSignalSpy loaded(player, &Player::loaded);
    window.openFiles({source});
    QTRY_COMPARE_WITH_TIMEOUT(loaded.size(), 1, 20000);
    auto *timeline = window.findChild<Timeline *>();
    QCOMPARE(timeline->chapters, expected);
    auto *menu = window.findChild<QMenu *>("chaptersMenu");
    QCOMPARE(menu->actions().size(), 44);
    QVERIFY(menu->actions()[4]->text().startsWith("00:05:34"));
    QVERIFY(menu->actions().last()->text().startsWith("02:39:10"));
    menu->actions()[4]->trigger();
    QTRY_VERIFY_WITH_TIMEOUT(std::abs(player->get("time-pos").toDouble() - 334.) < .3, 15000);
    const auto screenshots = qEnvironmentVariable("FOXICMP_CHAPTER_SCREENSHOTS");
    if (!screenshots.isEmpty()) {
      QVERIFY(window.grab().save(QDir(screenshots).filePath("reported-video.png")));
      menu->popup(window.mapToGlobal(QPoint(30, 60)));
      QTest::qWait(100);
      QVERIFY(menu->grab().save(QDir(screenshots).filePath("chapters-menu.png")));
      menu->hide();
    }
    auto *stop = window.findChild<QAction *>("action_stop");
    QVERIFY(stop);
    stop->trigger();
    QTRY_VERIFY(timeline->chapters.isEmpty());
    window.close();
  }
};

int main(int argc, char **argv) {
#ifdef Q_OS_WIN
  WindowsRuntime runtime;
  if (!runtime.valid()) return 1;
#endif
  QCoreApplication::setAttribute(Qt::AA_ShareOpenGLContexts);
  QApplication app(argc, argv);
  ChaptersTest test;
  return QTest::qExec(&test, argc, argv);
}
#include "chapters_test.moc"
