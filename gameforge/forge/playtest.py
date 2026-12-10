"""Playtest loop (roadmap phase 2): a distributable playtest build with anonymous telemetry and an in-game questionnaire,
and a reader that turns sessions into hot spots, a funnel, survey results, a bot-vs-human comparison and tasks.

Data stays local (decided 2026-12-09, skill gameforge-playtest):
  projects/<p>/playtest/kit/           the playtest build (web build + core/playtest.js switched on by window.GF_PLAYTEST)
  projects/<p>/playtest/sessions/      one JSON per session (git-ignored; anonymous ids only)
  projects/<p>/playtest/inbox/         drop session files testers sent back by hand; playtest_ingest files them
  projects/<p>/playtest/SUMMARY-<date>.md + review/playtest.json   (committed)
Sessions arrive by POST /api/playtest on the studio (kit served at /playtest/<p>/), by the local server playtest_kit
starts for unattended bot runs, or as files in inbox/. No third-party service.

Games log moments with Engine.log(type, data) (web core); the shared vocabulary: stage_start {stage,id}, stage_end
{stage,won,...}, death {stage,x?,y?,cause?}, checkpoint, pick {card,offered}, card {id}, run_end {won,stage}, scene,
blur/focus/quit.
"""
import datetime
import json
import re
import shutil
import statistics
import threading
import time
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

from .core import WORKSHOP, Report, write_json
from .tools import tool, PROJ

SURVEY = {
    "zh": [
        {"id": "again", "kind": "scale", "q": "想再玩一局吗？（1 完全不想 – 5 马上就想）"},
        {"id": "clear", "kind": "scale", "q": "大部分时候，你知道自己该做什么吗？（1 – 5）"},
        {"id": "hard", "kind": "scale", "q": "难度感觉如何？（1 太简单 – 3 刚好 – 5 太难）"},
        {"id": "best", "kind": "text", "q": "最好玩的一个瞬间是？"},
        {"id": "worst", "kind": "text", "q": "最卡、最烦或最看不懂的地方是？"},
        {"id": "word", "kind": "text", "q": "用一个词形容玩的感觉："},
    ],
    "en": [
        {"id": "again", "kind": "scale", "q": "Want to play another run? (1 not at all – 5 right now)"},
        {"id": "clear", "kind": "scale", "q": "Most of the time, did you know what to do? (1 – 5)"},
        {"id": "hard", "kind": "scale", "q": "How hard was it? (1 too easy – 3 right – 5 too hard)"},
        {"id": "best", "kind": "text", "q": "The best moment?"},
        {"id": "worst", "kind": "text", "q": "Where were you stuck, annoyed or confused?"},
        {"id": "word", "kind": "text", "q": "One word for how it felt:"},
    ],
}
TEXT = {
    "zh": {"title": "试玩版", "agree": "好的，开始", "decline": "不记录，直接玩", "end": "结束试玩",
           "consent": "谢谢来试玩！为了改进游戏，这个试玩版会记录匿名的游玩过程（关卡开始和结束、失败的位置、选了什么、用时），"
                      "不记录名字、联系方式或设备信息。数据只交回给开发者本人，不经过任何第三方。你也可以选择不记录。",
           "survey_title": "最后 6 个小问题", "survey_hint": "大约 1 分钟，可以跳过。", "submit": "提交", "skip": "跳过",
           "sent": "已交回，谢谢！", "file": "已保存为文件，请把它发回给开发者。谢谢！", "failed": "没能交回。"},
    "en": {"title": "Playtest build", "agree": "OK, start", "decline": "Play without recording", "end": "End playtest",
           "consent": "Thanks for testing! This build records an anonymous log of play (level start/end, where you failed, "
                      "what you picked, time). No names, contact details or device info. The data goes only to the developer, "
                      "through no third party. You can play without recording.",
           "survey_title": "Six quick questions", "survey_hint": "About a minute; you can skip.", "submit": "Send", "skip": "Skip",
           "sent": "Sent, thank you!", "file": "Saved as a file: please send it to the developer. Thank you!", "failed": "Could not send."},
}


def pdir(project):
    return WORKSHOP / "projects" / project / "playtest"


def save_session(project, data):
    """Validate and store one session (studio POST, local server, inbox). Returns the file path."""
    if not re.fullmatch(r"[a-z0-9_]+", project or "") or not (WORKSHOP / "projects" / project).is_dir():
        raise ValueError("unknown project")
    if not isinstance(data, dict) or not isinstance(data.get("events"), list):
        raise ValueError("not a playtest session")
    sid = re.sub(r"[^a-z0-9_]", "", str(data.get("session", "")))[:20] or f"s_{int(time.time())}"
    data["events"] = data["events"][:6000]
    for k in list(data):                                  # keep only the known, anonymous fields
        if k not in ("v", "project", "build", "session", "player", "consent", "started", "ended", "end_reason", "mode",
                     "bot", "screen", "events", "survey", "game_time"):
            data.pop(k)
    d = pdir(project) / "sessions"
    d.mkdir(parents=True, exist_ok=True)
    day = str(data.get("started", ""))[:10] or datetime.date.today().isoformat()
    f = d / f"{day}_{sid}.json"
    prev = json.loads(f.read_text()) if f.exists() else None
    if prev and prev.get("end_reason") and data.get("end_reason") == "quit":
        return f                                          # a late pagehide beacon must not overwrite the finished session
    write_json(f, data)
    return f


def _server(kit, project):
    from .web_tools import _Quiet

    class H(_Quiet):
        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            if self.path.rstrip("/") != "/api/playtest" or n > 4_000_000:
                self.send_error(404)
                return
            try:
                save_session(project, json.loads(self.rfile.read(n)))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"ok":true}')
            except Exception as e:  # noqa: BLE001
                self.send_error(400, str(e)[:80])
    srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(H, directory=str(kit)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


@tool("playtest_kit", "Make a playtest build of a web project: the web build plus anonymous telemetry (asks consent first; "
      "stage start/end, deaths and positions, picks, time, quits) and a 6-question in-game questionnaire, in "
      "projects/<p>/playtest/kit/ (served by the studio at /playtest/<p>/, sessions come back by POST) and a zip in "
      "export/ for testers elsewhere (they send back the JSON file; drop it in playtest/inbox/). auto_runs=N also plays it "
      "N times headless with the game's bot (bot=smart|random, seeds 1..N) and stores those sessions, to test the pipe "
      "and get a machine baseline.", {"project": PROJ, "lang": {"type": "string", "default": "zh"},
                                       "auto_runs": {"type": "integer", "default": 0}, "bot": {"type": "string", "default": "smart"},
                                       "seconds": {"type": "number", "default": 400}})
def playtest_kit(args):
    from .godot_tools import manifest
    from . import web_tools as W
    project = args["project"]
    m = manifest(project)
    if m.get("platform") != "web":
        return {"error": "playtest_kit needs a web project (platform web). Godot projects: export a build and use the "
                         "skill gameforge-playtest's observation sheet and questionnaire by hand."}
    W.web_new({"project": project})
    src = W.web_dir(project)
    kit = pdir(project) / "kit"
    if kit.exists():
        shutil.rmtree(kit)
    shutil.copytree(src, kit)
    lang = args.get("lang", "zh") if args.get("lang", "zh") in SURVEY else "zh"
    stamp = time.strftime("%Y%m%d-%H%M")
    cfg = {"project": project, "title": m.get("title", project), "build": stamp, "endpoint": "/api/playtest",
           "survey": SURVEY[lang], "text": TEXT[lang]}
    html = kit / "index.html"
    tag = '<script type="module" src="main.js"></script>'
    html.write_text(html.read_text().replace(tag, "<script>window.GF_PLAYTEST = " + json.dumps(cfg, ensure_ascii=False) + ";</script>\n" + tag))
    readme = (f"《{cfg['title']}》试玩版 {stamp}\n\n用浏览器打开需要一个本地网页服务（直接双击 index.html 浏览器会拦截模块脚本）：\n"
              "  在这个文件夹里运行  python3 -m http.server 8000  然后打开 http://localhost:8000/\n"
              "或者把文件夹上传到 itch.io 的网页游戏（HTML）页面。\n\n玩完后会弹出 6 个小问题；数据会保存成一个 playtest_*.json 文件，请把它发回给开发者。\n"
              "记录的内容：关卡开始和结束、失败位置、选择、用时；不记录名字、联系方式或设备信息。可以选择不记录。\n")
    (kit / "README_试玩说明.txt").write_text(readme)
    out = WORKSHOP / "projects" / project / "export"
    out.mkdir(parents=True, exist_ok=True)
    z = shutil.make_archive(str(out / f"playtest_{project}_{stamp}"), "zip", kit)
    res = {"kit": str(kit), "zip": z, "studio_url": f"/playtest/{project}/", "build": stamp, "auto": []}
    n = int(args.get("auto_runs") or 0)
    if n:
        srv = _server(kit, project)
        base = f"http://127.0.0.1:{srv.server_address[1]}/"
        before = set((pdir(project) / "sessions").glob("*.json")) if (pdir(project) / "sessions").exists() else set()
        try:
            for i in range(n):
                q = f"?check={args.get('seconds', 400)}&bot={args.get('bot', 'smart')}&seed={i + 1}&mute=1&pt_auto=1"
                dom = W.headless(base + q, budget_ms=20000, timeout=120)
                res["auto"].append({"seed": i + 1, "result": (re.search(r'data-playtest="(\w+)"', dom) or [None, "none"])[1],
                                    "check": W._title(dom)[:160]})
        finally:
            srv.shutdown()
            srv.server_close()
        res["sessions_written"] = len(set((pdir(project) / "sessions").glob("*.json")) - before)
    rep = Report(f"playtest_kit:{project}")
    rep.check("试玩包含遥测与问卷", "GF_PLAYTEST" in html.read_text() and (kit / "core" / "playtest.js").exists())
    if n:
        rep.check(f"自动试玩 {n} 局都交回了数据", res["sessions_written"] == n, f"{res['sessions_written']}/{n}")
    res.update(check=rep.dict(), check_text=rep.text())
    return res


# ---------------------------------------------------------------- ingest

def _med(xs):
    return round(statistics.median(xs), 1) if xs else None


def load_sessions(project):
    d = pdir(project)
    inbox = d / "inbox"
    moved = 0
    if inbox.is_dir():
        for f in sorted(inbox.glob("*.json")):
            try:
                save_session(project, json.loads(f.read_text()))
                f.unlink()
                moved += 1
            except Exception:  # noqa: BLE001
                pass
    out = []
    for f in sorted((d / "sessions").glob("*.json")) if (d / "sessions").is_dir() else []:
        try:
            out.append(json.loads(f.read_text()))
        except json.JSONDecodeError:
            pass
    return out, moved


def group_of(s):
    return "真人" if s.get("mode") == "human" else f"机器人({s.get('bot') or 'auto'})"


def analyse(sessions):
    stages = {}
    groups = {}
    picks, offered, played = {}, {}, {}
    deaths_xy = {}
    surveys = []
    for s in sessions:
        g = groups.setdefault(group_of(s), {"sessions": 0, "won": 0, "reached": [], "time": [], "quit_early": 0, "consent_no": 0})
        g["sessions"] += 1
        if not s.get("consent", True):
            g["consent_no"] += 1
        ev = s.get("events") or []
        start_t, reached, run_end = {}, -1, None
        for e in ev:
            st = e.get("stage")
            t = e.get("t", 0)
            if e["type"] == "stage_start":
                start_t[st] = t
                reached = max(reached, st if isinstance(st, int) else 0)
                stages.setdefault(st, {"starts": 0, "wins": 0, "losses": 0, "deaths": 0, "time": [], "quits": 0, "turns": []})["starts"] += 1
            elif e["type"] == "stage_end":
                S = stages.setdefault(st, {"starts": 0, "wins": 0, "losses": 0, "deaths": 0, "time": [], "quits": 0, "turns": []})
                S["wins" if e.get("won") else "losses"] += 1
                if st in start_t:
                    S["time"].append(t - start_t[st])
                if e.get("turns") is not None:
                    S["turns"].append(e["turns"])
            elif e["type"] == "death":
                stages.setdefault(st, {"starts": 0, "wins": 0, "losses": 0, "deaths": 0, "time": [], "quits": 0, "turns": []})["deaths"] += 1
                if e.get("x") is not None:
                    deaths_xy.setdefault(st, []).append((e["x"], e["y"]))
            elif e["type"] == "pick":
                for c in e.get("offered") or []:
                    if c:
                        offered[c] = offered.get(c, 0) + 1
                if e.get("card"):
                    picks[e["card"]] = picks.get(e["card"], 0) + 1
                else:
                    picks["(跳过)"] = picks.get("(跳过)", 0) + 1
            elif e["type"] == "card":
                played[e["id"]] = played.get(e["id"], 0) + 1
            elif e["type"] == "run_end":
                run_end = e
        g["reached"].append(reached)
        g["time"].append(s.get("game_time") or (ev[-1]["t"] if ev else 0))
        if run_end and run_end.get("won"):
            g["won"] += 1
        if not run_end and s.get("end_reason") in ("quit", "button") and ev:
            last = [e for e in ev if e["type"] == "stage_start"]
            if last:
                stages[last[-1].get("stage")]["quits"] += 1
            if reached <= 0:
                g["quit_early"] += 1
        if s.get("survey"):
            surveys.append({"group": group_of(s), **s["survey"]})
    return {"stages": stages, "groups": groups, "picks": picks, "offered": offered, "played": played,
            "deaths_xy": deaths_xy, "surveys": surveys}


def heatmap(points, out, cell=16):
    from PIL import Image, ImageDraw
    if not points:
        return None
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    w, h = max(xs) + cell * 2, max(ys) + cell * 2
    gw, gh = int(w // cell) + 1, int(h // cell) + 1
    grid = [[0] * gw for _ in range(gh)]
    for x, y in points:
        grid[int(max(0, y) // cell)][int(max(0, x) // cell)] += 1
    peak = max(max(r) for r in grid) or 1
    k = 4
    img = Image.new("RGB", (gw * k * 2, gh * k * 2), (15, 11, 25))
    d = ImageDraw.Draw(img)
    for j, row in enumerate(grid):
        for i, v in enumerate(row):
            if v:
                a = v / peak
                d.rectangle([i * k * 2, j * k * 2, i * k * 2 + k * 2 - 1, j * k * 2 + k * 2 - 1],
                            fill=(int(60 + 195 * a), int(40 + 60 * (1 - a)), int(70 * (1 - a))))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return str(out)


@tool("playtest_ingest", "Read a project's playtest sessions (playtest/sessions, plus files dropped in playtest/inbox) and "
      "write playtest/SUMMARY-<date>.md + review/playtest.json: per-stage starts, win/loss, deaths, median time, quits, the "
      "funnel (share of runs reaching each stage), death heatmaps (when positions are logged), card pick/skip rates, "
      "questionnaire averages and answers, humans vs bots side by side, and findings turned into suggested tasks "
      "(stuck points, funnel drops, low 'play again', never-picked options, bot/human gaps). Projects with a task board get "
      "the suggested tasks added as todo cards (area playtest) unless to_board is false.",
      {"project": PROJ, "humans_only": {"type": "boolean", "default": False}, "to_board": {"type": "boolean", "default": True}})
def playtest_ingest(args):
    project = args["project"]
    root = WORKSHOP / "projects" / project
    sessions, moved = load_sessions(project)
    if args.get("humans_only"):
        sessions = [s for s in sessions if s.get("mode") == "human"]
    if not sessions:
        return {"sessions": 0, "note": "还没有试玩数据：先 playtest_kit，把 /playtest/<p>/ 或 zip 给试玩者；收回的 JSON 放进 playtest/inbox/。"}
    A = analyse(sessions)
    st = A["stages"]
    order = sorted((k for k in st if k is not None), key=lambda k: (not isinstance(k, int), k))
    nrun = {g: v["sessions"] for g, v in A["groups"].items()}
    findings = []
    total_deaths = sum(v["deaths"] for v in st.values()) or 0
    for k in order:
        v = st[k]
        if total_deaths >= 3 and v["deaths"] / total_deaths >= 0.4:
            findings.append({"severity": "建议", "title": f"第 {k} 段是卡关点", "detail": f"{v['deaths']}/{total_deaths} 次失败集中在这里",
                             "fix": "看这一段的难度跳变和失败原因是否可读（T-FLOW、T-DIFFICULTY）；考虑降低失败成本或在前一段多练一次"})
    # funnel per group
    funnel = {}
    for g, v in A["groups"].items():
        n = v["sessions"]
        funnel[g] = [(k, round(sum(1 for r in v["reached"] if isinstance(k, int) and r >= k) / n, 2)) for k in order if isinstance(k, int)]
        prev = 1.0
        for k, share in funnel[g]:
            if g == "真人" and n >= 3 and prev - share >= 0.3:
                findings.append({"severity": "建议", "title": f"真人在第 {k} 段前流失 {round((prev - share) * 100)}%",
                                 "detail": f"到达比例 {prev:.0%} → {share:.0%}", "fix": "看上一段的卡关和退出点；兴趣曲线是否在这里塌了（T-INTEREST）"})
            prev = share
        if v["quit_early"] and g == "真人":
            findings.append({"severity": "建议", "title": f"{v['quit_early']} 名真人在第一段结束前就退出", "detail": "前五分钟没留住人",
                             "fix": "按 P-ONBOARD 检查开场：30 秒内第一次有意义的操作、目标是否清楚"})
    # picks
    never = [c for c, n in A["offered"].items() if n >= 3 and not A["picks"].get(c)]
    if never:
        findings.append({"severity": "提示", "title": f"{len(never)} 个选项被看到多次却从没被选", "detail": "、".join(never[:8]),
                         "fix": "检查性价比或描述是否看得懂（T-CHOICE、L-MEC-02）"})
    # survey
    scal = {}
    for s in A["surveys"]:
        for k, v in s.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                scal.setdefault(k, []).append(v)
    if scal.get("again") and statistics.mean(scal["again"]) < 3:
        findings.append({"severity": "建议", "title": f"“想再玩一局”平均 {statistics.mean(scal['again']):.1f} 分", "detail": "低于 3 分",
                         "fix": "回到 VISION 的支柱和原型假设卡，判断是核心循环的问题还是节奏问题"})
    if scal.get("clear") and statistics.mean(scal["clear"]) < 3:
        findings.append({"severity": "建议", "title": f"“知道该做什么”平均 {statistics.mean(scal['clear']):.1f} 分", "detail": "低于 3 分",
                         "fix": "按 gameforge-ux 检查 HUD 层级和引导"})
    # bots vs humans
    def rate(g):
        v = A["groups"][g]
        return v["won"] / v["sessions"] if v["sessions"] else 0
    hum = "真人" in A["groups"]
    for g in A["groups"]:
        if g.startswith("机器人(smart") and hum and A["groups"]["真人"]["sessions"] >= 3 and abs(rate(g) - rate("真人")) >= 0.3:
            findings.append({"severity": "建议", "title": f"真人胜率 {rate('真人'):.0%}，聪明机器人 {rate(g):.0%}", "detail": "机器人的难度模型和真人差得多",
                             "fix": "调机器人或数值模拟的玩家模型（numbers_sim 的玩家档），别只调关卡"})
    # heatmaps
    heat = {}
    for k, pts in A["deaths_xy"].items():
        p = heatmap(pts, root / "review" / "playtest" / f"deaths_stage{k}.png")
        if p:
            heat[str(k)] = p
    # report
    today = datetime.date.today().isoformat()
    md = [f"# 试玩汇总：{project}", "", f"{datetime.datetime.now():%Y-%m-%d %H:%M} 生成，{len(sessions)} 局"
          f"（{'、'.join(f'{g} {n}' for g, n in nrun.items())}）" + (f"，本次从 inbox 收进 {moved} 份" if moved else "") + "。", "",
          "## 各段", "", "| 段 | 开始 | 胜 | 负 | 失败次数 | 中位用时(秒) | 中位回合 | 退出 |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    md += [f"| {k} | {st[k]['starts']} | {st[k]['wins']} | {st[k]['losses']} | {st[k]['deaths']} | {_med(st[k]['time'])} | {_med(st[k]['turns'])} | {st[k]['quits']} |" for k in order]
    md += ["", "## 人群对照", "", "| 人群 | 局数 | 通关率 | 平均到达段 | 中位总用时(秒) | 拒绝记录 |", "| --- | --- | --- | --- | --- | --- |"]
    for g, v in A["groups"].items():
        md.append(f"| {g} | {v['sessions']} | {v['won'] / v['sessions']:.0%} | {statistics.mean(v['reached']):.1f} | {_med(v['time'])} | {v['consent_no']} |")
    qa = root / "review" / "qa.json"
    if qa.exists():
        gs = {g.get("gate"): g.get("detail", "") for g in json.loads(qa.read_text()).get("gates", [])}
        base = [f"- {k}：{gs[k]}" for k in ("数值", "测试与试玩") if gs.get(k)]
        if base:
            md += ["", "## 模拟与 QA 基线（拿来和真人对照）", ""] + base
    md += ["", "## 漏斗（到达每段的比例）", ""] + [f"- {g}：" + " → ".join(f"{k}:{s:.0%}" for k, s in f) for g, f in funnel.items()]
    if A["picks"]:
        md += ["", "## 选择", "", "| 选项 | 出现 | 被选 | 被选率 |", "| --- | --- | --- | --- |"]
        for c in sorted(set(A["offered"]) | set(A["picks"]), key=lambda c: -A["picks"].get(c, 0)):
            o = A["offered"].get(c, 0)
            md.append(f"| {c} | {o} | {A['picks'].get(c, 0)} | {(A['picks'].get(c, 0) / o) if o else 0:.0%} |")
    if heat:
        md += ["", "## 失败热点", ""] + [f"- 第 {k} 段：{Path(p).relative_to(root)}" for k, p in heat.items()]
    md += ["", "## 问卷", ""]
    if A["surveys"]:
        md += [f"- {k}：平均 {statistics.mean(v):.1f}（{len(v)} 份）" for k, v in scal.items()]
        for key in ("best", "worst", "word"):
            ans = [s[key] for s in A["surveys"] if isinstance(s.get(key), str) and s[key].strip()]
            if ans:
                md.append(f"- {key}：" + "；".join(a.replace("\n", " ")[:80] for a in ans))
    else:
        md.append("还没有问卷（机器人局不答问卷）。")
    md += ["", "## 发现与建议任务", ""]
    md += [f"- **{f['severity']}** {f['title']}：{f['detail']}。{f['fix']}" for f in findings] or ["- 没有明显问题。样本少时结论只供参考。"]
    out = pdir(project) / f"SUMMARY-{today}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(md) + "\n")
    data = {"sessions": len(sessions), "groups": {g: {k: v for k, v in x.items() if k != "reached"} | {"win_rate": round(x["won"] / x["sessions"], 2)}
                                                   for g, x in A["groups"].items()},
            "stages": {str(k): {kk: (vv if not isinstance(vv, list) else _med(vv)) for kk, vv in v.items()} for k, v in st.items()},
            "funnel": funnel, "picks": A["picks"], "offered": A["offered"], "survey": {k: round(statistics.mean(v), 2) for k, v in scal.items()},
            "findings": findings, "heatmaps": heat}
    write_json(root / "review" / "playtest.json", data)
    tasks = [{"area": "playtest", "title": f"{f['title']}：{f['fix']}"[:80]} for f in findings if f["severity"] != "提示"]
    board = []
    if tasks and args.get("to_board", True) and (root / "design" / "plan" / "plan-tasks.md").exists():
        from . import collab                    # projects with a task board get the suggestions as todo cards
        board = collab.tasks_add(project, tasks, area="playtest")
    return {**data, "summary": str(out), "inbox_moved": moved, "suggested_tasks": tasks, "added_to_board": [t["id"] for t in board]}
