"""Animation craft rules (C2): jump/fall ≥ 4 frames, land, anticipation and follow-through, secondary motion; the
presets pass, the old two-frame jump fails, char.render writes <name>_anim_check.txt for humanoids only."""
import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "gameforge"))
from forge import anim_check, char  # noqa: E402

HERO = json.loads((ROOT / "gameforge/templates/genres/platformer/specs/char/hero.json").read_text())


def fails(rep):
    return {i["check"] for i in rep.items if not i["ok"]}


class AnimCheck(unittest.TestCase):
    def test_platformer_hero_preset_passes(self):
        r = dict(HERO, weapon="sword", anims=HERO["anims"] + ["attack"])
        rep = anim_check.check(char.build_spec(r))
        self.assertFalse(fails(rep), rep.text())
        spec = char.build_spec(r)
        self.assertEqual([spec["anims"][a]["frames"] for a in ("jump", "fall", "land")], [4, 4, 3])

    def test_broken_animations_are_caught(self):
        spec = char.build_spec(dict(HERO, weapon="sword", anims=HERO["anims"] + ["attack"]))
        bad = copy.deepcopy(spec)
        bad["anims"]["jump"]["frames"] = 2
        bad["anims"]["jump"]["keys"]["root"] = [[0, {"pos": [0, 0, 0]}], [1, {"pos": [0, 0, 1]}]]
        arm = bad["anims"]["attack"]["keys"]["arm_r"]             # strike with no wind-up and no overshoot
        bad["anims"]["attack"]["keys"]["arm_r"] = [[0, {"rot": [0, 0, 0]}], [3, {"rot": [70, 0, 0]}], [6, {"rot": [70, 0, 0]}]]
        bad["anims"]["idle"]["keys"].pop("head")
        bad["anims"]["idle"]["keys"].pop("scarf", None)
        bad["anims"]["land"]["keys"]["root"] = [[0, {"pos": [0, 0, 0]}], [2, {"pos": [0, 0, 0]}]]
        f = fails(anim_check.check(bad))
        for want in ("jump 至少 4 帧", "攻击有预备（反向蓄力）", "攻击有跟随（越过终点再收回）", "跳跃先下蹲",
                     "idle 有次级动作（头或围巾滞后）", "落地有缓冲"):
            self.assertIn(want, f)
        self.assertTrue(arm)

    def test_stuck_frames_are_caught(self):
        spec = char.build_spec(dict(HERO))
        spec["anims"]["run"]["keys"] = {"root": [[0, {"pos": [0, 0, 0]}], [6, {"pos": [0, 0, 0]}]]}
        self.assertIn("相邻帧姿势不重复", fails(anim_check.check(spec)))

    def test_every_humanoid_recipe_in_the_workshop_passes(self):
        for f in sorted(list(ROOT.glob("projects/*/specs/char/*.json")) + list(ROOT.glob("gameforge/templates/genres/*/specs/char/*.json"))):
            try:
                r = json.loads(f.read_text())
            except ValueError:
                continue
            if r.get("rig", "humanoid") not in ("humanoid", "skeleton") or "name" not in r:
                continue
            with self.subTest(recipe=str(f.relative_to(ROOT))):
                self.assertFalse(fails(anim_check.check(char.build_spec(r))))

    def test_render_writes_anim_report_for_humanoids_only(self):
        d = Path(tempfile.mkdtemp())
        try:
            char.render(dict(HERO, anims=["idle", "jump", "fall", "land"]), d / "hero")
            self.assertNotIn("[FAIL]", (d / "hero" / "hero_anim_check.txt").read_text())
            char.render({"name": "slime", "rig": "slime", "dirs": 1, "anims": ["idle"]}, d / "slime")
            self.assertFalse((d / "slime" / "slime_anim_check.txt").exists())
        finally:
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
