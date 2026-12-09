"""Design review: read a project's design docs against the knowledge base and report findings with evidence.

  loop_map       ```loop blocks (A -> B raises B, A -| B lowers B; attrs name= layer=) → every cycle with its polarity
                 (even number of -| = reinforcing, odd = balancing), snowball warnings, mermaid graph; writes the generated
                 doc design/loop/loop-map.md (LOOP-MAP).
  design_review  structural checks that need no model: pillars exist and are supported by systems, VISION's "不做什么"
                 does not contradict existing systems, loop layers / failure / feedback loops, measurable acceptance
                 metrics, edge cases, onboarding and accessibility mentions, a prototype hypothesis card, the genre
                 playbook's must-have systems, and the dark-pattern rules from knowledge/ethics. Each finding cites
                 knowledge cards. Severity 严重 (QA gate fails) / 建议 / 提示. Writes review/DESIGN_REVIEW.md + design_review.json.
The deeper, judgement-based pass (lenses one by one) is the skill gameforge-design-theory's job; this tool is its floor.
"""
import json
import re
import time
from pathlib import Path

from .core import WORKSHOP, Report, write_json
from .tools import tool, PROJ
from . import knowledge as K

SEV_ORDER = {"严重": 0, "建议": 1, "提示": 2}


# ---------------------------------------------------------------- loops

def parse_loop_block(raw):
    edges, bad = [], []
    for line in raw.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        m = re.match(r"^(.+?)\s*(->|-\||→|⊣)\s*(.+?)(?:\s*[:：].*)?$", line)
        if not m:
            bad.append(line)
            continue
        sign = -1 if m.group(2) in ("-|", "⊣") else 1
        edges.append((m.group(1).strip(), m.group(3).strip(), sign))
    return edges, bad


def doc_loops(docs):
    out = []
    for d in docs:
        for b in K.blocks(d["body"], "loop"):
            edges, bad = parse_loop_block(b["raw"])
            out.append({"doc": d["meta"].get("id"), "name": b["attrs"].get("name", "loop"), "layer": b["attrs"].get("layer", ""),
                        "edges": edges, "bad": bad})
    return out


def cycles(edges, limit=200):
    """Simple cycles (each listed once, starting from its smallest node)."""
    g = {}
    for a, b, s in edges:
        g.setdefault(a, []).append((b, s))
    nodes = sorted(set(g) | {b for _, b, _ in edges})
    order = {n: i for i, n in enumerate(nodes)}
    found = []

    def dfs(start, cur, path, signs, seen):
        for nxt, s in g.get(cur, []):
            if nxt == start:
                found.append((list(path), signs + [s]))
                if len(found) >= limit:
                    return
            elif nxt not in seen and order[nxt] > order[start]:
                seen.add(nxt)
                dfs(start, nxt, path + [nxt], signs + [s], seen)
                seen.discard(nxt)
    for n in nodes:
        dfs(n, n, [n], [], {n})
    res = []
    for path, signs in found:
        neg = sum(1 for s in signs if s < 0)
        res.append({"nodes": path, "polarity": "正反馈" if neg % 2 == 0 else "负反馈", "negatives": neg})
    return res


def analyse_loops(loops):
    res = []
    for L in loops:
        cyc = cycles(L["edges"])
        neg_nodes = {n for c in cyc if c["polarity"] == "负反馈" for n in c["nodes"]}
        snow = [c for c in cyc if c["polarity"] == "正反馈" and not (set(c["nodes"]) & neg_nodes)]
        res.append({**L, "edges": [list(e) for e in L["edges"]], "cycles": cyc, "snowball": snow})
    return res


def _mid(name, ids):
    if name not in ids:
        ids[name] = f"n{len(ids)}"
    return ids[name]


def mermaid(L):
    ids = {}
    lines = ["graph LR"]
    for a, b, s in L["edges"]:
        lines.append(f'  {_mid(a, ids)}["{a}"] {"-->|+|" if s > 0 else "-.->|−|"} {_mid(b, ids)}["{b}"]')
    return "\n".join(lines)


@tool("loop_map", "Map the game's loops: reads every ```loop block in the design docs (lines `A -> B` = A raises B, "
      "`A -| B` = A lowers B; block attrs name= layer=), finds every cycle and its polarity (reinforcing/balancing), "
      "flags reinforcing loops with no balancing loop touching them (snowball), and writes the generated doc "
      "design/loop/loop-map.md with mermaid graphs per layer.", {"project": PROJ, "write": {"type": "boolean", "default": True}})
def loop_map(args):
    from .design import load_all, ddir
    project = args.get("project", "ember_crypt")
    docs = [d for d in load_all(project) if d["meta"].get("id") != "LOOP-MAP"]
    res = analyse_loops(doc_loops(docs))
    if not res:
        return {"loops": [], "note": "没有 ```loop 块。在 CORE-LOOP 或系统文稿里按 `A -> B` / `A -| B` 写出关键量之间的影响（知识卡 T-FEEDBACK）。"}
    md = ["---", "id: LOOP-MAP", "type: loop", "title: 循环图（自动生成）", "status: review", "generated: true", "links: []", "---", "",
          "# 循环图（自动生成）", "", f"由 loop_map 从设计文稿的 loop 块生成于 {time.strftime('%Y-%m-%d %H:%M')}。实线 + 表示增加，虚线 − 表示减少。"
          "回路里减少的边为偶数条是正反馈（自我放大），奇数条是负反馈（自我稳定）。见知识卡 T-FEEDBACK。", ""]
    for L in res:
        md += [f"## {L['name']}（{L['layer'] or '未分层'}，来自 {L['doc']}）", "", "```mermaid", mermaid(L), "```", ""]
        if L["cycles"]:
            md += ["| 回路 | 性质 |", "| --- | --- |"]
            md += [f"| {' → '.join(c['nodes'] + [c['nodes'][0]])} | {c['polarity']} |" for c in L["cycles"]]
        else:
            md.append("没有闭合的回路：这张图是一条链，玩家的行为不会反过来影响起点。")
        if L["snowball"]:
            md += ["", "滚雪球提示：" + "；".join(" → ".join(c["nodes"]) for c in L["snowball"]) + " 是正反馈，且没有任何负反馈回路经过这些节点。"]
        if L["bad"]:
            md += ["", "无法解析的行：" + "；".join(L["bad"])]
        md.append("")
    out = ddir(project) / "loop" / "loop-map.md"
    if args.get("write", True):
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("\n".join(md))
    return {"loops": [{k: L[k] for k in ("doc", "name", "layer", "cycles", "snowball", "bad")} for L in res],
            "doc": str(out) if args.get("write", True) else None}


# ---------------------------------------------------------------- review

def _section(body, name):
    m = re.search(rf"^##\s+[^\n]*{re.escape(name)}[^\n]*\n(.*?)(?=^##\s|\Z)", body, re.S | re.M)
    return m.group(1).strip() if m else None


def _plain(body):
    return re.sub(r"```.*?```", "", body, flags=re.S)


def parse_pillars(vision_body):
    sec = _section(vision_body, "体验支柱") or _section(vision_body, "支柱")
    if sec is None:
        return None, ""
    items = []
    rest = []
    for line in sec.splitlines():
        m = re.match(r"^\s*(?:\d+[.、)]|[-*])\s+(.*)", line)
        if m:
            t = m.group(1).strip()
            b = re.search(r"\*\*(.+?)\*\*", t)
            name = b.group(1) if b else re.split(r"[：:，,。]", t, 1)[0]
            items.append({"name": name.strip(), "text": t, "links": re.findall(r"\[\[([A-Z0-9\-_]+)\]\]", t)})
        else:
            rest.append(line)
    return items, "\n".join(rest)


def _cjk_key(s):
    return re.sub(r"[^\w一-鿿]", "", s)


def _f(out, sev, rule, title, detail, cards, doc=None, fix=""):
    out.append({"severity": sev, "rule": rule, "title": title, "detail": detail, "cards": cards, "doc": doc, "fix": fix})


@tool("design_review", "Review a project's design docs against the knowledge base and write review/DESIGN_REVIEW.md: "
      "pillars exist and each is supported by a system, VISION's 不做什么 vs existing systems, loop layers / failure and "
      "restart / feedback loops (loop_map), measurable acceptance metrics and edge cases per system, onboarding, "
      "accessibility, a prototype hypothesis card, the genre playbook's must-have systems, dark-pattern rules. Each finding "
      "has a severity (严重 fails the QA design gate / 建议 / 提示), the evidence, the knowledge cards behind it and a fix.",
      {"project": PROJ})
def design_review(args):
    from .design import load_all
    project = args.get("project", "ember_crypt")
    root = WORKSHOP / "projects" / project
    docs = [d for d in load_all(project) if str(d["meta"].get("generated", "")).lower() != "true"]
    by_id = {d["meta"].get("id"): d for d in docs}
    by_type = {}
    for d in docs:
        by_type.setdefault(d["meta"].get("type"), []).append(d)
    F = []
    systems = by_type.get("system", [])
    nogo = ""

    # 1. vision and pillars
    vision = by_id.get("VISION") or (by_type.get("vision") or [None])[0]
    pillars = []
    if not vision:
        _f(F, "严重", "vision", "没有 VISION 文稿", "找不到 type: vision 的文稿，体验目标无从谈起", ["T-MDA", "P-PILLARS"],
           fix="design_init 或 genre_playbook write=true 生成 VISION，写一句话和 2–4 条体验支柱")
    else:
        vid = vision["meta"].get("id")
        pillars, rest = parse_pillars(vision["body"])
        sec = _section(vision["body"], "体验支柱") or ""
        if not pillars and sec.lstrip().startswith(("（", "(")):
            _f(F, "建议", "pillars", "体验支柱还没写（还是模板占位）", f"{vid} 的体验支柱是模板里的提示文字；新项目可以先聊，但写原型代码前要定下来",
               ["T-MDA", "P-PILLARS", "L-EXP-01"], vid, "和用户确定 2–4 条体验支柱，每条链到撑起它的系统")
            pillars = []
        elif pillars is None or not pillars:
            _f(F, "严重", "pillars", "没有体验支柱", f"{vid} 里没有“体验支柱”章节或章节里没有列表项", ["T-MDA", "P-PILLARS", "L-EXP-01"], vid,
               "写 2–4 条支柱：玩家的感受 + 一个可观察的例子，并链到撑起它的系统")
            pillars = []
        elif len(pillars) == 1 or len(pillars) > 4:
            _f(F, "建议", "pillars", f"体验支柱有 {len(pillars)} 条", "2–4 条最能起到取舍作用", ["P-PILLARS"], vid)
        rest_links = re.findall(r"\[\[([A-Z0-9\-_]+)\]\]", rest or "")
        for p in pillars:
            key = _cjk_key(p["name"])
            support = [d["meta"]["id"] for d in docs if d is not vision and key and
                       (key in _cjk_key(d["body"]) or key in _cjk_key(" ".join(d["meta"].get("pillars", []) if isinstance(d["meta"].get("pillars"), list) else [str(d["meta"].get("pillars", ""))])))]
            linked = [l for l in p["links"] if l in by_id]
            if not support and not linked and not [l for l in rest_links if l in by_id]:
                _f(F, "严重", "pillar-support", f"支柱「{p['name']}」没有任何系统支撑",
                   "支柱条目没有 [[链接]]，其他文稿也没有提到这条支柱", ["T-MDA", "L-MEC-01", "P-PILLARS"], vid,
                   "找出撑起它的机制写成系统文稿并在支柱后链接；找不到就说明这条支柱目前只是愿望，砍掉或补系统")
            elif not support and not linked:
                _f(F, "建议", "pillar-support", f"支柱「{p['name']}」没有逐条链到系统",
                   f"只能从章节里的总链接 {rest_links} 推断支撑关系", ["P-PILLARS", "L-MEC-01"], vid,
                   "在每条支柱后写 [[系统 ID]]，或在系统文稿 front matter 写 pillars: [支柱名]")
        # 2. non-goals vs systems
        nogo = (_section(vision["body"], "不做什么") or "") + "\n" + "\n".join(
            re.findall(r"不做[*：:\s]*([^\n]+)", _section(vision["body"], "范围") or ""))
        items = []
        for chunk in re.findall(r"不做([^，,。；;、\n]+)", "不做" + nogo.replace("、", "，不做")):
            t = re.sub(r"[（(][^）)]*[）)]", "", chunk)
            t = re.sub(r"^(?:[*：:\s]|不做)+", "", t).strip(" *。")
            if 2 <= len(t) <= 12:
                items.append(t)
        for it in dict.fromkeys(items):
            for d in systems + by_type.get("content", []):
                title = d["meta"].get("title", "")
                if it in title or (len(it) >= 3 and it in (_section(d["body"], "目的") or "")):
                    _f(F, "建议", "non-goal", f"“不做{it}”和 {d['meta']['id']}《{title}》矛盾",
                       f"{vision['meta']['id']} 写着不做{it}，但项目里已经有这篇文稿", ["P-PILLARS", "L-BIZ-01"], vid,
                       "如果后来决定做了，回到 VISION 改“不做什么”和范围；否则把这篇文稿标为 draft 并说明")
                    break
        # target player
        tp = _section(vision["body"], "目标玩家") or ""
        if len(re.sub(r"\s", "", tp)) < 30 or not re.search(r"分钟|小时", tp):
            _f(F, "提示", "target-player", "目标玩家写得太短", "建议写出他们玩过什么、一次玩多久、用什么设备",
               ["T-PLAYER-TYPES", "L-PLY-01"], vid)
        bench = _section(vision["body"], "对标") or ""
        if bench and "取" not in bench:
            _f(F, "提示", "references", "对标游戏没写“取什么”", "只列名字不说取舍，对标就起不到作用", ["L-BIZ-04"], vid)

    # 3. core loop
    loops_docs = [d for d in by_type.get("loop", [])]
    if not loops_docs:
        _f(F, "严重", "core-loop", "没有核心循环文稿", "找不到 type: loop 的文稿", ["T-LOOPS", "T-MDA"],
           fix="写 CORE-LOOP：按秒/分钟/一局/局外分层，每层写目标、行动、反馈、奖励")
    for d in loops_docs:
        txt = _plain(d["body"])
        layers = [w for w, pat in (("操作层", r"秒|一手|一击|操作"), ("遭遇层", r"分钟|房间|一场|一屏|遭遇|几十秒|回合"),
                                    ("一局", r"一局|一关|一章|每一局|整局"), ("局外", r"局外|长线|多局|解锁|重玩|再来"))
                  if re.search(pat, txt)]
        if len(layers) < 2:
            _f(F, "建议", "loop-layers", f"{d['meta']['id']} 只覆盖了 {layers or '无'} 时间层", "循环应至少写两层，并说明下层奖励如何喂给上层",
               ["T-LOOPS", "L-EXP-02"], d["meta"]["id"])
        elif "局外" not in layers:
            _f(F, "提示", "loop-layers", f"{d['meta']['id']} 没写局外/长线层", "没有局外层也可以，但要在文稿里写明玩家为什么会再玩一次（或者为什么不需要）",
               ["T-LOOPS", "P-META"], d["meta"]["id"])
        if not any("失败" in s for s in d["sections"]) and "失败" not in txt:
            _f(F, "建议", "failure", f"{d['meta']['id']} 没写失败与重来", "失败成本决定难度的感受", ["T-DIFFICULTY", "L-MEC-07"], d["meta"]["id"])
    loops = analyse_loops(doc_loops(docs))
    if not loops and loops_docs:
        _f(F, "提示", "loop-block", "没有 ```loop 块", "写出关键量之间的影响后，loop_map 能画循环图并检查正负反馈",
           ["T-FEEDBACK", "P-RESOURCE-FLOW"], loops_docs[0]["meta"]["id"], "在 CORE-LOOP 加 ```loop 块，例：击杀敌人 -> 金币")
    for L in loops:
        for c in L["snowball"]:
            _f(F, "建议", "snowball", f"正反馈回路没有刹车：{' → '.join(c['nodes'])}",
               f"{L['doc']} 的 {L['name']} 循环里，没有任何负反馈回路经过这些节点", ["T-FEEDBACK", "L-MEC-03"], L["doc"],
               "加一个随规模上升的消耗、上限或难度增长，并写成 `X -| Y`")
        if L["bad"]:
            _f(F, "提示", "loop-syntax", f"{L['doc']} 的 loop 块有无法解析的行", "；".join(L["bad"][:3]), ["T-FEEDBACK"], L["doc"])

    # 4. systems
    pnames = [_cjk_key(p["name"]) for p in pillars]
    for d in systems:
        sid = d["meta"].get("id")
        acc = _section(d["body"], "验收") or ""
        if not re.search(r"\d|％|%|全部|所有|每|无一|至少|不超过|不低于|递增|测试|机器人|模拟|扫描|检查|check|compile|区间", acc):
            _f(F, "建议", "metric", f"{sid} 的验收指标不可度量", f"“{acc[:40]}”里没有数字或可计数的标准", ["L-MEC-06", "P-PROTO"], sid,
               "写一个机器人、模拟或试玩能测出的数字")
        edge = _section(d["body"], "边界") or ""
        if len(re.sub(r"\s", "", edge)) < 12:
            _f(F, "建议", "edge", f"{sid} 的边界情况没写", "同时触发、为零、到上限时怎么办", ["L-MEC-05"], sid)
        fm_p = d["meta"].get("pillars")
        if pnames and not fm_p and not any(k and k in _cjk_key(d["body"]) for k in pnames) and "VISION" not in d["links"]:
            _f(F, "提示", "serves-pillar", f"{sid} 没说明服务哪条支柱", "没有提到支柱名，也没有 pillars: 字段", ["L-MEC-01", "T-MDA"], sid,
               "在“目的”里写服务的支柱，或在 front matter 写 pillars: [支柱名]")

    # 5. whole-set mentions
    alltxt = "\n".join(_plain(d["body"]) for d in docs)
    if not re.search(r"教学|新手|引导|教会|第一次", alltxt):
        _f(F, "建议", "onboarding", "没有任何关于新手引导的设计", "前五分钟决定玩家留不留下", ["P-ONBOARD", "T-LEARNING", "L-EXP-06"],
           fix="写一张前五分钟时间表：第几秒教什么，第一次成功在哪里")
    if not re.search(r"无障碍|辅助|震屏|屏幕震动|闪光|色盲|字号", alltxt):
        _f(F, "提示", "accessibility", "没有提到无障碍选项", "至少能关闭震屏和闪光、关键信息不只靠颜色", ["L-UX-05", "T-DIFFICULTY"])
    if not by_type.get("proto"):
        _f(F, "提示", "prototype", "没有原型假设卡", "最危险的假设应该先被一个便宜的原型验证", ["P-PROTO", "L-BIZ-06"],
           fix="写 design/proto/proto-01.md（type: proto：假设、成功标准、原型做法、判定时长）")

    # 6. genre playbook
    gid = K.project_playbook(project)
    if gid:
        pb = K.playbook(gid)
        low = alltxt.lower()
        for s in [s for s in pb["systems"] if s.get("must")]:
            hits = {k for k in s["keywords"] if k.lower() in low}
            if len(hits) < 2 and not any(k in d["meta"].get("title", "") for d in docs for k in s["keywords"]):
                declined = [k for k in s["keywords"] if k in nogo]
                if declined:
                    _f(F, "提示", "genre-system", f"品类必备系统「{s['name']}」已声明不做", f"VISION 的不做清单里有“{'、'.join(declined)}”；手册认为它的作用是：{s['why']}",
                       [gid], fix="上线前再评估一次：不做它时，用什么替代它的作用")
                    continue
                _f(F, "建议", "genre-system", f"品类必备系统「{s['name']}」没有出现", f"{pb['title']}手册（{gid}）把它列为必备：{s['why']}",
                   [gid] + s.get("lenses", []), fix=f"写一篇系统文稿，或在 VISION 的“不做什么”里说明为什么不做（参考：{s.get('rules', '')[:60]}）")

    # 7. ethics
    eth = K.card("E-DARK")
    rules = K.json_block(eth["body"], "rules", []) if eth else []
    for d in docs:
        body = re.sub(r"^##\s*不做什么\s*\n.*?(?=^## |\Z)", "", d["body"], flags=re.S | re.M)
        # sentences that say we will NOT do something ("不做抽卡、体力") must not trigger the rule they rule out
        t = "。".join(x for x in re.split(r"[。；;\n]", _plain(body))
                     if not re.search(r"不做|不会|不加|不用|没有|禁止|拒绝|不含|不设|绝不|never|no ", x)).lower()
        for r in rules:
            trig = [k for k in r["any"] if k.lower() in t]
            if not trig or (r["context"] and not any(k.lower() in t for k in r["context"])):
                continue
            if r["mitigate"] and any(k.lower() in t for k in r["mitigate"]):
                continue
            _f(F, r["severity"], r["id"], r["name"], f"{d['meta'].get('id')} 出现“{'、'.join(trig)}”，没有写缓解措施",
               ["E-DARK", "T-SDT"], d["meta"].get("id"), r["advice"])

    F.sort(key=lambda x: SEV_ORDER[x["severity"]])
    counts = {s: sum(1 for f in F if f["severity"] == s) for s in SEV_ORDER}
    # report
    srcs = {}
    for f in F:
        for c in f["cards"]:
            cc = K.card(c)
            if cc:
                srcs[c] = (cc["title"], "；".join(cc["sources"][:2]))
    md = [f"# 设计审查：{project}", "", f"生成时间 {time.strftime('%Y-%m-%d %H:%M')}，{len(docs)} 篇文稿"
          + (f"，品类手册 {gid}" if gid else "，没有对应的品类手册") + f"。严重 {counts['严重']}、建议 {counts['建议']}、提示 {counts['提示']}。"
          "严重问题会让 QA 的设计审查关不通过。这里只做不需要判断力的结构检查；逐张自查卡的深入评审见技能 gameforge-design-theory。", ""]
    md += ["| 等级 | 问题 | 依据 | 文稿 | 建议 |", "| --- | --- | --- | --- | --- |"]
    md += [f"| {f['severity']} | **{f['title']}**：{f['detail']} | {'、'.join(f['cards'])} | {f['doc'] or '全部'} | {f['fix']} |".replace("\n", " ")
           for f in F]
    if loops:
        md += ["", "## 循环", ""] + [f"- {L['doc']} / {L['name']}：{len(L['cycles'])} 个回路（正反馈 {sum(c['polarity'] == '正反馈' for c in L['cycles'])}，"
                                       f"负反馈 {sum(c['polarity'] == '负反馈' for c in L['cycles'])}）" for L in loops]
    md += ["", "## 引用的知识卡", ""] + [f"- {k} {v[0]}（{v[1]}）" for k, v in sorted(srcs.items())]
    out = root / "review" / "DESIGN_REVIEW.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(md) + "\n")
    write_json(root / "review" / "design_review.json", {"counts": counts, "playbook": gid, "findings": F})
    rep = Report(f"design_review:{project}")
    rep.check("没有严重问题", counts["严重"] == 0, "；".join(f["title"] for f in F if f["severity"] == "严重"))
    tasks = [{"area": "design", "title": f"{f['title']}：{f['fix']}"[:80]} for f in F if f["severity"] != "提示" and f["fix"]]
    return {"counts": counts, "playbook": gid, "findings": F, "report": str(out), "suggested_tasks": tasks,
            "check": rep.dict(), "check_text": rep.text()}
