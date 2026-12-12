---
id: DATA-ENEMIES
type: content
title: 敌人
status: review
owner: Claude
links: [SYS-DUEL]
refs: []
---

# 敌人

## 概述

pattern 是敌人的行动表，按顺序循环：atk 攻击点数（hits 段数）、blk 格挡、buff 加力量、weak/vuln 给主角上虚弱/易伤。

## 清单

| 敌人 | 特点 |
| --- | --- |
| 史莱姆 | 稳定输出，偶尔让人虚弱 |
| 蝙蝠 | 血少，两段攻击 |
| 骷髅兵 | 血厚，边挡边打 |
| 蛮兵首领 | 首领：蓄力、三连击、重击带易伤 |

## 数据

```data table=enemies key=id
[
 {"id": "slime", "name": "史莱姆", "name_en": "Slime", "name_ja": "スライム", "sprite": "slime", "hp": 28, "speed": 0, "ai": "pattern", "pattern": [{"atk": 5}, {"atk": 3, "weak": 1}, {"atk": 6}]},
 {"id": "bat", "name": "蝙蝠", "name_en": "Bat", "name_ja": "蝙蝠", "sprite": "bat", "hp": 17, "speed": 0, "ai": "pattern", "pattern": [{"atk": 3, "hits": 2}, {"atk": 5}]},
 {"id": "skeleton", "name": "骷髅兵", "name_en": "Skeleton", "name_ja": "骸骨兵", "sprite": "skeleton", "hp": 30, "speed": 0, "ai": "pattern", "pattern": [{"atk": 8}, {"blk": 6, "atk": 4}, {"atk": 10}]},
 {"id": "bone_captain", "name": "骨甲队长", "name_en": "Bone Captain", "name_ja": "骨鎧の隊長", "sprite": "skeleton", "hp": 58, "speed": 0, "ai": "pattern", "elite": true, "pattern": [{"atk": 9}, {"blk": 10, "buff": 2}, {"atk": 5, "hits": 2}, {"atk": 13, "weak": 1}]},
 {"id": "ember_slime", "name": "余烬黏怪", "name_en": "Ember Slime", "name_ja": "残り火スライム", "sprite": "slime", "hp": 64, "speed": 0, "ai": "pattern", "elite": true, "pattern": [{"atk": 7, "vuln": 1}, {"atk": 4, "hits": 3}, {"blk": 12}, {"atk": 14}]},
 {"id": "brute", "name": "蛮兵首领", "name_en": "Brute Chief", "name_ja": "蛮兵の首領", "sprite": "brute", "hp": 95, "speed": 0, "ai": "pattern", "boss": true, "pattern": [{"atk": 10}, {"buff": 2, "blk": 8}, {"atk": 4, "hits": 3}, {"atk": 15, "vuln": 1}]}
]
```
