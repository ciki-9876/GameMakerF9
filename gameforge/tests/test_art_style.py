"""Free-creation art style: catalog of every style the workshop makes, choosing / clearing it, the style bible and
memory decision, the prompt section, the style check feeding the QA 资产 gate, and the studio wiring."""
import json
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "gameforge"))
from forge import art_style as ART, memory as MEM, tools, design  # noqa: E402

TMP = "zz_style_tmp"


class Base(unittest.TestCase):
    platform = "web"

    def setUp(self):
        self.root = ROOT / "projects" / TMP
        shutil.rmtree(self.root, ignore_errors=True)
        (self.root / "design" / "vision").mkdir(parents=True)
        (self.root / "project.json").write_text(json.dumps({"title": "测试", "platform": self.platform, "genre": "custom", "style": "ember"}))
        (self.root / "design" / "vision" / "vision.md").write_text("---\nid: VISION\ntype: vision\ntitle: 愿景\nstatus: draft\n---\n")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def asset(self, name, *files):
        d = self.root / "assets" / name
        d.mkdir(parents=True, exist_ok=True)
        for f in files:
            (d / f).write_text("x")


class CatalogTest(Base):
    def test_catalog_has_every_style_the_workshop_makes(self):
        ids = [s["id"] for s in tools.call("art_style_list", {})["styles"]]
        self.assertEqual(ids, ["pixel", "voxel", "lowpoly", "toon", "painted", "tsl", "realistic", "anime"])
        for s in ART.STYLES.values():
            for k in ("label", "summary", "benchmark", "tools", "skills", "plan", "qa", "platforms", "allow"):
                self.assertTrue(s[k], k)

    def test_every_listed_tool_exists(self):
        tools.load_all()
        for sid, s in ART.STYLES.items():
            for t in s["tools"]:
                self.assertIn(t, tools.TOOLS, f"{sid}: {t}")

    def test_local_skills_exist(self):
        for sid, s in ART.STYLES.items():
            for sk in s["skills"]:
                name = sk.split("（")[0]
                if sid in ("painted", "tsl") and name.startswith("gameforge-3d-"):
                    continue          # arrive with the 3D kits (phase H)
                self.assertTrue((ROOT / "gameforge" / "skills" / name / "SKILL.md").exists(), name)

    def test_web3d_styles_refused_on_godot_and_marked_on_web(self):
        g = {s["id"]: s for s in ART.catalog("godot")}
        self.assertFalse(g["painted"]["available"])
        self.assertIn("只支持", g["painted"]["note"])
        self.assertTrue(g["pixel"]["available"])
        w = {s["id"]: s for s in ART.catalog("web")}
        if not (ART.KITS / "painted.js").exists():
            self.assertIn("PR #2", w["painted"]["note"])


class SetTest(Base):
    def test_set_writes_manifest_bible_memory_and_prompt(self):
        r = tools.call("art_style_set", {"project": TMP, "style": "lowpoly"})
        self.assertEqual(r["art_style"], "lowpoly")
        self.assertEqual(json.loads((self.root / "project.json").read_text())["art_style"], "lowpoly")
        doc = (self.root / ART.DOC).read_text()
        self.assertIn("id: ART-STYLE", doc)
        self.assertIn("lowpoly_render", doc)
        self.assertIn("美术风格定为「低多边形 3D」", MEM.read(TMP))
        p = ART.for_prompt(TMP)
        self.assertIn("主要依据", p)
        self.assertIn("lowpoly_render", p)
        self.assertIn("art_style_check", p)
        self.assertIn("2D 像素", p)            # named as a style not to mix in

    def test_bible_passes_design_lint(self):
        ART.set_style(TMP, "pixel")
        r = tools.call("design_lint", {"project": TMP})
        bad = [i for i in r["check"]["items"] if not i["ok"]] if "check" in r else []
        self.assertFalse([i for i in bad if "ART-STYLE" in i["detail"]], bad)

    def test_change_keeps_project_notes_and_replaces_memory(self):
        ART.set_style(TMP, "pixel")
        f = self.root / ART.DOC
        f.write_text(f.read_text().replace("（这里写本项目自己的风格细则", "主色暖橙。\n（这里写本项目自己的风格细则"))
        ART.set_style(TMP, "voxel")
        self.assertIn("主色暖橙", f.read_text())
        self.assertIn("体素", f.read_text())
        mem = MEM.read(TMP)
        self.assertNotIn("「2D 像素」", mem)
        self.assertIn("「体素 3D 像素」", mem)

    def test_clear_restores_default(self):
        ART.set_style(TMP, "toon")
        ART.set_style(TMP, "none")
        self.assertNotIn("art_style", json.loads((self.root / "project.json").read_text()))
        self.assertEqual(ART.for_prompt(TMP), "")
        self.assertNotIn("美术风格定为", MEM.read(TMP))

    def test_unknown_style_rejected(self):
        with self.assertRaises(ValueError):
            ART.set_style(TMP, "watercolor")

    def test_no_style_no_prompt(self):
        self.assertEqual(ART.for_prompt(TMP), "")
        self.assertTrue(ART.check(TMP)["skipped"])


class GodotTest(Base):
    platform = "godot"

    def test_painted_refused_on_godot(self):
        with self.assertRaises(ValueError):
            ART.set_style(TMP, "painted")


class CheckTest(Base):
    def test_off_style_assets_fail_and_agreed_ones_pass(self):
        ART.set_style(TMP, "pixel")
        self.asset("hero", "hero.png", "hero.tres")
        self.asset("lowpoly/tree", "tree.gltf", "tree_pixel.png")
        r = tools.call("art_style_check", {"project": TMP})
        self.assertFalse(r["passed"])
        self.assertIn("lowpoly/tree", r["check_text"])
        txt = (self.root / "assets" / "style_check.txt").read_text()
        self.assertIn("[FAIL]", txt)                 # the QA 资产 gate fails on this line
        f = self.root / ART.DOC
        f.write_text(f.read_text() + "\n允许偏离：tree（用户同意用低多边形树做远景）\n")
        self.assertTrue(ART.check(TMP)["passed"])

    def test_families(self):
        ART.set_style(TMP, "toon")
        self.asset("crate", "crate.vox", "crate.gltf", "crate.png")
        self.asset("toon/hero", "hero.gltf")
        r = ART.check(TMP)
        self.assertEqual(r["families"], {"pixel": ["crate"], "toon": ["toon/hero"]})
        self.assertFalse(r["passed"])

    def test_starter_ui_kit_and_audio_belong_to_no_style(self):
        m = json.loads((self.root / "project.json").read_text())
        (self.root / "project.json").write_text(json.dumps({**m, "ui_kit": "forge_ui"}))
        ART.set_style(TMP, "toon")
        self.asset("forge_ui", "panel.png")
        self.asset("sfx", "hit.wav")
        self.asset("toon/hero", "hero.gltf")
        r = ART.check(TMP)
        self.assertTrue(r["passed"], r["check_text"])
        self.assertEqual(r["families"], {"toon": ["toon/hero"]})

    def test_no_assets_writes_nothing(self):
        ART.set_style(TMP, "pixel")
        ART.check(TMP)
        self.assertFalse((self.root / "assets" / "style_check.txt").exists())

    def test_cloud_jobs_must_use_the_style(self):
        ART.set_style(TMP, "anime")
        (self.root / "cloud_jobs").mkdir()
        (self.root / "cloud_jobs" / "boss.json").write_text(json.dumps({"style": "realistic"}))
        self.asset("hero", "hero.png")
        r = ART.check(TMP)
        self.assertIn("boss", r["check_text"])
        self.assertFalse(r["passed"])


class StudioWiringTest(unittest.TestCase):
    def test_server_and_panel_wired(self):
        srv = (ROOT / "gameforge" / "studio" / "server.py").read_text()
        self.assertIn('"/api/styles"', srv)
        self.assertIn("ART.for_prompt(p)", srv)
        self.assertIn('req.get("art_style")', srv)
        js = (ROOT / "gameforge" / "studio" / "web" / "app.js").read_text()
        self.assertIn("stylePick", js)
        self.assertIn("art_style: fStyle.value", js)
        pro = (ROOT / "gameforge" / "studio" / "prompts" / "pro.md").read_text()
        self.assertIn("art_style_set", pro)


if __name__ == "__main__":
    unittest.main()
