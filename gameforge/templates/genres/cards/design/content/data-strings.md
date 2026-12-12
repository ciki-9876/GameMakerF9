---
id: DATA-STRINGS
type: content
title: 界面字符串表
status: review
owner: Claude
links: [SYS-UI]
refs: []
---

# 界面字符串表

## 概述

所有界面文字的中英文，规则见 [[SYS-UI]]。带 %d、%s 的是占位。

## 清单

标题与菜单、设置、战斗、牌面说明、奖励、结算。

## 数据

```data table=strings key=id
[
 {"id": "title.name", "zh": "{{TITLE}}", "en": "{{TITLE_EN}}"},
 {"id": "title.tagline", "zh": "{{TAGLINE}}", "en": "{{TAGLINE_EN}}"},
 {"id": "menu.start", "zh": "开始", "en": "Start"},
 {"id": "menu.settings", "zh": "设置", "en": "Settings"},
 {"id": "menu.paused", "zh": "暂停", "en": "Paused"},
 {"id": "menu.resume", "zh": "继续", "en": "Resume"},
 {"id": "menu.to_title", "zh": "回到标题", "en": "Back to Title"},
 {"id": "menu.back", "zh": "返回", "en": "Back"},
 {"id": "menu.hint", "zh": "W/S 选择 · E 确认 · A/D 调整", "en": "W/S select · E confirm · A/D adjust"},
 {"id": "set.music", "zh": "音乐", "en": "Music"},
 {"id": "set.sfx", "zh": "音效", "en": "Sound"},
 {"id": "set.shake", "zh": "屏幕震动", "en": "Screen shake"},
 {"id": "set.fullscreen", "zh": "全屏", "en": "Fullscreen"},
 {"id": "set.language", "zh": "语言", "en": "Language"},
 {"id": "set.on", "zh": "开", "en": "On"},
 {"id": "set.off", "zh": "关", "en": "Off"},
 {"id": "lang.zh", "zh": "中文", "en": "中文"},
 {"id": "lang.en", "zh": "English", "en": "English"},
 {"id": "duel.fight", "zh": "第 %d 战 · %s", "en": "Fight %d · %s"},
 {"id": "duel.burn", "zh": "烧掉 B", "en": "Burn B"},
 {"id": "duel.burn_used", "zh": "这回合已经烧过了", "en": "Already burned this turn"},
 {"id": "duel.dark", "zh": "黑暗：攻击 +3", "en": "Dark: attacks +3"},
 {"id": "duel.lantern_2", "zh": "灯火", "en": "Lantern"},
 {"id": "duel.lantern_1", "zh": "灯暗：只见意图种类", "en": "Dim: intent kinds only"},
 {"id": "duel.lantern_0", "zh": "灯灭：看不见意图", "en": "Dark: intents hidden"},
 {"id": "duel.hint_lantern", "zh": "A/D 选牌 · 空格打出 · B 烧牌换能量（灯会变暗）· E 结束回合", "en": "A/D pick · Space play · B burn for energy (dims the lantern) · E end turn"},
 {"id": "duel.end_turn", "zh": "结束回合", "en": "End turn"},
 {"id": "duel.your_turn", "zh": "你的回合", "en": "Your turn"},
 {"id": "duel.no_energy", "zh": "能量不足", "en": "Not enough energy"},
 {"id": "duel.pick_target", "zh": "选择目标 · A/D 空格", "en": "Pick a target · A/D Space"},
 {"id": "duel.hint", "zh": "A/D 选牌 · 空格打出 · E 结束回合", "en": "A/D pick · Space play · E end turn"},
 {"id": "duel.draw_pile", "zh": "抽 %d", "en": "Draw %d"},
 {"id": "duel.discard_pile", "zh": "弃 %d", "en": "Disc %d"},
 {"id": "duel.reward", "zh": "选一张牌加入牌组", "en": "Add a card to your deck"},
 {"id": "duel.skip", "zh": "跳过（S）", "en": "Skip (S)"},
 {"id": "duel.win", "zh": "胜利！", "en": "Victory!"},
 {"id": "duel.lose", "zh": "倒下了", "en": "Defeated"},
 {"id": "duel.result", "zh": "打到第 %d 战 · 牌组 %d 张", "en": "Reached fight %d · %d cards"},
 {"id": "duel.again", "zh": "按 E 再来一局", "en": "Press E to play again"},
 {"id": "duel.tag_weak", "zh": "弱", "en": "Wk"},
 {"id": "duel.tag_vuln", "zh": "伤", "en": "Vu"},
 {"id": "duel.tag_all", "zh": "全", "en": "All "},
 {"id": "card.dmg", "zh": "造成 %d 点伤害", "en": "Deal %d damage"},
 {"id": "card.dmg_hits", "zh": "造成 %d 点伤害 %d 次", "en": "Deal %d damage %d times"},
 {"id": "card.dmg_all", "zh": "对全体造成 %d 点伤害", "en": "Deal %d damage to all"},
 {"id": "card.block", "zh": "获得 %d 点格挡", "en": "Gain %d block"},
 {"id": "card.draw", "zh": "抽 %d 张牌", "en": "Draw %d"},
 {"id": "card.energy", "zh": "获得 %d 点能量", "en": "Gain %d energy"},
 {"id": "card.heal", "zh": "回复 %d 点生命", "en": "Heal %d"},
 {"id": "card.strength", "zh": "力量 +%d", "en": "+%d Strength"},
 {"id": "card.turn_block", "zh": "每回合开始获得 %d 格挡", "en": "Gain %d block each turn"},
 {"id": "card.weak", "zh": "虚弱 %d 回合", "en": "Weak for %d turns"},
 {"id": "card.vuln", "zh": "易伤 %d 回合", "en": "Vulnerable for %d turns"},
 {"id": "card.exhaust", "zh": "消耗", "en": "Exhaust"},
 {"id": "card.power", "zh": "能力", "en": "Power"},
 {"id": "map.title", "zh": "第 %d 层 · %s", "en": "Floor %d · %s", "ja": "第 %d 層 · %s"},
 {"id": "map.gold", "zh": "%d 金", "en": "%d gold", "ja": "%d 金"},
 {"id": "map.deck", "zh": "牌 %d", "en": "Deck %d", "ja": "デッキ %d"},
 {"id": "map.lantern", "zh": "灯 %d/%d", "en": "Lamp %d/%d", "ja": "灯 %d/%d"},
 {"id": "map.next", "zh": "下一步：%s", "en": "Next: %s", "ja": "次：%s"},
 {"id": "map.hint", "zh": "←→ 选择 · 空格前往", "en": "←→ pick · Space go", "ja": "←→ 選ぶ · Space 進む"},
 {"id": "map.go_on", "zh": "按空格继续", "en": "Press Space", "ja": "Spaceで続ける"},
 {"id": "map.result", "zh": "走了 %d 步 · 牌组 %d 张 · 剩 %d 金", "en": "%d steps · %d cards · %d gold left", "ja": "%d 歩 · デッキ %d 枚 · 残り %d 金"},
 {"id": "map.k_fight", "zh": "战斗", "en": "Fight", "ja": "戦闘"},
 {"id": "map.k_elite", "zh": "精英", "en": "Elite", "ja": "強敵"},
 {"id": "map.k_campfire", "zh": "篝火", "en": "Campfire", "ja": "焚き火"},
 {"id": "map.k_shop", "zh": "商店", "en": "Shop", "ja": "店"},
 {"id": "map.k_event", "zh": "事件", "en": "Event", "ja": "出来事"},
 {"id": "map.k_boss", "zh": "首领", "en": "Boss", "ja": "首領"},
 {"id": "map.g_fight", "zh": "战", "en": "F", "ja": "戦"},
 {"id": "map.g_elite", "zh": "精", "en": "E", "ja": "強"},
 {"id": "map.g_campfire", "zh": "火", "en": "C", "ja": "火"},
 {"id": "map.g_shop", "zh": "商", "en": "$", "ja": "店"},
 {"id": "map.g_event", "zh": "事", "en": "?", "ja": "事"},
 {"id": "map.g_boss", "zh": "首", "en": "B", "ja": "首"},
 {"id": "campfire.title", "zh": "篝火", "en": "Campfire", "ja": "焚き火"},
 {"id": "campfire.lantern", "zh": "添灯油：灯 %d → %d", "en": "Add oil: lamp %d → %d", "ja": "油を足す：灯 %d → %d"},
 {"id": "campfire.heal", "zh": "休息：回复 %d 生命", "en": "Rest: heal %d", "ja": "休む：%d 回復"},
 {"id": "campfire.did_lantern", "zh": "灯火 %d → %d", "en": "Lamp %d → %d", "ja": "灯 %d → %d"},
 {"id": "campfire.did_heal", "zh": "回复了 %d 生命", "en": "Healed %d", "ja": "%d 回復した"},
 {"id": "shop.title", "zh": "商店", "en": "Shop", "ja": "店"},
 {"id": "shop.remove", "zh": "删一张牌 %d 金", "en": "Remove a card %d g", "ja": "カード削除 %d 金"},
 {"id": "shop.leave", "zh": "离开（S）", "en": "Leave (S)", "ja": "出る（S）"},
 {"id": "shop.poor", "zh": "金币不够", "en": "Not enough gold", "ja": "お金が足りない"},
 {"id": "shop.sold", "zh": "已售", "en": "Sold", "ja": "売切"},
 {"id": "shop.pick_remove", "zh": "选一张牌删掉（%d 金）· Esc 返回", "en": "Pick a card to remove (%d g) · Esc back", "ja": "削除するカード（%d 金）· Esc 戻る"}
]
```
