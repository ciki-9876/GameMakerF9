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

一条主线：守灯人托付你点亮小径上的灯 → 三段小径 → 点亮尽头的神龛。对白脚本写在 `dialogue/*.dlg`，由 `story_compile` 编译成游戏读取的 JSON，并自动检查可达性、结局和旗标。

## 主线

1. 第一关开场：守灯人的托付对白（自动播放一次；之后站在他身边按 E 可以再聊）。
2. 三关小径，每关尽头是一座神龛（[[LEVEL-PLATFORM]]）。
3. 最后一座神龛点亮后结算。

## 对白文件

| 文件 | 对白 id | 触发 |
| --- | --- | --- |
| dialogue/keeper.dlg | keeper_intro | 第一关开场自动播放；在林口与守灯人对话 |

分支图自动生成在 `narrative/dialogue_graph.md`。
