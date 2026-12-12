"""Pure Cartesian viewport math (no Kivy imports, easy to test)."""

from __future__ import annotations

import math

from geometry_app.utils import EPSILON

NICE_MANTISSAS = (1.0, 2.0, 5.0)


def nice_step(raw: float) -> float:
    """Round ``raw`` up to the next 1-2-5 decade value."""

    if raw <= 0 or not math.isfinite(raw):
        return 1.0
    exponent = math.floor(math.log10(raw))
    base = 10.0 ** exponent
    for mantissa in NICE_MANTISSAS:
        step = mantissa * base
        if step >= raw - EPSILON:
            return step
    return 10.0 * base


def next_nice(raw: float) -> float:
    return nice_step(raw)


def grid_steps(scale: float, min_spacing: float = 64.0) -> tuple[float, float]:
    """Return (minor, major) grid steps for a pixels-per-unit scale."""

    if scale <= 0:
        return (1.0, 5.0)
    minor = nice_step(min_spacing / scale)
    major = next_nice(minor * 4.0)
    if major <= minor:
        major = minor * 5.0
    return (minor, major)


def format_tick(value: float, step: float) -> str:
    if abs(value) < step * 1e-6:
        value = 0.0
    if step <= 0:
        return f"{value:g}"
    decimals = max(0, -int(math.floor(math.log10(step))))
    if abs(value) >= 1e7:
        return f"{value:.2e}"
    return f"{value:.{decimals}f}"


class Viewport:
    """Maps world coordinates to widget-local pixel coordinates."""

    def __init__(self, scale: float = 48.0, center: "Vec2Like" = None) -> None:
        from geometry_app.core.vector import Vec2

        self.scale = float(scale)
        self.center = center if center is not None else Vec2()
        # Sensible zoom limits for this app's pixel-per-unit scale.
        self.min_scale = 4.0
        self.max_scale = 4000.0

    # ------------------------------------------------------------------
    # Mapping
    # ------------------------------------------------------------------
    def world_to_screen(self, point, size: tuple[float, float]) -> tuple[float, float]:
        width, height = size
        return (
            width / 2.0 + (point.x - self.center.x) * self.scale,
            height / 2.0 + (point.y - self.center.y) * self.scale,
        )

    def screen_to_world(self, x: float, y: float, size: tuple[float, float]):
        from geometry_app.core.vector import Vec2

        width, height = size
        return Vec2(
            self.center.x + (x - width / 2.0) / self.scale,
            self.center.y + (y - height / 2.0) / self.scale,
        )

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------
    def pan_pixels(self, dx: float, dy: float) -> None:
        self.center = self.center + type(self.center)(-dx / self.scale, -dy / self.scale)

    def pan_world(self, dx: float, dy: float) -> None:
        self.center = self.center + type(self.center)(-dx, -dy)

    def zoom_at(self, factor: float, screen_point: tuple[float, float], size: tuple[float, float]) -> None:
        if factor <= 0:
            return
        anchor = self.screen_to_world(screen_point[0], screen_point[1], size)
        new_scale = max(self.min_scale, min(self.max_scale, self.scale * factor))
        if abs(new_scale - self.scale) < EPSILON:
            return
        self.scale = new_scale
        width, height = size
        self.center = type(self.center)(
            anchor.x - (screen_point[0] - width / 2.0) / self.scale,
            anchor.y - (screen_point[1] - height / 2.0) / self.scale,
        )

    def zoom_center(self, factor: float, size: tuple[float, float]) -> None:
        self.zoom_at(factor, (size[0] / 2.0, size[1] / 2.0), size)

    def reset(self) -> None:
        from geometry_app.core.vector import Vec2

        self.center = Vec2()
        self.scale = 48.0

    def set_scale(self, scale: float) -> None:
        self.scale = max(self.min_scale, min(self.max_scale, float(scale)))

    def fit(self, bounds: tuple[float, float, float, float] | None, size: tuple[float, float], padding: float = 72.0) -> None:
        from geometry_app.core.vector import Vec2

        if not bounds:
            self.reset()
            return
        min_x, min_y, max_x, max_y = bounds
        width = max(max_x - min_x, 1e-6)
        height = max(max_y - min_y, 1e-6)
        available_w = max(40.0, size[0] - padding * 2.0)
        available_h = max(40.0, size[1] - padding * 2.0)
        if width < 1e-6 and height < 1e-6:
            scale = 48.0
        else:
            scale = min(available_w / width, available_h / height)
        self.scale = max(self.min_scale, min(self.max_scale, scale))
        self.center = Vec2((min_x + max_x) / 2.0, (min_y + max_y) / 2.0)

    def snapshot(self) -> dict:
        return {"scale": self.scale, "center": [self.center.x, self.center.y]}

    def restore(self, data: dict) -> None:
        from geometry_app.core.vector import Vec2

        try:
            self.scale = max(self.min_scale, min(self.max_scale, float(data.get("scale", self.scale))))
            center = data.get("center", [self.center.x, self.center.y])
            self.center = Vec2(float(center[0]), float(center[1]))
        except (TypeError, ValueError, IndexError):
            pass


Vec2Like = "Vec2"
