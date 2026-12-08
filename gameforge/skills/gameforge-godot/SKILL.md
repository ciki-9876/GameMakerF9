---
name: gameforge-godot
description: Build and run the game in Godot 4.7 with the gameforge framework — create the project from the template, import rendered assets, add data-driven enemies/rooms/dialogue, run headless to catch script errors, run unit tests and playtest bots, take screenshots. Use when writing gameplay code, wiring assets into the game, or verifying the game runs.
---

# Godot framework (gameforge)

Tools (MCP `gameforge` or `gameforge/forge.sh <tool> key=value`):
`godot_new` (copy/update framework; keeps data/ unless overwrite_data) → `godot_import` (assets → godot/assets + headless
import) → `godot_run frames=600` (headless, returns script errors) → `godot_test` (unit tests + playtest bots) →
`godot_screenshot` (opens a window briefly, PNG frames into review/godot_frames; `room=`, `bot`, `coins=`, `talk=`, and
`extra="title|pause|settings|altar shards=N upgrades=edge:1 lang=en"` jump straight to a screen for review).
Godot binary: `~/Downloads/Godot.app/Contents/MacOS/Godot` (override with GODOT_BIN).

## Architecture (res://)
- `core/` autoloads: **Events** (signal bus: damage_dealt, actor_died, pickup_collected, dialogue_requested, room_cleared,
  player_stats_changed, game_over, victory, log_event), **Data** (loads `data/*.json`; `{"rows":[{id..}]}` becomes a dict by id),
  **Save** (user:// JSON slots), **Audio** (`play("hit")` → assets/sfx/hit.wav; Music/SFX buses), **Settings** (volumes, shake,
  fullscreen, lang; `set_value`, signal `changed`), **Loc** (Godot translations from data/strings.json → use `tr("menu.start")`;
  `Loc.field(row, "name")` for name/name_en columns), **Meta** (shards, upgrade levels, `end_run`, `buy`, `apply(cfg)`),
  **Game** (run state, items, `player_cfg()` = player row + Meta upgrades + items, input map, seeded rng,
  `spawn_vfx(name,pos,parent,rot)`, `change_scene`), **Feel** (hit-stop, trauma shake, room-clear slow-mo from data/feel.json;
  listens to the event bus — `Feel.event("kill")` for custom moments). Order matters (later ones use earlier ones).
- Components: `Health`, `Hitbox`/`Hurtbox` (team "player"/"enemy", continuous = contact damage), `Actor`
  (CharacterBody2D + directional AnimatedSprite2D from an asset folder; anim names `<anim>_<dir>`; string state machine:
  define `_state_<name>(delta)` and optional `_enter_<name>()`).
- `entities/`: Player (twin-stick, roll i-frames, `bot_input` hook), Enemy (`ai`: melee | hopper | flyer, all numbers from
  data/enemies.json), Pickup, Chest, NPC (opens a dialogue).
- `world/room.gd`: builds a room from a text layout (legend in the file header; enemy letters mapped per room in data/rooms.json).
- `ui/`: HUD, dialogue runner (graph JSON with choices, flags `set`/`if`), `Menu` (`Menu.new().setup(title_key, entries, width)`;
  entries are buttons `{"key","do"}` or settings rows `{"key","setting","kind": level|toggle|choice}`), meta_screen (altar).
  Theme = `assets/ember_ui/ember_ui_theme.tres` (CJK pixel font). Flow: `scenes/title.tscn` (main scene) → `scenes/main.tscn`
  (run; Esc = pause) → death/victory pays shards → altar → new run.
- `tests/`: `runner.tscn`; `test_*.gd` unit tests (`func test_x(t)`, `t.ok/t.eq`), `bot_*.gd` playtest bots (`run(main)`).

## Rules
- Gameplay numbers live in data/, never hard-coded: change tables (design tools write them), not scripts.
- New entity → extend Actor, call `setup_visual("<asset>")`, add states. New enemy type → a row in enemies.json + maybe a new `ai` branch.
- Every change: `godot_run` must report 0 errors and `godot_test` must pass (bot must win the run without getting stuck).
- Pixel-perfect: 320×180 viewport, integer scaling, nearest filter, snap to pixel (already in project.godot).
- UI text: never write literal (Chinese) strings in scripts — add a row to the DATA-STRINGS doc and use `tr("key")`; QA scans
  for unknown keys and hard-coded CJK text. Item/upgrade names: add `name_en`/`desc_en` columns.
- Actor sprites carry `core/flash.gdshader` (hit flash); don't fight it with `modulate` brightness.
- Tests reset Meta to a "test_meta" slot and Feel restores the previous time scale, so bot results stay comparable.
