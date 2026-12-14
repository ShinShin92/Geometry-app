"""The central interactive Cartesian workspace."""

from __future__ import annotations

import math

from kivy.clock import Clock
from kivy.uix.widget import Widget

from geometry_app.core.snapping import snap_to_grid
from geometry_app.core.vector import Vec2
from geometry_app.core.viewport import format_tick, grid_steps
from geometry_app.render.objects import draw_object, label_anchor, label_text
from geometry_app.render.painter import Painter
from geometry_app.tools import build_tools
from geometry_app.ui import theme
from geometry_app.utils import clamp


class GeometryCanvas(Widget):
    """Draws the workspace and routes input to the active tool."""

    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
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
        self._last_cursor_report = None
        self.bind(size=self._on_size, pos=self._on_size)
        Clock.schedule_once(lambda _dt: self.request_redraw(), 0)

    # ------------------------------------------------------------------
    # State helpers
    # ------------------------------------------------------------------
    @property
    def state(self):
        return self.app.state

    @property
    def viewport(self):
        return self.app.state.viewport

    @property
    def document(self):
        return self.app.state.document

    def _on_size(self, *_args) -> None:
        self.request_redraw()

    def set_tool(self, tool_id: str) -> None:
        tool = self.tools.get(tool_id)
        if tool is None or tool is self.active_tool:
            return
        self.active_tool.on_deactivate()
        self.active_tool = tool
        self.active_tool.on_activate()
        self.request_redraw()

    def refresh_tool(self) -> None:
        self.request_redraw()

    def snap_world(self, world: Vec2) -> Vec2:
        tolerance = 9.0 / max(self.viewport.scale, 1e-6)
        if self.state.settings.get("snap_points", True):
            point = self.document.point_near(world, tolerance)
            if point is not None:
                return point.pos
        if self.state.settings.get("snap_grid", True):
            return snap_to_grid(world, float(self.state.settings.get("snap_step", 1.0) or 1.0))
        return world

    def request_redraw(self) -> None:
        if self._redraw_pending:
            return
        self._redraw_pending = True
        Clock.schedule_once(self._redraw_tick, 0)

    def _redraw_tick(self, _dt) -> None:
        self._redraw_pending = False
        self.redraw()

    # ------------------------------------------------------------------
    # Coordinates
    # ------------------------------------------------------------------
    def local_from_touch(self, touch) -> tuple[float, float]:
        # ``to_widget`` only translates when ``relative=True`` in Kivy 2.3.
        # ``touch.pos`` is in window coordinates, so ask for widget-local ones.
        return self.to_widget(touch.x, touch.y, relative=True)

    def world_from_local(self, x: float, y: float) -> Vec2:
        return self.viewport.screen_to_world(x, y, self.size)

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def redraw(self) -> None:
        if self.width <= 1 or self.height <= 1:
            return
        self.canvas.clear()
        painter = Painter(self)
        painter.fill_rect(0, 0, self.width, self.height, theme.rgba(theme.BG))
        self._draw_grid(painter)
        settings = self.state.settings
        if settings.get("axes_visible", True):
            self._draw_axes(painter)
        self._draw_objects(painter)
        self._draw_annotations(painter)
        self.active_tool.draw(painter)
        self._draw_origin(painter)

    def _world_bounds(self) -> tuple[float, float, float, float]:
        low = self.world_from_local(0, 0)
        high = self.world_from_local(self.width, self.height)
        return (low.x, low.y, high.x, high.y)

    def _draw_grid(self, painter: Painter) -> None:
        settings = self.state.settings
        if not settings.get("grid_visible", True):
            return
        viewport = self.viewport
        minor, major = grid_steps(viewport.scale, min_spacing=56.0)
        min_x, min_y, max_x, max_y = self._world_bounds()
        pad_x = (max_x - min_x) * 0.02
        pad_y = (max_y - min_y) * 0.02
        min_x -= pad_x
        max_x += pad_x
        min_y -= pad_y
        max_y += pad_y

        minor_lines: list[list[tuple[float, float]]] = []
        major_lines: list[list[tuple[float, float]]] = []
        if minor * viewport.scale >= 5.0:
            for x, is_major in self._grid_positions(min_x, max_x, minor, major):
                screen_x = viewport.world_to_screen(Vec2(x, 0), self.size)[0]
                target = major_lines if is_major else minor_lines
                target.append([(screen_x, 0), (screen_x, self.height)])
        if minor * viewport.scale >= 5.0:
            for y, is_major in self._grid_positions(min_y, max_y, minor, major):
                screen_y = viewport.world_to_screen(Vec2(0, y), self.size)[1]
                target = major_lines if is_major else minor_lines
                target.append([(0, screen_y), (self.width, screen_y)])
        painter.lines(minor_lines, theme.GRID_MINOR, 1.0)
        painter.lines(major_lines, theme.GRID_MAJOR, 1.0)
        self._draw_ticks(painter, major, (min_x, min_y, max_x, max_y))

    @staticmethod
    def _grid_positions(low: float, high: float, minor: float, major: float):
        start = math.floor(low / minor) * minor
        count = int(math.floor((high - start) / minor)) + 1
        if count > 800:
            return
        for index in range(count):
            value = start + index * minor
            ratio = value / major
            is_major = abs(ratio - round(ratio)) < 1e-7
            if abs(value) < minor * 1e-7:
                continue
            yield (value, is_major)

    def _draw_ticks(self, painter: Painter, step: float, bounds) -> None:
        viewport = self.viewport
        min_x, min_y, max_x, max_y = bounds
        origin = viewport.world_to_screen(Vec2(0, 0), self.size)
        axis_y = clamp(origin[1], 6.0, self.height - 18.0)
        axis_x = clamp(origin[0], 30.0, self.width - 24.0)
        color = theme.rgba(theme.TEXT_MUTED, 0.85)
        if step * viewport.scale < 34:
            return
        start = math.ceil(min_x / step) * step
        count = int(math.floor((max_x - start) / step)) + 1
        if count <= 60:
            for index in range(count):
                value = start + index * step
                if abs(value) < step * 1e-7:
                    continue
                screen_x = viewport.world_to_screen(Vec2(value, 0), self.size)[0]
                label = format_tick(value, step)
                painter.text(label, (screen_x + 3, axis_y - 14), color, 9)
        start = math.ceil(min_y / step) * step
        count = int(math.floor((max_y - start) / step)) + 1
        if count <= 60:
            for index in range(count):
                value = start + index * step
                if abs(value) < step * 1e-7:
                    continue
                screen_y = viewport.world_to_screen(Vec2(0, value), self.size)[1]
                label = format_tick(value, step)
                painter.text(label, (axis_x + 5, screen_y + 2), color, 9)

    def _draw_axes(self, painter: Painter) -> None:
        origin = self.viewport.world_to_screen(Vec2(0, 0), self.size)
        width, height = self.size
        if 0 <= origin[1] <= height:
            painter.lines([[(0, origin[1]), (width, origin[1])]], theme.AXIS, 1.2)
            painter.lines(
                [[(0, origin[1]), (8, origin[1] + 3)], [(0, origin[1]), (8, origin[1] - 3)]],
                theme.AXIS_BRIGHT,
                1.0,
            )
        if 0 <= origin[0] <= width:
            painter.lines([[(origin[0], 0), (origin[0], height)]], theme.AXIS, 1.2)
            painter.lines(
                [[(origin[0], height), (origin[0] - 3, height - 8)], [(origin[0], height), (origin[0] + 3, height - 8)]],
                theme.AXIS_BRIGHT,
                1.0,
            )
        label_color = theme.rgba(theme.ACCENT_BRIGHT, 0.9)
        if 0 <= origin[1] <= height:
            painter.text("x", (width - 18, origin[1] + 6), label_color, 10)
        if 0 <= origin[0] <= width:
            painter.text("y", (origin[0] + 7, height - 18), label_color, 10)
        if 0 <= origin[0] <= width and 0 <= origin[1] <= height:
            painter.text("0", (origin[0] + 5, origin[1] - 14), theme.rgba(theme.TEXT_MUTED), 9)

    def _draw_origin(self, painter: Painter) -> None:
        origin = self.viewport.world_to_screen(Vec2(0, 0), self.size)
        if 0 <= origin[0] <= self.width and 0 <= origin[1] <= self.height:
            painter.marker(origin, 2.2, theme.rgba(theme.ACCENT_BRIGHT, 0.85))

    def _draw_objects(self, painter: Painter) -> None:
        document = self.document
        selected = set(self.state.selection)
        objects = document.all()
        if not objects:
            hint_color = theme.rgba(theme.TEXT_MUTED, 0.65)
            painter.text(
                "Choose a tool on the left, then click in the workspace.",
                (28, self.height - 34),
                hint_color,
                11,
            )
            painter.text(
                "Right or middle drag pans  |  wheel zooms  |  the agent panel accepts typed commands",
                (28, self.height - 52),
                theme.rgba(theme.TEXT_MUTED, 0.45),
                10,
            )
            return

        for obj in objects:
            if obj.kind in ("polygon", "circle"):
                fill = theme.rgba(theme.ACCENT, 0.055 if obj.name not in selected else 0.12)
                draw_object(
                    painter,
                    obj,
                    theme.rgba(theme.ACCENT, 0.55),
                    1.3 if obj.name not in selected else 2.0,
                    fill=fill,
                    show_points=False,
                )
        for obj in objects:
            if obj.kind in ("polygon", "circle"):
                continue
            if obj.name in selected:
                color = theme.SELECTION_BRIGHT
                width = 2.4
            else:
                color = theme.object_color(obj.kind)
                width = 1.4
            draw_object(painter, obj, color, width, show_points=False)

        for obj in objects:
            if obj.name in selected:
                draw_object(
                    painter,
                    obj,
                    theme.rgba(theme.ACCENT, 0.18),
                    width=5.0,
                    show_points=False,
                )

        if (
            self.hover_object is not None
            and self.hover_object.name not in selected
            and self.state.active_tool == "select"
        ):
            draw_object(
                painter,
                self.hover_object,
                theme.rgba(theme.ACCENT, 0.22),
                width=4.0,
                show_points=False,
            )

        for obj in objects:
            if obj.kind == "point":
                color = theme.SELECTION_BRIGHT if obj.name in selected else theme.rgba(theme.ACCENT_BRIGHT)
                draw_object(painter, obj, color, 1.0, show_points=True)

        if self.state.settings.get("show_labels", True):
            for obj in objects:
                anchor = label_anchor(obj)
                if anchor is None or obj.kind == "point" and obj.auxiliary:
                    continue
                screen = self.viewport.world_to_screen(anchor, self.size)
                if not (-40 <= screen[0] <= self.width + 40 and -20 <= screen[1] <= self.height + 20):
                    continue
                text = label_text(obj)
                if not text:
                    continue
                color = (
                    theme.rgba(theme.ACCENT_BRIGHT)
                    if obj.name in selected
                    else theme.rgba(theme.TEXT_DIM, 0.95)
                )
                if obj.kind == "point":
                    painter.text(text, (screen[0] + 6, screen[1] + 4), color, 10)
                else:
                    painter.text(text, (screen[0] + 5, screen[1] + 5), color, 9.5)

    def _draw_annotations(self, painter: Painter) -> None:
        for annotation in self.state.measurements:
            screen = self.viewport.world_to_screen(annotation.position, self.size)
            if not (0 <= screen[0] <= self.width and 0 <= screen[1] <= self.height):
                continue
            painter.marker(screen, 2.4, theme.rgba(theme.MEASURE, 0.9))
            text = annotation.text
            painter.text(text, (screen[0] + 8, screen[1] + 8), theme.rgba(theme.MEASURE), 9.5)

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------
    @staticmethod
    def _button(touch) -> str:
        # IMPORTANT: default must NOT be "left" — unknown buttons must never create geometry.
        value = getattr(touch, "button", None)
        if value is None:
            # Some providers use 'profile' / mouse_pos events; treat unknown as unknown.
            return "unknown"
        return str(value).lower()

    def _is_scroll(self, touch) -> bool:
        if bool(getattr(touch, "is_mouse_scrolling", False)):
            return True
        # Some backends encode wheel in profile but not button/is_mouse_scrolling.
        profile = getattr(touch, "profile", []) or []
        if any("scroll" in str(p).lower() or "wheel" in str(p).lower() for p in profile):
            return True
        return self._button(touch) in ("scrollup", "scrolldown", "scrollleft", "scrollright")

    def _scroll_factor(self, touch) -> float:
        button = self._button(touch)
        if button in ("scrolldown", "scrollright"):
            return 1.0 / 1.12
        return 1.12

    def _update_hover(self, local_x: float, local_y: float) -> None:
        self.hover_valid = 0.0 <= local_x <= self.width and 0.0 <= local_y <= self.height
        if not self.hover_valid:
            self.hover_object = None
            return
        world = self.world_from_local(local_x, local_y)
        self.hover_world = world
        self.state.cursor_world = world
        hits = self.document.hit_test(world, 9.0 / max(self.viewport.scale, 1e-6))
        self.hover_object = hits[0][0] if hits else None
        self.app.on_cursor(world)

    def cancel_active_tool(self, notify: bool = False) -> bool:
        """Cancel in-progress tool action without creating geometry."""
        tool = self.active_tool
        had_state = (
            bool(getattr(tool, "first_pos", None))
            or bool(getattr(tool, "points", None))
            or bool(getattr(tool, "_last_world", None) and getattr(tool, "_pressed", False))
        )
        try:
            tool.reset()
        except Exception:
            pass
        if notify and had_state:
            self.app.set_status_message("Tool action cancelled.")
        self.request_redraw()
        return had_state

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return False

        button = self._button(touch)
        local = self.local_from_touch(touch)

        # Mouse wheel / trackpad scroll: zoom toward cursor.
        if self._is_scroll(touch):
            factor = self._scroll_factor(touch)
            # zoom_at keeps the world point under the cursor stationary.
            self.viewport.zoom_at(factor, local, self.size)
            self._update_hover(*local)
            self.request_redraw()
            self.app.update_status()
            return True

        self._update_hover(*local)

        # Middle-click always pans. Right-click cancels active tool / no-op (never creates).
        if button == "middle":
            self._panning = True
            self._pan_last = (touch.x, touch.y)
            touch.grab(self)
            return True
        if button == "right":
            self.cancel_active_tool(notify=True)
            return True

        # Only left button can interact with tools.
        if button != "left":
            return False

        self._pressed = True
        touch.grab(self)
        self.active_tool.on_press(self.hover_world, shift=bool(self.app.shift_down))
        self.request_redraw()
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return False
        if self._panning:
            dx = touch.x - self._pan_last[0]
            dy = touch.y - self._pan_last[1]
            if abs(dx) + abs(dy) > 0.0:
                self.viewport.pan_pixels(dx, dy)
                self._pan_last = (touch.x, touch.y)
                # Keep hover/world cursor in sync while panning.
                self._update_hover(*self.local_from_touch(touch))
                self.request_redraw()
                self.app.update_status()
            return True
        local = self.local_from_touch(touch)
        self._update_hover(*local)
        if self._pressed:
            self.active_tool.on_drag(self.hover_world)
            self.request_redraw()
        elif self.active_tool.wants_hover:
            self.request_redraw()
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return False
        touch.ungrab(self)
        if self._panning:
            self._panning = False
            self.request_redraw()
            self.app.update_status()
            return True
        if self._pressed:
            self._pressed = False
            self.active_tool.on_release()
            self.request_redraw()
        return True

    def on_mouse_pos(self, window, position) -> None:
        if self.width <= 1 or self.height <= 1:
            return
        local = self.to_widget(*position, relative=True)
        inside = self.collide_point(*position)
        if inside:
            self._update_hover(*local)
            if self.active_tool.wants_hover or self._pressed:
                self.request_redraw()
        elif self.hover_valid:
            self.hover_valid = False
            self.hover_object = None
            self.app.on_cursor_leave()
            self.request_redraw()
        elif not inside and getattr(self.app, "cursor_in_canvas", False):
            # Mouse moved outside the canvas without a prior valid hover.
            self.app.on_cursor_leave()

    def pan_by_pixels(self, dx: float, dy: float) -> None:
        self.viewport.pan_pixels(dx, dy)
        self.request_redraw()
        self.app.update_status()
