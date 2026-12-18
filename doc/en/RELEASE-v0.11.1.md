[English](../en/RELEASE-v0.11.1.md) | [한국어](../ko/RELEASE-v0.11.1.md)

# 0.11.1

**Security and reliability fixes for blacklist mode, the browser bridge, saved settings and model preparation.**

## Fixes since 0.11.0

1. **Blacklist rules no longer miss equivalent addresses**
   - A blocked site stayed open when its address had a trailing dot (`https://example.com./`), a user name (`https://user@example.com/`) or a lone `%`. A blocked section such as `example.com/section` stayed open when its path contained an encoded slash (`%2F`).
   - Block rules now match these forms. Allow rules are unchanged and still close addresses they cannot read.

2. **The browser bridge rejects requests when the saved connection code is damaged**
   - A settings file with an empty connection code let the bridge accept requests that carried no code. A missing, short or non-text code is now replaced with a new one when the settings load. Pair the browser extension again after this happens.
   - A saved bridge port that is not a whole number from 1024 to 65535 is replaced with the default port 47831, the range the extension accepts. Before, a text or out-of-range port stopped the app from starting.

3. **Saved guardian switches must be explicit**
   - A hand-edited or damaged settings file with a text value such as `"guard_enabled": "false"` could start the guardian while it read as off. The guardian and website control now turn on only for `true`, and preview turns off only for `false`.

4. **Failed Ollama model downloads are reported**
   - When Ollama reported an error during **Prepare runtime and selected models**, or the download ended early, the app still showed the model as ready. It now shows the download error and asks you to run preparation again.

5. **Accurate version reports**
   - The smoke check and build information report the Qt version actually loaded instead of a fixed value.
   - A test that timed 400 cached stylesheet calls against a 1 ms budget failed on a busy machine. It now counts cache hits instead.

## Defaults and compatibility

- Fresh defaults remain unchanged: guardian OFF, preview ON, website control OFF, English UI.
- Valid settings files load exactly as before. Only damaged values listed above are replaced.

Download the Windows standalone EXE or extract the complete ZIP. Close any existing Pawzura instance before updating. [Downloads and setup](SINGLE-EXE.md).
