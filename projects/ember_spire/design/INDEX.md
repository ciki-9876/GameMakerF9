# 设计文稿索引

自动生成于 2026-12-10，共 24 篇。

| ID | 标题 | 类型 | 状态 | 负责人 | 字数 | TODO |
| --- | --- | --- | --- | --- | --- | --- |
| [BAL-EXPERIMENTS](balance/bal-experiments.md) | 实验：灯火规则的机器人证据 | balance | review | Claude | 1030 | 0 |
| [DATA-CARDS](content/data-cards.md) | 牌 | content | review | Claude | 2479 | 0 |
| [DATA-ENEMIES](content/data-enemies.md) | 敌人 | content | review | Claude | 823 | 0 |
| [DATA-FIGHTS](content/data-fights.md) | 战斗编排 | content | review | Claude | 517 | 0 |
| [DATA-STRINGS](content/data-strings.md) | 界面字符串表 | content | review | Claude | 3073 | 0 |
| [CORE-LOOP](loop/core-loop.md) | 核心循环 | loop | review | Claude | 657 | 0 |
| [LOOP-MAP](loop/loop-map.md) | 循环图（自动生成） | loop | review |  | 699 | 0 |
| [dialogue-graph](narrative/dialogue_graph.md) | 对白分支图 | narrative | review |  | 76 | 0 |
| [PLAN-INVARIANTS](plan/plan-invariants.md) | 项目不变量 | note | draft | 你和工匠 | 803 | 0 |
| [SCOPE](scope/scope.md) | 范围估算与里程碑 | note | draft |  | 1601 | 0 |
| [PROTO-01](proto/proto-01.md) | 原型假设一：烧牌换力量是有意思的取舍 | proto | draft | Claude | 638 | 0 |
| [PROTO-02](proto/proto-02.md) | 原型假设二：岔路让玩家真的在下注 | proto | draft | Claude | 394 | 0 |
| [PROTO-03](proto/proto-03.md) | 原型假设三：二十分钟一局让人想再开一局 | proto | draft | Claude | 434 | 0 |
| [SYS-CARD-REWARDS](system/sys-card-rewards.md) | 拿牌与牌组管理 | system | draft | 工匠 | 335 | 0 |
| [SYS-DUEL](system/sys-duel.md) | 卡牌战斗规则 | system | review | Claude | 942 | 0 |
| [SYS-INTENTS](system/sys-intents.md) | 敌人意图 | system | draft | 工匠 | 281 | 0 |
| [SYS-LANTERN](system/sys-lantern.md) | 灯火 | system | draft | Claude | 826 | 0 |
| [SYS-MAP](system/sys-map.md) | 分支地图 | system | draft | 工匠 | 559 | 0 |
| [SYS-RELICS](system/sys-relics.md) | 遗物（被动道具） | system | draft | 工匠 | 318 | 0 |
| [SYS-STATUSES](system/sys-statuses.md) | 状态与关键词 | system | draft | 工匠 | 251 | 0 |
| [SYS-TURN-ENERGY](system/sys-turn-energy.md) | 回合、能量与手牌 | system | draft | 工匠 | 372 | 0 |
| [SYS-UI](system/sys-ui.md) | 界面与操作 | system | review | Claude | 478 | 0 |
| [TECH-ARCH](tech/tech-arch.md) | 技术架构 | tech | review | Claude | 420 | 0 |
| [VISION](vision/vision.md) | 愿景与范围 | vision | review | Claude | 874 | 0 |

## 引用关系

```mermaid
graph LR
  BAL_EXPERIMENTS --> PLAN_INVARIANTS
  BAL_EXPERIMENTS --> PROTO_01
  BAL_EXPERIMENTS --> SYS_DUEL
  BAL_EXPERIMENTS --> SYS_LANTERN
  DATA_CARDS --> SYS_DUEL
  DATA_ENEMIES --> SYS_DUEL
  DATA_FIGHTS --> DATA_ENEMIES
  DATA_FIGHTS --> SYS_DUEL
  DATA_STRINGS --> SYS_UI
  CORE_LOOP --> DATA_FIGHTS
  CORE_LOOP --> LOOP_MAP
  CORE_LOOP --> SYS_DUEL
  CORE_LOOP --> SYS_LANTERN
  CORE_LOOP --> SYS_MAP
  PLAN_INVARIANTS --> BAL_EXPERIMENTS
  PROTO_01 --> CORE_LOOP
  PROTO_01 --> SYS_DUEL
  PROTO_01 --> SYS_LANTERN
  PROTO_02 --> CORE_LOOP
  PROTO_02 --> SYS_LANTERN
  PROTO_02 --> SYS_MAP
  PROTO_03 --> CORE_LOOP
  PROTO_03 --> SCOPE
  PROTO_03 --> SYS_MAP
  SCOPE --> PROTO_01
  SCOPE --> PROTO_02
  SCOPE --> PROTO_03
  SCOPE --> VISION
  SYS_CARD_REWARDS --> CORE_LOOP
  SYS_CARD_REWARDS --> SYS_INTENTS
  SYS_CARD_REWARDS --> SYS_MAP
  SYS_CARD_REWARDS --> SYS_TURN_ENERGY
  SYS_DUEL --> DATA_CARDS
  SYS_DUEL --> DATA_ENEMIES
  SYS_DUEL --> DATA_FIGHTS
  SYS_DUEL --> SYS_LANTERN
  SYS_DUEL --> SYS_RELICS
  SYS_DUEL --> SYS_STATUSES
  SYS_DUEL --> SYS_UI
  SYS_INTENTS --> CORE_LOOP
  SYS_INTENTS --> SYS_CARD_REWARDS
  SYS_INTENTS --> SYS_MAP
  SYS_INTENTS --> SYS_TURN_ENERGY
  SYS_LANTERN --> PROTO_01
  SYS_LANTERN --> SYS_DUEL
  SYS_LANTERN --> SYS_INTENTS
  SYS_LANTERN --> SYS_MAP
  SYS_MAP --> CORE_LOOP
  SYS_MAP --> SYS_CARD_REWARDS
  SYS_MAP --> SYS_INTENTS
  SYS_MAP --> SYS_LANTERN
  SYS_MAP --> SYS_TURN_ENERGY
  SYS_RELICS --> CORE_LOOP
  SYS_RELICS --> SYS_CARD_REWARDS
  SYS_RELICS --> SYS_INTENTS
  SYS_RELICS --> SYS_TURN_ENERGY
  SYS_STATUSES --> CORE_LOOP
  SYS_STATUSES --> SYS_CARD_REWARDS
  SYS_STATUSES --> SYS_INTENTS
  SYS_STATUSES --> SYS_TURN_ENERGY
  SYS_TURN_ENERGY --> CORE_LOOP
  SYS_TURN_ENERGY --> SYS_CARD_REWARDS
  SYS_TURN_ENERGY --> SYS_INTENTS
  SYS_TURN_ENERGY --> SYS_MAP
  SYS_UI --> DATA_STRINGS
  SYS_UI --> SYS_DUEL
  SYS_UI --> SYS_LANTERN
  TECH_ARCH --> DATA_STRINGS
  TECH_ARCH --> SYS_DUEL
  VISION --> CORE_LOOP
  VISION --> DATA_CARDS
  VISION --> PROTO_01
  VISION --> PROTO_02
  VISION --> PROTO_03
  VISION --> SCOPE
  VISION --> SYS_CARD_REWARDS
  VISION --> SYS_DUEL
  VISION --> SYS_LANTERN
  VISION --> SYS_MAP
  VISION --> TECH_ARCH
```

## 数据表（导出到游戏）

| 表 | 来源文稿 | 行数 |
| --- | --- | --- |
| cards | DATA-CARDS | 16 |
| enemies | DATA-ENEMIES | 4 |
| fights | DATA-FIGHTS | 5 |
| strings | DATA-STRINGS | 55 |
| invariants | PLAN-INVARIANTS | 2 |
| duel | SYS-DUEL | 1 |
