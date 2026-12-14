"""Unit tests for Windows platform helpers (no Kivy window required)."""

from __future__ import annotations

import sys

import pytest

from geometry_app import platform_win


def test_resize_hit_test_edges():
    # 100x100 window, border=6
    w, h, b = 100, 100, 6
    assert platform_win.resize_hit_test(3, 50, w, h, b) == platform_win.HTLEFT if platform_win.IS_WINDOWS else platform_win.resize_hit_test(3, 50, w, h, b) is None
    # More explicit checks per platform
    if not platform_win.IS_WINDOWS:
        assert platform_win.resize_hit_test(50, 50, w, h, b) is None
        return
    assert platform_win.resize_hit_test(3, 50, w, h, b) == platform_win.HTLEFT
    assert platform_win.resize_hit_test(97, 50, w, h, b) == platform_win.HTRIGHT
    assert platform_win.resize_hit_test(50, 97, w, h, b) == platform_win.HTTOP
    assert platform_win.resize_hit_test(50, 3, w, h, b) == platform_win.HTBOTTOM
    assert platform_win.resize_hit_test(2, 98, w, h, b) == platform_win.HTTOPLEFT
    assert platform_win.resize_hit_test(98, 98, w, h, b) == platform_win.HTTOPRIGHT
    assert platform_win.resize_hit_test(2, 2, w, h, b) == platform_win.HTBOTTOMLEFT
    assert platform_win.resize_hit_test(98, 2, w, h, b) == platform_win.HTBOTTOMRIGHT
    assert platform_win.resize_hit_test(50, 50, w, h, b) is None


def test_resize_hit_test_none_inside():
    if not platform_win.IS_WINDOWS:
        pytest.skip("Windows-only constants")
    assert platform_win.resize_hit_test(20, 20, 200, 200, 6) is None


def test_public_api_exists():
    # These should exist on all platforms (no-ops off Windows).
    for name in [
        "is_windows",
        "get_hwnd",
        "is_maximized",
        "is_minimized",
        "minimize_window",
        "maximize_window",
        "restore_window",
        "toggle_maximize_restore",
        "close_window",
        "focus_window",
        "begin_native_drag",
        "begin_native_resize",
        "ensure_taskbar_styles",
        "resize_hit_test",
    ]:
        assert hasattr(platform_win, name)


def test_window_controls_return_bool():
    # On non-Windows these should be safe no-ops returning False.
    if platform_win.IS_WINDOWS:
        # We can't force real window state here, but the functions must return bools.
        assert isinstance(platform_win.is_windows(), bool)
    else:
        assert platform_win.minimize_window() is False
        assert platform_win.maximize_window() is False
        assert platform_win.restore_window() is False
        assert platform_win.toggle_maximize_restore() is False
        assert platform_win.close_window() is False
        assert platform_win.focus_window() is False
