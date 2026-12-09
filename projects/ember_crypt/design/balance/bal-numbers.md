---
id: BAL-NUMBERS
type: balance
title: 数值模拟报告
status: review
owner: Claude
generated: true
links: [BAL-SIMS, DATA-ENEMIES, DATA-ITEMS, DATA-PLAYER, DATA-STRINGS, DATA-UPGRADES, LEVEL-ROOMS, SYS-FEEL]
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

## 经济循环：meta_shards

规格写在 [[BAL-SIMS]]。
图：`review/numbers/meta_shards.png`。新手 第 9 场买齐，普通 第 8 场买齐，熟练 第 7 场买齐。

| 玩家 | 买齐全部（场） | 期末存量/单场收入 | 花费比例 |
| --- | --- | --- | --- |
| 新手 | 9 | 11.5 | shards 34% |
| 普通 | 8 | 12.7 | shards 26% |
| 熟练 | 7 | 13.3 | shards 20% |

| 消耗点 | 新手 买齐（场） | 普通 买齐（场） | 熟练 买齐（场） |
| --- | --- | --- | --- |
| vigor | 8 | 7 | 6 |
| edge | 9 | 8 | 7 |
| footwork | 6 | 5 | 4 |
| purse | 5 | 4 | 4 |

校验：

```
== meta_shards: 1/1 通过
  [PASS] 新手玩家买齐全部消耗点的场次 在 6–15：9 场
```

## 关卡节奏：room_pacing

规格写在 [[BAL-SIMS]]。
图：`review/numbers/room_pacing.png`。6 关（1 个休整点），秩相关 0.97，最大跳变 ×2.13，回落 1 次。

| 关卡 | 强度 | 备注 |
| --- | --- | --- |
| entrance | 2 | |
| hall | 5 | |
| deep_1 | 5 | |
| deep_2 | 6 | |
| shop | 0 | 休整 |
| warden | 13 | |

校验：

```
== room_pacing: 4/4 通过
  [PASS] 整体上升（秩相关 ≥ 0.7）：0.97
  [PASS] 相邻关卡难度跳变不超过 ×2.6：最大 ×2.13（entrance→hall）
  [PASS] 每 4 关里至少有一次喘息（难度回落）：1 次回落
  [PASS] 最后一关是高潮（全程最难的前 10%）：13.00 / 最高 13.00
```

