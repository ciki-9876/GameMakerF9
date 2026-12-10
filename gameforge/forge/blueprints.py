"""Blueprints (设计图纸): a feature, framework or system built in one project, packaged by the craftsman as a reusable
technical plan that any other project can take. Kept in the shared library next to the assets:

  library/blueprints/<id>/blueprint.json   name, summary, module, platform, genre, source project, files, docs, params,
                                           steps (how to wire it into another project), checks (how to know it works)
  library/blueprints/<id>/README.md        the plan in prose: what it does, how it is built, how to plug it in
  library/blueprints/<id>/files/<path>     copies of the code / design docs / specs, at their path in the project

Applying a blueprint copies its files into the target project at the same paths (never over a different file unless
told to) and hands back the steps; the craftsman then wires it up, rebuilds and runs QA."""
import datetime
import filecmp
import json
import re
import shutil
from pathlib import Path

from .core import WORKSHOP, write_json
from .tools import tool, PROJ
from . import library as L
from .modules import INFO as MODINFO

ALLOWED = ("code/", "design/", "specs/", "tests/", "data/")


def bdir():
    return L.LIB / "blueprints"


def _root(project):
    r = WORKSHOP / "projects" / project
    if not r.is_dir():
        raise ValueError(f"no project {project}")
    return r


def _slug(name):
    s = re.sub(r"[^a-z0-9]+", "_", str(name).lower()).strip("_")
    return s[:32] or "bp"


def _load(d):
    try:
        return json.loads((d / "blueprint.json").read_text())
    except (OSError, json.JSONDecodeError):
        return None


def items():
    d = bdir()
    out = [b for b in (_load(x) for x in sorted(d.iterdir()) if x.is_dir() and not x.name.startswith(".")) if b] if d.is_dir() else []
    return sorted(out, key=lambda b: b.get("updated", ""), reverse=True)


def get(bid):
    d = bdir() / str(bid)
    b = _load(d) if re.fullmatch(r"[a-z0-9_]+", str(bid)) else None
    if not b:
        raise ValueError(f"no blueprint {bid}")
    readme = d / "README.md"
    return {**b, "readme": readme.read_text(encoding="utf-8") if readme.exists() else ""}


def save(project, name, summary, module, files, readme, steps=(), checks=(), params=None, tags=(), title_en="", bid=None):
    root = _root(project)
    man = json.loads((root / "project.json").read_text()) if (root / "project.json").exists() else {}
    if module not in MODINFO:
        raise ValueError(f"unknown module {module}; one of {', '.join(MODINFO)}")
    files = [str(f).strip().lstrip("/") for f in files or [] if str(f).strip()]
    files = [re.sub(r"^projects/[a-z0-9_]+/", "", f) for f in files]
    if not files:
        raise ValueError("a blueprint needs the files that implement it (code/..., design/..., specs/...)")
    bad = [f for f in files if not f.startswith(ALLOWED) or ".." in f or not (root / f).is_file()]
    if bad:
        raise ValueError(f"files must exist in the project under {', '.join(ALLOWED)}: {', '.join(bad)}")
    if len(str(readme or "").strip()) < 80:
        raise ValueError("readme is too short: say what it does, how it is built, how to plug it in, what it depends on")
    if not steps:
        raise ValueError("steps: how to wire it into another project, one line each")
    bid = bid if bid and re.fullmatch(r"[a-z0-9_]+", bid) else f"{_slug(title_en or name)}_{datetime.datetime.now():%m%d%H%M%S}"
    d = bdir() / bid
    old = _load(d)
    if d.exists():
        shutil.rmtree(d / "files", ignore_errors=True)
    (d / "files").mkdir(parents=True, exist_ok=True)
    for f in files:
        dst = d / "files" / f
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / f, dst)
    (d / "README.md").write_text(str(readme).strip() + "\n", encoding="utf-8")
    now = L._now()
    b = {"id": bid, "name": str(name).strip()[:40], "summary": str(summary).strip()[:300], "module": module,
         "platform": man.get("platform", "godot"), "genre": man.get("genre", ""), "source": project,
         "source_title": man.get("title", project), "files": files, "steps": [str(s) for s in steps],
         "checks": [str(c) for c in checks or []], "params": params or {}, "tags": [str(t) for t in tags or []][:8],
         "created": (old or {}).get("created", now), "updated": now, "used_in": (old or {}).get("used_in", []),
         "version": (old or {}).get("version", 0) + 1}
    write_json(d / "blueprint.json", b)
    return b


def apply(bid, project, overwrite=False):
    b = get(bid)
    root = _root(project)
    src = bdir() / bid / "files"
    clash = [f for f in b["files"] if (root / f).exists() and not filecmp.cmp(root / f, src / f, shallow=False)]
    if clash and not overwrite:
        raise ValueError(f"these files already exist in {project} and differ: {', '.join(clash)}; merge by hand or pass overwrite=true")
    copied = []
    for f in b["files"]:
        dst = root / f
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / f, dst)
        copied.append(f)
    man_root = json.loads((root / "project.json").read_text()) if (root / "project.json").exists() else {}
    code = [f for f in copied if f.startswith("code/")]
    if code:
        from .modules import link
        link(project, b["module"], code)
    meta = _load(bdir() / bid)
    if project not in meta.get("used_in", []):
        meta.setdefault("used_in", []).append(project)
        write_json(bdir() / bid / "blueprint.json", meta)
    warn = []
    if b.get("platform") and man_root.get("platform", "godot") != b["platform"]:
        warn.append(f"图纸来自 {b['platform']} 项目，这个项目是 {man_root.get('platform', 'godot')}：代码要改写，不能直接用")
    return {"blueprint": bid, "copied": copied, "steps": b["steps"], "checks": b["checks"], "params": b["params"],
            "readme": b["readme"], "warnings": warn}


def remove(bid):
    d = bdir() / str(bid)
    if not _load(d):
        raise ValueError(f"no blueprint {bid}")
    trash = L.LIB / ".trash"
    trash.mkdir(parents=True, exist_ok=True)
    shutil.move(str(d), str(trash / f"bp_{bid}_{datetime.datetime.now():%Y%m%d%H%M%S}"))
    return {"removed": bid}


@tool("blueprint_save", "Save a feature / framework / system of this project as a 设计图纸 (blueprint) in the user's "
      "blueprint library, so other projects can reuse it. Before calling: make the code data-driven and free of "
      "project-specific names, and write a README (用途、结构、数据与参数、接入步骤、依赖、验收). files are project "
      "paths under code/, design/, specs/ (code that implements it, the design doc, sample data).",
      {"project": PROJ, "name": {"type": "string", "description": "中文名，如 多房间地图"},
       "title_en": {"type": "string", "default": "", "description": "short English name for the id, e.g. room map"},
       "summary": {"type": "string", "description": "一两句：它做什么、适合什么游戏"},
       "module": {"type": "string", "description": "module id: " + ", ".join(MODINFO)},
       "files": {"type": "array", "items": {"type": "string"}},
       "readme": {"type": "string", "description": "Markdown 技术方案"},
       "steps": {"type": "array", "items": {"type": "string"}, "description": "接入另一个项目的步骤，一步一行"},
       "checks": {"type": "array", "items": {"type": "string"}, "description": "接入后怎么验证（测试、QA 关）"},
       "params": {"type": "object", "description": "可调参数及默认值"},
       "tags": {"type": "array", "items": {"type": "string"}},
       "id": {"type": "string", "default": "", "description": "an existing blueprint id to save a new version of it"}},
      ["name", "summary", "module", "files", "readme", "steps"])
def t_save(args):
    b = save(args.get("project", ""), args["name"], args["summary"], args["module"], args.get("files"), args["readme"],
             args.get("steps") or [], args.get("checks") or [], args.get("params"), args.get("tags") or [],
             args.get("title_en", ""), args.get("id") or None)
    return {"saved": b["id"], "version": b["version"], "files": b["files"]}


@tool("blueprint_list", "Search the blueprint library (设计图纸: reusable features / systems saved from projects). Check it "
      "before building a system from scratch.",
      {"query": {"type": "string", "default": ""}, "module": {"type": "string", "default": ""},
       "platform": {"type": "string", "default": ""}})
def t_list(args):
    q, mod, plat = (args.get("query") or "").lower(), args.get("module") or "", args.get("platform") or ""
    out = []
    for b in items():
        if mod and b["module"] != mod or plat and b["platform"] != plat:
            continue
        if q and q not in json.dumps([b["name"], b["summary"], b["tags"], b["id"]], ensure_ascii=False).lower():
            continue
        out.append({k: b[k] for k in ("id", "name", "summary", "module", "platform", "genre", "source", "files", "version")})
    return {"blueprints": out}


@tool("blueprint_apply", "Copy a blueprint's files into a project (same paths) and get its plan: README, wiring steps, "
      "checks. Then do the steps (wire into the game, data into the design docs), rebuild, test and run QA.",
      {"project": PROJ, "id": {"type": "string"}, "overwrite": {"type": "boolean", "default": False}}, ["id"])
def t_apply(args):
    return apply(args["id"], args.get("project", ""), bool(args.get("overwrite")))
