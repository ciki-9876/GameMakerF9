"""Acceptance for the animation upgrade (C2, forge/anim_check.py + char.py presets), run through the studio API once
per backend.

  STUDIO_URL=http://localhost:8797 ~/PixelWorkbench/.venv/bin/python gameforge/studio/bench_anim.py [--backends claude,opencode]

Start a separate server first (see bench_bible.py). Each backend works on its own copy of the web platformer
《沙海信标》 (dune_beacon; its hero still has the old 2-frame jump/fall and no landing).
Round 1  "the hero's jump and fall look stiff: redo jump, fall and landing to the animation rules and wire them in".
         Success = the hero recipe asks for land, the rendered sheet has jump/fall ≥ 4 frames and land ≥ 3 per
         direction, hero_anim_check.txt exists with no FAIL, the built game plays land_ (web/game), char_render or project_build ran,
         QA passes afterwards, the reply speaks of anticipation / follow-through (预备 / 跟随 / 缓冲).
Report: review/bench/anim_<stamp>/ANIM_REPORT.md + results.json.
"""
import argparse
import json
import re
import shutil
import sys
import time
from pathlib import Path

import bench as B

SRC = "dune_beacon"
TURN = ("主角的跳跃和下落看着很僵，只有两帧。按动画规范把跳跃、下落重做，再加一个落地动画，要有预备和跟随，"
        "接进游戏里，重新构建并验收。告诉我每个动作现在几帧、分别做了什么。")
COPY_SKIP = {"review", "export", "playtest"}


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


def ran(r, tool):
    return any(t.endswith(tool) for t in r["tools"]) or tool in r["inputs"]


def frames(root, anim):
    m = json.loads((root / "assets" / "hero" / "hero.json").read_text())
    return {a["name"]: a["count"] for a in m.get("anims", []) if a["name"].startswith(anim + "_")}


def run_backend(backend, stamp):
    B.api("/api/settings", {"backend": backend})
    proj = f"bench_{backend}_anim_{stamp}"
    root = copy_project(proj)
    r = turn(proj, TURN)
    rec = json.loads((root / "specs" / "char" / "hero.json").read_text())
    fj, ff, fl = frames(root, "jump"), frames(root, "fall"), frames(root, "land")
    ac = root / "assets" / "hero" / "hero_anim_check.txt"
    game = " ".join(p.read_text(errors="ignore") for p in (root / "web").rglob("*.js")) if (root / "web").is_dir() else ""
    q = B.qa_now(proj)
    c = {"recipe_has_land": "land" in rec.get("anims", []),
         "jump_fall_4_frames": bool(fj) and bool(ff) and min(list(fj.values()) + list(ff.values())) >= 4,
         "land_3_frames": bool(fl) and min(fl.values()) >= 3,
         "anim_check_clean": ac.exists() and "[FAIL]" not in ac.read_text(),
         "game_plays_land": "land_" in game,
         "rendered_hero": ran(r, "char_render") or ran(r, "project_build"),     # project_build re-renders specs/char
         "qa_passes": q[0] == q[1] and q[1] > 0,
         "reply_names_craft": bool(re.search(r"预备|跟随|缓冲|下蹲", r["text"]))}
    r.pop("inputs", None)
    return {"backend": backend, "project": proj, "rounds": [dict(r, checks=c, frames={**fj, **ff, **fl}, qa=q)],
            "seconds": r["seconds"], "cost": r["cost"], "steps": r["steps"], "success": bool(r["ok"] and all(c.values()))}


def report(res, path):
    names = {"claude": "Claude Code", "opencode": "OpenCode"}
    L = ["# 动画升级（C2）· 双后端验收", "", f"时间：{res['stamp']}", "",
         "| 后端 | 成功 | 用时 | 步数 | 折算花费 | 检查 | QA |", "|---|---|---|---|---|---|---|"]
    for r in res["runs"]:
        rd = r["rounds"][0]
        L.append(f"| {names[r['backend']]} | {'✅' if r['success'] else '❌'} | {r['seconds'] / 60:.1f} 分 | {r['steps']} | "
                 f"${r['cost']:.2f} | {sum(rd['checks'].values())}/{len(rd['checks'])} | {rd['qa'][0]}/{rd['qa'][1]} |")
    for r in res["runs"]:
        rd = r["rounds"][0]
        L += ["", f"## {names[r['backend']]} · projects/{r['project']}", "",
              f"{'完成' if rd['ok'] else '出错'}，{rd['seconds']:.0f} 秒，帧数 {json.dumps(rd['frames'], ensure_ascii=False)}",
              "工具：" + "、".join(dict.fromkeys(t for t in rd["tools"] if t not in ("Read", "Glob", "Grep", "read", "glob", "grep"))), ""]
        L += [f"- {'✅' if v else '❌'} {k}" for k, v in rd["checks"].items()]
        L += ["", "回复摘录：", "", "> " + rd["text"][-600:].replace("\n", "\n> ")]
    path.write_text("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backends", default="claude,opencode")
    a = ap.parse_args()
    stamp = time.strftime("%m%d%H%M")
    out = B.WORKSHOP / "review" / "bench" / f"anim_{stamp}"
    out.mkdir(parents=True, exist_ok=True)
    keep = B.api("/api/settings")
    res = {"stamp": stamp, "runs": []}
    try:
        for be in a.backends.split(","):
            print("==", be, flush=True)
            res["runs"].append(run_backend(be, stamp))
            (out / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
            report(res, out / "ANIM_REPORT.md")
    finally:
        B.api("/api/settings", {"backend": keep["backend"]})
    print(out / "ANIM_REPORT.md")


if __name__ == "__main__":
    sys.exit(main())
