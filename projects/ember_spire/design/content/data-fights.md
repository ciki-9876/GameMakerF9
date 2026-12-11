---
id: DATA-FIGHTS
type: content
title: 战斗编排
status: review
owner: Claude
links: [SYS-DUEL, DATA-ENEMIES, SYS-MAP]
refs: []
---

# 战斗编排

## 概述

第一层的战斗池。地图（[[SYS-MAP]]）在前半层从 tier 1 里抽普通战，后半层从 tier 2 里抽；精英节点抽 kind=elite（掉牌时稀有牌概率翻倍、金币更多）；首领节点打 kind=boss。没有地图表的项目仍按 n 顺序一场接一场打。

## 清单

前半层：史莱姆、两只蝙蝠、蝙蝠和史莱姆。后半层：骷髅兵和史莱姆、骷髅兵和两只蝙蝠、两个骷髅兵。精英：骨甲队长、余烬黏怪带一只蝙蝠。首领：蛮兵首领。

## 数据

```data table=fights key=id
[
 {"id": "f1", "n": 1, "tier": 1, "title": "林边的黏液", "title_en": "Slime at the Edge", "title_ja": "森のはずれの粘液", "enemies": ["slime"]},
 {"id": "f2", "n": 2, "tier": 1, "title": "洞口蝠群", "title_en": "Bats at the Cave", "title_ja": "洞窟のコウモリ", "enemies": ["bat", "bat"]},
 {"id": "f6", "n": 3, "tier": 1, "title": "灰里的影子", "title_en": "Shadows in the Ash", "title_ja": "灰の中の影", "enemies": ["bat", "slime"]},
 {"id": "f3", "n": 4, "tier": 2, "title": "骨头守卫", "title_en": "Bone Guard", "title_ja": "骨の番人", "enemies": ["skeleton", "slime"]},
 {"id": "f4", "n": 5, "tier": 2, "title": "混战", "title_en": "Melee", "title_ja": "乱戦", "enemies": ["skeleton", "bat", "bat"]},
 {"id": "f7", "n": 6, "tier": 2, "title": "双骨", "title_en": "Two Bones", "title_ja": "二体の骨", "enemies": ["skeleton", "skeleton"]},
 {"id": "e1", "n": 7, "kind": "elite", "title": "骨甲队长", "title_en": "The Bone Captain", "title_ja": "骨鎧の隊長", "enemies": ["bone_captain"]},
 {"id": "e2", "n": 8, "kind": "elite", "title": "余烬黏怪", "title_en": "The Ember Slime", "title_ja": "残り火スライム", "enemies": ["ember_slime", "bat"]},
 {"id": "f5", "n": 9, "kind": "boss", "title": "首领", "title_en": "The Chief", "title_ja": "首領", "enemies": ["brute"]}
]
```
