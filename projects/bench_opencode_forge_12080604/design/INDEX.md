# 设计文稿索引

自动生成于 2026-12-08，共 18 篇。

| ID | 标题 | 类型 | 状态 | 负责人 | 字数 | TODO |
| --- | --- | --- | --- | --- | --- | --- |
| [BAL-MOVEMENT](balance/bal-movement.md) | 手感参数对标 | balance | review | Claude | 661 | 0 |
| [DATA-ENEMIES](content/data-enemies.md) | 敌人图鉴 | content | review | Claude | 403 | 0 |
| [DATA-PLAYER](content/data-player.md) | 主角参数 | content | review | Claude | 530 | 0 |
| [DATA-STRINGS](content/data-strings.md) | 界面字符串表 | content | review | Claude | 1512 | 0 |
| [LEVEL-PLATFORM](level/level-platform.md) | 关卡 | level | review | Claude | 6364 | 0 |
| [CORE-LOOP](loop/core-loop.md) | 核心循环 | loop | review | Claude | 523 | 0 |
| [STORY-CHARS](narrative/story-chars.md) | 角色 | narrative | review | Claude | 227 | 0 |
| [STORY-QUESTS](narrative/story-quests.md) | 任务与对白 | narrative | review | Claude | 356 | 0 |
| [STORY-WORLD](narrative/story-world.md) | 世界观 | narrative | review | Claude | 318 | 0 |
| [dialogue-graph](narrative/dialogue_graph.md) | 对白分支图 | narrative | review |  | 678 | 0 |
| [SYS-CHECKPOINT](system/sys-checkpoint.md) | 灯笼与神龛 | system | review | Claude | 665 | 0 |
| [SYS-COLLECT](system/sys-collect.md) | 萤火收集 | system | review | Claude | 464 | 0 |
| [SYS-COMBAT](system/sys-combat.md) | 踩踏与受伤 | system | review | Claude | 969 | 0 |
| [SYS-FEEL](system/sys-feel.md) | 手感与反馈 | system | review | Claude | 1143 | 0 |
| [SYS-MOVEMENT](system/sys-movement.md) | 移动与跳跃 | system | review | Claude | 1447 | 0 |
| [SYS-UI](system/sys-ui.md) | 界面与操作 | system | review | Claude | 774 | 0 |
| [TECH-ARCH](tech/tech-arch.md) | 技术架构 | tech | review | Claude | 1126 | 0 |
| [VISION](vision/vision.md) | 愿景与范围 | vision | review | Claude | 763 | 0 |

## 引用关系

```mermaid
graph LR
  BAL_MOVEMENT --> SYS_MOVEMENT
  DATA_ENEMIES --> SYS_COMBAT
  DATA_PLAYER --> SYS_COMBAT
  DATA_PLAYER --> SYS_MOVEMENT
  DATA_STRINGS --> SYS_UI
  LEVEL_PLATFORM --> CORE_LOOP
  LEVEL_PLATFORM --> DATA_ENEMIES
  LEVEL_PLATFORM --> SYS_MOVEMENT
  CORE_LOOP --> LEVEL_PLATFORM
  CORE_LOOP --> SYS_CHECKPOINT
  CORE_LOOP --> SYS_COLLECT
  CORE_LOOP --> SYS_COMBAT
  CORE_LOOP --> SYS_MOVEMENT
  STORY_CHARS --> STORY_WORLD
  STORY_QUESTS --> LEVEL_PLATFORM
  STORY_QUESTS --> STORY_WORLD
  STORY_WORLD --> STORY_CHARS
  STORY_WORLD --> STORY_QUESTS
  SYS_CHECKPOINT --> LEVEL_PLATFORM
  SYS_CHECKPOINT --> SYS_UI
  SYS_COLLECT --> LEVEL_PLATFORM
  SYS_COLLECT --> SYS_UI
  SYS_COMBAT --> DATA_ENEMIES
  SYS_COMBAT --> DATA_PLAYER
  SYS_COMBAT --> SYS_FEEL
  SYS_FEEL --> SYS_COMBAT
  SYS_FEEL --> SYS_UI
  SYS_MOVEMENT --> BAL_MOVEMENT
  SYS_MOVEMENT --> DATA_PLAYER
  SYS_MOVEMENT --> SYS_FEEL
  SYS_MOVEMENT --> TECH_ARCH
  SYS_UI --> DATA_STRINGS
  SYS_UI --> SYS_FEEL
  TECH_ARCH --> DATA_PLAYER
  TECH_ARCH --> LEVEL_PLATFORM
  TECH_ARCH --> SYS_MOVEMENT
  VISION --> CORE_LOOP
  VISION --> LEVEL_PLATFORM
  VISION --> STORY_WORLD
  VISION --> SYS_MOVEMENT
  VISION --> TECH_ARCH
```

## 数据表（导出到游戏）

| 表 | 来源文稿 | 行数 |
| --- | --- | --- |
| enemies | DATA-ENEMIES | 2 |
| player | DATA-PLAYER | 1 |
| strings | DATA-STRINGS | 27 |
| levels | LEVEL-PLATFORM | 1 |
| feel | SYS-FEEL | 12 |
