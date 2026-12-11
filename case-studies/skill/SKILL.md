---
name: gameforge-case-study
description: Study a game, demo or repo the user admires (a GitHub link, a web page, a video or a shipped game) and turn it into a teardown report, a technique list, a minimal toggleable reproduction prototype with screenshots, a list of skills the user lacks, and reusable blueprints — while respecting licenses and public-access limits. Use when the user shares a link and asks how it was made, says they want "that effect", or asks to 拆解 / 复现 / 学习 / 案例研究 someone's work.
---

# Case study (gameforge-case-study) — 草案

Goal: turn "wow, I want that" into (1) a clear account of **which concrete techniques** make it good, (2) a small
prototype the user can run and toggle, and (3) a list of what they still need to learn. Write everything for the user
in Chinese. Method and two worked examples: `case-studies/METHOD.md`, `case-studies/hillpasstrail/`,
`case-studies/kindle/`.

## Rules (never skip)

- Record the URL, access date and **license** first. No license = all rights reserved.
- Read only what is publicly served or published. Never bypass logins, paywalls, bot checks, obfuscation or DRM.
- Never copy the work's models, textures, audio, fonts or code into the prototype. Numbers you observed (FOV, step
  size, thresholds) are facts and may be reused; credit the source as inspiration. AGPL/GPL code: ideas only, unless the
  user accepts releasing their project under the same license.
- Screenshots and code excerpts of closed works stay in private project files, not in public repos.
- Separate **evidence** (seen) from **inference** (guessed) in every report.

## Steps

0. **Hook.** Ask (or infer and state) the one thing that moved the user: "像吉卜力的树林", "黑暗里会着火的微缩岛". The
   whole study serves this hook.
1. **Run and look.** Repo: clone shallow, follow README, screenshot with headless Chromium (Playwright, SwiftShader:
   `--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader`). Web: open it, play briefly, capture menu /
   start / climax. If the cloud network refuses the host, use the user's built-in browser on their computer.
2. **Recon the stack**, cheapest first:
   - repo docs (README, ARCHITECTURE, AGENTS, docs/), then git log / issues for pitfalls;
   - network request list → engine/library, model formats (glb/gltf), texture naming (Poly Haven `diff/nor/arm`),
     HDRI, fonts, audio;
   - keyword search in the served JS (property names, strings and numbers survive minification). Starter keywords:
     `PerspectiveCamera OrthographicCamera fov toneMapping toneMappingExposure ACES AgX shadowMap mapSize autoUpdate
     EffectComposer pass( bloom SSAO GTAO DOF Bokeh vignette grain outline Kuwahara fog InstancedMesh LOD
     frustumCulled onBeforeCompile ShaderMaterial uTime wind DataTexture Reflector WebGPU forceWebGL preload
     setPixelRatio quality` plus the hook's own words (fire, water, grass, tree…). Print ±200 characters around hits.
   - shaders: the style is almost always there.
   - Optional: REA (`npx rea-agents`) for logic questions, Electron apps and native binaries / Godot PCK / Unity
     bundles; not needed for "how is this look made" on the web.
3. **Report** → `REPORT.md`: header (source, date, license, access method), then
   **“好在哪里 → 对应手法” table (the core)**, then pipeline (engine/libs; models & formats; materials, lights,
   post chain in order; interaction; performance tricks), evidence vs inference, prototype notes, blockers.
4. **Technique list** → `TECHNIQUES.md`: one row per technique — 作用 / 证据位置 / 难度 ★–★★★ / 复现状态 ✅◐○ /
   可迁移到.
5. **Minimal prototype** → `proto/index.html` (single file; plain WebGL2 or three.js via a pinned CDN importmap; route
   the CDN to `node_modules` when testing offline):
   - reproduce only the hook; everything else is the cheapest stand-in (flat colors, primitives, procedural);
   - **every technique gets a toggle** (number keys + URL params) and the shot script makes an **ablation sheet**
     (techniques added one by one);
   - deterministic screenshots: `?t=<seconds>` fast-forwards and freezes; expose `window.__frames`;
   - verify: headless screenshot, 0 console errors, one input test (e.g. press a key, read a HUD value).
   - Look at every screenshot yourself before calling it done.
6. **Blockers → learning list → blueprints.** Each blocker = missing knowledge + suggested way to learn it. Package
   reusable parts with `blueprint_save` (see gameforge-modules) so `blueprint_list` finds them next time.

## Output layout

```
library/cases/<id>/            (or case-studies/<id>/ in the repo)
  case.json   REPORT.md   TECHNIQUES.md   proto/index.html   shots/   evidence/ (private)
```

## Report to the user

Lead with the hook and the 2–3 techniques that carry most of it (from the ablation sheet), attach the sheet, list the
blockers in one line each, and say which parts became blueprints.
