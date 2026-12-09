---
name: gameforge-launch
description: Preparing a gameforge game for release — target platform plan (itch.io first, Steam later), store page copy and image sizes, export builds, version numbers and changelog, achievements design, and a release checklist (licenses, font licenses, save migration, localisation, privacy, age-rating questions, no dark patterns). Use when the user wants to publish, make a store page, prepare a demo build, or check whether a game is ready to ship.
---

# Launch (gameforge-launch)

Phase 5 of docs/LAUNCH_ROADMAP.md will add store_kit and release_check tools and a QA 上线 gate; this skill is the
method and the checklist until then. Cards: L-BIZ-01…08, P-SCOPE, E-DARK.

## Platform plan (decided 2026-12-09)

1. **itch.io first**: browser build (`web_export` zip, plays on the page) plus Mac/Windows downloads (`godot_export`).
   Free to publish; can start as a private or restricted page for playtests. Uploading needs the user's own account
   (butler later; manual upload for now).
2. **Steam later**: needs the Steamworks fee and the user's account; Mac notarisation needs a paid Apple developer
   certificate. Leave interfaces only; ask the user before anything that costs money.

## Store page assets — check the official spec at upload time, sizes change

| Platform | Asset | Size seen 2026-12 (verify) |
| --- | --- | --- |
| itch.io | cover image | 630×500 recommended (same ratio; 2× for crisp pixel art) |
| itch.io | screenshots | 3–5, 16:9, show play not menus |
| Steam | header capsule | 920×430 |
| Steam | small capsule | 462×174 |
| Steam | main capsule | per current Steamworks template (guides disagree: 1232×706 vs 1438×810) |
| Steam | library capsule | 600×900 |

Pixel art: render at integer scale (2×/3×/4×), never smooth-scale. Screenshots via `web_screenshot` /
`godot_screenshot` with `bot=true` to catch action. Short description = VISION 一句话 rewritten for players; the first
screenshot must pass L-BIZ-05 (understandable without text).

## Versions and changelog

Semantic-ish version in project.json (`version`), one line per player-visible change in CHANGELOG (design_changelog
covers design docs; write a separate player-facing PATCH_NOTES.md).

## Release checklist (manual until release_check exists)

- [ ] QA 全部通过 (including 设计审查) on the exact build being shipped; exported build launched once on each platform.
- [ ] Licenses: every third-party asset and font listed with its license (Fusion Pixel font: SIL OFL — include the
      license text); no assets of unknown origin.
- [ ] Saves: version field in save files; loading an older save works or is cleanly reset with a message.
- [ ] Settings: volume, shake/flash off, fullscreen, language; key info not colour-only.
- [ ] Localisation: every UI string in DATA-STRINGS for each shipped language; no missing glyphs.
- [ ] Privacy: if any data is recorded, say what and where (local only by default); no tracking in the web build.
- [ ] Monetisation: no dark patterns (design_review ethics rules); price matches content length (L-BIZ-07).
- [ ] Age rating questionnaire answers drafted (violence, language, purchases); Steam and console use IARC-style forms.
- [ ] Store page: one-line pitch, 3–5 screenshots, cover in the right size, tags, system requirements, contact.
