"""Import checks for the GUI layer and consistency checks for the theme/catalog."""

from __future__ import annotations

import importlib

import pytest


def test_theme_tokens_are_consistent():
    from geometry_app.ui import theme

    assert theme.BG.startswith("#")
    assert theme.ACCENT == "#ff7a1a"
    rgba = theme.rgba(theme.ACCENT, 0.5)
    assert len(rgba) == 4
    assert rgba[3] == 0.5
    assert theme.object_color("unknown-kind") == theme.rgba(theme.TEXT)


def test_tool_catalog_is_complete():
    from geometry_app.tools.catalog import GROUPS, TOOL_ORDER, TOOLS, tool_hint, tool_label

    assert len(TOOLS) == 20
    assert sum(len(ids) for ids in TOOL_ORDER.values()) == 20
    for group, _label in GROUPS:
        assert TOOL_ORDER[group], f"group {group} must contain tools"
    assert TOOLS["select"].shortcut == "V"
    assert TOOLS["translate"].action is True
    assert tool_label("point") == "Point"
    assert "Click" in tool_hint("point")
    assert tool_label("missing") == "missing"


def test_gui_modules_import():
    modules = (
        "geometry_app.ui.theme",
        "geometry_app.ui.widgets",
        "geometry_app.ui.canvas",
        "geometry_app.ui.toolbar",
        "geometry_app.ui.sidebar",
        "geometry_app.ui.inspector",
        "geometry_app.ui.statusbar",
        "geometry_app.ui.dialogs",
        "geometry_app.ui.root",
        "geometry_app.app",
    )
    try:
        for name in modules:
            importlib.import_module(name)
    except Exception as exc:  # pragma: no cover - only on machines without a display
        pytest.skip(f"GUI modules need Kivy/window support: {exc}")
