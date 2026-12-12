"""Reusable KivyMD widgets and small industrial UI primitives."""

from __future__ import annotations

import os

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, StringProperty
from kivy.uix.widget import Widget
from kivymd.uix.behaviors import HoverBehavior
from kivy.uix.behaviors import ButtonBehavior
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDIconButton
from kivymd.uix.label import MDIcon, MDLabel

from geometry_app.config import PERSIAN_FONT
from geometry_app.ui import theme
from geometry_app.ui.theme import rgba


def label_font(text: str) -> str | None:
    """Return a font that can render non-Latin labels, or ``None``."""

    if text and any(ord(character) > 127 for character in text) and os.path.exists(PERSIAN_FONT):
        return PERSIAN_FONT
    return None


def icon_button(icon: str, callback=None, *, active: bool = False, size: int = 36, font_size: int = 21) -> MDIconButton:
    button = MDIconButton(
        icon=icon,
        style="standard",
        theme_icon_color="Custom",
        icon_color=theme.ACCENT if active else theme.TEXT_DIM,
        theme_bg_color="Custom",
        md_bg_color=(0, 0, 0, 0),
        radius=[dp(2)],
        size_hint=(None, None),
        size=(dp(size), dp(size)),
        font_size=sp(font_size),
    )
    if callback is not None:
        button.bind(on_release=lambda *_: callback())
    return button


def text_label(text: str, *, color: str = theme.TEXT, size: float = 12.0, bold: bool = False, **kwargs) -> MDLabel:
    return MDLabel(
        text=text,
        theme_text_color="Custom",
        text_color=rgba(color),
        font_size=sp(size),
        bold=bold,
        **kwargs,
    )


class HLine(Widget):
    """One pixel horizontal rule."""

    def __init__(self, color=theme.BORDER_SOFT, **kwargs):
        super().__init__(**kwargs)
        self.size_hint_y = None
        self.height = dp(1)
        with self.canvas:
            from kivy.graphics import Color, Rectangle

            self._color = Color(rgba=rgba(color))
            self._rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_args) -> None:
        self._rect.pos = self.pos
        self._rect.size = self.size


class VLine(Widget):
    def __init__(self, color=theme.BORDER_SOFT, **kwargs):
        super().__init__(**kwargs)
        self.size_hint_x = None
        self.width = dp(1)
        with self.canvas:
            from kivy.graphics import Color, Rectangle

            self._color = Color(rgba=rgba(color))
            self._rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_args) -> None:
        self._rect.pos = self.pos
        self._rect.size = self.size


class SectionHeader(MDBoxLayout):
    def __init__(self, text: str, **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(30),
            padding=(dp(14), 0, dp(10), 0),
            spacing=dp(8),
            **kwargs,
        )
        with self.canvas.before:
            from kivy.graphics import Color, Rectangle

            self._bar_color = Color(rgba=rgba(theme.ACCENT, 0.9))
            self._bar = Rectangle(pos=self.pos, size=(dp(2), dp(11)))
        self.bind(pos=self._sync, size=self._sync)
        self.add_widget(
            MDLabel(
                text=text.upper(),
                theme_text_color="Custom",
                text_color=rgba(theme.TEXT_MUTED),
                font_size=sp(9.5),
                bold=True,
                size_hint_x=1,
                valign="middle",
            )
        )

    def _sync(self, *_args) -> None:
        self._bar.pos = (self.x + dp(6), self.center_y - dp(5.5))


class ToolRow(HoverBehavior, ButtonBehavior, MDBoxLayout):
    """Flat sidebar row with an orange active rail."""

    tool_id = StringProperty("")
    active = BooleanProperty(False)

    def __init__(self, tool_id: str, label: str, icon: str, callback=None, shortcut: str = "", **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(34),
            padding=(dp(12), 0, dp(8), 0),
            spacing=dp(10),
            **kwargs,
        )
        self.tool_id = tool_id
        with self.canvas.before:
            from kivy.graphics import Color, Rectangle

            self._bg_color = Color(rgba=(0, 0, 0, 0))
            self._bg_rect = Rectangle(pos=self.pos, size=self.size)
            self._rail_color = Color(rgba=rgba(theme.ACCENT, 0))
            self._rail_rect = Rectangle(pos=self.pos, size=(dp(3), self.height))
        self.bind(pos=self._sync, size=self._sync, active=self._refresh, hovering=self._refresh)

        self._icon = MDIcon(
            icon=icon,
            theme_icon_color="Custom",
            icon_color=rgba(theme.TEXT_MUTED),
            font_size=sp(17),
            size_hint=(None, None),
            size=(dp(20), dp(20)),
            pos_hint={"center_y": 0.5},
        )
        self.add_widget(self._icon)
        self.add_widget(
            MDLabel(
                text=label,
                theme_text_color="Custom",
                text_color=rgba(theme.TEXT_DIM),
                font_size=sp(12),
                size_hint_x=1,
                valign="middle",
                shorten=True,
                max_lines=1,
            )
        )
        self._label = self.children[0]
        if shortcut:
            self.add_widget(
                MDLabel(
                    text=shortcut,
                    theme_text_color="Custom",
                    text_color=rgba(theme.TEXT_MUTED, 0.7),
                    font_size=sp(9),
                    size_hint=(None, 1),
                    width=dp(16),
                    halign="right",
                    valign="middle",
                )
            )
        if callback is not None:
            self.bind(on_release=lambda *_: callback(self.tool_id))
        self._refresh()

    def _sync(self, *_args) -> None:
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._rail_rect.pos = self.pos
        self._rail_rect.size = (dp(3), self.height)

    def _refresh(self, *_args) -> None:
        if self.active:
            self._bg_color.rgba = rgba(theme.ACCENT, 0.13)
            self._rail_color.rgba = rgba(theme.ACCENT, 1.0)
            self._icon.icon_color = rgba(theme.ACCENT_BRIGHT)
            self._label.text_color = rgba(theme.TEXT)
        elif self.hovering:
            self._bg_color.rgba = (1, 1, 1, 0.045)
            self._rail_color.rgba = rgba(theme.ACCENT, 0)
            self._icon.icon_color = rgba(theme.TEXT_DIM)
            self._label.text_color = rgba(theme.TEXT)
        else:
            self._bg_color.rgba = (0, 0, 0, 0)
            self._rail_color.rgba = rgba(theme.ACCENT, 0)
            self._icon.icon_color = rgba(theme.TEXT_MUTED)
            self._label.text_color = rgba(theme.TEXT_DIM)


class SwitchRow(MDBoxLayout):
    def __init__(self, key: str, label: str, active: bool, callback, **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(34),
            padding=(dp(14), 0, dp(10), 0),
            spacing=dp(8),
            **kwargs,
        )
        self.key = key
        self._callback = callback
        self.add_widget(
            MDLabel(
                text=label,
                theme_text_color="Custom",
                text_color=rgba(theme.TEXT_DIM),
                font_size=sp(11.5),
                size_hint_x=1,
                valign="middle",
            )
        )
        from kivymd.uix.selectioncontrol import MDSwitch

        self.switch = MDSwitch(
            md_bg_color=(0, 0, 0, 0),
            thumb_color_active=rgba(theme.ACCENT_BRIGHT),
            thumb_color_inactive=rgba(theme.TEXT_MUTED),
            track_color_active=rgba(theme.ACCENT, 0.55),
            track_color_inactive=rgba(theme.SURFACE_HIGH),
            icon_active_color=rgba(theme.BG),
            icon_inactive_color=rgba(theme.BG),
            line_color=rgba(theme.BORDER),
            size_hint=(None, None),
            size=(dp(42), dp(26)),
            pos_hint={"center_y": 0.5},
        )
        self.add_widget(self.switch)
        if active:
            self.switch.active = True
        self.switch.bind(active=self._on_active)

    def _on_active(self, _instance, value: bool) -> None:
        self._callback(self.key, value)

    def set_active(self, value: bool) -> None:
        if bool(self.switch.active) == bool(value):
            return
        self.switch.unbind(active=self._on_active)
        self.switch.active = bool(value)
        self.switch.bind(active=self._on_active)


class StepRow(MDBoxLayout):
    def __init__(self, key: str, label: str, value: float, callback, **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(36),
            padding=(dp(14), 0, dp(8), 0),
            spacing=dp(4),
            **kwargs,
        )
        self._callback = callback
        self._key = key
        self._values = (0.25, 0.5, 1.0, 2.0, 5.0, 10.0)
        self._value = min(self._values, key=lambda item: abs(item - value))
        self.add_widget(
            MDLabel(
                text=label,
                theme_text_color="Custom",
                text_color=rgba(theme.TEXT_DIM),
                font_size=sp(11.5),
                size_hint_x=1,
                valign="middle",
            )
        )
        self._minus = icon_button("minus", lambda: self._step(-1), size=26, font_size=16)
        self._plus = icon_button("plus", lambda: self._step(1), size=26, font_size=16)
        self._value_label = MDLabel(
            text=self._format(),
            theme_text_color="Custom",
            text_color=rgba(theme.ACCENT_BRIGHT),
            font_size=sp(11),
            size_hint=(None, 1),
            width=dp(36),
            halign="center",
            valign="middle",
        )
        self.add_widget(self._minus)
        self.add_widget(self._value_label)
        self.add_widget(self._plus)

    def _format(self) -> str:
        return f"{self._value:g}"

    def _step(self, direction: int) -> None:
        try:
            index = self._values.index(self._value)
        except ValueError:
            index = 2
        index = max(0, min(len(self._values) - 1, index + direction))
        self._value = self._values[index]
        self._value_label.text = self._format()
        self._callback(self._key, self._value)

    def set_value(self, value: float) -> None:
        self._value = min(self._values, key=lambda item: abs(item - value))
        self._value_label.text = self._format()


class PropertyRow(MDBoxLayout):
    def __init__(self, label: str, value: str, **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(24),
            spacing=dp(8),
            **kwargs,
        )
        self.add_widget(
            MDLabel(
                text=label,
                theme_text_color="Custom",
                text_color=rgba(theme.TEXT_MUTED),
                font_size=sp(10.5),
                size_hint=(None, 1),
                width=dp(86),
                valign="middle",
            )
        )
        self.add_widget(
            MDLabel(
                text=str(value),
                theme_text_color="Custom",
                text_color=rgba(theme.TEXT),
                font_size=sp(11),
                size_hint_x=1,
                valign="middle",
                shorten=True,
                max_lines=1,
            )
        )


class ChatBubble(MDBoxLayout):
    """A chat message with an adaptive height and a flat tinted surface."""

    def __init__(self, role: str, text: str, **kwargs):
        super().__init__(
            orientation="vertical",
            size_hint_y=None,
            height=dp(52),
            padding=(dp(10), dp(7), dp(10), dp(7)),
            spacing=dp(2),
            **kwargs,
        )
        self.role = role
        bg = rgba(theme.ACCENT, 0.14) if role == "user" else rgba(theme.SURFACE_HIGH, 0.85)
        rail = rgba(theme.ACCENT, 0.85) if role == "user" else rgba(theme.TEXT_MUTED, 0.35)
        with self.canvas.before:
            from kivy.graphics import Color, Rectangle

            self._bg_color = Color(rgba=bg)
            self._bg_rect = Rectangle(pos=self.pos, size=self.size)
            self._rail_color = Color(rgba=rail)
            self._rail_rect = Rectangle(pos=self.pos, size=(dp(2), self.height))
        self.bind(pos=self._sync, size=self._sync)

        tag = "YOU" if role == "user" else ("AGENT" if role == "agent" else "SYSTEM")
        tag_color = theme.ACCENT_BRIGHT if role == "user" else theme.TEXT_MUTED
        if role == "error":
            tag = "AGENT / ERROR"
            tag_color = theme.DANGER
            self._rail_color.rgba = rgba(theme.DANGER, 0.8)
        self.add_widget(
            MDLabel(
                text=tag,
                theme_text_color="Custom",
                text_color=rgba(tag_color),
                font_size=sp(8.5),
                bold=True,
                size_hint_y=None,
                height=dp(12),
                valign="middle",
            )
        )
        self._body = MDLabel(
            text=text,
            theme_text_color="Custom",
            text_color=rgba(theme.TEXT if role != "error" else "#ffd0d0"),
            font_size=sp(11.5),
            size_hint_y=None,
            height=dp(20),
            valign="top",
        )
        font = label_font(text)
        if font:
            self._body.font_name = font
        self.add_widget(self._body)
        self.bind(width=self._layout_body)
        self._layout_body()

    def _sync(self, *_args) -> None:
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._rail_rect.pos = self.pos
        self._rail_rect.size = (dp(2), self.height)

    def _layout_body(self, *_args) -> None:
        width = max(dp(120), self.width - dp(24))
        self._body.text_size = (width, None)
        self._body.texture_update()
        body_height = max(dp(18), self._body.texture_size[1])
        self._body.height = body_height
        self.height = body_height + dp(28)


class Badge(MDLabel):
    def __init__(self, text: str, color: str = theme.ACCENT, **kwargs):
        super().__init__(
            text=text,
            theme_text_color="Custom",
            text_color=rgba(color),
            font_size=sp(8.5),
            bold=True,
            size_hint=(None, None),
            height=dp(18),
            valign="middle",
            **kwargs,
        )
        self.bind(texture_size=lambda inst, value: setattr(inst, "width", value[0] + dp(8)))


class Toast(MDBoxLayout):
    """Transient status message pinned above the status bar."""

    def __init__(self, text: str, error: bool = False, **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint=(None, None),
            width=dp(min(600, max(280, min(len(text), 78) * 7.0))),
            height=dp(48),
            padding=(dp(14), dp(0), dp(16), dp(0)),
            spacing=dp(10),
            **kwargs,
        )
        self.dismissed = False
        accent = theme.DANGER if error else theme.ACCENT
        with self.canvas.before:
            from kivy.graphics import Color, Rectangle

            self._bg_color = Color(rgba=rgba(theme.SURFACE_HIGH, 0.98))
            self._bg_rect = Rectangle(pos=self.pos, size=self.size)
            self._rail_color = Color(rgba=rgba(accent))
            self._rail_rect = Rectangle(pos=self.pos, size=(dp(3), self.height))
        self.bind(pos=self._sync, size=self._sync)
        icon = MDIcon(
            icon="alert-circle-outline" if error else "check-circle-outline",
            theme_icon_color="Custom",
            icon_color=rgba(accent),
            font_size=sp(18),
            size_hint=(None, None),
            size=(dp(20), dp(20)),
            pos_hint={"center_y": 0.5},
        )
        self.add_widget(icon)
        self._label = MDLabel(
            text=text,
            theme_text_color="Custom",
            text_color=rgba(theme.TEXT),
            font_size=sp(11.5),
            size_hint_x=1,
            valign="middle",
            shorten=True,
            max_lines=2,
        )
        font = label_font(text)
        if font:
            self._label.font_name = font
        self.add_widget(self._label)

    def _sync(self, *_args) -> None:
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._rail_rect.pos = self.pos
        self._rail_rect.size = (dp(3), self.height)

    def show(self, parent) -> None:
        parent.add_widget(self)
        Clock.schedule_once(self.dismiss, 3.2)

    def dismiss(self, *_args) -> None:
        if self.dismissed:
            return
        self.dismissed = True
        if self.parent is not None:
            self.parent.remove_widget(self)

