# 设计文稿索引

自动生成于 2026-12-09，共 10 篇。

| ID | 标题 | 类型 | 状态 | 负责人 | 字数 | TODO |
| --- | --- | --- | --- | --- | --- | --- |
| [DATA-STRINGS](content/data-strings.md) | 界面字符串表 | content | review | 工匠 | 3006 | 0 |
| [CORE-LOOP](loop/core-loop.md) | 核心循环 | loop | draft | 你和工匠 | 1347 | 0 |
| [LOOP-MAP](loop/loop-map.md) | 循环图（自动生成） | loop | review |  | 928 | 0 |
| [PLAN-TASKS](plan/plan-tasks.md) | 任务看板 | note | draft | 你和工匠 | 553 | 0 |
| [PROTO-01](proto/proto-01.md) | 原型假设：放弃一件小事 | proto | draft | 你和工匠 | 887 | 0 |
| [SYS-MEMORY](system/sys-memory.md) | 记忆与褪色 | system | draft | 工匠 | 1486 | 0 |
| [SYS-TASKS](system/sys-tasks.md) | 心事与结局 | system | draft | 工匠 | 1943 | 0 |
| [SYS-UI](system/sys-ui.md) | 界面与操作 | system | draft | 工匠 | 1052 | 0 |
| [TECH-ARCH](tech/tech-arch.md) | 技术架构 | tech | draft | 工匠 | 1342 | 0 |
| [VISION](vision/vision.md) | 愿景与范围 | vision | draft | 你和工匠 | 956 | 0 |

## 引用关系

```mermaid
graph LR
  DATA_STRINGS --> SYS_UI
  CORE_LOOP --> PLAN_TASKS
  CORE_LOOP --> SYS_MEMORY
  CORE_LOOP --> SYS_TASKS
  CORE_LOOP --> SYS_UI
  CORE_LOOP --> VISION
  PLAN_TASKS --> CORE_LOOP
  PLAN_TASKS --> TECH_ARCH
  PLAN_TASKS --> VISION
  PROTO_01 --> CORE_LOOP
  PROTO_01 --> PLAN_TASKS
  PROTO_01 --> SYS_MEMORY
  PROTO_01 --> SYS_TASKS
  PROTO_01 --> VISION
  SYS_MEMORY --> CORE_LOOP
  SYS_MEMORY --> DATA_STRINGS
  SYS_MEMORY --> SYS_TASKS
  SYS_MEMORY --> SYS_UI
  SYS_MEMORY --> TECH_ARCH
  SYS_MEMORY --> VISION
  SYS_TASKS --> CORE_LOOP
  SYS_TASKS --> DATA_STRINGS
  SYS_TASKS --> SYS_MEMORY
  SYS_TASKS --> SYS_UI
  SYS_TASKS --> TECH_ARCH
  SYS_TASKS --> VISION
  SYS_UI --> CORE_LOOP
  SYS_UI --> DATA_STRINGS
  SYS_UI --> SYS_MEMORY
  SYS_UI --> SYS_TASKS
  SYS_UI --> TECH_ARCH
  SYS_UI --> VISION
  TECH_ARCH --> CORE_LOOP
  TECH_ARCH --> DATA_STRINGS
  TECH_ARCH --> SYS_MEMORY
  TECH_ARCH --> SYS_TASKS
  TECH_ARCH --> SYS_UI
  TECH_ARCH --> VISION
  VISION --> CORE_LOOP
  VISION --> PLAN_TASKS
  VISION --> PROTO_01
  VISION --> SYS_MEMORY
  VISION --> SYS_TASKS
```

## 数据表（导出到游戏）

| 表 | 来源文稿 | 行数 |
| --- | --- | --- |
| strings | DATA-STRINGS | 51 |
| tasks | PLAN-TASKS | 6 |
| memory_tuning | SYS-MEMORY | 1 |
| wishes | SYS-TASKS | 5 |
| ending_tiers | SYS-TASKS | 3 |
