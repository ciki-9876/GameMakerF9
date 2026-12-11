"""Localisation workflow (loc_export / loc_import / loc_check) and launch tools (store_kit / release_check).

  ~/PixelWorkbench/.venv/bin/python -m unittest discover -s gameforge/tests -v

Throwaway projects under projects/ are deleted afterwards. No network, no browser, no Godot.
"""
import csv
import json
import shutil
import sys
import unittest
import uuid
from pathlib import Path

import numpy as np
from PIL import Image

GF = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GF))

from forge import tools  # noqa: E402

tools.load_all()
from forge import launch as L, loc  # noqa: E402
from forge.core import WORKSHOP  # noqa: E402


def call(name, **a):
    return tools.call(name, a)


STRINGS = """---
id: DATA-STRINGS
type: content
title: 字符串
status: draft
links: []
---

# 字符串

## 概述

x

## 清单

x

## 数据

```data table=strings key=id
[
 {"id": "menu.start", "zh": "开始", "en": "Start"},
 {"id": "set.music", "zh": "音乐", "en": "Music"},
 {"id": "set.sfx", "zh": "音效", "en": "Sound"},
 {"id": "set.shake", "zh": "屏幕震动", "en": "Screen shake"},
 {"id": "duel.fight", "zh": "第 %d 战 · %s", "en": "Fight %d · %s"},
 {"id": "lang.zh", "zh": "中文", "en": "中文"},
 {"id": "lang.en", "zh": "English", "en": "English"}
]
```
"""

CARDS = """---
id: DATA-CARDS
type: content
title: 牌
status: draft
links: []
---

# 牌

## 概述

x

## 清单

x

## 数据

```data table=cards key=id
[
  {"id": "strike", "name": "斩击", "name_en": "Strike", "cost": 1},
  {"id": "guard", "name": "格挡", "name_en": "Guard", "cost": 1}
]
```
"""

DLG = """=== keeper
守灯人: 你来了。
@en Keeper: You came.
-> 我来了。 [set met=true]
@en I did.
    <<end>>
"""

VISION = """---
id: VISION
type: vision
title: 愿景
status: draft
links: []
---

# 愿景

## 一句话

《试炉》：提着灯爬塔，烧牌换力量。

## 目标玩家

喜欢回合制的玩家。

## 体验支柱

1. **看得见的威胁**：敌人头顶写着下一步（[[SYS-DUEL]]）。
2. **牌组像自己**：每战三选一。

## 对标游戏

x

## 范围

三层塔，约 65 张牌。里程碑见 [[SCOPE]]。
"""


class Temp(unittest.TestCase):
    def setUp(self):
        self.p = f"_test_launch_{uuid.uuid4().hex[:6]}"
        self.root = WORKSHOP / "projects" / self.p
        (self.root / "design" / "content").mkdir(parents=True)
        (self.root / "design" / "content" / "data-strings.md").write_text(STRINGS)
        (self.root / "design" / "content" / "data-cards.md").write_text(CARDS)
        d = self.root / "design" / "narrative" / "dialogue"
        d.mkdir(parents=True)
        (d / "keeper.dlg").write_text(DLG)
        (self.root / "project.json").write_text(json.dumps({"name": self.p, "title": "试炉", "title_en": "Trial",
                                                            "platform": "web", "genre": "cards"}))

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)


class Loc(Temp):
    def test_export_import_check_roundtrip(self):
        r = call("loc_export", project=self.p, lang="ja")
        self.assertEqual(r["kinds"], {"strings": 8, "field": 2, "dlg": 2})      # 7 keys + lang.ja, 2 names, line + choice
        rows = list(csv.DictReader(open(r["file"])))
        ids = {x["id"] for x in rows}
        self.assertTrue({"strings:menu.start", "strings:lang.ja", "cards:strike:name", "dlg:keeper:1", "dlg:keeper:2"} <= ids)
        self.assertEqual(next(x for x in rows if x["id"] == "dlg:keeper:2")["source"], "我来了。")   # condition stripped
        ja = {"strings:menu.start": "開始", "strings:set.music": "音楽", "strings:set.sfx": "効果音",
              "strings:set.shake": "画面の揺れ", "strings:duel.fight": "第 %d 戦 · %s", "strings:lang.zh": "中文",
              "strings:lang.en": "English", "strings:lang.ja": "日本語", "cards:strike:name": "斬撃",
              "cards:guard:name": "防御", "dlg:keeper:1": "灯守り: 来たか。", "dlg:keeper:2": "来た。"}
        for x in rows:
            x["target"] = ja[x["id"]]
        with open(r["file"], "w", newline="") as fh:
            w = csv.DictWriter(fh, loc.COLS)
            w.writeheader()
            w.writerows({k: x[k] for k in loc.COLS} for x in rows)
        imp = call("loc_import", project=self.p, lang="ja")
        self.assertEqual(imp["written"], 12)
        cards = (self.root / "design" / "content" / "data-cards.md").read_text()
        self.assertIn('"name_en": "Strike", "name_ja": "斬撃", "cost": 1', cards)   # placed next to its en twin
        strings = (self.root / "design" / "content" / "data-strings.md").read_text()
        self.assertIn('{"id": "lang.ja", "zh": "日本語", "en": "日本語", "ja": "日本語"}', strings)
        self.assertIn('"en": "Start", "ja": "開始"', strings)
        dlg = (self.root / "design" / "narrative" / "dialogue" / "keeper.dlg").read_text().splitlines()
        self.assertEqual(dlg[2:4], ["@en Keeper: You came.", "@ja 灯守り: 来たか。"])
        self.assertEqual(dlg[5:7], ["@en I did.", "@ja 来た。"])
        from forge.story import compile_text
        g = compile_text("\n".join(dlg))["keeper"]
        self.assertTrue(any(n.get("text_ja") == "来たか。" for n in g["nodes"].values()))
        chk = call("loc_check", project=self.p)
        self.assertTrue(chk["check"]["passed"], chk["check_text"])
        self.assertEqual(set(chk["langs"]), {"zh", "en", "ja"})
        # re-import replaces instead of duplicating
        call("loc_import", project=self.p, lang="ja", rows=[{"id": "dlg:keeper:1", "target": "灯守り: よく来た。"}])
        dlg2 = (self.root / "design" / "narrative" / "dialogue" / "keeper.dlg").read_text()
        self.assertEqual(dlg2.count("@ja"), 2)
        self.assertIn("@ja 灯守り: よく来た。", dlg2)

    def test_check_catches_missing_placeholders_and_glyphs(self):
        call("loc_import", project=self.p, lang="hi", rows=[
            {"id": "strings:menu.start", "target": "शुरू"},             # Devanagari: not in the pixel font
            {"id": "strings:duel.fight", "target": "लड़ाई %d"}])       # dropped %s
        chk = call("loc_check", project=self.p, langs=["hi"])
        h = chk["langs"]["hi"]
        self.assertFalse(chk["check"]["passed"])
        self.assertIn("strings:set.music", h["missing"])
        self.assertTrue(h["placeholders"] and "duel.fight" in h["placeholders"][0])
        self.assertIn("श", h["missing_glyphs"])

    def test_glyphs_and_width_with_shipped_font(self):
        f = loc.shipped_font()
        self.assertIsNotNone(f)
        self.assertEqual(loc.missing_glyphs("开始 Start 日本語 スキップ", f), [])
        self.assertEqual(loc.missing_glyphs("😀", f), ["😀"])
        self.assertGreater(loc.width("ターン終了", f), loc.width("结束", f))


def _shot(path, scale=2):
    rng = np.random.default_rng(1)
    a = rng.integers(0, 255, (180, 320, 3), dtype=np.uint8)
    Image.fromarray(a).resize((320 * scale, 180 * scale), Image.NEAREST).save(path)


class Store(Temp):
    def test_store_kit_sizes_pixel_exact_and_copy(self):
        (self.root / "design" / "vision").mkdir()
        (self.root / "design" / "vision" / "vision.md").write_text(VISION)
        shots = self.root / "review" / "shots"
        shots.mkdir(parents=True)
        for i in range(5):
            _shot(shots / f"s{i}.png")
        r = call("store_kit", project=self.p)
        self.assertTrue(r["check"]["passed"], r["check_text"])
        for name, (w, h) in L.STEAM.items():
            self.assertEqual(Image.open(r["images"][f"steam_{name}"]["file"]).size, (w, h))
        self.assertEqual(Image.open(r["images"]["itch_cover"]["file"]).size, (630, 500))
        hero = np.asarray(Image.open(r["images"]["steam_library_hero"]["file"]))
        small, k0 = L.native(Image.open(shots / "s0.png"))
        self.assertEqual(k0, 2)
        expect, k = L.cover(small, (3840, 1240))
        self.assertEqual(k, 12)                                      # whole-number enlargement only
        self.assertTrue(np.array_equal(hero, np.asarray(expect)))    # hero has no title: exactly the enlarged frame
        cols = set(map(tuple, np.asarray(small).reshape(-1, 3)))
        self.assertTrue(set(map(tuple, hero[::7, ::7].reshape(-1, 3))) <= cols)   # no blended colours
        page = Path(r["page"]).read_text()
        self.assertIn("提着灯爬塔，烧牌换力量。", page)
        self.assertIn("**看得见的威胁**：敌人头顶写着下一步。", page)          # doc links stripped
        self.assertNotIn("[[", page)
        self.assertEqual(len(r["screenshots"]), 10)
        self.assertEqual(Image.open(r["screenshots"][-1]).size, (1920, 1080))

    def test_cover_and_native(self):
        img = Image.new("RGB", (320, 180))
        out, k = L.cover(img, (462, 174))
        self.assertEqual((out.size, k), ((462, 174), 2))
        smooth = Image.fromarray(np.random.default_rng(2).integers(0, 255, (90, 160, 3), dtype=np.uint8)) \
            .resize((640, 360), Image.BILINEAR)
        self.assertEqual(L.native(smooth)[1], 1)


class Release(Temp):
    def test_release_check_finds_gaps_and_scaffold_fills_docs(self):
        r = call("release_check", project=self.p)
        names = {i["check"]: i["ok"] for i in r["check"]["items"]}
        self.assertFalse(r["passed"])
        self.assertFalse(names["QA 全部通过"])
        self.assertFalse(names["版本号（project.json 的 version，形如 0.1.0）"])
        self.assertTrue(names["基本设置：音乐、音效、屏幕震动可调"])
        self.assertIn("版本号（project.json 的 version，形如 0.1.0）", r["fixes"])
        self.assertTrue((self.root / "review" / "RELEASE_CHECK.md").exists())
        # a web build that phones home and a save without a version are caught
        g = self.root / "web" / "game"
        g.mkdir(parents=True)
        (g / "boot.js").write_text('Save.set("stars", 3); fetch("https://stats.example.com/hit");')
        r = call("release_check", project=self.p, scaffold=True)
        names = {i["check"]: i for i in r["check"]["items"]}
        self.assertFalse(names["网页版不连外部网址（没有统计/追踪脚本）"]["ok"])
        self.assertIn("stats.example.com", names["网页版不连外部网址（没有统计/追踪脚本）"]["detail"])
        self.assertFalse(names["存档带版本号（改了存档格式也能读旧档或清楚地重置）"]["ok"])
        self.assertTrue(names["版本号（project.json 的 version，形如 0.1.0）"]["ok"])
        self.assertTrue(names["玩家可读的更新说明写到当前版本"]["ok"])
        self.assertTrue(names["致谢与授权清单（CREDITS.md）列出字体和第三方资源"]["ok"])
        self.assertEqual(json.loads((self.root / "project.json").read_text())["version"], "0.1.0")


if __name__ == "__main__":
    unittest.main()
