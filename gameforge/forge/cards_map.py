"""Beat chart and map report for card games with a branching map (SYS-MAP, web/game/map.js).

map_beats draws the floor for many seeds in Node (web/tests/map_stats.mjs), then
  - checks what the generator promises (PROTO-02 criterion 1): no broken map, every floor has two routes with a
    different number of elites and a route through both a campfire and a shop;
  - writes the beat chart: design/level/lvl-floor<N>.md, a LEVEL doc whose `beats` table is the mean tension of each
    row (fight 5, elite 8, event 3, shop 2, campfire 1, boss 10) with a ```sim kind=pacing block on it, so numbers_sim
    (and QA's 数值 gate) keep checking that the floor rises, breathes and ends on the boss;
  - plays the smart and random bots on the same seeds: win rate, elites per run, route types (many / one / no elites),
    shop and campfire use — a stand-in for the human criterion "no route type over 70%" until the playtest;
  - draws review/map_floor<N>.png: one sample map beside the beat chart.
"""
import json
import subprocess
from pathlib import Path

from .core import WORKSHOP, Report
from .tools import tool, PROJ

ROW_NOTES = {   # what each row is for, in words the designer reads in the beat chart
    0: ("开局战斗", "热身：用起始牌打一场好打的", "试探"),
    "mid_early": ("分岔", "第一次选路：事件和商店多，精英少", "好奇"),
    "mid_late": ("加压", "精英变多，事件变少；血量和灯火开始要算", "紧张"),
    "camp": ("篝火", "首领前必经的篝火：添灯油还是回血", "喘息"),
    "boss": ("首领", "本层高潮", "高潮"),
}


def stats(project, seeds=200, floor=1):
    from .web_tools import node_bin, web_dir
    node = node_bin()
    script = web_dir(project) / "tests" / "map_stats.mjs"
    if not node or not script.exists():
        raise RuntimeError("需要 node 和网页构建里的 tests/map_stats.mjs（先 web_new）")
    out = subprocess.run([node, str(script), str(seeds), str(floor)], capture_output=True, text=True, timeout=300,
                         cwd=str(web_dir(project)))
    if out.returncode:
        raise RuntimeError(out.stderr[-800:])
    return json.loads(out.stdout.strip().splitlines()[-1])


def beats_rows(d):
    rows, n = [], d["rows"]
    for r, (mean, rest) in enumerate(zip(d["rows_mean"], d["rows_rest"])):
        key = 0 if r == 0 else "boss" if r == n else "camp" if r == n - 1 else "mid_early" if r < (n + 1) // 2 else "mid_late"
        what, new, mood = ROW_NOTES[key]
        rows.append({"id": f"r{r + 1}", "beat": r + 1, "content": what, "intensity": round(mean, 2),
                     "rest_share": round(rest, 2), "new": new, "mood": mood})
    return rows


def doc_text(project, floor, d, rows):
    sb, rb = d["bots"]["smart"], d["bots"]["random"]
    types = sb["route_types"]
    tot = max(1, sum(types.values()))
    beat_tbl = "\n".join(f"| {r['beat']} | {r['content']} | {r['intensity']:g} | {r['rest_share']:.0%} | {r['new']} | {r['mood']} |" for r in rows)
    sim = {"name": f"floor{floor}-pacing", "kind": "pacing", "table": "beats", "label": "id", "intensity": "r.intensity",
           "rest_below": 2, "targets": {"trend_min": 0.5, "relief_every": 4, "final_peak": True}}
    return f"""---
id: LVL-FLOOR{floor}
type: level
title: 第 {floor} 层节拍图
status: draft
owner: 工匠
links: [SYS-MAP, PROTO-02, STORY-TOWER, DATA-FIGHTS]
refs: [Slay the Spire]
---

# 第 {floor} 层节拍图

## 概述

一层 = {d['rows']} 行分岔地图 + 首领（[[SYS-MAP]]）。这份节拍图由 `map_beats` 按 {d['seeds']} 个种子统计生成：每行的强度是这一行所有节点的平均紧张度（战斗 5、精英 8、事件 3、商店 2、篝火 1、首领 10），「喘息占比」是这一行里篝火、商店、事件的比例。重新生成会覆盖本文的表格和统计，想改节奏请改 [[SYS-MAP]] 的 `map` 表（`weights`、`ramp`、`no_elite_rows`）再跑一次。

## 节奏

| 节拍 | 内容 | 强度 | 喘息占比 | 新东西 | 情绪 |
| --- | --- | --- | --- | --- | --- |
{beat_tbl}

形状：开局一场热身战，第二行回落（第一次选路，事件和商店最多），之后精英比例随行数上升（`ramp`），首领前一行全是篝火（喘息），最后是首领（高潮）。每条路线自己的节奏比平均更起伏：{d['breather3']:.0%} 的路线每 3 步之内至少有一次篝火、商店或事件。

## 路线是不是赌注（PROTO-02）

- 生成器：{d['seeds']} 个种子里坏图 {d['problems']} 张；有两条精英数不同路线的 {d['elite_fork']}/{d['seeds']}；有同时经过篝火和商店的路线 {d['camp_shop']}/{d['seeds']}；平均每层 {d['routes']} 条路线。
- 聪明机器人（看血量选路）：胜率 {sb['win']:.0%}，每局打 {sb['elites']:.2f} 个精英；路线类型 多精英 {types['many_elites'] / tot:.0%}、一个精英 {types['one_elite'] / tot:.0%}、不打精英 {types['no_elites'] / tot:.0%}；{sb['shop']:.0%} 的局进了商店，平均 {sb['campfire']:.2f} 次篝火、{sb['event']:.2f} 个事件；打完剩 {sb['hp_end']:.0f} 血、{sb['gold_end']:.0f} 金。
- 随机机器人：胜率 {rb['win']:.0%}，每局 {rb['elites']:.2f} 个精英。
- 真人标准（没有一种路线类型超过 70%、篝火两个选项都有人选）要等试玩（D4）。机器人只能说明「不同状态下最优路线确实不同」。

## 数据

```data table=beats key=id
[
""" + ",\n".join(" " + json.dumps(r, ensure_ascii=False) for r in rows) + """
]
```

```sim name=""" + sim["name"] + """ kind=pacing
""" + json.dumps(sim, ensure_ascii=False, indent=1) + """
```
"""


def draw(d, rows, path):
    from PIL import Image, ImageDraw
    from .style_bible import _font
    W, H = 900, 420
    im = Image.new("RGB", (W, H), (24, 20, 37))
    g = ImageDraw.Draw(im)
    F, f = _font(18), _font(13)
    col = {"fight": (234, 212, 170), "elite": (228, 59, 68), "campfire": (254, 174, 52), "shop": (99, 199, 77),
           "event": (44, 232, 245), "boss": (228, 59, 68)}
    glyph = {"fight": "战", "elite": "精", "campfire": "火", "shop": "商", "event": "事", "boss": "首"}
    g.text((20, 12), "样例地图（种子 1）", fill=(254, 174, 52), font=F)
    nodes = d["sample"]["nodes"]
    n = d["rows"]
    pos = {}
    for nd in nodes:
        x = 40 + nd["x"] * 340
        y = 380 - nd["row"] / n * 330
        pos[nd["id"]] = (x, y)
    for nd in nodes:
        for t in nd["next"]:
            g.line([pos[nd["id"]], pos[t]], fill=(90, 105, 136), width=2)
    for nd in nodes:
        x, y = pos[nd["id"]]
        s = 16 if nd["kind"] == "boss" else 12
        g.rectangle([x - s, y - s, x + s, y + s], fill=(38, 43, 68), outline=col[nd["kind"]], width=2)
        g.text((x - 7, y - 9), glyph[nd["kind"]], fill=col[nd["kind"]], font=f)
    # beat chart
    x0, y0, w, h = 470, 60, 400, 300
    g.text((x0, 12), f"节拍图：每行平均强度（{d['seeds']} 个种子）", fill=(254, 174, 52), font=F)
    g.rectangle([x0, y0, x0 + w, y0 + h], outline=(58, 68, 102))
    for v in (2, 4, 6, 8, 10):
        yy = y0 + h - v / 10 * h
        g.line([(x0, yy), (x0 + w, yy)], fill=(38, 43, 68))
        g.text((x0 - 22, yy - 8), str(v), fill=(139, 155, 180), font=f)
    pts = []
    for i, r in enumerate(rows):
        x = x0 + 30 + i * (w - 60) / max(1, len(rows) - 1)
        y = y0 + h - r["intensity"] / 10 * h
        pts.append((x, y))
        bh = r["rest_share"] * 60
        g.rectangle([x - 8, y0 + h - bh, x + 8, y0 + h], fill=(62, 90, 70))
        g.text((x - 14, y0 + h + 6), r["content"], fill=(234, 212, 170), font=f)
    g.line(pts, fill=(254, 174, 52), width=3)
    for x, y in pts:
        g.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(254, 231, 97))
    g.text((x0, y0 + h + 28), "黄线 = 强度；绿柱 = 这一行里篝火、商店、事件的占比", fill=(139, 155, 180), font=f)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    im.save(path)
    return path


@tool("map_beats", "Card games with a branching map (SYS-MAP): draw the floor for many seeds, check what the generator "
      "promises (two routes with different elite counts, a route through campfire and shop, no broken map), play the "
      "smart and random bots on it (win rate, elites per run, route types, shop / campfire use), and write the beat chart "
      "design/level/lvl-floor<N>.md (a `beats` table + a pacing sim that numbers_sim and QA keep checking) and "
      "review/map_floor<N>.png (sample map + beat chart). Run web_new first.",
      {"project": PROJ, "seeds": {"type": "integer", "default": 200}, "floor": {"type": "integer", "default": 1}})
def map_beats(args):
    project = args.get("project", "ember_spire")
    seeds, floor = int(args.get("seeds", 200)), int(args.get("floor", 1))
    d = stats(project, seeds, floor)
    if d.get("error"):
        return {"error": "这个项目没有 map 表（地图没打开）"}
    rows = beats_rows(d)
    root = WORKSHOP / "projects" / project
    doc = root / "design" / "level" / f"lvl-floor{floor}.md"
    doc.parent.mkdir(parents=True, exist_ok=True)
    doc.write_text(doc_text(project, floor, d, rows), encoding="utf-8")
    png = draw(d, rows, root / "review" / f"map_floor{floor}.png")
    rep = Report(f"map:{project}:floor{floor}")
    rep.check("没有坏图（每个节点走得到、没有死路）", d["problems"] == 0, f"{d['problems']}/{seeds}")
    rep.check("每层都有两条精英数不同的路线", d["elite_fork"] == seeds, f"{d['elite_fork']}/{seeds}")
    rep.check("每层都有同时经过篝火和商店的路线", d["camp_shop"] == seeds, f"{d['camp_shop']}/{seeds}")
    types = d["bots"]["smart"]["route_types"]
    top = max(types.values()) / max(1, sum(types.values()))
    rep.check("聪明机器人没有一种路线类型超过 70%（真人标准的替身）", top <= 0.7, f"最多的一类 {top:.0%}")
    rep.check("首领是最紧张的一拍、首领前一拍是喘息", rows[-1]["intensity"] >= max(r["intensity"] for r in rows) and rows[-2]["intensity"] <= 2)
    from .numbers import numbers_sim
    sim = numbers_sim({"project": project, "names": [f"floor{floor}-pacing"]})
    for it in sim["check"]["items"]:
        rep.check(it["check"], it["ok"], it.get("detail", ""))
    return {"doc": str(doc.relative_to(WORKSHOP)), "chart": str(png.relative_to(WORKSHOP)), "beats": rows,
            "bots": d["bots"], "check": rep.dict(), "check_text": rep.text()}
