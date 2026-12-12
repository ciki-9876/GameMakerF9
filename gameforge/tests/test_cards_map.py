"""Branching map for card games (D1, SYS-MAP): map_stats in Node keeps the generator's promises over many seeds, the
beat chart rows rise, breathe before the boss and end on it, and the LEVEL doc it writes parses with a pacing sim."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "gameforge"))
from forge import cards_map, web_tools  # noqa: E402

PROJECT = "ember_spire"


@unittest.skipUnless(web_tools.node_bin() and (web_tools.web_dir(PROJECT) / "tests" / "map_stats.mjs").exists(),
                     "needs node and the 烬塔 web build")
class MapStats(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = cards_map.stats(PROJECT, 60)

    def test_generator_promises(self):
        d = self.d
        self.assertEqual(d["problems"], 0)
        self.assertEqual(d["elite_fork"], d["seeds"])
        self.assertEqual(d["camp_shop"], d["seeds"])

    def test_beat_shape(self):
        rows = cards_map.beats_rows(self.d)
        self.assertEqual(rows[-1]["content"], "首领")
        self.assertEqual(rows[-1]["intensity"], max(r["intensity"] for r in rows))
        self.assertLessEqual(rows[-2]["intensity"], 2)                 # campfires before the boss
        mids = [r["intensity"] for r in rows[1:-2]]
        self.assertGreater(mids[-1], mids[0])                          # tension rises up the floor (ramp)

    def test_doc_parses(self):
        rows = cards_map.beats_rows(self.d)
        text = cards_map.doc_text(PROJECT, 1, self.d, rows)
        self.assertIn("```data table=beats", text)
        self.assertIn("```sim name=floor1-pacing kind=pacing", text)
        self.assertIn("## 节奏", text)

    def test_bots_differ(self):
        b = self.d["bots"]
        self.assertGreater(b["smart"]["win"], b["random"]["win"] + 0.2)
        self.assertGreater(b["smart"]["elites"], b["random"]["elites"])


if __name__ == "__main__":
    unittest.main()
