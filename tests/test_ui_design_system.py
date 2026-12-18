"""Acceptance tests (AC-1 through AC-10) for Pawzura's W3C DTCG 2025.10 UI/UX redesign."""
from __future__ import annotations

import json
import os
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtCore import QCoreApplication, QEvent, QPoint
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication

from pawzura import theme as theme_mod
from pawzura.art_ui import ArtworkDialog
from pawzura.browser_setup import BrowserSetupDialog
from pawzura.characters import DETAIL_MODEL
from pawzura.config import Settings, default_character
from pawzura.library_ui import LibraryDialog
from pawzura.motion_ui import MotionDialog, RegionCanvas
from pawzura.theme import (
    TOKENS_PATH,
    _FALLBACK_TOKENS,
    build_palette,
    build_stylesheet,
    clear_cache,
    rig_colors,
    style_rich_links,
    tokens,
)
from pawzura.ui import ModelSetupDialog, SettingsDialog, TEXT, theme_style

ROOT = Path(__file__).resolve().parent.parent


def _relative_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    channels = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _wcag_ratio(fg: str, bg: str) -> float:
    l1, l2 = _relative_luminance(fg), _relative_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


class UIDesignSystemTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.dialogs = []

    def tearDown(self):
        for dialog in self.dialogs:
            if hasattr(dialog, "connection_timer"):
                dialog.connection_timer.stop()
            if hasattr(dialog, "timer"):
                dialog.timer.stop()
            if hasattr(dialog, "character_preview"):
                dialog.character_preview.timer.stop()
            if hasattr(dialog, "preview") and hasattr(dialog.preview, "timer"):
                dialog.preview.timer.stop()
            dialog.close()
            dialog.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        clear_cache()
        self.temp.cleanup()

    def test_ac1_dtcg_tokens_resolver_and_fallback_parity(self):
        self.assertTrue(TOKENS_PATH.is_file())
        resolver_path = TOKENS_PATH.with_name("tokens.resolver.json")
        self.assertTrue(resolver_path.is_file())
        resolver = json.loads(resolver_path.read_text(encoding="utf-8"))
        self.assertEqual(resolver["version"], "2025.10")
        for mode in ("dark", "light"):
            resolved = tokens(mode)
            self.assertEqual(resolved, _FALLBACK_TOKENS[mode])
            self.assertEqual(theme_style(mode), build_stylesheet(mode))
            self.assertIn(resolved["surface-canvas"], theme_style(mode))
        # Verify missing-file fallback path returns identical semantic tokens and rig colors
        missing = Path(self.temp.name) / "missing_tokens.json"
        with patch.object(theme_mod, "TOKENS_PATH", missing):
            clear_cache()
            self.assertEqual(tokens("dark"), _FALLBACK_TOKENS["dark"])
            self.assertEqual(tokens("light"), _FALLBACK_TOKENS["light"])
            self.assertEqual(rig_colors(), ("#E69F00", "#009E73", "#CC79A7", "#56B4E9"))
        clear_cache()

    def test_ac2_wcag22_contrast_and_rich_link_styling(self):
        text_pairs = (
            ("ink-primary", "surface-canvas", 7.0),
            ("ink-primary", "surface-raised", 7.0),
            ("ink-primary", "surface-subtle", 7.0),
            ("ink-muted", "surface-canvas", 7.0),
            ("ink-muted", "surface-raised", 7.0),
            ("ink-muted", "surface-subtle", 4.5),
            ("accent-on-primary", "accent-primary", 7.0),
            ("link-primary", "surface-canvas", 7.0),
            ("link-primary", "surface-raised", 7.0),
            ("link-primary", "surface-subtle", 7.0),
            ("status-success", "status-success-bg", 7.0),
            ("status-warning", "status-warning-bg", 7.0),
            ("status-danger", "status-danger-bg", 7.0),
            ("accent-soft-ink", "accent-soft", 7.0),
            ("accent-soft-ink", "surface-control-hover", 4.5),
            ("status-danger", "surface-control-hover", 4.5),
        )
        non_text_pairs = (
            ("border-control", "surface-canvas", 3.0),
            ("border-control", "surface-raised", 3.0),
            ("border-control", "surface-input", 3.0),
            ("border-control", "surface-control", 3.0),
            ("focus-ring", "surface-canvas", 3.0),
            ("focus-ring", "surface-raised", 3.0),
            ("focus-ring", "surface-input", 3.0),
        )
        for mode in ("dark", "light"):
            t = tokens(mode)
            for fg_key, bg_key, min_ratio in text_pairs + non_text_pairs:
                ratio = _wcag_ratio(t[fg_key], t[bg_key])
                self.assertGreaterEqual(ratio, min_ratio, (mode, fg_key, bg_key, ratio))
            pal = build_palette(mode)
            self.assertEqual(pal.color(QPalette.ColorRole.Link).name().upper(), t["link-primary"].upper())
            styled = style_rich_links('Read <a href="https://example.com">license</a>.', mode)
            self.assertIn(t["link-primary"], styled)
            # Idempotent: calling twice does not duplicate style= attributes
            self.assertEqual(style_rich_links(styled, mode), styled)

    def test_ac3_header_compaction_and_above_fold_general_controls(self):
        for lang in ("en", "ko"):
            for mode in ("dark", "light"):
                settings = Settings(Path(self.temp.name) / f"s_{lang}_{mode}.json")
                settings.save({"language": lang, "theme": mode})
                dialog = SettingsDialog(settings)
                self.dialogs.append(dialog)
                dialog.resize(920, 720)
                dialog.show()
                self.app.processEvents()
                self.assertLessEqual(dialog.tabs.geometry().top(), 136, (lang, mode))
                gen_scroll = dialog.tabs.widget(0)
                viewport_h = gen_scroll.viewport().height()
                for widget in (dialog.guard, dialog.preview, dialog.language, dialog.theme):
                    bottom = widget.mapTo(gen_scroll.widget(), QPoint(0, 0)).y() + widget.height()
                    self.assertLessEqual(bottom, viewport_h, (lang, mode, widget.objectName(), bottom, viewport_h))

    def test_ac4_live_status_pills_counts_swatches_and_auxiliary_dialogs(self):
        connected = [False]
        settings = Settings(Path(self.temp.name) / "s_pills.json")
        dialog = SettingsDialog(settings, connection_check=lambda _b: connected[0])
        self.dialogs.append(dialog)
        dialog.show()
        self.app.processEvents()
        self.assertEqual(dialog.guard_pill.property("statusKind"), "neutral")
        dialog.guard.setChecked(True)
        self.assertEqual(dialog.guard_pill.property("statusKind"), "safe")
        dialog.preview.setChecked(False)
        self.assertEqual(dialog.guard_pill.property("statusKind"), "warn")
        dialog.apps.setPlainText("a.exe\nb.exe\nc.exe")
        self.assertIn("3", dialog.apps_count_pill.text())
        dialog.sites.setPlainText("https://example.com\nhttps://example.org")
        self.assertIn("2", dialog.sites_count_pill.text())
        dialog.character_colors["body"].setText("#12AB34")
        self.assertEqual(dialog.color_swatches["body"].color_name().lower(), "#12ab34")
        connected[0] = True
        dialog.refresh_connection()
        self.assertEqual(dialog.connection_status.property("statusKind"), "safe")
        # Auxiliary dialogs instantiate cleanly with unified app-level theme & step pills
        lib = LibraryDialog("ko", "dark", dialog, Path(self.temp.name) / "lib")
        self.dialogs.append(lib)
        self.assertEqual(lib.use.objectName(), "primary")
        setup = BrowserSetupDialog("chrome", 47831, "ko", parent=dialog)
        self.dialogs.append(setup)
        self.assertEqual(len(setup.step_pills), 3)
        setup.pages.setCurrentIndex(1)
        self.assertEqual(setup.step_pills[1].property("activeStep"), "true")
        guide = ModelSetupDialog(DETAIL_MODEL, "ko", dialog)
        self.dialogs.append(guide)
        self.assertEqual(guide.property("_pawzura_theme"), "dark")
        self.assertIn(tokens("dark")["surface-canvas"], dialog.styleSheet())
        motion_spec = {**default_character(), "kind": "artwork", "art_id": "a" * 64, "art_model": "sd15", "mouth_x": 0.5, "mouth_y": 0.5}
        motion = MotionDialog(motion_spec, "en", "dark", dialog)
        self.dialogs.append(motion)
        self.assertEqual(motion.property("_pawzura_theme"), "dark")

    def test_ac5_artwork_studio_two_pane_and_3d_discoverability(self):
        for lang in ("en", "ko"):
            art = ArtworkDialog(lang)
            self.dialogs.append(art)
            art.show()
            self.app.processEvents()
            self.assertEqual(art.workflow_tabs.count(), 2)
            # Preview remains inside dialog bounds without scrolling and without overlapping motion_view
            self.assertLessEqual(art.preview.geometry().bottom(), art.motion_view.geometry().top(), lang)
            preview_bottom_in_dialog = art.preview.mapTo(art, QPoint(0, art.preview.height())).y()
            self.assertLessEqual(preview_bottom_in_dialog, art.height(), lang)
            art.workflow_tabs.setCurrentIndex(1)
            self.app.processEvents()
            motion_scroll = art.workflow_tabs.widget(1)
            motion3d_y = art.motion_3d.mapTo(motion_scroll.widget(), QPoint(0, 0)).y()
            self.assertLessEqual(motion3d_y, 520, (lang, motion3d_y))
            self.assertIn(tokens("dark")["link-primary"], art.license_info.text())

    def test_ac6_cvd_safe_limb_palette(self):
        expected = ("#E69F00", "#009E73", "#CC79A7", "#56B4E9")
        self.assertEqual(rig_colors(), expected)
        self.assertEqual(tuple(RegionCanvas.COLORS), expected)

    def test_ac7_extension_options_a11y_tokens_and_firefox_sync(self):
        chrom_html = (ROOT / "extensions/chromium/options.html").read_text(encoding="utf-8")
        chrom_css = (ROOT / "extensions/chromium/options.css").read_text(encoding="utf-8")
        ff_html = (ROOT / "extensions/firefox/options.html").read_text(encoding="utf-8")
        ff_css = (ROOT / "extensions/firefox/options.css").read_text(encoding="utf-8")
        self.assertEqual(chrom_html, ff_html)
        self.assertEqual(chrom_css, ff_css)
        self.assertFalse(re.search(r"<button\b[^>]*>\s*</button>", chrom_html, re.IGNORECASE))
        self.assertIn("--paw-surface-canvas", chrom_css)
        self.assertIn("prefers-color-scheme: light", chrom_css)
        self.assertIn("word-break: keep-all", chrom_css)
        self.assertIn("tabular-nums", chrom_css)
        self.assertIn("prefers-reduced-motion: reduce", chrom_css)

    def test_ac8_en_ko_ui_text_key_parity(self):
        self.assertEqual(set(TEXT["en"]), set(TEXT["ko"]))

    def test_ac10_theme_cache_init_and_timer_hygiene(self):
        # Warmed-up theme_style() calls must be served from the stylesheet cache (AC-10).
        # Counted hits instead of wall-clock time, which varies with machine load.
        dark, light = theme_style("dark"), theme_style("light")
        before = theme_mod._cached_stylesheet.cache_info()
        for i in range(400):
            self.assertIs(theme_style("light" if i % 2 else "dark"), light if i % 2 else dark)
        after = theme_mod._cached_stylesheet.cache_info()
        self.assertEqual(after.misses - before.misses, 0)
        self.assertEqual(after.hits - before.hits, 400)
        # SettingsDialog.__init__ calls preview_theme exactly once (not twice)
        settings = Settings(Path(self.temp.name) / "s_perf.json")
        calls = []
        orig_preview = SettingsDialog.preview_theme
        def wrapped_preview(self_dlg, mode):
            calls.append(mode)
            return orig_preview(self_dlg, mode)
        with patch.object(SettingsDialog, "preview_theme", wrapped_preview):
            dialog = SettingsDialog(settings)
            self.dialogs.append(dialog)
        self.assertEqual(len(calls), 1)
        # refresh_connection() is a no-op on setText when state is unchanged, and timers stop when hidden
        dialog.show()
        self.app.processEvents()
        self.assertTrue(dialog.connection_timer.isActive())
        dialog.refresh_connection()
        with patch.object(dialog.connection_status, "setText") as set_status_text, \
             patch.object(dialog.website_control, "setText") as set_web_text:
            dialog.refresh_connection()
            set_status_text.assert_not_called()
            set_web_text.assert_not_called()
        dialog.hide()
        self.app.processEvents()
        self.assertFalse(dialog.connection_timer.isActive())
        self.assertFalse(dialog.character_preview.timer.isActive())


if __name__ == "__main__":
    unittest.main()
