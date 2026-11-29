#include "profile.h"
#include "player.h"
#include "window.h"
#include "playlistpanel.h"
#include <QtTest>
#include <QtWidgets>
#include <QDataStream>
#include <QJsonDocument>
#include <QJsonObject>
#include <QJsonArray>
#include <cstdio>

static QMap<QString, QVariant> values(QSettings &settings) {
  QMap<QString, QVariant> result;
  for (const auto &key : settings.allKeys()) result[key] = settings.value(key);
  return result;
}
static void seed(QSettings &settings, bool legacy) {
  if (!legacy) settings.setValue("profile/version", 1);
  settings.setValue("audio/volume", 37);
  settings.setValue("audio/mute", true);
  settings.setValue("playback/rememberPosition", false);
  settings.setValue("playback/hardwareDecoding", false);
  settings.setValue("ui/rememberGeometry", false);
  settings.setValue("ui/keepVideoAspect", true);
  settings.setValue("ui/osd", true);
  settings.setValue("appearance/theme", "light");
  settings.setValue("appearance/themeBrightness", 23);
  settings.setValue("keys/play", "");
  settings.setValue("keys/stop", "Ctrl+Shift+9");
  settings.setValue("probe/text", QString::fromUtf8("Профиль 日本語"));
  settings.setValue("probe/bytes", QByteArray("a\0b\xff", 4));
  settings.setValue("history/files", QStringList{"/retained/history.mkv"});
  settings.setValue("window/geometry", QByteArray("opaque-legacy-geometry"));
}
static void guard(QSettings &settings) {
  const QVariantMap fields{{"integration/prompted", true}, {"integration/enabled", false},
      {"integration/checkOnStartup", false}, {"input/mpris", false}, {"web/enabled", false},
      {"desktop/closeToTray", false}, {"playback/hardwareDecoding", false},
      {"video/output", "software"}, {"audio/mute", true}, {"audio/device", "auto"},
      {"audio/dualOutput", false}, {"playlist/determineDuration", false}};
  for (auto it = fields.cbegin(); it != fields.cend(); ++it) settings.setValue(it.key(), it.value());
}
class ProfilePreservationTest : public QObject {
  Q_OBJECT
private slots:
  void retainedPreferences_data() {
    QTest::addColumn<bool>("legacy");
    QTest::newRow("unversioned") << true;
    QTest::newRow("version-1") << false;
  }
  void retainedPreferences() {
    QFETCH(bool, legacy);
    QTemporaryDir directory, neighbor;
    const auto ini = directory.filePath("FoxicMPQt.ini");
    {
      QSettings initial(ini, QSettings::IniFormat);
      seed(initial, legacy); guard(initial); initial.sync();
      QCOMPARE(initial.status(), QSettings::NoError);
    }
    QFile personal(directory.filePath("personal.bin")); QVERIFY(personal.open(QIODevice::WriteOnly));
    QCOMPARE(personal.write("personal\0asset", 14), qint64(14)); personal.close();
    QFile adjacent(neighbor.filePath("FoxicMPQt.ini")); QVERIFY(adjacent.open(QIODevice::WriteOnly));
    const QByteArray adjacentBytes("[audio]\nvolume=91\n[probe]\nneighbor=untouched\n");
    QCOMPARE(adjacent.write(adjacentBytes), qint64(adjacentBytes.size())); adjacent.close();
    QSettings original(ini, QSettings::IniFormat);
    const auto before = values(original);
    for (int cycle = 0; cycle < 2; ++cycle) {
      Profile profile(directory.path());
      QVERIFY(profile.lease.valid());
      for (auto it = before.cbegin(); it != before.cend(); ++it)
        QCOMPARE(profile.settings.value(it.key()), it.value());
      QCOMPARE(profile.settings.value("profile/version").toInt(), 1);
      {
        Window window(profile); window.show();
        auto *player = window.findChild<Player *>(); QVERIFY(player);
        QTRY_VERIFY_WITH_TIMEOUT(player->ready(), 10000);
        QCOMPARE(player->get("volume").toInt(), 37);
        QVERIFY(player->get("mute").toBool());
        auto *play = window.findChild<QAction *>("action_play"); QVERIFY(play);
        QVERIFY(play->shortcut().isEmpty());
        auto *stop = window.findChild<QAction *>("action_stop"); QVERIFY(stop);
        QCOMPARE(stop->shortcut(), QKeySequence("Ctrl+Shift+9"));
        QVERIFY(window.close());
      }
      profile.settings.sync();
      QCOMPARE(profile.settings.status(), QSettings::NoError);
      QSettings reopened(ini, QSettings::IniFormat);
      for (auto it = before.cbegin(); it != before.cend(); ++it)
        QCOMPARE(reopened.value(it.key()), it.value());
      QVERIFY(adjacent.open(QIODevice::ReadOnly)); QCOMPARE(adjacent.readAll(), adjacentBytes); adjacent.close();
      QVERIFY(personal.open(QIODevice::ReadOnly)); QCOMPARE(personal.readAll(), QByteArray("personal\0asset",14)); personal.close();
    }
    QVERIFY(!QFileInfo::exists(ini + ".lock"));
  }
  void librarySurvivesNormalOpenAndReopen() {
    const auto media = QDir::fromNativeSeparators(qEnvironmentVariable(
        "FOXICMP_PRESERVATION_MEDIA",
        QDir(qEnvironmentVariable("FOXICMP_TEST_MEDIA")).filePath(QStringLiteral("Русский H264.mp4"))));
    QVERIFY(QFileInfo::exists(media));
    QTemporaryDir directory;
    QString favoriteId, savedTab;
    for (int cycle = 0; cycle < 2; ++cycle) {
      Profile profile(directory.path());
      guard(profile.settings);
      if (!cycle) {
        profile.settings.setValue("history/files", QStringList{media + ".previous"});
        favoriteId = profile.addFavorite(QString::fromUtf8("Моя закладка 日本語"), media, 1.1);
      }
      {
        Window window(profile); window.show();
        auto *panel = window.findChild<PlaylistPanel *>(); QVERIFY(panel);
        auto *tabs = panel->findChild<QTabWidget *>(); QVERIFY(tabs);
        if (!cycle) {
          auto *saved = panel->createList(QString::fromUtf8("Сохранённый список"));
          savedTab = saved->property("tabId").toString();
          panel->append(saved, {media + ".first", media + ".second"}, false);
        }
        tabs->setCurrentIndex(0); // Replace the active queue, preserve the other list.
        auto *player = window.findChild<Player *>(); QVERIFY(player);
        QSignalSpy loaded(player, &Player::loaded);
        window.openFiles({media});
        QTRY_COMPARE_WITH_TIMEOUT(loaded.size(), 1, 10000);
        QTRY_VERIFY_WITH_TIMEOUT(player->get("time-pos").toDouble() > .2, 10000);
        bool found = false;
        for (auto *list : panel->lists()) {
          if (list->property("tabId").toString() != savedTab) continue;
          found = true;
          QCOMPARE(list->count(), 2);
          QCOMPARE(list->item(0)->data(PlaylistPanel::Source).toString(), media + ".first");
          QCOMPARE(list->item(1)->data(PlaylistPanel::Source).toString(), media + ".second");
        }
        QVERIFY(found);
        QCOMPARE(profile.favorites().size(), 1);
        QCOMPARE(profile.favorites().first().id, favoriteId);
        QCOMPARE(profile.favorites().first().title, QString::fromUtf8("Моя закладка 日本語"));
        QCOMPARE(profile.favorites().first().position, 1.1);
        QVERIFY(profile.recentFiles().contains(media + ".previous"));
        QVERIFY(window.close());
      }
      profile.settings.sync();
      QCOMPARE(profile.settings.status(), QSettings::NoError);
    }
  }
};
int main(int argc, char **argv) {
  // Helper modes use QSettings itself, including QVariant/ByteArray/list values.
  // Raw preferences remain in private test directories; reports contain hashes.
  if (argc >= 3 && QString::fromLocal8Bit(argv[1]).startsWith("--settings-")) {
    QCoreApplication app(argc, argv);
    const auto mode = app.arguments()[1], path = app.arguments()[2];
    QSettings settings(path, QSettings::IniFormat);
    if (mode == "--settings-prepare" || mode == "--settings-seed") {
      if (!path.contains("foxicmp-profiles-")) return 3;
      if (mode == "--settings-seed") seed(settings, app.arguments().value(3) == "legacy");
      guard(settings);
      settings.setValue("probe/opaque", QByteArray("unknown\0retained\xff",17));
      settings.sync();
      return settings.status() == QSettings::NoError ? 0 : 4;
    }
    if (mode != "--settings-snapshot") return 2;
    QJsonObject result;
    for (const auto &key : settings.allKeys()) {
      QByteArray bytes; QDataStream stream(&bytes, QIODevice::WriteOnly);
      stream.setVersion(QDataStream::Qt_6_0); stream << settings.value(key);
      result[key] = QString::fromLatin1(QCryptographicHash::hash(bytes, QCryptographicHash::Sha256).toHex());
    }
    const auto bytes = QJsonDocument(result).toJson(QJsonDocument::Compact);
    std::fwrite(bytes.constData(), 1, size_t(bytes.size()), stdout);
    return settings.status() == QSettings::NoError ? 0 : 4;
  }
  QApplication app(argc, argv); Q_INIT_RESOURCE(resources);
  ProfilePreservationTest test; return QTest::qExec(&test, argc, argv);
}
#include "profilepreservation_test.moc"
