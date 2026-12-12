"""Pure-art style samples: every catalog style has a built sample, the picker info points at files that exist,
placeholders are only the cloud styles, /gf/ serving stays inside its roots, and the studio serves the route."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "gameforge"))
from forge import art_style as ART, style_samples as S, tools  # noqa: E402


class StyleSamples(unittest.TestCase):
    def test_every_style_has_a_sample(self):
        for sid in ART.STYLES:
            with self.subTest(style=sid):
                inf = S.info(sid)
                self.assertIsNotNone(inf, f"{sid} has no sample.json — run style_sample rebuild")
                self.assertTrue(inf["images"], sid)
                for url in inf["images"] + ([inf["live"]] if inf["live"] else []):
                    self.assertTrue(url.startswith("/gf/samples/"), url)
                    self.assertIsNotNone(S.gf_file(url[len("/gf/"):]), url)
                self.assertTrue(inf["caption"])

    def test_placeholders_are_only_cloud_styles(self):
        ph = {sid for sid in ART.STYLES if S.info(sid)["placeholder"]}
        self.assertEqual(ph, {"realistic", "anime"})
        self.assertIsNotNone(S.info("painted")["live"])
        self.assertIsNotNone(S.info("tsl")["live"])

    def test_catalog_carries_sample(self):
        cat = {s["id"]: s for s in ART.catalog("web")}
        self.assertIn("sample", cat["pixel"])
        self.assertTrue(cat["pixel"]["sample"]["images"])

    def test_gf_file_stays_inside_roots(self):
        for bad in ["../etc/passwd", "samples/../../forge/probe.py", "samples/", "nope/x.js", "kits/../../README.md", ""]:
            with self.subTest(rel=bad):
                self.assertIsNone(S.gf_file(bad))
        self.assertIsNotNone(S.gf_file("kits/painted.js"))
        self.assertEqual(S.gf_type(Path("a.html")), "text/html; charset=utf-8")
        self.assertEqual(S.gf_type(Path("a.js")), "text/javascript")

    def test_tool_registered_and_reads(self):
        tools.load_all()
        self.assertIn("style_sample", tools.TOOLS)
        r = tools.TOOLS["style_sample"]["handler"]({"style": "toon"})
        self.assertIn("toon", str(r))


if __name__ == "__main__":
    unittest.main()
