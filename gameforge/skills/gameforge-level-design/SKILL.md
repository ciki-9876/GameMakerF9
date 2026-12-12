---
name: gameforge-level-design
description: Level design method for gameforge games — teach/practice/twist/test for each mechanic, beat charts with intensity curves, rest beats and a late climax, landmarks and sight lines, checkpoint and failure-cost rules — wired to the existing generators and checks (level_generate, platformer_levels, numbers_sim level pacing). Use when designing, reviewing or ordering levels, rooms, stages or puzzles, or when players get lost, stuck or bored mid-game.
---

# Level design (gameforge-level-design)

Cards: P-TEACH4 (教-练-变-考), P-BEATS (beat chart), T-INTEREST, T-FLOW, T-LEARNING, T-DIFFICULTY, lenses L-EXP-04/05/06.

## In the LEVEL doc (type level; required 概述, 节奏)

1. **Mechanic table** — one row per mechanic: where it is taught, practised, twisted, tested (level/room ids). Never two
   new mechanics taught in the same beat; every mechanic reaches 变.
2. **Beat chart** per level (5–12 beats): 内容 | 强度 1–10 | 新东西 | 情绪 | 地标/引导. Put the intensities in a
   ```data table (e.g. table=beats) so `numbers_sim` kind level_pacing can check trend, jumps, rest beats and the final
   climax (skill gameforge-numbers).
3. **Guidance**: each beat names what pulls the eye (light, colour, opening, enemy facing) and the landmark used to
   re-orient.
4. **Failure cost**: where the player respawns and how long it takes to get back to the attempt (target: seconds).

## Generators and checks you already have

| Genre | Generate | Check |
| --- | --- | --- |
| top-down rooms | `level_generate` (difficulty budget + pacing curve) | QA 关卡 gate: connectivity, exit, spawn distance, rising budget |
| platformer | `platformer_levels` (pacing; every jump simulated) | reachable goal, no softlock, no pixel-perfect jumps, lantern spacing, rising difficulty |
| any | beat table + `numbers_sim` level_pacing | trend / spikes / rest / climax targets |
| card roguelike with a branching map (SYS-MAP, `map` table) | the web game draws each floor from the seed (`web/game/map.js`: rows of 2–4 nodes, fights first, campfires before the boss, elites ramp up the floor) | `map_beats`: 200 seeds — no broken map, two routes with different elite counts, a campfire+shop route, bots' route types; writes the beat chart LVL-FLOOR<N> (`beats` table + pacing sim, kept by QA) and review/map_floor<N>.png |
| puzzle-box (G-PUZZLEBOX) | hand-made | keep a dependency table (lock → key/ability/knowledge) and check every lock is reachable before its key is consumed |

## Review questions

- Is the goal visible from the start of the level? Where would a new player hesitate?
- Does the hardest beat sit near the end, after a rest beat?
- What is new every 2–3 beats?
- Could a checkpoint move closer without removing the challenge?

## Card maps (SYS-MAP)

Turn the map on by adding a ```data table=map key=id block with one row `rules` (rows, min_width, max_width,
no_elite_rows, weights, ramp, gold, start_gold, campfire, shop) to SYS-MAP; fights get `kind` (elite / boss) and `tier`
(1 = first half of the floor, 2 = second half); story rows go in `floors` (title, intro, campfire lines, boss_line) and
`events` (title, text, choices with hp / max_hp / gold / lantern / card / remove and a result line). Change the floor's
rhythm through `weights` and `ramp`, never by hand-placing nodes, then run `map_beats` and read the beat chart: the boss
must be the peak, the row before it a rest, and the middle should rise. PROTO-02's human criterion (no route type over
70%) waits for the playtest; the bots only show that the best route depends on the hero's state.
