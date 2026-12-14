"""Canvas interaction tests (no real Kivy window required).

Exercises the actual GeometryCanvas input handler methods on a lightweight fake
canvas object (no Kivy Window needed).
"""

from __future__ import annotations

import os
from types import SimpleNamespace

os.environ.setdefault("KIVY_NO_ARGS", "1")

from geometry_app.core.vector import Vec2  # noqa: E402
from geometry_app.ui.canvas import GeometryCanvas  # noqa: E402


class FakeTouch:
    def __init__(self, x, y, button="left", scroll=False, uid="t1"):
        self.x = x
        self.y = y
        self.pos = (x, y)
        self.button = button
        self.is_mouse_scrolling = scroll
        self.grab_current = None
        self.uid = uid
        self.time_start = 0
        self.is_double_tap = False
        self.profile = []

    def grab(self, widget):
        self.grab_current = widget

    def ungrab(self, widget):
        if self.grab_current is widget:
            self.grab_current = None


class DummyStatus:
    def __init__(self):
        self.hint_label = SimpleNamespace(text="")


class DummyUI:
    def __init__(self):
        self.status = DummyStatus()


class DummyApp:
    def __init__(self):
        from geometry_app.state import AppState

        self.state = AppState()
        self.shift_down = False
        self.cursor_in_canvas = False
        self.ui = DummyUI()
        self.messages = []

    def set_status_message(self, text: str) -> None:
        self.messages.append(("status", text))

    def notify(self, text: str, error: bool = False) -> None:
        self.messages.append(("notify", text, error))

    def on_cursor(self, world: Vec2) -> None:
        self.cursor_in_canvas = True
        self.state.cursor_world = world

    def on_cursor_leave(self) -> None:
        self.cursor_in_canvas = False

    def update_status(self) -> None:
        pass

    def after_change(self, message: str = "") -> None:
        if message:
            self.set_status_message(message)

    def push_undo(self) -> None:
        self.state.push_undo()

    def selection_changed(self) -> None:
        pass


class FakeCanvas:
    """Minimal canvas stand-in using the real GeometryCanvas handler methods."""

    # Bind methods from GeometryCanvas
    _button = staticmethod(GeometryCanvas._button)
    _is_scroll = GeometryCanvas._is_scroll
    _scroll_factor = GeometryCanvas._scroll_factor
    _update_hover = GeometryCanvas._update_hover
    cancel_active_tool = GeometryCanvas.cancel_active_tool
    on_touch_down = GeometryCanvas.on_touch_down
    on_touch_move = GeometryCanvas.on_touch_move
    on_touch_up = GeometryCanvas.on_touch_up
    local_from_touch = GeometryCanvas.local_from_touch
    world_from_local = GeometryCanvas.world_from_local
    snap_world = GeometryCanvas.snap_world
    set_tool = GeometryCanvas.set_tool
    refresh_tool = GeometryCanvas.refresh_tool

    def __init__(self):
        self.app = DummyApp()
        from geometry_app.tools import build_tools

        self.tools = build_tools(self)
        self.active_tool = self.tools["select"]
        self.active_tool.on_activate()
        self.hover_world = Vec2()
        self.hover_valid = False
        self.hover_object = None
        self._pressed = False
        self._panning = False
        self._pan_last = (0.0, 0.0)
        self._redraw_pending = False
        self.pos = (100, 50)
        self.size = (800, 600)
        self.width = 800
        self.height = 600
        self.x = 100
        self.y = 50

    @property
    def state(self):
        return self.app.state

    @property
    def viewport(self):
        return self.app.state.viewport

    @property
    def document(self):
        return self.app.state.document

    def to_widget(self, x, y, relative=False):
        # Matches Kivy 2.3: translation is opt-in via ``relative=True``.
        if relative:
            return (x - self.x, y - self.y)
        return (x, y)

    def to_window(self, x, y, relative=False):
        return (x + self.x, y + self.y)

    def collide_point(self, x, y):
        return self.x <= x <= self.x + self.width and self.y <= y <= self.y + self.height

    def request_redraw(self):
        pass

    def redraw(self):
        pass


def _make_canvas():
    return FakeCanvas(), FakeCanvas.__dict__  # dummy second


def _make():
    c = FakeCanvas()
    return c, c.app


def _touch_at_world(canvas: FakeCanvas, world: Vec2, **kwargs) -> FakeTouch:
    local = canvas.viewport.world_to_screen(world, canvas.size)
    win = canvas.to_window(*local)
    return FakeTouch(win[0], win[1], **kwargs)


def test_right_click_does_not_create_point():
    canvas, app = _make()
    canvas.set_tool("point")
    touch = _touch_at_world(canvas, Vec2(0, 0), button="right")

    handled = canvas.on_touch_down(touch)
    canvas.on_touch_up(touch)

    assert handled is True
    assert len(app.state.document.all()) == 0
    assert canvas._pressed is False
    assert canvas._panning is False


def test_left_click_creates_point():
    canvas, app = _make()
    canvas.set_tool("point")
    touch = _touch_at_world(canvas, Vec2(1, 2), button="left")

    assert canvas.on_touch_down(touch) is True
    canvas.on_touch_up(touch)

    pts = [o for o in app.state.document.all() if o.kind == "point"]
    assert len(pts) == 1
    assert pts[0].pos.is_close(Vec2(1, 2))


def test_middle_drag_pans_canvas():
    canvas, app = _make()
    canvas.set_tool("point")  # even with a drawing tool active, middle drag pans
    start_world = Vec2(0, 0)
    t = _touch_at_world(canvas, start_world, button="middle")
    before = (canvas.viewport.center.x, canvas.viewport.center.y)

    assert canvas.on_touch_down(t) is True
    # move by +80,+40 pixels in window coords
    t2 = FakeTouch(t.x + 80, t.y + 40, button="middle")
    t2.grab_current = canvas
    canvas.on_touch_move(t2)
    after = (canvas.viewport.center.x, canvas.viewport.center.y)
    canvas.on_touch_up(t2)

    assert after != before
    # Dragging view right/up should move world center left/down.
    assert after[0] < before[0]
    assert after[1] < before[1]
    # No geometry created by panning.
    assert len(app.state.document.all()) == 0


def test_scroll_zooms_toward_cursor_anchor():
    canvas, app = _make()
    # Use a point away from center so anchor matters.
    local_anchor = (canvas.width * 0.7, canvas.height * 0.35)
    world_before = canvas.viewport.screen_to_world(local_anchor[0], local_anchor[1], canvas.size)
    touch = FakeTouch(
        canvas.to_window(*local_anchor)[0],
        canvas.to_window(*local_anchor)[1],
        button="scrollup",
        scroll=True,
    )

    before_scale = canvas.viewport.scale
    handled = canvas.on_touch_down(touch)
    after_scale = canvas.viewport.scale
    world_after = canvas.viewport.screen_to_world(local_anchor[0], local_anchor[1], canvas.size)

    assert handled is True
    assert after_scale > before_scale
    # World point under cursor stays stationary.
    assert (world_before - world_after).length < 1e-6


def test_zoom_and_pan_keep_screen_world_conversion_consistent():
    canvas, _app = _make()
    local = (321.0, 222.0)

    # Roundtrip before changes.
    world = canvas.viewport.screen_to_world(local[0], local[1], canvas.size)
    sx, sy = canvas.viewport.world_to_screen(world, canvas.size)
    assert abs(sx - local[0]) < 1e-6
    assert abs(sy - local[1]) < 1e-6

    # Zoom in/out around different anchors and pan; conversion must remain consistent.
    canvas.viewport.zoom_at(1.12, (100, 100), canvas.size)
    canvas.viewport.pan_pixels(80, -40)
    canvas.viewport.zoom_at(1.0 / 1.12, (400, 500), canvas.size)
    canvas.viewport.pan_pixels(-30, 25)

    world2 = canvas.viewport.screen_to_world(local[0], local[1], canvas.size)
    sx2, sy2 = canvas.viewport.world_to_screen(world2, canvas.size)
    assert abs(sx2 - local[0]) < 1e-6
    assert abs(sy2 - local[1]) < 1e-6


def test_existing_selection_drag_still_works():
    canvas, app = _make()
    canvas.set_tool("point")
    t = _touch_at_world(canvas, Vec2(0, 0), button="left")
    canvas.on_touch_down(t)
    canvas.on_touch_up(t)
    point = [o for o in app.state.document.all() if o.kind == "point"][0]

    canvas.set_tool("select")
    down = _touch_at_world(canvas, Vec2(0, 0), button="left")
    assert canvas.on_touch_down(down) is True
    move = _touch_at_world(canvas, Vec2(1, 1), button="left")
    move.grab_current = canvas
    canvas.on_touch_move(move)
    canvas.on_touch_up(move)

    moved = app.state.document.get(point.name)
    assert moved.pos.is_close(Vec2(1, 1))
