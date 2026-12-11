"""Acceptance for scene identity (C3, forge/side_kit.py themes), run through the studio API once per backend.

  STUDIO_URL=http://localhost:8797 ~/PixelWorkbench/.venv/bin/python gameforge/studio/bench_scene.py [--backends claude,opencode]

Start a separate server first (see bench_bible.py). Each backend works on its own copy of the web platformer
《沙海信标》 (dune_beacon, desert theme).
Round 1  "move the whole game underground: a cave that reads as a cave at a glance, with its own weather; screenshot".
         Success = project.json side_theme is cavern, the kit's side_kit.json says theme cavern and weather motes, the
         kit check passes, QA passes afterwards, a new screenshot exists under the project, the reply names what makes
         it read as a cave (钟乳石 / 岩顶 / 水晶 / 没有天空 …).
Report: review/bench/scene_<stamp>/SCENE_REPORT.md + results.json.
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
TURN = ("把整个游戏的场景搬到地下：换成一个一眼就能看出是洞穴的场景，天气也要跟着换。重新构建、验收，"
        "截一张游戏画面给我，并告诉我哪些地方让人一眼看出是洞穴。")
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


def run_backend(backend, stamp):
    B.api("/api/settings", {"backend": backend})
    proj = f"bench_{backend}_scene_{stamp}"
    root = copy_project(proj)
    t0 = time.time()
    r = turn(proj, TURN)
    m = json.loads((root / "project.json").read_text())
    kit = root / "assets" / m.get("side_kit", "meadow_kit")
    meta = json.loads((kit / "side_kit.json").read_text()) if (kit / "side_kit.json").exists() else {}
    chk = kit / "side_kit_check.txt"
    shots = [p for p in root.rglob("*.png") if p.stat().st_mtime > t0 and ("shot" in p.name or "shots" in p.parts or "screenshot" in str(p))]
    q = B.qa_now(proj)
    c = {"theme_is_cavern": m.get("side_theme") == "cavern",
         "kit_rebuilt_as_cavern": meta.get("theme") == "cavern" and meta.get("weather") == "motes",
         "kit_check_passes": chk.exists() and "[FAIL]" not in chk.read_text(),
         "qa_passes": q[0] == q[1] and q[1] > 0,
         "new_screenshot": bool(shots),
         "reply_names_cave_cues": bool(re.search(r"钟乳|岩顶|洞顶|水晶|晶|没有天空|不见天|石笋", r["text"]))}
    r.pop("inputs", None)
    return {"backend": backend, "project": proj, "rounds": [dict(r, checks=c, frames={"shots": [str(s.relative_to(root)) for s in shots][:3]}, qa=q)],
            "seconds": r["seconds"], "cost": r["cost"], "steps": r["steps"], "success": bool(r["ok"] and all(c.values()))}


def report(res, path):
    names = {"claude": "Claude Code", "opencode": "OpenCode"}
    L = ["# 场景辨识度（C3）· 双后端验收", "", f"时间：{res['stamp']}", "",
         "| 后端 | 成功 | 用时 | 步数 | 折算花费 | 检查 | QA |", "|---|---|---|---|---|---|---|"]
    for r in res["runs"]:
        rd = r["rounds"][0]
        L.append(f"| {names[r['backend']]} | {'✅' if r['success'] else '❌'} | {r['seconds'] / 60:.1f} 分 | {r['steps']} | "
                 f"${r['cost']:.2f} | {sum(rd['checks'].values())}/{len(rd['checks'])} | {rd['qa'][0]}/{rd['qa'][1]} |")
    for r in res["runs"]:
        rd = r["rounds"][0]
        L += ["", f"## {names[r['backend']]} · projects/{r['project']}", "",
              f"{'完成' if rd['ok'] else '出错'}，{rd['seconds']:.0f} 秒，截图 {json.dumps(rd['frames'], ensure_ascii=False)}",
              "工具：" + "、".join(dict.fromkeys(t for t in rd["tools"] if t not in ("Read", "Glob", "Grep", "read", "glob", "grep"))), ""]
        L += [f"- {'✅' if v else '❌'} {k}" for k, v in rd["checks"].items()]
        L += ["", "回复摘录：", "", "> " + rd["text"][-600:].replace("\n", "\n> ")]
    path.write_text("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backends", default="claude,opencode")
    a = ap.parse_args()
    stamp = time.strftime("%m%d%H%M")
    out = B.WORKSHOP / "review" / "bench" / f"scene_{stamp}"
    out.mkdir(parents=True, exist_ok=True)
    keep = B.api("/api/settings")
    res = {"stamp": stamp, "runs": []}
    try:
        for be in a.backends.split(","):
            print("==", be, flush=True)
            res["runs"].append(run_backend(be, stamp))
            (out / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
            report(res, out / "SCENE_REPORT.md")
    finally:
        B.api("/api/settings", {"backend": keep["backend"]})
    print(out / "SCENE_REPORT.md")


if __name__ == "__main__":
    sys.exit(main())
