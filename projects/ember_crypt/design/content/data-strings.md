---
id: DATA-STRINGS
type: content
title: 界面字符串表
status: review
owner: Claude
links: [SYS-UI]
refs: [Hades]
---

# 界面字符串表

## 概述

所有界面文字的中英文，规则见 [[SYS-UI]]。带 %d 的是数字占位。对白的英文写在 .dlg 脚本里每句下面的 @en 行。

## 清单

标题与菜单、设置、HUD 与提示、结算、祭坛，共 5 组。

## 数据

```data table=strings key=id
[
 {"id": "title.name", "zh": "余烬地窟", "en": "Ember Crypt"},
 {"id": "title.tagline", "zh": "把最后的余烬送回地底", "en": "Carry the last ember back below"},
 {"id": "menu.start", "zh": "开始游戏", "en": "Start"},
 {"id": "menu.altar", "zh": "余烬祭坛", "en": "Ember Altar"},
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
 {"id": "hud.room", "zh": "第 %d 间", "en": "Room %d"},
 {"id": "toast.too_poor", "zh": "金币不足", "en": "Not enough coins"},
 {"id": "run.won", "zh": "余烬已归位", "en": "The ember is home"},
 {"id": "run.died", "zh": "你倒下了", "en": "You fell"},
 {"id": "run.payout", "zh": "获得 %d 余烬碎片 · 按 E 前往祭坛", "en": "+%d ember shards · E: to the altar"},
 {"id": "altar.title", "zh": "余烬祭坛", "en": "Ember Altar"},
 {"id": "altar.shards", "zh": "碎片 %d", "en": "Shards %d"},
 {"id": "altar.stats", "zh": "第 %d 局 · 通关 %d", "en": "Run %d · Wins %d"},
 {"id": "altar.max", "zh": "满级", "en": "MAX"},
 {"id": "altar.hint", "zh": "数字键 1-4 点亮 · E 开始新一局", "en": "1-4 upgrade · E new run"}
]
```
