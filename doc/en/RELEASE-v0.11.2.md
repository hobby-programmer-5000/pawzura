[English](../en/RELEASE-v0.11.2.md) | [한국어](../ko/RELEASE-v0.11.2.md)

# 0.11.2

**Website block lists now close the pages a browser actually opens.**

## Fixes since 0.11.1

1. **A blocked domain also blocks its subdomains**
   - A block rule such as `youtube.com` matched only that exact address. Browsers open `www.youtube.com` after the redirect, so the tab stayed open. `m.youtube.com` was not blocked either.
   - Block rules now also cover subdomains of the listed address: `youtube.com` blocks `www.youtube.com` and `m.youtube.com`. A rule for a subdomain such as `www.youtube.com` does not block `youtube.com` or other subdomains.
   - IP address rules and the allow list are unchanged and still match exact addresses.

2. **The browser switch names both site lists**
   - The per-browser switch read **Apply website allowlist to this browser**, but the block list is also ignored while it is off. It now reads **Apply website allow and block lists to this browser**.
   - To block websites, turn on this switch for your browser, **Website control**, and **Enable focus guardian**, clear **Preview mode**, then click **Save settings**.

## Defaults and compatibility

- Fresh defaults remain unchanged: guardian OFF, preview ON, website control OFF, English UI.
- Saved block lists keep their rules. A rule you saved for a domain now also closes its subdomains.
- The browser extension is unchanged. No new pairing is needed.

Extract the complete ZIP. Close any existing Pawzura instance before updating. [Downloads and setup](SINGLE-EXE.md).
