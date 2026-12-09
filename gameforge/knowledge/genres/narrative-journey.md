---
id: G-NARRATIVE-JOURNEY
kind: genre
title: 类灵魂摆渡人的横版剧情闯关
aka: [温馨经营叙事, 横版剧情冒险, cozy narrative adventure]
tags: [叙事, 剧情, 角色, 告别, 经营, 横版, 温馨, 船, 家园, 无失败]
refs: [Spiritfarer, A Short Hike, Night in the Woods, Gris]
aesthetics: [叙事, 幻想, 消遣]
packs: []
platforms: [web, godot]
sources: ["对公开可玩作品 Spiritfarer（Thunder Lotus, 2020）、A Short Hike（adamgryu, 2019）、Night in the Woods（Infinite Fall, 2017）的观察", "Scott Rigby, Richard Ryan. Glued to Games (2011)，关联需要"]
related: [T-SDT, L-NAR-04, L-NAR-02, T-LOOPS]
use_when: 做“以角色故事为核心、轻经营和轻跳跃为载体、没有硬失败”的游戏
---

# 类灵魂摆渡人的横版剧情闯关

## 一句话

玩家带着一群各有心事的同伴航行（或旅行），在横版场景里跳跃、采集、建造他们的家园，满足他们的愿望，听完他们的故事，最后亲手送他们离开。

## 目标体验

- 主乐趣：**叙事**（角色故事与告别）+ **幻想**（温柔的世界）。副乐趣：消遣（采集、种植、建造的小循环）。
- 情绪弧线：认识一个角色 → 慢慢了解他 → 完成他的心愿 → 告别的伤感与释然。

```pillars
[
 {"name": "每个同伴都是一个故事", "desc": "同伴有自己的愿望、性格和变化，玩家记得住他们的名字"},
 {"name": "照顾就是玩法", "desc": "做饭、建房、跑腿这些经营行为直接推进角色关系"},
 {"name": "没有失败，只有告别", "desc": "没有死亡和游戏结束，情绪高点来自告别而不是挑战"}
]
```

## 核心循环

```loop name=journey layer=局
探索场景 -> 收集材料
收集材料 -> 建造与制作
建造与制作 -> 满足同伴需求
满足同伴需求 -> 同伴关系
同伴关系 -> 解锁剧情
解锁剧情 -> 新能力与新地点
新能力与新地点 -> 探索场景
同伴关系 -> 告别
告别 -| 同伴数量
同伴数量 -> 满足同伴需求
```

## 必备系统

```systems
[
 {"id": "companions", "name": "同伴与关系", "must": true, "keywords": ["同伴", "角色", "关系", "好感", "心愿", "愿望"],
  "why": "故事的载体", "experience": "每个同伴有喜欢的食物、想去的地方和一段过去",
  "rules": "每个同伴有心情、偏好和 3–5 个故事节点；满足需求推进关系；节点触发对白", "params": ["每个同伴故事节点数"],
  "edge": "同时有多个同伴提出请求时的优先级显示", "metric": "每个同伴都有开始、转折、告别三段", "lenses": ["L-NAR-04", "L-PLY-05"]},
 {"id": "home-building", "name": "家园建造", "must": true, "keywords": ["建造", "家园", "船", "房间", "建筑"],
  "why": "照顾的可视化", "experience": "给同伴盖一间合他心意的小屋", "rules": "建筑提供生产功能并可装饰", "params": [],
  "edge": "", "metric": "", "lenses": ["L-PLY-07"]},
 {"id": "light-economy", "name": "轻经营：采集、种植、烹饪", "must": true, "keywords": ["采集", "种植", "烹饪", "制作", "材料"],
  "why": "日常的小循环", "experience": "放松、不赶时间", "rules": "配方简单，没有腐烂或惩罚性的时间压力", "params": [],
  "edge": "", "metric": "没有会导致损失的时间限制", "lenses": ["L-PLY-08"]},
 {"id": "traversal", "name": "横版移动与能力解锁", "must": true, "keywords": ["跳跃", "移动", "能力", "二段跳", "滑翔", "横版"],
  "why": "探索的手段，也是剧情推进的奖励", "experience": "新能力让之前够不着的地方可以去了",
  "rules": "轻度平台跳跃，没有死亡；能力随剧情解锁", "params": [], "edge": "掉落只回到附近平台", "metric": "", "lenses": ["L-EXP-03"]},
 {"id": "farewell", "name": "告别场景", "must": true, "keywords": ["告别", "离开", "结局", "送别"],
  "why": "情绪高点", "experience": "", "rules": "告别由玩家主动触发，有专门的演出和音乐", "params": [],
  "edge": "", "metric": "每个告别都有独立演出", "lenses": ["L-EXP-08", "L-NAR-08"]},
 {"id": "dialogue", "name": "对白与旗标", "must": true, "keywords": ["对白", "旗标", "剧情", ".dlg"],
  "why": "", "experience": "", "rules": "用 .dlg 写分支对白，旗标记录关系进度", "params": [], "edge": "", "metric": "story_compile 无错误", "lenses": ["L-NAR-05"]}
]
```

## 参数基线

```baseline
[
 {"param": "同伴数量", "value": "小体量 3–5 个", "note": "Spiritfarer 体量大得多，小团队要收缩", "basis": "经验值"},
 {"param": "每个同伴故事节点数", "value": "3–5", "note": "", "basis": "经验值"},
 {"param": "单次对白长度", "value": "3–8 句", "note": "", "basis": "经验值"},
 {"param": "一次游玩时长", "value": "20–40 分钟", "note": "", "basis": "经验值"},
 {"param": "失败惩罚", "value": "无", "note": "", "basis": "对标"}
]
```

## 范围估算

内容量 = 最少量 + 每小时内容 × 目标时长；cost 是 Agent 每件大约分钟数（含检查）。scope_estimate 工具读这个块。

```scope
{
 "basis": "经验值：按本项目已做的三个 Demo 的实际产出和对标作品的公开内容量估的，只用于排期，不是行业标准",
 "default_hours": 4,
 "hours_note": "按通关一遍算",
 "items": [
  {"item": "角色（完整故事线）", "table": "characters", "min": 3, "per_hour": 1.5, "cost": 90, "kind": "角色卡+对话+美术+告别"},
  {"item": "对话行", "min": 200, "per_hour": 250, "cost": 0.3, "kind": "文本（.dlg）"},
  {"item": "地点", "table": "places", "min": 3, "per_hour": 2, "cost": 40, "kind": "场景"},
  {"item": "活动/小游戏", "min": 2, "per_hour": 1, "cost": 60, "kind": "代码+手感"},
  {"item": "音乐曲目", "glob": "specs/music/*.json", "min": 3, "per_hour": 2, "cost": 8, "kind": "音频"}
 ]
}
```

## 常见陷阱

- **经营压过故事**：采集和管理太繁琐，玩家忘了为什么在做。
- **同伴雷同**：说话语气、需求都一样。
- **告别没有铺垫**：玩家还没在乎就要告别。
- **文字过多**：大段对白打断游玩节奏。

## 验收指标

```metrics
[
 {"id": "arcs", "metric": "每个同伴的故事三段齐全", "target": "100%", "how": "文稿/对白检查"},
 {"id": "remember", "metric": "试玩后能说出同伴名字和心愿", "target": "≥ 2 个", "how": "问卷"},
 {"id": "no-fail", "metric": "游戏中的失败/损失状态", "target": "0", "how": "文稿"},
 {"id": "dialogue", "metric": "story_compile", "target": "无错误", "how": "工具"}
]
```
