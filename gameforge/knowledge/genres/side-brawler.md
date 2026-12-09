---
id: G-BRAWLER
kind: genre
title: 横版战斗闯关
aka: [横版动作, 横版格斗闯关, 清版动作, side-scrolling action]
tags: [横版, 近战, 连招, 打击感, 硬直, 闪避, 格挡, 敌人, 首领, 关卡, 动作]
refs: [Dead Cells, Streets of Rage 4, Hollow Knight, Katana ZERO]
aesthetics: [感官, 挑战, 表达]
packs: []
platforms: [web, godot]
sources: ["对公开可玩作品 Dead Cells（Motion Twin, 2018）、Streets of Rage 4（2020）、Hollow Knight（Team Cherry, 2017）的观察", "Steve Swink. Game Feel (2008)", "格斗与动作游戏关于起手帧、硬直、取消的社区通识"]
related: [T-FEEL, T-DIFFICULTY, T-LEARNING, P-BEATS]
use_when: 做“横版视角、以近战连招和闪避为核心、一路打到首领”的游戏
---

# 横版战斗闯关

## 一句话

玩家在横版关卡里一路推进，用轻重攻击、闪避和格挡对付各有招式的敌人；打击有分量，敌人的出招看得懂，熟练后可以打出漂亮的连招和无伤首领。

## 目标体验

- 主乐趣：**感官**（打击感）+ **挑战**（读招、反击）。副乐趣：表达（连招和打法风格）。
- 核心情绪弧线：每场遭遇“观察 → 试探 → 抓破绽 → 连招收尾”；关末首领检验全部所学。
- 目标玩家：喜欢动作、愿意练习的玩家；需要手柄或键盘。

```pillars
[
 {"name": "每一击都有分量", "desc": "命中有顿帧、击退、音效和硬直，轻重攻击手感区分明显"},
 {"name": "敌人的招式读得懂", "desc": "所有攻击有前摇和清楚的动作，玩家能学会并反制"},
 {"name": "进攻是最好的防守", "desc": "闪避和格挡之后有反击窗口，鼓励主动而不是龟缩"}
]
```

## 核心循环

```loop name=brawler layer=遭遇
观察敌人前摇 -> 闪避与格挡
闪避与格挡 -> 反击窗口
反击窗口 -> 连招伤害
连招伤害 -> 击败敌人
敌人攻击 -| 生命值
闪避与格挡 -| 敌人攻击
击败敌人 -> 掉落与成长
掉落与成长 -> 连招伤害
掉落与成长 -> 关卡推进
关卡推进 -> 敌人强度
敌人强度 -| 击败敌人
```

- 秒级：攻击、闪避、格挡；输入缓冲让连招流畅。
- 遭遇（15–60 秒）：一波敌人，不同敌人组合制造新问题。
- 一关（5–10 分钟）：遭遇、探索、喘息、首领。
- 长线：新武器/技能解锁、难度等级。

## 必备系统

```systems
[
 {"id": "attack-chain", "name": "攻击与连招", "must": true, "keywords": ["攻击", "连招", "轻攻击", "重攻击", "取消", "输入缓冲"],
  "why": "操作层的核心", "experience": "按键节奏对了就能连成一串，最后一击把敌人打飞",
  "rules": "轻攻击起手快、可连 3 段；重攻击起手慢、破防；攻击可被闪避取消；输入缓冲让提前按下的键生效",
  "params": ["轻攻击起手", "输入缓冲"], "edge": "攻击中受击的处理（霸体或被打断）写清楚", "metric": "轻攻击输入到判定 ≤ 6 帧", "lenses": ["L-EXP-03"]},
 {"id": "hit-feedback", "name": "打击反馈与硬直", "must": true, "keywords": ["顿帧", "击退", "硬直", "闪白", "打击感", "震屏"],
  "why": "让命中有分量", "experience": "打中时世界停一瞬，敌人往后踉跄",
  "rules": "命中顿帧、受击硬直、击退、闪白；反馈强度按普通/重击/击杀/首领分级",
  "params": ["命中顿帧"], "edge": "多段命中时顿帧不叠加过长", "metric": "四档反馈强度递增", "lenses": ["L-EXP-03"]},
 {"id": "defense", "name": "闪避与格挡", "must": true, "keywords": ["闪避", "格挡", "弹反", "无敌", "翻滚"],
  "why": "把敌人的攻击变成机会", "experience": "精准格挡后敌人失衡，打出暴击",
  "rules": "闪避有无敌帧和冷却；格挡在攻击命中前的窗口内按下成功，成功后敌人进入破绽",
  "params": ["格挡窗口"], "edge": "同时被多个敌人攻击时格挡的判定", "metric": "", "lenses": ["L-MEC-02", "L-PLY-06"]},
 {"id": "enemy-roster", "name": "敌人设计", "must": true, "keywords": ["敌人", "招式", "前摇", "AI", "精英"],
  "why": "敌人的种类和组合才是关卡的挑战", "experience": "每种敌人教会玩家一件事：这个要格挡，那个要先打",
  "rules": "每种敌人有 1–3 个招式和明确的角色（近身、远程、护盾、召唤）；同时攻击玩家的敌人数量有上限（排队出招）",
  "params": ["敌人攻击前摇", "同时进攻上限"], "edge": "", "metric": "每种敌人至少有一种明确的反制方法", "lenses": ["L-PLY-06", "L-MEC-04"]},
 {"id": "stages", "name": "关卡与首领", "must": true, "keywords": ["关卡", "首领", "Boss", "竞技场", "推进"],
  "why": "把遭遇排成有起伏的旅程", "experience": "", "rules": "关卡按节拍图排布遭遇与喘息；首领 2–3 阶段",
  "params": [], "edge": "", "metric": "每关节拍图有喘息和高潮", "lenses": ["L-EXP-04"]},
 {"id": "growth", "name": "武器与成长", "must": false, "keywords": ["武器", "技能", "升级", "天赋"],
  "why": "", "experience": "", "rules": "", "params": [], "edge": "", "metric": "", "lenses": []}
]
```

## 参数基线

```baseline
[
 {"param": "轻攻击起手", "value": "3–6 帧（60 帧/秒）", "note": "", "basis": "经验值"},
 {"param": "输入缓冲", "value": "6–12 帧（0.1–0.2 秒）", "note": "", "basis": "经验值"},
 {"param": "命中顿帧", "value": "普通 40–70 毫秒，重击/击杀 80–150 毫秒", "note": "余烬地窟 SYS-FEEL：敌人 45 毫秒、击杀 70 毫秒", "basis": "本项目"},
 {"param": "敌人攻击前摇", "value": "0.3–0.8 秒", "note": "", "basis": "经验值"},
 {"param": "格挡窗口", "value": "6–12 帧", "note": "", "basis": "经验值"},
 {"param": "同时进攻上限", "value": "1–2 个敌人", "note": "其余敌人围绕等待，避免乱拳", "basis": "经验值"},
 {"param": "一关时长", "value": "5–10 分钟", "note": "", "basis": "经验值"}
]
```

## 范围估算

内容量 = 最少量 + 每小时内容 × 目标时长；cost 是 Agent 每件大约分钟数（含检查）。scope_estimate 工具读这个块。

```scope
{
 "basis": "经验值：按本项目已做的三个 Demo 的实际产出和对标作品的公开内容量估的，只用于排期，不是行业标准",
 "default_hours": 1.5,
 "hours_note": "按通关一遍算",
 "items": [
  {"item": "招式", "table": "moves", "min": 8, "per_hour": 4, "cost": 15, "kind": "动画+判定框+手感"},
  {"item": "敌人", "table": "enemies", "min": 4, "per_hour": 4, "cost": 20, "kind": "美术+动画+AI"},
  {"item": "关卡段", "table": "stages", "min": 3, "per_hour": 4, "cost": 30, "kind": "场景+遭遇编排"},
  {"item": "首领", "min": 1, "per_hour": 2, "cost": 60, "kind": "美术+AI"},
  {"item": "音效", "json_len": "specs/sfx.json", "min": 20, "per_hour": 6, "cost": 1, "kind": "音频"}
 ]
}
```

## 常见陷阱

- **按键响应慢**：为了动画好看拉长起手，手感变钝。
- **敌人一拥而上**：同时进攻过多，玩家只能乱按。用进攻令牌限制。
- **只有一种最优连招**：所有情况都用同一套。用敌人类型逼出不同打法。
- **首领只是血厚**：没有新招式和阶段变化。
- **打击反馈过量**：每一下都最强震屏，疲劳且看不清。

## 对标作品

| 作品 | 取什么 | 注意 |
| --- | --- | --- |
| Dead Cells | 流畅的攻击取消、武器多样、肉鸽关卡 | |
| Streets of Rage 4 | 清版节奏、连招与群敌管理 | |
| Hollow Knight | 可读的敌人招式、首领设计 | 难度高 |

## 验收指标

```metrics
[
 {"id": "startup", "metric": "轻攻击输入到判定", "target": "≤ 6 帧", "how": "单元测试"},
 {"id": "telegraph", "metric": "敌人攻击有前摇", "target": "100%", "how": "数据表"},
 {"id": "attackers", "metric": "同时进攻的敌人数", "target": "≤ 2", "how": "机器人统计"},
 {"id": "feedback-tiers", "metric": "反馈强度分级", "target": "4 档递增", "how": "SYS-FEEL"},
 {"id": "boss-time", "metric": "首领战时长", "target": "1–4 分钟", "how": "机器人"}
]
```
