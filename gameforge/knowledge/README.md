# gameforge 设计知识库

Agent 和工具共同读的设计知识。全部用我们自己的话写，只提炼方法和框架，不搬运书中原文；每张卡的 `sources` 写明出处（书名、作者、章节或概念名），方便溯源和自己去读原著。引用原文默认不用，确需引用时最多一句、少于 15 字，加引号和出处。

| 目录 | 内容 | 谁在用 |
| --- | --- | --- |
| theory/ | 理论卡：MDA、心流、动机、玩家类型、反馈回路、兴趣曲线、有意义的选择、涌现、平衡、奖励时间表、循环分层、学习与教学、手感、难度与失败 | 技能 gameforge-design-theory；`knowledge_search` |
| lenses/ | 设计自查卡，6 组共 48 张（体验、机制、玩家、叙事、界面、商业与范围），每张是我们自写的问题 | `design_review` 引用；评审时逐组过一遍 |
| genres/ | 品类手册，首批 8 类：核心循环、必备系统、参数基线、常见陷阱、对标作品、验收指标 | 技能 gameforge-genre-playbook；`genre_playbook`、`design_review` |
| patterns/ | 系统模式：资源流、成长曲线、教-练-考-变、关卡节拍、风险与回报、局外成长、新手引导、原型假设、设计支柱、范围与里程碑 | 各设计技能 |
| ethics/ | 暗模式清单与底线 | `design_review` 的伦理检查 |

## 卡片格式

Markdown + front matter（与设计文稿同一种写法）：

```
---
id: T-MDA                 # 唯一 id：T- 理论，L- 自查，G- 品类，P- 模式，E- 伦理
kind: theory              # theory | lens | genre | pattern | ethics
title: ...
tags: [...]               # 检索用关键词
sources: ["作者，书名或论文（年份），章节或概念"]
related: [T-FLOW, ...]
use_when: 什么时候翻这张卡
---
```

自查卡一组一个文件，每张卡是一个 `### L-XXX-NN 标题` 小节。品类手册里有三个机器可读块：```loop（循环因果图，loop_map 用）、```systems（必备/可选系统及识别关键词，design_review 用）、```baseline（参数基线）、```metrics（验收指标）。

参数基线是“同类作品常见的起点”，不是定律；数字来自公开可玩的作品和社区常识，标了“经验值”的请用试玩数据去校准。
