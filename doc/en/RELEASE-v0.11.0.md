[English](../en/RELEASE-v0.11.0.md) | [한국어](../ko/RELEASE-v0.11.0.md)

# 0.11.0

**Guard mode system (blacklist / whitelist / mixed), Slimjet browser support, and re-rendered demo videos.**

## Changes since 0.10.0

1. **Three guard modes**
   - Added a **Guard mode** selector to the **General** tab with three options:
     - **Blacklist** (safest): only listed apps/sites are blocked; everything else stays open.
     - **Whitelist**: only listed apps/sites are allowed; everything else is blocked. This matches the 0.10.0 behavior.
     - **Mixed** (strictest): block list is always blocked, allow list is always allowed, everything unlisted is also blocked.
   - `policy.py` decision engine (`should_allow_app`, `should_allow_url`) evaluates the active mode, with `config.py` persistence and `ui.py` dynamic visibility of blocked-apps and blocked-sites editors per mode.
   - 61 new test assertions in `test_policy.py` cover all three modes for both apps and URLs.
   - New guard mode documentation: `doc/en/GUARD-MODES.md` and `doc/ko/GUARD-MODES.md`.

2. **Slimjet browser support**
   - Added Slimjet to the browser selector in Chromium and Firefox extension options pages.
   - Bridge and browser setup updated to handle Slimjet connections.
   - Browser setup docs (`BROWSERS.md`) and README browser lists updated to include Slimjet.

3. **Bug fix: art_client HTTP pull**
   - `art_client.py` no longer crashes when the server returns a partial or malformed HTTP response during an artwork pull.

4. **Re-rendered demo videos**
   - **UI tour** expanded from 6 scenes (16 s) to 9 scenes (20 s), now showing blacklist mode selection, blocked-apps list, and blocked-sites card.
   - **Interaction demo** captions updated to reference guard mode rules instead of generic allowlist language.
   - All 8 demo files (MP4 + GIF × English/Korean) regenerated.

5. **README updates**
   - Description links to the new guard mode documentation page.
   - Warning text updated for allow/block terminology.
   - Demo captions updated to 0.11.

## Defaults and compatibility

- Fresh defaults remain unchanged: guardian OFF, preview ON, website control OFF, English UI.
- The default guard mode is **whitelist**, matching the 0.10.0 single-allowlist behavior. Existing settings that have no `guard_mode` key continue to work as whitelist.
- All native close boundaries, browser pairing security checks, and single-instance protections remain unchanged.

Download the Windows standalone EXE or extract the complete ZIP. Close any existing Pawzura instance before updating. [Downloads and setup](SINGLE-EXE.md).
