---
id: TECH-ARCH
type: tech
title: 技术架构
status: review
owner: 工匠
links: [DATA-STRINGS, SYS-UI, CORE-LOOP, SYS-BOOMERANG, SYS-WEEDS]
refs: []
---

# 技术架构

## 概述

网页平台：纯 Canvas + ES 模块，320×180 像素画面整数倍放大，不用构建工具。共用核心在 web/core（引擎、输入、数据、资产、音频、界面、标题与设置菜单），游戏自己的代码写在 code/，由 web_new 铺进 web/。

## 模块

| 模块 | 文件 | 职责 |
| --- | --- | --- |
| 启动 | code/game/boot.js | 标题画面，开始后进入花园；?bot=1 直接让机器人玩 |
| 玩法逻辑 | code/game/garden.js | 主角、回旋镖、杂草格子、计分计时，纯逻辑，Node 可跑（[[SYS-BOOMERANG]]、[[SYS-WEEDS]]） |
| 机器人 | code/game/bot.js | 读局面给出移动和投掷，供 ?bot=1 和自动试玩用 |
| 场景 | code/game/play.js | 花园场景（输入、绘制、HUD、暂停）和结算场景 |
| 测试 | code/tests/test_*.mjs、bot_mower.mjs | 单元测试和一局完整的自动试玩 |

## 约定

- 数值和文字写在 design/ 的文稿数据块里，导出到 web/data，代码用 Data.row("tuning", …) 读。
- 界面文字走 [[DATA-STRINGS]] 和 tr()，代码里不写死中文。
- tick() 只写逻辑，draw() 只画；投掷键位 J/X/空格 由 play.js 注册为 throw 动作（核心里空格同时属于 jump，而 jump 还含 W，不能直接用）。
