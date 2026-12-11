---
id: BAL-NUMBERS
type: balance
title: 数值模拟报告
status: review
owner: Claude
generated: true
links: [DATA-CARDS, DATA-ENEMIES, DATA-EVENTS, DATA-FIGHTS, DATA-STRINGS, LVL-FLOOR1, PLAN-INVARIANTS, STORY-TOWER, STYLE-BIBLE, SYS-DUEL, SYS-MAP]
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

提示（不算失败）：

- beats.r6.intensity=1 偏离整列趋势 ×0.2

## 关卡节奏：floor1-pacing

规格写在 [[LVL-FLOOR1]]。
图：`review/numbers/floor1-pacing.png`。7 关（1 个休整点），秩相关 0.66，最大跳变 ×1.90，回落 2 次。

| 关卡 | 强度 | 备注 |
| --- | --- | --- |
| r1 | 5 | |
| r2 | 3.89 | |
| r3 | 4.24 | |
| r4 | 4.49 | |
| r5 | 5.02 | |
| r6 | 1 | 休整 |
| r7 | 10 | |

校验：

```
== floor1-pacing: 3/3 通过
  [PASS] 整体上升（秩相关 ≥ 0.5）：0.66
  [PASS] 每 4 关里至少有一次喘息（难度回落）：2 次回落
  [PASS] 最后一关是高潮（全程最难的前 10%）：10.00 / 最高 10.00
```

