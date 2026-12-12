"""2D line clipping used by the canvas and previews."""

from __future__ import annotations

import math


def clip_parametric(
    origin_xy: tuple[float, float],
    direction_xy: tuple[float, float],
    t_min: float,
    t_max: float,
    width: float,
    height: float,
) -> tuple[tuple[float, float], tuple[float, float]] | None:
    """Clip the parametric line ``origin + t * direction`` to a rectangle.

    Returns the two clipped endpoints in local coordinates or ``None`` when the
    line segment does not intersect the rectangle. This is a Liang-Barsky style
    slab clip with the parameter interval restricted to ``[t_min, t_max]``.
    """

    ox, oy = origin_xy
    dx, dy = direction_xy
    low = t_min
    high = t_max

    for position, direction, upper in ((ox, dx, width), (oy, dy, height)):
        if abs(direction) < 1e-12:
            if position < 0 or position > upper:
                return None
            continue
        first = (0.0 - position) / direction
        second = (upper - position) / direction
        if first > second:
            first, second = second, first
        low = max(low, first)
        high = min(high, second)
        if low > high:
            return None

    if not math.isfinite(low) or not math.isfinite(high):
        return None
    start = (ox + dx * low, oy + dy * low)
    end = (ox + dx * high, oy + dy * high)
    if abs(start[0] - end[0]) < 1e-9 and abs(start[1] - end[1]) < 1e-9:
        return None
    return (start, end)
