---
id: TECH-ARCH
type: tech
title: 技术架构
status: review
owner: Claude
links: [SYS-MOVEMENT, LEVEL-PLATFORM, DATA-PLAYER]
refs: [Celeste, TowerFall]
---

# 技术架构

## 概述

Godot 4.7，320×180 像素画面整数倍放大。工程由 gameforge 框架模板（共用核心）加“横版平台”题材包组装而成；所有数值和关卡都来自设计文稿，美术和音效由 gameforge 从配方生成。

## 模块

| 模块 | 文件 | 职责 |
| --- | --- | --- |
| 共用核心 | core/*.gd（自动加载） | 信号总线、数据表、存档、音频、设置、本地化、手感 |
| 物理 | world/pixel_body.gd | 整数像素移动、跳跃辅助、瓦片碰撞（[[SYS-MOVEMENT]]） |
| 关卡 | world/level.gd | 读关卡布局，自动拼接地形、视差背景、装饰，生成实体，固定 60 Hz 推进 |
| 实体 | entities/hero.gd, critter.gd, firefly.gd, lantern.gd | 主角、敌人、萤火、灯笼与神龛 |
| 流程 | scenes/main.gd, title.gd | 关卡切换、对白、横幅、结算、暂停 |
| 界面 | ui/hud.gd, menu.gd, dialogue_box.gd | HUD、菜单、对话框 |
| 测试 | tests/*.gd | 单元测试与试玩机器人 |

## 数据流

1. 设计文稿里的 data 表（主角、敌人、字符串、手感）由 design_export 导出到 godot/data/*.json。
2. 关卡工具 platformer_levels 读 [[DATA-PLAYER]] 的数值，生成关卡并逐跳模拟检查，写入 [[LEVEL-PLATFORM]] 文稿；导出时变成 levels.json。同时写出 routes.json（每个落脚点的下一步走法，试玩机器人用）和 movement.json（跳跃指标，引擎测试对照用）。
3. 美术：side_kit（地形、视差、装饰、萤火、灯笼、神龛）、侧视角色（体素渲染成像素）、UI 套件、特效、音效和音乐，都由 project_build 从 specs/ 里的配方生成，godot_import 复制进工程。

## 确定性

关卡工具（Python）和引擎（GDScript）用同一套整数像素算术：同样的运算顺序、`>>4` 取瓦片、四舍五入远离零、`move_toward`，固定步长 1/60 秒。引擎用累加器按真实时间推进固定步数，顿帧和慢动作只改变推进速度，不改变每一步的结果。所以工具规划的路线在游戏里逐帧重放，机器人能按它通关。

## 测试

- test_movement：跳跃指标与 movement.json 逐像素一致；土狼时间、跳跃缓冲、顶角修正、单向平台。
- test_level：地形拼接规则、每关构建后的实体数量、路线规划从起点通到神龛。
- bot_platformer：按路线规划实际玩通全部关卡，统计倒下、受伤、萤火、用时。
