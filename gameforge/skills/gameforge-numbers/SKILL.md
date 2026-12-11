---
name: gameforge-numbers
description: Numbers design for any gameforge game (Godot or web, any genre) — keep every number table in the design docs, generate columns from curves (XP, HP, prices, rewards), guard them with column rules (type, range, enum, cross-table refs, monotonic), edit cells or whole columns by formula, and run pacing simulations (level/XP progression, resource economy with sources and sinks, gacha with pity, loot drops, stat-based combat duels, level difficulty pacing) with targets and suggestions. Use when the user wants to design, tune, check or explain game numbers, curves, economy, drop rates, gacha, or difficulty pacing.
---

# Numbers design (gameforge-numbers)

The design docs stay the single source of truth. Numbers live in ```data blocks (as before); this module adds three more
block kinds next to them and six MCP tools (also `./gameforge/forge.sh <tool> project=<p> ...`). Nothing changes in the
game runtime: `design_export` writes every table to `godot/data/<table>.json`, and the web build copies that folder, so
Godot (`Data.table("levels")`) and web (`Data.rows("levels")`) read the same rows.

| Block | Purpose |
| --- | --- |
| ```data table=levels key=level | the rows (JSON list or CSV), exported to the game |
| ```schema table=levels | column rules: `{"xp": {"type": "int", "min": 1, "monotonic": "inc"}, "reward": {"ref": "items"}, "tier": {"enum": ["A","B"]}, "note": {"required": false}}` |
| ```curve table=levels column=xp | generator kept with the table: `{"key": "level", "x": [1, 30], "preset": "power", "params": {"a": 100, "b": 1.6, "c": 200}, "nice": 2}` |
| ```sim name=leveling kind=progression | a simulation spec with `targets`; results go to the generated BAL-NUMBERS doc |

## Tools

1. `numbers_tables project=<p> [table=<t>]` — every table: source doc, key, columns (type, fill, range), its schema,
   curves, and the sims. With `table` it also returns the rows. Read this before touching numbers.
2. `numbers_set` — edit a table in place (doc format kept, change logged to design/CHANGELOG.md):
   `rows=[{"id": "slime", "hp": 3}]` sets cells / adds rows; `formula={"column": "cost", "expr": "round(hp*0.4 + atk*3)", "where": "tier == 'A'"}`
   rewrites a column (expr sees the row's fields, `i` = row index, `T(...)`); `remove=["old_id"]`. A new table goes to a
   new DATA-<TABLE> doc (or `doc=<ID>`). Editing a curve column by hand is flagged: change the curve instead.
3. `numbers_curve` — `table column key x=[lo,hi] preset|expr [params] [round=0|nice=2] [step]`; presets: `linear`
   (a + b·(x−x0)), `power` (a·x^b + c), `exp` (a·b^(x−x0)), `logistic` (lo..hi, k, mid), `poly` (coef list), `points`
   (`[[x,y],...]`, mode linear|geometric — hand-placed anchors, interpolated). `preview=true` only draws
   review/numbers/curve_<t>_<c>.png. `apply=true` regenerates every curve in the project.
4. `numbers_check` — blocks parse, unique keys, schema rules, curve columns match their curves; warnings (not failures)
   for values off the column's trend by more than ×2 and mixed text/number columns.
5. `numbers_sim [names=[...]] [spec={...}]` — runs the ```sim blocks (or one inline spec, not saved), checks targets,
   draws review/numbers/<name>.png, writes design/balance/bal-numbers.md (BAL-NUMBERS, generated) and suggestions.
6. `numbers_init kinds=[...]` — adds a BAL-SIMS doc with an example spec per kind (and a starter levels / units table)
   to edit into the game's real numbers.

The QA gate 数值 runs `numbers_sim` whenever a project has any sim, curve or schema block, on top of the genre's own
check (balance_sim for top-down, movement_check for platformers, the bots for tower defense and cards).

## Expressions

Safe subset of Python: numbers, `+ - * / // % **`, comparisons, `and or not`, `a if c else b`, row fields `a.atk`,
`r.enemies`, lists and `xs[n]`; functions `min max abs round floor ceil sqrt log log2 log10 exp pow clamp lerp sum len int float`;
`T(table, id, col)` reads another table (`T('meta', 'shards_per_room')` for a raw table), `tsum(table, ids, col)` sums a
column over a list of ids, `cells(r)` lists the legend ids in a room layout.

## Simulation specs

Every spec takes `targets` (bands `[lo, hi]`); `profiles` default to three player types. `runs` sets Monte Carlo size.

- **progression** — `x: [1, 30]`, `need: {"table": "levels", "key": "level", "col": "xp"}` (XP to go from x to x+1) or
  `need_expr`, `income_expr` (XP per hour at level x), `session_minutes`, `variance`, `profiles: {"普通": {"hours_per_day": 1, "eff": 1}}`.
  Targets `minutes_per_level`, `max_step_ratio` (no sudden wall), `days_to_cap: {"普通": [20, 60]}`.
- **economy** (Machinations-style flow, per session `s`) — `start`, `sources: [{"res", "amount": "100+10*s", "var", "chance"}]`,
  `upkeep` (drains), `converters: [{"in": {"ore": 3}, "out": {"gold": 10}, "max_per_session"}]`,
  `sinks: [{"id", "cost": {"gold": "150*1.35**n"}, "max", "effect": {"income_mul": {"gold": 0.15}}}]` (`n` = times bought) or
  `sinks_table: {"table": "items", "cost_col": "price", "res": "coin", "where": "r.kind == 'passive'"}`, `policy` cheapest|priority,
  `target_profile`. Targets `all_bought_session`, `hoard_max` (end stock ÷ last session income), `spend_share`, `order`.
- **gacha** — `tiers: [{"id": "SSR", "rate": .006, "hard": 90, "soft_start": 74, "soft_step": .06}, {"id": "SR", "rate": .051, "hard": 10}]`,
  `featured_share` (0.5 = 50/50), `guarantee` (lost 50/50 ⇒ next is featured), `copies`, `cost_per_pull`, `budgets: [90, 180]`.
  Exact distribution (Markov chain) + Monte Carlo of all tiers. Targets `effective_rate`, `featured_p50`, `featured_p90`,
  `budget_chance: {"90": [0.4, 0.7]}`.
- **drops** — `items: [{"id", "weight"}]` or `table` + `weight_col`, `nothing` (empty weight), `rolls` per run, `goal`
  ("all" or `{"id": count}`), `pity: {"id": n}` (bad-luck protection), `unit` (label). Targets `runs_p50`, `runs_p90`, `min_rate`.
- **combat** — `table: "units"` (or `units`/`rows`), `damage: "max(1, a.atk*100/(100+d.armor))"`, `interval: "a.interval"`,
  columns `hp_col crit_col crit_mult_col cost_col`, `var`. Gives one-sided time-to-kill, head-to-head win-rate matrix, average
  win rate, value per cost, units beaten flat by a cheaper one. Targets `ttk`, `max_avg_winrate`, `value_spread`.
- **pacing** — `table` + `intensity` expr per row (`tsum('enemies', r.enemies, 'hp')`) or `values`, `label`, optional
  `power_expr` (player power by index `i`, difficulty = intensity ÷ power), `rest_below` (rooms at or below this are rest
  stops). Targets `trend_min` (rank correlation), `max_jump`, `relief_every`, `final_peak`.

## Loop

1. `numbers_tables` → agree the targets with the user (write them in BAL-SIMS 目标 in plain words, then in `targets`).
2. Shape columns with `numbers_curve` (preview first), then `numbers_set` for hand-tuned exceptions; add a ```schema block for
   every table the game code relies on.
3. `numbers_sim` until it passes; read the suggestions and change the docs, never `godot/data`.
4. `numbers_check` → `design_export` → `qa_report` (the 数值 gate must pass, and the genre's playtest bot must still win).

Benchmarks the presets follow: power/exp XP curves (Diablo, RuneScape style), Machinations sources/pools/converters/drains,
soft + hard pity with 50/50 guarantee (the common mobile gacha pattern, ~1.6 % effective top rate), coupon-collector loot
with bad-luck protection, sawtooth difficulty pacing with relief beats and a final peak.

A ```sim block with `kind=game` is not a numbers simulation: it is an experiment that plays the real web game logic with bots (experiment_run, skill gameforge-experiment). numbers_sim ignores it.
