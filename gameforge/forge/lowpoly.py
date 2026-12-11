"""Low-poly procedural meshes (A Short Hike / Monument Valley look): flat-shaded triangles, a small colour set, soft light.

Recipe -> mesh (primitives with ops) -> glTF 2.0 (per-face vertex colours, flat normals) + software-rendered previews:
  - 'lowpoly' preview: 2x supersampled z-buffer render with lambert + rim + ambient, 4 view angles
  - 'pixel' preview: the same mesh rendered small and quantized to the style palette, so low-poly models can also feed the
    pixel pipeline (3D -> pixel art, as with the voxel renderer)

Recipe:
  {"name": "pine", "seed": 3, "parts": [
     {"shape": "cyl",    "r": 0.12, "h": 0.5, "sides": 6, "color": "#6b4a2f"},
     {"shape": "cone",   "r": 0.6,  "h": 0.8, "sides": 7, "at": [0, 0.4, 0], "color": "#3f7d4f", "jitter": 0.05},
     {"shape": "sphere", "r": 0.5, "subdiv": 1, "at": [0,1,0], "scale": [1, .8, 1], "jitter": .08, "color": "#5fa35a"},
     {"shape": "box",    "size": [1, .4, 1], "at": [0, .2, 0], "rot": [0, 30, 0], "color": "#a77b4f"},
     {"shape": "prism",  "size": [1, .5, 1], ...}]}           # triangular roof
Units: metres, y up, origin at the model's base centre (Godot convention).
"""
import base64
import io
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

from .core import Style, Report, write_json, save_gif
from .tools import tool, RECIPE, OUT, PROJ, _recipe, _out

TRI_BUDGET = 3000  # per prop; A Short Hike props sit in the hundreds


def _hex(c):
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float) / 255


# ---------- primitives (return V (n,3), F (m,3)) ----------
def _cyl(r, h, sides, r2=None):
    r2 = r if r2 is None else r2
    a = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    bot = np.stack([np.cos(a) * r, np.zeros(sides), np.sin(a) * r], 1)
    top = np.stack([np.cos(a) * r2, np.full(sides, h), np.sin(a) * r2], 1)
    V = np.vstack([bot, top, [[0, 0, 0], [0, h, 0]]])
    F = []
    cb, ct = 2 * sides, 2 * sides + 1
    for i in range(sides):
        j = (i + 1) % sides
        if r2 > 1e-6:
            F += [[i, sides + i, j], [j, sides + i, sides + j]]
            F.append([ct, sides + j, sides + i])
        else:
            F.append([i, ct, j])
        F.append([cb, i, j])
    return V, np.array(F)


def _sphere(r, subdiv):
    t = (1 + 5 ** .5) / 2
    V = [[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t],
         [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]]
    F = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6],
         [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
    V = [np.array(v, float) / np.linalg.norm(v) for v in V]
    for _ in range(subdiv):
        cache, nf = {}, []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                m = V[a] + V[b]
                V.append(m / np.linalg.norm(m))
                cache[k] = len(V) - 1
            return cache[k]
        for a, b, c in F:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [[a, ab, ca], [b, bc, ab], [c, ca, bc], [ab, bc, ca]]
        F = nf
    return np.array(V) * r + [0, r, 0], np.array(F)


def _box(sx, sy, sz):
    x, y, z = sx / 2, sy, sz / 2
    V = np.array([[-x, 0, -z], [x, 0, -z], [x, 0, z], [-x, 0, z], [-x, y, -z], [x, y, -z], [x, y, z], [-x, y, z]], float)
    F = [[0, 1, 2], [0, 2, 3], [4, 6, 5], [4, 7, 6], [0, 4, 5], [0, 5, 1], [1, 5, 6], [1, 6, 2], [2, 6, 7], [2, 7, 3],
         [3, 7, 4], [3, 4, 0]]
    return V, np.array(F)


def _prism(sx, sy, sz):
    x, z = sx / 2, sz / 2
    V = np.array([[-x, 0, -z], [x, 0, -z], [x, 0, z], [-x, 0, z], [-x, sy, 0], [x, sy, 0]], float)
    F = [[0, 1, 2], [0, 2, 3], [0, 4, 5], [0, 5, 1], [3, 2, 5], [3, 5, 4], [0, 3, 4], [1, 5, 2]]
    return V, np.array(F)


def _rot(deg):
    rx, ry, rz = [math.radians(d) for d in deg]
    X = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
    Y = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
    Z = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
    return Y @ X @ Z


def _fix_winding(V, F, centre):
    """Make every face point away from the part's centre (primitives are convex)."""
    out = []
    for f in F:
        a, b, c = V[f]
        n = np.cross(b - a, c - a)
        out.append(f if np.dot(n, (a + b + c) / 3 - centre) >= 0 else f[::-1])
    return np.array(out)


def build(recipe):
    rng = np.random.default_rng(recipe.get("seed", 1))
    Vs, Fs, Cs = [], [], []
    base = 0
    for p in recipe["parts"]:
        s = p["shape"]
        if s == "cyl":
            V, F = _cyl(p.get("r", .5), p.get("h", 1), p.get("sides", 6), p.get("r2"))
        elif s == "cone":
            V, F = _cyl(p.get("r", .5), p.get("h", 1), p.get("sides", 6), 0)
        elif s == "sphere":
            V, F = _sphere(p.get("r", .5), p.get("subdiv", 1))
        elif s == "box":
            V, F = _box(*p.get("size", [1, 1, 1]))
        elif s == "prism":
            V, F = _prism(*p.get("size", [1, 1, 1]))
        else:
            raise ValueError(f"unknown shape {s}")
        centre = V.mean(0)
        F = _fix_winding(V, F, centre)
        if p.get("jitter"):
            # merge-safe jitter: same position -> same offset, so the surface stays closed
            key = np.round(V, 4)
            uniq, inv = np.unique(key, axis=0, return_inverse=True)
            off = rng.normal(0, p["jitter"], uniq.shape)
            off[:, 1] *= p.get("jitter_y", 1.0)
            V = V + off[inv.reshape(-1)]
        V = V * np.array(p.get("scale", [1, 1, 1]), float)
        V = V @ _rot(p.get("rot", [0, 0, 0])).T + np.array(p.get("at", [0, 0, 0]), float)
        Vs.append(V)
        Fs.append(F + base)
        col = _hex(p.get("color", "#888888"))
        tint = p.get("tint_var", 0.0)
        Cs += [np.clip(col * (1 + rng.choice([-tint, 0, tint])), 0, 1) for _ in F]
        base += len(V)
    return np.vstack(Vs), np.vstack(Fs), np.array(Cs)


# ---------- rendering ----------
LIGHT = np.array([-0.45, 0.8, 0.4]); LIGHT /= np.linalg.norm(LIGHT)


def _shade(V, F, C, ambient=.62, rim=.15, light=None):
    L = LIGHT if light is None else light
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    n = np.cross(b - a, c - a)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    lam = np.clip(n @ L, 0, 1)
    sky = np.clip(n[:, 1], 0, 1) * .12
    k = ambient + (1.08 - ambient) * lam + sky
    col = C * k[:, None] + np.array([.10, .08, .20]) * (1 - np.clip(k, 0, 1)[:, None]) * .5  # cool (blue-violet) shadows
    return np.clip(col, 0, 1), n


def render(V, F, C, size=128, yaw=45, pitch=30, ss=2, bounds=None):
    """Orthographic z-buffer rasterizer; returns RGBA image size x size."""
    # camera: rotate world by yaw around y then tilt by pitch around x
    ry, rx = math.radians(yaw), math.radians(pitch)
    Ry = np.array([[math.cos(ry), 0, -math.sin(ry)], [0, 1, 0], [math.sin(ry), 0, math.cos(ry)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(rx), math.sin(rx)], [0, -math.sin(rx), math.cos(rx)]])
    P = V @ Ry.T @ Rx.T
    # studio light fixed relative to the camera (upper-left-front) so every view reads the same way
    Lc = np.array([-.55, .65, -.52]); Lc /= np.linalg.norm(Lc)
    col, n = _shade(V, F, C, light=Lc @ Rx @ Ry)
    lo, hi = (bounds if bounds is not None else (P.min(0), P.max(0)))
    ext = max(hi[0] - lo[0], hi[1] - lo[1]) * 1.08
    cx, cy = (hi[0] + lo[0]) / 2, (hi[1] + lo[1]) / 2
    W = size * ss
    sx = (P[:, 0] - cx) / ext * W + W / 2
    sy = W / 2 - (P[:, 1] - cy) / ext * W
    sz = P[:, 2]
    img = np.zeros((W, W, 4))
    zb = np.full((W, W), np.inf)
    for i, f in enumerate(F):
        x, y, z = sx[f], sy[f], sz[f]
        x0, x1 = int(max(0, np.floor(x.min()))), int(min(W - 1, np.ceil(x.max())))
        y0, y1 = int(max(0, np.floor(y.min()))), int(min(W - 1, np.ceil(y.max())))
        if x1 < x0 or y1 < y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(d) < 1e-9:
            continue
        w0 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / d
        w1 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / d
        w2 = 1 - w0 - w1
        m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        zz = w0 * z[0] + w1 * z[1] + w2 * z[2]
        sub = zb[y0:y1 + 1, x0:x1 + 1]
        m &= zz < sub
        sub[m] = zz[m]
        img[y0:y1 + 1, x0:x1 + 1][m] = [*col[i], 1]
    # outline-free soft look: supersample down
    im = Image.fromarray((img * 255).astype(np.uint8), "RGBA")
    return im.resize((size, size), Image.LANCZOS) if ss > 1 else im


def pixelize(im, style, size=48, outline=True):
    """Low-poly render -> pixel sprite on the style palette (hard alpha, palette snap, 1px outline)."""
    small = im.resize((size, size), Image.BOX)
    a = np.array(small).astype(float)
    alpha = a[..., 3] > 110
    out = np.zeros((size, size, 4), np.uint8)
    for yy in range(size):
        for xx in range(size):
            if alpha[yy, xx]:
                out[yy, xx] = (*style.nearest(tuple(int(v) for v in a[yy, xx, :3])), 255)
    if outline:
        ol = np.array(style.outline)
        m = out[..., 3] > 0
        ring = np.zeros_like(m)
        ring[1:] |= m[:-1]; ring[:-1] |= m[1:]; ring[:, 1:] |= m[:, :-1]; ring[:, :-1] |= m[:, 1:]
        ring &= ~m
        out[ring] = (*ol[:3], 255)
    return Image.fromarray(out, "RGBA")


# ---------- export ----------
def write_gltf(V, F, C, name, path):
    """Flat shading: three unique vertices per face, flat NORMAL, colour from a tiny palette texture (nearest) via UV
    (Godot's importer ignores vertex colours unless the material asks for them), plus COLOR_0 for other engines."""
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    n = np.cross(b - a, c - a)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    P = np.stack([a, b, c], 1).reshape(-1, 3).astype(np.float32)
    N = np.repeat(n, 3, 0).astype(np.float32)
    keys = [tuple(int(round(v * 255)) for v in col) for col in C]
    pal = sorted(set(keys))
    idx = {k: i for i, k in enumerate(pal)}
    U = np.array([[(idx[k] + .5) / len(pal), .5] for k in keys for _ in range(3)], np.float32)
    lin = np.where(C <= .04045, C / 12.92, ((C + .055) / 1.055) ** 2.4)  # glTF vertex colours are linear
    COL = np.hstack([np.repeat(lin, 3, 0), np.ones((len(P), 1))]).astype(np.float32)
    img = Image.new("RGBA", (len(pal), 1))
    for i, k in enumerate(pal):
        img.putpixel((i, 0), (*k, 255))
    bio = io.BytesIO(); img.save(bio, "PNG")
    blob = P.tobytes() + N.tobytes() + U.tobytes() + COL.tobytes()
    o1, o2, o3 = P.nbytes, P.nbytes + N.nbytes, P.nbytes + N.nbytes + U.nbytes
    g = {"asset": {"version": "2.0", "generator": "gameforge lowpoly"}, "scene": 0, "scenes": [{"nodes": [0]}],
         "nodes": [{"name": name, "mesh": 0}],
         "meshes": [{"name": name, "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2, "COLOR_0": 3},
                                                  "material": 0}]}],
         "materials": [{"name": "lowpoly_flat", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0},
                                                                         "metallicFactor": 0, "roughnessFactor": 1}}],
         "textures": [{"source": 0, "sampler": 0}], "samplers": [{"magFilter": 9728, "minFilter": 9728}],
         "images": [{"uri": "data:image/png;base64," + base64.b64encode(bio.getvalue()).decode(), "name": "palette"}],
         "buffers": [{"byteLength": len(blob), "uri": "data:application/octet-stream;base64," + base64.b64encode(blob).decode()}],
         "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": P.nbytes, "target": 34962},
                         {"buffer": 0, "byteOffset": o1, "byteLength": N.nbytes, "target": 34962},
                         {"buffer": 0, "byteOffset": o2, "byteLength": U.nbytes, "target": 34962},
                         {"buffer": 0, "byteOffset": o3, "byteLength": COL.nbytes, "target": 34962}],
         "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(P), "type": "VEC3",
                        "min": P.min(0).tolist(), "max": P.max(0).tolist()},
                       {"bufferView": 1, "componentType": 5126, "count": len(N), "type": "VEC3"},
                       {"bufferView": 2, "componentType": 5126, "count": len(U), "type": "VEC2"},
                       {"bufferView": 3, "componentType": 5126, "count": len(COL), "type": "VEC4"}]}
    Path(path).write_text(json.dumps(g))


def check(name, V, F, C, views, rep):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    vol = np.sum(np.einsum("ij,ij->i", a, np.cross(b, c))) / 6
    cols = len({tuple(np.round(x, 2)) for x in C})
    rep.check(f"{name}: 面数在预算内（≤{TRI_BUDGET}）", len(F) <= TRI_BUDGET, f"{len(F)} 面")
    rep.check(f"{name}: 没有退化三角形", int((area < 1e-7).sum()) == 0, f"{int((area < 1e-7).sum())} 个")
    rep.check(f"{name}: 法线朝外（体积为正）", vol > 0, f"{vol:.3f} m³")
    rep.check(f"{name}: 底部贴地（y 最小≈0）", abs(V[:, 1].min()) < .05, f"{V[:, 1].min():.3f}")
    rep.check(f"{name}: 颜色数克制（≤ 12）", cols <= 12, f"{cols} 色")
    cover = [np.array(v)[..., 3].astype(bool).mean() for v in views]
    rep.check(f"{name}: 各视角都有画面（覆盖 8%–85%）", all(.08 < x < .85 for x in cover), ", ".join(f"{x:.0%}" for x in cover))


def render_recipe(recipe, out_dir, style):
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    name = recipe["name"]
    V, F, C = build(recipe)
    rep = Report(f"lowpoly:{name}")
    yaws = recipe.get("yaws", [45, 135, 225, 315])
    views = [render(V, F, C, size=recipe.get("preview", 128), yaw=y) for y in yaws]
    sheet = Image.new("RGBA", (len(views) * views[0].width, views[0].height))
    for i, v in enumerate(views):
        sheet.paste(v, (i * v.width, 0))
    sheet.save(out_dir / f"{name}_views.png")
    views[0].save(out_dir / f"{name}.png")
    px = [pixelize(render(V, F, C, size=128, yaw=y), style, recipe.get("pixel_size", 40)) for y in yaws]
    psheet = Image.new("RGBA", (len(px) * px[0].width, px[0].height))
    for i, v in enumerate(px):
        psheet.paste(v, (i * v.width, 0))
    psheet.save(out_dir / f"{name}_pixel.png")
    psheet.resize((psheet.width * 4, psheet.height * 4), Image.NEAREST).save(out_dir / f"{name}_pixel_4x.png")
    spin = [render(V, F, C, size=96, yaw=y) for y in range(0, 360, 30)]
    save_gif(spin, out_dir / f"{name}_spin.gif", fps=8, scale=2)
    write_gltf(V, F, C, name, out_dir / f"{name}.gltf")
    check(name, V, F, C, views, rep)
    write_json(out_dir / f"{name}.json", {"name": name, "tris": int(len(F)), "height_m": float(V[:, 1].max()),
                                          "files": [f"{name}.gltf", f"{name}_views.png", f"{name}_pixel.png"]})
    (out_dir / f"{name}_check.txt").write_text(rep.text())
    return {"name": name, "report": rep, "tris": int(len(F))}


# ---------- built-in kit (A Short Hike-ish outdoor set) ----------
KIT = [
    {"name": "lp_pine", "seed": 2, "parts": [
        {"shape": "cyl", "r": .1, "h": .45, "sides": 6, "color": "#7a5236"},
        {"shape": "cone", "r": .62, "h": .75, "sides": 7, "at": [0, .35, 0], "color": "#2f6b4f", "jitter": .03},
        {"shape": "cone", "r": .5, "h": .65, "sides": 7, "at": [0, .75, 0], "rot": [0, 20, 0], "color": "#3d8457", "jitter": .03},
        {"shape": "cone", "r": .34, "h": .55, "sides": 7, "at": [0, 1.12, 0], "rot": [0, 40, 0], "color": "#4f9c5e", "jitter": .02}]},
    {"name": "lp_oak", "seed": 5, "parts": [
        {"shape": "cyl", "r": .12, "r2": .08, "h": .7, "sides": 6, "color": "#7a5236"},
        {"shape": "sphere", "r": .5, "subdiv": 1, "at": [0, .55, 0], "scale": [1.1, .85, 1.1], "jitter": .06, "color": "#5ba454", "tint_var": .06},
        {"shape": "sphere", "r": .3, "subdiv": 1, "at": [.35, .6, .1], "jitter": .04, "color": "#6cb85c", "tint_var": .06}]},
    {"name": "lp_rock", "seed": 9, "parts": [
        {"shape": "sphere", "r": .45, "subdiv": 1, "scale": [1.3, .7, 1], "jitter": .07, "jitter_y": .5, "color": "#8b93a6", "tint_var": .05},
        {"shape": "sphere", "r": .22, "subdiv": 0, "at": [.5, 0, .2], "scale": [1, .8, 1], "jitter": .04, "color": "#9aa2b5"}]},
    {"name": "lp_house", "seed": 1, "parts": [
        {"shape": "box", "size": [1.2, .8, .9], "color": "#e8d3b0"},
        {"shape": "prism", "size": [1.35, .55, 1.05], "at": [0, .8, 0], "color": "#c4553f"},
        {"shape": "box", "size": [.26, .45, .04], "at": [.2, 0, -.46], "color": "#7a5236"},
        {"shape": "box", "size": [.22, .2, .04], "at": [-.3, .38, -.46], "color": "#7fc4d9"},
        {"shape": "box", "size": [.16, .45, .16], "at": [.35, .95, .15], "color": "#8b6f5e"}]},
    {"name": "lp_crystal", "seed": 4, "parts": [
        {"shape": "cyl", "r": .16, "r2": 0, "h": .9, "sides": 5, "color": "#9b6bd6"},
        {"shape": "cyl", "r": .1, "r2": 0, "h": .55, "sides": 5, "at": [.18, 0, .05], "rot": [0, 0, -20], "color": "#b48ae6"},
        {"shape": "cyl", "r": .09, "r2": 0, "h": .45, "sides": 5, "at": [-.15, 0, -.08], "rot": [15, 0, 18], "color": "#7f52c0"}]},
    {"name": "lp_mushroom", "seed": 6, "parts": [
        {"shape": "cyl", "r": .09, "r2": .07, "h": .35, "sides": 6, "color": "#efe4cf"},
        {"shape": "sphere", "r": .28, "subdiv": 1, "at": [0, .2, 0], "scale": [1, .55, 1], "color": "#d9534f"}]},
]


@tool("lowpoly_render", "Build a low-poly mesh from a recipe of primitives (cyl, cone, sphere, box, prism with jitter/rot/"
      "scale/colour) and export glTF (flat normals, vertex colours) + 4-view previews + a pixel-art version on the style "
      "palette + turntable gif, with mesh checks. Without a recipe renders the built-in outdoor kit (pine, oak, rock, "
      "house, crystal, mushroom).", {"recipe": RECIPE, "out": OUT, "project": PROJ, "style": {"type": "string", "default": "ember"}})
def lowpoly_render(args):
    style = Style.load(args.get("style", "ember"))
    project = args.get("project", "ember_crypt")
    recipes = [_recipe(args)] if args.get("recipe") else KIT
    res, items = [], []
    for r in recipes:
        out = _out(args, f"projects/{project}/assets/lowpoly/{r['name']}")
        if args.get("out") and len(recipes) > 1:      # the whole kit into one out folder: one subfolder per model
            out = out / r["name"]
        o = render_recipe(r, out, style)
        res.append({"name": o["name"], "tris": o["tris"], "out": str(out), "check": o["report"].dict()})
        items.append(out)
    # kit board: low-poly views on top, pixel versions below
    if len(recipes) > 1:
        tiles = [Image.open(Path(i) / f"{Path(i).name}.png") for i in items]
        pix = [Image.open(Path(i) / f"{Path(i).name}_pixel.png").crop((0, 0, 40, 40)).resize((120, 120), Image.NEAREST) for i in items]
        board = Image.new("RGBA", (len(tiles) * 136, 136 + 136), (238, 232, 220, 255))
        for k, (t, p) in enumerate(zip(tiles, pix)):
            board.alpha_composite(t, (k * 136 + 4, 4))
            board.alpha_composite(p, (k * 136 + 8, 140))
        bp = (_out(args, "") if args.get("out") else _out(args, f"projects/{project}/review")) / "p6_lowpoly_kit.png"
        bp.parent.mkdir(parents=True, exist_ok=True)
        board.save(bp)
    passed = all(r["check"]["passed"] for r in res)
    text = "\n".join(f"== {r['name']}: {sum(i['ok'] for i in r['check']['items'])}/{len(r['check']['items'])}" +
                     "".join(f"\n  [FAIL] {i['check']}：{i['detail']}" for i in r['check']['items'] if not i['ok']) for r in res)
    return {"passed": passed, "models": res, "check_text": text}
