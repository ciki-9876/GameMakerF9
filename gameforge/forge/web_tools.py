"""Web platform: games that run straight in the browser (plain Canvas + ES modules, no build step, no npm).

projects/<p>/project.json "platform": "web" makes project_build assemble projects/<p>/web/ instead of a Godot project:
  templates/web_forge/            shared core (engine loop, input, data/strings, sprites, audio, UI, dialogue, title,
                                  settings, Node test runner)
  templates/genres/<g>/web/       the genre's game/ and tests/ (platformer, custom)
  projects/<p>/code/              the project's own files, laid last (same paths as in web/, e.g. code/game/boot.js)
  assets/ and data/               rendered assets (sheets + anim tables converted from SpriteFrames) and design data

Checks: web_test runs tests/test_*.mjs and tests/bot_*.mjs in Node (game logic is pure, so bots play at full speed);
web_run loads the page in a headless browser (Edge/Chrome) with ?check=S and reads back script errors; web_screenshot
renders ?shot=S frames. web_export zips the folder as a static site you can upload anywhere.
"""
import json
import os
import re
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import zipfile
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .core import ROOT, WORKSHOP
from .tools import tool, PROJ

WEB_TEMPLATE = ROOT / "templates" / "web_forge"
GENRES = ROOT / "templates" / "genres"
WEB_GENRES = ("platformer", "custom", "towerdef", "cards")
BROWSERS = [os.environ.get("GAMEFORGE_BROWSER", ""),
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            "/opt/pw-browsers/chromium", "/usr/bin/chromium", "/usr/bin/google-chrome"]


def proj_dir(project):
    return WORKSHOP / "projects" / project


def web_dir(project):
    return proj_dir(project) / "web"


def node_bin():
    return shutil.which("node") or next((p for p in ("/opt/homebrew/bin/node", "/usr/local/bin/node") if Path(p).exists()), None)


def browser_bin():
    return next((b for b in BROWSERS if b and Path(b).exists()), None)


def parse_spriteframes(text):
    """Godot SpriteFrames .tres → {anim: {frames: [[x, y, w, h]], fps, loop}}."""
    regions = {m.group(1): [int(float(v)) for v in m.group(2).split(",")]
               for m in re.finditer(r'\[sub_resource type="AtlasTexture" id="([^"]+)"\][^\[]*?region = Rect2\(([^)]*)\)', text, re.S)}
    anims = {}
    body = text.split("animations = [", 1)[-1]
    for m in re.finditer(r'\{"frames": \[(.*?)\], "loop": (true|false), "name": &"([^"]+)", "speed": ([0-9.]+)\}', body, re.S):
        ids = re.findall(r'SubResource\("([^"]+)"\)', m.group(1))
        anims[m.group(3)] = {"frames": [regions[i] for i in ids if i in regions], "loop": m.group(2) == "true", "fps": float(m.group(4))}
    return anims


def _copy_assets(project, dst):
    """Sheets + anim tables for every sprite folder, every other PNG (kits, UI), every sound. Returns the index."""
    src = proj_dir(project) / "assets"
    out = dst / "assets"
    idx = {"sprites": [], "images": []}
    n = 0
    skip = re.compile(r"(_4x|_8x|_3x|_board|_mockup|_sample|_roll|_preview)\.png$")
    if not src.is_dir():
        return idx, 0
    for d in sorted(p for p in src.iterdir() if p.is_dir()):
        tres = d / f"{d.name}.tres"
        meta = {}
        if (d / f"{d.name}.json").exists():
            try:
                meta = json.loads((d / f"{d.name}.json").read_text())
            except ValueError:
                meta = {}
        if tres.exists() and (d / f"{d.name}.png").exists():
            anims = parse_spriteframes(tres.read_text())
            entry = {"name": d.name, "anims": anims}
            if isinstance(meta, dict) and meta.get("origin"):
                entry["origin"] = meta["origin"]
            idx["sprites"].append(entry)
        for f in sorted(d.iterdir()):
            if f.suffix == ".wav" or (f.suffix == ".png" and not skip.search(f.name)) or f.name in ("sfx.json", "music.json"):
                t = out / d.name / f.name
                t.parent.mkdir(parents=True, exist_ok=True)
                if not t.exists() or t.stat().st_mtime < f.stat().st_mtime:
                    shutil.copy2(f, t)
                    n += 1
                if f.suffix == ".png" and not (tres.exists() and f.name == f"{d.name}.png"):
                    idx["images"].append(f"{d.name}/{f.name}")
    (out / "index.json").write_text(json.dumps(idx, ensure_ascii=False))
    return idx, n


def _copy_data(project, dst, m):
    """Design data (staged in godot/data by design_export / platformer_levels), kit metadata and the manifest."""
    src = proj_dir(project) / "godot" / "data"
    out = dst / "data"
    out.mkdir(parents=True, exist_ok=True)
    files = []
    if src.is_dir():
        for f in sorted(src.rglob("*.json")):
            rel = f.relative_to(src)
            if rel.name == "project.json":
                continue
            t = out / rel
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, t)
            files.append(str(rel))
    kits = {m.get("side_kit"), m.get("env_kit")} - {None}
    for k in kits:
        for meta in (proj_dir(project) / "assets" / k).glob("*kit.json"):
            t = out / "kit" / f"{k}.json"
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(meta, t)
            files.append(f"kit/{k}.json")
    keys = ("name", "title", "title_en", "genre", "style", "ui_kit", "side_kit", "env_kit", "music", "brief", "platform",
            "render", "style3d", "camera")
    (out / "project.json").write_text(json.dumps({k: m[k] for k in keys if k in m}, ensure_ascii=False, indent=2))
    files.append("project.json")
    (out / "index.json").write_text(json.dumps({"files": sorted(set(files))}, ensure_ascii=False))
    return files


@tool("web_new", "Create (or update) the browser version of a project in projects/<p>/web/: the gameforge web core "
      "(plain Canvas + ES modules, 320×180 pixel canvas, fixed 60 Hz loop, input actions, data/strings via Data/tr, "
      "Sprite/Fx from the rendered assets, Audio, nine-slice UI, menus, dialogue box, title/settings/pause screens, Node "
      "test runner) + the genre's web pack (platformer, custom) + the project's own code/ folder laid last (same paths "
      "as web/, e.g. code/game/boot.js, code/tests/test_x.mjs), then the assets (sheets and anim tables) and design data. "
      "Nothing in web/ needs editing by hand; it is rebuilt from these sources.",
      {"project": PROJ})
def web_new(args):
    from .godot_tools import manifest
    project = args["project"]
    m = manifest(project)
    genre = m.get("genre", "platformer")
    from . import web3d
    if m.get("render") == "web3d" and genre not in web3d.WEB3D_GENRES:
        raise ValueError(f"genre {genre} has no 3D pack (web3d genres: {', '.join(web3d.WEB3D_GENRES)})")
    if m.get("render") != "web3d" and genre not in WEB_GENRES:
        raise ValueError(f"genre {genre} has no web pack yet (web genres: {', '.join(WEB_GENRES)})")
    dst = web_dir(project)
    dst.mkdir(parents=True, exist_ok=True)
    n = {"core": 0, "genre": 0, "own": 0}

    def lay(src, key):
        if not src.is_dir():
            return
        for f in sorted(src.rglob("*")):
            if f.is_file() and not f.name.startswith("."):
                t = dst / f.relative_to(src)
                t.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, t)
                n[key] += 1
    if m.get("render") == "web3d":
        info3d = web3d.assemble(project, m, lay, dst)
    else:
        info3d = None
        lay(WEB_TEMPLATE, "core")
        lay(GENRES / genre / "web", "genre")
        lay(proj_dir(project) / "code", "own")
    idx, n_assets = _copy_assets(project, dst)
    files = _copy_data(project, dst, m)
    html = dst / "index.html"
    title = m.get("title") or project
    html.write_text(re.sub(r"<title>[^<]*</title>", f"<title>{title}</title>", html.read_text()))
    has_boot = (dst / "game" / "boot.js").exists()
    if info3d:
        ok3d = has_boot and (dst / "core" / "engine3d.js").exists()
        return {"web": str(dst), "genre": genre, "render": "web3d", **info3d, "files": n, "data_files": len(files),
                "url": f"/play/{project}/", "check": {"passed": ok3d, "items": [
                    {"check": "game/boot.js present", "ok": has_boot},
                    {"check": "three.js vendored (plays offline)", "ok": info3d["offline"], "detail": info3d.get("offline_note", "")}]}}
    return {"web": str(dst), "genre": genre, "files": n, "sprites": len(idx["sprites"]), "images": len(idx["images"]),
            "assets_copied": n_assets, "data_files": len(files), "url": f"/play/{project}/",
            "check": {"passed": has_boot, "items": [{"check": "game/boot.js present", "ok": has_boot}]}}


# ---------------------------------------------------------------- serving + headless browser

class _Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


_Quiet.extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".mjs": "text/javascript",
                         ".woff2": "font/woff2", ".json": "application/json", ".wav": "audio/wav",
                         ".glb": "model/gltf-binary"}


class _Hold(_Quiet):
    """3D pages hold their load event open with an <img src="__hold"> until they GET __done: headless Chrome dumps the
    DOM / takes the screenshot after the load event, and GPU work (shader compiles, WebGPU init) is async, so virtual
    time alone would fire too early."""
    def do_GET(self):
        if self.path.startswith("/__done"):
            self.server.done.set()
            return self._tiny()
        if self.path.startswith("/__hold"):
            self.server.done.wait(timeout=self.server.hold_s)
            return self._tiny()
        return super().do_GET()

    def _tiny(self):
        gif = b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"
        self.send_response(200)
        self.send_header("Content-Type", "image/gif")
        self.send_header("Content-Length", str(len(gif)))
        self.end_headers()
        self.wfile.write(gif)


@contextmanager
def serve(directory, hold_s=240):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(_Hold, directory=str(directory)))
    srv.done, srv.hold_s = threading.Event(), hold_s
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        yield f"http://127.0.0.1:{srv.server_address[1]}/"
    finally:
        srv.shutdown()
        srv.server_close()


def is3d(project):
    from .godot_tools import manifest
    return manifest(project).get("render") == "web3d"


def headless(url, screenshot=None, size=(640, 360), budget_ms=8000, timeout=60, gl=False):
    """Load url in a headless Chromium-family browser; returns the final DOM (and writes a screenshot).
    gl=True renders WebGL with the software rasterizer (SwiftShader) instead of disabling the GPU (3D builds)."""
    b = browser_bin()
    if not b:
        raise RuntimeError("no Chromium-family browser found (set GAMEFORGE_BROWSER to its binary)")
    with tempfile.TemporaryDirectory(prefix="gf_browser_") as prof:
        gpu = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] if gl else ["--disable-gpu"]
        cmd = [b, "--headless=new", *gpu, "--no-first-run", "--no-default-browser-check", "--mute-audio",
               "--hide-scrollbars", f"--user-data-dir={prof}", f"--window-size={size[0]},{size[1]}",
               f"--virtual-time-budget={budget_ms}", "--autoplay-policy=no-user-gesture-required"]
        cmd += [f"--screenshot={screenshot}"] if screenshot else ["--dump-dom"]
        r = subprocess.run(cmd + [url], capture_output=True, text=True, timeout=timeout)
    return r.stdout or ""


def _title(dom):
    m = re.search(r"<title>(.*?)</title>", dom, re.S)
    import html
    return html.unescape(m.group(1)) if m else ""


@tool("web_run", "Load the web build in a headless browser, run `seconds` of game time instantly (?check=S, plus "
      "?bot=1 so the game is actually played) and report script/runtime errors. Run web_new first.",
      {"project": PROJ, "seconds": {"type": "number", "default": 8}, "query": {"type": "string", "default": "bot=1",
                                                                              "description": "extra URL query, e.g. level=1&bot=1"}})
def web_run(args):
    project = args["project"]
    d = web_dir(project)
    if not (d / "index.html").exists():
        raise ValueError("no web build: run web_new (or project_build) first")
    t0 = time.time()
    q = f"check={args.get('seconds', 8)}&" + (args.get("query") or "bot=1")
    gl = is3d(project)
    if gl:
        q += "&gl=1"
    with serve(d) as base:
        dom = headless(base + "index.html?" + q, gl=gl, budget_ms=2000 if gl else 8000, timeout=240 if gl else 60)
    title = _title(dom)
    if title.startswith("CHECK:"):
        res = json.loads(title[6:])
    else:
        res = {"ok": False, "errors": [f"the page never finished booting (title: {title[:80] or 'empty'})"], "frames": 0}
    return {"run": {"error_count": len(res.get("errors", [])) + (0 if res.get("ok") or res.get("errors") else 1),
                    "errors": res.get("errors", [])[:20], "frames": res.get("frames"), "scene": res.get("scene"),
                    "seconds": round(time.time() - t0, 1)}}


@tool("web_test", "Run the web game's tests headless in Node: tests/test_*.mjs (exported test_* functions get t.ok / "
      "t.eq) and tests/bot_*.mjs (export async run() → report with ok/won). The game logic runs without a browser.",
      {"project": PROJ, "filter": {"type": "string", "default": ""}})
def web_test(args):
    project = args["project"]
    d = web_dir(project)
    node = node_bin()
    if not node:
        raise RuntimeError("node not found")
    t0 = time.time()
    r = subprocess.run([node, "tests/run.mjs", args.get("filter", "")], cwd=d, capture_output=True, text=True, timeout=300)
    try:
        res = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        res = {"unit": [{"name": "runner", "ok": False, "msg": (r.stderr or r.stdout)[-800:]}], "bots": []}
    unit, bots = res.get("unit", []), res.get("bots", [])
    ok = all(u["ok"] for u in unit) and all(b.get("ok") for b in bots) and bool(unit or bots)
    return {"results": res, "seconds": round(time.time() - t0, 1),
            "check": {"passed": ok, "items": [{"check": u["name"], "ok": u["ok"], "detail": u.get("msg", "")} for u in unit]
                      + [{"check": "bot " + b["name"], "ok": bool(b.get("ok")), "detail": "; ".join(b.get("events", [])[:3])} for b in bots]}}


@tool("web_screenshot", "Screenshots of the web game from a headless browser: for each time in `at` (seconds of game "
      "time) renders ?shot=T plus `query` (default bot=1: the playtest bot plays; level=N picks a level). Writes "
      "review/shots/web_*.png (640×360, 2× pixels) and returns the paths.",
      {"project": PROJ, "at": {"type": "array", "items": {"type": "number"}, "default": [0, 4, 9]},
       "query": {"type": "string", "default": "bot=1"}, "name": {"type": "string", "default": "web"}})
def web_screenshot(args):
    project = args["project"]
    d = web_dir(project)
    out = proj_dir(project) / "review" / "shots"
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    gl = is3d(project)
    size = (1280, 720) if gl else (640, 360)
    with serve(d) as base:
        for t in args.get("at") or [0, 4, 9]:
            p = out / f"{args.get('name', 'web')}_{str(t).replace('.', '_')}.png"
            headless(f"{base}index.html?shot={t}&{args.get('query', 'bot=1')}" + ("&gl=1" if gl else ""), screenshot=str(p),
                     size=size, gl=gl, budget_ms=2000 if gl else 8000, timeout=240 if gl else 60)
            if p.exists():
                paths.append(str(p))
    return {"shots": paths, "check": {"passed": bool(paths), "items": [{"check": "screenshots written", "ok": bool(paths)}]}}


@tool("web_export", "Package the web build as a static site: projects/<p>/export/<p>_web.zip (index.html at the top; upload to any "
      "static host such as itch.io, GitHub Pages or Netlify). Tests and the Node runner are left out.",
      {"project": PROJ})
def web_export(args):
    project = args["project"]
    d = web_dir(project)
    if not (d / "index.html").exists():
        raise ValueError("no web build: run web_new first")
    out = WORKSHOP / "projects" / project / "export"
    out.mkdir(parents=True, exist_ok=True)
    z = out / f"{project}_web.zip"
    n = 0
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(d.rglob("*")):
            rel = f.relative_to(d)
            if f.is_file() and rel.parts[0] != "tests":
                zf.write(f, str(rel))
                n += 1
    return {"zip": str(z), "files": n, "bytes": z.stat().st_size}


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p
