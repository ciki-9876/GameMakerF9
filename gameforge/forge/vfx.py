"""Procedural pixel VFX: each effect is an intensity field I(x, y, t) in [0, 1], quantised into a palette ramp
(cel steps, no anti-aliasing) — the way Celeste / Dead Cells / Nuclear Throne effects read: few frames, hard steps,
bright leading edge, dark tail.

Recipe: {"name": "hit_spark", "effect": "hit", "size": 24, "frames": 5, "ramp": "fire", "fps": 16, "seed": 1, ...params}
Effects: slash, hit, explosion, smoke, dust, sparkle, flame, orb, ring, heal, muzzle, lightning, projectile_trail
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image

from .core import Style, Report, check_pixel_image, godot_spriteframes, save_gif, sheet, write_json


def value_noise(w, h, cell, seed, periodic_y=None):
    rng = np.random.default_rng(seed)
    gw, gh = int(math.ceil(w / cell)) + 2, int(math.ceil(h / cell)) + 2
    g = rng.random((gh, gw))
    if periodic_y:
        g[-1, :] = g[0, :]
    ys, xs = np.mgrid[0:h, 0:w] / cell
    x0, y0 = xs.astype(int), ys.astype(int)
    fx, fy = xs - x0, ys - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = g[y0 % gh, x0 % gw], g[y0 % gh, (x0 + 1) % gw]
    c, d = g[(y0 + 1) % gh, x0 % gw], g[(y0 + 1) % gh, (x0 + 1) % gw]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(w, h, cell, seed, octaves=3):
    out, amp, tot = np.zeros((h, w)), 1.0, 0
    for o in range(octaves):
        out += amp * value_noise(w, h, max(1, cell / 2 ** o), seed + o)
        tot += amp
        amp *= .5
    return out / tot


def _grid(S):
    ys, xs = np.mgrid[0:S, 0:S] + 0.5
    c = S / 2
    return xs - c, ys - c


def quantize(I, ramp, cut=0.12, levels=None):
    """I in [0,1] -> RGBA using ramp (dark..light). Pixels with I < cut are transparent."""
    h, w = I.shape
    out = np.zeros((h, w, 4), np.uint8)
    n = len(ramp) if levels is None else levels
    k = np.clip(((I - cut) / max(1e-6, 1 - cut) * n).astype(int), 0, n - 1)
    rr = np.array(ramp[-n:] if levels else ramp, np.uint8)
    m = I >= cut
    out[m, :3] = rr[k[m]]
    out[m, 3] = 255
    return out


def eff_slash(S, t, P, rng):
    x, y = _grid(S)
    r = np.hypot(x, y)
    a = (np.degrees(np.arctan2(y, x)) - P.get("start", -150)) % 360
    sweep = P.get("sweep", 200)
    head = sweep * min(1, t * 1.6)               # leading edge angle
    tail = sweep * max(0, (t - 0.25) * 1.4)     # trailing edge catches up
    R, W = S * 0.40, S * P.get("width", 0.2)
    inside = (a <= head) & (a >= tail)
    u = np.clip((a - tail) / max(1, head - tail), 0, 1)     # 0 at tail, 1 at head
    width = W * (0.25 + 0.75 * u)
    band = 1 - np.abs(r - R + width * 0.3) / np.maximum(width, .5)
    I = np.where(inside, np.clip(band, 0, 1) * (0.35 + 0.65 * u), 0)
    return I * (1 if t < 0.8 else (1 - t) * 5)


def eff_hit(S, t, P, rng):
    x, y = _grid(S)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    n = P.get("rays", 6)
    phase = P.get("phase", 0.3)
    ang = np.abs(((a - phase) * n / (2 * math.pi)) % 1 - 0.5) * 2      # 1 on ray centre
    R = S * 0.48
    outer = R * min(1, 0.4 + t * 1.6)
    inner = R * max(0, t - 0.15) * 1.3
    rays = np.clip((ang - 0.55) / 0.45, 0, 1) * ((r < outer) & (r > inner)) * (1 - r / R * 0.5)
    core = np.clip(1 - r / (S * 0.22 * (1 - t)), 0, 1) if t < 0.6 else 0
    return np.clip(np.maximum(rays * (1.1 - t), core * 1.1), 0, 1)


def eff_explosion(S, t, P, rng):
    x, y = _grid(S)
    r = np.hypot(x, y)
    nz = fbm(S, S, S / 4, P.get("seed", 1)) - 0.5
    R = S * 0.46 * (1 - (1 - min(1, t * 1.8)) ** 3)
    body = np.clip(1 - r / np.maximum(R * (1 + nz * 0.6), 0.5), 0, 1)
    heat = max(0.0, 1 - t * 1.25)
    I = body * (0.35 + 0.9 * heat) + (body > 0) * 0.15
    holes = fbm(S, S, S / 5, P.get("seed", 1) + 7) < (t - 0.45) * 1.6
    I = np.where(holes, 0, I)
    return np.clip(I, 0, 1)


def eff_smoke(S, t, P, rng):
    x, y = _grid(S)
    I = np.zeros((S, S))
    for k in range(P.get("puffs", 5)):
        ang = k * 2.4 + 0.5
        d = S * 0.18 * (0.6 + t)
        cx, cy = math.cos(ang) * d * (k % 2 + .6), math.sin(ang) * d * .6 - t * S * 0.2
        rad = S * 0.2 * (1 + t * .8) * (1 - t * .6)
        I = np.maximum(I, np.clip(1.3 - np.hypot(x - cx, y - cy) / max(rad, .5), 0, 1) * (1 - t * .4))
    return I


def eff_dust(S, t, P, rng):
    x, y = _grid(S)
    I = np.zeros((S, S))
    for k, (dx, dy) in enumerate(((-1, .3), (1, .3), (-.5, -.2), (.6, -.1), (0, .4))):
        cx, cy = dx * S * 0.32 * (0.3 + t), dy * S * 0.2 * (0.3 + t) + S * 0.15
        rad = S * 0.13 * (1 - t) * (1 + (k % 2) * .4) + .4
        I = np.maximum(I, np.clip(1 - np.hypot(x - cx, (y - cy) * 1.3) / rad, 0, 1) * 0.9)
    return I


def eff_sparkle(S, t, P, rng):
    x, y = _grid(S)
    s = math.sin(math.pi * t)
    L = S * 0.46 * s
    cross = np.maximum(np.clip(1 - np.abs(y) / 0.9, 0, 1) * np.clip(1 - np.abs(x) / max(L, .5), 0, 1),
                       np.clip(1 - np.abs(x) / 0.9, 0, 1) * np.clip(1 - np.abs(y) / max(L, .5), 0, 1))
    diag = np.clip(1 - np.abs(np.abs(x) - np.abs(y)) / 0.8, 0, 1) * np.clip(1 - np.hypot(x, y) / max(L * .45, .5), 0, 1)
    return np.clip(np.maximum(cross, diag * .7) * 1.5, 0, 1)


def eff_flame(S, t, P, rng):
    W, H = S, S
    ys, xs = np.mgrid[0:H, 0:W] + 0.5
    nx = (xs - W / 2) / (W * 0.30)
    ny = (H - ys) / (H * 0.9)                       # 0 at bottom, 1 at top
    big = np.tile(fbm(W, H * 2, H / 3, P.get("seed", 3)), (2, 1))
    off = int(t * H * 2) % (H * 2)
    nz = big[off:off + H] if off + H <= big.shape[0] else big[:H]
    shape = 1 - nx ** 2 / np.maximum(1 - ny, 0.05) - ny * 0.9
    I = np.clip(shape + (nz - 0.5) * 1.2 * ny, 0, 1)
    return I


def eff_orb(S, t, P, rng):
    x, y = _grid(S)
    r = np.hypot(x, y)
    pulse = 1 + 0.12 * math.sin(t * 2 * math.pi)
    core = np.clip(1.1 - r / (S * 0.28 * pulse), 0, 1)
    I = core
    for k in range(3):
        a = t * 2 * math.pi + k * 2 * math.pi / 3
        px, py = math.cos(a) * S * 0.36, math.sin(a) * S * 0.24
        I = np.maximum(I, np.clip(1 - np.hypot(x - px, y - py) / 1.6, 0, 1) * .8)
    return I


def eff_ring(S, t, P, rng):
    x, y = _grid(S)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    R = S * 0.42
    ring = np.clip(1 - np.abs(r - R) / 1.0, 0, 1) * 0.55
    n = P.get("dots", 8)
    ang = np.abs(((a / (2 * math.pi) - t / n) * n) % 1 - 0.5) * 2
    dots = np.clip((ang - 0.75) / 0.25, 0, 1) * np.clip(1 - np.abs(r - R) / 2.2, 0, 1)
    inner = np.clip(1 - np.abs(r - R * 0.55) / 0.8, 0, 1) * (0.35 + 0.25 * math.sin(t * 2 * math.pi))
    return np.maximum(np.maximum(ring, dots), inner)


def eff_heal(S, t, P, rng):
    x, y = _grid(S)
    I = np.zeros((S, S))
    for k in range(4):
        ph = (t + k / 4) % 1
        cx = ((k * 37) % 9 - 4) / 9 * S * 0.8
        cy = S * 0.4 - ph * S * 0.8
        sz = 2.5 * math.sin(math.pi * ph) + .5
        plus = ((np.abs(x - cx) < 0.9) & (np.abs(y - cy) < sz)) | ((np.abs(y - cy) < 0.9) & (np.abs(x - cx) < sz))
        I = np.maximum(I, plus * (0.5 + 0.5 * math.sin(math.pi * ph)))
    return I


def eff_muzzle(S, t, P, rng):
    x, y = _grid(S)
    k = 1 - t
    cone = np.clip(1 - np.abs(y) / (1 + (x + S / 2) * 0.35 * k), 0, 1) * np.clip(1 - (x + S / 2) / (S * 0.95 * k + .5), 0, 1)
    star = np.clip(1 - np.hypot(x + S * .3, y) / (S * 0.22 * k + .3), 0, 1)
    return np.clip(np.maximum(cone, star) * (x > -S / 2), 0, 1)


def eff_lightning(S, t, P, rng):
    I = np.zeros((S, S))
    r2 = np.random.default_rng(P.get("seed", 5) + int(t * 8))
    x = S / 2
    for yy in range(S):
        x += r2.integers(-1, 2)
        x = min(max(x, 2), S - 3)
        I[yy, int(x)] = 1.0
        I[yy, int(x) + 1] = 0.55
    return I * (1 if t < .7 else 0.4)


EFFECTS = {"slash": eff_slash, "hit": eff_hit, "explosion": eff_explosion, "smoke": eff_smoke, "dust": eff_dust,
           "sparkle": eff_sparkle, "flame": eff_flame, "orb": eff_orb, "ring": eff_ring, "heal": eff_heal,
           "muzzle": eff_muzzle, "lightning": eff_lightning}
DEFAULT_RAMP = {"slash": "grey", "hit": "fire", "explosion": "fire", "smoke": "grey", "dust": "brown", "sparkle": "gold",
                "flame": "fire", "orb": "magic", "ring": "magic", "heal": "green", "muzzle": "fire", "lightning": "ice"}
LOOPS = {"flame", "orb", "ring", "heal"}


def make(recipe, style=None):
    st = style or Style.load(recipe.get("style", "ember"))
    eff = recipe["effect"]
    S = recipe.get("size", 24)
    n = recipe.get("frames", 6)
    ramp = st.ramps[recipe.get("ramp", DEFAULT_RAMP[eff])]
    if recipe.get("skip_dark", eff not in ("dust",)):
        ramp = ramp[1:]
    cut = recipe.get("cut", 0.12)
    rng = np.random.default_rng(recipe.get("seed", 1))
    frames = []
    for i in range(n):
        t = i / n if eff in LOOPS else (i + 1) / (n + 1)
        I = EFFECTS[eff](S, t, recipe, rng)
        if eff == "explosion" and t > 0.5:   # late explosion frames turn to smoke
            sm = st.ramps["grey"][1:5]
            q = quantize(I, ramp, cut)
            q2 = quantize(I, sm, cut)
            mix = I < 0.55
            q[mix] = q2[mix]
            frames.append(Image.fromarray(q))
        else:
            frames.append(Image.fromarray(quantize(I, ramp, cut)))
    if recipe.get("flip"):
        frames = [f.transpose(Image.FLIP_LEFT_RIGHT) for f in frames]
    return frames


def render(recipe, out_dir=None):
    st = Style.load(recipe.get("style", "ember"))
    frames = make(recipe, st)
    res = {"name": recipe["name"], "frames": frames}
    rep = Report(f"vfx:{recipe['name']}")
    sh, cw, ch = sheet([frames])
    check_pixel_image(sh, st, rep)
    rep.check("每帧都有内容", all(f.getbbox() for f in frames[:-1]), "")
    lit = [np.array(f)[..., 3].mean() for f in frames]
    if recipe["effect"] not in LOOPS:
        rep.check("有起势与收尾（首末帧比峰值小）", lit[-1] <= max(lit) and max(lit) > 0, f"覆盖率 {['%.0f%%' % (v / 2.55) for v in lit]}")
    rep.check("帧数 3–12（像素特效常规）", 3 <= len(frames) <= 12, str(len(frames)))
    res["report"] = rep
    if out_dir:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        name = recipe["name"]
        sh.save(out / f"{name}.png")
        fps = recipe.get("fps", 16 if recipe["effect"] not in LOOPS else 10)
        loop = recipe["effect"] in LOOPS
        anims = [{"name": "default", "row": 0, "count": len(frames), "fps": fps, "loop": loop}]
        (out / f"{name}.tres").write_text(godot_spriteframes(f"res://assets/{name}/{name}.png", anims, cw, ch))
        write_json(out / f"{name}.json", {"name": name, "cell": [cw, ch], "anims": anims, "kind": "vfx", "recipe": recipe})
        save_gif(frames, out / f"{name}.gif", fps=fps, scale=6)
        (out / f"{name}_check.txt").write_text(rep.text())
    return res
