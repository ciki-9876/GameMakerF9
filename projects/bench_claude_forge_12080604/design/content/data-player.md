---
id: DATA-PLAYER
type: content
title: 主角参数
status: review
owner: Claude
links: [SYS-MOVEMENT, SYS-COMBAT]
refs: [Celeste]
---

# 主角参数

## 概述

主角的移动、跳跃和受伤数值，规则见 [[SYS-MOVEMENT]] 和 [[SYS-COMBAT]]。长度单位像素，时间单位秒；身体 10×18 像素（Celeste 的主角 8×11，对标时按身高折算）。改这里的数字后重新运行关卡工具，它会用新数值重新模拟每一跳。

## 清单

小守塔人：1 行。

## 数据

```data table=player key=id
[{"id": "player", "sprite": "hero", "max_hp": 3,
  "speed": 100, "run_accel": 1000, "run_reduce": 400, "air_mult": 0.65,
  "gravity": 1000, "max_fall": 240, "half_grav_threshold": 40,
  "jump_speed": 190, "jump_h_boost": 30, "var_jump_time": 0.18,
  "coyote_time": 0.1, "jump_buffer": 0.1, "corner_correction": 4,
  "body_w": 10, "body_h": 18,
  "stomp_bounce": 170, "invuln_time": 1.0, "knockback": 90}]
```
