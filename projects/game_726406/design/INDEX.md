# 设计文稿索引

自动生成于 2026-12-08，共 7 篇。

| ID | 标题 | 类型 | 状态 | 负责人 | 字数 | TODO |
| --- | --- | --- | --- | --- | --- | --- |
| [DATA-STRINGS](content/data-strings.md) | 界面字符串表 | content | review | 工匠 | 1176 | 0 |
| [CORE-LOOP](loop/core-loop.md) | 核心循环 | loop | draft | 你和工匠 | 1745 | 0 |
| [dialogue-graph](narrative/dialogue_graph.md) | 对白分支图 | narrative | review |  | 76 | 0 |
| [PLAN-TASKS](plan/plan-tasks.md) | 任务看板 | note | draft | 你和工匠 | 1158 | 0 |
| [SYS-UI](system/sys-ui.md) | 界面与操作 | system | draft | 工匠 | 260 | 0 |
| [TECH-ARCH](tech/tech-arch.md) | 技术架构 | tech | draft | 工匠 | 446 | 0 |
| [VISION](vision/vision.md) | 愿景与范围 | vision | draft | 你和工匠 | 864 | 0 |

## 引用关系

```mermaid
graph LR
  DATA_STRINGS --> SYS_UI
  CORE_LOOP --> PLAN_TASKS
  CORE_LOOP --> TECH_ARCH
  CORE_LOOP --> VISION
  PLAN_TASKS --> CORE_LOOP
  PLAN_TASKS --> TECH_ARCH
  PLAN_TASKS --> VISION
  SYS_UI --> DATA_STRINGS
  TECH_ARCH --> CORE_LOOP
  TECH_ARCH --> DATA_STRINGS
  TECH_ARCH --> SYS_UI
  VISION --> CORE_LOOP
  VISION --> PLAN_TASKS
  VISION --> TECH_ARCH
```

## 数据表（导出到游戏）

| 表 | 来源文稿 | 行数 |
| --- | --- | --- |
| strings | DATA-STRINGS | 21 |
| run | CORE-LOOP | 17 |
| tasks | PLAN-TASKS | 14 |
