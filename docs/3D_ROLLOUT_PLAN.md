# 3D 风格进工坊 · 迭代落地计划

> 起因：拆解实验（PR #2 `case-studies/`）已经把两种 3D 画面做法封装成工具包和技能，并用房车末世、三路 MOBA 两个新题材验证过可迁移。这份计划把它们正式接进工坊：项目能选 3D，素材库能管理、预览和编辑 3D 资产。
> 上位文档：[ITERATION_PLAN.md](ITERATION_PLAN.md)。阶段字母、双后端验收、双模式原则等通用要求沿用那份文档，这里不重复。

## 0. 结论摘要

1. **末路房车和 MOBA 是两种风格，但“视角”不是风格的一部分。** 正确的模型是三个互相独立的选项：**画面风格 × 镜头 × 玩法类型**。
   - 风格 `painted`（手绘感）：WebGL + 墨线 + Kuwahara 笔触 + 卡通分层树 + 湿润 PBR 路面 + 泛光。适合户外、公路、开放场地。
   - 风格 `tsl`（风格化 PBR + 模拟驱动地面）：WebGPU/TSL，多层程序纹理混合、写进数据纹理的格子模拟（火、战争迷雾、领地）、反射水面、粒子和后处理链。适合策略、MOBA、桌面沙盘。
   - 镜头 `chase`（追尾）、`orbit`（环绕）、`moba`（俯视斜角）、`diorama`（微缩）是独立参数。两套工具包都能换镜头，比如 painted 也能用俯视，tsl 也能做追尾。用户已经指出“微缩只是镜头语言”，这里沿用这个判断。
   - 理由：两者的差别在渲染管线和材质思路（一个后期绘画化，一个材质与模拟节点化），换题材时这部分整体跟着走；而镜头在两次迁移里都是单独换的（MOBA 只加了一个 `camRig` 模式，没碰渲染）。
2. **3D 先只走网页平台。** 新增渲染层 `web3d`，和现有 2D Canvas 网页版、Godot 并列。Godot 3D 已有 lowpoly/toon 出 glTF 的能力，暂不扩展。
3. **3D 资产的主力管线是 Blender 脚本。** 房车实验证明 `bpy` 脚本建模明显好于在页面里拼几何体。素材库把“脚本 + 参数”当成 3D 资产的配方，改参数就重跑脚本，这和 2D 角色配方“改槽位重渲染”是同一种体验。
4. **3D 和 2D 共用一个素材库。** 同一套条目结构、同一个取用流程，只是 `type: model` 多了子类型、预览方式和配方种类。
5. **排期：新开 H 阶段“3D 风格”，约 9–12 天。** 后端部分可以在 A1–A3 完成后与 B、C 并行；面板部分要等本机的面板布局改版合并后再做。

## 1. 现状盘点

| 已有 | 在哪 | 能直接用吗 |
|---|---|---|
| painted 工具包 | `gameforge/kits/three/painted.js` | 能，房车已验证 |
| tsl 工具包 | `gameforge/kits/three/tsl-world.js` | 能，MOBA 已验证 |
| 两个技能 | `gameforge/skills/gameforge-3d-painted`、`gameforge-3d-tsl` | 能，但还没接工坊工具 |
| Blender 脚本建模 | `case-studies/transfer/rv-wasteland/blender/build_rv.py` | 能跑，是单个案例，没有通用入口 |
| 单文件打包 | `case-studies/tools/inline_kit.py` | 能，three.js 还走 CDN |
| 低多边形 / 卡通角色出 glTF | `forge/lowpoly.py`、`forge/toon.py` | 给 Godot 用，网页 3D 可复用产物 |
| 云端 3D 生成接口 | `forge/cloud.py`（`cloud_generate` mesh3d 只留接口，`cloud_import` 有三角形预算检查） | 接口在，服务商未选 |
| 素材库 | `forge/library.py`，`type` 已有 `model` | 只存文件，没有 3D 预览和编辑 |
| 资产工作台 | `studio/workbench.py` | 全是 2D：角色槽位、道具、特效、UI、瓦片、音频 |
| 网页平台 | `forge/web_tools.py` + `templates/web_forge` | 只有 2D Canvas 核心 |

## 2. 项目类型与模板

### 2.1 project.json 新字段

```json
{
  "platform": "web",
  "render": "web3d",
  "style3d": "painted",
  "camera": "chase",
  "genre": "drive"
}
```

- `render`：`canvas2d`（默认，现有行为）或 `web3d`。不填就是 2D，老项目不受影响。
- `style3d`：`painted` 或 `tsl`。只在 `web3d` 下有效。
- `camera`：`chase`、`orbit`、`moba`、`diorama`、`fps`（`fps` 先留位，H 阶段不做）。
- `genre`：3D 玩法包名，见下表。

### 2.2 首批 3D 玩法包（templates/web3d/）

| 玩法包 | 默认风格 | 默认镜头 | 来源 | 最小可玩内容 |
|---|---|---|---|---|
| `drive` 驾驶/公路生存 | painted | chase | 房车末世 | 可驾驶载具、道路、拾取物、燃料/目标点、自动驾驶测试机器人 |
| `arena` 俯视策略/MOBA | tsl | moba | 三路 MOBA | 点击移动英雄、兵线、塔、战争迷雾、小地图、测试机器人 |
| `explore` 第三人称探索 | painted | orbit | 水灵救狐 v2 的角色控制 | 走跑跳角色、可交互物、昼夜 |

目录结构：

```
templates/web3d/
  core/            three 工具包副本（painted.js、tsl-world.js）、输入、HUD、存档、资产加载
  packs/drive/     玩法包代码 + 默认场景 + check_*.mjs
  packs/arena/
  packs/explore/
  vendor/three/    固定版本的 three（0.187），离线可玩，替代 CDN
```

`vendor/three` 解决“试玩要联网”的问题：导出时把 three 本身也打进单文件或 zip。

### 2.3 模式差异（沿用双模式原则）

- **模板模式（agent.md）**：一句话 → 选玩法包，风格和镜头用表里的默认值，不问用户。
- **自由创作（pro.md）**：三个轴都可以单独选或换，允许“painted + moba”这类组合；工匠可以直接调用两个工具包的全部部件。

## 3. 3D 资产的数据模型

沿用 `WORKSHOP/library/items/<id>/{meta.json, files/, recipe/}`，只扩展字段，不新建库。

```json
{
  "type": "model",
  "subtype": "vehicle",
  "scene": "prop",
  "files": ["rv.glb", "preview_front.png", "preview_34.png", "turntable.webp"],
  "model": {
    "format": "glb",
    "tris": 14495,
    "bbox": [2.6, 3.1, 7.4],
    "up": "y", "forward": "+z", "unit": "m",
    "materials": ["paint", "glass", "chrome", "rubber"],
    "parts": ["body", "wheel_FL", "wheel_FR", "wheel_RL", "wheel_RR", "wheel_ML", "wheel_MR"],
    "vertex_colors": true,
    "anims": [],
    "style3d": ["painted"]
  },
  "recipe": { "kind": "blender", "script": "build_rv.py", "params": "params.json" }
}
```

- `subtype`：`static`（树石建筑）、`vehicle`（带 `wheel_*` 部件）、`character`（带骨骼和动作）、`prop`。
- `parts` 和命名约定是工具包能自动装配的前提：`vehicleFromGLB` 认 `wheel_*`，以后角色认骨骼名。
- `style3d` 标记这个资产在哪种风格下验收过；跨风格取用时提示“未在该风格下检查”。
- 配方种类（`_recipe` 的 kind）新增 `blender`。已有的 `lowpoly`、`toon` 照旧，`cloud`（AI 生成）作为导入来源记录在 `recipe.kind = "import"` 里，附来源和许可证。

### 3.1 Blender 脚本配方的约定

```
recipe/
  build.py        脚本，顶部有 PARAMS 字典
  params.json     本次使用的参数（覆盖 PARAMS）
  schema.json     参数说明：类型、范围、分组、中文名，供面板生成表单
```

- 脚本统一入口：`python build.py --params params.json --out out.glb [--preview dir]`。
- 坐标约定：Blender Z 朝上、车头朝 −Y，导出后是 three.js 的 +Z 朝前。
- 颜色用顶点色 `Col` 和命名材质两条路：顶点色负责做旧，命名材质负责可换色。

## 4. 预览

在素材库详情里加一个 3D 查看器（three.js 单页，读 GLB）：

- 拖拽旋转、滚轮缩放、自动转台。
- 显示模式切换：材质、线框、法线、顶点色、UV 棋盘格。
- 光照预设：中性棚拍、两种风格各自的场景光（直接用工具包的 `createPainted` / `createWorld`），所见即所得。
- 参照物：1.8 米人形剪影和地面网格，看比例。
- 信息条：三角形数、包围盒、材质数、部件列表；超预算标红。
- 后端同时生成静态预览图（三视角 PNG + 转台 webp），列表缩略图和非面板环境（OpenCode、对话里）用这些图。

**⚠️ 碰面板前端**：查看器组件和素材库详情页的改动在 `studio/web/`。后端的预览图生成不碰前端。

## 5. 编辑

按改动成本从低到高分四层，每层都走现有的“预览 → 应用（快照）→ 可回退”流程。

| 层 | 改什么 | 怎么做 | 要不要重跑 Blender |
|---|---|---|---|
| 1 材质覆盖 | 某个命名材质的颜色、粗糙度、金属度 | 写进 `meta.model.overrides`，加载时套用；也可以烘进 GLB | 不用，秒级 |
| 2 参数化 | 尺寸、颜色方案、部件开关（如车顶行李架、遮阳篷、轮子数） | 按 `schema.json` 生成表单 → 改 `params.json` → 后台重跑脚本 | 要，房车约 20–40 秒 |
| 3 脚本改写 | 加新部件、改造型 | 工匠（Agent）改 `build.py`，同样出预览再应用 | 要 |
| 4 替换导入 | 换成外部 GLB（AI 生成、开源素材、用户自己建的） | `cloud_import` 的检查（三角形预算、朝向、单位、命名）+ 许可证登记 | 不用 |

新增工具（MCP + SKILL.md，两种后端都能调）：

- `blender_build(item_or_path, params)`：重跑脚本，出 GLB 和预览图，返回检查报告。
- `model_check(glb)`：三角形、包围盒、朝向、单位、部件命名、材质数、顶点色、动画是否齐全。
- `model_preview(glb, style3d?)`：按指定风格的光照出三视角图和转台。
- `model_override(item, material, color…)`：第 1 层编辑。
- 工作台新增 `kind: model3d`，复用现有的预览/应用任务和快照。

**⚠️ 碰面板前端**：参数表单、材质色块、部件开关、重跑进度条在 `studio/web/`。工具层和工作台后端不碰前端，可以先做，先在对话里用。

## 6. 和 2D 素材库怎么统一

- **同一个库、同一套条目、同一套取用。** `library_list/use/add/offer` 不分 2D 3D，按 `type` 和 `subtype` 过滤。
- **同一种配方心智。** 2D 角色 = 槽位配方 → 渲染；3D 资产 = 脚本参数配方 → Blender。面板上都叫“配方”，都是“改了再生成”。
- **3D 可以产出 2D。** 已有的 lowpoly/体素出像素图路线扩展到任意 GLB：`model_preview` 加一个“按像素风格渲染八方向精灵”的选项，于是一个 3D 资产可以同时供 2D 项目使用。
- **取用时做风格检查。** 3D 资产进 2D 项目、或 painted 资产进 tsl 项目时，只提示不拦截。
- **库界面的分区**：素材库现有的分类页加“3D 模型”分类，详情页按 `type` 切换 2D 预览或 3D 查看器。**⚠️ 碰面板前端。**

## 7. 排期

### 7.1 新增 H 阶段：3D 风格

| 编号 | 内容 | 碰前端 | 工作量 | 模型 / 强度 |
|---|---|---|---|---|
| H1 | 三轴字段（render/style3d/camera），`project_new`、`web_new` 认 web3d；`templates/web3d/core` + vendor three 离线化 | 否 | 1.5 天 | Opus 5.5 high（架构） |
| H2 | 玩法包 `drive`、`arena`（从两个迁移原型整理），各带 `check_*.mjs` 和测试机器人；`web_run/test/screenshot/export` 支持 3D（截图走 WebGL2 回退） | 否 | 2.5 天 | Sonnet 5.5 high |
| H3 | Blender 管线通用化：`blender_build`、`model_check`、`model_preview`；脚本配方约定 + 2–3 个示例配方（载具、建筑、树） | 否 | 2 天 | Sonnet 5.5 high；配方美术 Opus 5.5 high |
| H4 | 素材库 3D 数据模型、`blender` 配方种类、`model_override`、工作台 `kind: model3d`、3D→2D 精灵渲染 | 否 | 1.5 天 | Sonnet 5.5 high |
| H5 | 面板：3D 查看器、参数表单、素材库 3D 分类、新建项目时的风格和镜头选择 | **是** | 2 天 | Sonnet 5.5 high |
| H6 | 技能和提示词：两个 3D 技能接上工具；pro.md / agent.md 加 3D 分支；`explore` 玩法包可选 | 否 | 1 天 | Sonnet 5.5 medium |
| H7 | 双后端验收 + PROGRESS.md | 否 | 0.5–1 天 | — |

合计约 9–12 天，其中面板部分 2 天。

### 7.2 和 A、B、C 的关系

```
A1–A3（记忆、决定台账、需求单）
   │
   ├──► B 实验与不变量（不依赖 H）
   ├──► C 美术与音频（风格圣经的格式要给 3D 留位，见下）
   └──► H1 → H2 ─┐
        H3 → H4 ─┼──► H6 → H7
   面板布局改版合并 ──► H5 ─┘
```

- **H 依赖 A1–A3**：3D 项目更长、资产更多，要先有记忆不截断和决定台账，否则选过的风格、镜头会在长会话里丢。
- **H 和 B 互不依赖**：B 只在网页 2D 上验证；B 的实验框架（`experiment_run`）做完后可以顺带用来比较两种风格。
- **H 和 C 有一个接口要对齐**：C 的风格圣经（`style_bible`）要能写 3D 条目（风格、调色、光照预设、描边粗细、三角形预算），`style_check` 留一个 3D 分支由 H 实现。建议 C 开工时就把字段定下来，避免返工。
- **H5 要等面板布局改版**：本机另一个线程正在改面板布局，H5 必须在它合并之后开始，以免冲突。H1–H4 和 H6 都不碰 `studio/web/`，可以先做，期间在对话里用工具和预览图。
- **D《烬塔》垂直切片不受影响**：《烬塔》是 2D，H 不进它的关键路径。

### 7.3 建议顺序

1. A1–A3 完成后开 H1、H3（两人或两线程并行）。
2. H2、H4 跟上。
3. C 定风格圣经字段时同步 3D 部分。
4. 面板布局改版合并后做 H5。
5. H6、H7 收尾。

## 8. 验收

每项都要在 Claude Code 和 OpenCode 两个后端各跑一遍（面板里跑，时间、步数、费用记进 PROGRESS.md）。

| 验收任务 | 通过标准 |
|---|---|
| “做一个末日公路开房车捡物资的网页游戏” | 模板模式选到 `drive` + painted + chase；能玩；QA 通过；单文件导出断网可玩 |
| “做一个三路推塔的小地图，俯视视角” | 选到 `arena` + tsl + moba；英雄、兵线、塔、迷雾都在；测试机器人通过 |
| 自由创作：“painted 风格，但用 MOBA 视角” | 能组合，不报错，截图符合风格 |
| 素材库：“把房车改成军绿色，去掉遮阳篷” | 走第 2 层参数编辑；出预览；应用后有快照可回退；GLB 检查通过 |
| 素材库：“导入这个 GLB 当敌方载具” | `model_check` 报出朝向、单位、命名问题并给修正建议 |
| 3D 转 2D：“把这棵树出成像素精灵给《烬塔》用” | 出八方向精灵；通过 2D 资产自检 |
| 回归 | 现有 2D 网页、Godot 项目的测试和 QA 全部照旧通过 |

自动化测试放在 `gameforge/tests/test_web3d.py`、`test_blender.py`、`test_library_3d.py`。Blender 相关测试在没装 `bpy` 时跳过而不是失败。

## 9. 风险

| 风险 | 影响 | 对策 |
|---|---|---|
| 本机 Mac M1 上 `bpy` 的安装（PyPI 有 macOS arm64 轮子，但没在你的机器上试过；装完约 400MB，本机磁盘紧） | H3 在本机不能跑 | H3 开工前先在本机试装；不行就用已装好的 Blender.app 命令行模式（`blender -b -P`），或者只在云端跑 Blender |
| WebGPU 在部分浏览器不可用 | tsl 风格画面降级 | 工具包已自动退回 WebGL2，验收截图就在回退模式下做 |
| 有机体角色（人、动物）用脚本建不好 | `character` 子类型质量上不去 | 需要 AI 3D 服务或开源素材打底，见拍板项 3 |
| OpenCode 免费模型写 3D 代码出错率高 | 双后端验收不过 | 模板模式下尽量只填参数、少写代码；技能里给完整页面骨架 |
| three.js 版本升级打破工具包 | 老项目坏掉 | vendor 固定版本，项目记录 three 版本号 |
| 3D 资产文件大 | 仓库和库体积膨胀 | 默认三角形预算；GLB 不进公开仓库，只进素材库 |

## 11. 实施进度（2026-12-10，云端线程，PR #2）

已做（不碰面板前端，不碰 server.py、提示词和记忆模块）：

- **H1**：`project_new` 认 `render` / `style3d` / `camera`，玩法包按默认值填；`web_new` 识别 web3d，组装 `templates/web3d`（`core/engine3d.js` 的 check / shot / bot 协议、`core/data.js`）+ 两个风格工具包 + 玩法包 + 项目 `code/`；three.js 0.187.0 第一次用时从 npm 取到 `.tools/three/`（校验 sha512），每次只拷贝游戏实际 import 到的文件（约 20 个）进 `vendor/three/`，导出的 zip 断网能玩。`web_run` / `web_screenshot` 对 3D 用软件渲染，页面用 `__hold` / `__done` 把 load 事件挂住，等 GPU 异步工作做完再取结果。
- **H2**：玩法包 `drive`（房车末世移植，规则在 `game/logic.js`，DATA-DRIVE 数值表，单测 4 个、机器人、关卡和数值两道检查）和 `arena`（三路地图移植，布局和兵线对推规则在 `game/logic.js`，DATA-ARENA 数值表，单测 4 个、机器人、两道检查）。两个新建项目 QA 都是 9/9。
- **H3**：`forge/blender.py`：`blender_status`、`blender_setup`、`blender_recipes`、`blender_build`、`model_check`（不用 Blender，直接读 GLB）、`model_preview`（无头浏览器出 6 格预览图）、`model_override`。配方 `vehicle_rv`、`building_shack`、`tree_cluster`，公共函数 `blender/gflib.py`。`project_build` 会构建 `specs/blender/*.json`，没有 Blender 时跳过、玩法包退回简易模型。另有交互查看器 `templates/web3d/viewer/`（拖拽旋转，1–5 切换材质、线框、法线、顶点色、UV 棋盘格），H5 可以直接嵌进面板。
- **H4（部分）**：素材库 `type: model` 入库时记下 3D 信息（`meta.model`），配方种类加 `blender`，取用时配方一起拷贝，跨风格取用给提示。
- **H6（部分）**：新技能 `gameforge-web3d`，素材库技能补了 3D 一节。提示词（pro.md / agent.md）没动，等阶段 A 的线程改完再加。
- 测试：`gameforge/tests/test_web3d.py` 12 个，全套 53 个通过。

还没做：工作台 `kind: model3d`（studio/workbench.py）、3D→2D 精灵渲染、H5 面板、提示词里的 3D 分支、H7 双后端验收。本机还没试装 bpy。

## 10. 拍板记录（已全部定下）

1. ~~3D 是否只走网页~~：已定（12-10），先只走网页，Godot 3D 以后再排。
2. ~~新建项目的默认风格~~：已定（12-10），按玩法包给默认值，不设全局默认。
3. ~~人物和动物怎么来~~：已定（12-10），AI 3D 服务商和 CC0 开源素材两条路都支持（服务商只留接口，等 Key）。
4. ~~H 阶段放在哪~~：已定（12-10），A1–A3 之后与 B、C、D 并行。
5. ~~Blender 在哪跑~~：已定（12-10），本机和云端都支持；H3 开工前先在本机试装 bpy。
