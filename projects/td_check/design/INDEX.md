# 设计文稿索引

自动生成于 2026-12-08，共 11 篇。

| ID | 标题 | 类型 | 状态 | 负责人 | 字数 | TODO |
| --- | --- | --- | --- | --- | --- | --- |
| [DATA-ENEMIES](content/data-enemies.md) | 敌人 | content | review | Claude | 641 | 0 |
| [DATA-STRINGS](content/data-strings.md) | 界面字符串表 | content | review | Claude | 1910 | 0 |
| [DATA-TOWERS](content/data-towers.md) | 塔 | content | review | Claude | 944 | 0 |
| [DATA-WAVES](content/data-waves.md) | 波次 | content | review | Claude | 2022 | 0 |
| [LEVEL-MAPS](level/level-maps.md) | 地图 | level | review | Claude | 1166 | 0 |
| [CORE-LOOP](loop/core-loop.md) | 核心循环 | loop | review | Claude | 230 | 0 |
| [dialogue-graph](narrative/dialogue_graph.md) | 对白分支图 | narrative | review |  | 76 | 0 |
| [SYS-TD](system/sys-td.md) | 塔防规则 | system | review | Claude | 732 | 0 |
| [SYS-UI](system/sys-ui.md) | 界面与操作 | system | review | Claude | 354 | 0 |
| [TECH-ARCH](tech/tech-arch.md) | 技术架构 | tech | review | Claude | 433 | 0 |
| [VISION](vision/vision.md) | 愿景与范围 | vision | review | Claude | 438 | 0 |

## 引用关系

```mermaid
graph LR
  DATA_ENEMIES --> SYS_TD
  DATA_STRINGS --> SYS_UI
  DATA_TOWERS --> SYS_TD
  DATA_WAVES --> LEVEL_MAPS
  DATA_WAVES --> SYS_TD
  LEVEL_MAPS --> DATA_WAVES
  LEVEL_MAPS --> SYS_TD
  CORE_LOOP --> DATA_TOWERS
  CORE_LOOP --> DATA_WAVES
  CORE_LOOP --> SYS_TD
  SYS_TD --> DATA_ENEMIES
  SYS_TD --> DATA_TOWERS
  SYS_TD --> DATA_WAVES
  SYS_TD --> LEVEL_MAPS
  SYS_TD --> SYS_UI
  SYS_UI --> DATA_STRINGS
  SYS_UI --> SYS_TD
  TECH_ARCH --> DATA_STRINGS
  TECH_ARCH --> SYS_TD
  VISION --> CORE_LOOP
  VISION --> DATA_WAVES
  VISION --> LEVEL_MAPS
  VISION --> SYS_TD
  VISION --> TECH_ARCH
```

## 数据表（导出到游戏）

| 表 | 来源文稿 | 行数 |
| --- | --- | --- |
| enemies | DATA-ENEMIES | 4 |
| strings | DATA-STRINGS | 35 |
| towers | DATA-TOWERS | 3 |
| waves | DATA-WAVES | 24 |
| maps | LEVEL-MAPS | 3 |
| td | SYS-TD | 1 |
