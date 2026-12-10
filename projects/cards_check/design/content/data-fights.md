---
id: DATA-FIGHTS
type: content
title: 战斗编排
status: review
owner: Claude
links: [SYS-DUEL, DATA-ENEMIES, SYS-MAP]
refs: []
---

# 战斗编排

## 概述

地图（[[SYS-MAP]]）上的战斗房间从这里挑：kind 分普通（fight）、精英（elite）、首领（boss）；tier 是档位，1 档出现在前三层，2 档在后面。n 按敌人总血量从低到高排，只用来看难度曲线。

## 清单

1 档：史莱姆、两只蝙蝠；1 档精英：骷髅兵带蝙蝠。2 档：骷髅兵和史莱姆、骷髅兵和两只蝙蝠；2 档精英：两个骷髅兵带蝙蝠。首领：蛮兵首领。

## 数据

```data table=fights key=id
[
 {"id": "f1", "n": 1, "kind": "fight", "tier": 1, "title": "林边的黏液", "title_en": "Slime at the Edge", "enemies": ["slime"]},
 {"id": "f2", "n": 2, "kind": "fight", "tier": 1, "title": "洞口蝠群", "title_en": "Bats at the Cave", "enemies": ["bat", "bat"]},
 {"id": "e1", "n": 3, "kind": "elite", "tier": 1, "title": "巡夜骨兵", "title_en": "Night Patrol", "enemies": ["skeleton", "bat"]},
 {"id": "f3", "n": 4, "kind": "fight", "tier": 2, "title": "骨头守卫", "title_en": "Bone Guard", "enemies": ["skeleton", "slime"]},
 {"id": "f4", "n": 5, "kind": "fight", "tier": 2, "title": "混战", "title_en": "Melee", "enemies": ["skeleton", "bat", "bat"]},
 {"id": "e2", "n": 6, "kind": "elite", "tier": 2, "title": "双骨卫", "title_en": "Twin Bones", "enemies": ["skeleton", "skeleton", "bat"]},
 {"id": "f5", "n": 7, "kind": "boss", "tier": 2, "title": "首领", "title_en": "The Chief", "enemies": ["brute"]}
]
```
