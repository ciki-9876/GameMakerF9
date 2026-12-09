"""Asset library: suggestions, add / update / use round trip, offers, docs by project (in a temporary library)."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "gameforge"))
from forge import library as L  # noqa: E402

P = "ember_spire"


class Library(unittest.TestCase):
    def setUp(self):
        if not (ROOT / "projects" / P / "assets" / "hero").is_dir():
            self.skipTest("ember_spire assets not built")
        self.tmp = tempfile.mkdtemp()
        self.old = L.LIB
        L.LIB = Path(self.tmp) / "library"
        self.proj = ROOT / "projects" / "zz_libtest_tmp"
        self.proj.mkdir(exist_ok=True)
        (self.proj / "project.json").write_text('{"title": "t"}')

    def tearDown(self):
        L.LIB = self.old
        shutil.rmtree(self.tmp, ignore_errors=True)
        shutil.rmtree(self.proj, ignore_errors=True)

    def test_suggestions(self):
        got = {a: L.suggest(P, a) for a in ("hero", "slime", "fx_slash", "slash", "ui_click", "music_duel", "ember_ui")}
        self.assertEqual((got["hero"]["type"], got["hero"]["scene"], got["hero"]["name"]), ("animation", "character", "主角"))
        self.assertEqual(got["slime"]["scene"], "monster")
        self.assertEqual((got["fx_slash"]["scene"], got["fx_slash"]["name"]), ("effect", "斩击特效"))
        self.assertEqual((got["slash"]["type"], got["slash"]["scene"]), ("sound", "combat"))
        self.assertEqual(got["ui_click"]["scene"], "ui")
        self.assertEqual((got["music_duel"]["type"], got["music_duel"]["recipe"]), ("music", "music"))
        self.assertEqual((got["ember_ui"]["type"], got["ember_ui"]["scene"]), ("image", "ui"))
        with self.assertRaises(ValueError):
            L.suggest(P, "no_such_asset")

    def test_add_update_use(self):
        m = L.add(P, "slime", name="绿史莱姆", tags=["敌人"])
        self.assertEqual((m["name"], m["type"], m["scene"], m["recipe"]), ("绿史莱姆", "animation", "monster", "char"))
        self.assertTrue((L.LIB / "items" / m["id"] / "recipe" / "char.json").exists())
        m = L.update(m["id"], scene="npc", star=True)
        self.assertEqual((m["scene"], m["star"]), ("npc", True))
        with self.assertRaises(ValueError):
            L.update(m["id"], typ="nope")
        r = L.use(m["id"], self.proj.name)
        self.assertTrue((self.proj / "assets" / "slime").is_dir())
        self.assertEqual(r["recipe"], "specs/char/slime.json")
        with self.assertRaises(ValueError):
            L.use(m["id"], self.proj.name)                   # no silent overwrite
        s = L.add(P, "slash")
        L.use(s["id"], self.proj.name)
        self.assertTrue((self.proj / "assets" / "sfx" / "slash.wav").exists())
        self.assertIn("slash", json.dumps(json.loads((self.proj / "specs" / "sfx.json").read_text())))
        L.remove(m["id"])
        self.assertNotIn(m["id"], [x["id"] for x in L.items()])
        self.assertTrue(any((L.LIB / ".trash").iterdir()))

    def test_offer_and_docs(self):
        o, errs = L.offer(P, ["hero", "fx_slash", "missing_thing"], "test")
        self.assertEqual([i["asset"] for i in o["items"]], ["hero", "fx_slash"])
        self.assertTrue(errs)
        L.resolve(P, o["id"], "dismissed")
        self.assertEqual(L.offers(P)[-1]["status"], "dismissed")
        docs = {d["project"]: d for d in L.docs()}
        self.assertIn(P, docs)
        self.assertTrue(any(d["id"] == "SYS-LANTERN" for d in docs[P]["docs"]))
        r = L.copy_doc(P, "design/system/sys-lantern.md", self.proj.name)
        self.assertTrue((self.proj / r["copied"]).exists())


if __name__ == "__main__":
    unittest.main()
