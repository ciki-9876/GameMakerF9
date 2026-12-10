"""Conversations with the craftsman, several per project. Each one keeps its own backend sessions (Claude Code and
OpenCode resume ids), an optional bound module, and a log of its chat events so it can be reopened after a restart.

  studio/chats/<project>/<id>.json    {id, title, created, updated, module, claude, opencode, turns}
  studio/chats/<project>/<id>.jsonl   the chat events of the conversation, one per line

All conversations of a project share the project memory (projects/<p>/memory.md), which goes into every turn."""
import json
import re
import shutil
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "chats"
CHAT_TYPES = {"agent_start", "agent_text", "agent_tool", "agent_result", "agent_image", "agent_done", "snapshot",
              "library_offer", "rolled_back", "module_hint"}


def _dir(p):
    if not re.fullmatch(r"[a-z0-9_]+", str(p)):
        raise ValueError("bad project")
    d = ROOT / p
    d.mkdir(parents=True, exist_ok=True)
    return d


def _ok(cid):
    if not re.fullmatch(r"c[0-9a-z]+", str(cid)):
        raise ValueError("bad conversation id")
    return cid


def _read(f):
    try:
        return json.loads(f.read_text())
    except (OSError, json.JSONDecodeError):
        return None


def _write(p, c):
    (_dir(p) / f"{c['id']}.json").write_text(json.dumps(c, ensure_ascii=False, indent=1))
    return c


def create(p, title="新会话", module=None, claude=None, opencode=None):
    cid = "c" + format(int(time.time() * 1000), "x")
    while (_dir(p) / f"{cid}.json").exists():
        cid = "c" + format(int(time.time() * 1000) + 1, "x")
        time.sleep(0.002)
    now = time.time()
    return _write(p, {"id": cid, "title": title, "created": now, "updated": now, "module": module, "claude": claude,
                      "opencode": opencode, "turns": 0, "auto_title": title == "新会话"})


def all(p, legacy=None):
    """Conversations, newest first. The first call for a project turns the old single session into 默认会话."""
    d = _dir(p)
    out = [c for c in (_read(f) for f in d.glob("c*.json")) if c]
    if not out:
        legacy = legacy or {}
        out = [create(p, "默认会话", claude=legacy.get("claude"), opencode=legacy.get("opencode"))]
        out[0]["auto_title"] = False
        _write(p, out[0])
    return sorted(out, key=lambda c: c.get("updated", 0), reverse=True)


def get(p, cid):
    c = _read(_dir(p) / f"{_ok(cid)}.json")
    if not c:
        raise ValueError("no such conversation")
    return c


def update(p, cid, **kw):
    c = get(p, cid)
    for k, v in kw.items():
        if k in ("title", "module", "claude", "opencode", "turns", "auto_title", "updated"):
            c[k] = v
    if "title" in kw:
        c["auto_title"] = False
    return _write(p, c)


def touch(p, cid, first_message=None):
    c = get(p, cid)
    c["updated"] = time.time()
    c["turns"] = c.get("turns", 0) + 1
    if first_message and c.get("auto_title"):
        t = " ".join(str(first_message).split())
        c["title"] = t[:24] + ("…" if len(t) > 24 else "")
        c["auto_title"] = False
    return _write(p, c)


def remove(p, cid):
    d = _dir(p)
    trash = d / ".trash"
    trash.mkdir(exist_ok=True)
    for ext in (".json", ".jsonl"):
        f = d / f"{_ok(cid)}{ext}"
        if f.exists():
            shutil.move(str(f), str(trash / f.name))
    return {"removed": cid}


def log(p, cid, ev):
    try:
        with open(_dir(p) / f"{_ok(cid)}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(ev, ensure_ascii=False) + "\n")
    except (OSError, ValueError):
        pass


def events(p, cid, limit=1500):
    f = _dir(p) / f"{_ok(cid)}.jsonl"
    if not f.exists():
        return []
    out = []
    for line in f.read_text(encoding="utf-8").splitlines()[-limit:]:
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return out
