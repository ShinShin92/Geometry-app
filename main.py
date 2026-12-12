"""Launch Geometry Studio.

Usage:
    python main.py
"""

from __future__ import annotations

import os
import sys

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
# Use a custom title bar on Windows so buttons/dragging are fully controllable.
# Disable Kivy's default multitouch emulation (red right-click dots) which
# conflicts with our custom right-click/middle-click canvas interactions.
Config.set("input", "mouse", "mouse,disable_multitouch")
if sys.platform.startswith("win"):
    Config.set("graphics", "borderless", "1")

from kivymd.app import MDApp  # noqa: E402,F401  (ensures KivyMD is available)
from geometry_app.app import GeometryApp  # noqa: E402


def main() -> None:
    GeometryApp().run()


if __name__ == "__main__":
    main()
