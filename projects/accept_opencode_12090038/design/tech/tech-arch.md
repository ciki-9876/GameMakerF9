---
id: TECH-ARCH
type: tech
title: 技术架构
status: draft
owner: 工匠
links: [CORE-LOOP, SYS-MEMORY, SYS-TASKS, SYS-UI, DATA-STRINGS, VISION]
refs: []
---

# 技术架构

## 概述

网页平台：纯 Canvas + ES 模块，无构建工具、无 npm 依赖；320×180 像素画面，固定 60 Hz 逻辑步。用 gameforge web 核心（engine / input / data / assets / audio / ui / scenes），项目自己的玩法放在 code/game/，每次构建由 web_new 铺进 web/，不手改 web/。

## 模块

| 模块 | 文件 | 职责 |
| --- | --- | --- |
| 启动与标题 | code/game/boot.js | 导出 boot(engine)，用 engine.go() 切标题和一天 |
| 小镇场景 | code/game/town.js | 走路、地标、交互半径、按住 E、敲钟、镜头内单屏布局 |
| 记忆与褪色 | code/game/memory.js | 余晖、已花点数、褪色值、锁定判定、局部回色的状态 |
| 心事与结局 | code/game/tasks.js | wishes 状态、清单字迹裁短、结算分档、留声册读写 |
| 渲染与界面 | code/game/render.js | 地标与人物绘制、全屏去色、圆形裁剪回色、HUD、Tab 清单 |
| 单元测试 | code/tests/test_memory.mjs | 点数、褪色、锁定、无软锁等纯逻辑 |
| 自动试玩 | code/tests/bot_day.mjs | 驱动一局到三种结局，检查结算与留声册 |

## 关键实现

- **全局褪色**：正常绘制世界后，用 `globalCompositeOperation = "saturation"` 叠一层灰色，透明度 = 褪色值；再叠一点暗色。UI 在去色层之后绘制，始终清晰。
- **局部回色**：已留住的地标存一个半径列表；去色后 `save()` → `clip()` 圆形 → 重绘该处彩色世界 → `restore()`。多个彩色小岛叠加即可，成本很低。
- **清单字迹**：每件心事的可见字数 = `max(1, ceil(len × (1 - fade)))`，首字与地点图标永远保留；锁定项直接显示「想不起来了」并划掉。
- **数据来源**：`wishes`、`memory_tuning`、`ending_tiers` 由设计文稿的 data 块经 design_export 导出，代码用 `Data.rows()/Data.row()` 读；文案键在 strings 表。
- **对白**：每件心事的两句回忆写成 .dlg，story_compile 编译成 `data/dialogue/<id>.json`，用现有 DialogueBox 播放；播放期间不扣余晖。
- **留声册**：跨局数据用 `Save.get/set("album")`，只增不减；标题菜单进入查看。
- **测试替身**：逻辑模块不碰 DOM、不读时钟；测试直接构造状态，跑完一整局。

## 约定

- 数值和文字只在 design/ 的文稿里改，代码不写死；界面文字一律 `tr()`。
- 每加一个系统就加 `code/tests/test_<系统>.mjs`；能自动走完一局的再加 `bot_<名字>.mjs`。
- 每次构建跑 `project_build`（web 步骤），再看 qa 报告和 `web_run` 报错；截图用 `web_screenshot`。
- 不直接改 web/ 与 godot/；只改 code/、specs/、design/。
