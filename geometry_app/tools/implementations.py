"""Interactive tool state machines for the canvas."""

from __future__ import annotations

import math
import time

from geometry_app.core.document import DocumentError
from geometry_app.core.intersections import intersect_objects
from geometry_app.core.measurements import angle_degrees, distance
from geometry_app.core.shapes import CircleObject, LinearObject, PointObject, PolygonObject
from geometry_app.core.snapping import constrain_angle
from geometry_app.core.transforms import translate_objects
from geometry_app.core.vector import Vec2, midpoint
from geometry_app.render.objects import draw_object, label_anchor, label_text
from geometry_app.ui import theme
from geometry_app.utils import format_number


class BaseTool:
    id = "tool"
    label = "Tool"
    hint = ""

    def __init__(self, canvas):
        self.canvas = canvas

    # -- shortcuts -----------------------------------------------------
    @property
    def app(self):
        return self.canvas.app

    @property
    def state(self):
        return self.canvas.app.state

    @property
    def document(self):
        return self.canvas.app.state.document

    @property
    def viewport(self):
        return self.canvas.app.state.viewport

    @property
    def tolerance(self) -> float:
        return 8.0 / max(self.viewport.scale, 1e-6)

    # -- lifecycle -----------------------------------------------------
    def reset(self) -> None:
        pass

    def on_activate(self) -> None:
        self.reset()

    def on_deactivate(self) -> None:
        self.reset()

    # -- input ---------------------------------------------------------
    def on_press(self, world: Vec2, shift: bool = False) -> bool:
        return False

    def on_drag(self, world: Vec2) -> None:
        pass

    def on_release(self) -> None:
        pass

    def on_key(self, key: int, text: str, modifiers: list[str]) -> bool:
        return False

    def draw(self, painter) -> None:
        pass

    @property
    def wants_hover(self) -> bool:
        return False

    # -- helpers -------------------------------------------------------
    def snap(self, world: Vec2) -> Vec2:
        return self.canvas.snap_world(world)

    def point_near(self, world: Vec2) -> PointObject | None:
        return self.document.point_near(world, self.tolerance)

    def constrain(self, origin: Vec2, target: Vec2) -> Vec2:
        if self.state.settings.get("angle_snap") and self.point_near(target) is None:
            return constrain_angle(origin, target, self.state.settings.get("angle_step", 15.0))
        return target

    def preview_target(self, origin: Vec2 | None = None) -> Vec2:
        target = self.canvas.snap_world(self.canvas.hover_world)
        if origin is not None:
            target = self.constrain(origin, target)
        return target

    def ensure_point(self, world: Vec2) -> PointObject:
        existing = self.point_near(world)
        if existing is not None:
            return existing
        return self.document.add_point(world)

    def note(self, text: str) -> None:
        self.app.set_status_message(text)

    def fail(self, text: str) -> None:
        self.app.notify(text, error=True)
        self.app.set_status_message(text)

    def highlight(self, painter, obj, color=None, width: float = 5.0) -> None:
        draw_object(painter, obj, color or theme.rgba(theme.ACCENT, 0.25), width=width, show_points=False)


class SelectTool(BaseTool):
    id = "select"
    label = "Select / move"
    hint = "Click an object to select. Drag to move. Shift-click adds to the selection."

    def __init__(self, canvas):
        super().__init__(canvas)
        self._pressed = False
        self._last_world = Vec2()
        self._undo_pushed = False
        self._notice = ""

    def reset(self) -> None:
        self._pressed = False
        self._undo_pushed = False

    def on_press(self, world: Vec2, shift: bool = False) -> bool:
        hit = self.document.pick(world, 10.0 / max(self.viewport.scale, 1e-6))
        if hit is None:
            if not shift and self.state.selection:
                self.state.clear_selection()
                self.app.selection_changed()
                self.canvas.redraw()
            return True
        if shift:
            self.state.toggle_selection(hit.name)
        elif hit.name not in self.state.selection:
            self.state.select([hit.name])
        self._pressed = True
        self._last_world = world
        self._undo_pushed = False
        self._notice = ""
        self.app.selection_changed()
        self.canvas.redraw()
        return True

    def on_drag(self, world: Vec2) -> None:
        if not self._pressed:
            return
        delta = world - self._last_world
        if delta.length * self.viewport.scale < 1.0:
            return
        if not self.state.selection:
            return
        if not self._undo_pushed:
            self.app.push_undo()
            self._undo_pushed = True
        translate_objects(self.state.selected_objects(), delta.x, delta.y)
        self._last_world = world
        self._notice = f"Moved {len(self.state.selection)} selection(s)."
        self.canvas.redraw()
        self.app.update_status()

    def on_release(self) -> None:
        if self._undo_pushed:
            self.app.after_change(self._notice)
        self._pressed = False
        self._undo_pushed = False


class PanTool(BaseTool):
    id = "pan"
    label = "Pan view"
    hint = "Drag to pan. Right or middle mouse pans from any tool; the wheel zooms."

    def __init__(self, canvas):
        super().__init__(canvas)
        self._last = None

    def reset(self) -> None:
        self._last = None

    def on_press(self, world: Vec2, shift: bool = False) -> bool:
        self._last = world
        return True

    def on_drag(self, world: Vec2) -> None:
        if self._last is None:
            return
        delta = world - self._last
        self.viewport.pan_world(delta.x, delta.y)
        self._last = world
        self.canvas.redraw()
        self.app.update_status()

    def on_release(self) -> None:
        self._last = None
        self.app.set_status_message("View panned.")


class PointTool(BaseTool):
    id = "point"
    label = "Point"
    hint = "Click to place a point. Snaps to the grid and existing points."

    @property
    def wants_hover(self) -> bool:
        return True

    def on_press(self, world: Vec2, shift: bool = False) -> bool:
        target = self.snap(world)
        if self.point_near(target) is not None:
            self.fail("A point already exists here.")
            return True
        self.app.push_undo()
        point = self.document.add_point(target)
        self.app.after_change(f"Created point {point.name}.")
        return True

    def draw(self, painter) -> None:
        if not self.canvas.hover_valid:
            return
        target = self.canvas.snap_world(self.canvas.hover_world)
        existing = self.point_near(target)
        if existing is None:
            painter.marker_world(target, theme.rgba(theme.ACCENT, 0.9), 4.5)
        else:
            painter.marker_world(existing.pos, theme.rgba(theme.ACCENT_BRIGHT), 5.5)


class TwoPointTool(BaseTool):
    shape = "segment"
    icon_label = "segment"
    hint = "Click two points."

    def __init__(self, canvas):
        super().__init__(canvas)
        self.first_ref: PointObject | None = None
        self.first_pos: Vec2 | None = None

    @property
    def wants_hover(self) -> bool:
        return True

    def reset(self) -> None:
        self.first_ref = None
        self.first_pos = None

    def _origin(self) -> Vec2:
        return self.first_ref.pos if self.first_ref is not None else (self.first_pos or Vec2())

    def on_press(self, world: Vec2, shift: bool = False) -> bool:
        if self.first_pos is None:
            target = self.snap(world)
            existing = self.point_near(target)
            self.first_ref = existing
            self.first_pos = target
            self.note(f"{self.icon_label.capitalize()} started. Choose the second point.")
            self.canvas.redraw()
            return True

        target = self.preview_target(self._origin())
        origin = self._origin()
        if target.is_close(origin):
            self.fail("The two points must be distinct.")
            return True

        self.app.push_undo()
        first = self.first_ref or self.ensure_point(origin)
        second = self.point_near(target) or self.document.add_point(target)
        try:
            if self.shape == "segment":
                created = self.document.add_segment(first, second)
            elif self.shape == "ray":
                created = self.document.add_ray(first, second)
            else:
                created = self.document.add_line(first, second)
        except DocumentError as exc:
            self.fail(str(exc))
            self.reset()
            return True
        message = f"Created {self.shape} {created.name}."
        self.reset()
        self.app.after_change(message)
        return True

    def draw(self, painter) -> None:
        if self.first_pos is None or not self.canvas.hover_valid:
            return
        origin = self._origin()
        target = self.preview_target(origin)
        origin_screen = painter.world_point(origin)
        target_screen = painter.world_point(target)
        color = theme.rgba(theme.ACCENT, 0.9)
        if self.shape == "segment":
            painter.dashed(origin_screen, target_screen, color, 1.4)
            painter.text(f"{format_number(origin.distance_to(target))}", (target_screen[0] + 10, target_screen[1] + 8), theme.rgba(theme.TEXT_DIM), 10)
        else:
            direction = target - origin
            painter.clipped_line_world(
                origin,
                direction,
                color,
                1.4,
                t_min=0.0 if self.shape == "ray" else float("-inf"),
                t_max=float("inf"),
            )
        painter.marker_world(origin, theme.rgba(theme.ACCENT_BRIGHT), 4)
        painter.marker_world(target, theme.rgba(theme.ACCENT_BRIGHT), 4)


class SegmentTool(TwoPointTool):
    id = "segment"
    label = "Segment"
    shape = "segment"
    icon_label = "segment"
    hint = "Click two points to create a segment."


class LineTool(TwoPointTool):
    id = "line"
    label = "Line"
    shape = "line"
    icon_label = "line"
    hint = "Click two points to create an infinite line."


class RayTool(TwoPointTool):
    id = "ray"
    label = "Ray"
    shape = "ray"
    icon_label = "ray"
    hint = "Click an origin, then a point the ray passes through."


class CircleTool(BaseTool):
    id = "circle"
    label = "Circle"
    hint = "Click a center, then a radius point."

    def __init__(self, canvas):
        super().__init__(canvas)
        self.center_ref: PointObject | None = None
        self.center_pos: Vec2 | None = None

    @property
    def wants_hover(self) -> bool:
        return True

    def reset(self) -> None:
        self.center_ref = None
        self.center_pos = None

    def on_press(self, world: Vec2, shift: bool = False) -> bool:
        if self.center_pos is None:
            target = self.snap(world)
            self.center_ref = self.point_near(target)
            self.center_pos = target
            self.note("Circle center set. Choose the radius.")
            self.canvas.redraw()
            return True
        center = self.center_ref.pos if self.center_ref is not None else self.center_pos
        target = self.preview_target(center)
        radius = center.distance_to(target)
        if radius < 1e-6:
            self.fail("The radius must be greater than zero.")
            return True
        self.app.push_undo()
        center_point = self.center_ref or self.document.add_point(center)
        try:
            circle = self.document.add_circle(center_point, radius)
        except DocumentError as exc:
            self.fail(str(exc))
            self.reset()
            return True
        message = f"Created circle {circle.name} (r={format_number(radius)})."
        self.reset()
        self.app.after_change(message)
        return True

    def draw(self, painter) -> None:
        if self.center_pos is None or not self.canvas.hover_valid:
            return
        center = self.center_ref.pos if self.center_ref is not None else self.center_pos
        target = self.preview_target(center)
        radius = center.distance_to(target)
        if radius < 1e-9:
            return
        painter.circle_world(center, radius, theme.rgba(theme.ACCENT, 0.85), 1.3, fill=theme.rgba(theme.ACCENT, 0.045))
        painter.dashed(painter.world_point(center), painter.world_point(target), theme.rgba(theme.TEXT_DIM, 0.7), 1)
        painter.marker_world(center, theme.rgba(theme.ACCENT_BRIGHT), 4)
        painter.marker_world(target, theme.rgba(theme.ACCENT_BRIGHT), 4)
        screen = painter.world_point(target)
        painter.text(f"r={format_number(radius)}", (screen[0] + 10, screen[1] + 8), theme.rgba(theme.TEXT_DIM), 10)


class PolygonTool(BaseTool):
    id = "polygon"
    label = "Polygon"
    hint = "Click vertices. Click the first point, double-click or press Enter to close."

    def __init__(self, canvas):
        super().__init__(canvas)
        self.pending: list[tuple[PointObject | None, Vec2]] = []
        self._last_click = 0.0

    @property
    def wants_hover(self) -> bool:
        return True

    def reset(self) -> None:
        self.pending = []
        self._last_click = 0.0

    def _positions(self) -> list[Vec2]:
        return [position for _ref, position in self.pending]

    def on_press(self, world: Vec2, shift: bool = False) -> bool:
        target = self.snap(world)
        now = time.monotonic()
        if self.pending and now - self._last_click < 0.35 and len(self.pending) >= 2:
            self._last_click = 0.0
            self._close()
            return True
        self._last_click = now
        if len(self.pending) >= 3 and target.is_close(self.pending[0][1], self.tolerance):
            self._close()
            return True
        if self.pending and target.is_close(self.pending[-1][1], self.tolerance):
            return True
        existing = self.point_near(target)
        self.pending.append((existing, existing.pos if existing else target))
        self.note(f"{len(self.pending)} vertices. Click the first point, double-click or press Enter to close.")
        self.canvas.redraw()
        return True

    def on_key(self, key: int, text: str, modifiers: list[str]) -> bool:
        if key in (13, 271):  # Enter / numpad enter
            self._close()
            return True
        if key == 27:
            self.reset()
            self.note("Polygon cancelled.")
            self.canvas.redraw()
            return True
        return False

    def _close(self) -> None:
        positions = self._positions()
        if len(positions) < 3:
            self.fail("A polygon needs at least three vertices.")
            return
        deduped: list[tuple[PointObject | None, Vec2]] = []
        for ref, position in self.pending:
            if not deduped or not deduped[-1][1].is_close(position):
                deduped.append((ref, position))
        if len(deduped) > 1 and deduped[0][1].is_close(deduped[-1][1]):
            deduped.pop()
        if len(deduped) < 3:
            self.fail("The polygon is degenerate.")
            return
        self.app.push_undo()
        points = []
        for ref, position in deduped:
            points.append(ref or self.document.add_point(position))
        try:
            polygon = self.document.add_polygon(points)
        except DocumentError as exc:
            self.fail(str(exc))
            self.reset()
            return
        message = f"Created polygon {polygon.name} ({len(polygon.vertices)} vertices)."
        self.reset()
        self.app.after_change(message)

    def draw(self, painter) -> None:
        positions = self._positions()
        if not positions:
            return
        screen_points = [painter.world_point(position) for position in positions]
        for index, point in enumerate(screen_points):
            painter.marker(point, 3.5, theme.rgba(theme.ACCENT_BRIGHT))
            if index:
                painter.polyline([screen_points[index - 1], point], theme.rgba(theme.ACCENT, 0.9), 1.4)
        if self.canvas.hover_valid:
            target = self.snap(self.canvas.hover_world)
            target_screen = painter.world_point(target)
            painter.dashed(screen_points[-1], target_screen, theme.rgba(theme.ACCENT, 0.55), 1)
            if len(positions) >= 2:
                painter.dashed(target_screen, screen_points[0], theme.rgba(theme.ACCENT, 0.35), 1)
            if len(positions) >= 3 and target.is_close(positions[0], self.tolerance):
                painter.marker(screen_points[0], 8, theme.rgba(theme.ACCENT, 0.25))


class MidpointTool(BaseTool):
    id = "midpoint"
    label = "Midpoint"
    hint = "Click two existing points to create their midpoint."

    def __init__(self, canvas):
        super().__init__(canvas)
        self.first: PointObject | None = None

    @property
    def wants_hover(self) -> bool:
        return True

    def reset(self) -> None:
        self.first = None

    def on_press(self, world: Vec2, shift: bool = False) -> bool:
        point = self.point_near(self.snap(world))
        if point is None:
            self.fail("Click an existing point.")
            return True
        if self.first is None:
            self.first = point
            self.note(f"First point: {point.name}. Choose the second point.")
            self.canvas.redraw()
            return True
        if point is self.first:
            self.fail("Choose a different second point.")
            return True
        self.app.push_undo()
        result = self.document.add_point(midpoint(self.first.pos, point.pos))
        message = f"Created midpoint {result.name} of {self.first.name} and {point.name}."
        self.reset()
        self.app.after_change(message)
        return True

    def draw(self, painter) -> None:
        point = self.point_near(self.canvas.snap_world(self.canvas.hover_world)) if self.canvas.hover_valid else None
        if self.first is not None:
            painter.marker_world(self.first.pos, theme.rgba(theme.ACCENT, 0.9), 6)
            if point is not None:
                painter.marker_world(point.pos, theme.rgba(theme.ACCENT_BRIGHT), 5)
                painter.dashed(painter.world_point(self.first.pos), painter.world_point(point.pos), theme.rgba(theme.ACCENT, 0.6), 1)
                painter.marker_world(midpoint(self.first.pos, point.pos), theme.rgba(theme.ACCENT_BRIGHT), 4)
        elif point is not None:
            painter.marker_world(point.pos, theme.rgba(theme.ACCENT, 0.9), 6)


class IntersectionTool(BaseTool):
    id = "intersection"
    label = "Intersection"
    hint = "Click two shapes to create their intersection points."

    def __init__(self, canvas):
        super().__init__(canvas)
        self.first = None

    def reset(self) -> None:
        self.first = None

    def _pick(self, world: Vec2):
        hits = self.document.hit_test(world, 10.0 / max(self.viewport.scale, 1e-6))
        for obj, _distance in hits:
            if not isinstance(obj, PointObject) and obj is not self.first:
                return obj
        return None

    def on_press(self, world: Vec2, shift: bool = False) -> bool:
        obj = self._pick(world)
        if obj is None:
            self.fail("Click a line, segment, circle or polygon.")
            return True
        if self.first is None:
            self.first = obj
            self.note(f"First shape: {obj.name}. Choose the second shape.")
            self.canvas.redraw()
            return True
        points = intersect_objects(self.first, obj)
        if not points:
            self.fail(f"{self.first.name} and {obj.name} do not intersect.")
            return True
        self.app.push_undo()
        created = []
        for position in points:
            existing = self.document.point_near(position, 1e-7)
            created.append(existing or self.document.add_point(position))
        names = ", ".join(point.name for point in created)
        self.first = None
        self.app.after_change(f"Created intersection point(s): {names}.")
        return True

    def draw(self, painter) -> None:
        if self.first is not None:
            draw_object(painter, self.first, theme.rgba(theme.ACCENT, 0.35), 5, show_points=False)


class PerpendicularTool(BaseTool):
    id = "perpendicular"
    label = "Perpendicular"
    hint = "Click a line or segment, then a point for the perpendicular line."
    use_perpendicular = True

    def __init__(self, canvas):
        super().__init__(canvas)
        self.base: LinearObject | None = None

    @property
    def wants_hover(self) -> bool:
        return True

    def reset(self) -> None:
        self.base = None

    def _direction(self, origin: Vec2) -> Vec2:
        direction = self.base.direction.normalized() if self.base else Vec2(1, 0)
        return direction.perpendicular() if self.use_perpendicular else direction

    def on_press(self, world: Vec2, shift: bool = False) -> bool:
        if self.base is None:
            hits = self.document.hit_test(world, 10.0 / max(self.viewport.scale, 1e-6))
            for obj, _distance in hits:
                if isinstance(obj, LinearObject):
                    self.base = obj
                    break
            if self.base is None:
                self.fail("Click a line, segment or ray first.")
                return True
            self.note(f"Base: {self.base.name}. Choose the point for the new line.")
            self.canvas.redraw()
            return True

        target = self.preview_target()
        direction = self._direction(target)
        if direction.length < 1e-9:
            self.fail("The base shape has no direction.")
            return True
        self.app.push_undo()
        point = self.point_near(target) or self.document.add_point(target)
        helper = self.document.add_point(target + direction * 1.0, auxiliary=True)
        try:
            line = self.document.add_line(point, helper)
        except DocumentError as exc:
            self.fail(str(exc))
            self.reset()
            return True
        message = f"Created {'perpendicular' if self.use_perpendicular else 'parallel'} {line.name} through {point.name}."
        self.reset()
        self.app.after_change(message)
        return True

    def draw(self, painter) -> None:
        if self.base is None or not self.canvas.hover_valid:
            return
        draw_object(painter, self.base, theme.rgba(theme.ACCENT, 0.3), 5, show_points=False)
        target = self.preview_target()
        direction = self._direction(target)
        painter.clipped_line_world(target, direction, theme.rgba(theme.ACCENT, 0.9), 1.3)
        painter.marker_world(target, theme.rgba(theme.ACCENT_BRIGHT), 4)


class ParallelTool(PerpendicularTool):
    id = "parallel"
    label = "Parallel"
    hint = "Click a line or segment, then a point for a parallel line."
    use_perpendicular = False


class DistanceTool(BaseTool):
    id = "distance"
    label = "Distance"
    hint = "Click two points or positions to measure a distance."

    def __init__(self, canvas):
        super().__init__(canvas)
        self.first: Vec2 | None = None

    @property
    def wants_hover(self) -> bool:
        return True

    def reset(self) -> None:
        self.first = None

    def on_press(self, world: Vec2, shift: bool = False) -> bool:
        target = self.preview_target(self.first) if self.first is not None else self.snap(world)
        if self.first is None:
            self.first = target
            self.note("First point set. Choose the second point.")
            self.canvas.redraw()
            return True
        value = distance(self.first, target)
        annotation = self.state.add_measurement("distance", f"d = {format_number(value)}", midpoint(self.first, target))
        self.first = None
        self.app.set_status_message(f"Distance = {format_number(value)}. Annotation added.")
        self.app.after_change()
        return True

    def draw(self, painter) -> None:
        if self.first is None or not self.canvas.hover_valid:
            return
        target = self.preview_target(self.first)
        painter.dashed(painter.world_point(self.first), painter.world_point(target), theme.rgba(theme.MEASURE, 0.85), 1.3)
        painter.marker_world(self.first, theme.rgba(theme.MEASURE), 4)
        painter.marker_world(target, theme.rgba(theme.MEASURE), 4)
        middle = painter.world_point(midpoint(self.first, target))
        painter.text(f"{format_number(self.first.distance_to(target))}", (middle[0] + 8, middle[1] + 8), theme.rgba(theme.MEASURE), 10)


class AngleTool(BaseTool):
    id = "angle"
    label = "Angle"
    hint = "Click three points (first, vertex, last) to build and measure an angle."

    def __init__(self, canvas):
        super().__init__(canvas)
        self.captures: list[tuple[PointObject | None, Vec2]] = []

    @property
    def wants_hover(self) -> bool:
        return True

    def reset(self) -> None:
        self.captures = []

    def on_press(self, world: Vec2, shift: bool = False) -> bool:
        target = self.snap(world)
        existing = self.point_near(target)
        self.captures.append((existing, existing.pos if existing else target))
        if len(self.captures) == 1:
            self.note("First leg set. Click the angle vertex.")
        elif len(self.captures) == 2:
            self.note("Vertex set. Click the second leg.")
        else:
            positions = [item[1] for item in self.captures]
            if positions[0].is_close(positions[1]) or positions[2].is_close(positions[1]):
                self.fail("The angle legs need distinct points.")
                self.reset()
                return True
            if positions[0].is_close(positions[2]):
                self.fail("The two angle legs are identical.")
                self.reset()
                return True
            self.app.push_undo()
            points = [ref or self.document.add_point(position) for ref, position in self.captures]
            try:
                angle = self.document.add_angle(points[0], points[1], points[2])
            except DocumentError as exc:
                self.fail(str(exc))
                self.reset()
                return True
            value = angle_degrees(points[0].pos, points[1].pos, points[2].pos)
            message = f"Created angle {angle.name} = {format_number(value)} deg."
            self.reset()
            self.app.after_change(message)
        self.canvas.redraw()
        return True

    def draw(self, painter) -> None:
        if not self.captures:
            return
        positions = [item[1] for item in self.captures]
        for position in positions:
            painter.marker_world(position, theme.rgba(theme.ACCENT_BRIGHT), 4)
        if len(positions) >= 2:
            painter.polyline(
                [painter.world_point(positions[0]), painter.world_point(positions[1])],
                theme.rgba(theme.ACCENT, 0.8),
                1.3,
            )
        if len(positions) == 2 and self.canvas.hover_valid:
            target = self.preview_target(positions[1])
            painter.dashed(painter.world_point(positions[1]), painter.world_point(target), theme.rgba(theme.ACCENT, 0.6), 1.2)
            painter.marker_world(target, theme.rgba(theme.ACCENT_BRIGHT), 4)
            value = angle_degrees(positions[0], positions[1], target)
            screen = painter.world_point(positions[1])
            painter.text(f"{format_number(value)} deg", (screen[0] + 12, screen[1] + 12), theme.rgba(theme.MEASURE), 10)


class AreaTool(BaseTool):
    id = "area"
    label = "Area"
    hint = "Click a polygon or circle to measure it."

    def on_press(self, world: Vec2, shift: bool = False) -> bool:
        hits = self.document.hit_test(world, 10.0 / max(self.viewport.scale, 1e-6))
        target = None
        for obj, _distance in hits:
            if isinstance(obj, (PolygonObject, CircleObject)):
                target = obj
                break
        if target is None:
            self.fail("Click a polygon or circle.")
            return True
        if isinstance(target, PolygonObject):
            value = target.area
            text = f"A = {format_number(value)}"
            position = target.centroid
            message = f"Area of {target.name} = {format_number(value)}; perimeter = {format_number(target.perimeter)}."
        else:
            value = target.area
            text = f"A = {format_number(value)}"
            position = target.center.pos
            message = f"Area of {target.name} = {format_number(value)}; circumference = {format_number(target.circumference)}."
        self.state.add_measurement("area", text, position)
        self.app.after_change(message)
        return True


class CoordinatesTool(BaseTool):
    id = "coordinates"
    label = "Coordinates"
    hint = "Click a point or position to read its coordinates."

    def on_press(self, world: Vec2, shift: bool = False) -> bool:
        hit = self.document.pick(world, 10.0 / max(self.viewport.scale, 1e-6))
        if isinstance(hit, PointObject):
            position = hit.pos
            name = hit.name
        else:
            position = self.snap(world)
            name = "position"
        text = f"({format_number(position.x)}, {format_number(position.y)})"
        self.state.add_measurement("coordinates", text, position)
        self.app.after_change(f"Coordinates of {name} = {text}.")
        return True
