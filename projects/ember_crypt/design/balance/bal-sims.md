---
id: BAL-SIMS
type: balance
title: 数值节奏与模拟规格
status: review
owner: Claude
links: [BAL-NUMBERS, BAL-CURVES, SYS-META, DATA-UPGRADES, DATA-ENEMIES, DATA-ITEMS, LEVEL-ROOMS]
refs: [Hades, Enter the Gungeon, Machinations]
---

# 数值节奏与模拟规格

## 目标

战斗手感和单局通关率由 [[BAL-CURVES]] 的专用模型负责；这里补三件事，结果见 [[BAL-NUMBERS]]：

- 局外碎片经济：新手 6–15 局买满全部局外升级（和 [[SYS-META]] 的目标一致），期末不囤积碎片。
- 房间节奏：从入口到骷髅守卫，敌人总血量整体上升，中途要有喘息房，最后一间是全程高潮。
- 数值表护栏：敌人、商店、升级三张表的类型、范围和取值，防止手滑。

## 公式

- 每局碎片 = 每间房碎片 × 清掉的房间数 + 每击杀碎片 × 击杀数 + 通关奖励（数据来自 [[DATA-UPGRADES]] 的 meta 表）。新手第 s 局大约清 min(2+s, 8) 间、每间 2 只怪，第 8 局起开始通关。
- 升级价格直接读 [[DATA-UPGRADES]] 的 costs 列，第 n 级花 costs[n]。
- 房间强度 = 房间里所有敌人的生命之和（布局来自 [[LEVEL-ROOMS]]，生命来自 [[DATA-ENEMIES]]）；强度为 0 的房间（商店）算休整点，不参与趋势和跳变。
- 首领房允许 ×2.6 的跳变：骷髅守卫是全程高潮，前面有商店做缓冲。

## 参数

玩家画像沿用三档（新手/普通/熟练，收入倍率 0.75/1/1.3），以普通为验收基准；商店价格见 [[DATA-ITEMS]]。

```sim name=meta_shards kind=economy
{
 "sessions": 20,
 "runs": 200,
 "start": {"shards": 0},
 "sources": [{"res": "shards", "var": 0.25,
   "amount": "T('meta','shards_per_room')*min(2+s, 8) + T('meta','shards_per_kill')*2*min(2+s, 8) + (T('meta','shards_win') if s >= 8 else 0)"}],
 "sinks": [
  {"id": "vigor", "cost": {"shards": "T('upgrades','vigor','costs')[n]"}, "max": 2},
  {"id": "edge", "cost": {"shards": "T('upgrades','edge','costs')[n]"}, "max": 3},
  {"id": "footwork", "cost": {"shards": "T('upgrades','footwork','costs')[n]"}, "max": 2},
  {"id": "purse", "cost": {"shards": "T('upgrades','purse','costs')[n]"}, "max": 2}
 ],
 "policy": "cheapest",
 "profiles": {"新手": {"income": 0.75}, "普通": {"income": 1.0}, "熟练": {"income": 1.3}},
 "target_profile": "新手",
 "targets": {"all_bought_session": [6, 15]}
}
```

```sim name=room_pacing kind=pacing
{
 "table": "rooms",
 "label": "name",
 "intensity": "tsum('enemies', cells(r), 'hp')",
 "rest_below": 0,
 "targets": {"trend_min": 0.7, "max_jump": 2.6, "relief_every": 4, "final_peak": true}
}
```

```schema table=enemies
{
 "hp": {"type": "int", "min": 1, "max": 30},
 "speed": {"type": "number", "min": 10, "max": 120},
 "ai": {"enum": ["hopper", "flyer", "melee"]},
 "windup": {"type": "number", "min": 0.3, "required": false},
 "attack_damage": {"type": "int", "min": 1, "max": 3, "required": false}
}
```

```schema table=items
{
 "kind": {"enum": ["passive", "consumable"]},
 "price": {"type": "int", "min": 1, "max": 40}
}
```

```schema table=upgrades
{
 "costs": {"type": "int", "min": 1, "max": 100}
}
```
