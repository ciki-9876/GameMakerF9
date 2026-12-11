---
id: DATA-DRIVE
type: content
title: 驾驶与补给数值
status: review
owner: 工匠
links: [CORE-LOOP]
refs: []
---

# 驾驶与补给数值

## 概述

一趟路程的油量账：起步油量、每秒耗油（怠速和踩油门）、每个物资点补多少油、营地多远算到达。网页版的 game/logic.js 只读这张表，tests/check_drive.mjs 用它模拟整趟路程，检查不加油开不到、认真搜刮能开到。

## 清单

油量、耗油、补给、到达判定、物资点间距、载具速度上限。

## 数据

```data table=drive key=id
[
 {"id": "fuel_start", "value": 0.55, "note": "出发时的油量（满箱 = 1）"},
 {"id": "burn_idle", "value": 0.0007, "note": "每秒怠速耗油"},
 {"id": "burn_throttle", "value": 0.004, "note": "每秒满油门耗油"},
 {"id": "loot_fuel", "value": 0.08, "note": "每个物资点补的油"},
 {"id": "loot_radius", "value": 10, "note": "停在多少米内能搜刮（米）"},
 {"id": "stop_speed", "value": 1, "note": "低于这个速度算停稳（米/秒）"},
 {"id": "camp_radius", "value": 22, "note": "离营地多近算到达（米）"},
 {"id": "cruise", "value": 15, "note": "巡航速度（米/秒，约 54 km/h）"},
 {"id": "loot_every", "value": 75, "note": "物资点平均间距（路面采样点）"}
]
```
