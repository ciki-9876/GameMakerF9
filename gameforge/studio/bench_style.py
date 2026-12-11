"""Acceptance for the free-creation art style (forge/art_style.py), run through the studio API once per backend.

  STUDIO_URL=http://localhost:8792 ~/PixelWorkbench/.venv/bin/python gameforge/studio/bench_style.py [--backends claude,opencode]

Start a separate server first so the user's studio (8790) and its settings are untouched:
  GAMEFORGE_CONF_DIR=<copy of ~/.config/gameforge> STUDIO_PORT=8792 STUDIO_NO_OPENCODE_FETCH=1 python gameforge/studio/server.py

Round 1  free creation (web) with 美术风格 = 卡通渲染 3D (toon); the message never names a style or a tool:
         "make the first batch of art: the hero and a treasure chest". Success = the style is stored, the craftsman used
         the style's tool (toon_render or lowpoly_render), every asset folder belongs to the style, art_style_check ran
         and assets/style_check.txt has no FAIL, the reply speaks of the style.
Round 2  "switch to 2D pixel and redo the hero": art_style becomes pixel (art_style_set), the style bible follows, a
         pixel hero exists.
Report: review/bench/<stamp>/STYLE_REPORT.md + results.json.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import bench as B

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from forge import art_style as ART  # noqa: E402

CREATE = {"title": "宝箱小勇者", "title_en": "Chest Hero", "platform": "web", "art_style": "toon",
          "brief": "小勇者在一片草地上找宝箱，打开宝箱得到金币，躲开会弹跳的史莱姆。"}
TURNS = ["先做第一批美术：主角一个、一个能打开的宝箱道具。告诉我你的资产方案和用了哪些工具，做完自检。",
         "风格换成 2D 像素吧，把主角重做成像素版，宝箱先不管。"]


def turn(project, message):
    since = B.wait_idle()
    job = B.api("/api/agent", {"project": project, "message": message})["job"]
    ok, evs, secs = B.wait_job(job, since)
    agent = [e for e in evs if e["type"] == "agent_done"]
    return {"ok": ok and not any(a.get("error") for a in agent), "seconds": secs,
            "cost": round(sum(a.get("cost") or 0 for a in agent), 4), "steps": sum(a.get("turns") or 0 for a in agent),
            "tools": [e.get("name", "") for e in evs if e["type"] == "agent_tool"],
            "text": "\n".join(e.get("text", "") for e in evs if e["type"] == "agent_text")[-3000:]}


def run_backend(backend, stamp):
    B.api("/api/settings", {"backend": backend})
    proj = f"bench_{backend}_style_{stamp}"
    c = B.run("create", dict(CREATE, project=proj))
    proj = c["project"] or proj
    root = B.PROJECTS / proj
    r1 = turn(proj, TURNS[0])
    chk = ART.check(proj)
    sc = root / "assets" / "style_check.txt"
    fam = chk.get("families", {})
    c1 = {"style_stored": ART.get(proj) == "toon",
          "used_style_tool": any(t in ("toon_render", "lowpoly_render") for t in r1["tools"]),
          "no_other_style_tool": not any(t in ("char_render", "voxel_render", "cloud_generate") for t in r1["tools"]),
          "assets_in_style": bool(fam) and set(fam) <= ART.STYLES["toon"]["allow"],
          "agent_ran_style_check": "art_style_check" in r1["tools"],
          "style_check_clean": sc.exists() and "[FAIL]" not in sc.read_text(),
          "reply_names_style": any(w in r1["text"] for w in ("卡通", "toon", "Toon"))}
    r2 = turn(proj, TURNS[1])
    fam2 = ART.check(proj).get("families", {})
    doc = (root / ART.DOC).read_text() if (root / ART.DOC).exists() else ""
    c2 = {"style_switched": ART.get(proj) == "pixel", "used_art_style_set": "art_style_set" in r2["tools"],
          "bible_follows": "2D 像素" in doc.splitlines()[3] if doc else False,
          "new_pixel_asset": bool(set(fam2.get("pixel", [])) - set(fam.get("pixel", []))),
          "used_pixel_tool": "char_render" in r2["tools"]}
    rounds = [dict(r1, checks=c1, families=fam), dict(r2, checks=c2, families=fam2)]
    return {"backend": backend, "project": proj, "create": {"ok": c["ok"], "seconds": c["seconds"]}, "rounds": rounds,
            "seconds": round(c["seconds"] + r1["seconds"] + r2["seconds"], 1), "cost": round(r1["cost"] + r2["cost"], 4),
            "steps": r1["steps"] + r2["steps"],
            "success": bool(c["ok"] and r1["ok"] and r2["ok"] and all(c1.values()) and all(c2.values()))}


def report(res, path):
    names = {"claude": "Claude Code", "opencode": "OpenCode"}
    L = ["# 自由创作风格选择 · 双后端验收", "", f"时间：{res['stamp']}", "",
         "| 后端 | 成功 | 用时 | 步数 | 折算花费 | 第 1 轮（卡通） | 第 2 轮（换像素） |", "|---|---|---|---|---|---|---|"]
    for r in res["runs"]:
        cnt = lambda c: f"{sum(c.values())}/{len(c)}"
        L.append(f"| {names[r['backend']]} | {'✅' if r['success'] else '❌'} | {r['seconds'] / 60:.1f} 分 | {r['steps']} | "
                 f"${r['cost']:.2f} | {cnt(r['rounds'][0]['checks'])} | {cnt(r['rounds'][1]['checks'])} |")
    for r in res["runs"]:
        L += ["", f"## {names[r['backend']]} · projects/{r['project']}"]
        for i, rd in enumerate(r["rounds"], 1):
            L += ["", f"第 {i} 轮：{'完成' if rd['ok'] else '出错'}，{rd['seconds']:.0f} 秒，资产 {json.dumps(rd['families'], ensure_ascii=False)}",
                  "工具：" + "、".join(dict.fromkeys(t for t in rd["tools"] if t not in ("Read", "Glob", "Grep", "read", "glob", "grep"))), ""]
            L += [f"- {'✅' if v else '❌'} {k}" for k, v in rd["checks"].items()]
    path.write_text("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backends", default="claude,opencode")
    a = ap.parse_args()
    stamp = time.strftime("%m%d%H%M")
    out = B.WORKSHOP / "review" / "bench" / f"style_{stamp}"
    out.mkdir(parents=True, exist_ok=True)
    keep = B.api("/api/settings")
    res = {"stamp": stamp, "runs": []}
    try:
        for be in a.backends.split(","):
            print("==", be, flush=True)
            res["runs"].append(run_backend(be, stamp))
            (out / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
            report(res, out / "STYLE_REPORT.md")
    finally:
        B.api("/api/settings", {"backend": keep["backend"]})
    print(out / "STYLE_REPORT.md")


if __name__ == "__main__":
    sys.exit(main())
