"""Design document management: a Markdown doc set with front matter, IDs and [[links]]; data tables live inside docs
as ```data blocks and are exported to the game (docs are the single source of truth for numbers).

Doc front matter (between --- lines):  id: SYS-COMBAT / type: system / title: 战斗 / status: draft|review|approved /
owner: name / links: [CORE-LOOP, DATA-ENEMIES] / refs: [Hades, Enter the Gungeon]
Data block:   ```data table=enemies key=id
              [{"id": "slime", "hp": 2, ...}]          (JSON list)  or CSV with a header row
              ```
"""
import csv
import datetime
import io
import json
import re
from pathlib import Path

from .core import WORKSHOP, write_json
from .tools import tool, PROJ

REQUIRED = {
    "vision": ["一句话", "目标玩家", "体验支柱", "对标游戏", "范围"],
    "system": ["目的", "玩家体验", "规则", "参数", "与其他系统的关系", "边界情况", "验收指标"],
    "content": ["概述", "清单"],
    "narrative": ["概述"],
    "level": ["概述", "节奏"],
    "balance": ["目标", "公式", "参数"],
    "tech": ["概述"],
    "loop": ["循环", "时长"],
    "proto": ["假设", "成功标准", "原型做法", "判定时长"],
}
TYPES = list(REQUIRED) + ["note"]
NO_EXPORT = {"style_rules"}      # workshop-side tables (style bible) that the game never reads
SCHEMAS = {   # required fields per exported table
    "enemies": ["id", "sprite", "hp", "speed", "ai"],
    "player": ["id", "sprite", "max_hp", "speed"],
    "items": ["id", "name", "kind"],
    "upgrades": ["id", "name", "costs"],
    "strings": ["id", "zh", "en"],
}

TEMPLATES = {
    "vision": ("VISION", "愿景与范围", ["一句话", "目标玩家", "体验支柱", "对标游戏", "范围", "不做什么"]),
    "loop": ("CORE-LOOP", "核心循环", ["循环", "时长", "动机", "失败与重来", "反馈回路"]),
    "system:combat": ("SYS-COMBAT", "战斗系统", REQUIRED["system"]),
    "system:progression": ("SYS-PROGRESSION", "成长与经济", REQUIRED["system"]),
    "content:enemies": ("DATA-ENEMIES", "敌人图鉴", ["概述", "清单", "数据"]),
    "content:player": ("DATA-PLAYER", "主角参数", ["概述", "清单", "数据"]),
    "narrative:world": ("STORY-WORLD", "世界观", ["概述", "历史", "地点", "基调"]),
    "narrative:characters": ("STORY-CHARS", "角色", ["概述", "人物"]),
    "narrative:quests": ("STORY-QUESTS", "任务与对白", ["概述", "主线", "对白文件"]),
    "level:rooms": ("LEVEL-ROOMS", "关卡与房间", ["概述", "节奏", "房间模板"]),
    "balance:curves": ("BAL-CURVES", "数值模型", ["目标", "公式", "参数", "模拟结果"]),
    "tech:arch": ("TECH-ARCH", "技术架构", ["概述", "模块", "数据流"]),
}


def ddir(project):
    return WORKSHOP / "projects" / project / "design"


def parse_doc(path):
    txt = Path(path).read_text()
    meta, body = {}, txt
    m = re.match(r"^---\n(.*?)\n---\n", txt, re.S)
    if m:
        body = txt[m.end():]
        for line in m.group(1).splitlines():
            if ":" not in line:
                continue
            k, v = line.split(":", 1)
            v = v.strip()
            if v.startswith("[") and v.endswith("]"):
                v = [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
            meta[k.strip()] = v
    sections = re.findall(r"^##\s+(.+?)\s*$", body, re.M)
    links = sorted(set(re.findall(r"\[\[([A-Z0-9\-_]+)\]\]", body)) | set(meta.get("links", []) or []))
    data = []
    for dm in re.finditer(r"```data([^\n]*)\n(.*?)```", body, re.S):
        attrs = dict(re.findall(r"(\w+)=([\w\-]+)", dm.group(1)))
        raw = dm.group(2).strip()
        fmt = "json"
        try:
            rows = json.loads(raw)
        except json.JSONDecodeError:
            fmt = "csv"
            rows = []
            for r in csv.DictReader(io.StringIO(raw)):
                rows.append({k.strip(): _num(v.strip()) for k, v in r.items()})
        data.append({"table": attrs.get("table"), "key": attrs.get("key", "id"), "rows": rows, "mode": attrs.get("mode", "rows"),
                     "fmt": fmt})
    todos = len(re.findall(r"TODO|待定|TBD", body))
    words = len(re.sub(r"\s+", "", body))
    return {"path": str(path), "meta": meta, "sections": sections, "links": links, "data": data, "todos": todos,
            "chars": words, "body": body}


def _num(v):
    for f in (int, float):
        try:
            return f(v)
        except ValueError:
            pass
    if v.lower() in ("true", "false"):
        return v.lower() == "true"
    if v.startswith("{") or v.startswith("["):
        try:
            return json.loads(v)
        except json.JSONDecodeError:
            pass
    return v


def _cell(v):
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, bool):
        return "true" if v else "false"
    return "" if v is None else str(v)


def write_table(path, index, rows):
    """Replace the index-th ```data block of a doc with rows, keeping its header line and format (JSON one row per line,
    or CSV with the original column order first). Returns the doc's new text."""
    path = Path(path)
    txt = path.read_text()
    blocks = list(re.finditer(r"(```data[^\n]*\n)(.*?)```", txt, re.S))
    if not 0 <= index < len(blocks):
        raise ValueError("no such data block")
    m = blocks[index]
    raw = m.group(2).strip()
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise ValueError("rows must be a list of objects")
    try:
        json.loads(raw)
        ind = re.match(r"\[\s*\n([ \t]*)", raw)
        ind = ind.group(1) if ind else "  "
        body = "[\n" + ",\n".join(ind + json.dumps(r, ensure_ascii=False) for r in rows) + "\n]\n"
    except json.JSONDecodeError:
        head = next(csv.reader(io.StringIO(raw)), [])
        cols = [c.strip() for c in head]
        for r in rows:
            cols += [k for k in r if k not in cols]
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow([_cell(r.get(c)) for c in cols])
        body = buf.getvalue()
    new = txt[:m.start(2)] + body + txt[m.end(2):]
    path.write_text(new)
    return new


def load_all(project):
    return [parse_doc(p) for p in sorted(ddir(project).rglob("*.md")) if p.name not in ("INDEX.md", "CHANGELOG.md")]


@tool("design_init", "Scaffold a design doc set (vision, core loop, systems, content tables, narrative, levels, balance, "
      "tech) with front matter and required section headings. Existing docs are never overwritten.",
      {"project": PROJ, "genre": {"type": "string", "default": "action-roguelite"}, "owner": {"type": "string", "default": "designer"}})
def design_init(args):
    project = args.get("project", "ember_crypt")
    d = ddir(project)
    made = []
    for key, (did, title, secs) in TEMPLATES.items():
        typ = key.split(":")[0]
        p = d / typ / f"{did.lower()}.md"
        if p.exists():
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        body = "\n\n".join(f"## {s}\n\nTODO" for s in secs)
        p.write_text(f"---\nid: {did}\ntype: {typ}\ntitle: {title}\nstatus: draft\nowner: {args.get('owner', 'designer')}\n"
                     f"links: []\nrefs: []\n---\n\n# {title}\n\n{body}\n")
        made.append(str(p))
    return {"created": made, "design_dir": str(d)}


@tool("design_lint", "Check the design doc set: front matter, unique ids, required sections per doc type, broken [[links]], "
      "data tables parse and match schemas, TODO count, orphan docs. Returns a pass/fail report.", {"project": PROJ})
def design_lint(args):
    from .core import Report
    project = args.get("project", "ember_crypt")
    docs = load_all(project)
    rep = Report(f"design:{project}")
    ids = {}
    for d in docs:
        i = d["meta"].get("id")
        if i:
            ids.setdefault(i, []).append(d["path"])
    rep.check("每篇文稿都有 id/type/title/status", all(all(k in d["meta"] for k in ("id", "type", "title", "status")) for d in docs),
              ", ".join(Path(d["path"]).name for d in docs if not all(k in d["meta"] for k in ("id", "type", "title", "status"))))
    dup = {k: v for k, v in ids.items() if len(v) > 1}
    rep.check("id 唯一", not dup, str(dup))
    missing = []
    for d in docs:
        need = [] if str(d["meta"].get("generated", "")).lower() == "true" else REQUIRED.get(d["meta"].get("type"), [])
        miss = [s for s in need if not any(s in h for h in d["sections"])]
        if miss:
            missing.append(f"{d['meta'].get('id')}: 缺 {miss}")
    rep.check("必备章节齐全", not missing, "; ".join(missing))
    broken = [f"{d['meta'].get('id')} -> {l}" for d in docs for l in d["links"] if l not in ids]
    rep.check("[[链接]]都指向存在的文稿", not broken, "; ".join(broken))
    linked = {l for d in docs for l in d["links"]}
    gen = {d["meta"].get("id") for d in docs if str(d["meta"].get("generated", "")).lower() == "true"}
    orphans = [i for i in ids if i not in linked and not i.startswith("VISION") and i not in gen]
    rep.check("没有孤立文稿（每篇至少被引用一次）", not orphans, ", ".join(orphans))
    bad_tables = []
    for d in docs:
        for t in d["data"]:
            if not t["rows"]:
                bad_tables.append(f"{d['meta'].get('id')}:{t['table']} 为空或无法解析")
                continue
            need = SCHEMAS.get(t["table"], [])
            for r in t["rows"]:
                miss = [k for k in need if k not in r]
                if miss:
                    bad_tables.append(f"{t['table']}.{r.get('id', '?')} 缺 {miss}")
    rep.check("数据表可解析且字段齐全", not bad_tables, "; ".join(bad_tables[:10]))
    todos = sum(d["todos"] for d in docs)
    rep.check("没有残留 TODO/待定", todos == 0, f"{todos} 处")
    st = {}
    for d in docs:
        st[d["meta"].get("status", "?")] = st.get(d["meta"].get("status", "?"), 0) + 1
    rep.check("状态合法（draft/review/approved）", set(st) <= {"draft", "review", "approved"}, str(st))
    return {"docs": len(docs), "status": st, "check": rep.dict(), "check_text": rep.text()}


@tool("design_index", "Regenerate design/INDEX.md: docs by type and status, link graph (mermaid), data tables, open TODOs.",
      {"project": PROJ})
def design_index(args):
    project = args.get("project", "ember_crypt")
    docs = load_all(project)
    lines = ["# 设计文稿索引", "", f"自动生成于 {datetime.date.today()}，共 {len(docs)} 篇。", "",
             "| ID | 标题 | 类型 | 状态 | 负责人 | 字数 | TODO |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for d in sorted(docs, key=lambda d: (d["meta"].get("type", ""), d["meta"].get("id", ""))):
        m = d["meta"]
        rel = Path(d["path"]).relative_to(ddir(project))
        lines.append(f"| [{m.get('id')}]({rel}) | {m.get('title')} | {m.get('type')} | {m.get('status')} | {m.get('owner', '')} | {d['chars']} | {d['todos']} |")
    lines += ["", "## 引用关系", "", "```mermaid", "graph LR"]
    for d in docs:
        for l in d["links"]:
            lines.append(f"  {d['meta'].get('id', '?').replace('-', '_')} --> {l.replace('-', '_')}")
    lines += ["```", "", "## 数据表（导出到游戏）", "", "| 表 | 来源文稿 | 行数 |", "| --- | --- | --- |"]
    for d in docs:
        for t in d["data"]:
            lines.append(f"| {t['table']} | {d['meta'].get('id')} | {len(t['rows'])} |")
    p = ddir(project) / "INDEX.md"
    p.write_text("\n".join(lines) + "\n")
    return {"index": str(p)}


@tool("design_export", "Export every ```data table in the design docs to the game's data folder (godot/data/<table>.json). "
      "Docs are the source of truth for numbers.", {"project": PROJ})
def design_export(args):
    project = args.get("project", "ember_crypt")
    out = WORKSHOP / "projects" / project / "godot" / "data"
    written = {}
    for d in load_all(project):
        for t in d["data"]:
            if not t["table"] or t["table"] in NO_EXPORT:
                continue
            if t["mode"] == "raw":
                data = t["rows"]
            else:
                prev = written.get(t["table"], {"rows": []})
                data = {"rows": prev["rows"] + t["rows"], "source": d["meta"].get("id")}
            written[t["table"]] = data
    for name, data in written.items():
        write_json(out / f"{name}.json", data)
    return {"tables": {k: (len(v["rows"]) if isinstance(v, dict) and "rows" in v else "raw") for k, v in written.items()},
            "out": str(out)}


@tool("design_changelog", "Snapshot the doc set and append what changed since the last snapshot (docs added/removed, status "
      "changes, sections, data rows) to design/CHANGELOG.md.", {"project": PROJ, "note": {"type": "string", "default": ""}})
def design_changelog(args):
    project = args.get("project", "ember_crypt")
    d = ddir(project)
    snap_dir = d / ".snapshots"
    snap_dir.mkdir(exist_ok=True)
    cur = {x["meta"].get("id"): {"status": x["meta"].get("status"), "sections": x["sections"], "chars": x["chars"],
                                  "data": {t["table"]: t["rows"] for t in x["data"]}} for x in load_all(project)}
    snaps = sorted(snap_dir.glob("*.json"))
    prev = json.loads(snaps[-1].read_text()) if snaps else {}
    changes = []
    for i in cur:
        if i not in prev:
            changes.append(f"新增 {i}")
            continue
        a, b = prev[i], cur[i]
        if a["status"] != b["status"]:
            changes.append(f"{i} 状态 {a['status']} → {b['status']}")
        if a["sections"] != b["sections"]:
            changes.append(f"{i} 章节变化")
        if abs(a["chars"] - b["chars"]) > 20:
            changes.append(f"{i} 字数 {a['chars']} → {b['chars']}")
        for t, rows in b["data"].items():
            if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):   # raw tables (e.g. rooms)
                if a["data"].get(t) != rows:
                    changes.append(f"{t} 内容变化")
                continue
            prev_rows = a["data"].get(t, [])
            old = {str(r.get("id")): r for r in prev_rows if isinstance(r, dict)} if isinstance(prev_rows, list) else {}
            for r in rows:
                o = old.get(str(r.get("id")))
                if o is None:
                    changes.append(f"{t}.{r.get('id')} 新增")
                elif o != r:
                    diff = [f"{k} {o.get(k)}→{r.get(k)}" for k in r if o.get(k) != r.get(k)]
                    changes.append(f"{t}.{r.get('id')}: " + ", ".join(diff))
    for i in prev:
        if i not in cur:
            changes.append(f"删除 {i}")
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    (snap_dir / f"{datetime.datetime.now().strftime('%Y%m%d-%H%M%S')}.json").write_text(json.dumps(cur, ensure_ascii=False))
    cl = d / "CHANGELOG.md"
    head = cl.read_text() if cl.exists() else "# 设计变更记录\n"
    entry = f"\n## {stamp} {args.get('note', '')}\n\n" + ("\n".join(f"- {c}" for c in changes) if changes else "- 无变化") + "\n"
    cl.write_text(head + entry)
    return {"changes": changes, "changelog": str(cl)}
