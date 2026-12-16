"""Render a sandboxed offscreen UI tour video of Pawzura 0.11; never touches live desktop or user settings.

Uses QT_QPA_PLATFORM=offscreen and a disposable temporary Settings file with built-in
defaults only. Never starts the focus guardian, bridge, native window closing, or
browser integration.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

os.environ["QT_QPA_PLATFORM"] = "offscreen"
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QGuiApplication,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
)
from PySide6.QtWidgets import QApplication, QPushButton

from pawzura.art_ui import ArtworkDialog
from pawzura.config import Settings
from pawzura.ui import SettingsDialog

WIDTH, HEIGHT, FPS, DURATION = 1120, 700, 24, 20
TOTAL_FRAMES = FPS * DURATION

COPY = {
    "en": {
        "badge": "0.11 UI TOUR",
        "subtitle": "Guard modes, sidebar navigation, Light/Dark themes & faster dialogs.",
        "captions": [
            ("Left sidebar & zero-scroll General tab", "Essential focus controls upfront. Preview mode stays ON by default."),
            ("Three guard modes for every workflow", "Blacklist is safest. Whitelist allows only listed apps. Mixed: strictest."),
            ("OKLCH Dark & Light themes", "WCAG AAA text contrast with crisp, calm surface hierarchy."),
            ("Blocked apps appear in blacklist & mixed modes", "Block specific apps while keeping everything else running freely."),
            ("Browser control with blocked & allowed sites", "Block specific sites. Slimjet, Brave, Arc, Opera and more supported."),
            ("Progressive disclosure for address rules", "Live rule counts stay visible while advanced guides stay tucked away."),
            ("2-mode Character Studio", "Live direct traits with QPainter swatches, separated from local Qwen AI."),
            ("Prompt-first Creative Artwork Studio", "Prompt, 15 presets and Generate button right above the fold."),
            ("Dedicated 2D / 3D Motion workspace", "Sticky live preview alongside clean 2D rigging and 3D motion cards."),
        ],
    },
    "ko": {
        "badge": "0.11 UI 투어",
        "subtitle": "감시 모드, 좌측 사이드바, 다크·라이트 테마, 단계적 공개로 깔끔해진 설정 화면.",
        "captions": [
            ("좌측 사이드바 · 스크롤 없는 일반 탭", "핵심 집중 감시 옵션만 한눈에 정리하고, 미리보기 ON 기본값을 유지합니다."),
            ("세 가지 감시 모드", "블랙리스트가 가장 안전합니다. 화이트리스트는 등록한 앱만 허용. 혼합은 나머지를 모두 차단합니다."),
            ("눈이 편한 OKLCH 다크·라이트 테마", "WCAG AAA 대비와 정돈된 카드 계층으로 장시간 보아도 편안합니다."),
            ("차단 프로그램 목록: 블랙리스트·혼합 모드 전용", "특정 프로그램만 차단하고 나머지는 자유롭게 실행합니다."),
            ("브라우저 제어: 차단·허용 사이트", "특정 사이트를 차단합니다. Slimjet, Brave, Arc, Opera 등을 지원합니다."),
            ("작업 영역 우선 · 접이식 상세 안내", "허용 개수 배지와 편집창에 집중하고, 상세 안내는 필요할 때만 펼쳐 봅니다."),
            ("2모드 캐릭터 스튜디오", "실시간 직접 꾸미기와 로컬 Qwen AI 탭을 깔끔하게 분리했습니다."),
            ("프롬프트 중심 창작 그림 스튜디오", "설명 입력, 예시 15종, 생성 버튼이 스크롤 없이 바로 보입니다."),
            ("2D · 3D 움직임 전용 탭", "고정 미리보기 옆에서 2D 손발 리깅과 3D 움직임 준비를 바로 진행합니다."),
        ],
    },
}


def _load_system_fonts() -> None:
    fonts_dir = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    required = ("segoeui.ttf", "segoeuib.ttf", "malgun.ttf", "malgunbd.ttf")
    for filename in required:
        font_path = fonts_dir / filename
        if not font_path.exists():
            raise SystemExit(f"Required Windows font missing: {font_path}")
        if QFontDatabase.addApplicationFont(str(font_path)) < 0:
            raise SystemExit(f"Failed to load Windows font: {font_path}")
    consola = fonts_dir / "consola.ttf"
    if consola.exists():
        QFontDatabase.addApplicationFont(str(consola))


def _ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _draw_text(p: QPainter, language: str, text: str, x: float, y: float, w: float, h: float,
               size: int, color: str, bold: bool = False, align=Qt.AlignmentFlag.AlignLeft) -> None:
    font = QFont("Malgun Gothic" if language == "ko" else "Segoe UI")
    font.setPixelSize(size)
    font.setWeight(QFont.Weight.DemiBold if bold else QFont.Weight.Normal)
    p.setFont(font)
    p.setPen(QColor(color))
    p.drawText(QRectF(x, y, w, h), align | Qt.AlignmentFlag.AlignVCenter, text)


def _draw_cursor(p: QPainter, x: float, y: float, click_progress: float | None = None) -> None:
    if click_progress is not None and 0.0 <= click_progress <= 1.0:
        radius = 8.0 + 22.0 * _ease(click_progress)
        alpha = int(210 * (1.0 - click_progress))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(213, 198, 255, alpha), 2.5))
        p.drawEllipse(QPointF(x, y), radius, radius)

    arrow = QPolygonF([
        QPointF(x, y),
        QPointF(x, y + 20),
        QPointF(x + 5.2, y + 15.2),
        QPointF(x + 9.4, y + 23.0),
        QPointF(x + 12.6, y + 21.3),
        QPointF(x + 8.4, y + 13.6),
        QPointF(x + 15.0, y + 13.6),
    ])
    p.setPen(QPen(QColor("#141520"), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(QColor("#F8F7FC"))
    p.drawPolygon(arrow)


def _grab_image(widget, app: QApplication) -> QImage:
    app.processEvents()
    app.processEvents()
    return widget.grab().toImage().convertToFormat(QImage.Format.Format_ARGB32)


def _widget_center_in_stage(widget, root_widget, stage_rect: QRectF) -> tuple[float, float]:
    pt = widget.mapTo(root_widget, widget.rect().center())
    sx = stage_rect.width() / max(1, root_widget.width())
    sy = stage_rect.height() / max(1, root_widget.height())
    scale = min(sx, sy)
    draw_w = root_widget.width() * scale
    draw_h = root_widget.height() * scale
    ox = stage_rect.x() + (stage_rect.width() - draw_w) / 2.0
    oy = stage_rect.y() + (stage_rect.height() - draw_h) / 2.0
    return (ox + pt.x() * scale, oy + pt.y() * scale)


def _draw_stage_shot(p: QPainter, shot: QImage, stage_rect: QRectF, opacity: float = 1.0) -> QRectF:
    scale = min(stage_rect.width() / shot.width(), stage_rect.height() / shot.height())
    draw_w = shot.width() * scale
    draw_h = shot.height() * scale
    ox = stage_rect.x() + (stage_rect.width() - draw_w) / 2.0
    oy = stage_rect.y() + (stage_rect.height() - draw_h) / 2.0
    target = QRectF(ox, oy, draw_w, draw_h)

    p.save()
    p.setOpacity(opacity)
    # Soft elevated card shadow behind window
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(6, 8, 16, int(115 * opacity)))
    p.drawRoundedRect(target.adjusted(3, 6, 3, 6), 14, 14)

    clip = QPainterPath()
    clip.addRoundedRect(target, 12, 12)
    p.setClipPath(clip)
    scaled = shot.scaled(
        round(draw_w),
        round(draw_h),
        Qt.AspectRatioMode.IgnoreAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    p.drawImage(target.topLeft(), scaled)
    p.setClipping(False)
    p.setPen(QPen(QColor("#3D4158"), 1.2))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(target, 12, 12)
    p.restore()
    return target


def _compose_frame(
    language: str,
    frame_idx: int,
    shot: QImage,
    prev_shot: QImage | None,
    fade: float,
    caption_idx: int,
    cursor: tuple[float, float],
    click_progress: float | None,
) -> QImage:
    c = COPY[language]
    img = QImage(WIDTH, HEIGHT, QImage.Format.Format_RGB888)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

    bg = QLinearGradient(0, 0, WIDTH, HEIGHT)
    bg.setColorAt(0.0, QColor("#101320"))
    bg.setColorAt(1.0, QColor("#1A1B2E"))
    p.fillRect(0, 0, WIDTH, HEIGHT, bg)

    # Top presentation header
    _draw_text(p, language, "Pawzura 0.11", 36, 14, 240, 34, 24, "#D6C5FA", bold=True)
    _draw_text(p, language, c["subtitle"], 212, 17, 710, 30, 14, "#A7B0C6")
    p.setPen(QPen(QColor("#434663"), 1))
    p.setBrush(QColor("#24253A"))
    p.drawRoundedRect(QRectF(948, 16, 136, 28), 14, 14)
    _draw_text(p, language, c["badge"], 948, 16, 136, 28, 12, "#D8C8FC", bold=True, align=Qt.AlignmentFlag.AlignCenter)

    # Window presentation stage
    stage = QRectF(56, 56, 1008, 558)
    if prev_shot is not None and fade < 1.0:
        _draw_stage_shot(p, prev_shot, stage, opacity=1.0)
        _draw_stage_shot(p, shot, stage, opacity=_ease(fade))
    else:
        _draw_stage_shot(p, shot, stage, opacity=1.0)

    # Animated pointer overlay
    _draw_cursor(p, cursor[0], cursor[1], click_progress)

    # Bottom caption strip
    title, body = c["captions"][caption_idx]
    p.setPen(QPen(QColor("#2D3047"), 1))
    p.setBrush(QColor("#171928"))
    p.drawRoundedRect(QRectF(36, 624, WIDTH - 72, 60), 12, 12)
    _draw_text(p, language, title, 54, 629, WIDTH - 140, 26, 16, "#F3F2FA", bold=True)
    _draw_text(p, language, body, 54, 654, WIDTH - 140, 24, 13, "#B4BBD0")

    # Subtle progress bar along bottom edge of caption strip
    progress = (frame_idx + 1) / TOTAL_FRAMES
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#2B2E45"))
    p.drawRoundedRect(QRectF(54, 679, WIDTH - 108, 3), 1.5, 1.5)
    p.setBrush(QColor("#BFA7F7"))
    p.drawRoundedRect(QRectF(54, 679, (WIDTH - 108) * progress, 3), 1.5, 1.5)

    p.end()
    return img


def render(language: str, output_dir: Path) -> dict:
    if output_dir.exists() and any(output_dir.iterdir()):
        raise SystemExit(f"Output directory is not empty (refusing to overwrite): {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)

    app = QApplication([])
    if QGuiApplication.platformName() != "offscreen":
        raise SystemExit(f"Expected offscreen Qt platform, got: {QGuiApplication.platformName()}")
    _load_system_fonts()

    stage = QRectF(56, 56, 1008, 558)
    with tempfile.TemporaryDirectory(prefix="pawzura-ui-demo-") as tmp_dir:
        tmp = Path(tmp_dir)

        s_dark = Settings(tmp / "dark.json")
        s_dark.save({"language": language, "theme": "dark"})
        dlg_dark = SettingsDialog(s_dark)
        dlg_dark.resize(960, 680)
        dlg_dark.show()

        s_light = Settings(tmp / "light.json")
        s_light.save({"language": language, "theme": "light", "guard_enabled": True, "preview_only": True})
        dlg_light = SettingsDialog(s_light)
        dlg_light.resize(960, 680)
        dlg_light.show()

        art = ArtworkDialog(language, 8, parent=dlg_dark)
        art.resize(1020, 660)
        art.show()

        shots: dict[str, QImage] = {}
        pts: dict[str, tuple[float, float]] = {}

        # State 0: General tab dark, guardian OFF
        dlg_dark.tabs.setCurrentIndex(0)
        shots["gen_off"] = _grab_image(dlg_dark, app)
        pts["guard"] = _widget_center_in_stage(dlg_dark.guard, dlg_dark, stage)
        pts["guard_mode"] = _widget_center_in_stage(dlg_dark.guard_mode, dlg_dark, stage)
        pts["theme"] = _widget_center_in_stage(dlg_dark.theme, dlg_dark, stage)
        pts["nav_apps"] = _widget_center_in_stage(dlg_dark.nav_buttons[1], dlg_dark, stage)
        pts["nav_browsers"] = _widget_center_in_stage(dlg_dark.nav_buttons[2], dlg_dark, stage)
        pts["nav_char"] = _widget_center_in_stage(dlg_dark.nav_buttons[3], dlg_dark, stage)

        # State 1: General tab dark, guardian ON
        dlg_dark.guard.setChecked(True)
        shots["gen_on"] = _grab_image(dlg_dark, app)

        # State 2: General tab dark, blacklist mode selected
        dlg_dark.guard_mode.setCurrentIndex(0)  # blacklist
        shots["gen_blacklist"] = _grab_image(dlg_dark, app)

        # State 3: General tab light
        dlg_light.tabs.setCurrentIndex(0)
        shots["gen_light"] = _grab_image(dlg_light, app)

        # State 4: Apps tab dark, blacklist mode (blocked apps visible)
        dlg_dark.tabs.setCurrentIndex(1)
        dlg_dark.blocked_apps.setPlainText("breakarcade.exe\nidlegame.exe\nsocialhub.exe")
        shots["apps_blacklist"] = _grab_image(dlg_dark, app)

        # State 5: Browsers tab dark (blocked sites visible in blacklist mode)
        dlg_dark.tabs.setCurrentIndex(2)
        dlg_dark.blocked_sites.setPlainText("break.example\nidle.example\nsocial.example")
        shots["browsers"] = _grab_image(dlg_dark, app)

        # State 6: Browsers tab, rule guide expanded
        browser_toggles = [
            btn for btn in dlg_dark.tabs.widget(2).findChildren(QPushButton)
            if btn.objectName() == "disclosureToggle"
        ]
        rule_toggle = browser_toggles[1] if len(browser_toggles) > 1 else browser_toggles[0]
        pts["rule_toggle"] = _widget_center_in_stage(rule_toggle, dlg_dark, stage)
        rule_toggle.setChecked(True)
        shots["browsers_open"] = _grab_image(dlg_dark, app)

        # State 7: Character tab — Direct traits
        dlg_dark.tabs.setCurrentIndex(3)
        dlg_dark.char_mode_tabs.setCurrentIndex(0)
        shots["char_default"] = _grab_image(dlg_dark, app)
        pts["color_body"] = _widget_center_in_stage(dlg_dark.character_colors["body"], dlg_dark, stage)
        pts["ai_tab"] = (
            _widget_center_in_stage(dlg_dark.char_mode_tabs.tabBar(), dlg_dark, stage)[0] + 68,
            _widget_center_in_stage(dlg_dark.char_mode_tabs.tabBar(), dlg_dark, stage)[1],
        )
        dlg_dark.character_colors["body"].setText("#7CE0B8")
        dlg_dark.character_colors["accent"].setText("#FFD166")
        dlg_dark.apply_custom_options()
        shots["char_custom"] = _grab_image(dlg_dark, app)

        # State 8: Character tab — AI description (Qwen)
        dlg_dark.char_mode_tabs.setCurrentIndex(1)
        shots["char_ai"] = _grab_image(dlg_dark, app)

        # State 9: ArtworkDialog Tab 1 (Prompt-First)
        art.workflow_tabs.setCurrentIndex(0)
        shots["art_gen"] = _grab_image(art, app)
        tab_bar = art.workflow_tabs.tabBar()
        tab1_rect = tab_bar.tabRect(1)
        tb_pt = tab_bar.mapTo(art, tab1_rect.center())
        art_scale = min(stage.width() / art.width(), stage.height() / art.height())
        art_ox = stage.x() + (stage.width() - art.width() * art_scale) / 2.0
        art_oy = stage.y() + (stage.height() - art.height() * art_scale) / 2.0
        pts["art_tab2"] = (art_ox + tb_pt.x() * art_scale, art_oy + tb_pt.y() * art_scale)
        pts["art_prompt"] = _widget_center_in_stage(art.description, art, stage)

        # State 10: ArtworkDialog Tab 2 (2D / 3D motion)
        art.workflow_tabs.setCurrentIndex(1)
        shots["art_motion"] = _grab_image(art, app)

        art.close()
        dlg_light.close()
        dlg_dark.close()

    timeline = [
        (0.0,  "gen_off",        0, 0.0),
        (1.3,  "gen_on",         0, 0.25),
        (3.0,  "gen_blacklist",   1, 0.30),
        (5.0,  "gen_light",      2, 0.35),
        (7.2,  "apps_blacklist",  3, 0.30),
        (9.0,  "browsers",       4, 0.25),
        (10.2, "browsers_open",   5, 0.20),
        (11.4, "char_default",    6, 0.30),
        (12.4, "char_custom",     6, 0.25),
        (13.4, "char_ai",         6, 0.25),
        (14.6, "art_gen",         7, 0.35),
        (17.5, "art_motion",      8, 0.30),
    ]

    waypoints = [
        (0.0,  560.0, 340.0),
        (1.25, pts["guard"][0], pts["guard"][1]),
        (2.95, pts["guard_mode"][0], pts["guard_mode"][1]),
        (4.95, pts["theme"][0], pts["theme"][1]),
        (5.8,  pts["theme"][0] + 40, pts["theme"][1] + 24),
        (7.15, pts["nav_apps"][0], pts["nav_apps"][1]),
        (8.95, pts["nav_browsers"][0], pts["nav_browsers"][1]),
        (10.15, pts["rule_toggle"][0], pts["rule_toggle"][1]),
        (11.35, pts["nav_char"][0], pts["nav_char"][1]),
        (12.35, pts["color_body"][0], pts["color_body"][1]),
        (13.35, pts["ai_tab"][0], pts["ai_tab"][1]),
        (15.0,  pts["art_prompt"][0], pts["art_prompt"][1]),
        (17.45, pts["art_tab2"][0], pts["art_tab2"][1]),
        (20.0,  pts["art_tab2"][0] + 90, pts["art_tab2"][1] + 130),
    ]
    clicks = [1.28, 2.98, 4.98, 7.18, 8.98, 10.18, 11.38, 12.38, 13.38, 17.48]

    def _cursor_at(t: float) -> tuple[float, float]:
        for i in range(len(waypoints) - 1):
            t0, x0, y0 = waypoints[i]
            t1, x1, y1 = waypoints[i + 1]
            if t0 <= t <= t1:
                u = _ease((t - t0) / max(1e-6, t1 - t0))
                return (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u)
        return (waypoints[-1][1], waypoints[-1][2])

    def _click_at(t: float) -> float | None:
        for ct in clicks:
            if ct <= t <= ct + 0.35:
                return (t - ct) / 0.35
        return None

    for idx in range(TOTAL_FRAMES):
        t = idx / FPS
        cur_i = 0
        for i, item in enumerate(timeline):
            if t >= item[0]:
                cur_i = i
        start_t, key, cap_idx, fade_dur = timeline[cur_i]
        prev_shot = shots[timeline[cur_i - 1][1]] if cur_i > 0 else None
        fade = 1.0 if fade_dur <= 0 else min(1.0, (t - start_t) / fade_dur)
        frame = _compose_frame(language, idx, shots[key], prev_shot, fade, cap_idx, _cursor_at(t), _click_at(t))
        if not frame.save(str(output_dir / f"frame-{idx:04d}.png"), "PNG"):
            raise RuntimeError(f"Failed to save frame {idx}")

    meta = {
        "language": language,
        "width": WIDTH,
        "height": HEIGHT,
        "fps": FPS,
        "frames": TOTAL_FRAMES,
        "duration_seconds": DURATION,
        "platform": QGuiApplication.platformName(),
        "desktop_capture": False,
        "native_close_calls": 0,
        "browser_connections": 0,
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    (output_dir / "render.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--language", choices=("en", "ko"), default="en")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    meta = render(args.language, args.output)
    print(json.dumps(meta))


if __name__ == "__main__":
    main()
