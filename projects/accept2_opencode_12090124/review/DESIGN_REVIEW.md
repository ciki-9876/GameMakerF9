# 设计审查：accept2_opencode_12090124

生成时间 2026-12-09 22:12，13 篇文稿，品类手册 G-DECKBUILDER。严重 0、建议 1、提示 5。严重问题会让 QA 的设计审查关不通过。这里只做不需要判断力的结构检查；逐张自查卡的深入评审见技能 gameforge-design-theory。

| 等级 | 问题 | 依据 | 文稿 | 建议 |
| --- | --- | --- | --- | --- |
| 建议 | **CORE-LOOP 没写失败与重来**：失败成本决定难度的感受 | T-DIFFICULTY、L-MEC-07 | CORE-LOOP |  |
| 提示 | **没有 ```loop 块**：写出关键量之间的影响后，loop_map 能画循环图并检查正负反馈 | T-FEEDBACK、P-RESOURCE-FLOW | CORE-LOOP | 在 CORE-LOOP 加 ```loop 块，例：击杀敌人 -> 金币 |
| 提示 | **SYS-DUEL 没说明服务哪条支柱**：没有提到支柱名，也没有 pillars: 字段 | L-MEC-01、T-MDA | SYS-DUEL | 在“目的”里写服务的支柱，或在 front matter 写 pillars: [支柱名] |
| 提示 | **SYS-UI 没说明服务哪条支柱**：没有提到支柱名，也没有 pillars: 字段 | L-MEC-01、T-MDA | SYS-UI | 在“目的”里写服务的支柱，或在 front matter 写 pillars: [支柱名] |
| 提示 | **没有提到无障碍选项**：至少能关闭震屏和闪光、关键信息不只靠颜色 | L-UX-05、T-DIFFICULTY | 全部 |  |
| 提示 | **品类必备系统「遗物（被动道具）」已声明不做**：VISION 的不做清单里有“遗物”；手册认为它的作用是：改变规则的被动效果，制造流派和惊喜 | G-DECKBUILDER | 全部 | 上线前再评估一次：不做它时，用什么替代它的作用 |

## 引用的知识卡

- G-DECKBUILDER 类杀戮尖塔卡牌肉鸽（对公开可玩作品 Slay the Spire（Mega Crit, 2019）、Monster Train（Shiny Shoe, 2020）的观察与社区通识；Mega Crit 关于用游玩数据调平衡的公开演讲（GDC 2019））
- L-MEC-01 机制追得到支柱（自查卡的形式受 Jesse Schell《The Art of Game Design: A Book of Lenses》启发；问题全部由我们自写）
- L-MEC-07 失败与恢复（自查卡的形式受 Jesse Schell《The Art of Game Design: A Book of Lenses》启发；问题全部由我们自写）
- L-UX-05 无障碍基线（自查卡的形式受 Jesse Schell《The Art of Game Design》启发；问题由我们自写；Jakob Nielsen. 10 Usability Heuristics (1994)）
- P-RESOURCE-FLOW 资源流：来源、消耗、转换、引擎（Ernest Adams, Joris Dormans. Game Mechanics: Advanced Game Design (2012)，内部经济与 Machinations 图）
- T-DIFFICULTY 难度、失败成本与辅助选项（Jesper Juul. The Art of Failure (2013)；Celeste 辅助模式（Maddy Makes Games, 2018）的公开设计说明）
- T-FEEDBACK 反馈回路：正反馈、负反馈与滚雪球（Katie Salen, Eric Zimmerman. Rules of Play (2003)，games as cybernetic systems 一章；Ernest Adams, Joris Dormans. Game Mechanics: Advanced Game Design (2012)，feedback structures）
- T-MDA MDA：机制、动态、美感（Robin Hunicke, Marc LeBlanc, Robert Zubek. MDA: A Formal Approach to Game Design and Game Research (AAAI Workshop, 2004)）
