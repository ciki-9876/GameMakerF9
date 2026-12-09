# 设计文稿索引

自动生成于 2026-12-09，共 10 篇。

| ID | 标题 | 类型 | 状态 | 负责人 | 字数 | TODO |
| --- | --- | --- | --- | --- | --- | --- |
| [DATA-CARDS](content/data-cards.md) | 牌 | content | review | Claude | 2479 | 0 |
| [DATA-ENEMIES](content/data-enemies.md) | 敌人 | content | review | Claude | 823 | 0 |
| [DATA-FIGHTS](content/data-fights.md) | 战斗编排 | content | review | Claude | 517 | 0 |
| [DATA-STRINGS](content/data-strings.md) | 界面字符串表 | content | review | Claude | 2593 | 0 |
| [CORE-LOOP](loop/core-loop.md) | 核心循环 | loop | review | Claude | 193 | 0 |
| [dialogue-graph](narrative/dialogue_graph.md) | 对白分支图 | narrative | review |  | 76 | 0 |
| [SYS-DUEL](system/sys-duel.md) | 卡牌战斗规则 | system | review | Claude | 852 | 0 |
| [SYS-UI](system/sys-ui.md) | 界面与操作 | system | review | Claude | 359 | 0 |
| [TECH-ARCH](tech/tech-arch.md) | 技术架构 | tech | review | Claude | 420 | 0 |
| [VISION](vision/vision.md) | 愿景与范围 | vision | review | Claude | 439 | 0 |

## 引用关系

```mermaid
graph LR
  DATA_CARDS --> SYS_DUEL
  DATA_ENEMIES --> SYS_DUEL
  DATA_FIGHTS --> DATA_ENEMIES
  DATA_FIGHTS --> SYS_DUEL
  DATA_STRINGS --> SYS_UI
  CORE_LOOP --> DATA_FIGHTS
  CORE_LOOP --> SYS_DUEL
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
  VISION --> SYS_DUEL
  VISION --> TECH_ARCH
```

## 数据表（导出到游戏）

| 表 | 来源文稿 | 行数 |
| --- | --- | --- |
| cards | DATA-CARDS | 16 |
| enemies | DATA-ENEMIES | 4 |
| fights | DATA-FIGHTS | 5 |
| strings | DATA-STRINGS | 48 |
| duel | SYS-DUEL | 1 |
