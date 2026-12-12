"""Visual tokens for the orange / black Geometry Studio theme."""

from __future__ import annotations

from kivy.utils import get_color_from_hex

# Core palette ---------------------------------------------------------
BG = "#070708"
SURFACE = "#0f0f12"
SURFACE_ALT = "#151519"
SURFACE_HIGH = "#1c1c21"
BORDER = "#2a2a31"
BORDER_SOFT = "#1d1d22"
TEXT = "#f3f3f5"
TEXT_DIM = "#a3a3ad"
TEXT_MUTED = "#6d6d78"
ACCENT = "#ff7a1a"
ACCENT_BRIGHT = "#ffa054"
ACCENT_DARK = "#a84a08"
DANGER = "#ff5f5f"
SUCCESS = "#6fe0b0"
MEASURE = "#79e2c0"

OBJECT_COLORS = {
    "point": "#ffa054",
    "segment": "#e9e9ee",
    "line": "#a8a8b3",
    "ray": "#c3c3cc",
    "circle": "#ff8a2a",
    "polygon": "#ff7a1a",
    "angle": "#ffb46b",
}

GRID_MINOR = (1.0, 1.0, 1.0, 0.045)
GRID_MAJOR = (1.0, 1.0, 1.0, 0.095)
AXIS = (1.0, 0.478, 0.102, 0.55)
AXIS_BRIGHT = (1.0, 0.478, 0.102, 0.9)
SELECTION = (1.0, 0.478, 0.102, 0.25)
SELECTION_BRIGHT = (1.0, 0.627, 0.329, 1.0)


def rgba(color: str | tuple, alpha: float | None = None) -> tuple[float, float, float, float]:
    """Convert a hex string or tuple to an RGBA tuple."""

    if isinstance(color, str):
        value = tuple(get_color_from_hex(color))
    else:
        value = tuple(color)
    if len(value) == 3:
        value = (value[0], value[1], value[2], 1.0)
    if alpha is not None:
        value = (value[0], value[1], value[2], alpha)
    return value


def object_color(kind: str) -> tuple[float, float, float, float]:
    return rgba(OBJECT_COLORS.get(kind, TEXT))


# Geometry fonts -------------------------------------------------------
FONT_SIZE_SMALL = 10.0
FONT_SIZE_BODY = 12.0
FONT_SIZE_TITLE = 15.0
