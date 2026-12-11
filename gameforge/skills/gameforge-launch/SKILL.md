---
name: gameforge-launch
description: Preparing a gameforge game for release — target platform plan (itch.io first, Steam later), store page copy and image sizes, export builds, version numbers and changelog, achievements design, and a release checklist (licenses, font licenses, save migration, localisation, privacy, age-rating questions, no dark patterns). Use when the user wants to publish, make a store page, prepare a demo build, or check whether a game is ready to ship.
---

# Launch (gameforge-launch)

Tools: `store_kit` (store images + copy draft) and `release_check` (the automatic half of the release checklist,
plus the manual list). Localisation has its own skill, gameforge-localize. Cards: L-BIZ-01…08, P-SCOPE, E-DARK.

## Order of work

1. `qa_report` (or `project_build`) until every gate passes.
2. `release_check project=<p> scaffold=true` — writes what is missing and safe to draft: `"version": "0.1.0"` in
   project.json, PATCH_NOTES.md, CREDITS.md (Fusion Pixel font, SIL OFL). Rewrite the drafts with the user.
3. Screenshots of real play: web projects `store_kit project=<p> capture=true` takes 5 with the bot playing; Godot
   projects use `godot_screenshot` first, then `store_kit project=<p>` (or `shots=[...]`, first one = key art).
4. Exports: `web_export` (web) or `godot_export` (Mac/Windows/web; needs the export templates on the Mac).
5. `release_check project=<p>` again → review/RELEASE_CHECK.md: every automatic item with a fix, then the manual
   items for the user (age rating, privacy text, price, real playtests, uploading with their own account).
   Nothing is uploaded by these tools.

## Platform plan (decided 2026-12-09)

1. **itch.io first**: browser build (`web_export` zip, plays on the page) plus Mac/Windows downloads (`godot_export`).
   Free to publish; can start as a private or restricted page for playtests. Uploading needs the user's own account
   (butler later; manual upload for now).
2. **Steam later**: needs the Steamworks fee and the user's account; Mac notarisation needs a paid Apple developer
   certificate. Leave interfaces only; ask the user before anything that costs money.

## Store page assets — store_kit makes all of these; check the official spec at upload time, sizes change

store_kit reduces each screenshot to the game's pixel grid, enlarges by whole numbers only and crops the middle, and
writes the title in the pixel font: nothing is smooth-scaled. The capsules are placeholders composed from gameplay;
a launch-quality capsule needs a drawn key visual (character + logo) — say so to the user. STORE_PAGE.md takes the
one-liner, features (from the VISION pillars), content amount, audience and tags from the design docs.

Sizes below were checked on 2026-12-10 (Steamworks store/library asset pages, itch.io page-image guide).

| Platform | Asset | Size seen 2026-12 (verify) |
| --- | --- | --- |
| itch.io | cover image | 630×500 recommended (store_kit also writes 1260×1000) |
| itch.io | screenshots | 3–5, 16:9, show play not menus (store_kit: 1280×720) |
| Steam | header capsule | 920×430 |
| Steam | small capsule | 462×174 |
| Steam | main capsule | 1232×706 |
| Steam | vertical capsule | 748×896 |
| Steam | page background (optional) | 1438×810 |
| Steam | screenshots | at least 5, 1920×1080 or larger, 16:9 |
| Steam | library capsule / header / hero / logo | 600×900 / 920×430 / 3840×1240 (no text) / 1280 wide or 720 tall, transparent |

Pixel art: render at integer scale (2×/3×/4×), never smooth-scale. Screenshots via `web_screenshot` /
`godot_screenshot` with `bot=true` to catch action. Short description = VISION 一句话 rewritten for players; the first
screenshot must pass L-BIZ-05 (understandable without text).

## Versions and changelog

Semantic-ish version in project.json (`version`), one line per player-visible change in CHANGELOG (design_changelog
covers design docs; write a separate player-facing PATCH_NOTES.md).

## Release checklist (release_check automates the ones it can)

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
