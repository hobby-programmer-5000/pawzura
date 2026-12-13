"""Boundary and mutant-killing tests for set_pet_window_layer (AC-1 edge cases)."""
from __future__ import annotations

import unittest
from unittest.mock import Mock, patch

from pawzura import windows


class LayerEdgeTests(unittest.TestCase):
    # [AC-1] Default bottom=False uses HWND_NOTOPMOST and hwnd=0 short-circuits before IsWindow
    def test_ac1_default_bottom_uses_notopmost_and_zero_hwnd_short_circuits(self):
        fake_user = Mock()
        fake_user.IsWindow.return_value = 1
        fake_user.GetWindowLongPtrW.return_value = 0x08080080
        fake_user.SetWindowPos.return_value = 1
        with patch.object(windows, "IS_WINDOWS", True), patch.object(windows, "user", fake_user, create=True):
            # hwnd=0 must return False immediately without querying IsWindow(0).
            self.assertFalse(windows.set_pet_window_layer(0, topmost=False, pass_through=True))
            fake_user.IsWindow.assert_not_called()

            # Omitting bottom defaults to False -> HWND_NOTOPMOST (-2).
            self.assertTrue(windows.set_pet_window_layer(777, topmost=False, pass_through=False))
            _, insert_after, _, _, _, _, _ = fake_user.SetWindowPos.call_args.args
            self.assertEqual(insert_after.value & 0xFFFFFFFF, (-2) & 0xFFFFFFFF)


if __name__ == "__main__":
    unittest.main()
