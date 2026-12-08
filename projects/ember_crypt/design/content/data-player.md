---
id: DATA-PLAYER
type: content
title: 主角参数
status: review
owner: Claude
links: [SYS-COMBAT, BAL-CURVES]
refs: [Enter the Gungeon]
---

# 主角参数

## 概述

主角“守火人”：一把短剑、一次翻滚，5 点生命。美术配方 specs/char/hero.json（8 方向，待机/走/攻击/受击/死亡/翻滚）。

## 清单

| 参数 | 值 | 理由 |
| --- | --- | --- |
| 生命上限 | 5 | 一局 5 个房间，平均每房允许挨 1 下 |
| 移动速度 | 80 | 快于所有地面敌人，慢于蝙蝠 |
| 攻击冷却 | 0.3 秒 | 与骷髅 0.5 秒硬直配合，可以惩罚 1 刀 |
| 翻滚 | 0.32 秒、170 速度 | 距离约 54 像素，大于骷髅剑的判定 |

## 数据

```data table=player key=id
[{"id": "player", "sprite": "hero", "max_hp": 6, "speed": 80, "invuln_time": 0.8, "attack_damage": 1, "attack_radius": 12, "attack_cooldown": 0.3, "attack_time": 0.25, "knockback": 140, "roll_speed": 170, "roll_time": 0.32}]
```
