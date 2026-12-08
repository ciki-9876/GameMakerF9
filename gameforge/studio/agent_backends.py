"""Which agent the craftsman (工匠) runs on, and what it costs.

Two backends share one event vocabulary (agent_start / agent_text / agent_tool / agent_result / agent_image / agent_done):
  claude    Claude Code headless (`claude -p --output-format stream-json`) — the original path, unchanged.
  opencode  OpenCode 1.x headless (`opencode run --format json`) — any provider/model OpenCode knows, incl. free ones.

Settings live outside the workspace in ~/.config/gameforge/studio.json (mode 600). API keys are only ever handed to the
opencode process as environment variables; the API returns them masked and nothing here logs them.
Usage (tokens, cost) of every craftsman run is appended to studio/usage.jsonl.
"""
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORKSHOP = HERE.parent.parent
CONF_DIR = Path.home() / ".config" / "gameforge"
CONF = CONF_DIR / "studio.json"
USAGE = HERE / "usage.jsonl"
RUNTIME = HERE / ".runtime"
MODELS_CACHE = Path.home() / ".cache" / "opencode" / "models.json"
LOCK = threading.Lock()

DEFAULT_OC_MODEL = "opencode/deepseek-v4.1-flash-free"

# providers the panel offers; env = the variable OpenCode reads the key from
PROVIDERS = [
    {"id": "opencode", "name": "OpenCode Zen", "env": "OPENCODE_API_KEY", "key_optional": True,
     "hint": "带 free 的模型免 Key，可直接试用；付费模型要 Zen 的 Key"},
    {"id": "anthropic", "name": "Anthropic", "env": "ANTHROPIC_API_KEY", "hint": "console.anthropic.com 的 API Key"},
    {"id": "openai", "name": "OpenAI", "env": "OPENAI_API_KEY", "hint": "platform.openai.com 的 API Key"},
    {"id": "openrouter", "name": "OpenRouter", "env": "OPENROUTER_API_KEY", "hint": "一个 Key 用几百个模型"},
    {"id": "deepseek", "name": "DeepSeek", "env": "DEEPSEEK_API_KEY", "hint": "platform.deepseek.com 的 API Key"},
    {"id": "ollama", "name": "Ollama 本地", "env": None, "local": True, "hint": "本机模型，免费离线；需要先装 Ollama 并拉取模型"},
]
PROV = {p["id"]: p for p in PROVIDERS}


# ---------------------------------------------------------------- settings

def _default():
    return {"backend": "claude", "model": DEFAULT_OC_MODEL, "concept_model": "", "keys": {}, "ollama_url": "http://127.0.0.1:11434/v1"}


def load():
    try:
        d = json.loads(CONF.read_text())
    except (OSError, json.JSONDecodeError):
        d = {}
    return {**_default(), **d}


def save(d):
    CONF_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(CONF_DIR, 0o700)
    fd, tmp = tempfile.mkstemp(dir=CONF_DIR, prefix=".studio-")
    with os.fdopen(fd, "w") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.chmod(tmp, 0o600)
    os.replace(tmp, CONF)


def mask(k):
    return ("••••" + k[-4:]) if k and len(k) > 8 else ("••••" if k else "")


def public(d=None):
    """Settings as the page sees them: keys masked."""
    d = d or load()
    return {"backend": d["backend"], "model": d["model"], "concept_model": d.get("concept_model", ""),
            "ollama_url": d.get("ollama_url"),
            "keys": {p: mask(k) for p, k in d.get("keys", {}).items() if k},
            "opencode": opencode_info(), "claude": bool(claude_exe())}


def update(req):
    d = load()
    if req.get("backend") in ("claude", "opencode"):
        d["backend"] = req["backend"]
    for f in ("model", "concept_model", "ollama_url"):
        if isinstance(req.get(f), str):
            d[f] = req[f].strip()
    keys = dict(d.get("keys", {}))
    for p, k in (req.get("keys") or {}).items():
        if p in PROV and isinstance(k, str) and k.strip() and not k.startswith("••••"):
            keys[p] = k.strip()
    for p in req.get("clear_keys") or []:
        keys.pop(p, None)
    d["keys"] = keys
    save(d)
    return public(d)


# ---------------------------------------------------------------- executables + catalog

def claude_exe():
    return shutil.which("claude") or next((str(p) for p in (Path.home() / ".local" / "bin" / "claude",) if p.exists()), None)


def opencode_exe():
    exe = shutil.which("opencode")
    if exe:
        return exe
    for p in (Path.home() / ".opencode" / "bin" / "opencode", Path("/opt/homebrew/bin/opencode")):
        if p.exists():
            return str(p)
    nvm = Path.home() / ".nvm" / "versions" / "node"
    for p in sorted(nvm.glob("*/bin/opencode"), reverse=True) if nvm.exists() else []:
        return str(p)
    return None


_OC_VER = {}


def opencode_info():
    exe = opencode_exe()
    if not exe:
        return {"installed": False}
    if exe not in _OC_VER:
        try:
            _OC_VER[exe] = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=30,
                                          stdin=subprocess.DEVNULL).stdout.strip()
        except Exception:
            _OC_VER[exe] = "?"
    return {"installed": True, "version": _OC_VER[exe], "path": exe}


def ollama_models():
    exe = shutil.which("ollama")
    if not exe:
        return {"installed": False, "models": []}
    try:
        out = subprocess.run([exe, "list"], capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL).stdout
    except Exception:
        return {"installed": True, "running": False, "models": []}
    names = [l.split()[0] for l in out.splitlines()[1:] if l.strip()]
    return {"installed": True, "running": True, "models": names}


def _short(m, pid):
    c = m.get("cost") or {}
    mods = (m.get("modalities") or {}).get("input", [])
    return {"id": f"{pid}/{m['id']}", "name": m.get("name", m["id"]), "tools": bool(m.get("tool_call")),
            "vision": "image" in mods, "context": (m.get("limit") or {}).get("context"),
            "cost_in": c.get("input"), "cost_out": c.get("output"),
            "free": pid == "opencode" and (m["id"].endswith("-free") or m["id"] == "big-pickle"),
            "date": m.get("release_date", ""), "deprecated": m.get("status") == "deprecated"}


_CAT = {"t": 0, "data": None}


def catalog():
    """Providers with their tool-calling models, read from OpenCode's own models.dev cache."""
    if _CAT["data"] and time.time() - _CAT["t"] < 300:
        return _CAT["data"]
    try:
        db = json.loads(MODELS_CACHE.read_text())
    except (OSError, json.JSONDecodeError):
        db = {}
    keys = load().get("keys", {})
    out = []
    for p in PROVIDERS:
        e = {**p, "has_key": bool(keys.get(p["id"]) or (p["env"] and os.environ.get(p["env"])))}
        if p["id"] == "ollama":
            o = ollama_models()
            e.update(installed=o["installed"], models=[{"id": f"ollama/{n}", "name": n, "tools": True, "free": True, "local": True}
                                                     for n in o["models"]])
        else:
            ms = [_short(m, p["id"]) for m in (db.get(p["id"], {}).get("models") or {}).values()]
            ms = [m for m in ms if m["tools"] and not m["deprecated"]]
            if p["id"] == "opencode":
                live = _zen_free()
                ms = [m for m in ms if m["free"] and (not live or m["id"] in live)] + [m for m in ms if not m["free"]]
            else:
                ms.sort(key=lambda m: m["date"], reverse=True)
            e["models"] = ms
        out.append(e)
    _CAT.update(t=time.time(), data=out)
    return out


_ZEN = {"t": 0, "ids": set()}


def _zen_free():
    """The free Zen models OpenCode currently serves without a key (its own `opencode models opencode`)."""
    if time.time() - _ZEN["t"] < 1800 and _ZEN["ids"]:
        return _ZEN["ids"]
    exe = opencode_exe()
    if not exe:
        return set()
    try:
        out = subprocess.run([exe, "models", "opencode"], capture_output=True, text=True, timeout=60, cwd=WORKSHOP,
                             stdin=subprocess.DEVNULL).stdout
        _ZEN.update(t=time.time(), ids={l.strip() for l in out.splitlines() if l.strip().startswith("opencode/")})
    except Exception:
        pass
    return _ZEN["ids"]


def model_info(model):
    pid = (model or "").split("/", 1)[0]
    for p in catalog():
        if p["id"] == pid:
            for m in p.get("models", []):
                if m["id"] == model:
                    return m
    return {}


# ---------------------------------------------------------------- running opencode

def oc_env(model, instructions=None):
    """Environment for one opencode process: provider keys + inline config (system prompt file, Ollama provider)."""
    d = load()
    env = {**os.environ, "CLAUDE_STUDIO": "1"}
    for p, k in d.get("keys", {}).items():
        if PROV.get(p, {}).get("env") and k:
            env[PROV[p]["env"]] = k
    extra = {}
    if instructions:
        extra["instructions"] = [str(instructions)]
    if (model or "").startswith("ollama/"):
        name = model.split("/", 1)[1]
        extra["provider"] = {"ollama": {"npm": "@ai-sdk/openai-compatible", "name": "Ollama",
                                        "options": {"baseURL": d.get("ollama_url") or "http://127.0.0.1:11434/v1"},
                                        "models": {name: {"name": name, "tool_call": True}}}}
    if extra:
        env["OPENCODE_CONFIG_CONTENT"] = json.dumps(extra, ensure_ascii=False)
    return env


def system_file(job, text):
    RUNTIME.mkdir(exist_ok=True)
    f = RUNTIME / f"{job}.md"
    f.write_text(text)
    return f


def oc_command(msg, model, session=None):
    cmd = [opencode_exe() or "opencode", "run", "--format", "json", "-m", model]
    if session:
        cmd += ["-s", session]
    return cmd + [msg]


OC_TOOL_NAMES = {"read": "Read", "edit": "Edit", "write": "Write", "bash": "Bash", "glob": "Glob", "grep": "Grep",
                 "list": "Glob", "patch": "Edit", "multiedit": "Edit", "skill": "Skill", "todowrite": "TodoWrite",
                 "task": "Task", "webfetch": "WebFetch"}


def missing_key(model):
    """A message when the model's provider needs a key that is neither saved nor in the environment, else ''."""
    pid = (model or "").split("/", 1)[0]
    p = PROV.get(pid)
    if not p or not p.get("env") or load().get("keys", {}).get(pid) or os.environ.get(p["env"]):
        return ""
    if p.get("key_optional") and (model.endswith("-free") or model.endswith("/big-pickle")):
        return ""
    return f"{p['name']} 需要 API Key：在 设置 → 工匠的引擎 → {p['name']} 里填上（{p['hint']}），或换一个免费模型。"


def test_connection(model):
    """One tiny real request through OpenCode with the saved keys; returns ok, latency and the reply or the error."""
    exe = opencode_exe()
    if not exe:
        return {"ok": False, "error": "这台电脑上还没装 OpenCode"}
    if missing_key(model):
        return {"ok": False, "error": missing_key(model)}
    t0 = time.time()
    try:
        p = subprocess.run([exe, "run", "--format", "json", "-m", model, "只回复两个字：在呢"], cwd=WORKSHOP,
                           env=oc_env(model), capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "两分钟没有回应"}
    text, err, tok = "", "", 0
    for line in p.stdout.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        part = ev.get("part") or {}
        if ev.get("type") == "text":
            text += part.get("text", "")
        elif ev.get("type") == "step_finish":
            tok += (part.get("tokens") or {}).get("total", 0)
        elif ev.get("type") == "error":
            err = friendly_error(json.dumps(ev.get("error") or ev, ensure_ascii=False))
    if not text and not err:
        err = friendly_error(p.stderr[-800:] or f"opencode 退出码 {p.returncode}")
    return {"ok": bool(text) and not err, "reply": text.strip()[:200], "error": err, "seconds": round(time.time() - t0, 1),
            "tokens": tok}


def friendly_error(s):
    low = s.lower()
    if any(k in low for k in ("api key", "apikey", "api_key", "unauthorized", "401", "authentication", "x-api-key")):
        return "Key 不对或没填：在设置里填上这个提供方的 API Key 再试。"
    if "provider not found" in low or "model not found" in low or "providermodelnotfound" in low:
        return "OpenCode 找不到这个模型：换一个模型，或先填这个提供方的 Key。"
    if "econnrefused" in low or "connection refused" in low:
        return "连不上本机服务（Ollama 没在运行？）"
    if "429" in low or "rate limit" in low or "quota" in low or "insufficient" in low:
        return "额度或频率受限（429 / 余额不足），稍后再试或换个模型。"
    return s.strip()[-400:]


# ---------------------------------------------------------------- usage

def record(entry):
    entry = {"t": round(time.time(), 1), **entry}
    with LOCK, USAGE.open("a") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def usage(project=None):
    rows = []
    if USAGE.exists():
        for l in USAGE.read_text().splitlines():
            try:
                rows.append(json.loads(l))
            except json.JSONDecodeError:
                pass

    def add(acc, r):
        for k in ("input", "output", "cache_read", "cache_write", "turns"):
            acc[k] = acc.get(k, 0) + (r.get(k) or 0)
        acc["cost"] = round(acc.get("cost", 0) + (r.get("cost") or 0), 6)
        acc["runs"] = acc.get("runs", 0) + 1
        return acc
    tot, byp, bym = {}, {}, {}
    for r in rows:
        add(tot, r)
        add(byp.setdefault(r.get("project") or "-", {}), r)
        add(bym.setdefault(f'{r.get("backend")} · {r.get("model")}', {}), r)
    out = {"total": tot, "by_project": byp, "by_model": bym, "recent": rows[-12:][::-1]}
    if project:
        out["project"] = byp.get(project, {})
        out["last"] = next((r for r in reversed(rows) if r.get("project") == project), None)
    return out
