---
id: PLAN-TASKS
type: note
title: 任务看板
status: draft
owner: 你和工匠
links: [VISION, CORE-LOOP, TECH-ARCH]
refs: []
---

# 任务看板

工匠每做完一步就更新这里，面板的「任务」栏读的就是这张表。状态：todo（待做）、doing（在做）、done（完成）。

首个版本做：一处花园、主角走位、回旋镖去回双程割草（[[SYS-BOOMERANG]]）、杂草再生和计分（[[SYS-WEEDS]]）、60 秒一局和结算重开。不做：多关卡、升级、敌人、联网排行。

## 数据

```data table=tasks key=id
[
 {"id": "T1", "area": "design", "title": "和工匠讨论玩法，写好愿景和核心循环", "status": "done"},
 {"id": "T2", "area": "art", "title": "主角、场景、界面的美术配方和第一批资产", "status": "todo"},
 {"id": "T3", "area": "code", "title": "核心玩法原型（替换起始场景）", "status": "done"},
 {"id": "T4", "area": "test", "title": "每个系统的单元测试和一个自动试玩机器人", "status": "done"},
 {"id": "T5", "area": "audio", "title": "音效和配乐", "status": "todo"}
]
```
