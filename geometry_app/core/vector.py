"""Immutable 2D vector used by the geometry engine."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterator

from geometry_app.utils import EPSILON


@dataclass(frozen=True)
class Vec2:
    """A point / vector in the Cartesian plane."""

    x: float = 0.0
    y: float = 0.0

    # ------------------------------------------------------------------
    # Arithmetic
    # ------------------------------------------------------------------
    def __iter__(self) -> Iterator[float]:
        yield self.x
        yield self.y

    def __add__(self, other: "Vec2") -> "Vec2":
        return Vec2(self.x + other.x, self.y + other.y)

    def __sub__(self, other: "Vec2") -> "Vec2":
        return Vec2(self.x - other.x, self.y - other.y)

    def __mul__(self, scalar: float) -> "Vec2":
        return Vec2(self.x * scalar, self.y * scalar)

    __rmul__ = __mul__

    def __truediv__(self, scalar: float) -> "Vec2":
        if abs(scalar) < EPSILON:
            raise ZeroDivisionError("Cannot divide a vector by zero")
        return Vec2(self.x / scalar, self.y / scalar)

    def __neg__(self) -> "Vec2":
        return Vec2(-self.x, -self.y)

    # ------------------------------------------------------------------
    # Products and lengths
    # ------------------------------------------------------------------
    def dot(self, other: "Vec2") -> float:
        return self.x * other.x + self.y * other.y

    def cross(self, other: "Vec2") -> float:
        return self.x * other.y - self.y * other.x

    @property
    def length_squared(self) -> float:
        return self.x * self.x + self.y * self.y

    @property
    def length(self) -> float:
        return math.hypot(self.x, self.y)

    def distance_to(self, other: "Vec2") -> float:
        return (self - other).length

    def normalized(self) -> "Vec2":
        length = self.length
        if length < EPSILON:
            return Vec2(0.0, 0.0)
        return Vec2(self.x / length, self.y / length)

    def perpendicular(self) -> "Vec2":
        """Return the vector rotated 90 degrees counter-clockwise."""

        return Vec2(-self.y, self.x)

    # ------------------------------------------------------------------
    # Angles
    # ------------------------------------------------------------------
    @property
    def angle_radians(self) -> float:
        return math.atan2(self.y, self.x)

    @property
    def angle_degrees(self) -> float:
        return math.degrees(self.angle_radians) % 360.0

    # ------------------------------------------------------------------
    # Transforms
    # ------------------------------------------------------------------
    def rotated(self, degrees: float, center: "Vec2 | None" = None) -> "Vec2":
        center = center or Vec2()
        radians = math.radians(degrees)
        cos_a = math.cos(radians)
        sin_a = math.sin(radians)
        dx = self.x - center.x
        dy = self.y - center.y
        return Vec2(
            center.x + dx * cos_a - dy * sin_a,
            center.y + dx * sin_a + dy * cos_a,
        )

    def scaled(self, factor: float, center: "Vec2 | None" = None) -> "Vec2":
        center = center or Vec2()
        return Vec2(
            center.x + (self.x - center.x) * factor,
            center.y + (self.y - center.y) * factor,
        )

    def reflected(self, axis_start: "Vec2", axis_end: "Vec2") -> "Vec2":
        """Reflect this point across the line through ``axis_start``/``axis_end``."""

        direction = axis_end - axis_start
        if direction.length_squared < EPSILON:
            return self
        t = (self - axis_start).dot(direction) / direction.length_squared
        projection = axis_start + direction * t
        return projection * 2.0 - self

    def lerp(self, other: "Vec2", t: float) -> "Vec2":
        return Vec2(self.x + (other.x - self.x) * t, self.y + (other.y - self.y) * t)

    def is_close(self, other: "Vec2", tolerance: float = EPSILON) -> bool:
        return self.distance_to(other) <= tolerance

    def as_tuple(self) -> tuple[float, float]:
        return (self.x, self.y)


# ----------------------------------------------------------------------
# Free functions
# ----------------------------------------------------------------------
def distance(a: Vec2, b: Vec2) -> float:
    return a.distance_to(b)


def midpoint(a: Vec2, b: Vec2) -> Vec2:
    return Vec2((a.x + b.x) / 2.0, (a.y + b.y) / 2.0)


def smallest_angle_degrees(a: Vec2, b: Vec2) -> float:
    """Unsigned angle between two vectors, in degrees (0..180)."""

    denominator = a.length * b.length
    if denominator < EPSILON:
        return 0.0
    cosine = max(-1.0, min(1.0, a.dot(b) / denominator))
    return math.degrees(math.acos(cosine))


def directed_angle_degrees(a: Vec2, b: Vec2) -> float:
    """Counter-clockwise angle from ``a`` to ``b`` in degrees (0..360)."""

    if a.length < EPSILON or b.length < EPSILON:
        return 0.0
    return math.degrees(math.atan2(a.cross(b), a.dot(b))) % 360.0


def angle_at_points(first: Vec2, vertex: Vec2, second: Vec2) -> float:
    """Angle formed at ``vertex`` by the rays to ``first`` and ``second``."""

    return smallest_angle_degrees(first - vertex, second - vertex)
