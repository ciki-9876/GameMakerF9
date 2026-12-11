"""Project invariants (项目不变量): facts about the game that were established once (by an experiment, a test, a
simulation or the user) and must not silently break later. Each project keeps them in design/plan/plan-invariants.md as
the `invariants` data table: id (INV-1, INV-2 … never reused), statement (the fact, in words), check, tier, source
(where it came from: an experiment, a decision Dxx), status (active / paused), last_ok (date it last passed), last
(the last result in a few words).

check:
  exp:EXP-01        the experiment's targets all pass (forge/experiment.py)
  test:<filter>     the web project's tests whose file name contains <filter> all pass (bots included)
  sim:<name>        the numbers simulation <name> (```sim block) hits its targets
  manual            checked by a person; listed with its last date, never run automatically

tier:
  commit   cheap and important: runs inside QA, under the 测试与试玩 gate (a failure fails the gate)
  slow     runs only when asked: invariant_check tier=slow|all (the studio's button, or the craftsman before a release)
  manual   never runs; the table records when someone last confirmed it

A project without the table shows nothing in QA, so template projects are unchanged.
"""
import datetime
import re
from pathlib import Path

from .core import WORKSHOP, Report
from .tools import tool, PROJ

REL = "design/plan/plan-invariants.md"
TIERS = ("commit", "slow", "manual")
TEMPLATE = """---
id: PLAN-INVARIANTS
type: note
title: 项目不变量
status: draft
owner: 你和工匠
links: []
generated: true
next_id: 1
---

# 项目不变量

由 invariant_add / invariant_check 维护（可以手改表格里的 statement、tier、status）。已经被实验、测试或你确认过、以后不能悄悄改坏的事实。编号 INV-1、INV-2… 不复用。
check：`exp:实验名`（实验目标全部命中）、`test:文件名片段`（这些测试全过）、`sim:模拟名`（数值模拟命中目标）、`manual`（人工确认）。
tier：commit（每次验收都跑，在「测试与试玩」关里）、slow（要跑时才跑）、manual（不自动跑，只记上次确认的日期）。
status：active（生效）、paused（暂停，比如设计改了还没重新确认）。

## 数据

```data table=invariants key=id
[
]
```
"""


def doc(project):
    root = WORKSHOP / "projects" / project
    if not root.is_dir():
        raise ValueError(f"no project {project}")
    return root / REL


def rows(project):
    f = doc(project)
    if not f.exists():
        return []
    from .design import parse_doc
    for d in parse_doc(f)["data"]:
        if d["table"] == "invariants":
            return [r for r in d["rows"] if isinstance(r, dict)]
    return []


def _num(i):
    m = re.fullmatch(r"INV-?(\d+)", str(i).strip(), re.I)
    return int(m.group(1)) if m else 0


def _save(project, items, next_id=None):
    from .design import write_table
    f = doc(project)
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(TEMPLATE, encoding="utf-8")
    txt = f.read_text(encoding="utf-8")
    idx = [m.group(1) for m in re.finditer(r"```data([^\n]*)\n", txt)]
    pos = next((i for i, a in enumerate(idx) if "table=invariants" in a), None)
    if pos is None:
        f.write_text(txt.rstrip() + "\n\n```data table=invariants key=id\n[\n]\n```\n", encoding="utf-8")
        pos = len(idx)
    write_table(f, pos, items)
    txt = f.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", txt, re.S)
    if m:
        head = m.group(1)
        if next_id is not None:
            head = re.sub(r"(?m)^next_id:.*$", f"next_id: {next_id}", head) if re.search(r"(?m)^next_id:", head) \
                else head + f"\nnext_id: {next_id}"
        links = _links(project, items)        # the docs the checks come from, so the table is linked into the doc set
        head = re.sub(r"(?m)^links:.*$", f"links: [{', '.join(links)}]", head) if re.search(r"(?m)^links:", head) \
            else head + f"\nlinks: [{', '.join(links)}]"
        f.write_text(f"---\n{head}\n---\n" + txt[m.end():], encoding="utf-8")


def _links(project, items):
    out = []
    root = WORKSHOP / "projects" / project / "design"
    if (root / "plan" / "plan-tasks.md").exists():
        out.append("PLAN-TASKS")
    exps = {str(r.get("check", ""))[4:] for r in items if str(r.get("check", "")).startswith("exp:")}
    if exps:
        from .experiment import specs
        out += [s["doc"] for s in specs(project) if s["name"] in exps and s.get("doc")]
    return list(dict.fromkeys(out))


def _next(project, items):
    n = 0
    f = doc(project)
    if f.exists():
        m = re.search(r"(?m)^next_id:\s*(\d+)", f.read_text(encoding="utf-8")[:600])
        n = int(m.group(1)) if m else 0
    return max([n] + [_num(r.get("id")) + 1 for r in items] + [1])


def check_problem(project, check):
    """None when the check can run, else what is wrong with it."""
    check = str(check or "").strip()
    if check == "manual":
        return None
    kind, _, arg = check.partition(":")
    if kind == "exp":
        from .experiment import specs, validate
        s = next((x for x in specs(project) if x["name"] == arg), None)
        if not s:
            return f"没有实验 {arg}（先在文稿里写 ```sim name={arg} kind=game 块）"
        errs = validate(s)
        return "；".join(errs) if errs else None
    if kind == "sim":
        from .numbers import scan
        return None if any(x["name"] == arg for x in scan(project)["sims"]) else f"没有数值模拟 {arg}"
    if kind == "test":
        return None if arg else "test: 后面写测试文件名片段，如 test:duel"
    return f"check 不认识：{check}（exp:实验名 / test:片段 / sim:模拟名 / manual）"


def add(project, statement, check, tier="commit", source="", iid=None, status="active"):
    statement = " ".join(str(statement or "").split())
    if not statement:
        raise ValueError("an invariant needs a statement (the fact that must stay true)")
    if tier not in TIERS:
        raise ValueError(f"tier must be one of {TIERS}")
    if check == "manual" or tier == "manual":
        check, tier = "manual", "manual"
    p = check_problem(project, check)
    if p:
        raise ValueError(p)
    items = rows(project)
    if iid:
        row = next((r for r in items if str(r.get("id", "")).upper() == str(iid).upper()), None)
        if not row:
            raise ValueError(f"no invariant {iid}")
        row.update(statement=statement[:200], check=check, tier=tier, status=status, **({"source": source} if source else {}))
        _save(project, items)
        return {"updated": True, "invariant": row, "doc": REL}
    same = next((r for r in items if r.get("check") == check and r.get("statement") == statement), None)
    if same:
        return {"added": False, "reason": "already registered", "invariant": same}
    n = _next(project, items)
    row = {"id": f"INV-{n}", "statement": statement[:200], "check": check, "tier": tier, "source": str(source or "")[:120],
           "status": status, "last_ok": "", "last": ""}
    items.append(row)
    _save(project, items, next_id=n + 1)
    return {"added": True, "invariant": row, "doc": REL, "count": len(items)}


def _run_one(project, row, rebuild):
    from .tools import TOOLS
    kind, _, arg = str(row.get("check", "")).partition(":")
    if kind == "exp":
        from .experiment import run as exp_run, prune
        r = exp_run(project, arg, rebuild=rebuild, note=f"不变量 {row['id']}")
        prune(project, arg)
        if r["status"] != "done":
            return False, f"实验 {arg} 没跑完（{r['done']}/{r['total']}）", r["dir"]
        S = r["summary"]
        bad = [t for t in S["targets"] if not t["ok"]]
        txt = "；".join(f"{t['target']} = {t['value']} [{t['lo']}, {t['hi']}]，要求 {t['band']}" for t in (bad or S["targets"]))
        if S["errors"]:
            txt = f"{S['errors']} 局报错；" + txt
        rep = Path(r["dir"]) / "REPORT.md"
        return S["passed"], txt, str(rep.relative_to(WORKSHOP / "projects" / project))
    if kind == "test":
        r = TOOLS["web_test"]["handler"]({"project": project, "filter": arg})
        res = r["results"]
        unit, bots = res.get("unit", []), res.get("bots", [])
        if not unit and not bots:
            return False, f"没有名字含 {arg} 的测试", ""
        bad = [u["name"] for u in unit if not u["ok"]] + [b["name"] for b in bots if not b.get("ok")]
        return not bad, (f"没通过：{'、'.join(bad[:5])}" if bad else f"{len(unit)} 个测试、{len(bots)} 个机器人全过"), ""
    if kind == "sim":
        r = TOOLS["numbers_sim"]["handler"]({"project": project, "names": [arg]})
        s = (r.get("sims") or [{}])[0]
        return bool(s.get("passed")), s.get("summary", ""), "design/balance/bal-numbers.md"
    return True, "人工确认项，不自动跑", ""


def check(project, tier="commit", ids=None, rebuild=True, record=True):
    """Run the active invariants of a tier ('commit', 'slow', 'all'; manual ones are only listed)."""
    items = rows(project)
    want = {str(i).upper() for i in (ids or [])}
    results, changed = [], False
    today = datetime.date.today().isoformat()
    for row in items:
        if want and str(row.get("id", "")).upper() not in want:
            continue
        if row.get("status", "active") != "active":
            continue
        t = row.get("tier", "commit")
        if t == "manual":
            results.append({"id": row["id"], "statement": row.get("statement", ""), "tier": t, "ok": None,
                            "detail": f"人工确认（上次 {row.get('last_ok') or '未确认'}）", "evidence": ""})
            continue
        if not want and tier != "all" and t != tier:
            continue
        try:
            ok, detail, ev = _run_one(project, row, rebuild)
            rebuild = False        # one rebuild per check is enough
        except Exception as e:
            ok, detail, ev = False, f"跑不起来：{type(e).__name__}: {e}"[:300], ""
        results.append({"id": row["id"], "statement": row.get("statement", ""), "tier": t, "ok": ok, "detail": detail[:300],
                        "evidence": ev})
        last = ("通过" if ok else "失败：" + detail)[:160]
        if record and (row.get("last") != last or (ok and row.get("last_ok") != today)):
            row["last"] = last
            if ok:
                row["last_ok"] = today
            changed = True
    if changed:
        _save(project, items)
    ran = [r for r in results if r["ok"] is not None]
    return {"passed": all(r["ok"] for r in ran), "results": results, "ran": len(ran),
            "failed": [r["id"] for r in ran if not r["ok"]], "doc": REL if items else None}


@tool("invariant_add", "Register a project invariant: a fact established by an experiment, a test, a numbers simulation "
      "or the user that must not silently break (design/plan/plan-invariants.md, ids INV-1, INV-2…). check: exp:EXP-01 | "
      "test:<test file name part> | sim:<numbers sim name> | manual. tier: commit (runs in every QA under 测试与试玩; keep "
      "it fast), slow (only when asked: invariant_check tier=slow), manual. Pass id to edit one (e.g. status=paused when "
      "the design changed on purpose and the user agreed). See skill gameforge-experiment.",
      {"project": PROJ, "statement": {"type": "string", "description": "the fact, one sentence in Chinese"},
       "check": {"type": "string"}, "tier": {"type": "string", "enum": list(TIERS), "default": "commit"},
       "source": {"type": "string", "description": "where it came from: EXP-01 report, D3, the user"},
       "id": {"type": "string", "description": "edit this invariant instead of adding one"},
       "status": {"type": "string", "enum": ["active", "paused"], "default": "active"},
       "run": {"type": "boolean", "default": True, "description": "run it once now"}}, ["statement", "check"])
def t_add(args):
    project = args.get("project", "")
    r = add(project, args["statement"], args["check"], args.get("tier", "commit"), args.get("source", ""), args.get("id"),
            args.get("status", "active"))
    if args.get("run", True) and r.get("invariant", {}).get("tier") != "manual" and r["invariant"].get("status", "active") == "active":
        c = check(project, ids=[r["invariant"]["id"]])
        r["first_run"] = c["results"][0] if c["results"] else None
    return r


@tool("invariant_check", "Run the project's invariants: tier=commit (what QA runs), slow, or all; or ids=[INV-2]. Each "
      "result says pass/fail, why, and where the evidence is (experiment REPORT.md). Records last_ok / last in the table.",
      {"project": PROJ, "tier": {"type": "string", "enum": ["commit", "slow", "all"], "default": "all"},
       "ids": {"type": "array", "items": {"type": "string"}}})
def t_check(args):
    project = args.get("project", "")
    r = check(project, args.get("tier", "all"), args.get("ids"))
    rep = Report(f"invariants:{project}")
    for x in r["results"]:
        if x["ok"] is not None:
            rep.check(f"{x['id']} {x['statement']}", x["ok"], x["detail"] + (f"（{x['evidence']}）" if x["evidence"] else ""))
    return {**r, "check": rep.dict(), "check_text": rep.text()}


def qa_items(project):
    """For the QA 测试与试玩 gate: (ok, short text, items) of the commit-tier invariants, or None without any."""
    if not rows(project):
        return None
    r = check(project, "commit", rebuild=False)
    ran = [x for x in r["results"] if x["ok"] is not None]
    if not ran:
        return None
    items = [{"check": f"不变量 {x['id']} {x['statement']}", "ok": bool(x["ok"]),
              "detail": (x["detail"] + (f"（证据 {x['evidence']}）" if x["evidence"] else ""))[:200]} for x in ran]
    ok_n = sum(1 for x in ran if x["ok"])
    text = f"不变量 {ok_n}/{len(ran)}" + ("" if r["passed"] else "，没守住：" + "；".join(
        f"{x['id']} {x['statement']}（{x['detail'][:80]}）" for x in ran if not x["ok"]))
    return r["passed"], text, items
