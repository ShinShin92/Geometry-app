"""Launch Geometry Studio.

Usage:
    python main.py
"""

from __future__ import annotations

import os

os.environ.setdefault("KIVY_NO_ARGS", "1")

from kivy.config import Config  # noqa: E402

from geometry_app.config import (  # noqa: E402
    MIN_WINDOW_HEIGHT,
    MIN_WINDOW_WIDTH,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)

Config.set("graphics", "width", str(WINDOW_WIDTH))
Config.set("graphics", "height", str(WINDOW_HEIGHT))
Config.set("graphics", "resizable", "1")
Config.set("graphics", "minimum_width", str(MIN_WINDOW_WIDTH))
Config.set("graphics", "minimum_height", str(MIN_WINDOW_HEIGHT))

from kivymd.app import MDApp  # noqa: E402,F401  (ensures KivyMD is available)
from geometry_app.app import GeometryApp  # noqa: E402


def main() -> None:
    GeometryApp().run()


if __name__ == "__main__":
    main()
