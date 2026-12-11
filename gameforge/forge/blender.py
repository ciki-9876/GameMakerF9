"""3D assets from Blender scripts, and checks / previews / quick edits for any GLB.

Blender runs headless, either as the `bpy` Python module (pip install bpy; Python 3.13, about 400 MB) or as a Blender
app (`blender -b -P`). blender_status finds one: $GAMEFORGE_BPY (a python with bpy, or a blender binary), the workshop's
own .tools/bpyenv (blender_setup makes it), `blender` on PATH, /Applications/Blender.app. Both the Mac and a cloud
session work; the same script and version give the same model.

Recipes live in gameforge/blender/recipes/<name>.py (helpers in blender/gflib.py). Each has PARAMS (defaults) and
SCHEMA (types, ranges, labels for forms). A project asks for a model with specs/blender/<asset>.json:
  {"name": "vehicle", "recipe": "vehicle_rv", "subtype": "vehicle", "budget_tris": 40000, "params": {"paint": "#5a6a48"}}
blender_build runs it → assets/<asset>/<asset>.glb + <asset>_params.json + <asset>_check.txt (+ preview sheet), so the
QA asset gate, web_new (copies every .glb) and the asset library see it like any other asset.

model_check reads a GLB without Blender (triangles, size, ground origin, facing, named parts and materials, vertex
colours); model_preview draws a contact sheet in a headless browser (three angles + wireframe, normals, vertex colours);
model_override recolours named materials inside the GLB without re-running the script (edit layer 1 in the plan).
"""
import ast
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .core import ROOT, WORKSHOP, Report, write_json
from .tools import tool, PROJ

RECIPES = ROOT / "blender" / "recipes"
BPYENV = WORKSHOP / ".tools" / "bpyenv"
BPY_VERSION = "5.3.1"
BUDGET = {"vehicle": 40000, "character": 30000, "building": 15000, "static": 15000, "prop": 8000, "tree": 4000}


# ---------------------------------------------------------------- finding Blender

def _venv_python(d):
    return d / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def _has_bpy(py):
    try:
        r = subprocess.run([str(py), "-c", "import bpy; print(bpy.app.version_string)"], capture_output=True, text=True, timeout=120)
        return r.stdout.strip().splitlines()[-1] if r.returncode == 0 and r.stdout.strip() else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def find_blender():
    """→ {"kind": "bpy"|"app", "path": …, "version": …} or None."""
    cands = []
    env = os.environ.get("GAMEFORGE_BPY")
    if env:
        cands.append(Path(env))
    cands.append(_venv_python(BPYENV))
    for b in (shutil.which("blender"), "/Applications/Blender.app/Contents/MacOS/Blender",
              str(Path.home() / "Applications/Blender.app/Contents/MacOS/Blender")):
        if b:
            cands.append(Path(b))
    for c in cands:
        if not c.exists():
            continue
        if "blender" in c.name.lower():
            try:
                r = subprocess.run([str(c), "-b", "--version"], capture_output=True, text=True, timeout=120)
                v = next((ln.split()[1] for ln in r.stdout.splitlines() if ln.startswith("Blender ")), None)
            except (OSError, subprocess.TimeoutExpired):
                v = None
            if v:
                return {"kind": "app", "path": str(c), "version": v}
        else:
            v = _has_bpy(c)
            if v:
                return {"kind": "bpy", "path": str(c), "version": v}
    return None


def _cmd(bl, script, args):
    if bl["kind"] == "bpy":
        return [bl["path"], str(script), *args]
    return [bl["path"], "-b", "--factory-startup", "-noaudio", "-P", str(script), "--", *args]


@tool("blender_status", "Is headless Blender available for 3D recipes (blender_build)? Reports which one (bpy module or "
      "Blender app), its version and where it was found; if none, says how to get one (blender_setup).", {})
def blender_status(args):
    bl = find_blender()
    if bl:
        return {"ok": True, **bl}
    return {"ok": False, "hint": f"run blender_setup (pip install bpy=={BPY_VERSION} into .tools/bpyenv, needs Python 3.13 and "
                                  "about 400 MB), or install Blender and set GAMEFORGE_BPY to its binary"}


@tool("blender_setup", "Install headless Blender for the workshop: a Python 3.13 virtualenv in .tools/bpyenv with the "
      f"bpy {BPY_VERSION} wheel from PyPI (macOS arm64, Linux x86_64, Windows; about 400 MB on disk). Needs network. "
      "Does nothing when Blender is already available unless force=true.",
      {"python": {"type": "string", "description": "a python3.13 to build the venv from (default: search PATH)"},
       "force": {"type": "boolean", "default": False}})
def blender_setup(args):
    if not args.get("force"):
        bl = find_blender()
        if bl:
            return {"ok": True, "already": True, **bl}
    py = args.get("python") or next((p for p in (shutil.which("python3.13"), "/opt/homebrew/bin/python3.13",
                                                  "/usr/local/bin/python3.13", "/Library/Frameworks/Python.framework/Versions/3.13/bin/python3.13")
                                     if p and Path(p).exists()), None)
    if not py and sys.version_info[:2] == (3, 13):
        py = sys.executable
    if not py:
        return {"ok": False, "error": "bpy needs Python 3.13 and none was found (macOS: brew install python@3.13)"}
    t0 = time.time()
    BPYENV.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([py, "-m", "venv", str(BPYENV)], check=True, capture_output=True, timeout=300)
    r = subprocess.run([str(_venv_python(BPYENV)), "-m", "pip", "install", "--disable-pip-version-check", f"bpy=={BPY_VERSION}"],
                       capture_output=True, text=True, timeout=1800)
    if r.returncode != 0:
        return {"ok": False, "error": (r.stderr or r.stdout)[-800:]}
    v = _has_bpy(_venv_python(BPYENV))
    return {"ok": bool(v), "kind": "bpy", "path": str(_venv_python(BPYENV)), "version": v, "seconds": round(time.time() - t0)}


# ---------------------------------------------------------------- recipes

def recipe_path(name):
    p = Path(name)
    if p.suffix == ".py" and p.exists():
        return p
    p = RECIPES / f"{name}.py"
    if not p.exists():
        raise ValueError(f"unknown Blender recipe {name}; recipes: {', '.join(sorted(r.stem for r in RECIPES.glob('*.py')))}")
    return p


def recipe_info(name):
    """PARAMS, SCHEMA and the docstring of a recipe, read without running Blender."""
    p = recipe_path(name)
    tree = ast.parse(p.read_text())
    out = {"recipe": p.stem, "path": str(p), "doc": (ast.get_docstring(tree) or "").strip()}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", "") in ("PARAMS", "SCHEMA"):
            out[node.targets[0].id.lower()] = ast.literal_eval(node.value)
    return out


def validate_params(info, params):
    """Unknown keys, wrong types and out-of-range values → list of problems (empty = fine)."""
    bad, schema = [], info.get("schema", {})
    for k, v in (params or {}).items():
        s = schema.get(k)
        if k not in info.get("params", {}):
            bad.append(f"未知参数 {k}")
            continue
        if not s:
            continue
        t = s.get("type")
        if t == "color" and not (isinstance(v, str) and len(v) == 7 and v.startswith("#")):
            bad.append(f"{k} 应为 #rrggbb 颜色")
        elif t in ("float", "int") and not isinstance(v, (int, float)):
            bad.append(f"{k} 应为数字")
        elif t in ("float", "int") and (v < s.get("min", -1e9) or v > s.get("max", 1e9)):
            bad.append(f"{k}={v} 超出 {s.get('min')}–{s.get('max')}")
        elif t == "bool" and not isinstance(v, bool):
            bad.append(f"{k} 应为 true/false")
        elif t == "enum" and v not in s.get("options", []):
            bad.append(f"{k} 只能是 {'/'.join(s.get('options', []))}")
    return bad


@tool("blender_recipes", "List the Blender model recipes (vehicle, building, tree …) with what each makes and its "
      "parameters (type, range, Chinese label, default). Use before writing specs/blender/<asset>.json or editing params.",
      {"recipe": {"type": "string", "description": "only this recipe"}})
def blender_recipes(args):
    names = [args["recipe"]] if args.get("recipe") else sorted(p.stem for p in RECIPES.glob("*.py"))
    return {"recipes": [recipe_info(n) for n in names]}


def run_recipe(recipe, params, out, preview=None, cycles=False, timeout=900):
    bl = find_blender()
    if not bl:
        raise RuntimeError("no headless Blender: run blender_setup (or set GAMEFORGE_BPY)")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="gf_bl_") as tmp:
        pj = Path(tmp) / "params.json"
        pj.write_text(json.dumps(params or {}))
        a = ["--params", str(pj), "--out", str(out)] + (["--preview", str(preview), "--cycles"] if cycles and preview else [])
        t0 = time.time()
        r = subprocess.run(_cmd(bl, recipe_path(recipe), a), capture_output=True, text=True, timeout=timeout, cwd=tmp)
    line = next((ln for ln in reversed(r.stdout.splitlines()) if ln.startswith("GFREPORT ")), None)
    if r.returncode != 0 or not line or not out.exists():
        err = [ln for ln in (r.stderr + r.stdout).splitlines() if ln.strip()][-12:]
        raise RuntimeError("Blender recipe failed:\n" + "\n".join(err))
    rep = json.loads(line[9:])
    rep.update(seconds=round(time.time() - t0, 1), blender=f"{bl['kind']} {bl['version']}")
    return rep


def _asset_dir(project, name):
    return WORKSHOP / "projects" / project / "assets" / name


def _resolve_glb(args):
    if args.get("path"):
        p = Path(args["path"]).expanduser()
        return p if p.is_absolute() else WORKSHOP / p
    if args.get("project") and args.get("name"):
        return _asset_dir(args["project"], args["name"]) / f"{args['name']}.glb"
    raise ValueError("give path, or project + name")


@tool("blender_build", "Build a 3D model from a Blender recipe: runs the script headless → assets/<name>/<name>.glb in the "
      "project (or `out`), saves the parameters used, checks the result (model_check → <name>_check.txt) and draws a "
      "preview sheet (model_preview). Give a project spec name (specs/blender/<name>.json), or recipe + params directly. "
      "params override the spec's. Typical run 5–30 s.",
      {"project": PROJ, "name": {"type": "string", "description": "asset name = specs/blender/<name>.json"},
       "recipe": {"type": "string"}, "params": {"type": "object"},
       "out": {"type": "string", "description": "write the GLB here instead of the project's assets/"},
       "preview": {"type": "boolean", "default": True}, "cycles": {"type": "boolean", "default": False,
                                                              "description": "also render 4 Cycles views (slow, minutes)"}})
def blender_build(args):
    project, name = args.get("project"), args.get("name")
    spec = {}
    if project and name:
        sp = WORKSHOP / "projects" / project / "specs" / "blender" / f"{name}.json"
        if sp.exists():
            spec = json.loads(sp.read_text())
    recipe = args.get("recipe") or spec.get("recipe")
    if not recipe:
        raise ValueError("no recipe: give recipe, or a project spec specs/blender/<name>.json with one")
    name = name or spec.get("name") or (Path(args["out"]).stem if args.get("out") else Path(recipe).stem)
    params = {**spec.get("params", {}), **(args.get("params") or {})}
    info = recipe_info(recipe)
    bad = validate_params(info, params)
    if bad:
        raise ValueError("参数有误：" + "；".join(bad))
    out = Path(args["out"]) if args.get("out") else _asset_dir(project, name) / f"{name}.glb" if project else Path(tempfile.gettempdir()) / f"{name}.glb"
    d = out.parent
    rep = run_recipe(recipe, params, out, preview=d / f"{name}_cycles" if args.get("cycles") else None, cycles=args.get("cycles", False))
    write_json(d / f"{name}_params.json", {"recipe": info["recipe"], "params": {**info.get("params", {}), **params},
                                          "subtype": spec.get("subtype"), "built": time.strftime("%Y-%m-%d %H:%M")})
    chk = model_check({"path": str(out), "subtype": spec.get("subtype"), "budget_tris": spec.get("budget_tris"), "name": name})
    res = {"glb": str(out), "recipe": info["recipe"], "params": rep["params"], "objects": rep["objects"], "seconds": rep["seconds"],
           "blender": rep["blender"], "model": chk["model"], "check": chk["check"], "check_text": chk["check_text"]}
    if rep.get("previews"):
        res["cycles"] = rep["previews"]
    if args.get("preview", True):
        try:
            res["preview"] = model_preview({"path": str(out)})["sheet"]
        except Exception as e:  # noqa: BLE001 - a preview failure must not lose the model
            res["preview_error"] = str(e)[:300]
    return res


# ---------------------------------------------------------------- reading GLB

def read_glb(path):
    b = Path(path).read_bytes()
    magic, ver, length = struct.unpack_from("<4sII", b, 0)
    if magic != b"glTF":
        raise ValueError(f"{path} is not a GLB file")
    off, js, binc = 12, None, b""
    while off < len(b):
        n, typ = struct.unpack_from("<II", b, off)
        chunk = b[off + 8: off + 8 + n]
        if typ == 0x4E4F534A:
            js = json.loads(chunk.decode("utf-8"))
        elif typ == 0x004E4942:
            binc = chunk
        off += 8 + n
    return js, binc


def write_glb(path, js, binc):
    j = json.dumps(js, separators=(",", ":")).encode("utf-8")
    j += b" " * (-len(j) % 4)
    binc = binc + b"\0" * (-len(binc) % 4)
    total = 12 + 8 + len(j) + (8 + len(binc) if binc else 0)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))
        f.write(struct.pack("<II", len(j), 0x4E4F534A) + j)
        if binc:
            f.write(struct.pack("<II", len(binc), 0x004E4942) + binc)


def _mat4(node):
    if "matrix" in node:
        m = node["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    tx, ty, tz = node.get("translation", [0, 0, 0])
    x, y, z, w = node.get("rotation", [0, 0, 0, 1])
    sx, sy, sz = node.get("scale", [1, 1, 1])
    R = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[R[0][0] * sx, R[0][1] * sy, R[0][2] * sz, tx], [R[1][0] * sx, R[1][1] * sy, R[1][2] * sz, ty],
            [R[2][0] * sx, R[2][1] * sy, R[2][2] * sz, tz], [0, 0, 0, 1]]


def _mul(a, b):
    return [[sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]


def glb_stats(path):
    js, _ = read_glb(path)
    nodes, meshes, acc = js.get("nodes", []), js.get("meshes", []), js.get("accessors", [])
    lo, hi = [math.inf] * 3, [-math.inf] * 3
    tris, prims, colors, normals, names = 0, 0, False, True, []

    def walk(i, M, depth):
        nonlocal tris, prims, colors, normals
        n = nodes[i]
        W = _mul(M, _mat4(n))
        if n.get("name") and depth <= 1:
            names.append(n["name"])
        if "mesh" in n:
            for p in meshes[n["mesh"]]["primitives"]:
                prims += 1
                pos = acc[p["attributes"]["POSITION"]]
                cnt = acc[p["indices"]]["count"] if "indices" in p else pos["count"]
                if p.get("mode", 4) == 4:
                    tris += cnt // 3
                colors |= "COLOR_0" in p["attributes"]
                normals &= "NORMAL" in p["attributes"]
                if "min" in pos and "max" in pos:
                    for cx in (pos["min"][0], pos["max"][0]):
                        for cy in (pos["min"][1], pos["max"][1]):
                            for cz in (pos["min"][2], pos["max"][2]):
                                v = [W[r][0] * cx + W[r][1] * cy + W[r][2] * cz + W[r][3] for r in range(3)]
                                for k in range(3):
                                    lo[k], hi[k] = min(lo[k], v[k]), max(hi[k], v[k])
        for c in n.get("children", []):
            walk(c, W, depth + 1)

    ident = [[1 if r == c else 0 for c in range(4)] for r in range(4)]
    scene = js.get("scenes", [{}])[js.get("scene", 0)] if js.get("scenes") else {"nodes": list(range(len(nodes)))}
    for i in scene.get("nodes", []):
        walk(i, ident, 0)
    if lo[0] == math.inf:
        lo, hi = [0, 0, 0], [0, 0, 0]
    return {"tris": tris, "primitives": prims, "bbox_min": [round(v, 3) for v in lo], "bbox_max": [round(v, 3) for v in hi],
            "size": [round(hi[k] - lo[k], 3) for k in range(3)], "materials": [m.get("name", "") for m in js.get("materials", [])],
            "parts": names, "vertex_colors": colors, "normals": normals, "anims": [a.get("name", "") for a in js.get("animations", [])],
            "skins": len(js.get("skins", [])), "textures": len(js.get("textures", [])), "bytes": Path(path).stat().st_size,
            "up": "y", "forward": "+z", "unit": "m"}


@tool("model_check", "Check a GLB model without Blender: triangle budget, real-world size, sits on the ground (origin at "
      "the base), front faces +Z (vehicles longer in Z than X), named parts (wheel_* for vehicles, wheel_FL/FR in front), "
      "named materials, normals, file size. Writes <name>_check.txt next to the file (the QA asset gate reads it).",
      {"path": {"type": "string"}, "project": PROJ, "name": {"type": "string"},
       "subtype": {"type": "string", "enum": ["vehicle", "character", "building", "static", "prop", "tree"]},
       "budget_tris": {"type": "integer"}})
def model_check(args):
    path = _resolve_glb(args)
    s = glb_stats(path)
    sub = args.get("subtype") or ("vehicle" if any(p.startswith("wheel_") for p in s["parts"]) else "static")
    budget = args["budget_tris"] if args.get("budget_tris") is not None else BUDGET.get(sub, 50000)
    rep = Report(f"model:{args.get('name') or path.stem}")
    rep.check("三角形在预算内", s["tris"] <= budget, f"{s['tris']:,} / {budget:,}")
    big = max(s["size"])
    rep.check("尺寸像真实世界（米）", 0.05 <= big <= 300, "×".join(f"{v:.2f}" for v in s["size"]) + " 米")
    h = s["size"][1] or 1
    rep.check("原点在底部（放在地面上）", -0.05 * h <= s["bbox_min"][1] <= 0.15 * h, f"最低点 y={s['bbox_min'][1]:.2f}")
    rep.check("材质都有名字", all(s["materials"]), f"{len(s['materials'])} 个：{', '.join(s['materials'][:8])}")
    rep.check("有法线", s["normals"])
    rep.check("文件不超过 8 MB", s["bytes"] <= 8 << 20, f"{s['bytes'] / 1e6:.2f} MB")
    if sub == "vehicle":
        wheels = [p for p in s["parts"] if p.startswith("wheel_")]
        rep.check("车轮是独立部件 wheel_*", len(wheels) >= 3, f"{len(wheels)} 个：{', '.join(wheels)}")
        rep.check("前轮命名 wheel_FL / wheel_FR", {"wheel_FL", "wheel_FR"} <= set(wheels))
        rep.check("车头朝 +Z（车长沿 Z）", s["size"][2] > s["size"][0], f"长 {s['size'][2]:.2f}、宽 {s['size'][0]:.2f}")
    if sub == "character":
        rep.check("有骨骼和动作", s["skins"] > 0 and bool(s["anims"]), f"{s['skins']} 套骨骼、动作：{', '.join(s['anims']) or '无'}")
    txt = rep.text()
    p = Path(path)
    (p.parent / f"{args.get('name') or p.stem}_check.txt").write_text(txt + "\n")
    return {"model": {**s, "subtype": sub, "budget_tris": budget}, "check": rep.dict(), "check_text": txt}


# ---------------------------------------------------------------- preview and quick edits

@tool("model_preview", "Draw a preview sheet of a GLB in a headless browser: three angles in its own materials, then "
      "wireframe, normals and vertex colours, with a ground grid and a 1.8 m figure for scale → <name>_preview.png "
      "next to the file. Also returns the interactive viewer page to open (drag to rotate, keys 1–5 switch views).",
      {"path": {"type": "string"}, "project": PROJ, "name": {"type": "string"}})
def model_preview(args):
    from . import web3d
    from .web_tools import serve, headless
    path = _resolve_glb(args)
    out = path.parent / f"{path.stem}_preview.png"
    with tempfile.TemporaryDirectory(prefix="gf_view_") as tmp:
        t = Path(tmp)
        shutil.copytree(web3d.TEMPLATE / "viewer", t / "viewer")
        web3d.vendor_three(t)
        shutil.copy2(path, t / "viewer" / "model.glb")
        with serve(t) as base:
            headless(base + "viewer/index.html?sheet=1&src=model.glb", screenshot=str(out), size=(1200, 720), gl=True,
                     budget_ms=20000, timeout=180)
    if not out.exists():
        raise RuntimeError("the preview page did not render")
    return {"sheet": str(out)}


@tool("model_override", "Quick edit of a GLB without re-running Blender: change named materials' colour (#rrggbb), "
      "roughness, metalness or emissive colour in place (edit layer 1). Saves a .bak copy first and re-checks the model. "
      "materials: {\"paint\": {\"color\": \"#5a6a48\", \"roughness\": 0.5}}. Use model_check to see material names.",
      {"path": {"type": "string"}, "project": PROJ, "name": {"type": "string"},
       "materials": {"type": "object"}}, required=["materials"])
def model_override(args):
    path = _resolve_glb(args)
    js, binc = read_glb(path)
    mats = {m.get("name"): m for m in js.get("materials", [])}
    changed, missing = [], []

    def lin(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    for name, ch in (args.get("materials") or {}).items():
        m = mats.get(name)
        if not m:
            missing.append(name)
            continue
        pbr = m.setdefault("pbrMetallicRoughness", {})
        if "color" in ch:
            a = pbr.get("baseColorFactor", [1, 1, 1, 1])[3]
            pbr["baseColorFactor"] = [round(v, 5) for v in lin(ch["color"])] + [a]
        if "roughness" in ch:
            pbr["roughnessFactor"] = float(ch["roughness"])
        if "metalness" in ch:
            pbr["metallicFactor"] = float(ch["metalness"])
        if "emissive" in ch:
            m["emissiveFactor"] = [round(v, 5) for v in lin(ch["emissive"])]
        changed.append(name)
    if missing:
        raise ValueError(f"no material named {', '.join(missing)}; materials: {', '.join(mats)}")
    shutil.copy2(path, path.with_suffix(".glb.bak"))
    write_glb(path, js, binc)
    pj = path.parent / f"{path.stem}_params.json"
    if pj.exists():
        meta = json.loads(pj.read_text())
        meta.setdefault("overrides", {}).update(args["materials"])
        write_json(pj, meta)
    chk = model_check({"path": str(path), "name": path.stem})
    return {"glb": str(path), "changed": changed, "backup": str(path.with_suffix(".glb.bak")), "check": chk["check"]}
