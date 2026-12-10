"""
Geometry App — PyQt6 GUI
Dark professional workspace with Cartesian canvas and collapsible right sidebar.
Run: py gui/main.py
"""

import sys
import math
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QPushButton, QLabel, QFrame, QScrollArea, QSizePolicy,
    QToolButton, QButtonGroup, QStatusBar, QSplitter,
)
from PyQt6.QtCore import (
    Qt, QPointF, QRectF, QSize, pyqtSignal, QPropertyAnimation,
    QEasingCurve, QTimer,
)
from PyQt6.QtGui import (
    QPainter, QPen, QColor, QBrush, QFont, QPainterPath,
    QWheelEvent, QMouseEvent, QKeyEvent, QIcon, QPixmap,
    QFontMetrics, QCursor, QTransform,
)

# ── Palette ───────────────────────────────────────────────────────────
BG       = "#101114"
SURFACE  = "#181A1F"
ELEVATED = "#20232A"
ACCENT   = "#FF8A24"
ACCENT_H = "#FFA64D"
TEXT     = "#F2F2F2"
MUTED    = "#9297A1"
BORDER   = "#30333B"

# ── SVG-style icon paths (24×24 viewBox) drawn with QPainterPath) ─────
# We draw icons inline using QPainter for zero external dependencies.

def _hex(c):
    return QColor(c)


# ══════════════════════════════════════════════════════════════════════
#  Cartesian Canvas
# ══════════════════════════════════════════════════════════════════════
class Canvas(QWidget):
    pointer_moved = pyqtSignal(float, float)   # world x, y

    BASE_SCALE = 48.0
    MIN_SCALE  = 2.0
    MAX_SCALE  = 480.0

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.CrossCursor)

        self._scale = self.BASE_SCALE   # px per world unit
        self._ox = 0.0                  # origin x in screen px
        self._oy = 0.0                  # origin y in screen px
        self._origin_set = False
        self._pan_start = None          # QPointF when panning
        self._show_grid = True
        self._show_axes = True

        # undo / redo stack (view snapshots)
        self._past = []
        self._future = []
        self._gesture_before = None

    # ── view helpers ────────────────────────────────────────────────
    def _snap(self):
        return (self._scale, self._ox, self._oy,
                self._show_grid, self._show_axes)

    def _apply(self, snap):
        self._scale, self._ox, self._oy, self._show_grid, self._show_axes = snap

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
        self.update()

    def redo(self):
        if not self._future: return
        self._past.append(self._snap())
        self._apply(self._future.pop())
        self.update()

    def _world_to_screen(self, wx, wy):
        return QPointF(self._ox + wx * self._scale,
                       self._oy - wy * self._scale)

    def _screen_to_world(self, sx, sy):
        return ((sx - self._ox) / self._scale,
                (self._oy - sy) / self._scale)

    def _grid_step(self):
        raw = 40.0 / max(self._scale, 1e-6)
        exp = math.floor(math.log10(raw)) if raw > 0 else 0
        base = 10 ** exp
        m = raw / base
        nice = 10 if m > 5 else (5 if m > 2 else (2 if m > 1 else 1))
        return nice * base

    def _clamp_scale(self, s):
        return max(self.MIN_SCALE, min(self.MAX_SCALE, s))

    # ── public controls ─────────────────────────────────────────────
    def center_origin(self):
        self._ox = self.width()  / 2.0
        self._oy = self.height() / 2.0
        self._origin_set = True
        self.update()

    def zoom_at(self, sx, sy, factor):
        before = self._snap()
        wx, wy = self._screen_to_world(sx, sy)
        self._scale = self._clamp_scale(self._scale * factor)
        self._ox = sx - wx * self._scale
        self._oy = sy + wy * self._scale
        self._commit(before)
        self.update()

    def zoom_center(self, factor):
        self.zoom_at(self.width() / 2, self.height() / 2, factor)

    def pan_by(self, dx, dy):
        self._ox += dx
        self._oy += dy
        self.update()

    def reset_view(self):
        before = self._snap()
        self._scale = self.BASE_SCALE
        self._ox = self.width()  / 2.0
        self._oy = self.height() / 2.0
        self._commit(before)
        self.update()

    def toggle_grid(self):
        before = self._snap()
        self._show_grid = not self._show_grid
        self._commit(before)
        self.update()

    def toggle_axes(self):
        before = self._snap()
        self._show_axes = not self._show_axes
        self._commit(before)
        self.update()

    def show_grid(self): return self._show_grid
    def show_axes(self): return self._show_axes
    def scale(self):     return self._scale

    # ── events ──────────────────────────────────────────────────────
    def resizeEvent(self, event):
        if not self._origin_set:
            self.center_origin()
        super().resizeEvent(event)

    def wheelEvent(self, event: QWheelEvent):
        delta = event.angleDelta().y()
        factor = 1.12 if delta > 0 else 1 / 1.12
        pos = event.position()
        self.zoom_at(pos.x(), pos.y(), factor)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() in (Qt.MouseButton.LeftButton,
                              Qt.MouseButton.MiddleButton):
            self._pan_start = event.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        pos = event.position()
        if self._pan_start is not None:
            dx = pos.x() - self._pan_start.x()
            dy = pos.y() - self._pan_start.y()
            self.pan_by(dx, dy)
            self._pan_start = pos
        wx, wy = self._screen_to_world(pos.x(), pos.y())
        self.pointer_moved.emit(wx, wy)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() in (Qt.MouseButton.LeftButton,
                              Qt.MouseButton.MiddleButton):
            self._pan_start = None
            self.setCursor(Qt.CursorShape.CrossCursor)
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent):
        pos = event.position()
        before = self._snap()
        self._ox += self.width()  / 2 - pos.x()
        self._oy += self.height() / 2 - pos.y()
        self._commit(before)
        self.update()

    def keyPressEvent(self, event: QKeyEvent):
        step = 120 if event.modifiers() & Qt.KeyboardModifier.ShiftModifier else 48
        k = event.key()
        if k == Qt.Key.Key_Left:  self.pan_by( step, 0)
        elif k == Qt.Key.Key_Right: self.pan_by(-step, 0)
        elif k == Qt.Key.Key_Up:    self.pan_by(0,  step)
        elif k == Qt.Key.Key_Down:  self.pan_by(0, -step)
        elif k == Qt.Key.Key_Home:  self.reset_view()
        else: super().keyPressEvent(event)

    # ── paint ────────────────────────────────────────────────────────
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        w, h = self.width(), self.height()

        # background
        p.fillRect(0, 0, w, h, _hex(BG))

        step    = self._grid_step()
        major_n = 5
        px_step = step * self._scale

        x0w, _ = self._screen_to_world(0, 0)
        x1w, _ = self._screen_to_world(w, 0)
        _, y0w  = self._screen_to_world(0, 0)
        _, y1w  = self._screen_to_world(0, h)

        i_start = math.floor(min(x0w, x1w) / step) - 1
        i_end   = math.ceil( max(x0w, x1w) / step) + 1
        j_start = math.floor(min(y0w, y1w) / step) - 1
        j_end   = math.ceil( max(y0w, y1w) / step) + 1

        def is_major(idx):
            return ((idx % major_n) + major_n) % major_n == 0

        if self._show_grid:
            # minor lines
            p.setPen(QPen(_hex("#2A2D36"), 1))
            for i in range(i_start, i_end + 1):
                if is_major(i): continue
                sx = round(self._ox + i * step * self._scale) + 0.5
                p.drawLine(int(sx), 0, int(sx), h)
            for j in range(j_start, j_end + 1):
                if is_major(j): continue
                sy = round(self._oy - j * step * self._scale) + 0.5
                p.drawLine(0, int(sy), w, int(sy))

            # major lines
            p.setPen(QPen(_hex("#454B58"), 1))
            for i in range(i_start, i_end + 1):
                if not is_major(i): continue
                if self._show_axes and i == 0: continue
                sx = round(self._ox + i * step * self._scale) + 0.5
                p.drawLine(int(sx), 0, int(sx), h)
            for j in range(j_start, j_end + 1):
                if not is_major(j): continue
                if self._show_axes and j == 0: continue
                sy = round(self._oy - j * step * self._scale) + 0.5
                p.drawLine(0, int(sy), w, int(sy))

        if self._show_axes:
            pen = QPen(_hex(ACCENT), 1.5)
            p.setPen(pen)
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

            # X axis
            y_axis = round(self._oy) + 0.5
            if -1 <= y_axis <= h + 1:
                p.drawLine(0, int(y_axis), w, int(y_axis))
            # Y axis
            x_axis = round(self._ox) + 0.5
            if -1 <= x_axis <= w + 1:
                p.drawLine(int(x_axis), 0, int(x_axis), h)

            # arrows
            p.setBrush(QBrush(_hex(ACCENT)))
            self._draw_arrow(p, w - 10, self._oy, 0)
            self._draw_arrow(p, self._ox, 10, -math.pi / 2)

            # axis labels
            font = QFont("Segoe UI", 10)
            p.setFont(font)
            p.setPen(_hex(ACCENT))
            x_label_y = max(14, min(h - 6, self._oy - 6))
            p.drawText(w - 20, int(x_label_y), "X")
            y_label_x = max(6, min(w - 16, self._ox + 6))
            p.drawText(int(y_label_x), 18, "Y")

            # origin dot + label
            if 18 < self._ox < w - 8 and 8 < self._oy < h - 18:
                p.setBrush(QBrush(_hex(ACCENT)))
                p.setPen(Qt.PenStyle.NoPen)
                p.drawEllipse(QPointF(self._ox, self._oy), 3.2, 3.2)
                p.setPen(_hex(MUTED))
                p.setFont(QFont("Segoe UI", 10))
                p.drawText(int(self._ox) - 20, int(self._oy) + 16, "0")

            # tick labels
            if px_step * major_n >= 56:
                p.setFont(QFont("Segoe UI", 10))
                p.setPen(_hex(MUTED))
                for i in range(i_start, i_end + 1):
                    if not is_major(i) or i == 0: continue
                    world_x = i * step
                    sx = self._ox + world_x * self._scale
                    if sx < 28 or sx > w - 28: continue
                    sy = max(4, min(h - 16, self._oy + 6))
                    label = self._fmt_tick(world_x)
                    fm = QFontMetrics(p.font())
                    tw = fm.horizontalAdvance(label)
                    p.drawText(int(sx - tw / 2), int(sy + 12), label)
                for j in range(j_start, j_end + 1):
                    if not is_major(j) or j == 0: continue
                    world_y = j * step
                    sy = self._oy - world_y * self._scale
                    if sy < 16 or sy > h - 16: continue
                    sx = max(6, min(w - 8, self._ox - 6))
                    label = self._fmt_tick(world_y)
                    fm = QFontMetrics(p.font())
                    tw = fm.horizontalAdvance(label)
                    p.drawText(int(sx - tw - 2), int(sy + 4), label)

        p.end()

    def _draw_arrow(self, p, x, y, angle):
        p.save()
        p.translate(x, y)
        p.rotate(math.degrees(angle))
        path = QPainterPath()
        path.moveTo(0, 0)
        path.lineTo(-8, -3.4)
        path.lineTo(-8,  3.4)
        path.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(_hex(ACCENT)))
        p.drawPath(path)
        p.restore()

    @staticmethod
    def _fmt_tick(value):
        r = round(value * 1000) / 1000
        if r == 0: return "0"
        if abs(r) >= 1000: return str(int(r))
        if r == int(r): return str(int(r))
        return str(r)


# ══════════════════════════════════════════════════════════════════════
#  Icon button (text label used as icon for zero-dependency icons)
# ══════════════════════════════════════════════════════════════════════
ICON_CHARS = {
    "hamburger": "☰",
    "undo":      "↩",
    "redo":      "↪",
    "zoom_in":   "⊕",
    "zoom_out":  "⊖",
    "reset":     "⌖",
    "grid":      "⊞",
    "axes":      "⊥",
    "select":    "↖",
    "point":     "·",
    "line":      "⟋",
    "segment":   "—",
    "ray":       "→",
    "circle":    "○",
    "polygon":   "⬡",
    "pan":       "✥",
    "midpoint":  "⊿",
    "intersect": "✕",
    "perp":      "⊾",
    "parallel":  "⫿",
    "translate": "⇒",
    "rotate":    "↻",
    "reflect":   "⇔",
    "scale_t":   "⤡",
    "distance":  "↔",
    "angle":     "∠",
    "area":      "▭",
    "coords":    "⊕",
    "gear":      "⚙",
    "snap":      "⊹",
    "lang":      "⌨",
}


class IconButton(QToolButton):
    def __init__(self, icon_key, tooltip="", checkable=False, parent=None):
        super().__init__(parent)
        self.setText(ICON_CHARS.get(icon_key, "?"))
        self.setToolTip(tooltip)
        self.setCheckable(checkable)
        self.setFixedSize(QSize(30, 30))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._apply_style(False)
        if checkable:
            self.toggled.connect(lambda checked: self._apply_style(checked))

    def _apply_style(self, checked):
        if checked:
            bg = "rgba(255,138,36,0.16)"
            color = ACCENT
        else:
            bg = "transparent"
            color = MUTED
        self.setStyleSheet(f"""
            QToolButton {{
                background: {bg};
                color: {color};
                border: none;
                border-radius: 4px;
                font-size: 15px;
                padding: 0;
            }}
            QToolButton:hover {{
                background: {ELEVATED};
                color: {ACCENT_H};
            }}
            QToolButton:disabled {{
                color: #444;
                background: transparent;
            }}
        """)


# ══════════════════════════════════════════════════════════════════════
#  Top Toolbar
# ══════════════════════════════════════════════════════════════════════
class Toolbar(QWidget):
    def __init__(self, canvas: Canvas, sidebar, parent=None):
        super().__init__(parent)
        self._canvas = canvas
        self._sidebar = sidebar
        self.setFixedHeight(42)
        self.setStyleSheet(f"background:{SURFACE}; border-bottom:1px solid {BORDER};")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 10, 0)
        layout.setSpacing(4)

        # Brand
        brand = QLabel("◈  Geometry")
        brand.setStyleSheet(f"color:{TEXT}; font-size:14px; font-weight:700; "
                            f"letter-spacing:1px;")
        layout.addWidget(brand)

        self._sep(layout)

        # Undo / Redo
        self._undo_btn = IconButton("undo", "Undo  (Ctrl+Z)")
        self._redo_btn = IconButton("redo", "Redo  (Ctrl+Y)")
        self._undo_btn.clicked.connect(canvas.undo)
        self._redo_btn.clicked.connect(canvas.redo)
        layout.addWidget(self._undo_btn)
        layout.addWidget(self._redo_btn)

        self._sep(layout)

        # Zoom
        self._zoom_out_btn = IconButton("zoom_out", "Zoom Out  (Ctrl+-)")
        self._zoom_label = QPushButton("100%")
        self._zoom_label.setFixedSize(52, 28)
        self._zoom_label.setToolTip("Reset view  (Ctrl+0)")
        self._zoom_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self._zoom_label.setStyleSheet(f"""
            QPushButton {{
                background: transparent; color: {MUTED};
                border: none; border-radius: 4px;
                font-size: 12px; font-variant-numeric: tabular-nums;
            }}
            QPushButton:hover {{ background: {ELEVATED}; color: {ACCENT_H}; }}
        """)
        self._zoom_in_btn  = IconButton("zoom_in",  "Zoom In   (Ctrl++)")
        self._reset_btn    = IconButton("reset",    "Reset view (Ctrl+0)")

        self._zoom_out_btn.clicked.connect(lambda: canvas.zoom_center(1 / 1.2))
        self._zoom_in_btn.clicked.connect( lambda: canvas.zoom_center(1.2))
        self._zoom_label.clicked.connect(canvas.reset_view)
        self._reset_btn.clicked.connect(canvas.reset_view)

        layout.addWidget(self._zoom_out_btn)
        layout.addWidget(self._zoom_label)
        layout.addWidget(self._zoom_in_btn)
        layout.addWidget(self._reset_btn)

        self._sep(layout)

        # Grid / Axes toggles
        self._grid_btn = IconButton("grid", "Toggle grid  (G)", checkable=True)
        self._axes_btn = IconButton("axes", "Toggle axes  (A)", checkable=True)
        self._grid_btn.setChecked(True)
        self._axes_btn.setChecked(True)
        self._grid_btn.toggled.connect(lambda _: canvas.toggle_grid())
        self._axes_btn.toggled.connect(lambda _: canvas.toggle_axes())
        layout.addWidget(self._grid_btn)
        layout.addWidget(self._axes_btn)

        layout.addStretch()

        # Sync timer
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._sync)
        self._timer.start(200)

    def _sep(self, layout):
        line = QFrame()
        line.setFrameShape(QFrame.Shape.VLine)
        line.setFixedWidth(1)
        line.setFixedHeight(18)
        line.setStyleSheet(f"color:{BORDER};")
        layout.addWidget(line)
        layout.addSpacing(2)

    def _sync(self):
        self._undo_btn.setEnabled(self._canvas.can_undo())
        self._redo_btn.setEnabled(self._canvas.can_redo())
        pct = round(self._canvas.scale() / Canvas.BASE_SCALE * 100)
        self._zoom_label.setText(f"{pct}%")


# ══════════════════════════════════════════════════════════════════════
#  Sidebar nav item
# ══════════════════════════════════════════════════════════════════════
class NavItem(QToolButton):
    def __init__(self, icon_key, label, shortcut="", pending=False, parent=None):
        super().__init__(parent)
        self._icon_key = icon_key
        self._label    = label
        self._shortcut = shortcut
        self._pending  = pending
        self._collapsed = False
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(34)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,
                           QSizePolicy.Policy.Fixed)
        self._update()

    def set_collapsed(self, collapsed):
        self._collapsed = collapsed
        self._update()

    def _update(self):
        char = ICON_CHARS.get(self._icon_key, "?")
        tip = self._label
        if self._shortcut: tip += f"  ({self._shortcut})"
        if self._pending:  tip += "  [Pending]"
        self.setToolTip(tip)

        if self._collapsed:
            self.setText(char)
            self.setStyleSheet(self._style(icon_only=True))
        else:
            badge = "  ·" if self._pending else ""
            sc    = f"  {self._shortcut}" if self._shortcut else ""
            self.setText(f" {char}  {self._label}{badge}{sc}")
            self.setStyleSheet(self._style(icon_only=False))

    def _style(self, icon_only):
        align = "center" if icon_only else "left"
        pad   = "0" if icon_only else "0 10px"
        return f"""
            QToolButton {{
                background: transparent;
                color: {TEXT};
                border: none;
                border-radius: 4px;
                font-size: {"15px" if icon_only else "12px"};
                text-align: {align};
                padding: {pad};
            }}
            QToolButton:hover {{
                background: {ELEVATED};
                color: {ACCENT_H};
            }}
            QToolButton:checked {{
                background: rgba(255,138,36,0.14);
                color: {ACCENT};
                border-left: 2px solid {ACCENT};
            }}
        """


# ══════════════════════════════════════════════════════════════════════
#  Sidebar
# ══════════════════════════════════════════════════════════════════════
TOOL_GROUPS = [
    ("Geometry", "geometry", [
        ("select",    "select",    "Select",        "V", False),
        ("point",     "point",     "Point",         "P", True),
        ("line",      "line",      "Line",          "L", True),
        ("segment",   "segment",   "Segment",       "S", True),
        ("ray",       "ray",       "Ray",           "R", True),
        ("circle",    "circle",    "Circle",        "C", True),
        ("polygon",   "polygon",   "Polygon",       "N", True),
    ]),
    ("Drawing Tools", "pencil", [
        ("pan",       "pan",       "Pan",           "H", False),
        ("midpoint",  "midpoint",  "Midpoint",      "",  True),
        ("intersect", "intersect", "Intersection",  "",  True),
        ("perp",      "perp",      "Perpendicular", "",  True),
        ("parallel",  "parallel",  "Parallel",      "",  True),
    ]),
    ("Transformations", "transform", [
        ("translate", "translate", "Translate",     "",  True),
        ("rotate",    "rotate",    "Rotate",        "",  True),
        ("reflect",   "reflect",   "Reflect",       "",  True),
        ("scale_t",   "scale_t",   "Scale",         "",  True),
    ]),
    ("Measurements", "measure", [
        ("distance",  "distance",  "Distance",      "",  True),
        ("angle",     "angle",     "Angle",         "",  True),
        ("area",      "area",      "Area",          "",  True),
        ("coords",    "coords",    "Coordinates",   "K", False),
    ]),
]


class Sidebar(QWidget):
    tool_changed = pyqtSignal(str)

    EXPANDED_W  = 260
    COLLAPSED_W = 64

    def __init__(self, parent=None):
        super().__init__(parent)
        self._collapsed = False
        self.setFixedWidth(self.EXPANDED_W)
        self.setStyleSheet(f"background:{SURFACE}; "
                           f"border-left:1px solid {BORDER};")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── header ──────────────────────────────────────────────────
        header = QWidget()
        header.setFixedHeight(42)
        header.setStyleSheet(f"border-bottom:1px solid {BORDER};")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(12, 0, 12, 0)
        hl.setSpacing(8)

        self._hamburger = QToolButton()
        self._hamburger.setText("☰")
        self._hamburger.setFixedSize(34, 34)
        self._hamburger.setCursor(Qt.CursorShape.PointingHandCursor)
        self._hamburger.setToolTip("Collapse sidebar  (B)")
        self._hamburger.setStyleSheet(f"""
            QToolButton {{
                background: transparent; color: {MUTED};
                border: none; border-radius: 4px; font-size: 16px;
            }}
            QToolButton:hover {{ background:{ELEVATED}; color:{ACCENT_H}; }}
        """)
        self._hamburger.clicked.connect(self.toggle)

        self._title = QLabel("TOOLS")
        self._title.setStyleSheet(f"color:{MUTED}; font-size:11px; "
                                  f"font-weight:700; letter-spacing:2px;")

        hl.addWidget(self._hamburger)
        hl.addWidget(self._title)
        hl.addStretch()
        root.addWidget(header)

        # ── scroll area ─────────────────────────────────────────────
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(f"""
            QScrollArea {{ border: none; background: transparent; }}
            QScrollBar:vertical {{
                background: transparent; width: 4px; margin: 0;
            }}
            QScrollBar::handle:vertical {{
                background: {BORDER}; border-radius: 2px; min-height: 20px;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0;
            }}
        """)

        inner = QWidget()
        inner.setStyleSheet("background: transparent;")
        self._nav_layout = QVBoxLayout(inner)
        self._nav_layout.setContentsMargins(0, 4, 0, 16)
        self._nav_layout.setSpacing(0)

        self._all_items: list[NavItem] = []
        self._btn_group = QButtonGroup(self)
        self._btn_group.setExclusive(True)

        for group_label, group_icon, items in TOOL_GROUPS:
            # group header
            lbl = QLabel(f" {ICON_CHARS.get(group_icon,'·')}  {group_label}")
            lbl.setFixedHeight(28)
            lbl.setStyleSheet(f"color:{MUTED}; font-size:10px; "
                              f"font-weight:700; letter-spacing:1px; "
                              f"padding-top:10px;")
            lbl.setObjectName(f"grp_{group_label}")
            self._nav_layout.addWidget(lbl)

            for tool_id, icon_key, label, shortcut, pending in items:
                item = NavItem(icon_key, label, shortcut, pending)
                item.setObjectName(tool_id)
                item.clicked.connect(
                    lambda _, tid=tool_id: self.tool_changed.emit(tid))
                self._btn_group.addButton(item)
                self._all_items.append(item)
                self._nav_layout.addWidget(item)

        # Settings group
        sep_lbl = QLabel(f" ⚙  Settings")
        sep_lbl.setFixedHeight(28)
        sep_lbl.setStyleSheet(f"color:{MUTED}; font-size:10px; "
                              f"font-weight:700; letter-spacing:1px; "
                              f"padding-top:10px;")
        self._nav_layout.addWidget(sep_lbl)

        snap_btn = QToolButton()
        snap_btn.setText(" ⊹  Snap to grid")
        snap_btn.setCheckable(True)
        snap_btn.setFixedHeight(34)
        snap_btn.setSizePolicy(QSizePolicy.Policy.Expanding,
                               QSizePolicy.Policy.Fixed)
        snap_btn.setStyleSheet(f"""
            QToolButton {{
                background: transparent; color:{TEXT};
                border: none; border-radius:4px;
                font-size:12px; text-align:left; padding:0 10px;
            }}
            QToolButton:hover {{ background:{ELEVATED}; color:{ACCENT_H}; }}
            QToolButton:checked {{ color:{ACCENT}; }}
        """)
        self._nav_layout.addWidget(snap_btn)
        self._nav_layout.addStretch()

        scroll.setWidget(inner)
        root.addWidget(scroll, 1)

        # select first item by default
        if self._all_items:
            self._all_items[0].setChecked(True)

        # animation
        self._anim = QPropertyAnimation(self, b"minimumWidth")
        self._anim.setDuration(180)
        self._anim.setEasingCurve(QEasingCurve.Type.InOutQuad)
        self._anim2 = QPropertyAnimation(self, b"maximumWidth")
        self._anim2.setDuration(180)
        self._anim2.setEasingCurve(QEasingCurve.Type.InOutQuad)

    def toggle(self):
        self._collapsed = not self._collapsed
        target = self.COLLAPSED_W if self._collapsed else self.EXPANDED_W

        self._anim.stop(); self._anim2.stop()
        self._anim.setStartValue(self.width())
        self._anim.setEndValue(target)
        self._anim2.setStartValue(self.width())
        self._anim2.setEndValue(target)
        self._anim.start(); self._anim2.start()

        self._title.setVisible(not self._collapsed)
        for item in self._all_items:
            item.set_collapsed(self._collapsed)

        # update group labels
        for lbl in self.findChildren(QLabel):
            if lbl.objectName().startswith("grp_"):
                lbl.setVisible(not self._collapsed)


# ══════════════════════════════════════════════════════════════════════
#  Status bar
# ══════════════════════════════════════════════════════════════════════
class StatusBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(26)
        self.setStyleSheet(f"background:{SURFACE}; border-top:1px solid {BORDER};")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 12, 0)
        layout.setSpacing(8)

        self._msg = QLabel("Select — Drag to pan. Scroll to zoom.")
        self._msg.setStyleSheet(f"color:{MUTED}; font-size:11px;")
        layout.addWidget(self._msg, 1)

        self._coords = QLabel("x —   y —")
        self._coords.setStyleSheet(
            f"color:{MUTED}; font-size:11px; font-variant-numeric:tabular-nums;")
        layout.addWidget(self._coords)

    def set_tool(self, name, pending=False):
        msg = f"{name} — {'Pending: geometry engine not connected' if pending else 'Drag to pan. Scroll to zoom.'}"
        self._msg.setText(msg)
        self._msg.setStyleSheet(
            f"color:{'#F2F2F2' if pending else MUTED}; font-size:11px;")

    def set_coords(self, x, y):
        def fmt(v):
            if abs(v) >= 100: return f"{v:.1f}"
            return f"{v:.2f}"
        self._coords.setText(f"x {fmt(x)}   y {fmt(y)}")


# ══════════════════════════════════════════════════════════════════════
#  Main Window
# ══════════════════════════════════════════════════════════════════════
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Geometry")
        self.resize(1280, 800)
        self.setMinimumSize(640, 480)
        self.setStyleSheet(f"background:{BG}; color:{TEXT};")

        # central widget
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # left: workspace column
        workspace_col = QWidget()
        workspace_col.setStyleSheet(f"background:{BG};")
        col_layout = QVBoxLayout(workspace_col)
        col_layout.setContentsMargins(0, 0, 0, 0)
        col_layout.setSpacing(0)

        # canvas
        self._canvas = Canvas()
        self._canvas.setSizePolicy(QSizePolicy.Policy.Expanding,
                                   QSizePolicy.Policy.Expanding)

        # sidebar (created before toolbar so toolbar can reference it)
        self._sidebar = Sidebar()

        # toolbar
        self._toolbar = Toolbar(self._canvas, self._sidebar)

        # status bar
        self._status = StatusBar()

        col_layout.addWidget(self._toolbar)
        col_layout.addWidget(self._canvas, 1)
        col_layout.addWidget(self._status)

        main_layout.addWidget(workspace_col, 1)
        main_layout.addWidget(self._sidebar)

        # signals
        self._canvas.pointer_moved.connect(self._status.set_coords)
        self._sidebar.tool_changed.connect(self._on_tool)

    def _on_tool(self, tool_id):
        PENDING = {
            "point","line","segment","ray","circle","polygon",
            "midpoint","intersect","perp","parallel",
            "translate","rotate","reflect","scale_t",
            "distance","angle","area",
        }
        pending = tool_id in PENDING
        self._status.set_tool(tool_id.capitalize(), pending)

    def keyPressEvent(self, event: QKeyEvent):
        mod = event.modifiers()
        key = event.key()
        ctrl = mod & Qt.KeyboardModifier.ControlModifier

        if ctrl:
            if key == Qt.Key.Key_Z:
                self._canvas.undo(); return
            if key == Qt.Key.Key_Y:
                self._canvas.redo(); return
            if key in (Qt.Key.Key_Plus, Qt.Key.Key_Equal):
                self._canvas.zoom_center(1.2); return
            if key == Qt.Key.Key_Minus:
                self._canvas.zoom_center(1 / 1.2); return
            if key == Qt.Key.Key_0:
                self._canvas.reset_view(); return

        if key == Qt.Key.Key_G: self._canvas.toggle_grid(); return
        if key == Qt.Key.Key_A: self._canvas.toggle_axes(); return
        if key == Qt.Key.Key_B: self._sidebar.toggle();     return

        super().keyPressEvent(event)


# ══════════════════════════════════════════════════════════════════════
#  Entry point
# ══════════════════════════════════════════════════════════════════════
def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Geometry")
    app.setStyle("Fusion")

    # dark palette for native widgets
    from PyQt6.QtGui import QPalette
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window,          QColor(BG))
    palette.setColor(QPalette.ColorRole.WindowText,      QColor(TEXT))
    palette.setColor(QPalette.ColorRole.Base,            QColor(SURFACE))
    palette.setColor(QPalette.ColorRole.AlternateBase,   QColor(ELEVATED))
    palette.setColor(QPalette.ColorRole.ToolTipBase,     QColor(ELEVATED))
    palette.setColor(QPalette.ColorRole.ToolTipText,     QColor(TEXT))
    palette.setColor(QPalette.ColorRole.Text,            QColor(TEXT))
    palette.setColor(QPalette.ColorRole.Button,          QColor(SURFACE))
    palette.setColor(QPalette.ColorRole.ButtonText,      QColor(TEXT))
    palette.setColor(QPalette.ColorRole.Highlight,       QColor(ACCENT))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#000"))
    app.setPalette(palette)

    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
