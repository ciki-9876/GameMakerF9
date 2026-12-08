---
id: dialogue-graph
type: narrative
title: 对白分支图
status: review
generated: true
---
# 对白分支图（自动生成）

由 story_compile 从 [[story-chars]] 的 .dlg 脚本生成，勿手改。

```mermaid
graph TD
  keeper_intro_n1["守墓人: 还在这儿？传送门等的是你，不是我。"]
  keeper_intro_n2["if quest_ember"]
  keeper_intro_n2 --> keeper_intro_n4
  keeper_intro_n2 -. yes .-> keeper_intro_n1
  keeper_intro_n3["守墓人: 又回来了。冷就是这样，会把人推回来。"]
  keeper_intro_n3 --> keeper_intro_n7
  keeper_intro_n4["if refused_once"]
  keeper_intro_n4 --> keeper_intro_n5
  keeper_intro_n4 -. yes .-> keeper_intro_n3
  keeper_intro_n5["守墓人: 地窟又醒了。它总会醒。"]
  keeper_intro_n5 --> keeper_intro_n6
  keeper_intro_n6["守墓人: 我也曾带着余烬下去，停在了第三道门前。"]
  keeper_intro_n6 --> keeper_intro_n7
  keeper_intro_n7["守墓人: 你愿意把它带下去吗？"]
  keeper_intro_n7 -- "我去。" --> keeper_intro_n8
  keeper_intro_n7 -- "你为什么停下？" --> keeper_intro_n10
  keeper_intro_n7 -- "还没准备好。" --> keeper_intro_n11
  keeper_intro_n8["守墓人: 清空房间，亡者安息，路就会开。"]
  keeper_intro_n8 --> keeper_intro_n9
  keeper_intro_n9["守墓人: 还有，它们举剑的时候，翻滚。"]
  keeper_intro_n10["守墓人: 先是害怕，后来是习惯。等你准备好了再问我。"]
  keeper_intro_n11["守墓人: 那我就等着。等，我最拿手。"]
```
