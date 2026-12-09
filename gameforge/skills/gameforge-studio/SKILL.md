---
name: gameforge-studio
description: Start or rebuild a whole game with the gameforge studio pipeline — pick a genre pack (top-down action roguelite or Celeste-style side-view platformer), scaffold design docs, asset recipes and the Godot project from a one-line brief, then build every asset, level and test in one command and get an 8-gate QA report. Use when the user wants a new game, a new genre, a full rebuild, or "make the whole thing".
---

# gameforge studio (whole-project pipeline)

Tools (MCP `gameforge` or `gameforge/forge.sh <tool> key=value`):

1. `project_new project=<snake_id> title=<中文名> title_en=<English> genre=topdown|platformer|custom brief="<一句话>" tagline= tagline_en= platform=godot|web`
   `platform=web` makes a browser game (platformer and custom only; see gameforge-web) instead of a Godot project.
   Writes `projects/<p>/project.json` (genre, platform, style, ui_kit, side_kit/env_kit, music map), the genre's design doc set
   with title/brief filled in, and the asset recipes in `specs/`. Never overwrites existing files.
2. `project_concept project=<p>` gives it its own look first (offline keyword rules on the brief): side_theme
   meadow|ruins|storm|snow|desert|cavern, hero/NPC silhouette and colours, music key/mode/tempo, level names.
   Then edit what makes this game its own: `design/narrative/*` and `dialogue/*.dlg` (story), `design/content/*` (numbers),
   `specs/char/*.json` (look), `project.json` → `"levels"` (platformer level specs: name, title, title_en, seed,
   pacing per section 0–8, `intro` dialogue id, `npc {sprite, dialogue}` on the starting ledge).
3. `project_build project=<p>` = assets (chars, props, VFX, UI kit, side/env kit, SFX from `specs/sfx.json`, music) →
   levels (platformer: `movement_check` + `platformer_levels`) → design (story_compile, design_export, index, lint) →
   godot (godot_new with the genre pack, godot_import; for a web project: web_new, the browser build) → qa. `steps=["assets"]` etc. to run a part. Look at
   `review/assets_board.png` and the level preview before calling art done.
4. `qa_report` must pass every gate (9 gates, including 设计审查); then `godot_screenshot` (web: `web_screenshot`) (`bot=true` lets the playtest bot play; `room=0` shows a level start).

Genre packs live in `templates/genres/<genre>/` (genre.json with the base-template files it excludes, files/ overlay,
design/ and specs/ templates). Shared code stays in `templates/godot_forge`; a genre adds files, never edits shared ones
in place. Both demos: `projects/ember_crypt` (top-down), `projects/firefly_trail` (platformer).
Gaps that need paid services stay behind `cloud_generate` (see gameforge-3d-styles).

Web panel: `gameforge/studio/start.sh` → http://localhost:8790 (studio/server.py + studio/web). POST /api/forge runs
project_new → project_concept → a Claude Code concept pass (when signed in) → the build, streaming every step.

Free creation (`genre=custom`, no template): `project_new genre=custom` gives the shared core, a starter scene
(`scenes/main.gd`: a hero block that moves), a blank design set (vision, loop, tech, UI, strings) and a task board
`design/plan/plan-tasks.md` (```data table=tasks``` rows id/area/title/status todo|doing|done, shown live in the panel).
The game's own code goes in `projects/<p>/code/` (same paths as godot/, laid last by godot_new on every build; never edit
godot/ directly); tests in `code/tests/test_*.gd`. QA marks gates with nothing to check (no rooms, no enemies, no .dlg)
as skipped ("免检") instead of failing. Panel: home "自由创作" → POST /api/create; the project page becomes a workbench
(task board, chat with the dev-partner prompt PRO_PROMPT, gallery of every image the agent mentions).
