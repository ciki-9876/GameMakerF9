---
id: DATA-UPGRADES
type: content
title: 余烬祭坛升级
status: review
owner: Claude
links: [SYS-META, DATA-PLAYER]
refs: [Hades]
---

# 余烬祭坛升级

## 概述

局外成长的 4 项升级和碎片结算规则，规则见 [[SYS-META]]。

## 清单

| 升级 | 每级效果 | 等级 | 价格 |
| --- | --- | --- | --- |
| 体魄 | 生命上限 +1 | 2 | 20 / 45 |
| 锋刃 | 攻击间隔 ×0.9 | 3 | 15 / 30 / 50 |
| 步法 | 翻滚速度 ×1.08，移速 ×1.05 | 2 | 12 / 28 |
| 钱袋 | 开局金币 +8 | 2 | 10 / 25 |

## 数据

```data table=upgrades key=id
[
 {"id": "vigor", "name": "体魄", "icon": "heart", "desc": "生命上限 +1", "name_en": "Vigor", "desc_en": "Max HP +1", "costs": [20, 45], "add": {"max_hp": 1}},
 {"id": "edge", "name": "锋刃", "icon": "sword", "desc": "攻击更快 10%", "name_en": "Edge", "desc_en": "Attack 10% faster", "costs": [15, 30, 50], "mul": {"attack_cooldown": 0.9}},
 {"id": "footwork", "name": "步法", "icon": "boots", "desc": "翻滚与移速提升", "name_en": "Footwork", "desc_en": "Faster roll & run", "costs": [12, 28], "mul": {"roll_speed": 1.08, "speed": 1.05}},
 {"id": "purse", "name": "钱袋", "icon": "coin", "desc": "开局金币 +8", "name_en": "Purse", "desc_en": "Start with +8 coins", "costs": [10, 25], "add": {"start_coins": 8}}
]
```

```data table=meta mode=raw
{"shards_per_room": 4, "shards_per_kill": 0.5, "shards_win": 15, "save_slot": "meta"}
```
