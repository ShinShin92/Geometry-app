"""Dialogs: help, file access, numeric transforms and destructive actions."""

from __future__ import annotations

import os

from kivy.metrics import dp, sp
from kivy.uix.scrollview import ScrollView
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.uix.dialog import (
    MDDialog,
    MDDialogButtonContainer,
    MDDialogContentContainer,
    MDDialogHeadlineText,
    MDDialogSupportingText,
)
from kivymd.uix.label import MDLabel
from kivymd.uix.textfield import MDTextField

from geometry_app.agent import HELP_TEXT
from geometry_app.config import DEFAULT_SCENE_FILE
from geometry_app.core.transforms import (
    reflect_objects,
    rotate_objects,
    scale_objects,
    translate_objects,
)
from geometry_app.core.vector import Vec2
from geometry_app.ui import theme
from geometry_app.ui.theme import rgba
from geometry_app.ui.widgets import label_font
from geometry_app.utils import clamp


SHORTCUT_TEXT = """CANVAS CONTROLS
  Left click        use the active tool / select
  Shift + click     add or remove from the selection
  Left drag         move the current selection (Select tool)
  Right / middle drag   pan the workspace
  Mouse wheel       zoom at the cursor
  Escape            cancel an in-progress construction
  Enter             close a polygon

KEYBOARD
  V select    H pan       P point      S segment   L line
  R ray       C circle    G polygon    M midpoint  D distance
  N angle     A area      T translate
  Ctrl+Z undo             Ctrl+Y redo
  Ctrl+S save             Ctrl+O open   Ctrl+N new
  Delete remove selection F fit view    Ctrl+0 reset view

DISPLAY
  The toolbar toggles grid, axes, snapping and labels. Grid and point
  snapping can be controlled independently in the left sidebar."""

NOTES_TEXT = """The agent is a deterministic rule engine that runs locally. It is not an
AI service and it makes no network calls. Every command uses the same
geometry engine and document model as the mouse tools. A failed multi-line
command is rolled back atomically, so a typo never leaves a half-built scene.

Coordinates can be written as (x,y) or x,y. Persian and Arabic digits are
accepted, and point or object names may be written with Persian letters."""


def _wrapped(text: str, width: float, color: str = theme.TEXT_DIM, size: float = 10.5, bold: bool = False) -> MDLabel:
    options = {
        "text": text,
        "theme_text_color": "Custom",
        "text_color": rgba(color),
        "font_size": sp(size),
        "bold": bold,
        "size_hint_y": None,
        "text_size": (width, None),
        "halign": "left",
        "valign": "top",
    }
    font = label_font(text)
    if font:
        options["font_name"] = font
    label = MDLabel(**options)
    label.bind(texture_size=lambda inst, value: setattr(inst, "height", max(dp(16), value[1] + dp(4))))
    return label


def _dialog(title: str, width: float = 520.0) -> MDDialog:
    dialog = MDDialog(
        MDDialogHeadlineText(
            text=title,
            theme_text_color="Custom",
            text_color=rgba(theme.TEXT),
            font_size=sp(16),
            bold=True,
        ),
        theme_bg_color="Custom",
        md_bg_color=rgba(theme.SURFACE),
        radius=[dp(4)],
    )
    return dialog


def _support(text: str) -> MDDialogSupportingText:
    label = MDDialogSupportingText(
        text=text,
        theme_text_color="Custom",
        text_color=rgba(theme.TEXT_DIM),
        font_size=sp(10.5),
    )
    return label


def _button(text: str, callback, *, filled: bool = False) -> MDButton:
    button = MDButton(
        MDButtonText(
            text=text,
            theme_text_color="Custom",
            text_color=rgba(theme.BG) if filled else rgba(theme.ACCENT_BRIGHT),
            font_size=sp(10.5),
            bold=filled,
        ),
        style="filled" if filled else "text",
        theme_bg_color="Custom",
        md_bg_color=rgba(theme.ACCENT) if filled else (0, 0, 0, 0),
        radius=[dp(2)],
        size_hint=(None, None),
        size=(dp(104), dp(36)),
    )
    button.bind(on_release=lambda *_: callback())
    return button


def _button_row(dialog: MDDialog, confirm_text: str, on_confirm) -> MDDialogButtonContainer:
    row = MDDialogButtonContainer(
        orientation="horizontal",
        spacing=dp(8),
        padding=(dp(8), dp(8), dp(8), dp(8)),
        size_hint_y=None,
        height=dp(52),
    )
    row.add_widget(MDLabel(text="", size_hint_x=1))
    row.add_widget(_button("Cancel", dialog.dismiss))
    row.add_widget(_button(confirm_text, on_confirm, filled=True))
    return row


def _field(hint: str, text: str = "", *, height: float = 60.0) -> MDTextField:
    field = MDTextField(
        hint_text=hint,
        text=text,
        mode="filled",
        multiline=False,
        font_size=sp(12),
        font_name=PERSIAN_FONT,
        fill_color_normal=rgba(theme.SURFACE_ALT),
        fill_color_focus=rgba(theme.SURFACE_HIGH),
        line_color_normal=rgba(theme.BORDER),
        line_color_focus=rgba(theme.ACCENT),
        text_color_normal=rgba(theme.TEXT),
        text_color_focus=rgba(theme.TEXT),
        size_hint_y=None,
        height=dp(height),
    )
    return field


from geometry_app.config import PERSIAN_FONT  # noqa: E402  (used by _field)


class DialogController:
    def __init__(self, app):
        self.app = app

    # ------------------------------------------------------------------
    # Help
    # ------------------------------------------------------------------
    def show_help(self) -> None:
        dialog = _dialog("Local agent and controls")
        dialog.add_widget(
            _support(
                "A deterministic, offline geometry interpreter with the same document model as the canvas."
            )
        )
        content = MDDialogContentContainer(
            orientation="vertical",
            size_hint_y=None,
            height=dp(430),
            padding=(dp(8), dp(4), dp(8), dp(4)),
            spacing=dp(6),
        )
        scroll = ScrollView(
            size_hint=(1, 1),
            bar_width=dp(2),
            bar_color=rgba(theme.ACCENT, 0.45),
            bar_inactive_color=rgba(theme.BORDER),
            scroll_type=["bars", "content"],
        )
        body = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(10),
            padding=(dp(4), dp(4), dp(10), dp(10)),
            adaptive_height=True,
        )
        body.add_widget(_wrapped(HELP_TEXT, dp(470), theme.TEXT, 10.2))
        body.add_widget(_wrapped(SHORTCUT_TEXT, dp(470), theme.TEXT_DIM, 10.0))
        body.add_widget(_wrapped(NOTES_TEXT, dp(470), theme.TEXT_MUTED, 9.8))
        scroll.add_widget(body)
        content.add_widget(scroll)
        dialog.add_widget(content)
        row = MDDialogButtonContainer(
            orientation="horizontal",
            spacing=dp(8),
            padding=(dp(8), dp(8), dp(8), dp(8)),
            size_hint_y=None,
            height=dp(52),
        )
        row.add_widget(MDLabel(text="", size_hint_x=1))
        row.add_widget(_button("Close", dialog.dismiss, filled=True))
        dialog.add_widget(row)
        dialog.open()

    # ------------------------------------------------------------------
    # File access
    # ------------------------------------------------------------------
    def _file_dialog(self, mode: str) -> None:
        dialog = _dialog("Save scene" if mode == "save" else "Open scene")
        dialog.add_widget(
            _support(
                "Scenes are JSON files written with the geometry-app.scene format. Persian names are stored as UTF-8."
            )
        )
        content = MDDialogContentContainer(
            orientation="vertical",
            size_hint_y=None,
            height=dp(140),
            padding=(dp(8), dp(4), dp(8), dp(4)),
            spacing=dp(4),
        )
        path_field = _field("Scene file path", self.app.scene_path or DEFAULT_SCENE_FILE, height=66)
        error = MDLabel(
            text="",
            theme_text_color="Custom",
            text_color=rgba(theme.DANGER),
            font_size=sp(9.5),
            size_hint_y=None,
            height=dp(20),
            valign="middle",
        )
        content.add_widget(path_field)
        content.add_widget(error)
        dialog.add_widget(content)

        def confirm():
            path = path_field.text.strip()
            if not path:
                error.text = "Enter a file path."
                return
            if mode == "save":
                ok, message = self.app.save_scene(path)
            else:
                ok, message = self.app.load_scene(path)
            if ok:
                dialog.dismiss()
            else:
                error.text = message

        path_field.bind(on_text_validate=lambda *_: confirm())
        dialog.add_widget(
            _button_row(dialog, "Save" if mode == "save" else "Open", confirm)
        )
        dialog.open()

    def save_scene(self) -> None:
        self._file_dialog("save")

    def open_scene(self) -> None:
        self._file_dialog("open")

    # ------------------------------------------------------------------
    # New scene
    # ------------------------------------------------------------------
    def confirm_clear(self) -> None:
        dialog = _dialog("Clear the scene?")
        dialog.add_widget(
            _support(
                "This removes every object, measurement and undo step. The change cannot be undone."
            )
        )
        dialog.add_widget(
            _button_row(
                dialog,
                "Clear scene",
                lambda: (self.app.clear_scene_now(), dialog.dismiss()),
            )
        )
        dialog.open()

    # ------------------------------------------------------------------
    # Numeric transforms
    # ------------------------------------------------------------------
    def show_transform(self, kind: str) -> None:
        selected = self.app.state.selected_objects()
        if not selected:
            self.app.notify("Select at least one object first.", error=True)
            return
        titles = {
            "translate": "Translate selection",
            "rotate": "Rotate selection",
            "scale": "Scale selection",
            "reflect": "Reflect selection",
        }
        dialog = _dialog(titles.get(kind, "Transform"))
        dialog.add_widget(
            _support(
                f"{len(selected)} selected object(s). Angles are in degrees; the origin is (0, 0) unless specified."
            )
        )
        content = MDDialogContentContainer(
            orientation="vertical",
            size_hint_y=None,
            padding=(dp(8), dp(4), dp(8), dp(4)),
            spacing=dp(2),
        )
        fields: dict[str, MDTextField] = {}
        if kind == "translate":
            fields["dx"] = _field("dx", "1")
            fields["dy"] = _field("dy", "1")
        elif kind == "rotate":
            fields["angle"] = _field("Angle (degrees)", "90")
            fields["cx"] = _field("Center x", "0")
            fields["cy"] = _field("Center y", "0")
        elif kind == "scale":
            fields["factor"] = _field("Scale factor", "2")
            fields["cx"] = _field("Center x", "0")
            fields["cy"] = _field("Center y", "0")
        elif kind == "reflect":
            fields["ax1"] = _field("Axis point 1 x", "0")
            fields["ay1"] = _field("Axis point 1 y", "0")
            fields["ax2"] = _field("Axis point 2 x", "1")
            fields["ay2"] = _field("Axis point 2 y", "0")
        for field in fields.values():
            content.add_widget(field)
        error = MDLabel(
            text="",
            theme_text_color="Custom",
            text_color=rgba(theme.DANGER),
            font_size=sp(9.5),
            size_hint_y=None,
            height=dp(22),
            valign="middle",
        )
        content.add_widget(error)
        content.height = dp(70 * len(fields) + 34)
        dialog.add_widget(content)

        def value(name: str) -> float:
            return float(fields[name].text.strip())

        def confirm():
            try:
                objects = self.app.state.selected_objects()
                if not objects:
                    error.text = "The selection is empty."
                    return
                if kind == "translate":
                    dx, dy = value("dx"), value("dy")
                    self.app.push_undo()
                    translate_objects(objects, dx, dy)
                    message = f"Translated the selection by ({dx:g}, {dy:g})."
                elif kind == "rotate":
                    angle = value("angle")
                    center = Vec2(value("cx"), value("cy"))
                    self.app.push_undo()
                    rotate_objects(objects, angle, center)
                    message = f"Rotated the selection by {angle:g} deg."
                elif kind == "scale":
                    factor = value("factor")
                    if abs(factor) < 1e-12:
                        raise ValueError("Scale factor must be non-zero.")
                    center = Vec2(value("cx"), value("cy"))
                    self.app.push_undo()
                    scale_objects(objects, factor, center)
                    message = f"Scaled the selection by {factor:g}."
                else:
                    first = Vec2(value("ax1"), value("ay1"))
                    second = Vec2(value("ax2"), value("ay2"))
                    if first.is_close(second):
                        raise ValueError("The reflection axis needs two distinct points.")
                    self.app.push_undo()
                    reflect_objects(objects, first, second)
                    message = "Reflected the selection across the axis."
            except ValueError as exc:
                error.text = str(exc)
                return
            dialog.dismiss()
            self.app.after_change(message)

        for field in fields.values():
            field.bind(on_text_validate=lambda *_: confirm())
        dialog.add_widget(_button_row(dialog, "Apply", confirm))
        dialog.open()

    # ------------------------------------------------------------------
    # Coordinate jump
    # ------------------------------------------------------------------
    def show_goto(self) -> None:
        dialog = _dialog("Center workspace")
        dialog.add_widget(_support("Move the viewport center to a world coordinate."))
        content = MDDialogContentContainer(
            orientation="vertical",
            size_hint_y=None,
            height=dp(140),
            padding=(dp(8), dp(4), dp(8), dp(4)),
            spacing=dp(2),
        )
        x_field = _field("x", "0")
        y_field = _field("y", "0")
        error = MDLabel(
            text="",
            theme_text_color="Custom",
            text_color=rgba(theme.DANGER),
            font_size=sp(9.5),
            size_hint_y=None,
            height=dp(20),
            valign="middle",
        )
        content.add_widget(x_field)
        content.add_widget(y_field)
        content.add_widget(error)
        dialog.add_widget(content)

        def confirm():
            try:
                x = float(x_field.text)
                y = float(y_field.text)
            except ValueError:
                error.text = "Enter numeric coordinates."
                return
            self.app.goto_coordinate(x, y)
            dialog.dismiss()

        x_field.bind(on_text_validate=lambda *_: confirm())
        y_field.bind(on_text_validate=lambda *_: confirm())
        dialog.add_widget(_button_row(dialog, "Center", confirm))
        dialog.open()
