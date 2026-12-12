---
id: SYS-DUEL
type: system
title: 卡牌战斗规则
status: review
owner: Claude
links: [DATA-CARDS, DATA-ENEMIES, DATA-FIGHTS, SYS-UI, SYS-LANTERN, SYS-STATUSES, SYS-RELICS]
pillars: [看得见的威胁，也看得见代价]
refs: [Slay the Spire]
---

# 卡牌战斗规则

## 目的

每回合在“打”和“挡”之间做取舍，用新牌把牌组慢慢变强。

## 玩家体验

主角在左，敌人在右，头顶显示意图（剑 = 攻击及点数，盾 = 格挡，向上箭头 = 增强）。手牌在下方，能量在左下角。

## 规则

- **回合**：主角回合开始，格挡清零（“铁壁”这类能力牌每回合给格挡），能量回满，抽 5 张；打出的牌进弃牌堆，抽牌堆空了就洗弃牌堆。回合结束弃掉手牌，敌人依次行动。
- **伤害**：牌面伤害 + 力量；虚弱时少 25%；目标易伤时多 50%；先扣格挡再扣血。
- **牌型**：攻击（伤害，可多段、可打全体）、技能（格挡、抽牌、能量、治疗、施加虚弱/易伤）、能力（打出后整场有效：力量、每回合格挡）。带“消耗”的牌本场只能用一次。
- **敌人**：按自己的行动表（[[DATA-ENEMIES]]）循环出招，出招前把下一步亮出来。
- **奖励**：赢一场回复 heal_after 点生命（有了分支地图后从 12 降到 4：回血主要交给篝火和事件，路线才是赌注；200 局机器人对比见 [[LVL-FLOOR1]]），然后从 3 张牌（三分之一概率出稀有）里选一张加入牌组，或跳过。
- **结局**：生命归零即失败；打完全部战斗（[[DATA-FIGHTS]]）即胜利。

## 参数

```data table=duel key=id
[
 {"id": "rules", "lantern": {"max": 5, "start": 4, "burn_energy": 1, "per_turn": 1, "dark_bonus": 3, "after_fight": 1}, "hp": 60, "energy": 3, "hand": 5, "heal_after": 4, "reward_choices": 3, "deck": ["strike", "strike", "strike", "strike", "strike", "guard", "guard", "guard", "guard", "spark"]}
]
```

## 与其他系统的关系

牌见 [[DATA-CARDS]]，界面见 [[SYS-UI]]。

## 边界情况

- 单体牌的目标已死时自动打下一个活着的敌人。
- 手牌最多 10 张，超出的抽牌作废。
- 敌人死在自己回合前不再行动。

## 验收指标

- 聪明机器人（防住亮出的攻击、优先收割）40 局胜率在 40% 到 95% 之间。
- 随机出牌的机器人胜率比聪明机器人低至少 20 个百分点（说明选择有意义）。
- 平均每场 2 到 8 个回合。
