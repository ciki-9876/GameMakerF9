"""Game modules: one way to cut any game into the parts a designer thinks in — concept, systems, levels and maps,
characters, enemies, items and cards, numbers, story, UI and text, art, audio, tech, launch, online, monetization.

Nothing is moved around for this. A module is a view over what the project already has:
- design docs: a doc's front matter `module: level` puts it in a module; without it the doc type, id and title decide
  (every `type: system` doc is also listed in the 系统 module, which shows all systems of the game);
- data tables: by table name (enemies → 敌人, cards → 物品与卡牌, fights / rooms / map → 关卡), else the doc's module;
- assets: by use (character → 角色, monster → 敌人, ui → 界面, sounds → 音频, the rest → 美术);
- code: files under code/ that project.json links to a module (`module_link`), else guessed from the file name.

A project enables the modules it needs (project.json "modules"); by default every module that has something in it, plus
构思 and 系统. The studio shows one visual page per module, and a chat turn can be bound to a module so whatever the
craftsman makes lands there."""
import json
import re
from pathlib import Path

from .core import WORKSHOP, write_json
from .tools import tool, PROJ

MODULES = [
    ("concept", "构思与核心循环", "💡", "愿景、目标玩家、核心循环、原型假设和范围"),
    ("system", "系统", "⚙️", "游戏里的全部系统功能：规则、参数、和其他系统的关系"),
    ("level", "关卡与地图", "🗺️", "关卡、房间、地图结构、遭遇顺序和节奏"),
    ("character", "角色", "🧙", "主角和 NPC：属性、能力、动作和外观"),
    ("enemy", "敌人与首领", "👾", "敌人、精英和首领：数值、行为（意图 / AI）和出场"),
    ("item", "物品与卡牌", "🃏", "卡牌、道具、装备、遗物、升级和奖励"),
    ("numbers", "数值与成长", "📈", "数值表、成长曲线、经济、掉落和平衡模拟"),
    ("narrative", "剧情与对白", "📜", "世界观、人物关系、任务、对白和环境叙事"),
    ("ui", "界面与文本", "🖥️", "HUD、菜单、新手引导、设置和全部界面文字（多语言）"),
    ("art", "美术与场景", "🎨", "美术风格、场景、道具、特效素材"),
    ("audio", "音频", "🎵", "音效和音乐"),
    ("tech", "技术与存档", "🔧", "架构、代码、存档、设置、性能和平台"),
    ("launch", "发行与成就", "🚀", "商店页、成就、版本号、更新日志和发布清单"),
    ("online", "联机与社交", "🌐", "联机、排行榜、好友、分享（单机游戏多半用不到）"),
    ("monetization", "商业化", "💰", "定价、内购、广告（守住不用黑暗模式的底线）"),
]
IDS = [m[0] for m in MODULES]
INFO = {m[0]: {"id": m[0], "name": m[1], "icon": m[2], "desc": m[3]} for m in MODULES}
ALWAYS = ("concept", "system")

# words in a doc id / title / table name / file name → module (first match wins; checked in this order)
KW = [
    ("ui", r"\bui\b|hud|menu|tutorial|onboard|strings?\b|text|i18n|locali|settings_ui|界面|菜单|引导|文本|字符串"),
    ("level", r"map|level|room|stage|floor|world|fight|encounter|wave|route|关卡|地图|房间|楼层|遭遇|路线"),
    ("enemy", r"enem|boss|monster|elite|intent|敌人|首领|怪物|精英|意图"),
    ("item", r"card|item|relic|weapon|equip|upgrade|reward|loot|potion|shop|deck|卡牌|物品|道具|装备|遗物|奖励|商店|牌组"),
    ("character", r"player|hero|char|npc|party|主角|角色|人物"),
    ("numbers", r"balance|curve|econom|sim|xp\b|progress|numbers|数值|成长|经济|曲线"),
    ("narrative", r"story|dialog|quest|lore|plot|剧情|对白|任务|世界观"),
    ("audio", r"sfx|music|audio|sound|音效|音乐|配乐"),
    ("launch", r"launch|store|achiev|release|steam|itch|发行|成就|商店页"),
    ("online", r"online|multiplayer|leaderboard|friend|联机|排行"),
    ("monetization", r"monet|iap|purchase|ads?\b|付费|内购|广告"),
    ("tech", r"tech|arch|save|engine|perf|platform|boot|main|技术|存档|架构"),
]


def _kw(text):
    t = str(text or "").lower()
    for mid, pat in KW:
        if re.search(pat, t):
            return mid
    return None


def doc_module(meta, path=""):
    """The module a design doc belongs to."""
    m = str(meta.get("module", "")).strip()
    if m in INFO:
        return m
    t = meta.get("type")
    words = f"{meta.get('id', '')} {meta.get('title', '')} {Path(str(path)).stem}"
    if t in ("vision", "loop", "proto") or str(meta.get("id", "")).upper().startswith(("SCOPE", "VISION", "CORE")):
        return "concept"
    if t == "level":
        return "level"
    if t == "narrative":
        return "narrative"
    if t == "balance":
        return "numbers"
    if t == "tech":
        return "tech"
    k = _kw(words)
    if t == "system":
        return k if k in ("ui", "level", "launch", "online", "monetization") else "system"
    if t == "content":
        return k if k and k not in ("tech", "numbers") else "item"
    return k or "concept"


def table_module(table, doc_mod):
    k = _kw(table)
    return k if k and k not in ("tech",) else doc_mod


CODE_EXT = (".js", ".mjs", ".gd", ".py", ".json", ".tscn", ".cs", ".ts")


def code_files(root):
    c = root / "code"
    if not c.is_dir():
        return []
    return sorted(str(f.relative_to(root)) for f in c.rglob("*") if f.is_file() and f.suffix in CODE_EXT
                  and "__pycache__" not in f.parts)


def _asset_modules(project, root):
    """{asset name: module} by the library's use classifier."""
    from . import library as L
    out = {}
    A = root / "assets"
    if not A.is_dir():
        return out
    rows = L._data_rows(root)
    names = [d.name for d in sorted(A.iterdir()) if d.is_dir() and d.name != "sfx"]
    names += [f.stem for f in sorted((A / "sfx").glob("*.wav"))] if (A / "sfx").is_dir() else []
    for n in names:
        try:
            loc = L.locate(project, n)
            typ = L._type_of(loc)
            scene = L._scene_of(root, loc, typ, rows)
        except Exception:
            continue
        out[n] = ("audio" if typ in ("sound", "music") else {"character": "character", "npc": "character", "monster": "enemy",
                                                              "ui": "ui"}.get(scene, "art"))
    return out


def manifest(root):
    try:
        return json.loads((root / "project.json").read_text())
    except (OSError, json.JSONDecodeError):
        return {}


def overview(project):
    """Every module with what the project has in it, and which modules the project uses."""
    from .design import load_all
    root = WORKSHOP / "projects" / project
    if not root.is_dir():
        raise ValueError(f"no project {project}")
    man = manifest(root)
    links = man.get("module_code") or {}
    mods = {m: {**INFO[m], "docs": [], "tables": [], "assets": [], "code": []} for m in IDS}
    for d in load_all(project):
        meta = d["meta"]
        rel = str(Path(d["path"]).relative_to(root))
        dm = doc_module(meta, rel)
        entry = {"id": meta.get("id"), "title": meta.get("title"), "type": meta.get("type"), "status": meta.get("status"),
                 "path": rel, "explicit": str(meta.get("module", "")) in INFO}
        mods[dm]["docs"].append(entry)
        if meta.get("type") == "system" and dm != "system":
            mods["system"]["docs"].append({**entry, "also": dm})
        for i, t in enumerate(d["data"]):
            tm = table_module(t["table"], dm)
            mods[tm]["tables"].append({"table": t["table"], "doc": meta.get("id"), "path": rel, "index": i,
                                       "rows": len(t["rows"]) if isinstance(t["rows"], list) else 0})
    for n, m in _asset_modules(project, root).items():
        mods[m]["assets"].append(n)
    linked = {f: m for m, fs in links.items() for f in fs if m in INFO}
    for f in code_files(root):
        m = linked.get(f) or table_module(Path(f).stem, None) or "system"
        mods[m]["code"].append(f)
    for m in mods.values():
        m["count"] = len(m["docs"]) + len(m["tables"]) + len(m["assets"]) + len(m["code"])
    enabled = man.get("modules")
    if not isinstance(enabled, list):
        enabled = [m for m in IDS if m in ALWAYS or mods[m]["count"]]
    return {"project": project, "enabled": [m for m in IDS if m in enabled], "modules": [mods[m] for m in IDS]}


def enable(project, module, on=True):
    if module not in INFO:
        raise ValueError(f"unknown module {module}; one of {', '.join(IDS)}")
    root = WORKSHOP / "projects" / project
    cur = overview(project)["enabled"]
    man = manifest(root)
    new = [m for m in IDS if (m in cur and m != module) or (m == module and on)]
    man["modules"] = new
    write_json(root / "project.json", man)
    return new


def link(project, module, files):
    """Record that code files implement a module (what a blueprint of the module will package)."""
    if module not in INFO:
        raise ValueError(f"unknown module {module}")
    root = WORKSHOP / "projects" / project
    bad = [f for f in files if not (root / f).is_file()]
    if bad:
        raise ValueError(f"not files in the project: {', '.join(bad)}")
    man = manifest(root)
    mc = man.setdefault("module_code", {})
    for m in list(mc):
        mc[m] = [f for f in mc[m] if f not in files]
    mc[module] = sorted(set(mc.get(module, [])) | set(files))
    if isinstance(man.get("modules"), list) and module not in man["modules"]:
        man["modules"] = [m for m in IDS if m in man["modules"] or m == module]
    write_json(root / "project.json", man)
    return mc[module]


def brief(project, module):
    """A short text of what a module holds, for the craftsman's turn when the chat is bound to it."""
    o = overview(project)
    m = next(x for x in o["modules"] if x["id"] == module)
    lines = [f"模块：{m['name']}（{m['id']}）— {m['desc']}"]
    if m["docs"]:
        lines.append("文稿：" + "；".join(f"{d['id']}《{d['title']}》{d['path']}" for d in m["docs"][:12]))
    if m["tables"]:
        lines.append("数据表：" + "、".join(f"{t['table']}（{t['doc']}，{t['rows']} 行）" for t in m["tables"][:12]))
    if m["assets"]:
        lines.append("资产：" + "、".join(m["assets"][:20]))
    if m["code"]:
        lines.append("代码：" + "、".join(m["code"][:20]))
    if len(lines) == 1:
        lines.append("这个模块现在还是空的。")
    return "\n".join(lines)


FOLDER = {"concept": "loop", "system": "system", "level": "level", "character": "content", "enemy": "content",
          "item": "content", "numbers": "balance", "narrative": "narrative", "ui": "system", "art": "content",
          "audio": "content", "tech": "tech", "launch": "launch", "online": "system", "monetization": "system"}


@tool("module_list", "The game's modules (concept, system, level/map, character, enemy, item/card, numbers, narrative, "
      "ui/text, art, audio, tech, launch, online, monetization): which the project uses and what docs, data tables, "
      "assets and code each holds. Pass module for one module's detail.",
      {"project": PROJ, "module": {"type": "string", "default": ""}})
def t_list(args):
    p = args.get("project", "")
    o = overview(p)
    mid = args.get("module") or ""
    if mid:
        if mid not in INFO:
            raise ValueError(f"unknown module {mid}; one of {', '.join(IDS)}")
        m = next(x for x in o["modules"] if x["id"] == mid)
        return {**m, "enabled": mid in o["enabled"], "doc_folder": f"design/{FOLDER[mid]}/",
                "how_to_land": f"新文稿放 design/{FOLDER[mid]}/，front matter 写 module: {mid}；实现它的代码文件用 module_link 登记到 {mid}"}
    return {"enabled": o["enabled"],
            "modules": [{"id": m["id"], "name": m["name"], "desc": m["desc"], "enabled": m["id"] in o["enabled"],
                         "docs": [d["id"] for d in m["docs"]], "tables": [t["table"] for t in m["tables"]],
                         "assets": len(m["assets"]), "code": m["code"]} for m in o["modules"]]}


@tool("module_link", "Record which code files implement a module (and enable the module), so the module page shows them "
      "and 保存为设计图纸 packages them. files are paths inside the project, e.g. code/game/map.js.",
      {"project": PROJ, "module": {"type": "string"}, "files": {"type": "array", "items": {"type": "string"}}},
      ["module", "files"])
def t_link(args):
    return {"module": args["module"], "code": link(args.get("project", ""), args["module"], args.get("files") or [])}


@tool("module_enable", "Turn a module on or off for the project (only changes which module pages the studio shows).",
      {"project": PROJ, "module": {"type": "string"}, "on": {"type": "boolean", "default": True}}, ["module"])
def t_enable(args):
    return {"enabled": enable(args.get("project", ""), args["module"], args.get("on", True) is not False)}
