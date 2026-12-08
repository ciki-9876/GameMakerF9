---
id: DATA-WAVES
type: content
title: 波次
status: review
owner: Claude
links: [SYS-TD, LEVEL-MAPS]
refs: [Bloons TD]
---

# 波次

## 概述

每张图的波次一行一波：groups 里每组是 [敌人, 数量, 出场间隔秒]，组与组之间停 1.5 秒；bonus 是清完这波的奖励金币。一波一个主题：成群、厚血、飞行、首领轮流来。

## 清单

林间小径 6 波，双弯渡口 8 波，长蛇谷 10 波，每张图最后一波有首领。

## 数据

```data table=waves key=id
[
 {"id": "m1_w1", "map": "m1", "n": 1, "groups": [["slime", 8, 0.9]], "bonus": 10},
 {"id": "m1_w2", "map": "m1", "n": 2, "groups": [["slime", 12, 0.7]], "bonus": 10},
 {"id": "m1_w3", "map": "m1", "n": 3, "groups": [["skeleton", 5, 1.2], ["slime", 6, 0.6]], "bonus": 15},
 {"id": "m1_w4", "map": "m1", "n": 4, "groups": [["bat", 8, 0.8]], "bonus": 15},
 {"id": "m1_w5", "map": "m1", "n": 5, "groups": [["skeleton", 8, 1.0], ["slime", 10, 0.5]], "bonus": 20},
 {"id": "m1_w6", "map": "m1", "n": 6, "groups": [["skeleton", 6, 0.9], ["brute", 1, 1]], "bonus": 0},
 {"id": "m2_w1", "map": "m2", "n": 1, "groups": [["slime", 12, 0.7]], "bonus": 10},
 {"id": "m2_w2", "map": "m2", "n": 2, "groups": [["skeleton", 6, 1.0]], "bonus": 10},
 {"id": "m2_w3", "map": "m2", "n": 3, "groups": [["bat", 10, 0.7]], "bonus": 15},
 {"id": "m2_w4", "map": "m2", "n": 4, "groups": [["slime", 16, 0.45]], "bonus": 15},
 {"id": "m2_w5", "map": "m2", "n": 5, "groups": [["skeleton", 10, 0.8], ["bat", 6, 0.6]], "bonus": 20},
 {"id": "m2_w6", "map": "m2", "n": 6, "groups": [["brute", 1, 1], ["slime", 14, 0.4]], "bonus": 20},
 {"id": "m2_w7", "map": "m2", "n": 7, "groups": [["skeleton", 14, 0.6]], "bonus": 20},
 {"id": "m2_w8", "map": "m2", "n": 8, "groups": [["bat", 12, 0.5], ["brute", 2, 4]], "bonus": 0},
 {"id": "m3_w1", "map": "m3", "n": 1, "groups": [["slime", 14, 0.6]], "bonus": 10},
 {"id": "m3_w2", "map": "m3", "n": 2, "groups": [["skeleton", 8, 0.9]], "bonus": 10},
 {"id": "m3_w3", "map": "m3", "n": 3, "groups": [["bat", 12, 0.6]], "bonus": 15},
 {"id": "m3_w4", "map": "m3", "n": 4, "groups": [["skeleton", 10, 0.7], ["slime", 12, 0.4]], "bonus": 15},
 {"id": "m3_w5", "map": "m3", "n": 5, "groups": [["brute", 2, 5]], "bonus": 20},
 {"id": "m3_w6", "map": "m3", "n": 6, "groups": [["bat", 16, 0.45]], "bonus": 20},
 {"id": "m3_w7", "map": "m3", "n": 7, "groups": [["skeleton", 16, 0.55]], "bonus": 20},
 {"id": "m3_w8", "map": "m3", "n": 8, "groups": [["slime", 24, 0.3], ["bat", 10, 0.5]], "bonus": 25},
 {"id": "m3_w9", "map": "m3", "n": 9, "groups": [["skeleton", 14, 0.5], ["brute", 2, 4]], "bonus": 25},
 {"id": "m3_w10", "map": "m3", "n": 10, "groups": [["brute", 4, 3], ["bat", 14, 0.4]], "bonus": 0}
]
```
