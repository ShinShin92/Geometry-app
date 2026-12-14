"""Application shell layout."""

from __future__ import annotations

import sys

from kivy.metrics import dp
from kivy.uix.floatlayout import FloatLayout
from kivymd.uix.boxlayout import MDBoxLayout

from geometry_app import platform_win
from geometry_app.ui.canvas import GeometryCanvas
from geometry_app.ui.sidebar import Sidebar
from geometry_app.ui.statusbar import StatusBar
from geometry_app.ui.toolbar import Toolbar
from geometry_app.ui.widgets import Toast


class GeometryRoot(FloatLayout):
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        self._toast = None

        self.main = MDBoxLayout(orientation="vertical", size_hint=(1, 1))
        self.toolbar = Toolbar(app)
        self.body = MDBoxLayout(orientation="horizontal", size_hint=(1, 1))
        self.sidebar = Sidebar(app)
        self.canvas_widget = GeometryCanvas(app, size_hint=(1, 1))
        self.status = StatusBar(app)

        self.body.add_widget(self.sidebar)
        self.body.add_widget(self.canvas_widget)
        self.main.add_widget(self.toolbar)
        self.main.add_widget(self.body)
        self.main.add_widget(self.status)
        self.add_widget(self.main)
        self.apply_layout()

    def apply_layout(self) -> None:
        settings = self.app.state.settings
        sidebar_visible = bool(settings.get("sidebar_visible", True))
        self.sidebar.width = self.sidebar.width_open if sidebar_visible else 0
        self.sidebar.opacity = 1.0 if sidebar_visible else 0.0
        self.sidebar.disabled = not sidebar_visible
        self.toolbar.refresh()
        self.canvas_widget.request_redraw()

    def on_touch_down(self, touch):
        # On Windows borderless mode, handle native edge resize before children.
        if sys.platform.startswith("win"):
            button = str(getattr(touch, "button", "") or "").lower()
            if button == "left" and not platform_win.is_maximized():
                local_x, local_y = self.to_widget(*touch.pos, relative=True)
                hit = platform_win.resize_hit_test(local_x, local_y, self.width, self.height, border=7)
                if hit is not None:
                    # Don't steal clicks from window control buttons (top-right title bar).
                    # They sit inside the top resize border area.
                    if not self._is_window_control_area(local_x, local_y):
                        platform_win.begin_native_resize(hit)
                        return True
        return super().on_touch_down(touch)

    def _is_window_control_area(self, local_x: float, local_y: float) -> bool:
        """True when the point is over the custom title-bar window controls.

        ``local_x/local_y`` are root-local coordinates, and the root is anchored
        at the window origin, so they are also window coordinates.  The toolbar
        performs the per-button conversion itself.
        """
        try:
            return self.toolbar.is_window_control_area((local_x, local_y))
        except Exception:
            return False

    def show_toast(self, text: str, error: bool = False) -> None:
        if self._toast is not None:
            self._toast.dismiss()
        self._toast = Toast(text, error=error)
        self._toast.pos_hint = {"center_x": 0.5, "y": 0.045}
        self._toast.show(self)
