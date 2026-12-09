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
