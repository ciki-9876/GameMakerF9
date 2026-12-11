"""Project memory: what the user and the craftsman agreed on that should hold in every chat of the project — art
direction, naming, platform, things not to do, decisions and why. It lives in projects/<p>/memory.md (one Markdown
list per kind), is put into the craftsman's instructions on every turn of every conversation, and survives snapshot
rollbacks (history.py leaves it out of snapshots). The studio shows and edits it next to the chat."""
import datetime
import re

from .core import WORKSHOP
from .tools import tool, PROJ

KINDS = {"preference": "偏好", "lesson": "教训", "decision": "决定", "convention": "约定", "fact": "事实", "todo": "待办"}
FULL = ("偏好", "教训", "决定")          # always go into the prompt whole, however long the memory gets

HEAD = "# 项目记忆\n\n所有会话共用。工匠每轮都会读；长期有效的偏好、决定、约定写在这里，临时的事不写。\n"
LIMIT = 6000


def path(project):
    root = WORKSHOP / "projects" / project
    if not root.is_dir():
        raise ValueError(f"no project {project}")
    return root / "memory.md"


def read(project):
    f = path(project)
    return f.read_text(encoding="utf-8") if f.exists() else ""


def entries(project):
    """[{kind, label, date, text, line}] parsed from the file (lines '- [date] text' under '## <label>')."""
    out, label = [], None
    back = {v: k for k, v in KINDS.items()}
    for i, line in enumerate(read(project).splitlines()):
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            label = m.group(1)
            continue
        m = re.match(r"^\s*-\s+(?:\[(\d{4}-\d{2}-\d{2})\]\s*)?(.+)$", line)
        if m and label:
            out.append({"kind": back.get(label, "fact"), "label": label, "date": m.group(1) or "", "text": m.group(2).strip(), "line": i})
    return out


def _write(project, items):
    by = {}
    for e in items:
        by.setdefault(e["kind"], []).append(e)
    parts = [HEAD]
    for k, label in KINDS.items():
        if by.get(k):
            parts.append(f"\n## {label}\n" + "".join(f"- [{e['date']}] {e['text']}\n" if e.get("date") else f"- {e['text']}\n"
                                                    for e in by[k]))
    path(project).write_text("".join(parts), encoding="utf-8")


def note(project, text, kind="fact"):
    text = " ".join(str(text).split())
    if not text:
        raise ValueError("empty memory")
    if kind not in KINDS:
        kind = "fact"
    items = entries(project)
    if any(e["text"] == text for e in items):
        return {"added": False, "reason": "already remembered", "count": len(items)}
    items.append({"kind": kind, "text": text[:400], "date": datetime.date.today().isoformat()})
    _write(project, items)
    return {"added": True, "kind": kind, "count": len(items)}


def forget(project, match):
    match = str(match).strip()
    if not match:
        raise ValueError("say which memory to forget")
    items = entries(project)
    keep = [e for e in items if match not in e["text"]]
    _write(project, keep)
    return {"removed": len(items) - len(keep), "count": len(keep)}


def save_text(project, text):
    """The studio's memory editor saves the whole file."""
    text = str(text)
    if len(text) > 40000:
        raise ValueError("memory too long")
    path(project).write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")
    return {"saved": True, "entries": len(entries(project))}


def _sections(text):
    """[(heading or None, [lines])] in file order; the preamble before the first '## ' is section None."""
    out = [(None, [])]
    for line in text.splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            out.append((m.group(1), []))
        else:
            out[-1][1].append(line)
    return out


def for_prompt(project, limit=None):
    """The memory as it goes into the craftsman's instructions. Preferences, lessons and decisions always go in whole;
    the other sections (conventions, facts, todos, anything the user added) share what is left of the limit, keeping each
    section's newest lines (new entries are appended at the end) and never cutting a line in half."""
    return _fit(read(project), limit or LIMIT)[0]


def _fit(text, limit):
    secs = [(hd, [l for l in lines if l.strip()]) for hd, lines in _sections(text.strip())]
    secs = [(hd, ls) for hd, ls in secs if hd is not None and ls]   # the file header is not needed
    if not secs:
        return "", 0
    block = lambda hd, ls: f"## {hd}\n" + "\n".join(ls)
    full = [(hd, ls) for hd, ls in secs if hd in FULL]
    left = limit - sum(len(block(hd, ls)) + 2 for hd, ls in full)
    rest = [(hd, ls) for hd, ls in secs if hd not in FULL]
    keep, dropped = {}, 0
    # share the room round-robin from the newest line of every trimmable section, so one long section can't starve the rest
    idx = {hd: len(ls) for hd, ls in rest}
    for hd, ls in rest:
        left -= len(block(hd, [])) + 2
    progress = True
    while progress:
        progress = False
        for hd, ls in rest:
            i = idx[hd]
            if i and len(ls[i - 1]) + 1 <= left:
                idx[hd], left, progress = i - 1, left - len(ls[i - 1]) - 1, True
    parts = []
    for hd, ls in secs:
        if hd in FULL:
            parts.append(block(hd, ls))
            continue
        kept = ls[idx[hd]:]
        dropped += idx[hd]
        if kept:
            parts.append(block(hd, (["（较早的 %d 条省略，完整内容见 memory.md）" % idx[hd]] if idx[hd] else []) + kept))
        elif ls:
            parts.append(block(hd, ["（%d 条省略，完整内容见 memory.md）" % len(ls)]))
    return "\n\n".join(parts), dropped


def stats(project):
    """How full the memory is, for the studio: over=True means some lines no longer reach the craftsman (该整理了)."""
    t = read(project)
    _, dropped = _fit(t, LIMIT)
    return {"chars": len(t.strip()), "limit": LIMIT, "dropped": dropped, "over": dropped > 0}


@tool("memory_read", "Read the project memory: lasting preferences, decisions and conventions shared by every chat of "
      "the project (projects/<p>/memory.md). It is already in your instructions each turn; call this to see it fresh.",
      {"project": PROJ})
def t_read(args):
    p = args.get("project", "")
    return {"text": read(p), "entries": entries(p)}


@tool("memory_note", "Remember something for every future chat of this project: a lasting user preference (美术方向, "
      "命名, 语气), a decision and its reason, a convention, a fact about the project, or a todo the user deferred. "
      "A lesson (kind=lesson) is a working principle learned the hard way (e.g. 改数值前先跑模拟). Preferences, lessons and "
      "decisions always reach every chat in full; keep them few and short. One short sentence in Chinese. Don't store "
      "temporary or one-off things; open questions for the user go to decision_open instead.",
      {"project": PROJ, "text": {"type": "string"},
       "kind": {"type": "string", "enum": list(KINDS), "default": "fact"}}, ["text"])
def t_note(args):
    return note(args.get("project", ""), args["text"], args.get("kind", "fact"))


@tool("memory_forget", "Remove project memories whose text contains match (when the user changes their mind).",
      {"project": PROJ, "match": {"type": "string"}}, ["match"])
def t_forget(args):
    return forget(args.get("project", ""), args["match"])


# the ledger and the collaboration records register their tools when memory is loaded (tools.load_all imports memory)
from . import ledger, collab, art_style  # noqa: E402,F401
