"""Acceptance tests for non-intrusive behind-windows walking and lifecycle cleanup (AC-1..AC-7)."""
from __future__ import annotations

import json
import os
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from PySide6.QtCore import QCoreApplication, QEvent, QPointF
from PySide6.QtWidgets import QApplication

from pawzura import windows
from pawzura.app import Companion
from pawzura.config import Settings, default_character
from pawzura.pet import Pet
from pawzura.ui import SettingsDialog


class BehindWindowsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "settings.json"
        self.settings = Settings(self.path)
        self.widgets = []
        self.pets = []

    def tearDown(self):
        for w in self.widgets:
            w.connection_timer.stop()
            w.character_preview.timer.stop()
            w.deleteLater()
        for p in self.pets:
            p.dispose()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.temp.cleanup()

    def make_pet(self, *args, **kwargs):
        pet = Pet(*args, **kwargs)
        pet.timer.stop()
        pet.next_idle = float("inf")
        self.pets.append(pet)
        return pet

    # [AC-1] Native Win32 behind-windows & cursor pass-through helper contract
    def test_ac1_set_pet_window_layer_guards_and_style_bits(self):
        self.assertTrue(hasattr(windows, "set_pet_window_layer"))
        # Invalid or non-positive handles fail safely without raising.
        for bad in (0, -1, None, True, "123"):
            self.assertFalse(windows.set_pet_window_layer(bad, topmost=False, pass_through=True, bottom=True))
        with patch.object(windows, "IS_WINDOWS", False):
            self.assertFalse(windows.set_pet_window_layer(12345, topmost=False, pass_through=True, bottom=True))
        # Verify exact Win32 style bit toggling and SetWindowPos insert-after constants via mock user32.
        fake_user = Mock()
        fake_user.IsWindow.return_value = 1
        fake_user.GetWindowLongPtrW.return_value = 0x00080080  # WS_EX_LAYERED | WS_EX_TOOLWINDOW
        fake_user.SetWindowPos.return_value = 1
        with patch.object(windows, "IS_WINDOWS", True), patch.object(windows, "user", fake_user, create=True):
            ok = windows.set_pet_window_layer(999, topmost=False, pass_through=True, bottom=True)
            self.assertTrue(ok)
            _, idx, new_ex = fake_user.SetWindowLongPtrW.call_args.args
            self.assertEqual(idx, -20)
            self.assertTrue(new_ex & 0x00000020)  # WS_EX_TRANSPARENT
            self.assertTrue(new_ex & 0x08000000)  # WS_EX_NOACTIVATE
            _, insert_after, _, _, _, _, flags = fake_user.SetWindowPos.call_args.args
            self.assertEqual(insert_after.value, 1)  # HWND_BOTTOM
            self.assertEqual(flags, 0x0002 | 0x0001 | 0x0010 | 0x0020)  # NOMOVE|NOSIZE|NOACTIVATE|FRAMECHANGED

            fake_user.reset_mock()
            fake_user.GetWindowLongPtrW.return_value = 0x080800A0  # includes WS_EX_TRANSPARENT
            ok_top = windows.set_pet_window_layer(999, topmost=True, pass_through=False, bottom=False)
            self.assertTrue(ok_top)
            _, _, cleared_ex = fake_user.SetWindowLongPtrW.call_args.args
            self.assertFalse(cleared_ex & 0x00000020)  # WS_EX_TRANSPARENT cleared
            self.assertTrue(cleared_ex & 0x08000000)  # WS_EX_NOACTIVATE preserved
            _, insert_top, _, _, _, _, _ = fake_user.SetWindowPos.call_args.args
            self.assertEqual(insert_top.value & 0xFFFFFFFF, (-1) & 0xFFFFFFFF)  # HWND_TOPMOST

    # [AC-2] Non-intrusive walking default without setWindowFlags recreation flicker
    def test_ac2_walking_pet_defaults_to_behind_mode_without_set_window_flags(self):
        calls = []
        with patch("pawzura.windows.set_pet_window_layer", side_effect=lambda hwnd, **kw: calls.append(kw) or True):
            pet = self.make_pet(default_character())
            with patch.object(pet, "setWindowFlags", side_effect=AssertionError("setWindowFlags must not be called")), \
                 patch.object(pet, "setWindowFlag", side_effect=AssertionError("setWindowFlag must not be called")):
                pet.hovered = True
                pet.show()
                QCoreApplication.processEvents()
                self.assertEqual(pet.desired_window_layer(), "behind")
                self.assertFalse(pet.hovered)
                self.assertTrue(pet.isVisible())
                self.assertTrue(calls)
                self.assertEqual(calls[-1], {"topmost": False, "pass_through": True, "bottom": True})

    # [AC-3] Bite temporarily promotes to topmost and demotes back to behind on completion/cancel
    def test_ac3_bite_promotes_and_demotes_layer_on_complete_and_cancel(self):
        calls = []
        with patch("pawzura.windows.set_pet_window_layer", side_effect=lambda hwnd, **kw: calls.append(kw) or True):
            pet = self.make_pet(default_character(), walk_behind_windows=True)
            pet.show()
            QCoreApplication.processEvents()
            calls.clear()
            done = []
            with patch("pawzura.pet.time.monotonic", return_value=100.0):
                self.assertTrue(pet.bite(QPointF(300, 120), lambda: done.append(True)))
            self.assertEqual(pet.desired_window_layer(), "bite")
            self.assertEqual(calls[-1], {"topmost": True, "pass_through": False, "bottom": False})
            with patch("pawzura.pet.time.monotonic", return_value=100.85):
                pet.tick()
            with patch("pawzura.pet.time.monotonic", return_value=102.0):
                pet.tick()
            self.assertEqual(done, [True])
            self.assertIsNone(pet.action)
            self.assertEqual(pet.desired_window_layer(), "behind")
            self.assertEqual(calls[-1], {"topmost": False, "pass_through": True, "bottom": True})

            # Cancellation also restores behind-windows walking mode.
            calls.clear()
            with patch("pawzura.pet.time.monotonic", return_value=110.0):
                pet.bite(QPointF(300, 120), lambda: done.append("cancelled"))
            self.assertEqual(calls[-1], {"topmost": True, "pass_through": False, "bottom": False})
            pet.cancel_bite(recover=False)
            self.assertEqual(pet.desired_window_layer(), "behind")
            self.assertEqual(calls[-1], {"topmost": False, "pass_through": True, "bottom": True})

    # [AC-4] Pinned or disabled behind-windows stays interactive; recover_pet respects mode
    def test_ac4_pinned_or_disabled_mode_is_interactive_and_recovery_respects_setting(self):
        calls = []
        with patch("pawzura.windows.set_pet_window_layer", side_effect=lambda hwnd, **kw: calls.append(kw) or True):
            pet = self.make_pet(default_character(), walk_behind_windows=True)
            pet.show()
            QCoreApplication.processEvents()
            self.assertEqual(pet.desired_window_layer(), "behind")

            pet.set_placement(True)
            self.assertEqual(pet.desired_window_layer(), "interactive")
            self.assertEqual(calls[-1], {"topmost": True, "pass_through": False, "bottom": False})

            pet.set_placement(False)
            self.assertEqual(pet.desired_window_layer(), "behind")
            self.assertEqual(calls[-1], {"topmost": False, "pass_through": True, "bottom": True})

            pet.set_walk_behind_windows(False)
            self.assertEqual(pet.desired_window_layer(), "interactive")
            self.assertEqual(calls[-1], {"topmost": True, "pass_through": False, "bottom": False})

        # recover_pet with walk_behind_windows=True & unpinned should not leave pet in interactive topmost mode.
        self.settings.save({"walk_behind_windows": True, "pet_pinned": False})
        old = self.make_pet(default_character(), walk_behind_windows=True)
        self.pets.remove(old)
        fake = SimpleNamespace(settings=self.settings, pet=old, bridge=Mock(), show_settings=Mock(), refresh_menu=Mock(), dialog=None)
        with patch("pawzura.windows.set_pet_window_layer", return_value=True) as mock_layer:
            Companion.recover_pet(fake)
        fake.pet.timer.stop()
        self.pets.append(fake.pet)
        self.assertTrue(fake.pet.walk_behind_windows)
        self.assertEqual(fake.pet.desired_window_layer(), "behind")
        self.assertTrue(mock_layer.called)
        self.assertEqual(mock_layer.call_args.kwargs, {"topmost": False, "pass_through": True, "bottom": True})

    # [AC-5] Settings default, migration, validation, bilingual UI, and tray toggle
    def test_ac5_settings_migration_validation_ui_and_tray_sync(self):
        self.assertTrue(self.settings.snapshot()["walk_behind_windows"])
        # Legacy settings without key migrate to True.
        raw = self.settings.snapshot()
        raw.pop("walk_behind_windows")
        self.path.write_text(json.dumps(raw), encoding="utf-8")
        self.assertTrue(Settings(self.path).snapshot()["walk_behind_windows"])
        # Corrupted non-bool value on disk migrates safely to True.
        raw["walk_behind_windows"] = "yes"
        self.path.write_text(json.dumps(raw), encoding="utf-8")
        self.assertTrue(Settings(self.path).snapshot()["walk_behind_windows"])
        # Invalid save rejects without modifying disk.
        self.settings.save()
        original = self.path.read_bytes()
        for bad in ("yes", 1, 0, None, []):
            with self.assertRaises(ValueError):
                self.settings.save({"walk_behind_windows": bad})
            self.assertEqual(self.path.read_bytes(), original)

        # Bilingual UI checkbox applies on save without mutating allowlists.
        for lang in ("en", "ko"):
            self.settings.save({"language": lang, "walk_behind_windows": True})
            before = self.settings.snapshot()
            dialog = SettingsDialog(self.settings)
            self.widgets.append(dialog)
            self.assertTrue(dialog.walk_behind_windows.isChecked())
            dialog.walk_behind_windows.setChecked(False)
            self.assertTrue(self.settings.snapshot()["walk_behind_windows"])
            dialog.save()
            self.assertFalse(Settings(self.path).snapshot()["walk_behind_windows"])
            for key in ("profiles", "allowed_apps", "browsers", "guard_enabled", "preview_only"):
                self.assertEqual(self.settings.snapshot()[key], before[key])

        # Tray quick toggle persists and updates Pet + open SettingsDialog.
        self.settings.save({"walk_behind_windows": True})
        pet = self.make_pet(default_character(), walk_behind_windows=True)
        dialog = SettingsDialog(self.settings)
        self.widgets.append(dialog)
        fake = SimpleNamespace(
            settings=self.settings, pet=pet, bridge=Mock(), tray=Mock(),
            dialog=dialog, make_icon=Mock(), refresh_menu=Mock(),
            observed={}, previewed=set(),
        )
        fake.apply = lambda: Companion.apply(fake)
        Companion.toggle_walk_behind_windows(fake)
        self.assertFalse(self.settings.snapshot()["walk_behind_windows"])
        self.assertFalse(pet.walk_behind_windows)
        self.assertFalse(dialog.walk_behind_windows.isChecked())

    # [AC-6] Idle/hidden tick guard avoids redundant move/update; shutdown disposes pet cleanly
    def test_ac6_idle_hidden_tick_guard_and_clean_shutdown(self):
        pet = self.make_pet(default_character())
        pet.hide()
        with patch.object(pet, "move") as mock_move, patch.object(pet, "update") as mock_update:
            pet.last_tick = 100.0
            with patch("pawzura.pet.time.monotonic", return_value=100.033):
                pet.tick()
            mock_move.assert_not_called()
            mock_update.assert_not_called()

        # When visible and pinned (stationary), repeated ticks must not call move() redundantly.
        pet.show()
        pet.set_placement(True)
        with patch.object(pet, "move") as mock_move:
            pet.last_tick = 200.0
            with patch("pawzura.pet.time.monotonic", return_value=200.033):
                pet.tick()
            mock_move.assert_not_called()

        # Companion.shutdown calls pet.dispose() so overlays/signals are cleaned up.
        fake = SimpleNamespace(timer=Mock(), pet=Mock(), tray=Mock(), bridge=Mock())
        Companion.shutdown(fake)
        fake.timer.stop.assert_called_once()
        fake.pet.dispose.assert_called_once()
        fake.tray.hide.assert_called_once()
        fake.bridge.stop.assert_called_once()

    # [AC-7] Live Windows Win32 Z-order and hit-test E2E check using test-owned windows
    @unittest.skipUnless(sys.platform == "win32", "Windows-only native HWND check")
    def test_ac7_live_windows_pet_stays_behind_app_window_and_passes_clicks(self):
        script = r"""
import ctypes as C
from ctypes import wintypes as W
import json, sys, time
from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QApplication, QLabel
from pawzura.config import default_character
from pawzura.pet import Pet

GWL_EXSTYLE = -20
WS_EX_TOPMOST = 0x00000008
WS_EX_TRANSPARENT = 0x00000020
WS_EX_NOACTIVATE = 0x08000000
GW_HWNDNEXT = 2

user = C.WinDLL("user32", use_last_error=True)
user.GetWindowLongPtrW.argtypes = [W.HWND, C.c_int]
user.GetWindowLongPtrW.restype = C.c_ssize_t
user.GetWindow.argtypes = [W.HWND, W.UINT]
user.GetWindow.restype = W.HWND
user.WindowFromPoint.argtypes = [W.POINT]
user.WindowFromPoint.restype = W.HWND
user.GetWindowRect.argtypes = [W.HWND, C.POINTER(W.RECT)]

def is_below(lower, upper):
    cur = user.GetWindow(upper, GW_HWNDNEXT)
    steps = 0
    while cur and steps < 2000:
        if int(cur) == int(lower):
            return True
        cur = user.GetWindow(cur, GW_HWNDNEXT)
        steps += 1
    return False

app = QApplication(sys.argv[:1])
app_win = QLabel("Pawzura Live AC-7 App")
app_win.setGeometry(140, 140, 340, 260)
app_win.show()

pet = Pet(default_character(), walk_behind_windows=True)
pet.timer.stop()
pet.px, pet.py = 200.0, 180.0
pet.move(200, 180)
pet.show()
for _ in range(5):
    app.processEvents()
    time.sleep(0.02)

app_hwnd = int(app_win.winId())
pet_hwnd = int(pet.winId())
r = W.RECT()
user.GetWindowRect(pet_hwnd, C.byref(r))
pt = W.POINT((r.left + r.right) // 2, (r.top + r.bottom) // 2)
ex_walk = int(user.GetWindowLongPtrW(pet_hwnd, GWL_EXSTYLE))
res = {
    "walk_below_app": is_below(pet_hwnd, app_hwnd),
    "walk_topmost": bool(ex_walk & WS_EX_TOPMOST),
    "walk_transparent": bool(ex_walk & WS_EX_TRANSPARENT),
    "walk_noactivate": bool(ex_walk & WS_EX_NOACTIVATE),
    "walk_hit_is_pet": int(user.WindowFromPoint(pt) or 0) == pet_hwnd,
}
pet.move(212, 180)
app.processEvents()
time.sleep(0.02)
res["after_move_below_app"] = is_below(pet_hwnd, app_hwnd)

pet.bite(QPointF(260, 200), lambda: None)
app.processEvents()
time.sleep(0.02)
ex_bite = int(user.GetWindowLongPtrW(pet_hwnd, GWL_EXSTYLE))
res["bite_topmost"] = bool(ex_bite & WS_EX_TOPMOST)
res["bite_above_app"] = is_below(app_hwnd, pet_hwnd)

pet.cancel_bite(recover=False)
app.processEvents()
time.sleep(0.02)
ex_after = int(user.GetWindowLongPtrW(pet_hwnd, GWL_EXSTYLE))
res["demoted_below_app"] = is_below(pet_hwnd, app_hwnd)
res["demoted_topmost"] = bool(ex_after & WS_EX_TOPMOST)
res["demoted_transparent"] = bool(ex_after & WS_EX_TRANSPARENT)

pet.dispose()
app_win.close()
app.processEvents()
print(json.dumps(res))
"""
        env = dict(os.environ)
        env.pop("QT_QPA_PLATFORM", None)
        proc = subprocess.run([sys.executable, "-X", "utf8", "-c", script], capture_output=True, text=True, timeout=20, env=env)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertTrue(data["walk_below_app"], data)
        self.assertFalse(data["walk_topmost"], data)
        self.assertTrue(data["walk_transparent"], data)
        self.assertTrue(data["walk_noactivate"], data)
        self.assertFalse(data["walk_hit_is_pet"], data)
        self.assertTrue(data["after_move_below_app"], data)
        self.assertTrue(data["bite_topmost"], data)
        self.assertTrue(data["bite_above_app"], data)
        self.assertTrue(data["demoted_below_app"], data)
        self.assertFalse(data["demoted_topmost"], data)
        self.assertTrue(data["demoted_transparent"], data)


if __name__ == "__main__":
    unittest.main()
