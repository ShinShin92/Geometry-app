"""Geometry object model.

Shapes reference :class:`PointObject` instances instead of copying coordinates, so
moving a point immediately moves every shape built on it. This is the small
constraint system that makes the workspace feel like a real geometry tool.
"""

from __future__ import annotations

import math
from typing import Iterable

from geometry_app.core import measurements
from geometry_app.core.vector import Vec2, angle_at_points
from geometry_app.utils import EPSILON, format_number


class GeometryObject:
    kind = "object"
    type_label = "Object"

    def __init__(self, name: str = "", color: str | None = None) -> None:
        self.name = name
        self.color = color

    # -- topology -----------------------------------------------------
    def point_objects(self) -> list["PointObject"]:
        """All point objects that define this object (unique, document order)."""

        unique: list[PointObject] = []
        for point in self._raw_points():
            if all(point is not existing for existing in unique):
                unique.append(point)
        return unique

    def _raw_points(self) -> Iterable["PointObject"]:
        return ()

    def map_points(self, function) -> None:
        """Mutate every defining point with ``function(Vec2) -> Vec2``."""

        for point in self.point_objects():
            point.pos = function(point.pos)

    # -- geometry -----------------------------------------------------
    def positions(self) -> list[Vec2]:
        return [point.pos for point in self.point_objects()]

    def bounds(self) -> tuple[float, float, float, float] | None:
        positions = self.positions()
        if not positions:
            return None
        xs = [point.x for point in positions]
        ys = [point.y for point in positions]
        return (min(xs), min(ys), max(xs), max(ys))

    def distance_to(self, point: Vec2) -> float:
        positions = self.positions()
        if not positions:
            return math.inf
        return min(point.distance_to(position) for position in positions)

    def hit_test(self, point: Vec2, tolerance: float) -> bool:
        return self.distance_to(point) <= tolerance

    @property
    def label(self) -> str:
        return self.name

    def properties(self) -> list[tuple[str, str]]:
        return [("Type", self.type_label), ("Name", self.name)]

    # -- serialization ------------------------------------------------
    def to_dict(self) -> dict:
        data: dict = {"kind": self.kind, "name": self.name}
        if self.color:
            data["color"] = self.color
        return data


class PointObject(GeometryObject):
    kind = "point"
    type_label = "Point"

    def __init__(
        self,
        name: str = "",
        position: Vec2 | None = None,
        color: str | None = None,
        auxiliary: bool = False,
    ) -> None:
        super().__init__(name, color)
        self.pos = position or Vec2()
        self.auxiliary = auxiliary

    @property
    def x(self) -> float:
        return self.pos.x

    @property
    def y(self) -> float:
        return self.pos.y

    def _raw_points(self) -> Iterable[PointObject]:
        if self.auxiliary:
            return ()
        return (self,)

    def point_objects(self) -> list["PointObject"]:
        return [self]

    def map_points(self, function) -> None:
        self.pos = function(self.pos)

    def bounds(self) -> tuple[float, float, float, float]:
        return (self.pos.x, self.pos.y, self.pos.x, self.pos.y)

    def distance_to(self, point: Vec2) -> float:
        return self.pos.distance_to(point)

    def properties(self) -> list[tuple[str, str]]:
        return [
            ("Type", "Point"),
            ("Name", self.name),
            ("X", format_number(self.pos.x)),
            ("Y", format_number(self.pos.y)),
        ]

    def to_dict(self) -> dict:
        data = super().to_dict()
        data["x"] = self.pos.x
        data["y"] = self.pos.y
        if self.auxiliary:
            data["auxiliary"] = True
        return data


class LinearObject(GeometryObject):
    """Base class for segments, lines and rays."""

    type_label = "Line"
    t_min = float("-inf")
    t_max = float("inf")

    def __init__(self, name: str = "", a: PointObject | None = None, b: PointObject | None = None, color=None):
        super().__init__(name, color)
        self.a = a or PointObject()
        self.b = b or PointObject()

    def _raw_points(self) -> Iterable[PointObject]:
        return (self.a, self.b)

    @property
    def start(self) -> Vec2:
        return self.a.pos

    @property
    def through(self) -> Vec2:
        return self.b.pos

    @property
    def direction(self) -> Vec2:
        return self.b.pos - self.a.pos

    @property
    def length(self) -> float:
        return self.direction.length

    def point_at(self, t: float) -> Vec2:
        return self.a.pos + self.direction * t

    def parameter_for(self, point: Vec2) -> float:
        direction = self.direction
        if direction.length_squared < EPSILON:
            return 0.0
        return (point - self.a.pos).dot(direction) / direction.length_squared

    def contains_parameter(self, t: float, tolerance: float = 1e-9) -> bool:
        if t < self.t_min - tolerance:
            return False
        if t > self.t_max + tolerance:
            return False
        return True

    def distance_to(self, point: Vec2) -> float:
        direction = self.direction
        if direction.length_squared < EPSILON:
            return point.distance_to(self.a.pos)
        t = self.parameter_for(point)
        if self.t_min > float("-inf") or self.t_max < float("inf"):
            t = max(self.t_min, min(self.t_max, t))
        return point.distance_to(self.point_at(t))

    def bounds(self) -> tuple[float, float, float, float]:
        xs = [self.a.pos.x, self.b.pos.x]
        ys = [self.a.pos.y, self.b.pos.y]
        return (min(xs), min(ys), max(xs), max(ys))

    def properties(self) -> list[tuple[str, str]]:
        return [
            ("Type", self.type_label),
            ("Name", self.name),
            ("From", self.a.name),
            ("To", self.b.name),
            ("Length", format_number(self.length)),
        ]

    def to_dict(self) -> dict:
        data = super().to_dict()
        data["a"] = self.a.name
        data["b"] = self.b.name
        return data


class SegmentObject(LinearObject):
    kind = "segment"
    type_label = "Segment"
    t_min = 0.0
    t_max = 1.0

    def properties(self) -> list[tuple[str, str]]:
        data = super().properties()
        data[-1] = ("Length", format_number(self.length))
        return data


class LineObject(LinearObject):
    kind = "line"
    type_label = "Line"
    t_min = float("-inf")
    t_max = float("inf")


class RayObject(LinearObject):
    kind = "ray"
    type_label = "Ray"
    t_min = 0.0
    t_max = float("inf")


class CircleObject(GeometryObject):
    kind = "circle"
    type_label = "Circle"

    def __init__(self, name: str = "", center: PointObject | None = None, radius: float = 1.0, color=None):
        super().__init__(name, color)
        self.center = center or PointObject()
        self.radius = float(radius)

    def _raw_points(self) -> Iterable[PointObject]:
        return (self.center,)

    @property
    def center_pos(self) -> Vec2:
        return self.center.pos

    @property
    def area(self) -> float:
        return measurements.circle_area(self.radius)

    @property
    def circumference(self) -> float:
        return measurements.circle_circumference(self.radius)

    def distance_to(self, point: Vec2) -> float:
        return abs(point.distance_to(self.center.pos) - self.radius)

    def bounds(self) -> tuple[float, float, float, float]:
        c = self.center.pos
        return (c.x - self.radius, c.y - self.radius, c.x + self.radius, c.y + self.radius)

    def properties(self) -> list[tuple[str, str]]:
        return [
            ("Type", "Circle"),
            ("Name", self.name),
            ("Center", f"{self.center.name} ({format_number(self.center.pos.x)}, {format_number(self.center.pos.y)})"),
            ("Radius", format_number(self.radius)),
            ("Area", format_number(self.area)),
            ("Circumference", format_number(self.circumference)),
        ]

    def to_dict(self) -> dict:
        data = super().to_dict()
        data["center"] = self.center.name
        data["radius"] = self.radius
        return data


class PolygonObject(GeometryObject):
    kind = "polygon"
    type_label = "Polygon"

    def __init__(self, name: str = "", points: list[PointObject] | None = None, color=None):
        super().__init__(name, color)
        self.vertices = list(points or [])

    def _raw_points(self) -> Iterable[PointObject]:
        return tuple(self.vertices)

    def positions(self) -> list[Vec2]:
        return [point.pos for point in self.vertices]

    @property
    def area(self) -> float:
        return measurements.polygon_area(self.positions())

    @property
    def perimeter(self) -> float:
        return measurements.polygon_perimeter(self.positions())

    @property
    def centroid(self) -> Vec2:
        return measurements.polygon_centroid(self.positions())

    def distance_to(self, point: Vec2) -> float:
        positions = self.positions()
        if len(positions) < 2:
            return math.inf
        if measurements.point_in_polygon(point, positions):
            return 0.0
        best = math.inf
        for index, vertex in enumerate(positions):
            following = positions[(index + 1) % len(positions)]
            best = min(best, measurements.point_segment_distance(point, vertex, following))
        return best

    def bounds(self) -> tuple[float, float, float, float]:
        positions = self.positions()
        xs = [p.x for p in positions]
        ys = [p.y for p in positions]
        return (min(xs), min(ys), max(xs), max(ys))

    def properties(self) -> list[tuple[str, str]]:
        return [
            ("Type", "Polygon"),
            ("Name", self.name),
            ("Vertices", str(len(self.vertices))),
            ("Area", format_number(self.area)),
            ("Perimeter", format_number(self.perimeter)),
        ]

    def to_dict(self) -> dict:
        data = super().to_dict()
        data["points"] = [point.name for point in self.vertices]
        return data


class AngleObject(GeometryObject):
    kind = "angle"
    type_label = "Angle"

    def __init__(
        self,
        name: str = "",
        first: PointObject | None = None,
        vertex: PointObject | None = None,
        second: PointObject | None = None,
        color=None,
    ):
        super().__init__(name, color)
        self.first = first or PointObject()
        self.vertex = vertex or PointObject()
        self.second = second or PointObject()

    def _raw_points(self) -> Iterable[PointObject]:
        return (self.first, self.vertex, self.second)

    @property
    def degrees(self) -> float:
        return angle_at_points(self.first.pos, self.vertex.pos, self.second.pos)

    @property
    def first_direction(self) -> Vec2:
        return self.first.pos - self.vertex.pos

    @property
    def second_direction(self) -> Vec2:
        return self.second.pos - self.vertex.pos

    def distance_to(self, point: Vec2) -> float:
        vertex = self.vertex.pos
        best = point.distance_to(vertex)
        for endpoint in (self.first.pos, self.second.pos):
            best = min(best, measurements.point_segment_distance(point, vertex, endpoint))
        return best

    def bounds(self) -> tuple[float, float, float, float]:
        xs = [self.first.pos.x, self.vertex.pos.x, self.second.pos.x]
        ys = [self.first.pos.y, self.vertex.pos.y, self.second.pos.y]
        return (min(xs), min(ys), max(xs), max(ys))

    def properties(self) -> list[tuple[str, str]]:
        return [
            ("Type", "Angle"),
            ("Name", self.name),
            ("Points", f"{self.first.name} - {self.vertex.name} - {self.second.name}"),
            ("Degrees", f"{format_number(self.degrees)} deg"),
        ]

    def to_dict(self) -> dict:
        data = super().to_dict()
        data["first"] = self.first.name
        data["vertex"] = self.vertex.name
        data["second"] = self.second.name
        return data


# ----------------------------------------------------------------------
# Serialization factory
# ----------------------------------------------------------------------
_SHAPE_FACTORY = {
    "segment": SegmentObject,
    "line": LineObject,
    "ray": RayObject,
    "circle": CircleObject,
    "polygon": PolygonObject,
    "angle": AngleObject,
}


def point_from_dict(data: dict) -> PointObject:
    return PointObject(
        name=data.get("name", ""),
        position=Vec2(float(data.get("x", 0.0)), float(data.get("y", 0.0))),
        color=data.get("color"),
        auxiliary=bool(data.get("auxiliary", False)),
    )


def object_from_dict(data: dict, points: dict[str, PointObject]) -> GeometryObject:
    kind = data.get("kind")
    if kind == "point":
        return point_from_dict(data)
    if kind not in _SHAPE_FACTORY:
        raise ValueError(f"Unknown object kind: {kind!r}")

    def resolve(key: str) -> PointObject:
        name = data.get(key)
        if name not in points:
            raise ValueError(f"Object {data.get('name')!r} references missing point {name!r}")
        return points[name]

    name = data.get("name", "")
    color = data.get("color")
    if kind in ("segment", "line", "ray"):
        return _SHAPE_FACTORY[kind](name=name, a=resolve("a"), b=resolve("b"), color=color)
    if kind == "circle":
        radius = float(data.get("radius", 1.0))
        if radius <= 0:
            raise ValueError("Circle radius must be positive")
        return CircleObject(name=name, center=resolve("center"), radius=radius, color=color)
    if kind == "polygon":
        names = data.get("points", [])
        if len(names) < 3:
            raise ValueError("Polygon requires at least three points")
        return PolygonObject(name=name, points=[resolve_index(points, item) for item in names], color=color)
    if kind == "angle":
        return AngleObject(
            name=name,
            first=resolve("first"),
            vertex=resolve("vertex"),
            second=resolve("second"),
            color=color,
        )
    raise ValueError(f"Unsupported object kind: {kind!r}")


def resolve_index(points: dict[str, PointObject], name: str) -> PointObject:
    if name not in points:
        raise ValueError(f"Missing point {name!r}")
    return points[name]
