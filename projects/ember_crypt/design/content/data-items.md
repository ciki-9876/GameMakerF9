---
id: DATA-ITEMS
type: content
title: 道具图鉴
status: review
owner: Claude
links: [SYS-ITEMS, DATA-PLAYER]
refs: [Enter the Gungeon]
---

# 道具图鉴

## 概述

第一批 6 件道具，覆盖攻击、生存、机动三个方向，规则见 [[SYS-ITEMS]]，可改的参数名见 [[DATA-PLAYER]]。

## 清单

| 道具 | 效果 | 价格 |
| --- | --- | --- |
| 磨刀石 | 攻击伤害 +1 | 16 |
| 余烬护符 | 攻击间隔 ×0.75 | 14 |
| 疾风靴 | 移速 ×1.15，翻滚速度 ×1.1 | 12 |
| 心之容器 | 生命上限 +1 并回 1 血 | 14 |
| 铁圆盾 | 受击无敌时间 ×1.5 | 10 |
| 回复药 | 立即回 2 血 | 6 |

## 数据

```data table=items key=id
[
 {"id": "whetstone", "name": "磨刀石", "name_en": "Whetstone", "kind": "passive", "icon": "sword", "price": 16, "add": {"attack_damage": 1}},
 {"id": "ember_charm", "name": "余烬护符", "name_en": "Ember Charm", "kind": "passive", "icon": "amulet", "price": 14, "mul": {"attack_cooldown": 0.75}},
 {"id": "swift_boots", "name": "疾风靴", "name_en": "Swift Boots", "kind": "passive", "icon": "boots", "price": 12, "mul": {"speed": 1.15, "roll_speed": 1.1}},
 {"id": "heart_vessel", "name": "心之容器", "name_en": "Heart Vessel", "kind": "passive", "icon": "heart", "price": 14, "max_hp": 1},
 {"id": "iron_buckler", "name": "铁圆盾", "name_en": "Iron Buckler", "kind": "passive", "icon": "shield", "price": 10, "mul": {"invuln_time": 1.5}},
 {"id": "potion", "name": "回复药", "name_en": "Potion", "kind": "consumable", "icon": "potion", "price": 6, "heal": 2}
]
```
