"""Shared configuration for Geometry Studio."""

from __future__ import annotations

import os

APP_NAME = "Geometry Studio"
APP_ID = "geometry.studio"
VERSION = "1.0.0"

WINDOW_WIDTH = 1440
WINDOW_HEIGHT = 900
MIN_WINDOW_WIDTH = 1024
MIN_WINDOW_HEIGHT = 640

DEFAULT_SCALE = 48.0
MIN_SCALE = 2.0
MAX_SCALE = 2000.0
DEFAULT_SNAP_STEP = 1.0
SNAP_STEPS = (0.25, 0.5, 1.0, 2.0, 5.0, 10.0)

SCENE_FORMAT = "geometry-app.scene"
SCENE_VERSION = 1
DEFAULT_SCENE_FILE = os.path.abspath("scene.json")

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Optional font for labels that contain non-Latin (for example Persian) text.
PERSIAN_FONT = r"C:\Windows\Fonts\tahoma.ttf"
