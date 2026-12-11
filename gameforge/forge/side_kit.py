"""Side-view (platformer) art kit, all on the shared style palette:

  terrain.png      8x4 atlas of 16 px tiles: 16 autotile tiles by 4-bit neighbour mask (N=1 E=2 S=4 W=8, bit set =
                   that neighbour is ground), 3 extra interior and 3 extra grass-top variants, one-way plank pieces
                   (left/mid/right/single) and spikes. Godot's level builder picks tiles by mask (world/level.gd).
  parallax_*.png   sky, far mountains, mid hills, near tree line; each 320 px wide and seamless left/right
  firefly          collectible, 6-frame flutter (SpriteFrames)
  decor.png        grass tufts, flowers, mushroom, pebbles, fern (16 px cells), scattered on grass tops
  lantern, shrine  voxel props for the checkpoint and the goal: "off" and flickering "on" animations

Themes recolour the same painters: meadow (dusk forest) and ruins (blue stone).
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image

from .core import Report, Style, check_pixel_image, godot_spriteframes, write_json, add_outline

THEMES = {
    "meadow": {"earth": "brown", "earth_lv": 1, "top": "green", "stone": "grey", "plank": "brown",
               "sky": ["262b44", "3e2731", "68386c", "b55088", "f6757a", "f77622", "feae34"],
               "far": ("purple", 2), "mid": ("teal", 1), "near": ("grey", 0), "weather": "pollen", "sun": "fee761",
               "shape": {"far": ("rolling", None), "mid": ("rolling", "round"), "near": ("rolling", "round")}, "texture": "soil"},
    "ruins": {"earth": "grey", "earth_lv": 2, "top": "teal", "stone": "grey", "plank": "brown",
              "sky": ["181425", "262b44", "3a4466", "124e89", "0099db", "2ce8f5", "c0cbdc"],
              "far": ("grey", 2), "mid": ("grey", 1), "near": ("grey", 0), "weather": "leaves", "sun": "ffffff",
              "shape": {"far": ("rolling", "conifer"), "mid": ("rolling", "columns"), "near": ("rolling", "arches")}, "texture": "bricks"},
    # rainy night on a sea cliff: deep blue sky, a pale moon, slate rock with sea-green moss
    "storm": {"earth": "grey", "earth_lv": 1, "top": "teal", "stone": "grey", "plank": "brown",
              "sky": ["181425", "181425", "262b44", "262b44", "3a4466", "124e89", "5a6988"],
              "far": ("blue", 1), "mid": ("grey", 1), "near": ("grey", 0), "flower": "gold", "flower2": "teal", "weather": "rain", "sun": "c0cbdc",
              "shape": {"far": ("sea", None), "mid": ("cliff", "stacks"), "near": ("cliff", "lighthouse")}, "texture": "strata"},
    # winter peaks: pale dawn, packed snow over blue-grey stone
    "snow": {"earth": "grey", "earth_lv": 2, "top": "ice", "stone": "grey", "plank": "brown",
             "sky": ["3a4466", "5a6988", "8b9bb4", "c0cbdc", "ead4aa", "e4a672", "ffffff"],
             "far": ("ice", 2), "mid": ("blue", 2), "near": ("grey", 1), "flower": "ice", "flower2": "grey", "weather": "snow", "sun": "ffffff",
             "shape": {"far": ("jagged", "snowcap"), "mid": ("jagged", "snowpine"), "near": ("rolling", "snowpine")}, "texture": "packed"},
    # desert canyon at noon: sandstone, dry gold scrub, bleached sky
    "desert": {"earth": "rust", "earth_lv": 2, "top": "gold", "stone": "brown", "plank": "brown",
               "sky": ["0099db", "0099db", "2ce8f5", "2ce8f5", "c0cbdc", "ead4aa", "feae34"],
               "far": ("rust", 3), "mid": ("rust", 2), "near": ("brown", 1), "flower": "rust", "flower2": "gold", "weather": "dust", "sun": "ffffff",
               "stars": False, "trees": False,
               "shape": {"far": ("mesa", None), "mid": ("mesa", None), "near": ("dunes", "cactus")}, "texture": "layers"},
    # glowing cavern: violet rock, crystal moss, no sky at all
    "cavern": {"earth": "purple", "earth_lv": 1, "top": "magic", "stone": "grey", "plank": "brown",
               "sky": ["181425", "181425", "262b44", "3e2731", "68386c", "3e2731", "262b44"],
               "far": ("purple", 1), "mid": ("purple", 0), "near": ("grey", 0), "flower": "magic", "flower2": "purple", "weather": "motes", "sun": "b55088",
               "stars": False, "ceiling": True,
               "shape": {"far": ("rolling", "stalagmite"), "mid": ("rolling", "stalagmite"), "near": ("rolling", "crystal")}, "texture": "crystal"},
}

N, E, S, W = 1, 2, 4, 8


def _h(x, y, s=0):
    """Deterministic hash in [0, 1) for pixel texture."""
    v = (x * 73856093) ^ (y * 19349663) ^ (s * 83492791)
    v = (v ^ (v >> 13)) * 1274126177 & 0xFFFFFFFF
    return (v & 0xFFFF) / 65536.0


def _put(a, x, y, c):
    if 0 <= x < a.shape[1] and 0 <= y < a.shape[0] and c is not None:
        a[y, x] = (*c, 255)


# ---------------------------------------------------------------- terrain

def _texture(a, st, th, variant):
    """The theme's own ground pattern under the edges (so each theme reads differently tile by tile)."""
    R = st.ramps
    er, el = th["earth"], th["earth_lv"]
    dark, light = R[er][max(0, el - 1)], R[er][min(len(R[er]) - 1, el + 1)]
    kind = th.get("texture", "soil")
    if kind == "bricks":           # cut stone courses, mortar lines offset every other row
        for y in range(16):
            for x in range(16):
                row = y // 4
                if y % 4 == 3 or (x + (4 if row % 2 else 0) + variant * 2) % 8 == 7:
                    _put(a, x, y, dark)
                elif y % 4 == 0 and _h(x, y, variant) < 0.5:
                    _put(a, x, y, light)
    elif kind == "strata":         # slate: slanted cracks
        for y in range(16):
            for x in range(16):
                if (x + 2 * y + variant * 3) % 9 == 0 and _h(x, y, 3) < 0.8:
                    _put(a, x, y, dark)
    elif kind == "layers":         # sandstone: horizontal bands with a wavy edge
        for y in range(16):
            for x in range(16):
                band = (y + int(1.2 * math.sin((x + variant * 5) / 2.5))) % 6
                if band == 0:
                    _put(a, x, y, light)
                elif band == 3:
                    _put(a, x, y, dark)
    elif kind == "packed":         # packed snow and ice: pale speckle and blue veins
        ice = R["ice"] if "ice" in R else R["blue"]
        for y in range(16):
            for x in range(16):
                h = _h(x, y, 21 + variant)
                if h < 0.06:
                    _put(a, x, y, ice[min(len(ice) - 1, 3)])
                elif (x - y + variant) % 11 == 0 and h < 0.7:
                    _put(a, x, y, dark)
    elif kind == "crystal":        # glowing crystal flecks in dark rock
        M = R["magic"] if "magic" in R else R["purple"]
        rng = np.random.default_rng(40 + variant)
        for _ in range(2):
            cx, cy = int(rng.integers(3, 13)), int(rng.integers(6, 13))
            for dx, dy, lv in ((0, 0, 3), (0, -1, 4), (1, 0, 2), (-1, 0, 2), (0, 1, 2)):
                _put(a, cx + dx, cy + dy, M[min(len(M) - 1, lv)])


def terrain_tile(st, th, mask, variant=0):
    R = st.ramps
    er, el = th["earth"], th["earth_lv"]
    earth, dark, light = R[er][el], R[er][max(0, el - 1)], R[er][min(len(R[er]) - 1, el + 1)]
    outline = st.outline
    a = np.zeros((16, 16, 4), np.uint8)
    for y in range(16):
        for x in range(16):
            h = _h(x, y, 7 + variant * 31)
            c = earth
            if h < 0.07:
                c = dark
            elif h > 0.95:
                c = light
            _put(a, x, y, c)
    _texture(a, st, th, variant)
    # interior details per variant: a stone, a root, a fossil-ish pebble cluster
    rng = np.random.default_rng(100 + variant * 7 + mask)
    if variant in (1, 3):
        sx, sy = int(rng.integers(3, 10)), int(rng.integers(6, 11))
        sr = R[th["stone"]]
        for dx, dy, lv in ((0, 0, 3), (1, 0, 3), (2, 0, 2), (0, 1, 2), (1, 1, 2), (2, 1, 1), (3, 1, 1), (1, 2, 1), (2, 2, 1)):
            _put(a, sx + dx, sy + dy, sr[lv])
    if variant == 2:
        x0 = int(rng.integers(2, 12))
        for y in range(4, 13):
            x0 += int(rng.integers(-1, 2))
            _put(a, x0, y, dark)
    if not mask & S:
        for x in range(16):
            _put(a, x, 15, outline)
            _put(a, x, 14, dark)
            if _h(x, 3, variant) < 0.25:      # dangling roots under overhangs
                _put(a, x, 13, dark)
    if not mask & W:
        for y in range(16):
            _put(a, 0, y, outline)
            _put(a, 1, y, light if 3 < y < 14 else a[y, 1, :3])
    if not mask & E:
        for y in range(16):
            _put(a, 15, y, outline)
            _put(a, 14, y, dark)
    if not mask & N:
        tr = R[th["top"]]
        for x in range(16):
            tip = _h(x, 0, 11 + variant) < 0.45
            drip = 4 + (1 if _h(x, 1, 5 + variant) < 0.35 else 0) + (1 if _h(x, 2, 9 + variant) < 0.12 else 0)
            for y in range(0, drip + 1):
                if y == 0:
                    c = tr[3] if tip else None
                    if not tip:
                        a[y, x] = 0
                        continue
                elif y == 1:
                    c = tr[3]
                elif y == 2:
                    c = tr[2] if _h(x, y, 3) > 0.2 else tr[3]
                elif y < drip:
                    c = tr[1] if y < drip - 1 else tr[0]
                else:
                    c = dark
                _put(a, x, y, c)
        if not mask & W:
            for y in range(1, 5):
                _put(a, 0, y, tr[0])
            a[0, 0] = 0
        if not mask & E:
            for y in range(1, 5):
                _put(a, 15, y, tr[0])
            a[0, 15] = 0
    # rounded outer corners
    if not mask & S and not mask & W:
        a[15, 0] = 0
        _put(a, 1, 15, outline)
        _put(a, 0, 14, outline)
    if not mask & S and not mask & E:
        a[15, 15] = 0
        _put(a, 14, 15, outline)
        _put(a, 15, 14, outline)
    return Image.fromarray(a)


def plank_tile(st, th, piece):
    """One-way platform: a plank with dark seams; end pieces get a bracket. piece: l, m, r, single."""
    R = st.ramps[th["plank"]]
    a = np.zeros((16, 16, 4), np.uint8)
    for x in range(16):
        _put(a, x, 0, st.outline)
        _put(a, x, 1, R[3])
        _put(a, x, 2, R[2])
        _put(a, x, 3, R[2] if _h(x, 3) > 0.15 else R[1])
        _put(a, x, 4, R[1])
        _put(a, x, 5, st.outline)
    for x in (7,) if piece in ("m", "single") else ():
        for y in range(1, 5):
            _put(a, x, y, R[0])
    if piece in ("l", "single"):
        for y in range(0, 6):
            _put(a, 0, y, st.outline)
        _put(a, 2, 2, R[4])
        for y in range(6, 10):                # bracket
            _put(a, 3, y, R[1])
            _put(a, 4, y, R[0])
        _put(a, 3, 10, st.outline)
        _put(a, 4, 10, st.outline)
    if piece in ("r", "single"):
        for y in range(0, 6):
            _put(a, 15, y, st.outline)
        _put(a, 13, 2, R[4])
        for y in range(6, 10):
            _put(a, 11, y, R[1])
            _put(a, 12, y, R[0])
        _put(a, 11, 10, st.outline)
        _put(a, 12, 10, st.outline)
    if piece == "m":
        _put(a, 3, 2, R[4])
        _put(a, 12, 2, R[4])
    return Image.fromarray(a)


def spike_tile(st):
    """Four metal spikes in the lower half of the tile (the hurt area in physics is the same lower half)."""
    G = st.ramps["grey"]
    a = np.zeros((16, 16, 4), np.uint8)
    for i in range(4):
        x0 = i * 4
        shape = [(1, 8), (1, 9), (2, 9), (1, 10), (2, 10), (0, 11), (1, 11), (2, 11), (3, 11), (0, 12), (1, 12),
                 (2, 12), (3, 12), (0, 13), (1, 13), (2, 13), (3, 13)]
        for dx, dy in shape:
            c = G[5] if dx <= 1 else G[3]
            if dy <= 9 and dx == 1:
                c = G[6]
            _put(a, x0 + dx, dy, c)
        for dx in range(4):
            _put(a, x0 + dx, 14, G[2])
            _put(a, x0 + dx, 15, st.outline)
    return Image.fromarray(a)


def terrain_atlas(st, theme="meadow"):
    th = THEMES[theme]
    atlas = Image.new("RGBA", (128, 64), (0, 0, 0, 0))
    for m in range(16):
        atlas.paste(terrain_tile(st, th, m, 0), ((m % 8) * 16, (m // 8) * 16))
    for i, v in enumerate((1, 2, 3)):
        atlas.paste(terrain_tile(st, th, 15, v), (i * 16, 32))
        atlas.paste(terrain_tile(st, th, 14, v), ((3 + i) * 16, 32))
    for i, p in enumerate(("l", "m", "r", "single")):
        atlas.paste(plank_tile(st, th, p), (i * 16, 48))
    atlas.paste(spike_tile(st), (64, 48))
    return atlas


# ---------------------------------------------------------------- parallax

BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def _hex(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def sky_layer(st, th, w=320, h=180, seed=3):
    """Banded dusk gradient with ordered dithering between bands, a low sun and a few stars."""
    cols = [_hex(c) for c in th["sky"]]
    a = np.zeros((h, w, 4), np.uint8)
    horizon = int(h * 0.72)
    for y in range(h):
        t = min(1.0, max(0.0, y / horizon)) ** 1.35 * (len(cols) - 1)
        i = min(len(cols) - 2, int(t))
        f = t - i
        for x in range(w):
            c = cols[i + 1] if f > BAYER4[y % 4, x % 4] else cols[i]
            a[y, x] = (*c, 255)
    rng = np.random.default_rng(seed)
    for _ in range(26 if th.get("stars", True) else 0):
        x, y = int(rng.integers(0, w)), int(rng.integers(2, int(h * 0.3)))
        a[y, x] = (*st.ramps["grey"][5 if rng.random() < 0.7 else 6], 255)
    if th.get("ceiling"):          # underground: no sun or moon
        return Image.fromarray(a)
    sun = _hex(th["sun"])
    cx, cy, r = int(w * 0.68), int(h * th.get("sun_y", 0.36)), 13
    for y in range(cy - r - 3, cy + r + 4):
        for x in range(cx - r - 3, cx + r + 4):
            d = math.hypot(x - cx, y - cy)
            if 0 <= y < h and d <= r:
                a[y % h, x % w] = (*sun, 255)
            elif 0 <= y < h and d <= r + 3 and BAYER4[y % 4, x % 4] < 0.5 - (d - r) / 8:
                a[y % h, x % w] = (*cols[-1], 255)
    return Image.fromarray(a)


def _ridge(w, base, amps, seed):
    """Seamless height line: sum of sines whose periods divide w."""
    rng = np.random.default_rng(seed)
    x = np.arange(w)
    y = np.full(w, float(base))
    for k, amp in amps:
        y += amp * np.sin(2 * np.pi * k * x / w + rng.uniform(0, 2 * np.pi))
    return y


def ridge_layer(st, ramp, lv, w=320, h=180, base=110, amps=((1, 10), (3, 6), (7, 3)), seed=1, trees=0, rim=True,
                tree_h=(12, 26)):
    R = st.ramps[ramp]
    body, edge = R[lv], R[min(len(R) - 1, lv + 1)]
    top = _ridge(w, base, amps, seed)
    rng = np.random.default_rng(seed + 5)
    if trees:     # conifer silhouettes standing on the ridge (heights measured from the bare ridge, not stacked)
        ground = top.copy()
        for _ in range(trees):
            tx = int(rng.integers(0, w))
            th_ = int(rng.integers(tree_h[0], tree_h[1] + 1))
            half = max(2, th_ // 4)
            for dx in range(-half, half + 1):
                xx = (tx + dx) % w
                peak = ground[tx % w] - th_ + abs(dx) * (th_ / half) * 0.9 + (2 if abs(dx) % 3 == 2 else 0)
                top[xx] = min(top[xx], peak)
    a = np.zeros((h, w, 4), np.uint8)
    for x in range(w):
        t = int(round(top[x]))
        for y in range(max(0, t), h):
            a[y, x] = (*body, 255)
        if rim and 0 <= t < h:
            left = int(round(top[(x - 1) % w]))
            if left > t:       # lit edge on slopes facing the sun (right side lit)
                a[t, x] = (*edge, 255)
    return Image.fromarray(a)


def profile(kind, w, base, seed):
    """Skyline of a layer by landform: rolling hills, jagged peaks, flat-topped mesas, dunes, sea cliffs, open sea."""
    rng = np.random.default_rng(seed)
    x = np.arange(w)
    if kind == "jagged":           # alpine: sharp triangle peaks of mixed widths
        y = np.full(w, float(base))
        for k, amp in ((2, 26), (5, 12), (11, 5)):
            ph = rng.uniform(0, 1)
            y -= amp * (1 - 2 * np.abs(((k * x / w + ph) % 1) - 0.5))
        return y + 14
    if kind == "mesa":             # flat tops and sheer sides
        y = np.full(w, float(base + 8))
        pos = 0
        while pos < w:
            width = int(rng.integers(30, 80))
            if rng.random() < 0.6:
                y[pos:pos + width] = base - int(rng.integers(10, 30))
                for s in range(3):                     # stepped shoulders
                    if pos + width + s < w:
                        y[pos + width + s] = min(y[pos + width + s], base - 6 + s * 2)
            pos += width + int(rng.integers(10, 40))
        y[-6:] = y[:6].mean()                          # keep the wrap seam level
        y[:3] = y[-3:]
        return y
    if kind == "dunes":            # long soft crests leaning one way
        ph = rng.uniform(0, 2 * np.pi)
        u = 2 * np.pi * 3 * x / w + ph
        return base - 6 * (np.sin(u) + 0.35 * np.sin(2 * u))
    if kind == "sea":              # flat horizon with a far headland
        y = np.full(w, float(base + 10))
        c = int(rng.integers(40, w - 80))
        y[c:c + 70] -= 10 * np.sin(np.linspace(0, np.pi, 70)) ** 0.6
        return y
    if kind == "cliff":            # tall headlands that drop straight into the sea
        y = _ridge(w, base - 10, ((1, 8), (3, 4)), seed)
        for c, width in ((int(w * 0.3), 46), (int(w * 0.75), 38)):   # coves: sheer drop, sea, sloped far side
            for i in range(width):
                y[(c + i) % w] = max(y[(c + i) % w], base + 30 - max(0, i - width + 12) * 3)
        return y
    return _ridge(w, base, ((1, 10), (3, 6), (7, 3)) if base < 120 else ((1, 6), (4, 4), (9, 2)), seed)


def _deco(top, kind, rng, w, count, size):
    """Shapes standing on the skyline; returns extra pixels [(x, y, tone)] tone 0 = body, 1 = light (snow, glow)."""
    ground = top.copy()
    extra = []
    lo, hi = size
    for _ in range(count):
        tx = int(rng.integers(0, w))
        g = ground[tx % w]
        hgt = int(rng.integers(lo, hi + 1))
        if kind in ("conifer", "snowpine"):
            half = max(2, hgt // 4)
            for dx in range(-half, half + 1):
                xx = (tx + dx) % w
                peak = g - hgt + abs(dx) * (hgt / half) * 0.9 + (2 if abs(dx) % 3 == 2 else 0)
                top[xx] = min(top[xx], peak)
                if kind == "snowpine" and abs(dx) % 3 == 2:
                    extra.append((xx, int(peak), 1))
            if kind == "snowpine":
                extra.append((tx % w, int(g - hgt), 1))
        elif kind == "round":                          # broadleaf: trunk and a round canopy
            r = max(3, hgt // 3)
            for dx in range(-r, r + 1):
                xx = (tx + dx) % w
                top[xx] = min(top[xx], g - hgt + r - math.sqrt(max(0, r * r - dx * dx)))
                if abs(dx) > 1:            # open space under the canopy, beside the trunk
                    bottom = g - hgt + r + math.sqrt(max(0, r * r - dx * dx)) * 0.8
                    for yy in range(int(bottom) + 1, int(g) - 1):
                        extra.append((xx, yy, 2))
        elif kind == "columns":                        # broken pillars of different heights
            for dx in range(-1, 2):
                top[(tx + dx) % w] = min(top[(tx + dx) % w], g - hgt + (2 if dx == 1 and hgt % 2 else 0))
        elif kind == "arches":                         # a ruined arcade: posts with a round opening between
            span = 10
            for dx in range(-span, span + 1):
                xx = (tx + dx) % w
                top[xx] = min(top[xx], g - hgt)
                if abs(dx) < span - 2:                 # the opening is cut later as a hole (stored as tone 2)
                    for yy in range(int(g - hgt + 3 + (span - 2) - math.sqrt(max(0, (span - 2) ** 2 - dx * dx))), int(g)):
                        extra.append((xx, yy, 2))
        elif kind == "stacks":                         # sea stacks: narrow tall rocks
            for dx in range(-2, 3):
                top[(tx + dx) % w] = min(top[(tx + dx) % w], g - hgt + abs(dx) * 2)
        elif kind == "lighthouse":
            if _ == 0:
                for dx in range(-3, 4):
                    top[(tx + dx) % w] = min(top[(tx + dx) % w], g - 34 + abs(dx) // 2)
                for dx in range(-1, 2):
                    extra.append(((tx + dx) % w, int(g - 31), 1))
        elif kind == "cactus":                         # saguaro: trunk with two raised arms
            for dx in (-1, 0, 1):
                top[(tx + dx) % w] = min(top[(tx + dx) % w], g - hgt + (1 if dx else 0))
            for side, ah in ((-4, hgt * 0.55), (4, hgt * 0.4)):
                for dx in range(min(0, side), max(0, side) + 1):
                    top[(tx + dx) % w] = min(top[(tx + dx) % w], g - ah)
                for s in (side, side - (1 if side > 0 else -1)):
                    top[(tx + s) % w] = min(top[(tx + s) % w], g - ah - 7)
                for dx in range(min(0, side) + (1 if side < 0 else 0), max(0, side) + (0 if side < 0 else 0)):
                    if abs(dx) > 1 and abs(dx) < abs(side) - 1:
                        for yy in range(int(g - ah) + 2, int(g) - 1):
                            extra.append(((tx + dx) % w, yy, 2))
        elif kind == "stalagmite":
            half = max(1, hgt // 6)
            for dx in range(-half, half + 1):
                top[(tx + dx) % w] = min(top[(tx + dx) % w], g - hgt + abs(dx) * hgt / half)
        elif kind in ("crystal", "snowcap"):
            if kind == "snowcap":                      # snow on the upper part of every peak
                break
            for dx in range(-2, 3):
                pk = g - hgt + abs(dx) * 3
                top[(tx + dx) % w] = min(top[(tx + dx) % w], pk)
                extra.append(((tx + dx) % w, int(pk) + 1, 1))
    if kind == "snowcap":
        line = np.percentile(top, 35)
        for x in range(w):
            for y in range(int(top[x]), int(min(line, top[x] + 6))):
                extra.append((x, y, 1))
    return extra


def shaped_layer(st, th, name, base, seed, count, size, rim=True):
    """One parallax layer drawn from the theme's landform and skyline shapes (THEMES[..]['shape'][name])."""
    ramp, lv = th[name]
    land, deco = th.get("shape", {}).get(name, ("rolling", "conifer" if th.get("trees", True) and name != "far" else None))
    w, h = 320, 180
    R = st.ramps[ramp]
    body, edge = R[lv], R[min(len(R) - 1, lv + 1)]
    top = profile(land, w, base, seed)
    rng = np.random.default_rng(seed + 5)
    extra = _deco(top, deco, rng, w, count, size) if deco else []
    a = np.zeros((h, w, 4), np.uint8)
    for x in range(w):
        t = int(round(top[x]))
        a[max(0, t):, x] = (*body, 255)
        if rim and 0 <= t < h and int(round(top[(x - 1) % w])) > t:
            a[t, x] = (*edge, 255)
    hi = st.ramps["ice"][4] if deco in ("snowpine", "snowcap") and "ice" in st.ramps else \
        (st.ramps["magic"][3] if "magic" in st.ramps and deco == "crystal" else _hex(th["sun"]))
    for x, y, tone in extra:
        if 0 <= y < h and a[y, x, 3]:
            a[y, x] = (0, 0, 0, 0) if tone == 2 else (*hi, 255)
    if th.get("ceiling") and name in ("mid", "near"):  # cavern: a rock ceiling with stalactites hangs into view
        cb = int(22 if name == "mid" else 12)
        rock = edge if name == "mid" else body
        for x in range(w):
            k = x // 6
            spike = int(8 + 30 * _h(k, 1, seed)) if _h(k, 0, seed) < 0.3 else 0
            hang = cb + int(3 * math.sin(x / 9)) + max(0, spike - abs((x % 6) - 3) * (spike // 3 + 1))
            a[:max(0, hang), x] = (*rock, 255)
            if hang > 0 and name == "mid":
                a[hang - 1, x] = (*R[min(len(R) - 1, lv + 2)], 255)
    return Image.fromarray(a)


def parallax(st, theme="meadow"):
    th = THEMES[theme]
    if "shape" not in th:
        far = ridge_layer(st, *th["far"], base=104, amps=((1, 12), (2, 9), (5, 4)), seed=11)
        tr = th.get("trees", True)
        mid = ridge_layer(st, *th["mid"], base=128, amps=((1, 6), (4, 4), (9, 2)), seed=23, trees=40 if tr else 0, tree_h=(10, 22))
        near = ridge_layer(st, *th["near"], base=152, amps=((2, 5), (5, 3)), seed=37, trees=16 if tr else 0, rim=False, tree_h=(16, 34))
    else:
        far = shaped_layer(st, th, "far", 104, 11, 30, (8, 16))
        mid = shaped_layer(st, th, "mid", 128, 23, 34, (10, 22))
        near = shaped_layer(st, th, "near", 152, 37, 12, (16, 34), rim=False)
    sky = sky_layer(st, th)
    if th.get("ceiling"):          # no open sky underground: darken the top into rock
        a = np.array(sky)
        a[: int(180 * 0.18)] = (*st.ramps["grey"][0], 255)
        sky = Image.fromarray(a)
    return {"parallax_sky": sky, "parallax_far": far, "parallax_mid": mid, "parallax_near": near}


# ---------------------------------------------------------------- small sprites

def firefly_frames(st):
    """10x10 glowing bug: pulsing glow ring, body, flapping wings, 1 px bob."""
    G = st.ramps["green"]
    Y = st.ramps["gold"]
    frames = []
    for f in range(6):
        a = np.zeros((10, 10, 4), np.uint8)
        bob = [0, 0, -1, -1, 0, 0][f]
        cx, cy = 5, 5 + bob
        glow = f in (1, 2, 3)
        ring = [(-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, -1), (-1, 1), (1, 1)]
        for dx, dy in ring:
            _put(a, cx + dx, cy + dy, G[4] if glow and (dx == 0 or dy == 0) else G[3])
        for dx, dy in ((0, 0), (-1, 0), (0, -1), (-1, -1)):
            _put(a, cx + dx, cy + dy, Y[4])
        wing = st.ramps["grey"][5] if f % 2 == 0 else st.ramps["grey"][6]
        if f % 2 == 0:
            _put(a, cx - 2, cy - 3, wing)
            _put(a, cx + 1, cy - 3, wing)
        else:
            _put(a, cx - 3, cy - 2, wing)
            _put(a, cx + 2, cy - 2, wing)
        frames.append(Image.fromarray(a))
    return frames


def _theme_props(st, theme):
    """Two small props that only this theme has (pixel dicts, 16x16, standing on the bottom row)."""
    R = st.ramps
    g = lambda r, lv: R[r][min(len(R[r]) - 1, lv)] if r in R else R["grey"][lv]
    out = []
    if theme == "desert":
        cac = {(7, y): g("green", 2) for y in range(6, 16)} | {(8, y): g("green", 3) for y in range(6, 16)}
        cac |= {(5, y): g("green", 2) for y in range(8, 12)} | {(6, 11): g("green", 2)}
        cac |= {(10, y): g("green", 3) for y in range(9, 13)} | {(9, 12): g("green", 3)}
        skull = {(x, y): g("grey", 6) for x in range(5, 10) for y in range(12, 15)} | {(6, 13): g("grey", 1), (8, 13): g("grey", 1),
                                                                                     (6, 15): g("grey", 5), (8, 15): g("grey", 5)}
        out = [cac, skull]
    elif theme == "snow":
        crys = {(7, y): g("ice", 4) for y in range(7, 16)} | {(6, y): g("ice", 3) for y in range(10, 16)} | \
               {(9, y): g("ice", 3) for y in range(11, 16)} | {(10, y): g("ice", 2) for y in range(13, 16)}
        drift = {(x, 15 - (1 if 5 < x < 11 else 0)): g("grey", 6) for x in range(3, 13)} | {(x, 15): g("grey", 5) for x in range(3, 13)}
        out = [crys, drift]
    elif theme == "cavern":
        cl = {}
        for x0, h, lv in ((5, 6, 3), (8, 9, 4), (11, 5, 3)):
            for y in range(16 - h, 16):
                cl[(x0, y)] = g("magic", lv)
                if y > 16 - h + 1:
                    cl[(x0 + 1, y)] = g("magic", lv - 1)
        shroom = {(x, 10): g("magic", 3) for x in range(5, 11)} | {(x, 9): g("magic", 4) for x in range(6, 10)} | \
                 {(7, y): g("grey", 5) for y in range(11, 16)}
        out = [cl, shroom]
    elif theme == "ruins":
        col = {(x, y): g("grey", 4 if x < 8 else 3) for x in range(6, 10) for y in range(7, 16)} | \
              {(x, 6): g("grey", 5) for x in range(5, 11)} | {(9, 7): None}
        col = {k: v for k, v in col.items() if v is not None}
        urn = {(x, y): g("rust", 2 if x < 8 else 1) for x in range(5, 11) for y in range(11, 16)} | {(x, 10): g("rust", 3) for x in range(6, 10)}
        out = [col, urn]
    elif theme == "storm":
        wood = {(x, 14 - x // 5): g("brown", 2 if x % 3 else 3) for x in range(2, 14)} | {(x, 15 - x // 5): g("brown", 1) for x in range(2, 14)}
        shell = {(x, y): g("skin", 3 if (x + y) % 2 else 2) for x in range(6, 11) for y in range(12, 16) if abs(x - 8) <= y - 11}
        out = [wood, shell]
    return out


def decor_atlas(st, theme="meadow"):
    """8 decorations, 16x16 cells, standing on the bottom row (placed on grass tops)."""
    th = THEMES[theme]
    G, B, R, P = st.ramps[th["top"]], st.ramps["brown"], st.ramps[th.get("flower", "red")], st.ramps[th.get("flower2", "purple")]
    cells = []

    def cell(pixels):
        a = np.zeros((16, 16, 4), np.uint8)
        for (x, y), c in pixels.items():
            _put(a, x, y, c)
        return add_outline(Image.fromarray(a), st.outline)

    def tuft(seed):
        px = {}
        rng = np.random.default_rng(seed)
        for i in range(5):
            x = 4 + i * 2 + int(rng.integers(-1, 2))
            hgt = int(rng.integers(3, 7))
            for y in range(hgt):
                px[(x + (1 if y > hgt - 2 and i % 2 else 0), 15 - y)] = G[3] if y > 1 else G[2]
        return px

    cells.append(cell(tuft(1)))
    cells.append(cell(tuft(2)))
    for petal in (R[2], st.ramps["blue"][3]):           # flowers
        px = {(7, 15): G[2], (7, 14): G[2], (7, 13): G[3], (6, 12): G[3], (7, 11): G[2], (8, 14): G[3]}
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            px[(7 + dx, 9 + dy)] = petal
        px[(7, 9)] = st.ramps["gold"][4]
        cells.append(cell(px))
    px = {}                                              # mushroom
    for x in range(4, 11):
        px[(x, 10)] = R[2]
        px[(x, 9)] = R[3] if x in (5, 6) else R[2]
    for x in range(5, 10):
        px[(x, 8)] = R[2]
    px[(6, 9)] = st.ramps["grey"][6]
    px[(8, 8)] = st.ramps["grey"][6]
    for y in range(11, 16):
        px[(7, y)] = B[4]
        px[(6, y)] = B[3]
    cells.append(cell(px))
    px = {}                                              # pebbles
    for (x, y, lv) in ((5, 15, 3), (6, 15, 3), (7, 15, 2), (6, 14, 4), (5, 14, 3), (7, 14, 3), (10, 15, 2), (11, 15, 2), (10, 14, 3)):
        px[(x, y)] = st.ramps["grey"][lv]
    cells.append(cell(px))
    px = {}                                              # fern
    for y in range(8, 16):
        px[(8, y)] = G[2]
        if y % 2 == 0 and y < 15:
            for d in (1, 2, 3):
                if 8 - d >= 0:
                    px[(8 - d, y - d // 2)] = G[3]
                px[(8 + d, y - d // 2)] = G[3]
    cells.append(cell(px))
    px = {}                                              # lantern-bug stump (a small stump with a glowing moss dot)
    for x in range(5, 11):
        for y in range(12, 16):
            px[(x, y)] = B[1] if x in (5, 10) else B[2]
    for x in range(5, 11):
        px[(x, 11)] = B[3]
    px[(7, 11)] = B[4]
    px[(9, 13)] = G[4]
    cells.append(cell(px))
    themed = _theme_props(st, theme)
    for slot, px in zip((4, 6), themed):                 # the theme's own props replace mushroom and fern
        cells[slot] = cell(px)
    atlas = Image.new("RGBA", (16 * len(cells), 16), (0, 0, 0, 0))
    for i, c in enumerate(cells):
        atlas.paste(c, (i * 16, 0))
    return atlas, len(cells)


# ---------------------------------------------------------------- voxel props

def lantern_spec(name="lantern"):
    """Checkpoint: a post with an arm and a hanging lantern; off = dark glass, on = lit glass + flickering flame."""
    mats = {"wood": "brown:1", "wood_hi": "brown:2", "iron": "grey:1", "iron_hi": "grey:3",
            "glass_off": "grey:2", "glass_on": {"c": "gold:3", "glow": True}, "flame": {"c": "fire:4", "glow": True},
            "flame_hot": {"c": "fire:5", "glow": True}}
    post = [{"box": [3, 2, 0, 4, 3, 22], "m": "wood"}, {"box": [3, 3, 0, 3, 3, 22], "m": "wood_hi"},
            {"box": [2, 1, 0, 5, 4, 1], "m": "wood"}, {"box": [3, 2, 21, 11, 3, 22], "m": "wood"},
            {"box": [5, 2, 19, 6, 3, 20], "m": "wood"}]
    lamp = [{"box": [8, 1, 18, 10, 4, 18], "m": "iron"}, {"box": [9, 2, 19, 9, 3, 20], "m": "iron"},
            {"box": [7, 0, 16, 11, 5, 17], "m": "iron"}, {"box": [7, 0, 10, 11, 5, 10], "m": "iron"},
            {"box": [7, 0, 11, 7, 0, 15], "m": "iron_hi"}, {"box": [11, 0, 11, 11, 0, 15], "m": "iron"},
            {"box": [7, 5, 11, 7, 5, 15], "m": "iron"}, {"box": [11, 5, 11, 11, 5, 15], "m": "iron"}]
    glass = lambda m: [{"box": [8, 0, 11, 10, 0, 15], "m": m}, {"box": [7, 1, 11, 7, 4, 15], "m": m},
                       {"box": [11, 1, 11, 11, 4, 15], "m": m}, {"box": [8, 5, 11, 10, 5, 15], "m": m}]
    parts = {"post": {"ops": post}, "lamp": {"ops": lamp}, "glass_off": {"ops": glass("glass_off")},
             "glass_on": {"ops": glass("glass_on"), "hidden": True},
             "flame_a": {"ops": [{"box": [9, 2, 12, 9, 3, 14], "m": "flame"}, {"box": [9, 2, 13, 9, 2, 13], "m": "flame_hot"}], "hidden": True},
             "flame_b": {"ops": [{"box": [9, 2, 12, 9, 3, 13], "m": "flame"}, {"box": [8, 2, 12, 8, 2, 12], "m": "flame"},
                                 {"box": [9, 2, 12, 9, 2, 12], "m": "flame_hot"}], "hidden": True}}
    on = {"glass_off": [[0, {"vis": 0}]], "glass_on": [[0, {"vis": 1}]],
          "flame_a": [[0, {"vis": 1}], [1, {"vis": 0}], [2, {"vis": 1}], [3, {"vis": 0}]],
          "flame_b": [[0, {"vis": 0}], [1, {"vis": 1}], [2, {"vis": 0}], [3, {"vis": 1}]]}
    return {"name": name, "style": "ember", "materials": mats, "parts": parts,
            "anims": {"off": {"frames": 1, "fps": 1, "keys": {}}, "on": {"frames": 4, "fps": 8, "keys": on}},
            "render": {"dirs": 1, "outline": True, "projection": {"kind": "oblique", "ky": 0.3, "kz": 1.0}}}


def shrine_spec(name="shrine"):
    """Goal: a stone shrine with a great lantern bowl; off = cold, on = roaring flame."""
    mats = {"stone": "grey:3", "stone_d": "grey:2", "stone_hi": "grey:4", "moss": "green:2", "gold": "gold:2",
            "coal": "grey:1", "flame": {"c": "fire:3", "glow": True}, "flame_hi": {"c": "fire:4", "glow": True},
            "flame_core": {"c": "fire:5", "glow": True}}
    base = [{"box": [0, 0, 0, 21, 7, 2], "m": "stone_d"}, {"box": [2, 1, 3, 19, 6, 4], "m": "stone"},
            {"box": [6, 2, 5, 15, 5, 16], "m": "stone"}, {"box": [6, 5, 5, 6, 5, 16], "m": "stone_hi"},
            {"box": [4, 1, 17, 17, 6, 18], "m": "stone"}, {"box": [3, 0, 19, 18, 7, 20], "m": "gold"},
            {"box": [5, 1, 21, 16, 6, 21], "m": "coal"}, {"box": [0, 6, 2, 4, 7, 2], "m": "moss"},
            {"box": [15, 6, 3, 19, 6, 4], "m": "moss"}, {"box": [9, 6, 9, 12, 6, 12], "m": "gold"}]
    fa = [{"ellipsoid": [10.5, 3.5, 24, 4, 2.5, 4], "m": "flame"}, {"ellipsoid": [10.5, 3.5, 25, 2.5, 1.8, 3.5], "m": "flame_hi"},
          {"box": [10, 3, 23, 11, 4, 26], "m": "flame_core"}, {"box": [8, 3, 28, 8, 3, 29], "m": "flame_hi"}]
    fb = [{"ellipsoid": [10.5, 3.5, 24, 4.5, 2.5, 3.5], "m": "flame"}, {"ellipsoid": [10.5, 3.5, 25, 3, 1.8, 3], "m": "flame_hi"},
          {"box": [10, 3, 23, 11, 4, 25], "m": "flame_core"}, {"box": [13, 3, 28, 13, 3, 30], "m": "flame_hi"}]
    parts = {"base": {"ops": base}, "flame_a": {"ops": fa, "hidden": True}, "flame_b": {"ops": fb, "hidden": True}}
    on = {"flame_a": [[0, {"vis": 1}], [1, {"vis": 0}], [2, {"vis": 1}], [3, {"vis": 0}]],
          "flame_b": [[0, {"vis": 0}], [1, {"vis": 1}], [2, {"vis": 0}], [3, {"vis": 1}]]}
    return {"name": name, "style": "ember", "materials": mats, "parts": parts,
            "anims": {"off": {"frames": 1, "fps": 1, "keys": {}}, "on": {"frames": 4, "fps": 10, "keys": on}},
            "render": {"dirs": 1, "outline": True, "projection": {"kind": "oblique", "ky": 0.3, "kz": 1.0}}}


# ---------------------------------------------------------------- build

def render_kit(out_dir, theme="meadow", style="ember"):
    """Write the whole side-view kit to out_dir/<kit>/ files; returns (paths, report)."""
    from . import voxel
    st = Style.load(style)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rep = Report(f"side_kit:{theme}")
    files = {}
    atlas = terrain_atlas(st, theme)
    atlas.save(out / "terrain.png")
    files["terrain"] = out / "terrain.png"
    check_pixel_image(atlas, st, rep)
    for k, im in parallax(st, theme).items():
        im.save(out / f"{k}.png")
        files[k] = out / f"{k}.png"
        r = check_pixel_image(im, st)
        rep.check(f"{k} 像素规范", r.passed)
        if k != "parallax_sky":   # seamless: the skyline jump across the wrap is no bigger than anywhere inside
            a = np.array(im)[..., 3] > 0
            hgt = np.array([int(np.argmax(a[:, x])) if a[:, x].any() else a.shape[0] for x in range(a.shape[1])])
            inner = int(np.abs(np.diff(hgt)).max())
            seam = abs(int(hgt[0]) - int(hgt[-1]))
            rep.check(f"{k} 左右无缝（接缝落差 {seam} ≤ 内部最大落差 {inner}）", seam <= inner)
    dec, n = decor_atlas(st, theme)
    dec.save(out / "decor.png")
    files["decor"] = out / "decor.png"
    rep.check("装饰物像素规范", check_pixel_image(dec, st).passed, f"{n} 种")
    write_json(out / "side_kit.json", {"theme": theme, "weather": THEMES[theme].get("weather", ""), "tile": 16, "atlas_cols": 8, "decor": n,
                                       "mask_bits": {"N": 1, "E": 2, "S": 4, "W": 8},
                                       "variants": {"15": [[7, 1], [0, 2], [1, 2], [2, 2]], "14": [[6, 1], [3, 2], [4, 2], [5, 2]]},
                                       "plank": {"l": [0, 3], "m": [1, 3], "r": [2, 3], "single": [3, 3]}, "spike": [4, 3],
                                       "parallax": {"parallax_sky": 0.0, "parallax_far": 0.08, "parallax_mid": 0.25, "parallax_near": 0.5}})
    # mask tiles must differ from each other (each neighbour combination reads differently)
    tiles = [np.array(atlas.crop(((m % 8) * 16, (m // 8) * 16, (m % 8) * 16 + 16, (m // 8) * 16 + 16))).tobytes() for m in range(16)]
    rep.check("16 种拼接瓦片互不相同", len(set(tiles)) == 16)
    (out / "side_kit_check.txt").write_text(rep.text())
    return files, rep


def render_props(assets_dir, style="ember"):
    """Firefly (painted) + lantern and shrine (voxel) as Godot SpriteFrames folders under assets_dir."""
    from . import voxel
    st = Style.load(style)
    reps = []
    ff = firefly_frames(st)
    d = Path(assets_dir) / "firefly"
    d.mkdir(parents=True, exist_ok=True)
    sheet = Image.new("RGBA", (10 * len(ff), 10), (0, 0, 0, 0))
    for i, f in enumerate(ff):
        sheet.paste(f, (i * 10, 0))
    sheet.save(d / "firefly.png")
    (d / "firefly.tres").write_text(godot_spriteframes("res://assets/firefly/firefly.png",
                                                       [{"name": "default", "row": 0, "count": len(ff), "fps": 10, "loop": True}], 10, 10))
    write_json(d / "firefly.json", {"name": "firefly", "cell": [10, 10], "origin": [5, 5], "dirs": ["s"], "kind": "painted"})
    r = check_pixel_image(sheet, st, Report("firefly"))
    (d / "firefly_check.txt").write_text(r.text())
    reps.append(r)
    for spec in (lantern_spec(), shrine_spec()):
        res = voxel.render(spec, Path(assets_dir) / spec["name"])
        reps.append(res["report"])
    return reps


# ---------------------------------------------------------------- theme board (C3: 一眼可区分)

def _weather_marks(a, kind, seed=5):
    """A still frame of the theme's weather for previews (the games animate the same kinds)."""
    rng = np.random.default_rng(seed)
    h, w = a.shape[:2]
    col = {"rain": (191, 217, 255), "snow": (255, 255, 255), "dust": (242, 199, 133), "motes": (219, 115, 204),
           "pollen": (255, 235, 128), "leaves": (99, 199, 77)}.get(kind)
    if not col:
        return a
    n = {"rain": 110, "snow": 80, "dust": 70, "motes": 46, "pollen": 26, "leaves": 18}[kind]
    for _ in range(n):
        x, y = int(rng.integers(0, w)), int(rng.integers(0, h))
        pts = [(x - i // 3, y + i) for i in range(7)] if kind == "rain" else \
            [(x + i, y) for i in range(4)] if kind == "dust" else [(x, y), (x + 1, y)] if kind == "leaves" else [(x, y)]
        for px, py in pts:
            if 0 <= px < w and 0 <= py < h:
                a[py, px, :3] = (a[py, px, :3] * 0.45 + np.array(col) * 0.55).astype(np.uint8)
    return a


def theme_scene(st, theme):
    """320x180 preview of a theme: parallax, a strip of ground tiles with decor, and the weather."""
    th = THEMES[theme]
    p = parallax(st, theme)
    img = p["parallax_sky"].convert("RGBA")
    for k in ("parallax_far", "parallax_mid", "parallax_near"):
        img.alpha_composite(p[k])
    atlas = terrain_atlas(st, theme)
    dec, n = decor_atlas(st, theme)
    tile = lambda m: atlas.crop(((m % 8) * 16, (m // 8) * 16, (m % 8) * 16 + 16, (m // 8) * 16 + 16))
    for i in range(20):                                    # ground: top row with grass, one row of fill under it
        mask = (E if i < 19 else 0) | (W if i > 0 else 0) | S
        img.alpha_composite(tile(mask), (i * 16, 148))
        img.alpha_composite(tile(mask | N), (i * 16, 164))
        if i % 3 == 1:
            j = (i // 3) % n
            img.alpha_composite(dec.crop((j * 16, 0, j * 16 + 16, 16)), (i * 16, 133))
    a = _weather_marks(np.array(img), th.get("weather", ""))
    return Image.fromarray(a)


def _skyline(img):
    a = np.array(img)[..., 3] > 0
    return np.array([int(np.argmax(a[:, x])) if a[:, x].any() else a.shape[0] for x in range(a.shape[1])], float)


def theme_board(out=None, style="ember", themes=None):
    """Every theme side by side (3 columns) plus the distinctness check: for every pair of themes the skylines of
    the mid and near layers differ by ≥ 6 px on average, or the scene colours differ by ≥ 40 (mean RGB distance)."""
    st = Style.load(style)
    themes = themes or list(THEMES)
    scenes, sky, mean = {}, {}, {}
    for t in themes:
        scenes[t] = theme_scene(st, t)
        p = parallax(st, t)
        sky[t] = np.concatenate([_skyline(p["parallax_mid"]), _skyline(p["parallax_near"])])
        mean[t] = np.array(scenes[t].convert("RGB")).reshape(-1, 3).mean(0)
    rep = Report(f"themes:{len(themes)}")
    close = []
    for i, a in enumerate(themes):
        for b in themes[i + 1:]:
            ds = float(np.abs(np.sort(sky[a]) - np.sort(sky[b])).mean() + np.abs(sky[a] - sky[b]).mean()) / 2
            dc = float(np.linalg.norm(mean[a] - mean[b]))
            if ds < 6 and dc < 40:
                close.append(f"{a}/{b}（剪影差 {ds:.1f}px，色差 {dc:.0f}）")
    rep.check("主题两两可区分（剪影或主色）", not close, "；".join(close) or f"{len(themes)} 套")
    cols = 3
    W, H = 320, 180
    board = Image.new("RGB", (cols * (W + 8) + 8, ((len(themes) + cols - 1) // cols) * (H + 26) + 8), (24, 20, 37))
    from PIL import ImageDraw
    d = ImageDraw.Draw(board)
    for i, t in enumerate(themes):
        x, y = 8 + (i % cols) * (W + 8), 8 + (i // cols) * (H + 26)
        board.paste(scenes[t].convert("RGB"), (x, y))
        d.text((x + 2, y + H + 6), f"{t} · {THEMES[t].get('weather', '')}", fill=(234, 212, 170))
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        board.resize((board.width * 2, board.height * 2), Image.NEAREST).save(out)
    return board, rep


from .tools import tool  # noqa: E402


@tool("scene_themes", "The side-view scene themes (meadow, ruins, storm, snow, desert, cavern): each one's landform, "
      "skyline shapes, ground texture, props and weather (pollen, leaves, rain, snow, dust, motes), plus a board of all "
      "of them side by side with the distinctness check. A platformer project picks one with project.json side_theme "
      "(its kit is re-rendered by project_build).", {"out": {"type": "string", "default": "",
                                                           "description": "where to save the board PNG (optional)"}})
def t_scene_themes(args):
    out = args.get("out") or ""
    _, rep = theme_board(out or None)
    return {"themes": {t: {"weather": v.get("weather", ""), "texture": v.get("texture", ""), "shape": v.get("shape", {}),
                           "ceiling": bool(v.get("ceiling"))} for t, v in THEMES.items()},
            "board": out or None, "check_text": rep.text(), "passed": rep.passed}
