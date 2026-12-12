"""Draw geometry objects and their labels on a :class:`Painter`."""

from __future__ import annotations

import math

from geometry_app.core.shapes import (
    AngleObject,
    CircleObject,
    GeometryObject,
    LinearObject,
    PointObject,
    PolygonObject,
)
from geometry_app.utils import format_number


def draw_object(painter, obj: GeometryObject, color, width: float = 1.2, fill=None, show_points: bool = True) -> None:
    if isinstance(obj, PointObject):
        if not obj.auxiliary:
            painter.marker_world(obj.pos, color, 4.5)
        return
    if isinstance(obj, LinearObject):
        painter.clipped_line_world(
            obj.a.pos,
            obj.direction,
            color,
            width,
            t_min=obj.t_min,
            t_max=obj.t_max,
        )
        if show_points:
            painter.marker_world(obj.a.pos, color, 2.4)
            painter.marker_world(obj.b.pos, color, 2.4)
        return
    if isinstance(obj, CircleObject):
        painter.circle_world(obj.center.pos, obj.radius, color, width, fill=fill)
        if show_points:
            painter.marker_world(obj.center.pos, color, 2.8)
        return
    if isinstance(obj, PolygonObject):
        positions = obj.positions()
        if fill is not None:
            painter.fill_world(positions, fill)
        painter.polygon([painter.world_point(point) for point in positions], color, close=True, width=width)
        return
    if isinstance(obj, AngleObject):
        _draw_angle(painter, obj, color, width)


def _draw_angle(painter, obj: AngleObject, color, width: float) -> None:
    vertex = obj.vertex.pos
    first = obj.first.pos
    second = obj.second.pos
    length_first = vertex.distance_to(first)
    length_second = vertex.distance_to(second)
    if length_first < 1e-9 or length_second < 1e-9:
        return
    painter.line_world([vertex, first], color, width * 0.7)
    painter.line_world([vertex, second], color, width * 0.7)
    radius = min(length_first, length_second) * 0.38
    start_angle = math.atan2(first.y - vertex.y, first.x - vertex.x)
    end_angle = math.atan2(second.y - vertex.y, second.x - vertex.x)
    delta = (end_angle - start_angle + math.pi) % (2 * math.pi) - math.pi
    samples = max(10, int(abs(delta) / math.pi * 28))
    points = []
    for index in range(samples + 1):
        angle = start_angle + delta * (index / samples)
        points.append(
            type(vertex)(
                vertex.x + radius * math.cos(angle),
                vertex.y + radius * math.sin(angle),
            )
        )
    painter.line_world(points, color, width)


def label_anchor(obj: GeometryObject):
    from geometry_app.core.vector import Vec2

    if isinstance(obj, PointObject):
        return obj.pos
    if isinstance(obj, LinearObject):
        return obj.a.pos.lerp(obj.b.pos, 0.5)
    if isinstance(obj, CircleObject):
        return obj.center.pos + Vec2(0, obj.radius)
    if isinstance(obj, PolygonObject):
        return obj.centroid
    if isinstance(obj, AngleObject):
        vertex = obj.vertex.pos
        first = obj.first.pos - vertex
        second = obj.second.pos - vertex
        if first.length < 1e-9 or second.length < 1e-9:
            return vertex
        direction = (first.normalized() + second.normalized()).normalized()
        radius = min(first.length, second.length) * 0.5
        return vertex + direction * radius
    return None


def label_text(obj: GeometryObject) -> str:
    if isinstance(obj, PointObject):
        return obj.name
    if isinstance(obj, LinearObject):
        if obj.kind == "segment":
            return f"{obj.name}  {format_number(obj.length)}"
        return obj.name
    if isinstance(obj, CircleObject):
        return f"{obj.name}  r={format_number(obj.radius)}"
    if isinstance(obj, PolygonObject):
        return f"{obj.name}  A={format_number(obj.area)}"
    if isinstance(obj, AngleObject):
        return f"{format_number(obj.degrees)} deg"
    return obj.name
