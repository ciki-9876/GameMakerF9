---
name: gameforge-platformer
description: Side-view platformer work in gameforge — Celeste-style integer-pixel movement tuned against Celeste bands (movement_check), level generation by pacing with every jump simulated (platformer_levels: reachable goal, no softlocks, collectable fireflies, no pixel-perfect jumps, checkpoint spacing, rising difficulty), side-view characters, the side kit (autotile terrain, parallax, decor, lanterns, shrine), and the route-following playtest bot. Use when making, tuning or debugging a platformer level, jump feel or side-view asset.
---

# Platformer genre pack

- **Numbers**: `design/content/data-player.md` (speed = run speed, gravity, jump_speed, var_jump_time, coyote_time,
  jump_buffer, corner_correction, body 10×18…). Run `movement_check` after any change: it writes BAL-MOVEMENT and must
  stay 12/12 inside the Celeste-derived bands. Level limits (max step / gap) come from these numbers.
- **Levels**: `platformer_levels project=<p> levels=[...]` (or `project.json` "levels" through `project_build`).
  Legend: `#` ground, `=` one-way, `^` spikes, `o` firefly, `P` start, `C` lantern checkpoint, `G` shrine, letters in
  `legend` = enemy ids (`w` slime walker, `f` bat flyer) or NPC dicts. Writes the LEVEL-PLATFORM doc, `godot/data/routes.json`
  (next move from every standable column, for the bot) and `movement.json` (engine parity test). The planner then
  replays the bot closed-loop from the start and every lantern (it really stands ±1 px off centre with leftover
  sub-pixels); a move that fails from there is banned and the policy re-planned, and the level check fails if the
  replay still cannot reach the shrine. `check_only=true`
  re-checks hand-edited layouts in the doc. Preview: `review/level_platform.png`.
- **Determinism contract**: `forge/platformer.py`, `world/pixel_body.gd` and the web pack's `game/sim.js` must stay op-for-op identical (same order,
  `>>4`, round half away from zero, move_toward, fixed 1/60 s). `tests/test_movement.gd` fails if they drift.
- **Art**: side-view characters = char recipes with `"view": "side"` (2 dirs e/w; anims idle, run, jump, fall, land, hurt,
  death; `"scarf": true`; the game plays `land_<dir>` for 0.2 s after touching down unless already running). Front-facing enemies (bat) use `"dirs": 1`; critter falls back to `<anim>_s`.
  `side_kit.render_kit(out, theme)` + `render_props` (firefly, lantern, shrine). Themes (project.json `side_theme`,
  kit re-rendered by project_build): meadow (rolling hills, round trees, pollen), ruins (pillars and arches, brick
  ground, leaves), storm (sea cliffs, lighthouse, slate, rain), snow (snow-capped peaks, snowy pines, packed ice, snow),
  desert (mesas, cacti, sandstone bands, dust), cavern (rock ceiling with stalactites, crystals, no sky, motes). Each
  has its own landform, skyline, ground texture, two props and weather; `scene_themes` returns them and draws the
  side-by-side board with the distinctness check. A new theme must pass that check against the others.
- **Bot**: `tests/bot_platformer.gd` (web: `game/bot.js` + `tests/bot_platformer.mjs`) replays the planned route and looks ahead against predicted enemy paths (wait,
  dodge or stomp). Reports deaths, hits, fireflies, stomps, waits; fails on timeout or >10 deaths in a level.
