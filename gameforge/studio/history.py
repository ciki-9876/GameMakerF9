"""Per-project snapshots for the craftsman chat: before and after every turn the project's own files (design docs,
recipes, code/, assets, project.json — not the rebuilt godot/ and web/ builds) are committed to a private git history in
projects/<p>/.history, so any turn can be inspected (files changed, diff) and rolled back in one click. The workspace's own
git repository never sees it (.gitignore has projects/*/.history/). memory.md, requests.md (the user's own words) and
handoff.md (where the last chat stopped) are left out, so a rollback never loses them."""
import subprocess
import time
from pathlib import Path

EXCLUDE = """godot/
web/
export/
review/shots/
review/chat/
review/godot_frames/
.history/
memory.md
requests.md
handoff.md
*.import
.godot/
__pycache__/
.DS_Store
"""
ID = {"GIT_AUTHOR_NAME": "gameforge", "GIT_AUTHOR_EMAIL": "studio@gameforge.local",
      "GIT_COMMITTER_NAME": "gameforge", "GIT_COMMITTER_EMAIL": "studio@gameforge.local"}


def _git(root, *args, check=True, text=True):
    import os
    env = dict(os.environ, **ID, GIT_DIR=str(root / ".history"), GIT_WORK_TREE=str(root))
    r = subprocess.run(["git", *args], cwd=root, env=env, capture_output=True, text=text, timeout=120)
    if check and r.returncode:
        raise RuntimeError((r.stderr or r.stdout or "")[-400:] if text else "git failed")
    return r


def _init(root):
    h = root / ".history"
    if not (h / "HEAD").exists():
        _git(root, "init", "-q")
        _git(root, "config", "core.quotepath", "false")
        _git(root, "config", "core.autocrlf", "false")
    (h / "info").mkdir(parents=True, exist_ok=True)
    (h / "info" / "exclude").write_text(EXCLUDE)


def snap(root, msg, kind="turn"):
    """Commit the project's current files. Returns the snapshot id, or the current one when nothing changed."""
    root = Path(root)
    _init(root)
    _git(root, "add", "-A", ".")
    if _git(root, "diff", "--cached", "--quiet", check=False).returncode == 0 and \
            _git(root, "rev-parse", "-q", "--verify", "HEAD", check=False).returncode == 0:
        return head(root)
    _git(root, "commit", "-q", "--allow-empty", "-m", f"[{kind}] {msg}")
    return head(root)


def head(root):
    r = _git(Path(root), "rev-parse", "--short=10", "HEAD", check=False)
    return r.stdout.strip() if r.returncode == 0 else None


def log(root, n=40):
    root = Path(root)
    if not (root / ".history" / "HEAD").exists() or not head(root):
        return []
    r = _git(root, "log", f"-{n}", "--format=%x1e%h%x1f%ct%x1f%s", "--shortstat", "--abbrev=10")
    out = []
    for block in r.stdout.split("\x1e")[1:]:
        lines = [l for l in block.strip().splitlines() if l.strip()]
        h_, t, s = lines[0].split("\x1f", 2)
        kind, _, msg = s.partition("] ")
        stat = lines[1].strip() if len(lines) > 1 else ""
        out.append({"id": h_, "time": int(t), "kind": kind.lstrip("["), "msg": msg or s, "stat": stat})
    return out


def diff(root, sid, max_chars=60000):
    """Files changed by snapshot `sid` (against its parent) and the text diff (binary files listed only)."""
    root = Path(root)
    parent = _git(root, "rev-parse", "-q", "--verify", f"{sid}^", check=False)
    base = parent.stdout.strip() if parent.returncode == 0 else "4b825dc642cb6eb9a060e54bf8d69288fbee4904"  # empty tree
    files = []
    for l in _git(root, "diff", "--numstat", base, sid).stdout.splitlines():
        a, d, f = l.split("\t", 2)
        files.append({"file": f, "add": None if a == "-" else int(a), "del": None if d == "-" else int(d)})
    text = _git(root, "diff", "--no-color", "-U2", base, sid).stdout
    return {"id": sid, "files": files, "diff": text[:max_chars], "truncated": len(text) > max_chars}


def rollback(root, sid):
    """Make the project's files exactly what they were at snapshot `sid`. The current state is snapshotted first, so a
    rollback can itself be undone. Returns (before_id, after_id)."""
    root = Path(root)
    before = snap(root, "回滚前的状态", kind="safety")
    _git(root, "rev-parse", "-q", "--verify", sid)
    # files that exist now but not in the target: remove (they stay in history under `before`)
    gone = _git(root, "diff", "--name-only", "--diff-filter=A", sid, "HEAD").stdout.splitlines()
    for f in gone:
        p = root / f
        if p.is_file():
            p.unlink()
    _git(root, "checkout", sid, "--", ".")
    after = snap(root, f"回到 {sid[:7]}", kind="rollback")
    return before, after
