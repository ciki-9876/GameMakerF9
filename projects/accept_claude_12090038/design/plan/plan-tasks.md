---
id: PLAN-TASKS
type: note
title: 任务看板
status: draft
owner: 你和工匠
links: [VISION, CORE-LOOP, TECH-ARCH, PROTO-01]
refs: []
---

# 任务看板

工匠每做完一步就更新这里，面板的「任务」栏读的就是这张表。状态：todo（待做）、doing（在做）、done（完成）。

## 数据

```data table=tasks key=id
[
 {"id": "T1", "area": "design", "title": "和工匠讨论玩法，写好愿景和核心循环", "status": "doing"},
 {"id": "T1b", "area": "design", "title": "褪色与记事本、心事与相册两份系统文稿和原型假设卡 PROTO-01（待用户拍板）", "status": "done"},
 {"id": "T3a", "area": "code", "title": "PROTO-01 灰盒原型：一屏小镇、10 样事物、5 件心事、7 天", "status": "todo"},
 {"id": "T2", "area": "art", "title": "主角、场景、界面的美术配方和第一批资产", "status": "todo"},
 {"id": "T3", "area": "code", "title": "核心玩法原型（替换起始场景）", "status": "todo"},
 {"id": "T4", "area": "test", "title": "每个系统的单元测试和一个自动试玩机器人", "status": "todo"},
 {"id": "T5", "area": "audio", "title": "音效和配乐", "status": "todo"}
]
```
