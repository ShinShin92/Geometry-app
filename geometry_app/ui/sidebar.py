"""Collapsible tool palette on the left."""

from __future__ import annotations

from kivy.metrics import dp, sp
from kivy.uix.scrollview import ScrollView
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel

from geometry_app.tools.catalog import GROUPS, ToolDef, tools_in_group
from geometry_app.ui import theme
from geometry_app.ui.theme import rgba
from geometry_app.ui.widgets import HLine, SectionHeader, StepRow, SwitchRow, ToolRow, icon_button


class Sidebar(MDBoxLayout):
    width_open = dp(236)

    def __init__(self, app, **kwargs):
        super().__init__(
            orientation="vertical",
            size_hint=(None, 1),
            width=self.width_open,
            **kwargs,
        )
        self.app = app
        self.rows: dict[str, ToolRow] = {}
        with self.canvas.before:
            from kivy.graphics import Color, Rectangle

            self._bg_color = Color(rgba=rgba(theme.SURFACE))
            self._bg_rect = Rectangle(pos=self.pos, size=self.size)
            self._line_color = Color(rgba=rgba(theme.BORDER))
            self._line_rect = Rectangle(pos=(self.x + self.width - dp(1), self.y), size=(dp(1), self.height))
        self.bind(pos=self._sync, size=self._sync)

        header = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(40),
            padding=(dp(14), 0, dp(8), 0),
            spacing=dp(6),
        )
        header.add_widget(
            MDLabel(
                text="TOOLS",
                theme_text_color="Custom",
                text_color=rgba(theme.TEXT_DIM),
                font_size=sp(10),
                bold=True,
                size_hint_x=1,
                valign="middle",
            )
        )
        header.add_widget(icon_button("chevron-left", self.app.toggle_sidebar, size=28, font_size=18))
        self.add_widget(header)
        self.add_widget(HLine(theme.BORDER_SOFT))

        scroll = ScrollView(
            size_hint=(1, 1),
            bar_width=dp(2),
            bar_color=rgba(theme.ACCENT, 0.45),
            bar_inactive_color=rgba(theme.BORDER),
            scroll_type=["bars", "content"],
        )
        self.content = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(1),
            padding=(0, dp(4), 0, dp(10)),
            adaptive_height=True,
        )
        for group, title in GROUPS:
            self.content.add_widget(SectionHeader(title))
            for tool in tools_in_group(group):
                self.content.add_widget(self._tool_row(tool))
            self.content.add_widget(self._gap(dp(3)))
        self.content.add_widget(HLine(theme.BORDER_SOFT))
        self.content.add_widget(self._gap(dp(4)))
        self.content.add_widget(SectionHeader("Snap & alignment"))
        self.content.add_widget(
            SwitchRow(
                "snap_grid",
                "Grid snap",
                self.app.state.settings.get("snap_grid", True),
                self.app.set_setting,
            )
        )
        self.content.add_widget(
            SwitchRow(
                "snap_points",
                "Existing points",
                self.app.state.settings.get("snap_points", True),
                self.app.set_setting,
            )
        )
        self.content.add_widget(
            SwitchRow(
                "angle_snap",
                "Angle constraint",
                self.app.state.settings.get("angle_snap", False),
                self.app.set_setting,
            )
        )
        self.content.add_widget(
            StepRow(
                "snap_step",
                "Grid step",
                self.app.state.settings.get("snap_step", 1.0),
                self.app.set_setting,
            )
        )
        self.content.add_widget(self._gap(dp(4)))
        self.content.add_widget(HLine(theme.BORDER_SOFT))
        self.content.add_widget(self._gap(dp(4)))
        self.content.add_widget(SectionHeader("Display"))
        self.content.add_widget(
            SwitchRow(
                "show_labels",
                "Object labels",
                self.app.state.settings.get("show_labels", True),
                self.app.set_setting,
            )
        )
        self.content.add_widget(
            SwitchRow(
                "axes_visible",
                "Axes",
                self.app.state.settings.get("axes_visible", True),
                self.app.set_setting,
            )
        )
        self.content.add_widget(
            SwitchRow(
                "grid_visible",
                "Coordinate grid",
                self.app.state.settings.get("grid_visible", True),
                self.app.set_setting,
            )
        )
        scroll.add_widget(self.content)
        self.add_widget(scroll)

    def _sync(self, *_args) -> None:
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._line_rect.pos = (self.x + self.width - dp(1), self.y)
        self._line_rect.size = (dp(1), self.height)

    @staticmethod
    def _gap(height: float):
        from kivy.uix.widget import Widget

        return Widget(size_hint_y=None, height=height)

    def _tool_row(self, tool: ToolDef) -> ToolRow:
        row = ToolRow(
            tool.id,
            tool.label,
            tool.icon,
            callback=self.app.select_tool,
            shortcut=tool.shortcut,
        )
        self.rows[tool.id] = row
        return row

    def refresh(self) -> None:
        active = self.app.state.active_tool
        for tool_id, row in self.rows.items():
            row.active = tool_id == active
        self.refresh_settings()

    def refresh_settings(self) -> None:
        settings = self.app.state.settings
        for child in self.content.children:
            if isinstance(child, SwitchRow):
                child.set_active(bool(settings.get(child.key, False)))
            elif isinstance(child, StepRow):
                child.set_value(float(settings.get(child._key, 1.0)))
