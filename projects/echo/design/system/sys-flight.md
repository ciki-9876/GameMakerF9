---
id: SYS-FLIGHT
type: system
title: 飞行与撞墙
status: draft
owner: 工匠
links: [CORE-LOOP, SYS-ECHO, LVL-TEST]
refs: [Ori and the Blind Forest]
---

# 飞行与撞墙

## 目的

让玩家在全黑里也能放心地飞：操控柔和、可预期，撞墙不惩罚，反而能「摸」到一点地形。

## 玩家体验

按方向键，蝙蝠很快加速到全速，松手很快停下，没有重力和惯性滑行带来的失控感。看不见的时候撞上墙，会被轻轻弹开，接触点亮起一小块，像用翅膀尖碰了一下岩壁。

## 规则

- 横版侧视，8 方向自由飞，无重力。WASD / 方向键输入，斜向速度归一化。
- 速度向目标速度（输入方向 × fly_speed）逼近，0 → 全速用 fly_accel_time 秒；松手同样时间内停下。
- 碰撞盒 hitbox_w × hitbox_h，以 1 像素步长逐轴移动，碰到墙格就停在墙前。
- 撞墙：该轴速度变成以 bump_knockback 反向弹开；在接触点调用声波系统的「撞墙微光」（[[SYS-ECHO]]）；播放 bump 音效。bump_cooldown 秒内重复撞墙只弹开、不再亮、不再出声。
- 撞墙微光不产生声波，不惊醒任何东西。
- 蝙蝠本体不画：平时只有两点眼睛微光（朝飞行方向偏 1 像素）；每次发声时整只蝙蝠（正面展翅的 4 帧扇翅动画，资产 bat）闪现，flash_time 秒内淡出。按住发声键蓄力达到长声波时，眼睛变亮提示。

## 参数

```data table=flight key=id
[
 {"id": "fly_speed", "value": 72, "unit": "px/s", "note": "最高飞行速度"},
 {"id": "fly_accel_time", "value": 0.15, "unit": "s", "note": "从静止到全速、从全速到停下"},
 {"id": "hitbox_w", "value": 8, "unit": "px", "note": "碰撞盒宽"},
 {"id": "hitbox_h", "value": 6, "unit": "px", "note": "碰撞盒高"},
 {"id": "bump_knockback", "value": 40, "unit": "px/s", "note": "撞墙弹开速度"},
 {"id": "bump_cooldown", "value": 0.2, "unit": "s", "note": "撞墙微光和音效的最短间隔"},
 {"id": "flash_time", "value": 0.25, "unit": "s", "note": "发声时轮廓闪现的淡出时间"}
]
```

## 与其他系统的关系

- [[SYS-ECHO]]：飞行系统发出声波（短 / 长）并触发撞墙微光。
- [[SYS-SLEEPERS]]：沉睡者碰到蝙蝠的碰撞盒即判定被抓。
- [[LVL-TEST]]、[[LVL-CAVES]]：通道最窄 2 格（32 px），保证碰撞盒能通过。

## 边界情况

- 同时撞两个轴（墙角）：两个轴都弹开，只算一次撞墙微光。
- 贴墙持续按住方向：每 bump_cooldown 秒弹开一次，不会卡进墙里。
- 出生点或复活点与墙重叠：视为关卡数据错误，由关卡检查拦截。
- 地图外的格子一律视为墙。

## 验收指标

- 单元测试：朝墙飞 2 秒，蝙蝠碰撞盒任何时刻都不与墙格重叠，且至少触发一次撞墙微光。
- 全速时每帧位移不超过 2 像素（60 帧下 72 px/s = 1.2 px），不会穿墙。
- 无头运行 0 报错。
