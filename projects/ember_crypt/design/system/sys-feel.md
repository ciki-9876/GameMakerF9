---
id: SYS-FEEL
type: system
title: 打击手感
status: review
owner: Claude
links: [SYS-COMBAT, SYS-UI]
refs: [Nuclear Throne, Hades, Celeste, Dead Cells]
---

# 打击手感

## 目的

让每一刀“打得到肉”：命中有停顿、画面有震动、被打的东西会闪白，清掉一屋子敌人时有一个短暂的慢动作。数值上不改变战斗结果，只改变感受。

## 玩家体验

砍中史莱姆，画面停顿一帧多，史莱姆闪成纯白再弹开；被骷髅打中，画面停得更久、镜头晃一下；打死守卫时停顿明显、震动最大；清掉房间最后一只敌人，世界放慢半秒。觉得晃眼的玩家可以在设置里关掉屏幕震动（[[SYS-UI]]）。

## 规则

- 顿帧（hit-stop）：命中瞬间把游戏时间放慢到 5%，持续时间按事件查表；多次叠加取最长，不累加。
- 屏幕震动：用“创伤值”模型（Nuclear Throne / Squirrel Eiserloh 的做法），事件加创伤值，偏移量 = 最大偏移 × 创伤值²，按噪声方向晃，每秒衰减；偏移取整像素，避免像素画抖糊。设置里关掉震动后偏移为 0。
- 闪白：被命中的角色用着色器整体变白，持续很短再淡回；主角在无敌时间内再做半透明闪烁，提示“现在打不到我”。
- 受击形变：被打中的角色沿受击方向压扁再弹回（挤压拉伸），0.14 秒。
- 方向火花：命中时一小撮方形像素火花沿击退方向飞出，击杀时数量翻倍、扇面更宽（Hades、Dead Cells 的做法），颜色取风格档案的余烬色。
- 清房慢动作：房间最后一只敌人倒下时，时间放慢到 30%，持续 0.4 秒（真实时间）。
- 数值见下表，与 [[SYS-COMBAT]] 的伤害规则互不影响。

## 参数

```data table=feel mode=raw
{"stop_scale": 0.05,
 "stop": {"enemy_hit": 0.045, "player_hurt": 0.09, "kill": 0.07, "boss_kill": 0.3},
 "trauma": {"enemy_hit": 0.18, "player_hurt": 0.5, "kill": 0.3, "boss_kill": 0.9},
 "shake_max_px": 5, "trauma_decay": 1.8,
 "flash_time": 0.1,
 "clear_slowmo_scale": 0.3, "clear_slowmo_time": 0.4,
 "boss_hp": 8,
 "squash": 0.3, "squash_time": 0.14,
 "sparks": {"hit": 6, "dead": 14, "lifetime": 0.28, "spread": 32, "speed": [60, 120],
            "color_hot": "#ffffff", "color_mid": "#feae34", "color_end": "#a22633"}}
```

## 与其他系统的关系

事件来自信号总线（damage_dealt、actor_died、room_cleared），手感模块只监听，不改战斗代码；震动开关在 [[SYS-UI]] 的设置里。

## 边界情况

- 顿帧和慢动作重叠：以更慢的那个为准，结束后恢复到原来的时间倍率（测试用的 4 倍速也会正确恢复）。
- 暂停菜单打开时不触发。
- 关掉震动后，顿帧和闪白仍然保留。

## 验收指标

- 单元测试：顿帧会降速并按时恢复原倍率；创伤值叠加封顶为 1 并衰减；关震动后偏移为 0；闪白着色器参数在命中后变为 1 再回 0；受击形变会回到原尺寸；火花沿击退方向发射。
- 试玩机器人在带手感的情况下仍能通关。
