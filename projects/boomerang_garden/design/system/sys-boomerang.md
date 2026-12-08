---
id: SYS-BOOMERANG
type: system
title: 主角与回旋镖
status: review
owner: 工匠
links: [CORE-LOOP, SYS-WEEDS, TECH-ARCH]
refs: []
---

# 主角与回旋镖

## 目的

给玩家唯一的工具：一把会飞回来的回旋镖。站位和朝向决定它扫过哪两条路。

## 玩家体验

丢出去越飞越慢，到头一顿就掉头追着主角回来；边走边接，回程路线会跟着主角弯，走位就是瞄准。

## 规则

- 主角 WASD/方向键八方向移动，速度恒定；最后一次移动的方向就是面向（八方向）。
- 按 J（或 X）或空格丢出；丢的那一帧如果按着方向键，就朝那个方向丢。场上同时只有一把，接住之前不能再丢。
- 去程：初速 throw_speed，均匀减速，飞完 range 像素时速度归零，进入回程。
- 回程：速度从 0 加速到 return_speed，每帧朝主角当前位置飞；离主角 catch_radius 以内算接住。
- 去程碰到场地边缘立即转回程。
- 回旋镖中心 hit_radius 以内的草丛被割（规则见 [[SYS-WEEDS]]），去程和回程都割。
- 一次飞行中割到的草计入本镖连割数，接住时清零。

## 参数

```data table=tuning key=id
[
 {"id": "player", "speed": 1.4, "radius": 5},
 {"id": "boomerang", "throw_speed": 4.2, "range": 96, "return_speed": 4.6, "return_accel": 0.18, "hit_radius": 9, "catch_radius": 8, "spin": 0.45},
 {"id": "weeds", "cell": 16, "cols": 18, "rows": 9, "top": 26, "left": 16, "fill": 0.8, "regrow_delay": 2.0, "grow_time": 15.0, "stage1": 0.33, "stage2": 0.66, "seed": 7},
 {"id": "round", "seconds": 60, "warn_seconds": 10, "combo_shake": 3, "bot_win_score": 500}
]
```

player.speed、boomerang 的速度单位是像素/帧（60 帧/秒），距离单位是像素；weeds 和 round 见 [[SYS-WEEDS]]。

## 与其他系统的关系

割草、得分交给 [[SYS-WEEDS]]；一局的节奏见 [[CORE-LOOP]]。逻辑写在 code/game/garden.js，见 [[TECH-ARCH]]。

## 边界情况

- 回程时主角一直跑，回旋镖速度上限比主角快 3 倍，一定追得上。
- 时间到时回旋镖还在飞：本镖之后的割草不再计分，结算立即出现。
- 暂停时回旋镖停在空中，继续后照常飞。

## 验收指标

- 单元测试：去程和回程各能割到路径上的草；飞完 range 后转回程；接住后才能再丢。
- 自动试玩机器人一局得分不低于 round.bot_win_score。
