"""Working together over weeks: what the server writes down on its own so nothing depends on the model remembering.

- requests.md: every message the user sent, word for word, appended by the server (in git, left out of snapshots so a
  rollback never loses it; never put into the prompt).
- handoff.md: where the last turn that changed something stopped — files changed, tasks in progress, open decisions,
  the user's last ask, whether it failed or was stopped — plus the craftsman's own note (handoff_note: next step,
  untested, still running). A new conversation (or one whose backend session was reset) reads it on its first turn.
- The task board (design/plan/plan-tasks.md, table `tasks`) gets optional columns accept / evidence / untested /
  decision; task_done fills them and appends an implementation note to the doc the task built.
"""
import datetime
import json
import re
from pathlib import Path

from .core import WORKSHOP
from .tools import tool, PROJ

TASKS = "design/plan/plan-tasks.md"
NOTE_HEAD = "## 工匠补充"


def root(project):
    r = WORKSHOP / "projects" / project
    if not r.is_dir():
        raise ValueError(f"no project {project}")
    return r


def _now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


# ---------------------------------------------------------------- requests.md

REQ_HEAD = ("# 需求原文\n\n用户在面板里说过的每一句原话，按时间追加。服务端自动写，回滚快照不影响这份档案；"
            "工匠需要核对原话时来这里查。\n")


def request_log(project, text, conv="", module="", source=""):
    text = str(text).strip()
    if not text:
        return None
    f = root(project) / "requests.md"
    head = " · ".join(x for x in (_now(), f"会话「{conv}」" if conv else "", f"模块 {module}" if module else "", source) if x)
    body = "\n".join("> " + l if l.strip() else ">" for l in text.splitlines())
    new = not f.exists() or f.stat().st_size == 0
    with f.open("a", encoding="utf-8") as fh:
        if new:
            fh.write(REQ_HEAD)
        fh.write(f"\n### {head}\n\n{body}\n")
    return str(f)


# ---------------------------------------------------------------- tasks

def _task_doc(project):
    return root(project) / TASKS


def tasks(project):
    f = _task_doc(project)
    if not f.exists():
        return []
    from .design import parse_doc
    for d in parse_doc(f)["data"]:
        if d["table"] == "tasks":
            return [r for r in d["rows"] if isinstance(r, dict)]
    return []


def _save_tasks(project, items):
    from .design import write_table
    f = _task_doc(project)
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("---\nid: PLAN-TASKS\ntype: note\ntitle: 任务看板\nstatus: draft\nowner: 你和工匠\nlinks: []\n---\n\n# 任务看板\n\n"
                     "状态：todo（待做）、doing（在做）、done（完成）。\n\n## 数据\n\n```data table=tasks key=id\n[\n]\n```\n",
                     encoding="utf-8")
    txt = f.read_text(encoding="utf-8")
    heads = [m.group(1) for m in re.finditer(r"```data([^\n]*)\n", txt)]
    pos = next((i for i, a in enumerate(heads) if "table=tasks" in a), None)
    if pos is None:
        raise ValueError("plan-tasks.md has no tasks table")
    write_table(f, pos, items)


def doing(project):
    return [t for t in tasks(project) if t.get("status") == "doing"]


def tasks_add(project, new, area="playtest"):
    """Append tasks (dicts with title, optional area/accept) as todo, skipping titles already on the board."""
    items = tasks(project)
    have = {t.get("title") for t in items}
    n = max([0] + [int(m.group(1)) for t in items for m in [re.fullmatch(r"T(\d+)", str(t.get("id", "")))] if m])
    added = []
    for t in new:
        title = str(t.get("title", "")).strip()
        if not title or title in have:
            continue
        n += 1
        row = {"id": f"T{n}", "area": t.get("area") or area, "title": title[:120], "status": "todo"}
        if t.get("accept"):
            row["accept"] = str(t["accept"])[:200]
        items.append(row)
        have.add(title)
        added.append(row)
    if added:
        _save_tasks(project, items)
    return added


def task_done(project, tid, evidence, untested="", doc="", decision="", status="done"):
    items = tasks(project)
    t = next((x for x in items if str(x.get("id", "")).upper() == str(tid).upper()), None)
    if not t:
        raise ValueError(f"no task {tid} on the board")
    evidence = " ".join(str(evidence).split())
    if not evidence:
        raise ValueError("say what shows it works (test, QA gate, numbers, screenshot)")
    t["status"] = status
    t["evidence"] = evidence[:300]
    t["untested"] = " ".join(str(untested or "").split())[:300] or "无"
    if decision:
        t["decision"] = str(decision)[:40]
    _save_tasks(project, items)
    note_to = None
    if doc:
        from .design import load_all
        for d in load_all(project):
            if d["meta"].get("id") == doc or d["path"].endswith("/" + doc):
                f = Path(d["path"])
                txt = f.read_text(encoding="utf-8").rstrip() + "\n"
                if not re.search(r"(?m)^##\s+实施记录\s*$", txt):
                    txt += "\n## 实施记录\n"
                txt += f"\n- [{datetime.date.today().isoformat()}] {t['id']} {t.get('title', '')}：{t['evidence']}；未测：{t['untested']}\n"
                f.write_text(txt, encoding="utf-8")
                note_to = d["meta"].get("id") or f
                break
        else:
            raise ValueError(f"no design doc {doc}")
    return {"task": t, "implementation_note": note_to}


# ---------------------------------------------------------------- handoff.md

def handoff_path(project):
    return root(project) / "handoff.md"


def _split_note(text):
    """(skeleton, note section or '') from handoff.md."""
    i = text.find("\n" + NOTE_HEAD)
    return (text, "") if i < 0 else (text[:i], text[i + 1:])


def handoff_write(project, *, conv="", ask="", files=(), result="完成", decisions="", since=None):
    """The server's skeleton, rewritten after every turn that changed something. The craftsman's note is kept: as is if
    it was written during this turn (after `since`), else marked as older."""
    f = handoff_path(project)
    old_note = _split_note(f.read_text(encoding="utf-8"))[1] if f.exists() else ""
    if old_note:
        m = re.search(r"写于 (\d{4}-\d{2}-\d{2} \d{2}:\d{2})", old_note)
        fresh = bool(m and since and m.group(1) >= since)
        if not fresh and "（上一次" not in old_note.splitlines()[0]:
            old_note = old_note.replace(NOTE_HEAD, NOTE_HEAD + "（上一次写的，可能已过时）", 1)
    files = list(files)
    ds = doing(project)
    lines = ["# 交接", "", f"_最后更新：{_now()}{' · 会话「' + conv + '」' if conv else ''} · 服务端自动生成，工匠的补充在最后_", "",
             "## 上一轮", "", f"- 用户需求：{' '.join(ask.split())[:300] or '（无）'}", f"- 结果：{result}",
             f"- 改动的文件（{len(files)}）：" + ("、".join(files[:20]) + (f" 等 {len(files)} 个" if len(files) > 20 else "") if files else "无"),
             "", "## 在做的任务", ""]
    lines += [f"- {t['id']} {t.get('title', '')}" + (f"（未测：{t['untested']}）" if t.get("untested") else "") for t in ds] or ["- 无"]
    lines += ["", "## 未决事项", "", decisions or "- 无"]
    text = "\n".join(lines) + "\n"
    if old_note:
        text += "\n" + old_note.strip() + "\n"
    f.write_text(text, encoding="utf-8")
    return str(f)


def handoff_note(project, next_step="", untested="", running=""):
    parts = [("下一步", next_step), ("没测的", untested), ("还在跑 / 没做完", running)]
    if not any(v and str(v).strip() for _, v in parts):
        raise ValueError("say at least one of next, untested, running")
    note = [f"{NOTE_HEAD}", "", f"_写于 {_now()}_", ""] + [f"- **{k}**：{' '.join(str(v).split())}" for k, v in parts if v and str(v).strip()]
    f = handoff_path(project)
    skel = _split_note(f.read_text(encoding="utf-8"))[0] if f.exists() else "# 交接\n"
    f.write_text(skel.rstrip() + "\n\n" + "\n".join(note) + "\n", encoding="utf-8")
    return {"written": str(f.relative_to(WORKSHOP))}


def handoff_for_prompt(project):
    f = handoff_path(project)
    parts = []
    if f.exists():
        parts.append(f.read_text(encoding="utf-8").strip()[:3000])
    ds = doing(project)
    if ds and not f.exists():
        parts.append("## 在做的任务\n" + "\n".join(f"- {t['id']} {t.get('title', '')}" for t in ds))
    return "\n\n".join(parts)


# ---------------------------------------------------------------- tools

@tool("task_done", "Finish a task on the board (design/plan/plan-tasks.md) with evidence: what shows it works (tests, QA "
      "gate, numbers, screenshot) and what is not tested yet. With doc (a design doc id) an 实施记录 line is appended to "
      "that doc. Use it instead of editing the status by hand when a task is done.",
      {"project": PROJ, "id": {"type": "string", "description": "task id, e.g. T5"},
       "evidence": {"type": "string"}, "untested": {"type": "string", "description": "what you did not test; 无 if nothing"},
       "doc": {"type": "string", "description": "design doc id the task implemented, e.g. SYS-COMBAT"},
       "decision": {"type": "string", "description": "decision id it depends on, e.g. D2"}}, ["id", "evidence"])
def t_task_done(args):
    return task_done(args.get("project", ""), args["id"], args["evidence"], args.get("untested", ""), args.get("doc", ""),
                     args.get("decision", ""))


@tool("handoff_note", "Leave a note for the next chat in projects/<p>/handoff.md (the server already records files changed, "
      "tasks in progress, open decisions and the last ask). Write it at the end of a turn that changed files or left work "
      "unfinished: the next step, what is untested, what is still running.",
      {"project": PROJ, "next": {"type": "string"}, "untested": {"type": "string"}, "running": {"type": "string"}})
def t_handoff_note(args):
    return handoff_note(args.get("project", ""), args.get("next", ""), args.get("untested", ""), args.get("running", ""))


@tool("handoff_read", "Read the project's handoff note (where the last chat stopped). It is already in your instructions "
      "on the first turn of a new chat.", {"project": PROJ})
def t_handoff_read(args):
    f = handoff_path(args.get("project", ""))
    return {"text": f.read_text(encoding="utf-8") if f.exists() else "", "doing": doing(args.get("project", ""))}
