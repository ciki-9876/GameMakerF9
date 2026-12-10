---
id: DATA-ARENA
type: content
title: 兵线与防御塔数值
status: review
owner: 工匠
links: [CORE-LOOP]
refs: []
---

# 兵线与防御塔数值

## 概述

兵线对推的账：每波几个兵、多久一波、兵和塔的血量与伤害、英雄的输出。网页版 game/logic.js 只读这张表，tests/check_arena.mjs 用它模拟兵线：没有英雄时三路应当僵持，英雄在中路五分钟内应当能推掉一座塔。

## 清单

兵线节奏、小兵、防御塔、英雄普攻。

## 数据

```data table=arena key=id
[
 {"id": "wave_every", "value": 22, "note": "每波间隔（秒）"},
 {"id": "wave_size", "value": 4, "note": "每路每波几个兵（最后一个是远程）"},
 {"id": "minion_hp", "value": 550, "note": "近战兵血量"},
 {"id": "ranged_hp", "value": 300, "note": "远程兵血量"},
 {"id": "minion_dmg", "value": 20, "note": "近战兵每次伤害"},
 {"id": "ranged_dmg", "value": 24, "note": "远程兵每次伤害"},
 {"id": "minion_speed", "value": 2.0, "note": "兵的移动速度（米/秒）"},
 {"id": "attack_every", "value": 1.1, "note": "兵的攻击间隔（秒）"},
 {"id": "tower_hp", "value": 1300, "note": "防御塔血量"},
 {"id": "tower_dmg", "value": 110, "note": "防御塔每次伤害"},
 {"id": "tower_every", "value": 1.2, "note": "防御塔攻击间隔（秒）"},
 {"id": "tower_range", "value": 6.2, "note": "防御塔射程（米）"},
 {"id": "hero_dmg", "value": 55, "note": "英雄普攻伤害"},
 {"id": "hero_every", "value": 0.9, "note": "英雄攻击间隔（秒）"}
]
```
