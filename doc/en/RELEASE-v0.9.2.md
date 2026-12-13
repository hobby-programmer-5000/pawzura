[English](../en/RELEASE-v0.9.2.md) | [한국어](../ko/RELEASE-v0.9.2.md)

# 0.9.2

**Hardening that finishes the 0.9.1 path review.** No feature changes since 0.9.1.

## Changes

1. **DLLs and the folder helper programs start in**
   - Pawzura's own code now asks for `dwmapi.dll` from `System32` only. The default search starts in the folder of the EXE. Qt, the UI library, loads the same DLL earlier through that default search, and Windows then reuses the copy that is already loaded, so this change does not by itself stop a file with that name placed next to the EXE (see Limits).
   - PowerShell, the artwork runtime, Ollama and a browser started from the browser setup window now start in their own folder, not in the folder Pawzura was started from. Windows also looks in the current folder for a DLL that a program asks for by name.
   - The packaged EXE makes its own folder the current folder early in start-up, so a shortcut or a command line that starts it somewhere else does not leave that folder in the search.

2. **Program paths**
   - A browser path from the `App Paths` registry key is used only when it is a full path. A bare `chrome.exe` there would have been taken from the current folder.
   - An empty `SystemRoot`, `WINDIR` or `LOCALAPPDATA` variable no longer turns a path built from it into one relative to the current folder.
   - `run.bat` (source checkout) starts PowerShell by full path.

## Limits

- Windows and the bundled Qt libraries look in the folder of the EXE first for several DLLs, `dwmapi.dll` among them, and this release does not change that. Keep the EXE in a folder that only you can write to, and do not run it from a folder that holds files from someone else.
- The standalone EXE runs as two processes. The small starter process, which unpacks the app and waits, stays in the folder it was started in; the process that does the work, and every program it starts, does not.

## Verification

- Python suite: 261/261 tests OK, including 5 new tests: a relative `App Paths` value with a decoy in the current folder, an empty `SystemRoot`, where `dwmapi.dll` was loaded from, the folder a real child process starts in, and the packaged app leaving its start folder. Browser extension suite: 19/19 OK (`node --test`).
- `--smoke-check` passed from source, from the folder build and from the standalone EXE; `scripts/check_docs.py` passed.

Download the Windows standalone EXE or extract the complete ZIP. Close any existing Pawzura instance before updating. [Downloads and setup](SINGLE-EXE.md).
