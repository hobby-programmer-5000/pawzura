"""Helper programs are started by full path, never by a bare name.

Windows looks for a bare name next to the EXE and in the current folder before System32 and PATH, so a file
named like the helper in either place would run instead of the real one.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from pawzura import art_client, browser_setup, windows
from pawzura.characters import GenerationError


@unittest.skipUnless(sys.platform == "win32", "Windows program lookup")
class ProgramPathTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.decoys = Path(directory.name)
        for name in ("powershell.exe", "ollama.exe", "chrome.exe", "msedge.exe", "firefox.exe"):
            (self.decoys / name).write_bytes(b"decoy")
        previous = os.getcwd()
        self.addCleanup(os.chdir, previous)
        os.chdir(self.decoys)

    def test_powershell_is_the_one_in_system32(self):
        expected = Path(os.environ["SystemRoot"]) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
        self.assertEqual(Path(windows.POWERSHELL), expected)
        self.assertTrue(Path(windows.POWERSHELL).is_absolute())
        self.assertTrue(Path(windows.POWERSHELL).is_file())

    def test_startup_app_scan_starts_powershell_by_full_path(self):
        completed = subprocess.CompletedProcess([], 0, stdout=b"[]", stderr=b"")
        with patch.object(windows.subprocess, "run", return_value=completed) as run:
            windows.startup_apps()
        self.assertEqual(run.call_count, 1)
        self.assertEqual(run.call_args.args[0][0], windows.POWERSHELL)

    def test_artwork_setup_starts_powershell_by_full_path(self):
        calls = []
        with patch.object(art_client, "_run", side_effect=lambda command, **kwargs: calls.append(command)), \
                patch.object(art_client, "worker"), patch.object(art_client, "gpu_free_mb", return_value=64000, create=True):
            try:
                art_client.prepare_motion(root=self.decoys / "runtime")
            except Exception:
                pass  # later steps need the real runtime; the first command is what is checked
        self.assertTrue(calls, "prepare_motion did not start its setup script")
        self.assertEqual(calls[0][0], windows.POWERSHELL)

    def test_browser_is_not_taken_from_path_or_the_current_folder(self):
        import winreg
        empty = self.decoys / "empty"
        empty.mkdir()
        environment = {"PATH": str(self.decoys), "PROGRAMFILES": str(empty), "PROGRAMFILES(X86)": str(empty),
                       "LOCALAPPDATA": str(empty)}
        with patch.dict(os.environ, environment), patch.object(winreg, "OpenKey", side_effect=OSError):
            for browser in ("chrome", "edge", "firefox"):
                self.assertIsNone(browser_setup.find_browser(browser), browser)

    def test_ollama_fallback_uses_only_the_installed_copy(self):
        class Unreachable:
            def open(self, *args, **kwargs):
                raise OSError("no local API")

        calls = []
        local = self.decoys / "local"
        with patch.object(art_client, "build_opener", return_value=Unreachable()), \
                patch.object(art_client, "_run", side_effect=lambda command, **kwargs: calls.append(command)), \
                patch.dict(os.environ, {"LOCALAPPDATA": str(local), "PATH": str(self.decoys)}):
            # Not installed in its own folder: stop, even though an ollama.exe is in the current folder and on PATH.
            with self.assertRaises(GenerationError):
                art_client._pull_ollama_model("test-model", 0, 1, lambda event: None)
            self.assertEqual(calls, [])
            installed = local / "Programs" / "Ollama" / "ollama.exe"
            installed.parent.mkdir(parents=True)
            installed.write_bytes(b"stand-in")
            art_client._pull_ollama_model("test-model", 0, 1, lambda event: None)
        self.assertEqual([Path(command[0]) for command in calls], [installed])
        self.assertEqual(calls[0][1:], ["pull", "test-model"])


if __name__ == "__main__":
    unittest.main()
