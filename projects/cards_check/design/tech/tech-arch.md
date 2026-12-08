---
id: TECH-ARCH
type: tech
title: 技术架构
status: review
owner: Claude
links: [SYS-DUEL, DATA-STRINGS]
refs: []
---

# 技术架构

## 概述

网页平台：纯 Canvas + ES 模块，320×180 像素画面，逻辑一回合一回合推进（不依赖时钟）。共用核心（引擎、输入含鼠标、数据与多语言、精灵、音频、界面、菜单）来自 gameforge；卡牌玩法在 game/ 下。

## 模块

| 模块 | 文件 | 职责 |
| --- | --- | --- |
| 规则 | game/cards.js | 一局、一场战斗、抽牌弃牌、伤害公式、敌人意图（[[SYS-DUEL]]） |
| 机器人 | game/bot.js | 聪明与随机两种打法，整局自动试玩、胜率统计 |
| 画面 | game/boot.js | 标题、战斗、奖励、结算 |
| 测试 | tests/test_duel.mjs、tests/bot_duel.mjs、tests/check_duel.mjs | 规则单元测试、自动试玩、关卡与数值验收 |

## 约定

- 数值和文字写在 design/ 的数据块里，代码只读表；界面文字走 [[DATA-STRINGS]]。
- 随机数都来自一局的种子，测试可重放。
