---
id: BAL-EXPERIMENTS
type: balance
title: 实验：灯火规则的机器人证据
status: review
owner: Claude
links: [PROTO-01, SYS-LANTERN, SYS-DUEL]
refs: [Wilson score interval]
---

# 实验：灯火规则的机器人证据

把 [[PROTO-01]] 的机器验证从“跑 40 局看一眼”变成可复现的实验：每组用同一批种子跑真实的卡牌逻辑（`web/tests/sim_duel.mjs`，聪明机器人），给 95% 区间，报告写在 `experiments/<实验>/<时间>/REPORT.md`，第一行是快照 id。结论被接受后登记为项目不变量（[[PLAN-INVARIANTS]]），以后改数值时 QA 会替我们盯着。

## 目标

- EXP-01：灯火有用但不是必赢。打开灯火时聪明机器人胜率比关掉高至少 5 个百分点（按种子配对的差值），且打开时胜率不超过 97%。
- EXP-02：烧牌是常见的取舍，不是每回合的固定动作。聪明机器人烧牌的回合占 20%–40%。

## 公式

- 胜率 = 赢的局数 / 局数，区间用 Wilson；差值按种子配对（两组同一个种子发同样的牌），区间用正态近似。
- 烧牌回合占比 = 每局烧牌次数 / 每局回合数（每回合最多烧 1 张），区间用正态近似。

## 参数

```sim name=EXP-01 kind=game
{"title": "灯火开/关的胜率差", "hypothesis": "打开灯火（烧牌换能量）后聪明机器人更常赢，但不是必赢",
 "entry": "sim_duel.mjs", "seeds": 400,
 "arms": [{"name": "off", "patch": {"duel.rules.lantern": null}}, {"name": "on"}],
 "control": "off", "metrics": ["won", "floor", "turns_per_fight"],
 "targets": [{"metric": "won", "diff": ["on", "off"], "min": 0.05},
             {"metric": "won", "arm": "on", "max": 0.97}]}
```

```sim name=EXP-02 kind=game
{"title": "烧牌回合占比", "hypothesis": "聪明机器人在 20%–40% 的回合里烧牌：常用，但不是每回合都烧",
 "entry": "sim_duel.mjs", "seeds": 400,
 "arms": [{"name": "on"}], "metrics": ["burn_share", "won"],
 "targets": [{"metric": "burn_share", "arm": "on", "min": 0.2, "max": 0.4}]}
```
