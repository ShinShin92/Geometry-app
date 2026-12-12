"""Document model: object storage, naming, dependency-aware deletion, serialization."""

from __future__ import annotations

import string

from geometry_app.config import SCENE_FORMAT, SCENE_VERSION
from geometry_app.core.shapes import (
    AngleObject,
    CircleObject,
    GeometryObject,
    LineObject,
    PointObject,
    PolygonObject,
    RayObject,
    SegmentObject,
    object_from_dict,
    point_from_dict,
)
from geometry_app.core.vector import Vec2
from geometry_app.utils import EPSILON


class DocumentError(ValueError):
    """Raised for invalid document operations (also shown by the agent)."""


_PREFIXES = {
    "segment": "seg",
    "line": "line",
    "ray": "ray",
    "circle": "circle",
    "polygon": "poly",
    "angle": "angle",
}


class Document:
    def __init__(self) -> None:
        self._objects: dict[str, GeometryObject] = {}

    # ------------------------------------------------------------------
    # Container basics
    # ------------------------------------------------------------------
    @property
    def objects(self) -> dict[str, GeometryObject]:
        return self._objects

    def __len__(self) -> int:
        return len(self._objects)

    def __iter__(self):
        return iter(self._objects.values())

    def __contains__(self, name: str) -> bool:
        return name in self._objects

    def all(self) -> list[GeometryObject]:
        return list(self._objects.values())

    def by_kind(self, kind: str) -> list[GeometryObject]:
        return [obj for obj in self._objects.values() if obj.kind == kind]

    def points(self) -> list[PointObject]:
        return [obj for obj in self._objects.values() if isinstance(obj, PointObject)]

    def get(self, name: str) -> GeometryObject:
        try:
            return self._objects[name]
        except KeyError as exc:
            raise DocumentError(f"Unknown object '{name}'") from exc

    def get_point(self, name: str) -> PointObject:
        obj = self.get(name)
        if not isinstance(obj, PointObject):
            raise DocumentError(f"'{name}' is not a point")
        return obj

    def clear(self) -> None:
        self._objects.clear()

    # ------------------------------------------------------------------
    # Naming
    # ------------------------------------------------------------------
    def _fresh_name(self, kind: str) -> str:
        if kind == "point":
            for letter in string.ascii_uppercase:
                if letter not in self._objects:
                    return letter
            index = 1
            while f"P{index}" in self._objects:
                index += 1
            return f"P{index}"
        prefix = _PREFIXES.get(kind, kind)
        index = 1
        while f"{prefix}{index}" in self._objects:
            index += 1
        return f"{prefix}{index}"

    def _register(self, obj: GeometryObject, name: str | None) -> str:
        final_name = (name or "").strip() or obj.name.strip() or self._fresh_name(obj.kind)
        if final_name in self._objects:
            raise DocumentError(f"An object named '{final_name}' already exists")
        obj.name = final_name
        self._objects[final_name] = obj
        return final_name

    # ------------------------------------------------------------------
    # Object creation
    # ------------------------------------------------------------------
    def add_point(self, position: Vec2, name: str | None = None, color: str | None = None, auxiliary: bool = False) -> PointObject:
        point = PointObject(name=name or "", position=position, color=color, auxiliary=auxiliary)
        self._register(point, name)
        return point

    def add_object(self, obj: GeometryObject, name: str | None = None) -> GeometryObject:
        self._register(obj, name or obj.name)
        return obj

    def add_segment(self, a: PointObject, b: PointObject, name: str | None = None) -> SegmentObject:
        self._require_points(a, b)
        if a.pos.is_close(b.pos):
            raise DocumentError("A segment needs two distinct endpoints")
        segment = SegmentObject(name=name or "", a=a, b=b)
        self._register(segment, name)
        return segment

    def add_line(self, a: PointObject, b: PointObject, name: str | None = None) -> LineObject:
        self._require_points(a, b)
        if a.pos.is_close(b.pos):
            raise DocumentError("A line needs two distinct points")
        line = LineObject(name=name or "", a=a, b=b)
        self._register(line, name)
        return line

    def add_ray(self, origin: PointObject, through: PointObject, name: str | None = None) -> RayObject:
        self._require_points(origin, through)
        if origin.pos.is_close(through.pos):
            raise DocumentError("A ray needs an origin and a distinct direction point")
        ray = RayObject(name=name or "", a=origin, b=through)
        self._register(ray, name)
        return ray

    def add_circle(self, center: PointObject, radius: float, name: str | None = None) -> CircleObject:
        self._require_points(center)
        if radius <= EPSILON:
            raise DocumentError("The circle radius must be greater than zero")
        circle = CircleObject(name=name or "", center=center, radius=radius)
        self._register(circle, name)
        return circle

    def add_polygon(self, points: list[PointObject], name: str | None = None) -> PolygonObject:
        if len(points) < 3:
            raise DocumentError("A polygon needs at least three points")
        self._require_points(*points)
        unique_positions: list[Vec2] = []
        for point in points:
            if not unique_positions or not unique_positions[-1].is_close(point.pos):
                unique_positions.append(point.pos)
        if len(unique_positions) > 1 and unique_positions[0].is_close(unique_positions[-1]):
            unique_positions.pop()
        if len(unique_positions) < 3:
            raise DocumentError("The polygon collapses to a degenerate shape")
        polygon = PolygonObject(name=name or "", points=points)
        self._register(polygon, name)
        return polygon

    def add_angle(
        self,
        first: PointObject,
        vertex: PointObject,
        second: PointObject,
        name: str | None = None,
    ) -> AngleObject:
        self._require_points(first, vertex, second)
        if first.pos.is_close(vertex.pos) or second.pos.is_close(vertex.pos):
            raise DocumentError("Angle legs need distinct points")
        if first.pos.is_close(second.pos):
            raise DocumentError("The two angle legs are identical")
        angle = AngleObject(name=name or "", first=first, vertex=vertex, second=second)
        self._register(angle, name)
        return angle

    def _require_points(self, *points: PointObject) -> None:
        for point in points:
            if not isinstance(point, PointObject):
                raise DocumentError("Shape references must be point objects")
            if point.name not in self._objects or self._objects[point.name] is not point:
                raise DocumentError(f"Point '{point.name}' is not part of this document")

    # ------------------------------------------------------------------
    # Lookup helpers
    # ------------------------------------------------------------------
    def point_near(self, position: Vec2, tolerance: float, include_auxiliary: bool = False) -> PointObject | None:
        best = None
        best_distance = tolerance
        for point in self.points():
            if point.auxiliary and not include_auxiliary:
                continue
            distance = point.pos.distance_to(position)
            if distance <= best_distance:
                best = point
                best_distance = distance
        return best

    def get_or_create_point(self, position: Vec2, tolerance: float = 1e-6, name: str | None = None) -> PointObject:
        if name is None:
            existing = self.point_near(position, tolerance)
            if existing is not None:
                return existing
        return self.add_point(position, name=name)

    def pick(self, position: Vec2, tolerance: float) -> GeometryObject | None:
        hits = self.hit_test(position, tolerance)
        for obj, _distance in hits:
            return obj
        return None

    def hit_test(self, position: Vec2, tolerance: float) -> list[tuple[GeometryObject, float]]:
        hits: list[tuple[GeometryObject, float]] = []
        for obj in self._objects.values():
            if isinstance(obj, PointObject) and obj.auxiliary:
                continue
            distance = obj.distance_to(position)
            if distance <= tolerance:
                hits.append((obj, distance))
        hits.sort(key=lambda item: (0 if isinstance(item[0], PointObject) else 1, item[1]))
        return hits

    # ------------------------------------------------------------------
    # Removal / dependencies
    # ------------------------------------------------------------------
    def dependents(self, names: set[str]) -> list[str]:
        dependent_names: list[str] = []
        for obj in self._objects.values():
            if isinstance(obj, PointObject):
                continue
            if any(point.name in names for point in obj.point_objects()):
                dependent_names.append(obj.name)
        return dependent_names

    def remove(self, name: str) -> list[str]:
        return self.remove_many([name])

    def remove_many(self, names: list[str], ignore_missing: bool = False) -> list[str]:
        targets: list[str] = []
        for name in names:
            if name not in self._objects:
                if ignore_missing:
                    continue
                raise DocumentError(f"Unknown object '{name}'")
            targets.append(name)
        target_set = set(targets)
        remove_set = set(target_set)
        remove_set.update(self.dependents(target_set))
        removed = [name for name in self._objects if name in remove_set]
        for name in removed:
            del self._objects[name]
        return removed

    # ------------------------------------------------------------------
    # Bounds
    # ------------------------------------------------------------------
    def bounds(self) -> tuple[float, float, float, float] | None:
        boxes = []
        for obj in self._objects.values():
            if isinstance(obj, PointObject) and obj.auxiliary:
                continue
            box = obj.bounds()
            if box is not None:
                boxes.append(box)
        if not boxes:
            return None
        return (
            min(box[0] for box in boxes),
            min(box[1] for box in boxes),
            max(box[2] for box in boxes),
            max(box[3] for box in boxes),
        )

    def counts(self) -> dict[str, int]:
        result = {"objects": len(self._objects), "points": 0, "segments": 0, "lines": 0, "rays": 0, "circles": 0, "polygons": 0, "angles": 0}
        for obj in self._objects.values():
            key = {
                "point": "points",
                "segment": "segments",
                "line": "lines",
                "ray": "rays",
                "circle": "circles",
                "polygon": "polygons",
                "angle": "angles",
            }.get(obj.kind)
            if key:
                result[key] += 1
        return result

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "format": SCENE_FORMAT,
            "version": SCENE_VERSION,
            "objects": [obj.to_dict() for obj in self._objects.values()],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Document":
        if not isinstance(data, dict):
            raise DocumentError("Scene data must be an object")
        if data.get("format", SCENE_FORMAT) != SCENE_FORMAT:
            raise DocumentError("Unsupported scene format")
        version = data.get("version", SCENE_VERSION)
        if version > SCENE_VERSION:
            raise DocumentError(f"Scene version {version} is newer than this application")
        raw_objects = data.get("objects", [])
        if not isinstance(raw_objects, list):
            raise DocumentError("Scene 'objects' must be a list")

        document = cls()
        point_lookup: dict[str, PointObject] = {}
        for raw in raw_objects:
            if not isinstance(raw, dict):
                raise DocumentError("Invalid object entry in scene")
            if raw.get("kind") == "point":
                point = point_from_dict(raw)
                if not point.name:
                    raise DocumentError("Every point in a scene needs a name")
                if point.name in document._objects:
                    raise DocumentError(f"Duplicate object name '{point.name}'")
                document._objects[point.name] = point
                point_lookup[point.name] = point

        for raw in raw_objects:
            if not isinstance(raw, dict):
                raise DocumentError("Invalid object entry in scene")
            if raw.get("kind") == "point":
                continue
            try:
                obj = object_from_dict(raw, point_lookup)
            except (ValueError, KeyError, TypeError) as exc:
                raise DocumentError(str(exc)) from exc
            if not obj.name:
                raise DocumentError("Every object in a scene needs a name")
            if obj.name in document._objects:
                raise DocumentError(f"Duplicate object name '{obj.name}'")
            document._objects[obj.name] = obj

        return document

    def restore(self, data: dict) -> None:
        other = Document.from_dict(data)
        self._objects = other._objects

    def snapshot(self) -> dict:
        return self.to_dict()

    def summary_lines(self) -> list[str]:
        if not self._objects:
            return ["Scene is empty."]
        points = [
            f"{point.name}({point.pos.x:g}, {point.pos.y:g})"
            for point in self.points()
            if not point.auxiliary
        ]
        others = []
        for obj in self._objects.values():
            if isinstance(obj, PointObject):
                continue
            if isinstance(obj, LineObject):
                others.append(f"{obj.name} [{obj.kind} {obj.a.name}-{obj.b.name}]")
            elif isinstance(obj, CircleObject):
                others.append(f"{obj.name} [circle {obj.center.name} r={obj.radius:g}]")
            elif isinstance(obj, PolygonObject):
                others.append(f"{obj.name} [polygon {len(obj.vertices)} vertices]")
            elif isinstance(obj, AngleObject):
                others.append(f"{obj.name} [angle {obj.first.name}-{obj.vertex.name}-{obj.second.name}]")
            else:
                others.append(f"{obj.name} [{obj.kind}]")
        lines: list[str] = []
        if points:
            lines.append("Points: " + ", ".join(points))
        if others:
            lines.append("Objects: " + ", ".join(others))
        return lines or ["Scene is empty."]
