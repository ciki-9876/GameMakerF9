---
name: gameforge-web
description: Build, test and ship a gameforge game that runs directly in the browser (plain Canvas + ES modules, no build step, no npm) — assemble the web build from the shared core, a genre pack and the project's own code/, write Node unit tests and playtest bots, run it in a headless browser to catch errors, take screenshots and export a zip. Use when the project's platform is web, when the user wants a game playable in a browser, or when writing gameplay code for a web project.
---

# Web platform (gameforge)

A project is a web project when `project.json` has `"platform": "web"` (set by `project_new platform=web`, the panel's
"运行平台 → 网页" picker, or `/api/forge` / `/api/create` with `platform`). Genres with a web pack: `platformer`, `custom`
(free creation). Top-down stays Godot-only for now.

Tools (MCP `gameforge` or `gameforge/forge.sh <tool> key=value`):
- `web_new project=` assemble `projects/<p>/web/` = `templates/web_forge` (core) + `templates/genres/<genre>/web` +
  `projects/<p>/code/` (laid last, so the project's own files win). Converts Godot SpriteFrames to `assets/index.json`
  and copies `godot/data/*.json` into `web/data/`. `project_build steps=["web"]` (or `godot`) calls it for web projects.
- `web_test project=` run `node tests/run.mjs`: every `tests/test_*.mjs` export `test_*` (arg `t`: `t.ok(cond, msg)`,
  `t.eq(a, b, msg)`) and every `tests/bot_*.mjs` `run()` → `{unit, bots}`.
- `web_run project= seconds=8` open `index.html?check=S&bot=1` in headless Edge/Chrome, simulate S seconds instantly,
  return `{error_count, errors, frames, scene}`. Set `GAMEFORGE_BROWSER` to pick a browser binary.
- `web_screenshot project= at=[2,6] query="bot=1" name=` PNGs at 640×360 into `review/shots/`.
- `web_export project=` `export/<p>_web.zip` (no tests) — upload to itch.io as an HTML game or any static host.
- QA (`qa_report`) uses `web_run` for the engine gate and `web_test` for the tests gate on web projects.

## Rules
- Never edit `web/` by hand: it is rebuilt. Put the game's files in `projects/<p>/code/` with the same paths
  (`code/game/boot.js` replaces the starter, more modules in `code/game/*.js`, tests in `code/tests/*.mjs`).
- `boot.js` exports `async boot(engine)` and calls `engine.go(scene)`. A scene is a plain object: `enter()`,
  `tick()` (one 1/60 s step of game logic: no clock, no DOM, runs in Node), `draw(ctx)` (drawing only), `leave()`.
- Shared core (from `game/`, import `../core/...`): `engine.js` (`Engine.go/stop/shake/flash`, `W=320 H=180`, `clamp`,
  `lerp`, `moveToward`, `roundAway`, `rectsHit`, `rng(seed)`), `input.js` (`Input.held/pressed/axis`; actions
  `move_*`, `jump`, `action`, `interact`, `pause`, `ui_*`; `Input.bot` lets a bot drive), `data.js` (`Data.table/row/rows`,
  `tr(key, ...args)`, `Save`), `assets.js` (`new Sprite(name, anim)`, `Fx`), `audio.js` (`Audio.play`, `Audio.music`),
  `ui.js` (`text`, nine-slice `panel`, `icon`, `Menu`, `DialogueBox`), `scenes.js` (`TitleScene`, `pauseMenu`,
  `settingsMenu`).
- All on-screen text goes through `tr()` with keys in the strings table (QA scans `web/**/*.js` for hard-coded CJK).
- Draw text only with `ui.text()` (10px pixel font, stamped on whole pixels). Never call `fillText`/`strokeText` or set `ctx.font` in game code, and never draw text under a fractional transform: zoom anything with text by whole numbers only (`scale(2)`, not `scale(1.5)`) and round translates. `web_run` reports each violation with its source line ("blurry text: …") and the QA data gate flags direct `fillText`/`.font =`; fix the layout, don't hide it.
- URL switches for testing: `?bot=1`, `?level=N`, `?shot=S`, `?check=S`, `?mute=1`, `?lang=en`.
- Playtest telemetry: call `Engine.log(type, data)` at moments worth counting — at least `stage_start {stage, id}`,
  `stage_end {stage, won}`, `death {stage, x?, y?}`, `run_end {won, stage}` (more in gameforge-playtest). It is a no-op
  unless the build is a `playtest_kit` kit, so it is safe in Node tests. Cards bots: `?bot=random` plays randomly.
- Platformer web pack = exact port of the Godot integer-pixel physics (`game/sim.js` PixelBody), so routes planned by
  `platformer_levels` replay identically in Godot, in Node and in the browser.

## Experiments (skill gameforge-experiment)
- Keep logic away from drawing and take all randomness from `rng(seed)`, so a whole game can be replayed in Node.
- `code/tests/sim_<name>.mjs` exports `run(config, seed)` → flat numbers / 0-1 flags of ONE bot-played game
  (`{won: 1, turns: 7}`); same seed, same result. `tests/run.mjs` ignores `sim_*` files; `experiment_run` drives them
  (many seeds, arms as data patches, parallel, 95% intervals). Packs ship `sim_duel.mjs` (cards) and
  `sim_platformer.mjs` (platformer).

## In the panel
The studio serves `/play/<p>/` from `projects/<p>/web/`; the project page's 试玩 tab embeds it (play yourself, watch the
route bot, start at a level, new window, fullscreen).
