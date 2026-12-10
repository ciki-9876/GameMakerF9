---
id: BAL-NUMBERS
type: balance
title: 数值模拟报告
status: review
owner: Claude
generated: true
links: [BAL-SIMS, DATA-CARDS, DATA-ENEMIES, DATA-FIGHTS, DATA-STRINGS, SYS-DUEL, SYS-MAP]
refs: [Machinations, Ian Schreiber Game Balance Concepts]
---

# 数值模拟报告

由 numbers_sim 生成，不要手改：改数值表或模拟规格后重新运行。

## 数值表校验

```
== numbers: 4/4 通过
  [PASS] 数值块都是合法 JSON
  [PASS] 每张表的主键不重复
  [PASS] 数值规则（类型、范围、枚举、跨表引用、单调）全部满足
  [PASS] 由曲线生成的列和曲线一致
```

## 关卡节奏：fight_pacing

规格写在 [[BAL-SIMS]]。
图：`review/numbers/fight_pacing.png`。7 关（0 个休整点），秩相关 0.99，最大跳变 ×1.21，回落 0 次。

| 关卡 | 强度 | 玩家强度 | 难度 | 备注 |
| --- | --- | --- | --- | --- |
| f1 | 28 | 1.0 | 28.00 | |
| f2 | 34 | 1.1 | 29.57 | |
| e1 | 47 | 1.3 | 36.15 | |
| f3 | 58 | 1.4 | 40.00 | |
| f4 | 64 | 1.6 | 40.00 | |
| e2 | 77 | 1.8 | 44.00 | |
| f5 | 95 | 1.9 | 50.00 | |

校验：

```
== fight_pacing: 3/3 通过
  [PASS] 整体上升（秩相关 ≥ 0.8）：0.99
  [PASS] 相邻关卡难度跳变不超过 ×2.2：最大 ×1.21（f2→e1）
  [PASS] 最后一关是高潮（全程最难的前 10%）：50.00 / 最高 50.00
```

## 掉落收集：rare_rewards

规格写在 [[BAL-SIMS]]。
图：`review/numbers/rare_rewards.png`。集齐中位 8 次奖励、90% 15 次奖励，最难是 rare_1。

| 物品 | 单次掉率 | 首次掉落中位次数 |
| --- | --- | --- |
| rare_1 | 8.25% | 3 |
| rare_2 | 8.25% | 3 |
| rare_3 | 8.25% | 3 |
| rare_4 | 8.25% | 3 |
| （空） | 67.00% | - |

每次奖励掷 3 次；集齐目标：中位 8 次奖励，90% 15 次奖励，最多 40 次奖励。

校验：

```
== rare_rewards: 2/2 通过
  [PASS] 集齐目标的中位次数 在 6–12：8 次奖励
  [PASS] 集齐目标的 90% 次数 在 10–24：15 次奖励
```

