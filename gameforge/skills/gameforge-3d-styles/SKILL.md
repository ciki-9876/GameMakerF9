---
name: gameforge-3d-styles
description: Make low-poly 3D props (trees, rocks, houses, crystals, mushrooms or any recipe of primitives) as glTF for Godot with previews and a pixel-art version, and request styles this Mac cannot make locally (realistic or anime 2D art, AI 3D meshes, AI music, voice) through the cloud job interface. Use when the user wants low-poly, realistic, anime or other non-pixel assets.
---

# Low-poly and other styles (gameforge)

If the project has an art style (`art_style` in project.json), only use the tools it lists — skill gameforge-art-style;
run `art_style_check` after each batch.

## lowpoly_render (local)
`forge.sh lowpoly_render project=<p>` renders the built-in outdoor kit; `recipe=<file.json>` renders one model.
Recipe: `{"name", "seed", "parts": [{"shape": cyl|cone|sphere|box|prism, "r","r2","h","sides","subdiv","size",
"at":[x,y,z], "rot":[deg], "scale":[x,y,z], "jitter", "jitter_y", "color": "#hex", "tint_var"}]}` in metres, y up, base at y=0.
Outputs per model (assets/lowpoly/<name>/): `.gltf` (flat normals, palette texture + COLOR_0), `<name>.png`, `_views.png`
(4 angles), `_pixel.png` / `_pixel_4x.png` (pixel-art version on the style palette — lets low-poly feed the pixel pipeline),
`_spin.gif`, `_check.txt`. Kit board: review/p6_lowpoly_kit.png.
Checks: tris ≤ 3000, no degenerate triangles, outward normals, base on the ground, ≤ 12 colours, every view non-empty.
In-engine check: `godot_import`, then `godot_screenshot scene=res://review/showcase_3d.tscn frames=20 every=19`.
Quality bar: A Short Hike — few big planes, 3–5 colours per model, jittered silhouettes, cool shadows.

## cloud_providers / cloud_generate (frame only)
Realistic, anime, AI 3D and AI music cannot run on this Mac (16 GB). `cloud_generate kind=image2d|mesh3d|music|voice
style=realistic|anime name=<id> prompt="..."` validates the request and writes `projects/<p>/cloud_jobs/<name>.json`
(status `pending_provider`). No network calls, no keys: providers (Scenario, Meshy, Tripo, ElevenLabs, Suno…) are pending
discussion with the user. Do not wire a provider or ask for keys without the user's go-ahead.

Each provider has an `Adapter` stub in forge/cloud.py (`submit(job)`, `fetch(id, dest)`, env var, docs link) that raises
until it is approved. Meanwhile a job can be finished by hand: put the file (made anywhere) into
`projects/<p>/cloud_jobs/<name>/`, then `cloud_import project=<p> name=<name>` checks it against the job (png size and
alpha, glb triangle budget, wav length and clipping) and copies it into `assets/<name>/` (music and voice go to
`assets/sfx/`). `cloud_jobs project=<p>` lists jobs and files waiting. The studio panel has the same in 资产 → ☁️ 云端素材.

## toon_render (3D cartoon, local)
`forge.sh toon_render project=<p>` renders the built-in set (chibi hero / mage / brawler, toon slime, tree, rock, chest,
mushroom); `recipe=<file.json>` renders one. Character recipe: `{"name", "kind": "chibi", "hair": "bob|spiky|cap",
"weapon": "sword|staff|none", "colors": {skin, hair, shirt, pants, shoes, eye, accent}, "anims": ["idle","walk","attack"]}`;
`"kind": "blob"` for squash-and-stretch creatures; props use `parts` (name, parent, pivot, shapes) + `anims` keys
(`[frame, {"rot": [deg], "pos": [m]}]`, smoothstep easing). Smooth ellipsoids get smooth normals; boxes/cylinders stay flat.
Outputs (assets/toon/<name>/): animated `.gltf` (node hierarchy, one material per colour, idle/walk/attack/open clips),
cel-shaded previews (`_views.png`, one strip + gif per animation), `_check.txt`, set board review/p9_toon_set.png.
Checks: tris ≤ 8000, base on ground, silhouette fills the frame, ink outline present, clear light/dark bands, every
animation moves.
In Godot: `Toon.apply(model)` (core/toon.gd) swaps in toon diffuse/specular + rim + inverted-hull ink outline;
`Toon.player(model)` returns its AnimationPlayer. Showcase: `godot_screenshot scene=res://review/showcase_toon.tscn frames=60`
→ review/toon_showcase.png (1280x720, rendered in a SubViewport).
Quality bar: Wind Waker / Overcooked — big heads, readable silhouettes, 3 light bands, cool shadows, bold ink.
