---
id: DATA-ENEMIES
type: content
title: 敌人图鉴
status: review
owner: Claude
links: [SYS-COMBAT, SYS-PROGRESSION]
refs: [Enter the Gungeon]
---

# 敌人图鉴

## 概述

4 种敌人，各自只考一件事：史莱姆考走位，蝙蝠考瞄准，骷髅考读前摇，骷髅守卫把三者叠在一起。

## 清单

| 敌人 | 行为 | 玩家要学会 | 美术配方 |
| --- | --- | --- | --- |
| 史莱姆 | 间歇跳向玩家，接触伤害 | 在跳跃间隙出手 | specs/char/slime.json |
| 蝙蝠 | 正弦曲线逼近，接触伤害 | 预判挥砍方向 | specs/char/bat.json |
| 骷髅 | 追击，0.4 秒前摇后挥剑 | 看前摇翻滚，硬直时反击 | specs/char/skeleton.json |
| 骷髅守卫 | 同骷髅，更慢更硬，伤害 2 | 耐心，打 1 刀就退 | specs/char/brute.json |

## 数据

```data table=enemies key=id
[
 {"id": "slime", "sprite": "slime", "hp": 2, "speed": 30, "ai": "hopper", "sight": 120, "contact_damage": 1, "hop_interval": 0.9, "drops": {"coin": [0, 2]}},
 {"id": "bat", "sprite": "bat", "hp": 1, "speed": 55, "ai": "flyer", "sight": 160, "contact_damage": 1, "drops": {"coin": [0, 1]}},
 {"id": "skeleton", "sprite": "skeleton", "hp": 2, "speed": 38, "ai": "melee", "sight": 140, "attack_range": 18, "attack_damage": 1, "contact_damage": 0, "windup": 0.6, "recover": 0.7, "drops": {"coin": [1, 3]}},
 {"id": "brute", "sprite": "brute", "hp": 10, "speed": 28, "ai": "melee", "sight": 200, "attack_range": 24, "attack_damage": 2, "contact_damage": 0, "windup": 0.7, "recover": 0.9, "body_radius": 7, "hurt_size": [18, 22], "weapon_radius": 12, "reach": 15, "drops": {"coin": [8, 12], "heart": [1, 1]}}
]
```
