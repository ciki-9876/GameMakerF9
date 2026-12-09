# 设计审查：ember_crypt

生成时间 2026-12-09 00:37，20 篇文稿，没有对应的品类手册。严重 0、建议 1、提示 10。严重问题会让 QA 的设计审查关不通过。这里只做不需要判断力的结构检查；逐张自查卡的深入评审见技能 gameforge-design-theory。

| 等级 | 问题 | 依据 | 文稿 | 建议 |
| --- | --- | --- | --- | --- |
| 建议 | **“不做局外成长”和 SYS-META《局外成长与存档》矛盾**：VISION 写着不做局外成长，但项目里已经有这篇文稿 | P-PILLARS、L-BIZ-01 | VISION | 如果后来决定做了，回到 VISION 改“不做什么”和范围；否则把这篇文稿标为 draft 并说明 |
| 提示 | **目标玩家写得太短**：建议写出他们玩过什么、一次玩多久、用什么设备 | T-PLAYER-TYPES、L-PLY-01 | VISION |  |
| 提示 | **CORE-LOOP 没写局外/长线层**：没有局外层也可以，但要在文稿里写明玩家为什么会再玩一次（或者为什么不需要） | T-LOOPS、P-META | CORE-LOOP |  |
| 提示 | **没有 ```loop 块**：写出关键量之间的影响后，loop_map 能画循环图并检查正负反馈 | T-FEEDBACK、P-RESOURCE-FLOW | CORE-LOOP | 在 CORE-LOOP 加 ```loop 块，例：击杀敌人 -> 金币 |
| 提示 | **SYS-COMBAT 没说明服务哪条支柱**：没有提到支柱名，也没有 pillars: 字段 | L-MEC-01、T-MDA | SYS-COMBAT | 在“目的”里写服务的支柱，或在 front matter 写 pillars: [支柱名] |
| 提示 | **SYS-FEEL 没说明服务哪条支柱**：没有提到支柱名，也没有 pillars: 字段 | L-MEC-01、T-MDA | SYS-FEEL | 在“目的”里写服务的支柱，或在 front matter 写 pillars: [支柱名] |
| 提示 | **SYS-ITEMS 没说明服务哪条支柱**：没有提到支柱名，也没有 pillars: 字段 | L-MEC-01、T-MDA | SYS-ITEMS | 在“目的”里写服务的支柱，或在 front matter 写 pillars: [支柱名] |
| 提示 | **SYS-META 没说明服务哪条支柱**：没有提到支柱名，也没有 pillars: 字段 | L-MEC-01、T-MDA | SYS-META | 在“目的”里写服务的支柱，或在 front matter 写 pillars: [支柱名] |
| 提示 | **SYS-PROGRESSION 没说明服务哪条支柱**：没有提到支柱名，也没有 pillars: 字段 | L-MEC-01、T-MDA | SYS-PROGRESSION | 在“目的”里写服务的支柱，或在 front matter 写 pillars: [支柱名] |
| 提示 | **SYS-UI 没说明服务哪条支柱**：没有提到支柱名，也没有 pillars: 字段 | L-MEC-01、T-MDA | SYS-UI | 在“目的”里写服务的支柱，或在 front matter 写 pillars: [支柱名] |
| 提示 | **没有原型假设卡**：最危险的假设应该先被一个便宜的原型验证 | P-PROTO、L-BIZ-06 | 全部 | 写 design/proto/proto-01.md（type: proto：假设、成功标准、原型做法、判定时长） |

## 引用的知识卡

- L-BIZ-01 做得完（自查卡的形式受 Jesse Schell《The Art of Game Design》启发；问题由我们自写；独立游戏发行的公开经验分享（多位开发者的博客与演讲，无单一出处））
- L-BIZ-06 最危险的假设先验证（自查卡的形式受 Jesse Schell《The Art of Game Design》启发；问题由我们自写；独立游戏发行的公开经验分享（多位开发者的博客与演讲，无单一出处））
- L-MEC-01 机制追得到支柱（自查卡的形式受 Jesse Schell《The Art of Game Design: A Book of Lenses》启发；问题全部由我们自写）
- L-PLY-01 说得出是谁在玩（自查卡的形式受 Jesse Schell《The Art of Game Design》启发；问题由我们自写；Deci & Ryan 自我决定论）
- P-META 局外成长：给“再来一局”一个理由（肉鸽与类肉鸽作品的通行做法（Rogue Legacy、Hades、Dead Cells 等公开可玩作品的观察））
- P-PILLARS 设计支柱（业界通用的 design pillars 做法（多位从业者的公开演讲，无单一出处）；Hunicke, LeBlanc, Zubek. MDA (2004)）
- P-PROTO 原型假设卡（精益方法在游戏原型中的通用做法（多位从业者的公开分享，无单一出处）；Tracy Fullerton. Game Design Workshop（第 4 版 2018），原型与试玩测试章节）
- P-RESOURCE-FLOW 资源流：来源、消耗、转换、引擎（Ernest Adams, Joris Dormans. Game Mechanics: Advanced Game Design (2012)，内部经济与 Machinations 图）
- T-FEEDBACK 反馈回路：正反馈、负反馈与滚雪球（Katie Salen, Eric Zimmerman. Rules of Play (2003)，games as cybernetic systems 一章；Ernest Adams, Joris Dormans. Game Mechanics: Advanced Game Design (2012)，feedback structures）
- T-LOOPS 循环分层：秒、分钟、一局、局外（业界通用的 core loop / meta loop 做法（多位从业者的公开演讲与文章，无单一出处）；John Hopson. Behavioral Game Design (2001)，关于行为节奏）
- T-MDA MDA：机制、动态、美感（Robin Hunicke, Marc LeBlanc, Robert Zubek. MDA: A Formal Approach to Game Design and Game Research (AAAI Workshop, 2004)）
- T-PLAYER-TYPES 玩家类型与动机画像（Richard Bartle. Hearts, Clubs, Diamonds, Spades: Players Who Suit MUDs (1996)；Nick Yee, Quantic Foundry. Gamer Motivation Model（2015 起公开的问卷与模型））
