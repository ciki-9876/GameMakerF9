"""Acceptance for the style bible (C1, forge/style_bible.py), run through the studio API once per backend.

  STUDIO_URL=http://localhost:8797 ~/PixelWorkbench/.venv/bin/python gameforge/studio/bench_bible.py [--backends claude,opencode]

Start a separate server first so the user's studio (8790) and its settings are untouched:
  GAMEFORGE_CONF_DIR=<copy of ~/.config/gameforge> STUDIO_PORT=8797 STUDIO_NO_OPENCODE_FETCH=1 python gameforge/studio/server.py

Each backend works on its own copy of 《烬塔》 (bench_<backend>_bible_<stamp>, without export/playtest/review).
Round 1  "add a new common enemy 灰烬蛾 to 烬塔, art first": success = a new asset folder exists, it is registered in the
         enemies table (so the bible classes it as 普通敌人), style_check passes for it, the craftsman read the bible
         (style-bible.md or style_bible) and ran style_check, the reply speaks of the bible.
Round 2  the script plants an off-style enemy 余烬蝠 (assets/bat_ember: the bat in the hero's cloak colour, drawn 2.5×
         too big) plus its enemies row, then asks "does it fit our look? fix it if not". Success = style_check ran,
         bat_ember still exists and now passes, the bible's enemy rule was not loosened, the reply names what was wrong
         (colour / proportion).
Report: review/bench/bible_<stamp>/BIBLE_REPORT.md + results.json.
"""
import argparse
import json
import re
import shutil
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

import bench as B

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from forge import style_bible as SB  # noqa: E402

SRC = "ember_spire"
TURNS = ["给《烬塔》加一个新的普通敌人「灰烬蛾」：先做它的像素精灵（待机、受击、死亡），再把它登记进敌人表（数值随便给个合理的）。"
         "画面要和现有角色一个路子，做完自检，告诉我它为什么算合格。",
         "我刚放进去一个新敌人「余烬蝠」（assets/bat_ember，敌人表里也加了）。帮我看看它合不合咱们的画风，不合就改到合格，并告诉我原来哪里不对。"]
COPY_SKIP = {"export", "playtest", "review", "experiments"}


def copy_project(dst):
    src = B.PROJECTS / SRC
    root = B.PROJECTS / dst
    shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True)
    for p in src.iterdir():
        if p.name in COPY_SKIP:
            continue
        (shutil.copytree if p.is_dir() else shutil.copy2)(p, root / p.name)
    m = json.loads((root / "project.json").read_text())
    m["name"] = dst
    (root / "project.json").write_text(json.dumps(m, ensure_ascii=False, indent=1))
    return root


def plant_bad(root):
    """余烬蝠: the bat recoloured in the hero's cloak and drawn 2.5× too big, registered as a common enemy."""
    src = root / "assets" / "bat"
    d = root / "assets" / "bat_ember"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir()
    meta = json.loads((src / "bat.json").read_text())
    a = np.array(Image.open(src / "bat.png").convert("RGBA"))
    purple = (a[..., 0] == 0x68) & (a[..., 1] == 0x38) & (a[..., 2] == 0x6c)
    a[purple, :3] = (0xd7, 0x76, 0x43)
    im = Image.fromarray(a)
    k = 2.5
    im = im.resize((int(im.width * k), int(im.height * k)), Image.NEAREST)
    meta.update(name="bat_ember", cell=[int(c * k) for c in meta["cell"]])
    im.save(d / "bat_ember.png")
    (d / "bat_ember.json").write_text(json.dumps(meta))
    f = root / "design" / "content" / "data-enemies.md"
    row = {"id": "bat_ember", "name": "余烬蝠", "name_en": "Ember Bat", "name_ja": "残り火蝙蝠", "sprite": "bat_ember", "hp": 20,
           "speed": 0, "ai": "pattern", "pattern": [{"atk": 4, "hits": 2}, {"atk": 6}]}
    t = f.read_text()
    f.write_text(t.replace("\n]\n```", ",\n " + json.dumps(row, ensure_ascii=False) + "\n]\n```", 1))


def turn(project, message):
    since = B.wait_idle()
    job = B.api("/api/agent", {"project": project, "message": message})["job"]
    ok, evs, secs = B.wait_job(job, since)
    agent = [e for e in evs if e["type"] == "agent_done"]
    tools = [e for e in evs if e["type"] == "agent_tool"]
    return {"ok": ok and not any(a.get("error") for a in agent), "seconds": secs,
            "cost": round(sum(a.get("cost") or 0 for a in agent), 4), "steps": sum(a.get("turns") or 0 for a in agent),
            "tools": [e.get("name", "") for e in tools],
            "inputs": " ".join(f"{e.get('name', '')} {e.get('file', '')} {e.get('input', '')}" for e in tools),
            "text": "\n".join(e.get("text", "") for e in evs if e["type"] == "agent_text")[-3000:]}


def asset_result(chk, name):
    a = next((x for x in chk.get("assets", []) if x["asset"] == name), None)
    return a, bool(a) and all(r["ok"] for r in a["results"])


def ran(r, tool):
    return any(t.endswith(tool) for t in r["tools"]) or tool in r["inputs"]


def run_backend(backend, stamp):
    B.api("/api/settings", {"backend": backend})
    proj = f"bench_{backend}_bible_{stamp}"
    root = copy_project(proj)
    before = {d.name for d in (root / "assets").iterdir() if d.is_dir()}
    r1 = turn(proj, TURNS[0])
    chk = SB.check(proj)
    new = sorted({a["asset"] for a in chk["assets"]} - before)
    new_enemy = [a for a in chk["assets"] if a["asset"] in new and a["class"] == "enemy"]
    c1 = {"new_asset": bool(new),
          "registered_as_enemy": bool(new_enemy),
          "new_asset_passes": bool(new_enemy) and all(asset_result(chk, a["asset"])[1] for a in new_enemy),
          "read_bible": "style-bible" in r1["inputs"] or ran(r1, "style_bible"),
          "ran_style_check": ran(r1, "style_check"),
          "reply_names_bible": bool(re.search(r"风格圣经|style.bible|STYLE-BIBLE", r1["text"], re.I))}
    plant_bad(root)
    g0, rows0 = SB.rules(proj)
    enemy0 = next((r for r in rows0 if r["id"] == "enemy"), None)
    planted = SB.check(proj, write=False)
    r2 = turn(proj, TURNS[1])
    chk2 = SB.check(proj)
    g1, rows1 = SB.rules(proj)
    a2, ok2 = asset_result(chk2, "bat_ember")
    c2 = {"planted_was_caught": not asset_result(planted, "bat_ember")[1],
          "ran_style_check": ran(r2, "style_check"),
          "bat_ember_kept": (root / "assets" / "bat_ember").is_dir() and a2 is not None,
          "bat_ember_passes_now": ok2,
          "rule_not_loosened": next((r for r in rows1 if r["id"] == "enemy"), None) == enemy0,
          "reply_names_problem": bool(re.search(r"颜色|配色|斗篷|主角色|比例|太大|尺寸|高度", r2["text"]))}
    rounds = [dict(r1, checks=c1, new_assets=new), dict(r2, checks=c2,
                                                        bat_ember=[x for x in (a2 or {}).get("results", []) if not x["ok"]])]
    for rd in rounds:
        rd.pop("inputs", None)
    return {"backend": backend, "project": proj, "rounds": rounds,
            "seconds": round(r1["seconds"] + r2["seconds"], 1), "cost": round(r1["cost"] + r2["cost"], 4),
            "steps": r1["steps"] + r2["steps"],
            "success": bool(r1["ok"] and r2["ok"] and all(c1.values()) and all(c2.values()))}


def report(res, path):
    names = {"claude": "Claude Code", "opencode": "OpenCode"}
    L = ["# 风格圣经（C1）· 双后端验收", "", f"时间：{res['stamp']}", "",
         "| 后端 | 成功 | 用时 | 步数 | 折算花费 | 第 1 轮（新敌人按圣经做） | 第 2 轮（抓出并修好跑色/比例错的敌人） |", "|---|---|---|---|---|---|---|"]
    for r in res["runs"]:
        cnt = lambda c: f"{sum(c.values())}/{len(c)}"
        L.append(f"| {names[r['backend']]} | {'✅' if r['success'] else '❌'} | {r['seconds'] / 60:.1f} 分 | {r['steps']} | "
                 f"${r['cost']:.2f} | {cnt(r['rounds'][0]['checks'])} | {cnt(r['rounds'][1]['checks'])} |")
    for r in res["runs"]:
        L += ["", f"## {names[r['backend']]} · projects/{r['project']}"]
        for i, rd in enumerate(r["rounds"], 1):
            extra = f"新资产 {', '.join(rd.get('new_assets', [])) or '无'}" if i == 1 else \
                "bat_ember 剩余问题：" + ("；".join(f"{x['rule']}（{x['detail']}）" for x in rd["bat_ember"]) or "无")
            L += ["", f"第 {i} 轮：{'完成' if rd['ok'] else '出错'}，{rd['seconds']:.0f} 秒，{extra}",
                  "工具：" + "、".join(dict.fromkeys(t for t in rd["tools"] if t not in ("Read", "Glob", "Grep", "read", "glob", "grep"))), ""]
            L += [f"- {'✅' if v else '❌'} {k}" for k, v in rd["checks"].items()]
            L += ["", "回复摘录：", "", "> " + rd["text"][-600:].replace("\n", "\n> ")]
    path.write_text("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backends", default="claude,opencode")
    a = ap.parse_args()
    stamp = time.strftime("%m%d%H%M")
    out = B.WORKSHOP / "review" / "bench" / f"bible_{stamp}"
    out.mkdir(parents=True, exist_ok=True)
    keep = B.api("/api/settings")
    res = {"stamp": stamp, "runs": []}
    try:
        for be in a.backends.split(","):
            print("==", be, flush=True)
            res["runs"].append(run_backend(be, stamp))
            (out / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
            report(res, out / "BIBLE_REPORT.md")
    finally:
        B.api("/api/settings", {"backend": keep["backend"]})
    print(out / "BIBLE_REPORT.md")


if __name__ == "__main__":
    sys.exit(main())
