---
name: gameforge-playtest
description: Prototype validation and playtesting for gameforge games — prototype hypothesis cards with success criteria, scope and milestone estimates (scope_estimate), a web playtest build with consent, anonymous telemetry and an in-game questionnaire (playtest_kit), and a report from the sessions with stuck points, death heatmaps, funnel, pick rates, survey results and bot/simulation-vs-human comparison turned into tasks (playtest_ingest). Use when deciding what a prototype should prove, estimating scope or milestones, preparing or running a playtest, or digesting playtest feedback.
---

# Prototypes, scope and playtests (gameforge-playtest)

Cards: P-PROTO, P-SCOPE, L-BIZ-06, T-FLOW, T-DIFFICULTY, T-INTEREST, E-DARK (data collection).
Tools: `scope_estimate`, `playtest_kit`, `playtest_ingest` (MCP server gameforge; CLI `./gameforge/forge.sh <tool> k=v`).

## 1. Prototype hypothesis cards — design/proto/proto-NN.md (type: proto)

Required sections 假设 / 成功标准 / 原型做法 / 判定时长, plus 结论 after testing (write 成立 / 不成立 / 换个问法 and the
next step; scope_estimate reads it). One question per card, riskiest first, usually three cards: the core twist, the
main choice structure, and the session length / "one more run". Success criteria are countable and say where the number
comes from (playtest_ingest field, questionnaire item, bot rate), plus a 反信号 line. The prototype says what it will NOT
build. `genre_playbook write=true` creates PROTO-01; `design_review` hints when no card exists.

## 2. Scope and milestones — `scope_estimate project=<p>`

Content needed = min + per_hour × target hours for each item in the genre playbook's ```scope block (knowledge/genres).
Target hours: `target_hours=` argument, else VISION front matter `target_hours:`, else the playbook default. It counts
what exists (data tables, with filters such as boss), writes design/scope/scope.md (id SCOPE, generated — rerun
overwrites) and review/scope.json: content table, agent hours per milestone (原型 → 垂直切片 → Alpha → Beta → 上线, each
with exit criteria and what the user must do) and the proto cards' verdicts. Keep VISION 范围 numbers in line with it.
The numbers are rough planning figures (the block says so); say that when reporting.

## 3. Playtest build — `playtest_kit project=<p>` (web projects)

Builds the web game into projects/<p>/playtest/kit/ with window.GF_PLAYTEST set, so core/playtest.js:
- asks consent first (play without recording is one click), uses a random anonymous id, records only game events,
- shows a 6-item questionnaire at the end of a run or when the tester presses 结束试玩,
- sends the session back to the studio (same-origin POST /api/playtest) or, played elsewhere, downloads a JSON file the
  tester sends back (drop it in projects/<p>/playtest/inbox/).
Hand testers the studio URL `/playtest/<p>/` (same machine or LAN) or the zip in export/ (itch.io upload works too).
`auto_runs=N bot=smart|random` plays N headless sessions with the game's bot to test the pipe and get a machine baseline.
Godot projects: no kit yet — use the observation sheet and questionnaire below by hand.

Games feed it with `Engine.log(type, data)` (web core; no-op unless the kit is on). Vocabulary: stage_start {stage, id},
stage_end {stage, won, time|turns, hp}, death {stage, x?, y?, cause?}, checkpoint, pick {card, offered}, card {id},
run_end {won, stage}; the core adds scene, blur/focus, quit. Genre packs cards and platformer already log these; a new
genre or custom game should log at least stage_start / stage_end / death / run_end.

## 4. Reading the data — `playtest_ingest project=<p>` (humans_only=true to drop bots)

Writes playtest/SUMMARY-<date>.md and review/playtest.json: per-stage starts, wins/losses, deaths, median time and turns,
quits; funnel per group; death heatmaps (review/playtest/deaths_stage<N>.png when positions are logged); pick/skip rates;
questionnaire averages and answers; the QA numbers/bot gates as the simulation baseline; findings with suggested tasks
(stuck stage ≥40% of deaths, ≥30% drop between stages, early quits, "play again" or "clear" below 3, never-picked
options, human vs smart-bot win rate gap ≥30 points). qa_report shows the playtest line under its gates.
Small samples: say "3 people" not "players"; one session is an anecdote.

## Data layout (local only, no third party)

```
projects/<p>/playtest/
  kit/                    the playtest build (regenerated; not committed)
  sessions/*.json         one per session — git-ignored, anonymous ids only
  inbox/                  session files testers sent back; ingest files them into sessions/
  plan-<date>.md          goals (which hypothesis), tasks for testers, what to watch, questions
  notes/<date>-<n>.md     observer notes (where they hesitated, what they said)
  SUMMARY-<date>.md       findings → decisions → tasks (committed)
```

## Running a session (5 testers find most big problems)

1. Plan: one or two hypotheses, 3–5 tasks, what success looks like. Don't explain the game beyond what the store page would.
2. Watch silently; note hesitation (> 5 s), wrong guesses, first success time, quit points. Ask them to think aloud.
3. Questionnaire (built into the kit): 1–5 想再玩一局, 1–5 知道该做什么, 1–5 难度, best moment, worst moment, one word
   (compare with the VISION pillars).
4. Summarise with playtest_ingest, then: each finding = observation + how many testers + pillar/lens + proposed change.
   Put accepted changes on the project's task list and update the hypothesis card's 结论.
5. Compare with machines: bots and `numbers_sim` predict difficulty; when humans die where bots don't (or the reverse),
   fix the model, not just the level.
