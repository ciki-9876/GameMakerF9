---
id: SYS-FADE
type: system
title: 褪色与记事本
status: review
owner: 工匠
pillars: [记住是一种选择, 遗忘看得见]
links: [VISION, CORE-LOOP, SYS-ERRANDS, SYS-UI]
refs: [T-CHOICE, T-FEEDBACK, L-UX-05, L-UX-04]
---

# 褪色与记事本

## 目的

承载 [[VISION]] 的支柱 1“记住是一种选择”和支柱 2“遗忘看得见”：把记忆做成世界本身的状态，再用每晚三个钉位逼出取舍（T-CHOICE）。

## 玩家体验

白天看到熟悉的面包店招牌少了一个字，邮差的脸变成一团浅灰；夜里翻开记事本，只能圈三样，手指在“小满”和“风筝”之间来回。第二天醒来，没圈的那样真的更淡了。

## 规则

- 每样事物（`things` 表）有清晰度 0–3：3 鲜明、2 褪色、1 模糊、0 空白。
- 白天：走到事物旁按 E“看一眼”，当天清晰度 +1（上限 3，每样每天一次）。清晰度 0 的事物不能被看一眼——已经忘了，就找不回来。
- 夜晚：记事本列出所有清晰度 ≥ 1 且未定格的事物，玩家钉住至多 `pins` 样。未钉住的全部 −`fade_per_night`。
- 定格：所属心事完成后，事物进入“定格”，此后不再褪色，也不占钉位（见 [[SYS-ERRANDS]]）。
- 镇中心广场不是事物，永远可达。
- 表现（不只靠颜色，按 L-UX-05）：

| 清晰度 | 颜色 | 轮廓 | 名字 | 其他 |
| --- | --- | --- | --- | --- |
| 3 | 全色 | 实线 | 完整 | 人有面孔 |
| 2 | 半饱和 | 实线 | 缺一个字 | 人的面孔淡去 |
| 1 | 灰阶 | 虚线 | 只剩“……” | 地方的路面开始断开 |
| 0 | 底色抖动图案 | 无 | 无 | 地方不可进入、人不再认得你 |

- 每次看一眼、钉住、褪色都有声音和一帧动画回应（L-UX-04）。

## 参数

```data table=fade_params key=id
[
 {"id": "max_clarity", "value": 3, "note": "清晰度上限"},
 {"id": "pins", "value": 3, "note": "每晚钉位数"},
 {"id": "fade_per_night", "value": 1, "note": "未钉住事物每晚掉的级数"},
 {"id": "look_gain", "value": 1, "note": "看一眼的回复量，每样每天一次"},
 {"id": "days", "value": 7, "note": "一局天数"}
]
```

```data table=daylight key=id
[
 {"id": "d1", "day": 1, "seconds": 100},
 {"id": "d2", "day": 2, "seconds": 95},
 {"id": "d3", "day": 3, "seconds": 90},
 {"id": "d4", "day": 4, "seconds": 80},
 {"id": "d5", "day": 5, "seconds": 70},
 {"id": "d6", "day": 6, "seconds": 60},
 {"id": "d7", "day": 7, "seconds": 50}
]
```

```data table=things key=id
[
 {"id": "postman", "kind": "person", "name": "thing.postman", "start": 3},
 {"id": "baker", "kind": "person", "name": "thing.baker", "start": 3},
 {"id": "clockmaker", "kind": "person", "name": "thing.clockmaker", "start": 2},
 {"id": "girl", "kind": "person", "name": "thing.girl", "start": 3},
 {"id": "clocktower", "kind": "place", "name": "thing.clocktower", "start": 2},
 {"id": "bakery", "kind": "place", "name": "thing.bakery", "start": 3},
 {"id": "bench", "kind": "place", "name": "thing.bench", "start": 3},
 {"id": "umbrella", "kind": "item", "name": "thing.umbrella", "start": 2},
 {"id": "watch", "kind": "item", "name": "thing.watch", "start": 3},
 {"id": "kite", "kind": "item", "name": "thing.kite", "start": 3}
]
```

10 样事物、3 个钉位、每晚 −1：不做任何事的话，第 3 晚起已有事物变空白；每天看一眼能保住约 4–6 样（取决于走位），加钉位共约 7–9 样，必然要放下几样。

## 与其他系统的关系

[[SYS-ERRANDS]] 读清晰度判断心事能否推进，并在完成时把事物设为定格。名字文字走 [[SYS-UI]] 的字符串表。

## 边界情况

- 夜里可钉的事物少于 3 样：多余钉位空着，直接确认。
- 事物在白天被看一眼后又被心事定格：定格优先，清晰度锁在当前值。
- 玩家站在空白地方里时它变成空白：传送到最近的路口，不卡住。
- 最后一天夜里不再褪色，直接进相册。

## 验收指标

- 原型试玩中夜晚钉选平均停留 ≥ 10 秒（[[PROTO-01]]）。
- 10 名试玩者里 ≥ 8 人不看说明能指出“快忘了”的事物。
- 自动试玩：随机策略 7 天后至少 2 样事物为空白（保证遗忘真的发生）。
