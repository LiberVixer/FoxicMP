#pragma once

#include <windows.h>

namespace foxicmp {

// Deliver wheel input outside the foreground player without changing Windows'
// routing to the window under the pointer. The UI handles the posted message.
class WindowsWheelObserver {
public:
    static constexpr UINT Message = WM_APP + 189;

    ~WindowsWheelObserver() { stop(); }
    WindowsWheelObserver() = default;
    WindowsWheelObserver(const WindowsWheelObserver&) = delete;
    WindowsWheelObserver& operator=(const WindowsWheelObserver&) = delete;

    bool start(HWND window) {
        stop();
        if (!window || current) return false;
        hook = SetWindowsHookExW(WH_MOUSE_LL, observe, GetModuleHandleW(nullptr), 0);
        if (!hook) return false;
        target = window;
        current = this;
        return true;
    }

    void stop() {
        if (!hook) return;
        UnhookWindowsHookEx(hook);
        current = nullptr;
        hook = nullptr;
        target = nullptr;
    }

    void setFullscreenWindow(HWND window) { fullscreen = window; }

    bool outsideForegroundPlayer(POINT point) const {
        const HWND foreground = GetForegroundWindow();
        if (!hook || !foreground || (foreground != target && foreground != fullscreen)) return false;
        GUITHREADINFO info = { sizeof(info) };
        constexpr DWORD menu = GUI_INMENUMODE | GUI_SYSTEMMENUMODE | GUI_POPUPMENUMODE;
        if (GetGUIThreadInfo(0, &info) && (info.flags & menu)) return false;
        RECT bounds;
        return GetWindowRect(foreground, &bounds) && !PtInRect(&bounds, point);
    }

private:
    static LRESULT CALLBACK observe(int code, WPARAM message, LPARAM data) {
        if (code == HC_ACTION && message == WM_MOUSEWHEEL && current) {
            const auto& wheel = *reinterpret_cast<const MSLLHOOKSTRUCT*>(data);
            if (current->outsideForegroundPlayer(wheel.pt)) {
                WORD flags = 0;
                if (GetAsyncKeyState(VK_CONTROL) < 0) flags |= MK_CONTROL;
                if (GetAsyncKeyState(VK_SHIFT) < 0) flags |= MK_SHIFT;
                if (GetAsyncKeyState(VK_RBUTTON) < 0) flags |= MK_RBUTTON;
                PostMessageW(current->target, Message, MAKEWPARAM(flags, HIWORD(wheel.mouseData)),
                             MAKELPARAM(wheel.pt.x, wheel.pt.y));
            }
        }
        return CallNextHookEx(nullptr, code, message, data);
    }

    inline static thread_local WindowsWheelObserver* current = nullptr;
    HHOOK hook = nullptr;
    HWND target = nullptr;
    HWND fullscreen = nullptr;
};

} // namespace foxicmp
