"""AIGC probe (游戏优质 AIGC 探针): classification, scoring order on real GitHub / Hacker News data (recorded fixtures,
no network), library round trip, weekly brief, picking from a ticked brief, and hand-off to the case-study flow."""
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import unittest
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "gameforge"))
from forge import probe as P, tools  # noqa: E402

FX = Path(__file__).parent / "fixtures" / "probe"
GH = json.loads((FX / "gh_2026-12-10.json").read_text())
HN = json.loads((FX / "hn_2026-12-10.json").read_text())
NOW = dt.datetime(2026, 12, 10, 12, 0, tzinfo=dt.timezone.utc)
PLAN = """## 总清单
- [x] A1 记忆截断修正
- [ ] C2 动画升级（jump/fall ≥4 帧、预备与跟随、次级动作）
- [ ] H3 Blender 管线：blender_build、model_check
- [ ] E1 输入与显示：网页触屏、手柄
"""


def fake_json(url, headers=None, timeout=20):
    u = urllib.parse.urlsplit(url)
    q = urllib.parse.parse_qs(u.query)
    if u.netloc == "hn.algolia.com":
        if "/items/" in u.path:
            hid = u.path.rsplit("/", 1)[-1]
            for v in HN.values():
                for h in (v.get("hits") if isinstance(v, dict) else []) or []:
                    if h["objectID"] == hid:
                        return h
            raise OSError("no such item")
        return HN.get(q["query"][0], {"hits": []})
    if u.path.startswith("/repos/"):
        raise OSError("403 repo endpoint blocked")          # exercise the search fallback
    query = q["q"][0]
    if query.startswith("repo:"):
        full = query[5:].lower()
        return {"items": [i for i in GH["items"] if i["full_name"].lower() == full]}
    return {"items": GH["items"]}


def fake_text(url, timeout=15, limit=0):
    if "example-blog" in url:
        return ('<html><head><title>How I build fire VFX in WebGPU shaders</title><meta name="description" '
                'content="A tutorial on procedural fire particles with TSL in three.js"></head></html>')
    raise OSError("offline")


class Probe(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        os.environ["GAMEFORGE_PROBE_DIR"] = str(self.tmp / "probe")
        os.environ["GAMEFORGE_CASES_DIR"] = str(self.tmp / "cases")
        os.environ["GAMEFORGE_PROBE_SLEEP"] = "0"
        os.environ["GAMEFORGE_PROBE_BG"] = "0"
        os.environ["GAMEFORGE_PROBE_SUMMARIZER"] = "off"
        (self.tmp / "plan.md").write_text(PLAN)
        self.gaps = P.gaps(self.tmp / "plan.md")
        self.old = (dict(P.FETCH), P._now, P.gaps)
        P.FETCH.update(json=fake_json, text=fake_text)
        P._now = lambda: NOW
        P.gaps = lambda plan=None: self.gaps

    def tearDown(self):
        P.FETCH.update(self.old[0])
        P._now, P.gaps = self.old[1], self.old[2]
        for k in ("GAMEFORGE_PROBE_DIR", "GAMEFORGE_CASES_DIR", "GAMEFORGE_PROBE_SLEEP", "GAMEFORGE_PROBE_BG",
                  "GAMEFORGE_PROBE_SUMMARIZER"):
            os.environ.pop(k, None)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def by_title(self, part):
        return next(c for c in P.load()["items"].values() if part.lower() in c["title"].lower())

    def test_gaps_from_plan(self):
        names = [g["gap"] for g in self.gaps]
        self.assertIn("动画升级", names)
        self.assertIn("3D 风格", names)
        self.assertIn("输入适配", names)
        self.assertNotIn("音乐音效", names)                 # nothing about audio is open in this plan
        self.assertIn("纯代码 3D/动画/特效", names)           # the user's fixed focus is always there

    def test_classify(self):
        raw = P._gh_raw(GH["items"][0])                   # fjord-flight: Claude-made, all code, browser
        c = P.classify(raw)
        self.assertEqual(c["kind"], "work")
        self.assertTrue(c["code_native"])
        self.assertIn("Claude", c["llm"])
        ui = P.classify(P._gh_raw(next(i for i in GH["items"] if i["full_name"] == "govizlora/oyn")))
        self.assertFalse(ui["code_native"])               # a shader UI library is not game content
        self.assertEqual(ui["kind"], "tool")
        m = P.classify(P._hn_raw(HN["shader"]["hits"][0]))  # "The 10 Levels of Shader Math"
        self.assertEqual(m["kind"], "method")
        self.assertTrue(m["code_native"])

    def test_scan_ranks_code_native_first(self):
        r = P.scan(sources=["github", "hn"], queries={"github": ["x"], "hn": [k for k in HN if not k.startswith("_")]},
                   days=90)
        self.assertEqual(r["errors"], [])
        db = P.load()
        self.assertEqual(len(db["items"]), 6 + 16)        # 6 repos + 16 HN stories, none duplicated
        fj, atl = self.by_title("fjord-flight"), self.by_title("atlantis")
        ui, tesla = self.by_title("oyn"), self.by_title("tesla")
        self.assertGreaterEqual(min(fj["total"], atl["total"]), 80)
        self.assertEqual(fj["grade"], "A")
        self.assertLess(ui["total"], fj["total"] - 15)
        self.assertEqual(tesla["grade"], "C")              # off-topic search noise stays at the bottom
        self.assertLess(tesla["total"], 50)
        simcity = self.by_title("SimCity")
        self.assertTrue(simcity["code_native"] and "Claude" in simcity["llm"])
        self.assertGreater(simcity["total"], self.by_title("RoadRash")["total"])   # LLM-made code-native first

    def test_hn_story_about_repo_merges(self):
        HN["_merge"] = {"hits": [{"objectID": "1", "title": "Show HN: Atlantis in one HTML file",
                                  "url": "https://github.com/Noniv/atlantis", "points": 300, "num_comments": 80,
                                  "created_at": "2026-11-22T00:00:00Z"}]}
        try:
            P.scan(sources=["github", "hn"], queries={"github": ["x"], "hn": ["_merge"]}, days=90)
        finally:
            HN.pop("_merge")
        db = P.load()
        atl = [c for c in db["items"].values() if "atlantis" in c["url"].lower()]
        self.assertEqual(len(atl), 1)
        self.assertEqual(atl[0]["signals"].get("hn_points"), 300)

    def test_add_link_update_and_rescan_keeps_state(self):
        c = P.add("https://github.com/hxtnv/citygen", note="程序化城市，想用在塔防地图")
        self.assertEqual(c["id"], "P001")
        self.assertTrue(c["user_pick"] and c["code_native"])
        self.assertIn("model", c["subtypes"])
        self.assertEqual(c["license"], "MIT")
        base = c["total"]
        c = P.update("P001", scores={"quality": 5}, highlight="一个种子生成整座城：路网、路口、街区、建筑全是代码")
        self.assertGreater(c["total"], base)
        self.assertEqual(c["manual"], {"quality": 5})
        P.update("https://github.com/hxtnv/citygen", status="待深挖")
        P.scan(sources=["github"], queries=["x"], days=90)
        c = P.load()["items"]["P001"]
        self.assertEqual(c["status"], "待深挖")             # a rescan refreshes signals, never the user's state
        self.assertEqual(c["manual"], {"quality": 5})
        self.assertTrue(c["highlight"].startswith("一个种子"))
        self.assertIn("塔防", c["note"])
        with self.assertRaises(ValueError):
            P.update("P001", status="乱写")
        with self.assertRaises(ValueError):
            P.update("P999", status="放弃")

    def test_add_web_page_and_keyword(self):
        c = P.add("https://example-blog.dev/fire", note="")
        self.assertEqual(c["kind"], "method")
        self.assertTrue(c["code_native"])
        self.assertIn("vfx", c["subtypes"])
        off = P.add("https://unreachable.example/x", note="朋友圈看到的一个纯代码火焰特效")
        self.assertEqual(off["title"], "unreachable.example")
        self.assertTrue(off["code_native"])                # the user's words still classify it
        r = P.add("three.js")
        self.assertEqual(r["keyword"], "three.js")
        self.assertGreater(r["found"], 0)

    def test_hn_link_to_repo(self):
        HN["_item"] = {"hits": [{"objectID": "777", "title": "Show HN: Fjord flight", "points": 120, "num_comments": 40,
                                 "url": "https://github.com/StarKnightt/fjord-flight", "created_at": "2026-12-03T00:00:00Z"}]}
        try:
            c = P.add("https://news.ycombinator.com/item?id=777")
        finally:
            HN.pop("_item")
        self.assertEqual(c["key"], "gh:starknightt/fjord-flight")
        self.assertEqual(c["signals"]["hn_points"], 120)
        self.assertEqual(c["signals"]["stars"], 31)

    def test_brief_pick_convert(self):
        P.scan(sources=["github", "hn"], queries={"github": ["x"], "hn": [k for k in HN if not k.startswith("_")]},
               days=90)
        b = P.brief(days=7)
        md = b["markdown"]
        self.assertIn("纯代码建模 / 动画 / 特效（高优先）", md)
        self.assertLess(md.index("高优先"), md.index("## 作品"))
        self.assertNotIn("Tesla", md)                      # grade C is left out when there is enough B/A
        fj = self.by_title("fjord-flight")["id"]
        text = Path(b["path"]).read_text().replace(f"- [ ] **{fj}**", f"- [x] **{fj}**")
        Path(b["path"]).write_text(text)
        self.assertEqual(P.pick(brief_path=b["path"])["picked"], [fj])
        self.assertEqual(P.load()["items"][fj]["status"], "待深挖")
        r = P.convert(fj, hook="全代码的电影感峡湾飞行")
        case = json.loads(Path(r["case"], "case.json").read_text())
        self.assertEqual(case["license"], "MIT")
        self.assertTrue(case["license_verdict"].startswith("✅"))
        self.assertIn("好在哪里", Path(r["report"]).read_text())
        self.assertEqual(P.load()["items"][fj]["status"], "拆解中")
        agpl = self.by_title("guizang")
        self.assertTrue(P._license_verdict(agpl).startswith("⚠️"))

    def test_studio_overview_and_actions(self):
        sys.path.insert(0, str(ROOT / "gameforge" / "studio"))
        import server as S                                   # the 探针 page's API goes through probe_action
        r = S.probe_action("add", {"ref": "https://github.com/Noniv/atlantis", "note": "单文件 WebGPU"})
        pid = r["card"]["id"]
        S.probe_action("brief", {"days": 7})
        o = P.overview()
        self.assertEqual(o["count"]["待看"], 1)
        self.assertEqual(o["code_native"], 1)
        self.assertEqual(o["briefs"][0]["items"], [{"id": pid, "ticked": False}])
        self.assertEqual(S.probe_action("pick", {"ids": [pid]})["picked"], [pid])
        S.probe_action("convert", {"id": pid})
        self.assertEqual(P.overview()["count"]["拆解中"], 1)
        with self.assertRaises(ValueError):
            S.probe_action("add", {"ref": " "})
        with self.assertRaises(ValueError):
            S.probe_action("nope", {})

    def test_empty_library_opens(self):
        # first run on a machine: no probe folder at all → the 探针 page gets an empty library, not an error
        self.assertFalse((self.tmp / "probe").exists())
        o = P.overview()
        self.assertEqual(o["items"], [])
        self.assertEqual(sum(o["count"].values()), 0)
        self.assertEqual(o["briefs"], [])
        self.assertTrue(o["db"].endswith("probe.json"))

    def test_broken_library_file_is_set_aside(self):
        d = self.tmp / "probe"
        d.mkdir()
        (d / "probe.json").write_text("{not json")
        (d / "config.json").write_text("")
        o = P.overview()
        self.assertEqual(o["items"], [])
        self.assertEqual(len(list(d.glob("probe.bad-*.json"))), 1)       # kept for a human, not deleted
        self.assertEqual(P.config()["sources"], ["github", "hn"])

    def test_studio_http_probe_and_health(self):
        # through the real handler: /api/probe answers JSON on an empty library; /api/health reports a fresh process
        import json as _json
        import threading
        import urllib.request
        from http.server import ThreadingHTTPServer
        sys.path.insert(0, str(ROOT / "gameforge" / "studio"))
        import server as S
        srv = ThreadingHTTPServer(("127.0.0.1", 0), S.H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        try:
            o = _json.loads(urllib.request.urlopen(base + "/api/probe", timeout=10).read())
            self.assertEqual(o["items"], [])
            self.assertIn("待看", o["count"])
            hz = _json.loads(urllib.request.urlopen(base + "/api/health", timeout=10).read())
            self.assertTrue(hz["ok"])
            self.assertFalse(hz["stale"])
            S.CODE_AT_START -= 100                              # as if the code on disk changed after start
            self.assertTrue(S.health()["stale"])
            S.CODE_AT_START += 100
        finally:
            srv.shutdown()
            srv.server_close()

    def test_play_links(self):
        # the user's example: homepage on GitHub Pages, README with a "Live Studio" link, badges and images to skip
        readme = ("[![stars](https://img.shields.io/x.svg)](https://github.com/a/b) · [**Live 60fps Studio ↗**]"
                  "(https://kaomei.github.io/explainer-video/) · [Quick Start](#quick-start)\n"
                  "<a href=\"https://kaomei.github.io/explainer-video/\"><img src=\"https://kaomei.github.io/x/hero.webp\"/></a>\n"
                  "Try the [online demo](https://explainer.example.com/play) or on [itch](https://kaomei.itch.io/fjord). "
                  "Video: [trailer](https://youtu.be/abc). Pen: https://codepen.io/kaomei/pen/xyz\n"
                  "[Docs](https://docs.example.com) ![shot](https://kaomei.github.io/explainer-video/shot.png)")
        raw = {"source": "github", "url": "https://github.com/kaomei/explainer-video", "title": "kaomei/explainer-video",
               "homepage": "https://kaomei.github.io/explainer-video/", "has_pages": True}
        got = P.play_links(raw, readme)
        urls = [p["url"] for p in got]
        self.assertEqual(urls[0], "https://kaomei.github.io/explainer-video/")
        self.assertEqual(got[0]["label"], "GitHub Pages")
        self.assertIn("https://explainer.example.com/play", urls)             # link text says demo
        self.assertIn("https://kaomei.itch.io/fjord", urls)
        self.assertNotIn("https://docs.example.com", urls)                    # plain docs link is not a play link
        self.assertFalse(any("youtu" in u or "shields" in u or u.endswith(".png") for u in urls))
        self.assertEqual(len(urls), len(set(urls)))                           # the Pages URL is listed once
        # a repo with Pages switched on but no homepage still gets its Pages URL; a docs homepage is only 项目主页
        got = P.play_links({"source": "github", "title": "Foo/bar", "has_pages": True, "homepage": "https://bar.dev"}, "")
        self.assertEqual(got[0]["url"], "https://foo.github.io/bar/")
        self.assertTrue(got[-1].get("home"))
        self.assertEqual(P.play_links({"source": "github", "title": "foo/foo.github.io", "has_pages": True}, "")[0]["url"],
                         "https://foo.github.io/")
        self.assertEqual(P.play_kind("https://huggingface.co/spaces/a/b"), "Hugging Face Space")
        self.assertEqual(P.play_kind("https://huggingface.co/a/b"), "")
        self.assertEqual(P.play_kind("https://itch.io/games"), "")

    def test_readme_intro_and_scores_use_play_links(self):
        md = ("<div align=center>\n[![x](y)](z)\n# Explainer Video\n\n**Motion graphics and 3D worlds, written entirely in code.**\n\n"
              "```bash\nnpm i\n```\n100 deterministic templates in `Three.js` for **Claude Code**.\n")
        intro = P._readme_intro(md)
        self.assertTrue(intro.startswith("Motion graphics and 3D worlds"))
        self.assertNotIn("npm i", intro)
        raw = P._gh_raw(GH["items"][0])
        raw["homepage"], raw["readme"] = "", "See the [live demo](https://foo.vercel.app)."
        c = P.card(raw, self.gaps, NOW)
        self.assertEqual(c["play"][0]["url"], "https://foo.vercel.app")
        self.assertIn("可直接试玩（Vercel）", c["why"]["repro"])
        self.assertEqual(c["summary_src"], "rule")
        self.assertIn("可以直接在浏览器里打开：Vercel", c["summary"])
        raw2 = P._gh_raw(GH["items"][0])
        raw2["homepage"], raw2["readme"] = "https://docs.example.org", ""
        c2 = P.card(raw2, self.gaps, NOW)
        self.assertNotIn("可直接试玩", c2["why"]["repro"])                     # a plain homepage is not a demo
        self.assertIn("有项目主页", c2["why"]["quality"])

    def test_enrich_summary_and_manual_fields_survive_rescan(self):
        calls = []

        def fake(items):
            calls.append([i["id"] for i in items])
            return "好的：" + json.dumps({i["id"]: f"这是 {i['title']} 的中文概要。" for i in items}, ensure_ascii=False)
        P.SUMMARIZERS["fake"] = fake
        os.environ["GAMEFORGE_PROBE_SUMMARIZER"] = "fake"
        try:
            P.scan(queries=["threejs"], sources=["github"], days=30, gap_list=self.gaps)
            r = P.enrich()
            self.assertEqual(r["summarizer"], "fake")
            self.assertEqual(len(calls), (len(r["checked"]) + 7) // 8)          # batches of 8
            card = self.by_title("fjord")
            self.assertTrue(card["summary"].startswith("这是 "))
            pid = card["id"]
            P.update(pid, play_url="https://fjord.example.com/play")
            P.scan(queries=["threejs"], sources=["github"], days=30, gap_list=self.gaps)   # rescan keeps both
            card = P.load()["items"][pid]
            self.assertEqual(card["summary_src"], "fake")
            self.assertEqual(card["play"][0]["url"], "https://fjord.example.com/play")
            self.assertEqual(P.enrich()["checked"], [])                          # nothing left to do
            P.update(pid, summary="手写概要")
            self.assertEqual(P.load()["items"][pid]["summary_src"], "manual")
            with self.assertRaises(ValueError):
                P.update(pid, play_url="javascript:alert(1)")
            self.assertIn("▶ 试玩", P.brief(30)["markdown"])
        finally:
            P.SUMMARIZERS.pop("fake", None)

    def test_enrich_without_summarizer_says_what_to_do(self):
        P.scan(queries=["threejs"], sources=["github"], days=30, gap_list=self.gaps)
        r = P.enrich()
        self.assertEqual(r["summarized"], [])
        self.assertIn("probe_update summary", r["next"])
        os.environ["GAMEFORGE_PROBE_SUMMARIZER"] = "nope"
        self.assertIn("nope：没有这个概要服务", P.enrich(force=True)["errors"])

    def test_tools_registered(self):
        tools.load_all()
        for name in ("probe_add", "probe_scan", "probe_list", "probe_update", "probe_brief", "probe_weekly",
                     "probe_pick", "probe_convert", "probe_gaps", "probe_enrich"):
            self.assertIn(name, tools.TOOLS)
        res = tools.call("probe_list", {"code_native": True})
        self.assertEqual(res["count"], 0)


if __name__ == "__main__":
    unittest.main()
