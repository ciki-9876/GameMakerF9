"""Level design tools: room generator with a difficulty budget and pacing curve, connectivity / spawn-safety checks,
room metrics, preview renders, and write-back into the LEVEL-ROOMS design doc (```data table=rooms mode=raw).

Room = {"name", "legend": {letter: enemy_id}, "layout": [str]} using the Room legend of the Godot framework:
# wall  T torch wall  B banner wall  D door  . floor  P player  K NPC  C chest  o barrel  c crate  p pot  I pillar
F brazier  x bones  E exit
"""
import json
import re
from collections import deque
from pathlib import Path

import numpy as np

from .core import WORKSHOP, Report
from .tools import tool, PROJ

COST = {"slime": 1, "bat": 1, "skeleton": 2, "brute": 6}
LETTER = {"slime": "m", "bat": "b", "skeleton": "S", "brute": "W"}
SOLID = set("#TBDoIcpF$")
WALKABLE = set(".PKCxE") | set(LETTER.values())


def _grid(w, h):
    g = [["." for _ in range(w)] for _ in range(h)]
    for x in range(w):
        g[0][x] = g[h - 1][x] = "#"
    for y in range(h):
        g[y][0] = g[y][w - 1] = "#"
    return g


def generate_room(name, w, h, budget, enemies, rng, chest=False, npc=False, boss=None, style="hall"):
    g = _grid(w, h)
    for x in range(2, w - 2, 4):                                 # torches / banners along the top wall
        g[0][x] = "T" if (x // 4) % 2 == 0 else "B"
    g[0][w // 2] = "D"
    # obstacles: mirrored pillar pairs (Gungeon-style cover), never in the spawn lane
    if style != "arena":
        for _ in range(int(rng.integers(1, 3))):
            px, py = int(rng.integers(3, w // 2 - 1)), int(rng.integers(2, h - 2))
            for xx in (px, w - 1 - px):
                if g[py][xx] == "." and abs(py - h // 2) > 0:
                    g[py][xx] = "I"
    else:
        for (px, py) in ((3, 2), (w - 4, 2), (3, h - 3), (w - 4, h - 3)):
            g[py][px] = "F"
    # props along the bottom wall
    for x in range(1, w - 1):
        if g[h - 2][x] == "." and rng.random() < 0.18:
            g[h - 2][x] = str(rng.choice(["o", "c", "p", "x"]))
    sy = h // 2
    g[sy][1] = "P"
    g[sy][w - 1] = "E"           # exit cut into the right wall
    if npc:
        g[2][2] = "K"
    if chest:
        g[2][w - 3] = "C"
    # enemies by budget, at least 6 cells from the player spawn
    legend, placed, spent = {}, [], 0
    pool = [e for e in enemies if COST[e] <= budget]
    if boss:
        cx, cy = w // 2 + 2, sy
        g[cy][cx] = LETTER[boss]
        legend[LETTER[boss]] = boss
        spent += COST[boss]
        placed.append(boss)
    tries = 0
    while spent < budget and pool and tries < 200:
        tries += 1
        e = str(rng.choice(pool))
        if spent + COST[e] > budget:
            pool = [p for p in pool if spent + COST[p] <= budget]
            continue
        x, y = int(rng.integers(2, w - 2)), int(rng.integers(1, h - 1))
        if g[y][x] != "." or abs(x - 1) + abs(y - sy) < 6:
            continue
        g[y][x] = LETTER[e]
        legend[LETTER[e]] = e
        spent += COST[e]
        placed.append(e)
    return {"name": name, "legend": legend, "layout": ["".join(r) for r in g], "budget": spent, "enemies": placed}


def flood(layout, start):
    h, w = len(layout), len(layout[0])
    seen = {start}
    q = deque([start])
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen and layout[ny][nx] not in SOLID and layout[ny][nx] != "#":
                seen.add((nx, ny))
                q.append((nx, ny))
    return seen


def find(layout, ch):
    return [(x, y) for y, r in enumerate(layout) for x, c in enumerate(r) if c == ch]


def metrics(room):
    lay = room["layout"]
    h, w = len(lay), len(lay[0])
    p = find(lay, "P")
    floor = [(x, y) for y in range(h) for x in range(w) if lay[y][x] not in SOLID and lay[y][x] != "#"]
    reach = flood(lay, p[0]) if p else set()
    exits = find(lay, "E")
    enemies = [(x, y, c) for y, r in enumerate(lay) for x, c in enumerate(r) if c in room.get("legend", {})]
    dist = None
    if p and exits:
        # BFS distance
        D = {p[0]: 0}
        q = deque([p[0]])
        while q:
            x, y = q.popleft()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (x + dx, y + dy)
                if n in reach and n not in D:
                    D[n] = D[(x, y)] + 1
                    q.append(n)
        dist = D.get(exits[0])
    cover = sum(1 for y in range(1, h - 1) for x in range(1, w - 1) if lay[y][x] in "IoFc")
    return {"size": [w, h], "floor_cells": len(floor), "reachable": len(reach), "all_reachable": len(reach) == len(floor),
            "exit_path": dist, "enemy_count": len(enemies), "budget": sum(COST.get(room["legend"][c], 0) for _, _, c in enemies),
            "min_spawn_dist": min((abs(x - p[0][0]) + abs(y - p[0][1]) for x, y, _ in enemies), default=None) if p else None,
            "cover": cover, "open_ratio": round(len(floor) / ((w - 2) * (h - 2)), 2)}


def check_rooms(rooms, rep):
    for i, r in enumerate(rooms):
        m = metrics(r)
        n = r.get("name", i)
        rep.check(f"{n}: 所有地面连通", m["all_reachable"], f"{m['reachable']}/{m['floor_cells']}")
        last = i == len(rooms) - 1
        rep.check(f"{n}: 出口可达", m["exit_path"] is not None or last, f"路径 {m['exit_path']} 格")
        rep.check(f"{n}: 敌人离出生点 ≥ 5 格", m["min_spawn_dist"] is None or m["min_spawn_dist"] >= 5, str(m["min_spawn_dist"]))
        rep.check(f"{n}: 行宽一致", len({len(x) for x in r["layout"]}) == 1)
        r["metrics"] = m
    budgets = [r["metrics"]["budget"] for r in rooms if r.get("kind") != "shop"]
    rep.check("难度曲线整体上升（预算不下降超过 1）", all(b2 >= b1 - 1 for b1, b2 in zip(budgets, budgets[1:])), str(budgets))
    return rooms


def _doc(project):
    return WORKSHOP / "projects" / project / "design" / "level" / "level-rooms.md"


def write_rooms_doc(project, rooms, pacing):
    p = _doc(project)
    clean = [{k: v for k, v in r.items() if k in ("name", "kind", "legend", "layout")} for r in rooms]
    block = "```data table=rooms mode=raw\n" + json.dumps({"rooms": clean}, ensure_ascii=False, indent=1) + "\n```"
    rows = "\n".join(f"| {r['name']} | {r['metrics']['size'][0]}×{r['metrics']['size'][1]} | {r['metrics']['budget']} | "
                     f"{'、'.join(r.get('enemies', [])) or '—'} | {r['metrics']['exit_path']} | {r['metrics']['cover']} |" for r in rooms)
    body = f"""---
id: LEVEL-ROOMS
type: level
title: 关卡与房间
status: review
owner: Claude
links: [CORE-LOOP, DATA-ENEMIES]
refs: [Enter the Gungeon, Spelunky]
---

# 关卡与房间

## 概述

一局 {len(rooms)} 个房间。入口和大厅手工设计，其余由 `level_generate` 按难度预算生成（种子可复现），保证地面全连通、出口可达、敌人离出生点至少 5 格。敌人成本：史莱姆 1、蝙蝠 1、骷髅 2、骷髅守卫 6（见 [[DATA-ENEMIES]]）。

## 节奏

预算曲线：{' → '.join(str(b) for b in pacing)}。前两间教学（单一敌种），中段混编，最后一间是守卫之间（[[CORE-LOOP]]）。

| 房间 | 尺寸 | 预算 | 敌人 | 出口路径（格） | 掩体 |
| --- | --- | --- | --- | --- | --- |
{rows}

## 房间模板

预览图：`review/level_rooms.png`。

{block}
"""
    p.write_text(body)
    return p


HANDMADE = [
    {"name": "entrance", "legend": {"m": "slime"}, "layout": [
        "##T####B####T##", "#.............#", "#.K...........#", "#P............E", "#..........m..#", "#o.........I..#", "###############"]},
    {"name": "hall", "legend": {"S": "skeleton", "m": "slime", "b": "bat"}, "layout": [
        "##T####B####D####T##", "#..................#", "#..I.....F.....I...#", "#..........b.......#", "#P.........S.....C.E",
        "#.....m............#", "#..I...........I...#", "#oc.............x.p#", "####################"]},
]


SHOP = {"name": "shop", "kind": "shop", "legend": {}, "layout": [
    "####T###T####", "#...........#", "#..$..$..$..#", "#...........#", "#P..........E", "#o.........c#", "#############"]}


@tool("level_generate", "Generate the run's rooms: hand-made intro rooms + procedural rooms by difficulty budget + a boss "
      "arena; checks connectivity, exit reachability and spawn safety; writes them into the LEVEL-ROOMS design doc and "
      "renders previews to review/level_rooms.png.",
      {"project": PROJ, "seed": {"type": "integer", "default": 7}, "pacing": {"type": "array", "default": [1, 4, 5, 6, 9]},
       "boss": {"type": "string", "default": "brute"}, "shop": {"type": "boolean", "default": True}})
def level_generate(args):
    project = args.get("project", "ember_crypt")
    rng = np.random.default_rng(args.get("seed", 7))
    pacing = args.get("pacing", [1, 4, 5, 6, 9])
    rooms = [dict(r) for r in HANDMADE]
    for r in rooms:
        r["enemies"] = [r["legend"][c] for row in r["layout"] for c in row if c in r["legend"]]
    gen_budgets = pacing[2:]
    for i, b in enumerate(gen_budgets[:-1] if args.get("boss", "brute") else gen_budgets):
        rooms.append(generate_room(f"deep_{i + 1}", 18, 10, b, ["slime", "bat", "skeleton"], rng, chest=True))
    if args.get("shop", True):   # quiet shop right before the boss (Gungeon places shops off the critical fights)
        sr = dict(SHOP)
        sr["enemies"] = []
        rooms.append(sr)
    if args.get("boss", "brute"):
        r = generate_room("warden", 16, 10, gen_budgets[-1], ["bat", "slime"], rng, boss=args.get("boss", "brute"), style="arena")
        r["layout"] = [row.replace("E", "#") for row in r["layout"]]      # final room: victory instead of exit
        rooms.append(r)
    rep = Report(f"level:{project}")
    check_rooms(rooms, rep)
    doc = write_rooms_doc(project, rooms, [r["metrics"]["budget"] for r in rooms])
    prev = preview(project, rooms)
    return {"rooms": [{"name": r["name"], **r["metrics"]} for r in rooms], "doc": str(doc), "preview": str(prev),
            "check": rep.dict(), "check_text": rep.text()}


def preview(project, rooms):
    from PIL import Image, ImageDraw
    from . import env
    from .core import Style
    st = Style.load("ember")
    assets = WORKSHOP / "projects" / project / "assets"
    tiles = {}
    for k in env.kit_specs():
        f = assets / "crypt_kit" / k / f"{k}.png"
        if f.exists():
            tiles[k] = Image.open(f).convert("RGBA")
    if not tiles:
        tiles, _ = env.render_kit(None)
    sprites = {}
    for n in ("hero", "slime", "bat", "skeleton", "brute", "keeper", "chest"):
        f = assets / n / f"{n}.png"
        j = assets / n / f"{n}.json"
        if f.exists() and j.exists():
            meta = json.loads(j.read_text())
            cw, ch = meta["cell"]
            sprites[n] = (Image.open(f).convert("RGBA").crop((0, 0, cw, ch)), meta["origin"])
    imgs = []
    for r in rooms:
        lay = r["layout"]
        base = [re.sub(r"[^#TBD ]", ".", row) for row in lay]
        actors = []
        prop = {"o": "barrel", "c": "crate", "p": "pot", "I": "pillar", "F": "brazier", "x": "bones"}
        for y, row in enumerate(lay):
            for x, c in enumerate(row):
                fx, fy = x * 16 + 8, y * 16 + 16 + 14
                name = {"P": "hero", "K": "keeper", "C": "chest"}.get(c) or r["legend"].get(c)
                if name and name in sprites:
                    im, o = sprites[name]
                    actors.append((im, fx, fy, o[0], o[1]))
                elif c in prop:
                    t = tiles[prop[c]]
                    actors.append((t, fx, fy, t.width / 2, t.height))
        img = env.compose(base, tiles, actors, style=st)
        d = ImageDraw.Draw(img)
        d.text((4, 2), f"{r['name']}  budget {r['metrics']['budget']}", fill=(234, 212, 170))
        imgs.append(img)
    W = max(i.width for i in imgs) * 2 + 8
    rows = (len(imgs) + 1) // 2
    H = sum(max(imgs[k].height for k in range(j * 2, min(len(imgs), j * 2 + 2))) + 8 for j in range(rows))
    board = Image.new("RGBA", (W, H), (24, 20, 37, 255))
    y = 0
    for j in range(rows):
        hh = 0
        for k in range(2):
            idx = j * 2 + k
            if idx < len(imgs):
                board.alpha_composite(imgs[idx], (k * (W // 2), y))
                hh = max(hh, imgs[idx].height)
        y += hh + 8
    out = WORKSHOP / "projects" / project / "review" / "level_rooms.png"
    out.parent.mkdir(exist_ok=True)
    board = board.resize((board.width * 2, board.height * 2), Image.NEAREST)
    board.save(out)
    return out
