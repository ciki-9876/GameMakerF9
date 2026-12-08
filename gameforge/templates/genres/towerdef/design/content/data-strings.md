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

标题与菜单、设置、战斗顶栏与提示、结算。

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
 {"id": "td.map", "zh": "第 %d 张图 · %s", "en": "Map %d · %s"},
 {"id": "td.wave", "zh": "波 %d/%d", "en": "Wave %d/%d"},
 {"id": "td.wave_in", "zh": "第 %d 波（共 %d）", "en": "Wave %d of %d"},
 {"id": "td.wave_bonus", "zh": "清波奖励 +%d", "en": "Wave bonus +%d"},
 {"id": "td.call_bonus", "zh": "提前 +%d", "en": "Early +%d"},
 {"id": "td.no_gold", "zh": "金币不够", "en": "Not enough gold"},
 {"id": "td.upgrade", "zh": "%d 级 · 空格升级 %d", "en": "Lv %d · Space upgrade %d"},
 {"id": "td.max", "zh": "%d 级（满级）", "en": "Lv %d (max)"},
 {"id": "td.sell", "zh": "X 出售 %d", "en": "X sell %d"},
 {"id": "td.hint", "zh": "1/2/3 选塔 · 空格建造 · N 叫下一波", "en": "1/2/3 pick · Space build · N next wave"},
 {"id": "td.win", "zh": "守住了！", "en": "Defended!"},
 {"id": "td.all_clear", "zh": "全部地图守住了！", "en": "Every map defended!"},
 {"id": "td.lose", "zh": "水晶碎了", "en": "The crystal fell"},
 {"id": "td.result", "zh": "剩余生命 %d · 击败 %d · 建塔 %d", "en": "Lives %d · Kills %d · Towers %d"},
 {"id": "td.next", "zh": "按 E 去下一张图", "en": "Press E for the next map"},
 {"id": "td.retry", "zh": "按 E 再来一次", "en": "Press E to retry"},
 {"id": "td.to_title", "zh": "按 E 回到标题", "en": "Press E for the title"}
]
```
