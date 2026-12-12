"""Mathematical measurements for the geometry engine."""

from __future__ import annotations

import math

from geometry_app.core.vector import Vec2, angle_at_points, directed_angle_degrees
from geometry_app.utils import EPSILON


def point_line_distance(point: Vec2, line_start: Vec2, line_end: Vec2) -> float:
    """Perpendicular distance from a point to an infinite line."""

    direction = line_end - line_start
    if direction.length_squared < EPSILON:
        return point.distance_to(line_start)
    return abs(direction.cross(point - line_start)) / direction.length


def segment_length(a: Vec2, b: Vec2) -> float:
    return a.distance_to(b)


def polygon_area(points: list[Vec2]) -> float:
    """Shoelace area of a polygon (absolute value)."""

    if len(points) < 3:
        return 0.0
    total = 0.0
    for index, point in enumerate(points):
        following = points[(index + 1) % len(points)]
        total += point.x * following.y - following.x * point.y
    return abs(total) / 2.0


def signed_polygon_area(points: list[Vec2]) -> float:
    if len(points) < 3:
        return 0.0
    total = 0.0
    for index, point in enumerate(points):
        following = points[(index + 1) % len(points)]
        total += point.x * following.y - following.x * point.y
    return total / 2.0


def polygon_perimeter(points: list[Vec2]) -> float:
    if len(points) < 2:
        return 0.0
    total = 0.0
    for index, point in enumerate(points):
        total += point.distance_to(points[(index + 1) % len(points)])
    return total


def polygon_centroid(points: list[Vec2]) -> Vec2:
    """Area centroid, falling back to the vertex average for degenerate input."""

    if not points:
        return Vec2()
    area = signed_polygon_area(points)
    if abs(area) < EPSILON:
        total = Vec2()
        for point in points:
            total += point
        return total / len(points)
    factor = 0.0
    cx = 0.0
    cy = 0.0
    for index, point in enumerate(points):
        following = points[(index + 1) % len(points)]
        cross = point.cross(following)
        factor += cross
        cx += (point.x + following.x) * cross
        cy += (point.y + following.y) * cross
    factor *= 3.0
    return Vec2(cx / factor, cy / factor)


def circle_area(radius: float) -> float:
    return math.pi * radius * radius


def circle_circumference(radius: float) -> float:
    return 2.0 * math.pi * abs(radius)


def angle_degrees(first: Vec2, vertex: Vec2, second: Vec2) -> float:
    return angle_at_points(first, vertex, second)


def directed_angle(first: Vec2, vertex: Vec2, second: Vec2) -> float:
    return directed_angle_degrees(first - vertex, second - vertex)


def slope(a: Vec2, b: Vec2) -> float | None:
    """Return the slope or ``None`` for a vertical line."""

    dx = b.x - a.x
    if abs(dx) < EPSILON:
        return None
    return (b.y - a.y) / dx


def point_in_polygon(point: Vec2, polygon: list[Vec2], tolerance: float = 1e-9) -> bool:
    """Ray-casting test, with points on an edge treated as inside."""

    count = len(polygon)
    if count < 3:
        return False
    for index in range(count):
        a = polygon[index]
        b = polygon[(index + 1) % count]
        if point_segment_distance(point, a, b) <= tolerance:
            return True
    inside = False
    j = count - 1
    for i in range(count):
        pi = polygon[i]
        pj = polygon[j]
        crosses = (pi.y > point.y) != (pj.y > point.y)
        if crosses:
            denominator = pj.y - pi.y
            if abs(denominator) > EPSILON:
                x_intersection = (pj.x - pi.x) * (point.y - pi.y) / denominator + pi.x
                if point.x < x_intersection:
                    inside = not inside
        j = i
    return inside


def point_segment_distance(point: Vec2, a: Vec2, b: Vec2) -> float:
    direction = b - a
    if direction.length_squared < EPSILON:
        return point.distance_to(a)
    t = (point - a).dot(direction) / direction.length_squared
    t = max(0.0, min(1.0, t))
    return point.distance_to(a + direction * t)


def distance(a: Vec2, b: Vec2) -> float:
    return a.distance_to(b)
