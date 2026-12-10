---
id: SYS-ERRANDS
type: system
title: 心事与相册
status: review
owner: 工匠
pillars: [做完一件，比做很多件重要]
links: [VISION, CORE-LOOP, SYS-FADE]
refs: [T-CHOICE, T-DIFFICULTY, L-NAR-05, G-NARRATIVE-JOURNEY]
---

# 心事与相册

## 目的

承载 [[VISION]] 的支柱 3：给“留住谁”一个理由，并把结果变成一本相册，而不是一个分数。没有失败状态（T-DIFFICULTY 里把失败成本降到零，换成“放下”的情绪）。

## 玩家体验

接到小满的请求“想在长椅那边放风筝”，于是这一晚就舍不得放掉风筝和长椅。做完后，那一页相册亮起来，风筝从此不再褪色——像是终于可以放心了。

## 规则

- 每件心事有 2–3 步，每步是“带着/找到某物，到某处，见某人”。一步能做的条件：这一步涉及的事物清晰度都 ≥ 1。
- 心事一开始只显示委托人的一句话；做了第一步后，记事本里出现这件心事的条目，列出涉及的事物。
- 完成：涉及的事物全部定格（见 [[SYS-FADE]]），相册多一页彩色画面和委托人的一句话。
- 做不成：任一涉及事物变成空白，心事关闭，相册里留一页空白和一句“我好像答应过谁……”。玩家没有被惩罚，只是看见了缺口（L-NAR-05：选择留下痕迹）。
- 连锁：完成 `unlock_by` 指向的心事后才出现。
- 第 7 天夜晚翻相册，翻完回到标题。

## 参数

```data table=errands key=id
[
 {"id": "e_umbrella", "title": "errand.umbrella", "things": ["umbrella", "bench", "postman"], "steps": 2, "unlock_by": ""},
 {"id": "e_watch", "title": "errand.watch", "things": ["watch", "clockmaker", "clocktower"], "steps": 3, "unlock_by": ""},
 {"id": "e_bread", "title": "errand.bread", "things": ["baker", "bakery", "girl"], "steps": 2, "unlock_by": ""},
 {"id": "e_kite", "title": "errand.kite", "things": ["kite", "girl", "bench"], "steps": 2, "unlock_by": ""},
 {"id": "e_bell", "title": "errand.bell", "things": ["clocktower", "clockmaker", "postman"], "steps": 3, "unlock_by": "e_watch"}
]
```

事物有交叠（小满、长椅、邮差、钟楼各被两件心事用到），所以“放下一样”会同时影响两件事，取舍有连带后果。

## 与其他系统的关系

读写 [[SYS-FADE]] 的清晰度和定格状态；占用 [[CORE-LOOP]] 里的日光；心事和相册文字后续加进字符串表。

## 边界情况

- 一件心事的事物在同一夜里既有钉住又有空白：以夜晚结算后的状态为准，空白则关闭。
- 连锁心事解锁时，若所需事物已是空白：直接以空白页形式进相册，不出现无法完成的条目。
- 7 天内全部完成：相册额外一页“小镇在这一年里没有忘记你”，不追加奖励。

## 验收指标

- 原型试玩平均完成 2–4 件（共 5 件），没有人全部完成或零完成占多数（[[PROTO-01]]）。
- 自动试玩“只钉心事相关事物”的策略能完成 ≥ 3 件，证明有可走的路线。
- 每件心事都有完成页和空白页两段文字。
