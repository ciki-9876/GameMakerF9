# 设计文稿索引

自动生成于 2026-12-09，共 15 篇。

| ID | 标题 | 类型 | 状态 | 负责人 | 字数 | TODO |
| --- | --- | --- | --- | --- | --- | --- |
| [DATA-CARDS](content/data-cards.md) | 牌 | content | review | Claude | 2479 | 0 |
| [DATA-ENEMIES](content/data-enemies.md) | 敌人 | content | review | Claude | 823 | 0 |
| [DATA-FIGHTS](content/data-fights.md) | 战斗编排 | content | review | Claude | 517 | 0 |
| [DATA-STRINGS](content/data-strings.md) | 界面字符串表 | content | review | Claude | 3077 | 0 |
| [LVL-CAVE](level/lvl-cave.md) | 余烬洞穴分支地图 | level | draft | Claude | 3235 | 0 |
| [CORE-LOOP](loop/core-loop.md) | 核心循环 | loop | review | Claude | 193 | 0 |
| [dialogue-graph](narrative/dialogue_graph.md) | 对白分支图 | narrative | review |  | 76 | 0 |
| [SCOPE](scope/scope.md) | 范围估算与里程碑 | note | draft |  | 1592 | 0 |
| [PROTO-01](proto/proto-01.md) | 原型假设一：一条五战的线撑得起三小时重玩 | proto | draft | Claude | 592 | 0 |
| [PROTO-02](proto/proto-02.md) | 原型假设二：三选一是真的在选 | proto | draft | Claude | 484 | 0 |
| [PROTO-03](proto/proto-03.md) | 原型假设三：看着意图做攻守取舍，难度落在“差一点” | proto | draft | Claude | 534 | 0 |
| [SYS-DUEL](system/sys-duel.md) | 卡牌战斗规则 | system | review | Claude | 907 | 0 |
| [SYS-UI](system/sys-ui.md) | 界面与操作 | system | review | Claude | 478 | 0 |
| [TECH-ARCH](tech/tech-arch.md) | 技术架构 | tech | review | Claude | 420 | 0 |
| [VISION](vision/vision.md) | 愿景与范围 | vision | review | Claude | 453 | 0 |

## 引用关系

```mermaid
graph LR
  DATA_CARDS --> SYS_DUEL
  DATA_ENEMIES --> SYS_DUEL
  DATA_FIGHTS --> DATA_ENEMIES
  DATA_FIGHTS --> SYS_DUEL
  DATA_STRINGS --> SYS_UI
  LVL_CAVE --> DATA_CARDS
  LVL_CAVE --> DATA_ENEMIES
  LVL_CAVE --> DATA_FIGHTS
  LVL_CAVE --> VISION
  CORE_LOOP --> DATA_FIGHTS
  CORE_LOOP --> SYS_DUEL
  PROTO_01 --> CORE_LOOP
  PROTO_01 --> DATA_FIGHTS
  PROTO_01 --> SCOPE
  PROTO_01 --> VISION
  PROTO_02 --> DATA_CARDS
  PROTO_02 --> SYS_DUEL
  PROTO_02 --> VISION
  PROTO_03 --> DATA_ENEMIES
  PROTO_03 --> DATA_FIGHTS
  PROTO_03 --> SYS_DUEL
  PROTO_03 --> SYS_UI
  SCOPE --> PROTO_01
  SCOPE --> PROTO_02
  SCOPE --> PROTO_03
  SCOPE --> VISION
  SYS_DUEL --> DATA_CARDS
  SYS_DUEL --> DATA_ENEMIES
  SYS_DUEL --> DATA_FIGHTS
  SYS_DUEL --> SYS_UI
  SYS_UI --> DATA_STRINGS
  SYS_UI --> SYS_DUEL
  TECH_ARCH --> DATA_STRINGS
  TECH_ARCH --> SYS_DUEL
  VISION --> CORE_LOOP
  VISION --> DATA_CARDS
  VISION --> LVL_CAVE
  VISION --> SYS_DUEL
  VISION --> SYS_UI
  VISION --> TECH_ARCH
```

## 数据表（导出到游戏）

| 表 | 来源文稿 | 行数 |
| --- | --- | --- |
| cards | DATA-CARDS | 16 |
| enemies | DATA-ENEMIES | 4 |
| fights | DATA-FIGHTS | 5 |
| strings | DATA-STRINGS | 55 |
| cave_rooms | LVL-CAVE | 11 |
| room_kinds | LVL-CAVE | 5 |
| duel | SYS-DUEL | 1 |
