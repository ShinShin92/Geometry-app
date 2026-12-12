"""Application state shared by the canvas, tools, inspector and agent."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from geometry_app.config import DEFAULT_SCALE, DEFAULT_SNAP_STEP
from geometry_app.core.document import Document
from geometry_app.core.shapes import GeometryObject
from geometry_app.core.vector import Vec2
from geometry_app.core.viewport import Viewport
from geometry_app.state.history import History


@dataclass
class MeasurementAnnotation:
    kind: str
    text: str
    position: Vec2


class AppState:
    def __init__(self) -> None:
        self.document = Document()
        self.history = History()
        self.viewport = Viewport(scale=DEFAULT_SCALE)
        self.selection: list[str] = []
        self.active_tool = "select"
        self.settings: dict = {
            "grid_visible": True,
            "axes_visible": True,
            "snap_grid": True,
            "snap_points": True,
            "angle_snap": False,
            "angle_step": 15.0,
            "snap_step": DEFAULT_SNAP_STEP,
            "show_labels": True,
            "sidebar_visible": True,
            "inspector_visible": True,
        }
        self.measurements: list[MeasurementAnnotation] = []
        self.cursor_world = Vec2()
        self.agent_messages: list[dict] = []

    # ------------------------------------------------------------------
    # Selection
    # ------------------------------------------------------------------
    def select(self, names: Iterable[str]) -> None:
        valid = [name for name in names if name in self.document]
        self.selection = list(dict.fromkeys(valid))

    def toggle_selection(self, name: str) -> None:
        if name in self.selection:
            self.selection.remove(name)
        elif name in self.document:
            self.selection.append(name)

    def clear_selection(self) -> None:
        self.selection = []

    def prune_selection(self) -> None:
        self.selection = [name for name in self.selection if name in self.document]

    def selected_objects(self) -> list[GeometryObject]:
        return [self.document.get(name) for name in self.selection if name in self.document]

    # ------------------------------------------------------------------
    # Undo / redo
    # ------------------------------------------------------------------
    def record_snapshot(self, snapshot: dict) -> None:
        self.history.record(snapshot)

    def push_undo(self) -> None:
        self.history.record(self.document.snapshot())

    def undo(self) -> bool:
        snapshot = self.history.undo(self.document.snapshot())
        if snapshot is None:
            return False
        self.document.restore(snapshot)
        self.prune_selection()
        return True

    def redo(self) -> bool:
        snapshot = self.history.redo(self.document.snapshot())
        if snapshot is None:
            return False
        self.document.restore(snapshot)
        self.prune_selection()
        return True

    # ------------------------------------------------------------------
    # Annotations
    # ------------------------------------------------------------------
    def add_measurement(self, kind: str, text: str, position: Vec2) -> MeasurementAnnotation:
        annotation = MeasurementAnnotation(kind=kind, text=text, position=position)
        self.measurements.append(annotation)
        return annotation

    def clear_measurements(self) -> None:
        self.measurements.clear()

    # ------------------------------------------------------------------
    # Agent chat
    # ------------------------------------------------------------------
    def add_agent_message(self, role: str, text: str) -> None:
        self.agent_messages.append({"role": role, "text": text})
        if len(self.agent_messages) > 200:
            self.agent_messages = self.agent_messages[-200:]
