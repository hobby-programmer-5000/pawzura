[English](../en/RELEASE-v0.9.0.md) | [한국어](../ko/RELEASE-v0.9.0.md)

# 0.9.0

**Non-intrusive behind-windows walking (cursor pass-through), lifecycle hardening, and guardian hot-path optimization.**

## Key Changes

1. **Walk Behind Windows Without Blocking the Cursor (Default ON)**
   - Added a 64-bit-safe Win32 window-layer helper (`pawzura.windows.set_pet_window_layer`) that toggles `WS_EX_TRANSPARENT` + `WS_EX_NOACTIVATE` via `SetWindowLongPtrW` and updates Z-order via `SetWindowPos(HWND_BOTTOM / HWND_TOPMOST / HWND_NOTOPMOST, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_FRAMECHANGED)` without calling Qt's `setWindowFlag()` (avoiding window hide/recreation flicker).
   - While walking above the taskbar (unpinned, no active bite), the companion moves strictly behind open application windows (`HWND_BOTTOM`) and passes all mouse hover/click events through (`WS_EX_TRANSPARENT`) so it never interferes with work or cursor clicks.
   - During focus-guardian or preview bite animations, the companion rises briefly (`HWND_TOPMOST`, non-activating) so the jump and crack effect stay visible without stealing foreground focus, then returns behind windows immediately on completion, cancellation, screen change, or `UngrabMouse`.
   - Added the bilingual setting `walk_behind_windows` (default `True`, with legacy migration and strict boolean validation) in **General** settings and an immediate 1-click toggle in the system tray menu (**Turn behind-windows walking off/on**). Pinned companions and interactive mode retain click reactions, drag-to-pin, double-click, and right-click access.

2. **Lifecycle & Correctness Hardening**
   - `Companion.shutdown()` now calls `Pet.dispose()` so overlay timers, crack/tab-marker windows, and screen-geometry signals are released cleanly on exit.
   - `Pet.tick()` skips work immediately when hidden and idle (`action is None and not isVisible()`) and skips redundant `move()` calls when coordinates have not changed.
   - `Pet.cancel_bite(recover=False)` now restores `walk_direction`; `Pet.reset_pointer()` re-synchronizes the native window layer when pointer gestures end; `Pet.enterEvent()` ignores stray hover events in `"behind"` mode.
   - `Bridge._policy_snapshot()` unconditionally rejects missing or non-string browser names with `ValueError("Unknown browser")` before mutating `peers`, `policy`, or `tickets`.

3. **Guardian Hot-Path Optimization (Verified Interleaved A/B with Exact SHA-256 Parity)**
   - Cached normalized app names and alias-expanded allowlist sets in `pawzura/policy.py` (`allowed_app` batch: **7.32×** E2E interleaved speedup, CI95 `[6.65×, 9.25×]`).
   - Compiled and indexed URL rules by `(scheme, host, port)` with lazy path/query evaluation and cached URL splitting in `pawzura/policy.py` (`allowed_url` batch: **6.75×** E2E speedup, CI95 `[6.09×, 11.05×]`).
   - Replaced per-poll `copy.deepcopy`/`json.dumps` and linear ticket scans in `pawzura/bridge.py` with a lightweight structural policy key and $O(1)$ ticket lookup (`bridge.evaluate` batch: **6.61×** E2E speedup, CI95 `[5.35×, 7.82×]`).
   - Hidden-idle `Pet.tick()` achieves **2.74×** E2E (**4.68×** single-process) speedup while walking `Pet.tick()` maintains non-regression (**1.09×** E2E, CI95 `[0.99×, 1.25×]`), with bit-exact SHA-256 parity across all `draw_character` variants.

4. **Verification**
   - Python suite: **251/251 tests OK** (including live Windows 11 Win32 Z-order, `WindowFromPoint` click-through, natural bite completion with owned `Crack` overlay, and `GetForegroundWindow` focus-preservation checks).
   - Browser extension suite: **19/19 tests OK** (`node --test`).
   - Static/AST security gates, resource-leak scan (0 findings), offscreen `--smoke-check`, and `scripts/check_docs.py` all passed.

Download the Windows standalone EXE or extract the complete ZIP. Close any existing Pawzura instance before updating. [Downloads and setup](SINGLE-EXE.md).
