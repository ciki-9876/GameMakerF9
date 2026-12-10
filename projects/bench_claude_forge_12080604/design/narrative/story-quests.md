---
id: STORY-QUESTS
type: narrative
title: 任务与对白
status: review
owner: Claude
links: [STORY-WORLD, LEVEL-PLATFORM]
refs: [Celeste]
---

# 任务与对白

## 概述

一条主线：老锚托付你把走散的萤火鱼带回灯塔 → 码头、浅湾、回廊三段路 → 点亮塔顶的灯池，照亮航道。对白脚本写在 `dialogue/*.dlg`，由 `story_compile` 编译成游戏读取的 JSON，并自动检查可达性、结局和旗标。

## 主线

1. 第一关开场：老锚的托付对白（自动播放一次；之后站在他身边按 E 可以再聊）。
2. 三段路，每关尽头是一座灯座（[[LEVEL-PLATFORM]]）。
3. 最后一座灯座——塔顶灯池——点亮后结算。

## 对白文件

| 文件 | 对白 id | 触发 |
| --- | --- | --- |
| dialogue/keeper.dlg | keeper_intro | 第一关开场自动播放；在雾锁码头与老锚对话 |

分支图自动生成在 `narrative/dialogue_graph.md`。
