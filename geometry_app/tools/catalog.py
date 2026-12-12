"""Tool catalog shared by the toolbar, sidebar and canvas."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ToolDef:
    id: str
    label: str
    icon: str
    group: str
    hint: str
    action: bool = False
    shortcut: str = ""


GROUPS = (
    ("selection", "Selection"),
    ("construct", "Construction"),
    ("measure", "Measurements"),
    ("transform", "Transforms"),
)

TOOLS: dict[str, ToolDef] = {}
TOOL_ORDER: dict[str, list[str]] = {group: [] for group, _label in GROUPS}


def _add(tool: ToolDef) -> None:
    TOOLS[tool.id] = tool
    TOOL_ORDER[tool.group].append(tool.id)


_add(ToolDef("select", "Select / move", "cursor-default", "selection", "Click an object to select. Drag to move. Shift-click adds to the selection.", shortcut="V"))
_add(ToolDef("pan", "Pan view", "cursor-move", "selection", "Drag to pan the workspace. Right or middle mouse also pans from any tool.", shortcut="H"))

_add(ToolDef("point", "Point", "vector-point", "construct", "Click to place a point. Snaps to the grid and existing points.", shortcut="P"))
_add(ToolDef("segment", "Segment", "vector-line", "construct", "Click two points to create a segment.", shortcut="S"))
_add(ToolDef("line", "Line", "slash-forward", "construct", "Click two points to create an infinite line.", shortcut="L"))
_add(ToolDef("ray", "Ray", "ray-start-arrow", "construct", "Click an origin, then a point the ray passes through.", shortcut="R"))
_add(ToolDef("circle", "Circle", "circle-outline", "construct", "Click a center, then a radius point.", shortcut="C"))
_add(ToolDef("polygon", "Polygon", "vector-polyline", "construct", "Click vertices. Click the first point, double-click or press Enter to close.", shortcut="G"))
_add(ToolDef("midpoint", "Midpoint", "set-center", "construct", "Click two existing points to create their midpoint.", shortcut="M"))
_add(ToolDef("intersection", "Intersection", "vector-intersection", "construct", "Click two shapes to create their intersection points."))
_add(ToolDef("perpendicular", "Perpendicular", "arrow-expand-vertical", "construct", "Click a line or segment, then a point for the perpendicular line."))
_add(ToolDef("parallel", "Parallel", "arrow-expand-horizontal", "construct", "Click a line or segment, then a point for a parallel line."))

_add(ToolDef("distance", "Distance", "ruler", "measure", "Click two points or positions to measure a distance.", shortcut="D"))
_add(ToolDef("angle", "Angle", "angle-acute", "measure", "Click three points (first, vertex, last) to build and measure an angle.", shortcut="N"))
_add(ToolDef("area", "Area", "shape-polygon-plus", "measure", "Click a polygon or circle to measure it.", shortcut="A"))
_add(ToolDef("coordinates", "Coordinates", "crosshairs-gps", "measure", "Click a point or position to read its coordinates."))

_add(ToolDef("translate", "Translate", "arrow-left-right", "transform", "Move the selection by a numeric offset.", action=True, shortcut="T"))
_add(ToolDef("rotate", "Rotate", "rotate-right", "transform", "Rotate the selection about a point.", action=True))
_add(ToolDef("scale", "Scale", "arrow-expand-all", "transform", "Scale the selection about a point.", action=True))
_add(ToolDef("reflect", "Reflect", "flip-horizontal", "transform", "Reflect the selection across a line.", action=True))


def group_title(group: str) -> str:
    for key, label in GROUPS:
        if key == group:
            return label
    return group


def tools_in_group(group: str) -> list[ToolDef]:
    return [TOOLS[tool_id] for tool_id in TOOL_ORDER[group]]


def tool_label(tool_id: str) -> str:
    tool = TOOLS.get(tool_id)
    return tool.label if tool else tool_id


def tool_hint(tool_id: str) -> str:
    tool = TOOLS.get(tool_id)
    return tool.hint if tool else ""
