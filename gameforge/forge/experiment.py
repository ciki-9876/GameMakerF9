"""Experiments (实验): answer a design question by playing the real game logic many times with bots, with confidence
intervals, reproducible seeds and a snapshot id, instead of guessing. Web projects only (Node, no browser).

An experiment is a ```sim block with kind=game in any design doc (usually design/balance/bal-experiments.md):

  ```sim name=EXP-01 kind=game
  {"title": "灯火开/关的胜率差",
   "hypothesis": "打开灯火后聪明机器人更常赢，但不是必赢",
   "entry": "sim_duel.mjs",                 web/tests/<entry> (from code/tests/ or the genre pack): export run(config, seed)
   "seeds": 200,                            runs per arm; seeds are seed_base + i*seed_step (default 7919, 7919)
   "arms": [{"name": "off", "patch": {"duel.rules.lantern": null}},      data patch: table.row.col[.sub] = value,
            {"name": "on", "config": {"bot": "smart"}}],                 "*0.6" multiplies, "+2"/"-2" adds
   "control": "off",                        the arm the others are compared with (default: the first)
   "metrics": ["won", "burn_share"],        fields of run()'s result; 0/1 fields get Wilson intervals
   "cluster": "deck",                       optional result field: per-cluster table + cluster-robust intervals
   "targets": [{"metric": "won", "arm": "on", "min": 0.6, "max": 0.97},
               {"metric": "won", "diff": ["on", "off"], "min": 0.03, "strict": true}]}
  ```

run(config, seed) is synchronous or async and returns a flat object of numbers/booleans ({won, turns, …}); it must only
use seeded randomness (core/engine.js rng(seed)) so the same seed gives the same game. A target passes when the point
estimate is inside [min, max]; with "strict" the whole 95% interval must be inside. Every target also reports its
evidence strength (强 = the interval is inside the band, 弱 = it straddles an edge).

Each run writes projects/<p>/experiments/<name>/<stamp>/: spec.json, results.jsonl (one line per game, sorted, the same
bytes with 1 or N processes), summary.json (deterministic), REPORT.md (first line: snapshot id) and run.json (status,
progress, timing). A run stopped by max_seconds, a STOP file in its folder or a killed process is continued with
resume=true. experiment_compare diffs two runs (paired by seed when they share seeds).
"""
import concurrent.futures as cf
import hashlib
import importlib.util
import json
import math
import os
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from .core import WORKSHOP, Report
from .tools import tool, PROJ

RUNNER = Path(__file__).with_name("exp_runner.mjs")
Z = 1.959963984540054
LISTENERS = []   # callables(event, data): progress for whoever runs experiments in-process (the studio)


def _emit(ev, data):
    for f in LISTENERS:
        try:
            f(ev, data)
        except Exception:
            pass


def root_of(project):
    r = WORKSHOP / "projects" / project
    if not r.is_dir():
        raise ValueError(f"no project {project}")
    return r


def specs(project):
    from .numbers import scan
    return scan(project)["experiments"]


def get_spec(project, name):
    for s in specs(project):
        if s["name"] == name:
            return s
    known = [s["name"] for s in specs(project)]
    raise ValueError(f"实验 {name} 不存在" + (f"，已有 {', '.join(known)}" if known else "；先在文稿里写一个 ```sim name=EXP-01 kind=game 块"))


def validate(spec):
    errs = []
    if not spec.get("entry"):
        errs.append("缺 entry（web/tests/ 下的 sim_*.mjs）")
    arms = spec.get("arms") or [{"name": "base"}]
    names = [a.get("name") for a in arms]
    if len(set(names)) != len(names) or not all(names):
        errs.append("arms 的 name 必须都有且不重复")
    if spec.get("control") and spec["control"] not in names:
        errs.append(f"control={spec['control']} 不是任何一个 arm")
    if not _metrics(spec):
        errs.append("缺 metrics（要统计的结果字段）")
    for t in spec.get("targets", []):
        if t.get("metric") not in _metrics(spec):
            errs.append(f"目标 {t} 的 metric 不在 metrics 里")
        if "diff" in t and (len(t["diff"]) != 2 or any(a not in names for a in t["diff"])):
            errs.append(f"目标 {t} 的 diff 要写两个 arm 名")
        if "arm" in t and t["arm"] not in names:
            errs.append(f"目标 {t} 的 arm 不存在")
        if "min" not in t and "max" not in t:
            errs.append(f"目标 {t} 没有 min 或 max")
    n = spec.get("seeds", 100)
    if not isinstance(n, int) or n < 2:
        errs.append("seeds 要是 ≥2 的整数（每组的局数）")
    return errs


def _metrics(spec):
    m = spec.get("metrics") or ([spec["metric"]] if spec.get("metric") else [])
    return list(m)


def seed_list(spec, n=None):
    n = n or spec.get("seeds", 100)
    base, step = spec.get("seed_base", 7919), spec.get("seed_step", 7919)
    return [base + i * step for i in range(n)]


def _hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


def build_hash(web, entry):
    """What the games ran on: data tables, game code and the entry (so two runs say whether the game changed)."""
    h = hashlib.sha256()
    for sub in ("data", "game", "core"):
        for f in sorted((web / sub).rglob("*")) if (web / sub).is_dir() else []:
            if f.is_file() and f.suffix in (".json", ".js", ".mjs"):
                h.update(str(f.relative_to(web)).encode())
                h.update(f.read_bytes())
    e = web / "tests" / entry
    if e.exists():
        h.update(e.read_bytes())
    return h.hexdigest()[:12]


# ----------------------------------------------------------------- statistics (stdlib)

def wilson(k, n, z=Z):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def _mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


def _sd(xs):
    if len(xs) < 2:
        return 0.0
    m = _mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def cluster_se(xs, groups):
    """Cluster-robust standard error of the mean (CR1): games in the same cluster are not independent."""
    n, m = len(xs), _mean(xs)
    by = {}
    for x, g in zip(xs, groups):
        by[g] = by.get(g, 0.0) + (x - m)
    G = len(by)
    if G < 2:
        return float("nan")
    return math.sqrt(sum(v * v for v in by.values()) * G / (G - 1)) / n


def _num(v):
    if isinstance(v, bool):
        return float(v)
    if isinstance(v, (int, float)) and math.isfinite(v):
        return float(v)
    return None


def _r(v, d=4):
    return None if v is None or (isinstance(v, float) and math.isnan(v)) else round(v, d)


def describe(values, groups=None):
    xs = [x for x in values if x is not None]
    n = len(xs)
    binary = n > 0 and all(x in (0.0, 1.0) for x in xs)
    m = _mean(xs) if xs else None
    if not xs:
        return {"n": 0, "kind": "none", "mean": None, "lo": None, "hi": None}
    if binary:
        lo, hi = wilson(int(sum(xs)), n)
    else:
        se = _sd(xs) / math.sqrt(n)
        lo, hi = m - Z * se, m + Z * se
    out = {"n": n, "kind": "rate" if binary else "mean", "mean": _r(m), "lo": _r(lo), "hi": _r(hi), "sd": _r(_sd(xs))}
    if groups:
        gs = [g for x, g in zip(values, groups) if x is not None]
        se = cluster_se(xs, gs)
        if not math.isnan(se):
            clo, chi = m - Z * se, m + Z * se
            if binary:
                clo, chi = max(0.0, clo), min(1.0, chi)
            out.update(cluster_lo=_r(clo), cluster_hi=_r(chi), clusters=len(set(gs)))
    return out


def diff(a_rows, b_rows, metric):
    """a − b. Paired by seed when both have the same seeds (common random numbers: the same deals, the same rolls),
    else independent samples."""
    A = {r["seed"]: _num(r.get(metric)) for r in a_rows}
    B = {r["seed"]: _num(r.get(metric)) for r in b_rows}
    common = sorted(s for s in A if s in B and A[s] is not None and B[s] is not None)
    if len(common) >= 2 and len(common) >= 0.9 * max(len(A), len(B)):
        d = [A[s] - B[s] for s in common]
        m, se = _mean(d), _sd(d) / math.sqrt(len(d))
        return {"metric": metric, "diff": _r(m), "lo": _r(m - Z * se), "hi": _r(m + Z * se), "n": len(d), "paired": True}
    xa = [x for x in A.values() if x is not None]
    xb = [x for x in B.values() if x is not None]
    if len(xa) < 2 or len(xb) < 2:
        return {"metric": metric, "diff": None, "lo": None, "hi": None, "n": min(len(xa), len(xb)), "paired": False}
    m = _mean(xa) - _mean(xb)
    se = math.sqrt(_sd(xa) ** 2 / len(xa) + _sd(xb) ** 2 / len(xb))
    return {"metric": metric, "diff": _r(m), "lo": _r(m - Z * se), "hi": _r(m + Z * se), "n": min(len(xa), len(xb)), "paired": False}


def judge(t, value, lo, hi):
    mn, mx = t.get("min", -math.inf), t.get("max", math.inf)
    if value is None:
        return {"ok": False, "strength": "无数据"}
    inside = mn <= value <= mx
    strong = lo is not None and hi is not None and mn <= lo and hi <= mx
    ok = strong if t.get("strict") else inside
    return {"ok": ok, "strength": "强" if strong else ("弱" if inside else "未命中")}


def summarize(spec, rows):
    arms = [a["name"] for a in (spec.get("arms") or [{"name": "base"}])]
    control = spec.get("control") or arms[0]
    metrics = _metrics(spec)
    cl = spec.get("cluster")
    by = {a: [r for r in rows if r.get("arm") == a and "error" not in r] for a in arms}
    errors = [r for r in rows if "error" in r]
    S = {"experiment": spec["name"], "title": spec.get("title", ""), "hypothesis": spec.get("hypothesis", ""),
         "entry": spec.get("entry"), "control": control, "arms": arms, "metrics": metrics,
         "games": {a: len(by[a]) for a in arms}, "errors": len(errors),
         "error_samples": [f"{r['arm']} seed {r['seed']}: {r['error'][:160]}" for r in errors[:3]], "stats": {}, "diffs": [],
         "clusters": {}}
    for a in arms:
        S["stats"][a] = {}
        for m in metrics:
            vals = [_num(r.get(m)) for r in by[a]]
            S["stats"][a][m] = describe(vals, [str(r.get(cl)) for r in by[a]] if cl else None)
        if cl:
            groups = {}
            for r in by[a]:
                groups.setdefault(str(r.get(cl)), []).append(r)
            S["clusters"][a] = {g: {m: describe([_num(r.get(m)) for r in rs]) for m in metrics}
                                for g, rs in sorted(groups.items())}
    for a in arms:
        if a != control:
            for m in metrics:
                S["diffs"].append({"arm": a, "vs": control, **diff(by[a], by[control], m)})
    res = []
    for t in spec.get("targets", []):
        m = t["metric"]
        if "diff" in t:
            d = diff(by[t["diff"][0]], by[t["diff"][1]], m)
            v, lo, hi = d["diff"], d["lo"], d["hi"]
            label = f"{m}：{t['diff'][0]} − {t['diff'][1]}"
        else:
            st = S["stats"][t.get("arm", control)][m]
            v, lo, hi = st["mean"], st.get("cluster_lo", st["lo"]), st.get("cluster_hi", st["hi"])
            label = f"{m}（{t.get('arm', control)}）"
        band = f"[{t.get('min', '-∞')}, {t.get('max', '+∞')}]"
        res.append({"target": label, "band": band, "value": v, "lo": lo, "hi": hi, "strict": bool(t.get("strict")), **judge(t, v, lo, hi)})
    S["targets"] = res
    S["passed"] = bool(res) and all(x["ok"] for x in res) and not errors if spec.get("targets") else not errors
    return S


# ----------------------------------------------------------------- running

def _snapshot(root, msg):
    try:
        spec = importlib.util.spec_from_file_location("gf_history", Path(__file__).resolve().parent.parent / "studio" / "history.py")
        h = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(h)
        return h.snap(root, msg, "base"), None
    except Exception as e:      # history is a convenience; the build hash still says what ran
        return None, f"{type(e).__name__}: {e}"[:200]


def _rebuild(project):
    from .tools import TOOLS
    TOOLS["design_export"]["handler"]({"project": project})
    TOOLS["web_new"]["handler"]({"project": project})


def _runs_dir(project, name):
    return root_of(project) / "experiments" / name


def list_runs(project, name):
    d = _runs_dir(project, name)
    out = []
    for r in sorted(d.iterdir()) if d.is_dir() else []:
        f = r / "run.json"
        if r.is_dir() and f.exists():
            try:
                out.append({**json.loads(f.read_text()), "dir": str(r)})
            except ValueError:
                pass
    return out


def prune(project, name, keep=5):
    """QA re-runs invariant experiments on every check: keep only the last few of those automatic runs (runs started by
    hand or by the craftsman are never removed)."""
    import shutil
    auto = [r for r in list_runs(project, name) if str(r.get("note", "")).startswith("不变量") and r.get("status") == "done"]
    for r in auto[:-keep]:
        shutil.rmtree(r["dir"], ignore_errors=True)


def _chunks(seeds, procs):
    size = max(5, math.ceil(len(seeds) / max(1, procs * 4)))
    return [seeds[i:i + size] for i in range(0, len(seeds), size)]


def _work(node, web, entry, arms, seeds):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump({"entry": entry, "arms": arms, "seeds": seeds}, f)
        job = f.name
    try:
        r = subprocess.run([node, str(RUNNER), str(web), job], capture_output=True, text=True, timeout=1800)
    finally:
        os.unlink(job)
    rows = []
    for line in r.stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        o = json.loads(line)
        if "fatal" in o:
            raise RuntimeError(o["fatal"])
        rows.append(o)
    if r.returncode and not rows:
        raise RuntimeError((r.stderr or r.stdout)[-600:])
    return rows


def default_procs():
    return max(1, min(4, (os.cpu_count() or 2) // 2))


def run(project, name, seeds=None, procs=None, resume=False, max_seconds=None, rebuild=True, note=""):
    from .web_tools import node_bin, web_dir
    root = root_of(project)
    spec = get_spec(project, name)
    errs = validate(spec)
    if errs:
        raise ValueError(f"实验 {name} 的规格有问题：" + "；".join(errs))
    node = node_bin()
    if not node:
        raise RuntimeError("找不到 node")
    procs = int(procs or default_procs())
    arms = [{"name": a["name"], "config": a.get("config", {}), "patch": a.get("patch", {})} for a in (spec.get("arms") or [{"name": "base"}])]
    spec_run = {k: v for k, v in spec.items() if k not in ("doc", "path")}
    if seeds:
        spec_run["seeds"] = int(seeds)
    prev = None
    if resume:
        cands = [r for r in list_runs(project, name) if r.get("status") != "done"]
        if isinstance(resume, str) and resume not in (True, "true", "last"):
            cands = [r for r in cands if r.get("stamp") == resume]
        if not cands:
            raise ValueError(f"实验 {name} 没有可续跑的运行（都已完成）")
        prev = cands[-1]
        spec_run = json.loads((Path(prev["dir"]) / "spec.json").read_text())
        if _hash({k: v for k, v in spec.items() if k not in ("doc", "path", "seeds")}) != \
                _hash({k: v for k, v in spec_run.items() if k not in ("seeds",)}):
            raise ValueError("文稿里的实验规格已经改了，不能续跑旧的运行；重新跑一次")
        rebuild = False      # continue on the same build: the hash check below refuses a changed one
    web = web_dir(project)
    if rebuild:
        _rebuild(project)
    if not (web / "tests" / spec["entry"]).exists():
        raise ValueError(f"web/tests/{spec['entry']} 不存在：把 sim 脚本写在 code/tests/ 下再构建（project_build steps=[\"web\"]）")
    bh = build_hash(web, spec["entry"])
    if prev:
        d = Path(prev["dir"])
        meta = json.loads((d / "run.json").read_text())
        if meta.get("build_hash") != bh:
            raise ValueError("游戏的数据或代码和中断的那次不一样了，不能续跑；重新跑一次")
        snap = meta.get("snapshot")
    else:
        snap, snap_err = _snapshot(root, f"实验 {name} 运行前")
        stamp = time.strftime("%Y%m%d-%H%M%S")
        d = _runs_dir(project, name) / stamp
        while d.exists():
            stamp += "b"
            d = _runs_dir(project, name) / stamp
        d.mkdir(parents=True)
        (d / "spec.json").write_text(json.dumps(spec_run, ensure_ascii=False, indent=1))
        meta = {"experiment": name, "stamp": stamp, "snapshot": snap, "snapshot_error": snap_err, "build_hash": bh,
                "spec_hash": _hash(spec_run), "doc": spec.get("doc"), "note": note, "status": "running",
                "started": time.strftime("%Y-%m-%d %H:%M:%S"), "seconds": 0.0}
    all_seeds = seed_list(spec_run)
    partial = d / "partial.jsonl"
    have = []
    if partial.exists():
        have = [json.loads(l) for l in partial.read_text().splitlines() if l.strip()]
    done_keys = {(r["arm"], r["seed"]) for r in have}
    todo = [s for s in all_seeds if any((a["name"], s) not in done_keys for a in arms)]
    total = len(all_seeds) * len(arms)
    meta.update(procs=procs, total=total, done=len(done_keys), status="running")
    (d / "run.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    t0, lock, stop = time.time(), threading.Lock(), False
    base_secs = meta.get("seconds", 0.0)
    chunks = _chunks(todo, procs)
    _emit("start", {"experiment": name, "total": total, "done": meta["done"], "dir": str(d)})
    with cf.ThreadPoolExecutor(max_workers=procs) as ex:
        futs = [ex.submit(_work, node, web, spec_run["entry"], arms, c) for c in chunks]
        try:
            for f in cf.as_completed(futs):
                rows = [r for r in f.result() if (r["arm"], r["seed"]) not in done_keys]
                with lock:
                    with partial.open("a") as fh:
                        for r in rows:
                            fh.write(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n")
                            done_keys.add((r["arm"], r["seed"]))
                    meta.update(done=len(done_keys), seconds=round(base_secs + time.time() - t0, 1))
                    (d / "run.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
                _emit("progress", {"experiment": name, "done": meta["done"], "total": total})
                if (d / "STOP").exists() or (max_seconds is not None and time.time() - t0 >= float(max_seconds)):
                    stop = True
                    for g in futs:
                        g.cancel()
                    break
        except Exception:
            for g in futs:
                g.cancel()
            meta.update(status="failed")
            (d / "run.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
            raise
    meta["seconds"] = round(base_secs + time.time() - t0, 1)
    if stop or len(done_keys) < total:
        (d / "STOP").unlink(missing_ok=True)
        meta.update(status="stopped")
        (d / "run.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
        _emit("stopped", {"experiment": name, "done": meta["done"], "total": total})
        return {"status": "stopped", "dir": str(d), "done": meta["done"], "total": total, "stamp": meta["stamp"],
                "resume": f"experiment_run name={name} resume=true"}
    rows = [json.loads(l) for l in partial.read_text().splitlines() if l.strip()]
    order = {a["name"]: i for i, a in enumerate(arms)}
    rows.sort(key=lambda r: (order.get(r["arm"], 99), r["seed"]))
    (d / "results.jsonl").write_text("".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in rows))
    partial.unlink()
    S = summarize({**spec_run, "name": name}, rows)
    S.update(build_hash=bh, spec_hash=meta["spec_hash"], seeds={"n": len(all_seeds), "base": spec_run.get("seed_base", 7919),
                                                                 "step": spec_run.get("seed_step", 7919)})
    (d / "summary.json").write_text(json.dumps(S, ensure_ascii=False, indent=1, sort_keys=True))
    meta.update(status="done", passed=S["passed"], finished=time.strftime("%Y-%m-%d %H:%M:%S"))
    (d / "run.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    (d / "REPORT.md").write_text(report_md(project, S, meta, spec_run))
    _emit("done", {"experiment": name, "passed": S["passed"], "dir": str(d)})
    return {"status": "done", "dir": str(d), "stamp": meta["stamp"], "summary": S, "meta": meta}


# ----------------------------------------------------------------- reports

def _pct(v, kind):
    if v is None:
        return "—"
    return f"{v * 100:.1f}%" if kind == "rate" else f"{v:.3g}"


def _ci(st):
    k = st.get("kind")
    s = f"{_pct(st['mean'], k)} [{_pct(st['lo'], k)}, {_pct(st['hi'], k)}]"
    if st.get("cluster_lo") is not None:
        s += f"（按 {st['clusters']} 簇：[{_pct(st['cluster_lo'], k)}, {_pct(st['cluster_hi'], k)}]）"
    return s


def report_md(project, S, meta, spec):
    snap = meta.get("snapshot") or f"未存（{meta.get('snapshot_error') or '无'}）"
    L = [f"快照 {snap} · 构建 {meta['build_hash']} · 规格 {meta['spec_hash']} · {meta['stamp']}", "",
         f"# 实验 {S['experiment']}：{S['title']}", "",
         f"**结论：{'目标全部命中' if S['passed'] else '有目标没命中'}**　（{meta.get('seconds')} 秒，{meta.get('procs')} 个进程）", ""]
    if S["hypothesis"]:
        L += [f"假设：{S['hypothesis']}", ""]
    L += [f"做法：每组 {S['seeds']['n']} 局，种子 {S['seeds']['base']} 起每次加 {S['seeds']['step']}（各组用同一批种子），"
          f"入口 `web/tests/{S['entry']}`，对照组 `{S['control']}`。区间是 95%：比例用 Wilson，均值用正态近似，组间差按种子配对。", ""]
    if S["targets"]:
        L += ["## 目标", "", "| 目标 | 区间要求 | 结果 | 95% 区间 | 判定 | 证据 |", "|---|---|---|---|---|---|"]
        for t in S["targets"]:
            L.append(f"| {t['target']} | {t['band']}{'（整段区间）' if t['strict'] else ''} | {t['value']} | [{t['lo']}, {t['hi']}] | "
                     f"{'命中' if t['ok'] else '未命中'} | {t['strength']} |")
        L.append("")
    L += ["## 各组", "", "| 组 | 局数 | " + " | ".join(S["metrics"]) + " |", "|---|---|" + "---|" * len(S["metrics"])]
    for a in S["arms"]:
        arm = next((x for x in spec.get("arms", []) if x["name"] == a), {})
        what = "；".join(f"{k}={json.dumps(v, ensure_ascii=False)}" for k, v in {**arm.get("patch", {}), **arm.get("config", {})}.items())
        L.append(f"| {a}{'（对照）' if a == S['control'] else ''}{'：' + what if what else ''} | {S['games'][a]} | " +
                 " | ".join(_ci(S["stats"][a][m]) for m in S["metrics"]) + " |")
    L.append("")
    if S["diffs"]:
        L += ["## 与对照组的差", "", "| 组 | 指标 | 差值 | 95% 区间 | 配对 |", "|---|---|---|---|---|"]
        for x in S["diffs"]:
            L.append(f"| {x['arm']} − {x['vs']} | {x['metric']} | {x['diff']} | [{x['lo']}, {x['hi']}] | {'按种子' if x['paired'] else '独立'} |")
        L.append("")
    for a, groups in S.get("clusters", {}).items():
        L += [f"## 分簇：{a}", "", "| 簇 | " + " | ".join(S["metrics"]) + " |", "|---|" + "---|" * len(S["metrics"])]
        for g, st in list(groups.items())[:20]:
            L.append(f"| {g} | " + " | ".join(f"{_ci(st[m])}（{st[m]['n']}）" for m in S["metrics"]) + " |")
        L.append("")
    if S["errors"]:
        L += [f"**{S['errors']} 局报错**：", ""] + [f"- {e}" for e in S["error_samples"]] + [""]
    L += [f"原始数据 `results.jsonl`（每局一行），汇总 `summary.json`。复现：回滚到快照 {snap} 后 `experiment_run name={S['experiment']}`。"]
    return "\n".join(L) + "\n"


def _resolve(project, ref):
    """'EXP-01' (latest done), 'EXP-01@prev' (the one before), 'EXP-01/<stamp>', or a run folder."""
    p = Path(ref)
    if p.is_absolute() and (p / "summary.json").exists():
        return p
    name, _, which = ref.replace("/", "@").partition("@")
    done = [r for r in list_runs(project, name) if r.get("status") == "done"]
    if not done:
        raise ValueError(f"实验 {name} 还没有跑完的运行")
    if which in ("", "last", "latest"):
        return Path(done[-1]["dir"])
    if which == "prev":
        if len(done) < 2:
            raise ValueError(f"实验 {name} 只跑过一次")
        return Path(done[-2]["dir"])
    for r in done:
        if r["stamp"] == which:
            return Path(r["dir"])
    raise ValueError(f"找不到 {ref}")


def compare(project, a, b):
    """b − a for every arm and metric both runs have (a = before, b = after)."""
    da, db = _resolve(project, a), _resolve(project, b)
    load = lambda d: [json.loads(l) for l in (d / "results.jsonl").read_text().splitlines() if l.strip()]
    Sa, Sb = json.loads((da / "summary.json").read_text()), json.loads((db / "summary.json").read_text())
    Ma, Mb = json.loads((da / "run.json").read_text()), json.loads((db / "run.json").read_text())
    ra, rb = load(da), load(db)
    rows = []
    for arm in [x for x in Sb["arms"] if x in Sa["arms"]]:
        for m in [x for x in Sb["metrics"] if x in Sa["metrics"]]:
            d = diff([r for r in rb if r["arm"] == arm and "error" not in r], [r for r in ra if r["arm"] == arm and "error" not in r], m)
            st_a, st_b = Sa["stats"][arm][m], Sb["stats"][arm][m]
            sig = d["lo"] is not None and (d["lo"] > 0 or d["hi"] < 0)
            rows.append({"arm": arm, "metric": m, "before": st_a["mean"], "after": st_b["mean"], **d, "significant": sig})
    tchg = []
    ta = {t["target"]: t for t in Sa.get("targets", [])}
    for t in Sb.get("targets", []):
        if t["target"] in ta and ta[t["target"]]["ok"] != t["ok"]:
            tchg.append(f"{t['target']}：{'命中 → 未命中' if not t['ok'] else '未命中 → 命中'}")
    out = {"a": str(da), "b": str(db), "experiment": Sb["experiment"], "same_build": Ma["build_hash"] == Mb["build_hash"],
           "snapshots": [Ma.get("snapshot"), Mb.get("snapshot")], "rows": rows, "target_changes": tchg}
    L = [f"快照 {Ma.get('snapshot')} → {Mb.get('snapshot')} · 构建 {Ma['build_hash']} → {Mb['build_hash']}", "",
         f"# 实验对比 {Sb['experiment']}：{Ma['stamp']} → {Mb['stamp']}", "",
         ("两次的游戏数据和代码相同（差异只来自规格或随机）。" if out["same_build"] else "两次之间游戏数据或代码改过。"), ""]
    if tchg:
        L += ["目标变化：" + "；".join(tchg), ""]
    L += ["| 组 | 指标 | 之前 | 之后 | 差值 | 95% 区间 | 显著 |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['arm']} | {r['metric']} | {r['before']} | {r['after']} | {r['diff']} | [{r['lo']}, {r['hi']}] | {'是' if r['significant'] else '否'} |")
    f = da.parent / f"compare-{Ma['stamp']}-vs-{Mb['stamp']}.md"
    f.write_text("\n".join(L) + "\n")
    out["report"] = str(f)
    return out


# ----------------------------------------------------------------- tools

def _short(S):
    parts = []
    for a in S["arms"]:
        parts.append(f"{a}：" + "，".join(f"{m} {_ci(S['stats'][a][m])}" for m in S["metrics"]))
    return "；".join(parts)


@tool("experiment_run", "Run a game experiment (```sim block with kind=game in the design docs, web projects): plays the "
      "real game logic with bots over many seeds per arm (arms = data patches / bot configs), in parallel Node processes, "
      "and writes experiments/<name>/<stamp>/ with results.jsonl, summary.json and REPORT.md (Wilson / mean 95% intervals, "
      "cluster-robust intervals, paired differences vs the control arm, target verdicts, the snapshot id it ran on). The "
      "same seeds give the same bytes with any number of processes. Stopped runs (max_seconds, STOP file) continue with "
      "resume=true. Without name: list the experiments and their last runs. See skill gameforge-experiment.",
      {"project": PROJ, "name": {"type": "string", "description": "experiment name, e.g. EXP-01"},
       "seeds": {"type": "integer", "description": "games per arm (default: the spec's seeds)"},
       "procs": {"type": "integer", "description": "parallel Node processes (default: half the cores, at most 4)"},
       "resume": {"type": "boolean", "default": False, "description": "continue the last stopped run"},
       "max_seconds": {"type": "number", "description": "stop (resumable) after this long"},
       "note": {"type": "string", "description": "why this run (goes into run.json)"}})
def t_run(args):
    project = args.get("project", "")
    name = args.get("name")
    if not name:
        return t_list(args)
    r = run(project, name, seeds=args.get("seeds"), procs=args.get("procs"), resume=args.get("resume", False),
            max_seconds=args.get("max_seconds"), note=args.get("note", ""))
    if r["status"] != "done":
        return {**r, "check": {"passed": False, "items": [{"check": f"实验 {name}", "ok": False,
                                                                "detail": f"停在 {r['done']}/{r['total']} 局，可续跑"}]}}
    S = r["summary"]
    rep = Report(f"experiment:{name}")
    for t in S["targets"]:
        rep.check(t["target"], t["ok"], f"{t['value']} [{t['lo']}, {t['hi']}] 要求 {t['band']}，证据{t['strength']}")
    if S["errors"]:
        rep.check("没有报错的局", False, "；".join(S["error_samples"]))
    return {"status": "done", "passed": S["passed"], "report": str(Path(r["dir"]) / "REPORT.md"), "dir": r["dir"],
            "snapshot": r["meta"].get("snapshot"), "seconds": r["meta"]["seconds"], "stats": _short(S),
            "targets": S["targets"], "diffs": S["diffs"], "check": rep.dict(), "check_text": rep.text()}


@tool("experiment_list", "List the game experiments of a project (```sim kind=game blocks) with their hypothesis and "
      "their last runs (status, verdict, snapshot).", {"project": PROJ})
def t_list(args):
    project = args.get("project", "")
    out = []
    for s in specs(project):
        runs = list_runs(project, s["name"])
        out.append({"name": s["name"], "title": s.get("title", ""), "hypothesis": s.get("hypothesis", ""), "doc": s.get("doc"),
                    "entry": s.get("entry"), "problems": validate(s),
                    "runs": [{k: r.get(k) for k in ("stamp", "status", "passed", "done", "total", "snapshot", "seconds")} for r in runs[-5:]]})
    return {"experiments": out}


@tool("experiment_compare", "Compare two runs of an experiment (before/after a change): per arm and metric the "
      "difference with a 95% interval (paired by seed), whether it is significant, which targets flipped, and whether the "
      "game build changed. a/b: 'EXP-01@prev' and 'EXP-01' (latest), or 'EXP-01/<stamp>'.",
      {"project": PROJ, "a": {"type": "string", "description": "the earlier run (default <name>@prev)"},
       "b": {"type": "string", "description": "the later run (default <name>, the latest)"},
       "name": {"type": "string", "description": "experiment name, when a/b are left out"}}, [])
def t_compare(args):
    project = args.get("project", "")
    n = args.get("name")
    a = args.get("a") or (f"{n}@prev" if n else None)
    b = args.get("b") or n
    if not a or not b:
        raise ValueError("给 name，或 a 和 b")
    return compare(project, a, b)
