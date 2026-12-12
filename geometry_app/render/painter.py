"""Rendering helpers for the workspace canvas."""

from __future__ import annotations

import os
from collections import OrderedDict

from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, Ellipse, Line, Mesh, Rectangle, Triangle
from kivy.metrics import sp

from geometry_app.config import PERSIAN_FONT
from geometry_app.core.vector import Vec2
from geometry_app.render.clip import clip_parametric
from geometry_app.ui import theme


class Painter:
    """Draws into a widget canvas using widget-local coordinates."""

    def __init__(self, widget):
        self.widget = widget
        self.canvas = widget.canvas
        self.offset_x = widget.x
        self.offset_y = widget.y
        self._text_cache: "OrderedDict[tuple, CoreLabel]" = OrderedDict()

    # ------------------------------------------------------------------
    # Basic primitives
    # ------------------------------------------------------------------
    def _abs(self, x: float, y: float) -> tuple[float, float]:
        return (self.offset_x + x, self.offset_y + y)

    def lines(self, segments: list[list[tuple[float, float]]], color, width: float = 1.0) -> None:
        cleaned = [item for item in segments if len(item) >= 2]
        if not cleaned:
            return
        with self.canvas:
            Color(rgba=color)
            for points in cleaned:
                Line(points=[value for point in points for value in self._abs(*point)], width=width)

    def polyline(self, points: list[tuple[float, float]], color, width: float = 1.0) -> None:
        if len(points) < 2:
            return
        with self.canvas:
            Color(rgba=color)
            Line(points=[value for point in points for value in self._abs(*point)], width=width)

    def polygon(self, points: list[tuple[float, float]], color, close: bool = True, width: float = 1.0) -> None:
        if len(points) < 2:
            return
        with self.canvas:
            Color(rgba=color)
            Line(points=[value for point in points for value in self._abs(*point)], width=width, close=close)

    def fill_polygon(self, points: list[tuple[float, float]], color) -> None:
        if len(points) < 3:
            return
        vertices = []
        for x, y in points:
            ax, ay = self._abs(x, y)
            vertices.extend((ax, ay, 0.0, 0.0, 0.0))
        indices = []
        for index in range(1, len(points) - 1):
            indices.extend((0, index, index + 1))
        with self.canvas:
            Color(rgba=color)
            Mesh(vertices=vertices, indices=indices, mode="triangles")

    def circle(self, center: tuple[float, float], radius: float, color, width: float = 1.0) -> None:
        if radius <= 0:
            return
        cx, cy = self._abs(*center)
        with self.canvas:
            Color(rgba=color)
            Line(circle=(cx, cy, radius), width=width)

    def fill_circle(self, center: tuple[float, float], radius: float, color) -> None:
        if radius <= 0:
            return
        cx, cy = self._abs(*center)
        with self.canvas:
            Color(rgba=color)
            Ellipse(pos=(cx - radius, cy - radius), size=(radius * 2, radius * 2))

    def marker(self, center: tuple[float, float], radius: float, color) -> None:
        if radius <= 0:
            return
        cx, cy = self._abs(*center)
        with self.canvas:
            Color(rgba=color)
            Ellipse(pos=(cx - radius, cy - radius), size=(radius * 2, radius * 2))

    def fill_rect(self, x: float, y: float, width: float, height: float, color) -> None:
        ax, ay = self._abs(x, y)
        with self.canvas:
            Color(rgba=color)
            Rectangle(pos=(ax, ay), size=(width, height))

    def point_marker(self, center: tuple[float, float], radius: float, color, outline=None) -> None:
        """Filled marker with an optional dark ring for contrast."""

        if radius <= 0:
            return
        cx, cy = self._abs(*center)
        with self.canvas:
            if outline is not None:
                Color(rgba=outline)
                Ellipse(pos=(cx - radius - 1.6, cy - radius - 1.6), size=((radius + 1.6) * 2, (radius + 1.6) * 2))
            Color(rgba=color)
            Ellipse(pos=(cx - radius, cy - radius), size=(radius * 2, radius * 2))

    def triangle(self, points: list[tuple[float, float]], color) -> None:
        if len(points) != 3:
            return
        with self.canvas:
            Color(rgba=color)
            Triangle(points=[value for point in points for value in self._abs(*point)])

    def dashed(self, start: tuple[float, float], end: tuple[float, float], color, width: float = 1.0, dash: float = 7.0, gap: float = 5.0) -> None:
        total = ((end[0] - start[0]) ** 2 + (end[1] - start[1]) ** 2) ** 0.5
        if total < 1e-6:
            return
        ux = (end[0] - start[0]) / total
        uy = (end[1] - start[1]) / total
        segments = []
        position = 0.0
        while position < total:
            finish = min(position + dash, total)
            segments.append(
                [
                    (start[0] + ux * position, start[1] + uy * position),
                    (start[0] + ux * finish, start[1] + uy * finish),
                ]
            )
            position += dash + gap
        self.lines(segments, color, width)

    # ------------------------------------------------------------------
    # World-space helpers
    # ------------------------------------------------------------------
    def world_point(self, point: Vec2) -> tuple[float, float]:
        return self.widget.viewport.world_to_screen(point, self.widget.size)

    def line_world(self, points: list[Vec2], color, width: float = 1.0) -> None:
        self.polyline([self.world_point(point) for point in points], color, width)

    def fill_world(self, points: list[Vec2], color) -> None:
        self.fill_polygon([self.world_point(point) for point in points], color)

    def circle_world(self, center: Vec2, radius: float, color, width: float = 1.0, fill=None) -> None:
        screen = self.world_point(center)
        pixel_radius = radius * self.widget.viewport.scale
        if fill is not None:
            self.fill_circle(screen, pixel_radius, fill)
        self.circle(screen, pixel_radius, color, width)

    def marker_world(self, point: Vec2, color, radius: float = 4.0) -> None:
        self.marker(self.world_point(point), radius, color)

    def clipped_line_world(
        self,
        origin: Vec2,
        direction: Vec2,
        color,
        width: float = 1.0,
        t_min: float = float("-inf"),
        t_max: float = float("inf"),
    ) -> None:
        viewport = self.widget.viewport
        screen_origin = viewport.world_to_screen(origin, self.widget.size)
        screen_direction = (direction.x * viewport.scale, direction.y * viewport.scale)
        clipped = clip_parametric(
            screen_origin,
            screen_direction,
            t_min,
            t_max,
            self.widget.width,
            self.widget.height,
        )
        if clipped:
            self.polyline([clipped[0], clipped[1]], color, width)

    def text(self, text: str, position: tuple[float, float], color, size: float = 11.0) -> None:
        texture = self._texture(text, size)
        if texture is None:
            return
        ax, ay = self._abs(*position)
        with self.canvas:
            Color(rgba=color)
            Rectangle(texture=texture, pos=(ax, ay), size=texture.size)

    def text_world(self, text: str, point: Vec2, color, size: float = 11.0, offset=(0, 0)) -> None:
        screen = self.world_point(point)
        self.text(text, (screen[0] + offset[0], screen[1] + offset[1]), color, size)

    # ------------------------------------------------------------------
    # Text texture cache
    # ------------------------------------------------------------------
    def _texture(self, text: str, size: float):
        if not text:
            return None
        non_latin = any(ord(character) > 127 for character in text)
        font_name = PERSIAN_FONT if non_latin and os.path.exists(PERSIAN_FONT) else None
        key = (text, round(float(size), 2), font_name)
        if key in self._text_cache:
            self._text_cache.move_to_end(key)
            label = self._text_cache[key]
            return label.texture
        try:
            label = CoreLabel(text=text, font_size=sp(size), color=(1, 1, 1, 1), font_name=font_name)
            label.refresh()
        except Exception:
            return None
        if len(self._text_cache) > 800:
            self._text_cache.popitem(last=False)
        self._text_cache[key] = label
        return label.texture
