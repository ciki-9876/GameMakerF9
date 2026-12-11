"""Web 3D: games that run in the browser on three.js, in one of two looks, with any camera.

A web project whose project.json has "render": "web3d" is assembled by web_new from
  templates/web3d/                 core: index.html (importmap), main.js, core/engine3d.js (check/shot/bot protocol),
                                   core/data.js (design tables + strings), tests/run.mjs (Node test runner)
  kits/three/                      the two style kits, copied to web/kits/: painted.js (WebGL, ink + Kuwahara + bloom,
                                   toon trees, wet roads) and tsl-world.js (WebGPU/TSL, layered PBR ground, grid-field
                                   simulations, reflective water, particles, post chain, camera rigs)
  templates/genres/<g>/web/        the 3D genre pack (drive, arena)
  projects/<p>/code/               the project's own files, laid last
  assets/**/*.glb                  3D models (Blender recipes, imports), copied to web/assets/models/
  vendor/three/                    a pinned three.js, fetched once from npm into .tools/three/<version>/ and copied in
                                   (only the files the game imports), so builds and exports play offline

Three independent choices describe a 3D project (docs/3D_ROLLOUT_PLAN.md):
  style3d  painted | tsl              how it is drawn
  camera   chase | orbit | moba | diorama   how it is looked at
  genre    drive | arena              what is played
"""
import base64
import hashlib
import json
import re
import shutil
import tarfile
import tempfile
import urllib.request
from pathlib import Path

from .core import ROOT, WORKSHOP

THREE_VERSION = "0.187.0"
TEMPLATE = ROOT / "templates" / "web3d"
KITS = ROOT / "kits" / "three"
GENRES = ROOT / "templates" / "genres"
WEB3D_GENRES = ("drive", "arena")
STYLES = {"painted": "kits/painted.js", "tsl": "kits/tsl-world.js"}
CAMERAS = ("chase", "orbit", "moba", "diorama")
DEFAULTS = {"drive": {"style3d": "painted", "camera": "chase"}, "arena": {"style3d": "tsl", "camera": "moba"}}
REGISTRIES = ["https://registry.npmjs.org", "https://registry.npmmirror.com"]
CDN = f"https://cdn.jsdelivr.net/npm/three@{THREE_VERSION}/"
BARE = {"three": "build/three.module.js", "three/webgpu": "build/three.webgpu.js", "three/tsl": "build/three.tsl.js"}


def three_dir():
    return WORKSHOP / ".tools" / "three" / THREE_VERSION


def three_ready():
    return (three_dir() / "build" / "three.module.js").exists()


def ensure_three(log=None):
    """Fetch the pinned three.js package from npm once (sha512 checked against the registry) into .tools/three/."""
    if three_ready():
        return three_dir()
    errors = []
    for reg in REGISTRIES:
        try:
            req = urllib.request.Request(f"{reg}/three/{THREE_VERSION}", headers={"User-Agent": "gameforge", "Accept": "application/json"})
            meta = json.load(urllib.request.urlopen(req, timeout=30))
            url, integrity = meta["dist"]["tarball"], meta["dist"]["integrity"]
            algo, _, b64 = integrity.partition("-")
            (WORKSHOP / ".tools").mkdir(exist_ok=True)
            with tempfile.TemporaryDirectory(dir=WORKSHOP / ".tools") as tmp:
                tgz = Path(tmp) / "three.tgz"
                h = hashlib.new(algo)
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "gameforge"}), timeout=120) as r, open(tgz, "wb") as f:
                    while chunk := r.read(1 << 20):
                        h.update(chunk)
                        f.write(chunk)
                if h.digest() != base64.b64decode(b64):
                    raise RuntimeError("three.js package checksum mismatch")
                out = Path(tmp) / "x"
                with tarfile.open(tgz) as t:
                    members = [m for m in t.getmembers() if m.name.startswith(("package/build/", "package/examples/jsm/", "package/LICENSE"))
                               and (m.isfile() or m.isdir())]
                    t.extractall(out, members=members, filter="data")
                dst = three_dir()
                if dst.exists():
                    shutil.rmtree(dst)
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(out / "package"), str(dst))
            if log:
                log(f"three.js {THREE_VERSION} fetched from {reg}")
            return three_dir()
        except Exception as e:  # noqa: BLE001 - try the next registry
            errors.append(f"{reg}: {e}")
    raise RuntimeError("could not fetch three.js: " + "; ".join(errors))


_IMPORT = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(?\s*)['"]([^'"]+)['"]""")


def _resolve(spec, src_file, vendor_root):
    """Map an import specifier to a file inside the three package, or None (game / kit file, URL…)."""
    if spec in BARE:
        return vendor_root / BARE[spec]
    if spec.startswith("three/addons/"):
        return vendor_root / "examples" / "jsm" / spec[len("three/addons/"):]
    if spec.startswith(".") and vendor_root in src_file.parents:
        return (src_file.parent / spec).resolve()
    return None


def vendor_three(dst):
    """Copy into dst/vendor/three only the three.js files reachable from the build's own JS. Returns the file count."""
    src = ensure_three()
    out = dst / "vendor" / "three"
    if out.exists():
        shutil.rmtree(out)
    root = src.resolve()
    todo = [f.resolve() for f in [*dst.rglob("*.js"), *dst.rglob("*.html")] if not {"vendor", "tests"} & set(f.relative_to(dst).parts)]
    seen = set()
    while todo:
        f = todo.pop()
        try:
            text = f.read_text(errors="ignore")
        except OSError:
            continue
        for spec in _IMPORT.findall(text):
            p = _resolve(spec, f, root)
            if p is None or not p.exists() or p in seen:
                continue
            seen.add(p)
            todo.append(p)
    for p in seen:
        t = out / p.relative_to(root)
        t.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, t)
    if (root / "LICENSE").exists():
        shutil.copy2(root / "LICENSE", out / "LICENSE")
    return len(seen)


def use_cdn(dst):
    """No vendored copy (offline machine with nothing cached): point the importmap at the CDN instead."""
    html = dst / "index.html"
    txt = html.read_text().replace("./vendor/three/", CDN)
    html.write_text(txt)


def copy_models(project, dst):
    """Every .glb under the project's assets/ → web/assets/models/<file>; index in assets/models/index.json."""
    src = WORKSHOP / "projects" / project / "assets"
    out = dst / "assets" / "models"
    out.mkdir(parents=True, exist_ok=True)
    models = {}
    if src.is_dir():
        for f in sorted(src.rglob("*.glb")):
            if "preview" in f.parts:
                continue
            t = out / f.name
            if not t.exists() or t.stat().st_mtime < f.stat().st_mtime:
                shutil.copy2(f, t)
            models[f.stem] = f"assets/models/{f.name}"
    (out / "index.json").write_text(json.dumps({"models": models}, ensure_ascii=False, indent=1))
    return models


def assemble(project, m, lay, dst):
    """web_new for render=web3d. lay(src_dir, key) copies a folder over dst (shared with the 2D path)."""
    genre = m.get("genre")
    style = m.get("style3d") or DEFAULTS.get(genre, {}).get("style3d", "painted")
    if style not in STYLES:
        raise ValueError(f"style3d {style} unknown; styles: {', '.join(STYLES)}")
    lay(TEMPLATE, "core")
    (dst / "kits").mkdir(exist_ok=True)
    for k in KITS.glob("*.js"):
        shutil.copy2(k, dst / "kits" / k.name)
    lay(GENRES / genre / "web", "genre")
    lay(WORKSHOP / "projects" / project / "code", "own")
    models = copy_models(project, dst)
    try:
        n_vendor = vendor_three(dst)
        offline = True
    except Exception as e:  # noqa: BLE001 - no network and nothing cached: fall back to the CDN
        use_cdn(dst)
        n_vendor, offline = 0, str(e)[:200]
    return {"style3d": style, "camera": m.get("camera") or DEFAULTS.get(genre, {}).get("camera"), "models": sorted(models),
            "three": THREE_VERSION, "vendor_files": n_vendor, "offline": offline is True,
            **({} if offline is True else {"offline_note": offline})}
