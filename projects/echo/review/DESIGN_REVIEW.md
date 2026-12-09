# 设计审查：echo

生成时间 2026-12-09 00:38，12 篇文稿，没有对应的品类手册。严重 0、建议 2、提示 8。严重问题会让 QA 的设计审查关不通过。这里只做不需要判断力的结构检查；逐张自查卡的深入评审见技能 gameforge-design-theory。

| 等级 | 问题 | 依据 | 文稿 | 建议 |
| --- | --- | --- | --- | --- |
| 建议 | **支柱「看清是有代价的」没有逐条链到系统**：只能从章节里的总链接 ['CORE-LOOP'] 推断支撑关系 | P-PILLARS、L-MEC-01 | VISION | 在每条支柱后写 [[系统 ID]]，或在系统文稿 front matter 写 pillars: [支柱名] |
| 建议 | **支柱「黑暗里的方向感」没有逐条链到系统**：只能从章节里的总链接 ['CORE-LOOP'] 推断支撑关系 | P-PILLARS、L-MEC-01 | VISION | 在每条支柱后写 [[系统 ID]]，或在系统文稿 front matter 写 pillars: [支柱名] |
| 提示 | **没有 ```loop 块**：写出关键量之间的影响后，loop_map 能画循环图并检查正负反馈 | T-FEEDBACK、P-RESOURCE-FLOW | CORE-LOOP | 在 CORE-LOOP 加 ```loop 块，例：击杀敌人 -> 金币 |
| 提示 | **SYS-CRYSTAL-EXIT 没说明服务哪条支柱**：没有提到支柱名，也没有 pillars: 字段 | L-MEC-01、T-MDA | SYS-CRYSTAL-EXIT | 在“目的”里写服务的支柱，或在 front matter 写 pillars: [支柱名] |
| 提示 | **SYS-ECHO 没说明服务哪条支柱**：没有提到支柱名，也没有 pillars: 字段 | L-MEC-01、T-MDA | SYS-ECHO | 在“目的”里写服务的支柱，或在 front matter 写 pillars: [支柱名] |
| 提示 | **SYS-FLIGHT 没说明服务哪条支柱**：没有提到支柱名，也没有 pillars: 字段 | L-MEC-01、T-MDA | SYS-FLIGHT | 在“目的”里写服务的支柱，或在 front matter 写 pillars: [支柱名] |
| 提示 | **SYS-SLEEPERS 没说明服务哪条支柱**：没有提到支柱名，也没有 pillars: 字段 | L-MEC-01、T-MDA | SYS-SLEEPERS | 在“目的”里写服务的支柱，或在 front matter 写 pillars: [支柱名] |
| 提示 | **SYS-UI 没说明服务哪条支柱**：没有提到支柱名，也没有 pillars: 字段 | L-MEC-01、T-MDA | SYS-UI | 在“目的”里写服务的支柱，或在 front matter 写 pillars: [支柱名] |
| 提示 | **没有提到无障碍选项**：至少能关闭震屏和闪光、关键信息不只靠颜色 | L-UX-05、T-DIFFICULTY | 全部 |  |
| 提示 | **没有原型假设卡**：最危险的假设应该先被一个便宜的原型验证 | P-PROTO、L-BIZ-06 | 全部 | 写 design/proto/proto-01.md（type: proto：假设、成功标准、原型做法、判定时长） |

## 引用的知识卡

- L-BIZ-06 最危险的假设先验证（自查卡的形式受 Jesse Schell《The Art of Game Design》启发；问题由我们自写；独立游戏发行的公开经验分享（多位开发者的博客与演讲，无单一出处））
- L-MEC-01 机制追得到支柱（自查卡的形式受 Jesse Schell《The Art of Game Design: A Book of Lenses》启发；问题全部由我们自写）
- L-UX-05 无障碍基线（自查卡的形式受 Jesse Schell《The Art of Game Design》启发；问题由我们自写；Jakob Nielsen. 10 Usability Heuristics (1994)）
- P-PILLARS 设计支柱（业界通用的 design pillars 做法（多位从业者的公开演讲，无单一出处）；Hunicke, LeBlanc, Zubek. MDA (2004)）
- P-PROTO 原型假设卡（精益方法在游戏原型中的通用做法（多位从业者的公开分享，无单一出处）；Tracy Fullerton. Game Design Workshop（第 4 版 2018），原型与试玩测试章节）
- P-RESOURCE-FLOW 资源流：来源、消耗、转换、引擎（Ernest Adams, Joris Dormans. Game Mechanics: Advanced Game Design (2012)，内部经济与 Machinations 图）
- T-DIFFICULTY 难度、失败成本与辅助选项（Jesper Juul. The Art of Failure (2013)；Celeste 辅助模式（Maddy Makes Games, 2018）的公开设计说明）
- T-FEEDBACK 反馈回路：正反馈、负反馈与滚雪球（Katie Salen, Eric Zimmerman. Rules of Play (2003)，games as cybernetic systems 一章；Ernest Adams, Joris Dormans. Game Mechanics: Advanced Game Design (2012)，feedback structures）
- T-MDA MDA：机制、动态、美感（Robin Hunicke, Marc LeBlanc, Robert Zubek. MDA: A Formal Approach to Game Design and Game Research (AAAI Workshop, 2004)）
