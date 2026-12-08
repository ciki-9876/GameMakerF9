---
id: TECH-ARCH
type: tech
title: 技术架构
status: approved
owner: Claude
links: [SYS-COMBAT, LEVEL-ROOMS, SYS-UI, SYS-META]
refs: [Godot 4.7]
---

# 技术架构

## 概述

Godot 4.7，320×180 像素视口整数缩放。所有玩法数值来自设计文稿里的数据表，由 `design_export` 导出到 `godot/data/`；美术由配方渲染到 `assets/` 再由 `godot_import` 拷入。

## 模块

| 模块 | 位置 | 职责 |
| --- | --- | --- |
| Events / Data / Save / Audio / Settings / Loc / Meta / Game | godot/core | 信号总线、数据表、存档、音频总线、设置、多语言（[[SYS-UI]]）、局外成长（[[SYS-META]]）、局内状态 |
| Actor / Health / Hitbox / Hurtbox | godot/core | 角色基类、生命、攻防判定（[[SYS-COMBAT]]） |
| Player / Enemy / Pickup / Chest / NPC | godot/entities | 数据驱动的实体 |
| Room | godot/world | 按文字布局建房间（[[LEVEL-ROOMS]]） |
| HUD / 对白 / 菜单 / 祭坛 | godot/ui | 界面、对白运行器、通用菜单（标题、暂停、设置）、余烬祭坛 |
| 测试 | godot/tests | 单元测试与试玩机器人 |

## 数据流

设计文稿（data 块） → design_export → godot/data/*.json → Data 自动加载 → 实体按 id 读取。
对白脚本（.dlg） → story_compile → godot/data/dialogue/*.json → 对白运行器。
关卡（level_generate） → LEVEL-ROOMS 文稿的 data 块 → rooms.json → Room。
