"""Snapping and alignment helpers."""

from __future__ import annotations

import math

from geometry_app.core.vector import Vec2
from geometry_app.utils import EPSILON


def snap_to_grid(point: Vec2, step: float) -> Vec2:
    if step <= EPSILON:
        return point
    return Vec2(round(point.x / step) * step, round(point.y / step) * step)


def nearest_point(points, target: Vec2, tolerance: float, skip_auxiliary: bool = True):
    best = None
    best_distance = tolerance
    for point in points:
        if skip_auxiliary and getattr(point, "auxiliary", False):
            continue
        distance = point.pos.distance_to(target)
        if distance <= best_distance:
            best = point
            best_distance = distance
    return best


def constrain_angle(origin: Vec2, target: Vec2, step_degrees: float = 15.0) -> Vec2:
    """Snap the direction of ``origin -> target`` to angular increments."""

    delta = target - origin
    if delta.length < EPSILON or step_degrees <= 0:
        return target
    length = delta.length
    angle = math.degrees(math.atan2(delta.y, delta.x))
    snapped = round(angle / step_degrees) * step_degrees
    radians = math.radians(snapped)
    return origin + Vec2(math.cos(radians) * length, math.sin(radians) * length)


def length_for_angle(origin: Vec2, target: Vec2) -> float:
    return origin.distance_to(target)
