# 设计文稿索引

自动生成于 2026-12-08，共 9 篇。

| ID | 标题 | 类型 | 状态 | 负责人 | 字数 | TODO |
| --- | --- | --- | --- | --- | --- | --- |
| [DATA-STRINGS](content/data-strings.md) | 界面字符串表 | content | review | 工匠 | 1745 | 0 |
| [CORE-LOOP](loop/core-loop.md) | 核心循环 | loop | review | 你和工匠 | 291 | 0 |
| [dialogue-graph](narrative/dialogue_graph.md) | 对白分支图 | narrative | review |  | 76 | 0 |
| [PLAN-TASKS](plan/plan-tasks.md) | 任务看板 | note | draft | 你和工匠 | 535 | 0 |
| [SYS-BOOMERANG](system/sys-boomerang.md) | 主角与回旋镖 | system | review | 工匠 | 1146 | 0 |
| [SYS-UI](system/sys-ui.md) | 界面与操作 | system | draft | 工匠 | 260 | 0 |
| [SYS-WEEDS](system/sys-weeds.md) | 杂草生长与计分 | system | review | 工匠 | 669 | 0 |
| [TECH-ARCH](tech/tech-arch.md) | 技术架构 | tech | review | 工匠 | 614 | 0 |
| [VISION](vision/vision.md) | 愿景与范围 | vision | review | 你和工匠 | 459 | 0 |

## 引用关系

```mermaid
graph LR
  DATA_STRINGS --> SYS_UI
  DATA_STRINGS --> SYS_WEEDS
  CORE_LOOP --> PLAN_TASKS
  CORE_LOOP --> SYS_BOOMERANG
  CORE_LOOP --> SYS_UI
  CORE_LOOP --> SYS_WEEDS
  CORE_LOOP --> VISION
  PLAN_TASKS --> CORE_LOOP
  PLAN_TASKS --> SYS_BOOMERANG
  PLAN_TASKS --> SYS_WEEDS
  PLAN_TASKS --> TECH_ARCH
  PLAN_TASKS --> VISION
  SYS_BOOMERANG --> CORE_LOOP
  SYS_BOOMERANG --> SYS_WEEDS
  SYS_BOOMERANG --> TECH_ARCH
  SYS_UI --> DATA_STRINGS
  SYS_WEEDS --> CORE_LOOP
  SYS_WEEDS --> DATA_STRINGS
  SYS_WEEDS --> SYS_BOOMERANG
  TECH_ARCH --> CORE_LOOP
  TECH_ARCH --> DATA_STRINGS
  TECH_ARCH --> SYS_BOOMERANG
  TECH_ARCH --> SYS_UI
  TECH_ARCH --> SYS_WEEDS
  VISION --> CORE_LOOP
  VISION --> PLAN_TASKS
  VISION --> SYS_BOOMERANG
  VISION --> SYS_WEEDS
  VISION --> TECH_ARCH
```

## 数据表（导出到游戏）

| 表 | 来源文稿 | 行数 |
| --- | --- | --- |
| strings | DATA-STRINGS | 31 |
| tasks | PLAN-TASKS | 5 |
| tuning | SYS-BOOMERANG | 4 |
