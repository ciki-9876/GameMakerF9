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

标题与菜单、设置、语言、起始场景提示；跑图提示、距离显示和结算（[[SYS-CART]]）。

## 数据

```data table=strings key=id
[
 {"id": "title.name", "zh": "磁石小矿车", "en": "Magnet Cart"},
 {"id": "title.tagline", "zh": "按住空格，吸上顶轨，跨过断口", "en": "Hold Space to cling to the top rail"},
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
 {"id": "start.hint", "zh": "WASD 移动 · Esc 回到标题", "en": "WASD to move · Esc for title"},
 {"id": "run.hint", "zh": "按住空格：吸上顶轨  松开：落回下轨", "en": "Hold Space: cling to top rail  Release: drop"},
 {"id": "hud.dist", "zh": "%d 米", "en": "%d m"},
 {"id": "hud.best", "zh": "最佳 %d 分", "en": "Best %d"},
 {"id": "hud.score", "zh": "%d 分", "en": "%d pts"},
 {"id": "over.title", "zh": "掉进矿坑了！", "en": "Into the pit!"},
 {"id": "over.score", "zh": "得分：%d", "en": "Score: %d"},
 {"id": "over.dist", "zh": "距离 %d 米", "en": "Distance %d m"},
 {"id": "over.ores", "zh": "矿石 %d 块 · 宝石 %d 颗", "en": "Ore %d · Gems %d"},
 {"id": "over.new", "zh": "新纪录！", "en": "New record!"},
 {"id": "over.retry", "zh": "空格 再来一趟 · Esc 回到标题", "en": "Space: ride again · Esc: title"}
]
```
