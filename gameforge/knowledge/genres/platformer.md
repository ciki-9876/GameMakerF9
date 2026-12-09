---
id: G-PLATFORMER
kind: genre
title: 横版平台跳跃
aka: [平台跳跃, 精密平台, platformer, 类蔚蓝]
tags: [平台跳跃, 跳跃, 手感, 土狼时间, 跳跃缓冲, 关卡, 检查点, 收集品, 横版]
refs: [Celeste, Super Meat Boy, Hollow Knight, Super Mario Bros. Wonder]
aesthetics: [挑战, 感官, 探索]
packs: [platformer]
platforms: [web, godot]
sources: ["对公开可玩作品 Celeste（Maddy Makes Games, 2018）、Super Meat Boy（Team Meat, 2010）的观察", "Maddy Thorson 关于 Celeste 宽容机制（土狼时间、跳跃缓冲等）的公开分享（2018）", "林田宏一关于马里奥关卡四步结构的访谈（2012）"]
related: [T-FEEL, T-LEARNING, P-TEACH4, T-DIFFICULTY, P-BEATS]
use_when: 做以跳跃为核心操作的横版游戏
---

# 横版平台跳跃

## 一句话

玩家操纵一个手感精确的角色，在一屏一屏的关卡里跳过深坑、尖刺和敌人；死亡瞬间重来，越来越难的跳跃组合考验并奖励玩家逐渐熟练的手指。

## 目标体验

- 主乐趣：**挑战**（死很多次后终于过去）+ **感官**（跳跃本身的手感）。副乐趣：探索（藏起来的收集品）。
- 核心情绪弧线：一屏之内“试 → 死 → 懂 → 过”，一章之内新机制登场、变奏、考验。
- 目标玩家：喜欢精确操作、愿意反复尝试的玩家；也要通过辅助选项照顾只想看风景和故事的人。

```pillars
[
 {"name": "跳跃本身就舒服", "desc": "没有关卡也愿意来回跳；手感指标落在对标区间"},
 {"name": "死得快、回得快", "desc": "死亡到重新操控不超过 1 秒，失败只损失这一屏"},
 {"name": "每屏教一件事", "desc": "每一屏都有一个清楚的挑战点，新机制按教-练-变-考登场"}
]
```

## 核心循环

```loop name=platformer layer=遭遇
尝试跳跃 -> 死亡
死亡 -> 理解路线
理解路线 -> 操作熟练
操作熟练 -> 通过一屏
操作熟练 -| 死亡
通过一屏 -> 新机制
新机制 -> 尝试跳跃
```

- 秒级：起跳、空中修正、落地，土狼时间和跳跃缓冲吃掉误差。
- 一屏（10–60 秒）：读出路线 → 尝试 → 死亡 → 修正 → 通过。
- 一章（10–30 分钟）：新机制按四步登场，章末一个综合考验。
- 长线：收集品、隐藏关、速通与死亡数。

## 必备系统

```systems
[
 {"id": "movement", "name": "移动与跳跃", "must": true, "keywords": ["跳跃", "移动", "加速", "重力", "可变跳高", "土狼", "缓冲"],
  "why": "整个游戏的操作层，手感决定一切", "experience": "按得越久跳得越高，空中能修正方向，落地干脆",
  "rules": "整数像素位置，水平有加速和减速；可变跳高（松开跳键截断上升）；下落速度上限；土狼时间与跳跃缓冲；撞头时的角落修正",
  "params": ["土狼时间", "跳跃缓冲", "满跳高度", "起跳到最高点"], "edge": "同一帧同时满足落地和跳跃缓冲时立即起跳；斜坡和移动平台上的继承速度",
  "metric": "movement_check 各项指标落在对标区间", "lenses": ["L-EXP-03"]},
 {"id": "hazards", "name": "陷阱与死亡", "must": true, "keywords": ["尖刺", "深坑", "陷阱", "死亡", "伤害"],
  "why": "失败的形式，决定挑战的“形状”", "experience": "碰到就死，没有血条，死亡清楚又不拖沓",
  "rules": "陷阱一碰即死（或 1 点伤害制）；碰撞盒比外观略小；死亡动画 0.3–0.5 秒",
  "params": ["死亡到重新操控"], "edge": "同时碰到陷阱和终点时判定通过", "metric": "死亡到重新操控 ≤ 1 秒", "lenses": ["L-PLY-06", "L-MEC-07"]},
 {"id": "checkpoints", "name": "检查点与重生", "must": true, "keywords": ["检查点", "重生", "复活", "存档点", "灯笼"],
  "why": "控制失败成本，让难度落在跳跃而不是跑图上", "experience": "死了就在这一屏开头再来，没有惩罚感",
  "rules": "每屏或每一小段一个检查点；重生时重置这一屏的敌人和机关；收集品在过检查点前死亡会掉回原处",
  "params": ["检查点间距"], "edge": "两个检查点之间不允许有不可逆的机关", "metric": "platformer_levels 的检查点间距检查通过", "lenses": ["L-MEC-07"]},
 {"id": "level-mechanics", "name": "关卡机制与教学", "must": true, "keywords": ["机制", "教学", "弹簧", "移动平台", "冲刺", "蹬墙", "关卡"],
  "why": "新机制是持续学习的来源", "experience": "每一章都有新玩具，先在安全地方学会，再被组合着考",
  "rules": "每章引入 1–2 个机制，按教-练-变-考排布；机制之间可以组合",
  "params": ["每章新机制数"], "edge": "", "metric": "每个机制都走到“变”这一步（LEVEL 文稿四步表）", "lenses": ["L-EXP-05", "L-UX-03"]},
 {"id": "assist", "name": "辅助选项", "must": true, "keywords": ["辅助", "无敌", "游戏速度", "难度选项", "辅助模式"],
  "why": "让不追求挑战的玩家也能看完；不伤害挑战玩家的成就感", "experience": "卡关时可以放慢速度或开无敌，并明确告诉玩家这不丢人",
  "rules": "设置里提供游戏速度、无限冲刺/无敌等开关，随时可改",
  "params": [], "edge": "", "metric": "设置里存在辅助选项", "lenses": ["L-UX-05", "L-PLY-02"]},
 {"id": "collectibles", "name": "收集品", "must": false, "keywords": ["收集", "草莓", "萤火", "隐藏"],
  "why": "给高手额外挑战和探索", "experience": "看见却够不着的收集品是一个邀请", "rules": "", "params": [], "edge": "", "metric": "", "lenses": ["L-PLY-07"]},
 {"id": "enemies", "name": "敌人", "must": false, "keywords": ["敌人", "踩踏", "巡逻"],
  "why": "移动的障碍", "experience": "", "rules": "", "params": [], "edge": "", "metric": "", "lenses": []}
]
```

## 参数基线

```baseline
[
 {"param": "土狼时间", "value": "3–9 帧（约 0.05–0.15 秒）", "note": "Celeste 约 0.1 秒", "basis": "对标"},
 {"param": "跳跃缓冲", "value": "3–9 帧", "note": "", "basis": "对标"},
 {"param": "满跳高度", "value": "2–3.5 个身高", "note": "movement_check 的 full_jump_bodies", "basis": "对标"},
 {"param": "起跳到最高点", "value": "0.30–0.50 秒", "note": "", "basis": "对标"},
 {"param": "死亡到重新操控", "value": "≤ 1 秒", "note": "Super Meat Boy、Celeste 都几乎是瞬间", "basis": "对标"},
 {"param": "检查点间距", "value": "每屏一个，或 10–40 秒的路程", "note": "", "basis": "经验值"},
 {"param": "每章新机制数", "value": "1–2 个", "note": "", "basis": "经验值"},
 {"param": "一屏标准用时", "value": "10–60 秒", "note": "熟练玩家", "basis": "经验值"}
]
```

## 范围估算

内容量 = 最少量 + 每小时内容 × 目标时长；cost 是 Agent 每件大约分钟数（含检查）。scope_estimate 工具读这个块。

```scope
{
 "basis": "经验值：按本项目已做的三个 Demo 的实际产出和对标作品的公开内容量估的，只用于排期，不是行业标准",
 "default_hours": 2,
 "hours_note": "按通关一遍算",
 "items": [
  {"item": "关卡", "table": "levels", "min": 6, "per_hour": 10, "cost": 25, "kind": "生成+手调+节拍图"},
  {"item": "新机制（四步教学）", "min": 2, "per_hour": 2, "cost": 60, "kind": "代码+教学关"},
  {"item": "敌人/机关", "table": "enemies", "min": 3, "per_hour": 3, "cost": 12, "kind": "数据+美术"},
  {"item": "场景主题", "min": 1, "per_hour": 1.5, "cost": 40, "kind": "地块+视差+装饰"},
  {"item": "音乐曲目", "glob": "specs/music/*.json", "min": 2, "per_hour": 2, "cost": 8, "kind": "音频"},
  {"item": "音效", "json_len": "specs/sfx.json", "min": 15, "per_hour": 4, "cost": 1, "kind": "音频"}
 ]
}
```

## 常见陷阱

- **飘或硬**：加速太慢像滑冰，太快像没有惯性。用 movement_check 对标。
- **像素级跳跃**：要求帧完美的起跳，玩家会归因于游戏不公平。`platformer_levels` 会检查。
- **跑图惩罚**：检查点太远，玩家大部分时间在重复已经会的部分。
- **信仰之跃**：看不见落点就要跳。镜头要提前展示，或者用道具提示。
- **机制只用一次**：新机制登场后再也不出现。

## 对标作品

| 作品 | 取什么 | 注意 |
| --- | --- | --- |
| Celeste | 宽容机制、每屏一个挑战、辅助模式、草莓收集 | 手感参数用 movement_check 对标 |
| Super Meat Boy | 瞬间重来、死亡回放 | 难度曲线很陡 |
| Super Mario Bros. Wonder | 每关一个点子、惊喜 | 内容成本高 |

## 验收指标

```metrics
[
 {"id": "feel", "metric": "movement_check 指标", "target": "全部在对标区间", "how": "工具"},
 {"id": "respawn", "metric": "死亡到重新操控", "target": "≤ 1 秒", "how": "机器人"},
 {"id": "no-pixel", "metric": "路线上没有像素级跳跃", "target": "0 处", "how": "platformer_levels"},
 {"id": "difficulty", "metric": "各关难度", "target": "整体递增，有喘息", "how": "platformer_levels/numbers_sim"},
 {"id": "first-clear", "metric": "第一屏新手首次通过时间", "target": "≤ 60 秒", "how": "试玩"}
]
```
