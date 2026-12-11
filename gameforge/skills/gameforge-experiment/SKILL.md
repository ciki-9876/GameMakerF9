---
name: gameforge-experiment
description: Game experiments and project invariants for gameforge web projects — answer a design question ("does the lantern rule help?", "does the swordsman beat the archer?", "is burning cards a real choice?") by playing the real game logic with bots over many seeded games, with 95% intervals, paired comparisons and a snapshot id (experiment_run, experiment_list, experiment_compare); then register the accepted conclusion as an invariant that QA keeps checking (invariant_add, invariant_check, the 测试与试玩 gate). Use when the user asks to verify, test or prove a balance or design claim, before and after changing numbers that a conclusion rests on, when a message says 记下来/以后别改坏, or when QA reports a broken invariant.
---

# Experiments and invariants (gameforge, web projects)

Bots playing the real game beat guessing, and an interval beats one number. An experiment is written down in the
design docs, runs in Node (no browser), is reproducible to the byte, and its report names the snapshot it ran on. A
conclusion the user accepts becomes an invariant; QA then fails the moment a later change breaks it.

## 1. The engine contract (write this first)
- Game logic separate from drawing; all randomness from a seeded RNG (`rng(seed)` from `core/engine.js`, or the
  genre's own seeded `Run`). Never `Math.random()` or the clock in logic.
- `code/tests/sim_<name>.mjs` exports `run(config, seed)` (sync or async) → a flat object of numbers / 0-1 flags, e.g.
  `{won: 1, turns: 7, hp_left: 12}`. `config` comes from the experiment's arm (which bot, which rule switch). It plays
  ONE whole game with a bot and returns; it must not print. `Data` (from `../core/data.js`) already holds the design
  tables, with the arm's patch applied.
- Reference sims: cards pack `tests/sim_duel.mjs` (won, floor, hp, turns, turns_per_fight, burns, burn_share, deck;
  config.bot smart|random), platformer pack `tests/sim_platformer.mjs` (won, levels, deaths, hits, time, slips;
  config.slip adds seeded human-like hesitation). Free-creation projects write their own next to their bots.
- Check it twice with the same seed: same result. Build with `project_build steps=["design","web"]`
  (experiment_run also re-exports the docs and rebuilds web/ before running).

## 2. The experiment block
In a design doc (usually `design/balance/bal-experiments.md`, type balance: 目标 / 公式 / 参数):

    ```sim name=EXP-01 kind=game
    {"title": "剑士克弓手", "hypothesis": "剑士对弓手胜率 ≥ 60%",
     "entry": "sim_duel.mjs", "seeds": 400,
     "arms": [{"name": "base"},
              {"name": "weak_sword", "patch": {"units.sword.atk": "*0.6"}}],
     "control": "base", "metrics": ["sword_won", "turns"],
     "targets": [{"metric": "sword_won", "arm": "base", "min": 0.6},
                 {"metric": "sword_won", "diff": ["weak_sword", "base"], "max": -0.1, "strict": true}]}
    ```

- `seeds`: games per arm; every arm plays the same seeds (seed_base + i·seed_step, default 7919·k), so differences
  between arms are paired and need far fewer games.
- `patch`: `table.rowid.column[.sub]` → value; `"*0.6"` multiplies, `"+2"` / `"-2"` adds, `null` removes a rule.
  Plain-object tables: `table.key`. `config` goes to run().
- `metrics`: result fields. 0/1 fields get Wilson intervals; others mean ± 1.96·SE. `cluster` (a result field, e.g.
  the map or matchup) adds a per-cluster table and cluster-robust intervals.
- `targets`: `{metric, arm, min?, max?}` on one arm, or `{metric, diff: [a, b], min?, max?}` on a − b. Pass = point
  estimate in the band; `strict: true` = the whole 95% interval in the band. Evidence 强 = interval inside, 弱 = it
  straddles an edge (say so in the report; add seeds before claiming it).
- 100–400 seeds per arm is typical; card runs take ~1 ms each, platformer runs ~0.1 s.

## 3. Tools
- `experiment_run project= name=EXP-01` (seeds=, procs=, max_seconds=, resume=true, note=) → verdicts, intervals,
  `experiments/EXP-01/<stamp>/REPORT.md` (first line: 快照 id · 构建 hash · 规格 hash), results.jsonl, summary.json.
  Without name: the list. Stopped runs (max_seconds, a `STOP` file in the run folder, a killed job) continue with
  resume=true; the docs and build must be unchanged.
- `experiment_compare project= name=EXP-01` (or a=EXP-01@prev b=EXP-01, or EXP-01/<stamp>) → per arm/metric before,
  after, difference with interval, significant or not, which targets flipped, whether the build changed. Use it after
  every number change a conclusion rests on.
- `invariant_add project= statement="剑士对弓手胜率 ≥ 60%" check=exp:EXP-01 tier=commit source="EXP-01 报告，D2"`
  → INV-n in `design/plan/plan-invariants.md` (runs once right away). check: `exp:<name>` | `test:<test file part>` |
  `sim:<numbers sim>` | `manual`. tier: commit (every QA, keep it under a few seconds), slow (only on request),
  manual (never runs, records the date someone confirmed it). Edit one with id= (status=paused when the user agreed
  to change the design on purpose).
- `invariant_check project= tier=all|commit|slow` (or ids=[INV-2]) → pass/fail, why, evidence path; records last_ok.

## 4. How to work
1. A claim to verify → write the sim (if missing) and the block, run it, report the numbers WITH intervals and the
   report path. Don't round a 弱 result into a yes.
2. The user accepts the conclusion ("记下来", "以后别改坏") → invariant_add with the experiment as source.
3. Before changing numbers a conclusion rests on, know which invariants cover them (the table's check column).
   After the change: run QA (or invariant_check). If an invariant fails, do not quietly retune the target or pause
   it: say which INV broke, show experiment_compare, and open a decision (decision_open) — keep the change, revert it,
   or change the invariant. Only the user's answer pauses or rewrites an invariant.
4. QA: the 测试与试玩 gate runs the commit-tier invariants of projects that have any ("不变量 2/2"); a failure lists the
   INV, the numbers and the REPORT.md. Projects without the table look exactly as before.
5. Free-creation projects only by default; template projects use them only when the user asks.
