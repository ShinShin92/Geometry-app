"""Small numeric helpers shared across the application."""

from __future__ import annotations

EPSILON = 1e-9


def is_close(a: float, b: float, tolerance: float = EPSILON) -> bool:
    return abs(a - b) <= tolerance


def clamp(value: float, low: float, high: float) -> float:
    if value < low:
        return low
    if value > high:
        return high
    return value


def format_number(value: float, decimals: int = 3) -> str:
    """Format a number for the UI without trailing zeros."""

    if abs(value) < 1e-12:
        value = 0.0
    if abs(value) >= 1e7 or (value != 0 and abs(value) < 1e-4):
        return f"{value:.3e}"
    text = f"{value:.{decimals}f}".rstrip("0").rstrip(".")
    return text if text not in ("", "-0") else "0"
