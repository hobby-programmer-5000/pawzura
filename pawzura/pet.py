"""Original vector SD character, articulated at runtime; no sprite/video dependencies."""
from __future__ import annotations

import math
import random
import time
from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF, QCursor
from PySide6.QtWidgets import QApplication, QWidget
from . import windows
from .config import safe_character, safe_pet_position


def fit_pet_position(point, size, areas):
    """Fit in the nearest logical work area; never clamp to a virtual bounding box."""
    if not areas:
        return None, QPointF(0, 0)
    candidates = []
    for index, area in enumerate(areas):
        x = max(area.left(), min(point.x(), max(area.left(), area.right() - size.width() + 1)))
        y = max(area.top(), min(point.y(), max(area.top(), area.bottom() - size.height() + 1)))
        candidates.append(((x - point.x()) ** 2 + (y - point.y()) ** 2, index, QPointF(x, y)))
    _, index, fitted = min(candidates, key=lambda candidate: candidate[0])
    return index, fitted


def _screen_physical_rect(screen) -> QRectF:
    """Return screen bounds in physical virtual-desktop pixels."""
    geometry = screen.geometry()
    dpr = max(1.0, float(screen.devicePixelRatio()))
    return QRectF(geometry.x(), geometry.y(), geometry.width() * dpr, geometry.height() * dpr)


def _pick_screen(point: QPointF, screens, rect_fn):
    """Pick the screen enclosing `point`, falling back to the nearest screen."""
    if not screens:
        return None
    px, py = point.x(), point.y()
    best, best_dist = None, float("inf")
    for screen in screens:
        rect = rect_fn(screen)
        if rect.left() <= px < rect.right() and rect.top() <= py < rect.bottom():
            return screen
        cx = max(rect.left(), min(px, rect.right()))
        cy = max(rect.top(), min(py, rect.bottom()))
        dist = (cx - px) ** 2 + (cy - py) ** 2
        if dist < best_dist:
            best, best_dist = screen, dist
    return best


def logical_to_physical(point: QPointF, screens=None):
    """Convert a Qt logical point into `(screen, physical_point)`."""
    screens = QApplication.screens() if screens is None else screens
    screen = _pick_screen(point, screens, lambda s: QRectF(s.geometry()))
    if screen is None:
        return None, QPointF(point)
    geometry = screen.geometry()
    dpr = max(1.0, float(screen.devicePixelRatio()))
    return screen, QPointF(geometry.x() + (point.x() - geometry.x()) * dpr,
                           geometry.y() + (point.y() - geometry.y()) * dpr)


def physical_center_to_logical(phys_center: QPointF, width: float, height: float, screens=None):
    """Map a physical center to `(target_screen, logical_top_left)` avoiding mixed-DPI gaps."""
    screens = QApplication.screens() if screens is None else screens
    screen = _pick_screen(phys_center, screens, _screen_physical_rect)
    if screen is None:
        return None, QPointF(phys_center.x() - width / 2, phys_center.y() - height / 2)
    geometry = screen.geometry()
    dpr = max(1.0, float(screen.devicePixelRatio()))
    return screen, QPointF(geometry.x() + (phys_center.x() - geometry.x()) / dpr - width / 2,
                           geometry.y() + (phys_center.y() - geometry.y()) / dpr - height / 2)


def _place_overlay(widget: QWidget, point: QPointF, offset_x: float, offset_y: float):
    """Attach an overlay window to the screen owning its target before moving."""
    screens = QApplication.screens()
    src_screen, phys_point = logical_to_physical(point, screens)
    dpr = max(1.0, float(src_screen.devicePixelRatio())) if src_screen is not None else 1.0
    phys_center = phys_point + QPointF((offset_x + widget.width() / 2) * dpr, (offset_y + widget.height() / 2) * dpr)
    target_screen, pos = physical_center_to_logical(phys_center, widget.width(), widget.height(), screens)
    handle = widget.windowHandle()
    if handle is None and widget.testAttribute(Qt.WidgetAttribute.WA_WState_Created) is False:
        widget.winId()
        handle = widget.windowHandle()
    if target_screen is not None and handle is not None and handle.screen() != target_screen:
        handle.setScreen(target_screen)
    widget.move(round(pos.x()), round(pos.y()))


def draw_character(painter: QPainter, spec: dict, phase=0.0, facing=1, biting=False, pose="walk", motion_clip=None, motion_time=None):
    p = painter
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.save()
    if spec.get("kind") == "artwork" and spec.get("animation_id") and spec.get("representation") != "2.5d_parallax":
        from .motion_pack import frame
        clip = motion_clip or (("bite_right" if facing >= 0 else "bite_left") if biting else
                               ("walk_right" if facing >= 0 else "walk_left") if pose == "walk" else
                               pose if pose in ("wave", "hop", "cheer") else "idle_front")
        item = frame(spec, clip, phase / 9 if motion_time is None else motion_time)
        if item is not None:
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            p.drawImage(QRectF(0, 0, 144, 144), item[0])
            p.restore()
            return
    if facing < 0:
        p.translate(144, 0)
        p.scale(-1, 1)
    if spec.get("kind") == "artwork":
        from .artwork import load_artwork
        image = load_artwork(spec.get("art_id"))
        if not image.isNull():
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            if not biting and not spec.get("rig"):
                p.translate(72, 136)
                p.rotate(math.sin(phase) * 2)
                p.translate(-72, -136 - abs(math.sin(phase)) * 3)
            from .art_rig import draw_rig
            if not draw_rig(p, spec, phase, "bite" if biting else pose, facing=facing):
                p.drawImage(QRectF(0, 0, 144, 144), image)
            if biting:
                x, y = 144 * spec["mouth_x"], 144 * spec["mouth_y"]
                p.setPen(QPen(QColor("#34304a"), 1.5))
                p.setBrush(QColor("#fff4e5"))
                p.drawEllipse(QRectF(x - 4, y - 2, 8, 5))
            p.restore()
            return
    outline = QColor("#34304a")
    body = QColor(spec["body"])
    accent = QColor(spec["accent"])
    p.setPen(QPen(outline, 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    bounce = abs(math.sin(phase)) * 3
    p.translate(0, -bounce)
    wings = spec.get("wings", "none")
    if wings != "none":
        p.setBrush(accent.lighter(115))
        for mirrored in (False, True):
            p.save()
            if mirrored:
                p.translate(144, 0)
                p.scale(-1, 1)
            p.translate(0, math.sin(phase * 1.5) * 3)
            if wings == "fairy":
                p.drawEllipse(QRectF(8, 69, 39, 25))
                p.drawEllipse(QRectF(14, 92, 30, 20))
            else:
                path = QPainterPath(QPointF(46, 103))
                path.cubicTo(28, 81, 18, 68, 7, 65)
                path.lineTo(10, 103)
                path.quadTo(23, 94, 25, 113)
                path.quadTo(34, 101, 46, 111)
                path.closeSubpath()
                p.drawPath(path)
            p.restore()
    # Tail and articulated feet.
    p.setBrush(body.lighter(110))
    tail = spec.get("tail", "puff")
    if tail == "puff":
        p.drawEllipse(QRectF(28, 99 + math.sin(phase) * 2, 24, 20))
    elif tail == "cat":
        path = QPainterPath(QPointF(48, 120))
        path.cubicTo(15, 126, 12, 100 + math.sin(phase) * 5, 24, 91)
        p.setPen(QPen(body.darker(110), 10, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawPath(path)
        p.setPen(QPen(outline, 2.5))
    elif tail == "fox":
        p.drawPolygon(QPolygonF([QPointF(52, 113), QPointF(21, 91 + math.sin(phase) * 3),
                                QPointF(13, 116), QPointF(31, 132), QPointF(54, 123)]))
        p.setBrush(accent)
        p.drawPolygon(QPolygonF([QPointF(21, 91 + math.sin(phase) * 3), QPointF(13, 116), QPointF(29, 111)]))
    for side, offset in ((0, 0), (1, math.pi)):
        x = 51 + side * 29 + math.sin(phase + offset) * 6
        y = 126 - max(0, math.cos(phase + offset)) * 6
        p.setBrush(accent)
        p.drawEllipse(QRectF(x, y, 22, 12))
    p.setBrush(body)
    p.drawRoundedRect(QRectF(47, 85, 55, 44), 20, 20)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(body.lighter(125))
    p.drawEllipse(QRectF(59, 99, 30, 23))
    p.setPen(QPen(outline, 2.5))
    p.setBrush(body)
    ear = spec["ears"]
    sway = math.sin(phase / 2) * 3
    if ear == "rabbit":
        p.save()
        p.translate(44, 43)
        p.rotate(-12 + sway)
        p.drawRoundedRect(QRectF(-9, -37, 20, 45), 10, 10)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(accent)
        p.drawRoundedRect(QRectF(-3, -30, 8, 30), 4, 4)
        p.restore()
        p.save()
        p.translate(98, 43)
        p.rotate(16 - sway)
        p.drawRoundedRect(QRectF(-9, -37, 20, 45), 10, 10)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(accent)
        p.drawRoundedRect(QRectF(-3, -30, 8, 30), 4, 4)
        p.restore()
    elif ear in ("cat", "fox"):
        tip = 7 if ear == "fox" else 18
        p.drawPolygon(QPolygonF([QPointF(32, 49), QPointF(32, tip), QPointF(58, 34)]))
        p.drawPolygon(QPolygonF([QPointF(86, 34), QPointF(110, tip), QPointF(112, 51)]))
        if ear == "fox":
            p.setBrush(accent)
            p.drawPolygon(QPolygonF([QPointF(36, 38), QPointF(36, 18), QPointF(49, 34)]))
            p.drawPolygon(QPolygonF([QPointF(95, 34), QPointF(106, 18), QPointF(108, 40)]))
    elif ear == "bear":
        p.drawEllipse(QRectF(27, 23, 30, 30))
        p.drawEllipse(QRectF(88, 23, 30, 30))
        p.setBrush(accent)
        p.drawEllipse(QRectF(34, 30, 16, 16))
        p.drawEllipse(QRectF(95, 30, 16, 16))
    p.setBrush(body)
    p.drawRoundedRect(QRectF(26, 34, 94, 65), 31, 31)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(body.lighter(112))
    p.drawEllipse(QRectF(36, 38, 72, 32))
    # A tiny fringe, varied by seed but never a named character design.
    p.setBrush(body.darker(108))
    p.drawPolygon(QPolygonF([QPointF(56, 37), QPointF(77, 38), QPointF(69, 52)]))
    blink = math.sin(phase / 9) > 0.995
    eyes = spec.get("eyes", "round")
    eye_color = QColor(spec.get("eye_color", "#34304a"))
    for x in (53, 94):
        p.setBrush(eye_color)
        if blink or eyes == "sleepy":
            p.setPen(QPen(eye_color, 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(QPointF(x - 5, 67), QPointF(x + 5, 67))
            p.setPen(Qt.PenStyle.NoPen)
        elif eyes == "happy":
            p.setPen(QPen(eye_color, 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawArc(QRectF(x - 6, 61, 12, 14), 15 * 16, 150 * 16)
            p.setPen(Qt.PenStyle.NoPen)
        else:
            p.drawEllipse(QRectF(x - 5, 57, 11, 17))
            p.setBrush(QColor("#fffdf7"))
            p.drawEllipse(QRectF(x - 2, 59, 4, 5))
    markings = spec.get("markings", "none")
    p.setBrush(accent)
    if markings in ("freckles", "spots"):
        radius = 1.6 if markings == "freckles" else 3.2
        for x in (40, 46, 100, 106):
            p.drawEllipse(QPointF(x, 78 + (x % 4)), radius, radius)
    elif markings == "stripes":
        p.setPen(QPen(accent, 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for x in (40, 103):
            p.drawLine(QPointF(x, 72), QPointF(x + 7, 76))
            p.drawLine(QPointF(x, 81), QPointF(x + 7, 83))
        p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#ee92aa"))
    p.setOpacity(0.6)
    p.drawEllipse(QRectF(38, 74, 15, 7))
    p.drawEllipse(QRectF(97, 74, 15, 7))
    p.setOpacity(1)
    p.setPen(QPen(outline, 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    if biting:
        p.setBrush(QColor("#65405d"))
        p.drawEllipse(QRectF(66, 73, 24, 20))
        p.setBrush(QColor("#fffdf7"))
        p.drawPolygon(QPolygonF([QPointF(70, 75), QPointF(76, 75), QPointF(73, 82)]))
        p.drawPolygon(QPolygonF([QPointF(81, 75), QPointF(87, 75), QPointF(84, 82)]))
    else:
        p.drawArc(QRectF(64, 73, 12, 10), 180 * 16, 165 * 16)
        p.drawArc(QRectF(75, 73, 12, 10), 195 * 16, 165 * 16)
    p.setBrush(accent)
    accessory = spec["accessory"]
    if accessory == "scarf":
        p.drawRoundedRect(QRectF(43, 93, 61, 10), 5, 5)
        p.drawRoundedRect(QRectF(87, 100, 12, 21 + math.sin(phase) * 3), 4, 4)
    elif accessory == "star":
        points = []
        for i in range(10):
            angle = i * math.pi / 5 - math.pi / 2
            radius = 10 if i % 2 == 0 else 4.5
            points.append(QPointF(75 + radius * math.cos(angle), 109 + radius * math.sin(angle)))
        p.drawPolygon(QPolygonF(points))
    elif accessory == "leaf":
        p.drawEllipse(QRectF(66, 101, 20, 12))
        p.drawLine(QPointF(67, 112), QPointF(84, 103))
    elif accessory == "bow":
        p.drawPolygon(QPolygonF([QPointF(75, 103), QPointF(56, 96), QPointF(56, 116)]))
        p.drawPolygon(QPolygonF([QPointF(75, 103), QPointF(94, 96), QPointF(94, 116)]))
        p.drawEllipse(QRectF(70, 100, 10, 10))
    elif accessory == "bell":
        p.drawRoundedRect(QRectF(43, 93, 61, 8), 4, 4)
        p.drawEllipse(QRectF(66, 100, 20, 20))
        p.drawLine(QPointF(70, 114), QPointF(82, 114))
    p.setBrush(body)
    p.drawEllipse(QRectF(38, 103 + math.sin(phase) * 4 - (18 if pose in ("hop", "cheer") else 0), 16, 19))
    p.drawEllipse(QRectF(98, 103 - math.sin(phase) * 4 - (30 if pose in ("wave", "hover", "hop", "cheer") else 0), 16, 19))
    p.restore()


class CharacterPreview(QWidget):
    def __init__(self, spec, parent=None):
        super().__init__(parent)
        self.spec = spec
        self.theme = "dark"
        self.phase = 0.0
        self.pose = "walk"
        self.facing = 1
        self.setMinimumSize(140, 148)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)

    def showEvent(self, event):
        super().showEvent(event)
        if not self.timer.isActive():
            self.timer.start(40)

    def hideEvent(self, event):
        super().hideEvent(event)
        if self.timer.isActive():
            self.timer.stop()

    def tick(self):
        if self.isVisible():
            self.phase += .36 if self.spec.get("animation_id") else .14
            self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        from .theme import tokens as theme_tokens
        t = theme_tokens(self.theme)
        p.setPen(QPen(QColor(t["border-subtle"]), 1))
        p.setBrush(QColor(t["surface-subtle"]))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 14, 14)
        scale = min(self.width() / 180, self.height() / 180)
        p.translate((self.width() - 144 * scale) / 2, (self.height() - 144 * scale) / 2)
        p.scale(scale, scale)
        if self.pose == "hop":
            p.translate(0, -abs(math.sin(self.phase)) * 10)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(t["border-subtle"] if self.theme == "light" else t["surface-canvas"]))
        p.drawEllipse(QRectF(37, 137, 72, 7))
        from .motion_pack import CLIPS
        draw_character(p, self.spec, self.phase, facing=self.facing, pose=self.pose,
                       motion_clip=self.pose if self.spec.get("animation_id") and self.pose in CLIPS else None)


class Crack(QWidget):
    def __init__(self, point: QPointF, label="", parent=None):
        super().__init__(parent, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool | Qt.WindowType.WindowTransparentForInput | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.resize(150, 150)
        self.born = time.monotonic()
        self.label = label
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.show_at(point, label)

    def show_at(self, point, label):
        _place_overlay(self, point, -75, -75)
        self.label = label
        self.born = time.monotonic()
        self.timer.start(30)
        self.show()

    def tick(self):
        if time.monotonic() - self.born > 1.8:
            self.timer.stop()
            self.hide()
        else:
            self.update()

    def paintEvent(self, _):
        age = time.monotonic() - self.born
        p = QPainter(self)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        p.fillRect(self.rect(), Qt.GlobalColor.transparent)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setOpacity(max(0, 1 - age / 1.8))
        if self.label:
            p.setPen(QColor("#eadfff"))
            p.drawText(QRectF(25, 112, 100, 24), Qt.AlignmentFlag.AlignCenter, self.label)
        rng = random.Random(347)
        for i in range(7):
            angle = i * math.tau / 7
            points = [QPointF(75, 75)]
            for distance in (15, 31, 53):
                a = angle + rng.uniform(-0.25, 0.25)
                points.append(QPointF(75 + math.cos(a) * distance, 75 + math.sin(a) * distance))
            for color, width in (("#393148", 3.5), ("#e5e2ff", 1.3)):
                p.setPen(QPen(QColor(color), width))
                p.drawPolyline(QPolygonF(points))
            p.drawLine(points[1], points[1] + QPointF(math.sin(angle) * 15, -math.cos(angle) * 15))


class TabTarget(QWidget):
    """A synthetic tab X, kept separate from every browser/window caption."""
    def __init__(self, point, label, parent=None):
        super().__init__(parent, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool | Qt.WindowType.WindowTransparentForInput | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.resize(180, 44)
        self.show_at(point, label)

    def show_at(self, point, label):
        _place_overlay(self, point, -158, -22)
        self.label = label
        self.show()
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor("#29233e"))
        p.setPen(QPen(QColor("#c5b0f4"), 2))
        p.drawRoundedRect(QRectF(1, 1, 178, 42), 10, 10)
        p.setPen(QColor("#f1eaff"))
        p.drawText(QRectF(8, 2, 130, 40), Qt.AlignmentFlag.AlignCenter, self.label)
        p.drawLine(QPointF(153, 17), QPointF(163, 27))
        p.drawLine(QPointF(163, 17), QPointF(153, 27))


class Pet(QWidget):
    settings_requested = Signal()
    drag_started = Signal()
    placement_changed = Signal(dict)

    def __init__(self, spec, language="en", walk_direction="right", walk_behind_windows=True):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setWindowTitle("Pawzura companion")
        self.setFixedSize(144, 146)
        self.spec = safe_character(spec)
        self.phase = 0.0
        self.walk_direction = -1 if walk_direction == "left" else 1
        self.direction = self.walk_direction
        self.walk_behind_windows = walk_behind_windows is True
        self._window_layer = None
        self.last_tick = time.monotonic()
        self.action = None
        self.pinned = False
        self._press_global = None
        self._press_offset = QPointF()
        self.dragging = False
        self._suppress_click = False
        self.reaction = None
        self.hovered = False
        self.look_direction = 1
        self.click_count = 0
        self.next_idle = time.monotonic() + 12
        from .motion_pack import MotionPlayer
        self.motion_player = MotionPlayer()
        self.motion_clip = "idle_front"
        self.motion_time = 0.0
        self.next_pause = time.monotonic() + random.uniform(7, 13)
        self.pause_until = 0.0
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_language(language)
        self.cracks = []
        self.tab_marker = None
        self.home()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(33)
        QApplication.instance().screenAdded.connect(self.screen_changed)
        QApplication.instance().screenRemoved.connect(self.screen_changed)
        for screen in QApplication.screens():
            self.watch_screen(screen)
        QApplication.instance().screenAdded.connect(self.watch_screen)

    def set_language(self, language):
        self.setToolTip("드래그: 옮기고 고정 · 클릭: 인사/점프/환호 · 더블 클릭/우클릭: 설정" if language == "ko" else
                        "Drag: move and pin · Click: wave / hop / cheer · Double-click / right-click: settings")

    @property
    def pointer_active(self):
        return self._press_global is not None

    def resting_position(self):
        point = self.action["from"] if self.action else QPointF(self.px, self.py)
        return {"x": round(point.x()), "y": round(point.y())}

    def place_at(self, point):
        screens = self.screens()
        index, fitted = fit_pet_position(point, self.size(), [s.availableGeometry() for s in screens])
        if index is not None:
            self.use_screen(screens[index])
        self.px, self.py = fitted.x(), fitted.y()
        nx, ny = round(self.px), round(self.py)
        if (nx, ny) != (self.x(), self.y()):
            self.move(nx, ny)

    def desired_window_layer(self) -> str:
        if self.action is not None:
            return "bite"
        if self.walk_behind_windows and not self.pinned and not self.pointer_active:
            return "behind"
        return "interactive"

    def sync_window_layer(self, force: bool = False) -> str:
        mode = self.desired_window_layer()
        if mode == "behind" and self.hovered:
            self.hovered = False
        if mode == "behind":
            self.setCursor(Qt.CursorShape.ArrowCursor)
        elif self.dragging:
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
        else:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        if not force and mode == self._window_layer:
            return mode
        self._window_layer = mode
        if self.isVisible() or self.testAttribute(Qt.WidgetAttribute.WA_WState_Created):
            behind = mode == "behind"
            windows.set_pet_window_layer(int(self.winId()), topmost=not behind, pass_through=behind, bottom=behind)
        return mode

    def set_walk_behind_windows(self, enabled: bool):
        self.walk_behind_windows = enabled is True
        self.sync_window_layer(force=True)
        self.update()

    def showEvent(self, event):
        super().showEvent(event)
        self.sync_window_layer(force=True)

    def set_placement(self, pinned, position=None):
        self.pinned = pinned is True
        position = safe_pet_position(position)
        self.place_at(QPointF(position["x"], position["y"]) if self.pinned and position else QPointF(self.px, self.py))
        if not self.pinned:
            screen = QApplication.screenAt(self.geometry().center()) or QApplication.primaryScreen()
            if screen:
                self.py = float(max(screen.availableGeometry().top(), screen.availableGeometry().bottom() - self.height() + 1))
                self.move(round(self.px), round(self.py))
        self.sync_window_layer(force=True)
        self.update()

    def set_walk_direction(self, direction):
        self.walk_direction = -1 if direction == "left" else 1
        if self.action is None:
            self.direction = self.walk_direction

    def react(self, kind):
        if self.action or kind not in ("wave", "hop", "cheer"):
            return False
        self.reaction = {"kind": kind, "start": time.monotonic(), "duration": .9 if kind == "hop" else 1.6}
        return True

    def enterEvent(self, event):
        if self.desired_window_layer() == "behind":
            return
        self.hovered = True
        self.look_direction = -1 if QCursor.pos().x() < self.geometry().center().x() else 1
        self.update()

    def leaveEvent(self, event):
        self.hovered = False
        self.update()

    def mouseMoveEvent(self, event):
        self.look_direction = -1 if event.position().x() < self.width() / 2 else 1
        if not self.pointer_active:
            return
        if not event.buttons() & Qt.MouseButton.LeftButton:
            self.reset_pointer()
            return
        if not self.dragging and (event.globalPosition() - self._press_global).manhattanLength() >= QApplication.startDragDistance():
            self.cancel_bite(recover=False, reset_pointer=False)
            self.dragging = True
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            self.drag_started.emit()
        if self.dragging:
            self.place_at(event.globalPosition() - self._press_offset)
            self.update()
        event.accept()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_global = event.globalPosition()
            self._press_offset = event.globalPosition() - QPointF(self.pos())
            self.dragging = False
            self._suppress_click = False
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        active, dragged = self.pointer_active, self.dragging
        if dragged:
            self.place_at(event.globalPosition() - self._press_offset)
            self.pinned = True
        self.reset_pointer()
        if dragged:
            self.sync_window_layer(force=True)
            self.placement_changed.emit(self.resting_position())
        elif active and not self._suppress_click and not self.action:
            kind = ("wave", "hop", "cheer")[self.click_count % 3]
            self.click_count += 1
            self.react(kind)
        self._suppress_click = False
        event.accept()

    def reset_pointer(self, *, sync: bool = True):
        self._press_global = None
        self.dragging = False
        if sync:
            self.sync_window_layer()
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor if self.desired_window_layer() == "behind" else Qt.CursorShape.PointingHandCursor)

    def event(self, event):
        # A lost mouse grab or hiding the pet must not leave a stuck held gesture.
        from PySide6.QtCore import QEvent
        if event.type() in (QEvent.Type.UngrabMouse, QEvent.Type.Hide) and getattr(self, "_press_global", None) is not None:
            self.reset_pointer()
        return super().event(event)

    def watch_screen(self, screen):
        screen.availableGeometryChanged.connect(self.screen_changed)
        screen.geometryChanged.connect(self.screen_changed)

    def screen_changed(self, *_):
        self.cancel_bite()
        self.update()

    def screens(self):
        return sorted(QApplication.screens(), key=lambda s: (s.geometry().x(), s.geometry().y()))

    def use_screen(self, screen):
        handle = self.windowHandle()
        changed = handle is not None and handle.screen() != screen
        if changed:
            handle.setScreen(screen)
        self.setFixedSize(144, 146)
        if changed:
            self.sync_window_layer(force=True)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # A Windows per-monitor DPI transition can deliver a suggested native
        # size even for a constrained tool window. Keep our painter/anchor
        # coordinate system in logical pixels, including during that event.
        if (self.width(), self.height()) != (144, 146) and not getattr(self, "_repairing_size", False):
            self._repairing_size = True
            try:
                self.resize(144, 146)
            finally:
                self._repairing_size = False

    def home(self):
        self.direction = self.walk_direction
        screen = QApplication.primaryScreen()
        if screen is None:
            self.px, self.py = 0.0, 0.0
            return
        area = screen.availableGeometry()
        self.use_screen(screen)
        self.px = float(area.x() + max(0, (area.width() - self.width()) // 2))
        self.py = float(max(area.top(), area.bottom() - self.height() + 1))
        self.move(round(self.px), round(self.py))

    def tab_target_point(self):
        screen = QApplication.screenAt(self.geometry().center()) or QApplication.primaryScreen()
        area = screen.availableGeometry()
        return QPointF(area.center().x(), max(area.top() + 100, area.bottom() - 200))

    def has_motion(self):
        key = (self.spec.get("art_id"), self.spec.get("animation_id"))
        if key != getattr(self, "_motion_key", None):
            from .motion_pack import load_pack, MotionPlayer
            self._motion_key = key
            self._motion_available = bool(load_pack(key[1], key[0]))
            self.motion_player = MotionPlayer()
            self.motion_clip, self.motion_time = "idle_front", 0.0
        return self._motion_available

    def bite(self, point: QPointF, callback, label="", tab=False):
        if self.action or self.pointer_active:
            return False
        # Pointer reactions never replace or complete a guardian action.
        self.reaction = None
        self.move(round(self.px), round(self.py))
        marker = None
        if tab and self.isVisible():
            if self.tab_marker is None:
                self.tab_marker = TabTarget(point, label, self)
            else:
                self.tab_marker.show_at(point, label)
            marker = self.tab_marker
        screens = self.screens()
        from_pos = QPointF(self.px, self.py)
        from_screen, from_phys_center = logical_to_physical(from_pos + QPointF(72, 73), screens)
        point_screen, phys_point = logical_to_physical(point, screens)
        # Compare in physical pixels so mixed-DPI seams cannot invert facing direction.
        self.direction = 1 if phys_point.x() >= from_phys_center.x() else -1
        anchor = QPointF(77 if self.direction >= 0 else 144 - 77, 82)
        if self.spec.get("kind") == "artwork":
            from .artwork import load_artwork
            if not load_artwork(self.spec.get("art_id")).isNull():
                x = 144 * self.spec["mouth_x"]
                anchor = QPointF(x if self.direction >= 0 else 144 - x, 144 * self.spec["mouth_y"])
        if self.has_motion():
            from .motion_pack import frame
            # Latch the target-facing clip for the entire action, independent of cursor gaze.
            item = frame(self.spec, "bite_right" if self.direction >= 0 else "bite_left", .72)
            if item is not None:
                anchor = QPointF(144 * item[1][0], 144 * item[1][1])
        from_dpr = max(1.0, float(from_screen.devicePixelRatio())) if from_screen is not None else 1.0
        to_dpr = max(1.0, float(point_screen.devicePixelRatio())) if point_screen is not None else 1.0
        to_phys_center = phys_point + QPointF((72 - anchor.x()) * to_dpr, (73 - anchor.y()) * to_dpr)
        _, to_pos = physical_center_to_logical(to_phys_center, 144, 146, screens)
        self.action = {
            "start": time.monotonic(), "from": from_pos, "to": to_pos,
            "from_phys": from_phys_center, "to_phys": to_phys_center,
            "from_dpr": from_dpr, "to_dpr": to_dpr,
            "phys_point": phys_point, "point_dpr": to_dpr,
            "point": point, "callback": callback, "hit": False, "label": label, "marker": marker,
        }
        self.sync_window_layer(force=True)
        # Even when the pet is hidden, preserve the timing for browser close acknowledgements.
        return True

    def cancel_bite(self, recover=True, reset_pointer=True):
        if not recover and self.action:
            self.px, self.py = self.action["from"].x(), self.action["from"].y()
        self.clear_marker()
        self.action = None
        self.direction = self.walk_direction
        self.reaction = None
        self.hovered = False
        self._motion_key = None
        from .motion_pack import MotionPlayer
        self.motion_player = MotionPlayer()
        self.motion_clip = "idle_front"
        self.motion_time = 0.0
        if reset_pointer:
            self.reset_pointer()
        if recover:
            self.home()
        else:
            screen = _pick_screen(QPointF(self.px + 72, self.py + 73), self.screens(), lambda s: QRectF(s.geometry()))
            if screen is not None:
                self.use_screen(screen)
            self.move(round(self.px), round(self.py))
        self.sync_window_layer(force=True)

    def clear_marker(self):
        marker = self.action.get("marker") if self.action else None
        if marker:
            marker.hide()
            self.action["marker"] = None

    def dispose(self):
        self.timer.stop()
        self.reset_pointer(sync=False)
        self.reaction = None
        self.hovered = False
        self.clear_marker()
        self.action = None
        app = QApplication.instance()
        app.screenAdded.disconnect(self.screen_changed)
        app.screenRemoved.disconnect(self.screen_changed)
        app.screenAdded.disconnect(self.watch_screen)
        for screen in app.screens():
            screen.availableGeometryChanged.disconnect(self.screen_changed)
            screen.geometryChanged.disconnect(self.screen_changed)
        for crack in self.cracks:
            crack.timer.stop()
            crack.close()
            crack.deleteLater()
        self.cracks.clear()
        if self.tab_marker:
            self.tab_marker.close()
            self.tab_marker.deleteLater()
            self.tab_marker = None
        self.close()
        self.deleteLater()

    def tick(self):
        action = self.action
        visible = self.isVisible()
        if action is None and not visible:
            return
        now = time.monotonic()
        dt = min(0.1, now - self.last_tick)
        self.last_tick = now
        self.phase += dt * 9
        if self.pointer_active:
            self.update()
            return
        if self.reaction and now - self.reaction["start"] >= self.reaction["duration"]:
            self.reaction = None
        if not self.action and not self.reaction and not self.hovered and now >= self.next_idle:
            self.react("wave")
            self.next_idle = now + random.uniform(12, 20)
        action_screen = None
        action = self.action
        if action:
            screens = self.screens()
            elapsed = now - action["start"]
            if self.has_motion():
                self.motion_clip = "bite_right" if self.direction >= 0 else "bite_left"
                self.motion_time = min(elapsed, .99)
            if elapsed <= 0.72:
                t = elapsed / 0.72
                dpr = action["from_dpr"] * (1 - t) + action["to_dpr"] * t
                phys_c = action["from_phys"] * (1 - t) + action["to_phys"] * t
                phys_c.setY(phys_c.y() - math.sin(t * math.pi) * 120 * dpr)
                action_screen, pos = physical_center_to_logical(phys_c, 144, 146, screens)
            elif elapsed < 1.0:
                phys_c = QPointF(action["to_phys"])
                if self.has_motion():
                    from .motion_pack import frame
                    item = frame(self.spec, self.motion_clip, elapsed)
                    if item is not None:
                        dpr = action["point_dpr"]
                        phys_c = action["phys_point"] + QPointF((72 - item[1][0] * 144) * dpr, (73 - item[1][1] * 144) * dpr)
                action_screen, pos = physical_center_to_logical(phys_c, 144, 146, screens)
                if not action["hit"]:
                    action["hit"] = True
                    if self.isVisible():
                        if not self.cracks:
                            self.cracks.append(Crack(action["point"], action["label"], self))
                        else:
                            self.cracks[0].show_at(action["point"], action["label"])
                    if self.action is not action:
                        self.update()
                        return
                    action["callback"]()
                    if self.action is not action:
                        self.update()
                        return  # Cancellation/recovery must not restore the stale jump coordinates.
            elif elapsed < 1.75:
                t = (elapsed - 1.0) / 0.75
                dpr = action["to_dpr"] * (1 - t) + action["from_dpr"] * t
                phys_c = action["to_phys"] * (1 - t) + action["from_phys"] * t
                phys_c.setY(phys_c.y() - math.sin(t * math.pi) * 80 * dpr)
                action_screen, pos = physical_center_to_logical(phys_c, 144, 146, screens)
            else:
                pos = QPointF(action["from"])
                self.clear_marker()
                self.action = None
                self.direction = self.walk_direction
                self.sync_window_layer(force=True)
                # Return to the current desktop floor, even if the saved launch
                # point was stale after a display/overlay geometry transition.
                action_screen = _pick_screen(pos + QPointF(72, 72), screens, lambda s: QRectF(s.geometry())) or QApplication.primaryScreen()
                if action_screen:
                    area = action_screen.availableGeometry()
                    pos.setX(max(area.left(), min(pos.x(), area.right() - self.width() + 1)))
                    pos.setY(max(area.top(), min(pos.y(), area.bottom() - self.height() + 1)) if self.pinned else
                             max(area.top(), area.bottom() - self.height() + 1))
            self.px, self.py = pos.x(), pos.y()
        elif visible:
            screens = self.screens()
            if not screens:
                return
            screen = QApplication.screenAt(QPointF(self.px + 72, self.py + 72).toPoint())
            if screen not in screens:
                self.home()
                screen = QApplication.primaryScreen()
            area = screen.availableGeometry()
            travel = not self.pinned and not self.hovered and self.reaction is None
            if self.has_motion():
                if now >= self.next_pause and now >= self.pause_until:
                    self.pause_until = now + random.uniform(1.5, 2.5)
                    self.next_pause = self.pause_until + random.uniform(7, 13)
                desired_travel = travel and now >= self.pause_until
                pose = self.reaction["kind"] if self.reaction else "idle_front"
                self.motion_clip, self.motion_time, travel = self.motion_player.update(desired_travel, self.direction, pose, now)
            if travel:
                self.px += self.direction * dt * 42
            # At each edge, continue onto the next extended display; wrap at the outer edge.
            if self.px + 72 > area.right():
                index = (screens.index(screen) + 1) % len(screens)
                area = screens[index].availableGeometry()
                self.use_screen(screens[index])
                self.px = float(area.left())
            elif self.px + 72 < area.left():
                index = (screens.index(screen) - 1) % len(screens)
                area = screens[index].availableGeometry()
                self.use_screen(screens[index])
                self.px = float(area.right() - 72)
            if self.pinned:
                self.place_at(QPointF(self.px, self.py))
            else:
                self.py = float(max(area.top(), area.bottom() - self.height() + 1))
        display_y = self.py
        if not self.pinned and not self.action and self.reaction and self.reaction["kind"] == "hop":
            elapsed = max(0, min(1, (now - self.reaction["start"]) / self.reaction["duration"]))
            screen = QApplication.screenAt(QPointF(self.px + 72, self.py + 72).toPoint()) or QApplication.primaryScreen()
            display_y = max(screen.availableGeometry().top(), self.py - math.sin(elapsed * math.pi) * 28) if screen else self.py
        if action_screen is not None:
            self.use_screen(action_screen)
        nx, ny = round(self.px), round(display_y)
        if (nx, ny) != (self.x(), self.y()):
            self.move(nx, ny)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        # Clear the full translucent backing surface before each articulated frame.
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        p.fillRect(self.rect(), Qt.GlobalColor.transparent)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        pose = "walk" if self.action else self.reaction["kind"] if self.reaction else "hover" if self.hovered else "idle_front" if self.pinned or self.pointer_active else "walk"
        facing = self.look_direction if self.hovered and not self.action else self.direction
        draw_character(p, self.spec, self.phase, facing, bool(self.action and self.action["hit"]), pose,
                       self.motion_clip if self.has_motion() else None, self.motion_time)
        if not self.action and (self.hovered or self.reaction):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#f9ce80"))
            for index in range(3):
                x = 19 + index * 50
                y = 16 + math.sin(self.phase * .8 + index) * 5
                p.drawEllipse(QPointF(x, y), 2.5, 2.5)

    def mouseDoubleClickEvent(self, _):
        self.reset_pointer()
        self._suppress_click = True
        self.reaction = None
        self.settings_requested.emit()

    def contextMenuEvent(self, event):
        self.settings_requested.emit()
        event.accept()
