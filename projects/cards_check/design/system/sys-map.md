---
id: SYS-MAP
type: system
title: 洞穴地图与房间
status: review
owner: Claude
links: [SYS-DUEL, DATA-FIGHTS, SYS-UI, CORE-LOOP]
refs: [Slay the Spire]
---

# 洞穴地图与房间

## 目的

服务支柱 2「牌组越打越像自己」：一局不再是五场直线，而是在分岔的洞穴里自己挑路线。挑精英换稀有牌、绕去篝火保命、拐进宝箱补强，路线本身就是构筑的一部分；同时延续支柱 1「看得见的威胁」，每个房间进去之前就知道是什么。

## 玩家体验

开局和每打完一个房间都会回到地图：洞穴从左往右一共 7 层，最右边是首领。当前位置连出去的房间会闪烁，用 W/S（或 A/D）切换、空格进入，也可以鼠标悬停、点击。选中的房间在下方写明类型和里面有什么敌人。

## 规则

- **地图**：每局用种子生成，层数和每层房间数、房间种类权重见下方 map_rows。每个房间连到下一层相邻的 1 到 2 个房间，连线不交叉，每个房间都至少有一条路进来；最后一层只有首领。
- **战斗**：从本层档位（tier）的普通战斗里随机挑一场（[[DATA-FIGHTS]]），赢了照常回血、三选一拿牌（[[SYS-DUEL]]）。
- **精英**：同档位里更硬的一场，赢了的三选一每个选项有 elite_rare 的概率出稀有牌。
- **篝火**：回复 rest_heal 点生命，不打仗。
- **宝箱**：不打仗，从 treasure_choices 张稀有牌里选一张（也可以跳过）。
- **首领**：最后一层，打赢即通关。
- **保底**：能出战斗的层里至少有一个普通战斗房间。

## 参数

```data table=map key=id
[
 {"id": "rules", "rest_heal": 18, "elite_rare": 0.66, "normal_rare": 0.33, "treasure_choices": 3}
]
```

```data table=map_rows key=id
[
 {"id": "r1", "n": 1, "nodes": 3, "tier": 1, "kinds": {"fight": 1}},
 {"id": "r2", "n": 2, "nodes": 3, "tier": 1, "kinds": {"fight": 3, "treasure": 1}},
 {"id": "r3", "n": 3, "nodes": 3, "tier": 1, "kinds": {"fight": 2, "elite": 1, "rest": 1}},
 {"id": "r4", "n": 4, "nodes": 3, "tier": 2, "kinds": {"fight": 2, "elite": 1, "treasure": 1}},
 {"id": "r5", "n": 5, "nodes": 3, "tier": 2, "kinds": {"fight": 2, "elite": 1, "rest": 1}},
 {"id": "r6", "n": 6, "nodes": 2, "tier": 2, "kinds": {"rest": 1}},
 {"id": "r7", "n": 7, "nodes": 1, "tier": 2, "kinds": {"boss": 1}}
]
```

## 与其他系统的关系

战斗规则见 [[SYS-DUEL]]，房间里的敌人组合见 [[DATA-FIGHTS]]，操作见 [[SYS-UI]]，一局的节奏见 [[CORE-LOOP]]。

## 边界情况

- 首领前一层固定是篝火，进首领战前总有一次回血。
- 宝箱里的稀有牌不重复；稀有牌不足三张时有几张给几张。
- 在地图上按 Esc 打开暂停菜单。

## 验收指标

- 任意种子生成的地图：每个房间都能从第一层走到、都能走到首领。
- 聪明机器人（血多打精英、血少去篝火）40 局胜率在 40% 到 95% 之间，随机选路随机出牌的机器人至少低 20 个百分点。
- 一条路线平均 4 到 5 场战斗（含首领），一局仍在 15 分钟左右。
