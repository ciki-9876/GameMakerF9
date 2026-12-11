---
name: gameforge-pixel-assets
description: Make unified pixel-art game assets — voxel models rendered to pixel sprites (3D pixel), animated characters in 8 directions, VFX sprite sheets, UI kits, dungeon tiles and props — all from JSON recipes sharing one style profile. Use for any request to create, change or restyle sprites, characters, animations, effects, icons, UI or tiles.
---

# Pixel assets (gameforge)

All assets are produced from **recipes** (small JSON). Never hand-edit output PNGs; change the recipe and re-render,
so the whole set stays consistent. Tools are available three ways (same code):
- MCP server `gameforge` tools: `voxel_render`, `char_render`, `vfx_render`, `ui_render`, `env_kit`, `style_show`
- CLI: `gameforge/forge.sh <tool> recipe=<path.json>` (or `--json '{...}'`)
- Python: `from forge import voxel, char, vfx, ui, env` (run with `~/PixelWorkbench/.venv/bin/python`)

## Style first
If the project has an art style (`art_style` in project.json, a 美术风格 section in the instructions), follow it first —
skill gameforge-art-style; run `art_style_check` after each batch.

`style_show` → palette, named **ramps** (dark→light), light and projection. Colours in recipes are `"ramp:level"`,
e.g. `"brown:2"`; shading moves along the ramp, so everything stays on-palette. One style per game
(`gameforge/styles/<name>.json`); copy `ember.json` to start a new look (swap palette + ramps).

## Voxel spec (props, items, anything 3D)
x = right, y = toward camera (south), z = up, 1 voxel = 1 pixel. Ops (inclusive): `box`, `ellipsoid`, `cyl`(axis),
`line`(r), `layers`(ASCII slices), `mirror`, `noise`, `move`; `"m": null` carves, `"paint": true` recolours.
Materials: `"k": "grey:3"` or `{"c": "fire:4", "glow": true, "jitter": 0.2}`.
Animation = `parts` (each with `pivot`, `parent`) + `anims.{name}.keys.{part}: [[frame, {"rot":[x,y,z], "pos":[...]}]]`.
Render: `{"dirs": 1|4|8, "outline": true, "projection": {"kind":"oblique","ky":1,"kz":1}}` (props/tiles ky=1, characters ky≈0.45).
Example: `projects/ember_crypt/specs/voxel/chest.json` (lid opens with a hinge rotation; positive x-rotation lifts the front).

## Characters
`char_render` recipe: `{name, rig: humanoid|skeleton|slime|bat, colors{skin,hair,shirt,pants,boots,eye,accent,metal},
hair: short|long|hood|helmet|bald, weapon: sword|staff|gun|none, build: normal|stout|tall, anims[idle,walk,attack,hurt,
death,roll,cast; side view also run,jump,fall,land], dirs: 4|8}`. Output: one sheet row per `<anim>_<dir>`, Godot SpriteFrames `.tres`, origin (feet) in the json.
New rig types go in `forge/char.py` (parts + keyframe presets).

Animation rules (forge/anim_check.py; humanoid and skeleton renders also write `<name>_anim_check.txt`, read by QA):
jump and fall ≥ 4 frames, land ≥ 3; no two neighbouring frames in the same pose; attacks wind up against the strike
(≥ 20°) and overshoot the end pose (≥ 10°) with ≥ 2 frames after the strike; jump starts with a crouch, land starts
squashed and ends level; idle / walk / run have secondary motion (head, scarf or hair reaches its extreme ≥ 1 frame after
the torso). Hand-written keys must keep these; the presets already do.

## VFX
`{name, effect, size, frames, ramp?, fps?}`; effects slash, hit, explosion, smoke, dust, sparkle, flame, orb, ring, heal,
muzzle, lightning. Intensity fields are quantised into ramp steps (hard cel steps, bright leading edge).
One-shots 4–8 frames at 14–16 fps; loops 6–8 frames at 10 fps.

## UI
`ui_render {name, material: stone|wood|parchment|night}` → 9-slice panel/dialog, buttons ×4 states, bars, slots, cursor,
5×7 bitmap font (`font.fnt`), voxel icons (heart, coin, key, potion, bomb, sword, shield), Godot `*_theme.tres`, HUD mockup.

## Quality bar (check before you report)
Every render writes `<name>_check.txt`; all must PASS (on-palette, no semi-transparency, equal frame sizes, no empty
frames, directions differ). Then compose a scene and look at it next to references:
`projects/ember_crypt/build_assets.py` → `review/p1_scene_3x.png`, `review/p1_vs_refs.png`.
Benchmarks: Enter the Gungeon (characters, HUD), Dead Cells (3D→pixel shading), Crossy Road (voxel shapes),
0x72 Dungeon Tileset II (16px dungeon readability). Report gaps honestly (e.g. hand-drawn expression, anim smear frames).

## Gotchas
- Thin parts (1 voxel) vanish in diagonal views; make weapons ≥1 voxel and give them a contrasting ramp.
- Death anims that fall backwards show the top of the head; fall sideways (rot y).
- Floor slabs render a 1-px front edge; crop floor tiles to 16×16 (env does this).

## Chinese text (CJK pixel font)
`ui_render` picks up the open-source Fusion Pixel 10px font (SIL OFL, `游戏工坊/vendor/fusion-pixel/`) automatically
(`"cjk_font": false` turns it off, or give another path). It copies `font_cjk.woff2` + a crisp import preset (no antialiasing,
no hinting, whole-pixel positioning) + the licence into the UI kit, makes it the theme's default font at size 10, and keeps
the 5x7 bitmap font as the `PixelSmall` label variation. Checks: no semi-transparent pixels, every common game character present.
Dialogue lines are measured in pixels (CJK 10px, Latin ~5px), 2 lines × 260px per page; `.dlg` accepts the fullwidth colon `：`.
