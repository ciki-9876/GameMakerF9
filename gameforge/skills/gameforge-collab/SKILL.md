---
name: gameforge-collab
description: Working on a gameforge project over many chats and weeks — the decision ledger of things waiting for the user (decision_open / decision_close / decision_list, the studio's 待你决定 cards and 【答复 Dxx】 answers), the handoff note between chats (handoff.md, handoff_note, handoff_read), the user's original words archived in requests.md, finishing tasks with evidence and untested items (task_done, 实施记录), and the report template. Use when something is the user's call, when the user asks what is waiting for them or says 接着做, when a message starts with 【答复 Dxx】, when a task on the board is done, or at the end of a turn that changed files.
---

# Long-project collaboration (gameforge-collab)

The user often leaves for hours. Everything here exists so that when they come back (or a new chat starts) nobody has
to dig through chat logs. What can be recorded without a model is recorded by the studio server; you only add the
judgment.

## Decision ledger — `design/plan/plan-decisions.md`

- `decision_open(title, context, options, recommend, source, module)` when something is the user's call: a design fork,
  scope, anything irreversible or costly. Title = the question in one line; 2–4 options; your recommendation and why.
  Ids D1, D2 … are never reused. The doc is created on the first decision (template projects normally have none).
- Reversible? Carry on with your recommendation and say "按 D3 的建议先做了". Irreversible? Wait.
- Open decisions are in your instructions every turn under 未决事项 (max 15 lines). When the user asks 有什么在等我,
  answer from that list without calling tools.
- The studio shows them as 待你决定 cards. An answer arrives as a message starting with `【答复 D3】…`; the server has
  already closed D3 with that answer. Do what it says; if it is a lasting rule, `memory_note(kind=decision)`.
- `decision_close(id, answer, status)`: when the user answers in plain words instead; `status=waiting_env` when the
  answer is known but it waits on something outside (an account, a playtest).
- `decision_list(status)` for the full table (pending / open / waiting_env / closed / all).

## Handoff — `projects/<p>/handoff.md`

- After every turn that changed files or decisions (or failed / was stopped) the server rewrites the skeleton: the
  user's last ask, result, files changed, tasks in progress, open decisions. Pure Q&A turns leave it alone.
- At the end of a turn that changed files or left work unfinished, call `handoff_note(next, untested, running)` once.
- The first turn of a new chat (or after the backend session was reset) gets handoff.md in its instructions under
  上次交接. When the user says 接着做, continue from there.
- `handoff_read` shows it fresh.

## Requests archive — `projects/<p>/requests.md`

Every message the user sent, word for word, appended by the server (in git, never rolled back, not in your
instructions). Read it when you need the user's exact words from an earlier chat.

## Work order — `design/plan/plan-tasks.md`

- Optional columns on the `tasks` table: `accept` (acceptance criterion, write it when you add a task), `evidence`,
  `untested`, `decision` (the Dxx it depends on). Old boards without them still lint.
- `task_done(id, evidence, untested, doc, decision)` instead of flipping status by hand: evidence = tests, QA gate,
  numbers or screenshot that show it works; untested = what you did not test (无 if nothing); doc = the design doc id it
  implemented, which gets a line under `## 实施记录`.
- `playtest_ingest` adds its suggested tasks to the board (area playtest, todo).

## Report template (free-creation projects)

做了什么 / 关键数字 / 已测（怎么测的）/ 未测 / 与设计的出入 / 需要你决定（Dxx）/ 下一步 — leave out empty lines.
