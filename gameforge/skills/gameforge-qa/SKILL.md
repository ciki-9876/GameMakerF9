---
name: gameforge-qa
description: Run the whole project's acceptance check in one command (asset checks, data references, design lint, dialogue lint, level checks, balance targets, Godot headless run, unit tests and the playtest bot) and write a QA report. Use before saying any feature or asset is done, after changing data or code, or when asked whether the game works.
---

# QA (gameforge)

`forge.sh qa_report project=<p>` (add `engine=false` to skip the Godot gates) → `projects/<p>/review/QA_REPORT.md` + `qa.json`.

| Gate | What must hold |
|---|---|
| 资产 | every assets/*/*_check.txt has no FAIL (palette, frame size, silhouette, directions, audio); with an art style chosen also assets/style_check.txt from art_style_check (assets follow the style) |
| 数据引用 | every enemy has a sprite, every room legend id exists |
| 设计文档 | design_lint 8/8 |
| 设计审查 | design_review has no 严重 finding (vision + pillars each supported by a system, core loop exists, dark-pattern baseline); 建议/提示 are listed in review/DESIGN_REVIEW.md |
| 剧情对白 | story_compile lint passes |
| 关卡 | connectivity, exit reachable, spawn distance, rising budget |
| 数值 | balance_sim targets met |
| 引擎运行 | godot_run: 0 errors |
| 测试与试玩 | unit tests pass; playtest bot wins the whole run with no softlock |

Playtest bot (`tests/bot_clear_rooms.gd`): grid BFS pathing, reads enemy wind-ups (steps out, rolls, punishes in recover),
keeps distance from contact enemies, picks up hearts when low, talks to NPCs, opens chests. It logs `hurt_by`
(damage per enemy per room) and the room it died in, which point to the number to tune.

Visual review: `godot_screenshot room=<N> bot=true frames=600 every=60` records the bot playing room N into review/godot_frames.
Compare against the benchmark images in review/ before calling art done.

Project invariants: when `design/plan/plan-invariants.md` has active commit-tier rows, the 测试与试玩 gate also runs them ("不变量 2/2"); a broken one fails the gate with the INV id, the numbers and the experiment REPORT.md. See skill gameforge-experiment before touching a failing invariant.
