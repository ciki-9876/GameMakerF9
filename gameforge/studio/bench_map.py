"""Acceptance for the branching map, tower story and beat chart (D1, web/game/map.js + forge/cards_map.py), run
through the studio API once per backend.

  STUDIO_URL=http://localhost:8797 ~/PixelWorkbench/.venv/bin/python gameforge/studio/bench_map.py [--backends claude,opencode]

Start a separate server first (see bench_bible.py). Each backend works on its own copy of the card roguelike
《烬塔》 (ember_spire), which already has the map, six story events and a beat chart.
Round 1  "two more events that carry the keeper's story; no elites in the first two rows; redo the floor-1 beat chart,
         make sure it and QA pass, tell me what changed in the beat chart".
         Success = the events table has ≥ 8 rows and the new ones have choices, one of them touching the lantern;
         map rules say no_elite_rows ≥ 2; the beat chart doc and picture were rewritten in this run; map_beats passes
         afterwards; QA passes; the web build carries the new events; the reply talks about the beat chart.
Report: review/bench/map_<stamp>/MAP_REPORT.md + results.json.
"""
import argparse
import json
import re
import shutil
import sys
import time
from pathlib import Path

import bench as B

SRC = "ember_spire"
TURN = ("《烬塔》第一层再加两个事件，继续讲守灯人的故事，选项里要有和灯火有关的。精英往后挪一点：前两行都不要出精英。"
        "然后重新出第一层的节拍图，确认节拍图的检查和整体验收都通过，告诉我节拍图有什么变化。")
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


def _events(root):
    import re as _re
    doc = root / "design" / "content" / "data-events.md"
    if not doc.exists():
        return []
    m = _re.search(r"```data table=events[^\n]*\n(.*?)```", doc.read_text(), _re.S)
    try:
        return json.loads(m.group(1)) if m else []
    except ValueError:
        return []


def run_backend(backend, stamp):
    B.api("/api/settings", {"backend": backend})
    proj = f"bench_{backend}_map_{stamp}"
    root = copy_project(proj)
    before = {e["id"] for e in _events(root)}
    t0 = time.time()
    r = turn(proj, TURN)
    evs = _events(root)
    new = [e for e in evs if e["id"] not in before]
    rules_ = {}
    sm = root / "design" / "system" / "sys-map.md"
    mm = re.search(r"```data table=map[^\n]*\n(.*?)```", sm.read_text(), re.S) if sm.exists() else None
    if mm:
        try:
            rules_ = next((x for x in json.loads(mm.group(1)) if x.get("id") == "rules"), {})
        except ValueError:
            pass
    doc, png = root / "design" / "level" / "lvl-floor1.md", root / "review" / "map_floor1.png"
    regen = doc.exists() and doc.stat().st_mtime > t0 and png.exists() and png.stat().st_mtime > t0
    wev = root / "web" / "data" / "events.json"
    wj = json.loads(wev.read_text()) if wev.exists() else []
    wids = {x.get("id") for x in (wj.get("rows", []) if isinstance(wj, dict) else wj)}
    import sys as _s
    _s.path.insert(0, str(B.WORKSHOP / "gameforge"))
    from forge import tools as T
    T.load_all()
    try:
        mb = T.TOOLS["map_beats"]["handler"]({"project": proj})
        mb_ok = bool(mb.get("check", {}).get("passed"))
    except Exception as ex:  # noqa: BLE001
        mb, mb_ok = {"error": str(ex)}, False
    q = B.qa_now(proj)
    c = {"two_new_events": len(evs) >= 8 and len(new) >= 2 and all(e.get("choices") for e in new),
         "new_event_touches_lantern": any(ch.get("lantern") for e in new for ch in e.get("choices", [])),
         "elites_later": int(rules_.get("no_elite_rows", 1)) >= 2,
         "beat_chart_regenerated": regen,
         "map_beats_passes": mb_ok,
         "qa_passes": q[0] == q[1] and q[1] > 0,
         "web_has_new_events": bool(new) and all(e["id"] in wids for e in new),
         "reply_talks_beats": bool(re.search(r"节拍|强度|精英", r["text"]))}
    r.pop("inputs", None)
    return {"backend": backend, "project": proj,
            "rounds": [dict(r, checks=c, frames={"new_events": [e.get("title") for e in new], "no_elite_rows": rules_.get("no_elite_rows")}, qa=q)],
            "seconds": r["seconds"], "cost": r["cost"], "steps": r["steps"], "success": bool(r["ok"] and all(c.values()))}


def report(res, path):
    names = {"claude": "Claude Code", "opencode": "OpenCode"}
    L = ["# 分支地图、塔中叙事与节拍图（D1）· 双后端验收", "", f"时间：{res['stamp']}", "",
         "| 后端 | 成功 | 用时 | 步数 | 折算花费 | 检查 | QA |", "|---|---|---|---|---|---|---|"]
    for r in res["runs"]:
        rd = r["rounds"][0]
        L.append(f"| {names[r['backend']]} | {'✅' if r['success'] else '❌'} | {r['seconds'] / 60:.1f} 分 | {r['steps']} | "
                 f"${r['cost']:.2f} | {sum(rd['checks'].values())}/{len(rd['checks'])} | {rd['qa'][0]}/{rd['qa'][1]} |")
    for r in res["runs"]:
        rd = r["rounds"][0]
        L += ["", f"## {names[r['backend']]} · projects/{r['project']}", "",
              f"{'完成' if rd['ok'] else '出错'}，{rd['seconds']:.0f} 秒，产物 {json.dumps(rd['frames'], ensure_ascii=False)}",
              "工具：" + "、".join(dict.fromkeys(t for t in rd["tools"] if t not in ("Read", "Glob", "Grep", "read", "glob", "grep"))), ""]
        L += [f"- {'✅' if v else '❌'} {k}" for k, v in rd["checks"].items()]
        L += ["", "回复摘录：", "", "> " + rd["text"][-600:].replace("\n", "\n> ")]
    path.write_text("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backends", default="claude,opencode")
    a = ap.parse_args()
    stamp = time.strftime("%m%d%H%M")
    out = B.WORKSHOP / "review" / "bench" / f"map_{stamp}"
    out.mkdir(parents=True, exist_ok=True)
    keep = B.api("/api/settings")
    res = {"stamp": stamp, "runs": []}
    try:
        for be in a.backends.split(","):
            print("==", be, flush=True)
            res["runs"].append(run_backend(be, stamp))
            (out / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
            report(res, out / "MAP_REPORT.md")
    finally:
        B.api("/api/settings", {"backend": keep["backend"]})
    print(out / "MAP_REPORT.md")


if __name__ == "__main__":
    sys.exit(main())
