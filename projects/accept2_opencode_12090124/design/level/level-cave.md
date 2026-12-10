---
id: LEVEL-CAVE
type: level
module: level
title: 五层分支洞穴地图
status: review
owner: Claude
links: [VISION, CORE-LOOP, SYS-DUEL, DATA-FIGHTS, DATA-ENEMIES]
refs: [Slay the Spire]
---

# 五层分支洞穴地图

## 概述

一局穿过五层洞穴，共 13 个房间：每层 2 到 3 间，第五层是「前厅 + 首领」。

玩家从第一层两个入口之一出发，每次只能沿连线进入下一层的房间；不能同层横走，也不能回头。房间分五种：战斗、精英、休息、宝箱、首领。

路线选择决定三件事：打几场、拿几张牌、带多少血进首领。第一层先教「选路」，第二层第一次遇到精英，第三层出现休息和宝箱，第四层把精英与宝箱放在不同支线，第五层固定一次前厅休息后进入首领。

## 地图结构

```mermaid
graph TD
  subgraph F1["第 1 层 · 入口"]
    r1a["战斗 · 余烬入口"]
    r1b["战斗 · 坍塌侧洞"]
  end
  subgraph F2["第 2 层 · 分岔"]
    r2a["战斗 · 蝠群回廊"]
    r2b["精英 · 白骨哨站"]
    r2c["战斗 · 守卫岔口"]
  end
  subgraph F3["第 3 层 · 喘息"]
    r3a["宝箱 · 余烬宝库"]
    r3b["休息 · 熄火营地"]
    r3c["战斗 · 混战大厅"]
  end
  subgraph F4["第 4 层 · 抉择"]
    r4a["精英 · 首领卫队"]
    r4b["战斗 · 回响走廊"]
    r4c["宝箱 · 烬火藏室"]
  end
  subgraph F5["第 5 层 · 首领"]
    r5a["休息 · 首领前厅"]
    r5b["首领 · 蛮兵王座"]
  end

  r1a --> r2a
  r1a --> r2b
  r1b --> r2b
  r1b --> r2c

  r2a --> r3a
  r2a --> r3b
  r2b --> r3b
  r2b --> r3c
  r2c --> r3a
  r2c --> r3c

  r3a --> r4a
  r3a --> r4b
  r3b --> r4b
  r3b --> r4c
  r3c --> r4b
  r3c --> r4c

  r4a --> r5a
  r4b --> r5a
  r4c --> r5a
  r5a --> r5b
```

连线规则：

- 每个房间最多连到下一层的 2 个房间；除首领外，每个房间至少有 1 条向前的连线。
- 所有第 2 到第 4 层的房间都能从至少一个入口到达。
- 同层房间互不相连；没有回头路。
- 第 5 层收束：第 4 层三个房间都汇入 `r5a` 前厅，再进入 `r5b` 首领。

三条代表性路线：

| 路线 | 走法 | 战斗 | 收益与代价 |
| --- | --- | --- | --- |
| 稳扎稳打 | `r1a → r2b → r3b → r4b → r5a → r5b` | 普通、精英、普通、首领 | 一次休息，牌组均衡，适合第一次进洞穴 |
| 宝箱赌徒 | `r1a → r2a → r3a → r4a → r5a → r5b` | 普通、普通、精英、首领 | 多一个宝箱，但精英前没有休息 |
| 少战多资源 | `r1b → r2b → r3b → r4c → r5a → r5b` | 普通、精英、首领 | 只有三场战斗，牌少但休息和宝箱都在路上 |

## 节奏

- **强度曲线**：第 1 层 2 到 3，第 2 层 5 到 7，第 3 层 2 到 6（休息和宝箱把强度压下来），第 4 层 7 到 8，第 5 层前厅 3，首领 10。
- **新东西的投放**：第 1 层只教选路；第 2 层首次出现精英；第 3 层首次出现休息和宝箱；第 4 层让玩家在「精英奖励」和「宝箱奖励」之间二选一；第 5 层只留休息和首领。
- **喘息点**：`r3b` 熄火营地、`r5a` 首领前厅是固定低压房间；`r3a`、`r4c` 宝箱房不打架，给玩家整理牌组的时间。
- **失败成本**：战斗失败即本局结束，从头开始；首领前的前厅休息保证玩家至少有一次回血机会，但不会回满。
- **路线差异**：最短路线 3 场战斗（含首领），最长路线 5 场；战斗越多牌越多，但休息和宝箱的位置会被挤掉。

## 房间清单

`type` 取 combat、elite、rest、treasure、boss；`fight` 引用 [[DATA-FIGHTS]] 的战斗 id；`intensity` 是 1 到 10 的强度，用来排节奏。

```data table=map_rooms key=id
[
 {"id": "r1a", "floor": 1, "col": 1, "type": "combat", "title": "余烬入口", "title_en": "Ember Gate", "fight": "f1", "reward": "card3", "intensity": 2, "landmark": "门边火把"},
 {"id": "r1b", "floor": 1, "col": 3, "type": "combat", "title": "坍塌侧洞", "title_en": "Collapsed Side Cave", "fight": "f1", "reward": "card3", "intensity": 3, "landmark": "碎石堆"},
 {"id": "r2a", "floor": 2, "col": 1, "type": "combat", "title": "蝠群回廊", "title_en": "Bat Gallery", "fight": "f2", "reward": "card3", "intensity": 5, "landmark": "倒挂的蝙蝠"},
 {"id": "r2b", "floor": 2, "col": 2, "type": "elite", "title": "白骨哨站", "title_en": "Bone Outpost", "fight": "f4", "reward": "rare3", "intensity": 7, "landmark": "骨堆旗杆"},
 {"id": "r2c", "floor": 2, "col": 3, "type": "combat", "title": "守卫岔口", "title_en": "Guard Fork", "fight": "f3", "reward": "card3", "intensity": 5, "landmark": "两尊石像"},
 {"id": "r3a", "floor": 3, "col": 1, "type": "treasure", "title": "余烬宝库", "title_en": "Ember Vault", "fight": null, "reward": "rare2", "intensity": 3, "landmark": "金色箱光"},
 {"id": "r3b", "floor": 3, "col": 2, "type": "rest", "title": "熄火营地", "title_en": "Doused Camp", "fight": null, "reward": "heal25", "intensity": 2, "landmark": "残火堆"},
 {"id": "r3c", "floor": 3, "col": 3, "type": "combat", "title": "混战大厅", "title_en": "Melee Hall", "fight": "f3", "reward": "card3", "intensity": 6, "landmark": "断裂吊桥"},
 {"id": "r4a", "floor": 4, "col": 1, "type": "elite", "title": "首领卫队", "title_en": "Chief's Guard", "fight": "f4", "reward": "rare3", "intensity": 8, "landmark": "蛮兵战鼓"},
 {"id": "r4b", "floor": 4, "col": 2, "type": "combat", "title": "回响走廊", "title_en": "Echo Corridor", "fight": "f3", "reward": "card3", "intensity": 7, "landmark": "回声水洼"},
 {"id": "r4c", "floor": 4, "col": 3, "type": "treasure", "title": "烬火藏室", "title_en": "Cinder Storage", "fight": null, "reward": "rare2", "intensity": 4, "landmark": "锁着的石柜"},
 {"id": "r5a", "floor": 5, "col": 2, "type": "rest", "title": "首领前厅", "title_en": "Chief's Antechamber", "fight": null, "reward": "heal25", "intensity": 3, "landmark": "巨大门缝"},
 {"id": "r5b", "floor": 5, "col": 2, "type": "boss", "title": "蛮兵王座", "title_en": "Brute Throne", "fight": "f5", "reward": "boss", "intensity": 10, "landmark": "王座"}
]
```

## 连接表

`from` 和 `to` 都引用上面的房间 id；连线只从低层指向高层。

```data table=map_links key=id
[
 {"id": "l01", "from": "r1a", "to": "r2a"},
 {"id": "l02", "from": "r1a", "to": "r2b"},
 {"id": "l03", "from": "r1b", "to": "r2b"},
 {"id": "l04", "from": "r1b", "to": "r2c"},
 {"id": "l05", "from": "r2a", "to": "r3a"},
 {"id": "l06", "from": "r2a", "to": "r3b"},
 {"id": "l07", "from": "r2b", "to": "r3b"},
 {"id": "l08", "from": "r2b", "to": "r3c"},
 {"id": "l09", "from": "r2c", "to": "r3a"},
 {"id": "l10", "from": "r2c", "to": "r3c"},
 {"id": "l11", "from": "r3a", "to": "r4a"},
 {"id": "l12", "from": "r3a", "to": "r4b"},
 {"id": "l13", "from": "r3b", "to": "r4b"},
 {"id": "l14", "from": "r3b", "to": "r4c"},
 {"id": "l15", "from": "r3c", "to": "r4b"},
 {"id": "l16", "from": "r3c", "to": "r4c"},
 {"id": "l17", "from": "r4a", "to": "r5a"},
 {"id": "l18", "from": "r4b", "to": "r5a"},
 {"id": "l19", "from": "r4c", "to": "r5a"},
 {"id": "l20", "from": "r5a", "to": "r5b"}
]
```

## 奖励与风险

- **战斗（card3）**：按 [[SYS-DUEL]] 打一场，胜利后回 12 点生命，从三张牌里选一张（约三分之一出稀有）。
- **精英（rare3）**：用 `f4` 的「骷髅兵 + 两只蝙蝠」当精英战，胜利后从三张稀有牌里选一张；风险是这场通常比同层普通战多打一到两个回合。
- **休息（heal25）**：回复最大生命的 25%（60 血时是 15 点），不提供新牌。
- **宝箱（rare2）**：不打架，从两张稀有牌里选一张；拿宝箱就少一场战斗的普通牌奖励。
- **首领（boss）**：`f5` 蛮兵首领，胜利即通关。
- **风险取舍**：精英给三张稀有牌但要多打一场硬仗；宝箱不打架但会少拿普通牌；休息回血但不长牌组。三条支线分别对应「多牌」「稳血」「少战」。

## 实现边界

本轮只落设计文稿和两张地图数据表，游戏代码仍按原来的线性五场战斗运行。后续接入时，按 `map_rooms.fight` 进入 [[DATA-FIGHTS]] 的战斗，`rest` 与 `treasure` 走独立的房间流程，`map_links` 决定下一层的可选项。

## 验收

- 13 个房间全部被至少一条入口路线经过；两个入口都能到达 `r5b`。
- 没有同层连线、没有回边；除 `r5b` 外每个房间都有下一层出口。
- 第 5 层恰好 2 间房，其余每层 2 到 3 间。
- 最短路线 3 场战斗（含首领），最长 5 场；每条路线都能在首领前经过至少一次休息。
- 强度从第 1 层到第 4 层总体上升，第 3 层有休息/宝箱造成的回落，首领战强度最高。
