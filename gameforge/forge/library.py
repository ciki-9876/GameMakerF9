"""Asset library: a store, kept across projects, for assets made while working with the craftsman.

Every item is filed two ways:
  by asset type: image, animation, model, sound, music, other
  by use:        character, monster, npc, scene, prop, effect, ui, combat, ambience, other

Layout (git-ignored, user data):
  游戏工坊/library/items/<id>/meta.json    name, type, scene, tags, source project/asset, created, files, recipe info
  游戏工坊/library/items/<id>/files/...    copies of the asset's files (sprite folder, or a .wav)
  游戏工坊/library/items/<id>/recipe/...   the recipe the asset was rendered from (char / voxel / vfx / sfx / music),
                                          so a reused asset stays editable in the asset workbench
  游戏工坊/library/offers/<project>.json   pending "add to library?" offers the studio shows as cards in the chat
  游戏工坊/library/.trash/<id>/            removed items (never deleted outright)

The craftsman calls library_offer after making new assets; the studio shows a card with a suggested name, type and use
for each, and the user decides what goes in. library_use copies an item (and its recipe) into another project.
"""
import datetime
import json
import re
import secrets
import shutil
from pathlib import Path

from .core import WORKSHOP, write_json
from .tools import tool, PROJ

LIB = WORKSHOP / "library"
TYPES = {"image": "图片", "animation": "动画", "model": "模型", "sound": "音效", "music": "音乐", "other": "其他"}
SCENES = {"character": "角色", "monster": "怪物", "npc": "NPC", "scene": "场景", "prop": "道具", "effect": "特效",
          "ui": "界面", "combat": "战斗", "ambience": "氛围", "other": "其他"}
NAMES = {"hero": "主角", "slime": "史莱姆", "skeleton": "骷髅", "bat": "蝙蝠", "brute": "蛮兵", "goblin": "哥布林",
         "knight": "骑士", "mage": "法师", "archer": "弓手", "boss": "首领", "npc": "村民", "merchant": "商人",
         "chest": "宝箱", "coin": "金币", "key": "钥匙", "potion": "药水", "torch": "火把", "barrel": "木桶", "crate": "木箱",
         "tree": "树", "rock": "岩石", "house": "小屋", "crystal": "水晶", "mushroom": "蘑菇", "door": "门", "lantern": "灯笼",
         "slash": "斩击", "hit": "击中", "explosion": "爆炸", "sparkle": "闪光", "heal": "治疗", "flame": "火焰", "portal": "传送门",
         "hurt": "受伤", "death": "倒下", "powerup": "强化", "fanfare": "胜利号角", "block": "格挡", "card": "出牌",
         "click": "点击", "confirm": "确认", "jump": "跳跃", "laser": "激光", "pickup": "拾取", "roll": "翻滚",
         "title": "标题", "duel": "对决", "ember": "余烬", "meadow": "草地", "grove": "林地", "ruins": "遗迹",
         "night": "夜晚", "stone": "石头", "copper": "铜", "iron": "铁", "gold": "金", "silver": "银", "wooden": "木",
         "red": "红", "blue": "蓝", "green": "绿", "dark": "暗影", "fire": "火焰", "ice": "冰霜", "big": "大", "small": "小",
         "sword": "剑", "shield": "盾", "bow": "弓", "staff": "法杖", "lamp": "灯", "candle": "蜡烛", "book": "书", "gem": "宝石",
         "spider": "蜘蛛", "wolf": "狼", "ghost": "幽灵", "zombie": "僵尸", "dragon": "龙", "dino": "恐龙", "rat": "老鼠", "wood": "木头", "firefly": "萤火虫", "keeper": "守灯人", "dust": "尘土", "explore": "探索", "ui": "界面", "kit": "套件", "enemy": "敌人", "attack": "攻击"}
MONSTER_RIGS = {"skeleton", "slime", "bat"}


def _now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def _root(project):
    r = WORKSHOP / "projects" / project
    if not r.is_dir():
        raise ValueError(f"no project {project}")
    return r


def _load(f, default):
    try:
        return json.loads(Path(f).read_text())
    except (OSError, json.JSONDecodeError):
        return default


def _rows(d):
    return (d.get("rows") or []) if isinstance(d, dict) else (d if isinstance(d, list) else [])


def _data_rows(root):
    """Every row of the project's exported data tables (web or Godot), for names and roles."""
    out = {}
    for d in (root / "web" / "data", root / "godot" / "data"):
        for f in sorted(d.glob("*.json")) if d.is_dir() else []:
            out.setdefault(f.stem, _rows(_load(f, [])))
    return out


# ---------------------------------------------------------------- finding an asset in a project

def locate(project, asset):
    """What `asset` (a name under assets/, an assets/sfx/<name>.wav, or a path in the project) is made of:
    {name, files: [abs paths], kind, recipe: {kind, data}|None}."""
    root = _root(project)
    asset = str(asset).strip().strip("/")
    p = root / asset
    if asset.startswith("assets/") and p.exists():
        asset = p.stem if p.is_file() else p.name
    name = Path(asset).stem
    A = root / "assets"
    files, kind = [], None
    if (A / name).is_dir():
        files, kind = [A / name], "dir"
    elif (A / "sfx" / f"{name}.wav").exists():
        files, kind = [A / "sfx" / f"{name}.wav"], "wav"
    else:
        loose = sorted(A.glob(f"{name}.*")) if A.is_dir() else []
        if loose:
            files, kind = loose, "loose"
        elif p.is_file():
            files, kind = [p], "loose"
    if not files:
        raise ValueError(f"asset {asset} not found in {project} (looked in assets/{name}/, assets/sfx/{name}.wav, assets/{name}.*)")
    return {"name": name, "files": files, "kind": kind, "recipe": _recipe(root, name)}


def _recipe(root, name):
    S = root / "specs"
    for k, f in (("char", S / "char" / f"{name}.json"), ("voxel", S / "voxel" / f"{name}.json"),
                 ("music", S / "music" / f"{name}.json"), ("lowpoly", S / "lowpoly" / f"{name}.json"),
                 ("toon", S / "toon" / f"{name}.json"), ("blender", S / "blender" / f"{name}.json")):
        if f.exists():
            return {"kind": k, "data": _load(f, {})}
    for k in ("char", "music", "voxel"):
        for f in (S / k).glob("*.json") if (S / k).is_dir() else []:
            if _load(f, {}).get("name") == name:
                return {"kind": k, "data": _load(f, {}), "file": f.name}
    for r in _load(S / "vfx" / "set.json", []):
        if isinstance(r, dict) and r.get("name") == name:
            return {"kind": "vfx", "data": r}
    for r in _load(S / "sfx.json", []):
        if (r.get("name") if isinstance(r, dict) else r) == name:
            return {"kind": "sfx", "data": r}
    return None


# ---------------------------------------------------------------- suggesting name, type and use

def _type_of(loc):
    f = loc["files"][0]
    if loc["kind"] == "wav":
        return "music" if (loc["recipe"] or {}).get("kind") == "music" or loc["name"].startswith("music") else "sound"
    if loc["kind"] == "loose":
        ext = {x.suffix.lower() for x in loc["files"]}
        if ext & {".glb", ".gltf", ".obj", ".fbx", ".vox"} and not ext & {".png"}:
            return "model"
        if ext & {".wav", ".ogg", ".mp3"}:
            return "sound"
        return "animation" if ".gif" in ext else "image" if ext & {".png", ".jpg", ".webp"} else "other"
    names = [x.name for x in f.iterdir()] if f.is_dir() else []
    if loc["name"].endswith(("_ui", "_kit")):
        return "image"
    if any(n.endswith((".glb", ".gltf")) for n in names) and (loc["recipe"] or {}).get("kind") in ("lowpoly", "toon", "blender"):
        return "model"
    if (loc["recipe"] or {}).get("kind") == "voxel":
        return "image"
    if any(n.endswith((".gif", ".tres")) for n in names) or (loc["recipe"] or {}).get("kind") in ("char", "vfx"):
        return "animation"
    if any(n.endswith((".glb", ".gltf")) for n in names) and not any(n.endswith(".png") for n in names):
        return "model"
    return "image" if any(n.endswith(".png") for n in names) else "other"


def _scene_of(root, loc, typ, rows):
    n, r = loc["name"], loc["recipe"] or {}
    if typ == "music":
        return "ambience"
    if typ == "sound":
        if n.startswith("ui_") or n in ("click", "confirm", "card"):
            return "ui"
        if any(w in n for w in ("slash", "hit", "hurt", "death", "block", "attack", "explosion", "laser", "shoot")):
            return "combat"
        if any(w in n for w in ("wind", "rain", "fire", "amb", "step")):
            return "ambience"
        return "prop" if any(w in n for w in ("coin", "chest", "pickup", "powerup", "heal", "key")) else "other"
    if n.startswith("fx_") or r.get("kind") == "vfx":
        return "effect"
    if n.endswith("_ui") or n.endswith("_ui_kit") or "ui" == n:
        return "ui"
    if n.endswith("_kit") or any(w in n for w in ("tile", "parallax", "terrain", "backdrop", "bg_")):
        return "scene"
    if r.get("kind") == "char":
        enemy_sprites = {x.get("sprite") or x.get("id") for x in rows.get("enemies", [])}
        player = {x.get("sprite") or x.get("id") for x in rows.get("player", [])} | {"hero", "player"}
        if n in player:
            return "character"
        if n in enemy_sprites or (r["data"].get("rig") in MONSTER_RIGS):
            return "monster"
        return "npc" if any(w in n for w in ("npc", "villager", "merchant", "keeper", "elder")) else "character"
    if any(w in n for w in ("tree", "rock", "house", "wall", "floor", "ground", "grass", "bush")):
        return "scene"
    if r.get("kind") in ("voxel", "lowpoly", "toon") or typ in ("image", "model", "animation"):
        return "prop"
    return "other"


def _name_of(loc, rows):
    n = loc["name"]
    for table in rows.values():
        for x in table:
            if not isinstance(x, dict):
                continue
            if n in (x.get("sprite"), x.get("id"), x.get("icon")) and isinstance(x.get("name"), str) and re.search(r"[一-鿿]", x["name"]):
                return x["name"]
    parts = [p for p in re.split(r"[_\-\s]+", n) if p and p != "fx" and p != "music"]
    zh = [NAMES.get(p) for p in parts]
    if parts and all(zh):
        base = "".join(zh)
        if n.startswith("fx_"):
            base += "特效"
        elif n.startswith("music_"):
            base += "配乐"
        return base
    return n


def suggest(project, asset):
    """Best guess at the library entry for one project asset."""
    root = _root(project)
    loc = locate(project, asset)
    rows = _data_rows(root)
    typ = _type_of(loc)
    scene = _scene_of(root, loc, typ, rows)
    tags = [x for x in ((loc["recipe"] or {}).get("data", {}) or {}).get("tags", [])] if isinstance((loc["recipe"] or {}).get("data"), dict) else []
    return {"asset": loc["name"], "name": _name_of(loc, rows), "type": typ, "scene": scene, "tags": tags,
            "preview": _preview_abs(loc["files"]), "recipe": (loc["recipe"] or {}).get("kind")}


def _preview_abs(files):
    f = files[0]
    if f.is_file():
        return str(f) if f.suffix.lower() in (".png", ".gif", ".wav", ".jpg", ".webp") else ""
    n = f.name
    for c in (f"{n}_idle.gif", f"{n}.gif", "kit_board.png", f"{n}_4x.png", "board.png", f"{n}.png", "_mockup.png", "preview.png"):
        if (f / c).exists():
            return str(f / c)
    pngs = sorted(f.glob("*.gif")) + sorted(f.glob("*.png"))
    return str(pngs[0]) if pngs else ""


# ---------------------------------------------------------------- the store

def _items_dir():
    d = LIB / "items"
    d.mkdir(parents=True, exist_ok=True)
    return d


def items():
    out = []
    for m in sorted(_items_dir().glob("*/meta.json")):
        meta = _load(m, None)
        if meta:
            out.append(meta)
    out.sort(key=lambda x: x.get("created", ""), reverse=True)
    return out


def get(item_id):
    f = LIB / "items" / str(item_id) / "meta.json"
    if not re.fullmatch(r"[\w\-]+", str(item_id)) or not f.exists():
        raise ValueError(f"no library item {item_id}")
    return _load(f, {})


def _check(typ, scene):
    if typ not in TYPES:
        raise ValueError(f"type must be one of {', '.join(TYPES)}")
    if scene not in SCENES:
        raise ValueError(f"scene must be one of {', '.join(SCENES)}")


def add(project, asset, name=None, typ=None, scene=None, tags=None):
    """Copy one project asset (and its recipe) into the library; missing name/type/scene are suggested."""
    s = suggest(project, asset)
    typ, scene = typ or s["type"], scene or s["scene"]
    _check(typ, scene)
    loc = locate(project, asset)
    iid = re.sub(r"[^\w\-]", "_", loc["name"])[:40] + "-" + secrets.token_hex(3)
    d = _items_dir() / iid
    (d / "files").mkdir(parents=True)
    copied = []
    for f in loc["files"]:
        if f.is_dir():
            shutil.copytree(f, d / "files" / f.name, ignore=shutil.ignore_patterns("*_check.txt", ".DS_Store"))
        else:
            shutil.copy2(f, d / "files" / f.name)
        copied.append(f.name)
    rec = loc["recipe"]
    if rec:
        (d / "recipe").mkdir()
        write_json(d / "recipe" / f"{rec['kind']}.json", rec["data"])
    pv = _preview_abs([d / "files" / copied[0]])
    meta = {"id": iid, "name": (name or s["name"]).strip() or loc["name"], "asset": loc["name"], "type": typ, "scene": scene,
            "tags": [str(t).strip() for t in (tags if tags is not None else s["tags"]) if str(t).strip()][:12],
            "source": {"project": project, "kind": loc["kind"], "files": copied}, "recipe": rec["kind"] if rec else None,
            "recipe_file": rec.get("file") if rec else None,
            "preview": str(Path(pv).relative_to(d)) if pv else "", "created": _now(), "used_in": []}
    if typ == "model":
        meta["model"] = _model_meta(project, d / "files")
    write_json(d / "meta.json", meta)
    return meta


def _model_meta(project, files_dir):
    """3D facts for the library card and for picking: size, triangles, parts, materials, subtype, look it was made for."""
    glb = next(iter(sorted(Path(files_dir).rglob("*.glb"))), None)
    if not glb:
        return None
    from .blender import glb_stats
    try:
        st = glb_stats(glb)
    except Exception:  # noqa: BLE001 - an unreadable file still goes in, just without 3D facts
        return {"format": "glb", "file": glb.name}
    pj = next(iter(sorted(glb.parent.glob("*_params.json"))), None)
    params = _load(pj, {}) if pj else {}
    m = _load(_root(project) / "project.json", {})
    return {"format": "glb", "file": str(glb.relative_to(files_dir)), "tris": st["tris"], "size": st["size"],
            "materials": st["materials"], "parts": st["parts"][:24], "vertex_colors": st["vertex_colors"],
            "anims": st["anims"], "subtype": params.get("subtype") or ("vehicle" if any(x.startswith("wheel_") for x in st["parts"]) else "static"),
            "blender_recipe": params.get("recipe"), "style3d": [m["style3d"]] if m.get("style3d") else [],
            "up": "y", "forward": "+z", "unit": "m"}


def update(item_id, name=None, typ=None, scene=None, tags=None, star=None):
    meta = get(item_id)
    if star is not None:
        meta["star"] = bool(star)
    if name is not None and str(name).strip():
        meta["name"] = str(name).strip()
    if typ is not None:
        _check(typ, meta["scene"])
        meta["type"] = typ
    if scene is not None:
        _check(meta["type"], scene)
        meta["scene"] = scene
    if tags is not None:
        meta["tags"] = [str(t).strip() for t in tags if str(t).strip()][:12]
    write_json(LIB / "items" / item_id / "meta.json", meta)
    return meta


def remove(item_id):
    get(item_id)
    trash = LIB / ".trash"
    trash.mkdir(parents=True, exist_ok=True)
    dst = trash / f"{item_id}-{datetime.datetime.now():%Y%m%d%H%M%S}"
    shutil.move(str(LIB / "items" / item_id), dst)
    return {"removed": item_id, "trash": str(dst)}


def use(item_id, project, overwrite=False):
    """Copy a library item into a project's assets/ (and its recipe into specs/, so it stays editable)."""
    meta = get(item_id)
    root = _root(project)
    d = LIB / "items" / item_id
    A = root / "assets"
    kind, name = meta["source"]["kind"], meta["asset"]
    targets = [(A / "sfx" / f) if kind == "wav" else (A / f) for f in meta["source"]["files"]]
    clash = [str(t.relative_to(root)) for t in targets if t.exists()]
    if clash and not overwrite:
        raise ValueError(f"{', '.join(clash)} already exists in {project} (pass overwrite=true to replace it)")
    for f, t in zip(meta["source"]["files"], targets):
        src = d / "files" / f
        t.parent.mkdir(parents=True, exist_ok=True)
        if t.is_dir():
            shutil.rmtree(t)
        shutil.copytree(src, t) if src.is_dir() else shutil.copy2(src, t)
    rec = meta.get("recipe")
    wrote = None
    if rec:
        data = _load(d / "recipe" / f"{rec}.json", None)
        S = root / "specs"
        if rec in ("char", "voxel", "music", "lowpoly", "toon", "blender"):
            f = S / rec / (meta.get("recipe_file") or f"{name}.json")
            f.parent.mkdir(parents=True, exist_ok=True)
            write_json(f, data)
            wrote = f
        elif rec in ("vfx", "sfx"):
            f = S / "vfx" / "set.json" if rec == "vfx" else S / "sfx.json"
            lst = [x for x in _load(f, []) if (x.get("name") if isinstance(x, dict) else x) != name]
            lst.append(data)
            f.parent.mkdir(parents=True, exist_ok=True)
            write_json(f, lst)
            wrote = f
    meta["used_in"] = sorted(set(meta.get("used_in", [])) | {project})
    write_json(d / "meta.json", meta)
    out = {"id": item_id, "project": project, "copied": [str(t.relative_to(root)) for t in targets],
           "recipe": str(wrote.relative_to(root)) if wrote else None}
    looks = (meta.get("model") or {}).get("style3d") or []
    want = _load(root / "project.json", {}).get("style3d")
    if meta.get("type") == "model" and want and looks and want not in looks:   # a hint, never a block
        out["note"] = f"这个模型是在 {'/'.join(looks)} 风格下做的、没在 {want} 风格下检查过，放进场景后看一眼光照和描边"
    return out


# ---------------------------------------------------------------- design docs, filed by project

def docs():
    """Every project's design docs (read live from the projects, so they never go stale), grouped by project."""
    from .design import parse_doc
    out = []
    P = WORKSHOP / "projects"
    for root in sorted(d for d in P.iterdir() if d.is_dir() and (d / "design").is_dir() and not d.name.startswith(".")):
        rows = []
        for f in sorted((root / "design").rglob("*.md")):
            if f.name in ("INDEX.md", "CHANGELOG.md"):
                continue
            try:
                d = parse_doc(f)
            except Exception:
                continue
            m = d["meta"]
            rows.append({"id": m.get("id") or f.stem, "title": m.get("title") or f.stem, "type": m.get("type", ""), "status": m.get("status", ""),
                         "path": str(f.relative_to(root)), "chars": d["chars"], "tables": len(d["data"]),
                         "updated": datetime.datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M")})
        if rows:
            title = _load(root / "project.json", {}).get("title", root.name)
            out.append({"project": root.name, "title": title, "docs": rows})
    return out


def copy_doc(project, path, to, overwrite=False):
    """Copy a design doc into another project (same place under design/), e.g. to start from a proven system doc."""
    src = (_root(project) / path).resolve()
    if not (src.suffix == ".md" and (_root(project) / "design").resolve() in src.parents and src.exists()):
        raise ValueError("not a design doc")
    dst = _root(to) / src.relative_to(_root(project).resolve())
    if dst.exists() and not overwrite:
        raise ValueError(f"{dst.relative_to(_root(to))} already exists in {to}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return {"copied": str(dst.relative_to(_root(to))), "project": to}


# ---------------------------------------------------------------- offers shown in the studio chat

def _offers_file(project):
    return LIB / "offers" / f"{project}.json"


def offers(project):
    return _load(_offers_file(project), [])


def offer(project, assets, note="", names=None, scenes=None):
    """Record an "add to library?" offer for assets just made; the studio shows it as a card in the chat. The craftsman
    may pass better display names / uses than the guesses (it knows what it just made)."""
    sug, errors = [], []
    for a in assets:
        try:
            g = suggest(project, a)
            if (names or {}).get(a):
                g["name"] = str(names[a]).strip()[:40]
            if (scenes or {}).get(a) in SCENES:
                g["scene"] = scenes[a]
            sug.append(g)
        except ValueError as e:
            errors.append(str(e))
    if not sug:
        raise ValueError("; ".join(errors) or "no assets given")
    have = {(m["source"]["project"], m["asset"]) for m in items()}
    for s in sug:
        s["in_library"] = (project, s["asset"]) in have
    lst = offers(project)
    o = {"id": "o" + secrets.token_hex(4), "project": project, "created": _now(), "note": note, "status": "pending", "items": sug}
    lst.append(o)
    f = _offers_file(project)
    f.parent.mkdir(parents=True, exist_ok=True)
    write_json(f, lst[-40:])
    return o, errors


def resolve(project, offer_id, status, added=()):
    lst = offers(project)
    for o in lst:
        if o["id"] == offer_id:
            o["status"], o["added"], o["resolved"] = status, list(added), _now()
    write_json(_offers_file(project), lst)


# ---------------------------------------------------------------- tools

def _brief(m):
    return {k: m[k] for k in ("id", "name", "asset", "type", "scene", "tags", "created", "used_in")} | \
        {"type_label": TYPES[m["type"]], "scene_label": SCENES[m["scene"]], "from": m["source"]["project"], "recipe": m.get("recipe")}


@tool("library_offer", "After making new assets the user may want to keep (characters, monsters, props, effects, UI, "
      "sounds, music), call this ONCE at the end of the turn with their names: the studio shows the user a card with a "
      "suggested library name, asset type and use for each, and the user picks what goes into the asset library (they can "
      "rename and reclassify there). Don't ask about the library in text. Returns the suggestions.",
      {"project": PROJ, "assets": {"type": "array", "items": {"type": "string"},
                                   "description": "asset names (folder under assets/, or a sound name) made this turn"},
       "note": {"type": "string", "default": "", "description": "one short line on what these are"},
       "names": {"type": "object", "description": "optional {asset: 中文显示名} — give each a short Chinese name, e.g. {\"copper_lantern\": \"铜灯笼\"}"},
       "scenes": {"type": "object", "description": f"optional {{asset: use}} when you know better than the guess; use is one of {', '.join(SCENES)}"}},
      ["assets"])
def t_offer(args):
    o, errors = offer(args["project"], args.get("assets") or [], args.get("note", ""), args.get("names"), args.get("scenes"))
    return {"offer": o["id"], "suggestions": [{k: s[k] for k in ("asset", "name", "type", "scene", "in_library")} for s in o["items"]],
            "not_found": errors, "types": TYPES, "scenes": SCENES}


@tool("library_add", "Put a project asset into the asset library directly (when the user asks to keep it). Name, type "
      f"({'/'.join(TYPES)}) and use ({'/'.join(SCENES)}) are suggested when left out.",
      {"project": PROJ, "asset": {"type": "string"}, "name": {"type": "string"}, "type": {"type": "string", "enum": list(TYPES)},
       "scene": {"type": "string", "enum": list(SCENES)}, "tags": {"type": "array", "items": {"type": "string"}}}, ["asset"])
def t_add(args):
    return {"added": _brief(add(args["project"], args["asset"], args.get("name"), args.get("type"), args.get("scene"), args.get("tags")))}


@tool("library_list", "Search the asset library (shared by every project): filter by asset type, by use, or by text in the "
      "name/tags. Use it before making an asset from scratch: something close may already be there.",
      {"type": {"type": "string", "default": ""}, "scene": {"type": "string", "default": ""}, "query": {"type": "string", "default": ""}})
def t_list(args):
    q = (args.get("query") or "").lower()
    out = [m for m in items() if (not args.get("type") or m["type"] == args["type"]) and (not args.get("scene") or m["scene"] == args["scene"])
           and (not q or q in (m["name"] + " " + m["asset"] + " " + " ".join(m.get("tags", []))).lower())]
    return {"items": [_brief(m) for m in out], "count": len(out), "types": TYPES, "scenes": SCENES}


@tool("library_use", "Copy an asset-library item into a project's assets/ (with its recipe in specs/, so the asset "
      "workbench can still edit it). Rebuild afterwards (project_build steps engine) so the game imports it.",
      {"id": {"type": "string"}, "project": PROJ, "overwrite": {"type": "boolean", "default": False}}, ["id"])
def t_use(args):
    return use(args["id"], args["project"], bool(args.get("overwrite")))
