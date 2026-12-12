"""Scene identity (C3): every side-view theme has its own landform, skyline shapes, ground texture, props and weather;
each kit still passes its pixel / seam checks; the theme board says every pair is distinguishable and catches a copy."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "gameforge"))
from forge import side_kit as K  # noqa: E402
from forge.core import Style  # noqa: E402

ST = Style.load("ember")


class Themes(unittest.TestCase):
    def test_every_kit_passes_its_checks(self):
        with tempfile.TemporaryDirectory() as d:
            for th in K.THEMES:
                with self.subTest(theme=th):
                    _, rep = K.render_kit(Path(d) / th, th)
                    self.assertTrue(rep.passed, rep.text())

    def test_themes_are_distinguishable(self):
        _, rep = K.theme_board()
        self.assertTrue(rep.passed, rep.text())
        weathers = {K.THEMES[t]["weather"] for t in K.THEMES}
        self.assertTrue({"rain", "snow", "dust"} <= weathers)
        self.assertEqual(len({K.THEMES[t]["texture"] for t in K.THEMES}), len(K.THEMES))
        self.assertEqual(len({K.THEMES[t]["shape"]["mid"] for t in K.THEMES}), len(K.THEMES))

    def test_a_copied_theme_is_caught(self):
        K.THEMES["meadow_copy"] = dict(K.THEMES["meadow"])
        try:
            _, rep = K.theme_board(themes=["meadow", "meadow_copy", "desert"])
            self.assertFalse(rep.passed)
            self.assertIn("meadow/meadow_copy", rep.text())
        finally:
            K.THEMES.pop("meadow_copy")

    def test_ground_textures_differ(self):
        tiles = {t: np.array(K.terrain_tile(ST, K.THEMES[t], 15, 0)) for t in K.THEMES}
        sig = {t: (np.array(np.unique(a[..., :3].reshape(-1, 3), axis=0).shape[0]), a[..., :3].std()) for t, a in tiles.items()}
        names = list(tiles)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                self.assertFalse(np.array_equal(tiles[a], tiles[b]), f"{a} vs {b}")
        self.assertTrue(all(s[1] > 0 for s in sig.values()))

    def test_themed_props_and_cavern_has_no_sun(self):
        dm, _ = K.decor_atlas(ST, "meadow")
        dd, _ = K.decor_atlas(ST, "desert")
        self.assertFalse(np.array_equal(np.array(dm), np.array(dd)))
        sky = np.array(K.parallax(ST, "cavern")["parallax_sky"])[..., :3]
        sun = np.array([int(K.THEMES["cavern"]["sun"][i:i + 2], 16) for i in (0, 2, 4)])
        self.assertFalse((np.abs(sky - sun).sum(-1) == 0).any())


if __name__ == "__main__":
    unittest.main()
