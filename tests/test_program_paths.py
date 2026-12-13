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

    def test_a_relative_app_paths_value_is_not_used(self):
        # A registry value of "chrome.exe" would be resolved against the current folder, where a decoy lies.
        import winreg

        class Key:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        empty = self.decoys / "empty"
        empty.mkdir()
        environment = {"PROGRAMFILES": str(empty), "PROGRAMFILES(X86)": str(empty), "LOCALAPPDATA": str(empty)}
        with patch.dict(os.environ, environment), patch.object(winreg, "OpenKey", return_value=Key()):
            for value in ("chrome.exe", r".\chrome.exe", '"chrome.exe"'):
                with patch.object(winreg, "QueryValue", return_value=value):
                    self.assertIsNone(browser_setup.find_browser("chrome"), value)
            full = str(self.decoys / "chrome.exe")
            with patch.object(winreg, "QueryValue", return_value=full):
                self.assertEqual(browser_setup.find_browser("chrome"), Path(full))

    def test_an_empty_systemroot_does_not_make_the_path_relative(self):
        code = ("import os; os.environ.update(SystemRoot='', LOCALAPPDATA=''); "
                "from pawzura import art_client, artwork, config, windows; "
                "print(windows.POWERSHELL); print(art_client.runtime_root()); print(config.data_dir()); "
                "print(artwork.asset_root())")
        root = Path(__file__).resolve().parent.parent
        done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=root, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        paths = done.stdout.split("\n")[:4]
        self.assertEqual(len([p for p in paths if p.strip()]), 4, done.stdout)
        for path in paths:
            self.assertTrue(Path(path.strip()).is_absolute(), done.stdout)

    def test_dwmapi_is_loaded_from_system32(self):
        import ctypes
        from ctypes import wintypes
        buffer = ctypes.create_unicode_buffer(1024)
        get_name = ctypes.WinDLL("kernel32", use_last_error=True).GetModuleFileNameW
        get_name.argtypes = [wintypes.HMODULE, wintypes.LPWSTR, wintypes.DWORD]
        self.assertTrue(get_name(windows.dwm._handle, buffer, len(buffer)))
        self.assertEqual(Path(buffer.value).parent, windows.SYSTEM32)

    def test_helpers_start_in_their_own_folder(self):
        # Not in ours: Windows also looks in the current folder for a DLL that a program asks for by name.
        system32 = str(Path(windows.POWERSHELL).parent)
        self.assertEqual(windows.program_folder(windows.POWERSHELL), system32)
        self.assertIsNone(windows.program_folder("powershell.exe"))
        completed = subprocess.CompletedProcess([], 0, stdout=b"[]", stderr=b"")
        with patch.object(windows.subprocess, "run", return_value=completed) as run:
            windows.startup_apps()
        self.assertEqual(run.call_args.kwargs.get("cwd"), system32)
        with patch.object(browser_setup.subprocess, "Popen") as popen:
            browser_setup.launch_browser("chrome", self.decoys / "chrome.exe", "about:blank")
        self.assertEqual(popen.call_args.kwargs.get("cwd"), str(self.decoys))
        # A real child started through the artwork runner's helper reports the folder it runs in.
        output = art_client._run([sys.executable, "-c", "import os, sys; sys.stdout.write(os.getcwd())"], timeout=60)
        started_in = output.decode() if isinstance(output, bytes) else str(output)
        self.assertEqual(os.path.normcase(os.path.realpath(started_in.strip())),
                         os.path.normcase(os.path.realpath(Path(sys.executable).parent)))

    def test_the_packaged_app_leaves_the_folder_it_was_started_in(self):
        import argparse
        from pawzura import app
        home = self.decoys / "app"
        home.mkdir()
        args = argparse.Namespace(settings_file=Path("settings.json"), capture=None)
        with patch.object(sys, "frozen", True, create=True), patch.object(sys, "executable", str(home / "Pawzura.exe")):
            app.leave_start_folder(args)
        # The relative path was resolved against the start folder before the move.
        self.assertEqual(args.settings_file.resolve(), (self.decoys / "settings.json").resolve())
        self.assertTrue(args.settings_file.is_absolute())
        self.assertEqual(Path.cwd().resolve(), home.resolve())
        os.chdir(self.decoys)
        app.leave_start_folder(argparse.Namespace(settings_file=None, capture=None))
        self.assertEqual(Path.cwd().resolve(), self.decoys.resolve(), "a run from source keeps its folder")


if __name__ == "__main__":
    unittest.main()
