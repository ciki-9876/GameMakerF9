---
name: gameforge-design
description: Write and manage game design docs (vision, core loop, systems, content tables, narrative, levels, balance, tech) as Markdown with front matter and data tables that export straight into the game, plus branching dialogue in the .dlg script language. Use when designing systems or story, editing enemy/player/room numbers, writing NPC dialogue, or checking the design doc set.
---

# Design docs and narrative (gameforge)

Docs live in `projects/<p>/design/**.md`. They are the single source of truth: game data is exported from them, never edited by hand in godot/data.

Tools: `design_init` (scaffold the doc set from templates) → edit docs → `design_lint` (must be 8/8) → `design_export`
(every ```data block → godot/data/<table>.json) → `design_index` (INDEX.md: docs by type/status, link graph, tables, TODOs)
→ `design_changelog` (snapshot + what changed). Dialogue: `story_compile` (.dlg → godot/data/dialogue/<id>.json + lint + mermaid graph).

## Doc format
```
---
id: SYS-COMBAT            # unique; other docs link with [[SYS-COMBAT]]
type: system              # vision|loop|system|content|narrative|level|balance|tech|note
title: 战斗系统
status: draft             # draft|review|approved
links: [DATA-ENEMIES]
refs: [Enter the Gungeon, Hades]   # benchmark games this doc is measured against
---
```
Required sections per type are in `forge/design.py` REQUIRED (e.g. system: 概述/目标/规则/参数/验收). Every doc must be linked from at least one other doc. No TODO/待定 left at review.

Data blocks: a fenced block with info string `data table=<name>` (JSON list or CSV; `mode=raw` for free-form JSON like rooms). Rows need an `id`.

## Edits from the studio
- The user can edit ```data tables in the studio's doc reader; the studio rewrites only that block (same JSON/CSV format) and re-exports. Don't reformat data blocks by hand: keep one JSON row per line so their edits diff cleanly.
- Annotations arrive as a message "请按批注修改设计文稿 <ID>（<path>）" with numbered 原文 / 修改要求 pairs. Change only the quoted passages (find them by text), keep everything else, run design_lint, and say what changed per annotation.

## .dlg dialogue
```
=== keeper_intro
Old Keeper: The crypt wakes again.
<<set met_keeper=true>>
<<if quest_ember>>
Old Keeper: Back already?
<<endif>>
-> I will help. [set quest_ember=true]
    Old Keeper: Clear the rooms.
    <<end>>
-> Not yet. [if refused_once]
    <<jump wait>>
== wait
Old Keeper: Then I will wait.
<<end>>
```
Lint: every node reachable, at least one ending, no dead ends, lines ≤ 90 chars (dialogue box), every flag used in an `if` is set somewhere.

## Quality bar
System docs follow Hades / Enter the Gungeon style: one clear player verb per system, explicit numbers in tables, an acceptance section the QA tools can check. Narrative: short lines, each NPC with a want, choices that change a flag the game reads.
