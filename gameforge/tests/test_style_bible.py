"""Style bible (C1): the 烬塔 bible passes its own assets; planted off-palette, wrong-proportion, hero-coloured and
unclassified assets are caught; the 3D branch counts triangles; QA refreshes the report; init / board / prompt."""
import json
import shutil
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "gameforge"))
from forge import art_style as ART, style_bible as SB, tools  # noqa: E402

SRC = ROOT / "projects" / "ember_spire"
TMP = "zz_bible_tmp"


def fails(r):
    return [i for i in r["check"]["items"] if not i["ok"]]


class Bible(unittest.TestCase):
    def setUp(self):
        self.root = ROOT / "projects" / TMP
        shutil.rmtree(self.root, ignore_errors=True)
        self.root.mkdir(parents=True)
        shutil.copy(SRC / "project.json", self.root)
        shutil.copytree(SRC / "design", self.root / "design")
        for a in ("hero", "slime", "bat", "brute", "fx_flame"):
            shutil.copytree(SRC / "assets" / a, self.root / "assets" / a)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def plant(self, name, src, fn):
        """Copy asset src as name, renaming its files, and transform its sheet with fn(rgba array) -> image."""
        d = self.root / "assets" / name
        d.mkdir()
        meta = json.loads((self.root / "assets" / src / f"{src}.json").read_text())
        meta["name"] = name
        (d / f"{name}.json").write_text(json.dumps(meta))
        im = Image.open(self.root / "assets" / src / f"{src}.png").convert("RGBA")
        fn(np.array(im), meta).save(d / f"{name}.png")
        return d

    def add_enemy(self, sprite):
        f = self.root / "design" / "content" / "data-enemies.md"
        t = f.read_text()
        row = json.dumps({"id": sprite, "name": sprite, "sprite": sprite, "hp": 10, "speed": 0, "ai": "pattern", "pattern": [{"atk": 1}]})
        f.write_text(t.replace('\n]\n```', ',\n ' + row + '\n]\n```', 1))

    def test_ember_spire_bible_passes_its_assets(self):
        r = SB.check(TMP)
        self.assertTrue(r["passed"], r["check_text"])
        cls = {a["asset"]: a["class"] for a in r["assets"]}
        self.assertEqual(cls, {"hero": "hero", "slime": "enemy", "bat": "enemy", "brute": "boss", "fx_flame": "fx"})
        self.assertEqual(r["hero_height"], 23)
        self.assertIn("[PASS]", (self.root / SB.OUT).read_text())

    def test_off_palette_asset_is_caught(self):
        def shift(a, m):
            body = (a[..., 3] > 0) & ~((a[..., 0] == 0x18) & (a[..., 1] == 0x14) & (a[..., 2] == 0x25))
            a[body, :3] = np.clip(a[body, :3][:, [2, 0, 1]] * 0.8 + 30, 0, 255).astype(np.uint8)
            return Image.fromarray(a)
        self.add_enemy("slime_glow")
        self.plant("slime_glow", "slime", shift)
        r = SB.check(TMP)
        self.assertFalse(r["passed"])
        bad = fails(r)
        self.assertEqual(len(bad), 1)
        self.assertIn("slime_glow", bad[0]["check"])
        self.assertIn("调色板", bad[0]["detail"])

    def test_wrong_proportion_is_caught(self):
        def grow(a, m):          # a common enemy drawn 2.5× too big: cells grow with it
            im = Image.fromarray(a)
            m["cell"] = [c * 5 // 2 for c in m["cell"]]
            return im.resize((im.width * 5 // 2, im.height * 5 // 2), Image.NEAREST)
        self.add_enemy("bat_big")
        d = self.plant("bat_big", "bat", grow)
        meta = json.loads((self.root / "assets" / "bat" / "bat.json").read_text())
        meta.update(name="bat_big", cell=[c * 5 // 2 for c in meta["cell"]])
        (d / "bat_big.json").write_text(json.dumps(meta))
        bad = fails(SB.check(TMP))
        self.assertEqual(len(bad), 1, bad)
        self.assertIn("bat_big", bad[0]["check"])
        self.assertIn("与主角的比例", bad[0]["detail"])

    def test_enemy_in_hero_colours_is_caught(self):
        def cloak(a, m):          # recolour the bat's purple body in the hero's cloak colour
            purple = (a[..., 0] == 0x68) & (a[..., 1] == 0x38) & (a[..., 2] == 0x6c)
            a[purple, :3] = (0xd7, 0x76, 0x43)
            return Image.fromarray(a)
        self.add_enemy("bat_cloak")
        self.plant("bat_cloak", "bat", cloak)
        bad = fails(SB.check(TMP))
        self.assertEqual(len(bad), 1, bad)
        self.assertIn("配色分工：d77643 e8b796", bad[0]["detail"])

    def test_unclassified_and_3d_budget(self):
        f = self.root / SB.DOC
        t = f.read_text()
        prop = next(l for l in t.splitlines() if '"id": "prop"' in l)
        model = json.dumps({"id": "model", "label": "3D 模型", "match": "^tower", "kind": "model", "colors_max": 4, "tri_budget": 10})
        f.write_text(t.replace(prop, " " + model))           # no catch-all row any more
        shutil.copytree(SRC / "assets" / "fx_hit", self.root / "assets" / "chest")
        d = self.root / "assets" / "tower"
        d.mkdir()
        g = {"asset": {"version": "2.0"}, "accessors": [{"count": 36}], "materials": [{}, {}],
             "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}]}
        (d / "tower.gltf").write_text(json.dumps(g))
        r = SB.check(TMP)
        self.assertEqual(r["unclassed"], ["chest"])
        tower = next(a for a in r["assets"] if a["asset"] == "tower/tower.gltf")
        self.assertFalse(tower["results"][0]["ok"])
        self.assertIn("12 面", tower["results"][0]["detail"])
        self.assertTrue(tower["results"][1]["ok"])

    def test_qa_gate_refreshes_report(self):
        SB.check(TMP)
        self.add_enemy("slime_glow")
        self.plant("slime_glow", "slime", lambda a, m: Image.fromarray(np.where(a[..., 3:] > 0, a ^ np.uint8(0x30), a)))
        out = self.root / SB.OUT
        self.assertNotIn("[FAIL]", out.read_text())        # stale report from before the plant
        SB.refresh(TMP)
        self.assertIn("[FAIL]", out.read_text())

    def test_init_board_prompt_export(self):
        (self.root / SB.DOC).unlink()
        self.assertEqual(SB.for_prompt(TMP), "")
        self.assertTrue(SB.check(TMP)["skipped"])
        tools.load_all()
        r = tools.TOOLS["style_bible"]["handler"]({"project": TMP, "action": "init"})
        self.assertTrue(r["written"])
        self.assertTrue((self.root / SB.BOARD).exists())
        g, rows = SB.rules(TMP)
        self.assertEqual([x["id"] for x in rows], ["hero", "boss", "enemy", "fx", "ui", "prop"])
        self.assertEqual(next(x for x in rows if x["id"] == "hero")["height"], [20, 26])
        self.assertIn("three_d", g)
        self.assertTrue(SB.check(TMP)["passed"])
        self.assertIn("style_check", SB.for_prompt(TMP))
        self.assertIn("style_check", ART.for_prompt(TMP))           # no art style chosen: the bible lines alone
        self.assertFalse(tools.TOOLS["style_bible"]["handler"]({"project": TMP, "action": "init"})["written"])
        lint = tools.TOOLS["design_lint"]["handler"]({"project": TMP})
        self.assertTrue(lint["check"]["passed"], lint["check_text"])
        ex = tools.TOOLS["design_export"]["handler"]({"project": TMP})
        self.assertNotIn("style_rules", ex["tables"])

    def test_every_negative_example_breaks_a_rule(self):
        g, rows = SB.rules(TMP)
        hero = next(r for r in rows if r["id"] == "hero")
        from forge.core import Style
        st = Style.load("ember")
        fr, _ = SB._frames(self.root / "assets" / "hero")
        for label, img in SB._negatives(fr[0], st, "181425"):
            row = dict(hero, height=None, height_rel=[0.88, 1.12]) if "比例" in label else hero
            bad = [x for x, ok, _ in SB.judge(SB.measure(img), row, g, 23, st) if not ok]
            with self.subTest(neg=label):
                self.assertTrue(bad)


if __name__ == "__main__":
    unittest.main()
