"""Bottom status bar."""

from __future__ import annotations

from kivy.metrics import dp, sp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel

from geometry_app.ui import theme
from geometry_app.ui.theme import rgba
from geometry_app.ui.widgets import VLine, label_font


class StatusBar(MDBoxLayout):
    def __init__(self, app, **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(30),
            padding=(dp(12), 0, dp(12), 0),
            spacing=dp(10),
            **kwargs,
        )
        self.app = app
        with self.canvas.before:
            from kivy.graphics import Color, Rectangle

            self._bg_color = Color(rgba=rgba(theme.SURFACE_ALT))
            self._bg_rect = Rectangle(pos=self.pos, size=self.size)
            self._line_color = Color(rgba=rgba(theme.BORDER))
            self._line_rect = Rectangle(pos=self.pos, size=(self.width, dp(1)))
        self.bind(pos=self._sync, size=self._sync)

        self.message_label = MDLabel(
            text="Ready.",
            theme_text_color="Custom",
            text_color=rgba(theme.ACCENT_BRIGHT),
            font_size=sp(9.5),
            size_hint=(None, 1),
            width=dp(320),
            valign="middle",
            shorten=True,
            max_lines=1,
        )
        self.add_widget(self.message_label)
        self.default_font_name = self.message_label.font_name
        self.add_widget(VLine(theme.BORDER))
        self.hint_label = MDLabel(
            text="",
            theme_text_color="Custom",
            text_color=rgba(theme.TEXT_MUTED),
            font_size=sp(9),
            size_hint_x=1,
            valign="middle",
            shorten=True,
            max_lines=1,
        )
        self.add_widget(self.hint_label)
        self.coords_label = MDLabel(
            text="X: 0.00 | Y: 0.00 | Zoom: 100% | Tool: Select",
            theme_text_color="Custom",
            text_color=rgba(theme.TEXT_DIM),
            font_size=sp(9.5),
            size_hint=(None, 1),
            width=dp(330),
            halign="right",
            valign="middle",
            shorten=True,
            max_lines=1,
        )
        self.add_widget(self.coords_label)
        self.add_widget(VLine(theme.BORDER))
        self.counts_label = MDLabel(
            text="0 objects",
            theme_text_color="Custom",
            text_color=rgba(theme.TEXT_MUTED),
            font_size=sp(9),
            size_hint=(None, 1),
            width=dp(120),
            halign="right",
            valign="middle",
        )
        self.add_widget(self.counts_label)
        self.zoom_label = MDLabel(
            text="100%",
            theme_text_color="Custom",
            text_color=rgba(theme.ACCENT),
            font_size=sp(9.5),
            bold=True,
            size_hint=(None, 1),
            width=dp(46),
            halign="right",
            valign="middle",
        )
        self.add_widget(self.zoom_label)

    def _sync(self, *_args) -> None:
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._line_rect.pos = (self.x, self.y + self.height - dp(1))
        self._line_rect.size = (self.width, dp(1))
