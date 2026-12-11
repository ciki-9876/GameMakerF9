---
name: gameforge-localize
description: Add or update a language in a gameforge game — export every player-facing text (UI strings, translated data fields such as card and enemy names, .dlg dialogue) to a CSV, write the translations back into the design docs and dialogue scripts, and check coverage, placeholders, missing glyphs in the shipped pixel font and text that grows too wide. Use when the user wants another language (日语、韩语、English…), asks whether the translation is complete, or sees boxes / overflowing text in a translated build.
---

# Localisation (gameforge-localize)

Roadmap item 4.6. The design docs stay the single source of truth; translations live next to the original text.

## Where each kind of text lives

| Text | Source | New language goes in |
| --- | --- | --- |
| UI strings | DATA-STRINGS ```data table=strings``` (`zh`, `en` columns) | a new column `<lang>` (every row) |
| Data fields with a translation | any table field that has a twin `name` → `name_en` | `name_<lang>` right after `name_en` |
| Dialogue | `design/narrative/**/*.dlg` lines and choices | a `@<lang> …` line under the line (after its `@en` line) |
| Settings language name | strings key `lang.<lang>` | the language's own name in every column (日本語) |

The web core picks languages from the strings table columns (settings cycles through them; `?lang=ja` forces one),
`Data.field(row, "name")` reads `name_<lang>`, and compiled dialogue carries `text_<lang>`. No code change is needed
to add a language to a web project. Godot projects: the Loc autoload reads the same tables, but only zh/en have been
run in Godot so far — check a Godot build by screenshot before claiming a third language works there.

## Steps

1. `loc_export project=<p> lang=ja` → `projects/<p>/loc/ja.csv` (id, context, source, en, target, max_px).
   `only_missing=true` lists just what is still untranslated. `max_px` is the width the existing languages need
   (+15%); stay under it or check the screen.
2. Translate: fill `target` in the CSV (a human translator can do this in any spreadsheet), or translate yourself and
   pass `rows=[{id, target}]` straight to `loc_import`. Keep placeholders (`%d`, `%s`, `{name}`) exactly; keep proper
   nouns consistent (write a short term list first for anything with more than ~20 names).
3. `loc_import project=<p> lang=ja` (reads the CSV, or `rows`). Re-importing replaces, never duplicates.
4. `project_build` (exports tables, compiles dialogue, rebuilds the game, runs QA — the 数据引用 gate checks every
   string key has every language).
5. `loc_check project=<p>` → review/LOC_CHECK.md: all translated, placeholders kept, every character in the shipped
   font (the Fusion Pixel zh_hans font covers Chinese, kana, Hangul, Latin and Cyrillic; Thai, Devanagari, Arabic,
   Hebrew and emoji are missing — those languages need another font first), and a list of strings that may be too
   wide.
6. Look at it: `web_screenshot project=<p> query="bot=1&lang=ja"` (and `level=0` without the bot for the menu
   screens). Shorten anything that overflows a button or panel — a shorter translation beats a smaller font.

## Rules

- Never hard-code text in game code; add a strings key (QA already scans for CJK literals).
- Buttons fit about 4 CJK characters or ~8 Latin letters; prefer short verbs (手番終了, not ターン終了).
- `release_check` runs loc_check as one of its items, so an incomplete language blocks a release.
