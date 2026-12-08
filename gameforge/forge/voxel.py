"""Voxel modelling + pixel rendering ("3D pixel" pipeline, Dead Cells style: model in 3D, render to on-palette pixels).

Spec (JSON) — coordinates are integer voxels, x = right, y = towards the camera (south), z = up:
{
  "name": "chest", "style": "ember",
  "materials": {"w": "brown:2", "g": {"c": "gold:3", "jitter": 0.2, "glow": false}},
  "ops":   [ ...shape ops... ]                      # single-part model, or:
  "parts": {"body": {"ops": [...]}, "lid": {"ops": [...], "pivot": [x,y,z], "parent": "body"}},
  "anims": {"open": {"frames": 6, "fps": 10, "loop": false,
                     "keys": {"lid": [[0, {"rot": [0,0,0]}], [5, {"rot": [-70,0,0], "pos": [0,0,0]}]]}}},
  "render": {"dirs": 1|2|4|8, "scale": 1, "outline": true, "projection": {...}}   (2 = side view: e, w)
}
Shape ops (inclusive bounds; "m": material key, or null to carve; "paint": true only recolours existing voxels):
  {"box": [x0,y0,z0,x1,y1,z1]}  {"ellipsoid": [cx,cy,cz,rx,ry,rz]}  {"cyl": [cx,cy,z0,z1,r], "axis": "z"}
  {"line": [x0,y0,z0,x1,y1,z1], "r": 0}   {"layers": {"origin": [x,y,z], "rows": [[row strings per y] per z]}, "key": {"a": "w"}}
  {"mirror": "x", "center": 7.5}   {"noise": {"m": "s", "alt": "s2", "p": 0.2, "seed": 1}}
"""
import base64
import json
import math
import struct
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

from .core import Style, add_outline, contact_sheet, godot_spriteframes, save_gif, sheet, trim_box, write_json, Report, check_pixel_image

DIR_NAMES = {1: ["s"], 2: ["e", "w"], 4: ["s", "e", "n", "w"], 8: ["s", "se", "e", "ne", "n", "nw", "w", "sw"]}   # 2 = side view
DIR_YAW = {"s": 0, "se": -45, "e": -90, "ne": -135, "n": 180, "nw": 135, "w": 90, "sw": 45}
FACES = [((1, 0, 0)), ((-1, 0, 0)), ((0, 1, 0)), ((0, -1, 0)), ((0, 0, 1)), ((0, 0, -1))]


# ------------------------------------------------------------------ building

def _grid(b):
    x0, y0, z0, x1, y1, z1 = b
    xs, ys, zs = np.mgrid[min(x0, x1):max(x0, x1) + 1, min(y0, y1):max(y0, y1) + 1, min(z0, z1):max(z0, z1) + 1]
    return xs.ravel(), ys.ravel(), zs.ravel()


def _apply(vox, pts, m, paint=False):
    for p in zip(*[a.tolist() for a in pts]):
        if m is None:
            vox.pop(p, None)
        elif paint:
            if p in vox:
                vox[p] = m
        else:
            vox[p] = m


def build(ops, vox=None):
    vox = {} if vox is None else vox
    for op in ops:
        m, paint = op.get("m"), op.get("paint", False)
        if "box" in op:
            _apply(vox, _grid(op["box"]), m, paint)
        elif "ellipsoid" in op:
            cx, cy, cz, rx, ry, rz = op["ellipsoid"]
            xs, ys, zs = _grid([math.floor(cx - rx), math.floor(cy - ry), math.floor(cz - rz),
                                math.ceil(cx + rx), math.ceil(cy + ry), math.ceil(cz + rz)])
            k = ((xs - cx) / max(rx, .5)) ** 2 + ((ys - cy) / max(ry, .5)) ** 2 + ((zs - cz) / max(rz, .5)) ** 2 <= 1.0
            _apply(vox, (xs[k], ys[k], zs[k]), m, paint)
        elif "cyl" in op:
            cx, cy, a0, a1, r = op["cyl"]
            axis = op.get("axis", "z")
            rr = math.ceil(r)
            u, v, w = _grid([math.floor(cx - rr), math.floor(cy - rr), a0, math.ceil(cx + rr), math.ceil(cy + rr), a1])
            k = (u - cx) ** 2 + (v - cy) ** 2 <= r * r + 0.25
            u, v, w = u[k], v[k], w[k]
            pts = {"z": (u, v, w), "x": (w, u, v), "y": (u, w, v)}[axis]
            _apply(vox, pts, m, paint)
        elif "line" in op:
            x0, y0, z0, x1, y1, z1 = op["line"]
            r = op.get("r", 0)
            n = int(max(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))) * 2 + 1
            pts = set()
            for t in np.linspace(0, 1, n):
                c = (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t)
                if r <= 0:
                    pts.add(tuple(int(round(v)) for v in c))
                else:
                    for dx in range(-math.ceil(r), math.ceil(r) + 1):
                        for dy in range(-math.ceil(r), math.ceil(r) + 1):
                            for dz in range(-math.ceil(r), math.ceil(r) + 1):
                                if dx * dx + dy * dy + dz * dz <= r * r + .25:
                                    pts.add((int(round(c[0])) + dx, int(round(c[1])) + dy, int(round(c[2])) + dz))
            if pts:
                arr = np.array(sorted(pts)).T
                _apply(vox, (arr[0], arr[1], arr[2]), m, paint)
        elif "layers" in op:
            L = op["layers"]
            ox, oy, oz = L.get("origin", [0, 0, 0])
            key = op.get("key", {})
            for dz, layer in enumerate(L["rows"]):
                for dy, row in enumerate(layer):
                    for dx, ch in enumerate(row):
                        if ch in ". ":
                            continue
                        p = (ox + dx, oy + dy, oz + dz)
                        vox[p] = key.get(ch, ch)
        elif "mirror" in op:
            c = op.get("center")
            ax = "xyz".index(op["mirror"])
            if c is None:
                vals = [p[ax] for p in vox]
                c = (min(vals) + max(vals)) / 2
            for p, mm in list(vox.items()):
                q = list(p)
                q[ax] = int(round(2 * c - p[ax]))
                vox.setdefault(tuple(q), mm)
        elif "noise" in op:
            N = op["noise"]
            rng = np.random.default_rng(N.get("seed", 1))
            for p, mm in sorted(vox.items()):
                if mm == N["m"] and rng.random() < N.get("p", .2):
                    vox[p] = N["alt"]
        elif "move" in op:
            dx, dy, dz = op["move"]
            moved = {(x + dx, y + dy, z + dz): mm for (x, y, z), mm in vox.items()}
            vox.clear()
            vox.update(moved)
    return vox


class Model:
    def __init__(self, spec, style=None):
        self.spec = spec
        self.style = style or Style.load(spec.get("style", "ember"))
        self.mats = {}
        for k, v in spec.get("materials", {}).items():
            v = {"c": v} if isinstance(v, str) else dict(v)
            rgb, ramp, lv = self.style.color(v["c"])
            v.update(rgb=rgb, ramp=ramp, level=lv)
            self.mats[k] = v
        parts = spec.get("parts") or {"body": {"ops": spec.get("ops", [])}}
        self.parts = {}
        for name, p in parts.items():
            vox = build(p.get("ops", []))
            unknown = {m for m in vox.values() if m not in self.mats}
            if unknown:
                raise ValueError(f"part {name}: unknown materials {unknown}")
            self.parts[name] = {"vox": vox, "pivot": np.array(p.get("pivot", [0, 0, 0]), float),
                                "parent": p.get("parent"), "hidden": bool(p.get("hidden")), "flat": bool(p.get("flat"))}
        allp = [q for p in self.parts.values() for q in p["vox"]]
        a = np.array(allp)
        self.lo, self.hi = a.min(0), a.max(0) + 1
        self.center = np.array([(self.lo[0] + self.hi[0]) / 2, (self.lo[1] + self.hi[1]) / 2, self.lo[2]], float)

    # --------------------------------------------------- animation
    def pose(self, anim, frame):
        """Return {part: 4x4 matrix} for the given anim name / frame (None = rest)."""
        local = {}
        keys = (self.spec.get("anims", {}).get(anim, {}) or {}).get("keys", {}) if anim else {}
        for name, p in self.parts.items():
            rot, pos = np.zeros(3), np.zeros(3)
            kk = keys.get(name)
            if kk:
                rot, pos = _interp(kk, frame)
            local[name] = _trs(p["pivot"], rot, pos)
        world = {}

        def W(n):
            if n not in world:
                par = self.parts[n]["parent"]
                world[n] = (W(par) @ local[n]) if par else local[n]
            return world[n]
        for n in self.parts:
            W(n)
        return world

    def hidden(self, anim, frame):
        """Parts not drawn on this frame: "hidden": true parts, switched by step keys {"vis": 0|1} (smear frames)."""
        keys = (self.spec.get("anims", {}).get(anim, {}) or {}).get("keys", {}) if anim else {}
        out = set()
        for name, p in self.parts.items():
            vis = not p["hidden"]
            for k in sorted(keys.get(name, []), key=lambda k: k[0]):
                if k[0] <= frame + 1e-9 and "vis" in k[1]:
                    vis = bool(k[1]["vis"])
            if not vis:
                out.add(name)
        return out

    # --------------------------------------------------- surface samples
    def samples(self, mats4, yaw_deg, proj, scale, jitter_seed=7, hidden=()):
        """Point samples of visible faces: returns (sx, sy, closeness, rgb[N,3])."""
        st = self.style
        out_sx, out_sy, out_c, out_rgb, out_pid = [], [], [], [], []
        yaw = math.radians(yaw_deg)
        cz, sz = math.cos(yaw), math.sin(yaw)
        Ry = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
        kind = proj.get("kind", "oblique")
        if kind == "oblique":
            ky, kz = proj.get("ky", 1.0), proj.get("kz", 1.0)
            view = np.array([0, ky, kz])
        else:  # orthographic camera at elevation e
            e = math.radians(proj.get("elev", 35))
            ky, kz = math.sin(e), math.cos(e)
            view = np.array([0, math.cos(e), math.sin(e)])
        k = max(2, int(math.ceil(2.5 * scale)))
        off = (np.arange(k) + 0.5) / k - 0.5
        uu, vv = np.meshgrid(off, off)
        uu, vv = uu.ravel(), vv.ravel()
        rng = np.random.default_rng(jitter_seed)
        for pid, (name, part) in enumerate(self.parts.items()):
            if name in hidden:
                continue
            vox = part["vox"]
            M = mats4[name]
            R = Ry @ M[:3, :3]
            for n in FACES:
                n_arr = np.array(n, float)
                wn = R @ n_arr
                if wn @ view <= 1e-4:
                    continue
                pts = [p for p in vox if (p[0] + n[0], p[1] + n[1], p[2] + n[2]) not in vox]
                if not pts:
                    continue
                P = np.array(pts, float) + 0.5 + n_arr * 0.5           # face centres (local)
                ax = [i for i in range(3) if n[i] == 0]
                t1, t2 = np.zeros(3), np.zeros(3)
                t1[ax[0]], t2[ax[1]] = 1, 1
                S = P[:, None, :] + uu[None, :, None] * t1 + vv[None, :, None] * t2   # (F, k*k, 3)
                S = S.reshape(-1, 3)
                S = (M[:3, :3] @ S.T).T + M[:3, 3]
                S = (Ry @ (S - self.center).T).T + self.center
                sx = S[:, 0] * scale
                sy = (S[:, 1] * ky - S[:, 2] * kz) * scale
                cl = S[:, 1] * view[1] + S[:, 2] * view[2]
                # face shading level
                L = st.light
                if wn[2] > 0.5:
                    d = L["top"]
                elif wn[2] < -0.5:
                    d = L["bottom"]
                elif abs(wn[0]) > abs(wn[1]) + 0.2:
                    d = L["lit_side"] if wn[0] < 0 else L["dark_side"]
                else:
                    d = L["front"] if wn[1] > 0 else L["dark_side"]
                cols = []
                for p in pts:
                    mt = self.mats[vox[p]]
                    if mt.get("glow") or mt["ramp"] is None:
                        c = mt["rgb"]
                    else:
                        dd = d
                        j = mt.get("jitter", 0)
                        if j:
                            h = ((p[0] * 73856093 ^ p[1] * 19349663 ^ p[2] * 83492791 ^ len(name) * 2654435761) % 1000) / 1000.0
                            dd += -1 if h < j * 0.6 else (1 if h > 1 - j * 0.4 else 0)
                        # ambient occlusion: top faces with a wall right behind get one level darker
                        if wn[2] > 0.5 and mt.get("ao", True) and (p[0], p[1] - 1, p[2] + 1) in vox:
                            dd -= 1
                        c = st.shade(mt["ramp"], mt["level"], dd)
                    cols.append(c)
                cols = np.repeat(np.array(cols, np.uint8), k * k, axis=0)
                out_sx.append(sx); out_sy.append(sy); out_c.append(cl); out_rgb.append(cols); out_pid.append(np.full(len(sx), pid))
        if not out_sx:
            return np.zeros(0), np.zeros(0), np.zeros(0), np.zeros((0, 3), np.uint8), np.zeros(0, int)
        return (np.concatenate(out_sx), np.concatenate(out_sy), np.concatenate(out_c), np.concatenate(out_rgb),
                np.concatenate(out_pid))

    def origin_screen(self, proj, scale):
        kind = proj.get("kind", "oblique")
        ky = proj.get("ky", 1.0) if kind == "oblique" else math.sin(math.radians(proj.get("elev", 35)))
        c = self.center
        return c[0] * scale, c[1] * ky * scale


def _trs(pivot, rot_deg, pos):
    rx, ry, rz = [math.radians(a) for a in rot_deg]
    Rx = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
    Ry = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
    Rz = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
    R = Rz @ Ry @ Rx
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = pivot - R @ pivot + np.array(pos, float)
    return M


def _interp(keys, f):
    keys = sorted(keys, key=lambda k: k[0])
    def val(k):
        return np.array(k[1].get("rot", [0, 0, 0]), float), np.array(k[1].get("pos", [0, 0, 0]), float)
    if f <= keys[0][0]:
        return val(keys[0])
    for a, b in zip(keys, keys[1:]):
        if a[0] <= f <= b[0]:
            t = (f - a[0]) / max(1e-9, b[0] - a[0])
            ease = b[1].get("ease", "smooth")
            if ease == "smooth":
                t = t * t * (3 - 2 * t)
            elif ease == "step":
                t = 0.0
            ra, pa = val(a)
            rb, pb = val(b)
            return ra + (rb - ra) * t, pa + (pb - pa) * t
    return val(keys[-1])


# ------------------------------------------------------------------ rasterise

def rasterize(samples, bounds, style=None, edge=1.5, flat_pids=()):
    """Z-buffered point raster. With a style, draws inner contour lines where depth jumps (cel-shade edges)."""
    sx, sy, cl, rgb, pid = samples
    x0, y0, w, h = bounds
    px = np.floor(sx - x0).astype(int)
    py = np.floor(sy - y0).astype(int)
    ok = (px >= 0) & (px < w) & (py >= 0) & (py < h)
    px, py, cl, rgb, pid = px[ok], py[ok], cl[ok], rgb[ok], pid[ok]
    idx = py * w + px
    order = np.lexsort((-cl, idx))
    idx_s = idx[order]
    first = np.ones(len(idx_s), bool)
    first[1:] = idx_s[1:] != idx_s[:-1]
    sel = order[first]
    img = np.zeros((h * w, 4), np.uint8)
    img[idx[sel], :3] = rgb[sel]
    img[idx[sel], 3] = 255
    img = img.reshape(h, w, 4)
    if style is not None and edge:
        cb = np.full(h * w, -1e9)
        cb[idx[sel]] = cl[sel]
        pb = np.full(h * w, -1)
        pb[idx[sel]] = pid[sel]
        cb, pb = cb.reshape(h, w), pb.reshape(h, w)
        op = img[..., 3] > 0
        mark = np.zeros((h, w), bool)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            q = np.roll(np.roll(cb, dy, 0), dx, 1)
            qp = np.roll(np.roll(pb, dy, 0), dx, 1)
            qo = np.roll(np.roll(op, dy, 0), dx, 1)
            jump = (q - cb > edge) | ((qp != pb) & (q - cb > 0.5))
            mark |= op & qo & jump
        for fp in flat_pids:          # flat parts (smears) get no inner contour lines
            mark &= pb != fp
        mark[0, :] = mark[-1, :] = False
        mark[:, 0] = mark[:, -1] = False
        for y, x in zip(*np.nonzero(mark)):
            img[y, x, :3] = style.darker(tuple(img[y, x, :3]), 2)
    return Image.fromarray(img)


def render(spec, out_dir=None, style=None, preview=True):
    """Render every animation x direction to a sheet; export PNG, SpriteFrames, meta, .vox, .gltf."""
    model = Model(spec, style)
    st = model.style
    R = spec.get("render", {})
    scale = R.get("scale", 1)
    proj = R.get("projection", st.projection)
    dirs = DIR_NAMES[R.get("dirs", 1)]
    anims = spec.get("anims") or {}
    anim_list = [("idle", None)] if not anims else [(a, anims[a]) for a in anims]
    if R.get("include_rest") and anims:
        anim_list = [("rest", None)] + anim_list
    clouds = []
    for an, a in anim_list:
        n = a.get("frames", 1) if a else 1
        for d in dirs:
            for f in range(n):
                yaw = DIR_YAW[d]
                if d in ("se", "ne", "nw", "sw"):
                    dy = R.get("diag_yaw", 45)
                    yaw = {"se": -dy, "ne": -(180 - dy), "nw": 180 - dy, "sw": dy}[d]
                s = model.samples(model.pose(an if a else None, f), yaw, proj, scale,
                                  hidden=model.hidden(an if a else None, f))
                clouds.append((an, d, f, s))
    allx = np.concatenate([c[3][0] for c in clouds])
    ally = np.concatenate([c[3][1] for c in clouds])
    pad = 1 if R.get("outline", True) else 0
    x0, y0 = math.floor(allx.min()) - pad, math.floor(ally.min()) - pad
    w, h = math.ceil(allx.max()) - x0 + pad, math.ceil(ally.max()) - y0 + pad
    if R.get("frame"):
        fw, fh = R["frame"]
        x0 -= (fw - w) // 2
        y0 -= (fh - h)
        w, h = fw, fh
    frames = {}
    for an, d, f, s in clouds:
        im = rasterize(s, (x0, y0, w, h), st if R.get("edges", True) else None, R.get("edge_jump", 1.5),
                       flat_pids=[i for i, p in enumerate(model.parts.values()) if p["flat"]])
        if R.get("outline", True):
            im = add_outline(im, st.outline)
        frames.setdefault((an, d), []).append(im)
    ox, oy = model.origin_screen(proj, scale)
    result = {"name": spec["name"], "cell": [w, h], "origin": [round(ox - x0, 2), round(oy - y0, 2)],
              "dirs": dirs, "anims": [], "frames": frames}
    rows, meta_anims = [], []
    for an, a in anim_list:
        for d in dirs:
            meta_anims.append({"name": f"{an}_{d}" if len(dirs) > 1 else an, "row": len(rows),
                               "count": len(frames[(an, d)]), "fps": (a or {}).get("fps", 8),
                               "loop": (a or {}).get("loop", True)})
            rows.append(frames[(an, d)])
    result["anims"] = meta_anims
    if out_dir:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        name = spec["name"]
        sh, cw, ch = sheet(rows, (w, h))
        sh.save(out / f"{name}.png")
        (out / f"{name}.tres").write_text(godot_spriteframes(f"res://assets/{name}/{name}.png", meta_anims, cw, ch))
        write_json(out / f"{name}.json", {"name": name, "cell": [w, h], "origin": result["origin"], "dirs": dirs,
                                          "anims": meta_anims, "style": st.name, "kind": "voxel"})
        write_vox(model, out / f"{name}.vox")
        write_gltf(model, out / f"{name}.gltf", voxel_size=R.get("voxel_size", 1 / 16))
        if preview:
            sh.resize((sh.width * 4, sh.height * 4), Image.NEAREST).save(out / f"{name}_4x.png")
            for (an, d), fr in frames.items():
                if len(fr) > 1 and d == dirs[0]:
                    save_gif(fr, out / f"{name}_{an}.gif", fps=(anims.get(an) or {}).get("fps", 8), scale=6)
        rep = check(result, st)
        (out / f"{name}_check.txt").write_text(rep.text())
        result["report"] = rep
    return result


def check(result, st):
    rep = Report(f"voxel:{result['name']}")
    frames = [f for fr in result["frames"].values() for f in fr]
    big = Image.new("RGBA", (sum(f.width for f in frames), frames[0].height))
    x = 0
    for f in frames:
        big.paste(f, (x, 0)); x += f.width
    check_pixel_image(big, st, rep)
    sizes = {f.size for f in frames}
    rep.check("所有帧尺寸一致", len(sizes) == 1, str(sizes))
    empty = sum(1 for f in frames if f.getbbox() is None)
    rep.check("没有空帧", empty == 0, f"{empty} 个空帧")
    # silhouette readability: opaque ratio inside trimmed box
    a = np.array(frames[0])[..., 3] > 0
    rep.check("剪影饱满（占比 ≥ 25%）", a.mean() >= 0.25 or a.sum() > 60, f"{a.mean():.0%}")
    if len(result["dirs"]) > 1:
        same = 0
        base = result["frames"]
        keys = list(base)
        for i in range(len(keys) - 1):
            if keys[i][0] == keys[i + 1][0] and np.array_equal(np.array(base[keys[i]][0]), np.array(base[keys[i + 1]][0])):
                same += 1
        rep.check("各方向画面不同", same == 0, f"{same} 组相邻方向完全相同")
    return rep


# ------------------------------------------------------------------ exports

def _merged(model):
    vox = {}
    rest = model.pose(None, 0)
    for name, p in model.parts.items():
        if p["hidden"]:      # smear frames and other effect-only parts are not part of the mesh
            continue
        M = rest[name]
        for q, m in p["vox"].items():
            r = M[:3, :3] @ (np.array(q, float) + .5) + M[:3, 3] - .5
            vox[tuple(int(round(v)) for v in r)] = model.mats[m]["rgb"]
    return vox


def write_vox(model, path):
    vox = _merged(model)
    a = np.array(list(vox))
    lo = a.min(0)
    hi = a.max(0) - lo + 1
    cols = sorted(set(vox.values()))[:255]
    cidx = {c: i + 1 for i, c in enumerate(cols)}
    xyzi = b"".join(struct.pack("<BBBB", p[0] - lo[0], hi[1] - 1 - (p[1] - lo[1]), p[2] - lo[2], cidx.get(c, 1))
                    for p, c in vox.items())
    def chunk(cid, content, children=b""):
        return cid + struct.pack("<ii", len(content), len(children)) + content + children
    size = chunk(b"SIZE", struct.pack("<iii", int(hi[0]), int(hi[1]), int(hi[2])))
    xyz = chunk(b"XYZI", struct.pack("<i", len(vox)) + xyzi)
    pal = b"".join(struct.pack("<BBBB", *c, 255) for c in cols) + b"\0\0\0\0" * (256 - len(cols))
    rgba = chunk(b"RGBA", pal)
    main = chunk(b"MAIN", b"", size + xyz + rgba)
    Path(path).write_bytes(b"VOX " + struct.pack("<i", 150) + main)


def _png_bytes(img):
    import io
    b = io.BytesIO()
    img.save(b, "PNG")
    return b.getvalue()


def write_gltf(model, path, voxel_size=1 / 16):
    """Mesh of visible faces, flat normals, palette texture (nearest) — imports directly into Godot."""
    vox = _merged(model)
    cols = sorted(set(vox.values()))
    cidx = {c: i for i, c in enumerate(cols)}
    pal = Image.new("RGBA", (len(cols), 1))
    for i, c in enumerate(cols):
        pal.putpixel((i, 0), (*c, 255))
    pos, nrm, uv, ind = [], [], [], []
    c = model.center
    for p, col in vox.items():
        for n in FACES:
            if (p[0] + n[0], p[1] + n[1], p[2] + n[2]) in vox:
                continue
            ax = [i for i in range(3) if n[i] == 0]
            base = np.array(p, float) + .5 + np.array(n) * .5
            t1, t2 = np.zeros(3), np.zeros(3)
            t1[ax[0]], t2[ax[1]] = .5, .5
            quad = [base - t1 - t2, base + t1 - t2, base + t1 + t2, base - t1 + t2]
            # winding: make (q1-q0)x(q2-q0) point along n
            if np.dot(np.cross(quad[1] - quad[0], quad[2] - quad[0]), n) < 0:
                quad = quad[::-1]
            k = len(pos)
            u = (cidx[col] + .5) / len(cols)
            for q in quad:
                # voxel (x right, y south, z up) -> glTF (x right, y up, z towards viewer)
                pos.append([(q[0] - c[0]) * voxel_size, (q[2] - c[2]) * voxel_size, (q[1] - c[1]) * voxel_size])
                nrm.append([n[0], n[2], n[1]])
                uv.append([u, .5])
            ind += [k, k + 1, k + 2, k, k + 2, k + 3]
    # converting y<->z flips handedness: reverse winding
    ind = [i for t in range(0, len(ind), 3) for i in (ind[t], ind[t + 2], ind[t + 1])]
    P = np.array(pos, np.float32); N = np.array(nrm, np.float32); U = np.array(uv, np.float32)
    I = np.array(ind, np.uint32)
    blob = P.tobytes() + N.tobytes() + U.tobytes() + I.tobytes()
    png = _png_bytes(pal)
    o1, o2, o3 = P.nbytes, P.nbytes + N.nbytes, P.nbytes + N.nbytes + U.nbytes
    g = {
        "asset": {"version": "2.0", "generator": "gameforge voxel"},
        "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": model.spec["name"], "mesh": 0}],
        "meshes": [{"name": model.spec["name"], "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2},
                                                               "indices": 3, "material": 0}]}],
        "materials": [{"name": "voxel_palette", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0},
                                                                          "metallicFactor": 0, "roughnessFactor": 1}}],
        "textures": [{"source": 0, "sampler": 0}],
        "samplers": [{"magFilter": 9728, "minFilter": 9728}],
        "images": [{"uri": "data:image/png;base64," + base64.b64encode(png).decode(), "name": "palette"}],
        "buffers": [{"byteLength": len(blob), "uri": "data:application/octet-stream;base64," + base64.b64encode(blob).decode()}],
        "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": P.nbytes, "target": 34962},
                        {"buffer": 0, "byteOffset": o1, "byteLength": N.nbytes, "target": 34962},
                        {"buffer": 0, "byteOffset": o2, "byteLength": U.nbytes, "target": 34962},
                        {"buffer": 0, "byteOffset": o3, "byteLength": I.nbytes, "target": 34963}],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": len(P), "type": "VEC3",
             "min": P.min(0).tolist(), "max": P.max(0).tolist()},
            {"bufferView": 1, "componentType": 5126, "count": len(N), "type": "VEC3"},
            {"bufferView": 2, "componentType": 5126, "count": len(U), "type": "VEC2"},
            {"bufferView": 3, "componentType": 5125, "count": len(I), "type": "SCALAR"}],
    }
    Path(path).write_text(json.dumps(g))


def load_spec(path):
    return json.loads(Path(path).read_text())
