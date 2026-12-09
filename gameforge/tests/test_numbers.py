"""Numbers module (forge/numbers.py): safe expressions, curves, table edits, checks, every simulation kind, export.

  ~/PixelWorkbench/.venv/bin/python -m unittest discover -s gameforge/tests -v

Works in a throwaway project under projects/ that is deleted afterwards. No network, no keys.
"""
import json
import shutil
import sys
import unittest
import uuid
from pathlib import Path

GF = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GF))

from forge import tools  # noqa: E402

tools.load_all()
from forge import numbers as N  # noqa: E402
from forge.core import WORKSHOP  # noqa: E402


def call(name, **a):
    return tools.call(name, a)


class Expr(unittest.TestCase):
    def test_math_and_rows(self):
        self.assertEqual(N.ev("100*x**1.5", {"x": 4}), 800)
        self.assertEqual(N.ev("max(1, a.atk - d.armor)", {"a": N.Row(atk=5), "d": N.Row(armor=9)}), 1)
        self.assertEqual(N.ev("3 if x > 2 else 1", {"x": 5}), 3)
        self.assertEqual(N.ev("costs[n]", {"costs": [10, 20], "n": 1}), 20)

    def test_unsafe_rejected(self):
        for bad in ("__import__('os')", "(1).__class__", "x.__dict__", "2**1000", "lambda: 1", "[c for c in 'ab']"):
            with self.assertRaises(Exception, msg=bad):
                N.ev(bad, {"x": 1})

    def test_nice(self):
        self.assertEqual(N.nice(1234, 2), 1200)
        self.assertEqual(N.nice(0.0456, 2), 0.046)


class Gacha(unittest.TestCase):
    def test_pity_pmf(self):
        pmf = N.pity_pmf(0.006, 90, 74, 0.06)
        self.assertAlmostEqual(pmf.sum(), 1.0, places=9)
        mean = sum((i + 1) * p for i, p in enumerate(pmf))
        self.assertTrue(60 < mean < 65, mean)            # the well-known ~62.5 pulls per top-tier hit
        flat = N.pity_pmf(0.1)
        self.assertAlmostEqual(sum((i + 1) * p for i, p in enumerate(flat)), 10, delta=0.05)


class Project(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = f"_numbers_test_{uuid.uuid4().hex[:6]}"
        cls.root = WORKSHOP / "projects" / cls.p
        (cls.root / "design").mkdir(parents=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root, ignore_errors=True)

    def test_1_init_and_sims(self):
        r = call("numbers_init", project=self.p, kinds=list(N.EXAMPLES))
        self.assertEqual(sorted(r["added"]), sorted(N.EXAMPLES))
        s = call("numbers_sim", project=self.p)
        self.assertTrue(s["check"]["passed"], s["check_text"])
        self.assertEqual({x["kind"] for x in s["sims"]}, set(N.EXAMPLES))
        for x in s["sims"]:
            self.assertTrue(Path(x["chart"]).exists())
        self.assertTrue((self.root / "design" / "balance" / "bal-numbers.md").exists())
        lint = call("design_lint", project=self.p)
        self.assertTrue(lint["check"]["passed"], lint["check_text"])

    def test_2_curve_edit_check(self):
        c = call("numbers_curve", project=self.p, table="hp_curve", column="hp", key="level", x=[1, 10],
                 preset="exp", params={"a": 100, "b": 1.2}, round=0)
        self.assertEqual(c["values"][0], 100)
        self.assertEqual(c["values"][1], 120)
        self.assertTrue(call("numbers_check", project=self.p)["check"]["passed"])
        e = call("numbers_set", project=self.p, table="hp_curve", rows=[{"level": 3, "hp": 9999}])
        self.assertIn("hp_curve.3.hp: 144 → 9999", e["changes"])
        self.assertTrue(e["warnings"])                      # hand edit of a curve column is flagged
        chk = call("numbers_check", project=self.p)
        self.assertFalse(chk["check"]["passed"])
        self.assertIn("和曲线不一致", chk["check_text"])
        call("numbers_curve", project=self.p, apply=True)
        self.assertTrue(call("numbers_check", project=self.p)["check"]["passed"])
        self.assertIn("数值", (self.root / "design" / "CHANGELOG.md").read_text())

    def test_3_formula_and_schema(self):
        call("numbers_set", project=self.p, table="units", formula={"column": "cost", "expr": "round(hp*0.4 + atk*3)"})
        rows = {r["id"]: r for r in call("numbers_tables", project=self.p, table="units")["tables"][0]["data"]}
        self.assertEqual(rows["militia"]["cost"], round(60 * 0.4 + 10 * 3))
        call("numbers_set", project=self.p, table="squads", key="id",
             rows=[{"id": "s1", "unit": "militia", "tier": "A", "n": 1}, {"id": "s2", "unit": "dragon", "tier": "Z", "n": 0}])
        doc = N._doc_path(self.p, "DATA-SQUADS", "squads")
        N.put_block(doc, "schema", {"table": "squads"},
                    {"unit": {"ref": "units"}, "tier": {"enum": ["A", "B"]}, "n": {"type": "int", "min": 1, "monotonic": "inc"}},
                    {"table": "squads"})
        t = call("numbers_check", project=self.p)["check_text"]
        for frag in ("dragon", "不在", "< 1", "不是递增"):
            self.assertIn(frag, t)
        call("numbers_set", project=self.p, table="squads", rows=[{"id": "s2", "unit": "knight", "tier": "B", "n": 2}])
        self.assertTrue(call("numbers_check", project=self.p)["check"]["passed"])

    def test_4_export_reaches_game_data(self):
        call("design_export", project=self.p)
        lv = json.loads((self.root / "godot" / "data" / "levels.json").read_text())
        self.assertEqual(len(lv["rows"]), 30)
        self.assertIn("xp", lv["rows"][0])

    def test_5_inline_spec_and_targets_fail(self):
        r = call("numbers_sim", project=self.p, spec={"kind": "pacing", "name": "spiky", "values": [1, 2, 9, 3, 4],
                                                       "targets": {"max_jump": 2, "final_peak": True}})
        self.assertFalse(r["check"]["passed"])
        self.assertTrue(r["sims"][0]["suggestions"])


class Mcp(unittest.TestCase):
    def test_tools_listed(self):
        from forge.mcp_server import handle
        names = {t["name"] for t in handle({"method": "tools/list", "id": 1})["tools"]}
        self.assertTrue({"numbers_tables", "numbers_set", "numbers_curve", "numbers_check", "numbers_sim", "numbers_init"} <= names)


if __name__ == "__main__":
    unittest.main()
