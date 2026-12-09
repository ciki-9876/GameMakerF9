"""Scope estimate and milestones (roadmap 2.1, pattern card P-SCOPE).

Content needed = min + per_hour × target hours, per item in the genre playbook's ```scope block (knowledge/genres).
What the project already has is counted from its design data tables (optionally filtered), spec files or JSON lists.
Agent effort = missing units × minutes per unit. Milestones (原型 → 垂直切片 → Alpha → Beta → 上线) each take a share of
the content and have exit criteria tied to the gates this toolkit already has (prototype cards, QA, playtest_ingest,
launch checklist). Writes design/scope/scope.md (generated) and review/scope.json.
"""
import json
import math
import re
from pathlib import Path

from .core import WORKSHOP, Report, write_json
from .tools import tool, PROJ

MILESTONES = [
    ("原型", 0.15, ["每张原型假设卡给出“成立/不成立”结论（≥3 张，至少核心假设成立）",
                   "机器人能从头玩到尾（QA 机器人关通过）",
                   "真人试玩 3–5 人一轮，playtest_ingest 报告无“卡关点”类建议或已有对策"]),
    ("垂直切片", 0.30, ["一段完整内容（一局的前三分之一或一关）的美术、音频、手感达到上线水准",
                       "QA 九道关全过", "这段内容的真人“想再玩一局”平均 ≥3.5"]),
    ("Alpha", 0.60, ["必备系统全部可用（genre_playbook 的必备系统在设计审查里无缺口）",
                    "能从头玩到尾，允许占位美术", "design_review 无严重项"]),
    ("Beta", 1.00, ["内容达到目标时长（机器人和真人平均用时都达到）", "不再加系统，只修问题和打磨",
                   "第二轮真人试玩，漏斗无 ≥30% 的单点流失"]),
    ("上线", 1.00, ["gameforge-launch 的发布清单全部通过（授权、隐私、多语言、导出包冒烟）",
                   "商店页素材和文案就绪", "版本号与更新日志"]),
]
OVERHEAD = {"原型": 180, "垂直切片": 240, "Alpha": 180, "Beta": 240, "上线": 180}   # agent minutes beyond content
HUMAN = {"原型": "找 3–5 人试玩一轮（约 1 小时）", "垂直切片": "主观打分美术/手感，拍板风格", "Alpha": "通玩一遍提意见",
         "Beta": "第二轮试玩 5–8 人", "上线": "注册商店账号、定价、点发布（不可撤销的都由你做）"}


def _vision_hours(root):
    v = root / "design" / "vision" / "vision.md"
    if not v.exists():
        return None, ""
    t = v.read_text()
    m = re.search(r"^target_hours:\s*([\d.]+)", t, re.M)
    if m:
        return float(m.group(1)), "VISION front matter target_hours"
    m = re.search(r"(?:总时长|通关|总共|内容时长)[^\n。]{0,12}?([\d.]+)\s*(小时|分钟)", t)
    if m:
        h = float(m.group(1)) / (60 if m.group(2) == "分钟" else 1)
        return h, f"VISION：“{m.group(0)}”"
    return None, ""


def _match(row, cond):
    return all(row.get(k) == v for k, v in cond.items())


def count_have(project, it, tables):
    root = WORKSHOP / "projects" / project
    if it.get("table"):
        rows = tables.get(it["table"])
        if rows is None:
            return 0, f"无 {it['table']} 表"
        if it.get("where"):
            rows = [r for r in rows if _match(r, it["where"])]
        if it.get("not"):
            rows = [r for r in rows if not _match(r, it["not"])]
        return len(rows), f"{it['table']} 表"
    if it.get("glob"):
        return len(list(root.glob(it["glob"]))), it["glob"]
    if it.get("json_len"):
        f = root / it["json_len"]
        if not f.exists():
            return 0, f"无 {it['json_len']}"
        d = json.loads(f.read_text())
        d = d.get("sounds", d) if isinstance(d, dict) else d
        return len(d), it["json_len"]
    return None, "手动盘点"


def proto_cards(project):
    from .design import load_all
    out = []
    for d in load_all(project):
        if d["meta"].get("type") != "proto":
            continue
        m = re.search(r"^##\s*(?:结论|判定结果|结果)\s*\n(.*?)(?=^## |\Z)", d["body"], re.S | re.M)
        verdict = "待测"
        if m and not m.group(1).strip().startswith(("（", "(")):      # "（试玩后填写：成立 / 不成立…）" is the template
            t = m.group(1)
            verdict = "不成立" if re.search(r"不成立|否定|失败", t) else "成立" if re.search(r"成立|通过|验证", t) else "待测"
        out.append({"id": d["meta"].get("id"), "title": d["meta"].get("title"), "verdict": verdict})
    return out


@tool("scope_estimate", "Estimate a project's content scope and milestones from its genre playbook (```scope block: minimum + "
      "per-hour content for each item, minutes of agent work per unit) and the target length (target_hours, else VISION "
      "target_hours / 总时长, else the playbook default). Counts what exists (design data tables, specs), lists what is "
      "missing, agent hours per milestone (原型/垂直切片/Alpha/Beta/上线 with exit criteria) and what needs the user. "
      "Writes design/scope/scope.md and review/scope.json (write=false only returns).",
      {"project": PROJ, "target_hours": {"type": "number"}, "genre": {"type": "string"}, "write": {"type": "boolean", "default": True}})
def scope_estimate(args):
    from .knowledge import playbook, project_playbook, resolve_genre
    from .design import load_all
    project = args["project"]
    root = WORKSHOP / "projects" / project
    if not root.is_dir():
        return {"error": f"no project {project}"}
    gid = resolve_genre(args["genre"]) if args.get("genre") else project_playbook(project)
    if not gid:
        return {"error": "这个项目没有对应的品类手册：传 genre=（如 deckbuilder），或在 VISION front matter 写 playbook:"}
    pb = playbook(gid)
    sc = pb.get("scope") or {}
    if not sc.get("items"):
        return {"error": f"{gid} 手册没有 ```scope 块"}
    hours, why = (float(args["target_hours"]), "参数 target_hours") if args.get("target_hours") else _vision_hours(root)
    if not hours:
        hours, why = float(sc.get("default_hours", 2)), f"手册默认（{sc.get('hours_note', '')}）"
    tables = {}
    for d in load_all(project):
        for t in d["data"]:
            if t["table"] and t["mode"] == "rows":
                tables.setdefault(t["table"], []).extend(r for r in t["rows"] if isinstance(r, dict))
    items = []
    for it in sc["items"]:
        need = math.ceil(it.get("min", 0) + it.get("per_hour", 0) * hours)
        have, src = count_have(project, it, tables)
        items.append({"item": it["item"], "need": need, "have": have, "source": src, "cost_min": it.get("cost", 5),
                      "kind": it.get("kind", ""), "missing": max(0, need - (have or 0))})
    ms = []
    done = {it["item"]: it["have"] or 0 for it in items}        # what exists after the previous milestone
    for name, share, exit_ in MILESTONES:
        rows = []
        for it in items:
            tgt = math.ceil(it["need"] * share)
            gap = max(0, tgt - done[it["item"]])
            done[it["item"]] = max(done[it["item"]], tgt)
            rows.append({"item": it["item"], "target": tgt, "gap": gap, "minutes": gap * it["cost_min"]})
        mins = sum(r["minutes"] for r in rows) + OVERHEAD[name]
        ms.append({"name": name, "share": share, "content": rows, "agent_hours": round(mins / 60, 1),
                   "exit": exit_, "user": HUMAN[name]})
    total = round(sum(it["missing"] * it["cost_min"] for it in items) / 60 + sum(OVERHEAD.values()) / 60, 1)
    protos = proto_cards(project)
    res = {"project": project, "playbook": gid, "target_hours": hours, "target_basis": why, "basis": sc.get("basis", ""),
           "items": items, "milestones": ms, "agent_hours_total": total, "proto_cards": protos}
    rep = Report(f"scope_estimate:{project}")
    rep.check("原型假设卡 ≥3 张", len(protos) >= 3, f"{len(protos)} 张：" + "、".join(f"{p['id']}({p['verdict']})" for p in protos))
    unknown = [it["item"] for it in items if it["have"] is None]
    if args.get("write", True):
        L = ["---", "id: SCOPE", "type: note", "title: 范围估算与里程碑", "status: draft", "generated: true",
             f"links: [VISION{''.join(', ' + p['id'] for p in protos if p['id'])}]", "---", "", "# 范围估算与里程碑", "",
             f"由 scope_estimate 按品类手册 {gid}（{pb['title']}）生成；重跑会覆盖。改目标时长：在 VISION front matter 写 `target_hours:`。", "",
             f"- 目标内容时长：**{hours:g} 小时**（依据：{why}）",
             f"- 估算依据：{sc.get('basis', '')}",
             f"- 剩余 Agent 工作量合计：约 **{total} 小时**（不含等你试玩和拍板的时间）", "",
             "## 内容清单", "", "| 内容 | 需要 | 已有 | 缺 | 每件(分钟) | 类型 | 盘点来源 |", "| --- | --- | --- | --- | --- | --- | --- |"]
        L += [f"| {i['item']} | {i['need']} | {'?' if i['have'] is None else i['have']} | {i['missing']} | {i['cost_min']} | {i['kind']} | {i['source']} |" for i in items]
        if unknown:
            L += ["", f"标“?”的没法自动盘点（{ '、'.join(unknown)}），按 0 计。"]
        L += ["", "## 原型假设卡", ""] + ([f"- [[{p['id']}]] {p['title']}：{p['verdict']}" for p in protos] or ["- 还没有。先写 3 张（type: proto）。"])
        L += ["", "## 里程碑", ""]
        for m in ms:
            L += [f"### {m['name']}（内容约 {int(m['share'] * 100)}%，这一阶段 Agent 约 {m['agent_hours']} 小时）", "",
                  "内容目标：" + "，".join(f"{r['item']} {r['target']}" for r in m["content"]) + "。", "",
                  "退出标准：", ""] + [f"- {e}" for e in m["exit"]] + ["", f"需要你：{m['user']}", ""]
        L += ["## 砍范围的顺序", "", "超出时按 P-SCOPE：先砍不服务任何支柱的内容，再砍服务次要支柱的；不砍必备系统，宁可少内容。"]
        f = root / "design" / "scope" / "scope.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("\n".join(L) + "\n")
        write_json(root / "review" / "scope.json", res)
        res["file"] = str(f)
    res.update(check=rep.dict(), check_text=rep.text())
    return res
