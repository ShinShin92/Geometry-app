"""Allow ``python -m geometry_app``."""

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
if sys.platform.startswith("win"):
    Config.set("graphics", "borderless", "1")

from geometry_app.app import GeometryApp  # noqa: E402


def main() -> None:
    GeometryApp().run()


if __name__ == "__main__":
    main()
