"""Offline concept pass: read a one-line brief and give a freshly scaffolded project its own look and sound before
the first build — scene theme, hero and NPC appearance, music key/mode/tempo and level names — from keyword rules.
It needs no model and no network, so a new game never ships as the bare template. The studio then lets Claude Code
refine the story and details on top of it when the local CLI is signed in."""
import json
from pathlib import Path

from .core import WORKSHOP, write_json
from .tools import tool, PROJ

# theme → keywords (first match by score wins), palette for the cast, music mood, level names
THEMES = {
    "storm": {"kw": ["雨", "暴雨", "雷", "海", "港", "灯塔", "渔", "潮", "浪", "岸", "崖", "船", "夜", "storm", "rain", "sea"],
              "hero": {"shirt": "gold:3", "hair": "gold:3", "pants": "blue:1", "accent": "red:3", "scarf": "red:3", "boots": "grey:1"},
              "hair_hint": "hood", "npc": {"shirt": "blue:1", "pants": "grey:1", "hair": "grey:4", "accent": "gold:3"},
              "music": {"title": (72, "A", "minor", "calm"), "level": (108, "D", "minor", "explore")},
              "names": [("崖下码头", "Cliffside Pier"), ("风暴栈桥", "Storm Jetty"), ("灯塔之巅", "Lighthouse Crown")]},
    "snow": {"kw": ["雪", "冰", "极地", "企鹅", "寒", "冬", "霜", "雪山", "冰原", "天文台", "snow", "ice", "polar", "winter"],
             "hero": {"shirt": "red:2", "hair": "red:3", "pants": "blue:1", "accent": "gold:3", "scarf": "gold:3", "boots": "brown:1"},
             "hair_hint": "hood", "npc": {"shirt": "teal:1", "pants": "grey:2", "hair": "grey:5", "accent": "ice:3"},
             "music": {"title": (80, "E", "major", "calm"), "level": (120, "A", "major", "explore")},
             "names": [("冰原驿站", "Frost Station"), ("风雪山径", "Blizzard Trail"), ("星空天文台", "Starlit Observatory")]},
    "desert": {"kw": ["沙", "漠", "沙漠", "金字塔", "驼", "绿洲", "峡谷", "烈日", "商队", "desert", "sand", "dune"],
               "hero": {"shirt": "teal:2", "hair": "brown:3", "pants": "brown:2", "accent": "gold:3", "scarf": "teal:3", "boots": "brown:1"},
               "hair_hint": "hood", "npc": {"shirt": "rust:2", "pants": "brown:1", "hair": "grey:4", "accent": "gold:3"},
               "music": {"title": (76, "D", "minor", "calm"), "level": (112, "E", "minor", "explore")},
               "names": [("绿洲集市", "Oasis Bazaar"), ("赤砂峡谷", "Red Sand Canyon"), ("日落神殿", "Sunset Temple")]},
    "cavern": {"kw": ["洞", "矿", "地下", "水晶", "蘑菇", "地穴", "深渊", "萤石", "cave", "mine", "crystal"],
               "hero": {"shirt": "fire:3", "hair": "gold:2", "pants": "grey:1", "accent": "gold:3", "scarf": "gold:3", "boots": "brown:1"},
               "hair_hint": "helmet", "npc": {"shirt": "magic:2", "pants": "purple:1", "hair": "grey:4", "accent": "magic:3"},
               "music": {"title": (70, "C", "minor", "calm"), "level": (104, "G", "minor", "explore")},
               "names": [("矿道入口", "Mine Mouth"), ("水晶回廊", "Crystal Hall"), ("深处的光", "Light Below")]},
    "ruins": {"kw": ["遗迹", "古", "神殿", "废墟", "石像", "王国", "考古", "失落", "ruin", "temple", "ancient"],
              "hero": {"shirt": "rust:2", "pants": "brown:1", "accent": "gold:3", "scarf": "gold:3", "boots": "brown:1"},
              "hair_hint": "short", "npc": {"shirt": "teal:2", "pants": "grey:2", "hair": "grey:4", "accent": "gold:3"},
              "music": {"title": (78, "F", "major", "calm"), "level": (114, "C", "major", "explore")},
              "names": [("苔藓阶梯", "Mossy Steps"), ("断柱长廊", "Broken Colonnade"), ("沉睡王座", "Sleeping Throne")]},
    "meadow": {"kw": ["林", "森", "草", "花", "萤", "黄昏", "田", "村", "forest", "meadow"],
               "hero": None, "hair_hint": None, "npc": None, "music": None,
               "names": [("林间小路", "Woodland Path"), ("黄昏栈道", "Dusk Boardwalk"), ("山丘尽头", "Hilltop")]},
}
# what the hero is → silhouette (hair slot doubles as hat/helmet/hood)
CAST = [(["机器人", "机甲", "robot", "宇航", "骑士", "盔甲", "knight"], {"hair": "helmet", "skin": "grey:4"}),
        (["企鹅", "penguin"], {"hair": "hood", "colors_hair": "grey:1", "shirt": "grey:1", "pants": "grey:1", "accent": "gold:3"}),
        (["猫", "狐", "兔", "熊", "cat", "fox"], {"hair": "hood"}),
        (["老人", "爷爷", "奶奶", "巫", "法师", "wizard"], {"hair": "long"}),
        (["少女", "女孩", "公主", "girl"], {"hair": "long"}),
        (["邮差", "信", "送", "post", "mail"], {"accent": "gold:3"})]


def pick_theme(brief):
    text = brief.lower()
    best, score = "meadow", 0
    for th, d in THEMES.items():
        s = sum(text.count(k) for k in d["kw"])
        if s > score:
            best, score = th, s
    return best


def apply(project, brief, title=None):
    root = WORKSHOP / "projects" / project
    mp = root / "project.json"
    m = json.loads(mp.read_text())
    if m.get("genre") == "towerdef":         # tower defense: the map palette follows the brief
        theme = pick_theme(brief)
        m["td_theme"] = {"desert": "desert", "snow": "snow", "cavern": "crypt", "ruins": "crypt"}.get(theme, "meadow")
    elif m.get("genre") != "platformer":     # topdown and cards keep their kit; only the cast and music change
        theme = None
    else:
        theme = pick_theme(brief)
        m["side_theme"] = theme
    d = THEMES.get(theme or pick_theme(brief))
    changed = []
    hero_p = root / "specs" / "char" / "hero.json"
    if hero_p.exists():
        h = json.loads(hero_p.read_text())
        if d.get("hero"):
            h["colors"].update(d["hero"])
            if d.get("hair_hint"):
                h["hair"] = d["hair_hint"]
            h["scarf"] = True
        for kws, look in CAST:
            if any(k in brief.lower() for k in kws):
                for k, v in look.items():
                    if k == "hair":
                        h["hair"] = v
                    elif k == "colors_hair":
                        h["colors"]["hair"] = v
                    else:
                        h["colors"][k] = v
                break
        write_json(hero_p, h)
        changed.append("specs/char/hero.json")
    npc_p = root / "specs" / "char" / "keeper.json"
    if npc_p.exists() and d.get("npc"):
        k = json.loads(npc_p.read_text())
        k["colors"].update(d["npc"])
        write_json(npc_p, k)
        changed.append("specs/char/keeper.json")
    if d.get("music"):
        for f in sorted((root / "specs" / "music").glob("*.json")):
            if "boss" in f.stem:             # the boss track keeps its own drive
                continue
            sp = json.loads(f.read_text())
            bpm, key, mode, feel = d["music"]["title" if "title" in f.stem else "level"]
            sp.update({"bpm": bpm, "key": key, "mode": mode, "feel": feel})
            write_json(f, sp)
            changed.append(str(f.relative_to(root)))
    if m.get("levels"):
        for lv, (zh, en) in zip(m["levels"], d["names"]):
            lv["title"], lv["title_en"] = zh, en
    write_json(mp, m)
    changed.append("project.json")
    return {"theme": theme, "hero": json.loads(hero_p.read_text()) if hero_p.exists() else None, "changed": changed,
            "levels": [l.get("title") for l in m.get("levels", [])]}


@tool("project_concept", "Offline concept pass for a freshly made project: from the one-line brief pick the side-view "
      "scene theme (meadow, ruins, storm, snow, desert, cavern), restyle the hero and opening NPC, set the music key, "
      "mode and tempo, and name the levels. Keyword rules, no model needed; run before project_build.",
      {"project": PROJ, "brief": {"type": "string", "description": "one-line pitch; default: the manifest's brief"}})
def project_concept(args):
    p = args["project"]
    m = json.loads((WORKSHOP / "projects" / p / "project.json").read_text())
    return apply(p, args.get("brief") or m.get("brief", ""), m.get("title"))
