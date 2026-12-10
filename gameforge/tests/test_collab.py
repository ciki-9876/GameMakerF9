"""Phase A collaboration groundwork: memory never loses preferences/lessons/decisions, the decision ledger, the
requests archive (survives rollbacks), the server-side handoff and the lightweight work order."""
import json
import re
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "gameforge"))
sys.path.insert(0, str(ROOT / "gameforge" / "studio"))
from forge import memory as MEM, ledger as LG, collab as CO, tools  # noqa: E402
import history as HIST  # noqa: E402

TMP = "zz_collab_tmp"


class Base(unittest.TestCase):
    def setUp(self):
        self.root = ROOT / "projects" / TMP
        shutil.rmtree(self.root, ignore_errors=True)
        (self.root / "design" / "plan").mkdir(parents=True)
        (self.root / "design" / "system").mkdir(parents=True)
        (self.root / "project.json").write_text(json.dumps({"title": "测试", "platform": "web", "genre": "custom"}))
        (self.root / "design" / "plan" / "plan-tasks.md").write_text(
            "---\nid: PLAN-TASKS\ntype: note\ntitle: 任务看板\nstatus: draft\n---\n\n# 任务看板\n\n## 数据\n\n```data table=tasks key=id\n[\n"
            ' {"id": "T1", "area": "code", "title": "做对战原型", "status": "doing"},\n'
            ' {"id": "T2", "area": "design", "title": "写战斗文稿", "status": "todo"}\n]\n```\n')
        (self.root / "design" / "system" / "sys-duel.md").write_text("---\nid: SYS-DUEL\ntype: system\ntitle: 对决\nstatus: draft\n---\n## 目的\n打。\n")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)


class MemoryTest(Base):
    def test_long_memory_keeps_preferences_lessons_decisions_whole(self):
        for i in range(5):
            MEM.note(TMP, f"偏好第{i}条：像素风，暖色调，不要血腥" + "。" * 20, "preference")
            MEM.note(TMP, f"教训第{i}条：改数值前先跑模拟", "lesson")
            MEM.note(TMP, f"决定第{i}条：先做网页版", "decision")
        for i in range(400):
            MEM.note(TMP, f"事实第{i:03d}条：这是一条比较长的事实，用来把记忆撑到一万字以上，看看截断是否正确", "fact")
        self.assertGreater(len(MEM.read(TMP)), 10000)
        t = MEM.for_prompt(TMP)
        self.assertLessEqual(len(t), MEM.LIMIT + 200)
        for i in range(5):
            self.assertIn(f"偏好第{i}条", t)
            self.assertIn(f"教训第{i}条", t)
            self.assertIn(f"决定第{i}条", t)
        self.assertIn("事实第399条", t)            # newest facts kept
        self.assertNotIn("事实第000条", t)         # oldest dropped
        for line in t.splitlines():               # no half lines: every entry line is a whole original line
            if line.startswith("- "):
                self.assertIn(line, MEM.read(TMP))
        st = MEM.stats(TMP)
        self.assertTrue(st["over"])
        self.assertGreater(st["dropped"], 0)

    def test_short_memory_goes_in_whole(self):
        MEM.note(TMP, "用中文", "preference")
        MEM.note(TMP, "主角叫阿灯", "fact")
        t = MEM.for_prompt(TMP)
        self.assertIn("## 偏好", t)
        self.assertIn("主角叫阿灯", t)
        self.assertNotIn("省略", t)
        self.assertFalse(MEM.stats(TMP)["over"])


class LedgerTest(Base):
    def test_open_close_list_ids_never_reused(self):
        a = LG.open_(TMP, "弓手能不能后撤？", "影响近战克制", ["能，冷却 3 回合", "不能"], "能，冷却 3 回合", "对话")
        self.assertEqual(a["decision"]["id"], "D1")
        b = LG.open_(TMP, "卡牌数量上限？", options="20;30")
        self.assertEqual(b["decision"]["id"], "D2")
        self.assertEqual(b["decision"]["options"], ["20", "30"])
        self.assertFalse(LG.open_(TMP, "卡牌数量上限？")["opened"])          # duplicates are not reopened
        self.assertEqual(len(LG.list_(TMP)), 2)
        LG.close(TMP, "D2", "30 张")
        self.assertEqual([r["id"] for r in LG.list_(TMP)], ["D1"])
        # remove D2 by hand: the next id still is D3
        rows = [r for r in LG.rows(TMP) if r["id"] != "D2"]
        LG._save(TMP, rows)
        self.assertEqual(LG.open_(TMP, "第三个问题")["decision"]["id"], "D3")
        LG.close(TMP, "D3", "等账号", status="waiting_env")
        self.assertIn("等外部条件", LG.for_prompt(TMP))
        self.assertIn("D1【待答复】弓手能不能后撤？ · 建议：能，冷却 3 回合", LG.for_prompt(TMP))

    def test_doc_lints_and_card_replies_close(self):
        LG.open_(TMP, "要不要局外成长？", recommend="不要")
        LG.open_(TMP, "首领几个阶段？")
        r = tools.call("design_lint", {"project": TMP})
        bad = [i for i in r.get("issues", []) if "PLAN-DECISIONS" in json.dumps(i, ensure_ascii=False) and i.get("level") == "error"]
        self.assertEqual(bad, [])
        closed = LG.apply_replies(TMP, "【答复 D1】同意你的建议：不要\n【答复 D2】三个阶段")
        self.assertEqual(closed, ["D1", "D2"])
        self.assertEqual(LG.list_(TMP), [])
        self.assertEqual(LG.list_(TMP, "closed")[0]["answer"], "同意你的建议：不要")
        self.assertEqual(LG.for_prompt(TMP), "")

    def test_prompt_rows_capped(self):
        for i in range(20):
            LG.open_(TMP, f"问题 {i}")
        lines = LG.for_prompt(TMP).splitlines()
        self.assertEqual(len(lines), LG.PROMPT_ROWS + 1)
        self.assertIn("还有 5 条", lines[-1])


class RequestsTest(Base):
    def test_append_and_survive_rollback(self):
        sid0 = HIST.snap(self.root, "开始")
        CO.request_log(TMP, "做一个 1V1 回合对战原型\n两个角色", "新会话", "system")
        (self.root / "design" / "system" / "sys-duel.md").write_text("改坏了")
        HIST.snap(self.root, "一轮")
        CO.request_log(TMP, "【答复 D1】同意", "新会话", source="面板生成（只存显示文本）")
        HIST.rollback(self.root, sid0)
        t = (self.root / "requests.md").read_text()
        self.assertIn("> 做一个 1V1 回合对战原型\n> 两个角色", t)
        self.assertIn("【答复 D1】同意", t)
        self.assertIn("面板生成", t)
        self.assertEqual(t.count("# 需求原文"), 1)
        self.assertNotIn("改坏了", (self.root / "design" / "system" / "sys-duel.md").read_text())


class HandoffTest(Base):
    def test_skeleton_note_and_prompt(self):
        LG.open_(TMP, "弓手能不能后撤？", recommend="能")
        CO.handoff_write(TMP, conv="对战", ask="做对战原型", files=["code/game/duel.js"], result="完成",
                         decisions=LG.for_prompt(TMP), since=CO._now())
        CO.handoff_note(TMP, next_step="写弓手的后撤技能", untested="移动端触屏")
        t = CO.handoff_for_prompt(TMP)
        for s in ("做对战原型", "code/game/duel.js", "T1 做对战原型", "D1", "写弓手的后撤技能", "移动端触屏"):
            self.assertIn(s, t)
        # the next turn rewrites the skeleton; a note from an earlier turn is kept but marked as older
        CO.handoff_write(TMP, conv="对战", ask="加弓手", files=["code/game/archer.js"], since="2999-01-01 00:00")
        t = (self.root / "handoff.md").read_text()
        self.assertIn("加弓手", t)
        self.assertNotIn("用户需求：做对战原型", t)
        self.assertIn("上一次写的", t)
        self.assertEqual(t.count("## 工匠补充"), 1)


class WorkOrderTest(Base):
    def test_task_done_evidence_and_implementation_note(self):
        r = CO.task_done(TMP, "T1", "web_test 12/12 通过；QA 9/9", "手机触屏", doc="SYS-DUEL", decision="D1")
        self.assertEqual(r["implementation_note"], "SYS-DUEL")
        t = next(x for x in CO.tasks(TMP) if x["id"] == "T1")
        self.assertEqual((t["status"], t["untested"], t["decision"]), ("done", "手机触屏", "D1"))
        doc = (self.root / "design" / "system" / "sys-duel.md").read_text()
        self.assertRegex(doc, r"## 实施记录\n\n- \[\d{4}-\d{2}-\d{2}\] T1 做对战原型：web_test 12/12 通过；QA 9/9；未测：手机触屏")
        self.assertEqual(CO.doing(TMP), [])
        with self.assertRaises(ValueError):
            CO.task_done(TMP, "T2", "")

    def test_suggested_tasks_join_the_board(self):
        added = CO.tasks_add(TMP, [{"title": "第 2 层卡关：降低精英血量"}, {"title": "写战斗文稿"}])
        self.assertEqual([a["id"] for a in added], ["T3"])
        self.assertEqual(added[0]["area"], "playtest")
        self.assertEqual(len(CO.tasks(TMP)), 3)


if __name__ == "__main__":
    unittest.main()
