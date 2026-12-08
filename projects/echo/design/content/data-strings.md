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

标题与菜单、设置、语言、起始场景提示。

## 数据

```data table=strings key=id
[
 {"id": "title.name", "zh": "回声", "en": "Echo"},
 {"id": "title.tagline", "zh": "在黑暗里，用声音看见", "en": "In the dark, see with sound"},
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
 {"id": "play.hint", "zh": "WASD 飞行 · 空格 发声（按住再松开=长声波）· Esc 标题", "en": "WASD fly · Space ping (hold for long ping) · Esc title"},
 {"id": "hud.pings", "zh": "声波 %d", "en": "Pings %d"},
 {"id": "hud.cave", "zh": "第 %d 洞 · %s", "en": "Cave %d · %s"},
 {"id": "result.title", "zh": "走出洞穴", "en": "Out of the Cave"},
 {"id": "result.time", "zh": "用时 %s", "en": "Time %s"},
 {"id": "result.pings", "zh": "声波 %d 次", "en": "Pings %d"},
 {"id": "result.wakes", "zh": "惊醒 %d 次", "en": "Woken %d"},
 {"id": "result.wings", "zh": "静默之翼", "en": "Silent Wings"},
 {"id": "result.next", "zh": "E 下一个洞穴 · Esc 回到标题", "en": "E next cave · Esc title"},
 {"id": "result.last", "zh": "你找到了回家的路 · E 回到标题", "en": "You found the way home · E title"}
]
```
