"""3D cartoon (toon) style: smooth primitive characters and props with a part hierarchy and keyframe animation,
cel-shaded previews (light bands + rim + ink outline) and animated glTF for Godot (toon material applied in-engine by
core/toon.gd). Benchmarks: The Legend of Zelda: The Wind Waker, Overcooked, A Hat in Time.

Recipe (props): {"name", "kind": "prop", "parts": [{"name", "parent"?, "pivot": [x,y,z], "shapes": [shape...]}],
                 "anims": {"idle": {"frames": 8, "fps": 8, "loop": true, "keys": {"part": [[frame, {"rot": [deg], "pos": [m]}], ...]}}}}
shape: {"shape": "ellipsoid", "at": [x,y,z], "r": [rx,ry,rz], "subdiv": 2} smooth;
       {"shape": "cyl"|"cone"|"box"|"prism", ...as lowpoly...} flat; any shape: "color", "rot", "smooth".
Recipe (characters): {"name", "kind": "chibi", "colors": {skin, hair, shirt, pants, shoes, eye, accent}, "hair": "bob|spiky|cap",
                      "weapon": "sword|staff|none", "anims": ["idle", "walk", "attack"]}
Units metres, y up, character faces +z, base at y=0.
"""
import base64
import io
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

from .core import Report, write_json, save_gif
from .lowpoly import _cyl, _sphere, _box, _prism, _rot, _fix_winding, _hex
from .tools import tool, RECIPE, OUT, PROJ, _recipe, _out

OUTLINE = np.array([.11, .08, .14])     # ink colour
TRI_BUDGET = 8000   # Overcooked / A Hat in Time characters sit around 3k–10k


# ---------------------------------------------------------------- geometry
def _shape(s):
    k = s["shape"]
    smooth = s.get("smooth", k == "ellipsoid")
    if k == "ellipsoid":
        V, F = _sphere(1.0, s.get("subdiv", 2))
        V = (V - [0, 1, 0]) * np.array(s.get("r", [.1, .1, .1]), float)
    elif k == "cyl":
        V, F = _cyl(s.get("r", .1), s.get("h", .2), s.get("sides", 10), s.get("r2"))
    elif k == "cone":
        V, F = _cyl(s.get("r", .1), s.get("h", .2), s.get("sides", 10), 0)
    elif k == "box":
        V, F = _box(*s.get("size", [.2, .2, .2]))
    elif k == "prism":
        V, F = _prism(*s.get("size", [.2, .2, .2]))
    else:
        raise ValueError(f"unknown shape {k}")
    F = _fix_winding(V, F, V.mean(0))
    V = V @ _rot(s.get("rot", [0, 0, 0])).T + np.array(s.get("at", [0, 0, 0]), float)
    if smooth:
        key = np.round(V, 5)
        uniq, inv = np.unique(key, axis=0, return_inverse=True)
        inv = inv.reshape(-1)
        fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])     # area-weighted face normals
        acc = np.zeros((len(uniq), 3))
        for j in range(3):
            np.add.at(acc, inv[F[:, j]], fn)
        N = acc[inv]
    else:   # flat: three own vertices per face
        V = V[F].reshape(-1, 3)
        F = np.arange(len(V)).reshape(-1, 3)
        fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        N = np.repeat(fn, 3, 0)
    N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
    return V, F, N


class Model:
    def __init__(self, recipe):
        self.recipe = recipe
        self.parts = []        # ordered parents first
        byname = {}
        for p in recipe["parts"]:
            shapes = []
            for s in p.get("shapes", []):
                V, F, N = _shape(s)
                shapes.append({"V": V, "F": F, "N": N, "color": _hex(s.get("color", "#cccccc"))})
            part = {"name": p["name"], "parent": p.get("parent"), "pivot": np.array(p.get("pivot", [0, 0, 0]), float),
                    "shapes": shapes}
            byname[p["name"]] = part
            self.parts.append(part)
        self.byname = byname
        self.anims = recipe.get("anims", {})

    def tris(self):
        return sum(len(s["F"]) for p in self.parts for s in p["shapes"])

    def pose(self, anim=None, frame=0.0):
        """World transforms (4x4) per part for an animation frame (linear interpolation between keys)."""
        keys = (self.anims.get(anim) or {}).get("keys", {}) if anim else {}
        M = {}
        for p in self.parts:
            rot, pos = _sample(keys.get(p["name"]), frame)
            par = p["parent"]
            ppiv = self.byname[par]["pivot"] if par else np.zeros(3)
            L = np.eye(4)
            L[:3, :3] = _rot(rot)
            L[:3, 3] = p["pivot"] - ppiv + pos
            M[p["name"]] = (M[par] @ L) if par else L
        return M

    def mesh(self, anim=None, frame=0.0):
        """Posed triangle soup: V (n,3), F, N, C per vertex, part id per face."""
        M = self.pose(anim, frame)
        Vs, Fs, Ns, Cs, Ids = [], [], [], [], []
        base = 0
        for i, p in enumerate(self.parts):
            T = M[p["name"]]
            for s in p["shapes"]:
                v = (s["V"] - p["pivot"]) @ T[:3, :3].T + T[:3, 3]
                n = s["N"] @ T[:3, :3].T
                Vs.append(v); Ns.append(n); Fs.append(s["F"] + base)
                Cs.append(np.repeat(s["color"][None], len(v), 0)); Ids.append(np.full(len(s["F"]), i))
                base += len(v)
        return np.vstack(Vs), np.vstack(Fs), np.vstack(Ns), np.vstack(Cs), np.concatenate(Ids)


def _sample(track, f):
    if not track:
        return [0, 0, 0], np.zeros(3)
    out = []
    for attr in ("rot", "pos"):
        pts = [(k[0], k[1][attr]) for k in track if attr in k[1]]
        if not pts:
            out.append(np.zeros(3))
            continue
        if f <= pts[0][0]:
            out.append(np.array(pts[0][1], float)); continue
        if f >= pts[-1][0]:
            out.append(np.array(pts[-1][1], float)); continue
        for (f0, a), (f1, b) in zip(pts, pts[1:]):
            if f0 <= f <= f1:
                t = (f - f0) / (f1 - f0)
                t = t * t * (3 - 2 * t)                     # smoothstep: cartoon ease in/out
                out.append(np.array(a, float) * (1 - t) + np.array(b, float) * t)
                break
    return list(out[0]), out[1]


# ---------------------------------------------------------------- cel renderer
def render(model, anim=None, frame=0.0, size=160, yaw=210, pitch=22, ss=3, bounds=None, bands=(.55, .05)):
    V, F, N, C, ids = model.mesh(anim, frame)
    ry, rx = math.radians(yaw), math.radians(pitch)
    Ry = np.array([[math.cos(ry), 0, -math.sin(ry)], [0, 1, 0], [math.sin(ry), 0, math.cos(ry)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(rx), math.sin(rx)], [0, -math.sin(rx), math.cos(rx)]])
    P = V @ Ry.T @ Rx.T
    if bounds is None:
        lo, hi = P.min(0), P.max(0)
    else:
        lo, hi = bounds
    ext = max(hi[0] - lo[0], hi[1] - lo[1]) * 1.12
    cx, cy = (hi[0] + lo[0]) / 2, (hi[1] + lo[1]) / 2
    W = size * ss
    sx = (P[:, 0] - cx) / ext * W + W / 2
    sy = W / 2 - (P[:, 1] - cy) / ext * W
    sz = P[:, 2]
    zb = np.full((W, W), np.inf)
    nb = np.zeros((W, W, 3))
    cb = np.zeros((W, W, 3))
    idb = np.full((W, W), -1)
    for i, f in enumerate(F):
        x, y, z = sx[f], sy[f], sz[f]
        x0, x1 = int(max(0, np.floor(x.min()))), int(min(W - 1, np.ceil(x.max())))
        y0, y1 = int(max(0, np.floor(y.min()))), int(min(W - 1, np.ceil(y.max())))
        if x1 < x0 or y1 < y0:
            continue
        d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(d) < 1e-12:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        w0 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / d
        w1 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / d
        w2 = 1 - w0 - w1
        m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        zz = w0 * z[0] + w1 * z[1] + w2 * z[2]
        sub = zb[y0:y1 + 1, x0:x1 + 1]
        m &= zz < sub
        if not m.any():
            continue
        sub[m] = zz[m]
        n = w0[..., None] * N[f[0]] + w1[..., None] * N[f[1]] + w2[..., None] * N[f[2]]
        nb[y0:y1 + 1, x0:x1 + 1][m] = n[m]
        cb[y0:y1 + 1, x0:x1 + 1][m] = C[f[0]]
        idb[y0:y1 + 1, x0:x1 + 1][m] = ids[i]
    cov = idb >= 0
    nb /= np.linalg.norm(nb, axis=2, keepdims=True) + 1e-12
    L = np.array([-.5, .7, -.5]); L /= np.linalg.norm(L)
    Lw = L @ Rx @ Ry
    Vw = np.array([0, 0, -1.0]) @ Rx @ Ry
    ndl = nb @ Lw
    lit = np.where(ndl > bands[0], 1.0, np.where(ndl > bands[1], .82, .62))        # three cel bands
    shadow_tint = np.array([.30, .32, .55])                                       # cool, saturated shadows
    col = cb * lit[..., None] + (1 - lit[..., None]) * shadow_tint * cb * .9
    rim = (1 - np.clip(nb @ (-Vw) * -1, 0, 1))
    rim = ((nb @ Vw) > -.25) & (ndl > -.2)                                         # thin rim light on silhouettes
    col = np.where(rim[..., None] & cov[..., None], np.clip(col * 1.18 + .06, 0, 1), col)
    # ink: silhouette + depth breaks + part changes with a depth step (Wind Waker-style line)
    ink = np.zeros((W, W), bool)
    t = max(1, int(round(ss * 1.6)))     # line thickness in supersampled pixels -> ~1.6px after downsampling (bold ink)
    zf = np.where(cov, zb, 1e9)
    for dy, dx in [(0, t), (t, 0), (0, -t), (-t, 0)]:
        sh_c = np.roll(np.roll(cov, dy, 0), dx, 1)
        sh_z = np.roll(np.roll(zf, dy, 0), dx, 1)
        sh_i = np.roll(np.roll(idb, dy, 0), dx, 1)
        ink |= cov & ~sh_c
        ink |= cov & sh_c & (sh_z < zf - .06)
        ink |= cov & sh_c & (sh_i != idb) & (sh_z < zf - .015)
    img = np.zeros((W, W, 4))
    img[..., :3] = col
    img[..., 3] = cov
    img[ink, :3] = OUTLINE
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGBA")
    return im.resize((size, size), Image.LANCZOS)


# ---------------------------------------------------------------- glTF with hierarchy + animations
def _quat(deg):
    R = _rot(deg)
    w = math.sqrt(max(0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2
    x = math.sqrt(max(0, 1 + R[0, 0] - R[1, 1] - R[2, 2])) / 2
    y = math.sqrt(max(0, 1 - R[0, 0] + R[1, 1] - R[2, 2])) / 2
    z = math.sqrt(max(0, 1 - R[0, 0] - R[1, 1] + R[2, 2])) / 2
    x = math.copysign(x, R[2, 1] - R[1, 2]); y = math.copysign(y, R[0, 2] - R[2, 0]); z = math.copysign(z, R[1, 0] - R[0, 1])
    return [x, y, z, w]


def write_gltf(model, path):
    name = model.recipe["name"]
    blob = bytearray()
    views, accs = [], []

    def add(arr, target=None, typ="VEC3", comp=5126, minmax=False):
        a = np.ascontiguousarray(arr)
        while len(blob) % 4:
            blob.append(0)
        v = {"buffer": 0, "byteOffset": len(blob), "byteLength": a.nbytes}
        if target:
            v["target"] = target
        blob.extend(a.tobytes())
        views.append(v)
        acc = {"bufferView": len(views) - 1, "componentType": comp, "count": len(a), "type": typ}
        if minmax:
            acc["min"] = a.min(0).tolist(); acc["max"] = a.max(0).tolist()
        accs.append(acc)
        return len(accs) - 1

    mats, matidx = [], {}
    meshes, nodes = [], [{"name": name, "children": []}]
    nidx = {}
    for p in model.parts:
        prims = []
        for s in p["shapes"]:
            key = tuple(np.round(s["color"], 3))
            if key not in matidx:
                lin = [float(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in s["color"]]
                matidx[key] = len(mats)
                mats.append({"name": "toon_" + "".join(f"{int(c * 255):02x}" for c in s["color"]),
                             "pbrMetallicRoughness": {"baseColorFactor": lin + [1], "metallicFactor": 0, "roughnessFactor": 1}})
            pa = add((s["V"] - p["pivot"]).astype(np.float32), 34962, minmax=True)
            na = add(s["N"].astype(np.float32), 34962)
            ia = add(s["F"].reshape(-1).astype(np.uint32), 34963, "SCALAR", 5125)
            prims.append({"attributes": {"POSITION": pa, "NORMAL": na}, "indices": ia, "material": matidx[key]})
        node = {"name": p["name"]}
        ppiv = model.byname[p["parent"]]["pivot"] if p["parent"] else np.zeros(3)
        node["translation"] = (p["pivot"] - ppiv).tolist()
        if prims:
            meshes.append({"name": p["name"], "primitives": prims})
            node["mesh"] = len(meshes) - 1
        nodes.append(node)
        nidx[p["name"]] = len(nodes) - 1
        parent = nidx[p["parent"]] if p["parent"] else 0
        nodes[parent].setdefault("children", []).append(len(nodes) - 1)
    anims = []
    for an, a in model.anims.items():
        fps, n = a.get("fps", 8), a.get("frames", 8)
        times = np.arange(n + (1 if a.get("loop", True) else 0), dtype=np.float32) / fps
        tacc = add(times, None, "SCALAR", minmax=True)
        samplers, chans = [], []
        for pn, track in a.get("keys", {}).items():
            p = model.byname[pn]
            frames = [i % n if a.get("loop", True) else i for i in range(len(times))]
            rots = np.array([_quat(_sample(track, f)[0]) for f in frames], np.float32)
            samplers.append({"input": tacc, "output": add(rots, None, "VEC4"), "interpolation": "LINEAR"})
            chans.append({"sampler": len(samplers) - 1, "target": {"node": nidx[pn], "path": "rotation"}})
            if any("pos" in k[1] for k in track):
                ppiv = model.byname[p["parent"]]["pivot"] if p["parent"] else np.zeros(3)
                tr = np.array([p["pivot"] - ppiv + _sample(track, f)[1] for f in frames], np.float32)
                samplers.append({"input": tacc, "output": add(tr, None, "VEC3"), "interpolation": "LINEAR"})
                chans.append({"sampler": len(samplers) - 1, "target": {"node": nidx[pn], "path": "translation"}})
        if chans:
            anims.append({"name": an, "samplers": samplers, "channels": chans})
    g = {"asset": {"version": "2.0", "generator": "gameforge toon"}, "scene": 0, "scenes": [{"nodes": [0]}],
         "nodes": nodes, "meshes": meshes, "materials": mats, "accessors": accs, "bufferViews": views,
         "buffers": [{"byteLength": len(blob), "uri": "data:application/octet-stream;base64," + base64.b64encode(bytes(blob)).decode()}]}
    if anims:
        g["animations"] = anims
    Path(path).write_text(json.dumps(g))
    return {"nodes": len(nodes), "animations": [a["name"] for a in anims], "materials": len(mats)}


# ---------------------------------------------------------------- chibi character builder
def chibi(r):
    c = {"skin": "#f2c9a0", "hair": "#6b3d2a", "shirt": "#3f78c8", "pants": "#3b3f58", "shoes": "#5a3a2a",
         "eye": "#1e1a2a", "accent": "#f0c040", "blade": "#dfe6ee", "wood": "#8a5a36", "orb": "#7fe0ff"}
    c.update(r.get("colors", {}))
    E = lambda at, rr, col, sub=2, rot=(0, 0, 0): {"shape": "ellipsoid", "at": at, "r": rr, "color": c.get(col, col), "subdiv": sub, "rot": list(rot)}
    parts = [
        {"name": "hips", "pivot": [0, .3, 0], "shapes": [E([0, .3, 0], [.12, .07, .1], "pants")]},
        {"name": "leg_l", "parent": "hips", "pivot": [-.065, .28, 0], "shapes": [
            E([-.065, .16, 0], [.05, .1, .05], "pants"), E([-.065, .04, .03], [.06, .045, .085], "shoes")]},
        {"name": "leg_r", "parent": "hips", "pivot": [.065, .28, 0], "shapes": [
            E([.065, .16, 0], [.05, .1, .05], "pants"), E([.065, .04, .03], [.06, .045, .085], "shoes")]},
        {"name": "body", "parent": "hips", "pivot": [0, .32, 0], "shapes": [
            E([0, .44, 0], [.14, .15, .11], "shirt"), E([0, .35, .095], [.1, .02, .02], "accent", 1)]},
        {"name": "head", "parent": "body", "pivot": [0, .56, 0], "shapes": [
            E([0, .74, 0], [.21, .19, .19], "skin", 3),
            E([-.075, .73, .175], [.028, .045, .02], "eye", 1), E([.075, .73, .175], [.028, .045, .02], "eye", 1),
            E([-.065, .745, .19], [.009, .012, .006], "#ffffff", 0), E([.085, .745, .19], [.009, .012, .006], "#ffffff", 0),
            E([-.13, .68, .15], [.03, .015, .01], "#f0a0a0", 1), E([.13, .68, .15], [.03, .015, .01], "#f0a0a0", 1)]},
        {"name": "arm_l", "parent": "body", "pivot": [-.15, .52, 0], "shapes": [
            E([-.18, .43, 0], [.04, .09, .04], "shirt"), E([-.19, .33, .0], [.04, .04, .04], "skin")]},
        {"name": "arm_r", "parent": "body", "pivot": [.15, .52, 0], "shapes": [
            E([.18, .43, 0], [.04, .09, .04], "shirt"), E([.19, .33, .0], [.04, .04, .04], "skin")]},
    ]
    hair = r.get("hair", "bob")
    head = parts[4]["shapes"]
    if hair == "bob":
        head += [E([0, .80, -.02], [.225, .16, .2], "hair", 2), E([0, .70, -.08], [.215, .14, .15], "hair", 2),
                 E([-.09, .86, .14], [.12, .05, .07], "hair", 2, (0, 0, 20)), E([.07, .87, .14], [.1, .05, .07], "hair", 2, (0, 0, -15))]
    elif hair == "spiky":
        head += [E([0, .82, -.02], [.22, .14, .2], "hair", 2)]
        for i, (x, z, rz, rx_) in enumerate([(-.12, .05, 35, -10), (0, .08, 0, -25), (.12, .05, -35, -10), (-.08, -.12, 25, 30), (.08, -.12, -25, 30)]):
            head.append({"shape": "cone", "r": .07, "h": .15, "sides": 8, "at": [x, .88, z], "rot": [rx_, 0, rz], "color": c["hair"], "smooth": True})
    elif hair == "cap":
        head += [E([0, .83, 0], [.22, .12, .2], "accent", 3), {"shape": "cyl", "r": .2, "r2": .2, "h": .015, "sides": 16,
                                                              "at": [0, .80, .08], "color": c["accent"], "smooth": False}]
    wp = r.get("weapon", "sword")
    if wp == "sword":
        parts.append({"name": "weapon", "parent": "arm_r", "pivot": [.19, .33, 0], "shapes": [
            {"shape": "cyl", "r": .018, "h": .08, "sides": 8, "at": [.19, .29, 0], "color": c["wood"]},
            {"shape": "box", "size": [.11, .02, .03], "at": [.19, .37, 0], "color": c["accent"]},
            {"shape": "box", "size": [.022, .32, .065], "at": [.19, .39, 0], "color": c["blade"]},
            {"shape": "prism", "size": [.022, .06, .065], "at": [.19, .71, 0], "rot": [0, 90, 0], "color": c["blade"]}]})
    elif wp == "staff":
        parts.append({"name": "weapon", "parent": "arm_r", "pivot": [.19, .33, 0], "shapes": [
            {"shape": "cyl", "r": .018, "h": .6, "sides": 8, "at": [.19, .08, 0], "color": c["wood"]},
            E([.19, .72, 0], [.05, .05, .05], "orb")]})
    names = r.get("anims", ["idle", "walk", "attack"])
    A = {}
    if "idle" in names:
        A["idle"] = {"frames": 12, "fps": 8, "loop": True, "keys": {
            "body": [[0, {"rot": [0, 0, 0], "pos": [0, 0, 0]}], [6, {"rot": [3, 0, 0], "pos": [0, -.012, 0]}], [12, {"rot": [0, 0, 0], "pos": [0, 0, 0]}]],
            "head": [[0, {"rot": [0, 0, 0]}], [6, {"rot": [-4, 0, 3]}], [12, {"rot": [0, 0, 0]}]],
            "arm_l": [[0, {"rot": [0, 0, -6]}], [6, {"rot": [0, 0, -10]}], [12, {"rot": [0, 0, -6]}]],
            "arm_r": [[0, {"rot": [0, 0, 6]}], [6, {"rot": [0, 0, 10]}], [12, {"rot": [0, 0, 6]}]]}}
    if "walk" in names:
        sw = 34
        A["walk"] = {"frames": 8, "fps": 12, "loop": True, "keys": {
            "leg_l": [[0, {"rot": [sw, 0, 0]}], [4, {"rot": [-sw, 0, 0]}], [8, {"rot": [sw, 0, 0]}]],
            "leg_r": [[0, {"rot": [-sw, 0, 0]}], [4, {"rot": [sw, 0, 0]}], [8, {"rot": [-sw, 0, 0]}]],
            "arm_l": [[0, {"rot": [-sw, 0, -8]}], [4, {"rot": [sw, 0, -8]}], [8, {"rot": [-sw, 0, -8]}]],
            "arm_r": [[0, {"rot": [sw * .7, 0, 8]}], [4, {"rot": [-sw * .7, 0, 8]}], [8, {"rot": [sw * .7, 0, 8]}]],
            "hips": [[0, {"pos": [0, 0, 0]}], [2, {"pos": [0, .03, 0]}], [4, {"pos": [0, 0, 0]}], [6, {"pos": [0, .03, 0]}], [8, {"pos": [0, 0, 0]}]],
            "body": [[0, {"rot": [8, 6, 0]}], [4, {"rot": [8, -6, 0]}], [8, {"rot": [8, 6, 0]}]]}}
    if "attack" in names:
        A["attack"] = {"frames": 10, "fps": 14, "loop": False, "keys": {
            "arm_r": [[0, {"rot": [0, 0, 6]}], [3, {"rot": [-160, 0, 20]}], [5, {"rot": [70, 0, -10]}], [7, {"rot": [80, 0, -10]}], [10, {"rot": [0, 0, 6]}]],
            "body": [[0, {"rot": [0, 0, 0]}], [3, {"rot": [-10, 25, 0]}], [5, {"rot": [15, -35, 0]}], [7, {"rot": [12, -30, 0]}], [10, {"rot": [0, 0, 0]}]],
            "hips": [[0, {"pos": [0, 0, 0]}], [3, {"pos": [0, -.03, -.03]}], [5, {"pos": [0, -.01, .06]}], [10, {"pos": [0, 0, 0]}]],
            "head": [[0, {"rot": [0, 0, 0]}], [3, {"rot": [-6, -10, 0]}], [5, {"rot": [8, 15, 0]}], [10, {"rot": [0, 0, 0]}]],
            "leg_l": [[0, {"rot": [0, 0, 0]}], [3, {"rot": [-15, 0, 0]}], [5, {"rot": [-35, 0, 0]}], [10, {"rot": [0, 0, 0]}]],
            "leg_r": [[0, {"rot": [0, 0, 0]}], [3, {"rot": [15, 0, 0]}], [5, {"rot": [25, 0, 0]}], [10, {"rot": [0, 0, 0]}]]}}
    return {"name": r["name"], "parts": parts, "anims": A}


def blob(r):
    """Toon slime: squash-and-stretch hop."""
    c = {"body": "#6fd06a", "eye": "#1e1a2a", "shine": "#e8ffe0"}
    c.update(r.get("colors", {}))
    parts = [{"name": "body", "pivot": [0, 0, 0], "shapes": [
        {"shape": "ellipsoid", "at": [0, .17, 0], "r": [.24, .17, .22], "color": c["body"], "subdiv": 3},
        {"shape": "ellipsoid", "at": [-.07, .21, .19], "r": [.03, .05, .02], "color": c["eye"], "subdiv": 1},
        {"shape": "ellipsoid", "at": [.07, .21, .19], "r": [.03, .05, .02], "color": c["eye"], "subdiv": 1},
        {"shape": "ellipsoid", "at": [-.1, .28, .12], "r": [.05, .03, .03], "color": c["shine"], "subdiv": 1}]}]
    A = {"idle": {"frames": 10, "fps": 10, "loop": True, "keys": {"body": [
        [0, {"pos": [0, 0, 0]}], [2, {"pos": [0, -.02, 0]}], [5, {"pos": [0, .14, 0]}], [8, {"pos": [0, 0, 0]}], [10, {"pos": [0, 0, 0]}]]}}}
    return {"name": r["name"], "parts": parts, "anims": A, "squash": True}


PROPS = [
    {"name": "toon_tree", "parts": [{"name": "tree", "pivot": [0, 0, 0], "shapes": [
        {"shape": "cyl", "r": .09, "r2": .06, "h": .55, "sides": 10, "color": "#8a5a36", "smooth": True},
        {"shape": "ellipsoid", "at": [0, .75, 0], "r": [.42, .34, .42], "color": "#5cbf4a", "subdiv": 3},
        {"shape": "ellipsoid", "at": [.22, .62, .12], "r": [.24, .2, .24], "color": "#4fae42", "subdiv": 2},
        {"shape": "ellipsoid", "at": [-.2, .66, -.1], "r": [.26, .22, .26], "color": "#4fae42", "subdiv": 2}]}],
     "anims": {"idle": {"frames": 16, "fps": 8, "loop": True, "keys": {"tree": [[0, {"rot": [0, 0, 0]}], [8, {"rot": [2, 0, 2]}], [16, {"rot": [0, 0, 0]}]]}}}},
    {"name": "toon_rock", "parts": [{"name": "rock", "pivot": [0, 0, 0], "shapes": [
        {"shape": "ellipsoid", "at": [0, .17, 0], "r": [.3, .17, .25], "color": "#9aa3b8", "subdiv": 2},
        {"shape": "ellipsoid", "at": [.24, .09, .14], "r": [.13, .09, .12], "color": "#8b93a8", "subdiv": 2}]}]},
    {"name": "toon_chest", "parts": [
        {"name": "base", "pivot": [0, 0, 0], "shapes": [
            {"shape": "box", "size": [.5, .26, .34], "color": "#b0703c"},
            {"shape": "box", "size": [.52, .04, .36], "at": [0, .0, 0], "color": "#6b4428"},
            {"shape": "box", "size": [.06, .1, .02], "at": [0, .16, .175], "color": "#f0c040"}]},
        {"name": "lid", "parent": "base", "pivot": [0, .26, -.17], "shapes": [
            {"shape": "cyl", "r": .17, "h": .5, "sides": 12, "at": [-.25, .26, 0], "rot": [0, 0, -90], "color": "#c07a40"},
            {"shape": "box", "size": [.06, .06, .02], "at": [0, .26, .175], "color": "#f0c040"}]}],
     "anims": {"open": {"frames": 8, "fps": 12, "loop": False, "keys": {"lid": [[0, {"rot": [0, 0, 0]}], [5, {"rot": [-115, 0, 0]}], [6, {"rot": [-100, 0, 0]}], [8, {"rot": [-105, 0, 0]}]]}}}},
    {"name": "toon_mushroom", "parts": [{"name": "m", "pivot": [0, 0, 0], "shapes": [
        {"shape": "cyl", "r": .07, "r2": .06, "h": .22, "sides": 10, "color": "#f3ead6", "smooth": True},
        {"shape": "ellipsoid", "at": [0, .25, 0], "r": [.2, .12, .2], "color": "#e0483e", "subdiv": 3},
        {"shape": "ellipsoid", "at": [.08, .34, .08], "r": [.035, .015, .035], "color": "#ffffff", "subdiv": 1},
        {"shape": "ellipsoid", "at": [-.09, .32, .02], "r": [.03, .015, .03], "color": "#ffffff", "subdiv": 1}]}]},
]

CHARS = [
    {"name": "toon_hero", "kind": "chibi", "hair": "bob", "weapon": "sword"},
    {"name": "toon_mage", "kind": "chibi", "hair": "cap", "weapon": "staff",
     "colors": {"shirt": "#8a4fc0", "pants": "#3b2f58", "accent": "#e8d060", "hair": "#2b2b3a", "skin": "#f5d2b0"}},
    {"name": "toon_brawler", "kind": "chibi", "hair": "spiky", "weapon": "none", "anims": ["idle", "walk", "attack"],
     "colors": {"shirt": "#d0503c", "pants": "#2f3a48", "hair": "#f0c040", "accent": "#ffffff"}},
    {"name": "toon_slime", "kind": "blob"},
]


def expand(r):
    k = r.get("kind", "prop")
    return chibi(r) if k == "chibi" else blob(r) if k == "blob" else r


def check(model, views, rep):
    name = model.recipe["name"]
    tris = model.tris()
    rep.check(f"{name}: 面数在预算内（≤{TRI_BUDGET}）", tris <= TRI_BUDGET, f"{tris} 面")
    V, F, N, C, _ = model.mesh()
    rep.check(f"{name}: 底部贴地（y 最小≈0）", abs(V[:, 1].min()) < .03, f"{V[:, 1].min():.3f}")
    a = np.array(views[0])
    cov = (a[..., 3] > 0).mean()
    rep.check(f"{name}: 画面饱满（覆盖 10%–80%）", .1 < cov < .8, f"{cov:.0%}")
    ink = (np.abs(a[..., :3].astype(int) - (OUTLINE * 255).astype(int)).sum(-1) < 40) & (a[..., 3] > 0)
    rep.check(f"{name}: 有描边（墨线占剪影 4%–30%）", .04 < ink.sum() / max(1, (a[..., 3] > 0).sum()) < .3,
              f"{ink.sum() / max(1, (a[..., 3] > 0).sum()):.0%}")
    lum = (a[..., :3] @ [.3, .59, .11])[a[..., 3] > 0]
    rep.check(f"{name}: 明暗分层清楚（亮暗差 ≥ 60）", np.percentile(lum, 90) - np.percentile(lum, 10) >= 60,
              f"{np.percentile(lum, 90) - np.percentile(lum, 10):.0f}")
    for an, a_ in model.anims.items():
        f0 = model.mesh(an, 0)[0]
        fm = model.mesh(an, a_.get("frames", 8) / 2)[0]
        rep.check(f"{name}: 动画 {an} 有明显动作", np.abs(f0 - fm).max() > .01, f"{np.abs(f0 - fm).max():.3f} m")


def render_one(recipe, out_dir):
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    r = expand(recipe)
    model = Model(r)
    name = r["name"]
    rep = Report(f"toon:{name}")
    V = model.mesh()[0]
    views = [render(model, size=160, yaw=y) for y in (210, 300, 30, 120)]   # front 3/4 first
    sheet = Image.new("RGBA", (160 * 4, 160))
    for i, v in enumerate(views):
        sheet.paste(v, (i * 160, 0))
    sheet.save(out_dir / f"{name}_views.png")
    views[0].save(out_dir / f"{name}.png")
    # animation previews with fixed framing (bounds from all frames so nothing jumps)
    anim_files = []
    for an, a in model.anims.items():
        n = a.get("frames", 8)
        frames = [render(model, an, f, size=128, yaw=210) for f in range(n)]
        save_gif(frames, out_dir / f"{name}_{an}.gif", fps=a.get("fps", 8), scale=2, bg=(238, 232, 220))
        strip = Image.new("RGBA", (128 * n, 128))
        for i, fr in enumerate(frames):
            strip.paste(fr, (i * 128, 0))
        strip.save(out_dir / f"{name}_{an}.png")
        anim_files.append(an)
    info = write_gltf(model, out_dir / f"{name}.gltf")
    check(model, views, rep)
    write_json(out_dir / f"{name}.json", {"name": name, "tris": model.tris(), "height_m": float(V[:, 1].max()),
                                          "animations": info["animations"], "nodes": info["nodes"]})
    (out_dir / f"{name}_check.txt").write_text(rep.text())
    return {"name": name, "report": rep, "tris": model.tris(), "anims": anim_files}


@tool("toon_render", "3D cartoon style (Wind Waker / Overcooked look): build smooth chibi characters (hair, weapon, idle/"
      "walk/attack keyframe animation), toon slimes and props from recipes; cel-shaded previews (3 light bands, rim, ink "
      "outline), animation gifs, and animated glTF (node hierarchy) for Godot, where core/toon.gd applies toon "
      "materials + outlines. Without a recipe renders the built-in set (hero, mage, brawler, slime, tree, rock, chest, mushroom).",
      {"recipe": RECIPE, "out": OUT, "project": PROJ})
def toon_render(args):
    project = args.get("project", "ember_crypt")
    recipes = [_recipe(args)] if args.get("recipe") else CHARS + PROPS
    res = []
    for r in recipes:
        out = _out(args, f"projects/{project}/assets/toon/{r['name']}")
        if args.get("out") and len(recipes) > 1:      # the whole set into one out folder: one subfolder per model
            out = out / r["name"]
        o = render_one(r, out)
        res.append({"name": o["name"], "tris": o["tris"], "anims": o["anims"], "out": str(out), "check": o["report"].dict()})
    if len(recipes) > 1:
        tiles = [Image.open(Path(x["out"]) / f"{x['name']}.png") for x in res]
        board = Image.new("RGBA", (len(tiles) * 164 + 4, 168), (238, 232, 220, 255))
        for k, t in enumerate(tiles):
            board.alpha_composite(t, (4 + k * 164, 4))
        bp = _out(args, "") / "p9_toon_set.png" if args.get("out") else WORKSHOP_REVIEW(project) / "p9_toon_set.png"
        board.save(bp)
    passed = all(x["check"]["passed"] for x in res)
    text = "\n".join(f"== {x['name']}: {sum(i['ok'] for i in x['check']['items'])}/{len(x['check']['items'])}" +
                     "".join(f"\n  [FAIL] {i['check']}：{i['detail']}" for i in x['check']['items'] if not i['ok']) for x in res)
    return {"passed": passed, "models": res, "check_text": text}


def WORKSHOP_REVIEW(project):
    from .core import WORKSHOP
    p = WORKSHOP / "projects" / project / "review"
    p.mkdir(parents=True, exist_ok=True)
    return p
