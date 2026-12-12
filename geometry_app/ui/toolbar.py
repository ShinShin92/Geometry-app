"""Top application toolbar."""

from __future__ import annotations

from kivy.metrics import dp, sp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDIcon, MDLabel

from geometry_app.config import VERSION
from geometry_app.ui import theme
from geometry_app.ui.theme import rgba
from geometry_app.ui.widgets import VLine, icon_button


class Toolbar(MDBoxLayout):
    def __init__(self, app, **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(56),
            padding=(dp(14), 0, dp(12), 0),
            spacing=dp(4),
            **kwargs,
        )
        self.app = app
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
        from kivy.uix.widget import Widget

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
