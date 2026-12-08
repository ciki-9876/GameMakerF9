---
id: TECH-ARCH
type: tech
title: 技术架构
status: review
owner: Claude
links: [SYS-TD, DATA-STRINGS]
refs: []
---

# 技术架构

## 概述

网页平台：纯 Canvas + ES 模块，320×180 像素画面，逻辑固定 60 Hz 一步。共用核心（引擎、输入含鼠标、数据与多语言、精灵、音频、界面、菜单）来自 gameforge；塔防的玩法在 game/ 下。

## 模块

| 模块 | 文件 | 职责 |
| --- | --- | --- |
| 规则 | game/td.js | 地图解析、波次、敌人寻路、塔的瞄准与升级、弹道、金币与生命（[[SYS-TD]]） |
| 机器人 | game/bot.js | 自动试玩：按覆盖路面多少选位，混搭塔型，必要时升级 |
| 画面 | game/boot.js | 标题、地图绘制、顶栏、光标与射程圈、结算 |
| 测试 | tests/test_td.mjs、tests/bot_td.mjs、tests/check_td.mjs | 规则单元测试、三张图自动试玩、关卡与数值验收 |

## 约定

- 数值和文字写在 design/ 的数据块里，代码只读表；界面文字走 [[DATA-STRINGS]]。
- 游戏逻辑只在 tick() 里推进，Node 里也能跑。
