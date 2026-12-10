---
id: DATA-STRINGS
type: content
title: 界面字符串表
status: review
owner: 工匠
links: [SYS-UI]
refs: []
---

# 界面字符串表

## 概述

所有界面文字的中英文，规则见 [[SYS-UI]]。带 %d、%s 的是占位。menu.altar 是共用标题菜单里的条目，本作没有祭坛，不会显示。

## 清单

标题与菜单、设置、语言、起始场景提示、HUD、心事清单、交互提示与结局。

## 数据

```data table=strings key=id
[
 {"id": "title.name", "zh": "褪色小镇", "en": "Fading Town"},
 {"id": "title.tagline", "zh": "在忘记之前，把一些事做完", "en": "Finish a few things before you forget"},
 {"id": "menu.start", "zh": "开始游戏", "en": "Start"},
 {"id": "menu.altar", "zh": "祭坛", "en": "Altar"},
 {"id": "menu.album", "zh": "留声册", "en": "Keepsake album"},
 {"id": "menu.settings", "zh": "设置", "en": "Settings"},
 {"id": "menu.quit", "zh": "退出", "en": "Quit"},
 {"id": "menu.paused", "zh": "暂停", "en": "Paused"},
 {"id": "menu.resume", "zh": "继续", "en": "Resume"},
 {"id": "menu.to_title", "zh": "回到标题", "en": "Back to Title"},
 {"id": "menu.back", "zh": "返回", "en": "Back"},
 {"id": "menu.hint", "zh": "W/S 选择 · E 确认 · A/D 调整", "en": "W/S select · E confirm · A/D adjust"},
 {"id": "set.music", "zh": "音乐", "en": "Music"},
 {"id": "set.sfx", "zh": "音效", "en": "Sound"},
 {"id": "set.shake", "zh": "屏幕震动", "en": "Screen shake"},
 {"id": "set.hold", "zh": "按住想起", "en": "Hold to remember"},
 {"id": "set.fullscreen", "zh": "全屏", "en": "Fullscreen"},
 {"id": "set.language", "zh": "语言", "en": "Language"},
 {"id": "set.on", "zh": "开", "en": "On"},
 {"id": "set.off", "zh": "关", "en": "Off"},
 {"id": "lang.zh", "zh": "中文", "en": "中文"},
 {"id": "lang.en", "zh": "English", "en": "English"},
 {"id": "start.hint", "zh": "WASD 移动 · E 想起 · Tab 心事 · Esc 返回", "en": "WASD move · E remember · Tab wishes · Esc title"},
 {"id": "hud.clarity", "zh": "余晖", "en": "Afterglow"},
 {"id": "hud.clarity_value", "zh": "%d 点", "en": "%d left"},
 {"id": "hud.diary", "zh": "心事", "en": "Wishes"},
 {"id": "hud.diary_hint", "zh": "Tab 打开", "en": "Tab"},
 {"id": "prompt.remember", "zh": "按住 E 想起", "en": "Hold E to remember"},
 {"id": "prompt.cost", "zh": "消耗 %d 余晖", "en": "Costs %d afterglow"},
 {"id": "prompt.short", "zh": "还差 %d 点余晖", "en": "Needs %d more afterglow"},
 {"id": "prompt.locked", "zh": "想不起来了", "en": "Can't remember"},
 {"id": "prompt.bell", "zh": "敲钟，结束这一天", "en": "Ring the bell, end the day"},
 {"id": "prompt.flavor", "zh": "留住这点微光", "en": "Keep this glimmer"},
 {"id": "wish.bread", "zh": "再尝一口面包店的面包", "en": "One last taste of the bakery's bread"},
 {"id": "wish.umbrella", "zh": "把伞还给邮差", "en": "Return the umbrella to the postman"},
 {"id": "wish.flowers", "zh": "给窗台的花浇水", "en": "Water the flowers on the sill"},
 {"id": "wish.letter", "zh": "替邻居念完那封信", "en": "Finish reading the letter aloud"},
 {"id": "wish.goodbye", "zh": "对巷口的她说一声再见", "en": "Say goodbye to her at the alley"},
 {"id": "wish.cost", "zh": "%d 点", "en": "%d"},
 {"id": "wish.locked_mark", "zh": "想不起来了", "en": "Can't remember"},
 {"id": "wish.kept", "zh": "留住了", "en": "Kept"},
 {"id": "wish.lost", "zh": "放下了", "en": "Let go"},
 {"id": "ending.title", "zh": "这一天结束了", "en": "The day ends"},
 {"id": "ending.kept", "zh": "留住", "en": "Kept"},
 {"id": "ending.lost", "zh": "放下", "en": "Let go"},
 {"id": "ending.most", "zh": "你把它们都带在了身上。", "en": "You carried them all with you."},
 {"id": "ending.half", "zh": "有些留下了，有些没有。这样也好。", "en": "Some stayed. Some didn't. That's all right."},
 {"id": "ending.few", "zh": "几乎都忘了。可小镇还记得你。", "en": "You forgot almost everything. The town still remembers you."},
 {"id": "ending.goodbye", "zh": "她说：路上小心。", "en": "She said: take care on the way."},
 {"id": "ending.replay", "zh": "再走一次", "en": "Walk again"},
 {"id": "ending.album_line", "zh": "%s ×%d", "en": "%s ×%d"}
]
```
