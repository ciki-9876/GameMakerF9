---
id: DATA-TOWERS
type: content
title: 塔
status: review
owner: Claude
links: [SYS-TD]
refs: [Kingdom Rush]
---

# 塔

## 概述

三种塔，分工明确：弓箭塔便宜、能打天上；火炮溅射清成群的地面敌人；寒霜塔减速，让别的塔多打几下。规则见 [[SYS-TD]]。

## 清单

| 塔 | 定位 | 造价 |
| --- | --- | --- |
| 弓箭塔 | 单体、对空 | 50 |
| 火炮塔 | 溅射、只打地面 | 80 |
| 寒霜塔 | 减速、对空 | 70 |

## 数据

```data table=towers key=id
[
 {"id": "arrow", "name": "弓箭塔", "name_en": "Arrow Tower", "sprite": "tower_arrow", "projectile": "arrow", "cost": 50, "range": 52, "damage": 7, "rate": 0.55, "air": true, "shot_speed": 240, "sfx": "shoot_arrow", "upgrade": {"cost": 0.8, "damage": 1.5, "range": 6, "rate": 0.9}},
 {"id": "cannon", "name": "火炮塔", "name_en": "Cannon", "sprite": "tower_cannon", "projectile": "cannon", "cost": 80, "range": 44, "damage": 16, "rate": 1.3, "splash": 18, "air": false, "shot_speed": 150, "sfx": "shoot_cannon", "upgrade": {"cost": 0.8, "damage": 1.5, "range": 5, "rate": 0.9}},
 {"id": "frost", "name": "寒霜塔", "name_en": "Frost Spire", "sprite": "tower_frost", "projectile": "frost", "cost": 70, "range": 40, "damage": 3, "rate": 0.8, "slow": 0.45, "slow_time": 1.6, "air": true, "shot_speed": 200, "sfx": "shoot_frost", "upgrade": {"cost": 0.8, "damage": 1.6, "range": 6, "rate": 0.85}}
]
```
