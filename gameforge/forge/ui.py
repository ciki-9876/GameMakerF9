"""Pixel UI kit: 9-slice panels, buttons (4 states), bars, slots, dialogue box, cursor, 5x7 bitmap font,
HUD icons (rendered from voxel models so they match the world), and a Godot Theme (.tres) + BMFont (.fnt).

Recipe: {"name": "ember_ui", "style": "ember", "material": "stone" | "wood" | "parchment", "accent": "gold"}
"""
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

from .core import Style, Report, check_pixel_image, contact_sheet, write_json, WORKSHOP

# Open-source CJK pixel font (SIL OFL 1.1), downloaded with the user's OK into 游戏工坊/vendor/.
CJK_FONT = WORKSHOP / "vendor" / "fusion-pixel" / "fusion-pixel-10px-proportional-zh_hans.otf.woff2"
CJK_SIZE = 10
CJK_SAMPLE = "余烬地窟守墓人：地窟又醒了。你愿意把余烬带下去吗？清空房间，门就会打开。生命金币钥匙房间胜利倒下按键重来"

# Godot import settings that keep a pixel font crisp: no antialiasing, no hinting, whole-pixel positioning.
CJK_IMPORT = """[remap]

importer="font_data_dynamic"
type="FontFile"

[params]

Rendering=null
antialiasing=0
generate_mipmaps=false
disable_embedded_bitmaps=true
multichannel_signed_distance_field=false
msdf_pixel_range=8
msdf_size=48
allow_system_fallback=true
force_autohinter=false
hinting=0
subpixel_positioning=0
keep_rounding_remainders=true
oversampling=0.0
Fallbacks=null
fallbacks=[]
Compress=null
compress=true
preload=[]
language_support={}
script_support={}
opentype_features={}
"""


def cjk_font(path=None, size=CJK_SIZE):
    from PIL import ImageFont
    p = Path(path) if path else CJK_FONT
    return ImageFont.truetype(str(p), size) if p.exists() else None


def text_cjk(st, s, color=None, font=None, shadow=True):
    """Crisp 1-bit render of any text (CJK included) with the pixel font, on-palette."""
    from PIL import ImageDraw
    f = font or cjk_font()
    color = color or st.ramps["grey"][-1]
    l, t, r, b = f.getbbox(s)
    im = Image.new("RGBA", (r + 2, b + 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    if shadow:
        d.text((1, 1), s, font=f, fill=(*st.outline, 255))
    d.text((0, 0), s, font=f, fill=(*color, 255))
    return im

MATERIALS = {  # ramp, base level, fill level
    "stone": ("grey", 2, 1), "wood": ("brown", 2, 1), "parchment": ("skin", 3, 4), "night": ("purple", 2, 1)}

FONT_5x7 = {
    "0": ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.", "1": "..#..|.##..|..#..|..#..|..#..|..#..|.###.",
    "2": ".###.|#...#|....#|...#.|..#..|.#...|#####", "3": "####.|....#|....#|.###.|....#|....#|####.",
    "4": "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.", "5": "#####|#....|####.|....#|....#|#...#|.###.",
    "6": "..##.|.#...|#....|####.|#...#|#...#|.###.", "7": "#####|....#|...#.|..#..|.#...|.#...|.#...",
    "8": ".###.|#...#|#...#|.###.|#...#|#...#|.###.", "9": ".###.|#...#|#...#|.####|....#|...#.|.##..",
    "A": ".###.|#...#|#...#|#####|#...#|#...#|#...#", "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
    "C": ".###.|#...#|#....|#....|#....|#...#|.###.", "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
    "E": "#####|#....|#....|####.|#....|#....|#####", "F": "#####|#....|#....|####.|#....|#....|#....",
    "G": ".###.|#...#|#....|#.###|#...#|#...#|.####", "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#",
    "I": ".###.|..#..|..#..|..#..|..#..|..#..|.###.", "J": "..###|...#.|...#.|...#.|...#.|#..#.|.##..",
    "K": "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#", "L": "#....|#....|#....|#....|#....|#....|#####",
    "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#", "N": "#...#|#...#|##..#|#.#.#|#..##|#...#|#...#",
    "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.", "P": "####.|#...#|#...#|####.|#....|#....|#....",
    "Q": ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#", "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
    "S": ".####|#....|#....|.###.|....#|....#|####.", "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..",
    "U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.", "V": "#...#|#...#|#...#|#...#|#...#|.#.#.|..#..",
    "W": "#...#|#...#|#...#|#.#.#|#.#.#|#.#.#|.#.#.", "X": "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
    "Y": "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..", "Z": "#####|....#|...#.|..#..|.#...|#....|#####",
    " ": ".....|.....|.....|.....|.....|.....|.....", ".": ".....|.....|.....|.....|.....|.##..|.##..",
    ",": ".....|.....|.....|.....|.##..|..#..|.#...", "!": "..#..|..#..|..#..|..#..|..#..|.....|..#..",
    "?": ".###.|#...#|....#|...#.|..#..|.....|..#..", ":": ".....|.##..|.##..|.....|.##..|.##..|.....",
    "-": ".....|.....|.....|.###.|.....|.....|.....", "+": ".....|..#..|..#..|#####|..#..|..#..|.....",
    "/": "....#|...#.|...#.|..#..|.#...|.#...|#....", "x": ".....|.....|#...#|.#.#.|..#..|.#.#.|#...#",
    "%": "##..#|##..#|...#.|..#..|.#...|#..##|#..##", "'": "..#..|..#..|.#...|.....|.....|.....|.....",
}


def _ramp(st, mat):
    r, base, fill = MATERIALS[mat]
    return st.ramps[r], base, fill


def panel(st, mat="stone", size=24, corner=6, accent="gold", inset=False):
    ramp, b, f = _ramp(st, mat)
    acc = st.ramps[accent]
    S = size
    a = np.zeros((S, S, 4), np.uint8)
    def fill(x0, y0, x1, y1, c):
        a[y0:y1 + 1, x0:x1 + 1, :3] = c
        a[y0:y1 + 1, x0:x1 + 1, 3] = 255
    fill(0, 0, S - 1, S - 1, st.outline)                             # dark outline
    fill(1, 1, S - 2, S - 2, ramp[b])                                # frame body
    hi, lo = ramp[min(len(ramp) - 1, b + 1)], ramp[max(0, b - 1)]
    if inset:
        hi, lo = lo, hi
    fill(1, 1, S - 2, 1, hi); fill(1, 1, 1, S - 2, hi)               # bevel light top-left
    fill(1, S - 2, S - 2, S - 2, lo); fill(S - 2, 1, S - 2, S - 2, lo)
    fill(3, 3, S - 4, S - 4, st.outline)                             # inner rim
    fill(4, 4, S - 5, S - 5, ramp[f])                                # content fill
    fill(4, 4, S - 5, 4, ramp[max(0, f - 1)])                        # inner shadow under rim
    for (x, y) in ((1, 1), (S - 2, 1), (1, S - 2), (S - 2, S - 2)):  # corner rivets
        a[y, x, :3] = acc[3]
    a[0, 0, 3] = a[0, S - 1, 3] = a[S - 1, 0, 3] = a[S - 1, S - 1, 3] = 0   # rounded outer corners
    return Image.fromarray(a), corner


def button(st, state="normal", mat="stone", w=40, h=16):
    ramp, b, f = _ramp(st, mat)
    lv = {"normal": b + 1, "hover": b + 2, "pressed": b, "disabled": b}[state]
    if state == "disabled":
        ramp = st.ramps["grey"]
        lv = 2
    a = np.zeros((h, w, 4), np.uint8)
    def fill(x0, y0, x1, y1, c):
        a[y0:y1 + 1, x0:x1 + 1, :3] = c
        a[y0:y1 + 1, x0:x1 + 1, 3] = 255
    dy = 1 if state == "pressed" else 0
    fill(0, 0 + dy, w - 1, h - 1, st.outline)
    face_bottom = h - 3 if state != "pressed" else h - 2
    fill(1, 1 + dy, w - 2, face_bottom, ramp[min(len(ramp) - 1, lv)])
    fill(1, 1 + dy, w - 2, 1 + dy, ramp[min(len(ramp) - 1, lv + 1)])       # top highlight
    if state != "pressed":
        fill(1, face_bottom + 1, w - 2, h - 2, ramp[max(0, lv - 2)])       # 2px "depth" lip
    a[dy, 0, 3] = a[dy, w - 1, 3] = a[h - 1, 0, 3] = a[h - 1, w - 1, 3] = 0
    return Image.fromarray(a)


def bar(st, kind="hp", w=48, h=8):
    ramp = st.ramps[{"hp": "red", "mp": "blue", "xp": "gold", "stamina": "green"}[kind]]
    frame = np.zeros((h, w, 4), np.uint8)
    frame[..., 3] = 255
    frame[..., :3] = st.outline
    g = st.ramps["grey"]
    frame[1:h - 1, 1:w - 1, :3] = g[1]
    frame[[0, 0, h - 1, h - 1], [0, w - 1, 0, w - 1], 3] = 0
    fill = np.zeros((h - 2, w - 2, 4), np.uint8)
    fill[..., 3] = 255
    fill[..., :3] = ramp[2]
    fill[0, :, :3] = ramp[3]
    fill[-1, :, :3] = ramp[1]
    fill[1, 1:4, :3] = ramp[4] if len(ramp) > 4 else ramp[3]    # glint
    return Image.fromarray(frame), Image.fromarray(fill)


def slot(st, selected=False, s=20):
    img, _ = panel(st, "stone", s, 5, inset=True)
    if selected:
        a = np.array(img)
        acc = st.ramps["gold"]
        a[0, 1:-1, :3] = acc[3]; a[-1, 1:-1, :3] = acc[3]; a[1:-1, 0, :3] = acc[3]; a[1:-1, -1, :3] = acc[3]
        a[0, 1:-1, 3] = a[-1, 1:-1, 3] = a[1:-1, 0, 3] = a[1:-1, -1, 3] = 255
        img = Image.fromarray(a)
    return img


def cursor(st, s=13):
    a = np.zeros((s, s, 4), np.uint8)
    c = s // 2
    w = st.ramps["grey"][-1]
    for i in list(range(0, c - 1)) + list(range(c + 2, s)):
        for (x, y) in ((i, c), (c, i)):
            a[y, x] = (*w, 255)
    a[c, c] = (*st.ramps["red"][3], 255)
    from .core import add_outline
    return add_outline(Image.fromarray(a), st.outline)


def font_image(st, color=None):
    color = color or st.ramps["skin"][-1]
    chars = list(FONT_5x7)
    cw, ch = 6, 8
    img = Image.new("RGBA", (cw * 16, ch * ((len(chars) + 15) // 16)), (0, 0, 0, 0))
    a = np.array(img)
    for i, c in enumerate(chars):
        rows = FONT_5x7[c].split("|")
        ox, oy = (i % 16) * cw, (i // 16) * ch
        for y, r in enumerate(rows):
            for x, v in enumerate(r):
                if v == "#":
                    a[oy + y, ox + x] = (*color, 255)
    return Image.fromarray(a), chars, cw, ch


def text(st, s, color=None, shadow=True):
    color = color or st.ramps["skin"][-1]
    s = s.upper()
    w = 6 * len(s) + 1
    a = np.zeros((9, w, 4), np.uint8)
    for i, c in enumerate(s):
        rows = FONT_5x7.get(c, FONT_5x7["?"]).split("|")
        for y, r in enumerate(rows):
            for x, v in enumerate(r):
                if v == "#":
                    if shadow:
                        a[y + 1, i * 6 + x + 1] = (*st.outline, 255)
                    a[y, i * 6 + x] = (*color, 255)
    return Image.fromarray(a)


def bmfont(chars, cw, ch, png_name, size=8):
    lines = [f'info face="ember5x7" size={size} bold=0 italic=0 charset="" unicode=1 stretchH=100 smooth=0 aa=0 padding=0,0,0,0 spacing=0,0',
             f"common lineHeight={ch + 1} base={ch - 1} scaleW={cw * 16} scaleH={ch * ((len(chars) + 15) // 16)} pages=1 packed=0",
             f'page id=0 file="{png_name}"', f"chars count={len(chars) * 2}"]
    for i, c in enumerate(chars):
        x, y = (i % 16) * cw, (i // 16) * ch
        codes = {ord(c)}
        if c.isalpha():
            codes.add(ord(c.lower()))
        for code in sorted(codes):
            lines.append(f"char id={code} x={x} y={y} width={cw} height={ch} xoffset=0 yoffset=0 xadvance={cw} page=0 chnl=15")
    return "\n".join(lines) + "\n"


HUD_ICONS = {
    "heart": {"materials": {"r": {"c": "red:2"}, "h": {"c": "red:4", "glow": True}},
              "ops": [{"layers": {"origin": [0, 0, 0], "rows": [[".rr.rr.", "rrrrrrr", "rrrrrrr", ".rrrrr.", "..rrr..", "...r..."][::-1]]},
                       "key": {"r": "r"}}]},
}


def icon_specs():
    """Voxel recipes for HUD / item icons (front-ish view so they read like hand-drawn icons)."""
    def flat(rows, key, depth=2, extra=None):
        ops = []
        H = len(rows)
        for zi, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != ".":
                    ops.append({"box": [x, 0, H - 1 - zi, x, depth - 1, H - 1 - zi], "m": key[ch]})
        return ops + (extra or [])
    S = {}
    S["heart"] = {"materials": {"r": "red:2", "h": {"c": "red:4", "glow": True}, "d": "red:1"},
                  "ops": flat([".rr.rr.", "rhrrrrr", "rrrrrrr", "rrrrrrr", ".rrrrr.", "..rrr..", "...r..."], {"r": "r", "h": "h"}, 3)}
    S["heart_empty"] = {"materials": {"r": "grey:1", "h": "grey:2"},
                        "ops": flat([".rr.rr.", "rhrrrrr", "rrrrrrr", "rrrrrrr", ".rrrrr.", "..rrr..", "...r..."], {"r": "r", "h": "h"}, 3)}
    S["coin"] = {"materials": {"g": "gold:2", "y": "gold:3", "h": {"c": "gold:4", "glow": True}},
                 "ops": flat(["..ggg..", ".gyyyg.", "gyhyyyg", "gyhyygg", "gyyyygg", ".gyggg.", "..ggg.."],
                             {"g": "g", "y": "y", "h": "h"}, 2)}
    S["key"] = {"materials": {"g": "gold:3", "h": {"c": "gold:4", "glow": True}},
                "ops": flat([".ggg....", "g...g...", "g...ggggg", "g...g.g.g", ".ggg..g.."], {"g": "g"}, 2)}
    S["potion"] = {"materials": {"gl": "blue:4", "r": {"c": "red:3", "glow": False}, "c": "brown:2", "h": {"c": "red:4", "glow": True}},
                   "ops": [{"ellipsoid": [3, 3, 3, 3, 3, 3], "m": "r"}, {"box": [2, 2, 6, 4, 4, 8], "m": "gl"},
                           {"box": [2, 2, 9, 4, 4, 9], "m": "c"}, {"box": [1, 5, 4, 1, 5, 4], "m": "h"}]}
    S["bomb"] = {"materials": {"b": "grey:2", "f": "brown:2", "s": {"c": "fire:4", "glow": True}, "h": "grey:4"},
                 "ops": [{"ellipsoid": [3, 3, 3, 3, 3, 3], "m": "b"}, {"box": [3, 3, 6, 3, 3, 7], "m": "f"},
                         {"box": [4, 3, 8, 4, 3, 8], "m": "s"}, {"box": [1, 5, 4, 1, 5, 4], "m": "h"}]}
    S["sword"] = {"materials": {"m": "grey:5", "h": "grey:6", "g": "gold:3", "w": "brown:2"},
                  "ops": [{"line": [1, 0, 1, 9, 0, 9], "m": "m"}, {"line": [2, 0, 1, 10, 0, 9], "m": "h"},
                          {"line": [0, 0, 3, 3, 0, 0], "m": "g"}, {"line": [-1, 0, -1, 0, 0, 0], "m": "w"}]}
    S["shield"] = {"materials": {"m": "grey:4", "r": "red:2", "g": "gold:3"},
                   "ops": flat(["ggggggg", "gmrrrmg", "gmrrrmg", "gmmrmmg", ".gmmmg.", "..ggg..", "...g..."], {"g": "g", "m": "m", "r": "r"}, 2)}
    S["boots"] = {"materials": {"b": "brown:2", "d": "brown:1", "g": "gold:3", "w": {"c": "teal:3", "glow": True}},
                  "ops": flat(["..bb...", "..bb...", "..bb...", "..bbw..", ".bbbbw.", "bbbbbbb", "ddddddd"],
                              {"b": "b", "d": "d", "w": "w"}, 3)}
    S["amulet"] = {"materials": {"g": "gold:3", "c": "gold:2", "r": {"c": "fire:3", "glow": True}, "h": {"c": "fire:4", "glow": True}},
                   "ops": flat(["c.....c", ".c...c.", "..ggg..", ".grrrg.", ".grhrg.", ".grrrg.", "..ggg.."],
                               {"c": "c", "g": "g", "r": "r", "h": "h"}, 2)}
    S["firefly"] = {"materials": {"w": "blue:5", "b": "brown:1", "g": {"c": "gold:3", "glow": True}, "h": {"c": "gold:4", "glow": True}},
                    "ops": flat([".w...w.", "wwb.bww", ".wbbbw.", "..bbb..", "..ggg..", ".ghhhg.", "..ggg.."],
                                {"w": "w", "b": "b", "g": "g", "h": "h"}, 2)}
    S["skull"] = {"materials": {"w": "grey:5", "s": "grey:4", "b": "grey:1"},
                  "ops": flat([".wwwww.", "wwwwwww", "wbbwbbw", "wbbwbbw", "swwbwws", ".sssss.", ".s.s.s."],
                              {"w": "w", "s": "s", "b": "b"}, 2)}
    S["clock"] = {"materials": {"g": "gold:3", "w": "grey:6", "b": "grey:1"},
                  "ops": flat(["..ggg..", ".gwbwg.", "gwwbwwg", "gwwbbbg", "gwwwwwg", ".gwwwg.", "..ggg.."],
                              {"g": "g", "w": "w", "b": "b"}, 2)}
    for k, v in S.items():
        v.update(name=f"icon_{k}", render={"dirs": 1, "outline": True, "projection": {"kind": "oblique", "ky": 0.35, "kz": 1}})
    return S


def godot_theme(name, margins, cjk=False):
    """Theme .tres using StyleBoxTexture for panel, buttons, progress bars and the bitmap font."""
    ext = []
    def tex(fn):
        ext.append(fn)
        return len(ext)
    ids = {k: tex(f"res://assets/{name}/{k}.png") for k in
           ["panel", "button_normal", "button_hover", "button_pressed", "button_disabled", "bar_frame", "bar_hp", "slot", "dialog"]}
    font_id = len(ext) + 1
    lines = [f'[gd_resource type="Theme" load_steps={len(ext) + 12} format=3]', ""]
    for i, p in enumerate(ext, 1):
        lines.append(f'[ext_resource type="Texture2D" path="{p}" id="{i}"]')
    lines.append(f'[ext_resource type="FontFile" path="res://assets/{name}/font.fnt" id="{font_id}"]')
    if cjk:
        lines.append(f'[ext_resource type="FontFile" path="res://assets/{name}/font_cjk.woff2" id="{font_id + 1}"]')
    lines.append("")
    subs = []
    def sb(sid, key, m, content=4):
        lines.extend([f'[sub_resource type="StyleBoxTexture" id="{sid}"]', f'texture = ExtResource("{ids[key]}")',
                      f"texture_margin_left = {m}", f"texture_margin_top = {m}", f"texture_margin_right = {m}", f"texture_margin_bottom = {m}",
                      f"content_margin_left = {content}", f"content_margin_top = {content}", f"content_margin_right = {content}",
                      f"content_margin_bottom = {content}", ""])
        subs.append(sid)
    sb("panel", "panel", margins["panel"], 8)
    for s in ("normal", "hover", "pressed", "disabled"):
        sb(f"btn_{s}", f"button_{s}", 4, 4)
    sb("bar_bg", "bar_frame", 2, 0)
    sb("bar_fill", "bar_hp", 1, 0)
    sb("dialog", "dialog", margins["dialog"], 10)
    if cjk:   # pixel CJK font for all text; the 5x7 bitmap font stays available as the PixelSmall label variation
        lines += ["[resource]", f'default_font = ExtResource("{font_id + 1}")', f"default_font_size = {CJK_SIZE}",
                  'PixelSmall/base_type = &"Label"', f'PixelSmall/fonts/font = ExtResource("{font_id}")',
                  "PixelSmall/font_sizes/font_size = 8"]
    else:
        lines += ["[resource]", f'default_font = ExtResource("{font_id}")', "default_font_size = 8"]
    lines += [
              'Panel/styles/panel = SubResource("panel")', 'PanelContainer/styles/panel = SubResource("dialog")',
              'Button/styles/normal = SubResource("btn_normal")', 'Button/styles/hover = SubResource("btn_hover")',
              'Button/styles/pressed = SubResource("btn_pressed")', 'Button/styles/disabled = SubResource("btn_disabled")',
              'Button/styles/focus = SubResource("btn_hover")',
              'ProgressBar/styles/background = SubResource("bar_bg")', 'ProgressBar/styles/fill = SubResource("bar_fill")',
              "ProgressBar/constants/show_percentage = 0", ""]
    return "\n".join(lines)


def render(recipe, out_dir=None):
    from . import voxel
    st = Style.load(recipe.get("style", "ember"))
    mat = recipe.get("material", "stone")
    name = recipe["name"]
    parts = {}
    parts["panel"], pm = panel(st, mat, 24, 6)
    parts["dialog"], dm = panel(st, "parchment" if mat != "parchment" else "wood", 32, 8)
    for s in ("normal", "hover", "pressed", "disabled"):
        parts[f"button_{s}"] = button(st, s, mat)
    parts["bar_frame"], parts["bar_hp"] = bar(st, "hp")
    _, parts["bar_mp"] = bar(st, "mp")
    _, parts["bar_xp"] = bar(st, "xp")
    parts["slot"] = slot(st)
    parts["slot_selected"] = slot(st, True)
    parts["cursor"] = cursor(st)
    font, chars, cw, ch = font_image(st)
    parts["font"] = font
    icons = {}
    for k, spec in icon_specs().items():
        spec["style"] = st.name
        res = voxel.render(spec, None)
        icons[k] = list(res["frames"].values())[0][0]
        parts[f"icon_{k}"] = icons[k]
    rep = Report(f"ui:{name}")
    for k, im in parts.items():
        r = check_pixel_image(im, st, Report(k))
        if not r.passed:
            rep.check(f"{k} 像素规范", False, r.text())
    rep.check("全部部件像素规范（无半透明、在调色板内）", all(i["ok"] for i in rep.items) if rep.items else True, f"{len(parts)} 个部件")
    rep.check("九宫格边距 < 尺寸一半", pm * 2 < 24 and dm * 2 < 32, f"panel {pm}, dialog {dm}")
    rep.check("按钮 4 态齐全且互不相同",
              len({np.array(parts[f'button_{s}']).tobytes() for s in ('normal', 'hover', 'pressed', 'disabled')}) == 4)
    rep.check("字体覆盖 0-9 A-Z 及常用标点", all(c in FONT_5x7 for c in "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.,!?:-+/%"))
    cjk_path = recipe.get("cjk_font", "auto")
    cjk_path = (CJK_FONT if CJK_FONT.exists() else None) if cjk_path == "auto" else (Path(cjk_path) if cjk_path else None)
    cf = cjk_font(cjk_path) if cjk_path else None
    if cf:
        sample = text_cjk(st, CJK_SAMPLE[:12], font=cf, shadow=False)
        a = np.array(sample)[..., 3]
        rep.check("中文像素字体清晰（无半透明像素）", set(np.unique(a)) <= {0, 255}, f"{cjk_path.name}")
        missing = [c for c in CJK_SAMPLE if cf.getmask(c).getbbox() is None]
        rep.check("中文字体覆盖游戏常用字", not missing, "".join(missing) or f"{len(set(CJK_SAMPLE))} 字全有")
        parts["font_cjk_sample"] = text_cjk(st, "余烬地窟 · 守墓人：地窟又醒了。", font=cf)
    mock = hud_mockup(st, parts, icons, cjk=cf)
    parts["_mockup"] = mock
    if out_dir:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        for k, im in parts.items():
            if k != "_mockup":
                im.save(out / f"{k}.png")
        (out / "font.fnt").write_text(bmfont(chars, cw, ch, "font.png"))
        if cf:
            shutil.copy2(cjk_path, out / "font_cjk.woff2")
            (out / "font_cjk.woff2.import").write_text(CJK_IMPORT)
            lic = cjk_path.parent / "OFL.txt"
            if lic.exists():
                shutil.copy2(lic, out / "font_cjk_OFL.txt")
        (out / f"{name}_theme.tres").write_text(godot_theme(name, {"panel": pm, "dialog": dm}, cjk=bool(cf)))
        mock.resize((mock.width * 3, mock.height * 3), Image.NEAREST).save(out / "hud_mockup_3x.png")
        mock.save(out / "hud_mockup.png")
        contact_sheet([(k, v) for k, v in parts.items() if k not in ("_mockup",)], cols=8, scale=4).save(out / "board.png")
        write_json(out / f"{name}.json", {"name": name, "kind": "ui", "style": st.name, "parts": sorted(parts),
                                          "nine_slice": {"panel": pm, "dialog": dm, "button": 4, "bar_frame": 2}})
        (out / f"{name}_check.txt").write_text(rep.text())
    return {"name": name, "parts": parts, "report": rep}


def nine(img, m, w, h):
    """Scale a 9-slice image to w x h (pixel-exact, tiles stretched by nearest)."""
    W, H = img.size
    out = Image.new("RGBA", (w, h))
    xs = [(0, m, 0, m), (m, W - m, m, w - m), (W - m, W, w - m, w)]
    ys = [(0, m, 0, m), (m, H - m, m, h - m), (H - m, H, h - m, h)]
    for sx0, sx1, dx0, dx1 in xs:
        for sy0, sy1, dy0, dy1 in ys:
            if dx1 > dx0 and dy1 > dy0:
                out.paste(img.crop((sx0, sy0, sx1, sy1)).resize((dx1 - dx0, dy1 - dy0), Image.NEAREST), (dx0, dy0))
    return out


def hud_mockup(st, P, icons, W=320, H=180, bg=None, dialog=True, cjk=None):
    if bg is None:
        bg = Image.new("RGBA", (W, H), (*st.ramps["grey"][1], 255))
        a = np.array(bg)
        g = st.ramps["grey"]
        for y in range(0, H, 16):                    # simple floor grid to read contrast against
            for x in range(0, W, 16):
                a[y:y + 16, x:x + 16, :3] = g[1] if ((x + y) // 16) % 2 else g[2]
        bg = Image.fromarray(a)
    else:
        bg = bg.copy()
        W, H = bg.size
    def put(im, x, y):
        bg.alpha_composite(im, (x, y))
    for i in range(3):
        put(icons["heart"], 6 + i * 11, 6)
    put(icons["heart_empty"], 6 + 3 * 11, 6)
    put(icons["bomb"], 6, 20); put(text(st, "x2"), 18, 23)
    put(icons["key"], 6, 34); put(text(st, "1"), 18, 36)
    put(icons["coin"], 6, 47); put(text(st, "124"), 18, 49)
    put(P["bar_frame"], 100, 8); put(P["bar_hp"].crop((0, 0, 34, 6)), 101, 9)
    put(text(st, "HP"), 84, 8)
    mm = nine(P["panel"], 6, 64, 48)
    put(mm, W - 70, 6)
    for i in range(5):
        put(P["slot_selected" if i == 1 else "slot"], 100 + i * 22, H - 26)
    put(icons["sword"], 103, H - 23); put(icons["potion"], 104 + 22, H - 23); put(icons["shield"], 103 + 44, H - 23)
    if dialog:
        dlg = nine(P["dialog"], 8, 150, 44)
        put(dlg, 8, H - 78)
        if cjk:
            put(text_cjk(st, "守墓人：", st.ramps["brown"][1], cjk, shadow=False), 18, H - 72)
            put(text_cjk(st, "地窟又醒了。", st.ramps["brown"][0], cjk, shadow=False), 18, H - 60)
            put(text_cjk(st, "你愿意把余烬带下去吗？", st.ramps["brown"][0], cjk, shadow=False), 18, H - 48)
        else:
            put(text(st, "OLD KEEPER:", st.ramps["brown"][1], shadow=False), 18, H - 70)
            put(text(st, "THE CRYPT WAKES.", st.ramps["brown"][0], shadow=False), 18, H - 58)
            put(text(st, "BRING THE EMBER.", st.ramps["brown"][0], shadow=False), 18, H - 48)
    put(nine(P["button_normal"], 4, 44, 16), W - 100, H - 26); put(text(st, "MENU"), W - 90, H - 22)
    put(nine(P["button_hover"], 4, 44, 16), W - 52, H - 26); put(text(st, "MAP"), W - 40, H - 22)
    put(P["cursor"], 200, 80)
    return bg
