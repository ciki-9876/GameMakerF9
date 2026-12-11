---
id: PLAN-INVARIANTS
type: note
title: 项目不变量
status: draft
owner: 你和工匠
links: [BAL-EXPERIMENTS]
generated: true
next_id: 3
---

# 项目不变量

由 invariant_add / invariant_check 维护（可以手改表格里的 statement、tier、status）。已经被实验、测试或你确认过、以后不能悄悄改坏的事实。编号 INV-1、INV-2… 不复用。
check：`exp:实验名`（实验目标全部命中）、`test:文件名片段`（这些测试全过）、`sim:模拟名`（数值模拟命中目标）、`manual`（人工确认）。
tier：commit（每次验收都跑，在「测试与试玩」关里）、slow（要跑时才跑）、manual（不自动跑，只记上次确认的日期）。
status：active（生效）、paused（暂停，比如设计改了还没重新确认）。

## 数据

```data table=invariants key=id
[
{"id": "INV-1", "statement": "打开灯火时聪明机器人胜率比关掉高至少 5 个百分点，且打开时不超过 97%（灯火有用但不是必赢）", "check": "exp:EXP-01", "tier": "commit", "source": "EXP-01 报告，PROTO-01 成功标准", "status": "active", "last_ok": "2026-12-10", "last": "通过"},
{"id": "INV-2", "statement": "聪明机器人烧牌的回合占 20%–40%（烧牌常用但不是每回合都烧）", "check": "exp:EXP-02", "tier": "commit", "source": "EXP-02 报告，PROTO-01 成功标准", "status": "active", "last_ok": "2026-12-10", "last": "通过"}
]
```
