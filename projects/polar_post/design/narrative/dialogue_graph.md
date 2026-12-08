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
  keeper_intro_n1["守灯人: 灯还在等你。往右走，一路点过去。"]
  keeper_intro_n2["if met_keeper"]
  keeper_intro_n2 --> keeper_intro_n3
  keeper_intro_n2 -. yes .-> keeper_intro_n1
  keeper_intro_n3["守灯人: 天要黑了，林子里的灯一盏都没亮。"]
  keeper_intro_n3 --> keeper_intro_n4
  keeper_intro_n4["守灯人: 我这双腿走不动那条小径了。你替我去，好吗？"]
  keeper_intro_n4 -- "交给我。" --> keeper_intro_n5
  keeper_intro_n4 -- "林子里有什么？" --> keeper_intro_n7
  keeper_intro_n5["守灯人: 碰一下灯笼它就会亮。摔下去也别怕，你会在最近那"]
  keeper_intro_n5 --> keeper_intro_n6
  keeper_intro_n6["守灯人: 跟着萤火走，它们总飞在该跳的地方。"]
  keeper_intro_n7["守灯人: 史莱姆，还有天黑才出来的蝙蝠。从上面踩它们，别"]
  keeper_intro_n7 --> keeper_intro_n8
  keeper_intro_n8["守灯人: 去吧。小径尽头的神龛会为你亮起来。"]
```
