"""Design brain (phase 1): knowledge base, genre playbooks, loop_map, design_review.

  ~/PixelWorkbench/.venv/bin/python -m unittest discover -s gameforge/tests -v

Throwaway projects under projects/ are deleted afterwards. No network.
"""
import shutil
import sys
import unittest
import uuid
from pathlib import Path

GF = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GF))

from forge import tools  # noqa: E402

tools.load_all()
from forge import knowledge as K, review as R  # noqa: E402
from forge.core import WORKSHOP  # noqa: E402


def call(name, **a):
    return tools.call(name, a)


class Temp(unittest.TestCase):
    def setUp(self):
        self.p = f"_test_brain_{uuid.uuid4().hex[:6]}"
        self.root = WORKSHOP / "projects" / self.p

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def doc(self, rel, fm, body):
        f = self.root / "design" / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("---\n" + fm.strip() + "\n---\n\n" + body)


class Knowledge(unittest.TestCase):
    def test_counts_and_sources(self):
        cards = K.load_cards()
        kinds = {}
        for c in cards:
            kinds[c["kind"]] = kinds.get(c["kind"], 0) + 1
            self.assertTrue(c["sources"], f"{c['id']} has no sources")
        self.assertGreaterEqual(kinds["theory"], 12)
        self.assertEqual(kinds["lens"], 48)
        self.assertEqual(kinds["genre"], 8)
        self.assertGreaterEqual(kinds["pattern"], 8)
        ids = [c["id"] for c in cards]
        self.assertEqual(len(ids), len(set(ids)))
        for c in cards:   # every related id exists
            for r in c["related"]:
                self.assertIn(r, ids + [x.split("-")[0] for x in ids], f"{c['id']} -> {r}")

    def test_search(self):
        hits = call("knowledge_search", query="这个机制服务于哪种乐趣 MDA")["hits"]
        self.assertIn("T-MDA", [h["id"] for h in hits[:3]])
        self.assertEqual(call("knowledge_search", query="正反馈 滚雪球", kind="theory")["hits"][0]["id"], "T-FEEDBACK")
        self.assertIn("L-UX-05", call("knowledge_search", id="L-UX-05")["card"]["id"])

    def test_playbooks_parse_and_have_brakes(self):
        for c in K.load_cards():
            if c["kind"] != "genre":
                continue
            pb = K.playbook(c["id"])
            self.assertTrue(pb["pillars"] and pb["systems"] and pb["baseline"] and pb["metrics"] and pb["loops"], c["id"])
            self.assertGreaterEqual(sum(s["must"] for s in pb["systems"]), 4, c["id"])
            for l in pb["loops"]:
                edges, bad = R.parse_loop_block(l["raw"])
                self.assertFalse(bad, c["id"])
                L = R.analyse_loops([{"doc": c["id"], "name": l["name"], "layer": l["layer"], "edges": edges, "bad": []}])[0]
                self.assertTrue(L["cycles"], f"{c['id']} {l['name']} has no cycle")
                self.assertFalse(L["snowball"], f"{c['id']} {l['name']} snowball {L['snowball']}")

    def test_aliases(self):
        self.assertEqual(K.resolve_genre("cards"), "G-DECKBUILDER")
        self.assertEqual(K.resolve_genre("箱庭解密"), "G-PUZZLEBOX")
        self.assertEqual(K.resolve_genre("类吸血鬼幸存者"), "G-SURVIVORS")


class Loops(unittest.TestCase):
    def test_polarity(self):
        cyc = R.cycles([("A", "B", 1), ("B", "A", 1), ("B", "C", 1), ("C", "B", -1)])
        pol = {tuple(c["nodes"]): c["polarity"] for c in cyc}
        self.assertEqual(pol[("A", "B")], "正反馈")
        self.assertEqual(pol[("B", "C")], "负反馈")
        L = R.analyse_loops([{"doc": "X", "name": "n", "layer": "", "edges": [("金币", "装备", 1), ("装备", "金币", 1)], "bad": []}])[0]
        self.assertEqual(len(L["snowball"]), 1)


class Scaffold(Temp):
    def test_three_new_genres_lint_and_review_clean(self):
        for g in ("survivors", "puzzle-box", "survival"):
            shutil.rmtree(self.root, ignore_errors=True)
            r = call("genre_playbook", genre=g, project=self.p, write=True, title="试炉")
            self.assertGreaterEqual(len(r["created"]), 6)
            self.assertTrue(call("design_lint", project=self.p)["check"]["passed"], g)
            rv = call("design_review", project=self.p)
            self.assertEqual(rv["counts"]["严重"], 0, (g, rv["findings"]))
            self.assertEqual(rv["playbook"], K.resolve_genre(g))
            self.assertTrue(call("loop_map", project=self.p)["loops"])
            # never overwrites
            self.assertFalse(call("genre_playbook", genre=g, project=self.p, write=True)["created"])


class BadDocs(Temp):
    def test_catches_unsupported_pillar_contradiction_and_dark_pattern(self):
        self.doc("vision/vision.md", "id: VISION\ntype: vision\ntitle: 愿景\nstatus: draft\nlinks: [CORE-LOOP, SYS-SHOP]",
                 "## 一句话\n\n一款塔防。\n\n## 目标玩家\n\n大家。\n\n## 体验支柱\n\n1. **步步为营**：每座塔都要考虑位置（[[SYS-SHOP]]）。\n"
                 "2. **与老友并肩**：和朋友一起守城。\n\n## 对标游戏\n\nKingdom Rush\n\n## 范围\n\n3 张地图。\n\n## 不做什么\n\n不做商店、不做多人。\n")
        self.doc("loop/core-loop.md", "id: CORE-LOOP\ntype: loop\ntitle: 循环\nstatus: draft\nlinks: [SYS-SHOP]",
                 "## 循环\n\n造塔 → 守波 → 拿金币。\n\n## 时长\n\n一局 10 分钟。\n")
        self.doc("system/sys-shop.md", "id: SYS-SHOP\ntype: system\ntitle: 商店与抽卡\nstatus: draft\nlinks: [CORE-LOOP]",
                 "## 目的\n\n卖塔。步步为营。\n\n## 玩家体验\n\n开心。\n\n## 规则\n\n用钻石十连抽卡获得稀有塔，钻石可充值购买。\n\n"
                 "## 参数\n\n无\n\n## 与其他系统的关系\n\n无\n\n## 边界情况\n\n无\n\n## 验收指标\n\n体验良好\n")
        r = call("design_review", project=self.p)
        rules = {(f["rule"], f["severity"]) for f in r["findings"]}
        titles = " ".join(f["title"] for f in r["findings"])
        self.assertIn(("pillar-support", "严重"), rules)          # 与老友并肩 has nothing behind it
        self.assertIn("与老友并肩", titles)
        self.assertIn(("E-PAID-RANDOM", "严重"), rules)           # paid gacha, no odds disclosure
        self.assertIn(("E-NO-PITY", "建议"), rules)
        self.assertIn(("non-goal", "建议"), rules)                # 不做商店 vs SYS-SHOP
        self.assertIn(("metric", "建议"), rules)                  # 体验良好
        self.assertIn(("edge", "建议"), rules)
        self.assertIn(("failure", "建议"), rules)
        self.assertFalse(r["check"]["passed"])
        self.assertTrue((self.root / "review" / "DESIGN_REVIEW.md").exists())


if __name__ == "__main__":
    unittest.main()
