---
id: BAL-SIMS
type: balance
title: 数值节奏与模拟规格
status: review
owner: Claude
links: [BAL-NUMBERS, SYS-DUEL, DATA-CARDS, DATA-ENEMIES, DATA-FIGHTS]
refs: [Slay the Spire, Machinations]
---

# 数值节奏与模拟规格

## 目标

单局胜负由试玩机器人验收（聪明机器人全胜、弱机器人至少输一场）；这里补节奏和收集，结果见 [[BAL-NUMBERS]]：

- 五场对决的压力整体上升，最后的首领是全程高潮，牌组成长跟得上但不会反超。
- 稀有卡：中位 6–12 次奖励（约 2–3 局，每局 4 次三选一）见到全部 4 张稀有卡。
- 数值表护栏：卡牌费用、稀有度、对决引用的敌人都合法。

## 公式

- 对决压力 = 敌人生命之和（[[DATA-FIGHTS]] 的 enemies 列引用 [[DATA-ENEMIES]]）÷ 牌组强度；牌组每赢一场多一张奖励牌，强度按每场 +15% 估算。
- 奖励三选一：每个选项 33% 从稀有池抽、否则从普通池抽（规则见 [[SYS-DUEL]]，卡牌见 [[DATA-CARDS]]）。模拟允许同屏重复，结果略偏保守。

## 参数

4 张稀有卡 × 每张 33%/4 ≈ 8.3%，12 张普通/初始卡平分剩下的 67%；每次奖励掷 3 次。

```sim name=fight_pacing kind=pacing
{
 "table": "fights",
 "label": "id",
 "intensity": "tsum('enemies', r.enemies, 'hp')",
 "power_expr": "1 + 0.15*i",
 "targets": {"trend_min": 0.8, "max_jump": 2.2, "final_peak": true}
}
```

```sim name=rare_rewards kind=drops
{
 "items": [
  {"id": "rare_1", "weight": 8.25}, {"id": "rare_2", "weight": 8.25}, {"id": "rare_3", "weight": 8.25}, {"id": "rare_4", "weight": 8.25}
 ],
 "nothing": 67,
 "rolls": 3,
 "unit": "次奖励",
 "goal": "all",
 "runs": 3000,
 "targets": {"runs_p50": [6, 12], "runs_p90": [10, 24]}
}
```

```schema table=cards
{
 "cost": {"type": "int", "min": 0, "max": 3},
 "type": {"enum": ["attack", "skill", "power"]},
 "rarity": {"enum": ["starter", "common", "rare"]},
 "dmg": {"type": "int", "min": 1, "max": 30, "required": false}
}
```

```schema table=fights
{
 "n": {"type": "int", "min": 1, "monotonic": "strict_inc"},
 "enemies": {"ref": "enemies"},
 "kind": {"enum": ["fight", "elite", "boss"]},
 "tier": {"type": "int", "min": 1, "max": 2}
}
```

```schema table=enemies
{
 "hp": {"type": "int", "min": 1, "max": 200}
}
```
