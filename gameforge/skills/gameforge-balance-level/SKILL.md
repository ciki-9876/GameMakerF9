---
name: gameforge-balance-level
description: Generate rooms/levels by difficulty budget and pacing curve, check them (connectivity, exit reachable, spawn distance, rising difficulty), and run the Monte Carlo balance model (time-to-kill, damage per room, win rate for novice/average/expert players) with suggested number changes. Use when building levels, tuning enemy/player numbers, or asking whether the game is too hard or too easy.
---

# Levels and balance (gameforge)

## level_generate
`forge.sh level_generate project=<p> pacing='[1,4,4,5,8]' seed=7`
- Hand-made intro rooms (entrance, hall) + procedural rooms whose enemy mix fits the budget at each pacing step + a boss arena last.
- Enemy cost: `COST` in forge/level.py (slime 1, bat 1, skeleton 2, brute 6); layout letters in `LETTER`.
- Writes the LEVEL-ROOMS design doc (data block `rooms`, raw) and review/level_rooms.png. Then `design_export` to update the game.
- Checks: all floor connected, exit reachable, enemies ≥ 5 cells from the spawn, row widths equal, budget never drops by more than 1.

## balance_sim
`forge.sh balance_sim project=<p> n=2000`
- Reads player, enemies and rooms tables from the design docs. Simulates each enemy fight and whole runs with three skill
  profiles (reaction time, dodge rate, hit accuracy).
- Targets (forge/balance.py TARGETS): contact enemy TTK 0.6–2 s, melee 1–3 s, boss 3–12 s; first-run win rate novice 5–40 %,
  average 60–90 %, expert 95–100 % (roguelite norm, benchmarks Enter the Gungeon / Hades / Vampire Survivors).
- Writes BAL-CURVES doc + review/balance.png, and `suggestions` (which number to move and which way).

For numbers outside this top-down model (XP curves, economy, gacha, loot, stat combat, pacing for any genre) use the
gameforge-numbers skill and its numbers_* tools.

## Loop
Change numbers in the design docs (DATA-ENEMIES / DATA-PLAYER) → `balance_sim` until 7/7 → `level_generate` if budgets moved
→ `design_export` → `godot_test` (the playtest bot must still win). Never tune numbers in godot/data directly.
