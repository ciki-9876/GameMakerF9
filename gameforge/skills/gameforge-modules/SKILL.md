---
name: gameforge-modules
description: Game modules, project memory and blueprints in the gameforge studio — the 15 module types a game is cut into (concept, system, level/map, character, enemy, item/card, numbers, narrative, ui/text, art, audio, tech, launch, online, monetization) and where each one's docs, tables, assets and code live (module_list, module_link, module_enable); turns bound to a module (【本轮绑定模块】); lasting project memory shared by every chat (memory_note, memory_forget, memory_read); and 设计图纸 — packaging a module's feature as a reusable technical plan (blueprint_save) and wiring one into another project (blueprint_list, blueprint_apply). Use when a message starts with 【本轮绑定模块】, when the user states a lasting preference or decision, when asked to save a feature as a blueprint / 图纸, or before building a system that may already exist as a blueprint.
---

# Modules, memory and blueprints (gameforge-modules)

## Modules

A module is a view over what the project already has; nothing moves. `module_list` (project, optional module) shows
which modules the project uses and each one's docs, data tables, assets and code.

| id | 名称 | lands in |
|---|---|---|
| concept | 构思与核心循环 | design/loop/, vision, proto docs |
| system | 系统 | design/system/ (every `type: system` doc also shows here) |
| level | 关卡与地图 | design/level/ — map / room / fight tables |
| character | 角色 | design/content/ — player / hero tables, character assets |
| enemy | 敌人与首领 | design/content/ — enemies table, monster assets |
| item | 物品与卡牌 | design/content/ — cards / items / relics / upgrades |
| numbers | 数值与成长 | design/balance/ — curves, sims |
| narrative | 剧情与对白 | design/narrative/, .dlg |
| ui | 界面与文本 | SYS-UI, strings table, ui assets |
| art / audio | 美术与场景 / 音频 | assets |
| tech | 技术与存档 | design/tech/, code/ |
| launch / online / monetization | 发行与成就 / 联机与社交 / 商业化 | their own docs |

A doc belongs to a module by its front matter `module: <id>`; without it the type, id and title decide. Code files
belong to a module once `module_link(project, module, files)` records them in project.json.

### Bound turns

When the message starts with 【本轮绑定模块：名称（id）】:
1. Decide whether the ask belongs to that module. If it clearly does not (例如 绑定“音频”却要做地图), don't build it:
   say why, name the module that fits, ask whether to switch or go on anyway, and end the turn.
2. If it fits, design it as part of that module: new docs in the folder above with `module: <id>` in the front matter,
   data tables in those docs, code via the platform's usual way; then `module_link` the code files. End with one or
   two lines on where it landed in the module.

## Project memory

`projects/<p>/memory.md`, shared by every chat of the project and already in your instructions each turn. Follow it.
- `memory_note(text, kind)` when the user states something lasting: preference (美术方向、语气、命名), lesson (a working
  principle learned the hard way, e.g. 改数值前先跑模拟), decision (and why), convention, fact about the project, or a
  todo they deferred. One short Chinese sentence. Not for one-off asks; open questions go to `decision_open` instead
  (skill gameforge-collab).
- Preferences, lessons and decisions always reach every chat whole; conventions, facts and todos keep their newest
  lines when the memory is long (the studio's 🧠 shows 该整理了 then). Keep the always-whole kinds short.
- `memory_forget(match)` when they change their mind. Don't duplicate what the design docs already say.

## Blueprints (设计图纸)

Kept in `游戏工坊/library/blueprints/`, shared by every project.

**Saving** (the studio's 📐 button sends the instructions): read the module (`module_list`), make the code data-driven
and free of this project's names where safe (rebuild + tests + QA if you changed anything), write a README (用途、适合
的游戏、结构、数据表与参数、接入步骤、依赖、验收), then `blueprint_save` with the code/design/specs files, steps and
checks. If the logic lives in a shared genre template, copy the needed files unchanged into the project's `code/` at
the same path first (an identical override changes nothing). Never edit `gameforge/`.

**Using**: `blueprint_list` before building a system from scratch. `blueprint_apply(id, project)` copies the files (it
refuses to overwrite different files — merge by hand) and returns README, steps and checks; then wire it in (data
into this project's design tables, UI text through the strings table, platform differences adapted), rebuild, test,
QA, and say where it landed.
