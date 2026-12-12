"""Acceptance for layered music, theme reuse, sound variants and loudness (C4, forge/music.py + forge/sfx.py), run
through the studio API once per backend.

  STUDIO_URL=http://localhost:8797 ~/PixelWorkbench/.venv/bin/python gameforge/studio/bench_audio.py [--backends claude,opencode]

Start a separate server first (see bench_bible.py). Each backend works on its own copy of the web platformer
《萤火小径》 (firefly_trail), whose sounds were rendered before the loudness targets existed (so its loudness check fails).
Round 1  "make the level music layered (explore normally, drums join near enemies), built on the title theme's motif;
         three variants each for jump, land and stomp; even out the loudness; QA".
         Success = the level song in music.json has stems and calm/explore/combat states, its motif came from the title
         song (motif_from + identical motif), sfx.json has ≥3 variants for jump, land and stomp, loudness_check.txt was
         rewritten in this run with no FAIL, QA passes, the web build carries the stems (web/assets/sfx/music.json), and
         the reply names the layers / variants / loudness.
Report: review/bench/audio_<stamp>/AUDIO_REPORT.md + results.json.
"""
import argparse
import json
import re
import shutil
import sys
import time
from pathlib import Path

import bench as B

SRC = "firefly_trail"
TURN = ("关卡音乐改成分层的：平时是探索的感觉，靠近敌人时加进鼓点那一层，要能在网页版里跟着局势变。关卡音乐要用标题曲的"
        "主旋律动机，听起来像同一个游戏。跳跃、落地、踩怪三个音效各做 3 个变体，别每次都一模一样。最后把所有声音的响度"
        "调齐，跑一遍验收，告诉我改了什么。")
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
    proj = f"bench_{backend}_audio_{stamp}"
    root = copy_project(proj)
    t0 = time.time()
    r = turn(proj, TURN)
    m = json.loads((root / "project.json").read_text())
    sd = root / "assets" / "sfx"
    mus = json.loads((sd / "music.json").read_text()) if (sd / "music.json").exists() else {}
    meta = json.loads((sd / "sfx.json").read_text()) if (sd / "sfx.json").exists() else {}
    level, title = m.get("music", {}).get("level", "music_trail"), m.get("music", {}).get("title", "music_title")
    song = next((s for s in mus.get("songs", []) if s["name"] == level), {})
    motifs = mus.get("motifs", {})
    lc = sd / "loudness_check.txt"
    web = root / "web" / "assets" / "sfx" / "music.json"
    wsong = next((s for s in json.loads(web.read_text()).get("songs", []) if s["name"] == level), {}) if web.exists() else {}
    q = B.qa_now(proj)
    var = meta.get("variants", {})
    c = {"level_music_layered": len(song.get("layers") or {}) >= 2 and {"calm", "explore", "combat"} <= set(song.get("states") or {}),
         "motif_from_title": song.get("motif_from") == title and bool(motifs.get(level)) and
                             motifs.get(level, {}).get("rhythm") == motifs.get(title, {}).get("rhythm"),
         "three_variants_each": all(var.get(n, 0) >= 3 for n in ("jump", "land", "stomp")),
         "loudness_check_passes": lc.exists() and lc.stat().st_mtime > t0 and "[FAIL]" not in lc.read_text(),
         "qa_passes": q[0] == q[1] and q[1] > 0,
         "web_build_has_stems": bool(wsong.get("layers")) and all((root / "web" / "assets" / "sfx" / f"{f}.wav").exists()
                                                                   for f in (wsong.get("layers") or {}).values()),
         "reply_names_changes": bool(re.search(r"分层|分轨|层", r["text"]) and re.search(r"变体", r["text"]) and re.search(r"响度", r["text"]))}
    r.pop("inputs", None)
    return {"backend": backend, "project": proj,
            "rounds": [dict(r, checks=c, frames={"layers": song.get("layers"), "variants": var}, qa=q)],
            "seconds": r["seconds"], "cost": r["cost"], "steps": r["steps"], "success": bool(r["ok"] and all(c.values()))}


def report(res, path):
    names = {"claude": "Claude Code", "opencode": "OpenCode"}
    L = ["# 分层音乐、音效变体与响度（C4）· 双后端验收", "", f"时间：{res['stamp']}", "",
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
    out = B.WORKSHOP / "review" / "bench" / f"audio_{stamp}"
    out.mkdir(parents=True, exist_ok=True)
    keep = B.api("/api/settings")
    res = {"stamp": stamp, "runs": []}
    try:
        for be in a.backends.split(","):
            print("==", be, flush=True)
            res["runs"].append(run_backend(be, stamp))
            (out / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
            report(res, out / "AUDIO_REPORT.md")
    finally:
        B.api("/api/settings", {"backend": keep["backend"]})
    print(out / "AUDIO_REPORT.md")


if __name__ == "__main__":
    sys.exit(main())
