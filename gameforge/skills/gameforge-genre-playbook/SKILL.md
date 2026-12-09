---
name: gameforge-genre-playbook
description: Genre playbooks for 8 genres (Vampire-Survivors-like, side platformer, puzzle-box / interconnected puzzle world, top-down bullet shooter, Slay-the-Spire-like deckbuilder, side-view brawler, top-down survival craft, Spiritfarer-like narrative journey) — core loops, must-have systems, parameter baselines, traps, reference games, acceptance metrics — and scaffolding a project's design docs from one. Use when the user names a genre or reference game, starts a project in one of these genres, or asks what a genre needs.
---

# Genre playbooks (gameforge-genre-playbook)

Playbooks: `gameforge/knowledge/genres/*.md` — G-SURVIVORS, G-PLATFORMER, G-PUZZLEBOX, G-SHOOTER, G-DECKBUILDER,
G-BRAWLER, G-SURVIVAL, G-NARRATIVE-JOURNEY. Each has machine-readable blocks: ```pillars, ```loop (cause graph),
```systems (must/optional, keywords, why, rules, params, edge cases, metric, lenses), ```baseline, ```metrics.

## Tools

- `genre_playbook` — no args: list. `genre=<id | alias | Chinese name>` (cards, deckbuilder, 卡牌, platformer, 箱庭,
  弹幕, 横版战斗, 生存, 摆渡, survivors…): the whole playbook as JSON.
- `genre_playbook genre=<g> project=<p> write=true [title=《名》]`: writes VISION (with `playbook: G-…` front matter),
  CORE-LOOP (loop blocks per layer), one SYS-<ID> per must-have system (purpose, experience, rules, baseline params,
  edge cases, metric, `pillars:`), PROTO-01. Never overwrites existing docs. The result passes design_lint as is; then
  rewrite it into *this* game — the baselines are starting points marked 经验值/对标, not laws.
- `design_review` reads the project's playbook (VISION `playbook:`, project.json `playbook`, or genre pack: cards →
  G-DECKBUILDER, platformer → G-PLATFORMER) and flags must-have systems that are missing. A system listed in VISION's
  不做什么 is reported as a 提示 (declined), not a gap.
- Each playbook has a ```scope block (content per hour of play, minutes of agent work per unit): `scope_estimate`
  turns it into the project's content list and milestones (skill gameforge-playtest).

## Using a playbook well

1. Read 目标体验 and the pillars, then rewrite pillars in the game's own terms — the playbook's are generic.
2. Keep the loop block's brakes (`-|` edges); run `loop_map` after edits.
3. Put baseline numbers into ```data tables and guard them with numbers_* (skill gameforge-numbers); the 验收指标 become
   sim targets, bot checks or playtest questions.
4. Walk through 常见陷阱 before the first prototype and name which ones this design is exposed to.
5. Existing gameforge packs: cards (web) implements the deckbuilder core; platformer (web/Godot) implements the
   platformer core. Other playbooks start from the custom (free creation) pack.
