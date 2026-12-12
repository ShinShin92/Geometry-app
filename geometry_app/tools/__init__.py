"""Interactive tool state machines."""

from __future__ import annotations

from geometry_app.tools.implementations import (
    AngleTool,
    AreaTool,
    CircleTool,
    CoordinatesTool,
    DistanceTool,
    IntersectionTool,
    LineTool,
    MidpointTool,
    PanTool,
    ParallelTool,
    PerpendicularTool,
    PointTool,
    PolygonTool,
    RayTool,
    SegmentTool,
    SelectTool,
)

TOOL_CLASSES = {
    "select": SelectTool,
    "pan": PanTool,
    "point": PointTool,
    "segment": SegmentTool,
    "line": LineTool,
    "ray": RayTool,
    "circle": CircleTool,
    "polygon": PolygonTool,
    "midpoint": MidpointTool,
    "intersection": IntersectionTool,
    "perpendicular": PerpendicularTool,
    "parallel": ParallelTool,
    "distance": DistanceTool,
    "angle": AngleTool,
    "area": AreaTool,
    "coordinates": CoordinatesTool,
}


def build_tools(canvas) -> dict:
    return {tool_id: tool_class(canvas) for tool_id, tool_class in TOOL_CLASSES.items()}


__all__ = ["TOOL_CLASSES", "build_tools"]
