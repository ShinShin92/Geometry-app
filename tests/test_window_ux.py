"""Regression tests for the window UX fixes.

Covers the permanent Inspector removal, the exact coordinate space used for
custom title-bar hit testing, the runtime multitouch-dot disable, and the
window-control callbacks reaching the real Win32 helpers.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_inspector_module_and_callbacks_are_gone():
    sys.modules.pop("geometry_app.ui.inspector", None)
    assert importlib.util.find_spec("geometry_app.ui.inspector") is None
    assert not (PROJECT_ROOT / "geometry_app" / "ui" / "inspector.py").exists()

    from geometry_app.app import GeometryApp
    from geometry_app.state import AppState

    assert not hasattr(GeometryApp, "toggle_inspector")
    assert "inspector_visible" not in AppState().settings


def test_entry_points_disable_multitouch_before_app_import():
    expected = 'Config.set("input", "mouse", "mouse,disable_multitouch")'
    for relative in ("main.py", "geometry_app/__main__.py"):
        text = (PROJECT_ROOT / relative).read_text(encoding="utf-8")
        assert expected in text, relative
        assert text.index(expected) < text.index("from geometry_app.app import"), relative


def test_disable_multitouch_emulation_forces_live_provider(monkeypatch):
    from kivy.base import EventLoop
    from kivy.input.providers.mouse import MouseMotionEventProvider

    from geometry_app.app import GeometryApp

    provider = object.__new__(MouseMotionEventProvider)
    provider.disable_multitouch = False

    cleared = []

    class FakeTouch:
        def clear_graphics(self, _win):
            cleared.append(True)

    provider.touches = {"mouse1": FakeTouch()}

    monkeypatch.setattr(EventLoop, "input_providers", [provider], raising=False)
    GeometryApp._disable_multitouch_emulation(None)

    assert provider.disable_multitouch is True
    assert cleared == [True]


class _FakeButton:
    def __init__(self, x: float, y: float, width: float = 46, height: float = 56):
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    def to_widget(self, x, y, relative=False):
        # Matches Kivy: without ``relative=True`` no translation is applied.
        if relative:
            return (x - self.x, y - self.y)
        return (x, y)


class _FakeToolbar:
    def __init__(self):
        self._window_controls = [_FakeButton(100, 500), _FakeButton(146, 500), _FakeButton(192, 500)]


def test_control_hit_test_uses_window_coordinates():
    from geometry_app.ui.toolbar import Toolbar

    toolbar = _FakeToolbar()
    toolbar.control_at_window = lambda pos: Toolbar.control_at_window(toolbar, pos)
    assert Toolbar.control_at_window(toolbar, (110, 510)) is toolbar._window_controls[0]
    assert Toolbar.control_at_window(toolbar, (160, 510)) is toolbar._window_controls[1]
    assert Toolbar.control_at_window(toolbar, (205, 545)) is toolbar._window_controls[2]
    assert Toolbar.control_at_window(toolbar, (50, 510)) is None
    assert Toolbar.is_window_control_area(toolbar, (160, 510)) is True
    assert Toolbar.is_window_control_area(toolbar, (50, 510)) is False


def test_window_controls_reach_win32_helpers(monkeypatch):
    from geometry_app import platform_win
    from geometry_app.app import GeometryApp

    calls: list[str] = []
    monkeypatch.setattr(platform_win, "is_windows", lambda: True)
    monkeypatch.setattr(platform_win, "minimize_window", lambda: calls.append("minimize") or True)
    monkeypatch.setattr(platform_win, "toggle_maximize_restore", lambda: calls.append("maximize") or True)
    monkeypatch.setattr(platform_win, "close_window", lambda: calls.append("close") or True)
    monkeypatch.setattr("geometry_app.app.Clock.schedule_once", lambda callback, delay=0: callback(delay))

    class FakeApp:
        ui = None

        def stop(self):
            calls.append("stop")

    app = FakeApp()
    GeometryApp.minimize_window(app)
    GeometryApp.toggle_maximize_window(app)
    GeometryApp.close_window(app)

    assert calls[:3] == ["minimize", "maximize", "close"]
    assert "stop" in calls
