"""Style bible (STYLE-BIBLE) and the check that holds assets to it.

The bible is design/content/style-bible.md: prose for people (shape language, proportions, outline, detail density,
colour roles, light, good and bad examples) plus one ```data table=style_rules block the check reads. Rows:

  {"id": "*", "palette": "ember", "outline_color": "181425", "alpha": false,
   "three_d": {"style": null, "palette": "ember", "light": "...", "outline_px": 1, "tri_budget": 3000}}   global row
  {"id": "hero", "label": "主角", "match": "^hero$", "outline": true, "height": [20, 26], "colors_max": 16,
   "detail": [0.2, 0.6], "fill_min": 0.5, "require": {"feae34": 0.01}}
  {"id": "enemy", "from": "enemies", "height_rel": [0.45, 1.15], "cap": {"d77643 e8b796": 0.05}, ...}
  {"id": "boss", "from": "bosses", "height_rel": [1.2, 2.2]}
  {"id": "fx", "from": "vfx", "outline": false}
  {"id": "ui", "from": "ui", "kind": "ui"}               palette / alpha only
  {"id": "prop", "match": ".*", "kind": "model", "tri_budget": 3000}   3D branch (glTF triangles, materials)

A row picks assets by "match" (regex on the asset folder name) or "from": enemies / bosses (the sprite column of the
design tables, boss: true), vfx (asset json kind vfx or folder fx_*), ui (the project's ui_kit). First matching row
wins, in table order. height is the idle figure's opaque height in pixels; height_rel is relative to the hero row's.
detail = share of neighbouring inner pixel pairs that change colour (flat 0 … noisy 1). cap / require: share of the
figure's non-outline pixels in those colours (keys are space-separated hex lists).

style_check writes assets/style_bible_check.txt, which the QA 资产 gate reads (and refreshes before reading).
"""
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image

from .core import WORKSHOP, Report, Style
from .tools import tool, PROJ

DOC = "design/content/style-bible.md"
BOARD = "design/content/style-bible.png"
OUT = "assets/style_bible_check.txt"
SKIP = {"sfx", "music", "lowpoly", "toon"}


def _root(project):
    root = WORKSHOP / "projects" / project
    if not (root / "project.json").exists():
        raise ValueError(f"no project {project}")
    return root


def exists(project):
    try:
        return (_root(project) / DOC).exists()
    except ValueError:
        return False


def rules(project):
    """(global row, class rows) from the bible's style_rules table; (None, []) when there is no bible."""
    from .design import parse_doc
    f = _root(project) / DOC
    if not f.exists():
        return None, []
    for t in parse_doc(f)["data"]:
        if t["table"] == "style_rules":
            g = next((r for r in t["rows"] if r.get("id") == "*"), {})
            return g, [r for r in t["rows"] if r.get("id") != "*"]
    return {}, []


# ---------------------------------------------------------------- measuring

def _hex(rgb):
    return "%02x%02x%02x" % tuple(int(v) for v in rgb[:3])


def _frames(folder):
    """The frames that represent an asset: idle frame 0 for characters, every frame of the first anim for effects,
    the whole picture for a plain PNG. Returns (frames, kind)."""
    name = folder.name
    meta = folder / f"{name}.json"
    png = folder / f"{name}.png"
    m = {}
    if meta.exists():
        try:
            m = json.loads(meta.read_text())
        except ValueError:
            m = {}
    if png.exists() and m.get("cell") and m.get("anims"):
        im = Image.open(png).convert("RGBA")
        w, h = m["cell"]
        a = m["anims"][0]
        n = a.get("count", 1) if m.get("kind") == "vfx" else 1
        return [im.crop((i * w, a["row"] * h, i * w + w, a["row"] * h + h)) for i in range(n)], m.get("kind", "sprite")
    if png.exists():
        return [Image.open(png).convert("RGBA")], m.get("kind", "sprite")
    pngs = sorted(p for p in folder.glob("*.png") if not re.search(r"_(\dx|check|sample|mockup.*|board)\.png$", p.name))
    return ([Image.open(pngs[0]).convert("RGBA")] if pngs else []), m.get("kind", "sprite")


def measure(img, outline="181425"):
    """Numbers the rules compare: opaque bbox, fill, outline share of the silhouette edge, detail, colours, alpha."""
    a = np.array(img.convert("RGBA"))
    al = a[..., 3]
    op = al > 0
    if not op.any():
        return None
    ys, xs = np.nonzero(op)
    bw, bh = int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)
    pad = np.pad(op, 1)
    inner = pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:] & op
    edge = op & ~inner
    rgb = a[..., :3].astype(int)
    key = (rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]
    oc = int(outline, 16)
    ch = n = 0
    for dy, dx in ((0, 1), (1, 0)):
        k1 = key[: key.shape[0] - dy, : key.shape[1] - dx]
        k2 = key[dy:, dx:]
        both = inner[: inner.shape[0] - dy, : inner.shape[1] - dx] & inner[dy:, dx:]
        n += int(both.sum())
        ch += int((both & (k1 != k2)).sum())
    cols, counts = np.unique(key[op], return_counts=True)
    body = {f"{int(c):06x}": int(k) for c, k in zip(cols, counts) if int(c) != oc}
    return {"w": bw, "h": bh, "fill": round(float(op.sum()) / (bw * bh), 2),
            "outline": round(float((edge & (key == oc)).sum()) / max(1, int(edge.sum())), 2),
            "detail": round(ch / n, 2) if n else 0.0, "colors": len(cols),
            "semi": int(((al > 0) & (al < 255)).sum()), "used": {f"{int(c):06x}" for c in cols}, "body": body}


def _merge(ms):
    """One measurement for an animated effect: largest box, mean fill/detail, union of colours."""
    ms = [m for m in ms if m]
    if not ms:
        return None
    body = {}
    for m in ms:
        for c, k in m["body"].items():
            body[c] = body.get(c, 0) + k
    return {"w": max(m["w"] for m in ms), "h": max(m["h"] for m in ms),
            "fill": round(sum(m["fill"] for m in ms) / len(ms), 2), "outline": round(sum(m["outline"] for m in ms) / len(ms), 2),
            "detail": round(sum(m["detail"] for m in ms) / len(ms), 2), "colors": len(set().union(*(m["used"] for m in ms))),
            "semi": sum(m["semi"] for m in ms), "used": set().union(*(m["used"] for m in ms)), "body": body}


def _share(body, keys):
    tot = sum(body.values()) or 1
    want = set(keys.split())
    return sum(k for c, k in body.items() if c in want) / tot


def _gltf_stats(f):
    """(triangles, materials) of a .gltf / .glb file."""
    raw = f.read_bytes()
    if f.suffix == ".glb":
        n = int.from_bytes(raw[12:16], "little")
        g = json.loads(raw[20:20 + n])
    else:
        g = json.loads(raw)
    acc = g.get("accessors", [])
    tris = 0
    for mesh in g.get("meshes", []):
        for p in mesh.get("primitives", []):
            if p.get("mode", 4) != 4:
                continue
            i = p.get("indices")
            cnt = acc[i]["count"] if i is not None else acc[p["attributes"]["POSITION"]]["count"]
            tris += cnt // 3
    return tris, len(g.get("materials", []))


# ---------------------------------------------------------------- classifying

def _sources(project, root):
    from .design import load_all
    enemies, bosses = set(), set()
    for d in load_all(project):
        for t in d["data"]:
            if t["table"] == "enemies":
                for r in t["rows"]:
                    s = r.get("sprite") or r.get("id")
                    (bosses if r.get("boss") else enemies).add(str(s))
    m = json.loads((root / "project.json").read_text())
    return {"enemies": enemies - bosses, "bosses": bosses, "ui": {m.get("ui_kit")} - {None}}


def _row_for(name, folder, rows, src):
    for r in rows:
        if r.get("from") == "vfx":
            meta = folder / f"{name}.json"
            kind = ""
            if meta.exists():
                try:
                    kind = json.loads(meta.read_text()).get("kind", "")
                except ValueError:
                    pass
            if kind == "vfx" or name.startswith("fx_"):
                return r
        elif r.get("from"):
            if name in src.get(r["from"], set()):
                return r
        elif r.get("match") and re.search(r["match"], name):
            return r
    return None


def _asset_folders(root):
    adir = root / "assets"
    for d in sorted(adir.iterdir()) if adir.is_dir() else []:
        if d.is_dir() and d.name not in SKIP:
            yield d.name, d
    for sub in ("lowpoly", "toon"):
        for d in sorted((adir / sub).iterdir()) if (adir / sub).is_dir() else []:
            if d.is_dir():
                yield f"{sub}/{d.name}", d


# ---------------------------------------------------------------- the check

def judge(m, row, g, hero_h=None, style=None):
    """Rule-by-rule verdict for one measured sprite: list of (rule, ok, detail)."""
    out = []
    pal = {_hex(c) for c in style.palette} if style else None
    if pal is not None:
        off = sorted(m["used"] - pal)
        out.append(("颜色在调色板内", not off, f"越界 {len(off)} 色：{'、'.join('#' + c for c in off[:5])}" if off else ""))
    if g.get("alpha") is False:
        out.append(("无半透明像素", m["semi"] == 0, f"{m['semi']} 个半透明" if m["semi"] else ""))
    if row.get("kind") == "ui":
        return out
    if row.get("outline") is True:
        out.append(("外轮廓描边", m["outline"] >= 0.85, f"轮廓上描边色占 {m['outline']:.0%}（要 ≥ 85%）"))
    elif row.get("outline") is False:
        out.append(("不描边", m["outline"] <= 0.15, f"轮廓上描边色占 {m['outline']:.0%}（要 ≤ 15%）"))
    if row.get("height"):
        lo, hi = row["height"]
        out.append(("身高", lo <= m["h"] <= hi, f"{m['h']} 像素（要 {lo}–{hi}）"))
    if row.get("height_rel") and hero_h:
        lo, hi = row["height_rel"]
        r = m["h"] / hero_h
        out.append(("与主角的比例", lo <= r <= hi, f"{m['h']}/{hero_h} = {r:.2f} 倍主角（要 {lo}–{hi}）"))
    if row.get("fill_min") is not None:
        out.append(("剪影饱满", m["fill"] >= row["fill_min"], f"包围盒填充 {m['fill']:.0%}（要 ≥ {row['fill_min']:.0%}）"))
    if row.get("colors_max"):
        out.append(("用色数", m["colors"] <= row["colors_max"], f"{m['colors']} 色（上限 {row['colors_max']}）"))
    if row.get("detail"):
        lo, hi = row["detail"]
        out.append(("细节密度", lo <= m["detail"] <= hi, f"{m['detail']:.2f}（要 {lo}–{hi}；太低是平涂，太高是碎噪点）"))
    for keys, cap in (row.get("cap") or {}).items():
        s = _share(m["body"], keys)
        out.append((f"配色分工：{keys} ≤ {cap:.0%}", s <= cap, f"占 {s:.0%}"))
    for keys, need in (row.get("require") or {}).items():
        s = _share(m["body"], keys)
        out.append((f"配色分工：要有 {keys}", s >= need, f"占 {s:.0%}（要 ≥ {need:.0%}）"))
    return out


def check(project, write=True):
    """Hold every asset to the bible. Writes assets/style_bible_check.txt (QA 资产 gate) and returns the details."""
    root = _root(project)
    g, rows = rules(project)
    out = root / OUT
    if g is None:
        if out.exists() and write:
            out.unlink()
        return {"project": project, "bible": False, "skipped": True,
                "text": f"还没有风格圣经（{DOC}）：先用 style_bible action=init 写一份"}
    m = json.loads((root / "project.json").read_text())
    style = Style.load(g.get("palette") or m.get("style") or "ember")
    oc = str(g.get("outline_color") or _hex(style.outline))
    src = _sources(project, root)
    rep = Report(f"style_bible:{project}")
    rep.check("风格圣经有规则表", bool(rows), f"{len(rows)} 类" if rows else "style_rules 表是空的")
    hero_row = next((r for r in rows if r.get("id") == "hero"), None)
    hero_h = None
    if hero_row:
        for name, d in _asset_folders(root):
            if _row_for(name, d, rows, src) is hero_row:
                fr, _ = _frames(d)
                mm = _merge([measure(f, oc) for f in fr])
                if mm:
                    hero_h = mm["h"]
                    break
    assets, unclassed = [], []
    for name, d in _asset_folders(root):
        row = _row_for(name, d, rows, src)
        if row is None:
            unclassed.append(name)
            continue
        if row.get("kind") == "model":
            budget = row.get("tri_budget") or (g.get("three_d") or {}).get("tri_budget")
            for f in sorted(list(d.glob("*.gltf")) + list(d.glob("*.glb"))):
                tris, mats = _gltf_stats(f)
                res = [("三角形预算", not budget or tris <= budget, f"{tris} 面（预算 {budget}）")]
                if row.get("colors_max"):
                    res.append(("材质数", mats <= row["colors_max"], f"{mats} 个（上限 {row['colors_max']}）"))
                assets.append({"asset": f"{name}/{f.name}", "class": row["id"], "results": res})
            continue
        if row.get("kind") == "ui":         # every part of a UI kit, not just one picture
            fr = [Image.open(x).convert("RGBA") for x in sorted(d.glob("*.png")) if not re.search(r"(_sample|_\dx|mockup|board)", x.stem)]
        else:
            fr, _ = _frames(d)
        mm = _merge([measure(f, oc) for f in fr])
        if not mm:
            continue
        res = judge(mm, row, g, hero_h if row is not hero_row else None, style)
        assets.append({"asset": name, "class": row["id"], "measure": {k: v for k, v in mm.items() if k not in ("used", "body")},
                       "results": res})
    for a in assets:
        bad = [f"{r}（{det}）" for r, ok, det in a["results"] if not ok]
        rep.check(f"{a['asset']}［{a['class']}］符合风格圣经", not bad, "；".join(bad) if bad else
                  " ".join(f"{k}={v}" for k, v in (a.get("measure") or {}).items() if k in ("h", "outline", "detail", "colors")))
    if unclassed:
        rep.check("每份资产都归到圣经里的一类", False, "没归类：" + "、".join(unclassed) +
                  "（在 style_rules 里加一行，或改某行的 match）")
    if write and assets:
        out.write_text(rep.text() + "\n", encoding="utf-8")
    return {"project": project, "bible": True, "passed": rep.passed, "hero_height": hero_h, "check_text": rep.text(),
            "check": rep.dict(), "assets": [{**a, "results": [{"rule": r, "ok": ok, "detail": det} for r, ok, det in a["results"]]}
                                            for a in assets], "unclassed": unclassed, "file": OUT}


def refresh(project):
    """QA calls this before reading the asset reports: a stale bible report must not pass for a current one."""
    if exists(project):
        try:
            check(project)
        except Exception:
            pass


# ---------------------------------------------------------------- writing the bible

PIXEL_ROWS = [
    {"id": "hero", "label": "主角", "match": "^hero$", "outline": True, "height": None, "fill_min": 0.5, "colors_max": 16,
     "detail": [0.2, 0.6]},
    {"id": "boss", "label": "首领", "from": "bosses", "outline": True, "height_rel": [1.2, 2.2], "fill_min": 0.45,
     "colors_max": 16, "detail": [0.2, 0.65]},
    {"id": "enemy", "label": "普通敌人", "from": "enemies", "outline": True, "height_rel": [0.45, 1.15], "fill_min": 0.45,
     "colors_max": 12, "detail": [0.2, 0.65]},
    {"id": "fx", "label": "特效", "from": "vfx", "outline": False, "colors_max": 8},
    {"id": "ui", "label": "界面", "from": "ui", "kind": "ui"},
    {"id": "prop", "label": "道具与其他角色", "match": ".*", "outline": True, "colors_max": 16, "detail": [0.1, 0.7]},
]
MODEL_ROWS = [{"id": "model", "label": "3D 模型", "match": ".*", "kind": "model", "colors_max": 12}]
THREE_D = {"style": None, "palette": None, "light": "", "outline_px": 0, "tri_budget": 3000}
PROSE = [
    ("概述", "这一页是项目画面的规矩：人看的说明在前，最后的规则表给 style_check 读。改规则就改表里的数，改完跑 style_check。"
             "和 [[ART-STYLE]]（选的是哪种风格、用什么工具）分工：那一页说用什么做，这一页说做成什么样。"),
    ("形状语言", "（主角、敌人、首领、场景各用什么基本形：圆、方、尖角；哪种形状代表危险、哪种代表安全。）"),
    ("比例与尺寸", "（主角多高；敌人、首领相对主角多大；道具、图标的尺寸。表里 height 是绝对像素，height_rel 是主角的倍数。）"),
    ("轮廓", "（谁描边、描边用什么颜色、特效和场景描不描。）"),
    ("细节密度", "（每类资产多少种颜色、细节到什么程度；离远看要能认出是谁。）"),
    ("配色分工", "（哪些颜色属于主角、哪些属于敌人、哪些只给光和特效；界面用哪几个色阶。）"),
    ("光照", "（光从哪来、亮面暗面怎么走。）"),
    ("正反例", f"![正反例]({Path(BOARD).name})\n\n上排是项目里现有资产（正例），下排是故意做坏的反例和它们违反的规则（style_bible action=board 重画）。"),
    ("3D 条目", "表里 id 为 * 的一行有 three_d 字段：style、palette、light（光照预设）、outline_px（描边粗细）、tri_budget（三角形预算），"
                "3D 模型行（kind: model）按它检查三角形和材质数。阶段 H 的 3D 风格会在这里补光照和描边的检查。"),
]


def _doc_text(title, rows, g, prose):
    lines = ["---", "id: STYLE-BIBLE", "type: content", f"title: 风格圣经：{title}", "status: draft", "module: art",
             "generated: true", "links: [ART-STYLE]" if prose.get("_art") else "links: []", "---", "", f"# 风格圣经：{title}", ""]
    for h, body in PROSE:
        lines += [f"## {h}", "", prose.get(h, body), ""]
    lines += ["## 规则", "", "style_check 读这张表（字段说明见 gameforge/forge/style_bible.py 开头）。第一条匹配的行生效，按表的顺序。", "",
              "```data table=style_rules key=id", "[", ",\n".join(" " + json.dumps(r, ensure_ascii=False) for r in [g] + rows), "]", "```", ""]
    return "\n".join(lines)


def init(project, force=False):
    """Write a first bible from the chosen art style and the assets already there (hero height ±12%)."""
    root = _root(project)
    f = root / DOC
    if f.exists() and not force:
        return {"project": project, "doc": DOC, "written": False, "text": "已经有风格圣经了；要重写传 force=true（会丢掉手写的说明）"}
    m = json.loads((root / "project.json").read_text())
    from .art_style import get as art_get, STYLES
    sid = art_get(project)
    three = sid in ("lowpoly", "toon", "painted", "tsl")
    style = Style.load(m.get("style") or "ember")
    g = {"id": "*", "palette": m.get("style") or "ember", "outline_color": _hex(style.outline), "alpha": False,
         "three_d": dict(THREE_D, style=sid if three else None, palette=m.get("style") or "ember")}
    if three:
        g.pop("alpha")
        rows = [dict(r, tri_budget=3000 if sid in ("lowpoly", "toon") else 20000) for r in MODEL_ROWS]
    else:
        rows = [dict(r) for r in PIXEL_ROWS]
        hero = next((d for n, d in _asset_folders(root) if re.search(rows[0]["match"], n)), None)
        h = None
        if hero:
            fr, _ = _frames(hero)
            mm = _merge([measure(x, g["outline_color"]) for x in fr])
            h = mm and mm["h"]
        lo, hi = (style.data.get("sizes", {}).get("hero") or [16, 24])
        rows[0]["height"] = [round(h * 0.88), round(h * 1.12)] if h else [lo, hi + 4]
    title = (STYLES[sid]["label"] if sid else style.data.get("label", style.name))
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(_doc_text(m.get("title", project) + " · " + title, rows, g, {"_art": (root / "design/content/art-style.md").exists()}),
                 encoding="utf-8")
    return {"project": project, "doc": DOC, "written": True, "rows": [r["id"] for r in rows],
            "text": "写好了规则表和说明骨架；括号里的说明请按项目改写，再跑 style_check"}


def show(project):
    g, rows = rules(project)
    if g is None:
        return {"project": project, "bible": False, "text": f"还没有风格圣经（{DOC}）"}
    return {"project": project, "bible": True, "doc": DOC, "global": g, "rows": rows}


# ---------------------------------------------------------------- good / bad example board

def _negatives(img, style, oc):
    """Deliberately broken versions of a good sprite, each breaking one rule."""
    a = np.array(img.convert("RGBA"))
    op = a[..., 3] > 0
    key = (a[..., 0].astype(int) << 16) | (a[..., 1].astype(int) << 8) | a[..., 2]
    o = int(oc, 16)
    off = a.copy()                                  # 跑色: hue-rotate everything but the outline off the palette
    body = op & (key != o)
    off[body, :3] = np.clip(off[body, :3][:, [2, 0, 1]] * 0.8 + 30, 0, 255).astype(np.uint8)
    flat = a.copy()                                 # 无描边: outline pixels replaced by the colour inside them
    edge = op & (key == o)
    flat[edge, 3] = 0
    big = Image.fromarray(a).resize((img.width * 2, img.height * 2), Image.NEAREST)   # 比例错: twice the size
    noisy = a.copy()                                # 碎噪点: random palette pixels sprinkled over the body
    rng = np.random.default_rng(7)
    pal = np.array(style.palette, np.uint8)
    pick = body & (rng.random(op.shape) < 0.45)
    noisy[pick, :3] = pal[rng.integers(0, len(pal), int(pick.sum()))]
    return [("跑色", Image.fromarray(off)), ("无描边", Image.fromarray(flat)), ("比例错（放大 2 倍）", big),
            ("细节过碎", Image.fromarray(noisy))]


def _font(size):
    from PIL import ImageFont
    for p in ("/System/Library/Fonts/Hiragino Sans GB.ttc", "/System/Library/Fonts/PingFang.ttc",
              "/System/Library/Fonts/STHeiti Medium.ttc", "/Library/Fonts/Arial Unicode.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


def board(project):
    """Good examples (one asset per class) over bad examples made from the hero, each labelled with what the check says."""
    from PIL import ImageDraw
    root = _root(project)
    g, rows = rules(project)
    if g is None:
        raise ValueError(f"no style bible in {project}; run style_bible action=init first")
    m = json.loads((root / "project.json").read_text())
    style = Style.load(g.get("palette") or m.get("style") or "ember")
    oc = str(g.get("outline_color") or _hex(style.outline))
    src = _sources(project, root)
    picks, hero_img, hero_h = {}, None, None
    for name, d in _asset_folders(root):
        row = _row_for(name, d, rows, src)
        if not row or row.get("kind") in ("ui", "model") or row["id"] in picks:
            continue
        fr, _ = _frames(d)
        if not fr:
            continue
        img = fr[len(fr) // 2] if row.get("from") == "vfx" else fr[0]
        picks[row["id"]] = (name, img, row)
        if row["id"] == "hero":
            hero_img = fr[0]
            hero_h = (measure(hero_img, oc) or {}).get("h")
    S, cw, ch = 4, 200, 230
    neg = _negatives(hero_img, style, oc) if hero_img is not None else []
    hero_row = next((r for r in rows if r["id"] == "hero"), {})
    cols = max(len(picks), len(neg), 1)
    W, H = cols * cw + 40, 2 * ch + 120
    can = Image.new("RGB", (W, H), (24, 20, 37))
    dr = ImageDraw.Draw(can)
    f1, f2 = _font(20), _font(13)
    dr.text((20, 14), "正例：项目里的资产", fill=(234, 212, 170), font=f1)
    dr.text((20, ch + 64), "反例：故意做坏的主角，以及 style_check 抓到的规则", fill=(228, 59, 68), font=f1)

    def cell(i, y, img, title, sub, color):
        x = 20 + i * cw
        dr.rectangle([x, y, x + cw - 12, y + ch - 20], fill=(38, 43, 68))
        im = img.crop(img.getbbox() or (0, 0, 1, 1))
        k = max(1, min(S, (cw - 40) // max(1, im.width), 140 // max(1, im.height)))
        im = im.resize((im.width * k, im.height * k), Image.NEAREST)
        can.paste(im, (x + (cw - 12 - im.width) // 2, y + 10 + (140 - im.height)), im)
        dr.text((x + 8, y + 158), title, fill=(234, 212, 170), font=f2)
        for j, line in enumerate(sub[:3]):
            dr.text((x + 8, y + 176 + j * 16), line[:22], fill=color, font=f2)

    order = ["hero", "boss", "enemy", "fx", "prop"]
    picks = dict(sorted(picks.items(), key=lambda kv: order.index(kv[0]) if kv[0] in order else 99))
    for i, (cid, (name, img, row)) in enumerate(picks.items()):
        mm = measure(img, oc)
        cell(i, 50, img, f"{row.get('label', cid)} · {name}", [f"高 {mm['h']}  {mm['colors']} 色", f"描边 {mm['outline']:.0%}  细节 {mm['detail']:.2f}"],
             (139, 155, 180))
    for i, (label, img) in enumerate(neg):
        mm = measure(img, oc)
        row = dict(hero_row, height=None, height_rel=[0.88, 1.12]) if "比例" in label else hero_row
        bad = [r for r, ok, det in judge(mm, row, g, hero_h, style) if not ok]
        cell(i, ch + 100, img, label, ["× " + b for b in bad] or ["（没抓到）"], (247, 117, 122))
    out = root / BOARD
    can.save(out)
    return {"project": project, "board": str(out.relative_to(root)), "good": list(picks), "bad": [n for n, _ in neg]}


def for_prompt(project):
    """Lines for the craftsman's 美术风格 section when the project has a bible; '' otherwise."""
    g, rows = rules(project) if exists(project) else (None, [])
    if g is None:
        return ""
    cls = "、".join(f"{r.get('label', r['id'])}" for r in rows)
    return (f"- 风格圣经 {DOC}（[[STYLE-BIBLE]]）定了每类资产（{cls}）的比例、描边、用色数、细节密度和配色分工："
            "出资产前先读它；做完跑 style_check（结果进 QA 资产关），没过就改资产，确实要破例先改圣经的规则表并在汇报里说明；"
            "新类别的资产（规则表里没有的）先在 style_rules 加一行")


@tool("style_bible", "The project's style bible design/content/style-bible.md (STYLE-BIBLE): shape language, "
      "proportions, outline, detail density, colour roles, light, good/bad example board, 3D fields (palette, light "
      "preset, outline width, triangle budget), plus the style_rules table style_check enforces. action=init writes "
      "a first one from the chosen art style and existing assets; show returns the rules; board redraws the "
      "good/bad example picture.",
      {"project": PROJ, "action": {"type": "string", "enum": ["init", "show", "board"], "default": "show"},
       "force": {"type": "boolean", "default": False}}, ["project"])
def t_bible(args):
    p, act = args["project"], args.get("action", "show")
    if act == "init":
        r = init(p, bool(args.get("force")))
        if r["written"]:
            try:
                r["board"] = board(p)["board"]
            except Exception as e:
                r["board_error"] = str(e)
        return r
    if act == "board":
        return board(p)
    return show(p)


@tool("style_check", "Check every asset against the project's style bible: palette, semi-transparency, outline, "
      "height and proportion to the hero, silhouette fill, colour count, detail density, colour roles, and for 3D "
      "models the triangle budget. Writes assets/style_bible_check.txt, which the QA 资产 gate reads. Run after "
      "every batch of assets.", {"project": PROJ}, ["project"])
def t_check(args):
    r = check(args["project"])
    if r.get("bible"):
        r["assets"] = [{"asset": a["asset"], "class": a["class"], "fails": [x for x in a["results"] if not x["ok"]]}
                       for a in r["assets"]]
    return r
