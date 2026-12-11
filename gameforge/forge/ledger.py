"""Decision ledger: the questions that wait for the user. Each project keeps them in one design doc,
design/plan/plan-decisions.md, as the `decisions` data table (so the studio can show, edit, lint and roll it back like the
task board). Ids are D1, D2 … and are never reused: the doc's front matter keeps `next_id`.

A decision is opened by the craftsman (decision_open) when something is the user's call; it is closed when the user
answers — from the studio's "待你决定" cards (the server closes it as soon as the answer is sent: "【答复 D3】…"), or by
the craftsman (decision_close). waiting_env means the answer is known but it waits on something outside (an account, a
playtest). Open decisions go into the craftsman's instructions every turn, so a new chat knows what is waiting."""
import datetime
import json
import re

from .core import WORKSHOP
from .tools import tool, PROJ

REL = "design/plan/plan-decisions.md"
STATUS = {"open": "待答复", "waiting_env": "等外部条件", "closed": "已关闭"}
PENDING = ("open", "waiting_env")
PROMPT_ROWS = 15
TEMPLATE = """---
id: PLAN-DECISIONS
type: note
title: 决策台账
status: draft
owner: 你和工匠
links: [PLAN-TASKS]
next_id: 1
---

# 决策台账

需要你拍板的事都记在这里，编号 D1、D2… 不复用。面板对话区上方的「待你决定」读的就是这张表。
状态：open（待答复）、waiting_env（答复了，等外部条件）、closed（已关闭）。
可以撤回的事，工匠会按建议先做并标明；不可逆的事会等你答复。

## 数据

```data table=decisions key=id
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
        if d["table"] == "decisions":
            return [r for r in d["rows"] if isinstance(r, dict)]
    return []


def _num(i):
    m = re.fullmatch(r"D(\d+)", str(i).strip(), re.I)
    return int(m.group(1)) if m else 0


def _save(project, items, next_id=None):
    from .design import write_table
    f = doc(project)
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(TEMPLATE, encoding="utf-8")
    txt = f.read_text(encoding="utf-8")
    idx = [m.group(1) for m in re.finditer(r"```data([^\n]*)\n", txt)]
    pos = next((i for i, a in enumerate(idx) if "table=decisions" in a), None)
    if pos is None:                                  # the user removed the table: put it back at the end
        f.write_text(txt.rstrip() + "\n\n```data table=decisions key=id\n[\n]\n```\n", encoding="utf-8")
        pos = len(idx)
    write_table(f, pos, items)
    if next_id is not None:
        txt = f.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n", txt, re.S)
        if m:
            head = m.group(1)
            head = re.sub(r"(?m)^next_id:.*$", f"next_id: {next_id}", head) if re.search(r"(?m)^next_id:", head) \
                else head + f"\nnext_id: {next_id}"
            f.write_text(f"---\n{head}\n---\n" + txt[m.end():], encoding="utf-8")


def _next(project, items):
    n = 0
    f = doc(project)
    if f.exists():
        m = re.search(r"(?m)^next_id:\s*(\d+)", f.read_text(encoding="utf-8")[:600])
        n = int(m.group(1)) if m else 0
    return max([n] + [_num(r.get("id")) + 1 for r in items] + [1])


def open_(project, title, context="", options=None, recommend="", source="", module=""):
    title = " ".join(str(title).split())
    if not title:
        raise ValueError("a decision needs a title (the question for the user)")
    items = rows(project)
    same = next((r for r in items if r.get("title") == title and r.get("status") in PENDING), None)
    if same:
        return {"opened": False, "reason": "already open", "decision": same}
    if isinstance(options, str):
        options = [o.strip() for o in re.split(r"[\n;；|]", options) if o.strip()]
    n = _next(project, items)
    row = {"id": f"D{n}", "title": title[:120], "context": " ".join(str(context or "").split())[:600],
           "options": [str(o)[:120] for o in (options or [])][:6], "recommend": " ".join(str(recommend or "").split())[:300],
           "source": str(source or "")[:120], "module": str(module or ""), "status": "open", "answer": "",
           "opened_on": datetime.date.today().isoformat(), "closed_on": ""}
    items.append(row)
    _save(project, items, next_id=n + 1)
    return {"opened": True, "decision": row, "pending": sum(r.get("status") in PENDING for r in items), "doc": REL}


def close(project, did, answer="", status="closed"):
    if status not in STATUS or status == "open":
        raise ValueError("status must be closed or waiting_env")
    items = rows(project)
    did = str(did).strip().upper()
    row = next((r for r in items if str(r.get("id", "")).upper() == did), None)
    if not row:
        raise ValueError(f"no decision {did}; open ones: {[r['id'] for r in items if r.get('status') in PENDING]}")
    row["status"] = status
    if answer:
        row["answer"] = " ".join(str(answer).split())[:600]
    row["closed_on"] = datetime.date.today().isoformat() if status == "closed" else ""
    _save(project, items)
    return {"closed": status == "closed", "decision": row, "pending": sum(r.get("status") in PENDING for r in items)}


def list_(project, status="pending"):
    items = rows(project)
    if status == "pending":
        items = [r for r in items if r.get("status") in PENDING]
    elif status in STATUS:
        items = [r for r in items if r.get("status") == status]
    return items


def for_prompt(project):
    """The open decisions as they go into the craftsman's instructions (at most PROMPT_ROWS lines)."""
    try:
        items = list_(project)
    except ValueError:
        return ""
    if not items:
        return ""
    lines = []
    for r in items[:PROMPT_ROWS]:
        tag = "等外部条件" if r.get("status") == "waiting_env" else "待答复"
        rec = f" · 建议：{r['recommend']}" if r.get("recommend") else ""
        ans = f" · 已答：{r['answer']}" if r.get("status") == "waiting_env" and r.get("answer") else ""
        lines.append(f"- {r['id']}【{tag}】{r.get('title', '')}{rec}{ans}")
    if len(items) > PROMPT_ROWS:
        lines.append(f"- ……还有 {len(items) - PROMPT_ROWS} 条，用 decision_list 看全部")
    return "\n".join(lines)


REPLY = re.compile(r"【答复\s*(D\d+)\s*】", re.I)


def replies(text):
    """[(id, answer)] for every 【答复 Dxx】 in a message; the answer is the text up to the next marker."""
    marks = list(REPLY.finditer(str(text)))
    out = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        out.append((m.group(1).upper(), text[m.end():end].strip()))
    return out


def apply_replies(project, text):
    """Close every decision the message answers (the studio's 待你决定 cards). Returns the ids closed."""
    done = []
    for did, ans in replies(text):
        try:
            close(project, did, ans or "（用户答复见对话）")
            done.append(did)
        except ValueError:
            pass
    return done


@tool("decision_open", "Open a decision in the project's ledger (design/plan/plan-decisions.md) when something is the "
      "user's call: a design fork, scope, anything irreversible or costly. Give the question as title, short context, 2–4 "
      "options and your recommendation. It shows as a 待你决定 card and stays in every chat's instructions until answered. "
      "If the step can be undone, carry on with your recommendation and say so; if not, wait for the answer.",
      {"project": PROJ, "title": {"type": "string", "description": "the question, one line"},
       "context": {"type": "string", "description": "why it matters, what you know"},
       "options": {"type": "array", "items": {"type": "string"}},
       "recommend": {"type": "string", "description": "your recommendation and why, one line"},
       "source": {"type": "string", "description": "where it came from, e.g. a doc id or 对话"},
       "module": {"type": "string", "description": "module id if it belongs to one"}}, ["title"])
def t_open(args):
    return open_(args.get("project", ""), args["title"], args.get("context", ""), args.get("options"),
                 args.get("recommend", ""), args.get("source", ""), args.get("module", ""))


@tool("decision_close", "Close a decision with the user's answer (status closed), or mark it waiting_env when the answer "
      "is known but it waits on something outside (an account, a playtest). Answers sent from the studio cards "
      "(【答复 Dxx】) are closed by the server already. If the answer is a lasting rule, also memory_note it as a decision.",
      {"project": PROJ, "id": {"type": "string", "description": "e.g. D3"}, "answer": {"type": "string"},
       "status": {"type": "string", "enum": ["closed", "waiting_env"], "default": "closed"}}, ["id"])
def t_close(args):
    return close(args.get("project", ""), args["id"], args.get("answer", ""), args.get("status", "closed"))


@tool("decision_list", "List the project's decisions: pending (open + waiting_env, default), open, waiting_env, closed or all.",
      {"project": PROJ, "status": {"type": "string", "enum": ["pending", "open", "waiting_env", "closed", "all"],
                                   "default": "pending"}})
def t_list(args):
    items = list_(args.get("project", ""), args.get("status", "pending"))
    return {"decisions": items, "count": len(items), "doc": REL}
