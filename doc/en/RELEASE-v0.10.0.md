[English](../en/RELEASE-v0.10.0.md) | [한국어](../ko/RELEASE-v0.10.0.md)

# 0.10.0

**Streamlined desktop UI/UX, W3C DTCG 2025.10 design tokens, and dialog/idle performance optimizations.**

## Changes

1. **Minimalist desktop layout and progressive disclosure**
   - Replaced the stacked top header and horizontal tab strip in `SettingsDialog` with a left navigation rail (`202px`), live guardian status pill, and compact bottom profile switcher (`...` menu).
   - Simplified the **General** tab into three zero-scroll cards (Focus guardian, Language & display, Companion movement & window layer) with verbose behavior notes tucked into a collapsible disclosure.
   - Focused **Applications** and **Browsers** around live allowlist count badges and editors, moving startup-app discovery, browser settings pages, address rule guides, and manual pairing into collapsible disclosures.
   - Split **Character** into a two-mode studio (**Direct traits** with instant color swatches and **AI description (Qwen)** with collapsible Ollama commands).
   - Reorganized **Creative artwork** into a prompt-first two-tab studio (**1. Generate artwork** above the fold; **2. 2D / 3D motion** in a dedicated tab alongside a sticky live preview rail).

2. **Unified OKLCH design tokens and accessibility**
   - Added W3C DTCG 2025.10 design tokens (`pawzura/design_tokens.dtcg.json`, `pawzura/tokens.resolver.json`, `pawzura/theme.py`) for both desktop Qt dialogs and the Chromium/Firefox extension options pages.
   - Verified WCAG 2.2 AAA text contrast, SC 1.4.11 `>= 3:1` control borders, high-contrast inline links, vector checkmarks (`PawzuraCheckStyle`) reading each window's active theme, and an Okabe-Ito CVD-safe 4-limb palette in `MotionDialog`.

3. **UI and idle runtime optimizations**
   - Memoized token and stylesheet resolution (`@lru_cache`), installed `PawzuraCheckStyle` once per process, skipped redundant stylesheet re-application on child dialogs inheriting the parent theme, and replaced per-widget swatch QSS reparsing with `QPainter`.
   - Reduced offscreen `SettingsDialog` init+show time from `168.25 ms` to `107.05 ms` (`1.57x` faster) and child `ArtworkDialog` open time to `31.74 ms`.
   - Stopped hidden `CharacterPreview` (`25 Hz`) and `SettingsDialog` connection polling (`1 Hz`) timers automatically on `hideEvent()` (`0 Hz` idle wakeups when hidden in tray).

4. **Sandboxed 0.10 UI tour demo**
   - Added `scripts/render_ui_demo.py` (offscreen-only, disposable settings) and English/Korean UI tour clips in `artifacts/demo/` linked from the README.

## Defaults and compatibility

- Fresh defaults remain unchanged: guardian OFF, preview ON, website control OFF, English UI.
- All native close boundaries, browser pairing security checks, and single-instance protections remain unchanged.

Download the Windows standalone EXE or extract the complete ZIP. Close any existing Pawzura instance before updating. [Downloads and setup](SINGLE-EXE.md).
