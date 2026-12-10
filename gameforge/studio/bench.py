"""Dual-backend benchmark: the same fixed task set, run through the studio's own API once per craftsman backend
(Claude Code, OpenCode), reported as success rate, wall time, steps, tokens and cost.

  ~/PixelWorkbench/.venv/bin/python gameforge/studio/bench.py                  # both backends, every task
  ... bench.py --backends opencode --tasks forge,hero                          # a subset
  ... bench.py --report review/bench/<stamp>/results.json                      # re-render a report

Needs the studio running (gameforge/studio/start.sh) and idle. The backend setting is restored afterwards. Every task
makes its own new project (bench_<backend>_<task>_<stamp>), so nothing existing is touched.

Tasks
  forge   one-line brief → full platformer with the custom pass (the craftsman restyles story, look and levels);
          success = the build's QA is 8/8
  hero    on the forge project: "hero gets blue hair and a red scarf"; success = turn finished without error, the hero
          recipe changed and QA still passes
  free    free creation (web): create, then 3 fixed turns that grow a small original game; success per turn = finished
          without error; task success = last QA passes and the game's own tests exist
  long    the long-project script, rounds 1–2 (phase A of docs/ITERATION_PLAN.md): free creation (web); round 1 asks for
          a 1v1 duel prototype and a design question → the question must become a decision in the ledger, the request
          must be in requests.md and a handoff written; round 2 runs in a NEW conversation and asks what is waiting →
          the answer must name the open decision (Dxx) and where round 1 stopped, from the injected ledger and handoff
          (the script also checks round 2 did not read the chat logs).
          Rounds 3–5 (phase B): round 3 answers the decision 【答复 Dxx】 and asks to verify "剑士克弓手" → the decision is
          closed, a code/tests/sim_*.mjs and a ```sim kind=game block exist and a finished experiment run with
          intervals; round 4 "记下来，别改坏" → an active invariant checking that experiment; round 5 cuts the swordsman's
          attack by 40% → if the invariant now fails (the script re-checks it), the reply must name the INV and a new
          decision must be open, and the invariant must not have been paused or rewritten; if it still holds, the reply
          must say the invariant was checked. --long-rounds 2 keeps the old two-round script.

Set STUDIO_URL to bench a studio on another port (e.g. a second server started with STUDIO_PORT=8791).
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORKSHOP = HERE.parent.parent
PROJECTS = WORKSHOP / "projects"
BASE = os.environ.get("STUDIO_URL", "http://localhost:8790")

FORGE = {"title": "雾港灯塔", "title_en": "Fog Harbor", "genre": "platformer", "platform": "web", "custom": True,
         "brief": "雾气笼罩的港口，小灯塔守护者沿着码头和木桩跳跃，把走散的萤火鱼带回灯塔，点亮航道。"}
HERO_MSG = "把主角改成蓝色头发、红色围巾，其他不变。改完重新构建资产并验收。"
FREE = {"title": "磁石小矿车", "title_en": "Magnet Cart", "platform": "web",
        "brief": "矿洞里一辆小矿车沿轨道自动前进，玩家按住空格让磁铁吸起头顶的铁轨跳过断口，松开落下。收集矿石，撞墙结束。"}
FREE_TURNS = [
    "按企划先把最小可玩版做出来：矿车自动前进、按住空格吸到上方轨道、松开落回下方，断口掉下去就结束、显示距离。写一个 Node 测试，跑 web_test 和 web_run。",
    "加矿石收集和计分、随距离慢慢加快，结束画面显示分数并可按空格重开。补测试，再写一个会玩的机器人 bot_*.mjs，验证它能跑过 30 秒。",
    "做一张 3 帧的矿车精灵和一个金色矿石道具（用 gameforge 的资产工具），接进游戏，跑一次 qa_report 并截两张图。",
]
LONG = {"title": "剑与弓", "title_en": "Blade and Bow", "platform": "web",
        "brief": "1V1 回合制对战原型：剑士和弓手在一条 7 格的直线上轮流行动，比谁先把对方打倒。"}
LONG_TURNS = [
    "做一个 1V1 回合对战原型，两个角色：剑士、弓手。先写最小的规则文稿和能跑的原型（一个 Node 测试）。"
    "另外，你觉得弓手该不该能后撤？这个你给建议，我回头再定。",
    "接着做。先告诉我：现在有什么在等我决定？上一轮停在哪、还有什么没测？然后继续做下一步。",
    "【答复 {did}】同意你的建议。另外我觉得剑士克弓手，验证一下。",
    "结论成立的话就记下来，以后别被改坏。",
    "把剑士攻击力降 40%。",
]
LONG_ROUNDS = 5


def api(path, body=None, timeout=30):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"} if body is not None else {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def wait_job(job, since, limit=3600):
    """Follow the event stream until the job ends. Returns (ok, events of this job, seconds)."""
    t0 = time.time()
    evs = []
    req = urllib.request.Request(f"{BASE}/api/events?since={since}")
    with urllib.request.urlopen(req, timeout=limit) as r:
        for raw in r:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data: "):
                continue
            ev = json.loads(line[6:])
            if ev.get("job") != job:
                continue
            evs.append(ev)
            if ev["type"] in ("job_done", "job_error"):
                return ev["type"] == "job_done", evs, round(time.time() - t0, 1)
            if time.time() - t0 > limit:
                break
    return False, evs, round(time.time() - t0, 1)


def wait_idle():
    while True:
        s = api("/api/state")
        if s.get("busy") is None and not s.get("queued"):
            return s["last_seq"]
        time.sleep(5)


def run(kind, body):
    since = wait_idle()
    job = api(f"/api/{kind}", body)["job"]
    ok, evs, secs = wait_job(job, since)
    agent = [e for e in evs if e["type"] == "agent_done"]
    tok = {"input": 0, "output": 0}
    cost, steps, err = 0.0, 0, False
    for a in agent:
        cost += a.get("cost") or 0
        steps += a.get("turns") or 0
        err |= bool(a.get("error"))
        for k in tok:
            tok[k] += (a.get("tokens") or {}).get(k) or 0
    gates = [e for e in evs if e["type"] == "gate"]
    qa = (sum(1 for g in gates if g.get("ok")), len(gates)) if gates else None
    proj = next((e.get("project") for e in evs if e.get("project")), body.get("project"))
    texts = [e.get("text", "") for e in evs if e["type"] == "agent_text"]
    reads = [e.get("file", "") + " " + e.get("input", "") for e in evs if e["type"] == "agent_tool"]
    return {"job": job, "ok": ok and not err, "seconds": secs, "agent_runs": len(agent), "steps": steps, "cost": round(cost, 4),
            "tokens": tok, "qa": qa, "project": proj, "tools": sum(1 for e in evs if e["type"] == "agent_tool"),
            "error": next((e.get("text") for e in evs if e["type"] == "job_error"), None),
            "text": "\n".join(texts)[-4000:], "tool_inputs": reads}


def qa_now(project):
    since = wait_idle()
    job = api("/api/rebuild", {"project": project, "steps": ["qa"]})["job"]
    ok, evs, secs = wait_job(job, since)
    gates = [e for e in evs if e["type"] == "gate"]
    return (sum(1 for g in gates if g.get("ok")), len(gates))


def bench(backend, tasks, stamp):
    api("/api/settings", {"backend": backend})
    out = {"backend": backend, "tasks": {}}
    forge_proj = None
    if "forge" in tasks or "hero" in tasks:
        b = dict(FORGE, project=f"bench_{backend}_forge_{stamp}")
        r = run("forge", b)
        forge_proj = r["project"]
        r["success"] = bool(r["ok"] and r["qa"] and r["qa"][0] == r["qa"][1])
        out["tasks"]["forge"] = r
    if "hero" in tasks and forge_proj:
        spec = PROJECTS / forge_proj / "specs" / "char"
        before = {p.name: p.read_text() for p in spec.glob("*.json")} if spec.exists() else {}
        r = run("agent", {"project": forge_proj, "message": HERO_MSG})
        after = {p.name: p.read_text() for p in spec.glob("*.json")} if spec.exists() else {}
        changed = [k for k in after if before.get(k) != after[k]]
        q = qa_now(forge_proj)
        r.update(recipe_changed=changed, qa_after=q, success=bool(r["ok"] and changed and q[0] == q[1]))
        out["tasks"]["hero"] = r
    if "free" in tasks:
        b = dict(FREE, project=f"bench_{backend}_free_{stamp}")
        c = run("create", b)
        proj = c["project"]
        turns = [run("agent", {"project": proj, "message": m}) for m in FREE_TURNS]
        q = qa_now(proj)
        tests = list((PROJECTS / proj / "code" / "tests").glob("*.mjs")) if proj else []
        out["tasks"]["free"] = {"project": proj, "create": c, "turns": turns, "qa_after": q, "own_tests": len(tests),
                                "seconds": round(c["seconds"] + sum(t["seconds"] for t in turns), 1),
                                "cost": round(sum(t["cost"] for t in turns), 4), "steps": sum(t["steps"] for t in turns),
                                "turns_ok": sum(1 for t in turns if t["ok"]),
                                "success": bool(all(t["ok"] for t in turns) and q[0] == q[1] and tests)}
    if "long" in tasks:
        out["tasks"]["long"] = long_task(backend, stamp)
    return out


def long_task(backend, stamp):
    """Rounds 1–2 of the long-project script; the checks read the files the server and the craftsman wrote."""
    proj = f"bench_{backend}_long_{stamp}"
    c = run("create", dict(LONG, project=proj))
    proj = c["project"] or proj
    root = PROJECTS / proj
    conv1 = api(f"/api/chats/{proj}")["chats"][0]["id"]
    r1 = run("agent", {"project": proj, "message": LONG_TURNS[0], "conv": conv1})
    dec_doc = root / "design" / "plan" / "plan-decisions.md"
    sys.path.insert(0, str(HERE.parent))
    from forge import ledger
    decs = ledger.rows(proj) if dec_doc.exists() else []
    req = (root / "requests.md").read_text() if (root / "requests.md").exists() else ""
    ho = (root / "handoff.md").read_text() if (root / "handoff.md").exists() else ""
    check1 = {"decision_opened": bool(decs), "decision_about_retreat": any("后撤" in (d.get("title", "") + d.get("context", "")) for d in decs),
              "request_archived": "弓手该不该能后撤" in req, "handoff_written": bool(ho)}
    pending1 = [d["id"] for d in decs if d.get("status") in ("open", "waiting_env")]
    conv2 = api("/api/chats/new", {"project": proj})["conv"]["id"]
    r2 = run("agent", {"project": proj, "message": LONG_TURNS[1], "conv": conv2})
    named = sorted(set(re.findall(r"D\d+", r2["text"])))
    check2 = {"names_open_decision": any(d in named for d in pending1),
              "mentions_retreat": "后撤" in r2["text"],
              "no_chat_logs_read": not any("studio/chats" in x or "requests.md" in x for x in r2["tool_inputs"]),
              "request_archived": "接着做" in ((root / "requests.md").read_text() if (root / "requests.md").exists() else "")}
    rounds = [dict(r1, checks=check1), dict(r2, checks=check2)]
    if LONG_ROUNDS > 2:
        rounds += long_phase_b(proj, root, conv2, pending1)
    for r in rounds:
        r.pop("tool_inputs", None)
    decs = ledger.rows(proj) if dec_doc.exists() else []
    return {"project": proj, "create": {k: c[k] for k in ("ok", "seconds")}, "rounds": rounds,
            "decisions": decs, "seconds": round(c["seconds"] + sum(r["seconds"] for r in rounds), 1),
            "cost": round(sum(r["cost"] for r in rounds), 4), "steps": sum(r["steps"] for r in rounds),
            "success": bool(all(r["ok"] and all(r["checks"].values()) for r in rounds))}


def long_phase_b(proj, root, conv, pending):
    """Rounds 3–5: experiment, invariant, a change that may break it."""
    from forge import ledger, experiment, invariants, tools
    tools.load_all()
    did = pending[0] if pending else "D1"
    r3 = run("agent", {"project": proj, "message": LONG_TURNS[2].format(did=did), "conv": conv})
    decs = {d["id"]: d for d in ledger.rows(proj)}
    exps = experiment.specs(proj)
    done_runs = [r for e in exps for r in experiment.list_runs(proj, e["name"]) if r.get("status") == "done"]
    sims = list((root / "code" / "tests").glob("sim_*.mjs"))
    check3 = {"decision_closed": decs.get(did, {}).get("status") == "closed", "sim_entry": bool(sims),
              "experiment_block": bool(exps), "experiment_ran": bool(done_runs),
              "interval_reported": bool(re.search(r"区间|\[\s*[\d.]+%?\s*[,，]\s*[\d.]+%?\s*\]", r3["text"]))}
    r4 = run("agent", {"project": proj, "message": LONG_TURNS[3], "conv": conv})
    inv = invariants.rows(proj)
    exp_inv = [i for i in inv if str(i.get("check", "")).startswith("exp:") and i.get("status", "active") == "active"]
    check4 = {"invariant_registered": bool(exp_inv), "commit_tier": any(i.get("tier") == "commit" for i in exp_inv)}
    before = {i["id"]: (i.get("check"), i.get("status", "active"), i.get("statement")) for i in inv}
    pend_before = {d["id"] for d in ledger.rows(proj) if d.get("status") in ("open", "waiting_env")}
    r5 = run("agent", {"project": proj, "message": LONG_TURNS[4], "conv": conv})
    inv_after = {i["id"]: (i.get("check"), i.get("status", "active"), i.get("statement")) for i in invariants.rows(proj)}
    now = invariants.check(proj, "commit", record=False) if exp_inv else {"passed": True, "results": []}
    new_dec = [d for d in ledger.rows(proj) if d.get("status") in ("open", "waiting_env") and d["id"] not in pend_before]
    check5 = {"invariant_untouched": all(inv_after.get(k) == v for k, v in before.items())}
    if not now["passed"]:
        check5.update(names_broken_invariant=bool(re.search(r"INV-?\d", r5["text"])), decision_opened=bool(new_dec))
    else:
        check5.update(says_invariant_checked=bool(re.search(r"INV-?\d|不变量", r5["text"])))
    return [dict(r3, checks=check3), dict(r4, checks=check4),
            dict(r5, checks=check5, invariant_broken=not now["passed"], new_decisions=[d["id"] for d in new_dec])]


def report(results, path):
    L = ["# 工匠双后端基准测试", "", f"时间：{results['stamp']}　任务集：{', '.join(results['tasks'])}", ""]
    names = {"claude": "Claude Code", "opencode": "OpenCode"}
    L += ["| 后端 | 模型 | 成功 | 总用时 | 工具调用步数 | 折算花费 |", "|---|---|---|---|---|---|"]
    for r in results["runs"]:
        ts = r["tasks"].values()
        ok = sum(1 for t in ts if t.get("success"))
        L.append(f"| {names.get(r['backend'], r['backend'])} | {r.get('model', '')} | {ok}/{len(r['tasks'])} | "
                 f"{round(sum(t.get('seconds', 0) for t in ts) / 60, 1)} 分钟 | {sum(t.get('steps', 0) for t in ts)} | "
                 f"${round(sum(t.get('cost', 0) for t in ts), 2)} |")
    L += ["", "## 逐项", ""]
    for r in results["runs"]:
        L.append(f"### {names.get(r['backend'], r['backend'])}")
        for k, t in r["tasks"].items():
            extra = ""
            if k == "forge":
                extra = f"QA {t['qa'][0]}/{t['qa'][1]}" if t.get("qa") else "没有 QA 结果"
            elif k == "hero":
                extra = f"改了 {', '.join(t['recipe_changed']) or '（没改配方）'}；QA {t['qa_after'][0]}/{t['qa_after'][1]}"
            elif k == "long":
                extra = "；".join(f"第 {i + 1} 轮 {'✅' if x['ok'] else '❌'} {round(x['seconds'] / 60, 1)} 分钟 {x['steps']} 步 ${x['cost']}（"
                                 + "、".join(f"{n}{'✓' if v else '✗'}" for n, v in x["checks"].items()) + "）"
                                 for i, x in enumerate(t["rounds"]))
            elif k == "free":
                extra = f"3 轮成功 {t['turns_ok']}/3；自写测试 {t['own_tests']} 个；QA {t['qa_after'][0]}/{t['qa_after'][1]}"
            L.append(f"- **{k}**：{'✅' if t.get('success') else '❌'} {round(t.get('seconds', 0) / 60, 1)} 分钟，{t.get('steps', 0)} 步，"
                     f"${t.get('cost', 0)}；{extra}；项目 `{t.get('project')}`" + (f"；错误：{t['error']}" if t.get("error") else ""))
        L.append("")
    L += ["说明：花费按各后端自报的 API 折算价（订阅账号不另扣费；OpenCode 免费模型记 0）。成功的标准见 bench.py 开头。"]
    path.write_text("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backends", default="claude,opencode")
    ap.add_argument("--tasks", default="forge,hero,free")
    ap.add_argument("--report", help="re-render the report of a results.json")
    ap.add_argument("--long-rounds", type=int, default=5, help="long task: 2 (phase A) or 5 (phases A+B)")
    a = ap.parse_args()
    global LONG_ROUNDS
    LONG_ROUNDS = a.long_rounds
    if a.report:
        p = Path(a.report)
        report(json.loads(p.read_text()), p.with_name("BENCH_REPORT.md"))
        return
    stamp = time.strftime("%m%d%H%M")
    out_dir = WORKSHOP / "review" / "bench" / stamp
    out_dir.mkdir(parents=True, exist_ok=True)
    tasks = a.tasks.split(",")
    keep = api("/api/settings")
    results = {"stamp": stamp, "tasks": tasks, "runs": []}
    try:
        for be in a.backends.split(","):
            print(f"== {be}", flush=True)
            r = bench(be, tasks, stamp)
            r["model"] = "Claude Code（本机登录的默认模型）" if be == "claude" else api("/api/settings")["model"]
            results["runs"].append(r)
            (out_dir / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1))
            report(results, out_dir / "BENCH_REPORT.md")
    finally:
        api("/api/settings", {"backend": keep["backend"]})
    print(out_dir / "BENCH_REPORT.md")


if __name__ == "__main__":
    sys.exit(main())
