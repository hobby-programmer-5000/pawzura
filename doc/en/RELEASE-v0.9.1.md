[English](../en/RELEASE-v0.9.1.md) | [한국어](../ko/RELEASE-v0.9.1.md)

# 0.9.1

**Security fix: helper programs are started by full path only.** No feature changes since 0.9.0.

## Changes

1. **PowerShell, Ollama and browsers are no longer looked up by bare name**
   - Windows searches the current folder and the folder of the EXE before `System32` when a program is started by name, so a file named `powershell.exe` or `ollama.exe` placed there would have run instead of the real one.
   - PowerShell now runs from `%SystemRoot%\System32\WindowsPowerShell\v1.0`. Pawzura starts it to list startup apps (on first run and from the settings window) and for the optional artwork runtime setup. The first of these runs without any action from you, so a `powershell.exe` placed next to a downloaded EXE would have run on first start.
   - The Ollama command-line fallback runs only from the per-user install folder (`%LOCALAPPDATA%\Programs\Ollama`). The local HTTP API is still tried first.
   - Browser detection no longer falls back to a `PATH` search. A browser installed somewhere else can still be picked with **Choose browser executable…**.

2. **Source setup**
   - `setup.ps1` reported "Qt failed to load" on Windows PowerShell 5.1 even though Qt had loaded, because the quotes in its last check were dropped. The check now passes there.

3. **Repository**
   - Both GitHub Actions workflows declare `contents: read`.

## Upgrade notes

- If Ollama is installed outside `%LOCALAPPDATA%\Programs\Ollama` and its local API is not running, model download stops with an error instead of calling `ollama.exe` from `PATH`. Start Ollama and try again.
- If a browser was found only through `PATH` before, choose its executable in the browser setup dialog. The choice is not saved, so choose it again each time you open that dialog.

## Verification

- Python suite: 256/256 tests OK, including 5 new tests that put decoy executables in the current folder and on `PATH`. Browser extension suite: 19/19 OK (`node --test`).
- `--smoke-check` passed from source, from the folder build and from the standalone EXE; `scripts/check_docs.py` passed.

Download the Windows standalone EXE or extract the complete ZIP. Close any existing Pawzura instance before updating. [Downloads and setup](SINGLE-EXE.md).
