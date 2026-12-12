"""Right-hand inspector and local agent panel."""

from __future__ import annotations

from kivy.metrics import dp, sp
from kivy.uix.scrollview import ScrollView
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.textfield import MDTextField

from geometry_app.config import PERSIAN_FONT
from geometry_app.core.shapes import (
    AngleObject,
    CircleObject,
    LinearObject,
    PointObject,
    PolygonObject,
)
from geometry_app.ui import theme
from geometry_app.ui.theme import rgba
from geometry_app.ui.widgets import (
    ChatBubble,
    HLine,
    PropertyRow,
    SectionHeader,
    icon_button,
    label_font,
)
from geometry_app.utils import format_number


class Inspector(MDBoxLayout):
    width_open = dp(342)

    def __init__(self, app, **kwargs):
        super().__init__(
            orientation="vertical",
            size_hint=(None, 1),
            width=self.width_open,
            **kwargs,
        )
        self.app = app
        with self.canvas.before:
            from kivy.graphics import Color, Rectangle

            self._bg_color = Color(rgba=rgba(theme.SURFACE))
            self._bg_rect = Rectangle(pos=self.pos, size=self.size)
            self._line_color = Color(rgba=rgba(theme.BORDER))
            self._line_rect = Rectangle(pos=self.pos, size=(dp(1), self.height))
        self.bind(pos=self._sync, size=self._sync)

        self.add_widget(self._header())
        self.add_widget(HLine(theme.BORDER_SOFT))

        props_scroll = ScrollView(
            size_hint=(1, None),
            height=dp(238),
            bar_width=dp(2),
            bar_color=rgba(theme.ACCENT, 0.4),
            bar_inactive_color=rgba(theme.BORDER),
            scroll_type=["bars", "content"],
        )
        self.properties_content = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(1),
            padding=(dp(14), dp(6), dp(12), dp(8)),
            adaptive_height=True,
        )
        props_scroll.add_widget(self.properties_content)
        self.add_widget(props_scroll)
        self.add_widget(HLine(theme.BORDER))

        self.add_widget(self._agent_header())
        self.chat_scroll = ScrollView(
            size_hint=(1, 1),
            bar_width=dp(2),
            bar_color=rgba(theme.ACCENT, 0.4),
            bar_inactive_color=rgba(theme.BORDER),
            scroll_type=["bars", "content"],
        )
        self.chat_content = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(6),
            padding=(dp(12), dp(8), dp(10), dp(8)),
            adaptive_height=True,
        )
        self.chat_scroll.add_widget(self.chat_content)
        self.add_widget(self.chat_scroll)
        self.add_widget(self._input_area())
        self.refresh_selection()
        self.refresh_chat()

    def _sync(self, *_args) -> None:
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._line_rect.pos = self.pos
        self._line_rect.size = (dp(1), self.height)

    # ------------------------------------------------------------------
    # Headers
    # ------------------------------------------------------------------
    def _header(self) -> MDBoxLayout:
        header = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(40),
            padding=(dp(14), 0, dp(8), 0),
            spacing=dp(6),
        )
        header.add_widget(
            MDLabel(
                text="INSPECTOR",
                theme_text_color="Custom",
                text_color=rgba(theme.TEXT_DIM),
                font_size=sp(10),
                bold=True,
                size_hint_x=1,
                valign="middle",
            )
        )
        header.add_widget(icon_button("chevron-right", self.app.toggle_inspector, size=28, font_size=18))
        return header

    def _agent_header(self) -> MDBoxLayout:
        header = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(40),
            padding=(dp(14), 0, dp(8), 0),
            spacing=dp(4),
        )
        header.add_widget(
            MDLabel(
                text="LOCAL AGENT",
                theme_text_color="Custom",
                text_color=rgba(theme.ACCENT_BRIGHT),
                font_size=sp(10),
                bold=True,
                size_hint_x=None,
                width=dp(96),
                valign="middle",
            )
        )
        header.add_widget(
            MDLabel(
                text="RULE ENGINE / OFFLINE",
                theme_text_color="Custom",
                text_color=rgba(theme.TEXT_MUTED),
                font_size=sp(7.5),
                bold=True,
                size_hint_x=1,
                valign="middle",
            )
        )
        header.add_widget(icon_button("broom", self.app.clear_agent_chat, size=28, font_size=16))
        header.add_widget(icon_button("help-circle-outline", self.app.show_help, size=28, font_size=17))
        return header

    def _input_area(self) -> MDBoxLayout:
        area = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(102),
            padding=(dp(10), dp(4), dp(8), dp(6)),
            spacing=dp(4),
        )
        row = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(56),
            spacing=dp(6),
        )
        self.input = MDTextField(
            hint_text="point A 3 4",
            text="",
            mode="filled",
            font_size=sp(12),
            font_name=PERSIAN_FONT,
            multiline=False,
            fill_color_normal=rgba(theme.SURFACE_ALT),
            fill_color_focus=rgba(theme.SURFACE_HIGH),
            line_color_normal=rgba(theme.BORDER),
            line_color_focus=rgba(theme.ACCENT),
            text_color_normal=rgba(theme.TEXT),
            text_color_focus=rgba(theme.TEXT),
            size_hint=(1, 1),
        )
        self.input.bind(on_text_validate=self._submit)
        row.add_widget(self.input)
        send = icon_button("send", self._submit, active=True, size=40, font_size=20)
        send.pos_hint = {"center_y": 0.5}
        row.add_widget(send)
        area.add_widget(row)
        hint = MDLabel(
            text="Type one command per line. Try  help",
            theme_text_color="Custom",
            text_color=rgba(theme.TEXT_MUTED),
            font_size=sp(9),
            size_hint_y=None,
            height=dp(18),
            valign="middle",
        )
        area.add_widget(hint)
        return area

    def _submit(self, *_args) -> None:
        text = self.input.text
        if not text.strip():
            return
        self.input.text = ""
        self.app.agent_submit(text)

    # ------------------------------------------------------------------
    # Agent chat
    # ------------------------------------------------------------------
    def refresh_chat(self) -> None:
        for child in list(self.chat_content.children):
            self.chat_content.remove_widget(child)
        for message in self.app.state.agent_messages[-60:]:
            self.chat_content.add_widget(ChatBubble(message.get("role", "agent"), message.get("text", "")))
        self._scroll_chat_to_bottom()

    def add_chat_message(self, role: str, text: str) -> None:
        self.chat_content.add_widget(ChatBubble(role, text))
        self._scroll_chat_to_bottom()

    def _scroll_chat_to_bottom(self) -> None:
        from kivy.clock import Clock

        Clock.schedule_once(lambda _dt: setattr(self.chat_scroll, "scroll_y", 0.0), 0.05)

    def focus_input(self) -> None:
        self.input.focus = True

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------
    def refresh_selection(self) -> None:
        from kivy.uix.widget import Widget

        for child in list(self.properties_content.children):
            self.properties_content.remove_widget(child)
        state = self.app.state
        selected = state.selected_objects()
        if not selected:
            counts = state.document.counts()
            self.properties_content.add_widget(
                MDLabel(
                    text="Nothing selected",
                    theme_text_color="Custom",
                    text_color=rgba(theme.TEXT_DIM),
                    font_size=sp(11.5),
                    size_hint_y=None,
                    height=dp(24),
                    valign="middle",
                )
            )
            self.properties_content.add_widget(
                MDLabel(
                    text=f"{counts['points']} points / {counts['segments']} segments / {counts['circles']} circles",
                    theme_text_color="Custom",
                    text_color=rgba(theme.TEXT_MUTED),
                    font_size=sp(9.5),
                    size_hint_y=None,
                    height=dp(20),
                    valign="middle",
                )
            )
            if state.measurements:
                self.properties_content.add_widget(
                    MDLabel(
                        text=f"{len(state.measurements)} live measurement annotation(s) on the canvas.",
                        theme_text_color="Custom",
                        text_color=rgba(theme.MEASURE, 0.85),
                        font_size=sp(9.5),
                        size_hint_y=None,
                        height=dp(20),
                        valign="middle",
                    )
                )
            self.properties_content.add_widget(self._hint_row())
            return

        first = selected[0]
        title = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(28),
            spacing=dp(8),
        )
        title.add_widget(
            MDLabel(
                text=first.name,
                theme_text_color="Custom",
                text_color=rgba(theme.ACCENT_BRIGHT),
                font_size=sp(15),
                bold=True,
                size_hint_x=None,
                width=dp(70),
                valign="middle",
            )
        )
        title.add_widget(
            MDLabel(
                text=first.kind.upper(),
                theme_text_color="Custom",
                text_color=rgba(theme.TEXT_MUTED),
                font_size=sp(8.5),
                bold=True,
                size_hint_x=1,
                valign="middle",
            )
        )
        title.add_widget(icon_button("crosshairs-gps", self.app.focus_selection, size=28, font_size=16))
        title.add_widget(icon_button("trash-can-outline", self.app.delete_selection, size=28, font_size=16))
        self.properties_content.add_widget(title)

        for label, value in self._object_rows(first):
            self.properties_content.add_widget(PropertyRow(label, value))

        if len(selected) > 1:
            names = ", ".join(obj.name for obj in selected[1:])
            self.properties_content.add_widget(
                MDLabel(
                    text=f"Also selected: {names}",
                    theme_text_color="Custom",
                    text_color=rgba(theme.TEXT_MUTED),
                    font_size=sp(9.5),
                    size_hint_y=None,
                    height=dp(26),
                    valign="middle",
                    shorten=True,
                    max_lines=1,
                )
            )

        actions = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(36),
            spacing=dp(4),
        )
        for icon, callback, label in (
            ("arrow-left-right", self.app.show_translate_dialog, "Translate"),
            ("rotate-right", self.app.show_rotate_dialog, "Rotate"),
            ("arrow-expand-all", self.app.show_scale_dialog, "Scale"),
            ("flip-horizontal", self.app.show_reflect_dialog, "Reflect"),
        ):
            button = icon_button(icon, callback, size=32, font_size=17)
            actions.add_widget(button)
        actions.add_widget(MDLabel(text="", size_hint_x=1))
        self.properties_content.add_widget(actions)
        self.properties_content.add_widget(
            MDLabel(
                text="Drag selected geometry in the canvas, or use a numeric transform.",
                theme_text_color="Custom",
                text_color=rgba(theme.TEXT_MUTED),
                font_size=sp(9),
                size_hint_y=None,
                height=dp(24),
                valign="middle",
            )
        )

    def _hint_row(self):
        return MDLabel(
            text="Select an object to inspect coordinates and measurements.",
            theme_text_color="Custom",
            text_color=rgba(theme.TEXT_MUTED),
            font_size=sp(9),
            size_hint_y=None,
            height=dp(30),
            valign="middle",
        )

    def _object_rows(self, obj) -> list[tuple[str, str]]:
        rows: list[tuple[str, str]] = []
        if isinstance(obj, PointObject):
            rows.append(("X", format_number(obj.pos.x)))
            rows.append(("Y", format_number(obj.pos.y)))
            if obj.auxiliary:
                rows.append(("role", "construction helper"))
        elif isinstance(obj, LinearObject):
            rows.append(("start", f"{obj.a.name} ({format_number(obj.a.pos.x)}, {format_number(obj.a.pos.y)})"))
            rows.append(("end", f"{obj.b.name} ({format_number(obj.b.pos.x)}, {format_number(obj.b.pos.y)})"))
            rows.append(("length", format_number(obj.length)))
            if obj.kind != "segment":
                rows.append(("direction", f"dx={format_number(obj.direction.x)}, dy={format_number(obj.direction.y)}"))
        elif isinstance(obj, CircleObject):
            rows.append(("center", f"{obj.center.name} ({format_number(obj.center.pos.x)}, {format_number(obj.center.pos.y)})"))
            rows.append(("radius", format_number(obj.radius)))
            rows.append(("area", format_number(obj.area)))
            rows.append(("circumference", format_number(obj.circumference)))
        elif isinstance(obj, PolygonObject):
            rows.append(("vertices", ", ".join(point.name for point in obj.vertices)))
            rows.append(("area", format_number(obj.area)))
            rows.append(("perimeter", format_number(obj.perimeter)))
            rows.append(("centroid", f"({format_number(obj.centroid.x)}, {format_number(obj.centroid.y)})"))
        elif isinstance(obj, AngleObject):
            rows.append(("legs", f"{obj.first.name} / {obj.vertex.name} / {obj.second.name}"))
            rows.append(("angle", f"{format_number(obj.degrees)} deg"))
        return rows
