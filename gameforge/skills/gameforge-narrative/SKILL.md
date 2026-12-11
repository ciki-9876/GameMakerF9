---
name: gameforge-narrative
description: Narrative design for gameforge games — story that agrees with the core loop, character cards (want, fear, relation, change), environmental storytelling, act/beat structure, dialogue pacing and text budget, choices with visible consequences, consistent terms — on top of the STORY-* docs and the .dlg dialogue language (story_compile). Use when writing or reviewing story, characters, world, quests or dialogue.
---

# Narrative design (gameforge-narrative)

Cards: lenses L-NAR-01…08, T-SDT (relatedness), T-INTEREST, P-BEATS; playbook G-NARRATIVE-JOURNEY for story-first games.
Dialogue format and tools: skill gameforge-design (.dlg, `story_compile`).

## Docs

- STORY-WORLD: premise in two sentences, what happened before the game, the rules of the world, tone words, glossary
  (every proper noun once; the same names go into DATA-STRINGS).
- STORY-CHARS: one card per speaking character — 想要什么 / 怕什么 / 与主角的关系 / 会怎样改变 / 说话方式 (3 sample
  lines). An NPC who only gives tasks gets a want of their own.
- STORY-QUESTS (or the loop doc): story beats placed on the interest curve; each beat names the gameplay moment it rides
  on. The protagonist's goal and the player's goal should point the same way (L-NAR-01).
- Story told in fragments (card roguelikes, 《烬塔》 STORY-TOWER): no cutscenes; the story rides on the map. A `floors`
  table gives each floor its title, an intro (≤ 80 字, shown when the floor opens), 3 campfire lines (≤ 40 字) and the
  boss line; an `events` table holds the encounters (≤ 70 字, 2–3 choices whose costs are written on the choice, a
  result line, `_en` fields). Each floor's events answer one question of the main mystery so a few runs piece it
  together. At least one choice per event touches the game's own resource (the lantern), one has no HP cost.

## Dialogue rules of thumb

- 3–8 lines per conversation; never interrupt a high-pressure beat; first line of the game asks a question the ending
  answers.
- Branches leave traces: a flag read later (another line, a changed NPC, an item). `story_compile` checks reachability,
  endings, dead ends and flags; write `@en` lines for every line that ships.
- Text budget: estimate lines × reading time against the target session length; trim before translating.
- Environmental storytelling first: what can props, enemy placement and level decor tell without a text box?

## Review

Walk L-NAR-01…08 and answer each in a sentence, citing the doc or .dlg line. Typical fixes: give an NPC a want, add one
callback flag, move exposition from the opening into the world.
