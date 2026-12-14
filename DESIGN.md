# DESIGN.md — Pawzura Desktop & Browser Extension Design System Contract

> Pre-commit design contract for Pawzura (Windows Qt 6 desktop companion + Chromium/Firefox browser
> extension options UI). Validated via `design_auditor.py audit-brief DESIGN.md`, `audit-tokens`,
> `audit-resolver`, `check-palette`, `audit-copy`, and `audit-code`.

## 1. Domain & Viewing Context
- **Primary Discipline(s):** Native Desktop Utility (Windows 10/11 PySide6 Qt 6.12) + Cross-Browser Extension Options Web UI (Chromium & Firefox).
- **Audience & Task:** Focus-oriented Windows users who configure app/site allowlists, switch profiles, pair browser extensions, and customize or generate a desktop companion character without losing unsaved work or misconfiguring guardian safety switches.
- **Physical / Device Context:** Desktop monitors (`920x720` default Settings window, `820x640` minimum, `100%–200%` mixed DPI), browser options tab (`820px` reading container down to `390px` narrow side-pane).
- **Locale & Script(s):** `en-US` (default) + `ko-KR` (full bilingual parity, KLREQ `word-break: keep-all`, clear Hangul/Latin baseline alignment).

## 2. Visual Thesis (Specific & Falsifiable — No Generic Adjectives)
- **Material & Tone:** Tactile studio stationery — warm alabaster paper (`#F7F6F2`) in light mode and quiet desk graphite (`#15161C`) in dark mode, structured by 1px hairline rules, calm botanical-plum primary actions (`#5B3E8C` light / `#C9B6F2` dark), and spruce-teal / warm-ochre / brick-red semantic status pills.
- **Reference Lineage:** Windows Fluent 2 compact desktop density (4px/8px grid, clear section cards), GNOME HIG progressive disclosure, GOV.UK form clarity (explicit labels and zero hidden safety toggles), and KRDS Korean readability.
- **Signature Restraint:** Replace every flat vertical scroll-wall with an immediately scannable header (compact live status pill + single-row profile strip) and structured section cards or two-pane studio layouts so Language, Theme, Guardian safety switches, and Character Preview remain reachable without hunting.

## 3. Anti-Slop & Ethical UX Banlist (Explicit Prohibitions)
- No indigo/violet-to-cyan gradients, neon glows, or floating ambient radial blobs.
- No centered marketing hero + 3 symmetric `rounded-2xl shadow-lg` feature cards inside a desktop tool.
- No unmodified `Inter`-only typography or gradient-clipped display headlines.
- No emoji used as functional UI icons.
- No hardcoded raw colors outside W3C DTCG `2025.10` semantic tokens (`pawzura/design_tokens.dtcg.json`).
- No deceptive dark patterns (guardian remains OFF and preview mode ON by default; destructive actions require explicit confirmation with Cancel as default).
- No hollow marketing superlatives in UI copy (all EN/KO strings verified via `design_auditor.py audit-copy`).
- No unstyled default Qt blue hyperlinks (`#0000FF`) on dark surfaces or unstyled checkboxes lacking crisp checkmarks.

## 4. Color Palette, Normative Contrast & CVD Targets (OKLCH / DTCG `2025.10`)
- **Canvas (`semantic.color.surface-canvas`):** Light `#F7F6F2` (`oklch(0.971 0.006 90)`) / Dark `#15161C` (`oklch(0.201 0.011 272)`)
- **Raised Surface (`semantic.color.surface-raised`):** Light `#FFFFFF` (`oklch(1.000 0.000 0)`) / Dark `#1C1E26` (`oklch(0.236 0.014 272)`)
- **Primary Ink (`semantic.color.ink-primary`):** Light `#1C1B18` (`15.93:1` AAA) / Dark `#F1EFEA` (`15.71:1` AAA) — Normative WCAG 2.2 `>= 7.0:1` AAA; Advisory APCA `|Lc| >= 90`
- **Muted Ink (`semantic.color.ink-muted`):** Light `#535049` (`8.04:1` AAA) / Dark `#B7BAC8` (`8.61:1` AAA) — Normative WCAG 2.2 `>= 7.0:1` AAA; Advisory APCA `|Lc| >= 60`
- **Accent (`semantic.color.accent-primary`):** Light `#5B3E8C` with `#FFFFFF` ink (`8.36:1` AAA) / Dark `#C9B6F2` with `#1A1526` ink (`9.72:1` AAA)
- **Status, Border & Link Tokens:** Safe (`#155A4B` on `#E4F3EE` / `#9CE2CE` on `#182B27`), Warn (`#784308` on `#FDF1DC` / `#F4CA86` on `#2D2417`), Danger (`#8E1B22` on `#FCE8E9` / `#F7A8AE` on `#321B1F`), Interactive Control Border (`#7E7A70` light / `#6E748C` dark, `>= 3.1:1` SC 1.4.11), Link (`#3F2866` light / `#C9B6F2` dark, `>= 9.0:1` AAA).
- **Dark Mode & CVD Spec:** Tinted dark surface `L=0.201` (zero `#000000` OLED halation). 4-limb motion editor overlay palette (`#E69F00`, `#009E73`, `#CC79A7`, `#56B4E9`) verified via `check-palette` for protanopia, deuteranopia, and tritanopia separation (`min ΔE_OK >= 0.076`).

## 5. Typography & Script Hierarchy
- **Display / Brand Face:** `Segoe UI Variable Display`, `Segoe UI`, `Malgun Gothic` — tight tracking (`-0.02em`), crisp weight contrast (`700` brand `22px`, `600` section headings `14px`).
- **Body / UI Face:** `Segoe UI`, `Malgun Gothic`, `Pretendard`, `system-ui` — `13px` compact Windows desktop chrome (`15px` extension web UI), `word-break: keep-all; overflow-wrap: break-word` for Korean (KLREQ), line-height `1.5`–`1.65`.
- **Monospace / Data Face:** `Cascadia Mono`, `Consolas`, `ui-monospace` — `font-variant-numeric: tabular-nums` on port numbers, character counters, byte progress, elapsed timers, and CLI commands.
- **Type Scale Ratio:** Compact desktop hierarchy (`12px` caption / `13px` body / `14px` section / `18px` dialog title / `22px` brand) and fluid `clamp()` extension headings, resilient up to `200%` zoom.

## 6. Layout Geometry & Spatial Rhythm
- **Grid System:** Strict `4px`/`8px` spacing scale (`4`, `8`, `12`, `16`, `20`, `24px`); Settings header capped at `<= 124px` (down from `188px`) so primary controls sit above the fold; General tab uses compact grouped cards putting Language & Theme above the fold on `920x720`; ArtworkDialog uses a two-column split (workflow steps left, sticky preview & library rail right) so preview and 3D motion are immediately discoverable.
- **Elevation Strategy:** 1px structural hairline borders + stepped tonal surfaces (`canvas` -> `raised` -> `subtle`/`input`); zero gratuitous drop shadows or nested card-in-card boxitis.
- **Density Mode:** Balanced native Windows desktop utility (comfortable `34px–38px` clickable controls with `>= 8px` spacing).

## 7. Accessibility (WCAG 2.2 / WAI-ARIA APG) & Motion Constraints
- **WebAIM Top-6 Zero-Defect Rule:** Normative contrast on all states/links, meaningful image `alt` (or `alt=""`), explicit `label` / `aria-label` on every input, non-empty accessible names on every link and button, and explicit document language attribute on root HTML.
- **Keyboard & Focus (SC 2.4.11 / 2.4.13):** Visible `2px` focus ring at `>= 3:1` contrast on every Qt control (`:focus`) and web control (`:focus-visible`), `scroll-margin-top`, zero positive `tabindex`.
- **Touch / Pointer Targets (SC 2.5.8 / 2.5.5):** Minimum `>= 24x24px` legal floor, target `>= 34px` desktop / `>= 44px` web primary buttons with `>= 8px` separation.
- **Motion Physics:** Fast subtle transitions (`140ms` CSS hover/focus), `prefers-reduced-motion: reduce` disables transitions in extension UI; Qt companion preview preserves deterministic lightweight timer.

## 8. Voice & Microcopy Rules
- **Tone:** Direct, concrete, active verb-noun labels in both English and Korean; calibrated safety warnings (never auto-enabling destructive monitoring); zero marketing fluff.
- **State Copy:** Explicit status badges and messages for Guardian OFF / Preview ON / Guardian LIVE, Extension Connected / Not Connected, Empty Library, Invalid Rule (with exact line number), and Loading/Progress timing.
