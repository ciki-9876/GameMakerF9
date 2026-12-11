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

标题与菜单、设置、语言、操作提示、对战界面（阵营、英雄、画面开关）。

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
 {"id": "start.hint", "zh": "左键/右键点地面移动 · 靠近敌人自动攻击 · Q 技能 · 方向键/鼠标到屏幕边缘平移镜头 · 空格 回到英雄 · 滚轮缩放", "en": "Click the ground to move · attacks nearby enemies · Q skill · arrows or screen edge to pan · Space back to hero · wheel to zoom"},
 {"id": "hud.team_a", "zh": "晨曦", "en": "Dawn"},
 {"id": "hud.team_b", "zh": "暮影", "en": "Dusk"},
 {"id": "hud.hero", "zh": "守林人 · 等级 %d · 金币 %d", "en": "Warden · LV %d · Gold %d"},
 {"id": "fx.bloom", "zh": "泛光", "en": "Bloom"},
 {"id": "fx.reflection", "zh": "河面反射", "en": "River reflection"},
 {"id": "fx.fog", "zh": "战争迷雾", "en": "Fog of war"},
 {"id": "fx.trees", "zh": "球面法线树冠", "en": "Sphere-normal canopies"}
]
```
