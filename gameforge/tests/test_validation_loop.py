"""Validation loop (phase 2): scope_estimate, playtest sessions, playtest_ingest, dark-pattern negation.

  ~/PixelWorkbench/.venv/bin/python -m unittest discover -s gameforge/tests -v

Throwaway projects under projects/ are deleted afterwards. No network, no browser (the kit's headless runs are covered
by the acceptance script, not here).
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
from forge import knowledge as K, playtest as PT  # noqa: E402
from forge.core import WORKSHOP  # noqa: E402


def call(name, **a):
    return tools.call(name, a)


class Temp(unittest.TestCase):
    def setUp(self):
        self.p = f"_test_loop_{uuid.uuid4().hex[:6]}"
        self.root = WORKSHOP / "projects" / self.p
        self.root.mkdir(parents=True)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def doc(self, rel, fm, body):
        f = self.root / "design" / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("---\n" + fm.strip() + "\n---\n\n" + body)


class ScopeBlocks(unittest.TestCase):
    def test_every_playbook_has_a_scope_block(self):
        gids = [c["id"] for c in K.load_cards() if c["kind"] == "genre"]
        self.assertEqual(len(gids), 8)
        for g in gids:
            sc = K.playbook(g)["scope"]
            self.assertTrue(sc.get("default_hours"), g)
            self.assertGreaterEqual(len(sc["items"]), 4, g)
            for it in sc["items"]:
                self.assertTrue({"item", "min", "per_hour", "cost"} <= set(it), (g, it))


class Scope(Temp):
    def test_counts_filters_verdicts_and_milestones(self):
        self.doc("vision/vision.md", "id: VISION\ntype: vision\ntitle: v\nstatus: draft\nplaybook: G-DECKBUILDER\ntarget_hours: 2",
                 "# v\n\n## 一句话\n\nx\n")
        cards = [{"id": f"c{i}", "cost": 1} for i in range(10)]
        foes = [{"id": "a"}, {"id": "b"}, {"id": "boss", "boss": True}]
        self.doc("content/data.md", "id: DATA\ntype: content\ntitle: d\nstatus: draft",
                 "## 清单\n\n```data table=cards\n" + json.dumps(cards) + "\n```\n\n```data table=enemies\n" + json.dumps(foes) + "\n```\n")
        self.doc("proto/proto-01.md", "id: PROTO-01\ntype: proto\ntitle: a\nstatus: draft", "## 结论\n\n成立：烧牌被频繁使用。\n")
        self.doc("proto/proto-02.md", "id: PROTO-02\ntype: proto\ntitle: b\nstatus: draft", "## 结论\n\n（试玩后填写：成立 / 不成立）\n")
        r = call("scope_estimate", project=self.p)
        self.assertEqual(r["target_hours"], 2)
        it = {i["item"]: i for i in r["items"]}
        self.assertEqual(it["卡牌"]["have"], 10)
        self.assertEqual(it["卡牌"]["need"], 20 + 15 * 2)
        self.assertEqual(it["普通敌人"]["have"], 2)
        self.assertEqual(it["首领"]["have"], 1)
        self.assertEqual([p["verdict"] for p in r["proto_cards"]], ["成立", "待测"])
        self.assertEqual([m["name"] for m in r["milestones"]], ["原型", "垂直切片", "Alpha", "Beta", "上线"])
        self.assertAlmostEqual(sum(m["agent_hours"] for m in r["milestones"]), r["agent_hours_total"], delta=0.3)
        self.assertFalse(r["check"]["passed"])              # only 2 proto cards
        self.assertTrue((self.root / "design" / "scope" / "scope.md").exists())
        lint = call("design_lint", project=self.p)           # the generated doc must not break lint
        self.assertNotIn("SCOPE", json.dumps([i for i in lint["check"]["items"] if not i["ok"]], ensure_ascii=False))


def session(mode, stages_won, died_at=None, xy=(100, 50), survey=None, picks=()):
    ev, t = [], 0.0
    for s in range(stages_won + (1 if died_at is not None else 0)):
        ev.append({"type": "stage_start", "stage": s, "t": t})
        t += 30
        if died_at == s:
            ev.append({"type": "death", "stage": s, "t": t, "x": xy[0], "y": xy[1]})
            ev.append({"type": "stage_end", "stage": s, "won": False, "t": t, "turns": 4})
        else:
            ev.append({"type": "stage_end", "stage": s, "won": True, "t": t, "turns": 4})
    for c, offered in picks:
        ev.append({"type": "pick", "stage": 0, "card": c, "offered": offered, "t": t})
    ev.append({"type": "run_end", "won": died_at is None, "stage": stages_won, "t": t})
    return {"v": 1, "session": "s_" + uuid.uuid4().hex[:8], "player": "p_x", "consent": True, "mode": mode,
            "bot": "smart" if mode == "auto" else "", "started": "2026-12-09T10:00:00Z", "end_reason": "run_end",
            "game_time": t, "events": ev, "survey": survey}


class Ingest(Temp):
    def test_session_storage_is_sanitised(self):
        s = session("human", 1)
        s["email"] = "someone@example.com"
        f = PT.save_session(self.p, s)
        self.assertNotIn("email", json.loads(f.read_text()))
        quit_ = dict(s, end_reason="quit", events=[])         # a late pagehide beacon
        PT.save_session(self.p, quit_)
        self.assertEqual(json.loads(f.read_text())["end_reason"], "run_end")
        with self.assertRaises(ValueError):
            PT.save_session("../etc", s)
        with self.assertRaises(ValueError):
            PT.save_session(self.p, {"no": "events"})

    def test_report_finds_stuck_point_funnel_survey_and_bot_gap(self):
        bad = {"again": 2, "clear": 2, "hard": 5, "worst": "第二关的跳台"}
        for i in range(4):
            PT.save_session(self.p, session("human", 1, died_at=1, xy=(120 + i, 60), survey=bad,
                                            picks=[("rage", ["rage", "twin", "hex"])]))
        for _ in range(3):
            PT.save_session(self.p, session("auto", 4, picks=[("rage", ["rage", "twin", "hex"])]))
        inbox = self.root / "playtest" / "inbox"
        inbox.mkdir(parents=True)
        (inbox / "from_tester.json").write_text(json.dumps(session("human", 1, died_at=1, xy=(118, 58))))
        r = call("playtest_ingest", project=self.p)
        self.assertEqual(r["inbox_moved"], 1)
        self.assertEqual(r["sessions"], 8)
        self.assertEqual(r["groups"]["真人"]["sessions"], 5)
        self.assertEqual(r["groups"]["真人"]["win_rate"], 0)
        self.assertEqual(r["groups"]["机器人(smart)"]["win_rate"], 1)
        titles = " ".join(f["title"] for f in r["findings"])
        self.assertIn("第 1 段是卡关点", titles)
        self.assertIn("真人在第 2 段前流失", titles)
        self.assertIn("想再玩一局", titles)
        self.assertIn("聪明机器人", titles)
        self.assertIn("twin", " ".join(f["detail"] for f in r["findings"]))
        self.assertEqual(r["survey"]["again"], 2)
        self.assertTrue(Path(r["heatmaps"]["1"]).exists())
        self.assertTrue(r["suggested_tasks"])
        self.assertIn("第二关的跳台", Path(r["summary"]).read_text())

    def test_no_sessions(self):
        self.assertEqual(call("playtest_ingest", project=self.p)["sessions"], 0)


class DarkNegation(Temp):
    def test_declining_gacha_is_not_a_dark_pattern(self):
        self.doc("vision/vision.md", "id: VISION\ntype: vision\ntitle: v\nstatus: draft",
                 "## 一句话\n\nx\n\n## 体验支柱\n\n1. **a**：b\n\n## 不做什么\n\n- 不做付费内容、抽卡、体力。\n\n## 范围\n\n一个角色，不做抽卡。\n")
        ids = [f["rule"] for f in call("design_review", project=self.p)["findings"]]
        self.assertFalse([i for i in ids if i.startswith("E-")], ids)

    def test_real_gacha_still_flagged(self):
        self.doc("vision/vision.md", "id: VISION\ntype: vision\ntitle: v\nstatus: draft",
                 "## 一句话\n\nx\n\n## 体验支柱\n\n1. **a**：b\n\n## 范围\n\n商店里花钻石抽卡获得角色。\n")
        ids = [f["rule"] for f in call("design_review", project=self.p)["findings"]]
        self.assertTrue([i for i in ids if i.startswith("E-")], ids)


if __name__ == "__main__":
    unittest.main()
