"""W3C DTCG 2025.10 token loader and unified Qt theme engine for Pawzura."""
from __future__ import annotations

from functools import lru_cache
import json
from pathlib import Path
import re

TOKENS_PATH = Path(__file__).with_name("design_tokens.dtcg.json")
_ALIAS_RE = re.compile(r"^\{([^{}]+)\}$")
_LINK_TAG_RE = re.compile(r"<a\b([^>]*)>", re.IGNORECASE)

_FALLBACK_TOKENS = {
    "light": {
        "surface-canvas": "#F7F6F2", "surface-raised": "#FFFFFF", "surface-subtle": "#EFECE4",
        "surface-control": "#EFECE4", "surface-control-hover": "#E3DFD4", "surface-input": "#FFFFFF",
        "border-subtle": "#D8D4C9", "border-control": "#7E7A70",
        "ink-primary": "#1C1B18", "ink-muted": "#535049", "ink-disabled": "#69655D",
        "accent-primary": "#5B3E8C", "accent-hover": "#4A3075", "accent-soft": "#EFEAF7",
        "accent-soft-ink": "#3F2866", "accent-on-primary": "#FFFFFF", "link-primary": "#3F2866",
        "focus-ring": "#5B3E8C",
        "status-success": "#155A4B", "status-success-bg": "#E4F3EE",
        "status-warning": "#784308", "status-warning-bg": "#FDF1DC",
        "status-danger": "#8E1B22", "status-danger-bg": "#FCE8E9",
        "series-1": "#E69F00", "series-2": "#009E73", "series-3": "#CC79A7", "series-4": "#56B4E9",
    },
    "dark": {
        "surface-canvas": "#15161C", "surface-raised": "#1C1E26", "surface-subtle": "#252834",
        "surface-control": "#252834", "surface-control-hover": "#303445", "surface-input": "#121319",
        "border-subtle": "#2E313E", "border-control": "#6E748C",
        "ink-primary": "#F1EFEA", "ink-muted": "#B7BAC8", "ink-disabled": "#8D92A6",
        "accent-primary": "#C9B6F2", "accent-hover": "#DBD0F7", "accent-soft": "#2D273D",
        "accent-soft-ink": "#E4D8FF", "accent-on-primary": "#1A1526", "link-primary": "#C9B6F2",
        "focus-ring": "#C9B6F2",
        "status-success": "#9CE2CE", "status-success-bg": "#182B27",
        "status-warning": "#F4CA86", "status-warning-bg": "#2D2417",
        "status-danger": "#F7A8AE", "status-danger-bg": "#321B1F",
        "series-1": "#E69F00", "series-2": "#009E73", "series-3": "#CC79A7", "series-4": "#56B4E9",
    },
}


@lru_cache(maxsize=1)
def _load_token_document() -> dict | None:
    if not TOKENS_PATH.is_file():
        return None
    return json.loads(TOKENS_PATH.read_text(encoding="utf-8"))


def _resolve_pointer(doc: dict, dotted: str, seen: frozenset[str] = frozenset()) -> str:
    if dotted in seen:
        raise ValueError(f"Circular token reference: {dotted}")
    node = doc
    for part in dotted.split("."):
        node = node[part]
    value = node["$value"] if isinstance(node, dict) and "$value" in node else node
    if isinstance(value, dict) and "hex" in value:
        return str(value["hex"])
    if isinstance(value, str):
        match = _ALIAS_RE.match(value.strip())
        if match:
            return _resolve_pointer(doc, match.group(1), seen | {dotted})
        return value
    raise ValueError(f"Unsupported token value at {dotted}")


@lru_cache(maxsize=2)
def _resolved_tokens(key: str) -> tuple[tuple[str, str], ...]:
    doc = _load_token_document()
    if doc is None:
        return tuple(_FALLBACK_TOKENS[key].items())
    group = "color" if key == "light" else "dark"
    semantic = doc["semantic"][group]
    return tuple(
        (name, _resolve_pointer(doc, f"semantic.{group}.{name}"))
        for name in semantic
        if not name.startswith("$")
    )


def tokens(theme: str = "dark") -> dict[str, str]:
    """Resolve semantic color tokens from design_tokens.dtcg.json for 'dark' or 'light'."""
    key = "light" if theme == "light" else "dark"
    return dict(_resolved_tokens(key))


@lru_cache(maxsize=1)
def rig_colors() -> tuple[str, str, str, str]:
    """Return the 4 CVD-verified Okabe-Ito limb overlay hex colors from DTCG tokens."""
    doc = _load_token_document()
    if doc is None:
        t = _FALLBACK_TOKENS["dark"]
        return (t["series-1"], t["series-2"], t["series-3"], t["series-4"])
    return tuple(
        _resolve_pointer(doc, f"component.rig.{part}")
        for part in ("left-hand", "right-hand", "left-foot", "right-foot")
    )


def clear_cache() -> None:
    """Clear memoized DTCG token, rig color, and QSS caches."""
    _load_token_document.cache_clear()
    _resolved_tokens.cache_clear()
    rig_colors.cache_clear()
    _cached_stylesheet.cache_clear()


def _make_check_style(theme: str = "dark"):
    from PySide6.QtCore import QPointF, QRectF, Qt
    from PySide6.QtGui import QColor, QPainter, QPen
    from PySide6.QtWidgets import QProxyStyle, QStyle, QStyleFactory

    class PawzuraCheckStyle(QProxyStyle):
        """Draws crisp DPI-independent vector checkmarks using semantic DTCG tokens."""

        def __init__(self, theme_name: str = "dark"):
            base = QStyleFactory.create("Fusion")
            super().__init__(base)
            self.theme_name = "light" if theme_name == "light" else "dark"

        def drawPrimitive(self, element, option, painter, widget=None):
            if element == QStyle.PrimitiveElement.PE_IndicatorCheckBox:
                win_theme = None
                if widget is not None:
                    win = widget.window()
                    if win is not None:
                        win_theme = win.property("_pawzura_theme")
                t = tokens(win_theme if win_theme in ("dark", "light") else self.theme_name)
                checked = bool(option.state & QStyle.StateFlag.State_On)
                enabled = bool(option.state & QStyle.StateFlag.State_Enabled)
                hover = bool(option.state & QStyle.StateFlag.State_MouseOver)
                focused = bool(option.state & QStyle.StateFlag.State_HasFocus)
                rect = QRectF(option.rect).adjusted(1.5, 1.5, -1.5, -1.5)
                side = min(rect.width(), rect.height())
                box = QRectF(
                    rect.center().x() - side / 2,
                    rect.center().y() - side / 2,
                    side,
                    side,
                )
                painter.save()
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                if checked:
                    fill = QColor(t["accent-primary"] if enabled else t["border-control"])
                    border = QColor(t["focus-ring"] if focused else (t["accent-hover"] if hover else t["accent-primary"]))
                else:
                    fill = QColor(t["surface-input"] if enabled else t["surface-subtle"])
                    border = QColor(t["focus-ring"] if (focused or hover) else t["border-control"])
                painter.setBrush(fill)
                painter.setPen(QPen(border, 2.0 if focused else 1.4))
                painter.drawRoundedRect(box, 4.5, 4.5)
                if checked:
                    ink = QColor(t["accent-on-primary"] if enabled else t["ink-disabled"])
                    pen = QPen(ink, 2.1, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
                    painter.setPen(pen)
                    p1 = QPointF(box.left() + box.width() * 0.24, box.top() + box.height() * 0.53)
                    p2 = QPointF(box.left() + box.width() * 0.43, box.top() + box.height() * 0.72)
                    p3 = QPointF(box.left() + box.width() * 0.77, box.top() + box.height() * 0.31)
                    painter.drawPolyline([p1, p2, p3])
                painter.restore()
                return
            super().drawPrimitive(element, option, painter, widget)

    return PawzuraCheckStyle(theme)


def build_palette(theme: str = "dark"):
    from PySide6.QtGui import QColor, QPalette
    t = tokens(theme)
    palette = QPalette()
    mapping = (
        (QPalette.ColorRole.Window, t["surface-canvas"]),
        (QPalette.ColorRole.Base, t["surface-input"]),
        (QPalette.ColorRole.AlternateBase, t["surface-subtle"]),
        (QPalette.ColorRole.Button, t["surface-control"]),
        (QPalette.ColorRole.Text, t["ink-primary"]),
        (QPalette.ColorRole.WindowText, t["ink-primary"]),
        (QPalette.ColorRole.ButtonText, t["ink-primary"]),
        (QPalette.ColorRole.PlaceholderText, t["ink-muted"]),
        (QPalette.ColorRole.Highlight, t["accent-primary"]),
        (QPalette.ColorRole.HighlightedText, t["accent-on-primary"]),
        (QPalette.ColorRole.Link, t["link-primary"]),
        (QPalette.ColorRole.LinkVisited, t["link-primary"]),
    )
    for role, hex_color in mapping:
        palette.setColor(role, QColor(hex_color))
    return palette


def _format_stylesheet(t: dict[str, str]) -> str:
    return f"""
QWidget {{
    background: {t['surface-canvas']};
    color: {t['ink-primary']};
    font-family: 'Segoe UI Variable Text', 'Segoe UI', 'Malgun Gothic', sans-serif;
    font-size: 13px;
}}
QDialog {{
    background: {t['surface-canvas']};
}}
QLabel {{
    background: transparent;
    color: {t['ink-primary']};
}}
QLabel#brand {{
    font-size: 20px;
    font-weight: 700;
    color: {t['ink-primary']};
}}
QLabel#subtitle {{
    color: {t['ink-muted']};
    font-size: 12px;
}}
QLabel#setupTitle {{
    font-size: 18px;
    font-weight: 700;
    color: {t['ink-primary']};
}}
QLabel#sectionTitle {{
    font-size: 13px;
    font-weight: 700;
    color: {t['ink-primary']};
}}
QLabel#helper {{
    color: {t['ink-muted']};
    font-size: 12px;
}}
QLabel#monoHint {{
    color: {t['ink-muted']};
    font-family: 'Cascadia Mono', 'Consolas', monospace;
    font-size: 12px;
}}
QFrame#card, QFrame#profileBar {{
    background: {t['surface-raised']};
    border: 1px solid {t['border-subtle']};
    border-radius: 10px;
}}
QFrame#subCard {{
    background: {t['surface-subtle']};
    border: 1px solid {t['border-subtle']};
    border-radius: 8px;
}}
QFrame#previewFrame {{
    background: {t['surface-raised']};
    border: 1px solid {t['border-subtle']};
    border-radius: 12px;
}}
QLabel#pill {{
    background: {t['surface-subtle']};
    color: {t['ink-primary']};
    border: 1px solid {t['border-subtle']};
    border-radius: 11px;
    padding: 3px 10px;
    font-size: 12px;
    font-weight: 600;
}}
QLabel#pill[statusKind="safe"] {{
    background: {t['status-success-bg']};
    color: {t['status-success']};
    border-color: {t['status-success']};
}}
QLabel#pill[statusKind="warn"] {{
    background: {t['status-warning-bg']};
    color: {t['status-warning']};
    border-color: {t['status-warning']};
}}
QLabel#pill[statusKind="danger"] {{
    background: {t['status-danger-bg']};
    color: {t['status-danger']};
    border-color: {t['status-danger']};
}}
QLabel#stepPill {{
    background: {t['surface-subtle']};
    color: {t['ink-muted']};
    border: 1px solid {t['border-subtle']};
    border-radius: 8px;
    padding: 5px 10px;
    font-size: 12px;
    font-weight: 600;
}}
QLabel#stepPill[activeStep="true"] {{
    background: {t['accent-soft']};
    color: {t['accent-soft-ink']};
    border-color: {t['accent-primary']};
}}
QLabel#status {{
    background: {t['surface-subtle']};
    color: {t['ink-primary']};
    border: 1px solid {t['border-subtle']};
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 12px;
    font-weight: 500;
}}
QLabel#status[statusKind="safe"] {{
    background: {t['status-success-bg']};
    color: {t['status-success']};
}}
QLabel#status[statusKind="warn"] {{
    background: {t['status-warning-bg']};
    color: {t['status-warning']};
}}
QLabel#status[statusKind="danger"] {{
    background: {t['status-danger-bg']};
    color: {t['status-danger']};
}}
QLabel#status[statusKind="neutral"] {{
    background: {t['surface-subtle']};
    color: {t['ink-primary']};
}}
QTabWidget::pane {{
    border: 1px solid {t['border-subtle']};
    border-radius: 10px;
    background: {t['surface-canvas']};
    margin-top: -1px;
}}
QTabBar::tab {{
    padding: 8px 15px;
    color: {t['ink-muted']};
    background: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
    margin: 0 3px 6px 0;
    font-weight: 500;
}}
QTabBar::tab:hover {{
    background: {t['surface-subtle']};
    color: {t['ink-primary']};
}}
QTabBar::tab:selected {{
    background: {t['accent-soft']};
    color: {t['accent-soft-ink']};
    border: 1px solid {t['border-subtle']};
    font-weight: 700;
}}
QTabWidget QWidget {{
    background-color: transparent;
}}
QGroupBox {{
    background: {t['surface-raised']};
    border: 1px solid {t['border-subtle']};
    border-radius: 10px;
    margin-top: 12px;
    padding: 14px 14px 12px 14px;
    font-weight: 600;
    color: {t['ink-primary']};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 6px;
    background: {t['surface-canvas']};
    color: {t['ink-primary']};
}}
QPushButton {{
    background: {t['surface-control']};
    color: {t['ink-primary']};
    border: 1px solid {t['border-control']};
    border-radius: 7px;
    padding: 6px 14px;
    min-height: 20px;
    font-weight: 500;
}}
QPushButton:hover {{
    background: {t['surface-control-hover']};
    border-color: {t['accent-primary']};
}}
QPushButton:focus {{
    border: 2px solid {t['focus-ring']};
}}
QPushButton:disabled {{
    color: {t['ink-disabled']};
    background: {t['surface-subtle']};
    border-color: {t['border-subtle']};
}}
QPushButton#primary {{
    background: {t['accent-primary']};
    color: {t['accent-on-primary']};
    border: 1px solid {t['accent-primary']};
    font-weight: 700;
}}
QPushButton#primary:hover {{
    background: {t['accent-hover']};
    border-color: {t['accent-hover']};
}}
QPushButton#primary:focus {{
    border: 2px solid {t['ink-primary']};
}}
QPushButton#primary:disabled {{
    background: {t['surface-subtle']};
    color: {t['ink-disabled']};
    border-color: {t['border-subtle']};
}}
QPushButton#accentOutline {{
    background: {t['accent-soft']};
    color: {t['accent-soft-ink']};
    border: 1px solid {t['accent-primary']};
    font-weight: 600;
}}
QPushButton#accentOutline:hover {{
    background: {t['surface-control-hover']};
}}
QPushButton#danger {{
    background: {t['status-danger-bg']};
    color: {t['status-danger']};
    border: 1px solid {t['status-danger']};
    font-weight: 600;
}}
QPushButton#danger:hover {{
    background: {t['surface-control-hover']};
}}
QPlainTextEdit, QLineEdit, QListWidget {{
    background: {t['surface-input']};
    color: {t['ink-primary']};
    border: 1px solid {t['border-control']};
    border-radius: 7px;
    padding: 6px 10px;
    selection-background-color: {t['accent-primary']};
    selection-color: {t['accent-on-primary']};
}}
QPlainTextEdit#monoField, QLineEdit#monoField {{
    font-family: 'Cascadia Mono', 'Consolas', monospace;
    font-size: 12px;
}}
QPlainTextEdit:focus, QLineEdit:focus, QListWidget:focus {{
    border: 2px solid {t['focus-ring']};
}}
QListWidget::item {{
    padding: 6px 8px;
    border-radius: 5px;
}}
QListWidget::item:selected {{
    background: {t['accent-soft']};
    color: {t['accent-soft-ink']};
    font-weight: 600;
}}
QComboBox {{
    background: {t['surface-input']};
    color: {t['ink-primary']};
    border: 1px solid {t['border-control']};
    border-radius: 7px;
    padding: 5px 10px;
    min-height: 20px;
    min-width: 118px;
}}
QComboBox:hover {{
    border-color: {t['accent-primary']};
}}
QComboBox:focus {{
    border: 2px solid {t['focus-ring']};
}}
QComboBox QAbstractItemView {{
    background: {t['surface-raised']};
    color: {t['ink-primary']};
    border: 1px solid {t['border-control']};
    selection-background-color: {t['accent-soft']};
    selection-color: {t['accent-soft-ink']};
    padding: 4px;
}}
QCheckBox {{
    spacing: 8px;
    padding: 3px 2px;
    color: {t['ink-primary']};
    background: transparent;
}}
QCheckBox:disabled {{
    color: {t['ink-disabled']};
}}
QCheckBox#emphasisCheck {{
    font-weight: 700;
}}
QProgressBar {{
    background: {t['surface-input']};
    color: {t['ink-primary']};
    border: 1px solid {t['border-control']};
    border-radius: 6px;
    text-align: center;
    min-height: 18px;
    font-size: 11px;
    font-weight: 600;
}}
QProgressBar::chunk {{
    background: {t['accent-primary']};
    border-radius: 5px;
}}
QScrollArea {{
    background: transparent;
    border: 0;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 2px 1px;
}}
QScrollBar::handle:vertical {{
    background: {t['border-control']};
    min-height: 28px;
    border-radius: 4px;
}}
QScrollBar::handle:vertical:hover {{
    background: {t['accent-primary']};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: transparent;
    height: 0;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
    margin: 1px 2px;
}}
QScrollBar::handle:horizontal {{
    background: {t['border-control']};
    min-width: 28px;
    border-radius: 4px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {t['accent-primary']};
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
    background: transparent;
    width: 0;
}}
QToolTip {{
    background: {t['surface-raised']};
    color: {t['ink-primary']};
    border: 1px solid {t['border-control']};
    padding: 6px 8px;
    border-radius: 6px;
}}
QFrame#sidebar {{
    background: {t['surface-raised']};
    border-right: 1px solid {t['border-subtle']};
}}
QPushButton#navBtn {{
    background: transparent;
    color: {t['ink-muted']};
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 8px 12px;
    text-align: left;
    font-weight: 500;
}}
QPushButton#navBtn:hover {{
    background: {t['surface-subtle']};
    color: {t['ink-primary']};
}}
QPushButton#navBtn[activeNav="true"] {{
    background: {t['accent-soft']};
    color: {t['accent-soft-ink']};
    border-color: {t['border-subtle']};
    font-weight: 700;
}}
QPushButton#disclosureToggle {{
    background: transparent;
    color: {t['ink-muted']};
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 5px 8px;
    text-align: left;
    font-size: 12px;
    font-weight: 600;
}}
QPushButton#disclosureToggle:hover {{
    background: {t['surface-subtle']};
    color: {t['ink-primary']};
}}
QComboBox#sidebarCombo {{
    min-width: 56px;
    padding: 4px 8px;
}}
QPushButton#iconBtn {{
    background: {t['surface-control']};
    color: {t['ink-primary']};
    border: 1px solid {t['border-control']};
    border-radius: 7px;
    padding: 4px 6px;
    min-width: 28px;
    max-width: 34px;
    font-weight: 700;
}}
QPushButton#iconBtn:hover {{
    background: {t['surface-control-hover']};
    border-color: {t['accent-primary']};
}}
QLabel#pageTitle {{
    font-size: 18px;
    font-weight: 700;
    color: {t['ink-primary']};
}}
QFrame#divider {{
    background: {t['border-subtle']};
    max-height: 1px;
    min-height: 1px;
    border: 0;
}}
QTabWidget#contentTabs::pane {{
    border: 0;
    background: transparent;
    margin: 0;
}}
QMenu {{
    background: {t['surface-raised']};
    color: {t['ink-primary']};
    border: 1px solid {t['border-control']};
    border-radius: 8px;
    padding: 4px;
}}
QMenu::item {{
    padding: 6px 14px;
    border-radius: 5px;
}}
QMenu::item:selected {{
    background: {t['accent-soft']};
    color: {t['accent-soft-ink']};
}}
"""


@lru_cache(maxsize=2)
def _cached_stylesheet(key: str) -> str:
    return _format_stylesheet(dict(_resolved_tokens(key)))


def build_stylesheet(theme: str = "dark") -> str:
    return _cached_stylesheet("light" if theme == "light" else "dark")


def style_rich_links(html: str, theme: str = "dark") -> str:
    """Apply high-contrast inline link color idempotently to rich-text anchors inside QLabel."""
    color = tokens(theme)["link-primary"]
    def _inject(match: re.Match[str]) -> str:
        attrs = match.group(1)
        if re.search(r"\bstyle\s*=", attrs, re.IGNORECASE):
            return match.group(0)
        return f'<a style="color: {color}; text-decoration: underline;"{attrs}>'
    return _LINK_TAG_RE.sub(_inject, html)


def apply_theme(widget, theme: str = "dark") -> None:
    """Apply DTCG palette, crisp checkbox proxy style (once per theme), and scoped QSS."""
    from PySide6.QtWidgets import QApplication
    resolved_theme = "light" if theme == "light" else "dark"
    app = QApplication.instance()
    if app is not None and not app.property("_pawzura_style_installed"):
        app.setStyle(_make_check_style(resolved_theme))
        app.setProperty("_pawzura_style_installed", True)
    parent = widget.parentWidget() if hasattr(widget, "parentWidget") else None
    inherits_theme = parent is not None and parent.property("_pawzura_theme") == resolved_theme and bool(parent.styleSheet())
    if widget.property("_pawzura_theme") != resolved_theme:
        widget.setPalette(build_palette(resolved_theme))
    if not inherits_theme and (widget.property("_pawzura_theme") != resolved_theme or not widget.styleSheet()):
        widget.setStyleSheet(build_stylesheet(resolved_theme))
    widget.setProperty("_pawzura_theme", resolved_theme)


def make_collapsible(title: str, expanded: bool = False):
    """Create a Windows-11/macOS-style progressive disclosure section (collapsed by default)."""
    from PySide6.QtWidgets import QFrame, QPushButton, QVBoxLayout, QWidget
    container = QFrame()
    container.setObjectName("subCard")
    outer = QVBoxLayout(container)
    outer.setContentsMargins(10, 6, 10, 6)
    outer.setSpacing(6)
    toggle = QPushButton()
    toggle.setObjectName("disclosureToggle")
    toggle.setCheckable(True)
    toggle.setChecked(expanded)
    body = QWidget()
    body_layout = QVBoxLayout(body)
    body_layout.setContentsMargins(6, 2, 6, 4)
    body_layout.setSpacing(6)
    body.setVisible(expanded)

    escaped = title.replace("&", "&&")

    def _sync(checked: bool):
        toggle.setText(("-  " if checked else "+  ") + escaped)
        body.setVisible(checked)

    toggle.toggled.connect(_sync)
    _sync(expanded)
    outer.addWidget(toggle)
    outer.addWidget(body)
    container.toggle_button = toggle
    container.body_widget = body
    return container, body_layout


def make_color_swatch(color_hex: str = "#888888", theme: str = "dark"):
    """Lightweight QPainter color swatch (avoids per-widget setStyleSheet QSS reparsing)."""
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QColor, QPainter, QPen
    from PySide6.QtWidgets import QWidget

    class ColorSwatch(QWidget):
        def __init__(self):
            super().__init__()
            self._color = QColor(color_hex)
            self._theme = theme
            self.setFixedSize(22, 22)

        def set_color(self, hex_value: str, theme_name: str | None = None):
            new_color = QColor(hex_value)
            if theme_name is not None:
                self._theme = theme_name
            if new_color != self._color or theme_name is not None:
                self._color = new_color
                self.update()

        def color_name(self) -> str:
            return self._color.name()

        def paintEvent(self, _):
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            border = QColor(tokens(self._theme)["border-control"])
            p.setPen(QPen(border, 1.2))
            p.setBrush(self._color)
            p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 5, 5)

    return ColorSwatch()


def make_divider():
    from PySide6.QtWidgets import QFrame
    line = QFrame()
    line.setObjectName("divider")
    return line


def make_card(parent=None, object_name: str = "card", margins: tuple[int, int, int, int] = (14, 12, 14, 12), spacing: int = 8):
    """Create a token-styled tactile card frame and its vertical layout."""
    from PySide6.QtWidgets import QFrame, QVBoxLayout
    frame = QFrame(parent)
    frame.setObjectName(object_name)
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)
    return frame, layout


def make_section_title(text: str):
    from PySide6.QtWidgets import QLabel
    label = QLabel(text)
    label.setObjectName("sectionTitle")
    label.setWordWrap(True)
    return label


def make_helper_label(text: str, rich: bool = False):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QLabel
    label = QLabel(text)
    label.setObjectName("helper")
    label.setWordWrap(True)
    if rich:
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        label.setOpenExternalLinks(True)
    return label


def set_status_kind(widget, kind: str) -> None:
    """Update a widget's dynamic 'statusKind' property ('safe'|'warn'|'danger'|'neutral') cleanly."""
    if widget.property("statusKind") == kind:
        return
    widget.setProperty("statusKind", kind)
    style = widget.style()
    if style is not None:
        style.unpolish(widget)
        style.polish(widget)
