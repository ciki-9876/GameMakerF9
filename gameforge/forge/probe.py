"""游戏优质 AIGC 探针 (AIGC probe): find, score and keep outstanding AIGC work, methods and tools from the community, then
hand the best ones to the case-study flow.

Four steps:
  发现 discover   probe_scan (GitHub + Hacker News, by queries derived from the workshop's gaps) or probe_add (a link the
                  user dropped, or a keyword).
  鉴别 judge      every candidate gets a card: kind (work 作品 / method 方法论 / tool 工具·开源), code-native flag and
                  subtype (model 建模 / anim 动画 / vfx 特效 / shader 着色器 / world 场景), LLM models it mentions, six scores
                  (quality, repro, license, relevance, novelty, heat; 0–5 each, with a reason) and a 0–100 total. Code-native
                  and LLM-made web work is weighted up: it is the kind of technique that fits web games directly.
  入库 keep       library/probe/probe.json (user data, not in git). Status: 待看 → 待深挖 → 拆解中 → 已拆解 → 已转化, or 放弃.
  转化 convert    probe_convert opens library/cases/<id>/ (case.json + REPORT.md skeleton following case-studies/METHOD.md).

Scores are heuristics from public metadata; the craftsman (an LLM) reads the card and corrects any score with probe_update,
which marks it 人工. Only public APIs, no login, no scraping behind walls; nothing is copied, only links and metadata.
"""
import datetime as dt
import hashlib
import html as _html
import json
import math
import os
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

from . import net
from .core import WORKSHOP
from .tools import tool

DIR = WORKSHOP / "library" / "probe"
CASES = WORKSHOP / "library" / "cases"
PLAN = WORKSHOP / "docs" / "ITERATION_PLAN.md"

STATUSES = ["待看", "待深挖", "拆解中", "已拆解", "已转化", "放弃"]
KINDS = {"work": "作品", "method": "方法论", "tool": "工具/开源"}
SUBTYPES = {"model": "建模", "anim": "动画", "vfx": "特效", "shader": "着色器", "world": "场景/世界"}
DIMS = {"quality": ("产物质量", 0.22), "repro": ("可复现性", 0.18), "license": ("许可证", 0.10),
        "relevance": ("缺口相关", 0.22), "novelty": ("新颖度", 0.13), "heat": ("热度", 0.15)}
CODE_NATIVE_BONUS = 12      # 纯代码建模/动画/特效：高优先类型
LLM_BONUS = 6               # 明确由 Claude / ChatGPT / Gemini 等生成的作品
USER_PICK_BONUS = 4         # 用户亲手丢的链接
UA = {"User-Agent": "gameforge-probe/0.1", "Accept": "application/json"}

# ---------------------------------------------------------------- vocabulary

WEB = ["three.js", "threejs", "three js", "webgl", "webgpu", "wgsl", "babylon", "pixi", "canvas", "react-three-fiber",
       "r3f", "html", "javascript", "typescript", "browser", "codepen", "shadertoy", "single file", "one file",
       "single html", "p5.js", "glsl", "tsl", "playcanvas", "a-frame"]
SUB_TERMS = {
    "model": ["procedural model", "procedural mesh", "procedural geometry", "sdf", "signed distance", "csg", "low poly",
              "low-poly", "voxel", "l-system", "bpy", "blender python", "parametric", "geometry nodes", "mesh generation",
              "foliage", "tree generator", "building generator", "city generator", "建模", "程序化模型"],
    "anim": ["procedural animation", "inverse kinematics", " ik ", "ik solver", "ragdoll", "walk cycle", "walking",
             "tween", "skeletal", "locomotion", "secondary motion", "physics-based animation", "animation", "animated",
             "动画"],
    "vfx": ["particle", "vfx", "visual effect", "fire", "smoke", "fluid", "explosion", "trail", "bloom",
            "post-processing", "postprocessing", "magic effect", "lightning", "effects", "特效", "粒子"],
    "shader": ["shader", "glsl", "wgsl", "tsl", "raymarch", "ray march", "ray-march", "toon", "cel shad", "npr",
               "stylized", "compute shader", "noise", "gpu pattern", "着色器"],
    "world": ["procedural world", "procedural generation", "procgen", "wave function collapse", "wfc", "terrain",
              "open world", "diorama", "scene", "landscape", "flight", "clouds", "ocean", "sky", "生成世界", "场景"],
}
# 纯代码做 3D 的说法：出现时（且是 3D/网页语境）也算“建模”
CODE_3D = ["entirely in code", "built in code", "made in code", "written in code", "in pure code", "no 3d assets",
           "no assets", "zero assets", "without assets", "no external assets", "no models", "no textures", "pure code",
           "code-only", "100% code", "纯代码", "零资源", "无贴图", "procedural 3d", "3d generator"]
# 着色器/场景本身不一定是游戏内容（UI 库、科学模拟）：要有美术或游戏语境才算纯代码内容
ART_CONTEXT = ["game", "scene", "art", "effect", "visual", "demo", "diorama", "landscape", "world", "cinematic", "sprite",
               "character", "tree", "city", "fire", "water", "sky", "flight", "creature", "游戏", "场景", "角色"]
PURE_CODE = ["procedural", "no assets", "zero assets", "without assets", "no textures", "no external assets",
             "pure code", "code-only", "code only", "100% code", "all code", "generated in code", "from code",
             "single html", "single file", "one file", "in one prompt", "纯代码", "零资源", "无贴图", "sdf", "raymarch",
             "shader", "glsl", "wgsl", "tsl", "l-system", "bpy"]
LLM = {"Claude": ["claude", "sonnet", "opus", "anthropic"], "ChatGPT": ["chatgpt", "gpt-4", "gpt-5", "gpt4", "gpt5",
       "openai", "o3", "codex"], "Gemini": ["gemini"], "Grok": ["grok"], "DeepSeek": ["deepseek"], "Qwen": ["qwen"],
       "Kimi": ["kimi"], "通用": ["vibe cod", "vibe-cod", "vibecod", "llm-generated", "llm generated", "ai-generated",
       "ai generated", "one prompt", "single prompt", "prompted", "made with ai", "built with ai", "ai 生成"]}
KIND_TERMS = {
    "method": ["tutorial", "guide", "how i", "how we", "how to", "article", "blog", "paper", "arxiv", "workflow",
               "lessons", "write-up", "writeup", "deep dive", "explained", "postmortem", "post-mortem", "breakdown",
               "technique", "approach", "notes on", "levels of", "introduction to", "understanding", "learn",
               "building the", "my quest", "math", "教程", "方法", "复盘", "拆解", "思路"],
    "tool": ["library", "framework", "engine", "toolkit", "cli", "sdk", "plugin", "mcp", "editor", "api",
             "npm", "package", "addon", "add-on", "extension", "model weights", "open source tool", "generator",
             "agent", "skill", "app", "工具", "插件", "框架", "开源"],
    "work": ["game", "demo", "playable", "i made", "i built", "we made", "show hn", "showcase", "experiment",
             "scene", "art", "toy", "prototype", "itch.io", "built by", "built entirely", "in the browser",
             "real-time", "cinematic", "endless", "interactive", "作品", "游戏", "小游戏"],
}
PERMISSIVE = {"mit", "apache-2.0", "bsd-2-clause", "bsd-3-clause", "isc", "unlicense", "cc0-1.0", "0bsd", "mit-0",
              "zlib", "cc-by-4.0", "wtfpl"}
WEAK_COPYLEFT = {"mpl-2.0", "lgpl-2.1", "lgpl-3.0", "epl-2.0", "cc-by-sa-4.0"}
COPYLEFT = {"gpl-2.0", "gpl-3.0", "agpl-3.0", "cc-by-nc-4.0", "cc-by-nc-sa-4.0"}

# 缺口驱动：迭代计划里没勾的项 → 搜什么。每行（正则, 缺口名, 英文检索词）
GAP_MAP = [
    (r"动画", "动画升级", ["procedural animation", "inverse kinematics", "sprite animation"]),
    (r"天气|场景辨识", "场景与天气", ["procedural sky", "weather shader", "procedural terrain"]),
    (r"音乐|音效|响度", "音乐音效", ["procedural music", "sound synthesis", "sfxr"]),
    (r"3D|three|Blender|模型|model", "3D 风格", ["three.js", "procedural modeling", "blender python", "webgpu", "tsl",
                                                "3d", "low-poly", "low poly", "lighting"]),
    (r"风格", "风格统一", ["toon shader", "stylized rendering", "npr shader"]),
    (r"关卡|叙事|节拍", "关卡与叙事", ["level generation", "wave function collapse", "procedural narrative"]),
    (r"实验|不变量|机器人", "实验与平衡", ["game simulation", "game balance", "playtesting bot"]),
    (r"触屏|手柄|输入", "输入适配", ["touch controls", "gamepad"]),
    (r"性能|崩溃", "性能", ["instancing", "webgl performance"]),
    (r"精灵|像素|sprite", "像素资产", ["pixel art", "sprite generator", "pixel", "sprite"]),
]
FOCUS = {  # 用户定的高优先：纯代码建模/动画/特效 + 大模型做的网页作品；工坊本身是游戏生产 Agent
    "纯代码 3D/动画/特效": ["procedural", "shader", "sdf", "raymarch", "three.js", "webgpu", "particles", "procedural animation",
                      "glsl", "tsl", "vfx"],
    "LLM 生成的网页作品": ["claude", "chatgpt", "gemini", "vibe coded", "one prompt", "llm"],
    "游戏生产 Agent": ["game agent", "mcp", "game generation", "ai game", "agent"],
}
DEFAULT_QUERIES = {
    "github": ["threejs procedural", "webgpu shader", "procedural animation", "sdf raymarching", "webgl particles vfx",
               "claude game", "game mcp", "procedural modeling"],
    "hn": ["three.js", "procedural", "shader", "webgpu", "vibe coded game", "made with claude", "game agent",
           "procedural animation"],
}


# ---------------------------------------------------------------- storage

def _now():
    return dt.datetime.now(dt.timezone.utc)


def _iso(t=None):
    return (t or _now()).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse(s):
    if not s:
        return None
    if isinstance(s, (int, float)):
        return dt.datetime.fromtimestamp(s, dt.timezone.utc)
    try:
        return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None


def _db_path():
    return Path(os.environ.get("GAMEFORGE_PROBE_DIR") or DIR) / "probe.json"


def load():
    """The probe library. A first run has no file yet (empty library); an unreadable file is set aside, not fatal."""
    p = _db_path()
    db = None
    if p.exists():
        try:
            db = json.loads(p.read_text() or "{}")
        except (ValueError, OSError):
            p.replace(p.with_name(f"probe.bad-{int(time.time())}.json"))   # keep it for a human to look at
    if not isinstance(db, dict):
        db = {}
    db.setdefault("next", 1)
    db.setdefault("items", {})
    return db


def save(db):
    p = _db_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(db, ensure_ascii=False, indent=1))
    tmp.replace(p)


def config():
    p = _db_path().parent / "config.json"
    cfg = {"sources": ["github", "hn"], "queries": {}, "extra_focus": [], "summarizer": "auto"}
    if p.exists():
        try:
            cfg.update(json.loads(p.read_text()))
        except ValueError:
            pass                                     # a broken config falls back to the defaults
    return cfg


# ---------------------------------------------------------------- network (injectable for tests)

def _http_json(url, headers=None, timeout=20):
    h = dict(UA)
    h.update(headers or {})
    req = urllib.request.Request(url, headers=h)
    with net.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def _http_text(url, timeout=15, limit=200_000):
    req = urllib.request.Request(url, headers={"User-Agent": UA["User-Agent"], "Accept": "text/html"})
    with net.urlopen(req, timeout=timeout) as r:
        return r.read(limit).decode("utf-8", "replace")


FETCH = {"json": _http_json, "text": _http_text}


def _gh_headers():
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    h = {"Accept": "application/vnd.github+json"}
    if tok:
        h["Authorization"] = f"Bearer {tok}"
    return h


# ---------------------------------------------------------------- sources → raw candidates

def _gh_raw(r):
    lic = (r.get("license") or {}).get("spdx_id") or ""
    return {"source": "github", "key": f"gh:{r['full_name'].lower()}", "url": r["html_url"], "title": r["full_name"],
            "text": " ".join([r.get("description") or "", " ".join(r.get("topics") or [])]),
            "stars": r.get("stargazers_count", 0), "forks": r.get("forks_count", 0), "created": r.get("created_at"),
            "pushed": r.get("pushed_at"), "license": "" if lic in ("NOASSERTION",) else lic,
            "homepage": r.get("homepage") or "", "language": r.get("language") or "", "open_source": True,
            "has_pages": bool(r.get("has_pages"))}


def github_search(query, days=30, limit=10):
    since = (_now() - dt.timedelta(days=days)).strftime("%Y-%m-%d")
    q = urllib.parse.quote(f"{query} created:>{since}")
    d = FETCH["json"](f"https://api.github.com/search/repositories?q={q}&sort=stars&order=desc&per_page={limit}",
                      _gh_headers())
    return [_gh_raw(r) for r in d.get("items", [])]


def github_repo(full):
    try:
        return _gh_raw(FETCH["json"](f"https://api.github.com/repos/{full}", _gh_headers()))
    except Exception:   # some networks only allow the search endpoint: look the repo up there
        q = urllib.parse.quote(f"repo:{full}")
        items = FETCH["json"](f"https://api.github.com/search/repositories?q={q}", _gh_headers()).get("items") or []
        if not items:
            raise
        return _gh_raw(items[0])


def _hn_raw(h):
    hid = str(h.get("objectID") or h.get("id"))
    url = h.get("url") or f"https://news.ycombinator.com/item?id={hid}"
    text = _html.unescape(re.sub(r"<[^>]+>", " ", h.get("story_text") or h.get("text") or ""))
    return {"source": "hn", "key": f"hn:{hid}", "url": url, "title": _html.unescape(h.get("title") or ""), "text": text[:600],
            "hn_id": hid, "hn_points": h.get("points") or 0, "hn_comments": h.get("num_comments") or 0,
            "created": h.get("created_at") or h.get("created_at_i"), "open_source": "github.com/" in url,
            "license": "", "homepage": ""}


def hn_search(query, days=30, limit=10, min_points=5):
    ts = int((_now() - dt.timedelta(days=days)).timestamp())
    q = urllib.parse.quote(query)
    d = FETCH["json"](f"https://hn.algolia.com/api/v1/search?query={q}&tags=story&hitsPerPage={limit}"
                      f"&numericFilters=created_at_i%3E{ts},points%3E{min_points}")
    return [_hn_raw(h) for h in d.get("hits", [])]


def hn_item(hid):
    return _hn_raw(FETCH["json"](f"https://hn.algolia.com/api/v1/items/{hid}"))


GH_REPO = re.compile(r"github\.com/([\w.-]+)/([\w.-]+)", re.I)


def _norm_url(u):
    p = urllib.parse.urlsplit(u.strip())
    return urllib.parse.urlunsplit((p.scheme.lower() or "https", p.netloc.lower().removeprefix("www."),
                                    p.path.rstrip("/"), p.query, ""))


def resolve_link(url, note=""):
    """A link the user dropped → raw candidate. Enriches HN links that point at GitHub and vice versa."""
    url = url.strip()
    m = GH_REPO.search(url)
    hn = re.search(r"news\.ycombinator\.com/item\?id=(\d+)", url)
    raw = None
    try:
        if hn:
            raw = hn_item(hn.group(1))
            m2 = GH_REPO.search(raw["url"])
            if m2:
                gh = _try(lambda: github_repo(f"{m2.group(1)}/{m2.group(2).removesuffix('.git')}"))
                if gh:
                    gh.update({k: raw[k] for k in ("hn_id", "hn_points", "hn_comments")})
                    raw = gh
        elif m and m.group(2).lower() not in ("topics", "trending", "search"):
            raw = github_repo(f"{m.group(1)}/{m.group(2).removesuffix('.git')}")
        if raw and raw.get("source") == "github":
            raw["readme"], raw["readme_zh"] = fetch_readme(raw["title"])
    except Exception as e:  # network or API refusal: keep the link with what we know
        raw = None
        note = (note + f"（抓取失败：{net.explain(e) if net.is_cert_error(e) else type(e).__name__}）").strip()
    if raw is None:
        raw = _page_raw(url)
    raw["user_note"] = note
    raw["user_pick"] = True
    return raw


def _try(fn):
    try:
        return fn()
    except Exception:
        return None


def _page_raw(url):
    n = _norm_url(url)
    host = urllib.parse.urlsplit(n).netloc
    raw = {"source": "link", "key": "url:" + hashlib.sha1(n.encode()).hexdigest()[:12], "url": url, "title": host,
           "text": "", "license": "", "homepage": url, "open_source": False, "host": host}
    html = _try(lambda: FETCH["text"](url))
    if html:
        t = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
        d = re.search(r'<meta[^>]+(?:name|property)=["\'](?:og:)?description["\'][^>]+content=["\']([^"\']*)', html, re.I)
        if t:
            raw["title"] = re.sub(r"\s+", " ", t.group(1)).strip()[:120]
        if d:
            raw["text"] = d.group(1)[:600]
        low = html.lower()
        raw["page_hints"] = [w for w in ("three", "webgpu", "webgl", "babylon", "pixi", "godot", "unity") if w in low][:6]
    return raw


# ---------------------------------------------------------------- play links + 中文概要 (enrich)

# where a work can be played straight in the browser: (host regex, path regex or None, label)
PLAY_HOSTS = [
    (r"\.github\.io$", None, "GitHub Pages"), (r"^[\w-]+\.itch\.io$", r"^/[\w-]+", "itch.io"),
    (r"(^|\.)codepen\.io$", r"/(pen|full|details)/", "CodePen"), (r"\.vercel\.app$", None, "Vercel"),
    (r"\.netlify\.app$", None, "Netlify"), (r"\.pages\.dev$", None, "Cloudflare Pages"), (r"\.glitch\.me$", None, "Glitch"),
    (r"(^|\.)huggingface\.co$", r"^/spaces/", "Hugging Face Space"), (r"\.hf\.space$", None, "Hugging Face Space"),
    (r"(^|\.)stackblitz\.com$", r"^/(edit|github)/", "StackBlitz"), (r"(^|\.)codesandbox\.io$", r"^/(s|p)/", "CodeSandbox"),
    (r"\.surge\.sh$", None, "Surge"), (r"\.(web\.app|firebaseapp\.com)$", None, "Firebase"), (r"\.replit\.app$", None, "Replit"),
    (r"(^|\.)shadertoy\.com$", r"^/view/", "Shadertoy"), (r"(^|\.)gamejolt\.com$", r"^/games/", "Game Jolt"),
    (r"(^|\.)newgrounds\.com$", r"^/portal/view/", "Newgrounds"), (r"(^|\.)openprocessing\.org$", r"^/sketch/", "OpenProcessing"),
    (r"(^|\.)editor\.p5js\.org$", r"/sketches/", "p5.js 编辑器"), (r"(^|\.)jsfiddle\.net$", None, "JSFiddle"),
    (r"(^|\.)play\.unity\.com$", None, "Unity Play"), (r"(^|\.)gh-pages\.", None, "在线演示"),
]
DEMO_WORDS = re.compile(r"\b(live|demo|play|playable|try it|try online|online|sandbox|showcase|preview|studio|run in (the )?browser)\b|"
                        r"在线|试玩|演示|体验", re.I)
NOT_PLAY = re.compile(r"(shields\.io|badge|npmjs\.com|pypi\.org|youtube\.com|youtu\.be|twitter\.com|x\.com|discord|"
                      r"t\.me|reddit\.com|linkedin|patreon|ko-fi|buymeacoffee|opencollective|star-history|"
                      r"github\.com|githubusercontent|wikipedia)", re.I)
IMG_EXT = re.compile(r"\.(png|jpe?g|gif|webp|svg|mp4|webm|mov|avif)(\?|$)", re.I)
MD_LINK = re.compile(r"\[((?:[^\[\]]|\[[^\]]*\])*)\]\((https?://[^)\s]+)\)")
HTML_LINK = re.compile(r"<a[^>]+href=[\"'](https?://[^\"']+)[\"'][^>]*>(.*?)</a>", re.S | re.I)


def play_kind(url):
    """Label if the URL is a place where the work runs in the browser, else ''."""
    try:
        p = urllib.parse.urlsplit(url)
    except ValueError:
        return ""
    host = p.netloc.lower().removeprefix("www.")
    for hre, pre, label in PLAY_HOSTS:
        if re.search(hre, host) and (pre is None or re.search(pre, p.path or "/")):
            return label
    return ""


def _clean_url(u):
    return u.strip().rstrip(".,;:)>]\"'")


def play_links(raw, readme=""):
    """Every link where the work can be opened and played/used in the browser, best first: [{url, label, src}].
    Sources: the page itself, the repo's homepage, GitHub Pages, and links in the README (known play hosts, or any
    non-GitHub page whose link text says live/demo/play/在线/试玩)."""
    out, seen = [], set()

    def put(u, label, src):
        u = _clean_url(u)
        if not u or IMG_EXT.search(u):
            return
        k = _norm_url(u).rstrip("/")
        if k in seen:
            return
        seen.add(k)
        out.append({"url": u, "label": label, "src": src})

    if raw.get("source") in ("link", "hn") and play_kind(raw.get("url") or ""):
        put(raw["url"], play_kind(raw["url"]), "链接本身")
    hp = raw.get("homepage") or ""
    if hp and raw.get("source") != "link":
        if play_kind(hp):
            put(hp, play_kind(hp), "仓库主页")
    for txt, u in [(t, u) for t, u in MD_LINK.findall(readme)] + [(t, u) for u, t in HTML_LINK.findall(readme)]:
        u = _clean_url(u)
        if IMG_EXT.search(u):
            continue
        lab = play_kind(u)
        if lab:
            put(u, lab, "README")
        elif not NOT_PLAY.search(u) and DEMO_WORDS.search(re.sub(r"<[^>]+>|[*_`]", " ", txt)):
            put(u, "在线演示", "README")
    if raw.get("has_pages") and raw.get("title") and "/" in raw["title"]:
        owner, repo = raw["title"].split("/", 1)
        pages = f"https://{owner.lower()}.github.io/" + ("" if repo.lower() == f"{owner.lower()}.github.io" else f"{repo}/")
        put(pages, "GitHub Pages", "仓库开了 Pages")
    if hp and raw.get("source") != "link" and not any(_norm_url(x["url"]).rstrip("/") == _norm_url(hp).rstrip("/") for x in out) \
            and not NOT_PLAY.search(hp):
        out.append({"url": hp, "label": "项目主页", "src": "仓库主页", "home": True})
    return out[:6]


def _readme_intro(md, limit=700):
    """The README's opening prose, without badges, images, HTML, code blocks and link-only lines."""
    md = re.sub(r"```.*?```", " ", md or "", flags=re.S)
    md = re.sub(r"<!--.*?-->", " ", md, flags=re.S)
    keep = []
    for line in md.splitlines():
        s = line.strip()
        if not s or s.startswith(("<", "![", "[![", "|", "---", "===", "#")):
            continue
        s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
        s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
        s = re.sub(r"<[^>]+>|[*_`]+", "", s).strip(" #>·|-")
        if len(re.sub(r"\W", "", s)) < 12 or s.lower() in ("table of contents", "contents", "目录"):
            continue
        keep.append(s)
        if sum(len(x) for x in keep) > limit:
            break
    return " ".join(keep)[:limit]


def fetch_readme(full):
    """README of a GitHub repo as text ('' when unreachable); prefers a Chinese README the main one links to."""
    md = ""
    for name in ("README.md", "readme.md", "README.MD", "README"):
        md = _try(lambda: FETCH["text"](f"https://raw.githubusercontent.com/{full}/HEAD/{name}", 15, 300_000)) or ""
        if md:
            break
    zh = re.search(r"\(((?:\./)?README[._-]?(?:zh|cn|zh-cn|zh_cn|zh-hans|chinese)[\w.-]*\.md)\)", md, re.I)
    if zh:
        z = _try(lambda: FETCH["text"](f"https://raw.githubusercontent.com/{full}/HEAD/{zh.group(1).removeprefix('./')}",
                                       15, 300_000)) or ""
        if z:
            return md, z
    return md, ""


def _gh_full(c):
    m = GH_REPO.search(c.get("url") or "")
    if c.get("source") == "github" and m:
        return f"{m.group(1)}/{m.group(2).removesuffix('.git')}"
    if (c.get("key") or "").startswith("gh:"):
        return c["key"][3:]
    return ""


def _rule_summary(c, intro):
    """A Chinese summary from what is known for sure, used until an LLM (or the craftsman) writes a better one."""
    src = {"github": "GitHub 上的开源", "hn": "Hacker News 上分享的", "link": ""}.get(c.get("source"), "")
    kind = {"work": "作品", "method": "文章/教程", "tool": "工具"}.get(c.get("kind"), "项目")
    sub = "/".join(SUBTYPES.get(s, s) for s in c.get("subtypes") or [])
    bits = [f"{c.get('title')} 是{src}{kind}"]
    if c.get("code_native"):
        bits.append(f"方向是纯代码{sub or '内容'}")
    elif sub:
        bits.append(f"涉及{sub}")
    if c.get("web"):
        bits.append("用网页技术栈做")
    if c.get("llm"):
        bits.append("提到 " + "/".join(c["llm"]) + " 等大模型")
    s = "，".join(bits) + "。"
    sig = c.get("signals") or {}
    meta = "、".join(x for x in [sig.get("language") or "", c.get("license") if c.get("license") not in ("未知", "") else "",
                                 f"{sig['stars']} 星" if sig.get("stars") else ""] if x)
    if meta:
        s += f"（{meta}）"
    play = [p for p in c.get("play") or [] if not p.get("home")]
    if play:
        s += f"可以直接在浏览器里打开：{play[0]['label']}。"
    if intro:
        s += f"作者原话：{intro[:160]}{'…' if len(intro) > 160 else ''}"
    return s


SUMMARY_PROMPT = """下面是几个开源仓库/网页作品的资料（JSON）。为每一项写一段中文概要，60–140 字，给做游戏的人看：
它是什么、做出来的东西长什么样或能干什么、用了什么技术、怎么用（能不能直接在浏览器试玩）。只依据资料，不编造，不要营销腔，
不要照抄英文原句；专有名词（Three.js、WebGPU、Claude Code 等）保留原文。
只输出一个 JSON 对象：{"<id>": "<概要>", ...}，不要别的文字。

资料：
"""


def _claude_cli_summaries(items, timeout=180):
    """One headless Claude Code call (the user's own login, smallest model, no tools) for a batch of cards."""
    import shutil
    import subprocess
    import tempfile
    exe = os.environ.get("GAMEFORGE_CLAUDE") or shutil.which("claude") or next(
        (p for p in (Path.home() / ".local/bin/claude", Path("/opt/homebrew/bin/claude"), Path("/usr/local/bin/claude"))
         if p.exists()), None)
    if not exe:
        raise RuntimeError("找不到 claude 命令行")
    model = os.environ.get("GAMEFORGE_PROBE_MODEL", "haiku")
    with tempfile.TemporaryDirectory() as td:
        r = subprocess.run([str(exe), "-p", SUMMARY_PROMPT + json.dumps(items, ensure_ascii=False), "--output-format", "json",
                            "--model", model, "--tools", "", "--strict-mcp-config", "--no-session-persistence"],
                           cwd=td, capture_output=True, text=True, timeout=timeout)
    out = json.loads(r.stdout or "{}")
    if out.get("is_error"):
        raise RuntimeError(str(out.get("result"))[:200])
    return out.get("result") or ""


def _api_summaries(items, timeout=60):
    """Anthropic Messages API — only when ANTHROPIC_API_KEY is set (paid per token)."""
    key = os.environ["ANTHROPIC_API_KEY"]
    body = json.dumps({"model": os.environ.get("GAMEFORGE_PROBE_API_MODEL", "claude-haiku-5-5"), "max_tokens": 2000,
                       "messages": [{"role": "user", "content": SUMMARY_PROMPT + json.dumps(items, ensure_ascii=False)}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, method="POST",
                                 headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with net.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read().decode())
    return "".join(b.get("text", "") for b in d.get("content") or [])


# summarizer name → fn(items) returning the model's text (a JSON object). Tests and other providers plug in here.
SUMMARIZERS = {"claude_cli": _claude_cli_summaries, "api": _api_summaries}


def _summarizer_order():
    pref = os.environ.get("GAMEFORGE_PROBE_SUMMARIZER") or config().get("summarizer") or "auto"
    if pref in ("off", "rule"):
        return []
    if pref != "auto":
        return [pref]
    order = ["claude_cli"]
    if os.environ.get("ANTHROPIC_API_KEY"):
        order.append("api")
    return order


def llm_summaries(cards):
    """{id: 中文概要} for these cards from the first summarizer that answers; ({}, why) when none can."""
    items = [{"id": c["id"], "title": c["title"], "url": c["url"], "kind": c.get("kind_cn"), "license": c.get("license"),
              "description": (c.get("desc") or "")[:300], "readme": (c.get("readme_intro") or "")[:900],
              "play": [p["url"] for p in c.get("play") or [] if not p.get("home")][:2]} for c in cards]
    errs = []
    for name in _summarizer_order():
        fn = SUMMARIZERS.get(name)
        if not fn:
            errs.append(f"{name}：没有这个概要服务")
            continue
        try:
            text = fn(items)
            m = re.search(r"\{.*\}", text, re.S)
            got = json.loads(m.group(0)) if m else {}
            got = {str(k): str(v).strip() for k, v in got.items() if str(v).strip()}
            if got:
                return got, name, errs
            errs.append(f"{name}：没有返回概要")
        except Exception as e:
            errs.append(f"{name}：{str(e)[:120] or type(e).__name__}")
    return {}, "", errs


def _enrich_one(c, readme=None):
    """Fill play links and readme intro for one card (network: README of a GitHub repo). Returns the README used."""
    full = _gh_full(c)
    md = zh = ""
    if readme is not None:
        md = readme
    elif full:
        md, zh = fetch_readme(full)
    raw = {"source": c.get("source"), "url": c["url"], "title": full or c.get("title"), "text": c.get("desc"),
           "homepage": (c.get("signals") or {}).get("homepage") or (c.get("url") if c.get("source") == "link" else ""),
           "has_pages": c.get("has_pages")}
    found = play_links(raw, md)
    old = [p for p in c.get("play") or [] if p.get("src") == "人工"]
    c["play"] = old + [p for p in found if _norm_url(p["url"]) not in {_norm_url(o["url"]) for o in old}]
    intro = _readme_intro(zh) or _readme_intro(md)
    if intro:
        c["readme_intro"] = intro
    c["play_checked"] = _iso()
    if not c.get("summary") or c.get("summary_src") == "rule":
        c["summary"], c["summary_src"] = _rule_summary(c, c.get("readme_intro") or c.get("desc") or ""), "rule"
    if any(not p.get("home") for p in c["play"]):     # a real play link raises quality/repro like the old demo guess did
        c["has_play"] = True
    return md


ENRICH_FIELDS = ("play", "play_checked", "readme_intro", "summary", "summary_src", "has_play", "scores", "why", "total",
                 "grade")


def _merge(cards):
    """Write only the enrichment fields of these cards into a fresh read of the library, so edits made meanwhile (a status,
    a score, a new card) are kept. A summary written by hand meanwhile wins over an automatic one."""
    db = load()
    for c in cards:
        cur = db["items"].get(c["id"])
        if not cur:
            continue
        fields = {k: c[k] for k in ENRICH_FIELDS if k in c}
        if cur.get("summary_src") == "manual":
            fields.pop("summary", None), fields.pop("summary_src", None)
        manual_play = [p for p in cur.get("play") or [] if p.get("src") == "人工"]
        cur.update(fields)
        if manual_play:
            cur["play"] = manual_play + [p for p in cur.get("play") or [] if p.get("src") != "人工" and
                                         _norm_url(p["url"]) not in {_norm_url(m["url"]) for m in manual_play}]
        _rescore(cur)
    save(db)


def enrich(ids=None, llm=True, force=False, limit=24):
    """Find play links and write the Chinese summary for cards (default: those never checked, or still on the rule
    summary). Network for READMEs; one LLM call per batch of 8 when a summarizer is available. Saves after each step."""
    db = load()
    pool = [c for c in db["items"].values() if (ids and c["id"] in ids) or
            (not ids and c.get("status") != "放弃" and (force or not c.get("play_checked") or c.get("summary_src") in (None, "rule")))]
    pool.sort(key=lambda c: -c["total"])
    pool = pool[:limit]
    fresh = [c for c in pool if force or not c.get("play_checked")]
    for i, c in enumerate(fresh):
        _enrich_one(c)
        _rescore(c)
        if i % 6 == 5 or i == len(fresh) - 1:
            _merge(fresh[max(0, i - 5):i + 1])
    errs, used = [], ""
    if llm:
        todo = [c for c in pool if c.get("summary_src") in (None, "rule")]
        for i in range(0, len(todo), 8):
            got, name, e = llm_summaries(todo[i:i + 8])
            errs += e
            for c in todo[i:i + 8]:
                if got.get(c["id"]):
                    c["summary"], c["summary_src"] = got[c["id"]][:400], name
                    used = name
            if not got:
                break
            _merge(todo[i:i + 8])
    done = len(fresh) + sum(1 for c in pool if c.get("summary_src") not in (None, "rule"))
    return {"checked": [c["id"] for c in pool], "progress": done, "with_play": [c["id"] for c in pool if any(not p.get("home") for p in c.get("play") or [])],
            "summarized": [c["id"] for c in pool if c.get("summary_src") not in (None, "rule")], "summarizer": used,
            "errors": list(dict.fromkeys(errs)),
            "next": "" if not any(c.get("summary_src") == "rule" for c in pool) else
            "还有卡片只有规则拼的概要：读 readme_intro 后用 probe_update summary=… 写一段中文概要"}

# ---------------------------------------------------------------- judge

def gaps(plan=None):
    """Workshop gaps: unchecked items of the iteration plan mapped to search words, plus the fixed focus areas."""
    plan = Path(plan) if plan else PLAN
    out = []
    lines = plan.read_text().splitlines() if plan.exists() else []
    open_items = [ln for ln in lines if ln.strip().startswith("- [ ]")]
    for pat, name, words in GAP_MAP:
        hits = [ln.strip()[6:].split("·")[0].strip()[:40] for ln in open_items if re.search(pat, ln, re.I)]
        if hits:
            out.append({"gap": name, "from": hits[:3], "keywords": words})
    for name, words in FOCUS.items():
        out.append({"gap": name, "from": ["用户指定的重点"], "keywords": words, "focus": True})
    return out


def _has(text, term):
    if term.strip() != term or len(term) > 4 or not term.isascii():
        return term in text
    return re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", text) is not None


def classify(raw):
    text = f" {raw.get('title', '')} {raw.get('text', '')} {raw.get('user_note', '')} {raw.get('url', '')} " \
           f"{' '.join(raw.get('page_hints', []))} ".lower()
    subs = [s for s, terms in SUB_TERMS.items() if any(_has(text, t) for t in terms)]
    web = any(_has(text, t) for t in WEB) or (raw.get("language") or "").lower() in ("javascript", "typescript", "html",
                                                                                         "glsl", "wgsl")
    pure = any(_has(text, t) for t in PURE_CODE)
    if "model" not in subs and any(_has(text, t) for t in CODE_3D) and (web or "3d" in text):
        subs.insert(0, "model")
    nouns = ("flower", "flowers", "plant", "plants", "tree", "trees", "rock", "rocks", "creature", "building", "city")
    if "model" not in subs and "procedural" in text and any(_has(text, n) for n in nouns):
        subs.insert(0, "model")
    art = any(_has(text, t) for t in ART_CONTEXT)
    hard = [s for s in subs if s in ("model", "anim", "vfx")]
    llm = [name for name, terms in LLM.items() if any(_has(text, t) for t in terms)]
    ks = {k: sum(_has(text, t) for t in terms) for k, terms in KIND_TERMS.items()}
    if raw.get("source") == "github" and not ks["work"] > ks["tool"]:
        ks["tool"] += 1
    if any(_has(text, t) for t in ("agent skill", "claude code plugin", "skill for", "mcp server")):
        ks["tool"] += 2
    if raw.get("title", "").lower().startswith("show hn"):
        ks["work"] += 1
    host = raw.get("host", "") + raw.get("url", "")
    if any(h in host for h in ("itch.io", "codepen.io", "shadertoy.com", "github.io", "vercel.app", "netlify.app")):
        ks["work"] += 2
    if any(h in host for h in ("arxiv.org", "medium.com", "substack.com", "dev.to", "zhihu.com", "/blog", "/post",
                               "catlikecoding.com", "gdquest.com", "iquilezles.org", "thebookofshaders", "fragcoord.xyz",
                               "tutorial", "/learn")):
        ks["method"] += 2
    if "huggingface.co" in host:
        ks["tool"] += 2
    kind = max(("work", "method", "tool"), key=lambda k: (ks[k], {"work": 2, "tool": 1, "method": 0}[k]))
    # 大模型写的网页 3D 场景本身就是纯代码产物；着色器/程序化教程本身就是纯代码方法
    code_native = (bool(hard) and (web or pure)) or (bool(subs) and web and art and (pure or bool(llm))) \
        or (kind == "method" and bool(subs) and (pure or web))
    return {"kind": kind, "code_native": code_native, "subtypes": subs, "web": web, "llm": llm}


def _clamp(x):
    return max(0, min(5, round(x, 1)))


def score(raw, cls=None, gap_list=None, now=None):
    cls = cls or classify(raw)
    now = now or _now()
    text = f"{raw.get('title', '')} {raw.get('text', '')} {raw.get('user_note', '')}".lower()
    created = _parse(raw.get("created"))
    age = max(1.0, (now - created).total_seconds() / 86400) if created else None
    stars, pts = raw.get("stars", 0) or 0, raw.get("hn_points", 0) or 0
    play = raw.get("_play")
    if play is None:
        play = play_links(raw, raw.get("readme") or "")
    demo = any(not p.get("home") for p in play) or bool(play_kind(raw.get("url") or ""))
    home = bool(raw.get("homepage")) and not demo
    show = raw.get("title", "").lower().startswith("show hn") or raw.get("source") == "link"
    page_demo = show and cls["kind"] == "work" and not raw.get("open_source") and not demo
    s, why = {}, {}

    q = 1.0 + max(min(2.0, math.log10(1 + stars) * 0.7), min(2.5, math.log10(1 + pts) * 0.9)) + \
        (0.6 if demo or page_demo else 0.3 if home else 0)
    q += 0.8 if raw.get("user_pick") else 0
    s["quality"] = _clamp(q)
    why["quality"] = "，".join(x for x in [f"{stars}★" if stars else "", f"HN {pts} 分" if pts else "",
                                          "有在线演示" if demo else "作品页本身可看" if page_demo else
                                          "有项目主页" if home else "", "用户推荐" if raw.get("user_pick") else ""] if x) \
        or "只有标题和简介，需人工看"

    lic = (raw.get("license") or "").lower()
    if lic in PERMISSIVE:
        s["license"], why["license"] = 5, f"{raw['license']}：可借鉴代码"
    elif lic in WEAK_COPYLEFT:
        s["license"], why["license"] = 3.5, f"{raw['license']}：改动需开源，可借思路"
    elif lic in COPYLEFT:
        s["license"], why["license"] = 2, f"{raw['license']}：只借思路"
    elif cls["kind"] == "method" and not raw.get("open_source"):
        s["license"], why["license"] = 4, "文章/教程：学思路，不涉及搬代码"
    elif raw.get("open_source"):
        s["license"], why["license"] = 1.5, "开源但未声明许可证：默认保留所有权利，只借思路"
    else:
        s["license"], why["license"] = 1, "闭源/未知：只读公开资源"

    r = (2.0 if raw.get("open_source") else 0.8) + (1.0 if cls["web"] else 0) + (0.8 if demo or page_demo else 0.3 if home else 0)
    r += 0.7 if lic in PERMISSIVE else 0
    r += 0.5 if cls["kind"] == "method" else 0
    s["repro"] = _clamp(r)
    why["repro"] = "，".join(x for x in ["有源码" if raw.get("open_source") else "无源码",
                                        "网页技术栈" if cls["web"] else "",
                                        f"可直接试玩（{play[0]['label']}）" if demo and play and not play[0].get("home")
                                        else "可直接试玩" if demo or page_demo else ""] if x)

    gl = gap_list if gap_list is not None else gaps()
    hit = [g for g in gl if any(_has(text, w.lower()) for w in g["keywords"])]
    rel = 1.0 + min(1.6, 0.8 * len([g for g in hit if not g.get("focus")])) + 1.0 * len([g for g in hit if g.get("focus")])
    rel += 0.8 if cls["code_native"] else 0
    s["relevance"] = _clamp(rel)
    why["relevance"] = "命中：" + "、".join(g["gap"] for g in hit) if hit else "未命中当前缺口"

    if age is None:
        s["novelty"], why["novelty"] = 3, "时间未知"
    else:
        s["novelty"] = 4 if age <= 14 else 3.5 if age <= 60 else 3 if age <= 365 else 2
        why["novelty"] = f"{int(age)} 天前"
    if cls["code_native"] and set(cls["subtypes"]) & {"model", "anim"}:
        s["novelty"] = _clamp(s["novelty"] + 0.5)

    rate = stars / age if (age and stars) else 0
    h = min(3.5, math.log10(1 + rate) * 1.6) + min(3.0, math.log10(1 + pts) * 1.1) + min(0.8, (raw.get("hn_comments") or 0) / 150)
    s["heat"] = _clamp(max(0.5, h))
    why["heat"] = "，".join(x for x in [f"{rate:.1f}★/天" if rate else "", f"HN {pts} 分 {raw.get('hn_comments', 0)} 评"
                                       if pts else ""] if x) or "无公开热度信号"
    return s, why, [g["gap"] for g in hit]


def total(scores, cls, user_pick=False):
    base = sum(scores[k] * w for k, (_, w) in DIMS.items()) * 20
    bonus = CODE_NATIVE_BONUS if cls.get("code_native") else 0
    if cls.get("llm"):
        bonus +=LLM_BONUS if (cls.get("kind") == "work" or cls.get("code_native")) else LLM_BONUS // 2
    bonus += USER_PICK_BONUS if user_pick else 0
    return min(100, round(base + bonus))


def grade(t):
    return "A" if t >= 80 else "B" if t >= 62 else "C"


def _highlight(raw, cls):
    d = (raw.get("text") or "").strip()
    d = re.split(r"(?<=[.!?。！？])\s", d)[0] if d else raw.get("title", "")
    if len(d) > 100:
        d = d[:100].rsplit(" ", 1)[0] + "…"
    tags = ["纯代码" + "/".join(SUBTYPES[s] for s in cls["subtypes"] if s in SUBTYPES)] if cls["code_native"] else []
    if cls["llm"]:
        tags.append("LLM:" + "/".join(cls["llm"]))
    return (f"[{' · '.join(tags)}] " if tags else "") + d


def card(raw, gap_list=None, now=None):
    cls = classify(raw)
    raw["_play"] = play_links(raw, raw.get("readme") or "")
    s, why, hit = score(raw, cls, gap_list, now)
    c = {"key": raw["key"], "url": raw["url"], "title": raw.get("title", ""), "source": raw.get("source"),
            "kind": cls["kind"], "kind_cn": KINDS[cls["kind"]], "code_native": cls["code_native"],
            "subtypes": cls["subtypes"], "web": cls["web"], "llm": cls["llm"], "scores": s, "why": why,
            "manual": {}, "gaps": hit, "total": total(s, cls, raw.get("user_pick")),
            "highlight": _highlight(raw, cls), "desc": (raw.get("text") or "")[:400], "license": raw.get("license") or ("未声明" if raw.get("open_source") else "未知"),
            "signals": {k: raw[k] for k in ("stars", "forks", "hn_points", "hn_comments", "hn_id", "language", "created",
                                             "pushed", "homepage") if raw.get(k)},
            "note": raw.get("user_note", ""), "user_pick": bool(raw.get("user_pick"))}
    c["play"], c["has_pages"] = raw["_play"], bool(raw.get("has_pages"))
    if raw.get("readme") is not None or raw.get("source") != "github":
        c["play_checked"] = _iso()
    intro = _readme_intro(raw.get("readme_zh") or "") or _readme_intro(raw.get("readme") or "")
    if intro:
        c["readme_intro"] = intro
    c["summary"], c["summary_src"] = _rule_summary(c, intro or c["desc"]), "rule"
    return c


def _rescore(c):
    s = dict(c["scores"])
    s.update(c.get("manual") or {})
    c["total"] = total(s, c, c.get("user_pick"))
    c["grade"] = grade(c["total"])
    return c


# ---------------------------------------------------------------- library ops

def _find(db, ref):
    ref = str(ref).strip()
    if ref in db["items"]:
        return ref
    for pid, c in db["items"].items():
        if ref.lower() in (c["key"], c["url"].lower()) or (ref.lower().startswith("http") and
                                                           _norm_url(ref) == _norm_url(c["url"])):
            return pid
    raise ValueError(f"探针库里没有 {ref}")


def upsert(db, c, when=None):
    """Add a card or refresh an existing one's signals and scores (keeps status, manual scores, notes). Returns id."""
    when = when or _iso()
    for pid, old in db["items"].items():
        if old["key"] == c["key"] or _norm_url(old["url"]) == _norm_url(c["url"]):
            keep = {k: old.get(k) for k in ("id", "status", "manual", "found", "history", "case", "highlight_manual")}
            notes = [x for x in [old.get("note"), c.get("note")] if x]
            pick_ = old.get("user_pick") or c.get("user_pick")
            hl = old.get("highlight") if old.get("highlight_manual") else None
            better = {k: old.get(k) for k in ("summary", "summary_src")} if old.get("summary_src") not in (None, "rule") else {}
            manual_play = [p for p in old.get("play") or [] if p.get("src") == "人工"]
            if not c.get("play_checked") and old.get("play_checked"):   # a rescan without README keeps what was found
                c.update({k: old.get(k) for k in ("play", "play_checked", "readme_intro") if old.get(k) is not None})
                if not better:
                    c["summary"] = _rule_summary(c, c.get("readme_intro") or c.get("desc") or "")
            old.update(c)
            old.update(better)
            if manual_play:
                old["play"] = manual_play + [p for p in old.get("play") or [] if p.get("src") != "人工"]
            old.update({k: v for k, v in keep.items() if v is not None})
            old["note"] = "；".join(dict.fromkeys(notes))
            old["user_pick"] = bool(pick_)
            if hl:
                old["highlight"] = hl
            old["seen"] = when
            _rescore(old)
            return pid
    pid = f"P{db['next']:03d}"
    db["next"] += 1
    c.update({"id": pid, "status": "待看", "found": when, "seen": when, "history": [[when, "入库"]]})
    db["items"][pid] = _rescore(c)
    return pid


def scan(queries=None, sources=None, days=30, limit=8, gap_list=None):
    cfg = config()
    sources = sources or cfg["sources"]
    gl = gap_list if gap_list is not None else gaps()
    qs = {}
    for src in sources:
        base = list((queries or {}).get(src) if isinstance(queries, dict) else (queries or []))
        if not base:
            base = list(cfg["queries"].get(src) or DEFAULT_QUERIES.get(src, []))
            base += [w for g in gl if not g.get("focus") for w in g["keywords"][:1]][:4]
        qs[src] = list(dict.fromkeys(base))
    db, found, errors = load(), [], []
    cert_failed = False
    for src, ql in qs.items():
        fn = {"github": github_search, "hn": hn_search}.get(src)
        if not fn:
            errors.append(f"未知信源 {src}")
            continue
        if cert_failed:
            break                   # no root certificates: every https source fails the same way
        for q in ql:
            try:
                raws = fn(q, days=days, limit=limit)
            except Exception as e:
                if net.is_cert_error(e):
                    errors.append(f"{src}：{net.explain(e)}")
                    cert_failed = True
                    break
                errors.append(f"{src}「{q}」：{net.explain(e)}")
                if src == "github" and "403" in str(e):
                    break           # rate limit: stop this source, keep the rest
                continue
            for raw in raws:
                m = GH_REPO.search(raw["url"]) if src == "hn" else None
                if m:   # an HN story about a repo: merge into the repo's card
                    raw["key"] = f"gh:{m.group(1).lower()}/{m.group(2).lower().removesuffix('.git')}"
                if src == "github" and not _checked(db, raw["key"]):   # README → play links + intro, once per repo
                    raw["readme"], raw["readme_zh"] = fetch_readme(raw["title"])
                found.append(upsert(db, card(raw, gl)))
            if src == "github" and not os.environ.get("GITHUB_TOKEN"):
                time.sleep(float(os.environ.get("GAMEFORGE_PROBE_SLEEP", "6")))   # 10 searches/min unauthenticated
    save(db)
    uniq = list(dict.fromkeys(found))
    top = sorted((db["items"][i] for i in uniq), key=lambda c: -c["total"])
    return {"queries": qs, "found": len(uniq), "errors": errors,
            "top": [_brief_row(c) for c in top[:15]], "db": str(_db_path())}


def _checked(db, key):
    return any(c["key"] == key and c.get("play_checked") for c in db["items"].values())


def _brief_row(c):
    return {"id": c["id"], "total": c["total"], "grade": c["grade"], "kind": c["kind_cn"],
            "code_native": c["code_native"], "title": c["title"], "url": c["url"], "highlight": c["highlight"],
            "summary": c.get("summary", ""), "play": [p["url"] for p in c.get("play") or [] if not p.get("home")][:2],
            "status": c["status"]}


def add(ref, note="", gap_list=None):
    db = load()
    if re.match(r"https?://", ref.strip()):
        pid = upsert(db, card(resolve_link(ref, note), gap_list))
        save(db)
        return db["items"][pid]
    res = scan(queries=[ref], days=365, limit=6, gap_list=gap_list)   # a keyword: one-off search on every source
    return {"keyword": ref, **res}


def update(ref, status=None, scores=None, highlight=None, kind=None, note=None, code_native=None, summary=None,
           play_url=None):
    db = load()
    pid = _find(db, ref)
    c = db["items"][pid]
    log = []
    if status:
        if status not in STATUSES:
            raise ValueError(f"status 只能是 {STATUSES}")
        c["status"] = status
        log.append(f"状态→{status}")
    for k, v in (scores or {}).items():
        if k not in DIMS:
            raise ValueError(f"评分维度只能是 {list(DIMS)}")
        c.setdefault("manual", {})[k] = _clamp(float(v))
        log.append(f"人工{DIMS[k][0]}={v}")
    if highlight:
        c["highlight"], c["highlight_manual"] = highlight, True
        log.append("改亮点")
    if kind:
        if kind not in KINDS:
            raise ValueError(f"kind 只能是 {list(KINDS)}")
        c["kind"], c["kind_cn"] = kind, KINDS[kind]
        log.append(f"类别→{KINDS[kind]}")
    if code_native is not None:
        c["code_native"] = bool(code_native)
        log.append(f"纯代码={bool(code_native)}")
    if summary:
        c["summary"], c["summary_src"] = summary.strip(), "manual"
        log.append("写概要")
    if play_url:
        u = play_url.strip()
        if not re.match(r"https?://", u):
            raise ValueError("试玩链接要以 http:// 或 https:// 开头")
        c["play"] = [{"url": u, "label": play_kind(u) or "试玩", "src": "人工"}] + \
            [p for p in c.get("play") or [] if _norm_url(p["url"]) != _norm_url(u)]
        log.append("加试玩链接")
    if note:
        c["note"] = "；".join(x for x in [c.get("note"), note] if x)
    c.setdefault("history", []).append([_iso(), "，".join(log) or "备注"])
    _rescore(c)
    save(db)
    return c


def list_(status=None, kind=None, gap=None, min_total=0, code_native=None, limit=30):
    db = load()
    out = []
    for c in db["items"].values():
        if status and c["status"] != status:
            continue
        if kind and c["kind"] != kind:
            continue
        if gap and not any(gap in g for g in c.get("gaps", [])):
            continue
        if code_native is not None and c["code_native"] != bool(code_native):
            continue
        if c["total"] < min_total:
            continue
        out.append(c)
    out.sort(key=lambda c: -c["total"])
    return out[:limit]


# ---------------------------------------------------------------- weekly brief

def _line(c):
    sig = c.get("signals", {})
    bits = [f"{sig['stars']}★" if sig.get("stars") else "", f"HN {sig['hn_points']}" if sig.get("hn_points") else "",
            c["license"]]
    tag = c["kind_cn"] + (" · " + "/".join(SUBTYPES.get(s, s) for s in c["subtypes"]) if c["subtypes"] else "")
    play = next((p for p in c.get("play") or [] if not p.get("home")), None)
    return (f"- [ ] **{c['id']}** {c['grade']} {c['total']} · [{c['title']}]({c['url']}) · {tag}"
            + (f" · [▶ 试玩（{play['label']}）]({play['url']})" if play else "") + "\n"
            f"  {c.get('summary') or c['highlight']}（{' · '.join(b for b in bits if b)}）")


def brief(days=7, top=15, out=None):
    db = load()
    since = _now() - dt.timedelta(days=days)
    pool = [c for c in db["items"].values() if c["status"] == "待看" and (_parse(c.get("seen")) or since) >= since]
    pool.sort(key=lambda c: -c["total"])
    pool = [c for c in pool if c["grade"] != "C"][:top] or pool[:min(top, 5)]
    groups = [("纯代码建模 / 动画 / 特效（高优先）", [c for c in pool if c["code_native"]])]
    rest = [c for c in pool if not c["code_native"]]
    for k, name in KINDS.items():
        groups.append((name, [c for c in rest if c["kind"] == k]))
    week = _now().strftime("%G-W%V")
    md = [f"# AIGC 探针周报 {week}", "",
          f"近 {days} 天新发现或更新、状态为「待看」的 {len(pool)} 条（共 {len(db['items'])} 条在库）。"
          "勾选 `[x]` 想深挖的，然后对工匠说「按周报深挖」（probe_pick）。", ""]
    for name, cs in groups:
        if cs:
            md += [f"## {name}", ""] + [_line(c) for c in cs] + [""]
    if not pool:
        md.append("本周没有新的值得看的条目。")
    text = "\n".join(md)
    p = Path(out) if out else _db_path().parent / "briefs" / f"{week}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return {"path": str(p), "count": len(pool), "markdown": text}


def pick(ids=None, brief_path=None):
    """Mark the ticked items (ids, or every `- [x] **Pnnn**` line of a brief) as 待深挖."""
    ids = list(ids or [])
    if brief_path:
        ids += re.findall(r"^- \[[xX]\] \*\*(P\d+)\*\*", Path(brief_path).read_text(), re.M)
    done = []
    for i in dict.fromkeys(ids):
        update(i, status="待深挖")
        done.append(i)
    return {"picked": done}


def briefs(limit=8):
    """Weekly briefs, newest first: name, path, text and the card ids each one lists (with ticked state)."""
    d = _db_path().parent / "briefs"
    out = []
    for f in sorted(d.glob("*.md"), reverse=True)[:limit] if d.is_dir() else []:
        text = f.read_text()
        ids = [{"id": m.group(2), "ticked": m.group(1).lower() == "x"}
               for m in re.finditer(r"^- \[([ xX])\] \*\*(P\d+)\*\*", text, re.M)]
        out.append({"name": f.stem, "path": str(f), "text": text, "items": ids})
    return out


def overview():
    """Everything the studio's 探针 page needs in one read."""
    db = load()
    cards = sorted(db["items"].values(), key=lambda c: -c["total"])
    count = {s: 0 for s in STATUSES}
    for c in cards:
        count[c["status"]] = count.get(c["status"], 0) + 1
    return {"items": cards, "statuses": STATUSES, "kinds": KINDS, "subtypes": SUBTYPES, "dims": {k: v[0] for k, v in DIMS.items()},
            "count": count, "code_native": sum(1 for c in cards if c["code_native"]), "briefs": briefs(),
            "gaps": [g["gap"] for g in gaps()], "db": str(_db_path())}


# ---------------------------------------------------------------- convert → case study

def _license_verdict(c):
    lic = (c.get("license") or "").lower()
    if lic in PERMISSIVE:
        return "✅ 可学习，可借鉴代码（保留署名）"
    if lic in WEAK_COPYLEFT or lic in COPYLEFT:
        return f"⚠️ {c['license']}：只借思路，不搬代码"
    return "🔒 未声明或闭源：只读公开资源，复现自己写代码、自己做资源"


def convert(ref, hook=""):
    db = load()
    pid = _find(db, ref)
    c = db["items"][pid]
    slug = re.sub(r"[^a-z0-9]+", "-", (c["title"].split("/")[-1] or pid).lower()).strip("-")[:40] or pid.lower()
    cid = f"{pid.lower()}-{slug}"
    d = Path(os.environ.get("GAMEFORGE_CASES_DIR") or CASES) / cid
    d.mkdir(parents=True, exist_ok=True)
    meta = {"id": cid, "probe": pid, "url": c["url"], "title": c["title"], "date": _now().strftime("%Y-%m-%d"),
            "license": c["license"], "license_verdict": _license_verdict(c), "hook": hook or c["highlight"],
            "kind": c["kind"], "code_native": c["code_native"], "subtypes": c["subtypes"], "status": "拆解中"}
    (d / "case.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    rep = d / "REPORT.md"
    if not rep.exists():
        rep.write_text(f"""# 拆解：{c['title']}

- 链接：{c['url']}（访问 {meta['date']}）
- 许可证：{c['license']} · {meta['license_verdict']}
- 心动点：{meta['hook']}
- 探针卡片：{pid}，{c['grade']} {c['total']} 分，{c['kind_cn']}{' · 纯代码' if c['code_native'] else ''}

## 1. 好在哪里 → 对应手法

| 心动点 | 手法 | 证据位置 | 难度 |
|---|---|---|---|
|  |  |  |  |

## 2. 技术管线

## 3. 证据与推断

## 4. 手法清单（TECHNIQUES）

## 5. 最小复现原型（每个手法一个开关，附消融对照图）

## 6. 卡点 → 学习清单 → 图纸
""")
    c["status"], c["case"] = "拆解中", str(d)
    c.setdefault("history", []).append([_iso(), f"转案例研究 {cid}"])
    save(db)
    return {"case": str(d), "case_json": meta, "report": str(rep),
            "next": ["按 case-studies/METHOD.md 六步走：跑起来截图 → 侦察技术栈 → 写 REPORT.md → TECHNIQUES.md → "
                     "可开关的最小原型 + 消融对照图 → 卡点进学习清单、通用部分 blueprint_save",
                     "拆完 probe_update status=已拆解；沉淀成图纸/技能/工具包后 status=已转化"]}


# ---------------------------------------------------------------- MCP tools

@tool("probe_gaps", "AIGC probe: list the workshop's current gaps (unchecked items of docs/ITERATION_PLAN.md mapped to "
      "search words) plus the fixed focus areas (code-native 3D/animation/VFX, LLM-made web work, game agents). "
      "Scans search for these.", {})
def t_gaps(args):
    return {"gaps": gaps()}


@tool("probe_add", "AIGC probe: the user dropped a link (GitHub repo, Hacker News item, any web page) or a keyword. A "
      "link becomes a scored card in the probe library (kind work/method/tool, code-native flag, LLM models, six "
      "scores, 0–100 total); a keyword runs a one-off search on GitHub + Hacker News. Pass the user's words as note.",
      {"ref": {"type": "string", "description": "URL or keyword"},
       "note": {"type": "string", "description": "what the user said about it / why it caught their eye"}}, ["ref"])
def t_add(args):
    return add(args["ref"], args.get("note", ""))


@tool("probe_scan", "AIGC probe: search GitHub (new repos by stars) and Hacker News (stories by points) for the last "
      "`days`, using queries from probe_gaps unless given; score every hit and keep it in the probe library. "
      "Returns the top cards. Unauthenticated GitHub search is slow (6 s between queries); set GITHUB_TOKEN to speed up.",
      {"queries": {"description": "list of queries for every source, or {github:[...], hn:[...]}",
                   "anyOf": [{"type": "array", "items": {"type": "string"}}, {"type": "object"}]},
       "sources": {"type": "array", "items": {"type": "string", "enum": ["github", "hn"]}},
       "days": {"type": "integer", "default": 30}, "limit": {"type": "integer", "default": 8}})
def t_scan(args):
    return scan(args.get("queries"), args.get("sources"), int(args.get("days", 30)), int(args.get("limit", 8)))


@tool("probe_list", "AIGC probe: list cards in the probe library, best first; filter by status (待看/待深挖/拆解中/已拆解/"
      "已转化/放弃), kind (work/method/tool), gap name, code_native, min_total.",
      {"status": {"type": "string"}, "kind": {"type": "string", "enum": list(KINDS)}, "gap": {"type": "string"},
       "code_native": {"type": "boolean"}, "min_total": {"type": "integer", "default": 0},
       "limit": {"type": "integer", "default": 30}})
def t_list(args):
    cs = list_(args.get("status"), args.get("kind"), args.get("gap"), int(args.get("min_total", 0)),
               args.get("code_native"), int(args.get("limit", 30)))
    return {"count": len(cs), "cards": cs}


@tool("probe_update", "AIGC probe: correct a card after reading it — status, any of the six scores (quality, repro, "
      "license, relevance, novelty, heat; 0–5, marked 人工), a Chinese one-line highlight, a Chinese summary paragraph "
      "(60–140 字: what it is, what it makes, tech, whether it plays in the browser — from the README, not a copied "
      "English sentence), a play_url where it runs in the browser, kind, code_native, note.",
      {"id": {"type": "string", "description": "card id like P007, or its URL"},
       "status": {"type": "string", "enum": STATUSES}, "scores": {"type": "object"},
       "highlight": {"type": "string"}, "summary": {"type": "string"}, "play_url": {"type": "string"},
       "kind": {"type": "string", "enum": list(KINDS)},
       "code_native": {"type": "boolean"}, "note": {"type": "string"}}, ["id"])
def t_update(args):
    return update(args["id"], args.get("status"), args.get("scores"), args.get("highlight"), args.get("kind"),
                  args.get("note"), args.get("code_native"), args.get("summary"), args.get("play_url"))


@tool("probe_enrich", "AIGC probe: for cards never checked (or the given ids), read the GitHub README, find every place the "
      "work can be played in the browser (GitHub Pages, itch.io, CodePen, Vercel/Netlify, Hugging Face Spaces, links "
      "labelled demo/live/在线/试玩) and write a Chinese summary paragraph with the local Claude Code login (smallest "
      "model) or ANTHROPIC_API_KEY; without either the summary stays rule-made and you write it with probe_update summary=.",
      {"ids": {"type": "array", "items": {"type": "string"}}, "llm": {"type": "boolean", "default": True},
       "force": {"type": "boolean", "default": False}})
def t_enrich(args):
    return enrich(args.get("ids"), bool(args.get("llm", True)), bool(args.get("force", False)))


@tool("probe_brief", "AIGC probe: write the weekly 值得看 brief (library/probe/briefs/<year-Wweek>.md): 待看 cards of the "
      "last `days`, code-native first, then works, methods, tools, each with a checkbox. The user ticks what to dig into.",
      {"days": {"type": "integer", "default": 7}, "top": {"type": "integer", "default": 15}})
def t_brief(args):
    return brief(int(args.get("days", 7)), int(args.get("top", 15)))


@tool("probe_weekly", "AIGC probe: the weekly run in one call — probe_scan for the last 7 days, then probe_brief.",
      {"limit": {"type": "integer", "default": 8}})
def t_weekly(args):
    s = scan(days=7, limit=int(args.get("limit", 8)))
    b = brief(7)
    return {"scan": {k: s[k] for k in ("found", "errors")}, **b}


@tool("probe_pick", "AIGC probe: mark cards the user chose as 待深挖 — by ids, or every ticked [x] line of a brief file.",
      {"ids": {"type": "array", "items": {"type": "string"}}, "brief": {"type": "string", "description": "brief path"}})
def t_pick(args):
    return pick(args.get("ids"), args.get("brief"))


@tool("probe_convert", "AIGC probe: hand a card to the case-study flow — creates library/cases/<id>/ with case.json "
      "(link, license verdict, hook) and a REPORT.md skeleton following case-studies/METHOD.md; status → 拆解中.",
      {"id": {"type": "string"}, "hook": {"type": "string", "description": "the one thing that caught the eye"}}, ["id"])
def t_convert(args):
    return convert(args["id"], args.get("hook", ""))
