#include "window.h"
#include <QApplication>
#include <QCursor>
#include <QSocketNotifier>

#ifdef Q_OS_WIN
#include "../../shared/windowswheelobserver.h"
#elif defined(Q_OS_LINUX)
// Xlib also calls its integer window handle Window.
#define Window X11Window
#include <X11/extensions/XInput2.h>
#undef Window

namespace {
class X11WheelMonitor final : public QObject {
public:
  ~X11WheelMonitor() override {
    if (display) XCloseDisplay(display);
  }

  bool start(std::function<void(int, Qt::KeyboardModifiers)> wheel) {
    display = XOpenDisplay(nullptr);
    if (!display) return false;
    int event, error, major = 2, minor = 1;
    if (!XQueryExtension(display, "XInputExtension", &opcode, &event, &error) ||
        XIQueryVersion(display, &major, &minor) != Success || major < 2)
      return false;

    unsigned char bytes[XIMaskLen(XI_RawButtonPress)] = {};
    XISetMask(bytes, XI_RawButtonPress);
    XIEventMask mask{XIAllMasterDevices, sizeof(bytes), bytes};
    for (int i = 0; i < ScreenCount(display); ++i) {
      if (XISelectEvents(display, RootWindow(display, i), &mask, 1) != Success)
        return false;
    }
    XFlush(display);
    auto *notifier = new QSocketNotifier(ConnectionNumber(display), QSocketNotifier::Read, this);
    connect(notifier, &QSocketNotifier::activated, this, [this, wheel] {
      while (XPending(display)) {
        XEvent event;
        XNextEvent(display, &event);
        if (event.type != GenericEvent || event.xcookie.extension != opcode ||
            event.xcookie.evtype != XI_RawButtonPress || !XGetEventData(display, &event.xcookie))
          continue;
        const int button = static_cast<const XIRawEvent *>(event.xcookie.data)->detail;
        XFreeEventData(display, &event.xcookie);
        if (button == 4 || button == 5) wheel(button == 4 ? 120 : -120, modifiers());
      }
    });
    return true;
  }

private:
  Qt::KeyboardModifiers modifiers() const {
    X11Window root, child;
    int rootX, rootY, windowX, windowY;
    unsigned int state = 0;
    for (int i = 0; i < ScreenCount(display); ++i) {
      if (XQueryPointer(display, RootWindow(display, i), &root, &child,
                        &rootX, &rootY, &windowX, &windowY, &state)) break;
    }
    Qt::KeyboardModifiers result;
    if (state & ShiftMask) result |= Qt::ShiftModifier;
    if (state & ControlMask) result |= Qt::ControlModifier;
    return result;
  }

  Display *display = nullptr;
  int opcode = 0;
};
} // namespace
#endif

void Window::configureOutsideWheel() {
  delete outsideWheelMonitor;
  outsideWheelMonitor = nullptr;
  if (QApplication::activeWindow() != this || !isVisible() || isMinimized()) return;

#ifdef Q_OS_WIN
  struct Monitor final : QObject { foxicmp::WindowsWheelObserver wheel; };
  auto monitor = std::make_unique<Monitor>();
  if (monitor->wheel.start(reinterpret_cast<HWND>(internalWinId())))
    outsideWheelMonitor = monitor.release();
#elif defined(Q_OS_LINUX)
  if (QApplication::platformName() != "xcb") return;
  auto monitor = std::make_unique<X11WheelMonitor>();
  if (monitor->start([this](int delta, Qt::KeyboardModifiers modifiers) {
        if (!frameGeometry().contains(QCursor::pos())) outsideWheel(delta, modifiers);
      }))
    outsideWheelMonitor = monitor.release();
#endif
}
