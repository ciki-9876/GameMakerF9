"""Character builder: parametric voxel rigs + animation presets -> 8-direction pixel sprite sheets.

A character recipe (JSON) is small; the builder expands it into a full voxel spec (parts, pivots, anims) and
renders it with forge.voxel. Recipe fields:
{
  "name": "hero", "rig": "humanoid" | "slime" | "bat" | "skeleton",
  "colors": {"skin": "skin:3", "hair": "brown:1", "shirt": "blue:2", "pants": "grey:2", "boots": "brown:1",
             "eye": "grey:0", "accent": "gold:3"},
  "hair": "short" | "long" | "hood" | "helmet" | "bald", "weapon": "sword" | "staff" | "gun" | "none",
  "build": "normal" | "stout" | "tall", "head": "dino" (optional head shape; replaces the face and hair),
  "anims": ["idle", "walk", "attack", "hurt", "death", "roll"], "dirs": 8,      # side view also: run, jump, fall, land
  "view": "topdown" | "side"      # side: platformer sprites, dirs e/w, low camera; adds run/jump/fall anims
}
"""
import copy

ANIM_FPS = {"idle": 6, "walk": 10, "attack": 14, "hurt": 10, "death": 10, "roll": 14, "cast": 10,
            "run": 14, "jump": 10, "fall": 10, "land": 12}
SIDE_PROJECTION = {"kind": "oblique", "ky": 0.3, "kz": 1.0}   # platformer: mostly profile, a sliver of top


def _b(x0, y0, z0, x1, y1, z1, m):
    return {"box": [x0, y0, z0, x1, y1, z1], "m": m}


def humanoid(r):
    c = {"skin": "skin:3", "hair": "brown:1", "shirt": "blue:2", "pants": "grey:2", "boots": "brown:1",
         "eye": "grey:0", "accent": "gold:3", "metal": "grey:5", "wood": "brown:2"}
    c.update(r.get("colors", {}))
    mats = {k: v for k, v in c.items()}
    mats["shirt"] = {"c": c["shirt"]}
    mats["eye"] = {"c": c["eye"], "glow": True}
    build = r.get("build", "normal")
    tw = {"stout": 8, "giant": 11}.get(build, 7)    # torso width
    leg_h = {"tall": 5, "giant": 5}.get(build, 3)
    torso_h = 8 if build == "giant" else 5
    aw = 2 if build == "giant" else 1               # arm thickness
    z_hip = leg_h + 1
    z_t0, z_t1 = z_hip + 1, z_hip + torso_h         # torso z range
    z_h0 = z_t1 + 1                                 # head base
    head_h = 8
    tx0 = 5 - tw // 2
    tx1 = tx0 + tw - 1
    parts = {}
    lw = 1 if build != "giant" else 2               # extra leg width
    parts["root"] = {"pivot": [5.5, 3, z_hip], "ops": [_b(3 - lw + 1, 2, z_hip, 8 + lw - 1, 3, z_hip, "pants")]}
    parts["leg_l"] = {"pivot": [4, 3, z_hip], "parent": "root",
                      "ops": [_b(4 - lw, 2 - (lw - 1), 0, 4, 3, z_hip - 1, "pants"), _b(4 - lw, 2 - (lw - 1), 0, 4, 4, 1, "boots")]}
    parts["leg_r"] = {"pivot": [7, 3, z_hip], "parent": "root",
                      "ops": [_b(6, 2 - (lw - 1), 0, 6 + lw, 3, z_hip - 1, "pants"), _b(6, 2 - (lw - 1), 0, 6 + lw, 4, 1, "boots")]}
    side = r.get("view") == "side"                     # platformer profile sprites (dirs e/w)
    ty0, ty1 = (0, 5) if build == "giant" or side else (1, 4)   # torso depth: giants and profiles need mass
    torso = [_b(tx0, ty0, z_t0, tx1, ty1, z_t1, "shirt"), _b(tx0, ty1, z_t0, tx1, ty1, z_t0, "accent"),
             _b(5, ty1, z_t0 + 1, 5, ty1, z_t1 - 1, "accent")]
    parts["torso"] = {"pivot": [5.5, 3, z_t0], "parent": "root", "ops": torso}
    # head: rounded box 9x7x8
    hx0, hx1, hy0, hy1 = 1, 9, 0, 6
    head = [_b(hx0, hy0, z_h0, hx1, hy1, z_h0 + head_h - 1, "skin")]
    for (x, y) in ((hx0, hy0), (hx1, hy0), (hx0, hy1), (hx1, hy1)):   # round vertical edges
        head.append(_b(x, y, z_h0, x, y, z_h0 + head_h - 1, None))
    for e in (_b(hx0, hy0, z_h0 + head_h - 1, hx1, hy0, z_h0 + head_h - 1, None),
              _b(hx0, hy1, z_h0 + head_h - 1, hx1, hy1, z_h0 + head_h - 1, None),
              _b(hx0, hy0, z_h0 + head_h - 1, hx0, hy1, z_h0 + head_h - 1, None),
              _b(hx1, hy0, z_h0 + head_h - 1, hx1, hy1, z_h0 + head_h - 1, None),
              _b(hx0, hy0, z_h0, hx1, hy0, z_h0, None), _b(hx0, hy1, z_h0, hx0, hy1, z_h0, None),
              _b(hx1, hy1, z_h0, hx1, hy1, z_h0, None)):
        head.append(e)
    hair = r.get("hair", "short")
    top = z_h0 + head_h - 1
    if hair in ("short", "long") and side:   # profile: cap + back + sides of the back half; the face side stays open
        head += [_b(hx0, hy0, top - 1, hx1, hy1, top, "hair"), _b(hx0, hy0, z_h0 + 1, hx1, hy0 + 1, top, "hair"),
                 _b(hx0, hy0, z_h0 + 3, hx0, hy0 + 3, top, "hair"), _b(hx1, hy0, z_h0 + 3, hx1, hy0 + 3, top, "hair"),
                 _b(hx0, hy1 - 1, top - 2, hx1, hy1, top - 2, "hair")]               # fringe over the brow
        if hair == "long":
            head += [_b(hx0, hy0 - 1, z_h0 - 3, hx1, hy0, top - 1, "hair")]
    elif hair in ("short", "long"):
        head += [_b(hx0, hy0, top - 2, hx1, hy1, top, "hair"), _b(hx0, hy0, z_h0 + 1, hx1, hy0 + 1, top, "hair"),
                 _b(hx0, hy0, z_h0 + 3, hx0, hy1, top, "hair"), _b(hx1, hy0, z_h0 + 3, hx1, hy1, top, "hair"),
                 _b(hx0 + 1, hy1, top - 3, hx0 + 3, hy1, top - 2, "hair")]           # fringe
        if hair == "long":
            head += [_b(hx0, hy0 - 1, z_h0 - 3, hx1, hy0, top - 1, "hair")]
    elif hair == "hood" and side:   # profile: the hood's side is cut back so the face shows, with a peak at the back
        head += [_b(hx0 - 1, hy0 - 1, z_h0 - 1, hx1 + 1, hy1, top + 1, "hair"),
                 _b(hx0 - 1, hy1 - 2, z_h0, hx1 + 1, hy1, top - 2, None),
                 _b(hx0, hy1 - 3, z_h0, hx1, hy1 - 1, top - 2, "skin"),
                 _b(hx0 + 1, hy1 - 3, z_h0, hx1 - 1, hy1, top - 2, "skin"),
                 _b(4, hy0 - 2, top - 1, 6, hy0 - 2, top + 1, "hair"), _b(5, hy0 - 3, top - 2, 5, hy0 - 3, top, "hair")]
    elif hair == "hood":
        head += [_b(hx0 - 1, hy0 - 1, z_h0 - 1, hx1 + 1, hy1, top + 1, "hair"),
                 _b(hx0 + 1, hy1, z_h0, hx1 - 1, hy1, top - 2, None),
                 _b(hx0 + 1, hy1 - 1, z_h0, hx1 - 1, hy1 - 1, top - 2, "skin")]
    elif hair == "helmet":
        head += [_b(hx0 - 1, hy0 - 1, top - 3, hx1 + 1, hy1 + 1, top + 1, "metal"),
                 _b(hx0 - 1, hy0 - 1, z_h0, hx0 - 1, hy1, top, "metal"), _b(hx1 + 1, hy0 - 1, z_h0, hx1 + 1, hy1, top, "metal"),
                 _b(5, hy0 - 1, top + 2, 5, hy1 - 2, top + 3, "accent")]
    # face: eyes + cheeks
    ez = z_h0 + 3
    head += [_b(3, hy1, ez, 3, hy1, ez + 1, "eye"), _b(7, hy1, ez, 7, hy1, ez + 1, "eye")]
    if hair == "hood":
        head = [o for o in head]
        head += [_b(3, hy1 - 1, ez, 3, hy1 - 1, ez + 1, "eye"), _b(7, hy1 - 1, ez, 7, hy1 - 1, ez + 1, "eye")]
    if side:   # profile eye on each cheek near the front, a one-voxel nose, a blush under the eye
        ex0 = hx0 if hair != "hood" else hx0
        head += [_b(ex0, hy1 - 2, ez, ex0, hy1 - 2, ez + 1, "eye"), _b(hx1, hy1 - 2, ez, hx1, hy1 - 2, ez + 1, "eye"),
                 _b(5, hy1 + 1, ez - 1, 5, hy1 + 1, ez - 1, "skin"),
                 _b(ex0, hy1 - 1, ez - 1, ex0, hy1 - 1, ez - 1, "blush"), _b(hx1, hy1 - 1, ez - 1, hx1, hy1 - 1, ez - 1, "blush")]
        mats.setdefault("blush", c.get("blush", "red:3"))
    if r.get("head") == "dino":   # dinosaur head: narrow skull, long snout to the front, open jaw with teeth, spiked crest
        dt = z_h0 + 6                                   # skull top
        head = [_b(2, 0, z_h0, 8, 5, dt, "skin"),
                _b(2, 0, dt, 2, 0, dt, None), _b(8, 0, dt, 8, 0, dt, None),
                _b(3, 6, z_h0 + 2, 7, 10, z_h0 + 4, "skin"),            # upper snout
                _b(3, 10, z_h0 + 4, 3, 10, z_h0 + 4, None), _b(7, 10, z_h0 + 4, 7, 10, z_h0 + 4, None),
                _b(4, 10, z_h0 + 4, 4, 10, z_h0 + 4, "eye"), _b(6, 10, z_h0 + 4, 6, 10, z_h0 + 4, "eye"),   # nostrils
                _b(3, 6, z_h0, 7, 9, z_h0, "skin"),                     # lower jaw, hanging open
                _b(3, 7, z_h0 + 1, 3, 9, z_h0 + 1, "teeth"), _b(7, 7, z_h0 + 1, 7, 9, z_h0 + 1, "teeth"),
                _b(4, 9, z_h0 + 1, 6, 9, z_h0 + 1, "teeth"),
                _b(2, 5, z_h0 + 4, 8, 6, z_h0 + 5, "accent"),           # brow ridge
                _b(2, 6, z_h0 + 3, 2, 6, z_h0 + 3, "eye"), _b(8, 6, z_h0 + 3, 8, 6, z_h0 + 3, "eye"),
                _b(1, 4, z_h0 + 3, 1, 4, z_h0 + 3, "eye"), _b(9, 4, z_h0 + 3, 9, 4, z_h0 + 3, "eye"),
                _b(5, 4, dt + 1, 5, 4, dt + 2, "accent"), _b(5, 2, dt + 1, 5, 2, dt + 3, "accent"),   # crest spikes
                _b(5, 0, dt - 1, 5, 0, dt + 2, "accent"), _b(5, -1, z_h0 + 2, 5, -1, dt - 1, "accent")]
        mats["teeth"] = c.get("teeth", "grey:6")
    parts["head"] = {"pivot": [5.5, 3, z_h0], "parent": "torso", "ops": head}
    # arms
    sz = z_t1
    parts["arm_l"] = {"pivot": [tx0 - 0.5, 3, sz + 1], "parent": "torso",
                      "ops": [_b(tx0 - aw, 2, z_t0, tx0 - 1, 3 + aw - 1, sz, "shirt"),
                              _b(tx0 - aw, 2, z_t0 - 1, tx0 - 1, 3 + aw - 1, z_t0, "skin")]}
    parts["arm_r"] = {"pivot": [tx1 + 1.5, 3, sz + 1], "parent": "torso",
                      "ops": [_b(tx1 + 1, 2, z_t0, tx1 + aw, 3 + aw - 1, sz, "shirt"),
                              _b(tx1 + 1, 2, z_t0 - 1, tx1 + aw, 3 + aw - 1, z_t0, "skin")]}
    if build == "giant":   # shoulder pads read as "armoured boss" at 1px scale
        parts["torso"]["ops"] += [_b(tx0 - 1, 1, z_t1 - 1, tx0 + 1, 4, z_t1 + 1, "metal"),
                                  _b(tx1 - 1, 1, z_t1 - 1, tx1 + 1, 4, z_t1 + 1, "metal")]
    wp = r.get("weapon", "sword")
    hx, hz = tx1 + aw, z_t0 - 1
    bl = 13 if build == "giant" else 9              # blade length
    if wp == "sword":
        parts["weapon"] = {"pivot": [hx + .5, 3, hz + .5], "parent": "arm_r",
                           "ops": [_b(hx, 3, hz - 1, hx, 3, hz + 1, "wood"), _b(hx, 2, hz + 1, hx, 5, hz + 1, "accent"),
                                   _b(hx, 3, hz + 2, hx, 4, hz + bl, "metal"), _b(hx, 4, hz + 2, hx, 4, hz + bl, "metal")]}
    elif wp == "staff":
        parts["weapon"] = {"pivot": [hx + .5, 3, hz + .5], "parent": "arm_r",
                           "ops": [_b(hx, 3, hz - 4, hx, 3, hz + 8, "wood"),
                                   {"ellipsoid": [hx, 3, hz + 10, 1.2, 1.2, 1.2], "m": "orb"}]}
        mats["orb"] = {"c": c.get("orb", "magic:3"), "glow": True}
    elif wp == "gun":
        parts["weapon"] = {"pivot": [hx + .5, 3, hz + .5], "parent": "arm_r",
                           "ops": [_b(hx, 3, hz, hx, 7, hz + 1, "metal"), _b(hx, 3, hz - 2, hx, 3, hz - 1, "wood")]}
    if r.get("scarf"):   # a scarf knotted at the neck that trails behind (Journey / Celeste-style secondary motion)
        mats["scarf"] = c.get("scarf", c["accent"])
        parts["scarf"] = {"pivot": [5.5, ty0, z_t1], "parent": "torso",
                          "ops": [_b(tx0, ty0, z_t1, tx1, ty1, z_t1, "scarf"), _b(4, ty0 - 5, z_t1 - 1, 6, ty0 - 1, z_t1, "scarf"),
                                  _b(4, ty0 - 7, z_t1 - 1, 5, ty0 - 6, z_t1 - 1, "scarf")]}
    for p in parts.values():
        p["ops"] = [o for o in p["ops"]]
    return {"materials": mats, "parts": parts}


def humanoid_anims(names, has_weapon=True):
    A = {}
    if "idle" in names:
        # breathing: the torso settles, arms and head follow a frame later (secondary motion)
        A["idle"] = {"frames": 4, "keys": {
            "torso": [[0, {"pos": [0, 0, 0]}], [1, {"pos": [0, 0, -0.6], "ease": "step"}], [3, {"pos": [0, 0, 0], "ease": "step"}]],
            "head": [[0, {"rot": [0, 0, 0]}], [1, {"rot": [-1, 0, 0]}], [3, {"rot": [5, 0, 0]}], [4, {"rot": [0, 0, 0]}]],
            "arm_l": [[0, {"rot": [0, 0, 0]}], [2, {"rot": [6, 0, 0]}], [3, {"rot": [0, 0, 0]}]],
            "arm_r": [[0, {"rot": [0, 0, 0]}], [2, {"rot": [6, 0, 0]}], [3, {"rot": [0, 0, 0]}]]}}
    if "walk" in names:
        sw = 35
        A["walk"] = {"frames": 6, "keys": {
            "leg_l": [[0, {"rot": [sw, 0, 0]}], [3, {"rot": [-sw, 0, 0]}], [6, {"rot": [sw, 0, 0]}]],
            "leg_r": [[0, {"rot": [-sw, 0, 0]}], [3, {"rot": [sw, 0, 0]}], [6, {"rot": [-sw, 0, 0]}]],
            "arm_l": [[0, {"rot": [-sw, 0, 0]}], [3, {"rot": [sw, 0, 0]}], [6, {"rot": [-sw, 0, 0]}]],
            "arm_r": [[0, {"rot": [sw * .6, 0, 0]}], [3, {"rot": [-sw * .6, 0, 0]}], [6, {"rot": [sw * .6, 0, 0]}]],
            "root": [[0, {"pos": [0, 0, 0]}], [1, {"pos": [0, 0, 1]}], [2, {"pos": [0, 0, 0]}], [4, {"pos": [0, 0, 1]}], [5, {"pos": [0, 0, 0]}]],
            "torso": [[0, {"rot": [8, 0, 4]}], [3, {"rot": [8, 0, -4]}], [6, {"rot": [8, 0, 4]}]],
            "head": [[0, {"rot": [-4, 0, 0]}], [1, {"rot": [2, 0, 0]}], [2, {"rot": [-4, 0, 0]}], [4, {"rot": [2, 0, 0]}], [5, {"rot": [-4, 0, 0]}]]}}
    if "attack" in names:
        # anticipation (crouch + wind back) -> smear-fast strike with a lunge -> follow-through -> settle
        A["attack"] = {"frames": 7, "loop": False, "keys": {
            "root": [[0, {"pos": [0, 0, 0]}], [1, {"pos": [0, -1, -1]}], [2, {"pos": [0, -1, -1]}],
                     [3, {"pos": [0, 2, 0], "ease": "linear"}], [4, {"pos": [0, 2, -1]}], [6, {"pos": [0, 0, 0]}]],
            "arm_r": [[0, {"rot": [0, 0, 0]}], [1, {"rot": [-150, 0, 0]}], [2, {"rot": [-170, 0, 0], "ease": "linear"}],
                      [3, {"rot": [70, 0, 0], "ease": "linear"}], [4, {"rot": [80, 0, 0]}], [6, {"rot": [10, 0, 0]}]],
            "torso": [[0, {"rot": [0, 0, 0]}], [2, {"rot": [-14, 0, 20]}], [3, {"rot": [16, 0, -28], "ease": "linear"}],
                      [4, {"rot": [14, 0, -24]}], [6, {"rot": [0, 0, 0]}]],
            "head": [[0, {"rot": [0, 0, 0]}], [2, {"rot": [-6, 0, 0]}], [3, {"rot": [6, 0, 0]}], [6, {"rot": [0, 0, 0]}]],
            "leg_l": [[0, {"rot": [0, 0, 0]}], [2, {"rot": [-20, 0, 0]}], [3, {"rot": [30, 0, 0]}], [6, {"rot": [0, 0, 0]}]],
            "leg_r": [[0, {"rot": [0, 0, 0]}], [2, {"rot": [15, 0, 0]}], [3, {"rot": [-25, 0, 0]}], [6, {"rot": [0, 0, 0]}]],
            "arm_l": [[0, {"rot": [0, 0, 0]}], [2, {"rot": [25, 0, 0]}], [3, {"rot": [-45, 0, 0]}], [6, {"rot": [0, 0, 0]}]]}}
        if has_weapon:   # turn the grip so the blade leads the swing (points away from the shoulder), back on settle
            A["attack"]["keys"]["weapon"] = [[0, {"rot": [0, 0, 0]}], [1, {"rot": [180, 0, 0]}], [5, {"rot": [180, 0, 0]}],
                                             [6, {"rot": [0, 0, 0]}]]
    if "hurt" in names:
        A["hurt"] = {"frames": 3, "loop": False, "keys": {
            "torso": [[0, {"rot": [-30, 0, 8]}], [2, {"rot": [0, 0, 0]}]],
            "head": [[0, {"rot": [-25, 0, 0]}], [2, {"rot": [0, 0, 0]}]],
            "root": [[0, {"pos": [0, -2, 1]}], [1, {"pos": [0, -2, 0]}], [2, {"pos": [0, 0, 0]}]],
            "arm_l": [[0, {"rot": [-50, 0, -20]}], [2, {"rot": [0, 0, 0]}]],
            "arm_r": [[0, {"rot": [-50, 0, 20]}], [2, {"rot": [0, 0, 0]}]]}}
    if "death" in names:
        A["death"] = {"frames": 7, "loop": False, "keys": {
            "root": [[0, {"rot": [0, 0, 0], "pos": [0, 0, 0]}], [1, {"rot": [0, -12, 0], "pos": [0, 0, 1]}],
                     [4, {"rot": [0, 88, 0], "pos": [2, 0, -4], "ease": "linear"}], [5, {"rot": [0, 80, 0], "pos": [2, 0, -3]}],
                     [6, {"rot": [0, 90, 0], "pos": [2, 0, -4]}]],
            "head": [[0, {"rot": [0, 0, 0]}], [4, {"rot": [0, 15, 0]}], [6, {"rot": [0, 0, 0]}]],
            "arm_l": [[0, {"rot": [0, 0, 0]}], [4, {"rot": [0, 0, -60]}]],
            "arm_r": [[0, {"rot": [0, 0, 0]}], [4, {"rot": [-40, 0, 0]}]]}}
    if "roll" in names:
        A["roll"] = {"frames": 6, "loop": False, "keys": {
            "root": [[0, {"rot": [0, 0, 0], "pos": [0, 0, 0]}], [1, {"rot": [60, 0, 0], "pos": [0, 1, -2]}],
                     [4, {"rot": [300, 0, 0], "pos": [0, 4, -2], "ease": "linear"}], [5, {"rot": [360, 0, 0], "pos": [0, 5, 0]}]],
            "leg_l": [[0, {"rot": [0, 0, 0]}], [1, {"rot": [80, 0, 0]}], [4, {"rot": [80, 0, 0]}], [5, {"rot": [0, 0, 0]}]],
            "leg_r": [[0, {"rot": [0, 0, 0]}], [1, {"rot": [80, 0, 0]}], [4, {"rot": [80, 0, 0]}], [5, {"rot": [0, 0, 0]}]],
            "arm_l": [[0, {"rot": [0, 0, 0]}], [1, {"rot": [60, 0, 0]}], [4, {"rot": [60, 0, 0]}], [5, {"rot": [0, 0, 0]}]],
            "arm_r": [[0, {"rot": [0, 0, 0]}], [1, {"rot": [60, 0, 0]}], [4, {"rot": [60, 0, 0]}], [5, {"rot": [0, 0, 0]}]],
            "head": [[0, {"rot": [0, 0, 0]}], [1, {"rot": [30, 0, 0]}], [4, {"rot": [30, 0, 0]}], [5, {"rot": [0, 0, 0]}]]}}
    if "cast" in names:
        A["cast"] = {"frames": 6, "loop": False, "keys": {
            "arm_r": [[0, {"rot": [0, 0, 0]}], [2, {"rot": [-110, 0, 0]}], [4, {"rot": [-80, 0, 0]}], [5, {"rot": [0, 0, 0]}]],
            "arm_l": [[0, {"rot": [0, 0, 0]}], [2, {"rot": [-60, 0, -30]}], [5, {"rot": [0, 0, 0]}]],
            "torso": [[0, {"rot": [0, 0, 0]}], [2, {"rot": [-8, 0, 0]}], [5, {"rot": [0, 0, 0]}]]}}
    if "run" in names:   # platformer run: longer stride, stronger lean, two contact bobs per cycle
        sw = 52
        A["run"] = {"frames": 6, "keys": {
            "leg_l": [[0, {"rot": [sw, 0, 0]}], [3, {"rot": [-sw, 0, 0]}], [6, {"rot": [sw, 0, 0]}]],
            "leg_r": [[0, {"rot": [-sw, 0, 0]}], [3, {"rot": [sw, 0, 0]}], [6, {"rot": [-sw, 0, 0]}]],
            "arm_l": [[0, {"rot": [-sw * .9, 0, 0]}], [3, {"rot": [sw * .9, 0, 0]}], [6, {"rot": [-sw * .9, 0, 0]}]],
            "arm_r": [[0, {"rot": [sw * .9, 0, 0]}], [3, {"rot": [-sw * .9, 0, 0]}], [6, {"rot": [sw * .9, 0, 0]}]],
            "root": [[0, {"pos": [0, 0, 0]}], [1, {"pos": [0, 0, 1]}], [2, {"pos": [0, 0, 0]}], [3, {"pos": [0, 0, 0]}],
                     [4, {"pos": [0, 0, 1]}], [5, {"pos": [0, 0, 0]}]],
            "torso": [[0, {"rot": [16, 0, 0]}], [6, {"rot": [16, 0, 0]}]],
            "head": [[0, {"rot": [-8, 0, 0]}], [6, {"rot": [-8, 0, 0]}]]}}
    if "jump" in names:   # anticipation crouch -> launch stretch -> knee tuck while rising -> apex
        A["jump"] = {"frames": 4, "loop": False, "keys": {
            "root": [[0, {"pos": [0, 0, -1.5]}], [1, {"pos": [0, 0, 1]}], [2, {"pos": [0, 0, 1]}], [3, {"pos": [0, 0, 1.5]}]],
            "torso": [[0, {"rot": [18, 0, 0]}], [1, {"rot": [-4, 0, 0]}], [2, {"rot": [6, 0, 0]}], [3, {"rot": [2, 0, 0]}]],
            "head": [[0, {"rot": [-8, 0, 0]}], [1, {"rot": [-2, 0, 0]}], [2, {"rot": [-10, 0, 0]}], [3, {"rot": [-4, 0, 0]}]],
            "leg_l": [[0, {"rot": [35, 0, 0]}], [1, {"rot": [-10, 0, 0]}], [2, {"rot": [70, 0, 0]}], [3, {"rot": [50, 0, 0]}]],
            "leg_r": [[0, {"rot": [-25, 0, 0]}], [1, {"rot": [10, 0, 0]}], [2, {"rot": [-15, 0, 0]}], [3, {"rot": [10, 0, 0]}]],
            "arm_l": [[0, {"rot": [-40, 0, 0]}], [1, {"rot": [160, 0, 0]}], [2, {"rot": [140, 0, 0]}], [3, {"rot": [120, 0, 0]}]],
            "arm_r": [[0, {"rot": [-30, 0, 0]}], [1, {"rot": [140, 0, 0]}], [2, {"rot": [110, 0, 0]}], [3, {"rot": [100, 0, 0]}]]}}
    if "fall" in names:   # falling loop: legs reach for the ground, arms flutter above the head
        A["fall"] = {"frames": 4, "keys": {
            "leg_l": [[0, {"rot": [25, 0, 0]}], [2, {"rot": [35, 0, 0]}], [4, {"rot": [25, 0, 0]}]],
            "leg_r": [[0, {"rot": [-20, 0, 0]}], [2, {"rot": [-30, 0, 0]}], [4, {"rot": [-20, 0, 0]}]],
            "arm_l": [[0, {"rot": [150, 0, 0]}], [1, {"rot": [170, 0, 0]}], [3, {"rot": [140, 0, 0]}], [4, {"rot": [150, 0, 0]}]],
            "arm_r": [[0, {"rot": [130, 0, 0]}], [2, {"rot": [105, 0, 0]}], [3, {"rot": [120, 0, 0]}], [4, {"rot": [130, 0, 0]}]],
            "root": [[0, {"pos": [0, 0, 0]}], [2, {"pos": [0, 0, 0.5]}], [4, {"pos": [0, 0, 0]}]],
            "head": [[0, {"rot": [6, 0, 0]}], [3, {"rot": [10, 0, 0]}], [4, {"rot": [6, 0, 0]}]]}}
    if "land" in names:   # absorb the fall: squash low, overshoot up a little, settle
        A["land"] = {"frames": 3, "loop": False, "keys": {
            "root": [[0, {"pos": [0, 0, -2]}], [1, {"pos": [0, 0, 0.5]}], [2, {"pos": [0, 0, 0]}]],
            "torso": [[0, {"rot": [22, 0, 0]}], [1, {"rot": [-4, 0, 0]}], [2, {"rot": [0, 0, 0]}]],
            "head": [[0, {"rot": [-12, 0, 0]}], [1, {"rot": [6, 0, 0]}], [2, {"rot": [0, 0, 0]}]],
            "leg_l": [[0, {"rot": [40, 0, 0]}], [1, {"rot": [8, 0, 0]}], [2, {"rot": [0, 0, 0]}]],
            "leg_r": [[0, {"rot": [-30, 0, 0]}], [1, {"rot": [-6, 0, 0]}], [2, {"rot": [0, 0, 0]}]],
            "arm_l": [[0, {"rot": [45, 0, -20]}], [1, {"rot": [-10, 0, 0]}], [2, {"rot": [0, 0, 0]}]],
            "arm_r": [[0, {"rot": [45, 0, 20]}], [1, {"rot": [-10, 0, 0]}], [2, {"rot": [0, 0, 0]}]]}}
    for k, a in A.items():
        a.setdefault("fps", ANIM_FPS.get(k, 10))
    return A


# ---------------------------------------------------------------- creatures

def slime(r):
    c = {"body": "green:3", "core": "green:2", "eye": "grey:0", "shine": "green:4"}
    c.update(r.get("colors", {}))
    mats = {"body": {"c": c["body"], "jitter": 0.0}, "core": c["core"], "eye": {"c": c["eye"], "glow": True},
            "shine": {"c": c["shine"], "glow": True}}
    body = [{"ellipsoid": [6, 4, 3, 6, 4.5, 4.5], "m": "body"}, {"box": [0, 0, -5, 12, 9, -1], "m": None},
            {"ellipsoid": [6, 4, 2, 3, 2.5, 2], "m": "core", "paint": True},
            {"box": [4, 8, 4, 4, 8, 5], "m": "eye"}, {"box": [8, 8, 4, 8, 8, 5], "m": "eye"},
            {"box": [3, 6, 7, 4, 6, 7], "m": "shine"}]
    parts = {"body": {"pivot": [6.5, 4.5, 0], "ops": body}}
    A = {"idle": {"frames": 4, "fps": 6, "keys": {"body": [[0, {"pos": [0, 0, 0]}], [2, {"pos": [0, 0, -1]}], [4, {"pos": [0, 0, 0]}]]}},
         "walk": {"frames": 6, "fps": 10, "keys": {"body": [[0, {"pos": [0, 0, 0]}], [2, {"pos": [0, 1, 3], "rot": [10, 0, 0]}],
                                                           [4, {"pos": [0, 0, 0]}], [5, {"pos": [0, 0, -1]}], [6, {"pos": [0, 0, 0]}]]}},
         "hurt": {"frames": 3, "fps": 10, "loop": False, "keys": {"body": [[0, {"pos": [0, -2, 0], "rot": [-20, 0, 0]}], [2, {"pos": [0, 0, 0]}]]}},
         "death": {"frames": 6, "fps": 10, "loop": False, "keys": {"body": [[0, {"pos": [0, 0, 0]}], [2, {"pos": [0, 0, 2]}],
                                                                             [5, {"pos": [0, 0, -6], "ease": "linear"}]]}}}
    return {"materials": mats, "parts": parts}, A


def bat(r):
    c = {"body": "purple:2", "wing": "purple:1", "eye": "red:2", "fang": "grey:6"}
    c.update(r.get("colors", {}))
    mats = {"body": c["body"], "wing": c["wing"], "eye": {"c": c["eye"], "glow": True}, "fang": c["fang"]}
    parts = {
        "body": {"pivot": [7, 3, 8], "ops": [{"ellipsoid": [7, 3, 8, 2.5, 2.5, 2.5], "m": "body"},
                                             {"box": [6, 5, 8, 6, 5, 9], "m": "eye"}, {"box": [8, 5, 8, 8, 5, 9], "m": "eye"},
                                             {"box": [5, 1, 10, 5, 1, 12], "m": "body"}, {"box": [9, 1, 10, 9, 1, 12], "m": "body"}]},
        "wing_l": {"pivot": [4.5, 3, 8.5], "parent": "body", "ops": [{"box": [0, 2, 7, 4, 3, 9], "m": "wing"},
                                                                    {"box": [0, 2, 6, 1, 3, 6], "m": "wing"}, {"box": [2, 2, 6, 2, 3, 6], "m": "wing"}]},
        "wing_r": {"pivot": [9.5, 3, 8.5], "parent": "body", "ops": [{"box": [10, 2, 7, 14, 3, 9], "m": "wing"},
                                                                    {"box": [13, 2, 6, 14, 3, 6], "m": "wing"}, {"box": [12, 2, 6, 12, 3, 6], "m": "wing"}]}}
    flap = {"wing_l": [[0, {"rot": [0, 50, 0]}], [2, {"rot": [0, -40, 0]}], [4, {"rot": [0, 50, 0]}]],
            "wing_r": [[0, {"rot": [0, -50, 0]}], [2, {"rot": [0, 40, 0]}], [4, {"rot": [0, -50, 0]}]],
            "body": [[0, {"pos": [0, 0, 0]}], [2, {"pos": [0, 0, 1]}], [4, {"pos": [0, 0, 0]}]]}
    A = {"idle": {"frames": 4, "fps": 12, "keys": flap},
         "hurt": {"frames": 3, "fps": 10, "loop": False, "keys": {"body": [[0, {"rot": [-30, 0, 0], "pos": [0, -2, 0]}], [2, {}]]}},
         "death": {"frames": 6, "fps": 10, "loop": False, "keys": {"body": [[0, {"pos": [0, 0, 0]}], [5, {"pos": [0, 0, -7], "rot": [0, 0, 90], "ease": "linear"}]],
                                                                    "wing_l": [[0, {}], [5, {"rot": [0, 70, 0]}]], "wing_r": [[0, {}], [5, {"rot": [0, -70, 0]}]]}}}
    return {"materials": mats, "parts": parts}, A


def add_smear(spec, part="weapon", anim="attack", t0=2.4, t1=3.0, frame=3, steps=40):
    """Smear frame (Enter the Gungeon / Hyper Light Drifter): sweep the weapon's blade from frame t0 to t1 of the
    attack, in the frame of the arm's parent, and add it as a hidden flat part shown only on `frame`.
    The crescent tapers toward the trailing end and turns from white (leading) to pale ember (trailing)."""
    from .voxel import Model, _interp, _trs
    import numpy as np
    if part not in spec["parts"] or anim not in spec.get("anims", {}):
        return spec
    model = Model(spec)
    keys = spec["anims"][anim]["keys"]
    chain, n = [], part
    while n and n in spec["parts"]:
        chain.append(n)
        n = spec["parts"][n].get("parent")
    sweep = chain[:2]                                          # weapon + arm, relative to the arm's parent
    anchor = chain[2] if len(chain) > 2 else None
    blade = [q for q, m in model.parts[part]["vox"].items() if m == "metal"] or list(model.parts[part]["vox"])
    tip_z = max(q[2] for q in blade)
    L = 7
    swept = {}
    for i in range(steps + 1):
        u = i / steps                                          # 0 trailing .. 1 leading
        t = t0 + (t1 - t0) * u
        M = np.eye(4)
        for nm in reversed(sweep):
            kk = keys.get(nm)
            rot, pos = _interp(kk, t) if kk else (np.zeros(3), np.zeros(3))
            M = M @ _trs(model.parts[nm]["pivot"], rot, pos)
        reach = 1 + (L - 1) * (0.25 + 0.75 * u)                # taper: thin tail, full-width head
        for q in blade:
            if tip_z - q[2] >= reach:
                continue
            r = M[:3, :3] @ (np.array(q, float) + .5) + M[:3, 3] - .5
            k = tuple(int(round(v)) for v in r)
            swept[k] = max(swept.get(k, 0), u)
    ops = [{"box": [k[0], k[1], k[2], k[0], k[1], k[2]], "m": "smear" if u >= 0.45 else "smear_tail"}
           for k, u in swept.items() if u < 0.999]
    if not ops:
        return spec
    spec["parts"]["smear"] = {"pivot": [0, 0, 0], "parent": anchor, "hidden": True, "flat": True, "ops": ops}
    spec["materials"]["smear"] = {"c": "grey:6", "glow": True}
    spec["materials"]["smear_tail"] = {"c": "gold:4", "glow": True}
    keys["smear"] = [[0, {"vis": 0}], [frame, {"vis": 1}], [frame + 1, {"vis": 0}]]
    return spec


def build_spec(recipe):
    rig = recipe.get("rig", "humanoid")
    names = recipe.get("anims", ["idle", "walk", "attack", "hurt", "death"])
    if rig in ("humanoid", "skeleton"):
        r = copy.deepcopy(recipe)
        if rig == "skeleton":
            base = {"skin": "grey:4", "shirt": "grey:3", "pants": "grey:3", "boots": "grey:2", "eye": "fire:3"}
            base.update(r.get("colors", {}))
            r["colors"] = base
            r.setdefault("hair", "bald")
        body = humanoid(r)
        anims = humanoid_anims(names, r.get("weapon", "sword") != "none")
    elif rig == "slime":
        body, anims = slime(recipe)
    elif rig == "bat":
        body, anims = bat(recipe)
    else:
        raise ValueError(f"unknown rig {rig}")
    anims = {k: v for k, v in anims.items() if k in names} or anims
    if "scarf" in body.get("parts", {}):   # hangs when still, streams when running, lifts when falling
        pose = {"idle": [(0, 62), (1, 61), (3, 56), (4, 62)], "walk": [(0, 35), (3, 28), (6, 35)],
                "run": [(0, 12), (2, 22), (4, 8), (6, 12)], "jump": [(0, 70), (1, 30), (2, 40), (3, 52)],
                "fall": [(0, -25), (2, -42), (4, -25)], "land": [(0, 75), (1, 45), (2, 60)], "hurt": [(0, 20), (2, 55)],
                "death": [(0, 40), (6, 80)]}
        for an, a in anims.items():
            ks = pose.get(an, [(0, 60)])
            a["keys"]["scarf"] = [[f, {"rot": [ang, 0, 0]}] for f, ang in ks]
    side = recipe.get("view") == "side"
    spec = {"name": recipe["name"], "style": recipe.get("style", "ember"), **body, "anims": anims,
            "render": {"dirs": 2 if side else recipe.get("dirs", 8), "outline": True, "diag_yaw": 35,
                       "projection": dict(SIDE_PROJECTION) if side else {"kind": "oblique", "ky": 0.45, "kz": 1.0},
                       **recipe.get("render", {})}}
    if rig in ("humanoid", "skeleton") and recipe.get("smear", True) and "attack" in anims \
            and recipe.get("weapon", "sword") in ("sword", "staff"):
        add_smear(spec)
    return spec


def render(recipe, out_dir=None):
    from . import voxel, anim_check
    spec = build_spec(recipe)
    res = voxel.render(spec, out_dir)
    if recipe.get("rig", "humanoid") in ("humanoid", "skeleton"):    # animation craft rules (C2), read by the QA 资产 gate
        rep = anim_check.check(spec)
        if isinstance(res, dict):
            res["anim_check"] = rep.text()
    if out_dir:
        from .core import write_json
        from pathlib import Path
        write_json(Path(out_dir) / f"{recipe['name']}_voxspec.json", spec)
        if recipe.get("rig", "humanoid") in ("humanoid", "skeleton"):
            (Path(out_dir) / f"{recipe['name']}_anim_check.txt").write_text(rep.text() + "\n", encoding="utf-8")
    return res
