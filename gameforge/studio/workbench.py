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
