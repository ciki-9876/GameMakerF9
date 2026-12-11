---
id: STORY-TOWER
type: narrative
title: 塔中叙事
status: draft
owner: Claude
links: [VISION, SYS-MAP, DATA-EVENTS, LVL-FLOOR1]
refs: [Slay the Spire, Darkest Dungeon, Hades]
---

# 塔中叙事

## 概述

故事不靠过场讲，靠玩家一路捡到的东西讲：每层开头一段楼层引子，篝火旁一句见闻，事件里一段遭遇，首领前一句点题。三层合起来回答一个问题：**塔为什么会烧，守灯人去了哪？** 玩家一局只看到其中几块，多玩几局才拼得完整（对标 Hades 的「每次死亡都多知道一点」，但我们不做对话树，只做碎片）。

## 主线

- 守灯人负责每晚把塔一层层点亮。某天有人在塔顶点了一盏「不该点的灯」，火顺着楼梯往下烧，塔成了现在的烬塔。
- 守灯人提着灯往上走，再没下来。塔里到处是他留下的痕迹：字条、铃、刻在墙上的日子。
- 玩家是又一个攀塔的人。灯火既是战斗资源，也是故事里「替守灯人把塔重新点亮」的象征——篝火添油不只是数值选择，也是把这一层重新点亮。

## 角色

| 角色 | 想要 | 害怕 | 和玩家的关系 | 变化 |
| --- | --- | --- | --- | --- |
| 守灯人（只出现在痕迹里） | 把塔顶那盏灯熄掉 | 灯灭了塔就塌 | 玩家在走他走过的路 | 第三层揭晓：他成了塔顶的火 |
| 卖余烬的人 | 有人替他上去看看 | 再爬一次 | 交易，也给情报 | 二层再遇见时他已经开始往上爬 |
| 迷路的攀塔人 | 活着出去 | 黑暗 | 镜像：没有灯的玩家 | 玩家分火给他，三层能在顶上见到他 |

## 节拍

| 层 | 引子讲什么 | 事件透露什么 | 首领点什么题 |
| --- | --- | --- | --- |
| 一层 焦土层 | 塔烧过，有人往上也有人往下 | 守灯人往上走了；有人在顶上点了灯 | 首领身上是守灯人画像里的锁链 |
| 二层（D2 再写） | 越往上越亮，也越热 | 守灯人和点灯的人认识 | — |
| 三层（D2 再写） | 塔顶的光 | 那盏灯点着的是什么 | 守灯人自己 |

## 文本预算

每层：引子 1 段 ≤ 80 字；篝火句 3 条 ≤ 40 字；事件 6 个（正文 ≤ 70 字）；首领句 1 条。全部走数据表，能翻译（`_en` 字段），网页里由地图、篝火、事件三个画面显示。

## 数据

```data table=floors key=id
[
 {"id": "floor1", "n": 1, "title": "焦土层", "title_en": "The Scorched Floor", "intro": "塔的底层烧得最透。墙上全是手印，有的往上，有的往下。你的灯是这一层唯一的光——走哪条路，打不打精英，在哪儿添油，都由你选。", "intro_en": "The ground floor burned the deepest. Handprints cover the walls, some climbing, some fleeing. Your lamp is the only light here — which path, which fights, where to refill: your call.", "campfire": ["火堆旁有人留了半截蜡烛，压着一张字条：“守灯人往上走了。”", "灰烬里还有余温。不知道上一个在这儿歇脚的人，后来爬到了哪一层。", "你把灯凑近火堆。灯芯噼啪响了一声，像是认得这团火。"], "campfire_en": ["Someone left half a candle by the fire, pinning a note: \"The keeper went up.\"", "The ashes are still warm. Whoever rested here last — how far did they climb?", "You hold the lamp to the fire. The wick crackles, as if it knows this flame."], "boss_line": "蛮兵首领守着通往二层的门。它身上缠的锁链，和守灯人画像里的一模一样。", "boss_line_en": "The Brute Chief guards the stair to the second floor. The chains on it match the ones in the keeper's portrait."}
]
```
