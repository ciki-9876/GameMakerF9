---
id: DATA-FIGHTS
type: content
title: 战斗编排
status: review
owner: Claude
links: [SYS-DUEL, DATA-ENEMIES, LEVEL-CAVE]
refs: []
---

# 战斗编排

## 概述

这五场按强度 n 排列，是地图的房间素材；旧线性路线按 n 顺序打，分支地图 [[LEVEL-CAVE]] 按房间引用（精英用 f4，首领用 f5）。敌人总血量逐场上升，最后一场是首领。

## 清单

史莱姆 → 两只蝙蝠 → 骷髅兵和史莱姆 → 骷髅兵和两只蝙蝠 → 蛮兵首领。

## 数据

```data table=fights key=id
[
 {"id": "f1", "n": 1, "title": "林边的黏液", "title_en": "Slime at the Edge", "enemies": ["slime"]},
 {"id": "f2", "n": 2, "title": "洞口蝠群", "title_en": "Bats at the Cave", "enemies": ["bat", "bat"]},
 {"id": "f3", "n": 3, "title": "骨头守卫", "title_en": "Bone Guard", "enemies": ["skeleton", "slime"]},
 {"id": "f4", "n": 4, "title": "混战", "title_en": "Melee", "enemies": ["skeleton", "bat", "bat"]},
 {"id": "f5", "n": 5, "title": "首领", "title_en": "The Chief", "enemies": ["brute"]}
]
```
