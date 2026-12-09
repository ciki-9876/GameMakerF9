# 设计审查：cards_check

生成时间 2026-12-09 00:38，10 篇文稿，品类手册 G-DECKBUILDER。严重 0、建议 3、提示 6。严重问题会让 QA 的设计审查关不通过。这里只做不需要判断力的结构检查；逐张自查卡的深入评审见技能 gameforge-design-theory。

| 等级 | 问题 | 依据 | 文稿 | 建议 |
| --- | --- | --- | --- | --- |
| 建议 | **CORE-LOOP 没写失败与重来**：失败成本决定难度的感受 | T-DIFFICULTY、L-MEC-07 | CORE-LOOP |  |
| 建议 | **SYS-UI 的验收指标不可度量**：“新玩家不看说明能在第一回合打出牌并结束回合。”里没有数字或可计数的标准 | L-MEC-06、P-PROTO | SYS-UI | 写一个机器人、模拟或试玩能测出的数字 |
| 建议 | **没有任何关于新手引导的设计**：前五分钟决定玩家留不留下 | P-ONBOARD、T-LEARNING、L-EXP-06 | 全部 | 写一张前五分钟时间表：第几秒教什么，第一次成功在哪里 |
| 提示 | **没有 ```loop 块**：写出关键量之间的影响后，loop_map 能画循环图并检查正负反馈 | T-FEEDBACK、P-RESOURCE-FLOW | CORE-LOOP | 在 CORE-LOOP 加 ```loop 块，例：击杀敌人 -> 金币 |
| 提示 | **SYS-DUEL 没说明服务哪条支柱**：没有提到支柱名，也没有 pillars: 字段 | L-MEC-01、T-MDA | SYS-DUEL | 在“目的”里写服务的支柱，或在 front matter 写 pillars: [支柱名] |
| 提示 | **SYS-UI 没说明服务哪条支柱**：没有提到支柱名，也没有 pillars: 字段 | L-MEC-01、T-MDA | SYS-UI | 在“目的”里写服务的支柱，或在 front matter 写 pillars: [支柱名] |
| 提示 | **没有提到无障碍选项**：至少能关闭震屏和闪光、关键信息不只靠颜色 | L-UX-05、T-DIFFICULTY | 全部 |  |
| 提示 | **没有原型假设卡**：最危险的假设应该先被一个便宜的原型验证 | P-PROTO、L-BIZ-06 | 全部 | 写 design/proto/proto-01.md（type: proto：假设、成功标准、原型做法、判定时长） |
| 提示 | **品类必备系统「遗物（被动道具）」已声明不做**：VISION 的不做清单里有“遗物”；手册认为它的作用是：改变规则的被动效果，制造流派和惊喜 | G-DECKBUILDER | 全部 | 上线前再评估一次：不做它时，用什么替代它的作用 |

## 引用的知识卡

- G-DECKBUILDER 类杀戮尖塔卡牌肉鸽（对公开可玩作品 Slay the Spire（Mega Crit, 2019）、Monster Train（Shiny Shoe, 2020）的观察与社区通识；Mega Crit 关于用游玩数据调平衡的公开演讲（GDC 2019））
- L-BIZ-06 最危险的假设先验证（自查卡的形式受 Jesse Schell《The Art of Game Design》启发；问题由我们自写；独立游戏发行的公开经验分享（多位开发者的博客与演讲，无单一出处））
- L-EXP-06 前五分钟（自查卡的形式受 Jesse Schell《The Art of Game Design: A Book of Lenses》启发；问题全部由我们自写，不对应书中具体透镜）
- L-MEC-01 机制追得到支柱（自查卡的形式受 Jesse Schell《The Art of Game Design: A Book of Lenses》启发；问题全部由我们自写）
- L-MEC-06 可度量的验收（自查卡的形式受 Jesse Schell《The Art of Game Design: A Book of Lenses》启发；问题全部由我们自写）
- L-MEC-07 失败与恢复（自查卡的形式受 Jesse Schell《The Art of Game Design: A Book of Lenses》启发；问题全部由我们自写）
- L-UX-05 无障碍基线（自查卡的形式受 Jesse Schell《The Art of Game Design》启发；问题由我们自写；Jakob Nielsen. 10 Usability Heuristics (1994)）
- P-ONBOARD 新手引导：前五分钟（Raph Koster. A Theory of Fun (2004)；Celia Hodent. The Gamer's Brain (2017)，学习与注意力章节）
- P-PROTO 原型假设卡（精益方法在游戏原型中的通用做法（多位从业者的公开分享，无单一出处）；Tracy Fullerton. Game Design Workshop（第 4 版 2018），原型与试玩测试章节）
- P-RESOURCE-FLOW 资源流：来源、消耗、转换、引擎（Ernest Adams, Joris Dormans. Game Mechanics: Advanced Game Design (2012)，内部经济与 Machinations 图）
- T-DIFFICULTY 难度、失败成本与辅助选项（Jesper Juul. The Art of Failure (2013)；Celeste 辅助模式（Maddy Makes Games, 2018）的公开设计说明）
- T-FEEDBACK 反馈回路：正反馈、负反馈与滚雪球（Katie Salen, Eric Zimmerman. Rules of Play (2003)，games as cybernetic systems 一章；Ernest Adams, Joris Dormans. Game Mechanics: Advanced Game Design (2012)，feedback structures）
- T-LEARNING 学习即乐趣与无字教学（Raph Koster. A Theory of Fun for Game Design (2004)；林田宏一（Koichi Hayashida）关于马里奥关卡“起承转合”结构的访谈（Gamasutra, 2012））
- T-MDA MDA：机制、动态、美感（Robin Hunicke, Marc LeBlanc, Robert Zubek. MDA: A Formal Approach to Game Design and Game Research (AAAI Workshop, 2004)）
