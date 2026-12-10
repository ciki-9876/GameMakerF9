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
  keeper_intro_n1["老锚: 鱼还在等你。往右走，一路把它们领回去。"]
  keeper_intro_n2["if met_keeper"]
  keeper_intro_n2 --> keeper_intro_n3
  keeper_intro_n2 -. yes .-> keeper_intro_n1
  keeper_intro_n3["老锚: 雾起来了，灯塔还是黑的。萤火鱼昨夜全被浪打散了。"]
  keeper_intro_n3 --> keeper_intro_n4
  keeper_intro_n4["老锚: 我这双老腿跳不过那些木桩了。你替我去，好吗？"]
  keeper_intro_n4 -- "交给我。" --> keeper_intro_n5
  keeper_intro_n4 -- "雾里有什么？" --> keeper_intro_n7
  keeper_intro_n5["老锚: 碰一下航标灯它就会亮。掉进水里也别怕，你会在最近"]
  keeper_intro_n5 --> keeper_intro_n6
  keeper_intro_n6["老锚: 跟着萤火鱼走，它们总跳在该跳的地方。"]
  keeper_intro_n7["老锚: 爬上岸的海泥团，还有礁洞里飞出来的蝙蝠。"]
  keeper_intro_n7 --> keeper_intro_n8
  keeper_intro_n8["老锚: 从上面踩它们，别迎面撞上去。"]
  keeper_intro_n8 --> keeper_intro_n9
  keeper_intro_n9["老锚: 去吧。塔顶的灯池亮了，船就找得到家。"]
```
