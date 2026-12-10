"""
Geometry App — KivyMD 2.0 GUI
Dark professional workspace: Cartesian canvas + collapsible right sidebar.
Run: py gui/main.py
"""

import math
from kivy.config import Config
Config.set("graphics", "width",  "1280")
Config.set("graphics", "height", "800")
Config.set("graphics", "minimum_width",  "640")
Config.set("graphics", "minimum_height", "480")
Config.set("input", "mouse", "mouse,disable_multitouch")

from kivy.app import App
from kivy.uix.widget import Widget
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.togglebutton import ToggleButton
from kivy.uix.floatlayout import FloatLayout
from kivy.graphics import (
    Color, Line, Ellipse, Rectangle, Triangle,
)
from kivy.graphics.context_instructions import PushMatrix, PopMatrix, Rotate, Translate
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.clock import Clock
from kivy.animation import Animation
from kivy.properties import (
    BooleanProperty, NumericProperty, StringProperty, ObjectProperty,
)
from kivymd.app import MDApp
from kivymd.uix.button import MDIconButton, MDFlatButton
from kivymd.uix.tooltip import MDTooltip
from kivymd.uix.label import MDLabel
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.scrollview import MDScrollView

# ── Palette ───────────────────────────────────────────────────────────
def _rgb(h):
    h = h.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return r / 255, g / 255, b / 255

BG        = _rgb("101114")
SURFACE   = _rgb("181A1F")
ELEVATED  = _rgb("20232A")
ACCENT    = _rgb("FF8A24")
ACCENT_H  = _rgb("FFA64D")
TEXT      = _rgb("F2F2F2")
MUTED     = _rgb("9297A1")
BORDER    = _rgb("30333B")
GRID_MIN  = _rgb("2A2D36")
GRID_MAJ  = _rgb("454B58")

# ── Tool catalog ─────────────────────────────────────────────────────
TOOL_GROUPS = [
    ("Geometry", "draw", [
        ("select",      "cursor-default",          "Select",        "V", False),
        ("point",       "circle-small",            "Point",         "P", True),
        ("line",        "slash-forward",           "Line",          "L", True),
        ("segment",     "minus",                   "Segment",       "S", True),
        ("ray",         "ray-start-arrow",         "Ray",           "R", True),
        ("circle",      "circle-outline",          "Circle",        "C", True),
        ("polygon",     "hexagon-outline",         "Polygon",       "N", True),
    ]),
    ("Drawing Tools", "pencil", [
        ("pan",         "hand-right-outline",      "Pan",           "H", False),
        ("midpoint",    "middleware-outline",       "Midpoint",      "",  True),
        ("intersect",   "set-center",              "Intersection",  "",  True),
        ("perp",        "angle-right",             "Perpendicular", "",  True),
        ("parallel",    "equal",                   "Parallel",      "",  True),
    ]),
    ("Transformations", "rotate-3d-variant", [
        ("translate",   "arrow-right",             "Translate",     "",  True),
        ("rotate",      "rotate-right",            "Rotate",        "",  True),
        ("reflect",     "reflect-horizontal",      "Reflect",       "",  True),
        ("scale_t",     "arrow-expand-all",        "Scale",         "",  True),
    ]),
    ("Measurements", "ruler", [
        ("distance",    "arrow-left-right",        "Distance",      "",  True),
        ("angle",       "angle-acute",             "Angle",         "",  True),
        ("area",        "rectangle-outline",       "Area",          "",  True),
        ("coords",      "crosshairs-gps",          "Coordinates",   "K", False),
    ]),
]

PENDING_TOOLS = {
    "point","line","segment","ray","circle","polygon",
    "midpoint","intersect","perp","parallel",
    "translate","rotate","reflect","scale_t",
    "distance","angle","area",
}


# ══════════════════════════════════════════════════════════════════════
#  Cartesian Canvas
# ══════════════════════════════════════════════════════════════════════
class CartesianCanvas(Widget):
    BASE_SCALE = 48.0
    MIN_SCALE  = 2.0
    MAX_SCALE  = 480.0

    pointer_x = NumericProperty(0)
    pointer_y = NumericProperty(0)

    def __init__(self, **kw):
        super().__init__(**kw)
        self._scale = self.BASE_SCALE
        self._ox    = 0.0
        self._oy    = 0.0
        self._origin_set = False
        self._pan_touch  = None
        self._pan_last   = None
        self._show_grid  = True
        self._show_axes  = True
        self._past   = []
        self._future = []

        self.bind(size=self._on_size, pos=self._on_size)

    # ── view helpers ────────────────────────────────────────────────
    def _snap(self):
        return (self._scale, self._ox, self._oy,
                self._show_grid, self._show_axes)

    def _apply(self, s):
        self._scale, self._ox, self._oy, self._show_grid, self._show_axes = s

    def _commit(self, before):
        if before and before != self._snap():
            self._past.append(before)
            if len(self._past) > 80:
                self._past.pop(0)
            self._future.clear()

    def can_undo(self): return bool(self._past)
    def can_redo(self): return bool(self._future)

    def undo(self):
        if not self._past: return
        self._future.append(self._snap())
        self._apply(self._past.pop())
        self._redraw()

    def redo(self):
        if not self._future: return
        self._past.append(self._snap())
        self._apply(self._future.pop())
        self._redraw()

    def _w2s(self, wx, wy):
        return (self._ox + wx * self._scale,
                self._oy + wy * self._scale)

    def _s2w(self, sx, sy):
        return ((sx - self._ox) / self._scale,
                (sy - self._oy) / self._scale)

    def _grid_step(self):
        raw = 40.0 / max(self._scale, 1e-6)
        exp = math.floor(math.log10(raw)) if raw > 0 else 0
        base = 10 ** exp
        m = raw / base
        nice = 10 if m > 5 else (5 if m > 2 else (2 if m > 1 else 1))
        return nice * base

    def _clamp(self, s):
        return max(self.MIN_SCALE, min(self.MAX_SCALE, s))

    # ── public controls ─────────────────────────────────────────────
    def _on_size(self, *_):
        if not self._origin_set and self.width > 1 and self.height > 1:
            self._ox = self.x + self.width  / 2.0
            self._oy = self.y + self.height / 2.0
            self._origin_set = True
        self._redraw()

    def toggle_grid(self):
        b = self._snap()
        self._show_grid = not self._show_grid
        self._commit(b); self._redraw()

    def toggle_axes(self):
        b = self._snap()
        self._show_axes = not self._show_axes
        self._commit(b); self._redraw()

    def zoom_at(self, sx, sy, factor):
        b = self._snap()
        wx, wy = self._s2w(sx, sy)
        self._scale = self._clamp(self._scale * factor)
        self._ox = sx - wx * self._scale
        self._oy = sy - wy * self._scale
        self._commit(b); self._redraw()

    def zoom_center(self, factor):
        self.zoom_at(
            self.x + self.width  / 2,
            self.y + self.height / 2,
            factor,
        )

    def pan_by(self, dx, dy):
        self._ox += dx
        self._oy += dy
        self._redraw()

    def reset_view(self):
        b = self._snap()
        self._scale = self.BASE_SCALE
        self._ox = self.x + self.width  / 2.0
        self._oy = self.y + self.height / 2.0
        self._commit(b); self._redraw()

    def show_grid(self): return self._show_grid
    def show_axes(self): return self._show_axes
    def scale(self):     return self._scale

    # ── touch ────────────────────────────────────────────────────────
    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos): return False
        touch.grab(self)
        self._pan_touch = touch.uid
        self._pan_last  = touch.pos
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self: return False
        if touch.uid == self._pan_touch and self._pan_last:
            dx = touch.x - self._pan_last[0]
            dy = touch.y - self._pan_last[1]
            self.pan_by(dx, dy)
            self._pan_last = touch.pos
            wx, wy = self._s2w(touch.x, touch.y)
            self.pointer_x = wx
            self.pointer_y = wy
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is not self: return False
        touch.ungrab(self)
        self._pan_touch = None
        self._pan_last  = None
        # scroll wheel zoom
        if hasattr(touch, "button"):
            if touch.button == "scrollup":
                self.zoom_at(touch.x, touch.y, 1.12)
            elif touch.button == "scrolldown":
                self.zoom_at(touch.x, touch.y, 1 / 1.12)
        return True

    # ── draw ─────────────────────────────────────────────────────────
    def _fmt_tick(self, v):
        r = round(v * 1000) / 1000
        if r == 0: return "0"
        if abs(r) >= 1000: return str(int(r))
        if r == int(r): return str(int(r))
        return str(r)

    def _redraw(self, *_):
        self.canvas.clear()
        w, h = self.width, self.height
        x0, y0 = self.x, self.y

        step    = self._grid_step()
        major_n = 5
        px_step = step * self._scale

        def is_major(i):
            return ((i % major_n) + major_n) % major_n == 0

        # world bounds
        wl, _  = self._s2w(x0, y0)
        wr, _  = self._s2w(x0 + w, y0)
        _, wb  = self._s2w(x0, y0)
        _, wt  = self._s2w(x0, y0 + h)

        i_start = math.floor(min(wl, wr) / step) - 1
        i_end   = math.ceil( max(wl, wr) / step) + 1
        j_start = math.floor(min(wb, wt) / step) - 1
        j_end   = math.ceil( max(wb, wt) / step) + 1

        with self.canvas:
            # background
            Color(*BG, 1)
            Rectangle(pos=(x0, y0), size=(w, h))

            if self._show_grid:
                # minor vertical
                Color(*GRID_MIN, 1)
                for i in range(i_start, i_end + 1):
                    if is_major(i): continue
                    sx = self._ox + i * step * self._scale
                    if sx < x0 or sx > x0 + w: continue
                    Line(points=[sx, y0, sx, y0 + h], width=0.8)

                # minor horizontal
                for j in range(j_start, j_end + 1):
                    if is_major(j): continue
                    sy = self._oy + j * step * self._scale
                    if sy < y0 or sy > y0 + h: continue
                    Line(points=[x0, sy, x0 + w, sy], width=0.8)

                # major vertical
                Color(*GRID_MAJ, 1)
                for i in range(i_start, i_end + 1):
                    if not is_major(i): continue
                    if self._show_axes and i == 0: continue
                    sx = self._ox + i * step * self._scale
                    if sx < x0 or sx > x0 + w: continue
                    Line(points=[sx, y0, sx, y0 + h], width=0.9)

                # major horizontal
                for j in range(j_start, j_end + 1):
                    if not is_major(j): continue
                    if self._show_axes and j == 0: continue
                    sy = self._oy + j * step * self._scale
                    if sy < y0 or sy > y0 + h: continue
                    Line(points=[x0, sy, x0 + w, sy], width=0.9)

            if self._show_axes:
                Color(*ACCENT, 1)
                # X axis (horizontal)
                sy_axis = self._oy
                if y0 <= sy_axis <= y0 + h:
                    Line(points=[x0, sy_axis, x0 + w, sy_axis], width=1.4)
                # Y axis (vertical)
                sx_axis = self._ox
                if x0 <= sx_axis <= x0 + w:
                    Line(points=[sx_axis, y0, sx_axis, y0 + h], width=1.4)

                # arrow right (X+)
                ax = x0 + w - dp(10)
                ay = self._oy
                Line(points=[ax, ay,
                              ax - dp(8), ay - dp(3.4),
                              ax - dp(8), ay + dp(3.4),
                              ax, ay], width=1)

                # arrow up (Y+)
                bx = self._ox
                by = y0 + h - dp(10)
                Line(points=[bx, by,
                              bx - dp(3.4), by - dp(8),
                              bx + dp(3.4), by - dp(8),
                              bx, by], width=1)

                # origin dot
                ox, oy = self._ox, self._oy
                if x0 + 18 < ox < x0 + w - 8 and y0 + 8 < oy < y0 + h - 18:
                    Color(*ACCENT, 1)
                    r = dp(3.5)
                    Ellipse(pos=(ox - r, oy - r), size=(r * 2, r * 2))

    def _redraw_schedule(self, *_):
        Clock.schedule_once(lambda dt: self._redraw(), 0)


# ══════════════════════════════════════════════════════════════════════
#  Toolbar button
# ══════════════════════════════════════════════════════════════════════
class ToolbarBtn(MDIconButton):
    def __init__(self, icon, tooltip="", toggle=False, **kw):
        super().__init__(**kw)
        self.icon        = icon
        self.tooltip_text = tooltip
        self._toggle     = toggle
        self._active     = False
        self.size_hint   = (None, None)
        self.size        = (dp(34), dp(34))
        self.theme_icon_color = "Custom"
        self.icon_color  = list(MUTED) + [1]
        self.md_bg_color = [0, 0, 0, 0]
        self.radius      = [dp(4)]

    def set_active(self, v):
        self._active = v
        if v:
            self.icon_color  = list(ACCENT) + [1]
            self.md_bg_color = list(ACCENT) + [0.16]
        else:
            self.icon_color  = list(MUTED) + [1]
            self.md_bg_color = [0, 0, 0, 0]

    def on_enter(self, *_):
        self.icon_color = list(ACCENT_H) + [1]

    def on_leave(self, *_):
        c = ACCENT if self._active else MUTED
        self.icon_color = list(c) + [1]


# ══════════════════════════════════════════════════════════════════════
#  Top Toolbar widget
# ══════════════════════════════════════════════════════════════════════
class TopToolbar(MDBoxLayout):
    def __init__(self, canvas_widget, **kw):
        super().__init__(**kw)
        self._canvas = canvas_widget
        self.orientation = "horizontal"
        self.size_hint_y = None
        self.height = dp(44)
        self.padding = [dp(10), 0, dp(10), 0]
        self.spacing = dp(4)
        self.md_bg_color = list(SURFACE) + [1]

        # border bottom drawn via canvas
        with self.canvas.after:
            Color(*BORDER, 1)
            self._border_line = Line(
                points=[0, 0, 0, 0], width=1,
            )
        self.bind(pos=self._update_border, size=self._update_border)

        # Brand
        brand = MDLabel(
            text="◈  Geometry",
            size_hint=(None, 1),
            width=dp(120),
            font_style="Body1",
            bold=True,
            theme_text_color="Custom",
            text_color=list(TEXT) + [1],
        )
        self.add_widget(brand)
        self._sep()

        # Undo / Redo
        self._undo = ToolbarBtn("undo", "Undo (Ctrl+Z)")
        self._redo = ToolbarBtn("redo", "Redo (Ctrl+Y)")
        self._undo.bind(on_release=lambda _: canvas_widget.undo())
        self._redo.bind(on_release=lambda _: canvas_widget.redo())
        self.add_widget(self._undo)
        self.add_widget(self._redo)
        self._sep()

        # Zoom
        self._zoom_out = ToolbarBtn("magnify-minus-outline", "Zoom Out (Ctrl+-)")
        self._zoom_out.bind(on_release=lambda _: canvas_widget.zoom_center(1 / 1.2))
        self.add_widget(self._zoom_out)

        self._zoom_lbl = Button(
            text="100%",
            size_hint=(None, None),
            size=(dp(52), dp(30)),
            background_normal="",
            background_color=(*ELEVATED, 0),
            color=(*MUTED, 1),
            font_size=sp(12),
        )
        self._zoom_lbl.bind(on_release=lambda _: canvas_widget.reset_view())
        self.add_widget(self._zoom_lbl)

        self._zoom_in = ToolbarBtn("magnify-plus-outline", "Zoom In (Ctrl++)")
        self._zoom_in.bind(on_release=lambda _: canvas_widget.zoom_center(1.2))
        self.add_widget(self._zoom_in)

        self._reset = ToolbarBtn("fit-to-screen-outline", "Reset view (Ctrl+0)")
        self._reset.bind(on_release=lambda _: canvas_widget.reset_view())
        self.add_widget(self._reset)
        self._sep()

        # Grid / Axes
        self._grid_btn = ToolbarBtn("grid", "Toggle grid (G)", toggle=True)
        self._axes_btn = ToolbarBtn("axis-arrow", "Toggle axes (A)", toggle=True)
        self._grid_btn.set_active(True)
        self._axes_btn.set_active(True)

        self._grid_btn.bind(on_release=self._toggle_grid)
        self._axes_btn.bind(on_release=self._toggle_axes)
        self.add_widget(self._grid_btn)
        self.add_widget(self._axes_btn)

        # spacer
        spacer = Widget()
        self.add_widget(spacer)

        # sync timer
        Clock.schedule_interval(self._sync, 0.2)

    def _sep(self):
        sep = Widget(size_hint=(None, None), size=(dp(1), dp(18)))
        with sep.canvas:
            Color(*BORDER, 1)
            Rectangle(pos=sep.pos, size=sep.size)
        sep.bind(pos=lambda w, v: setattr(
            sep.canvas.children[-1], "pos", v))
        self.add_widget(sep)
        self.add_widget(Widget(size_hint=(None, 1), width=dp(2)))

    def _update_border(self, *_):
        self._border_line.points = [
            self.x, self.y,
            self.x + self.width, self.y,
        ]

    def _toggle_grid(self, *_):
        self._canvas.toggle_grid()
        self._grid_btn.set_active(self._canvas.show_grid())

    def _toggle_axes(self, *_):
        self._canvas.toggle_axes()
        self._axes_btn.set_active(self._canvas.show_axes())

    def _sync(self, dt):
        pct = round(self._canvas.scale() / CartesianCanvas.BASE_SCALE * 100)
        self._zoom_lbl.text = f"{pct}%"
        self._undo.icon_color = (
            list(TEXT) + [1] if self._canvas.can_undo()
            else list(MUTED) + [0.4]
        )
        self._redo.icon_color = (
            list(TEXT) + [1] if self._canvas.can_redo()
            else list(MUTED) + [0.4]
        )


# ══════════════════════════════════════════════════════════════════════
#  Sidebar nav item
# ══════════════════════════════════════════════════════════════════════
class NavItem(MDBoxLayout):
    active = BooleanProperty(False)

    def __init__(self, tool_id, icon, label, shortcut="",
                 pending=False, group=None, **kw):
        super().__init__(**kw)
        self.tool_id   = tool_id
        self._pending  = pending
        self._group    = group
        self._collapsed = False

        self.orientation = "horizontal"
        self.size_hint_y = None
        self.height = dp(36)
        self.padding = [dp(10), 0, dp(8), 0]
        self.spacing = dp(8)
        self.radius  = [dp(4)]

        # active indicator bar
        with self.canvas.before:
            self._bar_color = Color(*ACCENT, 0)
            self._bar = Rectangle(pos=self.pos, size=(dp(2), self.height))
        self.bind(pos=self._update_bar, size=self._update_bar)

        # icon
        self._icon_btn = MDIconButton(
            icon=icon,
            size_hint=(None, None),
            size=(dp(24), dp(24)),
            theme_icon_color="Custom",
            icon_color=list(MUTED) + [1],
        )
        self.add_widget(self._icon_btn)

        # label
        badge = "  ·" if pending else ""
        sc    = f"  {shortcut}" if shortcut else ""
        self._lbl = MDLabel(
            text=f"{label}{badge}{sc}",
            theme_text_color="Custom",
            text_color=list(TEXT) + [1],
            font_style="Body2",
            size_hint=(1, 1),
        )
        self.add_widget(self._lbl)

        self.on_active(self, False)
        self.bind(on_touch_down=self._on_tap)
        self._icon_btn.bind(on_release=lambda _: self._fire())

    def _fire(self):
        if self._group:
            self._group(self.tool_id)

    def _on_tap(self, widget, touch):
        if self.collide_point(*touch.pos):
            self._fire()
            return True
        return False

    def on_active(self, instance, value):
        if value:
            self.md_bg_color = (*ACCENT, 0.14)
            self._icon_btn.icon_color = list(ACCENT) + [1]
            self._lbl.text_color = list(ACCENT) + [1]
            self._bar_color.a = 1
        else:
            self.md_bg_color = (0, 0, 0, 0)
            self._icon_btn.icon_color = list(MUTED) + [1]
            self._lbl.text_color = list(TEXT) + [1]
            self._bar_color.a = 0

    def _update_bar(self, *_):
        self._bar.pos  = (self.x, self.y + dp(8))
        self._bar.size = (dp(2), self.height - dp(16))

    def set_collapsed(self, v):
        self._collapsed = v
        self._lbl.opacity = 0 if v else 1

    def on_touch_move(self, touch): return False


# ══════════════════════════════════════════════════════════════════════
#  Sidebar
# ══════════════════════════════════════════════════════════════════════
from kivy.metrics import sp

class Sidebar(MDBoxLayout):
    EXPANDED_W  = dp(260)
    COLLAPSED_W = dp(64)

    def __init__(self, on_tool=None, **kw):
        super().__init__(**kw)
        self._on_tool = on_tool
        self._collapsed = False
        self._all_items: list[NavItem] = []
        self._active_tool = "select"

        self.orientation = "vertical"
        self.size_hint   = (None, 1)
        self.width       = self.EXPANDED_W
        self.md_bg_color = list(SURFACE) + [1]

        # border left
        with self.canvas.before:
            Color(*BORDER, 1)
            self._border = Line(points=[0, 0, 0, 0], width=1)
        self.bind(pos=self._upd_border, size=self._upd_border)

        # ── Header ──────────────────────────────────────────────────
        header = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(44),
            padding=[dp(10), 0, dp(10), 0],
            spacing=dp(8),
            md_bg_color=list(SURFACE) + [1],
        )
        with header.canvas.after:
            Color(*BORDER, 1)
            self._hdr_line = Line(points=[0, 0, 0, 0], width=1)
        header.bind(pos=self._upd_hdr, size=self._upd_hdr)

        self._hamburger = MDIconButton(
            icon="menu",
            size_hint=(None, None),
            size=(dp(36), dp(36)),
            theme_icon_color="Custom",
            icon_color=list(MUTED) + [1],
        )
        self._hamburger.bind(on_release=lambda _: self.toggle())

        self._title = MDLabel(
            text="TOOLS",
            theme_text_color="Custom",
            text_color=list(MUTED) + [1],
            font_style="Overline",
            size_hint=(1, 1),
        )

        header.add_widget(self._hamburger)
        header.add_widget(self._title)
        self.add_widget(header)

        # ── Scroll area ──────────────────────────────────────────────
        scroll = MDScrollView(
            size_hint=(1, 1),
            do_scroll_x=False,
            bar_width=dp(4),
            scroll_type=["bars", "content"],
        )

        self._nav = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            padding=[0, dp(4), 0, dp(16)],
            spacing=0,
        )
        self._nav.bind(minimum_height=self._nav.setter("height"))

        # build groups
        for group_label, group_icon, tools in TOOL_GROUPS:
            # group label
            grp_lbl = MDLabel(
                text=f"  {group_label.upper()}",
                theme_text_color="Custom",
                text_color=list(MUTED) + [1],
                font_style="Overline",
                size_hint_y=None,
                height=dp(32),
            )
            grp_lbl.padding = [dp(16), 0, 0, 0]
            self._nav.add_widget(grp_lbl)

            for tool_id, icon, label, shortcut, pending in tools:
                item = NavItem(
                    tool_id=tool_id,
                    icon=icon,
                    label=label,
                    shortcut=shortcut,
                    pending=pending,
                    group=self._select_tool,
                )
                # margin wrapper
                wrapper = MDBoxLayout(
                    size_hint_y=None,
                    height=dp(36),
                    padding=[dp(6), dp(1), dp(6), dp(1)],
                    md_bg_color=(0, 0, 0, 0),
                )
                wrapper.add_widget(item)
                self._nav.add_widget(wrapper)
                self._all_items.append(item)

        # Settings
        settings_lbl = MDLabel(
            text="  SETTINGS",
            theme_text_color="Custom",
            text_color=list(MUTED) + [1],
            font_style="Overline",
            size_hint_y=None,
            height=dp(32),
        )
        self._nav.add_widget(settings_lbl)

        # Snap toggle
        self._snap_item = NavItem(
            tool_id="snap",
            icon="grid-large",
            label="Snap to grid",
            group=lambda _: self._toggle_snap(),
        )
        snap_wrapper = MDBoxLayout(
            size_hint_y=None, height=dp(36),
            padding=[dp(6), dp(1), dp(6), dp(1)],
        )
        snap_wrapper.add_widget(self._snap_item)
        self._nav.add_widget(snap_wrapper)

        scroll.add_widget(self._nav)
        self.add_widget(scroll)

        # select first tool
        self._select_tool("select")

    def _upd_border(self, *_):
        self._border.points = [
            self.x, self.y,
            self.x, self.y + self.height,
        ]

    def _upd_hdr(self, widget, *_):
        self._hdr_line.points = [
            widget.x, widget.y,
            widget.x + widget.width, widget.y,
        ]

    def _select_tool(self, tool_id):
        self._active_tool = tool_id
        for item in self._all_items:
            item.active = (item.tool_id == tool_id)
        if self._on_tool:
            self._on_tool(tool_id)

    def _toggle_snap(self):
        self._snap_item.active = not self._snap_item.active

    def toggle(self):
        self._collapsed = not self._collapsed
        target = self.COLLAPSED_W if self._collapsed else self.EXPANDED_W
        Animation(width=target, duration=0.18, t="in_out_quad").start(self)
        self._title.opacity = 0 if self._collapsed else 1
        for item in self._all_items + [self._snap_item]:
            item.set_collapsed(self._collapsed)


# ══════════════════════════════════════════════════════════════════════
#  Status bar
# ══════════════════════════════════════════════════════════════════════
class StatusBar(MDBoxLayout):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.orientation = "horizontal"
        self.size_hint_y = None
        self.height = dp(28)
        self.padding = [dp(12), 0, dp(12), 0]
        self.spacing = dp(8)
        self.md_bg_color = list(SURFACE) + [1]

        with self.canvas.before:
            Color(*BORDER, 1)
            self._line = Line(points=[0, 0, 0, 0], width=1)
        self.bind(pos=self._upd, size=self._upd)

        self._msg = MDLabel(
            text="Select — Drag to pan. Scroll to zoom.",
            theme_text_color="Custom",
            text_color=list(MUTED) + [1],
            font_style="Caption",
            size_hint=(1, 1),
        )
        self.add_widget(self._msg)

        self._coords = MDLabel(
            text="x —   y —",
            theme_text_color="Custom",
            text_color=list(MUTED) + [1],
            font_style="Caption",
            size_hint=(None, 1),
            width=dp(140),
            halign="right",
        )
        self.add_widget(self._coords)

    def _upd(self, *_):
        self._line.points = [
            self.x, self.y + self.height,
            self.x + self.width, self.y + self.height,
        ]

    def set_tool(self, name, pending=False):
        msg = (f"{name} — Pending: geometry engine not connected"
               if pending else
               f"{name} — Drag to pan. Scroll to zoom.")
        self._msg.text = msg
        c = list(TEXT) if pending else list(MUTED)
        self._msg.text_color = c + [1]

    def set_coords(self, x, y):
        def fmt(v):
            if abs(v) >= 100: return f"{v:.1f}"
            return f"{v:.2f}"
        self._coords.text = f"x {fmt(x)}   y {fmt(y)}"


# ══════════════════════════════════════════════════════════════════════
#  Root layout
# ══════════════════════════════════════════════════════════════════════
class RootLayout(MDBoxLayout):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.orientation = "horizontal"

        # left column
        col = MDBoxLayout(
            orientation="vertical",
            size_hint=(1, 1),
            md_bg_color=list(BG) + [1],
        )

        self._canvas = CartesianCanvas(size_hint=(1, 1))
        self._status = StatusBar()
        self._toolbar = TopToolbar(self._canvas)
        self._sidebar = Sidebar(on_tool=self._on_tool)

        col.add_widget(self._toolbar)
        col.add_widget(self._canvas)
        col.add_widget(self._status)

        self.add_widget(col)
        self.add_widget(self._sidebar)

        # wire coords
        self._canvas.bind(pointer_x=self._on_pointer,
                          pointer_y=self._on_pointer)

        # keyboard
        Window.bind(on_key_down=self._on_key)

    def _on_pointer(self, *_):
        self._status.set_coords(
            self._canvas.pointer_x,
            self._canvas.pointer_y,
        )

    def _on_tool(self, tool_id):
        pending = tool_id in PENDING_TOOLS
        self._status.set_tool(tool_id.capitalize(), pending)

    def _on_key(self, window, key, scancode, codepoint, modifiers):
        ctrl = "ctrl" in modifiers
        c = codepoint or ""

        if ctrl:
            if c == "z":   self._canvas.undo();                return True
            if c == "y":   self._canvas.redo();                return True
            if c == "+":   self._canvas.zoom_center(1.2);      return True
            if c == "-":   self._canvas.zoom_center(1 / 1.2);  return True
            if c == "0":   self._canvas.reset_view();           return True

        if c == "g":  self._canvas.toggle_grid(); return True
        if c == "a":  self._canvas.toggle_axes(); return True
        if c == "b":  self._sidebar.toggle();     return True

        # arrow pan
        STEP = 120 if "shift" in modifiers else 48
        if key == 276: self._canvas.pan_by( STEP, 0); return True  # left
        if key == 275: self._canvas.pan_by(-STEP, 0); return True  # right
        if key == 273: self._canvas.pan_by(0,  STEP); return True  # up
        if key == 274: self._canvas.pan_by(0, -STEP); return True  # down
        if key == 278: self._canvas.reset_view();      return True  # Home

        return False


# ══════════════════════════════════════════════════════════════════════
#  App
# ══════════════════════════════════════════════════════════════════════
class GeometryApp(MDApp):
    def build(self):
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "Orange"
        self.title = "Geometry"
        Window.clearcolor = (*BG, 1)
        return RootLayout()


if __name__ == "__main__":
    GeometryApp().run()
