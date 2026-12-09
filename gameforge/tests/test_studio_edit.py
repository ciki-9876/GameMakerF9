"""Studio editing: design data tables round-trip through write_table, the asset workbench lists and previews every
recipe-backed asset, and QA gates carry their criteria and process."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "gameforge"))
sys.path.insert(0, str(ROOT / "gameforge" / "studio"))

from forge.design import parse_doc, write_table  # noqa: E402
from forge.qa import GATE_INFO  # noqa: E402

PROJECTS = ROOT / "projects"


class TableWrite(unittest.TestCase):
    def test_round_trip_is_byte_identical(self):
        n = 0
        for f in sorted(PROJECTS.glob("*/design/**/*.md"))[:200]:
            d = parse_doc(f)
            for i, t in enumerate(d["data"]):
                if not (isinstance(t["rows"], list) and t["rows"] and all(isinstance(r, dict) for r in t["rows"])):
                    continue
                with tempfile.TemporaryDirectory() as tmp:
                    g = Path(tmp) / "doc.md"
                    shutil.copy(f, g)
                    write_table(g, i, t["rows"])
                    self.assertEqual(parse_doc(g)["data"][i]["rows"], t["rows"], f"{f} {t['table']}")
                    n += 1
        self.assertGreater(n, 0)

    def test_edit_csv_and_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            g = Path(tmp) / "doc.md"
            g.write_text("# t\n\n```data table=a key=id\nid,hp\nx,1\n```\n\n```data table=b key=id\n[\n  {\"id\": \"y\", \"hp\": 2}\n]\n```\n")
            write_table(g, 0, [{"id": "x", "hp": 5}, {"id": "z", "hp": 3, "tag": "new"}])
            write_table(g, 1, [{"id": "y", "hp": 9}])
            d = parse_doc(g)["data"]
            self.assertEqual(d[0]["rows"], [{"id": "x", "hp": 5, "tag": ""}, {"id": "z", "hp": 3, "tag": "new"}])
            self.assertEqual(d[0]["fmt"], "csv")
            self.assertEqual(d[1]["rows"], [{"id": "y", "hp": 9}])
            with self.assertRaises(ValueError):
                write_table(g, 5, [])


class Workbench(unittest.TestCase):
    def test_every_asset_listed_and_previewed(self):
        import workbench as WB
        p = "ember_spire"
        if not (PROJECTS / p / "assets").is_dir():
            self.skipTest("ember_spire assets not built")
        m = json.loads((PROJECTS / p / "project.json").read_text())
        assets = WB.assets(PROJECTS, p, m)
        kinds = {a["kind"] for a in assets}
        self.assertTrue({"vfx", "ui", "sound", "music"} <= kinds, kinds)
        vfx = next(a for a in assets if a["kind"] == "vfx")
        r = WB.asset_preview(PROJECTS, p, m, vfx["id"], {"ramp": "ice", "size": 999, "bogus": 1})
        self.assertEqual(r["values"], {"ramp": "ice", "size": 64})     # clamped, unknown keys dropped
        self.assertTrue(r["images"])
        snd = next(a for a in assets if a["kind"] == "sound")
        r = WB.asset_preview(PROJECTS, p, m, snd["id"], {"seed": 7})
        self.assertTrue(r["images"]["audio"].endswith(".wav"))


class Gates(unittest.TestCase):
    def test_every_gate_explains_itself(self):
        for name in ["资产", "数据引用", "设计文档", "设计审查", "剧情对白", "关卡", "数值", "引擎运行", "测试与试玩"]:
            crit, proc = GATE_INFO[name]
            self.assertTrue(crit and proc, name)


if __name__ == "__main__":
    unittest.main()


class BlurryText(unittest.TestCase):
    """The web engine check reports text drawn under a fractional transform or with fillText directly."""
    def test_check_mode_reports_blurry_text(self):
        from forge.web_tools import serve, headless, _title, browser_bin
        web = PROJECTS / "cards_check" / "web"
        if not browser_bin() or not (web / "index.html").exists():
            self.skipTest("no browser or no cards_check web build")
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "web"
            shutil.copytree(web, d)
            m = d / "main.js"
            s = m.read_text().replace('import { TEXT_ISSUES } from "./core/ui.js";', 'import { TEXT_ISSUES, text } from "./core/ui.js";')
            s = s.replace("      const secs = Number(q.check) || 5;",
                          "      const sc = Engine.scene, d0 = sc.draw.bind(sc);\n"
                          "      sc.draw = (c) => { d0(c); c.save(); c.scale(1.5, 1.5); text(c, 'x', 10, 10); c.restore(); c.fillText('z', 1, 1); };\n"
                          "      const secs = Number(q.check) || 5;")
            m.write_text(s)
            with serve(d) as base:
                res = json.loads(_title(headless(base + "index.html?check=1"))[6:])
        errs = " | ".join(res["errors"])
        self.assertIn("scale 1.5x1.5", errs)
        self.assertIn("fillText called directly", errs)

    def test_qa_flags_direct_fill_text(self):
        src = (ROOT / "gameforge" / "forge" / "qa.py").read_text()
        self.assertIn("绕开 ui.text 直接画字", src)
