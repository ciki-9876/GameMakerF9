# 设计文稿索引

自动生成于 2026-12-09，共 13 篇。

| ID | 标题 | 类型 | 状态 | 负责人 | 字数 | TODO |
| --- | --- | --- | --- | --- | --- | --- |
| [BAL-NUMBERS](balance/bal-numbers.md) | 数值模拟报告 | balance | review | Claude | 841 | 0 |
| [BAL-SIMS](balance/bal-sims.md) | 数值节奏与模拟规格 | balance | review | Claude | 1325 | 0 |
| [DATA-CARDS](content/data-cards.md) | 牌 | content | review | Claude | 2479 | 0 |
| [DATA-ENEMIES](content/data-enemies.md) | 敌人 | content | review | Claude | 823 | 0 |
| [DATA-FIGHTS](content/data-fights.md) | 战斗编排 | content | review | Claude | 977 | 0 |
| [DATA-STRINGS](content/data-strings.md) | 界面字符串表 | content | review | Claude | 4077 | 0 |
| [CORE-LOOP](loop/core-loop.md) | 核心循环 | loop | review | Claude | 287 | 0 |
| [dialogue-graph](narrative/dialogue_graph.md) | 对白分支图 | narrative | review |  | 76 | 0 |
| [SYS-DUEL](system/sys-duel.md) | 卡牌战斗规则 | system | review | Claude | 872 | 0 |
| [SYS-MAP](system/sys-map.md) | 洞穴地图与房间 | system | review | Claude | 1463 | 0 |
| [SYS-UI](system/sys-ui.md) | 界面与操作 | system | review | Claude | 457 | 0 |
| [TECH-ARCH](tech/tech-arch.md) | 技术架构 | tech | review | Claude | 420 | 0 |
| [VISION](vision/vision.md) | 愿景与范围 | vision | review | Claude | 509 | 0 |

## 引用关系

```mermaid
graph LR
  BAL_NUMBERS --> BAL_SIMS
  BAL_NUMBERS --> DATA_CARDS
  BAL_NUMBERS --> DATA_ENEMIES
  BAL_NUMBERS --> DATA_FIGHTS
  BAL_NUMBERS --> DATA_STRINGS
  BAL_NUMBERS --> SYS_DUEL
  BAL_SIMS --> BAL_NUMBERS
  BAL_SIMS --> DATA_CARDS
  BAL_SIMS --> DATA_ENEMIES
  BAL_SIMS --> DATA_FIGHTS
  BAL_SIMS --> SYS_DUEL
  DATA_CARDS --> SYS_DUEL
  DATA_ENEMIES --> SYS_DUEL
  DATA_FIGHTS --> DATA_ENEMIES
  DATA_FIGHTS --> SYS_DUEL
  DATA_FIGHTS --> SYS_MAP
  DATA_STRINGS --> SYS_UI
  CORE_LOOP --> DATA_FIGHTS
  CORE_LOOP --> SYS_DUEL
  CORE_LOOP --> SYS_MAP
  SYS_DUEL --> DATA_CARDS
  SYS_DUEL --> DATA_ENEMIES
  SYS_DUEL --> DATA_FIGHTS
  SYS_DUEL --> SYS_MAP
  SYS_DUEL --> SYS_UI
  SYS_MAP --> CORE_LOOP
  SYS_MAP --> DATA_FIGHTS
  SYS_MAP --> SYS_DUEL
  SYS_MAP --> SYS_UI
  SYS_UI --> DATA_STRINGS
  SYS_UI --> SYS_DUEL
  SYS_UI --> SYS_MAP
  TECH_ARCH --> DATA_STRINGS
  TECH_ARCH --> SYS_DUEL
  VISION --> CORE_LOOP
  VISION --> DATA_CARDS
  VISION --> SYS_DUEL
  VISION --> SYS_MAP
  VISION --> SYS_UI
  VISION --> TECH_ARCH
```

## 数据表（导出到游戏）

| 表 | 来源文稿 | 行数 |
| --- | --- | --- |
| cards | DATA-CARDS | 16 |
| enemies | DATA-ENEMIES | 4 |
| fights | DATA-FIGHTS | 7 |
| strings | DATA-STRINGS | 72 |
| duel | SYS-DUEL | 1 |
| map | SYS-MAP | 1 |
| map_rows | SYS-MAP | 7 |
