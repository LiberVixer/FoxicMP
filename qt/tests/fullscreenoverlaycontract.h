#pragma once

#include "player.h"
#include "window.h"
#include <QtTest>
#include <QtWidgets>

inline void verifyFullscreenOverlay(Window &window, const QStringList &files) {
  auto *player = window.findChild<Player *>();
  auto *bar = window.findChild<QWidget *>("controls");
  auto *panel = window.findChild<QWidget *>("bottomPanel");
  QVERIFY(panel);
  QTRY_COMPARE(player->size(), window.centralWidget()->size());
  const auto videoRect = player->geometry();
  QVERIFY(!bar->isVisible());
  QVERIFY(panel->height() > 0);
  QCOMPARE(panel->geometry().bottom(), videoRect.bottom());
  const auto *opacity = qobject_cast<QGraphicsOpacityEffect *>(panel->graphicsEffect());
  QVERIFY(opacity && opacity->isEnabled());
  QCOMPARE(opacity->opacity(), 0.9);
  const auto edge = player->mapFrom(window.centralWidget(), panel->geometry().topLeft());
  const auto movePointer = [player](const QPoint &pos) {
    QCursor::setPos(player->mapToGlobal(pos));
  };
  movePointer(QPoint(40, 40));
  QTRY_VERIFY(!bar->isVisible());
  // Exercise the native pointer away from the fractional HiDPI edge.
  movePointer(edge + QPoint(40, -4));
  QTest::qWait(200);
  QVERIFY(!panel->geometry().contains(window.centralWidget()->mapFromGlobal(QCursor::pos())));
  QVERIFY(!bar->isVisible());
  movePointer(edge + QPoint(40, 4));
  QTRY_VERIFY(panel->geometry().contains(window.centralWidget()->mapFromGlobal(QCursor::pos())));
  QTRY_VERIFY_WITH_TIMEOUT(bar->isVisible(), 12000);
  QTest::qWait(200);
  QVERIFY(bar->isVisible());
  QCOMPARE(player->geometry(), videoRect);
  movePointer(QPoint(40, 40));
  QTRY_VERIFY(!bar->isVisible());
  QCOMPARE(player->geometry(), videoRect);

  // Test the exact logical edge independently of native cursor rounding.
  const auto moveAtEdge = [player, edge](int offset) {
    const QPoint local = edge + QPoint(40, offset);
    QMouseEvent move(QEvent::MouseMove, local, player->mapToGlobal(local),
                     Qt::NoButton, Qt::NoButton, Qt::NoModifier);
    QApplication::sendEvent(player, &move);
  };
  moveAtEdge(-1);
  QVERIFY(!bar->isVisible());
  moveAtEdge(0);
  QVERIFY(bar->isVisible());
  moveAtEdge(-1);
  QVERIFY(!bar->isVisible());

  class ShowObserver : public QObject {
  public:
    int shows = 0;
    bool eventFilter(QObject *, QEvent *event) override {
      shows += event->type() == QEvent::Show;
      return false;
    }
  } observer;
  panel->installEventFilter(&observer);
  QSignalSpy loaded(player, &Player::loaded);
  window.openFiles(files);
  QTRY_COMPARE(loaded.size(), 1);
  auto *next = window.findChild<QAction *>("action_next");
  QVERIFY(next);
  next->trigger();
  QTRY_COMPARE(loaded.size(), 2);
  QVERIFY(window.isFullScreen());
  QVERIFY(!bar->isVisible());
  QCOMPARE(observer.shows, 0);
  QCOMPARE(player->geometry(), videoRect);
}
