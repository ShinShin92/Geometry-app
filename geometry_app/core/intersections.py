"""Intersection mathematics for the geometry engine."""

from __future__ import annotations

import math

from geometry_app.core.shapes import (
    AngleObject,
    CircleObject,
    LinearObject,
    PolygonObject,
)
from geometry_app.core.vector import Vec2
from geometry_app.utils import EPSILON


def _dedupe(points: list[Vec2]) -> list[Vec2]:
    unique: list[Vec2] = []
    for point in points:
        if not any(point.is_close(existing, 1e-7) for existing in unique):
            unique.append(point)
    return unique


def intersect_infinite_lines(p1: Vec2, d1: Vec2, p2: Vec2, d2: Vec2) -> Vec2 | None:
    denominator = d1.cross(d2)
    if abs(denominator) < EPSILON:
        return None
    delta = p2 - p1
    t = delta.cross(d2) / denominator
    return p1 + d1 * t


def intersect_linear_parameters(
    a1: Vec2,
    d1: Vec2,
    t1_min: float,
    t1_max: float,
    a2: Vec2,
    d2: Vec2,
    t2_min: float,
    t2_max: float,
) -> Vec2 | None:
    denominator = d1.cross(d2)
    if abs(denominator) < EPSILON:
        return None
    delta = a2 - a1
    t = delta.cross(d2) / denominator
    s = delta.cross(d1) / denominator
    if t < t1_min - 1e-9 or t > t1_max + 1e-9:
        return None
    if s < t2_min - 1e-9 or s > t2_max + 1e-9:
        return None
    return a1 + d1 * t


def intersect_linear_circle(
    start: Vec2,
    direction: Vec2,
    t_min: float,
    t_max: float,
    center: Vec2,
    radius: float,
) -> list[Vec2]:
    a = direction.length_squared
    if a < EPSILON or radius <= 0:
        return []
    offset = start - center
    b = 2.0 * offset.dot(direction)
    c = offset.length_squared - radius * radius
    discriminant = b * b - 4.0 * a * c
    if discriminant < -EPSILON:
        return []
    roots: list[float] = []
    if abs(discriminant) <= EPSILON:
        roots.append(-b / (2.0 * a))
    else:
        root = math.sqrt(discriminant)
        roots.append((-b - root) / (2.0 * a))
        roots.append((-b + root) / (2.0 * a))
    results: list[Vec2] = []
    for t in roots:
        if t < t_min - 1e-9 or t > t_max + 1e-9:
            continue
        results.append(start + direction * t)
    return _dedupe(results)


def intersect_circles(c1: Vec2, r1: float, c2: Vec2, r2: float) -> list[Vec2]:
    if r1 <= 0 or r2 <= 0:
        return []
    delta = c2 - c1
    distance = delta.length
    if distance < EPSILON:
        # Concentric circles either coincide (infinite intersections) or do not meet.
        return []
    if distance > r1 + r2 + 1e-9:
        return []
    if distance < abs(r1 - r2) - 1e-9:
        return []
    along = (r1 * r1 - r2 * r2 + distance * distance) / (2.0 * distance)
    height_squared = r1 * r1 - along * along
    if height_squared < -1e-9:
        return []
    height = math.sqrt(max(0.0, height_squared))
    unit = delta / distance
    base = c1 + unit * along
    if height < 1e-9:
        return [base]
    offset = unit.perpendicular() * height
    return _dedupe([base + offset, base - offset])


def _linear_parameters(obj: LinearObject) -> tuple[Vec2, Vec2, float, float]:
    return obj.a.pos, obj.direction, obj.t_min, obj.t_max


def _components(obj) -> tuple[list[tuple[Vec2, Vec2, float, float]], list[tuple[Vec2, float]]]:
    """Return linear components and circle components of an object."""

    linears: list[tuple[Vec2, Vec2, float, float]] = []
    circles: list[tuple[Vec2, float]] = []
    if isinstance(obj, LinearObject):
        linears.append(_linear_parameters(obj))
    elif isinstance(obj, CircleObject):
        circles.append((obj.center.pos, obj.radius))
    elif isinstance(obj, PolygonObject):
        positions = obj.positions()
        for index, start in enumerate(positions):
            end = positions[(index + 1) % len(positions)]
            linears.append((start, end - start, 0.0, 1.0))
    elif isinstance(obj, AngleObject):
        vertex = obj.vertex.pos
        linears.append((vertex, obj.first.pos - vertex, 0.0, 1.0))
        linears.append((vertex, obj.second.pos - vertex, 0.0, 1.0))
    return linears, circles


def intersect_objects(first, second) -> list[Vec2]:
    """All intersection points between two geometry objects."""

    first_lines, first_circles = _components(first)
    second_lines, second_circles = _components(second)
    results: list[Vec2] = []

    for a1, d1, t1_min, t1_max in first_lines:
        for a2, d2, t2_min, t2_max in second_lines:
            point = intersect_linear_parameters(a1, d1, t1_min, t1_max, a2, d2, t2_min, t2_max)
            if point is not None:
                results.append(point)
        for center, radius in second_circles:
            results.extend(intersect_linear_circle(a1, d1, t1_min, t1_max, center, radius))

    for center, radius in first_circles:
        for a2, d2, t2_min, t2_max in second_lines:
            results.extend(intersect_linear_circle(a2, d2, t2_min, t2_max, center, radius))
        for center2, radius2 in second_circles:
            results.extend(intersect_circles(center, radius, center2, radius2))

    return _dedupe(results)


def line_intersection_point(obj_a: LinearObject, obj_b: LinearObject) -> Vec2 | None:
    """Convenience helper for two linear objects respecting their ranges."""

    return intersect_linear_parameters(
        obj_a.a.pos,
        obj_a.direction,
        obj_a.t_min,
        obj_a.t_max,
        obj_b.a.pos,
        obj_b.direction,
        obj_b.t_min,
        obj_b.t_max,
    )
