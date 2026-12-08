---
id: PLAN-TASKS
type: note
title: 任务看板
status: draft
owner: 你和工匠
links: [VISION, CORE-LOOP, TECH-ARCH, SYS-CART]
refs: []
---

# 任务看板

工匠每做完一步就更新这里，面板的「任务」栏读的就是这张表。状态：todo（待做）、doing（在做）、done（完成）。

## 数据

```data table=tasks key=id
[
 {"id": "T1", "area": "design", "title": "和工匠讨论玩法，写好愿景和核心循环", "status": "doing"},
 {"id": "T2", "area": "art", "title": "主角、场景、界面的美术配方和第一批资产（已做：矿车 3 帧、金矿石；待做：轨道、矿洞背景、宝石）", "status": "doing"},
 {"id": "T3", "area": "code", "title": "核心玩法原型：自动前进、空格吸上轨、断口掉落、距离（SYS-CART）", "status": "done"},
 {"id": "T4", "area": "test", "title": "每个系统的单元测试和一个自动试玩机器人", "status": "done"},
 {"id": "T5", "area": "audio", "title": "音效和配乐", "status": "todo"},
 {"id": "T6", "area": "code", "title": "矿石收集与计分、随距离加速、结算显示得分（SYS-SCORE）", "status": "done"},
 {"id": "T7", "area": "test", "title": "计分测试和会玩的机器人（跑过 30 秒）", "status": "done"}
]
```
