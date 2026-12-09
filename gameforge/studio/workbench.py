"""Asset workbench: tweak a character recipe (colours from the style's ramps, hair, weapon, build), re-render it as a
preview next to the current sprite, then apply it to the project (the recipe in specs/char/ and the sprite in assets/).

The preview is rendered into review/workbench/<name>/ so nothing in the project changes until "apply"; apply is a
studio job (snapshot before and after, then the engine step re-imports the sprite) so it can be undone like any other
change. Only plain recipe fields are offered: everything else in the recipe is kept as it is.
"""
import copy
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from forge import char                      # noqa: E402
from forge.core import Style, write_json    # noqa: E402

# colour slots per rig, with their defaults (mirrors forge/char.py) and a friendly name
SLOTS = {
    "humanoid": [("skin", "skin:3", "皮肤"), ("hair", "brown:1", "头发/帽子"), ("shirt", "blue:2", "上衣"), ("pants", "grey:2", "裤子"),
                 ("boots", "brown:1", "靴子"), ("accent", "gold:3", "点缀"), ("eye", "grey:0", "眼睛"), ("metal", "grey:5", "金属"), ("wood", "brown:2", "木头")],
    "skeleton": [("skin", "grey:4", "骨头"), ("shirt", "grey:3", "护甲"), ("pants", "grey:3", "下身"), ("boots", "grey:2", "靴子"),
                 ("eye", "fire:3", "眼火"), ("accent", "gold:3", "点缀"), ("metal", "grey:5", "金属"), ("hair", "brown:1", "头盔")],
    "slime": [("body", "green:3", "身体"), ("core", "green:2", "内核"), ("shine", "green:4", "高光"), ("eye", "grey:0", "眼睛")],
    "bat": [("body", "purple:2", "身体"), ("wing", "purple:1", "翅膀"), ("eye", "red:2", "眼睛"), ("fang", "grey:6", "獠牙")],
}
PARTS = {
    "humanoid": {"hair": ["short", "long", "hood", "helmet", "bald"], "weapon": ["sword", "staff", "gun", "none"],
                 "build": ["normal", "stout", "tall", "giant"]},
    "skeleton": {"hair": ["bald", "helmet", "hood"], "weapon": ["sword", "staff", "gun", "none"], "build": ["normal", "stout", "tall", "giant"]},
    "slime": {}, "bat": {},
}
PART_NAMES = {"hair": "发型", "weapon": "武器", "build": "体型", "short": "短发", "long": "长发", "hood": "兜帽", "helmet": "头盔",
              "bald": "光头", "sword": "剑", "staff": "法杖", "gun": "枪", "none": "空手", "normal": "普通", "stout": "敦实",
              "tall": "高挑", "giant": "巨大"}
NAME_RE = re.compile(r"[a-z0-9_]+")


def _root(projects, p):
    r = projects / p
    if not NAME_RE.fullmatch(p or "") or not r.is_dir():
        raise ValueError("no such project")
    return r


def _style(m):
    try:
        return Style.load(m.get("style") or "ember")
    except Exception:
        return Style.load("ember")


def options(projects, p, manifest):
    """Everything the panel needs: the style's ramps (hex, dark → light) and every character with its slots."""
    root = _root(projects, p)
    st = _style(manifest)
    ramps = {k: st.data["ramps"][k] for k in st.data["ramps"]}
    chars = []
    for f in sorted((root / "specs" / "char").glob("*.json")):
        try:
            r = json.loads(f.read_text())
        except Exception:
            continue
        rig = r.get("rig", "humanoid")
        if rig not in SLOTS:
            continue
        cols = r.get("colors", {})
        a = root / "assets" / r.get("name", f.stem)
        chars.append({"name": r.get("name", f.stem), "file": f.name, "rig": rig, "recipe": r,
                      "slots": [{"key": k, "label": lab, "value": cols.get(k, d), "default": d} for k, d, lab in SLOTS[rig]],
                      "parts": {k: {"value": r.get(k, v[0]), "choices": v} for k, v in PARTS[rig].items()},
                      "current": _imgs(a, r.get("name", f.stem))})
    return {"ramps": ramps, "chars": chars, "names": PART_NAMES}


def _imgs(d, name):
    out = {}
    for key, fn in (("sheet", f"{name}_4x.png"), ("idle", f"{name}_idle.gif"), ("walk", f"{name}_walk.gif"),
                    ("run", f"{name}_run.gif"), ("attack", f"{name}_attack.gif")):
        if (d / fn).exists():
            out[key] = str(d / fn)
    return out


def merge(base, change):
    """The recipe with the panel's changes: colours by slot, and the part fields the rig offers. Nothing else moves."""
    r = copy.deepcopy(base)
    rig = r.get("rig", "humanoid")
    ok_slots = {k for k, _, _ in SLOTS.get(rig, [])}
    cols = dict(r.get("colors", {}))
    for k, v in (change.get("colors") or {}).items():
        if k in ok_slots and isinstance(v, str) and re.fullmatch(r"[a-z]+:\d|[0-9a-f]{6}", v):
            cols[k] = v
    r["colors"] = cols
    for k, v in (change.get("parts") or {}).items():
        if v in PARTS.get(rig, {}).get(k, []):
            r[k] = v
    return r


def _load(root, name):
    f = root / "specs" / "char" / f"{name}.json"
    if not NAME_RE.fullmatch(name or "") or not f.exists():
        raise ValueError("no such character")
    return f, json.loads(f.read_text())


def preview(projects, p, name, change):
    """Render the changed recipe into review/workbench/<name>/ and return its images (the project is untouched)."""
    root = _root(projects, p)
    _, base = _load(root, name)
    r = merge(base, change)
    out = root / "review" / "workbench" / name
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    res = char.render(r, out)
    rep = res.get("report")
    return {"recipe": r, "images": _imgs(out, name), "ok": rep.passed if rep else True,
            "check": rep.text() if rep else ""}


def apply(projects, p, name, change):
    """Write the recipe and re-render the sprite into assets/<name>/ (the caller snapshots and rebuilds)."""
    root = _root(projects, p)
    f, base = _load(root, name)
    r = merge(base, change)
    write_json(f, r)
    res = char.render(r, root / "assets" / name)
    rep = res.get("report")
    changed = {k: v for k, v in r.get("colors", {}).items() if base.get("colors", {}).get(k) != v}
    changed.update({k: r[k] for k in PARTS.get(r.get("rig", "humanoid"), {}) if r.get(k) != base.get(k)})
    return {"recipe": r, "changed": changed, "ok": rep.passed if rep else True, "images": _imgs(root / "assets" / name, name)}


# ---------------------------------------------------------------- every other asset
# Each recipe-backed asset gets a small form built from its recipe (colour ramps, enums, numbers); preview renders into
# review/workbench/<id>/, apply writes the recipe (or project.json for kit-level settings) and re-renders into assets/.
# Assets without a recipe (cloud imports, hand-made) are listed too, for the "tell the craftsman" box only.

from forge import voxel, vfx, ui as ui_mod, music as music_mod, side_kit   # noqa: E402
from forge import sfx as sfx_mod   # noqa: E402

KIND_LABEL = {"character": "角色", "prop": "道具", "vfx": "特效", "ui": "界面", "tiles": "场景套件", "sound": "音效", "music": "配乐",
              "other": "其他"}


def _f(key, label, typ, value, **kw):
    return {"key": key, "label": label, "type": typ, "value": value, **kw}


def _pics(d, name, limit=6):
    out = {}
    for key, fn in (("sheet", f"{name}_4x.png"), ("main", f"{name}.png"), ("anim", f"{name}_idle.gif"),
                    ("board", "kit_board.png"), ("uiboard", "board.png"), ("mock", "_mockup.png"), ("mid", "parallax_mid.png")):
        if (d / fn).exists():
            out[key] = str(d / fn)
    for f in sorted(d.glob("*.gif"))[:2]:
        out.setdefault("gif_" + f.stem, str(f))
    if not out:
        for i, f in enumerate(sorted(d.glob("*.png"))[:limit]):
            out[f"img{i}"] = str(f)
    return out


def _sfx_list(root):
    f = root / "specs" / "sfx.json"
    return json.loads(f.read_text()) if f.exists() else []


def _entries(root, manifest):
    """[(id, kind, name, recipe, where)] for every recipe-backed non-character asset."""
    out = []
    for f in sorted((root / "specs" / "voxel").glob("*.json")):
        r = json.loads(f.read_text())
        out.append((f"prop:{r['name']}", "prop", r["name"], r, ("file", f)))
    vs = root / "specs" / "vfx" / "set.json"
    for i, r in enumerate(json.loads(vs.read_text()) if vs.exists() else []):
        out.append((f"vfx:{r['name']}", "vfx", r["name"], r, ("list", vs, i)))
    kit = manifest.get("ui_kit", "ember_ui")
    out.append((f"ui:{kit}", "ui", kit, {"name": kit, "material": manifest.get("ui_material", "stone")}, ("manifest", {"material": "ui_material"})))
    if manifest.get("genre") == "platformer":
        k = manifest.get("side_kit", "meadow_kit")
        out.append((f"tiles:{k}", "tiles", k, {"name": k, "theme": manifest.get("side_theme", "meadow")}, ("manifest", {"theme": "side_theme"})))
    for i, n in enumerate(_sfx_list(root)):
        r = n if isinstance(n, dict) else {"name": n, "preset": n}
        out.append((f"sound:{r['name']}", "sound", r["name"], r, ("list", root / "specs" / "sfx.json", i)))
    for f in sorted((root / "specs" / "music").glob("*.json")):
        r = json.loads(f.read_text())
        out.append((f"music:{r['name']}", "music", r["name"], r, ("file", f)))
    return out


def _fields(kind, r, ramps):
    rn = sorted(ramps)
    if kind == "prop":
        fs = []
        for k, v in (r.get("materials") or {}).items():
            c = v.get("c") if isinstance(v, dict) else v
            if isinstance(c, str) and re.fullmatch(r"[a-z]+:\d", c):
                fs.append(_f("materials." + k, f"材料 {k}", "ramp", c))
        return fs
    if kind == "vfx":
        return [_f("effect", "效果", "enum", r.get("effect"), choices=sorted(vfx.EFFECTS)),
                _f("ramp", "色带", "enum", r.get("ramp", vfx.DEFAULT_RAMP.get(r.get("effect"), "fire")), choices=rn),
                _f("size", "尺寸（像素）", "int", r.get("size", 24), min=8, max=64),
                _f("frames", "帧数", "int", r.get("frames", 6), min=3, max=12),
                _f("seed", "随机种子", "int", r.get("seed", 1), min=1, max=999)]
    if kind == "ui":
        return [_f("material", "材质", "enum", r.get("material"), choices=sorted(ui_mod.MATERIALS))]
    if kind == "tiles":
        return [_f("theme", "主题", "enum", r.get("theme"), choices=sorted(side_kit.THEMES))]
    if kind == "sound":
        p = dict(sfx_mod.PRESETS.get(r.get("preset", r["name"]), {}))
        p.update({k: v for k, v in r.items() if k not in ("name", "preset", "seed")})
        fs = [_f("preset", "基础音色", "enum", r.get("preset", r["name"]), choices=sorted(sfx_mod.PRESETS))]
        if "wave" in p:
            fs.append(_f("wave", "波形", "enum", p["wave"], choices=["square", "triangle", "saw", "sine", "noise"]))
        for k, lab in (("freq", "音高 Hz"), ("slide", "滑音"), ("attack", "起音 秒"), ("sustain", "持续 秒"), ("decay", "衰减 秒"), ("lowpass", "低通")):
            if isinstance(p.get(k), (int, float)):
                fs.append(_f(k, lab, "float", p[k]))
        fs.append(_f("seed", "随机种子", "int", r.get("seed", 1), min=1, max=999))
        return fs
    if kind == "music":
        return [_f("bpm", "速度 BPM", "int", r.get("bpm", 110), min=50, max=200),
                _f("key", "调", "enum", r.get("key", "A"), choices=list(sfx_mod.NOTE)),
                _f("mode", "调式", "enum", r.get("mode", "minor"), choices=sorted(music_mod.MODES)),
                _f("feel", "情绪", "enum", r.get("feel", "explore"), choices=["calm", "explore", "drive"]),
                _f("seed", "随机种子", "int", r.get("seed", 1), min=1, max=999)]
    return []


def _set(r, key, v):
    r = copy.deepcopy(r)
    if key.startswith("materials."):
        k = key.split(".", 1)[1]
        m = r.setdefault("materials", {})
        if isinstance(m.get(k), dict):
            m[k]["c"] = v
        else:
            m[k] = v
    else:
        r[key] = v
    return r


def _clean(fields, values):
    """Only known fields, values checked against their type."""
    out = {}
    for f in fields:
        if f["key"] not in (values or {}):
            continue
        v = values[f["key"]]
        if f["type"] == "ramp" and isinstance(v, str) and re.fullmatch(r"[a-z]+:\d", v):
            out[f["key"]] = v
        elif f["type"] == "enum" and v in f["choices"]:
            out[f["key"]] = v
        elif f["type"] in ("int", "float"):
            try:
                x = int(v) if f["type"] == "int" else float(v)
            except (TypeError, ValueError):
                continue
            if "min" in f:
                x = max(f["min"], min(f["max"], x))
            out[f["key"]] = x
    return out


def _render(kind, r, out, style, root):
    """Render one asset recipe into out/; returns ({key: path}, ok, check text)."""
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    r = {**r, "style": r.get("style", style)} if kind in ("prop", "vfx", "ui") else r
    rep = None
    if kind == "prop":
        rep = voxel.render(r, out)["report"]
    elif kind == "vfx":
        rep = vfx.render(r, out)["report"]
    elif kind == "ui":
        rep = ui_mod.render({"name": r["name"], "material": r["material"], "style": style}, out)["report"]
    elif kind == "tiles":
        rep = side_kit.render_kit(out, r["theme"], style)[1]
    elif kind == "sound":
        p = dict(sfx_mod.PRESETS.get(r.get("preset", r["name"]), {}))
        p.update({k: v for k, v in r.items() if k not in ("name", "preset", "seed")})
        y = sfx_mod.synth(p, r.get("seed", 1))
        from forge.core import Report
        rep = Report(f"sfx:{r['name']}")
        sfx_mod.check_audio(r["name"], y, rep)
        sfx_mod.write_wav(y, out / f"{r['name']}.wav")
        return {"audio": str(out / f"{r['name']}.wav")}, rep.passed, rep.text()
    elif kind == "music":
        rep = music_mod.render_song(r, out)["report"]
        return {"audio": str(out / f"{r['name']}.wav")}, rep.passed, rep.text()
    sub = out / r["name"] if (out / r["name"]).is_dir() else out
    return _pics(sub, r["name"]), (rep.passed if rep else True), (rep.text() if rep else "")


def assets(projects, p, manifest):
    """Every non-character asset for the workbench list, with its form fields and current images / sound."""
    root = _root(projects, p)
    st = _style(manifest)
    ramps = st.data["ramps"]
    seen, out = set(), []
    for aid, kind, name, r, _ in _entries(root, manifest):
        seen.add(name)
        if kind in ("sound", "music"):
            cur = {"audio": str(root / "assets" / "sfx" / f"{name}.wav")} if (root / "assets" / "sfx" / f"{name}.wav").exists() else {}
        else:
            d = root / "assets" / name
            cur = _pics(d, name) if d.is_dir() else {}
        out.append({"id": aid, "kind": kind, "kind_label": KIND_LABEL[kind], "name": name, "fields": _fields(kind, r, ramps), "current": cur,
                    "spec": _where_label(root, _), "editable": True})
    chars = {json.loads(f.read_text()).get("name", f.stem) for f in (root / "specs" / "char").glob("*.json")}
    for d in sorted((root / "assets").iterdir()) if (root / "assets").is_dir() else []:
        if d.is_dir() and d.name not in seen and d.name not in chars and d.name != "sfx":
            out.append({"id": f"other:{d.name}", "kind": "other", "kind_label": KIND_LABEL["other"], "name": d.name, "fields": [],
                        "current": _pics(d, d.name), "spec": "", "editable": False})
    return out


def _where_label(root, where):
    if where[0] in ("file", "list"):
        return str(Path(where[1]).relative_to(root))
    return "project.json"


def _find(root, manifest, aid):
    for e in _entries(root, manifest):
        if e[0] == aid:
            return e
    raise ValueError("no such asset")


def asset_preview(projects, p, manifest, aid, values):
    root = _root(projects, p)
    st = _style(manifest)
    _, kind, name, r, _ = _find(root, manifest, aid)
    vals = _clean(_fields(kind, r, st.data["ramps"]), values)
    for k, v in vals.items():
        r = _set(r, k, v)
    imgs, ok, check = _render(kind, r, root / "review" / "workbench" / aid.replace(":", "_"), manifest.get("style", "ember"), root)
    return {"images": imgs, "ok": ok, "check": check, "values": vals}


def asset_apply(projects, p, manifest, aid, values):
    """Write the recipe change and re-render the asset in place (the caller snapshots and rebuilds)."""
    root = _root(projects, p)
    st = _style(manifest)
    _, kind, name, r, where = _find(root, manifest, aid)
    vals = _clean(_fields(kind, r, st.data["ramps"]), values)
    new = r
    for k, v in vals.items():
        new = _set(new, k, v)
    if where[0] == "file":
        write_json(where[1], new)
    elif where[0] == "list":
        lst = json.loads(Path(where[1]).read_text())
        lst[where[2]] = new
        write_json(where[1], lst)
    else:
        mf = root / "project.json"
        m = json.loads(mf.read_text())
        for k, mk in where[1].items():
            if k in vals:
                m[mk] = vals[k]
        write_json(mf, m)
    if kind in ("sound", "music"):
        imgs, ok, _ = _render(kind, new, root / "review" / "workbench" / "_apply", manifest.get("style", "ember"), root)
        dst = root / "assets" / "sfx" / f"{name}.wav"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(imgs["audio"], dst)
        imgs = {"audio": str(dst)}
    elif kind == "tiles":
        _, rep = side_kit.render_kit(root / "assets" / name, new["theme"], manifest.get("style", "ember"))
        imgs, ok = _pics(root / "assets" / name, name), rep.passed
    else:
        tmp = root / "review" / "workbench" / "_apply"
        imgs, ok, _ = _render(kind, new, tmp, manifest.get("style", "ember"), root)
        dst = root / "assets" / name
        src = tmp / name if (tmp / name).is_dir() else tmp
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
        imgs = _pics(dst, name)
    changed = {k: v for k, v in vals.items()}
    return {"changed": changed, "ok": ok, "images": imgs}
