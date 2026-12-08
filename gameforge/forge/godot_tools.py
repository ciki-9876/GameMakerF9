"""Godot 4.7 integration: create a project from the framework template, import assets, headless run with error
capture, test runner, screenshots (windowed --write-movie)."""
import re
import shutil
import subprocess
import time
from pathlib import Path

from .core import GODOT_BIN, ROOT, WORKSHOP
from .tools import tool, PROJ

TEMPLATE = ROOT / "templates" / "godot_forge"
ASSET_EXT = {".png", ".tres", ".json", ".fnt", ".wav", ".ogg", ".gltf", ".vox", ".woff2", ".import"}


def proj_dir(project):
    return WORKSHOP / "projects" / project


def godot_dir(project):
    return proj_dir(project) / "godot"


def run_godot(args, cwd=None, timeout=120):
    t = time.time()
    r = subprocess.run([str(GODOT_BIN)] + args, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    out = (r.stdout or "") + (r.stderr or "")
    errs = [l for l in out.splitlines() if re.search(r"(SCRIPT ERROR|Parse Error|ERROR:|Failed to load|Invalid call|Cannot )", l)
            and "ObjectDB instances leaked" not in l and "resources still in use" not in l]
    uniq = list(dict.fromkeys(errs))
    return {"code": r.returncode, "seconds": round(time.time() - t, 1), "errors": uniq[:40], "error_count": len(errs),
            "log_tail": out[-3000:]}


GENRES = ROOT / "templates" / "genres"


def manifest(project):
    """projects/<p>/project.json: name, title, title_en, genre, style, ui_kit, side_kit, music map. Missing for the
    first project (Ember Crypt predates it), so it defaults to the top-down genre and its kits."""
    import json
    p = proj_dir(project) / "project.json"
    m = json.loads(p.read_text()) if p.exists() else {}
    m.setdefault("name", project)
    m.setdefault("genre", "topdown")
    m.setdefault("ui_kit", "ember_ui")
    return m


def genre_pack(genre):
    """(overlay files dir or None, genre.json dict) for a genre pack in templates/genres/<genre>."""
    import json
    g = GENRES / (genre or "topdown")
    info = json.loads((g / "genre.json").read_text()) if (g / "genre.json").exists() else {}
    files = g / "files"
    return (files if files.is_dir() else None), info


@tool("godot_new", "Create (or update) a Godot 4.7 project from the gameforge framework template plus the project's "
      "genre pack (projects/<p>/project.json \"genre\": topdown = rooms/melee/loot, platformer = Celeste-style side view). "
      "Shared core: autoloads (Events, Data, Game, Audio, Save, Settings, Loc, Meta, Feel), Actor/Health/Hitbox, UI kit "
      "theme, dialogue runner, menus, test runner. custom = free creation (shared core + starter scene only). The project's "
      "own scripts and scenes live in projects/<p>/code/ (same paths as in godot/, e.g. code/scenes/main.gd) and are laid "
      "last, so they replace template files and survive every rebuild; never edit godot/ directly. Writes "
      "data/project.json from the manifest. Existing data/ files are kept unless overwrite_data; nothing is deleted.",
      {"project": PROJ, "name": {"type": "string"}, "overwrite_data": {"type": "boolean", "default": False},
       "genre": {"type": "string", "description": "override the manifest's genre"}})
def godot_new(args):
    import json
    project = args.get("project", "ember_crypt")
    m = manifest(project)
    genre = args.get("genre") or m.get("genre", "topdown")
    overlay, info = genre_pack(genre)
    exclude = set(info.get("exclude", []))
    dst = godot_dir(project)
    dst.mkdir(parents=True, exist_ok=True)
    copied, skipped = [], []

    def put(src_root, f):
        rel = f.relative_to(src_root)
        target = dst / rel
        if rel.parts[0] == "data" and target.exists() and not args.get("overwrite_data"):
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, target)
        copied.append(str(rel))

    for f in sorted(TEMPLATE.rglob("*")):
        if f.is_dir():
            continue
        rel = str(f.relative_to(TEMPLATE))
        if rel in exclude or (overlay and (overlay / rel).exists()):
            skipped.append(rel)
            continue
        put(TEMPLATE, f)
    if overlay:
        for f in sorted(overlay.rglob("*")):
            if f.is_file():
                put(overlay, f)
    own = proj_dir(project) / "code"      # the project's own scripts/scenes: laid last, so they win over template and genre
    n_own = 0
    if own.is_dir():
        for f in sorted(own.rglob("*")):
            if f.is_file() and not f.name.startswith("."):
                put(own, f)
                n_own += 1
    data = dst / "data"
    data.mkdir(exist_ok=True)
    keys = ("name", "title", "title_en", "genre", "style", "ui_kit", "side_kit", "music", "brief")
    (data / "project.json").write_text(json.dumps({k: m[k] for k in keys if k in m} | {"genre": genre},
                                                  ensure_ascii=False, indent=2))
    name = args.get("name") or m.get("title_en") or m.get("title")
    if name:
        pg = dst / "project.godot"
        pg.write_text(re.sub(r'config/name="[^"]*"', f'config/name="{name}"', pg.read_text()))
    stale = [r for r in exclude if not r.startswith("data/") and (dst / r).exists()]
    return {"project": str(dst), "genre": genre, "copied": len(copied), "excluded": len(skipped), "own_code_files": n_own,
            "stale_files_from_other_genre": stale}


@tool("godot_import", "Copy rendered assets (projects/<p>/assets/*) into the Godot project and run a headless import. "
      "Returns import errors, if any.", {"project": PROJ})
def godot_import(args):
    project = args.get("project", "ember_crypt")
    src, dst = proj_dir(project) / "assets", godot_dir(project) / "assets"
    n = 0
    for f in src.rglob("*"):
        if f.is_file() and f.suffix in ASSET_EXT and "_4x" not in f.name and "_8x" not in f.name:
            t = dst / f.relative_to(src)
            t.parent.mkdir(parents=True, exist_ok=True)
            if not t.exists() or t.stat().st_mtime < f.stat().st_mtime:
                shutil.copy2(f, t)
                n += 1
    r = run_godot(["--headless", "--path", str(godot_dir(project)), "--import"], timeout=300)
    return {"copied": n, "import": r, "check": {"passed": not r["errors"]}}


@tool("godot_run", "Run the Godot project headless for N physics frames and report script/runtime errors.",
      {"project": PROJ, "frames": {"type": "integer", "default": 300}, "scene": {"type": "string"}})
def godot_run(args):
    project = args.get("project", "ember_crypt")
    a = ["--headless", "--path", str(godot_dir(project)), "--quit-after", str(args.get("frames", 300))]
    if args.get("scene"):
        a.append(args["scene"])
    r = run_godot(a)
    return {"run": r, "check": {"passed": not r["errors"]}}


@tool("godot_test", "Run the project's tests (res://tests/test_*.gd unit tests and res://tests/bot_*.gd playtest bots) "
      "headless via res://tests/runner.gd; returns a JSON summary.",
      {"project": PROJ, "filter": {"type": "string", "default": ""}})
def godot_test(args):
    import json
    project = args.get("project", "ember_crypt")
    g = godot_dir(project)
    out = g / "tests" / "_results.json"
    if out.exists():
        out.unlink()
    r = run_godot(["--headless", "--path", str(g), "res://tests/runner.tscn", "--", f"filter={args.get('filter', '')}"], timeout=600)
    res = json.loads(out.read_text()) if out.exists() else {"error": "no results file", "log": r["log_tail"]}
    passed = bool(res.get("passed")) and not [e for e in r["errors"] if "test" not in e.lower()]
    return {"results": res, "engine_errors": r["errors"], "check": {"passed": passed}}


@tool("godot_screenshot", "Run the game in a window for a few seconds and save PNG frames (uses --write-movie). "
      "Opens a game window briefly on this Mac.",
      {"project": PROJ, "frames": {"type": "integer", "default": 120}, "every": {"type": "integer", "default": 30},
       "scene": {"type": "string"}, "room": {"type": "integer", "description": "start in room N"},
       "bot": {"type": "boolean", "description": "let the playtest bot play while recording"},
       "talk": {"type": "string", "description": "open this dialogue id at start"},
       "coins": {"type": "integer", "description": "start with this many coins (shop reviews)"},
       "resolution": {"type": "string", "description": "window size WxH for the capture, e.g. 960x540 (3D showcases)"},
       "extra": {"type": "string", "description": "more space-separated game args, e.g. 'altar shards=120 upgrades=edge:1'"}})
def godot_screenshot(args):
    project = args.get("project", "ember_crypt")
    shots = proj_dir(project) / "review" / "godot_frames"
    if shots.exists():
        shutil.rmtree(shots)
    shots.mkdir(parents=True)
    a = ["--path", str(godot_dir(project)), "--write-movie", str(shots / "f.png"), "--fixed-fps", "60",
         "--quit-after", str(args.get("frames", 120))]
    if args.get("resolution"):
        a += ["--resolution", str(args["resolution"])]
    if args.get("scene"):
        a.append(args["scene"])
    user = ([f"room={int(args['room'])}"] if args.get("room") is not None else []) + (["bot"] if args.get("bot") in (True, "true", "1") else []) + \
        ([f"talk={args['talk']}"] if args.get("talk") else []) + \
        ([f"coins={int(args['coins'])}"] if args.get("coins") is not None else []) + str(args.get("extra") or "").split()
    if user:
        a += ["--"] + user
    r = run_godot(a, timeout=300)
    frames = sorted(shots.glob("f*.png"))
    keep = frames[::max(1, args.get("every", 30))]
    for f in frames:
        if f not in keep:
            f.unlink()
    return {"frames": [str(f) for f in keep], "run": r}
