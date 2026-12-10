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
  keeper_intro_n1["老灯塔看守人: 灯还在等你。往右走，顺着木桩一路点过去。"]
  keeper_intro_n2["if met_keeper"]
  keeper_intro_n2 --> keeper_intro_n3
  keeper_intro_n2 -. yes .-> keeper_intro_n1
  keeper_intro_n3["老灯塔看守人: 雾从海上压过来了，航道的灯一盏都没亮。"]
  keeper_intro_n3 --> keeper_intro_n4
  keeper_intro_n4["老灯塔看守人: 我这双腿爬不动这些木桩了。你替我去，好吗"]
  keeper_intro_n4 -- "交给我。" --> keeper_intro_n5
  keeper_intro_n4 -- "雾里有什么？" --> keeper_intro_n7
  keeper_intro_n5["老灯塔看守人: 碰一下灯座它就会亮。掉进雾里也别怕，你会"]
  keeper_intro_n5 --> keeper_intro_n6
  keeper_intro_n6["老灯塔看守人: 跟着萤火鱼走，它们总游在要起跳的地方。"]
  keeper_intro_n7["老灯塔看守人: 潮泥，还有入夜才飞出来的雾蝠。从上面踩它"]
  keeper_intro_n7 --> keeper_intro_n8
  keeper_intro_n8["老灯塔看守人: 去吧。航道尽头的灯塔会为你亮起来。"]
```
