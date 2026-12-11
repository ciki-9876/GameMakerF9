---
id: DATA-EVENTS
type: content
title: 事件（塔中叙事）
status: draft
owner: Claude
links: [SYS-MAP, STORY-TOWER, SYS-LANTERN]
refs: [Slay the Spire]
---

# 事件（塔中叙事）

## 概述

地图上的「事」节点从这张表里抽一个本层没见过的事件。事件是塔里讲故事的主要地方：每个事件是一小段见闻（谁来过、塔是怎么烧的、守灯人去了哪），加两三个选项，选项的代价和收益都写在选项上，选完给一句结果。故事线见 [[STORY-TOWER]]。

写法：正文 ≤ 70 字，选项 ≤ 22 字并在括号里写清数值；每个事件至少一个选项和灯火有关（服务「灯火是第二种资源」），至少一个没有血量代价。

## 清单

第一层 6 个：灰里的信、守灯人的铃、卖余烬的人、冷掉的炉膛、镜中的火、迷路的攀塔人。

## 数据

字段：`hp` / `max_hp` / `gold` / `lantern` 是变化量；`card` 是 rare（稀有）、random（随机）或牌的 id；`remove: true` 删掉一张起始牌；金币为负的选项金币不够时不能选。

```data table=events key=id
[
 {"id": "ev_ash_letters", "floor": 1, "title": "灰里的信", "title_en": "Letters in the Ash", "text": "台阶缝里塞着一叠烧了一半的信，都写给同一个人：“灯别灭，我在顶上等你。”最底下那封还没烧到。", "text_en": "A half-burned stack of letters is wedged in the steps, all to the same person: \"Keep the lamp lit, I'll wait at the top.\" The last one is still whole.", "choices": [{"label": "把没烧的那封收好（最大生命 +4）", "label_en": "Keep the unburned letter (max HP +4)", "max_hp": 4, "result": "纸是暖的。你说不清为什么，觉得自己该爬到顶。", "result_en": "The paper is warm. You can't say why, but you feel you should reach the top."}, {"label": "拿信纸引火（灯火 +1）", "label_en": "Use the pages as kindling (lantern +1)", "lantern": 1, "result": "火苗舔过字迹，灯亮了一点。", "result_en": "The flame licks the ink away and the lamp brightens."}]},
 {"id": "ev_keeper_bell", "floor": 1, "title": "守灯人的铃", "title_en": "The Keeper's Bell", "text": "一只铜铃挂在焦黑的梁上。传说守灯人每点亮一层就摇一次。铃舌上还缠着一缕没烧尽的灯芯。", "text_en": "A brass bell hangs from a charred beam. They say the keeper rang it each time a floor was lit. A scrap of wick is still wound round the clapper.", "choices": [{"label": "摇铃（得到一张稀有牌，生命 −6）", "label_en": "Ring it (a rare card, HP −6)", "card": "rare", "hp": -6, "result": "铃声往上传了很远。上面有什么东西醒了，也有什么东西记住了你。", "result_en": "The ring travels far up. Something above wakes, and something remembers you."}, {"label": "解下灯芯（灯火 +2）", "label_en": "Take the wick (lantern +2)", "lantern": 2, "result": "灯芯一接上就着了，比原来那根还亮。", "result_en": "The wick catches at once, brighter than your own."}, {"label": "别碰它", "label_en": "Leave it be", "result": "你绕了过去。铃没有响。", "result_en": "You step around it. The bell stays silent."}]},
 {"id": "ev_ember_peddler", "floor": 1, "title": "卖余烬的人", "title_en": "The Ember Peddler", "text": "一个裹着灰毯的人蹲在楼梯拐角，面前摆着几块还在发红的炭：“塔烧起来那天我就在这儿了。要火，拿钱换。”", "text_en": "A figure wrapped in a grey blanket squats at the landing, a few still-glowing coals before them: \"I was here the day it burned. Want fire? Pay.\"", "choices": [{"label": "买一块炭（金币 −20，灯火 +2）", "label_en": "Buy a coal (gold −20, lantern +2)", "gold": -20, "lantern": 2, "result": "“往上走，火会越来越贵。”他把钱收进毯子里。", "result_en": "\"Fire costs more the higher you go.\" The coins vanish into the blanket."}, {"label": "问他塔是怎么烧的（金币 +10）", "label_en": "Ask how the tower burned (gold +10)", "gold": 10, "result": "“有人在顶上点了一盏不该点的灯。”他塞给你几枚钱，“替我上去看看。”", "result_en": "\"Someone lit a lamp up top that should never be lit.\" He presses coins into your hand. \"Go and see for me.\""}]},
 {"id": "ev_cold_hearth", "floor": 1, "title": "冷掉的炉膛", "title_en": "The Cold Hearth", "text": "一间小屋，炉膛早就冷了，墙上用炭画着几十道横线，像是有人在数日子。最后一道划得特别深。", "text_en": "A small room with a long-cold hearth. Dozens of charcoal tally marks cover the wall, as if someone counted days. The last is cut deep.", "choices": [{"label": "在炉边歇一会（生命 +12）", "label_en": "Rest by the hearth (HP +12)", "hp": 12, "result": "没有火，但这里没有怪物的声音。你睡了一小觉。", "result_en": "There's no fire, but no monsters either. You sleep a little."}, {"label": "刮下墙上的炭（删掉一张起始牌）", "label_en": "Scrape the charcoal (remove a starter card)", "remove": true, "result": "你把炭灰抹在一张旧牌上，那张牌从此不再出现。", "result_en": "You smear the ash across an old card; it never turns up again."}]},
 {"id": "ev_mirror_flame", "floor": 1, "title": "镜中的火", "title_en": "Flame in the Mirror", "text": "一面裂开的镜子里，你的灯比手里的亮得多。镜子里的你在朝你招手。", "text_en": "In a cracked mirror your lamp burns far brighter than the one in your hand. Your reflection beckons.", "choices": [{"label": "把手伸进去（灯火 +3，生命 −10）", "label_en": "Reach in (lantern +3, HP −10)", "lantern": 3, "hp": -10, "result": "镜面割破了手，可你握住了那团火。", "result_en": "The glass cuts your hand, but you close it on the flame."}, {"label": "打碎镜子（金币 +18）", "label_en": "Smash it (gold +18)", "gold": 18, "result": "镜框是铜的，能换几个钱。镜子里的人没再出现。", "result_en": "The frame is copper and worth a few coins. The reflection does not return."}]},
 {"id": "ev_lost_climber", "floor": 1, "title": "迷路的攀塔人", "title_en": "A Lost Climber", "text": "一个年轻人缩在墙角，灯早灭了：“我爬到这儿就看不见路了。你能分我一点火吗？”", "text_en": "A young climber huddles in a corner, lamp long dead: \"I couldn't see the way past here. Can you spare some fire?\"", "choices": [{"label": "分他一点火（灯火 −1，得到一张牌）", "label_en": "Share your flame (lantern −1, a card)", "lantern": -1, "card": "random", "result": "他把一张牌塞给你：“我用不上了。顶上见。”", "result_en": "He presses a card on you. \"I won't need it now. See you at the top.\""}, {"label": "给他指路下楼（金币 +8）", "label_en": "Point him back down (gold +8)", "gold": 8, "result": "他犹豫了一下，往下走了。留下几枚钱。", "result_en": "He hesitates, then heads down, leaving a few coins behind."}]}
]
```
