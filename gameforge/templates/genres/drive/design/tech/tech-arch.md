---
id: TECH-ARCH
type: tech
title: 技术架构
status: draft
owner: 工匠
links: [DATA-STRINGS, SYS-UI, CORE-LOOP, DATA-DRIVE]
refs: []
---

# 技术架构

## 概述

网页 3D（three.js），由 gameforge 的 web3d 核心组装：core/engine3d.js 负责启动、主循环和检查协议（?check、?shot、?bot），core/data.js 读设计文稿导出的表和字符串。画面风格、镜头、玩法是三个独立选项，写在 project.json 的 style3d、camera、genre 里。默认 painted 风格（kits/painted.js：墨线、油画笔触、泛光、卡通树、湿润路面）+ chase 镜头。

## 模块

| 模块 | 文件 | 职责 |
| --- | --- | --- |
| 规则 | game/logic.js | 油量、搜刮、到达判定，不依赖 three.js，Node 里能测 |
| 场景与玩法 | game/boot.js | 公路、地形、植被、道具、营地、载具和镜头 |
| 载具模型 | specs/blender/vehicle.json | Blender 脚本配方，构建时出 assets/vehicle/vehicle.glb |
| 检查 | tests/check_drive.mjs | 关卡和数值两道 QA 关 |

## 约定

- 数值和文字写在 design/ 的文稿数据块里，导出成数据表，网页版的 data/ 里只读表。
- 界面文字走 [[DATA-STRINGS]] 和 tr()，代码里不写死中文。
- 每个系统配一个 tests/test_<系统>.mjs；需要自动试玩时写 tests/bot_<名字>.mjs。
- 模型走 Blender 脚本配方（specs/blender/），不在页面里手拼复杂模型。
