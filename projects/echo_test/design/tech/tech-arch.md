---
id: TECH-ARCH
type: tech
title: 技术架构
status: draft
owner: 工匠
links: [DATA-STRINGS, SYS-UI, CORE-LOOP]
refs: []
---

# 技术架构

## 概述

Godot 4.7，320×180 像素画面整数倍放大。工程由 gameforge 共用核心组装，没有题材模板。已经有的：数据（Data，读 godot/data 下由设计文稿导出的表）、事件总线（Events）、音频（Audio）、存档（Save）、设置（Settings）、多语言（Loc）、打击手感（Feel）、界面套件和主题、标题与设置菜单、对白运行器（.dlg）、无头测试运行器。

## 模块

| 模块 | 文件 | 职责 |
| --- | --- | --- |
| 起始场景 | scenes/main.gd | 主角在空房间里走动，正式玩法写好后替换 |
| 冒烟测试 | tests/test_smoke.gd | 数据、主场景、界面字符串都能加载 |

## 约定

- 数值和文字写在 design/ 的文稿数据块里，导出到 godot/data，代码只读表。
- 界面文字走 [[DATA-STRINGS]] 和 tr()，代码里不写死中文。
- 每个系统配一个 tests/test_<系统>.gd；需要自动试玩时写 tests/bot_<名字>.gd。
