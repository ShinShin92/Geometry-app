"""Windows-specific window helpers.

These helpers use Win32 APIs through ctypes so window actions affect the real
desktop window (not internal Kivy widgets).
"""

from __future__ import annotations

import sys

IS_WINDOWS = sys.platform.startswith("win")


def _get_hwnd() -> int:
    if not IS_WINDOWS:
        return 0
    try:
        from kivy.core.window import Window

        info = Window.get_window_info()
        hwnd = getattr(info, "window", 0)
        return int(hwnd) if hwnd else 0
    except Exception:
        return 0


if IS_WINDOWS:
    import ctypes
    from ctypes import wintypes

    _user32 = ctypes.windll.user32

    SW_MINIMIZE = 6
    SW_MAXIMIZE = 3
    SW_RESTORE = 9

    WM_NCLBUTTONDOWN = 0x00A1
    WM_SYSCOMMAND = 0x0112

    HTCAPTION = 2
    HTLEFT = 10
    HTRIGHT = 11
    HTTOP = 12
    HTTOPLEFT = 13
    HTTOPRIGHT = 14
    HTBOTTOM = 15
    HTBOTTOMLEFT = 16
    HTBOTTOMRIGHT = 17

    SC_RESTORE = 0xF120
    SC_MINIMIZE = 0xF020
    SC_MAXIMIZE = 0xF030
    SC_CLOSE = 0xF060

    GWL_STYLE = -16
    WS_THICKFRAME = 0x00040000
    WS_MAXIMIZEBOX = 0x00010000
    WS_MINIMIZEBOX = 0x00020000
    WS_SYSMENU = 0x00080000

    SWP_NOMOVE = 0x0002
    SWP_NOSIZE = 0x0001
    SWP_NOZORDER = 0x0004
    SWP_FRAMECHANGED = 0x0020
    SWP_SHOWWINDOW = 0x0040

    HWND_TOPMOST = -1
    HWND_NOTOPMOST = -2

    try:
        LONG_PTR = wintypes.LPARAM
        _user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        _user32.ShowWindow.restype = wintypes.BOOL
        _user32.IsZoomed.argtypes = [wintypes.HWND]
        _user32.IsZoomed.restype = wintypes.BOOL
        _user32.IsIconic.argtypes = [wintypes.HWND]
        _user32.IsIconic.restype = wintypes.BOOL
        _user32.ReleaseCapture.argtypes = []
        _user32.ReleaseCapture.restype = wintypes.BOOL
        _user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, LONG_PTR]
        _user32.SendMessageW.restype = LONG_PTR
        _user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, LONG_PTR]
        _user32.PostMessageW.restype = wintypes.BOOL
        _user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
        _user32.GetWindowLongW.restype = ctypes.c_long
        _user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
        _user32.SetWindowLongW.restype = ctypes.c_long
        _user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
        _user32.SetWindowPos.restype = wintypes.BOOL
    except Exception:
        pass


def is_windows() -> bool:
    return IS_WINDOWS


def get_hwnd() -> int:
    return _get_hwnd()


def is_maximized() -> bool:
    if not IS_WINDOWS:
        return False
    hwnd = _get_hwnd()
    if not hwnd:
        return False
    try:
        return bool(_user32.IsZoomed(hwnd))
    except Exception:
        return False


def is_minimized() -> bool:
    if not IS_WINDOWS:
        return False
    hwnd = _get_hwnd()
    if not hwnd:
        return False
    try:
        return bool(_user32.IsIconic(hwnd))
    except Exception:
        return False


def minimize_window() -> bool:
    if not IS_WINDOWS:
        return False
    hwnd = _get_hwnd()
    if not hwnd:
        return False
    ok = False
    try:
        ok = bool(_user32.ShowWindow(hwnd, SW_MINIMIZE))
    except Exception:
        ok = False
    if not ok:
        try:
            ok = bool(_user32.PostMessageW(hwnd, WM_SYSCOMMAND, SC_MINIMIZE, 0))
        except Exception:
            ok = False
    return ok


def maximize_window() -> bool:
    if not IS_WINDOWS:
        return False
    hwnd = _get_hwnd()
    if not hwnd:
        return False
    ok = False
    try:
        ok = bool(_user32.ShowWindow(hwnd, SW_MAXIMIZE))
    except Exception:
        ok = False
    if not is_maximized():
        try:
            ok = bool(_user32.PostMessageW(hwnd, WM_SYSCOMMAND, SC_MAXIMIZE, 0)) or ok
        except Exception:
            pass
    return bool(is_maximized()) or ok


def restore_window() -> bool:
    if not IS_WINDOWS:
        return False
    hwnd = _get_hwnd()
    if not hwnd:
        return False
    ok = False
    try:
        ok = bool(_user32.ShowWindow(hwnd, SW_RESTORE))
    except Exception:
        ok = False
    if is_maximized():
        try:
            ok = bool(_user32.PostMessageW(hwnd, WM_SYSCOMMAND, SC_RESTORE, 0)) or ok
        except Exception:
            pass
    return (not is_maximized()) or ok


def toggle_maximize_restore() -> bool:
    """Toggle actual Win32 maximize/restore state."""
    if not IS_WINDOWS:
        return False
    if is_maximized():
        return restore_window()
    return maximize_window()


def close_window() -> bool:
    if not IS_WINDOWS:
        return False
    hwnd = _get_hwnd()
    if not hwnd:
        return False
    try:
        return bool(_user32.PostMessageW(hwnd, WM_SYSCOMMAND, SC_CLOSE, 0))
    except Exception:
        return False


def focus_window() -> bool:
    """Bring the real window to the foreground so the first click lands.

    Windows may otherwise consume the first click on an inactive window as an
    activation click, which made the custom title-bar buttons feel dead.
    """
    if not IS_WINDOWS:
        return False
    hwnd = _get_hwnd()
    if not hwnd:
        return False
    try:
        if _user32.IsIconic(hwnd):
            _user32.ShowWindow(hwnd, SW_RESTORE)
        flags = SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW
        _user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, flags)
        _user32.SetForegroundWindow(hwnd)
        _user32.SetWindowPos(hwnd, HWND_NOTOPMOST, 0, 0, 0, 0, flags)
        try:
            _user32.SetFocus(hwnd)
        except Exception:
            pass
        return True
    except Exception:
        return False


def begin_native_drag() -> bool:
    """Start a native Windows caption drag for the actual window."""
    if not IS_WINDOWS:
        return False
    hwnd = _get_hwnd()
    if not hwnd:
        return False
    try:
        _user32.ReleaseCapture()
        _user32.SendMessageW(hwnd, WM_NCLBUTTONDOWN, HTCAPTION, 0)
        return True
    except Exception:
        return False


def begin_native_resize(hit_code: int) -> bool:
    """Start a native resize for the actual window using a WM_NCHITTEST code."""
    if not IS_WINDOWS:
        return False
    hwnd = _get_hwnd()
    if not hwnd:
        return False
    try:
        _user32.ReleaseCapture()
        _user32.SendMessageW(hwnd, WM_NCLBUTTONDOWN, int(hit_code), 0)
        return True
    except Exception:
        return False


def resize_hit_test(local_x: float, local_y: float, width: float, height: float, border: int = 6) -> int | None:
    """Return a Win32 hit-test code for a borderless resize edge, or None."""
    if not IS_WINDOWS:
        return None
    left = local_x <= border
    right = local_x >= width - border
    bottom = local_y <= border
    top = local_y >= height - border
    if top and left:
        return HTTOPLEFT
    if top and right:
        return HTTOPRIGHT
    if bottom and left:
        return HTBOTTOMLEFT
    if bottom and right:
        return HTBOTTOMRIGHT
    if left:
        return HTLEFT
    if right:
        return HTRIGHT
    if top:
        return HTTOP
    if bottom:
        return HTBOTTOM
    return None


def ensure_taskbar_styles() -> None:
    """Ensure a borderless window keeps taskbar/min-max/resize behavior."""
    if not IS_WINDOWS:
        return
    hwnd = _get_hwnd()
    if not hwnd:
        return
    try:
        style = _user32.GetWindowLongW(hwnd, GWL_STYLE)
        style |= WS_SYSMENU | WS_MINIMIZEBOX | WS_MAXIMIZEBOX | WS_THICKFRAME
        _user32.SetWindowLongW(hwnd, GWL_STYLE, style)
        _user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_FRAMECHANGED)
    except Exception:
        pass
