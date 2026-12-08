"""Environment kit: dungeon tiles and props as voxel recipes (rendered with the same light, palette and outline
rules as characters), a Godot TileSet, and a painter's-order scene composer for mock screenshots.

Tile grid = 16 px. Floor tiles are 16x16. Wall blocks have a 16x16 footprint and are 16 voxels tall, so in the 3/4
oblique view they cover two cells: the top (dark cap) and the face (bricks) below it, as in Enter the Gungeon / Zelda.
"""
from pathlib import Path

import numpy as np
from PIL import Image

from .core import Style, Report, check_pixel_image, contact_sheet, write_json
from . import voxel


def _bricks(x0, y0, z0, w, h, axis, m_brick, m_mortar, bw=8, bh=4, offset=4):
    """Brick pattern on a vertical face (axis 'y' = face pointing south at y0) or horizontal ('z')."""
    ops = []
    if axis == "y":
        for row in range(h // bh + 1):
            z = z0 + row * bh
            ops.append({"box": [x0, y0, z, x0 + w - 1, y0, z], "m": m_mortar, "paint": True})
            off = (row % 2) * offset
            for x in range(x0 + off, x0 + w, bw):
                ops.append({"box": [x, y0, z, x, y0, z + bh - 1], "m": m_mortar, "paint": True})
    else:
        for row in range(h // bh + 1):
            y = y0 + row * bh
            ops.append({"box": [x0, y, z0, x0 + w - 1, y, z0], "m": m_mortar, "paint": True})
            off = (row % 2) * offset
            for x in range(x0 + off, x0 + w, bw):
                ops.append({"box": [x, y, z0, x, y + bh - 1, z0], "m": m_mortar, "paint": True})
    return ops


def kit_specs(theme="crypt"):
    S = {}
    stone = {"c": "grey:2", "jitter": 0.2}
    mats = {"s": stone, "m": "grey:1", "d": "grey:1", "t": {"c": "purple:1", "glow": True}, "tt": {"c": "purple:2", "glow": True}, "w": {"c": "brown:2", "jitter": .2},
            "wd": "brown:1", "g": "gold:3", "b": "grey:6", "bd": "grey:4", "f": {"c": "fire:4", "glow": True},
            "f2": {"c": "fire:3", "glow": True}, "moss": {"c": "green:2", "jitter": .3}, "r": "red:2", "cl": "brown:3"}
    for i in range(4):
        ops = [{"box": [0, 0, 0, 15, 15, 0], "m": "s"}] + _bricks(0, 0, 0, 16, 16, "z", "s", "m", 16 if i != 3 else 8, 8, 8)
        if i == 1:
            ops += [{"line": [3, 4, 0, 7, 8, 0], "m": "m", "paint": True}, {"line": [7, 8, 0, 9, 7, 0], "m": "m", "paint": True}]
        if i == 2:
            ops += [{"box": [10, 3, 0, 11, 4, 0], "m": "moss", "paint": True}]
        if i == 3:
            ops += [{"noise": {"m": "s", "alt": "m", "p": 0.04, "seed": 4}}]
        # floors carry the whole screen: calmer jitter than walls so actors read on top (Moonlighter/Gungeon floors)
        S[f"floor_{i}"] = {"materials": {**mats, "s": {"c": "grey:2", "jitter": 0.07}}, "ops": ops}
    wall = [{"box": [0, 0, 0, 15, 15, 15], "m": "s"}, {"box": [0, 0, 15, 15, 15, 15], "m": "t"},
            {"box": [0, 15, 15, 15, 15, 15], "m": "tt"}] + \
        _bricks(0, 15, 0, 16, 16, "y", "s", "m", 8, 4, 4)
    S["wall"] = {"materials": mats, "ops": wall}
    S["wall_torch"] = {"materials": mats, "ops": wall + [
        {"box": [7, 16, 7, 8, 17, 8], "m": "wd"}, {"box": [7, 17, 9, 8, 17, 9], "m": "g"},
        {"box": [7, 17, 10, 8, 17, 12], "m": "f2"}, {"box": [7, 17, 11, 7, 17, 13], "m": "f"}]}
    S["wall_banner"] = {"materials": mats, "ops": wall + [
        {"box": [5, 16, 5, 10, 16, 13], "m": "r"}, {"box": [5, 16, 13, 10, 16, 13], "m": "g"},
        {"box": [7, 16, 8, 8, 16, 10], "m": "g"}, {"box": [5, 16, 5, 5, 16, 5], "m": None}, {"box": [10, 16, 5, 10, 16, 5], "m": None}]}
    S["pillar"] = {"materials": mats, "ops": [
        {"box": [2, 2, 0, 13, 13, 2], "m": "s"}, {"cyl": [8, 8, 3, 20, 4.6], "m": "s"}, {"box": [2, 2, 21, 13, 13, 23], "m": "s"},
        {"box": [3, 3, 23, 12, 12, 23], "m": "d", "paint": True}]}
    S["barrel"] = {"materials": mats, "ops": [
        {"cyl": [6, 6, 0, 11, 5.2], "m": "w"}, {"cyl": [6, 6, 1, 1, 5.6], "m": "bd"}, {"cyl": [6, 6, 9, 9, 5.6], "m": "bd"},
        {"cyl": [6, 6, 11, 11, 4.2], "m": "wd", "paint": True}]}
    S["crate"] = {"materials": mats, "ops": [
        {"box": [0, 0, 0, 11, 11, 11], "m": "w"}, {"box": [0, 11, 0, 11, 11, 0], "m": "wd", "paint": True},
        {"box": [0, 11, 11, 11, 11, 11], "m": "wd", "paint": True}, {"box": [0, 11, 0, 0, 11, 11], "m": "wd", "paint": True},
        {"box": [11, 11, 0, 11, 11, 11], "m": "wd", "paint": True}, {"line": [0, 11, 0, 11, 11, 11], "m": "wd", "paint": True},
        {"box": [0, 0, 11, 11, 0, 11], "m": "wd", "paint": True}, {"box": [0, 0, 11, 0, 11, 11], "m": "wd", "paint": True},
        {"box": [11, 0, 11, 11, 11, 11], "m": "wd", "paint": True}]}
    S["pot"] = {"materials": {**mats, "c": {"c": "rust:3", "jitter": .2}, "cd": "rust:2"}, "ops": [
        {"ellipsoid": [5, 5, 4, 4.5, 4.5, 4.5], "m": "c"}, {"box": [0, 0, -5, 10, 10, -1], "m": None},
        {"cyl": [5, 5, 8, 10, 2.6], "m": "c"}, {"cyl": [5, 5, 10, 10, 3.2], "m": "cd"}, {"cyl": [5, 5, 10, 10, 1.6], "m": "t"}]}
    S["bones"] = {"materials": mats, "ops": [
        {"ellipsoid": [4, 4, 2, 2.6, 2.4, 2.4], "m": "b"}, {"box": [3, 6, 2, 3, 6, 2], "m": "t"}, {"box": [5, 6, 2, 5, 6, 2], "m": "t"},
        {"box": [0, 0, -3, 9, 9, -1], "m": None},
        {"line": [7, 2, 0, 13, 6, 0], "m": "bd"}, {"line": [8, 7, 0, 13, 3, 0], "m": "b"}]}
    S["door"] = {"materials": mats, "ops": wall + [
        {"box": [4, 15, 0, 11, 15, 11], "m": "t"}, {"box": [4, 16, 0, 11, 16, 10], "m": "w"},
        {"box": [7, 16, 0, 8, 16, 10], "m": "wd", "paint": True}, {"box": [3, 15, 12, 12, 16, 12], "m": "bd"},
        {"box": [9, 17, 5, 9, 17, 5], "m": "g"}]}
    S["brazier"] = {"materials": mats, "ops": [
        {"cyl": [5, 5, 0, 5, 1.6], "m": "bd"}, {"cyl": [5, 5, 6, 8, 4.2], "m": "bd"}, {"cyl": [5, 5, 8, 8, 3.2], "m": "f2", "paint": True},
        {"ellipsoid": [5, 5, 10, 2.5, 2.5, 3], "m": "f2"}, {"ellipsoid": [5, 5, 11, 1.2, 1.2, 2.5], "m": "f"}]}
    for k, v in S.items():
        v["name"] = k
        v["render"] = {"dirs": 1, "outline": k not in ("wall", "wall_torch", "wall_banner", "door") and not k.startswith("floor"),
                       "edges": True}
    return S


# ------------------------------------------------------------------ floor decals
# Flat overlays that break up large floors (Moonlighter / Enter the Gungeon rooms have rugs, cracks, puddles, moss):
# painted straight in 2D with the style palette, transparent background, placed by the Room builder.

def _line(a, x0, y0, x1, y1, col):
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        if 0 <= y0 < a.shape[0] and 0 <= x0 < a.shape[1]:
            a[y0, x0] = (*col, 255)
        if x0 == x1 and y0 == y1:
            return
        e2 = 2 * err
        if e2 >= dy:
            err += dy; x0 += sx
        if e2 <= dx:
            err += dx; y0 += sy


def _crack(st, seed, size=16):
    rng = np.random.default_rng(seed)
    a = np.zeros((size, size, 4), np.uint8)
    dark, lip = st.color("grey:1")[0], st.color("grey:3")[0]
    pts = [(int(rng.integers(2, 6)), int(rng.integers(3, 13)))]
    while pts[-1][0] < size - 3:
        x, y = pts[-1]
        pts.append((x + int(rng.integers(2, 4)), int(np.clip(y + rng.integers(-3, 4), 1, size - 2))))
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        _line(a, x0, y0 + 1, x1, y1 + 1, lip)          # lit lower lip first, crack on top (reads as a groove)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        _line(a, x0, y0, x1, y1, dark)
    bx, by = pts[len(pts) // 2]                         # one short branch
    _line(a, bx, by, bx + int(rng.integers(-2, 3)), max(0, by - int(rng.integers(2, 5))), dark)
    return a


def _rug(st, w=32, h=48):
    a = np.zeros((h, w, 4), np.uint8)
    field, field_d = st.color("red:1")[0], st.color("purple:2")[0]
    border, motif, fringe = st.color("gold:2")[0], st.color("gold:3")[0], st.color("brown:4")[0]
    a[2:h - 2, :] = (*field, 255)
    a[2:h - 2, [1, w - 2]] = (*border, 255)
    a[[3, h - 4], 1:w - 1] = (*border, 255)
    a[5:h - 5, 3:w - 3] = (*field_d, 255)                # inner panel
    cx, cy = w // 2, h // 2
    for y in range(h):
        for x in range(w):
            d = abs(x - cx + .5) / 9 + abs(y - cy + .5) / 13   # central diamond medallion
            if 2 <= y < h - 2 and 0.86 <= d <= 1.0:
                a[y, x] = (*motif, 255)
            elif 2 <= y < h - 2 and d < 0.42:
                a[y, x] = (*border, 255)
    for x in range(1, w - 1, 2):                           # tassels
        a[0:2, x] = (*fringe, 255)
        a[h - 2:h, x] = (*fringe, 255)
    rng = np.random.default_rng(5)                         # wear: a few faded pixels
    for _ in range(8):
        y, x = int(rng.integers(6, h - 6)), int(rng.integers(4, w - 4))
        a[y, x, :3] = st.darker(tuple(a[y, x, :3]), 1)
    return a


def _blob(st, w, h, ramp, levels, seed, hi=None):
    rng = np.random.default_rng(seed)
    a = np.zeros((h, w, 4), np.uint8)
    yy, xx = np.mgrid[0:h, 0:w]
    n = rng.normal(0, 0.12, (h, w))
    d = ((xx - (w - 1) / 2) / (w / 2)) ** 2 + ((yy - (h - 1) / 2) / (h / 2)) ** 2 + n
    outer, inner = st.color(f"{ramp}:{levels[0]}")[0], st.color(f"{ramp}:{levels[1]}")[0]
    a[d < 0.95] = (*outer, 255)
    a[d < 0.55] = (*inner, 255)
    if hi:
        c = st.color(hi)[0]
        for x in range(int(w * .3), int(w * .55)):
            a[int(h * .35), x] = (*c, 255)
    return a


def _rune(st, size=32):
    a = np.zeros((size, size, 4), np.uint8)
    c1, c2 = st.color("fire:0")[0], st.color("fire:2")[0]
    yy, xx = np.mgrid[0:size, 0:size]
    r = np.hypot(xx - (size - 1) / 2, (yy - (size - 1) / 2) * 1.0)
    a[(r > 13.2) & (r < 14.6)] = (*c1, 255)
    a[(r > 10.6) & (r < 11.5)] = (*c1, 255)
    m = size // 2
    pts = [(m, 4), (m + 10, m + 6), (m - 10, m + 6)]       # triangle of the ember sigil
    for p0, p1 in zip(pts, pts[1:] + pts[:1]):
        _line(a, *p0, *p1, c1)
    for x, y in pts:
        a[max(0, y - 1):y + 2, max(0, x - 1):x + 2] = (*c2, 255)
    a[m - 1:m + 2, m - 1:m + 2] = (*c2, 255)
    return a


def _rubble(st, seed=2, size=16):
    rng = np.random.default_rng(seed)
    a = np.zeros((size, size, 4), np.uint8)
    top, mid, low, ol = (st.color(f"grey:{i}")[0] for i in (4, 3, 2, 0))
    for _ in range(4):
        x, y = int(rng.integers(2, size - 4)), int(rng.integers(3, size - 4))
        s = int(rng.integers(2, 4))
        a[y - 1:y + s + 1, x - 1:x + s + 1] = (*ol, 255)
        a[y:y + s, x:x + s] = (*mid, 255)
        a[y, x:x + s] = (*top, 255)
        a[y + s - 1, x + 1:x + s] = (*low, 255)
    return a


def paint_decals(style="ember"):
    st = Style.load(style)
    D = {"decal_crack_0": _crack(st, 3), "decal_crack_1": _crack(st, 11), "decal_rug": _rug(st),
         "decal_puddle": _blob(st, 22, 12, "blue", (1, 2), 4, hi="blue:3"),
         "decal_moss": _blob(st, 14, 9, "green", (1, 2), 9), "decal_rune": _rune(st), "decal_rubble": _rubble(st)}
    return {k: Image.fromarray(v) for k, v in D.items()}


def render_kit(out_dir=None, style="ember"):
    st = Style.load(style)
    tiles = {}
    rep = Report("env:crypt_kit")
    for k, spec in kit_specs().items():
        spec["style"] = style
        res = voxel.render(spec, Path(out_dir) / k if out_dir else None, preview=False)
        tiles[k] = list(res["frames"].values())[0][0]
        if k.startswith("floor"):
            tiles[k] = tiles[k].crop((0, 0, 16, 16))
            if out_dir:
                tiles[k].save(Path(out_dir) / k / f"{k}.png")
        rep.check(f"{k} 像素规范", res["report"].passed, "" if res["report"].passed else res["report"].text())
    for k, im in paint_decals(style).items():
        tiles[k] = im
        if out_dir:
            (Path(out_dir) / k).mkdir(parents=True, exist_ok=True)
            im.save(Path(out_dir) / k / f"{k}.png")
        r2 = Report(k)
        check_pixel_image(im, st, r2)
        rep.check(f"{k} 像素规范", r2.passed, "" if r2.passed else r2.text())
    rep.check("地砖正好 16x16", all(tiles[f"floor_{i}"].size == (16, 16) for i in range(4)),
              str({tiles[f'floor_{i}'].size for i in range(4)}))
    rep.check("墙块正好 16x32（顶面 + 正面）", tiles["wall"].size == (16, 32), str(tiles["wall"].size))
    if out_dir:
        contact_sheet(list(tiles.items()), cols=8, scale=4).save(Path(out_dir) / "kit_board.png")
        (Path(out_dir) / "kit_check.txt").write_text(rep.text())
    return tiles, rep


def compose(layout, tiles, actors=(), W=None, H=None, cell=16, seed=3, style=None):
    """layout: list of strings ('#' wall, '.' floor, 'T' torch wall, 'B' banner wall, 'D' door, ' ' void).
    actors: list of (image, x_px, y_px_feet, origin_x, origin_y) drawn in y order with props.
    Returns an RGBA image of the scene in painter's order (floor first, then rows of walls/props/actors back to front)."""
    rows, cols = len(layout), max(len(r) for r in layout)
    W = W or cols * cell
    H = H or rows * cell + cell
    img = Image.new("RGBA", (W, H), (24, 20, 37, 255))
    rng = np.random.default_rng(seed)
    for y, row in enumerate(layout):
        for x, ch in enumerate(row):
            if ch != " ":
                f = tiles[f"floor_{int(rng.choice([0, 0, 0, 0, 0, 1, 2, 3, 3]))}"]
                img.alpha_composite(f, (x * cell, y * cell + cell))
    if style is not None:      # contact shadow: floor right below a wall gets darker (reads as depth)
        a = np.array(img)
        for y, row in enumerate(layout[1:], 1):
            for x, ch in enumerate(row):
                if ch == "." and layout[y - 1][x] in "#TBD":
                    y0 = y * cell + cell
                    for yy in range(y0, y0 + 5):
                        for xx in range(x * cell, x * cell + cell):
                            a[yy, xx, :3] = style.darker(tuple(a[yy, xx, :3]), 1 if yy > y0 + 2 else 2)
                if ch == "." and x > 0 and row[x - 1] in "#TBD":
                    y0 = y * cell + cell
                    for yy in range(y0, y0 + cell):
                        for xx in range(x * cell, x * cell + 3):
                            a[yy, xx, :3] = style.darker(tuple(a[yy, xx, :3]), 1)
        img = Image.fromarray(a)
    # sprites sorted by baseline
    items = []
    wall_ch = {"#": "wall", "T": "wall_torch", "B": "wall_banner", "D": "door"}
    for y, row in enumerate(layout):
        for x, ch in enumerate(row):
            if ch in wall_ch:
                t = tiles[wall_ch[ch]]
                items.append(((y + 2) * cell - 0.5, t, x * cell, (y + 2) * cell - t.height))
    for im, fx, fy, ox, oy in actors:
        items.append((fy, im, int(fx - ox), int(fy - oy)))
    for _, im, x, y in sorted(items, key=lambda t: t[0]):
        img.alpha_composite(im, (x, y))
    return img
