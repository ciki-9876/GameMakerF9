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

## 数据

```data table=tasks key=id
[
 {"id": "T1", "area": "design", "title": "和工匠讨论玩法，写好愿景和核心循环", "status": "done"},
 {"id": "T2", "area": "design", "title": "拍板后写系统文稿：飞行、声波与发光、沉睡者、晶簇与出口", "status": "done"},
 {"id": "T3", "area": "code", "title": "灰盒原型：测试洞穴里飞行 + 短/长声波 + 墙面亮起渐暗（不用美术）", "status": "done"},
 {"id": "T4", "area": "test", "title": "声波与发光的单元测试 + 自动试玩机器人（飞到出口）", "status": "done"},
 {"id": "T5", "area": "audio", "title": "第一批音效：短/长声波、撞墙、惊醒、出口风声循环", "status": "done"},
 {"id": "T6", "area": "code", "title": "沉睡者：被声波惊醒、朝声源移动、睡回去；碰到后回晶簇", "status": "done"},
 {"id": "T7", "area": "code", "title": "回声晶簇检查点 + 出口 + 通关结算（按发声次数评价）", "status": "done"},
 {"id": "T8", "area": "art", "title": "美术配方：蝙蝠、洞壁发光图块、两种沉睡者、晶簇、出口光缝", "status": "done"},
 {"id": "T9", "area": "level", "title": "三个洞穴：教学、潜行、追逃", "status": "done"}
]
```
