---
name: gameforge-design-theory
description: Game design method for gameforge projects — turn a vague idea into experience goals (MDA, design pillars), layered core loops with feedback-loop maps, a prototype hypothesis card, and a design review against 48 self-check lenses and the dark-pattern baseline, citing the knowledge base (gameforge/knowledge). Use when starting or reshaping a game's design, when asked "is this fun / what is this mechanic for / is this too grindy", before writing gameplay code from a vague brief, or to review design docs.
---

# Design theory (gameforge-design-theory)

The knowledge base lives in `gameforge/knowledge/` (our own wording, every card lists sources):
theory/ 15 cards (T-MDA, T-AESTHETICS, T-FLOW, T-SDT, T-PLAYER-TYPES, T-FEEDBACK, T-INTEREST, T-CHOICE, T-EMERGENCE,
T-BALANCE, T-REWARD, T-LOOPS, T-LEARNING, T-FEEL, T-DIFFICULTY), lenses/ 48 self-check cards in 6 groups (L-EXP, L-MEC,
L-PLY, L-NAR, L-UX, L-BIZ), patterns/ 10 (P-PILLARS, P-PROTO, P-RESOURCE-FLOW, P-CURVES, P-TEACH4, P-BEATS, P-RISK,
P-META, P-ONBOARD, P-SCOPE), ethics/E-DARK, genres/ 8 playbooks (see gameforge-genre-playbook).

## Which framework when

| Moment | Use | Output |
| --- | --- | --- |
| New idea / vague brief | T-MDA, T-AESTHETICS, P-PILLARS, T-PLAYER-TYPES | VISION: one line, target player, 2–4 pillars (feeling + observable example), references with "what we take", 不做什么 |
| Core loop | T-LOOPS, T-FEEDBACK, P-RESOURCE-FLOW | CORE-LOOP by layer (seconds / minutes / run / meta) + ```loop blocks; `loop_map` |
| Systems | T-CHOICE, T-BALANCE, T-EMERGENCE, L-MEC-* | SYS docs: purpose names the pillar (or `pillars: [..]`), rules with trade-offs, measurable acceptance metric, edge cases |
| Pacing & difficulty | T-FLOW, T-INTEREST, T-DIFFICULTY, P-BEATS | level rhythm, failure cost, assist options; `numbers_sim` level pacing |
| Retention & rewards | T-SDT, T-REWARD, P-META, E-DARK | meta loop that confirms growth; no dark patterns |
| Before code | P-PROTO, L-BIZ-06 | design/proto/proto-01.md (type: proto: 假设, 成功标准, 原型做法, 判定时长) |

## Flow for a vague brief (do this before writing gameplay code)

1. `knowledge_search query=...` for the relevant cards; if the idea resembles a genre, `genre_playbook genre=<x>` (and
   `project=<p> write=true` to scaffold the doc set).
2. Write VISION (pillars link the systems that hold them up: `[[SYS-X]]`), CORE-LOOP with ```loop blocks, the first
   prototype hypothesis card. Loop syntax: one edge per line, `A -> B` (A raises B), `A -| B` (A lowers B),
   block attributes `name=` and `layer=`.
3. `loop_map project=<p>` → design/loop/loop-map.md (cycles, polarity, snowball warnings). Every reinforcing loop needs
   a brake you can name.
4. `design_review project=<p>` → review/DESIGN_REVIEW.md. 严重 fails the QA gate 设计审查 (missing VISION/pillars,
   a pillar no system supports, no core loop, dark-pattern baseline breaches); 建议 and 提示 are improvements with the
   cards behind them and a fix. `suggested_tasks` can go straight onto the plan board.
5. Report to the user: experience goals, the loop map, the hypothesis card, open decisions. Code comes after they agree.

## Deeper review (judgement the tool can't do)

design_review is the structural floor. For a real review, go group by group through lenses/*.md and answer each
question for this game in one or two sentences, citing the doc. Write the result as a note doc (design/review-<date>.md,
type note) or into the user's reply. Typical catches: pillars that say the same thing, choices with a dominant option,
rewards replacing intrinsic fun, onboarding that teaches two things at once.

## Rules

- Own words only; cite card ids and their sources when you lean on a framework. Never paste book text.
- A pillar is a decision tool: anything that serves none goes to 不做什么. If you later build something from 不做什么,
  update VISION in the same turn (design_review flags the contradiction).
- Ethics baseline (E-DARK): paid random rewards must disclose odds; no deceptive purchase UI; no paid random rewards
  aimed at all-ages games. Retention by obligation (streak punishment, FOMO) needs a stated mitigation.
