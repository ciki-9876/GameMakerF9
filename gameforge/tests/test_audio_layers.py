"""Audio (C4): layered music stems that loop together and grow louder per state, theme motif reuse across songs,
sound-effect variants, loudness targets and the loudness check that QA reads."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "gameforge"))
from forge import music, sfx  # noqa: E402
from forge.core import Report  # noqa: E402

TITLE = {"name": "music_title", "bpm": 80, "key": "D", "mode": "major", "seed": 5, "feel": "calm",
         "sections": {"A": {"chords": ["I", "vi", "IV", "V", "I", "vi", "ii", "V"], "bass": "half", "drums": "none", "arp": True},
                      "B": {"chords": ["IV", "V", "iii", "vi", "IV", "V", "IV", "V"], "bass": "half", "drums": "soft"}},
         "form": ["A", "B", "A'"]}
LEVEL = {"name": "music_level", "bpm": 112, "key": "D", "mode": "major", "seed": 9, "feel": "explore",
         "sections": {"A": {"chords": ["I", "V", "vi", "IV", "I", "V", "IV", "V"], "bass": "pulse", "drums": "walk"},
                      "B": {"chords": ["vi", "IV", "I", "V", "vi", "IV", "ii", "V"], "bass": "walk", "drums": "drive", "arp": True}},
         "form": ["A", "B", "A'"], "layers": True, "motif_from": "music_title"}


class Music(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.d = Path(cls.tmp.name)
        cls.songs, cls.reps = music.render_all([LEVEL, TITLE], cls.d)      # source of the motif is rendered first

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_all_checks_pass(self):
        for r in self.reps:
            self.assertTrue(r.passed, r.text())
        self.assertEqual([s["name"] for s in self.songs], ["music_title", "music_level"])

    def test_stems_loop_together_and_sum_to_the_song(self):
        lv = next(s for s in self.songs if s["name"] == "music_level")
        self.assertEqual(set(lv["layers"]), {"base", "melody", "drive"})
        self.assertEqual(lv["states"]["calm"], ["music_level_base"])
        ys = [sfx.read_wav(self.d / f"{f}.wav") for f in lv["layers"].values()]
        self.assertEqual(len({len(y) for y in ys}), 1)
        mix = sfx.read_wav(self.d / "music_level.wav")
        self.assertEqual(len(mix), len(ys[0]))
        self.assertLessEqual(float(np.abs(sum(ys)).max()), 0.95)

    def test_motif_is_reused(self):
        meta = json.loads((self.d / "music.json").read_text())
        self.assertEqual(meta["motifs"]["music_level"]["rhythm"], meta["motifs"]["music_title"]["rhythm"])
        self.assertEqual(meta["motifs"]["music_level"]["steps"], meta["motifs"]["music_title"]["steps"])

    def test_music_hits_its_loudness_target(self):
        for s in ("music_title", "music_level"):
            self.assertAlmostEqual(sfx.loudness(sfx.read_wav(self.d / f"{s}.wav")), sfx.TARGET["music"], delta=1.0)


class Effects(unittest.TestCase):
    def test_variants_differ_and_match_loudness(self):
        with tempfile.TemporaryDirectory() as d:
            rep = Report("t")
            files, var = sfx.render_set([{"name": "jump", "preset": "jump", "variants": 3}, "ui_click", "land"], d, rep)
            sfx.write_sfx_meta(d, files, var)
            self.assertTrue(rep.passed, rep.text())
            self.assertEqual(var, {"jump": 3})
            ys = [sfx.read_wav(Path(d) / f"jump{s}.wav") for s in ("", "_v1", "_v2", "_v3")]
            self.assertEqual(len({y[:400].tobytes() for y in ys}), 4)                 # four different takes
            lr, levels = sfx.loudness_check(d)
            self.assertTrue(lr.passed, lr.text())
            self.assertLess(levels["land"], levels["jump"])                 # a landing is quieter than a jump
            self.assertEqual(json.loads((Path(d) / "sfx.json").read_text())["variants"], {"jump": 3})

    def test_loudness_check_catches_a_hot_sound_and_a_drifting_variant(self):
        with tempfile.TemporaryDirectory() as d:
            rep = Report("t")
            files, var = sfx.render_set([{"name": "coin", "preset": "coin", "variants": 2}], d, rep)
            sfx.write_sfx_meta(d, files, var)
            sfx.write_wav(sfx.read_wav(Path(d) / "coin_v2.wav") * 0.3, Path(d) / "coin_v2.wav")     # 10 dB quieter
            y = sfx.synth(dict(sfx.PRESETS["death"]))                                              # old -1 dBFS peak render
            sfx.write_wav(y, Path(d) / "death.wav")
            lr, _ = sfx.loudness_check(d)
            fails = " ".join(i["check"] + i["detail"] for i in lr.items if not i["ok"])
            self.assertIn("coin_v2", fails)
            self.assertIn("death", fails)

    def test_build_audio_for_a_project(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "p"
            (root / "specs" / "music").mkdir(parents=True)
            (root / "specs" / "sfx.json").write_text(json.dumps(["jump", {"name": "hit", "preset": "hit", "variants": 2}]))
            (root / "specs" / "music" / "title.json").write_text(json.dumps(TITLE))
            reps = sfx.build_audio(root)
            self.assertTrue(all(r.passed for r in reps), "\n".join(r.text() for r in reps))
            self.assertTrue((root / "assets" / "sfx" / "loudness_check.txt").exists())
            self.assertTrue((root / "assets" / "sfx" / "hit_v2.wav").exists())


if __name__ == "__main__":
    unittest.main()
