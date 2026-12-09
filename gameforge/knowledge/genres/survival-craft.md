---
id: G-SURVIVAL
kind: genre
title: 俯视角生存建造
aka: [生存建造, survival craft, 采集合成, 基地建设]
tags: [生存, 建造, 采集, 合成, 科技树, 饥饿, 昼夜, 季节, 基地, 探索, 俯视角]
refs: [Don't Starve, Core Keeper, Terraria, Valheim]
aesthetics: [探索, 表达, 挑战]
packs: []
platforms: [web, godot]
sources: ["对公开可玩作品 Don't Starve（Klei, 2013）、Core Keeper（Pugstorm, 2022/2024）、Terraria（Re-Logic, 2011）的观察", "Ernest Adams, Joris Dormans. Game Mechanics (2012)，内部经济"]
related: [P-RESOURCE-FLOW, T-FEEDBACK, T-LOOPS, P-CURVES]
use_when: 做“在危险的世界里采集、合成、建基地、熬过夜晚与季节”的游戏
---

# 俯视角生存建造

## 一句话

玩家被丢进一个陌生而危险的世界，靠采集和合成解决饥饿与夜晚的威胁，一步步建起自己的基地，再走向更远、更危险的地方。

## 目标体验

- 主乐趣：**探索**（未知的地图和资源）+ **表达**（自己的基地）。副乐趣：挑战（熬过夜晚、季节和首领）。
- 情绪弧线：第一天的慌张 → 稳定下来的安心 → 外出冒险的紧张 → 带回新东西升级基地的满足。

```pillars
[
 {"name": "从一无所有到安身立命", "desc": "第一天就有生存压力，几天后玩家拥有一个能抵御威胁的家"},
 {"name": "每次外出都有理由", "desc": "新资源只在更远更危险的地方，科技树推着玩家探索"},
 {"name": "基地是我的", "desc": "建造自由，基地外观和布局反映玩家的选择"}
]
```

## 核心循环

```loop name=survival layer=局
采集资源 -> 合成与建造
合成与建造 -> 工具与基地
工具与基地 -> 采集资源
工具与基地 -| 生存威胁
时间流逝 -> 饥饿与夜晚
饥饿与夜晚 -> 生存威胁
生存威胁 -| 采集资源
工具与基地 -> 探索远方
探索远方 -> 新资源
新资源 -> 合成与建造
工具与基地 -> 袭击强度
袭击强度 -| 工具与基地
```

## 必备系统

```systems
[
 {"id": "needs", "name": "生存需求", "must": true, "keywords": ["饥饿", "生命", "体温", "理智", "需求", "进食"],
  "why": "持续的轻压力，给采集一个理由", "experience": "肚子饿了要想办法，但不至于手忙脚乱",
  "rules": "饥饿等数值随时间下降，归零后持续掉血；食物有不同回复量和保存期", "params": ["进食间隔"],
  "edge": "睡觉、离线时需求是否下降要写清楚", "metric": "新手在第一天不会饿死（机器人默认策略）", "lenses": ["L-MEC-07"]},
 {"id": "gather-craft", "name": "采集与合成", "must": true, "keywords": ["采集", "合成", "配方", "工作台", "材料"],
  "why": "资源流的主体", "experience": "合出第一把斧头的成就感，配方一目了然",
  "rules": "资源节点可再生或不可再生；配方需要工作台解锁；合成界面显示缺什么", "params": ["首次合成时间"],
  "edge": "背包满时拾取物留在地上并提示；配方材料分散在多个箱子时合成界面也能读取附近箱子", "metric": "首次合成 ≤ 2 分钟", "lenses": ["L-UX-03"]},
 {"id": "tech-tree", "name": "科技进阶", "must": true, "keywords": ["科技", "解锁", "等级", "工作台", "进阶"],
  "why": "长线目标，推动探索", "experience": "每一档科技都打开新的地图区域和玩法",
  "rules": "每一档需要上一档无法获得的材料；4–6 档", "params": ["科技档数"],
  "edge": "", "metric": "每档科技都至少解锁一种新玩法（不只是数值）", "lenses": ["L-PLY-03"]},
 {"id": "base-building", "name": "基地建造", "must": true, "keywords": ["建造", "基地", "墙", "放置", "家具"],
  "why": "表达和安全感", "experience": "", "rules": "网格放置，可拆除返还材料；功能建筑提供增益", "params": [],
  "edge": "", "metric": "", "lenses": ["L-PLY-07"]},
 {"id": "day-night", "name": "昼夜与威胁节奏", "must": true, "keywords": ["昼夜", "夜晚", "季节", "怪物", "袭击"],
  "why": "把压力排成节奏", "experience": "天黑前要赶回家，夜里守着火堆",
  "rules": "白天采集探索，夜晚威胁上升；季节或事件周期带来新的压力", "params": ["一天时长"],
  "edge": "", "metric": "夜晚受伤次数至少是白天的 2 倍", "lenses": ["L-EXP-04"]},
 {"id": "save", "name": "存档与世界持久", "must": true, "keywords": ["存档", "世界", "持久"],
  "why": "基地和进度要保存", "experience": "", "rules": "自动存档；死亡惩罚可选（掉落背包/硬核）", "params": [],
  "edge": "", "metric": "", "lenses": ["L-PLY-08"]}
]
```

## 参数基线

```baseline
[
 {"param": "一天时长", "value": "6–12 分钟", "note": "Don't Starve 一天约 8 分钟", "basis": "对标"},
 {"param": "首次合成时间", "value": "≤ 2 分钟", "note": "", "basis": "经验值"},
 {"param": "进食间隔", "value": "约每游戏日 1–2 次", "note": "", "basis": "经验值"},
 {"param": "科技档数", "value": "4–6", "note": "", "basis": "经验值"},
 {"param": "第一次夜晚", "value": "开局 5–10 分钟", "note": "", "basis": "经验值"}
]
```

## 范围估算

内容量 = 最少量 + 每小时内容 × 目标时长；cost 是 Agent 每件大约分钟数（含检查）。scope_estimate 工具读这个块。

```scope
{
 "basis": "经验值：按本项目已做的三个 Demo 的实际产出和对标作品的公开内容量估的，只用于排期，不是行业标准",
 "default_hours": 5,
 "hours_note": "按一个存档玩到“稳定”的时长算",
 "items": [
  {"item": "资源", "table": "resources", "min": 6, "per_hour": 2, "cost": 5, "kind": "数据+图标"},
  {"item": "配方", "table": "recipes", "min": 15, "per_hour": 6, "cost": 3, "kind": "数据"},
  {"item": "建筑", "table": "buildings", "min": 6, "per_hour": 2, "cost": 15, "kind": "数据+美术"},
  {"item": "生物/威胁", "table": "enemies", "min": 4, "per_hour": 1.5, "cost": 15, "kind": "数据+美术+AI"},
  {"item": "生物群系", "min": 1, "per_hour": 0.6, "cost": 60, "kind": "地块+生成规则"},
  {"item": "音乐曲目", "glob": "specs/music/*.json", "min": 2, "per_hour": 0.8, "cost": 8, "kind": "音频"}
 ]
}
```

## 常见陷阱

- **开局太慢**：前十分钟只在砍树。第一次合成和第一次危险要早。
- **中期空洞**：基地稳定后没有新压力。用季节、袭击、新区域补。
- **背包与管理繁琐**：大量时间花在整理物品。
- **资源通胀**：后期资源堆成山没地方花。

## 验收指标

```metrics
[
 {"id": "first-craft", "metric": "首次合成时间", "target": "≤ 2 分钟", "how": "试玩/机器人"},
 {"id": "first-night", "metric": "第一天新手存活率", "target": "≥ 70%", "how": "试玩"},
 {"id": "tier-content", "metric": "每档科技解锁新玩法", "target": "100%", "how": "文稿"},
 {"id": "economy", "metric": "资源库存曲线", "target": "无长期单调堆积", "how": "numbers_sim 经济"}
]
```
