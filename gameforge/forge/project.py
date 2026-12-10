"""Whole-project tools: start a new game from a genre pack (project_new) and build everything from its recipes and
design docs in one command (project_build).

A genre pack lives in templates/genres/<genre>/:
  genre.json   id, title, exclude (base template files the genre replaces), level/balance tools, bots
  files/       Godot files laid over the shared base template (godot_new)
  design/      design doc templates with {{TITLE}} {{TITLE_EN}} {{BRIEF}} {{TAGLINE}} {{TAGLINE_EN}} placeholders
  specs/       asset recipes (char/, voxel/, vfx/set.json, music/, sfx.json)
"""
import json
import re
import shutil
import time
from pathlib import Path

from .core import WORKSHOP, Report, write_json
from .tools import tool, PROJ

GENRES = Path(__file__).resolve().parent.parent / "templates" / "genres"
DEFAULT_KITS = {"topdown": {"ui_kit": "ember_ui", "ui_material": "stone", "env_kit": "crypt_kit",
                            "music": {"title": "music_title", "level": "music_crypt", "boss": "music_boss"}},
                "platformer": {"ui_kit": "grove_ui", "ui_material": "wood", "side_kit": "meadow_kit", "side_theme": "meadow",
                               "music": {"title": "music_title", "level": "music_trail"}},
                "custom": {"ui_kit": "forge_ui", "ui_material": "stone", "music": {"title": "music_title"}},
                "towerdef": {"ui_kit": "grove_ui", "ui_material": "wood", "td_theme": "meadow",
                             "music": {"title": "music_title", "level": "music_battle"}},
                "cards": {"ui_kit": "ember_ui", "ui_material": "stone", "music": {"title": "music_title", "level": "music_duel", "boss": "music_boss"}}}


def _root(project):
    return WORKSHOP / "projects" / project


@tool("project_new", "Start a new game from a one-line brief and a genre pack (topdown = rooms/melee/loot roguelite, "
      "platformer = Celeste-style side view, towerdef = tower defense (web), cards = deck-building card battles (web), custom = free creation for original gameplay; "
      "3D in the browser: drive = third-person driving / road survival, arena = top-down strategy / MOBA map): writes projects/<p>/project.json, the genre's design doc set (vision, loop, "
      "systems, content tables, strings, story, dialogue, tech) with the title and brief filled in, and the asset "
      "recipes (specs/). Never overwrites existing files. With build=true runs project_build afterwards.",
      {"project": PROJ, "title": {"type": "string"}, "title_en": {"type": "string"},
       "genre": {"type": "string", "enum": ["topdown", "platformer", "custom", "towerdef", "cards", "drive", "arena"], "default": "platformer",
                 "description": "custom = free creation: no gameplay template, only the shared core, a starter scene, "
                                "a blank design set (vision, core loop, tech, UI, strings, task board) to fill in with the user"},
       "platform": {"type": "string", "enum": ["godot", "web"], "default": "godot",
                    "description": "godot = Godot 4.7 project; web = plays straight in the browser (plain Canvas + ES "
                                   "modules, see web_new). Web genres: platformer, custom, towerdef, cards (towerdef and cards are web only)"},
       "render": {"type": "string", "enum": ["canvas2d", "web3d"],
                  "description": "web only: canvas2d = pixel-art 2D (default); web3d = three.js 3D (genres drive, arena)"},
       "style3d": {"type": "string", "enum": ["painted", "tsl"],
                   "description": "3D look, independent of camera and genre: painted = hand-painted (ink lines, painterly "
                                  "mid-ground, toon trees, bloom; WebGL); tsl = stylized PBR on WebGPU/TSL (layered ground "
                                  "textures, grid simulations such as fog of war or fire, reflective water). Default by genre"},
       "camera": {"type": "string", "enum": ["chase", "orbit", "moba", "diorama"],
                  "description": "3D camera, independent of style: chase = behind a vehicle, orbit = third person around "
                                 "a character, moba = high top-down with pan/zoom, diorama = narrow-angle miniature. Default by genre"},
       "brief": {"type": "string", "description": "one-line pitch (Chinese)"},
       "tagline": {"type": "string"}, "tagline_en": {"type": "string"},
       "build": {"type": "boolean", "default": False}})
def project_new(args):
    project = args["project"]
    if not re.fullmatch(r"[a-z][a-z0-9_]*", project):
        raise ValueError("project id must be snake_case ascii, e.g. firefly_trail")
    genre = args.get("genre", "platformer")
    pack = GENRES / genre
    if not (pack / "genre.json").exists():
        raise ValueError(f"unknown genre {genre}; packs: {[p.name for p in GENRES.iterdir() if p.is_dir()]}")
    root = _root(project)
    root.mkdir(parents=True, exist_ok=True)
    title = args.get("title") or project
    from .web3d import WEB3D_GENRES, DEFAULTS as D3, STYLES, CAMERAS
    is3d = genre in WEB3D_GENRES or args.get("render") == "web3d"
    platform = args.get("platform") or ("web" if genre in ("towerdef", "cards") or is3d else "godot")
    allowed = json.loads((pack / "genre.json").read_text()).get("platforms")
    if allowed and platform not in allowed:
        raise ValueError(f"genre {genre} is {'/'.join(allowed)} only")
    if is3d:
        if genre not in WEB3D_GENRES:
            raise ValueError(f"genre {genre} has no 3D pack yet; 3D genres: {', '.join(WEB3D_GENRES)}")
        if platform != "web":
            raise ValueError("3D games are web only for now (render web3d)")
    elif platform == "web":
        from .web_tools import WEB_GENRES
        if genre not in WEB_GENRES:
            raise ValueError(f"genre {genre} has no web pack yet; web genres: {', '.join(WEB_GENRES)}")
    m = {"name": project, "title": title, "title_en": args.get("title_en") or title, "genre": genre, "style": "ember",
         "platform": platform, "brief": args.get("brief", ""), **DEFAULT_KITS.get(genre, {})}
    if is3d:
        m.update(render="web3d", style3d=args.get("style3d") or D3[genre]["style3d"], camera=args.get("camera") or D3[genre]["camera"])
        if m["style3d"] not in STYLES or m["camera"] not in CAMERAS:
            raise ValueError(f"style3d must be one of {list(STYLES)}, camera one of {list(CAMERAS)}")
    mp = root / "project.json"
    if mp.exists():
        m = {**m, **json.loads(mp.read_text())}
    write_json(mp, m)
    fill = {"{{TITLE}}": m["title"], "{{TITLE_EN}}": m["title_en"], "{{BRIEF}}": m.get("brief") or m["title"],
            "{{TAGLINE}}": args.get("tagline") or m.get("tagline") or m["title"],
            "{{TAGLINE_EN}}": args.get("tagline_en") or m.get("tagline_en") or m["title_en"]}
    created, kept = [], []
    for sub in ("design", "specs"):
        src = pack / sub
        if not src.is_dir():
            continue
        for f in sorted(src.rglob("*")):
            if not f.is_file():
                continue
            dst = root / sub / f.relative_to(src)
            if dst.exists():
                kept.append(str(dst.relative_to(root)))
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            txt = f.read_text()
            for k, v in fill.items():
                txt = txt.replace(k, v)
            dst.write_text(txt)
            created.append(str(dst.relative_to(root)))
    if not (pack / "design").is_dir():
        from .tools import TOOLS
        TOOLS["design_init"]["handler"]({"project": project, "title": title})
    out = {"project": str(root), "manifest": m, "created": created, "kept_existing": kept}
    if args.get("build"):
        out["build"] = project_build({"project": project})
    return out


def _call(name, project, **kw):
    from .tools import TOOLS
    return TOOLS[name]["handler"]({"project": project, **kw})


def build_assets(project, on_item=None):
    """Every asset from specs/ + the genre's kits. Returns (reports, board path). on_item(kind, name, report, folder)
    is called after each asset (the studio streams them)."""
    def done(kind, name, rep, folder=None):
        if on_item:
            on_item(kind, name, rep, folder)
    from . import char, vfx, voxel, ui, music
    from .core import contact_sheet
    from .godot_tools import manifest
    from .sfx import PRESETS, synth, write_wav, check_audio
    root = _root(project)
    A, specs = root / "assets", root / "specs"
    m = manifest(project)
    style = m.get("style", "ember")
    reps, board = [], []
    for f in sorted((specs / "char").glob("*.json")):
        r = json.loads(f.read_text())
        r.setdefault("style", style)
        res = char.render(r, A / r["name"])
        reps.append(res["report"])
        done("character", r["name"], res["report"], A / r["name"])
        for (an, d), fr in res["frames"].items():
            if d in ("e", "s", "se") and len(board) < 40:
                board.append((f"{r['name']} {an}_{d}", fr[0]))
    for f in sorted((specs / "voxel").glob("*.json")):
        spec = json.loads(f.read_text())
        reps.append(voxel.render(spec, A / spec["name"])["report"])
        done("prop", spec["name"], reps[-1], A / spec["name"])
    vs = specs / "vfx" / "set.json"
    for r in (json.loads(vs.read_text()) if vs.exists() else []):
        reps.append(vfx.render(r, A / r["name"])["report"])
        done("vfx", r["name"], reps[-1], A / r["name"])
    for f in sorted((specs / "blender").glob("*.json")):   # 3D models from Blender recipes (forge/blender.py)
        from . import blender
        spec = json.loads(f.read_text())
        nm = spec.get("name") or f.stem
        r = Report(f"model:{nm}")
        if not blender.find_blender():
            r.check("Blender 模型（跳过：这台机器没有无头 Blender，运行 blender_setup）", True)
        else:
            try:
                b = blender.blender_build({"project": project, "name": nm})
                r.items = b["check"]["items"]
            except Exception as e:  # noqa: BLE001 - one broken recipe should not stop the whole build
                r.check("Blender 配方运行成功", False, str(e)[-300:])
        reps.append(r)
        done("model", nm, r, A / nm)
    if m.get("render") != "web3d":   # the pixel UI kit is for 2D games; 3D games draw their HUD in the page
        kit = m.get("ui_kit", "ember_ui")
        reps.append(ui.render({"name": kit, "material": m.get("ui_material", "stone"), "style": style}, A / kit)["report"])
        done("ui", kit, reps[-1], A / kit)
    if m.get("genre") == "platformer":
        from . import side_kit
        _, rep = side_kit.render_kit(A / m.get("side_kit", "meadow_kit"), m.get("side_theme", "meadow"), style)
        reps.append(rep)
        done("tiles", m.get("side_kit", "meadow_kit"), rep, A / m.get("side_kit", "meadow_kit"))
        for pr, nm in zip(side_kit.render_props(A, style), ("firefly", "lantern", "shrine")):
            reps.append(pr)
            done("prop", nm, pr, A / nm)
    elif m.get("env_kit"):
        from . import env
        reps.append(env.render_kit(A / m["env_kit"], style)[1])
        done("tiles", m["env_kit"], reps[-1], A / m["env_kit"])
    sp = specs / "sfx.json"
    names = json.loads(sp.read_text()) if sp.exists() else list(PRESETS)
    srep = Report(f"sfx:{project}")
    for n in names:
        r = n if isinstance(n, dict) else {"name": n, "preset": n}
        p = dict(PRESETS.get(r.get("preset", r["name"]), {}))
        p.update({k: v for k, v in r.items() if k not in ("name", "preset", "seed")})
        y = synth(p, r.get("seed", 1))
        check_audio(r["name"], y, srep)
        write_wav(y, A / "sfx" / f"{r['name']}.wav")
        done("sound", r["name"], None, A / "sfx")
    (A / "sfx").mkdir(parents=True, exist_ok=True)
    (A / "sfx" / "sfx_check.txt").write_text(srep.text())
    reps.append(srep)
    mreps = []
    for f in sorted((specs / "music").glob("*.json")):
        sp_ = json.loads(f.read_text())
        mreps.append(music.render_song(sp_, A / "sfx")["report"])
        done("music", sp_["name"], mreps[-1], A / "sfx")
    if mreps:
        (A / "sfx" / "music_check.txt").write_text("\n".join(r.text() for r in mreps))
    reps += mreps
    bp = root / "review" / "assets_board.png"
    bp.parent.mkdir(parents=True, exist_ok=True)
    if board:
        contact_sheet(board, cols=8, scale=3).save(bp)
    return reps, bp


@tool("project_build", "Build a whole project in one go: every asset from its recipes (characters, props, VFX, UI kit, "
      "tiles or side-view kit, SFX, music), export design data, generate/check levels for its genre (platformer: "
      "platformer_levels + movement_check), compile dialogue, create/update the Godot project, import, and run QA. "
      "steps: any of assets, levels, design, godot, qa (default all; for a web project \"godot\" (or \"web\") assembles "
      "projects/<p>/web/ with web_new instead). Writes review/build.json.",
      {"project": PROJ, "steps": {"type": "array", "items": {"type": "string"}},
       "levels": {"type": "array", "description": "platformer level specs (see platformer_levels); default: 3 levels"}})
def project_build(args):
    from .godot_tools import manifest
    project = args.get("project", "ember_crypt")
    steps = args.get("steps") or ["assets", "levels", "design", "godot", "qa"]
    m = manifest(project)
    plat = m.get("genre") == "platformer"
    log, rep = {}, Report(f"build:{project}")
    t0 = time.time()
    if "assets" in steps:
        reps, board = build_assets(project, args.get("_on_item"))
        bad = [r.text().splitlines()[0] for r in reps if not r.passed]
        rep.check("资产全部自检通过", not bad, f"{len(reps)} 组" + ("；" + "；".join(bad[:5]) if bad else ""))
        log["assets"] = {"groups": len(reps), "failed": bad, "board": str(board)}
    if "levels" in steps and plat:
        mv = _call("movement_check", project)
        rep.check("手感对标", mv["check"]["passed"], mv["check_text"].splitlines()[0] if mv.get("check_text") else "")
        lv_specs = args.get("levels") or m.get("levels")
        kw = {"levels": lv_specs} if lv_specs else {}
        lv = _call("platformer_levels", project, **kw)
        rep.check("关卡检查", lv["check"]["passed"], "; ".join(i["check"] for i in lv["check"]["items"] if not i["ok"]))
        log["levels"] = {"levels": lv["levels"], "notes": lv["notes"], "preview": lv["preview"]}
    if "design" in steps:
        log["story"] = _call("story_compile", project)["check"]["passed"]
        log["export"] = _call("design_export", project)["tables"]
        _call("design_index", project)
        dl = _call("design_lint", project)
        rep.check("设计文稿规范", dl["check"]["passed"], dl["check_text"])
        if plat:   # routes.json/movement.json are written by the level tool; refresh after the export
            _call("platformer_levels", project, check_only=True)
    web = m.get("platform") == "web"
    if web and ("godot" in steps or "web" in steps or "engine" in steps):
        w = _call("web_new", project)
        rep.check("网页版组装", w["check"]["passed"], f"{len(w['models'])} 个 3D 模型、{w['data_files']} 个数据文件、three.js {'已离线打包' if w['offline'] else '走 CDN'}"
                  if w.get("render") == "web3d" else f"{w['sprites']} 个精灵、{w['data_files']} 个数据文件")
        log["web_new"] = w
    elif "godot" in steps:
        log["godot_new"] = _call("godot_new", project)
        imp = _call("godot_import", project)
        rep.check("Godot 导入无错误", imp["check"]["passed"], "; ".join(imp["import"]["errors"][:3]))
    if "qa" in steps:
        q = _call("qa_report", project)
        rep.check("QA 全部通过", q["passed"], q["check_text"])
        log["qa"] = q["report"]
    log["seconds"] = round(time.time() - t0, 1)
    write_json(_root(project) / "review" / "build.json", {"check": rep.dict(), **log})
    return {**log, "check": rep.dict(), "check_text": rep.text()}
