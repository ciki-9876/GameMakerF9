"""Modules (classification, enable, link), project memory, blueprints (save / apply) and studio conversations."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "gameforge"))
sys.path.insert(0, str(ROOT / "gameforge" / "studio"))
from forge import library as L, modules as M, memory as MEM, blueprints as BP  # noqa: E402
import chats as CH  # noqa: E402

TMP = "zz_modtest_tmp"


def make_project(name, platform="web"):
    root = ROOT / "projects" / name
    (root / "design" / "system").mkdir(parents=True, exist_ok=True)
    (root / "code" / "game").mkdir(parents=True, exist_ok=True)
    (root / "project.json").write_text(json.dumps({"title": "测试", "platform": platform, "genre": "cards"}))
    (root / "design" / "system" / "sys-map.md").write_text(
        "---\nid: SYS-MAP\ntype: system\ntitle: 地图\nstatus: draft\n---\n## 目的\n走地图。\n\n```data table=map_rows key=id\n"
        '[{"id": "r1", "n": 1, "nodes": 2}, {"id": "r2", "n": 2, "nodes": 1}]\n```\n')
    (root / "design" / "system" / "sys-duel.md").write_text("---\nid: SYS-DUEL\ntype: system\ntitle: 对决\nstatus: draft\n---\n## 目的\n打。\n")
    (root / "code" / "game" / "map.js").write_text("export const map = (rows) => rows.length;\n")
    return root


class Modules(unittest.TestCase):
    def setUp(self):
        self.root = make_project(TMP)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_doc_module_rules(self):
        self.assertEqual(M.doc_module({"type": "system", "id": "SYS-MAP", "title": "洞穴地图"}), "level")
        self.assertEqual(M.doc_module({"type": "system", "id": "SYS-UI", "title": "界面"}), "ui")
        self.assertEqual(M.doc_module({"type": "system", "id": "SYS-DUEL", "title": "对决"}), "system")
        self.assertEqual(M.doc_module({"type": "content", "id": "DATA-ENEMIES"}), "enemy")
        self.assertEqual(M.doc_module({"type": "content", "id": "DATA-CARDS"}), "item")
        self.assertEqual(M.doc_module({"type": "vision", "id": "VISION"}), "concept")
        self.assertEqual(M.doc_module({"type": "system", "id": "SYS-X", "module": "audio"}), "audio")   # explicit wins

    def test_overview_enable_link(self):
        o = M.overview(TMP)
        mods = {m["id"]: m for m in o["modules"]}
        self.assertEqual([d["id"] for d in mods["level"]["docs"]], ["SYS-MAP"])
        self.assertIn("SYS-MAP", [d["id"] for d in mods["system"]["docs"]])      # every system doc is also listed in 系统
        self.assertIn("map_rows", [t["table"] for t in mods["level"]["tables"]])
        self.assertIn("code/game/map.js", mods["level"]["code"])
        self.assertIn("level", o["enabled"])
        self.assertNotIn("online", o["enabled"])
        self.assertEqual(M.enable(TMP, "online")[-1], "online")
        self.assertNotIn("online", M.enable(TMP, "online", False))
        M.link(TMP, "system", ["code/game/map.js"])
        mods = {m["id"]: m for m in M.overview(TMP)["modules"]}
        self.assertIn("code/game/map.js", mods["system"]["code"])
        self.assertNotIn("code/game/map.js", mods["level"]["code"])
        with self.assertRaises(ValueError):
            M.link(TMP, "level", ["code/nope.js"])
        self.assertIn("SYS-MAP", M.brief(TMP, "level"))

    def test_memory(self):
        self.assertEqual(MEM.read(TMP), "")
        self.assertTrue(MEM.note(TMP, "界面文字中英双语", "convention")["added"])
        self.assertFalse(MEM.note(TMP, "界面文字中英双语", "convention")["added"])
        MEM.note(TMP, "美术用暖色调", "preference")
        e = MEM.entries(TMP)
        self.assertEqual({x["label"] for x in e}, {"约定", "偏好"})
        self.assertIn("暖色调", MEM.for_prompt(TMP))
        self.assertEqual(MEM.forget(TMP, "暖色")["removed"], 1)
        self.assertEqual(len(MEM.entries(TMP)), 1)


class Blueprints(unittest.TestCase):
    def setUp(self):
        self.src = make_project(TMP)
        self.dst = make_project(TMP + "2")
        (self.dst / "code" / "game" / "map.js").unlink()
        self.tmp = tempfile.mkdtemp()
        self.old = L.LIB
        L.LIB = Path(self.tmp) / "library"

    def tearDown(self):
        L.LIB = self.old
        shutil.rmtree(self.tmp, ignore_errors=True)
        shutil.rmtree(self.src, ignore_errors=True)
        shutil.rmtree(self.dst, ignore_errors=True)

    def test_save_apply(self):
        readme = "# 分支地图\n\n用途：按层生成分支地图。结构：map.js 读 map_rows 表。接入：把表写进文稿，在开局时调用 map(rows)。依赖：无。验收：地图从第一层能走到首领，每层房间数和表里一致。"
        with self.assertRaises(ValueError):
            BP.save(TMP, "地图", "分支地图", "level", ["code/game/nope.js"], readme, ["接上"])
        with self.assertRaises(ValueError):
            BP.save(TMP, "地图", "分支地图", "level", ["code/game/map.js"], "太短", ["接上"])
        b = BP.save(TMP, "分支地图", "按层生成分支地图", "level", ["code/game/map.js", "design/system/sys-map.md"], readme,
                    ["把 map_rows 表写进设计文稿", "开局时调用 map(rows)"], ["地图能走到首领"], {"rows": 7}, ["roguelite"], "branch map")
        self.assertTrue(b["id"].startswith("branch_map_"))
        self.assertEqual([x["id"] for x in BP.items()], [b["id"]])
        self.assertIn("分支地图", BP.get(b["id"])["readme"])
        r = BP.apply(b["id"], TMP + "2")
        self.assertEqual(r["copied"], ["code/game/map.js", "design/system/sys-map.md"])
        self.assertTrue((self.dst / "code" / "game" / "map.js").exists())
        man = json.loads((self.dst / "project.json").read_text())
        self.assertIn("code/game/map.js", man["module_code"]["level"])
        self.assertIn(TMP + "2", BP.get(b["id"])["used_in"])
        (self.dst / "code" / "game" / "map.js").write_text("// changed\n")
        with self.assertRaises(ValueError):
            BP.apply(b["id"], TMP + "2")                         # no silent overwrite of a different file
        b2 = BP.save(TMP, "分支地图", "按层生成分支地图", "level", ["code/game/map.js"], readme, ["接上"], bid=b["id"])
        self.assertEqual(b2["version"], 2)
        BP.remove(b["id"])
        self.assertEqual(BP.items(), [])


class Conversations(unittest.TestCase):
    def setUp(self):
        self.old = CH.ROOT
        self.tmp = tempfile.mkdtemp()
        CH.ROOT = Path(self.tmp)

    def tearDown(self):
        CH.ROOT = self.old
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_lifecycle(self):
        first = CH.all("demo", {"claude": "sess-1"})
        self.assertEqual((len(first), first[0]["title"], first[0]["claude"]), (1, "默认会话", "sess-1"))
        c = CH.create("demo", module="level")
        CH.touch("demo", c["id"], "做一张五层的分支洞穴地图，每层两三个房间")
        self.assertTrue(CH.get("demo", c["id"])["title"].startswith("做一张五层"))
        CH.log("demo", c["id"], {"seq": 1, "type": "agent_text", "text": "好"})
        self.assertEqual(CH.events("demo", c["id"])[0]["text"], "好")
        CH.update("demo", c["id"], title="地图", opencode="oc-9")
        self.assertEqual(CH.get("demo", c["id"])["opencode"], "oc-9")
        self.assertEqual(len(CH.all("demo")), 2)
        CH.remove("demo", c["id"])
        self.assertEqual(len(CH.all("demo")), 1)
        with self.assertRaises(ValueError):
            CH.get("demo", "../x")


if __name__ == "__main__":
    unittest.main()
