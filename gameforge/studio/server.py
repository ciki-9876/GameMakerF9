"""游戏工坊 Studio: the web face of the game-production agent. Standard library only.

  ./gameforge/studio/start.sh            → http://localhost:8790

Serves the landing page at / (web/landing.html), the workshop single-page app at /studio (web/index.html), the projects folder read-only (/files/...), and a small JSON API:
  GET  /api/projects                      shelf: every project with cover, genre, QA seals, counts
  GET  /api/project/<p>                   everything the forge view shows (assets, docs, levels, QA, review images)
  GET  /api/state                         workshop level / XP / badges / recent jobs
  POST /api/forge   {title, title_en?, genre, brief, project?}   one-line brief → new game (streams every step)
  POST /api/rebuild {project, steps?}     rebuild a project (assets / levels / design / godot / qa)
  POST /api/agent   {project, message}    ask the agent (Claude Code or OpenCode, headless) to change something; streams its work
  POST /api/agent/stop                    stop the craftsman's current run
  GET  /api/health                        process start time, pid, whether code changed since; POST /api/restart restarts
                                          the panel as soon as it is idle (it also restarts itself after a code update)
  GET  /api/history/<p> · /api/history/<p>/<id>   chat-turn snapshots of the project's files; one snapshot's diff
  POST /api/rollback {project, id}        restore the project's files to a snapshot (current state saved first), rebuild
  GET  /api/cloud/<p>                     cloud interfaces: kinds, styles, adapters (configured or not), the project's jobs
  POST /api/cloud/job {project, kind, style, prompt, name, params}   write a provider-neutral job file
  POST /api/cloud/import {project, name}  check files dropped into cloud_jobs/<name>/ and copy them into assets/
  GET  /api/workbench/<p>                 asset workbench: style ramps, every character recipe with its colour slots, and
                                          every other asset with a form built from its recipe (props, VFX, UI, kit, sounds, music)
  POST /api/workbench/preview {project, name, colors, parts} | {project, id, values}   render the tweak into review/workbench/
  POST /api/workbench/apply   {project, name, colors, parts}   job: snapshot, write the recipe, re-render, re-import
  GET  /api/library                       asset library (all projects): items, type and use categories, projects
  GET  /api/library/offers/<p>            "add to library?" offers the craftsman made in this project
  POST /api/library/{suggest|add|dismiss|update|remove}   library edits (add copies files and recipe in)
  POST /api/library/use {id, project, overwrite?}   job: snapshot, copy the item and its recipe in, re-import
  GET  /api/library/docs                  every project's design docs, grouped by project (read live)
  GET  /api/probe                         AIGC 探针: every card, status counts, weekly briefs, current gaps
  POST /api/probe/{add|scan|update|brief|pick|convert}   探针 actions (add a link/keyword, scan GitHub+HN, edit a card,
                                          write the weekly brief, mark ticked cards 待深挖, open a case study)
  GET  /api/design/raw?project=&path=     a design doc's full text, for the whole-doc editor
  POST /api/design/doc {project, path, text}   job: snapshot, save the doc, lint, then the craftsman gets the diff and builds it
  POST /api/design/table {project, path, index, table, rows}   job: snapshot, rewrite one ```data block, lint, export, rebuild
  POST /api/agent/new_session {project}   start a new conversation (older pages)
  POST /api/agent {project, message, conv, module}   a turn in one conversation, optionally bound to a module
  GET  /api/chats/<p>[/<id>]              the project's conversations / one conversation's logged chat events
  POST /api/chats/{new, rename, bind, delete} {project, id, title, module}
  GET  /api/decisions/<p>                 the decisions waiting for the user (待你决定); answers go in as 【答复 Dxx】 messages
  GET  /api/memory/<p>; POST /api/memory {project, text}; /api/memory/note {project, text, kind}; /api/memory/forget
  GET  /api/modules/<p>                   modules with their docs, tables, assets, code; POST /api/modules/enable
  GET  /api/styles?platform=             art styles the workshop can make (forge/art_style.py); POST /api/style {project, style}
  GET  /api/code?project=&path=           a code/ file, read-only, for the module page
  GET  /api/blueprints[/<id>]             设计图纸 library; POST /api/blueprint/save {project, module} (job),
       /api/blueprint/apply {project, id} (job), /api/blueprint/remove {id}
  POST /api/run_local {project, bot?}     play on this Mac: Godot window, or the web build in the default browser
  POST /api/export {project, targets?}    release builds into projects/<p>/export/ (Godot: mac/windows/web; web: zip)
  GET  /api/settings · POST /api/settings  which backend/model the craftsman runs on, provider keys (returned masked)
  GET  /api/models                        providers and their tool-calling models (from OpenCode's catalog)
  POST /api/settings/test {model}         one tiny real request through OpenCode
  GET  /api/opencode/status · POST /api/opencode/install   the workspace's own pinned OpenCode (.tools/, fetched at launch)
  GET  /api/usage?project=p               tokens and cost: last run, per project, per model, total
  GET  /api/events?since=N                Server-Sent Events: every job event with a sequence number
Jobs run one at a time in a worker thread; every event is kept in memory so a reloaded page can catch up.
"""
import json
import mimetypes
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse, parse_qs

HERE = Path(__file__).resolve().parent
GF = HERE.parent
WORKSHOP = GF.parent
PROJECTS = WORKSHOP / "projects"
WEB = HERE / "web"
STATE = HERE / "studio_state.json"
sys.path.insert(0, str(GF))

from forge import tools as forge_tools  # noqa: E402
import agent_backends as AB  # noqa: E402
import history as HIST  # noqa: E402
import workbench as WB  # noqa: E402
from forge import library as LIBR  # noqa: E402
from forge import modules as MODS  # noqa: E402
from forge import memory as MEM  # noqa: E402
from forge import ledger as LEDGER, collab as COLLAB  # noqa: E402
from forge import blueprints as BP  # noqa: E402
from forge import art_style as ART  # noqa: E402
from forge import probe as PROBE  # noqa: E402
from forge import style_samples as SAMPLES  # noqa: E402
import chats as CH  # noqa: E402

forge_tools.load_all()


def code_mtime():
    """Newest change time of the panel's Python code: a server started before a pull keeps serving the old routes."""
    return max((f.stat().st_mtime for d in (HERE, GF / "forge") for f in d.glob("*.py")), default=0.0)


def web_mtime():
    """Newest change time of the page's files: an open page reloads itself when they change."""
    return max((f.stat().st_mtime for f in (HERE / "web").glob("*.*")), default=0.0)


STARTED_AT = time.time()
CODE_AT_START = code_mtime()

# ---------------------------------------------------------------- self-restart after a code update
# A panel started before `git pull` (or an edit by the craftsman) keeps serving the old routes. Instead of asking the user
# to restart server.py, the panel watches its own code: once it changed and stayed unchanged for a few seconds, it checks
# the new code imports cleanly (a child `server.py --check`), waits until no job, agent run or probe enrichment is
# running, and replaces itself with a fresh process on the same port (os.execv: same pid, same terminal). Open pages see
# the new start time on /api/health and reload themselves. STUDIO_AUTORELOAD=0 turns this off.
RESTART = {"pending": False, "broken": "", "seen": CODE_AT_START, "stable_since": 0.0, "forced": False,
           "lock": threading.Lock()}


def idle():
    return CURRENT.get("job") is None and JOBS.empty() and not CURRENT.get("proc") and not ENRICH.get("running")


def code_ok():
    """'' if the code on disk imports and starts cleanly, else the error tail (the old process keeps serving then)."""
    try:
        r = subprocess.run([sys.executable, str(HERE / "server.py"), "--check"], cwd=WORKSHOP, capture_output=True,
                           text=True, timeout=90, env={**os.environ, "STUDIO_NO_OPENCODE_FETCH": "1"})
    except Exception as e:
        return f"{type(e).__name__}: {e}"
    return "" if r.returncode == 0 and "STUDIO_CHECK_OK" in r.stdout else (r.stderr or r.stdout)[-800:] or "exit " + str(r.returncode)


def restart_now():
    """Replace this process with a fresh one running the code on disk. Holds the job lock so nothing is queued meanwhile."""
    with RESTART["lock"]:
        if not idle() and not RESTART.get("force_busy"):
            return False
        why = "代码已更新" if code_mtime() > CODE_AT_START + 1 else "按「重启」"
        emit(None, "server_restart", reason=why)
        print(f"游戏工坊 Studio：{why}，自动重启…", flush=True)
        time.sleep(0.3)                                   # let the event reach open pages
        try:
            if SERVER.get("srv"):
                SERVER["srv"].socket.close()             # free the port for the new process right away
        except Exception:
            pass
        os.execv(sys.executable, [sys.executable] + sys.argv)


def watch_tick(settle=3.0):
    """One look at the code on disk; restarts when it changed, settled, passes the check and nothing is running.
    Returns what it decided (for tests and logs)."""
    try:
        now = code_mtime()
    except OSError:
        return "error"
    if now > RESTART["seen"]:                             # still being edited / pulled: wait until it settles
        RESTART.update(seen=now, stable_since=time.time(), broken="")
        return "changing"
    changed = now > CODE_AT_START + 1
    if not (changed or RESTART["forced"]):
        return "same"
    if time.time() - RESTART["stable_since"] < settle:
        return "settling"
    RESTART["pending"] = True
    if RESTART["broken"]:
        return "broken"                                   # this version failed the check; a new edit clears it
    if not idle():
        return "busy"
    err = code_ok()
    if err:
        RESTART["broken"] = err
        print("游戏工坊 Studio：新代码没能通过启动检查，先继续用旧进程：\n" + err, flush=True)
        return "broken"
    restart_now()
    return "restart"


def watch_code(period=2.0):
    while True:
        time.sleep(period)
        watch_tick()


SERVER = {}

# ---------------------------------------------------------------- events + state

EVENTS, EV_LOCK, EV_COND = [], threading.Lock(), threading.Condition()
JOBS = queue.Queue()
CURRENT = {"job": None}

XP = {"asset": 15, "doc": 5, "level": 40, "gate": 20, "qa_all": 150, "project": 100, "agent": 30}
BADGES = {
    "first_spark": ("第一缕火", "第一次开炉", "spark"),
    "first_hero": ("主角登场", "第一个角色出炉", "hero"),
    "composer": ("作曲家", "第一首曲子写好", "note"),
    "level_smith": ("关卡匠", "第一关全程可通关", "flag"),
    "all_seals": ("九印齐全", "验收九道关全部通过", "seal"),
    "two_worlds": ("双界旅人", "做过两种题材的游戏", "worlds"),
    "collaborator": ("搭档", "第一次让工匠帮你改东西", "chat"),
    "prolific": ("多产", "工坊里有 3 款游戏", "shelf"),
}


def load_state():
    if STATE.exists():
        try:
            return json.loads(STATE.read_text())
        except json.JSONDecodeError:
            pass
    return {"xp": 0, "badges": [], "sessions": {}, "forged": 0}


S = load_state()


def save_state():
    STATE.write_text(json.dumps(S, ensure_ascii=False, indent=1))


def level_of(xp):
    lv, need, left = 1, 200, xp
    while left >= need:
        left -= need
        lv += 1
        need = int(need * 1.35)
    return {"level": lv, "into": left, "need": need}


JOB_CONV = {}      # job → (project, conversation id) for craftsman turns: their chat events are kept per conversation
DONE = {}          # job → its agent_done event data (did the turn fail or get stopped), for the handoff


def emit(job, typ, **data):
    conv = JOB_CONV.get(job)
    if conv:
        data.setdefault("conv", conv[1])
    with EV_LOCK:
        ev = {"seq": len(EVENTS) + 1, "t": round(time.time(), 2), "job": job, "type": typ, **data}
        EVENTS.append(ev)
    with EV_COND:
        EV_COND.notify_all()
    if conv and typ in CH.CHAT_TYPES:
        CH.log(conv[0], conv[1], ev)
    if typ == "agent_tool":                      # the busy receipt and status bar say what the craftsman is doing now
        CURRENT["step"] = (data.get("name", ""), data.get("file", ""), time.time())
    elif typ == "agent_done":
        DONE[job] = data
    return ev


def sess_get(p, backend):
    """The backend session to resume: the current conversation's, or the project's old single session."""
    c = CURRENT.get("conv")
    if c and c[0] == p:
        try:
            return CH.get(p, c[1]).get(backend)
        except ValueError:
            return None
    return (S["sessions"] if backend == "claude" else S.get("oc_sessions", {})).get(p)


def sess_set(p, backend, sid):
    c = CURRENT.get("conv")
    if c and c[0] == p:
        try:
            CH.update(p, c[1], **{backend: sid})
            return
        except ValueError:
            pass
    if backend == "claude":
        S["sessions"][p] = sid
    else:
        S.setdefault("oc_sessions", {})[p] = sid
    save_state()


def conversations(p):
    return CH.all(p, {"claude": S["sessions"].get(p), "opencode": S.get("oc_sessions", {}).get(p)})


def gain(job, kind, n=1, why=""):
    if job.startswith("rebuild") and kind != "qa_all":   # XP is for making new things, not for pressing rebuild again
        return
    S["xp"] += XP.get(kind, 0) * n
    emit(job, "xp", amount=XP.get(kind, 0) * n, why=why, **level_of(S["xp"]))
    save_state()


def badge(job, key):
    if key in S["badges"] or key not in BADGES:
        return
    S["badges"].append(key)
    t, d, icon = BADGES[key]
    emit(job, "badge", key=key, title=t, desc=d, icon=icon)
    save_state()


# ---------------------------------------------------------------- project views

def rel(p):
    return "/files/" + str(Path(p).relative_to(PROJECTS))


def manifest(p):
    from forge.godot_tools import manifest as m
    return m(p)


def project_card(p):
    root = PROJECTS / p
    m = manifest(p)
    qa = json.loads((root / "review" / "qa.json").read_text()) if (root / "review" / "qa.json").exists() else None
    cover = None
    for c in ("review/shots/title.png", "review/s3_title_3x.png", "review/p1_scene_3x.png", "review/assets_board.png"):
        if (root / c).exists():
            cover = rel(root / c)
            break
    assets = [d for d in (root / "assets").iterdir() if d.is_dir()] if (root / "assets").exists() else []
    docs = list((root / "design").rglob("*.md")) if (root / "design").exists() else []
    return {"id": p, "title": m.get("title", p), "title_en": m.get("title_en", ""), "genre": m.get("genre"),
            "platform": m.get("platform", "godot"), "brief": m.get("brief", ""), "cover": cover, "assets": len(assets), "docs": len(docs),
            "qa": {"passed": qa["passed"], "ok": sum(g["ok"] for g in qa["gates"]), "total": len(qa["gates"])} if qa else None,
            "updated": max((f.stat().st_mtime for f in root.rglob("*.json") if "godot" not in f.parts and "web" not in f.parts), default=0)}


def sprite_info(folder):
    folder = Path(folder)
    meta = folder / f"{folder.name}.json"
    png = folder / f"{folder.name}.png"
    if not (meta.exists() and png.exists()):
        return None
    try:
        m = json.loads(meta.read_text())
    except json.JSONDecodeError:
        return None
    return {"png": rel(png), "cell": m.get("cell"), "origin": m.get("origin"), "anims": m.get("anims", []),
            "dirs": m.get("dirs", [])}


def asset_view(root, d):
    kind = "sprite"
    if d.name == "sfx":
        sounds = sorted(f for f in d.glob("*.wav"))
        return {"name": "sfx", "kind": "audio", "sounds": [{"name": f.stem, "url": rel(f), "music": f.stem.startswith("music")}
                                                          for f in sounds]}
    chk = next(iter(sorted(d.glob("*_check.txt"))), None)
    ok = None
    if chk:
        txt = chk.read_text()
        ok = "[FAIL]" not in txt
    sp = sprite_info(d)
    imgs = [rel(f) for f in sorted(d.glob("*.png")) if "_4x" not in f.name and "_8x" not in f.name][:24]
    if d.name.startswith("fx_"):
        kind = "vfx"
    elif d.name.endswith("_ui"):
        kind = "ui"
    elif d.name.endswith("_kit"):
        kind = "tiles"
    elif sp and any(a["name"].startswith(("run", "walk", "attack", "idle_s", "idle_e")) for a in sp["anims"]) and len(sp["anims"]) > 2:
        kind = "character"
    else:
        kind = "prop"
    preview = next((rel(f) for f in (d / f"{d.name}_4x.png", d / f"{d.name}.png", d / "kit_board.png", d / "_mockup.png",
                                     d / "parallax_mid.png", d / "terrain.png") if f.exists()), imgs[0] if imgs else None)
    return {"name": d.name, "kind": kind, "ok": ok, "sprite": sp, "preview": preview, "images": imgs,
            "check": chk.read_text()[:2000] if chk else ""}


TEMPLATES = {}


def column_options(p):
    """Choices for table cells that the design docs pin down: ```schema enum lists and cross-table refs (the keys of the
    referenced table). The docs reader edits these columns with a dropdown; other repetitive columns are guessed there."""
    try:
        from forge.numbers import scan
        S = scan(p)
    except Exception:
        return {}
    out = {}
    for table, sch in (S.get("schemas") or {}).items():
        for col, rule in (sch or {}).items():
            if not isinstance(rule, dict):
                continue
            if isinstance(rule.get("enum"), list):
                out.setdefault(table, {})[col] = {"options": [str(x) for x in rule["enum"]], "source": "enum"}
            elif rule.get("ref"):
                rt, _, rc = str(rule["ref"]).partition(".")
                t = S["tables"].get(rt)
                if t and isinstance(t.get("rows"), list):
                    keys = [str(r.get(rc or t["key"])) for r in t["rows"] if isinstance(r, dict) and r.get(rc or t["key"]) is not None]
                    out.setdefault(table, {})[col] = {"options": keys, "source": "ref", "ref": rule["ref"],
                                                       "list": rule.get("type") == "list"}
    return out


def project_view(p):
    from forge.design import load_all
    root = PROJECTS / p
    if not root.exists():
        return None
    v = project_card(p)
    v["manifest"] = manifest(p)
    A = root / "assets"
    v["asset_list"] = [asset_view(root, d) for d in sorted(A.iterdir()) if d.is_dir()] if A.exists() else []
    docs = []
    for d in load_all(p):
        m = d["meta"]
        docs.append({"id": m.get("id"), "title": m.get("title"), "type": m.get("type"), "status": m.get("status"),
                     "links": d["links"], "chars": d["chars"], "tables": [t["table"] for t in d["data"]],
                     "path": str(Path(d["path"]).relative_to(root)), "body": d["body"][:40000],
                     "data": [{"table": t["table"], "key": t["key"], "mode": t["mode"], "fmt": t["fmt"], "rows": t["rows"]} for t in d["data"]]})
    v["design"] = docs
    v["column_options"] = column_options(p)
    v["platform"] = v["manifest"].get("platform", "godot")
    sid = ART.get(p)
    v["art_style"] = {"id": sid, "label": ART.STYLES[sid]["label"], "icon": ART.STYLES[sid]["icon"]} if sid else None
    try:                                         # project invariants (phase B): the head shows「守住不变量」when any
        from forge import invariants as INVS
        v["invariants"] = sum(1 for r in INVS.rows(p) if r.get("status", "active") == "active")
    except Exception:
        v["invariants"] = 0
    if v["platform"] == "web" and (root / "web" / "index.html").exists():
        v["play_url"] = f"/play/{p}/"
    v["exports"] = exports_of(p)
    if v["platform"] != "web":
        v["templates"] = TEMPLATES.get("st") or TEMPLATES.setdefault("st", call("godot_templates"))
    v["tasks"] = next((t["rows"] for d in load_all(p) for t in d["data"] if t["table"] == "tasks"), [])
    gd = root / "godot" / "data"
    lv = json.loads((gd / "levels.json").read_text()) if (gd / "levels.json").exists() else None
    routes = json.loads((gd / "routes.json").read_text()) if (gd / "routes.json").exists() else {}
    traces = {r["name"]: r.get("trace", []) for r in routes.get("levels", [])}
    if lv and isinstance(lv, dict) and "levels" in lv:
        v["levels"] = [{**l, "trace": traces.get(l["name"], [])} for l in lv["levels"]]
    elif (gd / "rooms.json").exists():
        rooms = json.loads((gd / "rooms.json").read_text())
        v["rooms"] = rooms.get("rows") or rooms.get("rooms") or rooms if isinstance(rooms, dict) else rooms
    for n in ("enemies", "player", "strings"):
        f = gd / f"{n}.json"
        if f.exists():
            d = json.loads(f.read_text())
            v[n] = d.get("rows", d) if isinstance(d, dict) else d
    kit = v["manifest"].get("side_kit")
    if kit and (A / kit / "side_kit.json").exists():
        v["side_kit"] = {"meta": json.loads((A / kit / "side_kit.json").read_text()),
                         "base": rel(A / kit)}
    for f in ("qa.json", "build.json"):
        if (root / "review" / f).exists():
            v[f.split(".")[0]] = json.loads((root / "review" / f).read_text())
    if v.get("qa"):     # reports written before gates carried their criteria: fill them in from the gate table
        from forge.qa import GATE_INFO
        for g in v["qa"].get("gates", []):
            crit, proc = GATE_INFO.get(g["gate"], ([], []))
            g.setdefault("criteria", crit)
            g.setdefault("process", proc)
    v["review"] = [rel(f) for f in sorted((root / "review").rglob("*.png"), key=lambda f: -f.stat().st_mtime)
                   if "godot_frames" not in f.parts and "_4x" not in f.name][:40] if (root / "review").exists() else []
    dlg = root / "godot" / "data" / "dialogue"
    v["dialogue"] = [json.loads(f.read_text()) | {"id": f.stem} for f in sorted(dlg.glob("*.json"))] if dlg.exists() else []
    v["session"] = S["sessions"].get(p)
    v["oc_session"] = S.get("oc_sessions", {}).get(p)
    return v


# ---------------------------------------------------------------- jobs

def call(tool_name, /, **args):        # positional-only: tools that take a "name" argument pass it as a keyword
    return forge_tools.TOOLS[tool_name]["handler"](args)


def slug(title_en, title):
    s = re.sub(r"[^a-z0-9]+", "_", (title_en or "").lower()).strip("_")
    if not s or not s[0].isalpha():
        s = "game_" + str(int(time.time()))[-6:]
    base, i = s, 2
    while (PROJECTS / s).exists():
        s, i = f"{base}_{i}", i + 1
    return s


STAGES = [("concept", "构思", "愿景、系统与故事落成文稿"), ("art", "美术", "角色、道具、特效、界面、场景"),
          ("audio", "声音", "音效与配乐"), ("levels", "关卡", "生成关卡并逐跳模拟验证"),
          ("design", "文稿", "对白编译、数据导出、文稿检查"), ("engine", "工程", "组装 Godot 工程并导入资源"),
          ("qa", "验收", "九道关：资产、引用、文稿、设计审查、对白、关卡、数值、引擎、试玩")]


def run_build(job, project, steps=("concept", "art", "audio", "levels", "design", "engine", "qa"), created=None, planned=False):
    from forge import project as fp, qa
    m = manifest(project)
    plat = m.get("genre") == "platformer"
    if not planned:
        emit(job, "plan", project=project, stages=[{"id": a, "name": b, "desc": c} for a, b, c in STAGES if a in steps or (a == "qa" and "invariants" in steps)])
    if "concept" in steps:
        emit(job, "stage", stage="concept", state="run")
        for c in created or [x["path"] for x in project_view(project)["design"]]:
            emit(job, "item", stage="concept", kind="doc", name=Path(c).stem, path=str(c))
            gain(job, "doc")
            time.sleep(0.05)
        emit(job, "stage", stage="concept", state="done")
    if "art" in steps or "audio" in steps:
        emit(job, "stage", stage="art", state="run")
        root = PROJECTS / project

        def on_item(kind, name, rep, folder):
            st = "audio" if kind in ("sound", "music") else "art"
            if st == "audio" and not CURRENT.get("audio_started"):
                emit(job, "stage", stage="art", state="done")
                emit(job, "stage", stage="audio", state="run")
                CURRENT["audio_started"] = True
            info = {"kind": kind, "name": name, "ok": rep.passed if rep else True}
            if kind in ("sound", "music"):
                info["url"] = rel(Path(folder) / f"{name}.wav")
            else:
                info["asset"] = asset_view(root, Path(folder))
            emit(job, "item", stage=st, **info)
            gain(job, "asset")
            if kind == "character":
                badge(job, "first_hero")
            if kind == "music":
                badge(job, "composer")
        CURRENT["audio_started"] = False
        r = fp.project_build({"project": project, "steps": ["assets"], "_on_item": on_item})
        emit(job, "stage", stage="audio", state="done", check=r["check"]["passed"])
        board = (root / "review" / "assets_board.png")
        if board.exists():
            emit(job, "item", stage="audio", kind="board", name="assets_board", url=rel(board) + f"?t={int(time.time())}")
    if "levels" in steps:
        emit(job, "stage", stage="levels", state="run")
        if plat:
            mv = call("movement_check", project=project)
            emit(job, "item", stage="levels", kind="feel", name="手感对标", ok=mv["check"]["passed"],
                 metrics={k: mv["metrics"][k] for k in ("full_jump_px", "full_jump_bodies", "run_jump_px", "coyote_frames", "buffer_frames", "max_step_tiles", "max_gap_tiles")})
            specs = m.get("levels")
            lv = call("platformer_levels", project=project, **({"levels": specs} if specs else {}))
            for l in lv["levels"]:
                emit(job, "item", stage="levels", kind="level", name=l["name"], par=l["par_s"], difficulty=l["difficulty"],
                     coins=l["coins"], enemies=l["enemies"], ok=lv["check"]["passed"])
                gain(job, "level")
            if lv["check"]["passed"]:
                badge(job, "level_smith")
            emit(job, "item", stage="levels", kind="image", name="preview", url=rel(lv["preview"]) + f"?t={int(time.time())}")
        else:
            emit(job, "item", stage="levels", kind="note", name={
                "towerdef": "地图和波次由设计文稿 LEVEL-MAPS、DATA-WAVES 定义，验收时让机器人逐图实打",
                "cards": "战斗编排由设计文稿 DATA-FIGHTS 定义，验收时让机器人各打 40 局算胜率",
                "custom": "关卡由你和工匠一起写在 code/ 里，验收时跑你的测试和机器人",
            }.get(m.get("genre"), "房间由设计文稿 LEVEL-ROOMS 定义，验收时检查"))
        emit(job, "stage", stage="levels", state="done")
    if "design" in steps:
        emit(job, "stage", stage="design", state="run")
        if m.get("genre") in ("towerdef", "cards", "custom") and not list((PROJECTS / project / "design").rglob("*.dlg")):
            pass                              # no dialogue scripts yet: nothing to compile
        else:
            sc = call("story_compile", project=project)
            emit(job, "item", stage="design", kind="story", name="对白", ok=sc["check"]["passed"], flags=sc.get("flags_set", []))
        ex = call("design_export", project=project)
        for t, n in ex["tables"].items():
            emit(job, "item", stage="design", kind="table", name=t, rows=n)
        call("design_index", project=project)
        dl = call("design_lint", project=project)
        emit(job, "item", stage="design", kind="lint", name="文稿检查", ok=dl["check"]["passed"], detail=dl["check_text"])
        if plat:
            call("platformer_levels", project=project, check_only=True)
        emit(job, "stage", stage="design", state="done")
    if "engine" in steps and manifest(project).get("platform") == "web":
        emit(job, "stage", stage="engine", state="run")
        w = call("web_new", project=project)
        emit(job, "item", stage="engine", kind="engine", name="网页版", files=sum(w["files"].values()), genre=w["genre"])
        emit(job, "item", stage="engine", kind="import", name="精灵与数据", ok=w["check"]["passed"], files=w["sprites"] + w["data_files"])
        emit(job, "stage", stage="engine", state="done")
    elif "engine" in steps:
        emit(job, "stage", stage="engine", state="run")
        g = call("godot_new", project=project)
        emit(job, "item", stage="engine", kind="engine", name="Godot 工程", files=g["copied"], genre=g["genre"])
        imp = call("godot_import", project=project)
        emit(job, "item", stage="engine", kind="import", name="导入资源", ok=imp["check"]["passed"], files=imp["copied"])
        emit(job, "stage", stage="engine", state="done")
    if "invariants" in steps:                      # every invariant, slow ones included (the head's button)
        emit(job, "stage", stage="qa", state="run")
        from forge import invariants as INVS
        res = INVS.check(project, "all")
        for x in res["results"]:
            emit(job, "gate", stage="qa", gate=f"不变量 {x['id']}", ok=x["ok"] is not False, skipped=x["ok"] is None,
                 detail=f"{x['statement']}：{x['detail']}" + (f"（证据 {x['evidence']}）" if x["evidence"] else ""), seconds=0,
                 criteria=[x["statement"]], process=[f"{x['tier']} 级，invariant_check"], items=[])
        if not res["results"]:
            emit(job, "log", text="还没有登记项目不变量：结论被接受后让工匠用 invariant_add 登记")
        emit(job, "stage", stage="qa", state="done", passed=res["passed"])
    if "qa" in steps:
        emit(job, "stage", stage="qa", state="run")

        def on_gate(ev, data):
            if ev == "gate_start":
                emit(job, "gate_start", stage="qa", gate=data["gate"])
            else:
                emit(job, "gate", stage="qa", gate=data["gate"], ok=data["ok"], detail=data["detail"], seconds=data["seconds"],
                     bots=data.get("bots"), skipped=data.get("skipped", False), criteria=data.get("criteria", []),
                     process=data.get("process", []), items=data.get("items", []))
                if data["ok"]:
                    gain(job, "gate")
        qa.LISTENERS.append(on_gate)
        try:
            r = call("qa_report", project=project)
        finally:
            qa.LISTENERS.remove(on_gate)
        emit(job, "stage", stage="qa", state="done", passed=r["passed"])
        if r["passed"]:
            gain(job, "qa_all", why="九道关全过")
            badge(job, "all_seals")
        shots(job, project)


def shots(job, project):
    """Title + gameplay frames for the shelf cover (Godot: a small window for a few seconds; web: headless browser)."""
    root = PROJECTS / project
    out = root / "review" / "shots"
    out.mkdir(parents=True, exist_ok=True)
    if manifest(project).get("platform") == "web":
        try:
            r = call("web_screenshot", project=project, at=[2], query="mute=1", name="title")
            if r["shots"]:
                shutil.copy2(r["shots"][0], out / "title.png")
            r = call("web_screenshot", project=project, at=[3, 8, 14], query="bot=1", name="play")
            for i, f in enumerate(r["shots"], 1):
                shutil.copy2(f, out / f"play_{i}.png")
            emit(job, "item", stage="qa", kind="shots", name="截图", urls=[rel(f) + f"?t={int(time.time())}" for f in sorted(out.glob("*.png")) if f.name == "title.png" or re.fullmatch(r"play_\d\.png", f.name)])
        except Exception as e:
            emit(job, "log", text=f"截图失败：{e}")
        return
    try:
        r = call("godot_screenshot", project=project, frames=90, every=89)
        if r["frames"]:
            shutil.copy2(r["frames"][-1], out / "title.png")
        r = call("godot_screenshot", project=project, frames=300, every=100, bot=True)
        for i, f in enumerate(r["frames"][1:], 1):
            shutil.copy2(f, out / f"play_{i}.png")
        emit(job, "item", stage="qa", kind="shots", name="截图", urls=[rel(f) + f"?t={int(time.time())}" for f in sorted(out.glob("*.png"))])
    except Exception as e:
        emit(job, "log", text=f"截图失败：{e}")


def job_forge(job, req):
    title = req.get("title") or "无名之作"
    project = req.get("project") or slug(req.get("title_en"), title)
    genre = req.get("genre", "platformer")
    emit(job, "status", text=f"开炉：《{title}》", project=project)
    r = call("project_new", project=project, title=title, title_en=req.get("title_en") or title, genre=genre,
             platform=req.get("platform") or "godot", brief=req.get("brief", ""), tagline=req.get("tagline") or req.get("brief", "")[:14],
             tagline_en=req.get("tagline_en") or req.get("title_en") or title)
    if genre == "platformer" and not manifest(project).get("levels"):
        mp = PROJECTS / project / "project.json"
        mm = json.loads(mp.read_text())
        mm["levels"] = [
            {"name": "level_1", "title": "第一段", "title_en": "Part One", "seed": int(time.time()) % 97 + 1,
             "pacing": [0, 0, 1, 1, 2, 2, 2, 3], "intro": "keeper_intro", "npc": {"sprite": "keeper", "dialogue": "keeper_intro"}},
            {"name": "level_2", "title": "第二段", "title_en": "Part Two", "seed": int(time.time()) % 89 + 2, "pacing": [1, 2, 3, 3, 4, 4, 5, 5]},
            {"name": "level_3", "title": "第三段", "title_en": "Part Three", "seed": int(time.time()) % 83 + 3, "pacing": [3, 4, 5, 5, 6, 6, 7, 7]}]
        mp.write_text(json.dumps(mm, ensure_ascii=False, indent=2))
    badge(job, "first_spark")
    S["forged"] = S.get("forged", 0) + 1
    if req.get("brief"):
        emit(job, "plan", project=project, stages=[{"id": a, "name": b, "desc": c} for a, b, c in STAGES])
        emit(job, "stage", stage="concept", state="run")
        c = call("project_concept", project=project, brief=req["brief"])
        emit(job, "item", stage="concept", kind="concept", name="离线构思", theme=c["theme"], levels=c["levels"], hero=c["hero"])
        if req.get("custom", True):
            emit(job, "status", text="工匠正按你的描述定制主角、场景、音乐和故事", project=project)
            run_agent(job, project, f"按需求定制《{title}》：{req.get('brief')}",
                       load_prompt("concept").format(p=project, title=title, brief=req.get("brief"), genre=genre,
                                             theme_line=THEME_LINE.get(genre, "project.json 不动。")), remember=False)
            m2 = manifest(project)
            if m2.get("side_theme") != c["theme"] or [l.get("title") for l in m2.get("levels", [])] != c["levels"]:
                emit(job, "item", stage="concept", kind="concept", name="工匠定制", theme=m2.get("side_theme"),
                     levels=[l.get("title") for l in m2.get("levels", [])])
    run_build(job, project, created=r["created"], planned=bool(req.get("brief")))
    gain(job, "project", why="一款新游戏出炉")
    genres = {manifest(p.name).get("genre") for p in PROJECTS.iterdir() if p.is_dir()}
    if len(genres) >= 2:
        badge(job, "two_worlds")
    if sum(1 for p in PROJECTS.iterdir() if p.is_dir()) >= 3:
        badge(job, "prolific")
    return project






THEME_LINE = {"platformer": "project.json：side_theme 从 meadow(黄昏草地) ruins(青色遗迹) storm(雨夜海崖) snow(雪山清晨) desert(正午沙漠) "
                            "cavern(紫色洞窟) 里选最贴切的一个；levels 里每关的 title / title_en 改成这个世界里的地名，其余字段不动。",
              "topdown": "project.json 不动；房间名在 design/ 的关卡文稿里改显示名即可。",
              "towerdef": "project.json：td_theme 从 meadow(草地) desert(沙漠) snow(雪地) crypt(地穴) 里选最贴切的一个；地图名在 design/level/ 的 maps 表 title/title_en 里改。",
              "cards": "project.json 不动；战斗名在 design/content/data-fights.md 的 title/title_en 里改，敌人和牌的名字在各自的数据表里改。"}


PROMPTS = HERE / "prompts"


def load_prompt(name):
    """The craftsman's system prompts live in studio/prompts/<name>.md (agent, concept, pro), read on every run and
    shared by both backends: Claude Code gets them through --append-system-prompt, OpenCode as an instructions file."""
    return (PROMPTS / f"{name}.md").read_text(encoding="utf-8")


IMG_RE = re.compile(r"(?:/[^\s\"'`]*?)?projects/([a-z0-9_]+)/([^\s\"'`)]+?\.(?:png|gif))")


def _images(job, p, text):
    """Pictures the agent made or mentions (asset previews, screenshots) go to the chat as image cards."""
    seen = CURRENT.setdefault("seen_img", set())
    urls = []
    for proj, rest in IMG_RE.findall(text or ""):
        f = PROJECTS / proj / rest
        if proj == p and f.exists() and str(f) not in seen and "godot/" not in rest[:6]:
            seen.add(str(f))
            if "godot_frames" in rest:    # frames get overwritten by the next capture: keep this one for the chat
                keep = PROJECTS / p / "review" / "chat" / f"{job}_{f.name}"
                keep.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, keep)
                f = keep
            urls.append(rel(f) + f"?t={int(f.stat().st_mtime)}")
    if urls:
        emit(job, "agent_image", urls=urls[:8])


def run_claude(job, p, msg, system, resume=None, remember=True):
    """Run Claude Code headless in the workshop and stream what it does as agent_* events."""
    exe = AB.claude_exe() or "claude"
    cmd = [exe, "-p", msg, "--output-format", "stream-json", "--verbose",
           "--mcp-config", str(WORKSHOP / ".mcp.json"), "--permission-mode", "acceptEdits",
           "--allowedTools", "mcp__gameforge", "Read", "Edit", "Write", "Glob", "Grep", "Bash(./gameforge/forge.sh:*)",
           "--append-system-prompt", system]
    if resume:
        cmd += ["--resume", resume]
    emit(job, "agent_start", project=p, message=(CURRENT.get("display") or msg) if remember else "", backend="claude", model="Claude Code",
         module=CURRENT.get("module"))
    try:
        proc = subprocess.Popen(cmd, cwd=WORKSHOP, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                env={**os.environ, "CLAUDE_STUDIO": "1"})
    except FileNotFoundError:
        emit(job, "agent_text", text="找不到 claude 命令行。请先安装 Claude Code，面板里的其他功能不受影响。")
        emit(job, "agent_done", text="", error=True)
        return False
    CURRENT["proc"] = proc
    CURRENT["seen_img"] = set()
    ok = False
    for line in proc.stdout:
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        t = ev.get("type")
        if t == "assistant":
            for c in ev.get("message", {}).get("content", []):
                if c.get("type") == "text" and c["text"].strip():
                    emit(job, "agent_text", text=c["text"])
                    _images(job, p, c["text"])
                elif c.get("type") == "tool_use":
                    inp = c.get("input", {})
                    emit(job, "agent_tool", name=c.get("name", "").replace("mcp__gameforge__", ""),
                         file=str(inp.get("file_path", "")).replace(str(WORKSHOP) + "/", ""),
                         input=json.dumps(inp, ensure_ascii=False)[:300])
        elif t == "user":
            for c in ev.get("message", {}).get("content", []) if isinstance(ev.get("message", {}).get("content"), list) else []:
                if c.get("type") == "tool_result":
                    body = c.get("content")
                    text = body if isinstance(body, str) else " ".join(x.get("text", "") for x in body or [] if isinstance(x, dict))
                    emit(job, "agent_result", ok=not c.get("is_error") and '"passed": false' not in text, text=text[:400])
                    _images(job, p, text)
        elif t == "result":
            if ev.get("session_id") and remember:
                sess_set(p, "claude", ev["session_id"])
                save_state()
            ok = not ev.get("is_error", False)
            res = str(ev.get("result", ""))
            if ev.get("is_error") and any(k in res.lower() for k in ("authenticate", "login", "oauth", "api key")):
                emit(job, "agent_text", text="工匠暂时连不上 Claude：这台电脑上的 Claude Code 登录过期了。在终端运行 claude，输入 /login 登录后就能用；"
                                              "这次先按离线构思继续锻造。")
            u = ev.get("usage") or {}
            model = next(iter(ev.get("modelUsage") or {}), "claude")
            tok = {"input": (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0),
                   "output": u.get("output_tokens") or 0, "cache_read": u.get("cache_read_input_tokens") or 0,
                   "cache_write": u.get("cache_creation_input_tokens") or 0}
            AB.record({"job": job, "project": p, "backend": "claude", "model": model, "turns": ev.get("num_turns"),
                       "cost": ev.get("total_cost_usd"), "error": bool(ev.get("is_error")), **tok})
            emit(job, "agent_done", text=ev.get("result", ""), cost=ev.get("total_cost_usd"), turns=ev.get("num_turns"),
                 error=ev.get("is_error", False), backend="claude", model=model, tokens=tok)
    proc.wait()
    err = proc.stderr.read()
    if proc.returncode and err:
        emit(job, "agent_text", text="（工匠遇到问题）" + err[-600:])
    CURRENT["proc"] = None
    return ok


def run_agent(job, p, msg, system, resume=False, remember=True, purpose="agent"):
    """Run the craftsman on the backend chosen in Settings. Claude Code stays the default and behaves exactly as before."""
    cfg = AB.load()
    if cfg["backend"] == "opencode":
        model = (purpose == "concept" and cfg.get("concept_model")) or cfg.get("model") or AB.DEFAULT_OC_MODEL
        return run_opencode(job, p, msg, system, model, resume=sess_get(p, "opencode") if resume else None,
                            remember=remember)
    CURRENT.pop("stopped", None)
    ok = run_claude(job, p, msg, system, resume=sess_get(p, "claude") if resume else None, remember=remember)
    if CURRENT.pop("stopped", False):
        emit(job, "agent_done", text="", error=True, stopped=True, backend="claude", model="Claude Code")
    return ok


def run_opencode(job, p, msg, system, model, resume=None, remember=True):
    """Run OpenCode headless (`opencode run --format json`) and map its events onto the same agent_* events."""
    CURRENT.pop("stopped", None)
    emit(job, "agent_start", project=p, message=(CURRENT.get("display") or msg) if remember else "", backend="opencode", model=model,
         module=CURRENT.get("module"))
    exe = AB.opencode_exe()
    if not exe:
        emit(job, "agent_text", text="找不到 opencode 命令行。在设置里切回 Claude Code，或先安装 OpenCode。")
        emit(job, "agent_done", text="", error=True, backend="opencode", model=model)
        return False
    if AB.missing_key(model):
        emit(job, "agent_text", text=AB.missing_key(model))
        emit(job, "agent_done", text="", error=True, backend="opencode", model=model)
        return False
    info = AB.model_info(model)
    if info and not info.get("vision"):
        system += "\n（当前模型看不了图片：要检查美术时读 *_check.txt 和 qa_report 的文字结果，不要用 Read 打开 PNG。）"
    sysfile = AB.system_file(job, system)
    proc = subprocess.Popen(AB.oc_command(msg, model, resume), cwd=WORKSHOP, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, env=AB.oc_env(model, sysfile), start_new_session=True)
    CURRENT["proc"] = proc
    CURRENT["seen_img"] = set()
    errbuf = []
    threading.Thread(target=lambda: errbuf.extend(proc.stderr), daemon=True).start()   # keep stderr from filling up
    sid, steps, last_text, err = None, 0, "", None
    tok = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0, "reasoning": 0}
    cost = 0.0
    for line in proc.stdout:
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        sid = ev.get("sessionID") or sid
        t, part = ev.get("type"), ev.get("part") or {}
        if t == "text" and part.get("text", "").strip():
            last_text = part["text"]
            emit(job, "agent_text", text=part["text"])
            _images(job, p, part["text"])
        elif t == "tool_use":
            st = part.get("state") or {}
            inp = st.get("input") or {}
            name = part.get("tool", "")
            name = name[len("gameforge_"):] if name.startswith("gameforge_") else AB.OC_TOOL_NAMES.get(name, name)
            emit(job, "agent_tool", name=name, file=str(inp.get("filePath") or inp.get("file_path") or "").replace(str(WORKSHOP) + "/", ""),
                 input=json.dumps(inp, ensure_ascii=False)[:300])
            out = str(st.get("output") or st.get("error") or "")
            emit(job, "agent_result", ok=st.get("status") == "completed" and '"passed": false' not in out, text=out[:400])
            _images(job, p, out)
        elif t == "step_finish":
            steps += 1
            tk = part.get("tokens") or {}
            c = tk.get("cache") or {}
            tok["input"] += (tk.get("input") or 0) + (c.get("read") or 0) + (c.get("write") or 0)
            tok["output"] += tk.get("output") or 0
            tok["reasoning"] += tk.get("reasoning") or 0
            tok["cache_read"] += c.get("read") or 0
            tok["cache_write"] += c.get("write") or 0
            cost += part.get("cost") or 0
        elif t == "error":
            e = ev.get("error") or {}
            err = AB.friendly_error(json.dumps(e.get("data", e), ensure_ascii=False) if isinstance(e, dict) else str(e))
            emit(job, "agent_text", text="（工匠遇到问题）" + err)
    proc.wait()
    proc.stdout.close()
    stopped = CURRENT.pop("stopped", False)
    if proc.returncode and not err and not stopped:
        tail = "".join(errbuf)[-1500:]
        err = AB.friendly_error(tail) if tail.strip() else f"opencode 退出码 {proc.returncode}"
        emit(job, "agent_text", text="（工匠遇到问题）" + err)
    if sid and remember and not err:
        sess_set(p, "opencode", sid)
    error = bool(err) or stopped or not steps
    AB.record({"job": job, "project": p, "backend": "opencode", "model": model, "turns": steps, "cost": round(cost, 6),
               "error": error, **tok})
    emit(job, "agent_done", text=last_text, cost=round(cost, 6), turns=steps, error=error, stopped=stopped,
         backend="opencode", model=model, tokens=tok)
    CURRENT["proc"] = None
    try:
        sysfile.unlink()
    except OSError:
        pass
    return not error


def stop_agent():
    proc = CURRENT.get("proc")
    if not proc or proc.poll() is not None:
        return False
    CURRENT["stopped"] = True
    try:
        os.killpg(proc.pid, 15) if os.getpgid(proc.pid) == proc.pid else proc.terminate()
    except (ProcessLookupError, PermissionError):
        proc.terminate()
    return True




def snapshot(job, p, msg, kind):
    try:
        sid = HIST.snap(PROJECTS / p, msg, kind)
    except Exception as e:                       # history is a convenience: never fail a turn because of it
        emit(job, "log", text=f"快照没存上：{e}")
        return None
    return sid


def module_prefix(p, mid):
    """What the craftsman is told when the chat is bound to a module: check the ask fits, then land the work there."""
    info = MODS.INFO[mid]
    try:
        have = MODS.brief(p, mid)
    except Exception:
        have = ""
    return (f"【本轮绑定模块：{info['name']}（{mid}）】\n"
            f"用户把这轮对话绑定到了「{info['name']}」模块：{info['desc']}。\n"
            "1. 先判断下面的需求是否属于这个模块。明显不属于时先不要动手：说明为什么，建议更合适的模块（模块列表用 module_list 查），"
            "问用户是换模块，还是仍按这个模块做，然后结束这一轮。\n"
            f"2. 属于的话，按这个模块来设计和落盘：设计文稿放 design/{MODS.FOLDER[mid]}/，front matter 写 module: {mid}；"
            f"数据表写在这些文稿里；实现它的代码文件做完后用 module_link 登记到 {mid}。最后用一两句说明落在了模块的哪里。\n"
            f"这个模块现在有：\n{have}\n---\n用户的需求：\n")


def job_agent(job, req):
    p = req["project"]
    m = manifest(p)
    badge(job, "collaborator")
    try:
        cid = req.get("conv") or conversations(p)[0]["id"]
        conv = CH.get(p, cid)
    except ValueError:
        conv = conversations(p)[0]
        cid = conv["id"]
    mid = req["module"] if "module" in req else conv.get("module")
    mid = mid if mid in MODS.INFO else None
    if mid != conv.get("module"):
        CH.update(p, cid, module=mid)
    JOB_CONV[job] = (p, cid)
    CURRENT["conv"], CURRENT["module"] = (p, cid), mid
    CURRENT["display"] = req.get("display") or req["message"]
    CH.touch(p, cid, req.get("display") or req["message"])
    shown = (req.get("display") or req["message"]).strip()
    try:                                         # the user's own words, kept in git and out of rollbacks
        COLLAB.request_log(p, shown, conv.get("title", ""), mid or "",
                           "面板生成（只存显示文本）" if req.get("display") and req["display"] != req["message"] else "")
    except Exception as e:
        emit(job, "log", text=f"需求原文没存上：{e}")
    before = snapshot(job, p, "对话前的状态", "base")
    t_start = COLLAB._now()
    pend_before = {r["id"]: r.get("status") for r in LEDGER.rows(p)}
    since = LIBR._now()
    prompt = load_prompt("pro" if m.get("genre") == "custom" else "agent")
    code_rules = load_prompt("code_web" if m.get("platform") == "web" else "code_godot").format(p=p)
    system = prompt.format(p=p, title=m.get("title"), genre=m.get("genre"), code_rules=code_rules)
    look = ART.for_prompt(p)
    if look:
        system += "\n\n## 美术风格（资产方案的主要依据：design/content/art-style.md，有风格圣经时还有 style-bible.md）\n" + look
    mem = MEM.for_prompt(p)
    system += ("\n\n## 项目记忆（所有会话共用，来自 projects/" + p + "/memory.md）\n" + mem) if mem else \
        ("\n\n## 项目记忆\n还没有。用户说出长期有效的偏好、决定或约定时，用 memory_note 记下来。")
    pend = LEDGER.for_prompt(p)
    if pend:
        system += ("\n\n## 未决事项（决策台账 design/plan/plan-decisions.md，等用户拍板）\n" + pend +
                   "\n用户的消息以【答复 Dxx】开头时，服务端已按答复关闭了那条决策：照答复去做，答复是长期规则时再 memory_note。")
    backend = "opencode" if AB.load()["backend"] == "opencode" else "claude"
    if not sess_get(p, backend):                 # a new chat, or its backend session was reset: start from the handoff
        ho = COLLAB.handoff_for_prompt(p)
        if ho:
            system += ("\n\n## 上次交接（projects/" + p + "/handoff.md，新会话第一轮才给）\n" + ho +
                       "\n用户说「接着做」时从这里接上；不用翻聊天记录。")
    msg = (module_prefix(p, mid) + req["message"]) if mid else req["message"]
    try:
        run_agent(job, p, msg, system, resume=True)
    finally:
        CURRENT.pop("conv", None), CURRENT.pop("module", None), CURRENT.pop("display", None)
    try:
        emit_offers(job, p, since)
    except Exception as e:                       # the library is a convenience: never fail a turn because of it
        emit(job, "log", text=f"入库提示没发出：{e}")
    disp = (req.get("display") or req["message"]).strip()
    after = snapshot(job, p, disp.splitlines()[0][:60] if disp else "工匠的改动", "turn")
    if after:
        emit(job, "snapshot", project=p, id=after, before=before, changed=after != before)
    try:
        write_handoff(job, p, conv.get("title", ""), disp, before, after, pend_before, t_start)
    except Exception as e:                       # the handoff is a convenience: never fail a turn because of it
        emit(job, "log", text=f"交接没写上：{e}")
    if LEDGER.list_(p) or pend_before:
        emit(job, "decisions", project=p, pending=len(LEDGER.list_(p)))
    JOB_CONV.pop(job, None)
    gain(job, "agent")


def write_handoff(job, p, conv_title, ask, before, after, pend_before, t_start):
    """Server-side handoff skeleton after a turn that changed files or decisions, or failed / was stopped.
    Pure question-and-answer turns leave the last handoff as it is."""
    files = []
    if after and before and after != before:
        files = [f["file"] for f in HIST.diff(PROJECTS / p, after)["files"]]
    pend_after = {r["id"]: r.get("status") for r in LEDGER.rows(p)}
    done = DONE.pop(job, {}) or {}
    result = "被用户停下" if done.get("stopped") else "出错，没做完" if done.get("error") else "完成"
    if not files and pend_after == pend_before and result == "完成":
        return None
    return COLLAB.handoff_write(p, conv=conv_title, ask=ask, files=files, result=result,
                                decisions=LEDGER.for_prompt(p), since=t_start)


def receipt():
    """What a message sent while the craftsman is busy gets back at once, without asking a model."""
    job = CURRENT.get("job")
    if not job:
        return None
    secs = int(time.time() - CURRENT.get("t0", time.time()))
    step = CURRENT.get("step")
    what = {"agent": "工匠在做上一条", "forge": "炉子在开新项目", "rebuild": "在重新构建"}.get(job.split("-")[0], "在处理上一件事")
    txt = f"收到，已排队：前面还有 {JOBS.qsize() + 1} 件（含正在做的）。{what}，已经跑了 {secs // 60} 分 {secs % 60} 秒"
    if step and step[2] >= CURRENT.get("t0", 0):
        txt += f"；最近一步：{step[0]}{(' ' + step[1].split('/')[-1]) if step[1] else ''}（{int(time.time() - step[2])} 秒前）"
    return txt + "。做完会接着处理你这条；要改方向可以先按 ■ 停下。"


def job_rollback(job, req):
    p, sid = req["project"], req["id"]
    emit(job, "status", text=f"回到快照 {sid[:7]}", project=p)
    before, after = HIST.rollback(PROJECTS / p, sid)
    emit(job, "rolled_back", project=p, id=sid, before=before, after=after)
    run_build(job, p, ("design", "engine", "qa"))
    return p


def wb_urls(imgs):
    return {k: rel(v) + f"?t={int(time.time() * 1000)}" for k, v in imgs.items()}


def job_workbench(job, req):
    """Asset workbench "apply": the recipe and sprite change as one undoable step, then the engine re-imports it."""
    p = req["project"]
    name = req.get("name") or str(req.get("id", "")).split(":", 1)[-1]
    emit(job, "status", text=f"素材工作台：重做 {name}", project=p)
    before = snapshot(job, p, "调整素材前", "base")
    r = WB.asset_apply(PROJECTS, p, manifest(p), req["id"], req.get("values") or {}) if req.get("id") else WB.apply(PROJECTS, p, name, req)
    emit(job, "workbench", project=p, name=name, changed=r["changed"], ok=r["ok"], images=wb_urls(r["images"]))
    gain(job, "asset")
    run_build(job, p, ("engine",))
    after = snapshot(job, p, f"素材工作台：{name}", "turn")
    if after:
        emit(job, "snapshot", project=p, id=after, before=before, changed=after != before)
    return p


def job_docedit(job, req):
    """The whole design doc edited in the studio: save it as one undoable step, then hand the before/after diff to the
    craftsman, who builds whatever part of the change needs development."""
    import difflib
    p = req["project"]
    root = PROJECTS / p
    f = (root / str(req.get("path", ""))).resolve()
    if not (str(f).startswith(str((root / "design").resolve())) and f.suffix == ".md" and f.exists()):
        emit(job, "doc_saved", project=p, ok=False, error="文稿路径不对")
        return p
    old, new = f.read_text(), str(req.get("text", ""))
    if not new.endswith("\n"):
        new += "\n"
    rp = str(f.relative_to(root))
    if old == new:
        emit(job, "doc_saved", project=p, ok=True, path=rp, changed=False)
        return p
    before = snapshot(job, p, f"手改文稿 {rp} 前", "base")
    f.write_text(new)
    diff = list(difflib.unified_diff(old.splitlines(), new.splitlines(), f"{rp}（改前）", f"{rp}（改后）", n=2, lineterm=""))
    add = sum(1 for l in diff if l.startswith("+") and not l.startswith("+++"))
    rem = sum(1 for l in diff if l.startswith("-") and not l.startswith("---"))
    dl = call("design_lint", project=p)
    emit(job, "doc_saved", project=p, ok=True, path=rp, changed=True, added=add, removed=rem, lint_ok=dl["check"]["passed"])
    after = snapshot(job, p, f"手改文稿 {rp}", "turn")
    if after:
        emit(job, "snapshot", project=p, id=after, before=before, changed=after != before)
    body = "\n".join(diff[:260]) + ("\n…（改动太长，后面省略，完整内容请直接读文件）" if len(diff) > 260 else "")
    lint = "" if dl["check"]["passed"] else "\ndesign_lint 当前有问题：" + "；".join(
        f"{i['check']}：{i.get('detail', '')}" for i in dl["check"]["items"] if not i["ok"])[:400]
    msg = (f"我直接改了设计文稿 {rp}（已保存，改动前后都存了快照）。下面是前后对比：\n```diff\n{body}\n```{lint}\n"
           "请先用几行列出你理解的改动，并分成两类：只改文字、不需要开发的；需要开发的（规则、数值、数据表、资产、关卡、界面、代码）。"
           "然后把需要开发的部分逐条做完：改代码或数据，导出、重建，跑相关测试和验收，最后告诉我每条改动落实在哪里。"
           "文稿已经是新版本，不要把它改回去；如果某条改动和其他文稿冲突，先指出来。")
    job_agent(job, {"project": p, "message": msg, "conv": req.get("conv"),
                    "display": f"✎ 我改了文稿 {rp}（+{add} / -{rem} 行），请对比前后版本，把需要开发的部分做出来"})
    return p


def job_table(job, req):
    """Design doc data table edited in the studio: write the block, check the doc set, export and rebuild, as one undoable step."""
    from forge.design import write_table
    p = req["project"]
    root = PROJECTS / p
    f = (root / str(req.get("path", ""))).resolve()
    if not (str(f).startswith(str((root / "design").resolve())) and f.suffix == ".md" and f.exists()):
        emit(job, "table_saved", project=p, ok=False, error="文稿路径不对")
        return p
    table = req.get("table") or ""
    emit(job, "status", text=f"保存数据表 {table}", project=p)
    before = snapshot(job, p, "改数据表前", "base")
    try:
        write_table(f, int(req.get("index", 0)), req.get("rows") or [])
    except Exception as e:
        emit(job, "table_saved", project=p, ok=False, error=str(e))
        return p
    dl = call("design_lint", project=p)
    fails = [f"{i['check']}：{i.get('detail', '')}" for i in dl["check"]["items"] if not i["ok"]]
    emit(job, "table_saved", project=p, ok=True, table=table, path=str(req.get("path")), lint_ok=dl["check"]["passed"], warnings=fails[:8])
    run_build(job, p, ("design", "engine"))
    after = snapshot(job, p, f"改数据表 {table}", "turn")
    if after:
        emit(job, "snapshot", project=p, id=after, before=before, changed=after != before)
    return p


def bp_view(b):
    info = MODS.INFO.get(b.get("module"), {})
    return {**{k: v for k, v in b.items() if k != "readme"}, "module_name": info.get("name", b.get("module")),
            "module_icon": info.get("icon", "📐"),
            "file_urls": {f: f"/lib/blueprints/{b['id']}/files/{f}" for f in b.get("files", [])}}


def lib_url(path):
    """URL for a file in the asset library or a project (previews)."""
    if not path:
        return ""
    f = Path(path)
    try:
        return "/lib/" + str(f.relative_to(LIBR.LIB))
    except ValueError:
        return rel(f) + f"?t={int(time.time())}"


def lib_item_view(m):
    return {**m, "type_label": LIBR.TYPES.get(m["type"], m["type"]), "scene_label": LIBR.SCENES.get(m["scene"], m["scene"]),
            "preview_url": lib_url(LIBR.LIB / "items" / m["id"] / m["preview"]) if m.get("preview") else ""}


def lib_offer_view(o):
    return {**o, "items": [{**i, "preview_url": lib_url(i.get("preview"))} for i in o["items"]]}


def emit_offers(job, p, since):
    """Library offers the craftsman made during this turn become cards in the chat."""
    for o in LIBR.offers(p):
        if o["status"] == "pending" and o["created"] >= since:
            emit(job, "library_offer", project=p, offer=lib_offer_view(o))


def job_libuse(job, req):
    """Copy a library item into a project as one undoable step, then re-import."""
    p = req["project"]
    m = LIBR.get(str(req.get("id", "")))
    emit(job, "status", text=f"从库里取用 {m['name']}", project=p)
    before = snapshot(job, p, "从库取用前", "base")
    try:
        r = LIBR.use(m["id"], p, bool(req.get("overwrite")))
    except ValueError as e:
        emit(job, "library_used", project=p, ok=False, error=str(e), name=m["name"])
        return p
    emit(job, "library_used", project=p, ok=True, name=m["name"], copied=r["copied"], recipe=r["recipe"])
    run_build(job, p, ("engine",))
    after = snapshot(job, p, f"从库取用 {m['name']}", "turn")
    if after:
        emit(job, "snapshot", project=p, id=after, before=before, changed=after != before)
    return p


def job_create(job, req):
    """Free creation: a blank project (shared core, starter scene, blank design set, task board), built and checked."""
    title = req.get("title") or "未命名"
    project = req.get("project") or slug(req.get("title_en"), title)
    emit(job, "status", text=f"新建创作项目：《{title}》", project=project)
    r = call("project_new", project=project, title=title, title_en=req.get("title_en") or title, genre="custom",
             platform=req.get("platform") or "godot", brief=req.get("brief", ""), tagline=req.get("brief", "")[:14], tagline_en=req.get("title_en") or title)
    badge(job, "first_spark")
    if req.get("art_style") and str(req["art_style"]) not in ART.NONE:
        try:
            st = ART.set_style(project, str(req["art_style"]))
            emit(job, "log", text=f"美术风格：{st['label']}" + (f"（{st['note']}）" if st.get("note") else ""))
        except ValueError as e:
            emit(job, "log", text=f"风格没设上：{e}")
    run_build(job, project, created=r["created"])
    gain(job, "project", why="新的创作项目")
    return project


def job_export(job, req):
    """Release builds: a web project zips its browser build; a Godot project exports mac / windows / web."""
    p = req["project"]
    m = manifest(p)
    if m.get("platform") == "web":
        emit(job, "status", text="打包网页版", project=p)
        r = call("web_export", project=p)
        emit(job, "export", project=p, target="web", ok=True, file=rel(Path(r["zip"])), mb=round(r["bytes"] / 1e6, 1))
        return p
    st = TEMPLATES["st"] = call("godot_templates")
    if not st["installed"]:
        emit(job, "export", project=p, target="all", ok=False, text=f"还没装 Godot {st['version']} 导出模板")
        return p
    for t in (req.get("targets") or ["mac", "windows", "web"]):
        emit(job, "status", text={"mac": "导出 Mac 版", "windows": "导出 Windows 版", "web": "导出 Godot 网页版"}[t], project=p)
        r = call("godot_export", project=p, targets=[t])
        if r.get("error"):
            emit(job, "export", project=p, target=t, ok=False, text=r["error"])
            continue
        o = r["targets"][t]
        f = o.get("zip") or o.get("file")
        emit(job, "export", project=p, target=t, ok=o["ok"], file=rel(Path(f)) if f else None, mb=o["mb"],
             text="; ".join(o["errors"][:2]))
    return p


def exports_of(p):
    d = PROJECTS / p / "export"
    if not d.is_dir():
        return []
    out = []
    for f in sorted(d.iterdir()):
        if f.is_file() and f.suffix in (".zip", ".exe"):
            out.append({"name": f.name, "url": rel(f), "mb": round(f.stat().st_size / 1e6, 1)})
        elif f.is_dir():
            for g in sorted(f.iterdir()):
                if g.is_file() and g.suffix in (".zip", ".exe"):
                    out.append({"name": g.name, "url": rel(g), "mb": round(g.stat().st_size / 1e6, 1), "target": f.name})
    return out


def job_bpsave(job, req):
    """模块页“保存为设计图纸”: the craftsman packages the module's feature as a reusable technical plan."""
    p, mid = req["project"], req["module"]
    if mid not in MODS.INFO:
        raise ValueError("unknown module")
    info = MODS.INFO[mid]
    plat = manifest(p).get("platform", "godot")
    msg = (f"把这个项目的「{info['name']}」模块封装成一份设计图纸（可供其他项目复用的技术方案），存进用户的图纸库。\n"
           "做法：\n"
           "1. 用 module_list（module=" + mid + "）看这个模块有哪些文稿、数据表和代码，读懂它是怎么实现的。"
           "实现在共用玩法包模板里（gameforge/templates/…）的部分，把需要的文件原样复制到本项目 code/ 的同一路径（内容不变，等于不改行为），再打包；不要改 gameforge/ 下的文件。\n"
           "2. 图纸要能换个项目直接用：规则和数值从数据表读，不写死本项目的名字和数字；做不到的地方在 README 里写明要改什么。"
           "如果为此改了本项目代码，改完要重建并跑测试和 QA，确保本项目行为不变。\n"
           "3. 写 README（Markdown）：用途、适合的游戏、结构（文件和职责）、数据表与参数、接入步骤、依赖、验收方法。\n"
           f"4. 调用 blueprint_save：project={p}，module={mid}，files 只放实现它所需的 code/、design/、specs/ 文件，"
           "steps 写接入另一个项目的步骤，checks 写怎么验证，name 用中文短名，title_en 给英文短名。\n"
           f"5. 用 module_link 把这些代码文件登记到 {mid}。最后用几句话告诉我图纸叫什么、包含哪些文件、别的项目怎么用。"
           f"\n（本项目平台：{plat}）")
    job_agent(job, {"project": p, "message": msg, "conv": req.get("conv"), "module": None,
                    "display": f"📐 把「{info['name']}」模块保存为设计图纸"})
    return p


def job_bpapply(job, req):
    """图纸库“用到项目”: copy the blueprint in and let the craftsman wire it up."""
    p, bid = req["project"], req["id"]
    b = BP.get(bid)
    plat = manifest(p).get("platform", "godot")
    msg = (f"按设计图纸「{b['name']}」（id {bid}，来自《{b.get('source_title', b['source'])}》，{b['platform']} 平台）接入这个项目（{plat} 平台）。\n"
           f"1. 调用 blueprint_apply（project={p}，id={bid}）把文件放进来，读它返回的 README、步骤和验证方法。"
           "如果提示文件冲突，先看两边差异，合并到本项目里，不要直接覆盖。\n"
           "2. 按步骤接进游戏：数值和内容写进本项目设计文稿的数据表，界面文字走字符串表，代码按本项目的平台和玩法包接好。"
           "图纸和本项目不一样的地方（平台、玩法、命名）按本项目改，并说明改了什么。\n"
           "3. 重建、跑测试和 QA，全部通过再结束。最后告诉我接在了哪里、怎么在游戏里看到它。")
    job_agent(job, {"project": p, "message": msg, "conv": req.get("conv"), "module": b["module"],
                    "display": f"📐 按设计图纸「{b['name']}」接入这个项目"})
    return p


def worker():
    while True:
        kind, job, req = JOBS.get()
        CURRENT["job"], CURRENT["t0"], CURRENT["step"] = job, time.time(), None
        emit(job, "job_start", kind=kind, req=req)
        t0 = time.time()
        try:
            out = {"forge": job_forge, "agent": job_agent, "create": job_create, "export": job_export, "rollback": job_rollback,
                   "workbench": job_workbench, "table": job_table, "libuse": job_libuse, "docedit": job_docedit,
                   "bpsave": job_bpsave, "bpapply": job_bpapply,
                   "rebuild": lambda j, r: run_build(j, r["project"], tuple(r.get("steps") or
                                                                           ("art", "audio", "levels", "design", "engine", "qa")))}[kind](job, req)
            emit(job, "job_done", kind=kind, project=out if isinstance(out, str) else req.get("project"),
                 seconds=round(time.time() - t0, 1))
        except Exception as e:
            emit(job, "job_error", kind=kind, text=f"{type(e).__name__}: {e}", trace=traceback.format_exc()[-1500:])
        CURRENT["job"] = None


# ---------------------------------------------------------------- http

class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False, default=str).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def _file(self, path):
        if not path.exists() or not path.is_file():
            return self.send_error(404)
        ct = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        if path.suffix == ".woff2":
            ct = "font/woff2"
        elif path.suffix in (".js", ".mjs"):
            ct = "text/javascript"
        b = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ct + ("; charset=utf-8" if ct.startswith("text/") or ct.endswith("javascript") else ""))
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "max-age=86400" if path.suffix in (".woff2",) else "no-store")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path)
        path = unquote(u.path)
        if path == "/" or path == "/index.html":       # landing page; the workshop itself lives at /studio
            return self._file(WEB / "landing.html")
        if path in ("/studio", "/studio/"):
            return self._file(WEB / "index.html")
        if path.startswith("/web/"):
            return self._safe(WEB, path[5:])
        if path.startswith("/font/"):
            return self._safe(WORKSHOP / "vendor" / "fusion-pixel", path[6:])
        if path.startswith("/files/"):
            return self._safe(PROJECTS, path[7:])
        if path.startswith("/gf/"):            # art style samples: /gf/samples/<style>/…, the 3D kits, the pinned three.js
            f = SAMPLES.gf_file(path[4:])
            if f:
                return self._file(f)
            if path.startswith("/gf/three/"):  # not fetched on this machine yet: the same version from the CDN
                from forge.web3d import CDN
                self.send_response(302)
                self.send_header("Location", CDN + path[len("/gf/three/"):])
                self.end_headers()
                return
            return self.send_error(404)
        if path.startswith("/play/"):          # web builds: /play/<p>/... → projects/<p>/web/...
            parts = path[6:].split("/", 1)
            if len(parts) == 1:
                self.send_response(302)
                self.send_header("Location", f"/play/{parts[0]}/")
                self.end_headers()
                return
            return self._safe(PROJECTS / parts[0] / "web", parts[1] or "index.html")
        if path.startswith("/playtest/"):      # playtest kits: /playtest/<p>/... → projects/<p>/playtest/kit/...
            parts = path[10:].split("/", 1)
            if len(parts) == 1:
                self.send_response(302)
                self.send_header("Location", f"/playtest/{parts[0]}/")
                self.end_headers()
                return
            return self._safe(PROJECTS / parts[0] / "playtest" / "kit", parts[1] or "index.html")
        if path == "/api/styles":
            qs = parse_qs(u.query)
            return self._json({"styles": ART.catalog(qs.get("platform", [None])[0] or None)})
        if path == "/api/projects":
            ps = sorted((d.name for d in PROJECTS.iterdir() if d.is_dir() and not d.name.startswith(".")),
                        key=lambda p: -project_card(p)["updated"])
            return self._json([project_card(p) for p in ps])
        if path.startswith("/api/project/"):
            v = project_view(path.split("/")[3])
            return self._json(v) if v else self._json({"error": "no such project"}, 404)
        if path.startswith("/api/history/"):
            parts = path[len("/api/history/"):].strip("/").split("/")
            root = PROJECTS / parts[0]
            if not parts[0] or "/" in parts[0] or ".." in parts[0] or not root.is_dir():
                return self._json({"error": "no such project"}, 404)
            if len(parts) == 1:
                return self._json({"snapshots": HIST.log(root), "head": HIST.head(root) if (root / ".history").exists() else None})
            if not re.fullmatch(r"[0-9a-f]{7,40}", parts[1]):
                return self._json({"error": "bad id"}, 400)
            return self._json(HIST.diff(root, parts[1]))
        if path.startswith("/lib/"):
            return self._safe(LIBR.LIB, path[5:])
        if path == "/api/library":
            ps = sorted(d.name for d in PROJECTS.iterdir() if d.is_dir() and not d.name.startswith("."))
            return self._json({"items": [lib_item_view(m) for m in LIBR.items()], "types": LIBR.TYPES, "scenes": LIBR.SCENES,
                               "projects": [{"id": x, "title": manifest(x).get("title", x)} for x in ps if (PROJECTS / x / "project.json").exists()]})
        if path == "/api/library/docs":
            return self._json({"projects": LIBR.docs()})
        if path == "/api/health":                      # the page warns when this process predates the code on disk
            return self._json(health())
        if path == "/api/probe":
            try:
                return self._json({**PROBE.overview(), "enrich": {k: v for k, v in ENRICH.items() if k != "lock"}})
            except Exception as e:                   # say why, so the 探针 page can show it instead of a bare failure
                traceback.print_exc()
                return self._json({"error": f"{type(e).__name__}: {e}"}, 500)
        if path == "/api/blueprints":
            return self._json({"blueprints": [bp_view(b) for b in BP.items()], "modules": MODS.INFO})
        if path.startswith("/api/blueprints/"):
            try:
                b = BP.get(path[len("/api/blueprints/"):].strip("/"))
            except ValueError as e:
                return self._json({"error": str(e)}, 404)
            return self._json({**bp_view(b), "readme": b["readme"]})
        if path.startswith(("/api/chats/", "/api/memory/", "/api/modules/", "/api/decisions/")):
            parts = path.split("/")[3:]
            p = parts[0] if parts else ""
            if not re.fullmatch(r"[a-z0-9_]+", p) or not (PROJECTS / p).is_dir():
                return self._json({"error": "no such project"}, 404)
            try:
                if path.startswith("/api/chats/"):
                    if len(parts) > 1 and parts[1]:
                        return self._json({"conv": CH.get(p, parts[1]), "events": CH.events(p, parts[1])})
                    running = next((c for j, (pp, c) in JOB_CONV.items() if pp == p), None)
                    return self._json({"chats": conversations(p), "running": running})
                if path.startswith("/api/memory/"):
                    return self._json({"text": MEM.read(p), "entries": MEM.entries(p), "path": f"projects/{p}/memory.md",
                                       "stats": MEM.stats(p)})
                if path.startswith("/api/decisions/"):
                    return self._json({"pending": LEDGER.list_(p), "all": len(LEDGER.rows(p)), "doc": LEDGER.REL})
                return self._json(MODS.overview(p))
            except ValueError as e:
                return self._json({"error": str(e)}, 400)
        if path == "/api/code":
            qs = parse_qs(u.query)
            p, f = qs.get("project", [""])[0], qs.get("path", [""])[0]
            fp = (PROJECTS / p / f).resolve()
            if not (re.fullmatch(r"[a-z0-9_]+", p) and (PROJECTS / p / "code").resolve() in fp.parents and fp.is_file()):
                return self._json({"error": "no such file"}, 404)
            return self._json({"text": fp.read_text(errors="replace")[:200000], "path": f, "lines": fp.read_text(errors="replace").count("\n") + 1})
        if path == "/api/design/raw":
            qs = parse_qs(u.query)
            p, f = qs.get("project", [""])[0], qs.get("path", [""])[0]
            fp = (PROJECTS / p / f).resolve()
            if not (re.fullmatch(r"[a-z0-9_]+", p) and fp.suffix == ".md" and (PROJECTS / p / "design").resolve() in fp.parents and fp.exists()):
                return self._json({"error": "no such doc"}, 404)
            return self._json({"text": fp.read_text(), "path": f})
        if path.startswith("/api/library/offers/"):
            p = path[len("/api/library/offers/"):].strip("/")
            if not re.fullmatch(r"[a-z0-9_]+", p):
                return self._json({"error": "no such project"}, 404)
            return self._json({"offers": [lib_offer_view(o) for o in LIBR.offers(p)]})
        if path.startswith("/api/cloud/"):
            p = path[len("/api/cloud/"):].strip("/")
            if not re.fullmatch(r"[a-z0-9_]+", p) or not (PROJECTS / p).is_dir():
                return self._json({"error": "no such project"}, 404)
            return self._json({**call("cloud_providers"), **call("cloud_jobs", project=p)})
        if path.startswith("/api/workbench/"):
            p = path[len("/api/workbench/"):].strip("/")
            try:
                o = WB.options(PROJECTS, p, manifest(p))
            except ValueError as e:
                return self._json({"error": str(e)}, 404)
            for c in o["chars"]:
                c["current"] = wb_urls(c["current"])
            o["assets"] = [{**a, "current": wb_urls(a["current"])} for a in WB.assets(PROJECTS, p, manifest(p))]
            return self._json(o)
        if path == "/api/state":
            return self._json({**level_of(S["xp"]), "xp": S["xp"], "badges": [{"key": k, "title": BADGES[k][0], "desc": BADGES[k][1],
                                                                                 "icon": BADGES[k][2]} for k in S["badges"] if k in BADGES],
                               "all_badges": [{"key": k, "title": v[0], "desc": v[1], "icon": v[2]} for k, v in BADGES.items()],
                               "busy": CURRENT["job"], "queued": JOBS.qsize(), "last_seq": len(EVENTS),
                               "busy_since": CURRENT.get("t0") if CURRENT["job"] else None,
                               "step": (CURRENT.get("step") or [None])[0] if CURRENT["job"] else None})
        if path == "/api/settings":
            return self._json(AB.public())
        if path == "/api/opencode/status":
            info = AB.opencode_info()
            if info["installed"] and not any(c["models"] for c in AB._CAT["data"] or []):
                AB._CAT["t"] = 0            # the catalog was read before OpenCode existed here
            return self._json(info)
        if path == "/api/models":
            return self._json({"providers": AB.catalog(), "settings": AB.public()})
        if path == "/api/usage":
            return self._json(AB.usage(parse_qs(u.query).get("project", [None])[0]))
        if path == "/api/events":
            return self._sse(int(parse_qs(u.query).get("since", ["0"])[0]))
        self.send_error(404)

    def _safe(self, base, sub):
        p = (base / sub).resolve()
        if base.resolve() not in p.parents and p != base.resolve():
            return self.send_error(403)
        return self._file(p)

    def _sse(self, since):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            while True:
                with EV_LOCK:
                    new = EVENTS[since:]
                for ev in new:
                    self.wfile.write(f"data: {json.dumps(ev, ensure_ascii=False, default=str)}\n\n".encode())
                    since = ev["seq"]
                if not new:
                    self.wfile.write(b": ping\n\n")
                self.wfile.flush()
                with EV_COND:
                    EV_COND.wait(timeout=15)
        except (BrokenPipeError, ConnectionResetError):
            return

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        try:
            req = json.loads(self.rfile.read(n) or b"{}")
        except json.JSONDecodeError:
            return self._json({"error": "bad json"}, 400)
        path = urlparse(self.path).path
        if path.startswith("/api/library/") and path != "/api/library/use":
            try:
                act = path[len("/api/library/"):]
                if act == "suggest":
                    sg = LIBR.suggest(str(req.get("project", "")), str(req.get("asset", "")))
                    return self._json({**sg, "preview_url": lib_url(sg["preview"]), "types": LIBR.TYPES, "scenes": LIBR.SCENES})
                if act == "add":
                    p = str(req.get("project", ""))
                    added = [lib_item_view(LIBR.add(p, i["asset"], i.get("name"), i.get("type"), i.get("scene"), i.get("tags")))
                             for i in req.get("items") or []]
                    if req.get("offer"):
                        LIBR.resolve(p, req["offer"], "done", [a["id"] for a in added])
                    return self._json({"added": added})
                if act == "dismiss":
                    LIBR.resolve(str(req.get("project", "")), str(req.get("offer", "")), "dismissed")
                    return self._json({"ok": True})
                if act == "update":
                    return self._json({"item": lib_item_view(LIBR.update(str(req.get("id", "")), req.get("name"), req.get("type"),
                                                                       req.get("scene"), req.get("tags"), req.get("star")))})
                if act == "doc_copy":
                    return self._json(LIBR.copy_doc(str(req.get("project", "")), str(req.get("path", "")), str(req.get("to", ""))))
                if act == "remove":
                    return self._json(LIBR.remove(str(req.get("id", ""))))
            except (ValueError, KeyError) as e:
                return self._json({"error": str(e)}, 400)
            return self.send_error(404)
        if path.startswith("/api/probe/"):
            try:
                return self._json(probe_action(path[len("/api/probe/"):], req))
            except (ValueError, KeyError) as e:
                return self._json({"error": str(e)}, 400)
            except Exception as e:                   # network trouble while fetching a link or scanning
                return self._json({"error": f"{type(e).__name__}: {e}"}, 502)
        if path.startswith(("/api/chats/", "/api/memory", "/api/modules/", "/api/blueprint/remove", "/api/style")):
            p = str(req.get("project", ""))
            try:
                if path == "/api/blueprint/remove":
                    return self._json(BP.remove(str(req.get("id", ""))))
                if not re.fullmatch(r"[a-z0-9_]+", p) or not (PROJECTS / p).is_dir():
                    return self._json({"error": "no such project"}, 404)
                if path == "/api/chats/new":
                    mid = req.get("module") if req.get("module") in MODS.INFO else None
                    return self._json({"conv": CH.create(p, module=mid)})
                if path == "/api/chats/rename":
                    return self._json({"conv": CH.update(p, str(req.get("id", "")), title=str(req.get("title", "")).strip()[:40] or "未命名会话")})
                if path == "/api/chats/bind":
                    mid = req.get("module") if req.get("module") in MODS.INFO else None
                    return self._json({"conv": CH.update(p, str(req.get("id", "")), module=mid)})
                if path == "/api/chats/delete":
                    if any(pp == p and c == req.get("id") for pp, c in JOB_CONV.values()):
                        return self._json({"error": "这个会话正在进行，等这轮做完再删"}, 409)
                    return self._json(CH.remove(p, str(req.get("id", ""))))
                if path == "/api/memory":
                    return self._json(MEM.save_text(p, str(req.get("text", ""))))
                if path == "/api/memory/note":
                    return self._json(MEM.note(p, str(req.get("text", "")), str(req.get("kind", "fact"))))
                if path == "/api/memory/forget":
                    return self._json(MEM.forget(p, str(req.get("match", ""))))
                if path == "/api/style":
                    return self._json(ART.set_style(p, str(req.get("style", ""))))
                if path == "/api/modules/enable":
                    return self._json({"enabled": MODS.enable(p, str(req.get("module", "")), req.get("on", True) is not False)})
            except ValueError as e:
                return self._json({"error": str(e)}, 400)
            return self.send_error(404)
        if path == "/api/settings":
            s = AB.update(req)
            AB._CAT["t"] = 0
            emit("settings", "settings", backend=s["backend"], model=s["model"])
            return self._json(s)
        if path == "/api/opencode/install":    # fetch the workspace's pinned OpenCode (normally already started at launch)
            return self._json(AB.OB.ensure_async())
        if path == "/api/settings/test":
            return self._json(AB.test_connection(req.get("model") or AB.load()["model"]))
        if path == "/api/playtest":            # a playtest session from a kit served here (local files only)
            from forge.playtest import save_session
            try:
                f = save_session(str(req.get("project", "")), req)
            except ValueError as e:
                return self._json({"error": str(e)}, 400)
            emit(f"pt-{int(time.time() * 1000) % 10 ** 8}", "playtest_session", project=req.get("project"), file=f.name,
                 events=len(req.get("events") or []), survey=bool(req.get("survey")))
            return self._json({"ok": True})
        if path == "/api/restart":               # 「一键重启」: restart as soon as nothing is running
            if os.environ.get("STUDIO_AUTORELOAD", "1") == "0":
                return self._json({"error": "自动重启已关闭（STUDIO_AUTORELOAD=0）"}, 400)
            if RESTART["broken"]:
                return self._json({"error": "新代码没能通过启动检查，先继续用旧进程：" + RESTART["broken"][-300:]}, 409)
            RESTART.update(forced=True, pending=True, stable_since=0.0)
            return self._json({"ok": True, "busy": not idle()})
        if path == "/api/agent/stop":
            return self._json({"stopped": stop_agent()})
        if path == "/api/agent/new_session":     # older pages: start a new conversation
            p = str(req.get("project", ""))
            if not re.fullmatch(r"[a-z0-9_]+", p) or not (PROJECTS / p).is_dir():
                return self._json({"error": "no such project"}, 404)
            c = CH.create(p)
            return self._json({"reset": True, "conv": c})
        if path == "/api/run_local":
            if not (PROJECTS / str(req.get("project", ""))).is_dir():
                return self._json({"error": "no such project"}, 404)
            return self._json(call("play_local", project=req["project"], bot=bool(req.get("bot")),
                                   base=f"http://localhost:{self.server.server_address[1]}"))
        if path in ("/api/cloud/job", "/api/cloud/import"):
            p = str(req.get("project", ""))
            if not re.fullmatch(r"[a-z0-9_]+", p) or not (PROJECTS / p).is_dir():
                return self._json({"error": "no such project"}, 404)
            if path == "/api/cloud/job":
                return self._json(call("cloud_generate", project=p, kind=req.get("kind"), style=req.get("style", ""),
                                       prompt=req.get("prompt", ""), name=req.get("name", ""), params=req.get("params") or {}))
            return self._json(call("cloud_import", project=p, name=str(req.get("name", ""))))
        if path == "/api/workbench/preview":
            try:
                if req.get("id"):
                    p = str(req.get("project", ""))
                    WB._root(PROJECTS, p)
                    r = WB.asset_preview(PROJECTS, p, manifest(p), str(req["id"]), req.get("values") or {})
                else:
                    r = WB.preview(PROJECTS, str(req.get("project", "")), str(req.get("name", "")), req)
            except ValueError as e:
                return self._json({"error": str(e)}, 404)
            except Exception as e:
                return self._json({"error": f"渲染失败：{e}"}, 500)
            r["images"] = wb_urls(r["images"])
            return self._json(r)
        kind = {"/api/forge": "forge", "/api/agent": "agent", "/api/rebuild": "rebuild", "/api/create": "create",
                "/api/export": "export", "/api/rollback": "rollback", "/api/workbench/apply": "workbench",
                "/api/design/table": "table", "/api/library/use": "libuse", "/api/design/doc": "docedit",
                "/api/blueprint/save": "bpsave", "/api/blueprint/apply": "bpapply"}.get(path)
        if not kind:
            return self.send_error(404)
        if kind in ("agent", "rebuild", "export", "rollback", "workbench", "table", "libuse", "docedit", "bpsave", "bpapply") and not (PROJECTS / str(req.get("project", ""))).is_dir():
            return self._json({"error": "no such project"}, 404)
        job = f"{kind}-{int(time.time() * 1000) % 10 ** 8}"
        closed = []
        if kind == "agent":                      # answers from the 待你决定 cards close their decisions right away
            try:
                closed = LEDGER.apply_replies(req["project"], str(req.get("message", "")))
            except Exception:
                closed = []
        busy = receipt() if kind == "agent" else None
        with RESTART["lock"]:                            # never queue into a process that is about to replace itself
            JOBS.put((kind, job, req))
        emit(job, "queued", kind=kind, position=JOBS.qsize())
        if closed:
            emit(job, "decisions", project=req["project"], pending=len(LEDGER.list_(req["project"])), closed=closed)
        return self._json({"job": job, "receipt": busy, "closed": closed})


def health():
    now = code_mtime()
    auto = os.environ.get("STUDIO_AUTORELOAD", "1") != "0"
    return {"ok": True, "started": STARTED_AT, "stale": now > CODE_AT_START + 1, "pid": os.getpid(), "web": web_mtime(),
            "autoreload": auto, "restart_pending": bool(RESTART["pending"] or now > CODE_AT_START + 1) and auto,
            "busy": not idle(), "broken": RESTART["broken"][-400:]}


ENRICH = {"running": False, "ids": [], "last": None, "lock": threading.Lock()}


def probe_enrich_bg(ids=None, force=False):
    """Play links + 中文概要 in the background (README fetches and one small LLM call per 8 cards take seconds to a
    minute); the 探针 page polls /api/probe while `enrich.running` and redraws when it ends."""
    if os.environ.get("GAMEFORGE_PROBE_BG") == "0":      # tests: no background network or LLM calls
        return False
    with ENRICH["lock"]:
        if ENRICH["running"]:
            return False
        ENRICH.update(running=True, ids=list(ids or []))

    def go():
        try:
            ENRICH["last"] = PROBE.enrich(ids or None, force=force)
        except Exception as e:
            traceback.print_exc()
            ENRICH["last"] = {"errors": [f"{type(e).__name__}: {e}"]}
        finally:
            ENRICH.update(running=False, ids=[])
    threading.Thread(target=go, daemon=True).start()
    return True


def probe_action(act, req):
    """The 探针 page's actions; each returns what the page redraws from."""
    if act == "add":
        ref = str(req.get("ref", "")).strip()
        if not ref:
            raise ValueError("贴一个链接或输入关键词")
        r = PROBE.add(ref, str(req.get("note", "")))
        ids = [r["id"]] if "key" in r else [x["id"] for x in r.get("top", [])]
        probe_enrich_bg(ids)
        return {"card": r} if "key" in r else {"scan": r}
    if act == "scan":
        r = PROBE.scan(days=int(req.get("days", 7)), limit=int(req.get("limit", 8)))
        probe_enrich_bg([x["id"] for x in r.get("top", [])])
        return {"scan": r}
    if act == "enrich":
        ids = [str(i) for i in req.get("ids") or []]
        return {"started": probe_enrich_bg(ids, bool(req.get("force"))), "running": True}
    if act == "update":
        return {"card": PROBE.update(str(req.get("id", "")), req.get("status"), req.get("scores"), req.get("highlight"),
                                     req.get("kind"), req.get("note"), req.get("code_native"), req.get("summary"),
                                     req.get("play_url"))}
    if act == "brief":
        return {"brief": PROBE.brief(int(req.get("days", 7)), int(req.get("top", 15)))}
    if act == "pick":
        return PROBE.pick([str(i) for i in req.get("ids") or []])
    if act == "convert":
        return PROBE.convert(str(req.get("id", "")), str(req.get("hook", "")))
    raise ValueError(f"unknown probe action {act}")


def main():
    if "--check" in sys.argv:                            # used by the self-restart: the code imports and the routes load
        print("STUDIO_CHECK_OK", flush=True)
        return
    port = int(os.environ.get("STUDIO_PORT", "8790"))
    threading.Thread(target=worker, daemon=True).start()
    if os.environ.get("STUDIO_AUTORELOAD", "1") != "0":
        threading.Thread(target=watch_code, daemon=True).start()
    if not AB.opencode_exe() and os.environ.get("STUDIO_NO_OPENCODE_FETCH") != "1":
        print(f"首次启动：后台下载 OpenCode {AB.OB.VERSION} 到 .tools/（约 200 MB，只下一次）")
        AB.OB.ensure_async()
    for i in range(20):                                  # after a self-restart the old socket may linger a moment
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", port), H)
            break
        except OSError:
            if i == 19:
                raise
            time.sleep(0.25)
    srv.daemon_threads = True
    SERVER["srv"] = srv
    print(f"游戏工坊 Studio → http://localhost:{port}")
    srv.serve_forever()


if __name__ == "__main__":
    main()
