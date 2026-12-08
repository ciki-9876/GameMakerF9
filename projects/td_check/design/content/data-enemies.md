---
id: DATA-ENEMIES
type: content
title: 敌人
status: review
owner: Claude
links: [SYS-TD]
refs: []
---

# 敌人

## 概述

四种敌人：成群的史莱姆、皮厚的骷髅兵、会飞的蝙蝠（火炮打不到），以及漏掉要扣 5 条命的蛮兵首领。

## 清单

| 敌人 | 特点 | 赏金 |
| --- | --- | --- |
| 史莱姆 | 血少量多 | 5 |
| 骷髅兵 | 血厚、慢 | 9 |
| 蝙蝠 | 飞行、快 | 6 |
| 蛮兵首领 | 首领，漏掉扣 5 命 | 60 |

## 数据

```data table=enemies key=id
[
 {"id": "slime", "name": "史莱姆", "name_en": "Slime", "sprite": "slime", "hp": 30, "speed": 22, "ai": "walker", "reward": 5, "leak": 1},
 {"id": "skeleton", "name": "骷髅兵", "name_en": "Skeleton", "sprite": "skeleton", "hp": 70, "speed": 18, "ai": "walker", "reward": 9, "leak": 1},
 {"id": "bat", "name": "蝙蝠", "name_en": "Bat", "sprite": "bat", "hp": 22, "speed": 34, "ai": "flyer", "reward": 6, "leak": 1},
 {"id": "brute", "name": "蛮兵首领", "name_en": "Brute Chief", "sprite": "brute", "hp": 420, "speed": 12, "ai": "walker", "reward": 60, "leak": 5}
]
```
