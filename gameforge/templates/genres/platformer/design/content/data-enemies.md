---
id: DATA-ENEMIES
type: content
title: 敌人图鉴
status: review
owner: Claude
links: [SYS-COMBAT]
refs: [Super Mario Bros., Shovel Knight]
---

# 敌人图鉴

## 概述

两种敌人，都是一踩就掉（规则见 [[SYS-COMBAT]]）。它们的作用是给跑跳加上“时机”：史莱姆在平台上来回走，蝙蝠在沟上绕飞。关卡图例里 w = 史莱姆，f = 蝙蝠。

## 清单

| 敌人 | 行为 | 出现 |
| --- | --- | --- |
| 史莱姆 | 地面巡逻，到边缘和尖刺前掉头 | 第 1 关起（强度 ≥ 1 的挑战段） |
| 蝙蝠 | 围绕出生点水平摆动、上下起伏 | 第 2 关起（强度 ≥ 4 的挑战段） |

## 数据

```data table=enemies key=id
[{"id": "slime", "sprite": "slime", "hp": 1, "speed": 22, "ai": "walker", "w": 12, "h": 9, "damage": 1},
 {"id": "bat", "sprite": "bat", "hp": 1, "speed": 26, "ai": "flyer", "w": 10, "h": 8, "range": 28, "damage": 1}]
```
