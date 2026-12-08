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

标题与菜单、设置、语言、操作提示、局内 HUD（分数、计时、连割，见 [[SYS-WEEDS]]）、结算画面。

## 数据

```data table=strings key=id
[
 {"id": "title.name", "zh": "回旋镖", "en": "Boomerang Garden"},
 {"id": "title.tagline", "zh": "丢出回旋镖，六十秒割遍花园", "en": "Throw, catch, mow the garden in 60 seconds"},
 {"id": "menu.start", "zh": "开始游戏", "en": "Start"},
 {"id": "menu.altar", "zh": "祭坛", "en": "Altar"},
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
 {"id": "set.fullscreen", "zh": "全屏", "en": "Fullscreen"},
 {"id": "set.language", "zh": "语言", "en": "Language"},
 {"id": "set.on", "zh": "开", "en": "On"},
 {"id": "set.off", "zh": "关", "en": "Off"},
 {"id": "lang.zh", "zh": "中文", "en": "中文"},
 {"id": "lang.en", "zh": "English", "en": "English"},
 {"id": "start.hint", "zh": "WASD 移动 · J/空格 丢回旋镖 · Esc 暂停", "en": "WASD move · J/Space throw · Esc pause"},
 {"id": "hud.score", "zh": "分数 %d", "en": "Score %d"},
 {"id": "hud.time", "zh": "%d 秒", "en": "%ds"},
 {"id": "hud.best", "zh": "最佳 %d", "en": "Best %d"},
 {"id": "hud.combo", "zh": "%d 连割！", "en": "%d-cut combo!"},
 {"id": "end.title", "zh": "时间到！", "en": "Time's up!"},
 {"id": "end.score", "zh": "得分 %d", "en": "Score %d"},
 {"id": "end.cut", "zh": "割草 %d 丛 · 最高连割 %d", "en": "%d tufts cut · best combo %d"},
 {"id": "end.best", "zh": "最佳纪录 %d", "en": "Best %d"},
 {"id": "end.new_best", "zh": "新纪录！", "en": "New record!"},
 {"id": "end.hint", "zh": "J/空格 再来一局 · Esc 回到标题", "en": "J/Space play again · Esc title"}
]
```
