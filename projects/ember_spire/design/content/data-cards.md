---
id: DATA-CARDS
type: content
title: 牌
status: review
owner: Claude
links: [SYS-DUEL]
refs: []
---

# 牌

## 概述

起始牌组 10 张（5 斩击、4 格挡、1 火花）；奖励池里有普通牌和稀有牌。字段：cost 能量、dmg 伤害、hits 段数、target（enemy 单体 / all 全体 / self）、block 格挡、draw 抽牌、energy 回能、heal 治疗、strength 力量、turn_block 每回合格挡、weak/vuln 回合数、exhaust 消耗、icon 牌面图标（界面套件里的 icon_*）。

## 清单

| 稀有度 | 牌 |
| --- | --- |
| 起始 | 斩击、格挡、火花 |
| 普通 | 横扫、重劈、双刃、壁垒、闪身、虚弱咒、包扎、凝神、连打 |
| 稀有 | 怒意、铁壁、烈焰、处决 |

## 数据

```data table=cards key=id
[
 {"id": "strike", "name": "斩击", "name_en": "Strike", "name_ja": "斬撃", "cost": 1, "type": "attack", "target": "enemy", "dmg": 6, "icon": "sword", "rarity": "starter"},
 {"id": "guard", "name": "格挡", "name_en": "Guard", "name_ja": "防御", "cost": 1, "type": "skill", "target": "self", "block": 5, "icon": "shield", "rarity": "starter"},
 {"id": "spark", "name": "火花", "name_en": "Spark", "name_ja": "火花", "cost": 0, "type": "attack", "target": "enemy", "dmg": 3, "draw": 1, "icon": "bomb", "rarity": "starter"},
 {"id": "cleave", "name": "横扫", "name_en": "Cleave", "name_ja": "薙ぎ払い", "cost": 1, "type": "attack", "target": "all", "dmg": 7, "icon": "sword", "rarity": "common"},
 {"id": "heavy", "name": "重劈", "name_en": "Heavy Blow", "name_ja": "重撃", "cost": 2, "type": "attack", "target": "enemy", "dmg": 14, "vuln": 2, "icon": "sword", "rarity": "common"},
 {"id": "twin", "name": "双刃", "name_en": "Twin Cut", "name_ja": "双刃", "cost": 1, "type": "attack", "target": "enemy", "dmg": 4, "hits": 2, "icon": "sword", "rarity": "common"},
 {"id": "barrier", "name": "壁垒", "name_en": "Barrier", "name_ja": "障壁", "cost": 2, "type": "skill", "target": "self", "block": 13, "icon": "shield", "rarity": "common"},
 {"id": "dodge", "name": "闪身", "name_en": "Sidestep", "name_ja": "身かわし", "cost": 1, "type": "skill", "target": "self", "block": 6, "draw": 1, "icon": "boots", "rarity": "common"},
 {"id": "hex", "name": "虚弱咒", "name_en": "Hex", "name_ja": "衰弱", "cost": 1, "type": "skill", "target": "enemy", "dmg": 3, "weak": 2, "icon": "amulet", "rarity": "common"},
 {"id": "mend", "name": "包扎", "name_en": "Bandage", "name_ja": "手当て", "cost": 1, "type": "skill", "target": "self", "heal": 7, "exhaust": true, "icon": "potion", "rarity": "common"},
 {"id": "focus", "name": "凝神", "name_en": "Focus", "name_ja": "集中", "cost": 0, "type": "skill", "target": "self", "energy": 1, "draw": 1, "exhaust": true, "icon": "key", "rarity": "common"},
 {"id": "flurry", "name": "连打", "name_en": "Flurry", "name_ja": "連打", "cost": 1, "type": "attack", "target": "enemy", "dmg": 2, "hits": 4, "icon": "sword", "rarity": "common"},
 {"id": "rage", "name": "怒意", "name_en": "Rage", "name_ja": "怒り", "cost": 1, "type": "power", "target": "self", "strength": 2, "icon": "heart", "rarity": "rare"},
 {"id": "fortress", "name": "铁壁", "name_en": "Fortress", "name_ja": "鉄壁", "cost": 2, "type": "power", "target": "self", "turn_block": 4, "icon": "shield", "rarity": "rare"},
 {"id": "inferno", "name": "烈焰", "name_en": "Inferno", "name_ja": "烈火", "cost": 2, "type": "attack", "target": "all", "dmg": 11, "icon": "bomb", "rarity": "rare"},
 {"id": "execute", "name": "处决", "name_en": "Execute", "name_ja": "処刑", "cost": 2, "type": "attack", "target": "enemy", "dmg": 20, "icon": "sword", "rarity": "rare"}
]
```
