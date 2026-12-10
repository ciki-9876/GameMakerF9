---
id: DATA-STRINGS
type: content
title: 界面字符串表
status: review
owner: Claude
links: [SYS-UI]
refs: [Celeste]
---

# 界面字符串表

## 概述

所有界面文字的中英文，规则见 [[SYS-UI]]。带 %d、%s 的是占位。对白的英文写在 .dlg 脚本里每句下面的 @en 行。menu.altar 是共用标题菜单里的条目，本作没有祭坛，不会显示。

## 清单

标题与菜单、设置、过关与结算、提示，共 4 组。

## 数据

```data table=strings key=id
[
 {"id": "title.name", "zh": "雾港灯塔", "en": "Fog Harbor"},
 {"id": "title.tagline", "zh": "雾气笼罩的港口，点亮走失的萤火鱼", "en": "A fogbound harbor, guiding lost firefly-fish home"},
 {"id": "menu.start", "zh": "开始游戏", "en": "Start"},
 {"id": "menu.altar", "zh": "灯塔", "en": "Lighthouse"},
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
 {"id": "level.clear", "zh": "点亮了！", "en": "Lit!"},
 {"id": "run.fireflies", "zh": "萤火鱼 %d/%d", "en": "Firefly-fish %d/%d"},
 {"id": "run.deaths", "zh": "倒下 %d 次", "en": "Falls %d"},
 {"id": "run.time", "zh": "用时 %s", "en": "Time %s"},
 {"id": "run.won", "zh": "航道亮了", "en": "The fairway is lit"},
 {"id": "run.press_e", "zh": "按 E 回到标题", "en": "E: back to title"},
 {"id": "toast.checkpoint", "zh": "航标灯已点亮", "en": "Beacon lit"}
]
```
