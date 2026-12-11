---
id: TECH-ARCH
type: tech
title: 技术架构
status: draft
owner: 工匠
links: [DATA-STRINGS, SYS-UI, CORE-LOOP, DATA-ARENA]
refs: []
---

# 技术架构

## 概述

网页 3D（three.js WebGPU + TSL 节点，没有 WebGPU 时退回 WebGL2），由 gameforge 的 web3d 核心组装：core/engine3d.js 负责启动、主循环和检查协议（?check、?shot、?bot），core/data.js 读设计文稿导出的表和字符串。画面风格、镜头、玩法是三个独立选项，写在 project.json 的 style3d、camera、genre 里。默认 tsl 风格（kits/tsl-world.js：多层程序 PBR 地面、网格场模拟、反射水面、团簇树、粒子、后期链）+ moba 镜头。

## 模块

| 模块 | 文件 | 职责 |
| --- | --- | --- |
| 布局与规则 | game/logic.js | 三路、河、基地、野区的布局，兵线对推规则，不依赖 three.js，Node 里能测 |
| 场景与玩法 | game/boot.js | 地面刷图、河、树林、塔和水晶、小兵、英雄、迷雾、小地图、镜头 |
| 检查 | tests/check_arena.mjs | 关卡（布局公平、连通）和数值（兵线僵持、英雄能推塔）两道 QA 关 |

## 约定

- 数值和文字写在 design/ 的文稿数据块里，导出成数据表，网页版的 data/ 里只读表。
- 界面文字走 [[DATA-STRINGS]] 和 tr()，代码里不写死中文。
- 每个系统配一个 tests/test_<系统>.mjs；需要自动试玩时写 tests/bot_<名字>.mjs。
- 模型走 Blender 脚本配方（specs/blender/），不在页面里手拼复杂模型。
