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
 {"id": "T2", "area": "design", "title": "拍板：渲染方案、操作方式、题材名，写进技术架构", "status": "doing"},
 {"id": "T3", "area": "design", "title": "系统文稿：第一人称视角与移动（视野、灯光、身后来怪提示）", "status": "todo"},
 {"id": "T4", "area": "design", "title": "系统文稿：自动武器（朝向类型）+ 武器表 6 把", "status": "todo"},
 {"id": "T5", "area": "design", "title": "系统文稿：经验、升级三选一、被动表、进化", "status": "todo"},
 {"id": "T6", "area": "design", "title": "内容文稿：敌人表 6+1 与刷怪曲线", "status": "todo"},
 {"id": "T7", "area": "design", "title": "关卡文稿：楼层生成（房间、走廊、钥匙、封印门）", "status": "todo"},
 {"id": "T8", "area": "code", "title": "第一人称渲染原型：320×180 画面、网格墙、灯光雾、公告板怪物", "status": "todo"},
 {"id": "T9", "area": "code", "title": "移动与墙体碰撞 + test_move", "status": "todo"},
 {"id": "T10", "area": "code", "title": "刷怪与怪物寻路（流场）+ test_spawner", "status": "todo"},
 {"id": "T11", "area": "code", "title": "2 把武器、经验宝石、升级三选一界面 + 测试", "status": "todo"},
 {"id": "T12", "area": "art", "title": "墓穴墙/地砖贴图、灯笼手部、3 种怪物正面精灵", "status": "todo"},
 {"id": "T13", "area": "test", "title": "自动试玩 bot：第 1 层存活 3 分钟", "status": "todo"},
 {"id": "T14", "area": "audio", "title": "第一批音效：命中、击杀、拾取、升级、受伤", "status": "todo"}
]
```
