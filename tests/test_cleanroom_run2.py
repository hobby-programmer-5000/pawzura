"""Clean-room Run 2 regression and mutant-killing tests (F-1..F-5)."""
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

from PySide6.QtCore import QCoreApplication, QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication, QMenu

from pawzura import windows
from pawzura.app import Companion
from pawzura.bridge import Bridge
from pawzura.config import Settings, default_character
from pawzura.pet import Pet
from pawzura.policy import allowed_app, allowed_url
from pawzura.ui import SettingsDialog


class CleanRoomRun2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "settings.json"
        self.settings = Settings(self.path)
        self.pets = []
        self.dialogs = []

    def tearDown(self):
        for d in self.dialogs:
            d.connection_timer.stop()
            d.character_preview.timer.stop()
            d.deleteLater()
        for p in self.pets:
            p.dispose()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.temp.cleanup()

    def make_pet(self, *args, **kwargs):
        p = Pet(*args, **kwargs)
        p.timer.stop()
        p.next_idle = float("inf")
        self.pets.append(p)
        return p

    # [F-1 / AC-9] Missing or non-string browser rejected with ValueError and zero side effects
    def test_f1_bridge_rejects_missing_or_null_browser_without_state_mutation(self):
        bridge = Bridge(self.settings)
        bridge.tickets["t1"] = {"key": "k1", "created": 1e12, "ready": True}
        for bad in ({}, {"browser": None}, {"browser": 123}, {"browser": "unknown"}):
            with self.assertRaises(ValueError):
                bridge.status(bad)
            with self.assertRaises(ValueError):
                bridge.evaluate({**bad, "tabs": []})
        self.assertEqual(bridge.peers, {})
        self.assertIsNone(bridge.policy)
        self.assertIn("t1", bridge.tickets)

    # [F-4 / AC-9] Toggling allow_settings_pages invalidates existing tickets
    def test_f4_bridge_allow_settings_pages_change_invalidates_tickets(self):
        self.settings.data["guard_enabled"] = True
        self.settings.data["browser_control_enabled"] = True
        self.settings.data["preview_only"] = False
        self.settings.data["browsers"]["chrome"]["enabled"] = True
        bridge = Bridge(self.settings)
        bridge.evaluate({"browser": "chrome", "tabs": [{"id": 1, "url": "https://unlisted.example", "active": True}]})
        self.assertTrue(bridge.tickets)
        self.settings.data["browsers"]["chrome"]["allow_settings_pages"] = False
        bridge.status({"browser": "chrome"})
        self.assertEqual(bridge.tickets, {})

    # [F-2 / F-5 / AC-2] UngrabMouse demotes HWND back to behind; enterEvent ignored in behind mode
    def test_f2_ungrab_mouse_demotes_layer_and_behind_ignores_enter(self):
        calls = []
        with patch("pawzura.windows.set_pet_window_layer", side_effect=lambda hwnd, **kw: calls.append(kw) or True):
            pet = self.make_pet(default_character(), walk_behind_windows=True)
            pet.show()
            QCoreApplication.processEvents()
            # Defensive enterEvent guard while in behind mode
            QApplication.sendEvent(pet, QEvent(QEvent.Type.Enter))
            self.assertFalse(pet.hovered)

            # Bite -> press -> drag past threshold -> UngrabMouse must demote back to behind
            pet.bite(QPointF(260, 120), lambda: None)
            start = QPointF(pet.pos()) + QPointF(72, 72)
            QApplication.sendEvent(
                pet,
                QMouseEvent(
                    QEvent.Type.MouseButtonPress, QPointF(72, 72), start,
                    Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                ),
            )
            self.assertEqual(pet.desired_window_layer(), "bite")
            QApplication.sendEvent(
                pet,
                QMouseEvent(
                    QEvent.Type.MouseMove, QPointF(92, 92), start + QPointF(20, 20),
                    Qt.MouseButton.NoButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                ),
            )
            self.assertEqual(pet.desired_window_layer(), "interactive")
            calls.clear()
            QApplication.sendEvent(pet, QEvent(QEvent.Type.UngrabMouse))
            self.assertEqual(pet.desired_window_layer(), "behind")
            self.assertEqual(pet._window_layer, "behind")
            self.assertEqual(calls, [{"topmost": False, "pass_through": True, "bottom": True}])

    # [F-4 / AC-1] Kill IsWindow==0, SetWindowPos==0, and WS_EX_NOACTIVATE with pass_through=False mutants
    def test_f4_set_pet_window_layer_iswindow_setwindowpos_and_noactivate_branches(self):
        fake_user = Mock()
        fake_user.IsWindow.return_value = 0
        with patch.object(windows, "IS_WINDOWS", True), patch.object(windows, "user", fake_user, create=True):
            self.assertFalse(windows.set_pet_window_layer(999, topmost=False, pass_through=True, bottom=True))
            fake_user.SetWindowPos.assert_not_called()

        fake_user.reset_mock()
        fake_user.IsWindow.return_value = 1
        fake_user.GetWindowLongPtrW.return_value = 0x00080080  # lacks WS_EX_NOACTIVATE
        fake_user.SetWindowPos.return_value = 0
        with patch.object(windows, "IS_WINDOWS", True), patch.object(windows, "user", fake_user, create=True):
            self.assertFalse(windows.set_pet_window_layer(999, topmost=True, pass_through=False, bottom=False))
            _, _, new_ex = fake_user.SetWindowLongPtrW.call_args.args
            self.assertTrue(new_ex & 0x08000000)  # WS_EX_NOACTIVATE forced even when pass_through=False
            self.assertFalse(new_ex & 0x00000020)  # WS_EX_TRANSPARENT stays clear

    # [F-4 / AC-6] Hidden pet still runs active bite callback; walking tick moves widget pos()
    def test_f4_hidden_pet_executes_bite_and_walking_tick_moves_widget_pos(self):
        pet = self.make_pet(default_character(), walk_behind_windows=True)
        pet.hide()
        hits = []
        with patch("pawzura.pet.time.monotonic", return_value=100.0):
            self.assertTrue(pet.bite(QPointF(240, 120), lambda: hits.append(True)))
        with patch("pawzura.pet.time.monotonic", return_value=100.85):
            pet.tick()
        self.assertEqual(hits, [True])
        pet.cancel_bite(recover=False)

        pet.show()
        QCoreApplication.processEvents()
        before_x = pet.x()
        pet.last_tick = 200.0
        with patch("pawzura.pet.time.monotonic", return_value=200.1):
            pet.tick()
        self.assertGreater(pet.x(), before_x)

    # [F-4 / AC-4 / AC-5] recover_pet skips raise_() when behind; tray menu bilingual labels & show_settings sync
    def test_f4_recover_skips_raise_when_behind_and_tray_menu_bilingual(self):
        self.settings.save({"walk_behind_windows": True, "pet_pinned": False})
        old = self.make_pet(default_character(), walk_behind_windows=True)
        self.pets.remove(old)
        fake = SimpleNamespace(settings=self.settings, pet=old, bridge=Mock(), show_settings=Mock(), refresh_menu=Mock(), dialog=None)
        with patch("pawzura.pet.Pet.raise_") as mock_raise, patch("pawzura.windows.set_pet_window_layer", return_value=True):
            Companion.recover_pet(fake)
        fake.pet.timer.stop()
        self.pets.append(fake.pet)
        mock_raise.assert_not_called()

        menu = QMenu()
        tray_fake = SimpleNamespace(
            menu=menu, settings=self.settings,
            show_settings=Mock(), toggle_guard=Mock(), toggle_pet=Mock(),
            toggle_walk_behind_windows=Mock(), recover_pet=Mock(),
            toggle_browser_control=Mock(), request_quit=Mock(),
        )
        for lang, expected in (("en", "Turn behind-windows walking off"), ("ko", "프로그램 뒤로 걷기 끄기")):
            self.settings.save({"language": lang, "walk_behind_windows": True})
            Companion.refresh_menu(tray_fake)
            titles = [a.text() for a in menu.actions() if not a.isSeparator()]
            self.assertIn(expected, titles)

        # show_settings synchronizes walk_behind_windows checkbox on existing dialog
        self.settings.save({"language": "en", "walk_behind_windows": True})
        dlg = SettingsDialog(self.settings)
        self.dialogs.append(dlg)
        self.settings.save({"walk_behind_windows": False})
        fake_show = SimpleNamespace(
            settings=self.settings, dialog=dlg, pet=fake.pet, bridge=Mock(), bridge_error=None,
        )
        Companion.show_settings(fake_show)
        self.assertFalse(dlg.walk_behind_windows.isChecked())

    # [F-4 / AC-8 / AC-9] Kill _split allow_wildcard mutant (id 17) and PROTECTED_HELPERS mutant
    def test_f4_policy_rejects_wildcard_in_candidate_url_and_protects_helpers(self):
        self.assertFalse(allowed_url("https://*.example.com/a", ["https://example.com"]))
        self.assertFalse(allowed_url("https://*.example.com/a", ["https://*.example.com"]))
        self.assertTrue(allowed_app("nvidia overlay.exe", {"allowed_apps": [], "startup_apps": []}))
        self.assertTrue(allowed_url("chrome://settings", [], browser="chrome", allow_settings=True))

    # [F-4 / AC-7] Live Windows natural bite completion (with Crack overlay) + foreground focus unchanged
    @unittest.skipUnless(sys.platform == "win32", "Windows-only native HWND check")
    def test_f4_live_windows_natural_bite_completion_and_focus_preserved(self):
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
GW_HWNDNEXT = 2

user = C.WinDLL("user32", use_last_error=True)
user.GetWindowLongPtrW.argtypes = [W.HWND, C.c_int]
user.GetWindowLongPtrW.restype = C.c_ssize_t
user.GetWindow.argtypes = [W.HWND, W.UINT]
user.GetWindow.restype = W.HWND
user.GetForegroundWindow.restype = W.HWND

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
app_win = QLabel("Pawzura Live Natural Bite App")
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
fg_before = int(user.GetForegroundWindow() or 0)

hits = []
pet.bite(QPointF(260, 200), lambda: hits.append(True))
# Advance through hit (spawns owned Crack overlay) and full completion
pet.action["start"] = time.monotonic() - 0.85
pet.tick()
app.processEvents()
fg_during = int(user.GetForegroundWindow() or 0)
pet.action["start"] = time.monotonic() - 2.0
pet.tick()
app.processEvents()
time.sleep(0.02)

ex_done = int(user.GetWindowLongPtrW(pet_hwnd, GWL_EXSTYLE))
res = {
    "hits": hits,
    "crack_spawned": len(pet.cracks) == 1,
    "fg_unchanged_during_bite": fg_during == fg_before,
    "done_below_app": is_below(pet_hwnd, app_hwnd),
    "done_topmost": bool(ex_done & WS_EX_TOPMOST),
    "done_transparent": bool(ex_done & WS_EX_TRANSPARENT),
}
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
        self.assertEqual(data["hits"], [True], data)
        self.assertTrue(data["crack_spawned"], data)
        self.assertTrue(data["fg_unchanged_during_bite"], data)
        self.assertTrue(data["done_below_app"], data)
        self.assertFalse(data["done_topmost"], data)
        self.assertTrue(data["done_transparent"], data)


if __name__ == "__main__":
    unittest.main()
