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

标题与菜单、设置、语言、操作提示、驾驶界面（速度、油量、物资、距离）和提示条。

## 数据

```data table=strings key=id
[
 {"id": "title.name", "zh": "{{TITLE}}", "en": "{{TITLE_EN}}"},
 {"id": "title.tagline", "zh": "{{TAGLINE}}", "en": "{{TAGLINE_EN}}"},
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
 {"id": "start.hint", "zh": "W/S 油门刹车 · A/D 转向 · 空格 手刹 · E 停稳后搜刮 · V 视角 · P 自动驾驶 · R 回到路上", "en": "W/S throttle/brake · A/D steer · Space handbrake · E scavenge when stopped · V camera · P autopilot · R back to road"},
 {"id": "hud.kmh", "zh": "公里/时", "en": "KM/H"},
 {"id": "hud.fuel", "zh": "燃油", "en": "Fuel"},
 {"id": "hud.loot", "zh": "物资 %d", "en": "Loot %d"},
 {"id": "hud.dist", "zh": "距营地 %d 米", "en": "Camp %d m"},
 {"id": "toast.fuel", "zh": "+ 燃油 %s", "en": "+ Fuel %s"},
 {"id": "toast.arrived", "zh": "到达营地 · 今晚安全了", "en": "Camp reached · safe tonight"},
 {"id": "toast.empty", "zh": "油用完了", "en": "Out of fuel"},
 {"id": "fx.label", "zh": "画面效果", "en": "Effects"}
]
```
