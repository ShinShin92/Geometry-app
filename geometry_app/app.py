"""KivyMD application controller for Geometry Studio."""

from __future__ import annotations

import json
import os
import sys

from kivy.clock import Clock
from kivy.core.window import Window
from kivymd.app import MDApp

from geometry_app import platform_win
from geometry_app.agent import Agent
from geometry_app.config import (
    APP_NAME,
    DEFAULT_SCENE_FILE,
    MIN_WINDOW_HEIGHT,
    MIN_WINDOW_WIDTH,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from geometry_app.core.document import Document, DocumentError
from geometry_app.core.vector import Vec2
from geometry_app.state import AppState
from geometry_app.tools.catalog import TOOLS, tool_hint, tool_label
from geometry_app.ui import theme
from geometry_app.ui.dialogs import DialogController
from geometry_app.ui.root import GeometryRoot
from geometry_app.ui.widgets import label_font
from geometry_app.utils import format_number

WELCOME_MESSAGE = (
    "Local rule engine ready. Type  help  for the command reference, or try:\n"
    "point A 3 4\n"
    "segment A B"
)

TOOL_SHORTCUTS = {
    "v": "select",
    "h": "pan",
    "p": "point",
    "s": "segment",
    "l": "line",
    "r": "ray",
    "c": "circle",
    "g": "polygon",
    "m": "midpoint",
    "d": "distance",
    "n": "angle",
    "a": "area",
}


class GeometryApp(MDApp):
    title = APP_NAME

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.state = AppState()
        self.agent = Agent(self.state.document)
        self.dialogs = DialogController(self)
        self.scene_path = DEFAULT_SCENE_FILE
        self.shift_down = False
        self.ui: GeometryRoot | None = None
        self.cursor_in_canvas = False
        self.state.add_agent_message("agent", WELCOME_MESSAGE)

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    def build(self):
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "Orange"
        self.ui = GeometryRoot(self)
        return self.ui

    def on_start(self):
        Window.minimum_height = MIN_WINDOW_HEIGHT
        Window.minimum_width = MIN_WINDOW_WIDTH
        # Providers are started *before* the main loop but *after* App.on_start,
        # so the early Config.set() in main.py/__main__.py is the primary switch.
        # Also force the flag once the event loop signals that its providers are
        # running, which covers alternative launch paths (IDE, -m, tests).
        try:
            from kivy.base import EventLoop

            EventLoop.bind(on_start=self._on_event_loop_start)
        except Exception:
            pass
        Clock.schedule_once(lambda _dt: self._disable_multitouch_emulation(), 0)
        Clock.schedule_once(lambda _dt: self._disable_multitouch_emulation(), 0.1)
        if Window.width < MIN_WINDOW_WIDTH or Window.height < MIN_WINDOW_HEIGHT:
            Window.size = (max(WINDOW_WIDTH, MIN_WINDOW_WIDTH), max(WINDOW_HEIGHT, MIN_WINDOW_HEIGHT))
        Window.bind(on_key_down=self.on_key_down, on_key_up=self.on_key_up)
        Window.bind(mouse_pos=self.ui.canvas_widget.on_mouse_pos)
        Window.bind(mouse_pos=self.ui.toolbar.on_mouse_pos)
        Window.bind(size=self._on_window_resize)
        if platform_win.is_windows():
            # Apply Win32 styles after the SDL window exists so taskbar/min-max work.
            Clock.schedule_once(lambda _dt: platform_win.ensure_taskbar_styles(), 0)
            Clock.schedule_once(lambda _dt: platform_win.ensure_taskbar_styles(), 0.2)
            # Bring the window to the foreground so the first click on a custom
            # window control is not consumed by Windows' activation click.
            Clock.schedule_once(lambda _dt: platform_win.focus_window(), 0)
            Clock.schedule_once(lambda _dt: platform_win.focus_window(), 0.25)
        self.ui.canvas_widget.set_tool(self.state.active_tool)
        self.ui.sidebar.refresh()
        self.ui.status.hint_label.text = tool_hint(self.state.active_tool)
        self.set_status_message("Ready. Select a tool or type a command.")
        self.update_status()
        self._relayout()
        Clock.schedule_once(lambda _dt: self._relayout(), 0.02)
        Clock.schedule_once(lambda _dt: self.ui.canvas_widget.request_redraw(), 0.1)

    def _on_event_loop_start(self, *_args) -> None:
        """Fires once Kivy's input providers exist and have been started."""
        self._disable_multitouch_emulation()

    def _disable_multitouch_emulation(self) -> None:
        """Turn off Kivy's built-in multitouch emulation (red touch dots).

        Middle/right mouse drags normally create a simulated touch whose red
        circle stays on screen after release.  The provider flag is the exact
        switch that draws it, so disabling it here is independent of whether
        the launch entry point applied the config early enough.
        """
        try:
            from kivy.base import EventLoop
            from kivy.input.providers.mouse import MouseMotionEventProvider

            for provider in getattr(EventLoop, "input_providers", []):
                if isinstance(provider, MouseMotionEventProvider):
                    provider.disable_multitouch = True
                    for touch in list(provider.touches.values()):
                        try:
                            touch.clear_graphics(Window)
                        except Exception:
                            pass
        except Exception:
            pass

    def _relayout(self) -> None:
        """Force the initial layout; the first pre-loop trigger can be missed."""
        if self.ui is None:
            return
        self.ui.do_layout()
        self.ui.main.do_layout()
        self.ui.body.do_layout()

    def _on_window_resize(self, *_args) -> None:
        Clock.schedule_once(lambda _dt: self._relayout(), 0)
        if self.ui is not None:
            self.ui.toolbar.refresh_window_controls()

    def on_stop(self):
        try:
            from kivy.base import EventLoop

            EventLoop.unbind(on_start=self._on_event_loop_start)
        except Exception:
            pass
        try:
            Window.unbind(on_key_down=self.on_key_down, on_key_up=self.on_key_up)
            Window.unbind(mouse_pos=self.ui.canvas_widget.on_mouse_pos)
            if self.ui is not None:
                Window.unbind(mouse_pos=self.ui.toolbar.on_mouse_pos)
            Window.unbind(size=self._on_window_resize)
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Window controls (Windows borderless title bar)
    # ------------------------------------------------------------------
    def minimize_window(self) -> None:
        if platform_win.is_windows():
            platform_win.minimize_window()
        else:
            try:
                Window.minimize()
            except Exception:
                pass

    def toggle_maximize_window(self) -> None:
        if platform_win.is_windows():
            platform_win.toggle_maximize_restore()
            if self.ui is not None:
                self.ui.toolbar.refresh_window_controls()
                # Win32 state can settle asynchronously; resync icon.
                Clock.schedule_once(lambda _dt: self.ui.toolbar.refresh_window_controls(), 0.15)
                Clock.schedule_once(lambda _dt: self.ui.toolbar.refresh_window_controls(), 0.4)
        else:
            try:
                Window.maximize()
            except Exception:
                pass
            if self.ui is not None:
                self.ui.toolbar.refresh_window_controls()

    def close_window(self) -> None:
        if platform_win.is_windows():
            if platform_win.close_window():
                # Posting SC_CLOSE normally makes SDL quit the loop; keep a
                # fallback so a custom/borderless window can never stay alive.
                Clock.schedule_once(lambda _dt: self.stop(), 0.6)
                return
        self.stop()

    # ------------------------------------------------------------------
    # Tools and settings
    # ------------------------------------------------------------------
    def select_tool(self, tool_id: str) -> None:
        tool = TOOLS.get(tool_id)
        if tool is None:
            return
        if tool.action:
            action = {
                "translate": self.show_translate_dialog,
                "rotate": self.show_rotate_dialog,
                "scale": self.show_scale_dialog,
                "reflect": self.show_reflect_dialog,
            }.get(tool_id)
            if action:
                action()
            return
        self.state.active_tool = tool_id
        self.ui.canvas_widget.set_tool(tool_id)
        self.ui.sidebar.refresh()
        self.ui.status.hint_label.text = tool.hint
        self.set_status_message(tool.hint)
        self.update_status()

    def set_setting(self, key: str, value) -> None:
        self.state.settings[key] = value
        if key == "sidebar_visible":
            self.ui.apply_layout()
        else:
            self.ui.canvas_widget.request_redraw()
        self.ui.toolbar.refresh()
        self.ui.sidebar.refresh_settings()
        if key in ("grid_visible", "axes_visible", "show_labels"):
            self.set_status_message(f"{key.replace('_', ' ').capitalize()}: {'on' if value else 'off'}.")
        self.update_status()

    def toggle_setting(self, key: str) -> None:
        self.set_setting(key, not bool(self.state.settings.get(key, True)))

    def toggle_sidebar(self) -> None:
        self.toggle_setting("sidebar_visible")

    # ------------------------------------------------------------------
    # View controls
    # ------------------------------------------------------------------
    def zoom(self, factor: float) -> None:
        canvas = self.ui.canvas_widget
        if canvas.width <= 1 or canvas.height <= 1:
            self.state.viewport.set_scale(self.state.viewport.scale * factor)
        else:
            self.state.viewport.zoom_center(factor, canvas.size)
        canvas.request_redraw()
        self.update_status()

    def reset_view(self) -> None:
        self.state.viewport.reset()
        self.ui.canvas_widget.request_redraw()
        self.set_status_message("View reset to the origin.")
        self.update_status()

    def fit_view(self) -> None:
        bounds = self.state.document.bounds()
        self.state.viewport.fit(bounds, self.ui.canvas_widget.size or (WINDOW_WIDTH, WINDOW_HEIGHT))
        self.ui.canvas_widget.request_redraw()
        self.set_status_message("Fitted the scene in the workspace.")
        self.update_status()

    def focus_selection(self) -> None:
        boxes = []
        for obj in self.state.selected_objects():
            box = obj.bounds()
            if box is not None:
                boxes.append(box)
        if not boxes:
            self.notify("The selection has no drawable bounds.", error=True)
            return
        bounds = (
            min(box[0] for box in boxes),
            min(box[1] for box in boxes),
            max(box[2] for box in boxes),
            max(box[3] for box in boxes),
        )
        self.state.viewport.fit(bounds, self.ui.canvas_widget.size, padding=120.0)
        self.ui.canvas_widget.request_redraw()
        self.set_status_message("Focused the selected geometry.")
        self.update_status()

    def goto_coordinate(self, x: float, y: float) -> None:
        self.state.viewport.center = Vec2(x, y)
        self.ui.canvas_widget.request_redraw()
        self.set_status_message(f"Centered the view at ({format_number(x)}, {format_number(y)}).")
        self.update_status()

    # ------------------------------------------------------------------
    # History and document changes
    # ------------------------------------------------------------------
    def push_undo(self) -> None:
        self.state.push_undo()
        self.ui.toolbar.refresh()

    def undo(self) -> None:
        if not self.state.undo():
            self.notify("Nothing to undo.", error=True)
            return
        self.state.clear_measurements()
        self.refresh_after_change()
        self.set_status_message("Undo.")
        self.update_status()

    def redo(self) -> None:
        if not self.state.redo():
            self.notify("Nothing to redo.", error=True)
            return
        self.state.clear_measurements()
        self.refresh_after_change()
        self.set_status_message("Redo.")
        self.update_status()

    def after_change(self, message: str = "") -> None:
        self.state.prune_selection()
        self.refresh_after_change()
        if message:
            self.set_status_message(message)
        self.update_status()

    def refresh_after_change(self) -> None:
        self.ui.canvas_widget.request_redraw()
        self.ui.sidebar.refresh()
        self.ui.toolbar.refresh()

    def selection_changed(self) -> None:
        # The Inspector was removed; keep the status-bar selection count fresh.
        self.update_status()

    def delete_selection(self) -> None:
        if not self.state.selection:
            self.notify("Select one or more objects to delete.", error=True)
            return
        names = list(self.state.selection)
        self.push_undo()
        removed = self.state.document.remove_many(names, ignore_missing=True)
        self.state.clear_selection()
        self.after_change(f"Removed {len(removed)} object(s): {', '.join(removed)}.")
        self.ui.status.hint_label.text = tool_hint(self.state.active_tool)

    def new_scene(self) -> None:
        self.dialogs.confirm_clear()

    def clear_scene(self) -> None:
        self.dialogs.confirm_clear()

    def clear_scene_now(self) -> None:
        self.state.document.clear()
        self.state.clear_selection()
        self.state.clear_measurements()
        self.state.history.clear()
        self.refresh_after_change()
        self.set_status_message("Scene cleared.")
        self.notify("The scene is empty.")

    # ------------------------------------------------------------------
    # Files
    # ------------------------------------------------------------------
    def show_help(self) -> None:
        self.dialogs.show_help()

    def show_translate_dialog(self) -> None:
        self.dialogs.show_transform("translate")

    def show_rotate_dialog(self) -> None:
        self.dialogs.show_transform("rotate")

    def show_scale_dialog(self) -> None:
        self.dialogs.show_transform("scale")

    def show_reflect_dialog(self) -> None:
        self.dialogs.show_transform("reflect")

    def save_scene_dialog(self) -> None:
        self.dialogs.save_scene()

    def open_scene_dialog(self) -> None:
        self.dialogs.open_scene()

    def save_scene(self, path: str) -> tuple[bool, str]:
        path = os.path.expanduser(path.strip())
        if not path:
            return False, "Enter a file path."
        parent = os.path.dirname(os.path.abspath(path))
        if not os.path.isdir(parent):
            return False, "The folder does not exist."
        try:
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(self.state.document.to_dict(), handle, ensure_ascii=False, indent=2)
        except OSError as exc:
            return False, f"Could not save: {exc}"
        self.scene_path = path
        self.set_status_message(f"Saved {os.path.basename(path)}.")
        self.notify(f"Scene saved to {path}")
        return True, "Saved"

    def load_scene(self, path: str) -> tuple[bool, str]:
        path = os.path.expanduser(path.strip())
        if not path:
            return False, "Enter a file path."
        if not os.path.isfile(path):
            return False, "The file does not exist."
        try:
            with open(path, "r", encoding="utf-8-sig") as handle:
                data = json.load(handle)
            document = Document.from_dict(data)
        except (OSError, json.JSONDecodeError, DocumentError, ValueError) as exc:
            return False, f"Could not open: {exc}"
        self.state.document.restore(document.to_dict())
        self.state.clear_selection()
        self.state.clear_measurements()
        self.state.history.clear()
        self.scene_path = path
        self.refresh_after_change()
        Clock.schedule_once(lambda _dt: self.fit_view(), 0.05)
        self.set_status_message(f"Opened {os.path.basename(path)}.")
        self.notify(f"Scene loaded from {path}")
        return True, "Loaded"

    # ------------------------------------------------------------------
    # Agent
    # ------------------------------------------------------------------
    def agent_submit(self, text: str) -> None:
        text = (text or "").strip()
        if not text:
            return
        self.state.add_agent_message("user", text)
        if text.lower() in ("help", "?"):
            self.show_help()
            reply = "Opened the local command reference."
            self.state.add_agent_message("agent", reply)
            self.set_status_message(reply)
            return

        before = self.state.document.snapshot()
        response = self.agent.execute(text)
        if response.changed:
            self.state.history.record(before)
            self.state.clear_measurements()
            self.state.prune_selection()
            self.refresh_after_change()
        role = "agent" if response.ok else "error"
        self.state.add_agent_message(role, response.message)
        if response.ok:
            first = response.message.strip().splitlines()[0] if response.message.strip() else "Done."
            self.set_status_message(first)
            self.update_status()
        else:
            error = response.data.get("error") or response.message
            self.notify(str(error), error=True)
            self.set_status_message(str(error).splitlines()[0])

    def clear_agent_chat(self) -> None:
        self.state.agent_messages.clear()
        self.state.add_agent_message(
            "agent",
            "Chat cleared. The geometry engine is unchanged. Type  help  for commands.",
        )
        self.set_status_message("Agent conversation cleared.")

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------
    def set_status_message(self, text: str) -> None:
        self.ui.status.message_label.text = text
        font = label_font(text)
        self.ui.status.message_label.font_name = font or self.ui.status.default_font_name

    def _cursor_status_text(self, world: Vec2 | None) -> str:
        percent = round(self.state.viewport.scale / 48.0 * 100)
        tool = tool_label(self.state.active_tool)
        if world is None:
            return f"X: -- | Y: -- | Zoom: {percent}% | Tool: {tool}"
        return (
            f"X: {format_number(world.x, 2)} | Y: {format_number(world.y, 2)} | "
            f"Zoom: {percent}% | Tool: {tool}"
        )

    def update_status(self) -> None:
        if self.ui is None:
            return
        counts = self.state.document.counts()
        selected = len(self.state.selection)
        world = self.state.cursor_world if getattr(self, "cursor_in_canvas", False) else None
        self.ui.status.coords_label.text = self._cursor_status_text(world)
        self.ui.status.counts_label.text = f"{counts['objects']} obj  /  {selected} sel"
        percent = round(self.state.viewport.scale / 48.0 * 100)
        self.ui.status.zoom_label.text = f"{percent}%"
        self.ui.toolbar.refresh()

    def on_cursor(self, world: Vec2) -> None:
        if self.ui is None:
            return
        self.cursor_in_canvas = True
        self.state.cursor_world = world
        self.ui.status.coords_label.text = self._cursor_status_text(world)

    def on_cursor_leave(self) -> None:
        if self.ui is None:
            return
        self.cursor_in_canvas = False
        self.ui.status.coords_label.text = self._cursor_status_text(None)

    def notify(self, text: str, error: bool = False) -> None:
        if self.ui is not None:
            self.ui.show_toast(text, error=error)
        self.set_status_message(text)

    # ------------------------------------------------------------------
    # Keyboard
    # ------------------------------------------------------------------
    def _text_field_focused(self) -> bool:
        from kivy.uix.textinput import TextInput

        stack = list(Window.children)
        while stack:
            widget = stack.pop()
            if isinstance(widget, TextInput) and bool(widget.focus):
                return True
            stack.extend(widget.children)
        return False

    def on_key_down(self, _window, key, _scancode, codepoint, modifiers) -> bool:
        modifiers = [modifier.lower() for modifier in (modifiers or [])]
        self.shift_down = "shift" in modifiers or key in (303, 304)
        if self._text_field_focused():
            return False
        ctrl = "ctrl" in modifiers
        character = (codepoint or "").lower()
        if ctrl:
            if character == "z":
                self.undo()
                return True
            if character == "y":
                self.redo()
                return True
            if character == "s":
                self.save_scene_dialog()
                return True
            if character == "o":
                self.open_scene_dialog()
                return True
            if character == "n":
                self.new_scene()
                return True
            if character == "0":
                self.reset_view()
                return True
        if key in (13, 271):
            tool = self.ui.canvas_widget.active_tool
            if tool.on_key(key, "", modifiers):
                self.ui.canvas_widget.request_redraw()
                return True
            return False
        if key in (8, 127):
            self.delete_selection()
            return True
        if key == 27:
            tool = self.ui.canvas_widget.active_tool
            tool.on_key(27, "", modifiers)
            self.ui.canvas_widget.request_redraw()
            return True
        if key in (43, 61):
            self.zoom(1.2)
            return True
        if key in (45, 95):
            self.zoom(1 / 1.2)
            return True
        if character == "f":
            self.fit_view()
            return True
        if character == "t":
            self.show_translate_dialog()
            return True
        if character in TOOL_SHORTCUTS:
            self.select_tool(TOOL_SHORTCUTS[character])
            return True
        return False

    def on_key_up(self, _window, key, _scancode) -> bool:
        if key in (303, 304):
            self.shift_down = False
        else:
            self.shift_down = "shift" in Window.modifiers
        return False
