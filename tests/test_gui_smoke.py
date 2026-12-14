"""Real window smoke test.

This is skipped by default because it opens a desktop window. Run it with:

    GEOMETRY_GUI_TESTS=1 python -m pytest tests/test_gui_smoke.py -q
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
GUI_ENABLED = os.environ.get("GEOMETRY_GUI_TESTS") == "1"

SCRIPT = r"""
import os
import sys
os.environ.setdefault("KIVY_NO_ARGS", "1")
from kivy.config import Config

Config.set("graphics", "width", "1280")
Config.set("graphics", "height", "800")
Config.set("graphics", "minimum_width", "1024")
Config.set("graphics", "minimum_height", "640")
Config.set("graphics", "multisamples", "0")

from kivy.clock import Clock
from kivy.core.window import Window
from geometry_app.app import GeometryApp
from geometry_app.core.vector import Vec2

app = GeometryApp()
result = {}


class FakeTouch:
    def __init__(self, x, y, button="left", scroll=False):
        self.x = x
        self.y = y
        self.pos = (x, y)
        self.button = button
        self.is_mouse_scrolling = scroll
        self.grab_current = None

    def grab(self, widget):
        self.grab_current = widget

    def ungrab(self, widget):
        if self.grab_current is widget:
            self.grab_current = None


def touch_for(canvas, world):
    local = canvas.viewport.world_to_screen(Vec2(*world), canvas.size)
    # ``Widget.to_window`` is identity for normal (absolute-coordinate) widgets,
    # so add the canvas origin explicitly to get window coordinates.
    window = (canvas.x + local[0], canvas.y + local[1])
    return FakeTouch(*window)


def click(canvas, world):
    touch = touch_for(canvas, world)
    canvas.on_touch_down(touch)
    canvas.on_touch_up(touch)


def run_checks(_dt):
    try:
        canvas = app.ui.canvas_widget
        result["canvas_size"] = tuple(round(v) for v in canvas.size)
        assert canvas.width > 500 and canvas.height > 400, result["canvas_size"]

        # The Inspector must be gone from the real widget tree, not just hidden.
        assert not hasattr(app.ui, "inspector"), "Inspector widget still exists"
        assert not hasattr(app.ui.toolbar, "inspector_button"), "Inspector toggle still exists"
        result["inspector_removed"] = True

        # The three custom window controls must exist on Windows.
        controls = getattr(app.ui.toolbar, "_window_controls", [])
        if os.name == "nt":
            assert len(controls) == 3, controls
        result["window_controls"] = len(controls)

        # Middle/right drags must never create Kivy's red multitouch dot.
        from kivy.base import EventLoop
        from kivy.input.providers.mouse import MouseMotionEventProvider

        mouse_providers = [
            p for p in EventLoop.input_providers if isinstance(p, MouseMotionEventProvider)
        ]
        assert mouse_providers, "no mouse provider running"
        assert all(p.disable_multitouch for p in mouse_providers), "multitouch emulation is on"
        result["multitouch_disabled"] = True

        app.agent_submit("point A 2 2; point B 6 2; segment A B; circle A 1.5")
        result["objects"] = sorted(o.name for o in app.state.document.all())
        assert "seg1" in result["objects"]

        app.select_tool("point")
        click(canvas, (0, 0))
        result["click_point"] = app.state.document.point_near(Vec2(0, 0), 1e-6) is not None
        assert result["click_point"]

        app.select_tool("select")
        touch = touch_for(canvas, (2, 2))
        canvas.on_touch_down(touch)
        target = touch_for(canvas, (3, 3))
        touch.x, touch.y, touch.pos = target.x, target.y, target.pos
        canvas.on_touch_move(touch)
        canvas.on_touch_up(touch)
        result["moved"] = app.state.document.get("A").pos == Vec2(3, 3)
        assert result["moved"]

        app.undo()
        result["undo"] = app.state.document.get("A").pos == Vec2(2, 2)
        assert result["undo"]

        before = app.state.viewport.scale
        wheel = touch_for(canvas, (0, 0))
        wheel.button = "scrollup"
        wheel.is_mouse_scrolling = True
        canvas.on_touch_down(wheel)
        result["zoom"] = app.state.viewport.scale > before
        assert result["zoom"]

        app.show_help()
        result["help"] = True
        for child in list(Window.children):
            pass
        result["status"] = app.ui.status.coords_label.text
        result["ok"] = True
    except Exception:
        import traceback
        result["error"] = traceback.format_exc()
    finally:
        Clock.schedule_once(lambda _dt2: app.stop(), 0.2)


Clock.schedule_once(run_checks, 1.4)
app.run()
print("GUI_RESULT", result)
if not result.get("ok"):
    raise SystemExit(1)
print("GUI_OK")
"""


@pytest.mark.skipif(not GUI_ENABLED, reason="set GEOMETRY_GUI_TESTS=1 to open a real window")
def test_real_window_smoke():
    env = os.environ.copy()
    env["KIVY_NO_ARGS"] = "1"
    env["PYTHONPATH"] = str(PROJECT_ROOT)
    completed = subprocess.run(
        [sys.executable, "-c", SCRIPT],
        cwd=str(PROJECT_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    output = (completed.stdout or "") + (completed.stderr or "")
    if completed.returncode != 0 and any(
        marker in output
        for marker in ("Unable to create", "No window", "Window provider", "No available window")
    ):
        pytest.skip("Desktop window is unavailable in this environment")
    assert completed.returncode == 0, output[-4000:]
    assert "GUI_OK" in completed.stdout, output[-4000:]
