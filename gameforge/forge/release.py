"""Play and ship: run a project's game on this Mac (Godot window, or the web build in the default browser), install the
Godot export templates from a downloaded .tpz, and export release builds (macOS .zip with the .app, Windows .exe with
the pack embedded, a Web build) into projects/<p>/export/."""
import json
import shutil
import subprocess
import time
import zipfile
from pathlib import Path

from .core import GODOT_BIN, WORKSHOP
from .tools import tool, PROJ
from .godot_tools import godot_dir, manifest, proj_dir, run_godot

TARGETS = {
    # preset name, platform, output file (relative to export/<target>/), extra options
    "mac": ("macOS", "macOS", "{p}_mac.zip", {
        "binary_format/architecture": '"universal"',
        "application/bundle_identifier": '"com.gameforge.{id}"',
        "application/short_version": '"0.1"', "application/version": '"1"',
        "application/min_macos_version_x86_64": '"10.13"', "application/min_macos_version_arm64": '"11.00"',
        "codesign/codesign": "1",          # ad-hoc signature: runs here; other Macs need right-click → Open
        "notarization/notarization": "0",
    }),
    "windows": ("Windows", "Windows Desktop", "{p}.exe", {
        "binary_format/architecture": '"x86_64"', "binary_format/embed_pck": "true",
        "codesign/enable": "false", "application/modify_resources": "false",
    }),
    "web": ("Web", "Web", "index.html", {
        "variant/extensions_support": "false", "variant/thread_support": "false",   # no COOP/COEP headers needed
        "vram_texture_compression/for_desktop": "true", "vram_texture_compression/for_mobile": "false",
        "html/canvas_resize_policy": "2", "html/focus_canvas_on_start": "true",
    }),
}


def godot_version():
    r = subprocess.run([str(GODOT_BIN), "--version"], capture_output=True, text=True, timeout=30)
    v = (r.stdout or "").strip().splitlines()[-1] if r.stdout else ""
    # 4.7.2.stable.official.ed1daf0bf -> 4.7.2.stable (the export template folder name)
    parts = v.split(".")
    return ".".join(parts[:4]) if len(parts) >= 4 else v


def templates_dir():
    return Path.home() / "Library" / "Application Support" / "Godot" / "export_templates" / godot_version()


def templates_status():
    d = templates_dir()
    have = {k: (d / f).exists() for k, f in (("mac", "macos.zip"), ("windows", "windows_release_x86_64.exe"),
                                               ("web", "web_nothreads_release.zip"))}
    return {"version": godot_version(), "dir": str(d), "installed": d.is_dir() and any(have.values()), "targets": have}


@tool("godot_templates", "Godot export templates: status (which targets can be exported) or install from a downloaded "
      "official .tpz (Godot_v<version>_export_templates.tpz from the Godot release page, ~1.3 GB). Templates must match "
      "the Godot version exactly.",
      {"tpz": {"type": "string", "description": "path to the downloaded .tpz to install; omit to only report status"}})
def t_templates(args):
    if not args.get("tpz"):
        return templates_status()
    src = Path(args["tpz"]).expanduser()
    d = templates_dir()
    d.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(src) as z:
        ver = z.read("templates/version.txt").decode().strip() if "templates/version.txt" in z.namelist() else ""
        if ver and ver != godot_version():
            return {"error": f"templates are {ver}, Godot is {godot_version()}"}
        n = 0
        for info in z.infolist():
            if info.is_dir() or not info.filename.startswith("templates/"):
                continue
            name = Path(info.filename).name                     # flat folder, no path tricks
            with z.open(info) as fi, open(d / name, "wb") as fo:
                shutil.copyfileobj(fi, fo)
            n += 1
    return dict(templates_status(), files=n)


def write_presets(project, targets):
    """godot/export_presets.cfg with one preset per target (rewritten each time; the file is ours)."""
    m = manifest(project)
    ident = "".join(c for c in project.lower() if c.isalnum()) or "game"
    lines = []
    for i, t in enumerate(targets):
        name, plat, out, opts = TARGETS[t]
        path = f"../export/{t}/" + out.format(p=project)
        lines += [f"[preset.{i}]", "", f'name="{name}"', f'platform="{plat}"', "runnable=true", "dedicated_server=false",
                  'custom_features=""', 'export_filter="all_resources"', 'include_filter="*.json, data/*, data/**/*"',
                  'exclude_filter="tests/*, review/*"', f'export_path="{path}"', "encryption_include_filters=\"\"",
                  "encryption_exclude_filters=\"\"", "encrypt_pck=false", "encrypt_directory=false", "",
                  f"[preset.{i}.options]", ""]
        for k, v in opts.items():
            lines.append(f"{k}={v.format(id=ident)}")
        if t == "mac":
            lines.append(f'application/name="{m.get("title_en") or m.get("title") or project}"')
        lines.append("")
    (godot_dir(project) / "export_presets.cfg").write_text("\n".join(lines))
    # Apple Silicon / universal Mac builds need ETC2/ASTC texture import switched on
    pg = godot_dir(project) / "project.godot"
    t = pg.read_text()
    if "import_etc2_astc" not in t:
        t = t.replace("[rendering]\n", "[rendering]\n\ntextures/vram_compression/import_etc2_astc=true\n", 1) if "[rendering]\n" in t \
            else t + "\n[rendering]\n\ntextures/vram_compression/import_etc2_astc=true\n"
        pg.write_text(t)


@tool("godot_export", "Export release builds of a Godot project into projects/<p>/export/<target>/: mac (zip with an "
      "ad-hoc signed universal .app), windows (single .exe, pack embedded) and web (index.html + wasm; serve over http). "
      "Needs the export templates (godot_templates). Returns each file and its size.",
      {"project": PROJ, "targets": {"type": "array", "items": {"type": "string", "enum": list(TARGETS)},
                                    "default": list(TARGETS)}})
def t_godot_export(args):
    p = args["project"]
    g = godot_dir(p)
    if not (g / "project.godot").exists():
        return {"error": f"{p} has no Godot project (web projects export with web_export)"}
    st = templates_status()
    targets = [t for t in (args.get("targets") or list(TARGETS)) if t in TARGETS]
    missing = [t for t in targets if not st["targets"].get(t)]
    if missing:
        return {"error": f"export templates missing for {missing}; install with godot_templates tpz=<file>", "templates": st}
    write_presets(p, targets)
    out = {}
    for t in targets:
        name, _plat, fn, _o = TARGETS[t]
        dest = proj_dir(p) / "export" / t
        if dest.exists():
            shutil.rmtree(dest)
        dest.mkdir(parents=True)
        f = dest / fn.format(p=p)
        r = run_godot(["--headless", "--path", str(g), "--export-release", name, str(f)], timeout=900)
        files = sorted(x for x in dest.rglob("*") if x.is_file())
        out[t] = {"ok": f.exists(), "seconds": r["seconds"], "file": str(f) if f.exists() else None,
                  "mb": round(sum(x.stat().st_size for x in files) / 1e6, 1),
                  "files": [str(x.relative_to(dest)) for x in files][:12], "errors": r["errors"][:8]}
        if t == "web" and f.exists():     # one zip for itch.io / any static host
            z = proj_dir(p) / "export" / f"{p}_godot_web.zip"
            with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zz:
                for x in files:
                    zz.write(x, x.relative_to(dest))
            out[t]["zip"] = str(z)
    return {"project": p, "targets": out, "ok": all(v["ok"] for v in out.values())}


_RUNNING = {}


@tool("play_local", "Run the game on this Mac: a Godot project opens in its own window (the normal game, or with "
      "bot=true the playtest bot plays); a web project opens in the default browser from the studio "
      "(http://localhost:8790/play/<p>/, the studio must be running).",
      {"project": PROJ, "bot": {"type": "boolean", "default": False},
       "base": {"type": "string", "default": "http://localhost:8790"}})
def t_play_local(args):
    p = args["project"]
    m = manifest(p)
    if m.get("platform") == "web":
        url = f"{args.get('base') or 'http://localhost:8790'}/play/{p}/" + ("?bot=1" if args.get("bot") else "")
        subprocess.Popen(["open", url])
        return {"opened": url, "platform": "web"}
    g = godot_dir(p)
    if not (g / "project.godot").exists():
        return {"error": f"{p} has no Godot project yet (run project_build)"}
    old = _RUNNING.get(p)
    if old and old.poll() is None:
        old.terminate()
    cmd = [str(GODOT_BIN), "--path", str(g)] + (["--", "bot"] if args.get("bot") else [])
    _RUNNING[p] = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return {"started": True, "pid": _RUNNING[p].pid, "platform": "godot"}
