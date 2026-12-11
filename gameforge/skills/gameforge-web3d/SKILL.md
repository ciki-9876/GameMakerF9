---
name: gameforge-web3d
description: Start, build and check a 3D game that runs in the browser (three.js) with the gameforge web3d core — pick the look (painted or tsl), the camera (chase, orbit, moba, diorama) and the genre pack (drive = driving survival, arena = three-lane MOBA map) as three separate choices, make models with Blender recipes (blender_build) and check, preview or recolour any GLB (model_check, model_preview, model_override). Use when the user wants a 3D game, a 3D look, a 3D model or vehicle, or asks about Blender.
---

# 网页 3D 游戏（web3d）

3D 只走网页平台：项目 `platform: web` + `render: web3d`。三个选项互相独立，别把它们混成一个“风格”：

| 选项 | 取值 | 是什么 |
|---|---|---|
| `style3d` | `painted` | 手绘感：墨线、油画笔触（Kuwahara）、泛光、卡通分层树、湿润 PBR 路面（WebGL）。技能 gameforge-3d-painted |
| | `tsl` | 风格化 PBR：多层程序纹理混合、格子模拟（迷雾、火、领地）写进数据纹理、反射水面、团簇树、后期链（WebGPU，自动退回 WebGL2）。技能 gameforge-3d-tsl |
| `camera` | `chase` `orbit` `moba` `diorama` | 追尾 / 环绕 / 刀塔式高俯角 / 微缩（窄视角远距离）。微缩只是镜头，不是风格 |
| `genre` | `drive` `arena` | 玩法包：驾驶求生（默认 painted + chase）、三路对推地图（默认 tsl + moba） |

## 开一个 3D 项目

1. `project_new`：`genre: drive|arena`，需要时再给 `style3d`、`camera`（不给就按玩法包默认）。模板模式不问用户，直接用默认值。
2. `project_build`：资产（含 `specs/blender/*.json` 的模型）→ 设计导出 → `web_new` 组装 `web/`（核心 + 两个风格工具包 + 玩法包 + 项目自己的 `code/` + 模型 + 离线 three.js）→ QA。
3. 验证：`web_test`（Node 里跑 `game/logic.js` 的单测、机器人和 `check_*.mjs`）、`web_run`（无头浏览器跑 S 秒，零报错）、`web_screenshot`（3D 截图 1280×720）。3D 无头运行用软件渲染，`web_run` 一次约 10–60 秒，截图更慢，不要连着跑很多次。
4. 导出：`web_export` 出 zip，three.js 已打包在 `vendor/three/`，断网也能玩。

## 写玩法代码

- 页面入口是 `core/engine3d.js`。`game/boot.js` 默认导出 `{ scene, async init(ctx), update(dt, ctx), render(ctx), bot?(ctx, dt), state?(ctx) }`。`ctx` 里有 `Q`（网址参数）、`Data`、`tr`、`hud`（DOM 面板和提示条）、`asset(name)`、`t`。
- 规则写在 `game/logic.js`，不要 import three，这样 Node 测试和 QA 检查能直接跑。数值放设计文稿的数据表（drive 用 DATA-DRIVE，arena 用 DATA-ARENA），代码只读表。
- 界面文字走 `tr()` 和字符串表（DATA-STRINGS），代码里不写中文字面量。HUD 用 DOM（`ctx.hud.panel(css, html)`），不在画布上画字。
- 自己的文件放 `projects/<p>/code/`（和 `web/` 同路径，比如 `code/game/boot.js`），`web/` 每次重建。
- 风格工具包用 importmap 名字导入：`gf/painted`、`gf/tsl`；three.js 用 `three`、`three/webgpu`、`three/tsl`、`three/addons/…`。

## 模型：Blender 配方

- 先 `blender_status`。没有就 `blender_setup`（装 bpy 5.3.1 到 `.tools/bpyenv`，要 Python 3.13，约 400 MB，问过用户再装）。
- `blender_recipes` 看现有配方和参数：`vehicle_rv`（房车：颜色、车身字、遮阳篷/行李架/太阳能板等开关、做旧程度）、`building_shack`（小屋：尺寸、屋顶形状、窗数、门廊、招牌、烟囱）、`tree_cluster`（树：圆冠/松树/枯树、高度、颜色）。
- 项目里写 `specs/blender/<name>.json`：`{"name", "recipe", "subtype", "budget_tris", "params": {…}}`，`blender_build` 出 `assets/<name>/<name>.glb`，附带参数、检查报告和预览图。
- 改模型按成本从低到高：只换颜色或粗糙度用 `model_override`（秒级，不重跑）；改尺寸、开关部件就改 params 重跑 `blender_build`；要加新部件再改配方脚本（`gameforge/blender/recipes/`，公共函数在 `blender/gflib.py`）；外来 GLB 用 `model_check` 看朝向、单位、命名。
- 约定：Blender Z 朝上、车头朝 −Y，导出后是 three.js 的 +Z 朝前，单位米；车轮是独立物体 `wheel_*`，前轮 `wheel_FL/FR`，原点在轮心；材质名稳定（paint、glass、trim…），`model_override` 靠名字改色。
- 人物和动物用脚本建不好：走 AI 3D 服务（cloud_generate，要 Key）或 CC0 开源素材，导入后先 `model_check`。

## 素材库

3D 模型和 2D 资产在同一个素材库里（`type: model`）。`library_add` 会记下三角形数、尺寸、部件、材质、做它用的 Blender 配方和风格；`library_use` 会把配方一起放进新项目的 `specs/blender/`，所以拿过去还能改参数重建。跨风格取用时会提示“没在这个风格下检查过”，只提示不拦。
