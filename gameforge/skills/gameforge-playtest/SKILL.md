---
name: gameforge-playtest
description: Prototype validation and playtesting for gameforge games — prototype hypothesis cards with success criteria, playtest plans, observation sheets and short questionnaires, where playtest data lives (local files only), and turning findings into board tasks; compares bot/simulation results with human play. Use when deciding what a prototype should prove, preparing or running a playtest, or digesting playtest feedback.
---

# Prototypes and playtests (gameforge-playtest)

Cards: P-PROTO, P-SCOPE, L-BIZ-06, T-FLOW, T-DIFFICULTY, E-DARK (data collection). Phase 2 of docs/LAUNCH_ROADMAP.md
adds tools (playtest_kit, playtest_ingest, scope_estimate); until then this skill is the method and file layout.

## Prototype hypothesis card — design/proto/proto-NN.md (type: proto)

Required sections 假设 / 成功标准 / 原型做法 / 判定时长 (+ 结论 after testing). One question per card, the riskiest
first. Success criteria are countable ("4 of 5 testers start a second run unprompted"; "bot clears room 1 in < 60 s").
The prototype says what it will NOT build. `genre_playbook write=true` creates PROTO-01; `design_review` hints when no
card exists.

## Playtest data — decided location

Local files only, nothing leaves the machine and no third-party service:

```
projects/<p>/playtest/
  plan-<date>.md          goals (which hypothesis), tasks for testers, what to watch, questions
  sessions/<date>-<n>.jsonl   raw events (deaths, retries, time per level, quits) — git-ignored, anonymous ids only
  notes/<date>-<n>.md     observer notes (where they hesitated, what they said)
  survey/<date>.csv       questionnaire answers (no names, no contact details)
  SUMMARY-<date>.md       findings → decisions → tasks (committed)
```

Raw sessions stay out of git (add `projects/*/playtest/sessions/` to .gitignore when the first one is written).
Tell testers what is recorded before they play (E-DARK: 匿名、告知、可关闭).

## Running a session (5 testers find most big problems)

1. Plan: one or two hypotheses, 3–5 tasks, what success looks like. Don't explain the game beyond what the store page would.
2. Watch silently; note hesitation (> 5 s), wrong guesses, first success time, quit points. Ask them to think aloud.
3. Questionnaire (≤ 6 items): 1–5 "想再玩一局", 1–5 "我知道该做什么", hardest moment, best moment, one word for the
   feeling (compare with the VISION pillars), would you pay / recommend.
4. Summarise: each finding = observation + how many testers + pillar/lens + proposed change. Put accepted changes on
   design/plan/plan-tasks.md (or the project's task list) and update the hypothesis card's 结论.
5. Compare with machines: bots and `numbers_sim` predict difficulty; when humans die where bots don't (or the reverse),
   fix the model, not just the level.
