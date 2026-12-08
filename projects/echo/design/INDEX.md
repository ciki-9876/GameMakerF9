# 设计文稿索引

自动生成于 2026-12-08，共 13 篇。

| ID | 标题 | 类型 | 状态 | 负责人 | 字数 | TODO |
| --- | --- | --- | --- | --- | --- | --- |
| [DATA-STRINGS](content/data-strings.md) | 界面字符串表 | content | review | 工匠 | 1753 | 0 |
| [LVL-CAVES](level/lvl-caves.md) | 三个洞穴 | level | draft | 工匠 | 5095 | 0 |
| [LVL-TEST](level/lvl-test-cave.md) | 测试洞穴 | level | draft | 工匠 | 264 | 0 |
| [CORE-LOOP](loop/core-loop.md) | 核心循环 | loop | draft | 你和工匠 | 925 | 0 |
| [dialogue-graph](narrative/dialogue_graph.md) | 对白分支图 | narrative | review |  | 76 | 0 |
| [PLAN-TASKS](plan/plan-tasks.md) | 任务看板 | note | draft | 你和工匠 | 793 | 0 |
| [SYS-CRYSTAL-EXIT](system/sys-crystal-exit.md) | 回声晶簇与出口 | system | draft | 工匠 | 1285 | 0 |
| [SYS-ECHO](system/sys-echo.md) | 声波与发光 | system | draft | 工匠 | 2154 | 0 |
| [SYS-FLIGHT](system/sys-flight.md) | 飞行与撞墙 | system | draft | 工匠 | 1302 | 0 |
| [SYS-SLEEPERS](system/sys-sleepers.md) | 沉睡者 | system | draft | 工匠 | 1339 | 0 |
| [SYS-UI](system/sys-ui.md) | 界面与操作 | system | draft | 工匠 | 260 | 0 |
| [TECH-ARCH](tech/tech-arch.md) | 技术架构 | tech | draft | 工匠 | 446 | 0 |
| [VISION](vision/vision.md) | 愿景与范围 | vision | draft | 你和工匠 | 789 | 0 |

## 引用关系

```mermaid
graph LR
  DATA_STRINGS --> SYS_UI
  LVL_CAVES --> CORE_LOOP
  LVL_CAVES --> LVL_TEST
  LVL_CAVES --> SYS_CRYSTAL_EXIT
  LVL_CAVES --> SYS_ECHO
  LVL_CAVES --> SYS_SLEEPERS
  LVL_TEST --> LVL_CAVES
  LVL_TEST --> SYS_ECHO
  LVL_TEST --> SYS_FLIGHT
  CORE_LOOP --> LVL_CAVES
  CORE_LOOP --> PLAN_TASKS
  CORE_LOOP --> SYS_CRYSTAL_EXIT
  CORE_LOOP --> SYS_ECHO
  CORE_LOOP --> SYS_FLIGHT
  CORE_LOOP --> SYS_SLEEPERS
  CORE_LOOP --> VISION
  PLAN_TASKS --> CORE_LOOP
  PLAN_TASKS --> TECH_ARCH
  PLAN_TASKS --> VISION
  SYS_CRYSTAL_EXIT --> CORE_LOOP
  SYS_CRYSTAL_EXIT --> LVL_CAVES
  SYS_CRYSTAL_EXIT --> LVL_TEST
  SYS_CRYSTAL_EXIT --> SYS_ECHO
  SYS_CRYSTAL_EXIT --> SYS_SLEEPERS
  SYS_ECHO --> CORE_LOOP
  SYS_ECHO --> SYS_CRYSTAL_EXIT
  SYS_ECHO --> SYS_FLIGHT
  SYS_ECHO --> SYS_SLEEPERS
  SYS_FLIGHT --> CORE_LOOP
  SYS_FLIGHT --> LVL_CAVES
  SYS_FLIGHT --> LVL_TEST
  SYS_FLIGHT --> SYS_ECHO
  SYS_FLIGHT --> SYS_SLEEPERS
  SYS_SLEEPERS --> CORE_LOOP
  SYS_SLEEPERS --> LVL_CAVES
  SYS_SLEEPERS --> SYS_CRYSTAL_EXIT
  SYS_SLEEPERS --> SYS_ECHO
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
| strings | DATA-STRINGS | 31 |
| caves | LVL-CAVES | 4 |
| tasks | PLAN-TASKS | 9 |
| crystal_exit | SYS-CRYSTAL-EXIT | 5 |
| echo | SYS-ECHO | 10 |
| flight | SYS-FLIGHT | 7 |
| sleepers | SYS-SLEEPERS | 2 |
