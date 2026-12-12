"""Shared test configuration: keep Kivy out of pytest's argument parser."""

from __future__ import annotations

import os

os.environ.setdefault("KIVY_NO_ARGS", "1")
