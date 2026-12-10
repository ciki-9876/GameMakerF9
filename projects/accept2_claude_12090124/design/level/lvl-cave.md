---
id: LVL-CAVE
type: level
module: level
title: 余烬洞穴分支地图
status: draft
owner: Claude
links: [DATA-FIGHTS, DATA-ENEMIES, DATA-CARDS, VISION]
refs: [Slay the Spire]
---

# 余烬洞穴分支地图

## 概述

把原来一条线的五场战斗换成一张五层的分支洞穴：每层 2 到 3 个房间，玩家每层从当前房间连出去的路里挑一条往下走，第五层是首领。
服务支柱 2「牌组越打越像自己」：走哪条路决定拿几次牌、要不要冒险打精英，路线因选择而不同（[[VISION]]）。
本文稿只是设计，还没实装；实装前游戏仍按 [[DATA-FIGHTS]] 的直线五场走。

## 房间类型

| 类型 | 图标 | 内容 | 奖励 |
| --- | --- | --- | --- |
| 战斗 fight | 交叉剑 | 普通敌人组 | 赢后三选一一次 |
| 精英 elite | 骷髅 | 更硬的敌人组 | 赢后三选一两次 |
| 休息 rest | 篝火 | 不打仗 | 回复 30% 最大生命 |
| 宝箱 chest | 箱子 | 不打仗 | 三选一一次 |
| 首领 boss | 王冠 | 蛮兵首领 | 通关 |

## 地图

列号 col 是房间在这一层里的左右位置（0 左、1 中、2 右）。

```
第1层   [1a 战斗]               [1b 战斗]
           |    \               /    |
第2层   [2a 精英]   [2b 战斗]      [2c 宝箱]
           |    \     |    \          |
第3层   [3a 休息]   [3b 战斗]      [3c 精英]
           |      /         \       |
第4层   [4a 战斗]                 [4b 休息]
               \                 /
第5层            [5 首领]
```

连线一览：

- 1a → 2a、2b；1b → 2b、2c
- 2a → 3a、3b；2b → 3b、3c；2c → 3c
- 3a → 4a；3b → 4a、4b；3c → 4b
- 4a、4b → 5

## 连线规则

1. 只连到下一层，不能跳层、不能回头。
2. 每个房间至少一条出路；除第一层外，每个房间至少一条入路。
3. 只连列号相差不超过 1 的房间，连线互不交叉，地图一眼看得清。
4. 每个房间最多两条出路，每层最多 3 个房间。
5. 第一层开局任选；第五层只有首领，所有路都通到它。
6. 任何一条路至少有 2 场战斗（含精英），首领之前至少拿到 3 次三选一。

## 路线一览

共 9 条路（第一层 2 选 × 往下分叉）。F 战斗、E 精英、R 休息、T 宝箱、B 首领；三选一次数只算首领之前。

| 路线 | 房间 | 三选一 | 休息 | 特点 |
| --- | --- | --- | --- | --- |
| 1a-2a-3a-4a | F E R F B | 4 | 1 | 早打精英，随后歇一口 |
| 1a-2a-3b-4a | F E F F B | 5 | 0 | 最贪：牌最多，血最紧 |
| 1a-2a-3b-4b | F E F R B | 4 | 1 | 精英后稳着走 |
| 1a/1b-2b-3b-4a | F F F F B | 4 | 0 | 原来的直线节奏 |
| 1a/1b-2b-3b-4b | F F F R B | 3 | 1 | 最稳：首领前回血 |
| 1a/1b-2b-3c-4b | F F E R B | 4 | 1 | 晚打精英，马上休息 |
| 1b-2c-3c-4b | F T E R B | 4 | 1 | 白拿一张再赌精英 |

## 节奏

- 第 1 层：热身，两条路都是轻战斗，只决定往左（精英线）还是往右（宝箱线）。
- 第 2 层：第一次真正的取舍，精英、普通、宝箱三选。
- 第 3 层：强度高点，中间普通战斗最硬；左边给喘息，右边是第二个精英。
- 第 4 层：首领前最后一口气，打一场拿牌，或者休息回血。
- 第 5 层：首领，全局最高点。
- 每条路都是“紧—紧—（松或紧）—松或紧—最高点”，不会连着三层都不打仗。

## 敌人总血量

| 房间 | 敌人 | 总血量 |
| --- | --- | --- |
| 1a | 史莱姆 | 28 |
| 1b | 蝙蝠 ×2 | 34 |
| 2a 精英 | 骷髅兵 ×2 | 60 |
| 2b | 骷髅兵、史莱姆 | 58 |
| 3b | 骷髅兵、蝙蝠 ×2 | 64 |
| 3c 精英 | 骷髅兵 ×2、蝙蝠 | 77 |
| 4a | 骷髅兵、史莱姆、蝙蝠 | 75 |
| 5 首领 | 蛮兵首领 | 95 |

普通战斗沿层数上升（28/34 → 58 → 64 → 75），精英比同层普通战斗多 2 到 13 点血、多一次三选一。实装时要用 numbers_sim 跑最贪和最稳两条路的胜率。

## 数据

```data table=cave_rooms key=id
[
 {"id": "1a", "floor": 1, "col": 0, "kind": "fight", "title": "滴水口", "title_en": "Dripping Mouth", "enemies": ["slime"], "next": ["2a", "2b"]},
 {"id": "1b", "floor": 1, "col": 2, "kind": "fight", "title": "蝠巢", "title_en": "Bat Roost", "enemies": ["bat", "bat"], "next": ["2b", "2c"]},
 {"id": "2a", "floor": 2, "col": 0, "kind": "elite", "title": "骨门双卫", "title_en": "Twin Bone Wardens", "enemies": ["skeleton", "skeleton"], "next": ["3a", "3b"]},
 {"id": "2b", "floor": 2, "col": 1, "kind": "fight", "title": "骨头守卫", "title_en": "Bone Guard", "enemies": ["skeleton", "slime"], "next": ["3b", "3c"]},
 {"id": "2c", "floor": 2, "col": 2, "kind": "chest", "title": "旧矿工的箱子", "title_en": "Old Miner's Chest", "enemies": [], "next": ["3c"]},
 {"id": "3a", "floor": 3, "col": 0, "kind": "rest", "title": "余烬篝火", "title_en": "Ember Campfire", "enemies": [], "next": ["4a"]},
 {"id": "3b", "floor": 3, "col": 1, "kind": "fight", "title": "回声长廊", "title_en": "Echo Hall", "enemies": ["skeleton", "bat", "bat"], "next": ["4a", "4b"]},
 {"id": "3c", "floor": 3, "col": 2, "kind": "elite", "title": "骨堆深处", "title_en": "Bone Pile Depths", "enemies": ["skeleton", "skeleton", "bat"], "next": ["4b"]},
 {"id": "4a", "floor": 4, "col": 0, "kind": "fight", "title": "混战", "title_en": "Melee", "enemies": ["skeleton", "slime", "bat"], "next": ["5"]},
 {"id": "4b", "floor": 4, "col": 2, "kind": "rest", "title": "地下温泉", "title_en": "Hot Spring", "enemies": [], "next": ["5"]},
 {"id": "5", "floor": 5, "col": 1, "kind": "boss", "title": "首领", "title_en": "The Chief", "enemies": ["brute"], "next": []}
]
```

```data table=room_kinds key=kind
[
 {"kind": "fight", "name": "战斗", "name_en": "Fight", "picks": 1, "heal_pct": 0},
 {"kind": "elite", "name": "精英", "name_en": "Elite", "picks": 2, "heal_pct": 0},
 {"kind": "rest", "name": "休息", "name_en": "Rest", "picks": 0, "heal_pct": 30},
 {"kind": "chest", "name": "宝箱", "name_en": "Chest", "picks": 1, "heal_pct": 0},
 {"kind": "boss", "name": "首领", "name_en": "Boss", "picks": 0, "heal_pct": 0}
]
```
