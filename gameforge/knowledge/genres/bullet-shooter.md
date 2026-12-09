---
id: G-SHOOTER
kind: genre
title: 俯视角弹幕射击
aka: [双摇杆射击, twin-stick shooter, 弹幕地牢, 俯视角射击肉鸽]
tags: [射击, 弹幕, 双摇杆, 瞄准, 翻滚, 闪避, 无敌帧, 武器, 弹药, 房间, 首领, 俯视角]
refs: [Enter the Gungeon, Nuclear Throne, The Binding of Isaac, Hotline Miami]
aesthetics: [挑战, 感官, 探索]
packs: []
platforms: [web, godot]
sources: ["对公开可玩作品 Enter the Gungeon（Dodge Roll, 2016）、Nuclear Throne（Vlambeer, 2015）、The Binding of Isaac（2011/2014）的观察", "Jan Willem Nijman. The Art of Screenshake (2013)"]
related: [T-FEEL, T-DIFFICULTY, P-RISK, P-META, L-PLY-06]
use_when: 做“鼠标或右摇杆瞄准射击、在满屏弹幕里闪避、一层层清房间”的游戏
---

# 俯视角弹幕射击

## 一句话

玩家一手移动一手瞄准，在一间间房里和发射弹幕的敌人对射；靠走位和带无敌的闪避穿过子弹缝隙，捡起越来越怪的枪，一层层打到首领。

## 目标体验

- 主乐趣：**挑战**（读弹幕、穿缝隙）+ **感官**（开枪的打击感、爆炸）。副乐趣：探索（新武器、隐藏房间）。
- 核心情绪弧线：每间房“扫一眼 → 找掩体 → 对射 → 清场的松一口气”；每层末首领是弹幕表演的高潮。
- 目标玩家：喜欢动作技巧、能接受较高难度的玩家；需要键鼠或手柄。

```pillars
[
 {"name": "子弹看得清、躲得开", "desc": "敌方弹幕比玩家子弹醒目，速度允许反应，被打中时玩家知道是哪一颗"},
 {"name": "每把枪都有性格", "desc": "武器在射速、弹道、手感上差异明显，捡到新枪会改变打法"},
 {"name": "闪避是技巧也是表达", "desc": "翻滚有无敌帧但有代价，高手可以用它穿过弹幕"}
]
```

## 核心循环

```loop name=shooter layer=遭遇
走位与闪避 -| 受到伤害
瞄准射击 -> 击败敌人
敌方弹幕 -> 受到伤害
击败敌人 -> 掉落与金币
掉落与金币 -> 武器与道具
武器与道具 -> 瞄准射击
受到伤害 -| 生命值
击败敌人 -| 敌方弹幕
武器与道具 -> 楼层推进
楼层推进 -> 敌人强度
敌人强度 -| 击败敌人
```

- 秒级：移动、瞄准、射击、闪避；敌人开火前有预警。
- 房间（20–90 秒）：进门锁门 → 清场 → 开门拿奖励。
- 一层（5–10 分钟）：若干房间、商店、宝箱房、首领。
- 一局：4–6 层；局外解锁新武器进入掉落池。

## 必备系统

```systems
[
 {"id": "aim-shoot", "name": "瞄准与射击", "must": true, "keywords": ["瞄准", "射击", "开火", "鼠标", "摇杆", "弹道"],
  "why": "操作层的核心手感", "experience": "开枪有后坐、有声音、有弹壳，命中敌人有闪白和击退",
  "rules": "移动和瞄准分离（键鼠：WASD + 鼠标；手柄：双摇杆）；手柄提供轻度吸附；每把枪有射速、散布、弹速、弹匣",
  "params": ["玩家子弹速度"], "edge": "贴墙开火时子弹从墙内侧生成并立即碰撞", "metric": "输入到开火延迟 ≤ 1 帧", "lenses": ["L-EXP-03", "L-UX-08"]},
 {"id": "dodge", "name": "闪避与无敌帧", "must": true, "keywords": ["翻滚", "闪避", "冲刺", "无敌", "无敌帧"],
  "why": "给弹幕一个可学习的解法", "experience": "看准时机翻过一排子弹，安全落地",
  "rules": "翻滚有短暂无敌、固定距离和冷却；翻滚中不能射击（代价）",
  "params": ["翻滚无敌时间", "翻滚冷却"], "edge": "翻滚结束时落在坑上的处理；无敌期间仍能拾取",
  "metric": "熟练机器人通过翻滚避开的弹幕占比 ≥ 30%", "lenses": ["L-MEC-02", "L-PLY-06"]},
 {"id": "bullet-patterns", "name": "敌人弹幕与预警", "must": true, "keywords": ["弹幕", "预警", "前摇", "子弹", "敌人"],
  "why": "挑战的主要来源，必须可读", "experience": "敌人举枪、发光后才开火；弹幕有形状，可以找缝",
  "rules": "敌人开火前有前摇；弹幕由几种基础图案（直线、扇形、环形、螺旋）组合；敌弹颜色统一且与玩家子弹区分",
  "params": ["敌弹速度", "开火前摇"], "edge": "房间切换时清除所有敌弹；同屏敌弹上限",
  "metric": "所有敌人攻击都有前摇；敌弹速度低于玩家移动速度的 1.5 倍", "lenses": ["L-UX-01", "L-PLY-06"]},
 {"id": "weapons-ammo", "name": "武器池与弹药", "must": true, "keywords": ["武器", "枪", "弹药", "弹匣", "换弹"],
  "why": "让每局不同，也是风险回报的一部分", "experience": "强枪弹药少，舍不得用；基础枪无限弹药兜底",
  "rules": "一把无限弹药的基础武器 + 若干有限弹药的拾取武器；武器有稀有度；弹药从敌人和箱子掉落",
  "params": ["武器数量"], "edge": "", "metric": "每把武器至少在 10% 的局里出现并被使用", "lenses": ["L-MEC-02", "L-EXP-05"]},
 {"id": "rooms-floors", "name": "房间与楼层", "must": true, "keywords": ["房间", "楼层", "地牢", "生成", "首领"],
  "why": "把战斗切成可消化的遭遇", "experience": "进门锁门，清场开门，地图一点点揭开",
  "rules": "楼层由房间模板拼成（战斗、宝箱、商店、首领、秘密）；难度预算随楼层上升",
  "params": ["每层房间数", "房间战斗时长"], "edge": "首领房前一个安全房", "metric": "level_check：连通、出口可达、难度递增", "lenses": ["L-EXP-04"]},
 {"id": "bosses", "name": "首领", "must": true, "keywords": ["首领", "Boss", "阶段"],
  "why": "每层的高潮和技巧考验", "experience": "", "rules": "2–3 个阶段，每阶段一种新弹幕；阶段切换有明显演出",
  "params": [], "edge": "", "metric": "首领战时长 1–3 分钟", "lenses": ["L-EXP-04"]},
 {"id": "blanks", "name": "清屏道具", "must": false, "keywords": ["清屏", "空包弹", "炸弹"],
  "why": "给新手一个紧急出口", "experience": "", "rules": "", "params": [], "edge": "", "metric": "", "lenses": ["L-PLY-02"]}
]
```

## 参数基线

```baseline
[
 {"param": "玩家碰撞盒", "value": "明显小于角色外观（约外观的 1/2）", "note": "弹幕游戏通行做法，让擦弹显得公平", "basis": "经验值"},
 {"param": "敌弹速度", "value": "玩家移动速度的 0.5–1.5 倍", "note": "", "basis": "经验值"},
 {"param": "开火前摇", "value": "0.3–0.6 秒", "note": "余烬地窟的近战前摇是 0.4 秒", "basis": "经验值"},
 {"param": "翻滚无敌时间", "value": "0.2–0.4 秒", "note": "", "basis": "经验值"},
 {"param": "翻滚冷却", "value": "0.3–0.8 秒", "note": "", "basis": "经验值"},
 {"param": "房间战斗时长", "value": "20–90 秒", "note": "", "basis": "经验值"},
 {"param": "每层房间数", "value": "6–12", "note": "", "basis": "经验值"},
 {"param": "一局时长", "value": "20–60 分钟", "note": "", "basis": "对标"}
]
```

## 范围估算

内容量 = 最少量 + 每小时内容 × 目标时长；cost 是 Agent 每件大约分钟数（含检查）。scope_estimate 工具读这个块。

```scope
{
 "basis": "经验值：按本项目已做的三个 Demo 的实际产出和对标作品的公开内容量估的，只用于排期，不是行业标准",
 "default_hours": 1.5,
 "hours_note": "一轮 20–40 分钟，按反复挑战 3 轮算",
 "items": [
  {"item": "弹幕模式", "table": "patterns", "min": 10, "per_hour": 15, "cost": 8, "kind": "数据+验证可躲"},
  {"item": "敌人", "table": "enemies", "min": 5, "per_hour": 6, "cost": 10, "kind": "数据+美术"},
  {"item": "关卡/波次", "table": "waves", "min": 3, "per_hour": 3, "cost": 25, "kind": "编排"},
  {"item": "首领", "min": 1, "per_hour": 2, "cost": 50, "kind": "多阶段弹幕+美术"},
  {"item": "武器/僚机", "table": "weapons", "min": 2, "per_hour": 2, "cost": 15, "kind": "数据+特效"},
  {"item": "音效", "json_len": "specs/sfx.json", "min": 15, "per_hour": 4, "cost": 1, "kind": "音频"}
 ]
}
```

## 常见陷阱

- **看不清**：敌弹和背景、玩家子弹、特效混在一起。敌弹用高对比的统一颜色并画在最上层。
- **屏外伤害**：被屏幕外的敌人打中。镜头跟随鼠标方向前探，或限制敌人在屏外开火。
- **翻滚万能**：无敌帧过长，翻滚变成无脑解法。用冷却和“翻滚中不能射击”平衡。
- **武器同质**：所有枪只是伤害不同。
- **难度跳跃**：楼层之间难度断层。用难度预算曲线看。

## 对标作品

| 作品 | 取什么 | 注意 |
| --- | --- | --- |
| Enter the Gungeon | 翻滚无敌、怪枪、清屏道具、可读的弹幕 | 难度对新手偏高 |
| Nuclear Throne | 极致的射击反馈、快速局 | 节奏非常快 |
| The Binding of Isaac | 道具组合与房间结构 | 道具数量巨大，制作成本高 |

## 验收指标

```metrics
[
 {"id": "telegraph", "metric": "有前摇的敌人攻击占比", "target": "100%", "how": "数据表"},
 {"id": "bullet-speed", "metric": "敌弹速度 / 玩家移速", "target": "≤ 1.5", "how": "数据表"},
 {"id": "room-time", "metric": "房间平均战斗时长", "target": "20–90 秒", "how": "机器人"},
 {"id": "win-bands", "metric": "新手/普通/熟练胜率", "target": "新手 < 30%，熟练 > 80%", "how": "balance_sim/numbers_sim"},
 {"id": "hit-clarity", "metric": "试玩者能说出被什么打中", "target": "≥ 80% 的受伤", "how": "试玩"}
]
```
