"""Launch tools (LAUNCH_ROADMAP phase 5): store_kit makes the store-page images and a copy draft for itch.io and Steam
from the game's own screenshots; release_check runs every automatic item of the release checklist and lists the
manual ones. Neither uploads anything: uploading needs the user's own accounts.

Image sizes (checked 2026-12-10 against partner.steamgames.com/doc/store/assets/standard and .../libraryassets, and
the itch.io page-image guide; re-check before uploading, platforms change them):
  itch.io  cover 630×500 (shown at that size; we render 2× = 1260×1000 too), screenshots 16:9
  Steam    header 920×430, small 462×174, main 1232×706, vertical 748×896, page background 1438×810 (optional),
           screenshots ≥1920×1080 16:9 (at least 5), library capsule 600×900, library header 920×430,
           library hero 3840×1240 (no text), library logo 1280 wide and/or 720 tall (transparent)
Pixel art stays crisp: screenshots are reduced to the game's own pixel grid and enlarged by whole numbers only;
any leftover is cropped from the middle (cover) — never smooth-scaled.
"""
import json
import re
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .core import WORKSHOP, Report, write_json
from .tools import tool, PROJ

ITCH = {"cover": (630, 500), "cover_2x": (1260, 1000)}
STEAM = {"header": (920, 430), "small": (462, 174), "main": (1232, 706), "vertical": (748, 896),
         "page_background": (1438, 810), "library_capsule": (600, 900), "library_header": (920, 430),
         "library_hero": (3840, 1240)}
NO_TEXT = {"library_hero", "page_background"}
SHOT = {"itch": (1280, 720), "steam": (1920, 1080)}
MIN_SHOTS = {"itch": 3, "steam": 5}
SHORT_DESC_MAX = 300       # Steam short description; keep it short anyway
BASE = (320, 180)          # the gameforge pixel canvas


def pdir(project):
    return WORKSHOP / "projects" / project


def _manifest(project):
    f = pdir(project) / "project.json"
    return json.loads(f.read_text()) if f.exists() else {"name": project}


# ---------- pixel-exact image helpers ----------

def native(img):
    """Reduce a screenshot to its own pixel grid: the largest whole factor k for which the image is k×k blocks."""
    a = np.asarray(img.convert("RGB"))
    h, w = a.shape[:2]
    for k in range(min(h, w) // 8, 1, -1):
        if h % k or w % k:
            continue
        small = a[::k, ::k]
        if np.array_equal(np.repeat(np.repeat(small, k, 0), k, 1), a):
            return Image.fromarray(small), k
    return img.convert("RGB"), 1


def cover(img, size):
    """Enlarge by the smallest whole factor that covers size, then crop the middle. Returns (image, factor)."""
    W, H = size
    k = max(1, -(-W // img.width), -(-H // img.height))
    big = img.resize((img.width * k, img.height * k), Image.NEAREST)
    x, y = (big.width - W) // 2, (big.height - H) // 2
    return big.crop((x, y, x + W, y + H)), k


def _title_bitmap(text, font_path):
    from PIL import ImageFont
    f = ImageFont.truetype(str(font_path), 10)
    w = max(1, round(f.getlength(text))) + 4
    img = Image.new("L", (w, 16))
    ImageDraw.Draw(img).text((2, 2), text, font=f, fill=255)
    a = np.asarray(img) > 127               # binarise: the pixel font has no soft edges
    ys, xs = np.nonzero(a)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1] if len(xs) else a


def stamp_title(img, text, font_path, width_frac=0.5, max_h_frac=0.2, colour=(255, 214, 120), edge=(28, 18, 26)):
    """Draw text in the pixel font, enlarged by a whole factor, with a 1-pixel (scaled) dark outline, in the lower middle."""
    if not text or not font_path:
        return img, 0
    m = _title_bitmap(text, font_path)
    h, w = m.shape
    k = max(1, min(int(img.width * width_frac // (w + 2)), int(img.height * max_h_frac // (h + 2))))
    pad = np.pad(m, 1)
    out = np.zeros_like(pad)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            out |= np.roll(np.roll(pad, dy, 0), dx, 1)
    rgba = np.zeros(pad.shape + (4,), np.uint8)
    rgba[out] = edge + (255,)
    rgba[pad] = colour + (255,)
    t = Image.fromarray(rgba).resize((pad.shape[1] * k, pad.shape[0] * k), Image.NEAREST)
    base = img.convert("RGBA")
    x = (base.width - t.width) // 2
    y = int(base.height * 0.62 - t.height / 2) if base.height > t.height * 2 else (base.height - t.height) // 2
    y = max(0, min(base.height - t.height, y))
    band = Image.new("RGBA", (base.width, t.height + 2 * k), (16, 10, 18, 150))
    base.alpha_composite(band, (0, max(0, y - k)))
    base.alpha_composite(t, (x, y))
    return base.convert("RGB"), k


def logo(text, font_path, size):
    """Transparent title only (Steam library logo): 1280 wide and/or 720 tall."""
    m = _title_bitmap(text, font_path)
    pad = np.pad(m, 1)
    k = max(1, min(size[0] // pad.shape[1], size[1] // pad.shape[0]))
    rgba = np.zeros(pad.shape + (4,), np.uint8)
    edge = np.zeros_like(pad)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            edge |= np.roll(np.roll(pad, dy, 0), dx, 1)
    rgba[edge] = (28, 18, 26, 255)
    rgba[pad] = (255, 214, 120, 255)
    t = Image.fromarray(rgba).resize((pad.shape[1] * k, pad.shape[0] * k), Image.NEAREST)
    canvas = Image.new("RGBA", (size[0], t.height), (0, 0, 0, 0))     # whole-number scale, centred on a 1280-wide canvas
    canvas.alpha_composite(t, ((size[0] - t.width) // 2, 0))
    return canvas


# ---------- copy ----------

def _section(body, name):
    m = re.search(rf"^##\s+[^\n]*{re.escape(name)}[^\n]*\n(.*?)(?=^##\s|\Z)", body, re.S | re.M)
    return m.group(1).strip() if m else ""


def _clean(s):
    s = re.sub(r"[（(]\s*(\[\[[A-Z0-9\-_]+\]\][、,，\s]*)+[)）]", "", s)
    s = re.sub(r"\[\[([A-Z0-9\-_]+)\]\]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def store_copy(project):
    from .design import load_all
    from .review import parse_pillars
    m = _manifest(project)
    docs = {d["meta"].get("id"): d for d in load_all(project)} if (pdir(project) / "design").exists() else {}
    v = docs.get("VISION")
    one = _clean(_section(v["body"], "一句话")) if v else m.get("brief", "")
    pillars = (parse_pillars(v["body"])[0] or []) if v else []
    scope = _clean(_section(v["body"], "范围")).split("里程碑")[0].rstrip("，,。 ") if v else ""
    players = _clean(_section(v["body"], "目标玩家")) if v else ""
    feats = []
    for p in pillars:
        t = _clean(re.sub(r"\*\*(.+?)\*\*[：:]?", "", p["text"]))
        feats.append(f"**{p['name']}**：{t}")
    tags = []
    try:
        from .knowledge import project_playbook, playbook
        gid = project_playbook(project)
        if gid:
            from .knowledge import card
            tags = (card(gid) or {}).get("tags", [])[:10]
    except Exception:
        pass
    short = re.sub(r"^《[^》]+》[：:]\s*", "", one)
    if len(short) > SHORT_DESC_MAX:
        short = short[:SHORT_DESC_MAX - 1] + "…"
    return {"title": m.get("title", project), "title_en": m.get("title_en", ""), "one_line": one, "short": short,
            "features": feats, "scope": scope, "players": players, "tags": tags, "platform": m.get("platform", "godot"),
            "version": m.get("version", "")}


def _copy_md(c, shots, imgs, project):
    web = c["platform"] == "web"
    lines = [f"# 商店页草稿：{c['title']}" + (f"（{c['title_en']}）" if c["title_en"] else ""), "",
             f"_由 store_kit 生成于 {time.strftime('%Y-%m-%d')}，上传前请人工改写一遍、按平台当时的规范核对。_", "",
             "## 一句话（itch.io 简介 / Steam 简短描述）", "", c["short"], "",
             f"字数：{len(c['short'])}（Steam 简短描述上限约 {SHORT_DESC_MAX} 字符）", "",
             "## 关于这款游戏", "", c["one_line"], ""]
    if c["features"]:
        lines += ["### 特色", ""] + [f"- {f}" for f in c["features"]] + [""]
    if c["scope"]:
        lines += ["### 内容量", "", c["scope"], ""]
    if c["players"]:
        lines += ["### 适合谁", "", c["players"], ""]
    lines += ["## 标签（按品类手册，上传时换成平台已有的标签）", "", "、".join(c["tags"]) or "（项目没有品类手册）", "",
              "## 运行要求", ""]
    lines += (["- 浏览器直接玩：近两年的 Chrome、Edge、Firefox、Safari；键盘操作", "- 不需要安装，不联网，不收集数据（试玩包除外，试玩包开局会先征求同意）"]
              if web else ["- macOS 11 或更新（Apple 芯片与 Intel 通用），首次打开需右键 → 打开（未公证）",
                           "- Windows 10/11 64 位", "- 键盘或手柄"]) + [""]
    lines += ["## 致谢与授权", "", "- 字体：Fusion Pixel（SIL Open Font License 1.1，授权全文随游戏附带）",
              "- 其余美术、音效、音乐由 gameforge 工具链为本作生成", ""]
    lines += ["## 图片", "", "| 用途 | 文件 | 尺寸 |", "| --- | --- | --- |"]
    lines += [f"| {k} | `{Path(p).relative_to(pdir(project))}` | {w}×{h} |" for k, (p, w, h) in imgs.items()]
    lines += ["", "## 截图", ""] + [f"- `{Path(p).relative_to(pdir(project))}`" for p in shots] + [""]
    lines += ["## 上传前人工确认", "", "- [ ] 第一张截图不看文字也能看懂在玩什么（L-BIZ-05）",
              "- [ ] 价格与内容时长相称（L-BIZ-07）",
              "- [ ] 这些胶囊图是用游戏截图加标题合成的占位版；正式上架建议另画主视觉（角色 + 标题字），截图可直接用", "- [ ] 按平台当时的官方页面核对图片尺寸", ""]
    return "\n".join(lines)


@tool("store_kit", "Make store-page images and a copy draft for itch.io and Steam from the game's screenshots "
      "(review/shots/*.png; for a web project capture=true takes them first with web_screenshot): itch cover, Steam "
      "header/small/main/vertical/library capsules, hero and logo, 16:9 screenshots at 1280×720 and 1920×1080 — all "
      "pixel-exact (whole-number enlargement, title in the pixel font). Writes projects/<p>/store/ and STORE_PAGE.md. "
      "Uploads nothing.",
      {"project": PROJ, "shots": {"type": "array", "items": {"type": "string"},
                                  "description": "screenshot files (default: review/shots/*.png); the first is the key art"},
       "capture": {"type": "boolean", "default": False},
       "lang": {"type": "string", "default": "zh", "description": "title language on images: zh or en"},
       "platforms": {"type": "array", "items": {"type": "string"}, "default": ["itch", "steam"]}},
      ["project"])
def store_kit(args):
    project = args["project"]
    root = pdir(project)
    m = _manifest(project)
    captured = []
    if args.get("capture") and m.get("platform") == "web":
        from .web_tools import web_screenshot
        captured = web_screenshot({"project": project, "at": [2, 6, 10, 14, 18], "name": "store"})["shots"]
    shots = [Path(s) if Path(s).is_absolute() else WORKSHOP / s for s in (args.get("shots") or captured)]
    if not shots:
        shots = sorted((root / "review" / "shots").glob("*.png"))
    shots = [s for s in shots if s.exists()]
    if not shots:
        raise ValueError("no screenshots: run web_screenshot / godot_screenshot first, or pass capture=true")
    from .loc import shipped_font
    font = shipped_font(project)
    lang = args.get("lang", "zh")
    title = m.get("title_en") if lang == "en" and m.get("title_en") else m.get("title", project)
    plats = args.get("platforms") or ["itch", "steam"]
    out = root / "store"
    out.mkdir(parents=True, exist_ok=True)
    rep = Report(f"store:{project}")
    frames = [native(Image.open(s)) for s in shots]
    key, _ = frames[0]
    imgs, scales = {}, {}
    sizes = ({f"itch_{k}": v for k, v in ITCH.items()} if "itch" in plats else {}) | \
            ({f"steam_{k}": v for k, v in STEAM.items()} if "steam" in plats else {})
    for name, size in sizes.items():
        img, k = cover(key, size)
        if not any(n in name for n in NO_TEXT):
            img, _tk = stamp_title(img, title, font)
        p = out / f"{name}.png"
        img.save(p, optimize=True)
        imgs[name] = (str(p), img.width, img.height)
        scales[name] = k
    if "steam" in plats and font:
        lg = logo(title, font, (1280, 720))
        p = out / "steam_library_logo.png"
        lg.save(p, optimize=True)
        imgs["steam_library_logo"] = (str(p), lg.width, lg.height)
        rep.check("Steam 库标志 1280 宽或 720 高、透明底", lg.width == 1280 or lg.height == 720, f"{lg.width}×{lg.height}")
    shot_files = []
    for plat in plats:
        W, H = SHOT[plat]
        for i, (f, _k) in enumerate(frames, 1):
            img, k = cover(f, (W, H))
            p = out / plat / f"screenshot_{i}.png"
            p.parent.mkdir(exist_ok=True)
            img.save(p, optimize=True)
            shot_files.append(str(p))
            scales[f"{plat}_screenshot_{i}"] = k
        rep.check(f"{plat} 截图至少 {MIN_SHOTS[plat]} 张（{W}×{H}，16:9）", len(frames) >= MIN_SHOTS[plat], f"{len(frames)} 张")
    for name, (p, w, h) in imgs.items():
        if name in sizes:
            rep.check(f"{name} 尺寸 {sizes[name][0]}×{sizes[name][1]}", (w, h) == sizes[name], f"{w}×{h}")
    grid = {native(Image.open(s))[0].size for s in shots}
    rep.check("像素不糊：只按整数倍放大", all(isinstance(k, int) and k >= 1 for k in scales.values()),
              f"截图原始像素 {', '.join(f'{a}×{b}' for a, b in grid)}，放大倍数 {sorted(set(scales.values()))}")
    copy = store_copy(project)
    rep.check(f"简短描述不超过 {SHORT_DESC_MAX} 字符", 0 < len(copy["short"]) <= SHORT_DESC_MAX, f"{len(copy['short'])} 字符")
    rep.check("有特色要点（来自体验支柱）", bool(copy["features"]), f"{len(copy['features'])} 条")
    md = _copy_md(copy, shot_files, imgs, project)
    (out / "STORE_PAGE.md").write_text(md)
    res = {"out": str(out), "images": {k: {"file": p, "size": [w, h]} for k, (p, w, h) in imgs.items()},
           "screenshots": shot_files, "copy": copy, "page": str(out / "STORE_PAGE.md"), "check": rep.dict(),
           "check_text": rep.text()}
    write_json(root / "review" / "store.json", {k: v for k, v in res.items() if k != "copy"})
    return res


# ---------- release check ----------

SEMVER = re.compile(r"^\d+\.\d+\.\d+([-+][\w.]+)?$")
EXT_URL = re.compile(r"https?://(?!localhost|127\.0\.0\.1|0\.0\.0\.0)[\w.-]+\.[a-z]{2,}", re.I)
MANUAL = [
    "在每个平台上打开导出的正式包玩一遍（Mac 包在别的 Mac 上要右键 → 打开）",
    "年龄分级问卷：暴力、语言、内购等答案（Steam 和主机用 IARC 类表格）",
    "隐私说明：写明记录什么、存在哪（默认只存本机）",
    "定价与内容时长相称（L-BIZ-07），商店文案人工改写一遍",
    "找真人试玩并给原型假设卡下结论（playtest_ingest）",
    "用自己的账号上传（itch.io 先建私密页面试一遍；Steam 需要开发者费用）",
]


def _newest(paths):
    ts = [p.stat().st_mtime for d in paths if d.exists() for p in ([d] if d.is_file() else d.rglob("*")) if p.is_file()]
    return max(ts) if ts else 0


def _game_sources(project):
    root = pdir(project)
    out = []
    for d in (root / "code", root / "web" / "game", root / "godot"):
        if d.exists():
            out += [p for p in d.rglob("*") if p.suffix in (".js", ".mjs", ".gd", ".html") and "tests" not in p.parts
                    and ".godot" not in p.parts]
    return out


@tool("release_check", "Release checklist for a project: QA passed and up to date, version number, player patch notes, "
      "credits and font license shipped, save data versioned, basic settings (music, sound, screen shake), "
      "translations complete with every glyph in the font, no outside URLs (tracking) in the web build, no dark "
      "patterns, store page made, release builds exported. Writes review/RELEASE_CHECK.md with the manual items too. "
      "scaffold=true writes missing PATCH_NOTES.md / CREDITS.md drafts and version 0.1.0.",
      {"project": PROJ, "scaffold": {"type": "boolean", "default": False}}, ["project"])
def release_check(args):
    project = args["project"]
    root = pdir(project)
    m = _manifest(project)
    rep = Report(f"release:{project}")
    fixes = {}

    def item(name, ok, detail="", fix=""):
        rep.check(name, ok, detail)
        if not ok and fix:
            fixes[name] = fix

    if args.get("scaffold"):
        _scaffold(project, m)
        m = _manifest(project)

    # 1. QA
    q = root / "review" / "qa.json"
    qa = json.loads(q.read_text()) if q.exists() else {}
    gates = qa.get("gates", [])
    failed = [g["gate"] for g in gates if not g.get("ok")]
    item("QA 全部通过", bool(gates) and qa.get("passed") and not failed,
         f"{len(gates) - len(failed)}/{len(gates)} 道关" + (f"，未过：{'、'.join(failed)}" if failed else ""), "跑 qa_report 并修到全过")
    newer = _newest([root / "design", root / "code", root / "specs"])
    item("QA 报告比最近的改动新", q.exists() and q.stat().st_mtime + 1 >= newer,
         "" if not q.exists() else ("最新" if q.stat().st_mtime + 1 >= newer else "QA 之后又改了文稿/代码/配方"),
         "重新跑 project_build 或 qa_report")
    # 2. version + notes
    ver = str(m.get("version", ""))
    item("版本号（project.json 的 version，形如 0.1.0）", bool(SEMVER.match(ver)), ver or "没有",
         "在 project.json 加 \"version\": \"0.1.0\"（或 release_check scaffold=true）")
    notes = root / "PATCH_NOTES.md"
    item("玩家可读的更新说明写到当前版本", notes.exists() and bool(ver) and ver in notes.read_text(),
         "PATCH_NOTES.md " + ("缺" if not notes.exists() else ("有" if ver and ver in notes.read_text() else f"没写 {ver}")),
         "写 PATCH_NOTES.md，每个版本一节、每条一个玩家看得见的变化")
    # 3. credits + licenses
    credits = root / "CREDITS.md"
    ctext = credits.read_text() if credits.exists() else ""
    uses_font = any((root / d / "font").exists() for d in ("web",)) or any(root.glob("assets/*/font_cjk.woff2"))
    item("致谢与授权清单（CREDITS.md）列出字体和第三方资源",
         credits.exists() and (not uses_font or "Fusion Pixel" in ctext),
         "缺 CREDITS.md" if not credits.exists() else ("" if not uses_font or "Fusion Pixel" in ctext else "没写 Fusion Pixel 字体"),
         "写 CREDITS.md：字体 Fusion Pixel（SIL OFL 1.1）及每个第三方资源的来源和授权")
    if m.get("platform") == "web" and (root / "web").exists():
        item("网页版带上字体授权全文（OFL.txt）", (root / "web" / "font" / "OFL.txt").exists(), "web/font/OFL.txt",
             "web_new 会从模板复制；缺了就重新组装网页版")
    # 4. saves
    src = _game_sources(project)
    text = {p: p.read_text(errors="ignore") for p in src}
    savers = [p for p, t in text.items() if re.search(r"\bSave\.set\(|localStorage\.setItem|FileAccess\.open\([^)]*WRITE", t)]
    versioned = [p for p in savers if re.search(r"save_version|SAVE_VERSION|\"v\"\s*:|version", text[p])]
    item("存档带版本号（改了存档格式也能读旧档或清楚地重置）", not savers or len(versioned) == len(savers),
         "不写存档" if not savers else f"{len(versioned)}/{len(savers)} 个写存档的文件带版本号：" +
         "、".join(p.name for p in savers if p not in versioned)[:120],
         "存档里加 save_version 字段，读档时比较版本做迁移或重置并提示玩家（路线图 4.4）")
    # 5. settings
    from .design import load_all
    docs = load_all(project) if (root / "design").exists() else []
    strings = {r.get("id") for d in docs for b in d["data"] if b["table"] == "strings" for r in b["rows"] if isinstance(r, dict)}
    need = {"set.music": "音乐音量", "set.sfx": "音效音量", "set.shake": "屏幕震动开关"}
    miss = [v for k, v in need.items() if k not in strings]
    item("基本设置：音乐、音效、屏幕震动可调", bool(strings) and not miss, "缺 " + "、".join(miss) if miss else "齐全",
         "用核心的设置画面并在字符串表里补这几项")
    # 6. localisation
    if strings:
        from .loc import loc_check
        lc = loc_check({"project": project})
        bad = [i["check"] for i in lc["check"]["items"] if not i["ok"]]
        item("多语言：全部翻译、占位符一致、字体不缺字", not bad, "、".join(bad)[:160] or
             "，".join(f"{k} {v['translated']}/{v['units']}" for k, v in lc["langs"].items()),
             "loc_export → 翻译 → loc_import → loc_check")
    # 7. privacy
    if m.get("platform") == "web" and (root / "web").exists():
        urls = sorted({u for p in (root / "web").rglob("*") if p.suffix in (".js", ".html", ".mjs") and "tests" not in p.parts
                       for u in EXT_URL.findall(p.read_text(errors="ignore"))})
        item("网页版不连外部网址（没有统计/追踪脚本）", not urls, "、".join(urls[:5]) or "没有",
             "去掉外部脚本和网址；要统计就先写隐私说明并征得同意")
    # 8. ethics
    dr = root / "review" / "design_review.json"
    sev = json.loads(dr.read_text()).get("counts", {}).get("严重", 0) if dr.exists() else None
    item("设计审查没有严重问题（含暗模式底线）", sev == 0, "没跑 design_review" if sev is None else f"严重 {sev}",
         "跑 design_review 并修掉严重项")
    # 9. store page
    st = root / "store" / "STORE_PAGE.md"
    sj = root / "review" / "store.json"
    sok = st.exists() and sj.exists() and json.loads(sj.read_text()).get("check", {}).get("passed")
    item("商店页图片和文案草稿", bool(sok), "store/STORE_PAGE.md " + ("已生成且尺寸检查通过" if sok else "缺或检查没过"),
         "跑 store_kit（网页项目可加 capture=true）")
    # 10. builds
    exp = root / "export"
    if m.get("platform") == "web":
        builds = {"网页 zip": exp / f"{project}_web.zip"}
    else:
        builds = {"Mac": exp / "mac" / f"{project}_mac.zip", "Windows": exp / "windows" / f"{project}.exe",
                  "网页": exp / f"{project}_godot_web.zip"}
    have = [k for k, p in builds.items() if p.exists()]
    item("正式包已导出", len(have) == len(builds), f"有 {'、'.join(have) or '无'}，共需 {'、'.join(builds)}",
         "网页项目跑 web_export；Godot 项目跑 godot_export（需本机导出模板）")

    out = root / "review"
    out.mkdir(parents=True, exist_ok=True)
    lines = [f"# 发布检查：{m.get('title', project)} {ver}", "", f"_release_check 生成于 {time.strftime('%Y-%m-%d %H:%M')}_", "",
             "## 自动项", "", "```", rep.text(), "```", ""]
    if fixes:
        lines += ["## 要做的事", ""] + [f"- **{k}**：{v}" for k, v in fixes.items()] + [""]
    lines += ["## 人工项（自动检查不了）", ""] + [f"- [ ] {x}" for x in MANUAL] + [""]
    (out / "RELEASE_CHECK.md").write_text("\n".join(lines))
    res = {"passed": rep.passed, "check": rep.dict(), "check_text": rep.text(), "fixes": fixes, "manual": MANUAL,
           "report": str(out / "RELEASE_CHECK.md")}
    write_json(out / "release.json", {k: v for k, v in res.items() if k != "check_text"})
    return res


def _scaffold(project, m):
    root = pdir(project)
    pj = root / "project.json"
    if not m.get("version") and pj.exists():
        d = json.loads(pj.read_text())
        d["version"] = "0.1.0"
        pj.write_text(json.dumps(d, ensure_ascii=False, indent=1))
        m = d
    ver = m.get("version", "0.1.0")
    notes = root / "PATCH_NOTES.md"
    if not notes.exists():
        notes.write_text(f"# 更新说明\n\n## {ver}（{time.strftime('%Y-%m-%d')}）\n\n- 第一个公开版本。\n")
    credits = root / "CREDITS.md"
    if not credits.exists():
        credits.write_text(
            f"# 致谢与授权：{m.get('title', project)}\n\n"
            "## 字体\n\n- Fusion Pixel 10px（TakWolf 等），SIL Open Font License 1.1。授权全文随游戏附带（web/font/OFL.txt）。\n\n"
            "## 美术、音效与音乐\n\n- 由 gameforge 工具链为本作程序化生成。\n\n"
            "## 第三方资源\n\n- （列出每个外部资源：名称、作者、来源链接、授权）\n")
