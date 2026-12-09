"""Shared helpers: style profiles, palette ramps, image I/O, sprite sheets, Godot resources, reports."""
import json
import math
import os
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent          # gameforge/
WORKSHOP = ROOT.parent                                  # 游戏工坊/
STYLES = ROOT / "styles"
def _godot_bin():
    """$GODOT_BIN, else the first Godot.app found in the usual places (the original Mac keeps it in ~/Downloads)."""
    if os.environ.get("GODOT_BIN"):
        return Path(os.environ["GODOT_BIN"])
    spots = [Path.home() / "Downloads/Godot.app", Path("/Applications/Godot.app"), Path.home() / "Applications/Godot.app"]
    spots += sorted(Path("/Applications").glob("Godot*.app")) if Path("/Applications").is_dir() else []
    for app in spots:
        if (app / "Contents/MacOS/Godot").exists():
            return app / "Contents/MacOS/Godot"
    import shutil
    w = shutil.which("godot") or shutil.which("godot4")
    return Path(w) if w else spots[0] / "Contents/MacOS/Godot"


GODOT_BIN = _godot_bin()
ASEPRITE_BIN = Path.home() / "Library/Application Support/Steam/steamapps/common/Aseprite/Aseprite.app/Contents/MacOS/aseprite"


def hex2rgb(h):
    h = h.strip().lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb2hex(c):
    return "%02x%02x%02x" % tuple(int(v) for v in c[:3])


class Style:
    """A style profile: palette, named ramps (dark -> light), outline colour, projection, lighting."""

    def __init__(self, data):
        self.data = data
        self.name = data["name"]
        self.palette = [hex2rgb(h) for h in data["palette"]]
        self.ramps = {k: [hex2rgb(h) for h in v] for k, v in data["ramps"].items()}
        self.outline = hex2rgb(data.get("outline", "000000"))
        self.light = data.get("light", {"top": 1, "front": 0, "lit_side": 0, "dark_side": -1, "bottom": -2})
        self.projection = data.get("projection", {"kind": "oblique", "ky": 1, "kz": 1})

    @classmethod
    def load(cls, name_or_path="ember"):
        p = Path(name_or_path)
        if not p.suffix:
            p = STYLES / f"{name_or_path}.json"
        return cls(json.loads(Path(p).read_text()))

    def nearest(self, rgb):
        pal = np.array(self.palette, float)
        d = ((pal - np.array(rgb[:3], float)) ** 2).sum(1)
        return self.palette[int(d.argmin())]

    def color(self, ref):
        """Resolve 'ramp:level', '#hex' or 'hex' to (rgb, ramp, level)."""
        if isinstance(ref, (list, tuple)):
            return tuple(ref[:3]), None, None
        if ":" in ref:
            r, lv = ref.split(":")
            ramp = self.ramps[r]
            lv = max(0, min(len(ramp) - 1, int(lv)))
            return ramp[lv], r, lv
        rgb = self.nearest(hex2rgb(ref))
        for r, ramp in self.ramps.items():          # find a ramp containing it, for shading
            if rgb in ramp:
                return rgb, r, ramp.index(rgb)
        return rgb, None, None

    def darker(self, rgb, steps=1):
        """One step down the first ramp containing rgb (or the outline colour)."""
        rgb = tuple(rgb)
        for ramp in self.ramps.values():
            if rgb in ramp:
                return ramp[max(0, ramp.index(rgb) - steps)]
        return self.outline

    def shade(self, ramp, level, delta):
        if ramp is None:
            return None
        rr = self.ramps[ramp]
        return rr[max(0, min(len(rr) - 1, level + delta))]


# ---------------------------------------------------------------- images

def save_png(img, path, scale_preview=0):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    if scale_preview:
        big = img.resize((img.width * scale_preview, img.height * scale_preview), Image.NEAREST)
        big.save(path.with_name(path.stem + f"_{scale_preview}x.png"))
    return path


def add_outline(img, rgb, diagonal=False):
    """1px outer outline on transparent neighbours of opaque pixels."""
    a = np.array(img.convert("RGBA"))
    op = a[..., 3] > 0
    pad = np.pad(op, 1)
    nb = pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]
    if diagonal:
        nb |= pad[:-2, :-2] | pad[:-2, 2:] | pad[2:, :-2] | pad[2:, 2:]
    ring = nb & ~op
    a[ring] = (*rgb, 255)
    return Image.fromarray(a)


def pad_canvas(img, w, h, anchor="bottom"):
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    x = (w - img.width) // 2
    y = h - img.height if anchor == "bottom" else (h - img.height) // 2
    out.paste(img, (x, y), img)
    return out


def trim_box(imgs):
    """Union bounding box of a list of RGBA images (same size)."""
    box = None
    for im in imgs:
        b = im.getbbox()
        if b:
            box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    return box or (0, 0, 1, 1)


def sheet(rows, cell=None):
    """rows: list of lists of frames -> (sheet image, cell w, cell h). Each row = one animation/direction."""
    allf = [f for r in rows for f in r]
    cw = cell[0] if cell else max(f.width for f in allf)
    ch = cell[1] if cell else max(f.height for f in allf)
    ncol = max(len(r) for r in rows)
    out = Image.new("RGBA", (cw * ncol, ch * len(rows)), (0, 0, 0, 0))
    for j, r in enumerate(rows):
        for i, f in enumerate(r):
            out.paste(f, (i * cw + (cw - f.width) // 2, j * ch + (ch - f.height)), f)
    return out, cw, ch


def save_gif(frames, path, fps=10, scale=4, bg=(36, 30, 44)):
    big = []
    for f in frames:
        b = Image.new("RGBA", f.size, (*bg, 255))
        b.alpha_composite(f)
        big.append(b.convert("RGB").resize((f.width * scale, f.height * scale), Image.NEAREST))
    big[0].save(path, save_all=True, append_images=big[1:], duration=int(1000 / fps), loop=0)


def contact_sheet(items, cols=6, scale=4, pad=6, bg=(36, 30, 44), label=True):
    """items: list of (title, image). Returns a preview board (nearest scaled)."""
    from PIL import ImageDraw
    cells = [(t, im.resize((im.width * scale, im.height * scale), Image.NEAREST)) for t, im in items]
    cw = max(c.width for _, c in cells) + pad * 2
    ch = max(c.height for _, c in cells) + pad * 2 + (14 if label else 0)
    rows = math.ceil(len(cells) / cols)
    board = Image.new("RGB", (cw * min(cols, len(cells)), ch * rows), bg)
    d = ImageDraw.Draw(board)
    for i, (t, c) in enumerate(cells):
        x, y = (i % cols) * cw, (i // cols) * ch
        board.paste(c, (x + (cw - c.width) // 2, y + pad + (ch - 14 - pad * 2 - c.height)), c)
        if label:
            d.text((x + pad, y + ch - 14), t[:24], fill=(200, 200, 210))
    return board


# ---------------------------------------------------------------- Godot

def godot_spriteframes(res_path, anims, cw, ch):
    """anims: list of dict(name, row, count, fps, loop). Sheet laid out one row per anim."""
    subs, anim_txt, k = [], [], 0
    for a in anims:
        ids = []
        for i in range(a["count"]):
            subs.append(f'[sub_resource type="AtlasTexture" id="a{k}"]\natlas = ExtResource("1_sheet")\n'
                        f'region = Rect2({i * cw}, {a["row"] * ch}, {cw}, {ch})\n')
            ids.append(k)
            k += 1
        fr = ", ".join('{"duration": 1.0, "texture": SubResource("a%d")}' % i for i in ids)
        anim_txt.append('{"frames": [%s], "loop": %s, "name": &"%s", "speed": %.1f}'
                        % (fr, "true" if a.get("loop", True) else "false", a["name"], float(a.get("fps", 10))))
    head = f'[gd_resource type="SpriteFrames" load_steps={k + 2} format=3]\n\n' \
           f'[ext_resource type="Texture2D" path="{res_path}" id="1_sheet"]\n\n'
    return head + "\n".join(subs) + "\n[resource]\nanimations = [" + ", ".join(anim_txt) + "]\n"


# ---------------------------------------------------------------- checks

class Report:
    def __init__(self, title):
        self.title, self.items = title, []

    def check(self, name, ok, detail=""):
        self.items.append({"check": name, "ok": bool(ok), "detail": detail})
        return ok

    @property
    def passed(self):
        return all(i["ok"] for i in self.items)

    def text(self):
        n = sum(i["ok"] for i in self.items)
        lines = [f"== {self.title}: {n}/{len(self.items)} 通过"]
        for i in self.items:
            lines.append(f"  [{'PASS' if i['ok'] else 'FAIL'}] {i['check']}" + (f"：{i['detail']}" if i["detail"] else ""))
        return "\n".join(lines)

    def dict(self):
        return {"title": self.title, "passed": self.passed, "items": self.items}


def check_pixel_image(img, style, rep=None, name="image", allow_extra=()):
    """Common pixel-art checks: on-palette, no semi-transparency."""
    rep = rep or Report(name)
    a = np.array(img.convert("RGBA"))
    alpha = a[..., 3]
    rep.check("无半透明像素", ((alpha == 0) | (alpha == 255)).all(), f"{int(((alpha > 0) & (alpha < 255)).sum())} 个半透明")
    cols = {tuple(c) for c in a[alpha == 255][:, :3].tolist()}
    pal = set(style.palette) | set(allow_extra)
    off = cols - pal
    rep.check("颜色全在调色板内", not off, f"用色 {len(cols)}，越界 {len(off)}")
    return rep


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    return path
