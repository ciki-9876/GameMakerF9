"""Phase B: game experiments (experiment_run / experiment_compare) and project invariants (invariant_add / check, the
QA 测试与试玩 sub-items). Uses copies of the card project 《烬塔》 and the web platformer check project."""
import json
import math
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "gameforge"))
from forge import tools  # noqa: E402

tools.load_all()
from forge import experiment as EX, invariants as INV, numbers as NUM  # noqa: E402

CARDS = "zz_exp_cards_tmp"
PLAT = "zz_exp_plat_tmp"
GENRES = ROOT / "gameforge" / "templates" / "genres"

EXP = """---
id: BAL-EXPERIMENTS
type: balance
title: 测试实验
status: draft
links: [SYS-DUEL]
---

# 测试实验

## 目标

灯火有用。

## 公式

胜率。

## 参数

```sim name=EXP-01 kind=game
{"title": "灯火开关", "entry": "sim_duel.mjs", "seeds": 200,
 "arms": [{"name": "off", "patch": {"duel.rules.lantern": null}}, {"name": "on"}],
 "control": "off", "metrics": ["won", "burn_share"],
 "targets": [{"metric": "won", "diff": ["on", "off"], "min": 0.05}, {"metric": "burn_share", "arm": "on", "min": 0.15, "max": 0.45}]}
```

```sim name=EXP-02 kind=game
{"title": "随机打法分簇", "entry": "sim_duel.mjs", "seeds": 40, "cluster": "floor",
 "arms": [{"name": "random", "config": {"bot": "random"}}], "metrics": ["won", "turns"],
 "targets": [{"metric": "won", "arm": "random", "max": 0.5}]}
```
"""


def cards_project():
    src, dst = ROOT / "projects" / "ember_spire", ROOT / "projects" / CARDS
    shutil.rmtree(dst, ignore_errors=True)
    dst.mkdir(parents=True)
    shutil.copytree(src / "design", dst / "design")
    shutil.copy(src / "project.json", dst / "project.json")
    for d in ("experiments", "design/balance/bal-experiments.md", "design/plan/plan-invariants.md"):
        p = dst / d
        shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink(missing_ok=True)
    (dst / "design" / "balance").mkdir(exist_ok=True)
    (dst / "design" / "balance" / "bal-experiments.md").write_text(EXP)   # same id PROTO-01 links to
    return dst


class Stats(unittest.TestCase):
    def test_wilson_matches_reference(self):
        lo, hi = EX.wilson(81, 263)          # Wilson (1927) style textbook example
        self.assertAlmostEqual(lo, 0.2553, places=3)
        self.assertAlmostEqual(hi, 0.3662, places=3)
        self.assertEqual(EX.wilson(0, 0), (0.0, 1.0))
        lo, hi = EX.wilson(10, 10)
        self.assertAlmostEqual(hi, 1.0)
        self.assertLess(lo, 1.0)

    def test_paired_diff_and_cluster(self):
        a = [{"seed": s, "won": 1 if s % 2 else 0} for s in range(100)]
        b = [{"seed": s, "won": 0} for s in range(100)]
        d = EX.diff(a, b, "won")
        self.assertTrue(d["paired"])
        self.assertAlmostEqual(d["diff"], 0.5)
        self.assertLess(d["lo"], 0.5)
        xs = [1.0] * 50 + [0.0] * 50
        same = EX.cluster_se(xs, ["a"] * 50 + ["b"] * 50)        # clusters that each hold one outcome: wide
        mixed = EX.cluster_se(xs, [str(i % 10) for i in range(100)])
        self.assertGreater(same, mixed)
        st = EX.describe([1.0, 0.0, 1.0, None], ["x", "y", "x", "y"])
        self.assertEqual(st["n"], 3)
        self.assertEqual(st["kind"], "rate")

    def test_validate_and_judge(self):
        self.assertTrue(EX.validate({"arms": [{"name": "a"}, {"name": "a"}]}))
        ok = {"entry": "x.mjs", "arms": [{"name": "a"}], "metrics": ["won"], "targets": [{"metric": "won", "min": 0.1}]}
        self.assertEqual(EX.validate(ok), [])
        self.assertTrue(EX.judge({"min": 0.1, "max": 0.9}, 0.5, 0.05, 0.6)["ok"])
        self.assertEqual(EX.judge({"min": 0.1, "max": 0.9}, 0.5, 0.05, 0.6)["strength"], "弱")
        self.assertFalse(EX.judge({"min": 0.1, "strict": True}, 0.5, 0.05, 0.6)["ok"])


class CardsExperiment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = cards_project()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root, ignore_errors=True)

    def test_kind_game_is_not_a_numbers_sim(self):
        S = NUM.scan(CARDS)
        self.assertEqual([e["name"] for e in S["experiments"]], ["EXP-01", "EXP-02"])
        self.assertFalse(any(s.get("kind") == "game" for s in S["sims"]))

    def test_parallel_is_byte_identical_and_report_has_snapshot(self):
        r1 = EX.run(CARDS, "EXP-01", procs=1)
        r4 = EX.run(CARDS, "EXP-01", procs=4, rebuild=False)
        d1, d4 = Path(r1["dir"]), Path(r4["dir"])
        self.assertEqual((d1 / "results.jsonl").read_bytes(), (d4 / "results.jsonl").read_bytes())
        self.assertEqual((d1 / "summary.json").read_bytes(), (d4 / "summary.json").read_bytes())
        self.assertEqual(len((d1 / "results.jsonl").read_text().splitlines()), 400)   # 2 arms × 200 seeds
        S = r1["summary"]
        self.assertTrue(S["passed"], S["targets"])
        self.assertGreater(S["stats"]["on"]["won"]["mean"], S["stats"]["off"]["won"]["mean"])
        first = (d1 / "REPORT.md").read_text().splitlines()[0]
        self.assertTrue(first.startswith("快照 "), first)
        self.assertIn(r1["meta"]["snapshot"] or "未存", first)
        self.assertIn("Wilson", (d1 / "REPORT.md").read_text())
        c = EX.compare(CARDS, f"EXP-01/{r1['stamp']}", f"EXP-01/{r4['stamp']}")
        self.assertTrue(c["same_build"])
        self.assertTrue(all(r["diff"] == 0 and not r["significant"] for r in c["rows"]))

    def test_stop_and_resume_give_the_full_result(self):
        full = EX.run(CARDS, "EXP-02", procs=2)
        part = EX.run(CARDS, "EXP-02", procs=1, max_seconds=0, rebuild=False)
        self.assertEqual(part["status"], "stopped")
        self.assertLess(part["done"], part["total"])
        done = EX.run(CARDS, "EXP-02", procs=3, resume=True)
        self.assertEqual(done["status"], "done")
        self.assertEqual(Path(done["dir"]), Path(part["dir"]))
        self.assertEqual((Path(full["dir"]) / "results.jsonl").read_bytes(), (Path(done["dir"]) / "results.jsonl").read_bytes())
        S = done["summary"]
        self.assertIn("random", S["clusters"])            # per-cluster table
        self.assertIn("cluster_lo", S["stats"]["random"]["won"])

    def test_invariants_guard_a_change(self):
        r = INV.add(CARDS, "灯火让聪明机器人更常赢", "exp:EXP-01", "commit", "测试")
        self.assertTrue(r["added"])
        self.assertEqual(r["invariant"]["id"], "INV-1")
        INV.add(CARDS, "随机打法赢不到一半", "exp:EXP-02", "slow")
        INV.add(CARDS, "灯火读起来清楚", "manual", "manual")
        with self.assertRaises(ValueError):
            INV.add(CARDS, "不存在的实验", "exp:EXP-99")
        with self.assertRaises(ValueError):
            INV.add(CARDS, "怪写法", "foo:bar")
        c = INV.check(CARDS, "commit")
        self.assertEqual(c["ran"], 1)
        self.assertTrue(c["passed"], c)
        self.assertTrue(INV.check(CARDS, "all")["passed"])
        rows = {x["id"]: x for x in INV.rows(CARDS)}
        self.assertEqual(rows["INV-1"]["last"], "通过")
        self.assertTrue(rows["INV-1"]["last_ok"])
        doc = (self.root / INV.REL).read_text()
        self.assertIn("BAL-EXPERIMENTS", doc.split("---")[1])       # linked to the experiment's doc
        # break the lantern: no energy, no bonus → the lantern no longer helps and the commit invariant fails in QA
        duel = self.root / "design" / "system" / "sys-duel.md"
        keep = duel.read_text()
        try:
            duel.write_text(keep.replace('"burn_energy": 1', '"burn_energy": 0').replace('"dark_bonus": 3', '"dark_bonus": 0'))
            tools.TOOLS["design_export"]["handler"]({"project": CARDS})
            tools.TOOLS["web_new"]["handler"]({"project": CARDS})
            ok, text, items = INV.qa_items(CARDS)
            self.assertFalse(ok)
            self.assertIn("INV-1", text)
            self.assertTrue(any("REPORT.md" in i["detail"] for i in items))
            self.assertTrue(INV.rows(CARDS)[0]["last"].startswith("失败"))
        finally:
            duel.write_text(keep)
            tools.TOOLS["design_export"]["handler"]({"project": CARDS})
            tools.TOOLS["web_new"]["handler"]({"project": CARDS})
        ok, text, items = INV.qa_items(CARDS)
        self.assertTrue(ok, text)
        lint = tools.TOOLS["design_lint"]["handler"]({"project": CARDS})
        self.assertTrue(lint["check"]["passed"], lint["check"])

    def test_no_invariants_no_qa_items(self):
        self.assertIsNone(INV.qa_items("ember_crypt"))


class PlatformerSim(unittest.TestCase):
    def setUp(self):
        src = ROOT / "projects" / "web_check"
        if not (src / "web" / "data" / "index.json").exists():
            self.skipTest("web_check has no web build")
        self.root = ROOT / "projects" / PLAT
        shutil.rmtree(self.root, ignore_errors=True)
        shutil.copytree(src, self.root, ignore=shutil.ignore_patterns(".history", "experiments", "export"))
        shutil.copy(GENRES / "platformer" / "web" / "tests" / "sim_platformer.mjs", self.root / "web" / "tests")
        (self.root / "design" / "balance").mkdir(parents=True, exist_ok=True)
        (self.root / "design" / "balance" / "bal-exp.md").write_text(
            "---\nid: BAL-EXP\ntype: balance\ntitle: 实验\nstatus: draft\n---\n# 实验\n## 目标\n手滑。\n## 公式\n无。\n## 参数\n\n"
            '```sim name=EXP-SLIP kind=game\n{"entry": "sim_platformer.mjs", "seeds": 6, "arms": [{"name": "clean", "config": {"slip": 0}}, '
            '{"name": "slip", "config": {"slip": 0.03}}], "metrics": ["won", "deaths", "time"]}\n```\n')

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_same_seed_same_run(self):
        a = EX.run(PLAT, "EXP-SLIP", procs=2, rebuild=False)
        b = EX.run(PLAT, "EXP-SLIP", procs=1, rebuild=False)
        self.assertEqual((Path(a["dir"]) / "results.jsonl").read_bytes(), (Path(b["dir"]) / "results.jsonl").read_bytes())
        S = a["summary"]
        self.assertEqual(S["errors"], 0, S["error_samples"])
        self.assertEqual(S["stats"]["clean"]["won"]["mean"], 1.0)
        self.assertTrue(math.isfinite(S["stats"]["slip"]["time"]["mean"]))


if __name__ == "__main__":
    unittest.main()
