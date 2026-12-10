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

一条主线：老灯塔看守人托付提灯 → 穿过三段码头栈桥、把萤火鱼带回来 → 点亮航道尽头的灯塔。对白脚本写在 `dialogue/*.dlg`，由 `story_compile` 编译成游戏读取的 JSON，并自动检查可达性、结局和旗标。

## 主线

1. 第一关开场：老灯塔看守人的托付对白（自动播放一次；之后站在他身边按 E 可以再聊）。
2. 三关码头栈桥，每关尽头点亮一座航标灯（[[LEVEL-PLATFORM]]）。
3. 最后把萤火鱼送回灯塔、航道亮起后结算。

## 对白文件

| 文件 | 对白 id | 触发 |
| --- | --- | --- |
| dialogue/keeper.dlg | keeper_intro | 第一关开场自动播放；在灯塔脚下与老灯塔看守人对话 |

分支图自动生成在 `narrative/dialogue_graph.md`。
