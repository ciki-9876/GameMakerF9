# 设计文稿索引

自动生成于 2026-12-07，共 20 篇。

| ID | 标题 | 类型 | 状态 | 负责人 | 字数 | TODO |
| --- | --- | --- | --- | --- | --- | --- |
| [BAL-CURVES](balance/bal-curves.md) | 数值模型 | balance | review | Claude | 1488 | 0 |
| [DATA-ENEMIES](content/data-enemies.md) | 敌人图鉴 | content | review | Claude | 1019 | 0 |
| [DATA-ITEMS](content/data-items.md) | 道具图鉴 | content | review | Claude | 982 | 0 |
| [DATA-PLAYER](content/data-player.md) | 主角参数 | content | review | Claude | 449 | 0 |
| [DATA-STRINGS](content/data-strings.md) | 界面字符串表 | content | review | Claude | 1625 | 0 |
| [DATA-UPGRADES](content/data-upgrades.md) | 余烬祭坛升级 | content | review | Claude | 905 | 0 |
| [LEVEL-ROOMS](level/level-rooms.md) | 关卡与房间 | level | review | Claude | 1979 | 0 |
| [CORE-LOOP](loop/core-loop.md) | 核心循环 | loop | review | Claude | 321 | 0 |
| [STORY-CHARS](narrative/story-chars.md) | 角色 | narrative | review | Claude | 263 | 0 |
| [STORY-QUESTS](narrative/story-quests.md) | 任务与对白 | narrative | review | Claude | 311 | 0 |
| [STORY-WORLD](narrative/story-world.md) | 世界观 | narrative | review | Claude | 322 | 0 |
| [dialogue-graph](narrative/dialogue_graph.md) | 对白分支图 | narrative | review |  | 891 | 0 |
| [SYS-COMBAT](system/sys-combat.md) | 战斗系统 | system | review | Claude | 643 | 0 |
| [SYS-FEEL](system/sys-feel.md) | 打击手感 | system | review | Claude | 1056 | 0 |
| [SYS-ITEMS](system/sys-items.md) | 道具与商店 | system | review | Claude | 650 | 0 |
| [SYS-META](system/sys-meta.md) | 局外成长与存档 | system | review | Claude | 668 | 0 |
| [SYS-PROGRESSION](system/sys-progression.md) | 成长与经济 | system | draft | Claude | 408 | 0 |
| [SYS-UI](system/sys-ui.md) | 界面流程、设置与多语言 | system | review | Claude | 776 | 0 |
| [TECH-ARCH](tech/tech-arch.md) | 技术架构 | tech | approved | Claude | 691 | 0 |
| [VISION](vision/vision.md) | 愿景与范围 | vision | review | Claude | 609 | 0 |

## 引用关系

```mermaid
graph LR
  BAL_CURVES --> DATA_ENEMIES
  BAL_CURVES --> DATA_PLAYER
  BAL_CURVES --> DATA_UPGRADES
  BAL_CURVES --> LEVEL_ROOMS
  BAL_CURVES --> SYS_COMBAT
  BAL_CURVES --> SYS_META
  DATA_ENEMIES --> SYS_COMBAT
  DATA_ENEMIES --> SYS_PROGRESSION
  DATA_ITEMS --> DATA_PLAYER
  DATA_ITEMS --> SYS_ITEMS
  DATA_PLAYER --> BAL_CURVES
  DATA_PLAYER --> SYS_COMBAT
  DATA_STRINGS --> SYS_UI
  DATA_UPGRADES --> DATA_PLAYER
  DATA_UPGRADES --> SYS_META
  LEVEL_ROOMS --> CORE_LOOP
  LEVEL_ROOMS --> DATA_ENEMIES
  CORE_LOOP --> LEVEL_ROOMS
  CORE_LOOP --> SYS_COMBAT
  CORE_LOOP --> SYS_PROGRESSION
  STORY_CHARS --> STORY_QUESTS
  STORY_QUESTS --> STORY_WORLD
  STORY_WORLD --> STORY_CHARS
  STORY_WORLD --> STORY_QUESTS
  SYS_COMBAT --> BAL_CURVES
  SYS_COMBAT --> DATA_ENEMIES
  SYS_COMBAT --> DATA_PLAYER
  SYS_COMBAT --> LEVEL_ROOMS
  SYS_COMBAT --> SYS_PROGRESSION
  SYS_FEEL --> SYS_COMBAT
  SYS_FEEL --> SYS_UI
  SYS_ITEMS --> BAL_CURVES
  SYS_ITEMS --> DATA_ITEMS
  SYS_ITEMS --> DATA_PLAYER
  SYS_ITEMS --> LEVEL_ROOMS
  SYS_ITEMS --> SYS_PROGRESSION
  SYS_META --> BAL_CURVES
  SYS_META --> DATA_PLAYER
  SYS_META --> DATA_UPGRADES
  SYS_META --> SYS_PROGRESSION
  SYS_PROGRESSION --> BAL_CURVES
  SYS_PROGRESSION --> DATA_ENEMIES
  SYS_PROGRESSION --> SYS_ITEMS
  SYS_UI --> DATA_STRINGS
  SYS_UI --> SYS_FEEL
  SYS_UI --> SYS_META
  SYS_UI --> TECH_ARCH
  TECH_ARCH --> LEVEL_ROOMS
  TECH_ARCH --> SYS_COMBAT
  TECH_ARCH --> SYS_META
  TECH_ARCH --> SYS_UI
  VISION --> CORE_LOOP
  VISION --> LEVEL_ROOMS
  VISION --> STORY_WORLD
  VISION --> SYS_COMBAT
  VISION --> TECH_ARCH
```

## 数据表（导出到游戏）

| 表 | 来源文稿 | 行数 |
| --- | --- | --- |
| enemies | DATA-ENEMIES | 4 |
| items | DATA-ITEMS | 6 |
| player | DATA-PLAYER | 1 |
| strings | DATA-STRINGS | 30 |
| upgrades | DATA-UPGRADES | 4 |
| meta | DATA-UPGRADES | 4 |
| rooms | LEVEL-ROOMS | 1 |
| feel | SYS-FEEL | 9 |
