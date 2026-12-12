# 工坊美术风格清单（自由创作「美术风格」选项）

日期：2026-12-10　代码：`gameforge/forge/art_style.py`　技能：`gameforge/skills/gameforge-art-style`

## 盘点方法

逐个读了出资产的代码和技能（forge/char.py、voxel.py、vfx.py、ui.py、env.py、side_kit.py、lowpoly.py、toon.py、cloud.py，
技能 gameforge-pixel-assets、gameforge-3d-styles、gameforge-platformer），调色板目录 `gameforge/styles/`（只有 ember.json 一份），
素材库 `library/`（条目按资产类型分，没有独立的风格字段），以及云端 PR #2 分支上的 3D 计划 `docs/3D_ROLLOUT_PLAN.md`
和两套 three.js 工具包。结论：工坊现在能做 8 种可区分的风格，其中 6 种本机能出图，2 种只有云端任务接口。

## 清单

| id | 风格 | 本机能做吗 | 出资产的工具 | 技能 | 平台 | 对标 |
|---|---|---|---|---|---|---|
| `pixel` | 2D 像素（Endesga-32 色阶，ember 调色板） | 能 | char_render、voxel_render、vfx_render、ui_render、env_kit（横版另有 side_kit） | gameforge-pixel-assets | 网页、Godot | Enter the Gungeon / Celeste / Dead Cells |
| `voxel` | 体素 3D 像素（体素模型 → 像素图，另出 .vox / .gltf） | 能 | voxel_render（角色、特效、界面仍用像素工具） | gameforge-pixel-assets | 网页、Godot | Crossy Road |
| `lowpoly` | 低多边形 3D | 能 | lowpoly_render（glTF + 预览 + 像素版） | gameforge-3d-styles | Godot；网页用渲染图 | A Short Hike |
| `toon` | 卡通渲染 3D（Q 版、三段明暗、墨线、带动画） | 能 | toon_render | gameforge-3d-styles | Godot；网页用渲染图 | 风之杖 / Overcooked |
| `painted` | 彩绘 3D（three.js：墨线、笔触、泛光） | 工具包未进 main | kits/three/painted.js | gameforge-3d-painted | 只网页 | Hill Pass Trail 复现 |
| `tsl` | 风格化 PBR 3D（WebGPU/TSL，模拟驱动地面） | 工具包未进 main | kits/three/tsl-world.js | gameforge-3d-tsl | 只网页 | Kindle 复现 |
| `realistic` | 写实 | 只有任务接口 | cloud_generate style=realistic | gameforge-3d-styles | 任务文件 | 最后生还者 2 / 荒野大镖客 2 |
| `anime` | 二次元 | 只有任务接口（3D 角色可用 toon_render 顶） | cloud_generate style=anime | gameforge-3d-styles | 任务文件 | 原神 / 星穹铁道 |

不算风格的东西：横版的场景主题（meadow、ruins、storm、snow、desert、cavern）、塔防地图主题、界面材质，都是同一像素风格下的题材换皮；
镜头（追尾、环绕、MOBA、微缩）和玩法也是独立选项，与风格分开（沿用 3D 计划的判断）。

## 风格样例

每种风格在 `gameforge/styles/samples/<风格>/` 有一份纯美术演示：像素、体素、低多边形、卡通用工坊自己的工具渲染；彩绘 3D 和 TSL 是一个可拖动视角的 three.js 实时页面（面板里点「▶ 打开实时演示」），预览图由无头浏览器截取；写实和二次元依赖云端，暂为标明「占位预览」的说明卡，接入服务商后换成真样例。自由创作里选中风格即显示。重做样例：`style_sample style=<风格|all> rebuild=true`。

## 选了风格之后发生什么

1. `project.json` 写入 `art_style`；`design/content/art-style.md`（ART-STYLE，风格圣经的种子）写入风格说明、资产方案、工具与技能、验收项，
   「项目补充」一节留给项目自己的细则，换风格时保留。
2. 项目记忆记一条决定「美术风格定为…」，换风格时替换。
3. 工匠每轮的指令里多一节「美术风格」：资产方案、工具、技能、验收、不许混入的其他风格。
4. 每批资产后 `art_style_check` 按文件判断每个资产文件夹属于哪种风格，结果写进 `assets/style_check.txt`，QA 资产关一并读取；
   用户同意的偏离写进「项目补充」即放行。
5. 不选风格时一切照旧。

## 待定事项

- painted、tsl 两项在 PR #2 合并前只能“记下方向”，选了也没法出 3D 画面；合并后清单自动变为可用。
- 写实、二次元在选定云端服务商前只能写任务文件，先用占位资产推进。
- 换风格后旧资产会被风格检查判为偏离，工匠不删文件，需要用户决定是重做还是写进「项目补充」保留。
