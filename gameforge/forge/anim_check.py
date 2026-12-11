"""Animation craft checks on a character's voxel spec (forge/char.py build_spec): the rules of 阶段 C2.

  - 跳跃、下落至少 4 帧，落地至少 3 帧
  - 每个动画相邻两帧的姿势不完全相同（没有“卡住”的帧）
  - 攻击有预备（出手前先反方向蓄力 ≥ 20°）和跟随（出手后越过终点 ≥ 10° 再收回，出手后还有 ≥ 2 帧）
  - 跳跃第一帧下蹲（预备），落地第一帧压低（缓冲）
  - 次级动作：待机和走/跑里，头（或围巾）的摆动比身体晚至少一帧

char.render writes the result to <name>_anim_check.txt next to the sprite, so the QA 资产 gate reads it.
"""
import numpy as np

from .core import Report

MIN_FRAMES = {"jump": 4, "fall": 4, "land": 3}
PRIMARY = ("arm_r", "weapon")


def _pose(keys, f):
    from .voxel import _interp
    rot, pos = _interp(keys, f)
    return np.concatenate([rot, pos])


def _series(anim, part, comp):
    keys = anim["keys"].get(part)
    if not keys:
        return None
    n = anim["frames"]
    return np.array([_pose(keys, f)[comp] for f in range(n)])


def _main_axis(anim, part):
    """The rotation axis (0..2) along which the part moves the most."""
    keys = anim["keys"].get(part) or []
    rots = np.array([k[1].get("rot", [0, 0, 0]) for k in keys], float)
    if len(rots) < 2:
        return 0
    return int(np.argmax(rots.max(0) - rots.min(0)))


def anticipation_follow(anim):
    """(has anticipation, has follow-through, detail) for a strike animation."""
    part = next((p for p in PRIMARY if p in anim["keys"] and p != "weapon"), None) or next(iter(anim["keys"]))
    ax = _main_axis(anim, part)
    s = _series(anim, part, ax)
    n = len(s)
    if n < 3:
        return False, False, "帧数太少"
    d = np.diff(s)
    k = int(np.argmax(np.abs(d)))                      # the strike: biggest change between two frames
    sign = np.sign(d[k])
    before = s[: k + 1]
    wind = float(s[0] - before.min()) if sign > 0 else float(before.max() - s[0])   # moved against the strike first
    peak = s[k + 1:].max() if sign > 0 else s[k + 1:].min()
    over = abs(float(peak - s[-1]))
    after = n - 1 - (k + 1)
    return wind >= 20, over >= 10 and after >= 2, f"{part} 蓄力 {wind:.0f}°，出手在第 {k}→{k + 1} 帧，越过终点 {over:.0f}°，之后还有 {after} 帧"


def _extreme_frame(s):
    return int(np.argmax(np.abs(s - s[0]))) if s is not None and len(s) else None


def secondary_lag(anim):
    """Does the head or scarf reach its extreme at least one frame after the torso / root does?"""
    best = None
    for prim in ("torso", "root"):
        if prim not in anim["keys"]:
            continue
        for comp in range(6):
            ps = _series(anim, prim, comp)
            if ps is None or np.ptp(ps) < 0.4:
                continue
            fp = _extreme_frame(ps)
            for sec in ("head", "scarf", "hair"):
                if sec not in anim["keys"]:
                    continue
                for c2 in range(6):
                    ss = _series(anim, sec, c2)
                    if ss is None or np.ptp(ss) < 0.4:
                        continue
                    lag = (_extreme_frame(ss) - fp) % anim["frames"]
                    if lag >= 1:
                        return True, f"{sec} 比 {prim} 晚 {lag} 帧到位"
                    best = f"{sec} 与 {prim} 同帧到位"
    return False, best or "没有会动的头或围巾"


def check(spec, rep=None):
    rep = rep or Report(f"anim:{spec.get('name', '?')}")
    anims = spec.get("anims", {})
    for name, need in MIN_FRAMES.items():
        if name in anims:
            rep.check(f"{name} 至少 {need} 帧", anims[name]["frames"] >= need, f"{anims[name]['frames']} 帧")
    stuck = []
    for name, a in anims.items():
        n = a["frames"]
        poses = [np.concatenate([_pose(k, f) for k in a["keys"].values()]) if a["keys"] else np.zeros(1) for f in range(n)]
        same = [f for f in range(1, n) if np.allclose(poses[f], poses[f - 1], atol=0.05)]
        if n > 1 and same:
            stuck.append(f"{name} 第 {same[0]} 帧")
    rep.check("相邻帧姿势不重复", not stuck, "、".join(stuck))
    if "attack" in anims:
        ant, fol, det = anticipation_follow(anims["attack"])
        rep.check("攻击有预备（反向蓄力）", ant, det)
        rep.check("攻击有跟随（越过终点再收回）", fol, det)
    if "jump" in anims and "root" in anims["jump"]["keys"]:
        z = _series(anims["jump"], "root", 5)
        rep.check("跳跃先下蹲", z[0] < -0.4, f"第 0 帧身体高度 {z[0]:+.1f}")
    if "land" in anims and "root" in anims["land"]["keys"]:
        z = _series(anims["land"], "root", 5)
        rep.check("落地有缓冲", z[0] < -0.4 and abs(z[-1]) < 0.3, f"第 0 帧 {z[0]:+.1f}，末帧 {z[-1]:+.1f}")
    for name in ("idle", "walk", "run"):
        if name in anims:
            ok, det = secondary_lag(anims[name])
            rep.check(f"{name} 有次级动作（头或围巾滞后）", ok, det)
    return rep
