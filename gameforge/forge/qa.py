"""QA: one command that runs every module's self-check on a project and writes a single acceptance report.

Gates (each pass/fail, with detail):
  assets   every assets/*/*_check.txt has no FAIL line (palette, frame sizes, silhouettes, audio clipping/length)
  refs     every Godot data reference resolves (enemy sprites, room legend ids, dialogue ids)
  design   design_lint (front matter, sections, links, orphans, data tables, TODOs)
  review   design_review: no 严重 finding (unsupported pillar, missing vision/loop, dark-pattern baseline)
  story    story_compile lint (reachability, endings, dead ends, flags)
  level    room checks (connectivity, exit reachable, spawn distance, difficulty curve); platformer genre: every jump
           simulated (goal reachable, no softlock, fireflies collectable, no pixel-perfect jumps, rising difficulty)
  balance  numbers_sim (any sim/curve/schema block in the design docs) plus balance_sim targets (TTK bands, win rate per skill profile); platformer genre: movement_check (Celeste bands)
  engine   godot_run headless: 0 script/runtime errors
  tests    godot_test: unit tests + playtest bot clears the whole run without softlock
Writes review/QA_REPORT.md + review/qa.json.
"""
import json
import re
import time
from pathlib import Path

from .core import WORKSHOP, Report, write_json
from .tools import tool, PROJ


LISTENERS = []   # callables(event, data) — the studio streams gates as they finish


CJK_STR = re.compile(r"""(["'`])[^"'`]*[\u4e00-\u9fff][^"'`]*\1""")


def _emit(ev, data):
    for f in LISTENERS:
        try:
            f(ev, data)
        except Exception:
            pass


# What each gate demands (criteria) and how it is checked (process): shown when a gate is expanded in the studio.
GATE_INFO = {
    "资产": (["每个资产都有自检报告（*_check.txt）", "自检里没有 [FAIL] 项：尺寸、调色板、透明边、动画帧数、对比度等", "有风格圣经时，每份资产都符合它（style_check）",
            "声音响度在各自范围内，音乐之间、音效变体之间响度一致（loudness_check）"],
           ["扫描 assets/ 下所有 *_check.txt", "汇总每份报告里的失败项"]),
    "数据引用": (["数据表里引用的精灵、敌人、对白都存在", "代码里用到的界面字符串键都在字符串表里，每种语言都有译文",
              "代码里没有写死的中文界面文字", "网页游戏的文字都走 ui.text（不自己 fillText、不改字体）"],
             ["读取导出的数据表（enemies / rooms / levels / strings …）", "逐条核对图例、精灵、对白引用", "扫描游戏源码里的字符串键和中文字面量"]),
    "设计文档": (["design_lint 的规则全部通过：front matter 完整、链接有效、数据表格式正确、列规则满足"], ["运行 design_lint"]),
    "设计审查": (["没有「严重」级发现（暗模式、核心循环断裂、体验目标无系统支撑等）", "建议和提示不挡验收，写进 review/DESIGN_REVIEW.md"],
             ["运行 design_review：48 张自查卡 + 暗模式底线逐条对照设计文档"]),
    "剧情对白": (["所有 .dlg 对白能编译", "跳转目标存在，旗标先设后用，没有走不到的节点"], ["运行 story_compile"]),
    "关卡": (["每一关都可通关、不会卡死", "出口可达、出生点离敌人够远、难度按节奏曲线上升"],
           ["横版：platformer_levels 逐跳模拟", "俯视：level.check_rooms 检查连通性和预算", "网页玩法包：运行包自带的 check_*.mjs"]),
    "数值": (["平衡模型的目标全部命中（各水平玩家胜率、击杀用时、每间伤害）", "数值模块里的模拟（成长、经济、掉落等）目标全部命中"],
           ["balance_sim 蒙特卡洛 1000 局，或 movement_check 手感对标", "numbers_sim 跑设计文档里声明的所有模拟"]),
    "引擎运行": (["游戏能启动并跑一段，控制台零错误", "网页：文字没有画在非整数缩放或半像素位置上（会糊）"], ["网页：无头浏览器打开，逐帧运行并绘制，记录报错和画糊的文字（web_run）", "Godot：无头运行（godot_run）"]),
    "测试与试玩": (["单元测试全部通过", "试玩机器人能通关或达到目标，没有卡住", "登记过的项目不变量（commit 级）全部守住"],
              ["网页：Node 测试 + 机器人（web_test）", "Godot：GUT 测试 + 机器人（godot_test）", "invariant_check 跑 design/plan/plan-invariants.md 里的 commit 级不变量（实验、测试、数值模拟）"]),
}


def _items(check):
    return [{"check": i["check"], "ok": bool(i["ok"]), "detail": str(i.get("detail", ""))[:200]} for i in (check or {}).get("items", [])]


def _gate(name, fn):
    t0 = time.time()
    _emit("gate_start", {"gate": name})
    try:
        ok, detail, extra = fn()
    except Exception as e:  # a crashing gate is a failed gate, not a crashed report
        ok, detail, extra = False, f"异常：{type(e).__name__}: {e}", {}
    crit, proc = GATE_INFO.get(name, ([], []))
    g = {"gate": name, "ok": bool(ok), "detail": detail, "seconds": round(time.time() - t0, 1), "criteria": crit, "process": proc,
         **extra}
    g["items"] = g.get("items", [])[:60]
    _emit("gate", g)
    return g


def _fails(check):
    return [f"{i['check']}：{i.get('detail', '')}" for i in (check or {}).get("items", []) if not i["ok"]]


@tool("qa_report", "Run every self-check on a project (asset checks, data references, design lint, dialogue lint, level "
      "checks, balance targets, Godot headless run, unit tests + playtest bot) and write one acceptance report "
      "(review/QA_REPORT.md). Use before calling anything done.",
      {"project": PROJ, "engine": {"type": "boolean", "default": True, "description": "also run the Godot gates"}})
def qa_report(args):
    from .godot_tools import manifest
    project = args.get("project", "ember_crypt")
    root = WORKSHOP / "projects" / project
    gd = root / "godot"
    genre = manifest(project).get("genre", "topdown")
    plat = genre == "platformer"
    free = genre == "custom"       # free creation: no template gameplay, gates that have nothing to check are skipped
    from .web3d import WEB3D_GENRES
    packed = genre in ("towerdef", "cards", *WEB3D_GENRES)   # web genres whose own tests/check_*.mjs judge levels and numbers
    is3d = manifest(project).get("render") == "web3d"      # three.js build: HUD is DOM text, kits/vendor are not game code
    web = manifest(project).get("platform") == "web"   # browser build in web/: Node tests + headless browser run
    gates = []
    pack_checks = {}
    if web and (packed or free):
        try:
            for c in _call("web_test", project, filter="check_")["results"].get("checks", []):
                pack_checks[c["gate"]] = c
        except Exception as e:      # the tests gate reports the runner problem
            pack_checks = {}

    def assets():
        from . import style_bible
        style_bible.refresh(project)       # the bible report is recomputed, so a stale pass never counts
        if any((root / "assets" / "sfx").glob("*.wav")):   # so is the loudness report (sounds may be replaced by hand)
            from .sfx import loudness_check
            loudness_check(root / "assets" / "sfx")
        bad, n = [], 0
        for f in sorted((root / "assets").glob("**/*_check.txt")):
            n += 1
            bad += [f"{f.parent.name}: {l.strip()}" for l in f.read_text().splitlines() if "[FAIL]" in l]
        items = []
        for f in sorted((root / "assets").glob("**/*_check.txt")):
            fails = [l.strip() for l in f.read_text().splitlines() if "[FAIL]" in l]
            items.append({"check": f.parent.name if f.parent.name != "assets" else f.stem, "ok": not fails, "detail": "；".join(fails)[:200]})
        return n > 0 and not bad, f"{n} 份资产检查，{len(bad)} 项失败" + ("；" + "；".join(bad[:6]) if bad else ""), {"items": items}
    gates.append(_gate("资产", assets))

    def refs():
        data = gd / "data"
        load = lambda n: json.loads((data / n).read_text()) if (data / n).exists() else {}
        rows = lambda d: (d.get("rows") or d.get("rooms") or []) if isinstance(d, dict) else d
        enemies = {e["id"]: e for e in rows(load("enemies.json"))}
        rooms = load("levels.json").get("levels", []) if plat else rows(load("rooms.json"))
        unit = "关" if plat else "个房间"
        bad = []
        sprite_root = root / "assets" if web else gd / "assets"
        has_sprite = lambda n: (sprite_root / n / f"{n}.tres").exists()
        for e in enemies.values():
            if not has_sprite(e.get("sprite", e["id"])):
                bad.append(f"敌人 {e['id']} 缺精灵 {e.get('sprite')}")
        dlg = {p.stem for p in (data / "dialogue").glob("*.json")}
        for r in rooms:
            for ch, eid in r.get("legend", {}).items():
                if isinstance(eid, dict):      # platformer NPC {"npc": sprite, "dialogue": id}
                    if not has_sprite(eid.get("npc", "")):
                        bad.append(f"关卡 {r.get('name')} NPC {ch} 缺精灵 {eid.get('npc')}")
                    if eid.get("dialogue") and eid["dialogue"] not in dlg:
                        bad.append(f"关卡 {r.get('name')} NPC {ch} 的对白 {eid['dialogue']} 不存在")
                elif eid not in enemies:
                    bad.append(f"{'关卡' if plat else '房间'} {r.get('name')} 图例 {ch}={eid} 不存在")
            if plat and r.get("intro") and r["intro"] not in dlg:
                bad.append(f"关卡 {r.get('name')} 开场对白 {r['intro']} 不存在")
        if plat:
            pj = load("project.json")
            kit = pj.get("side_kit", "meadow_kit")
            for f in ("terrain.png", "side_kit.json", "parallax_sky.png", "decor.png"):
                if not (sprite_root / kit / f).exists():
                    bad.append(f"横版套件 {kit} 缺 {f}")
            hero = (rows(load("player.json")) or [{}])[0].get("sprite", "hero") if isinstance(load("player.json"), dict) else "hero"
            for n in (hero, "lantern", "shrine", "firefly"):
                if not has_sprite(n):
                    bad.append(f"缺精灵 {n}")
        # UI text (SYS-UI): every string key used in code exists in strings.json with every language; no hard-coded CJK UI text
        strings = {r["id"]: r for r in rows(load("strings.json"))}
        n_keys = 0
        if strings:
            prefixes = {k.split(".")[0] for k in strings}
            langs = [k for k in next(iter(strings.values())) if k != "id"]
            key_re = re.compile(r'["\'`]((?:%s)\.[a-z0-9_.]+)["\'`]' % "|".join(map(re.escape, sorted(prefixes))))
            used = set()
            src_root = root / "web" if web else gd
            for f in sorted(src_root.glob("**/*.js" if web else "**/*.gd")):
                if "/tests/" in str(f) or "/addons/" in str(f) or (is3d and any(f"/{d}/" in str(f) for d in ("vendor", "kits", "viewer"))):
                    continue
                for ln, line in enumerate(f.read_text().splitlines(), 1):
                    if web:
                        code = "" if line.lstrip().startswith(("//", "*", "/*")) else re.sub(r"\s//\s.*$", "", line)
                    else:
                        code = line.split("#")[0] if not line.lstrip().startswith("##") else ""
                    used |= set(key_re.findall(code))
                    if re.search(CJK_STR if web else r'"[^"]*[\u4e00-\u9fff][^"]*"', code):
                        bad.append(f"{f.relative_to(src_root)}:{ln} 写死了中文界面文字")
                    if web and not is3d and "/core/" not in str(f) and re.search(r"\b(fillText|strokeText)\s*\(|\.font\s*=", code):
                        bad.append(f"{f.relative_to(src_root)}:{ln} 绕开 ui.text 直接画字（像素字会糊）")
            used |= {"lang." + l for l in langs}
            n_keys = len(used)
            bad += [f"字符串键 {k} 不在字符串表" for k in sorted(used - set(strings))]
            bad += [f"字符串 {k} 缺 {l}" for k, r in strings.items() for l in langs if not str(r.get(l, "")).strip()]
        if free or packed:
            n_data = len(list(data.glob("*.json")))
            return not bad, f"{n_data} 张数据表、{len(enemies)} 种敌人、{len(dlg)} 段对白" + \
                (f"、{n_keys} 个界面字符串键" if strings else "") + ("；" + "；".join(bad[:8]) if bad else "，引用全部有效"), {}
        return not bad and bool(rooms) and bool(enemies), f"{len(enemies)} 种敌人、{len(rooms)} {unit}、{len(dlg)} 段对白" + \
            (f"、{n_keys} 个界面字符串键" if strings else "") + ("；" + "；".join(bad[:8]) if bad else "，引用全部有效"), {}
    gates.append(_gate("数据引用", refs))

    from . import level
    def d_lint():
        r = _call("design_lint", project)
        return r["check"]["passed"], "；".join(_fails(r["check"])) or "8 项规则全部通过", {"items": _items(r["check"])}
    gates.append(_gate("设计文档", d_lint))

    def d_review():
        r = _call("design_review", project)
        c = r["counts"]
        crit = [f["title"] for f in r["findings"] if f["severity"] == "严重"]
        return c["严重"] == 0, ("严重：" + "；".join(crit) + "；") * bool(crit) + \
            f"严重 {c['严重']}、建议 {c['建议']}、提示 {c['提示']}（review/DESIGN_REVIEW.md）", \
            {"items": [{"check": f"{f['severity']} · {f['title']}", "ok": f["severity"] != "严重", "detail": str(f.get("why") or f.get("detail") or "")[:200]} for f in r["findings"]]}
    gates.append(_gate("设计审查", d_review))

    def s_lint():
        if (free or packed) and not list((root / "design").rglob("*.dlg")):
            return True, "不适用：还没有对白脚本", {"skipped": True}
        r = _call("story_compile", project)
        return r["check"]["passed"], "；".join(_fails(r["check"])) or f"{len(r['dialogues'])} 段对白，旗标 {', '.join(r['flags_set'])}", {"items": _items(r["check"])}
    gates.append(_gate("剧情对白", s_lint))

    def l_check():
        if "关卡" in pack_checks:
            c = pack_checks["关卡"]
            return c["ok"], c["detail"], {}
        if plat:
            r = _call("platformer_levels", project, check_only=True)
            lv = r["levels"]
            return r["check"]["passed"], "；".join(_fails(r["check"])) or \
                f"{len(lv)} 关全部可通关，无卡死，萤火全可收集，路线上没有像素级跳跃；标准用时 {[x['par_s'] for x in lv]} 秒，难度 {[x['difficulty'] for x in lv]}", {"items": _items(r["check"])}
        if not (gd / "data" / "rooms.json").exists():
            return True, "不适用：这个项目没有关卡或房间数据（自由创作项目可以自己加关卡检查）", {"skipped": True}
        d = json.loads((gd / "data" / "rooms.json").read_text())
        rooms = (d.get("rows") or d.get("rooms") or []) if isinstance(d, dict) else d
        rep = Report("level")
        level.check_rooms(rooms, rep)
        return rep.passed, "；".join(_fails(rep.dict())) or f"{len(rooms)} 个房间，预算 {[r['metrics']['budget'] for r in rooms]}", {"items": _items(rep.dict())}
    gates.append(_gate("关卡", l_check))

    def b_check():
        if "数值" in pack_checks:
            c = pack_checks["数值"]
            return c["ok"], c["detail"], {}
        if plat:
            r = _call("movement_check", project)
            m = r["metrics"]
            return r["check"]["passed"], ("；".join(_fails(r["check"])) or "手感指标全部落在 Celeste 对标区间") + \
                f"（满跳 {m['full_jump_px']} 像素 = {m['full_jump_bodies']} 个身高，助跑跳远 {m['run_jump_px']} 像素，土狼 {m['coyote_frames']} 帧，缓冲 {m['buffer_frames']} 帧）", {"items": _items(r["check"])}
        if (free or packed) and not (gd / "data" / "enemies.json").exists() or packed:
            return True, "不适用：还没有可模拟的数值表", {"skipped": True}
        r = _call("balance_sim", project, n=1000)
        runs = r.get("runs") or {}
        win = "，".join(f"{k} {v['win']:.0%}" for k, v in runs.items()) if runs else ""
        return r["check"]["passed"], ("；".join(_fails(r["check"])) or "目标全部命中") + (f"（胜率 {win}）" if win else ""), {"items": _items(r["check"])}
    def b_all():
        ok, detail, extra = b_check()
        from .numbers import scan
        S = scan(project)
        if not S["sims"] and not S["curves"] and not S["schemas"]:
            return ok, detail, extra
        r = _call("numbers_sim", project)
        n_ok = r["check"]["passed"]
        nd = "；".join(_fails(r["check"])) or f"{len(r['sims'])} 项数值模拟（{'、'.join(s['name'] for s in r['sims'])}）目标全部命中"
        base = "" if extra.get("skipped") else detail + "；"
        return (n_ok if extra.get("skipped") else ok and n_ok), base + "数值模块：" + nd, {"items": extra.get("items", []) + _items(r["check"])}
    gates.append(_gate("数值", b_all))

    if args.get("engine", True):
        def eng():
            r = _call("web_run" if web else "godot_run", project)["run"]
            return r["error_count"] == 0, f"{r['error_count']} 个错误" + ("：" + "；".join(r["errors"][:4]) if r["errors"] else ""), \
                {"items": [{"check": "错误", "ok": False, "detail": str(e)[:200]} for e in r["errors"][:20]]}
        gates.append(_gate("引擎运行", eng))

        def tests():
            r = _call("web_test" if web else "godot_test", project)
            res = r["results"]
            unit = res.get("unit", [])
            bots = res.get("bots", [])
            u_ok = sum(1 for u in unit if u["ok"])
            def bot_text(b):
                if "rooms_cleared" not in b:   # platformer bot, or a free-creation project's own bot: show the fields it reports
                    parts = [(k, f) for k, f in (("deaths", "倒下 {} 次"), ("hits", "受伤 {} 次"), ("fireflies", "萤火 {}"),
                                                 ("stomps", "踩怪 {} 次"), ("waits", "等敌人让路 {} 次"), ("time", "用时 {} 秒"))
                             if b.get(k) is not None]
                    extra = [f"{k} {v}" for k, v in b.items() if k not in ("won", "levels", "events", "name", "file", "ok", "stuck", "wall_s", "deaths", "hits", "fireflies", "stomps", "waits", "time")
                             and isinstance(v, (int, float, str)) and not isinstance(v, bool)][:5]
                    return (f"机器人 {'通关' if b.get('won') else '未通关'}" + (f"（{b.get('levels')} 关）" if b.get("levels") is not None else "")
                            + "".join("，" + f.format(b[k]) for k, f in parts) + "".join("，" + e for e in extra)
                            + (f"，事件 {b['events'][:6]}" if b.get("events") else ""))
                return (f"机器人 {'通关' if b.get('won') else '未通关'}，清 {b.get('rooms_cleared')} 间，剩 {b.get('hp_left')} 血，"
                        f"{b.get('game_time')} 秒" + (f"，买了 {'、'.join(b['bought'])}" if b.get("bought") else "") + (f"，事件 {b['events']}" if b.get("events") else ""))
            bt = "；".join(bot_text(b) for b in bots)
            ok = u_ok == len(unit) and all(b.get("ok") for b in bots) and not r.get("engine_errors")
            items = [{"check": str(u.get("name") or u.get("test") or u.get("file") or "test"), "ok": bool(u["ok"]), "detail": str(u.get("error") or u.get("detail") or "")[:200]} for u in unit]
            items += [{"check": "机器人 " + str(b.get("name") or b.get("file") or ""), "ok": bool(b.get("ok")), "detail": bot_text(b)[:200]} for b in bots]
            from .invariants import qa_items      # project invariants (commit tier); none registered → nothing shown
            inv = qa_items(project)
            if inv:
                ok, bt, items = ok and inv[0], (bt + "；" if bt else "") + inv[1], items + inv[2]
            return ok, f"单元测试 {u_ok}/{len(unit)}" + (f"；{bt}" if bt else "；还没有试玩机器人"), {"bots": bots, "items": items}
        gates.append(_gate("测试与试玩", tests))

    passed = all(g["ok"] for g in gates)
    md = [f"# QA 验收报告：{project}", "", f"生成时间 {time.strftime('%Y-%m-%d %H:%M')}，结论：**{'全部通过' if passed else '有未通过项'}**"
          f"（{sum(g['ok'] for g in gates)}/{len(gates)}）", "", "| 关卡 | 结果 | 说明 | 用时 |", "|---|---|---|---|"]
    md += [f"| {g['gate']} | {'通过' if g['ok'] else '未通过'} | {g['detail'].replace('|', '/')} | {g['seconds']}s |" for g in gates]
    pt = root / "review" / "playtest.json"            # not a gate: playtest evidence shown next to the gates
    if pt.exists():
        p = json.loads(pt.read_text())
        md += ["", "## 试玩数据（不算关卡，见 playtest/SUMMARY-*.md）", "",
               "、".join(f"{g} {v['sessions']} 局 通关率 {v['win_rate']:.0%}" for g, v in p.get("groups", {}).items()) +
               (f"；问卷 {p['survey']}" if p.get("survey") else "") + f"；发现 {len(p.get('findings', []))} 条"]
    out = root / "review" / "QA_REPORT.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(md) + "\n")
    write_json(root / "review" / "qa.json", {"passed": passed, "gates": gates})
    rep = Report(f"qa:{project}")
    for g in gates:
        rep.check(g["gate"], g["ok"], g["detail"])
    return {"passed": passed, "report": str(out), "check": rep.dict(), "check_text": rep.text()}


def _call(name, project, **kw):
    from .tools import TOOLS
    return TOOLS[name]["handler"]({"project": project, **kw})
