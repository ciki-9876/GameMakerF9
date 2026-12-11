"""Art style samples: one pure-art showcase per style in the catalog (forge/art_style.py), so a user picking a style in
free creation sees what it looks like before any project exists.

Every sample is made by the workshop's own tools, not drawn by hand:
  pixel      char_render + voxel_render + vfx_render + env_kit + ui_render → a dungeon room composed like a game screen
  voxel      voxel_render of a voxel island diorama (8 directions) + voxel towers and a chest
  lowpoly    lowpoly_render's outdoor kit (glTF models, 4-view turnarounds and their pixel versions)
  toon       toon_render's chibi set (cel-shaded characters and props with animation)
  painted    a live three.js page built only from kits/three/painted.js (dusk valley), screenshotted headless
  tsl        a live three.js WebGPU/TSL page built only from kits/three/tsl-world.js (floating island), screenshotted
  realistic, anime   cloud-only styles: a placeholder card, clearly marked 占位, until a cloud provider is connected

Output (in git): gameforge/styles/samples/<id>/preview.png (+ extra images) and sample.json; the two live pages are
gameforge/styles/samples/{painted,tsl}/index.html, served by the studio under /gf/ (three.js from the workshop's pinned
copy in .tools/three, kits from gameforge/kits/three). Work files go to .tools/style_samples/ (not in git).
Rebuild: `./gameforge/forge.sh style_sample --style all` or the style_sample tool.
"""
import datetime
import json
import shutil
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

from .core import ROOT, WORKSHOP
from .tools import tool

SAMPLES = ROOT / "styles" / "samples"
SPECS = SAMPLES / "specs"
BUILD = WORKSHOP / ".tools" / "style_samples"
TEMPLATES = ROOT / "templates" / "genres"
KITS = ROOT / "kits" / "three"
SIZE = (960, 540)

INFO = {
    "pixel": {"caption": "像素地牢一角：角色、骷髅、史莱姆、蝙蝠、宝箱、火盆、技能特效和界面全部由工坊的像素工具按同一份调色板生成，320×180 合成后放大 3 倍。",
              "made_with": ["char_render", "voxel_render", "vfx_render", "env_kit", "ui_render"]},
    "voxel": {"caption": "体素小岛：一个体素模型（房子、树、池塘、灯）按斜投影渲染成 4 个方向的像素图；下排是体素防御塔、水晶和宝箱。同一模型另有 .vox / .gltf。",
              "made_with": ["voxel_render"]},
    "lowpoly": {"caption": "低多边形户外套件：松树、橡树、岩石、小屋、水晶、蘑菇（glTF，平面法线），下方是小屋四视角和每个模型的像素版。",
                "made_with": ["lowpoly_render"]},
    "toon": {"caption": "卡通渲染 3D：Q 版勇者、法师、斗士，史莱姆和道具，三段明暗 + 墨线，模型都带 idle/walk/attack 动画（glTF）。",
             "made_with": ["toon_render"]},
    "painted": {"caption": "彩绘 3D 实时场景：黄昏山谷里的土路、木屋、灯笼和远山，全部来自 painted 工具包（墨线、中景笔触、泛光、卡通色带树）。可以打开实时演示拖动环视。",
                "made_with": ["kits/three/painted.js", "web_screenshot"], "live": "index.html"},
    "tsl": {"caption": "风格化 PBR 3D 实时场景：漂浮小岛，多层程序纹理地面按网格场刷图，反射池塘、团簇树林、灯笼、营火粒子和光束后处理，微缩镜头。可以打开实时演示拖动旋转。",
            "made_with": ["kits/three/tsl-world.js", "web_screenshot"], "live": "index.html"},
    "realistic": {"caption": "占位预览：写实风格只能走云端生成，服务商还没接入，本机做不出实物样例。这张卡只示意色调和对标作品，不代表最终画面。",
                  "made_with": ["cloud_generate（未接服务商）"], "placeholder": True},
    "anime": {"caption": "占位预览：二次元立绘和场景只能走云端生成，服务商还没接入，本机做不出实物样例。3D 角色可以先用卡通渲染顶上（见「卡通渲染 3D」样例）。",
              "made_with": ["cloud_generate（未接服务商）", "toon_render（3D 角色可顶替）"], "placeholder": True},
}


def _img():
    from PIL import Image, ImageDraw, ImageFont
    return Image, ImageDraw, ImageFont


def _font(size):
    _, _, ImageFont = _img()
    for f in ("/System/Library/Fonts/Hiragino Sans GB.ttc", "/System/Library/Fonts/STHeiti Medium.ttc",
              "/System/Library/Fonts/PingFang.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc"):
        if Path(f).exists():
            try:
                return ImageFont.truetype(f, size)
            except OSError:
                continue
    return None


def _scale(im, k):
    Image, _, _ = _img()
    return im.resize((round(im.width * k), round(im.height * k)), Image.NEAREST)


def _bg(top=(22, 18, 32), bottom=(34, 28, 46)):
    Image, _, _ = _img()
    im = Image.new("RGBA", SIZE)
    px = im.load()
    for y in range(SIZE[1]):
        t = y / (SIZE[1] - 1)
        c = tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)) + (255,)
        for x in range(SIZE[0]):
            px[x, y] = c
    return im


def _row(canvas, imgs, y, gap=24, scale=1.0):
    """Paste images centred in one row at height y (top), scaled; returns the row height."""
    imgs = [_scale(i, scale) if scale != 1 else i for i in imgs]
    total = sum(i.width for i in imgs) + gap * (len(imgs) - 1)
    x = (SIZE[0] - total) // 2
    h = max(i.height for i in imgs)
    for i in imgs:
        canvas.alpha_composite(i.convert("RGBA"), (x, y + (h - i.height)))
        x += i.width + gap
    return h


def _fit(imgs, max_w, gap):
    """Largest integer-ish scale so the row fits max_w."""
    w = sum(i.width for i in imgs) + gap * (len(imgs) - 1)
    return min(8.0, (max_w - gap * (len(imgs) - 1)) / max(1, w - gap * (len(imgs) - 1)))


def _first(frames, anim, prefs=("s", "se", "e", "sw")):
    for d in prefs:
        if (anim, d) in frames:
            return frames[(anim, d)]
    for k, v in frames.items():
        if k[0] == anim:
            return v
    return next(iter(frames.values()))


# ---------------------------------------------------------------- local builders

def build_pixel(work):
    from . import char, env, ui, vfx, voxel
    from .core import Style
    st = Style.load("ember")
    T = TEMPLATES / "cards" / "specs"
    chars = {}
    for f in [T / "char/hero.json", T / "char/skeleton.json", T / "char/slime.json", T / "char/bat.json", SPECS / "keeper.json"]:
        if f.exists():
            r = json.loads(f.read_text())
            chars[r["name"]] = char.render(r, work / r["name"])
    chest = voxel.render(json.loads((SPECS / "chest.json").read_text()), work / "chest")
    fx = {r["name"]: vfx.render(r, work / r["name"])["frames"] for r in json.loads((T / "vfx/set.json").read_text())}
    tiles, _ = env.render_kit(work / "kit")
    u = ui.render({"name": "sample_ui", "material": "stone"}, work / "ui")
    layout = ["##T####B####D####T##"] + ["#..................#"] * 8 + ["####################"]
    actors = []

    def add(img, x, y, origin=None):
        ox, oy = origin if origin else (img.width / 2, img.height)
        actors.append((img, x, y, ox, oy))

    def fr(name, anim, i=0):
        res = chars[name]
        seq = _first(res["frames"], anim)
        return seq[min(i, len(seq) - 1)], res["origin"]
    if "hero" in chars:
        h, o = fr("hero", "attack", 3); add(h, 150, 112, o)
        add(fx["fx_slash"][2], 166, 108, (16, 22))
    if "skeleton" in chars:
        s1, o = fr("skeleton", "idle", 0); add(s1, 188, 116, o)
        add(fx["fx_hit"][1], 185, 101, (10, 10))
        s2, o = fr("skeleton", "idle", 2); add(s2, 236, 84, o)
    if "slime" in chars:
        sl, o = fr("slime", "idle", 1); add(sl, 210, 150, o)
        sl2, o = fr("slime", "idle", 3); add(sl2, 268, 128, o)
    if "bat" in chars:
        bt, o = fr("bat", "idle", 1); add(bt, 120, 70, o)
    if "keeper" in chars:
        kp, o = fr("keeper", "cast" if any(k[0] == "cast" for k in chars["keeper"]["frames"]) else "idle", 3); add(kp, 64, 74, o)
        add(fx["fx_portal"][2], 64, 82, (16, 24))
    seq = _first(chest["frames"], "open")
    add(seq[min(5, len(seq) - 1)], 280, 62, chest["origin"])
    add(fx["fx_sparkle"][2], 282, 46, (6, 6))
    for (k, x, y) in (("barrel", 36, 150), ("crate", 52, 152), ("pot", 300, 150), ("bones", 120, 150),
                      ("pillar", 104, 78), ("pillar", 216, 78), ("brazier", 160, 44)):
        add(tiles[k], x, y)
    add(fx["fx_flame"][1], 160, 34)
    scene = env.compose(layout, tiles, actors, style=st).crop((0, 0, 320, 180))
    hud = ui.hud_mockup(st, u["parts"], {k[5:]: v for k, v in u["parts"].items() if k.startswith("icon_")}, bg=scene, dialog=False)
    return {"preview.png": _scale(hud.convert("RGBA"), 3)}


def build_voxel(work):
    from . import voxel
    isle = voxel.render(json.loads((SPECS / "voxel_isle.json").read_text()), work / "voxel_isle")
    views = [_first(isle["frames"], "idle", (d,))[0] for d in ("s", "se", "e", "sw")]
    props = []
    for f in sorted((TEMPLATES / "towerdef" / "specs" / "voxel").glob("*.json")) + [SPECS / "chest.json"]:
        r = voxel.render(json.loads(f.read_text()), work / f.stem)
        props.append(_first(r["frames"], "idle")[0])
    c = _bg()
    k = min(4, int(_fit(views, SIZE[0] - 60, 16)))
    h = _row(c, views, 30, 16, k)
    kp = min(7, int(_fit(props, SIZE[0] - 120, 40)))
    _row(c, props, 30 + h + 36, 40, kp)
    return {"preview.png": c}


def _tool(name, args):
    from . import tools
    tools.load_all()
    return tools.call(name, args)


def build_lowpoly(work):
    Image, _, _ = _img()
    _tool("lowpoly_render", {"out": str(work)})
    names = ["lp_pine", "lp_oak", "lp_rock", "lp_house", "lp_crystal", "lp_mushroom"]
    models = [Image.open(work / n / f"{n}.png").convert("RGBA") for n in names]
    pix = [Image.open(work / n / f"{n}_pixel.png").convert("RGBA").crop((0, 0, 40, 40)) for n in names]
    views = Image.open(work / "lp_house" / "lp_house_views.png").convert("RGBA")
    c = _bg((238, 232, 220), (214, 206, 190))
    h = _row(c, models, 24, 8, 1.15)
    h2 = _row(c, [views], 24 + h + 18, 0, 1.25)
    _row(c, pix, 24 + h + 18 + h2 + 18, 46, 2.4)
    return {"preview.png": c}


def build_toon(work):
    Image, _, _ = _img()
    _tool("toon_render", {"out": str(work)})
    names = ["toon_hero", "toon_mage", "toon_brawler", "toon_slime", "toon_tree", "toon_rock", "toon_chest", "toon_mushroom"]
    tiles = [Image.open(work / n / f"{n}.png").convert("RGBA") for n in names if (work / n / f"{n}.png").exists()]
    c = _bg((240, 234, 222), (220, 212, 196))
    k = min(1.45, _fit(tiles[:4], SIZE[0] - 40, 26), _fit(tiles[4:], SIZE[0] - 40, 26))
    h = _row(c, tiles[:4], 36, 26, k)
    _row(c, tiles[4:], 36 + h + 30, 26, k)
    return {"preview.png": c}


# ---------------------------------------------------------------- web 3D: live pages + headless screenshot

def gf_file(rel):
    """/gf/<rel> → file on disk, only inside the three served roots; None otherwise."""
    from .web3d import three_dir
    rel = rel.split("?", 1)[0].lstrip("/")
    roots = {"three": three_dir(), "kits": KITS, "samples": SAMPLES}
    head, _, rest = rel.partition("/")
    base = roots.get(head)
    if base is None or not rest:
        return None
    p = (base / rest).resolve()
    try:
        p.relative_to(base.resolve())
    except ValueError:
        return None
    return p if p.is_file() else None


def gf_type(f):
    import mimetypes
    return {".js": "text/javascript", ".mjs": "text/javascript", ".html": "text/html; charset=utf-8", ".json": "application/json",
            ".png": "image/png", ".wasm": "application/wasm"}.get(f.suffix) or mimetypes.guess_type(f.name)[0] or "application/octet-stream"


def _handler():
    from .web_tools import _Hold

    class GF(_Hold):
        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path.endswith("/__done"):
                self.server.done.set()
                return self._tiny()
            if path.endswith("/__hold"):
                self.server.done.wait(timeout=self.server.hold_s)
                return self._tiny()
            if path.startswith("/gf/"):
                f = gf_file(path[4:])
                if not f:
                    return self.send_error(404)
                data = f.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", gf_type(f))
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            return self.send_error(404)
    return GF


def shoot(sid, out, size=(1280, 720), timeout=300):
    """Screenshot the live page of a web 3D style (software WebGL in headless Chrome) into out."""
    import threading
    from .web3d import ensure_three
    from .web_tools import headless
    ensure_three()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(_handler(), directory=str(SAMPLES)))
    srv.done, srv.hold_s = threading.Event(), timeout - 20
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{srv.server_address[1]}/gf/samples/{sid}/index.html?shot=1"
        headless(url, screenshot=str(out), size=size, gl=True, budget_ms=4000, timeout=timeout)
    finally:
        srv.shutdown()
        srv.server_close()
    if not Path(out).exists():
        raise RuntimeError(f"{sid} 的实时页面没能截图（需要 Chrome / Edge，见 web_tools.BROWSERS）")
    return out


def build_web3d(sid, work):
    Image, _, _ = _img()
    shot = work / "shot.png"
    shoot(sid, shot)
    im = Image.open(shot).convert("RGBA")
    return {"preview.png": im.resize(SIZE, Image.LANCZOS)}


# ---------------------------------------------------------------- cloud styles: placeholder cards

MOOD = {"realistic": {"bg": ((38, 40, 38), (70, 66, 58)), "swatches": ["#2f3a2c", "#5a5f4a", "#8a7a5c", "#b8a27a", "#d9cdb0", "#6e7f86"],
                      "title": "写实（云端）", "en": "REALISTIC · CLOUD ONLY"},
        "anime": {"bg": ((246, 214, 226), (180, 210, 246)), "swatches": ["#ff8fb1", "#ffd36e", "#7fd1ff", "#a98bff", "#ffffff", "#3a3a5a"],
                  "title": "二次元（云端）", "en": "ANIME · CLOUD ONLY"}}


def build_placeholder(sid, work):
    from .art_style import STYLES
    Image, ImageDraw, _ = _img()
    m = MOOD[sid]
    c = _bg(*m["bg"])
    d = ImageDraw.Draw(c, "RGBA")
    dark = sid == "realistic"
    ink = (240, 236, 226, 255) if dark else (40, 36, 60, 255)
    # diagonal hatching over everything: reads as "not a real render" at a glance
    for x in range(-SIZE[1], SIZE[0], 28):
        d.line([(x, SIZE[1]), (x + SIZE[1], 0)], fill=(255, 255, 255, 22) if dark else (40, 36, 60, 18), width=6)
    panel = (30, 30, 34, 235) if dark else (255, 255, 255, 225)
    d.rounded_rectangle([60, 60, SIZE[0] - 60, SIZE[1] - 60], 22, fill=panel, outline=ink, width=4)
    f_big, f_mid, f_small = _font(54), _font(26), _font(20)
    d.rounded_rectangle([90, 88, 330, 136], 12, fill=(214, 64, 52, 255))
    if f_mid:
        d.text((210, 112), "占位预览", font=f_mid, fill=(255, 255, 255, 255), anchor="mm")
        d.text((90, 170), m["title"], font=f_big, fill=ink)
        d.text((92, 244), m["en"], font=f_small, fill=ink)
        y = 290
        for line in ("本机做不出这种风格的实物样例：需要接入云端生成服务商。",
                     "接好之前，项目会先用像素或低多边形占位资产推进玩法。",
                     "对标：" + STYLES[sid]["benchmark"]):
            d.text((92, y), line, font=f_small, fill=ink)
            y += 34
    else:
        d.text((92, 170), "PLACEHOLDER - " + m["en"], fill=ink)
    for i, hx in enumerate(m["swatches"]):
        x = SIZE[0] - 90 - (len(m["swatches"]) - i) * 58
        d.rounded_rectangle([x, 420, x + 46, 466], 10, fill=hx, outline=ink, width=2)
    if f_small:
        d.text((SIZE[0] - 90 - len(m["swatches"]) * 58, 392), "色调示意", font=f_small, fill=ink)
    return {"preview.png": c}


BUILDERS = {"pixel": build_pixel, "voxel": build_voxel, "lowpoly": build_lowpoly, "toon": build_toon,
            "painted": partial(build_web3d, "painted"), "tsl": partial(build_web3d, "tsl"),
            "realistic": partial(build_placeholder, "realistic"), "anime": partial(build_placeholder, "anime")}


def build(sid):
    from .art_style import STYLES
    if sid not in STYLES:
        raise ValueError(f"没有这种美术风格：{sid}（可选 {', '.join(STYLES)}）")
    work = BUILD / sid
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    imgs = BUILDERS[sid](work)
    out = SAMPLES / sid
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for name, im in imgs.items():
        im.convert("RGB").save(out / name, optimize=True)
        files.append(name)
    meta = {"style": sid, "label": STYLES[sid]["label"], "images": files, "caption": INFO[sid]["caption"],
            "made_with": INFO[sid]["made_with"], "placeholder": bool(INFO[sid].get("placeholder")),
            "live": INFO[sid].get("live") if (out / "index.html").exists() else None,
            "built": datetime.date.today().isoformat()}
    (out / "sample.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    return {**meta, "dir": str(out)}


def info(sid):
    """What the style picker shows: preview image URLs (served under /gf/samples/), caption, live page, placeholder flag."""
    f = SAMPLES / sid / "sample.json"
    if not f.exists():
        return None
    try:
        m = json.loads(f.read_text())
    except ValueError:
        return None
    base = f"/gf/samples/{sid}/"
    return {"images": [base + i for i in m.get("images", []) if (SAMPLES / sid / i).exists()], "caption": m.get("caption", ""),
            "made_with": m.get("made_with", []), "placeholder": bool(m.get("placeholder")),
            "live": base + m["live"] if m.get("live") and (SAMPLES / sid / m["live"]).exists() else None, "built": m.get("built")}


@tool("style_sample", "The pure-art sample of an art style (what the free-creation style picker previews): returns its "
      "preview image path, caption and live page. rebuild=true renders it again with the workshop's own tools (pixel/"
      "voxel/lowpoly/toon locally, painted/tsl as a three.js page screenshotted headless; realistic/anime are placeholder "
      "cards until a cloud provider is connected). style=all rebuilds every one.",
      {"style": {"type": "string", "description": "style id from art_style_list, or all"},
       "rebuild": {"type": "boolean", "default": False}}, ["style"])
def t_style_sample(args):
    from .art_style import STYLES
    sid = str(args.get("style", ""))
    ids = list(STYLES) if sid == "all" else [sid]
    out = {}
    for s in ids:
        if args.get("rebuild") or not (SAMPLES / s / "sample.json").exists():
            try:
                out[s] = build(s)
            except Exception as e:     # one style failing (no browser for the 3D shots) must not stop the rest
                out[s] = {"error": f"{type(e).__name__}: {e}"}
        else:
            out[s] = {**(info(s) or {}), "dir": str(SAMPLES / s)}
    return out if sid == "all" else out[sid]
