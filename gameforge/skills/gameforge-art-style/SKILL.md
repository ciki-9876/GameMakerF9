---
name: gameforge-art-style
description: The art style a gameforge project is built in — the catalog of every style the workshop can make (2D pixel, voxel 3D pixel, low-poly 3D, toon 3D, painted 3D, TSL stylized PBR 3D, cloud realistic, cloud anime), choosing or changing a project's style (art_style_list, art_style_set), the style plan ART-STYLE, the measurable style bible STYLE-BIBLE (style_bible: proportions, outline, colour roles, detail, 3D budget) and checking assets against both (art_style_check, style_check, read by the QA 资产 gate). Use when the user picks, asks about or changes the look of the game, when the instructions carry a 美术风格 section, and before planning any batch of art assets.
---

# Art style (gameforge-art-style)

A free-creation project can have one art style, chosen in the studio's 自由创作 form (美术风格) or later in chat.
The style is the **main basis for every asset plan**: which tools make the assets, which skill to read, what the
self-checks are, and what must not be mixed in. No style chosen = nothing changes (pick tools by need, default
pixel palette `gameforge/styles/ember.json`).

## The catalog (`art_style_list`, code in forge/art_style.py, overview in docs/ART_STYLES.md)

| id | style | made by | skill | platforms |
|---|---|---|---|---|
| `pixel` | 2D 像素（Endesga-32 色阶） | char_render, voxel_render, vfx_render, ui_render, env_kit | gameforge-pixel-assets | web, godot |
| `voxel` | 体素 3D 像素（.vox/.gltf + 像素图） | voxel_render (+ char/vfx/ui) | gameforge-pixel-assets | web, godot |
| `lowpoly` | 低多边形 3D | lowpoly_render | gameforge-3d-styles | godot (web uses the renders) |
| `toon` | 卡通渲染 3D | toon_render | gameforge-3d-styles | godot (web uses the renders) |
| `painted` | 彩绘 3D（three.js） | kits/three/painted.js | gameforge-3d-painted | web only |
| `tsl` | 风格化 PBR 3D（WebGPU/TSL） | kits/three/tsl-world.js | gameforge-3d-tsl | web only |
| `realistic` | 写实（云端） | cloud_generate style=realistic | gameforge-3d-styles | job files only |
| `anime` | 二次元（云端） | cloud_generate style=anime (+ toon_render stand-ins) | gameforge-3d-styles | job files only |

`available` / `note` in the list say what this machine can do now: painted and tsl need their three.js kit on main
(3D plan phase H, cloud PR #2); realistic and anime only write job files until a provider is approved.
Camera (chase / orbit / MOBA / diorama) and gameplay are separate choices, not part of the style.

Each style has a pure-art sample in gameforge/styles/samples/<id>/ (preview.png, sample.json, and a live index.html for
painted and tsl), shown when the style is picked in 自由创作 and returned by art_style_list as `sample`. `style_sample
style=<id> rebuild=true` renders it again with the workshop's own tools; realistic and anime stay labelled placeholder
cards until a cloud provider is approved. Show the sample when the user is unsure which look they want.

## Choosing or changing
`art_style_set project=<p> style=<id>` (or `style=none` to clear) writes `project.json` `art_style`, rewrites the
style bible `design/content/art-style.md` (id ART-STYLE, generated, keeps its「项目补充」section) and records a
project-memory decision. From then on the craftsman's instructions carry a 美术风格 section every turn.
A style that does not fit the platform (painted/tsl on Godot) is refused: tell the user and suggest the web platform.

## Working in a style
1. Before a batch of art, read the style's skill and write the plan in its terms (tools, recipes, sizes).
2. Make assets only with the style's tools; another style's assets only when the user asks — then name the asset in
   ART-STYLE「项目补充」 (that is how art_style_check knows it was agreed) and write “偏离风格：…” in the report.
3. After the batch run `art_style_check project=<p>`: it classifies each asset folder (pixel / voxel / lowpoly / toon)
   from its files, checks platform fit, cloud job styles and that ART-STYLE exists, and writes
   `assets/style_check.txt`, which the QA 资产 gate counts like every other `*_check.txt`.
4. New rules about the look (main colours, banned colours, proportions, references) go into ART-STYLE「项目补充」.
   When the project has a style bible (below), measurable rules go into its style_rules table instead.

## The style bible (`style_bible`, `style_check`, code in forge/style_bible.py)
ART-STYLE says which style and tools; the style bible `design/content/style-bible.md` (id STYLE-BIBLE) says what the
assets must look like: shape language, proportions, outline, detail density, colour roles, light, a good/bad example
board (`style-bible.png`), the 3D fields (`three_d`: palette, light preset, outline width, triangle budget), and one
```data table=style_rules``` block that `style_check` enforces. The first one written is 《烬塔》 (projects/ember_spire).
- `style_bible project=<p> action=init` writes a first bible from the chosen style and the existing hero (height ±12%);
  then rewrite the bracketed prose for the game. `action=show` returns the rules, `action=board` redraws the board.
- Rows pick assets by `match` (regex on the folder) or `from`: enemies / bosses (the design enemies table, `boss:
  true`), vfx, ui; first match wins. Rules: outline true/false, height [px], height_rel [× hero], fill_min,
  colors_max, detail [lo, hi], cap / require {"hex hex": share} for colour roles; kind ui = palette/alpha only, kind
  model = glTF triangles vs tri_budget and materials vs colors_max.
- Before making assets read the bible; a new enemy goes into the enemies table so it is judged as one. After every
  batch run `style_check project=<p>`; it writes `assets/style_bible_check.txt` and QA refreshes it before the 资产
  gate. A failing asset is fixed (recolour with palette names, re-render at the right size), not excused; loosen a
  rule only when the user agrees, and say so in the report. An asset in no row fails: add a row first.
