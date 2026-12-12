"""Top application toolbar / custom window title bar."""

from __future__ import annotations

import sys
import time

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDIcon, MDLabel

from geometry_app import platform_win
from geometry_app.config import VERSION
from geometry_app.ui import theme
from geometry_app.ui.theme import rgba
from geometry_app.ui.widgets import VLine, icon_button


class _TitleButton(ButtonBehavior, MDBoxLayout):
    """Flat window-control button for the custom title bar."""

    def __init__(self, icon: str, callback, *, hover_color=theme.SURFACE_HIGH, icon_color=theme.TEXT_DIM, **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint=(None, 1),
            width=dp(46),
            padding=(0, 0, 0, 0),
            **kwargs,
        )
        self._callback = callback
        self._hover_color = hover_color
        self._base_icon_color = icon_color
        self._hovering = False
        with self.canvas.before:
            from kivy.graphics import Color, Rectangle

            self._bg = Color(rgba=(0, 0, 0, 0))
            self._bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync, size=self._sync)
        self.icon = MDIcon(
            icon=icon,
            theme_icon_color="Custom",
            icon_color=rgba(icon_color),
            font_size=sp(16),
            halign="center",
            valign="middle",
        )
        self.icon.size_hint = (1, 1)
        self.add_widget(self.icon)
        self.bind(on_release=lambda *_: self._callback())

    def _sync(self, *_args) -> None:
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size

    def on_enter(self, *_args) -> None:
        # HoverBehavior is not mixed in (to keep it lightweight); handle via mouse pos in toolbar.
        pass

    def set_hover(self, hovering: bool) -> None:
        self._hovering = hovering
        if hovering:
            self._bg.rgba = rgba(self._hover_color)
            self.icon.icon_color = rgba(theme.TEXT)
        else:
            self._bg.rgba = (0, 0, 0, 0)
            self.icon.icon_color = rgba(self._base_icon_color)


class Toolbar(MDBoxLayout):
    def __init__(self, app, **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(56),
            padding=(dp(14), 0, dp(6), 0),
            spacing=dp(4),
            **kwargs,
        )
        self.app = app
        self._last_title_click = 0.0
        self._drag_candidate = False
        self._window_controls = []
        with self.canvas.before:
            from kivy.graphics import Color, Rectangle

            self._bg_color = Color(rgba=rgba(theme.SURFACE))
            self._bg_rect = Rectangle(pos=self.pos, size=self.size)
            self._line_color = Color(rgba=rgba(theme.BORDER))
            self._line_rect = Rectangle(pos=self.pos, size=(self.width, dp(1)))
        self.bind(pos=self._sync, size=self._sync)

        self._build_brand()
        self.add_widget(VLine(theme.BORDER))
        self.add_widget(self._gap(dp(6)))
        self.undo_button = icon_button("undo", app.undo, size=34, font_size=19)
        self.redo_button = icon_button("redo", app.redo, size=34, font_size=19)
        self.add_widget(self.undo_button)
        self.add_widget(self.redo_button)
        self.add_widget(self._gap(dp(4)))
        self.add_widget(VLine(theme.BORDER))
        self.add_widget(self._gap(dp(4)))
        self.add_widget(icon_button("magnify-plus-outline", lambda: app.zoom(1.2), size=34, font_size=19))
        self.add_widget(icon_button("magnify-minus-outline", lambda: app.zoom(1 / 1.2), size=34, font_size=19))
        self.add_widget(icon_button("backup-restore", app.reset_view, size=34, font_size=19))
        self.add_widget(icon_button("fit-to-page-outline", app.fit_view, size=34, font_size=19))
        self.zoom_label = MDLabel(
            text="100%",
            theme_text_color="Custom",
            text_color=rgba(theme.TEXT_DIM),
            font_size=sp(10),
            size_hint=(None, 1),
            width=dp(42),
            halign="center",
            valign="middle",
        )
        self.add_widget(self.zoom_label)

        self.add_widget(self._gap(dp(6)))
        self.add_widget(VLine(theme.BORDER))
        self.add_widget(self._gap(dp(4)))
        self.grid_button = icon_button("grid", lambda: app.toggle_setting("grid_visible"), size=34, font_size=19)
        self.axes_button = icon_button("axis-arrow", lambda: app.toggle_setting("axes_visible"), size=34, font_size=19)
        self.snap_button = icon_button("grid-large", lambda: app.toggle_setting("snap_grid"), size=34, font_size=19)
        self.labels_button = icon_button("tag-text-outline", lambda: app.toggle_setting("show_labels"), size=34, font_size=19)
        for button in (self.grid_button, self.axes_button, self.snap_button, self.labels_button):
            self.add_widget(button)

        self.add_widget(self._spacer())
        self.add_widget(self._file_actions())
        self.add_widget(self._gap(dp(6)))
        self.add_widget(VLine(theme.BORDER))
        self.add_widget(self._gap(dp(4)))
        self.sidebar_button = icon_button(
            "dock-left",
            lambda: app.toggle_setting("sidebar_visible"),
            size=34,
            font_size=19,
        )
        self.inspector_button = icon_button(
            "dock-right",
            lambda: app.toggle_setting("inspector_visible"),
            size=34,
            font_size=19,
        )
        self.add_widget(self.sidebar_button)
        self.add_widget(self.inspector_button)
        self.add_widget(icon_button("help-circle-outline", app.show_help, size=34, font_size=19))
        self.add_widget(self._gap(dp(8)))
        self._build_window_controls()
        self.refresh()

    def _sync(self, *_args) -> None:
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._line_rect.pos = (self.x, self.y)
        self._line_rect.size = (self.width, dp(1))

    def _gap(self, width: float):
        from kivy.uix.widget import Widget

        gap = Widget(size_hint=(None, 1), width=width)
        return gap

    def _spacer(self):
        from kivy.uix.widget import Widget

        return Widget(size_hint_x=1)

    def _build_brand(self) -> None:
        brand = MDBoxLayout(
            orientation="horizontal",
            size_hint=(None, 1),
            width=dp(196),
            spacing=dp(9),
            padding=(dp(0), 0, dp(0), 0),
        )
        logo = MDIcon(
            icon="vector-triangle",
            theme_icon_color="Custom",
            icon_color=rgba(theme.ACCENT),
            font_size=sp(25),
            size_hint=(None, None),
            size=(dp(28), dp(28)),
            pos_hint={"center_y": 0.5},
        )
        brand.add_widget(logo)
        words = MDBoxLayout(orientation="vertical", size_hint=(1, 1), spacing=0)
        words.add_widget(
            MDLabel(
                text="GEOMETRY STUDIO",
                theme_text_color="Custom",
                text_color=rgba(theme.TEXT),
                font_size=sp(12.5),
                bold=True,
                size_hint_y=0.6,
                valign="bottom",
            )
        )
        words.add_widget(
            MDLabel(
                text=f"DESKTOP  /  v{VERSION}",
                theme_text_color="Custom",
                text_color=rgba(theme.TEXT_MUTED),
                font_size=sp(8),
                size_hint_y=0.4,
                valign="top",
            )
        )
        brand.add_widget(words)
        self.add_widget(brand)

    def _file_actions(self) -> MDBoxLayout:
        row = MDBoxLayout(
            orientation="horizontal",
            size_hint=(None, 1),
            width=dp(148),
            spacing=dp(2),
        )
        row.add_widget(icon_button("file-plus-outline", self.app.new_scene, size=34, font_size=18))
        row.add_widget(icon_button("folder-open-outline", self.app.open_scene_dialog, size=34, font_size=18))
        row.add_widget(icon_button("content-save-outline", self.app.save_scene_dialog, size=34, font_size=18))
        row.add_widget(icon_button("delete-sweep-outline", self.app.clear_scene, size=34, font_size=18))
        return row

    def _build_window_controls(self) -> None:
        # Only show custom window controls on Windows where we use a borderless window.
        if not sys.platform.startswith("win"):
            return
        wrap = MDBoxLayout(
            orientation="horizontal",
            size_hint=(None, 1),
            width=dp(138),
            spacing=0,
            padding=(0, 0, 0, 0),
        )
        self._min_btn = _TitleButton("window-minimize", self.app.minimize_window)
        self._max_btn = _TitleButton("window-maximize", self.app.toggle_maximize_window)
        self._close_btn = _TitleButton(
            "window-close",
            self.app.close_window,
            hover_color="#8f1d1d",
            icon_color=theme.TEXT_DIM,
        )
        for btn in (self._min_btn, self._max_btn, self._close_btn):
            self._window_controls.append(btn)
            wrap.add_widget(btn)
        self.add_widget(wrap)

    def _is_window_control(self, widget) -> bool:
        current = widget
        while current is not None:
            if current in self._window_controls:
                return True
            current = getattr(current, "parent", None)
        return False

    def _is_interactive_child(self, widget) -> bool:
        # Anything that is a button/control should not start a window drag.
        current = widget
        while current is not None and current is not self:
            if isinstance(current, ButtonBehavior):
                return True
            # KivyMD icon buttons are ButtonBehavior, but be safe.
            if current.__class__.__name__ in {"MDIconButton", "MDSwitch", "MDTextField"}:
                return True
            current = getattr(current, "parent", None)
        return False

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)

        # Handle custom window controls explicitly (reliable; avoids drag interception).
        if sys.platform.startswith("win") and getattr(touch, "button", "left") == "left":
            control = self._window_control_at(touch.pos)
            if control is not None:
                control.dispatch("on_release")
                return True

        # Normal dispatch first so other icon buttons get the event.
        handled = super().on_touch_down(touch)
        if handled:
            return True

        if sys.platform.startswith("win") and getattr(touch, "button", "left") == "left":
            now = time.monotonic()
            if now - self._last_title_click <= 0.40:
                self._last_title_click = 0.0
                self._drag_candidate = False
                self.app.toggle_maximize_window()
                return True
            self._last_title_click = now
            self._drag_candidate = True
            self._drag_touch_pos = touch.pos
            touch.grab(self)
            return True
        return False

    def _window_control_at(self, pos):
        # Touch coords may be in window space here; be tolerant.
        candidates = [tuple(pos)]
        try:
            # Also try converting as if local coords were passed.
            candidates.append(tuple(self.to_window(*pos)))
        except Exception:
            pass
        for btn in self._window_controls:
            for p in candidates:
                try:
                    if btn.collide_point(*p):
                        return btn
                except Exception:
                    continue
            # Fallback: compare in button-local space.
            try:
                local = btn.to_widget(*pos)
                if 0 <= local[0] <= btn.width and 0 <= local[1] <= btn.height:
                    return btn
            except Exception:
                pass
        return None

    def on_touch_move(self, touch):
        if touch.grab_current is self and self._drag_candidate:
            dx = touch.x - self._drag_touch_pos[0]
            dy = touch.y - self._drag_touch_pos[1]
            if (dx * dx + dy * dy) >= 16:  # 4px threshold
                self._drag_candidate = False
                try:
                    touch.ungrab(self)
                except Exception:
                    pass
                # Start native window drag (moves the actual Windows window).
                platform_win.begin_native_drag()
                return True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if touch.grab_current is self:
            try:
                touch.ungrab(self)
            except Exception:
                pass
            self._drag_candidate = False
            return True
        self._drag_candidate = False
        return super().on_touch_up(touch)

    def refresh_window_controls(self) -> None:
        if sys.platform.startswith("win") and hasattr(self, "_max_btn"):
            self._max_btn.icon.icon = "window-restore" if platform_win.is_maximized() else "window-maximize"

    def on_mouse_pos(self, window, pos) -> None:
        if not sys.platform.startswith("win") or not self._window_controls:
            return
        for btn in self._window_controls:
            btn.set_hover(btn.collide_point(*pos))

    def refresh(self) -> None:
        settings = self.app.state.settings
        states = {
            self.grid_button: settings.get("grid_visible", True),
            self.axes_button: settings.get("axes_visible", True),
            self.snap_button: settings.get("snap_grid", True),
            self.labels_button: settings.get("show_labels", True),
            self.sidebar_button: settings.get("sidebar_visible", True),
            self.inspector_button: settings.get("inspector_visible", True),
        }
        for button, active in states.items():
            button.icon_color = rgba(theme.ACCENT_BRIGHT if active else theme.TEXT_MUTED)
        can_undo = self.app.state.history.can_undo
        can_redo = self.app.state.history.can_redo
        self.undo_button.icon_color = rgba(theme.TEXT_DIM if can_undo else theme.TEXT_MUTED, 0.65 if can_undo else 0.3)
        self.redo_button.icon_color = rgba(theme.TEXT_DIM if can_redo else theme.TEXT_MUTED, 0.65 if can_redo else 0.3)
        self.zoom_label.text = f"{round(self.app.state.viewport.scale / 48.0 * 100)}%"
        self.refresh_window_controls()
