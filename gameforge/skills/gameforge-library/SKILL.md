---
name: gameforge-library
description: The asset library shared by every gameforge project — offer newly made assets to the user for keeping (library_offer shows a card in the studio chat with a suggested name, asset type and use), search what is already kept (library_list) before making something from scratch, copy a kept asset and its recipe into a project (library_use), or add one directly when the user asks (library_add). Use after making characters, monsters, props, effects, UI, sounds or music, when the user wants to reuse an asset from another project, or mentions the library / 素材库 / 入库.
---

# Asset library (gameforge-library)

The library lives at `游戏工坊/library/` (user data, outside every project, not in git). Each item keeps a copy of
the asset's files and the recipe it was rendered from, so a reused asset stays editable in the asset workbench.

Two ways to file an item; both are always set:

| asset type (`type`) | use (`scene`) |
|---|---|
| image 图片, animation 动画, model 模型, sound 音效, music 音乐, other 其他 | character 角色, monster 怪物, npc NPC, scene 场景, prop 道具, effect 特效, ui 界面, combat 战斗, ambience 氛围, other 其他 |

## When you make new assets

1. Finish the asset (render, check `*_check.txt`, rebuild).
2. At the end of the turn call `library_offer` once with the names of the new assets the user may want to keep, and a
   one-line `note`. Pass asset names as they appear under `assets/` (folder name, or the sound name for
   `assets/sfx/<name>.wav`). Give each a short Chinese display name in `names` (`{"copper_lantern": "铜灯笼"}`) and,
   when the guess would be wrong, its use in `scenes` — the user can still change both on the card.
3. Don't ask "要不要入库" in text and don't add to the library yourself: the studio shows a card where the user ticks
   what to keep and can change the suggested name, type and use. Mention in one line that the card is there.

Skip the offer for throwaway tests, re-renders of assets already offered, and pure tweaks of existing assets.

## Reusing

- Before making an asset from scratch, `library_list` with a `scene` (e.g. monster) or `query`. If something fits,
  `library_use` it into the project (it refuses to overwrite an existing asset of the same name unless `overwrite=true`),
  then rebuild (`project_build` steps engine, or assets + godot for Godot projects) and adjust it with its recipe.
- `library_add` only when the user explicitly says to keep an asset.

## Suggestions

Names come from the project's data tables first (a row whose `sprite`/`id`/`icon` is the asset and has a Chinese
`name`), then a word list (slime → 史莱姆, fx_slash → 斩击特效). Use: player sprite → character; enemies table or a
skeleton/slime/bat rig → monster; `fx_*` → effect; `*_ui` → ui; `*_kit`, tiles, parallax → scene; sounds by name (ui_* →
ui, slash/hit/hurt → combat); music → ambience. The user has the last word on the card.

## 3D 模型

3D 模型（GLB）也进同一个素材库，类型是 model。入库时会记下三角形数、尺寸、部件、材质、Blender 配方和做它时的画面风格；取用时配方会一起放进 `specs/blender/`，拿过去还能改参数重建（见 gameforge-web3d）。
