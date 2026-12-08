---
id: STORY-QUESTS
type: narrative
title: 任务与对白
status: review
owner: Claude
links: [STORY-WORLD]
refs: [Hades]
---

# 任务与对白

## 概述

一条主线：接受守墓人的托付 → 清空房间 → 在守卫之间击败骷髅守卫。对白脚本写在 `dialogue/*.dlg`，由 `story_compile` 编译成游戏读取的 JSON，并自动检查可达性、结局和旗标。

## 主线

1. 入口：与守墓人对话，接受（quest_ember）或拒绝（refused_once，可再次对话）。
2. 清空入口与大厅。
3. 两个随机房间。
4. 守卫之间：击败骷髅守卫，胜利。

## 对白文件

| 文件 | 对白 id | 触发 |
| --- | --- | --- |
| dialogue/keeper.dlg | keeper_intro | 入口与守墓人对话 |

分支图自动生成在 `narrative/dialogue_graph.md`。
