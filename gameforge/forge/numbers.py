"""Numbers module (数值设计): keep every number table of a game in the design docs, generate columns from curves, check
them, and run rhythm/pacing simulations — for any genre, Godot or web.

Everything lives in the design docs (Markdown), next to the ```data blocks that design_export already ships to
godot/data/<table>.json (and the web build copies from there), so the game never needs new runtime code:

  ```data table=levels key=level        rows (JSON list or CSV), as before
  ```schema table=levels                 column rules: {"xp": {"type": "int", "min": 1, "monotonic": "inc"},
                                                         "reward": {"ref": "items"}, "rarity": {"enum": ["R", "SR"]}}
  ```curve table=levels column=xp        a generator: {"key": "level", "x": [1, 30], "expr": "100*x**1.5", "nice": 2}
  ```sim name=leveling kind=progression  a simulation spec with its targets (kinds below)
  ```sim name=EXP-01 kind=game           an experiment that plays the real game logic (forge/experiment.py)

Simulation kinds: progression (level/XP pacing by player profile), economy (sources, sinks, converters, upkeep, snowball
upgrades — a Machinations-style resource flow, Monte Carlo), gacha (tiers, soft/hard pity, featured 50/50 + guarantee:
exact distribution by Markov chain + Monte Carlo cross-check), drops (weighted loot, bad-luck protection, runs to
collect), combat (stat duels from a damage formula: TTK, win-rate matrix, cost efficiency, dominant units), pacing
(intensity / difficulty curve over levels vs a power curve: trend, jumps, relief beats, final peak).

Expressions are a small safe subset of Python (numbers, + - * / // % **, comparisons, and/or, x if c else y, row fields
like a.atk) with functions min max abs round floor ceil sqrt log log2 log10 exp pow clamp lerp sum len int float and
T(table, id, column) to read another table.
"""
import ast
import csv
import functools
import io
import json
import math
import re
from pathlib import Path

import numpy as np

from .core import WORKSHOP, Report
from .tools import tool, PROJ

# ----------------------------------------------------------------- safe expressions


class Row(dict):
    """Row with attribute access for expressions (a.atk)."""
    def __getattr__(self, k):
        try:
            return self[k]
        except KeyError:
            raise NameError(f"字段 {k} 不存在") from None


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


FUNCS = {"min": min, "max": max, "abs": abs, "round": round, "floor": math.floor, "ceil": math.ceil, "sqrt": math.sqrt,
         "log": math.log, "log2": math.log2, "log10": math.log10, "exp": math.exp, "pow": pow, "clamp": _clamp,
         "lerp": lambda a, b, t: a + (b - a) * t, "sum": sum, "len": len, "int": int, "float": float}
_BIN = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b,
        ast.Div: lambda a, b: a / b, ast.FloorDiv: lambda a, b: a // b, ast.Mod: lambda a, b: a % b}
_CMP = {ast.Lt: lambda a, b: a < b, ast.LtE: lambda a, b: a <= b, ast.Gt: lambda a, b: a > b,
        ast.GtE: lambda a, b: a >= b, ast.Eq: lambda a, b: a == b, ast.NotEq: lambda a, b: a != b,
        ast.In: lambda a, b: a in b, ast.NotIn: lambda a, b: a not in b}


@functools.lru_cache(maxsize=512)
def _parse(expr):
    return ast.parse(str(expr).strip(), mode="eval").body


def ev(expr, env=None):
    """Evaluate a number expression. Plain numbers pass straight through."""
    if isinstance(expr, (int, float)) and not isinstance(expr, bool):
        return expr
    return _ev(_parse(expr), env or {})


def _ev(n, env):
    t = type(n)
    if t is ast.Constant:
        return n.value
    if t is ast.Name:
        if n.id in env:
            return env[n.id]
        if n.id in FUNCS:
            return FUNCS[n.id]
        if n.id in ("pi", "e"):
            return getattr(math, n.id)
        raise NameError(f"未知名字 {n.id}")
    if t is ast.BinOp:
        a, b = _ev(n.left, env), _ev(n.right, env)
        if type(n.op) is ast.Pow:
            if abs(b) > 64:
                raise ValueError("指数过大")
            return a ** b
        f = _BIN.get(type(n.op))
        if not f:
            raise ValueError(f"不支持的运算 {type(n.op).__name__}")
        return f(a, b)
    if t is ast.UnaryOp:
        v = _ev(n.operand, env)
        return -v if type(n.op) is ast.USub else (+v if type(n.op) is ast.UAdd else (not v))
    if t is ast.BoolOp:
        vals = [_ev(v, env) for v in n.values]
        return all(vals) if type(n.op) is ast.And else any(vals)
    if t is ast.Compare:
        left = _ev(n.left, env)
        for op, c in zip(n.ops, n.comparators):
            right = _ev(c, env)
            if not _CMP[type(op)](left, right):
                return False
            left = right
        return True
    if t is ast.IfExp:
        return _ev(n.body, env) if _ev(n.test, env) else _ev(n.orelse, env)
    if t is ast.Call:
        f = _ev(n.func, env)
        if not callable(f) or n.keywords:
            raise ValueError("只能调用内置函数")
        return f(*[_ev(a, env) for a in n.args])
    if t is ast.Attribute:
        v = _ev(n.value, env)
        if not isinstance(v, dict):
            raise ValueError(f"{n.attr} 前面不是一行数据")
        if n.attr not in v:
            raise NameError(f"字段 {n.attr} 不存在")
        return v[n.attr]
    if t is ast.Subscript:
        return _ev(n.value, env)[_ev(n.slice, env)]
    if t in (ast.List, ast.Tuple):
        return [_ev(x, env) for x in n.elts]
    raise ValueError(f"表达式里不允许 {t.__name__}")


def nice(v, digits=2):
    """Designer-friendly rounding to `digits` significant figures (1234 -> 1200)."""
    if v == 0 or not math.isfinite(v):
        return v
    p = 10 ** (math.floor(math.log10(abs(v))) - digits + 1)
    r = round(v / p) * p
    return int(r) if p >= 1 else round(r, 6)


# ----------------------------------------------------------------- doc blocks

BLOCK = re.compile(r"```(data|schema|curve|sim)([^\n]*)\n(.*?)```", re.S)


def ddir(project):
    return WORKSHOP / "projects" / project / "design"


def _attrs(s):
    return dict(re.findall(r"(\w+)=([\w\-\.]+)", s))


def _rows(raw):
    raw = raw.strip()
    try:
        return json.loads(raw), "json"
    except json.JSONDecodeError:
        from .design import _num
        return [{k.strip(): _num(v.strip()) for k, v in r.items()} for r in csv.DictReader(io.StringIO(raw))], "csv"


def scan(project):
    """Every block of every design doc: tables (with source doc and format), schemas, curves, sims."""
    out = {"tables": {}, "schemas": {}, "curves": [], "sims": [], "experiments": [], "errors": []}
    for p in sorted(ddir(project).rglob("*.md")):
        if p.name in ("INDEX.md", "CHANGELOG.md"):
            continue
        txt = p.read_text()
        did = (re.search(r"^id:\s*(\S+)", txt, re.M) or [None, p.stem])[1]
        for m in BLOCK.finditer(txt):
            kind, a, raw = m.group(1), _attrs(m.group(2)), m.group(3)
            try:
                if kind == "data":
                    if not a.get("table"):
                        continue
                    rows, fmt = _rows(raw)
                    t = out["tables"].setdefault(a["table"], {"rows": [], "key": a.get("key", "id"), "docs": [], "fmt": fmt,
                                                              "raw": a.get("mode") == "raw"})
                    t["docs"].append(did)
                    t["path"] = str(p)
                    if isinstance(rows, list):
                        t["rows"] += rows
                    else:
                        t["rows"], t["raw"] = rows, True
                else:
                    spec = json.loads(raw)
                    if kind == "schema":
                        out["schemas"][a.get("table")] = spec
                    elif kind == "curve":
                        out["curves"].append({**spec, "table": a.get("table"), "column": a.get("column"), "doc": did, "path": str(p)})
                    elif a.get("kind", spec.get("kind")) == "game":     # a game experiment (forge/experiment.py)
                        out["experiments"].append({**spec, "name": a.get("name", f"EXP-{len(out['experiments']) + 1:02d}"),
                                                   "kind": "game", "doc": did, "path": str(p)})
                    else:
                        out["sims"].append({**spec, "name": a.get("name", f"sim{len(out['sims']) + 1}"),
                                            "kind": a.get("kind", spec.get("kind")), "doc": did})
            except json.JSONDecodeError as e:
                out["errors"].append(f"{did} 的 {kind} 块不是合法 JSON：{e}")
    return out


def _dump_rows(rows, fmt, key):
    if fmt == "csv":
        cols = []
        for r in rows:
            cols += [k for k in r if k not in cols]
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v) for k, v in r.items()})
        return buf.getvalue()
    return "[\n" + ",\n".join(" " + json.dumps(r, ensure_ascii=False) for r in rows) + "\n]\n"


def write_table(project, table, rows, key="id", doc=None, title=None):
    """Replace the rows of a ```data table=<table> block (format kept); create the block or a DATA-<TABLE> doc if missing."""
    S = scan(project)
    t = S["tables"].get(table)
    if t and len(t["docs"]) > 1:
        raise ValueError(f"表 {table} 分散在 {t['docs']} 多篇文稿里，请合并后再用工具改")
    if t:
        path, fmt = Path(t["path"]), t["fmt"]
    else:
        path, fmt = _doc_path(project, doc, table, title), "json"
    txt = path.read_text()
    pat = re.compile(r"```data([^\n]*table=" + re.escape(table) + r"(?![\w\-])[^\n]*)\n(.*?)```", re.S)
    body = _dump_rows(rows, fmt, key)
    if pat.search(txt):
        txt = pat.sub(lambda m: f"```data{m.group(1)}\n{body}```", txt, count=1)
    else:
        txt = txt.rstrip() + f"\n\n```data table={table} key={key}\n{body}```\n"
    path.write_text(txt)
    return path


def _doc_path(project, doc, table, title=None):
    """The doc that should hold a new block: an existing doc by id, else a new content doc DATA-<TABLE>."""
    if doc:
        for p in ddir(project).rglob("*.md"):
            if re.search(rf"^id:\s*{re.escape(doc)}\s*$", p.read_text(), re.M):
                return p
    did = doc or f"DATA-{table.upper().replace('_', '-')}"
    p = ddir(project) / "content" / f"{did.lower()}.md"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"---\nid: {did}\ntype: content\ntitle: {title or table + ' 数值表'}\nstatus: draft\nowner: Claude\n"
                     f"links: [BAL-NUMBERS]\nrefs: []\n---\n\n# {title or table + ' 数值表'}\n\n## 概述\n\n"
                     f"{table} 表由数值模块维护，曲线和校验规则写在本篇，模拟结果见 [[BAL-NUMBERS]]。\n\n## 清单\n\n见下方数据块。\n")
    return p


def put_block(path, kind, attrs, spec, match_attrs):
    """Insert or replace a ```<kind> block whose attrs contain all of match_attrs."""
    path = Path(path)
    txt = path.read_text()
    head = " ".join(f"{k}={v}" for k, v in attrs.items())
    new = f"```{kind} {head}\n{json.dumps(spec, ensure_ascii=False, indent=1)}\n```"
    for m in re.finditer(r"```" + kind + r"([^\n]*)\n(.*?)```", txt, re.S):
        a = _attrs(m.group(1))
        if all(a.get(k) == str(v) for k, v in match_attrs.items()):
            txt = txt[:m.start()] + new + txt[m.end():]
            break
    else:
        txt = txt.rstrip() + "\n\n" + new + "\n"
    path.write_text(txt)


# ----------------------------------------------------------------- curves

PRESETS = {
    "linear": ("{a} + {b}*(x-{x0})", {"a": 0, "b": 1, "x0": 1}),
    "power": ("{a}*x**{b} + {c}", {"a": 1, "b": 1.5, "c": 0}),
    "exp": ("{a}*{b}**(x-{x0})", {"a": 1, "b": 1.15, "x0": 1}),
    "logistic": ("{lo} + ({hi}-{lo})/(1+exp(-{k}*(x-{mid})))", {"lo": 0, "hi": 100, "k": 0.5, "mid": 10}),
    "poly": (None, {"coef": [0, 1]}),
    "points": (None, {"points": [[1, 1], [10, 10]], "mode": "linear"}),
}


def curve_expr(c):
    if c.get("expr"):
        return c["expr"]
    kind = c.get("preset", "linear")
    if kind not in PRESETS:
        raise ValueError(f"未知曲线 {kind}，可选 {list(PRESETS)} 或 expr")
    tpl, dflt = PRESETS[kind]
    p = {**dflt, **c.get("params", {})}
    if kind == "poly":
        return " + ".join(f"{a}*x**{i}" for i, a in enumerate(p["coef"]))
    if kind == "points":
        return None
    return tpl.format(**p)


def curve_values(c, xs=None):
    lo, hi = c.get("x", [1, 10])
    step = c.get("step", 1)
    xs = xs if xs is not None else list(np.arange(lo, hi + step / 2, step))
    xs = [int(x) if float(x).is_integer() else float(x) for x in xs]
    if c.get("preset") == "points" and not c.get("expr"):
        p = {**PRESETS["points"][1], **c.get("params", {})}
        px, py = zip(*sorted(p["points"]))
        if p["mode"] == "geometric":
            vals = list(np.exp(np.interp(xs, px, np.log(np.maximum(py, 1e-9)))))
        else:
            vals = list(np.interp(xs, px, py))
    else:
        e = curve_expr(c)
        vals = [ev(e, {"x": x}) for x in xs]
    out = []
    for v in vals:
        v = float(v)
        if c.get("nice"):
            v = nice(v, int(c["nice"]))
        if "round" in c:
            v = round(v, int(c["round"]))
            v = int(v) if int(c["round"]) == 0 else v
        elif float(v).is_integer():
            v = int(v)
        out.append(v)
    return xs, out


def apply_curve(rows, c, key):
    xs, vals = curve_values(c)
    idx = {r.get(key): r for r in rows}
    for x, v in zip(xs, vals):
        r = idx.get(x)
        if r is None:
            r = {key: x}
            if key != "id":
                r["id"] = x
            rows.append(r)
            idx[x] = r
        r[c["column"]] = v
    rows.sort(key=lambda r: (r.get(key) is None, r.get(key) if isinstance(r.get(key), (int, float)) else 0))
    return rows


# ----------------------------------------------------------------- checks

TYPES = {"int": lambda v: isinstance(v, int) and not isinstance(v, bool),
         "float": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
         "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
         "str": lambda v: isinstance(v, str), "bool": lambda v: isinstance(v, bool),
         "list": lambda v: isinstance(v, list), "dict": lambda v: isinstance(v, dict)}


def check_tables(S, rep=None):
    rep = rep or Report("numbers")
    tables, warns = S["tables"], []
    rep.check("数值块都是合法 JSON", not S["errors"], "；".join(S["errors"][:5]))
    dup = []
    for name, t in tables.items():
        if t["raw"] or not isinstance(t["rows"], list):
            continue
        keys = [r.get(t["key"]) for r in t["rows"] if isinstance(r, dict)]
        d = sorted({str(k) for k in keys if keys.count(k) > 1})
        if d:
            dup.append(f"{name}: {', '.join(d)}")
    rep.check("每张表的主键不重复", not dup, "；".join(dup))
    bad = []
    for name, sch in S["schemas"].items():
        t = tables.get(name)
        if not t:
            bad.append(f"规则写给了不存在的表 {name}")
            continue
        rows = t["rows"] if isinstance(t["rows"], list) else []
        for col, rule in sch.items():
            vals = [(r.get(t["key"]), r.get(col)) for r in rows]
            for k, v in vals:
                if v is None:
                    if rule.get("required", True):
                        bad.append(f"{name}.{k} 缺 {col}")
                    continue
                vs = v if isinstance(v, list) and rule.get("type") != "list" else [v]
                for x in vs:
                    ty = rule.get("type")
                    if ty and not TYPES.get(ty, lambda _: True)(x):
                        bad.append(f"{name}.{k}.{col}={x!r} 不是 {ty}")
                    if isinstance(x, (int, float)) and not isinstance(x, bool):
                        if "min" in rule and x < rule["min"]:
                            bad.append(f"{name}.{k}.{col}={x} < {rule['min']}")
                        if "max" in rule and x > rule["max"]:
                            bad.append(f"{name}.{k}.{col}={x} > {rule['max']}")
                    if "enum" in rule and x not in rule["enum"]:
                        bad.append(f"{name}.{k}.{col}={x!r} 不在 {rule['enum']}")
                    if "ref" in rule:
                        rt, _, rc = str(rule["ref"]).partition(".")
                        target = tables.get(rt)
                        ok_keys = {r.get(rc or target["key"]) for r in target["rows"]} if target and isinstance(target["rows"], list) else set()
                        if x not in ok_keys and str(x) not in {str(o) for o in ok_keys}:
                            bad.append(f"{name}.{k}.{col}={x!r} 在 {rule['ref']} 里找不到")
            mono = rule.get("monotonic")
            seq = [v for _, v in vals if isinstance(v, (int, float))]
            if mono and len(seq) > 1:
                diffs = np.diff(seq)
                if (mono == "inc" and (diffs < 0).any()) or (mono == "dec" and (diffs > 0).any()) or \
                        (mono == "strict_inc" and (diffs <= 0).any()):
                    i = int(np.argmax(diffs < 0 if mono != "dec" else diffs > 0))
                    bad.append(f"{name}.{col} 不是{'递增' if 'inc' in mono else '递减'}（第 {i + 1}→{i + 2} 行 {seq[i]}→{seq[i + 1]}）")
    rep.check("数值规则（类型、范围、枚举、跨表引用、单调）全部满足", not bad, "；".join(bad[:10]) + (f" 等 {len(bad)} 处" if len(bad) > 10 else ""))
    drift = []
    for c in S["curves"]:
        t = tables.get(c["table"])
        if not t:
            drift.append(f"曲线指向不存在的表 {c['table']}")
            continue
        key = c.get("key", t["key"])
        xs, vals = curve_values(c)
        idx = {r.get(key): r for r in t["rows"]}
        off = [f"{x}:{idx.get(x, {}).get(c['column'])}≠{v}" for x, v in zip(xs, vals) if idx.get(x, {}).get(c["column"]) != v]
        if off:
            drift.append(f"{c['table']}.{c['column']} 有 {len(off)} 格和曲线不一致（{', '.join(off[:3])}）")
    rep.check("由曲线生成的列和曲线一致", not drift, "；".join(drift) + ("。用 numbers_curve apply=true 重新生成，或改曲线" if drift else ""))
    # soft warnings: outliers along ordered numeric columns (Theil-Sen fit of log value, residual > x2)
    curved = {(c["table"], c["column"]) for c in S["curves"]}
    for name, t in tables.items():
        rows = t["rows"] if isinstance(t["rows"], list) else []
        if len(rows) < 6 or not all(isinstance(r, dict) for r in rows):
            continue
        cols = {k for r in rows for k, v in r.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
        for col in sorted(cols - {t["key"], "id"}):
            if (name, col) in curved:
                continue
            y = np.array([r.get(col) if isinstance(r.get(col), (int, float)) else np.nan for r in rows], dtype=float)
            if np.isnan(y).any() or (y <= 0).any() or len(set(y)) < 4:
                continue
            ly = np.log(y)
            best = None
            for x in (np.arange(len(y), dtype=float), np.log(np.arange(1, len(y) + 1, dtype=float))):   # exp-like and power-like trends
                sl = np.median([(ly[j] - ly[i]) / (x[j] - x[i]) for i in range(len(y)) for j in range(i + 1, len(y))])
                r_ = ly - (np.median(ly - sl * x) + sl * x)
                if best is None or np.median(np.abs(r_)) < np.median(np.abs(best)):
                    best = r_
            res = best
            for i in np.where(np.abs(res) > math.log(2))[0]:
                warns.append(f"{name}.{rows[i].get(t['key'])}.{col}={y[i]:g} 偏离整列趋势 ×{math.exp(res[i]):.1f}")
            types = {type(r.get(col)).__name__ for r in rows if col in r}
            if "str" in types:
                warns.append(f"{name}.{col} 混有文字和数字")
    return rep, warns


# ----------------------------------------------------------------- simulations

def _profiles(spec, default):
    return spec.get("profiles") or default


def _table_rows(spec, S, key="table"):
    if isinstance(spec.get(key), str):
        t = S["tables"].get(spec[key])
        if not t:
            raise ValueError(f"模拟引用的表 {spec[key]} 不存在")
        rows = t["rows"]
        if isinstance(rows, dict):           # raw table holding one list, e.g. {"rooms": [...]}
            rows = next((v for v in rows.values() if isinstance(v, list)), [])
        return [Row(r) for r in rows if isinstance(r, dict)]
    return [Row(r) for r in spec.get("rows", [])]


def _band(rep, label, v, band, fmt="{:.2f}"):
    if band is None:
        return
    lo, hi = band
    rep.check(f"{label} 在 {lo}–{hi}", lo <= v <= hi, fmt.format(v))


def _tenv(S):
    def T(table, rid, col=None):
        t = S["tables"].get(table)
        if t and isinstance(t["rows"], dict):          # raw table: T("meta", "shards_per_room")
            v = t["rows"].get(rid)
            return v if col is None else v[col]
        for r in (t or {}).get("rows", []):
            if str(r.get(t["key"])) == str(rid) or str(r.get("id")) == str(rid):
                return r if col is None else r.get(col)
        raise KeyError(f"T({table}, {rid}, {col}) 找不到")

    def tsum(table, ids, col):
        """Sum a column over a list of ids (ids not in the table count 0): tsum('enemies', r.enemies, 'hp')."""
        t = S["tables"].get(table) or {"rows": [], "key": "id"}
        idx = {str(r.get(t["key"])): r for r in t["rows"] if isinstance(r, dict)}
        return sum(float(idx[str(i)].get(col, 0) or 0) for i in ids if str(i) in idx)

    def cells(r):
        """Legend values of every character in a room layout: cells(r) -> ['slime', 'slime', 'bat', ...]."""
        lay = r.get("layout", [])
        lay = lay.splitlines() if isinstance(lay, str) else lay
        leg = r.get("legend", {})
        return [leg[c] for row in lay for c in row if c in leg]
    return {"T": T, "tsum": tsum, "cells": cells}


def sim_progression(spec, S, rng):
    """Level / XP pacing: time per level from need(x)/income(x), Monte-Carlo days to cap per player profile."""
    tg, base = spec.get("targets", {}), _tenv(S)
    lo, hi = spec.get("x", [1, 20])
    if "need" in spec and isinstance(spec["need"], dict):
        rows = _table_rows(spec["need"], S)
        k, col = spec["need"].get("key", "level"), spec["need"]["col"]
        need = {r[k]: float(r[col]) for r in rows if k in r and col in r}
        xs = [x for x in range(lo, hi) if x in need]
    else:
        xs = list(range(lo, hi))
        need = {x: float(ev(spec["need_expr"], {**base, "x": x})) for x in xs}
    inc = {x: float(ev(spec["income_expr"], {**base, "x": x})) for x in xs}     # XP per hour at level x
    mins = np.array([need[x] / inc[x] * 60 for x in xs])
    ratio = mins[1:] / np.maximum(mins[:-1], 1e-9) if len(mins) > 1 else np.array([1.0])
    sess_h = spec.get("session_minutes", 30) / 60
    var = spec.get("variance", 0.25)
    prof = _profiles(spec, {"轻度": {"hours_per_day": 0.5, "eff": 0.75}, "普通": {"hours_per_day": 1.0, "eff": 1.0},
                            "核心": {"hours_per_day": 3.0, "eff": 1.2}})
    runs = spec.get("runs", 300)
    days = {}
    for pn, p in prof.items():
        out = []
        for _ in range(runs):
            sessions = 0
            for x in xs:
                left = need[x]
                while left > 0 and sessions < 100000:
                    left -= inc[x] * p.get("eff", 1) * sess_h * rng.lognormal(-var * var / 2, var)
                    sessions += 1
            out.append(sessions * sess_h / p.get("hours_per_day", 1))
        days[pn] = {"p10": float(np.percentile(out, 10)), "p50": float(np.median(out)), "p90": float(np.percentile(out, 90))}
    rep = Report(spec["name"])
    if "minutes_per_level" in tg:
        a, b = tg["minutes_per_level"]
        bad = [f"Lv{x} {m:.0f}" for x, m in zip(xs, mins) if not a <= m <= b]
        rep.check(f"每级耗时在 {a}–{b} 分钟", not bad, "、".join(bad[:6]) or f"{mins.min():.0f}–{mins.max():.0f} 分钟")
    if "max_step_ratio" in tg:
        i = int(np.argmax(ratio))
        rep.check(f"相邻两级耗时比不超过 {tg['max_step_ratio']}", ratio.max() <= tg["max_step_ratio"],
                  f"最大 ×{ratio.max():.2f}（Lv{xs[i]}→Lv{xs[i + 1] if i + 1 < len(xs) else xs[i]}）")
    for pn, band in (tg.get("days_to_cap") or {}).items():
        if pn in days:
            _band(rep, f"{pn}玩家满级天数（中位）", days[pn]["p50"], band, "{:.1f} 天")
    sug = []
    if "minutes_per_level" in tg:
        a, b = tg["minutes_per_level"]
        slow = [x for x, m in zip(xs, mins) if m > b]
        fast = [x for x, m in zip(xs, mins) if m < a]
        if slow:
            sug.append(f"Lv{slow[0]} 起升级太慢：把需求曲线的指数调低，或让收益随等级多涨一点（income_expr 的系数）。")
        if fast:
            sug.append(f"Lv{fast[0]} 等前期升级太快：给需求曲线加常数项，或降低前期收益。")
    if "max_step_ratio" in tg and ratio.max() > tg["max_step_ratio"]:
        sug.append("有一级突然变难：检查该级需求是否手填了跳变值，改用曲线生成。")
    total_h = mins.sum() / 60
    md = "| 等级 | 需求 | 每小时收益 | 耗时（分钟） |\n| --- | --- | --- | --- |\n" + \
         "\n".join(f"| {x} | {need[x]:g} | {inc[x]:g} | {m:.1f} |" for x, m in zip(xs, mins)) + \
         "\n\n| 玩家 | 每天小时 | 效率 | 满级天数 p10 / 中位 / p90 |\n| --- | --- | --- | --- |\n" + \
         "\n".join(f"| {pn} | {p.get('hours_per_day', 1)} | {p.get('eff', 1)} | {days[pn]['p10']:.1f} / {days[pn]['p50']:.1f} / {days[pn]['p90']:.1f} |" for pn, p in prof.items())
    chart = {"kind": "lines", "title": f"{spec['name']}: minutes per level", "x": xs, "series": {"分钟/级": list(mins)}}
    return {"rep": rep, "md": md, "summary": f"总计 {total_h:.1f} 小时（效率 1）；" + "，".join(f"{k} 中位 {v['p50']:.1f} 天" for k, v in days.items()),
            "data": {"minutes": dict(zip(map(str, xs), mins.round(2).tolist())), "days": days}, "sug": sug, "chart": chart}


def sim_economy(spec, S, rng):
    """Machinations-style resource flow over sessions: sources, upkeep, converters, sinks with growing prices and
    snowball effects, a purchase policy, Monte Carlo by player profile."""
    tg, base = spec.get("targets", {}), _tenv(S)
    N, runs = spec.get("sessions", 60), spec.get("runs", 200)
    sinks = spec.get("sinks", [])
    st = spec.get("sinks_table")
    if st:                                   # {"table": "items", "cost_col": "price", "res": "coin", "max": 1, "where": "r.kind == 'shop'"}
        st = {"table": st} if isinstance(st, str) else st
        for r in _table_rows({"table": st["table"]}, S):
            if st.get("where") and not ev(st["where"], {**base, "r": r, **r}):
                continue
            sinks.append({"id": str(r.get("id")), "cost": {st.get("res", "gold"): r.get(st.get("cost_col", "cost"), 0)},
                          "max": st.get("max", 1)})
    prof = _profiles(spec, {"新手": {"income": 0.75}, "普通": {"income": 1.0}, "熟练": {"income": 1.3}})
    res_names = sorted(set(spec.get("start", {})) | {s["res"] for s in spec.get("sources", [])} |
                       {k for s in sinks for k in (s.get("cost") or {})})
    focus = spec.get("target_profile") or list(prof)[len(prof) // 2]
    result = {}
    for pn, p in prof.items():
        stock_hist = {r: np.zeros((runs, N)) for r in res_names}
        bought_at = {s["id"]: [] for s in sinks}
        earned_tot, spent_tot, last_income = {r: 0.0 for r in res_names}, {r: 0.0 for r in res_names}, []
        for k in range(runs):
            stock = {r: float(spec.get("start", {}).get(r, 0)) for r in res_names}
            own = {s["id"]: 0 for s in sinks}
            mul = {r: 1.0 for r in res_names}
            done = {}
            inc_last = 0.0
            for s in range(1, N + 1):
                env = {**base, "s": s, "own": lambda i: own.get(i, 0)}
                inc_s = {r: 0.0 for r in res_names}
                for src in spec.get("sources", []):
                    a = float(ev(src["amount"], env)) * p.get("income", 1) * mul[src["res"]]
                    if src.get("var"):
                        a *= max(0.0, rng.normal(1, src["var"]))
                    if src.get("chance") is not None and rng.random() > src["chance"]:
                        a = 0
                    stock[src["res"]] += a
                    inc_s[src["res"]] += a
                    earned_tot[src["res"]] += a
                for up in spec.get("upkeep", []):
                    a = min(stock[up["res"]], float(ev(up["amount"], env)))
                    stock[up["res"]] -= a
                    spent_tot[up["res"]] += a
                for cv in spec.get("converters", []):
                    for _ in range(int(cv.get("max_per_session", 1))):
                        if all(stock.get(r, 0) >= q for r, q in cv["in"].items()):
                            for r, q in cv["in"].items():
                                stock[r] -= q
                            for r, q in cv["out"].items():
                                stock[r] = stock.get(r, 0) + q
                        else:
                            break
                while True:
                    cand = []
                    for i, sk in enumerate(sinks):
                        if own[sk["id"]] >= sk.get("max", 1):
                            continue
                        e2 = {**env, "n": own[sk["id"]]}
                        cost = {r: float(ev(q, e2)) for r, q in (sk.get("cost") or {}).items()}
                        afford = all(stock.get(r, 0) >= q for r, q in cost.items())
                        cand.append((i, sk, cost, afford))
                    if not cand:
                        break
                    if spec.get("policy", "cheapest") == "priority":
                        i, sk, cost, afford = cand[0]
                        if not afford:
                            break
                    else:
                        aff = [c for c in cand if c[3]]
                        if not aff:
                            break
                        i, sk, cost, afford = min(aff, key=lambda c: sum(c[2].values()))
                    for r, q in cost.items():
                        stock[r] -= q
                        spent_tot[r] += q
                    own[sk["id"]] += 1
                    for r, m in (sk.get("effect", {}).get("income_mul") or {}).items():
                        mul[r] = mul.get(r, 1) + m
                    if own[sk["id"]] >= sk.get("max", 1):
                        done[sk["id"]] = s
                for r in res_names:
                    stock_hist[r][k, s - 1] = stock[r]
                inc_last = sum(inc_s.values())
            for sk in sinks:
                bought_at[sk["id"]].append(done.get(sk["id"], math.inf))
            last_income.append(inc_last)
        med = {i: float(np.median(v)) for i, v in bought_at.items()}
        all_done = float(np.median([max(x) for x in zip(*bought_at.values())])) if sinks else 0.0
        main = res_names[0] if res_names else None
        hoard = float(np.median(stock_hist[main][:, -1]) / max(np.median(last_income), 1e-9)) if main else 0.0
        share = {r: spent_tot[r] / earned_tot[r] if earned_tot[r] else 0 for r in res_names}
        result[pn] = {"sink_done": med, "all_done": all_done, "hoard": hoard, "spend_share": share,
                      "stock_p50": {r: np.median(stock_hist[r], axis=0).round(1).tolist() for r in res_names}}
    rep = Report(spec["name"])
    F = result[focus]
    if "all_bought_session" in tg:
        _band(rep, f"{focus}玩家买齐全部消耗点的场次", F["all_done"], tg["all_bought_session"], "{:.0f} 场")
    if "hoard_max" in tg:
        rep.check(f"{focus}玩家结束时存量不超过 {tg['hoard_max']} 场收入（无囤积通胀）", F["hoard"] <= tg["hoard_max"], f"{F['hoard']:.1f} 场")
    if "spend_share" in tg:
        main = res_names[0]
        _band(rep, f"{focus}玩家 {main} 花掉的比例", F["spend_share"][main], tg["spend_share"], "{:.0%}")
    if "order" in tg:
        seq = sorted(F["sink_done"], key=lambda i: F["sink_done"][i])
        rep.check("消耗点按设计顺序完成", seq[:len(tg["order"])] == tg["order"], " → ".join(seq))
    sug = []
    if "all_bought_session" in tg:
        a, b = tg["all_bought_session"]
        if F["all_done"] > b:
            slow = max(F["sink_done"], key=lambda i: F["sink_done"][i])
            sug.append(f"{slow} 最难买齐：降低它的价格成长（cost 里的底数），或提高中后期收入。")
        elif F["all_done"] < a:
            sug.append("消耗点太快买完：后几级价格成长加大，或加一个持续性消耗（upkeep / 消耗品）。")
    if "hoard_max" in tg and F["hoard"] > tg["hoard_max"]:
        sug.append("后期货币堆积：加入可重复购买的消耗点（max 调大）或随场次增长的维护费。")
    md = "| 玩家 | 买齐全部（场） | 期末存量/单场收入 | 花费比例 |\n| --- | --- | --- | --- |\n" + \
         "\n".join(f"| {pn} | {r['all_done']:.0f} | {r['hoard']:.1f} | " + "，".join(f"{k} {v:.0%}" for k, v in r["spend_share"].items()) + " |"
                   for pn, r in result.items()) + \
         "\n\n| 消耗点 | " + " | ".join(f"{pn} 买齐（场）" for pn in result) + " |\n| --- |" + " --- |" * len(result) + "\n" + \
         "\n".join(f"| {sk['id']} | " + " | ".join(f"{result[pn]['sink_done'][sk['id']]:.0f}" for pn in result) + " |" for sk in sinks)
    md = md.replace("inf", "未买齐")
    chart = {"kind": "lines", "title": f"{spec['name']}: median stock per session ({focus})",
             "x": list(range(1, N + 1)), "series": F["stock_p50"]}
    return {"rep": rep, "md": md, "summary": "，".join(f"{pn} 第 {r['all_done']:.0f} 场买齐" for pn, r in result.items()).replace("inf", "∞"),
            "data": {pn: {k: v for k, v in r.items() if k != "stock_p50"} for pn, r in result.items()}, "sug": sug, "chart": chart}


def pity_pmf(base, hard=None, soft_start=None, soft_step=0.0):
    """P(first hit at pull k), k = 1..L, with soft pity (rate rises by soft_step per pull from soft_start) and hard pity."""
    L = hard or int(math.ceil(math.log(1e-7) / math.log(1 - base)))
    pmf, alive = np.zeros(L), 1.0
    for k in range(1, L + 1):
        p = base if not soft_start or k < soft_start else min(1.0, base + soft_step * (k - soft_start + 1))
        if hard and k >= hard:
            p = 1.0
        pmf[k - 1] = alive * p
        alive *= 1 - p
    return pmf


def _q(pmf, q):
    c = np.cumsum(pmf)
    return int(np.searchsorted(c, q * c[-1]) + 1)


def sim_gacha(spec, S, rng):
    """Gacha: exact pulls-to-featured distribution (soft/hard pity, featured share, guarantee after a loss, copies),
    plus a Monte-Carlo run of every tier to confirm effective rates."""
    tg = spec.get("targets", {})
    tiers = spec["tiers"]                       # [{"id": "SSR", "rate": .006, "hard": 90, "soft_start": 74, "soft_step": .06}, ...]
    top = tiers[0]
    one = pity_pmf(top["rate"], top.get("hard"), top.get("soft_start"), top.get("soft_step", 0))
    f, guar = spec.get("featured_share", 1.0), spec.get("guarantee", True)
    if f >= 1:
        feat = one
    elif guar:
        feat = np.zeros(len(one) * 2)
        feat[:len(one)] += f * one
        feat[:2 * len(one) - 1] += (1 - f) * np.convolve(one, one)
    else:
        feat, cur = np.zeros(len(one) * 12), one.copy()
        for k in range(1, 12):
            feat[:len(cur)] += (1 - f) ** (k - 1) * f * cur
            cur = np.convolve(cur, one)[:len(feat)]
    copies = spec.get("copies", 1)
    tot = feat
    for _ in range(copies - 1):
        tot = np.convolve(tot, feat)
    ks = np.arange(1, len(tot) + 1)
    mean = float((ks * tot).sum() / tot.sum())
    e_top = float((np.arange(1, len(one) + 1) * one).sum())
    # Monte Carlo every tier (lower tiers' pity counted independently, top tier wins ties)
    n = spec.get("mc_pulls", 60000)
    cnt = {t["id"]: 0 for t in tiers}
    pity = {t["id"]: 0 for t in tiers}
    for _ in range(n):
        u = rng.random()
        hit, acc = None, 0.0
        for t in tiers:
            k = pity[t["id"]] + 1
            p = t["rate"] if not t.get("soft_start") or k < t["soft_start"] else min(1, t["rate"] + t.get("soft_step", 0) * (k - t["soft_start"] + 1))
            if t.get("hard") and k >= t["hard"]:
                p = 1.0
            if hit is None and (p >= 1 or u < acc + p):
                hit = t["id"]
            acc += p
        hit = hit or "其他"
        for t in tiers:
            pity[t["id"]] = 0 if t["id"] == hit else pity[t["id"]] + 1
        cnt[hit] = cnt.get(hit, 0) + 1
    eff = {k: v / n for k, v in cnt.items()}
    cost = spec.get("cost_per_pull")
    budgets = spec.get("budgets", [])
    cdf = np.cumsum(tot)
    p_budget = {b: float(cdf[min(b, len(cdf)) - 1]) for b in budgets}
    rep = Report(spec["name"])
    _band(rep, f"{top['id']} 综合出率", eff[top["id"]], tg.get("effective_rate"), "{:.2%}")
    _band(rep, f"拿到 {copies} 个限定的中位抽数", _q(tot, .5), tg.get("featured_p50"), "{:.0f} 抽")
    _band(rep, f"拿到 {copies} 个限定的 90% 抽数", _q(tot, .9), tg.get("featured_p90"), "{:.0f} 抽")
    for b, band in (tg.get("budget_chance") or {}).items():
        _band(rep, f"{b} 抽内拿到的概率", float(cdf[min(int(b), len(cdf)) - 1]), band, "{:.0%}")
    if top.get("hard"):
        rep.check("最坏情况有上限（硬保底）", True, f"{len(tot)} 抽必定拿到")
    sug = []
    if tg.get("featured_p90") and _q(tot, .9) > tg["featured_p90"][1]:
        sug.append("非酋太痛：提前软保底起点（soft_start），或加大软保底每抽涨幅（soft_step）。")
    if tg.get("effective_rate") and eff[top["id"]] > tg["effective_rate"][1]:
        sug.append("综合出率偏高：基础概率调低或软保底推后。")
    md = f"""| 指标 | 数值 |
| --- | --- |
| {top['id']} 基础概率 / 综合出率（含保底） | {top['rate']:.2%} / {eff[top['id']]:.2%} |
| 平均每个 {top['id']} 需要 | {e_top:.1f} 抽 |
| 限定占比 / 歪了下次必中 | {f:.0%} / {'是' if guar else '否'} |
| 拿到 {copies} 个限定：平均 / 中位 / 90% / 99% / 最坏 | {mean:.1f} / {_q(tot, .5)} / {_q(tot, .9)} / {_q(tot, .99)} / {len(tot)} 抽 |
""" + (f"| 按单抽 {cost} 算，90% 玩家需要花 | {_q(tot, .9) * cost:,.0f} |\n" if cost else "") + \
        "".join(f"| {b} 抽内拿到的概率 | {v:.1%} |\n" for b, v in p_budget.items()) + \
        "".join(f"| {k} 实测出率 | {v:.2%} |\n" for k, v in eff.items() if k != top["id"])
    m = min(len(tot), _q(tot, .999))
    chart = {"kind": "lines", "title": f"{spec['name']}: P(got featured) by pulls", "x": list(range(1, m + 1)),
             "series": {"cumulative": list(np.cumsum(tot)[:m])}}
    return {"rep": rep, "md": md, "summary": f"{top['id']} 综合 {eff[top['id']]:.2%}，限定中位 {_q(tot, .5)} 抽、90% {_q(tot, .9)} 抽",
            "data": {"effective": eff, "mean": mean, "p50": _q(tot, .5), "p90": _q(tot, .9), "worst": len(tot), "budget": p_budget},
            "sug": sug, "chart": chart}


def sim_drops(spec, S, rng):
    """Weighted loot table: runs to collect a goal (all items or counts), per-item first-drop runs, bad-luck protection."""
    tg, U = spec.get("targets", {}), spec.get("unit", "局")
    if isinstance(spec.get("table"), str):
        rows = _table_rows(spec, S)
        wc = spec.get("weight_col", "weight")
        items = [{"id": r.get("id"), "weight": float(r.get(wc, 0))} for r in rows]
    else:
        items = spec["items"]
    if spec.get("nothing"):
        items = items + [{"id": None, "weight": float(spec["nothing"])}]
    ids = [i["id"] for i in items]
    w = np.array([i["weight"] for i in items], dtype=float)
    p = w / w.sum()
    goal = spec.get("goal", "all")
    goal = {i: 1 for i in ids if i is not None} if goal == "all" else goal
    rolls, runs_n, cap = spec.get("rolls", 1), spec.get("runs", 3000), spec.get("max_runs", 10000)
    pity = spec.get("pity", {})
    need_runs, first = [], {i: [] for i in goal}
    for _ in range(runs_n):
        got, miss, r = {i: 0 for i in goal}, {i: 0 for i in pity}, 0
        while any(got[i] < goal[i] for i in goal) and r < cap:
            r += 1
            for _ in range(rolls):
                forced = next((i for i in pity if miss[i] + 1 >= pity[i]), None)
                d = forced if forced is not None else ids[rng.choice(len(ids), p=p)]
                for i in pity:
                    miss[i] = 0 if d == i else miss[i] + 1
                if d in got:
                    if got[d] == 0:
                        first[d].append(r)
                    got[d] += 1
        need_runs.append(r)
    need_runs = np.array(need_runs)
    rarest = min((i for i in goal), key=lambda i: p[ids.index(i)])
    rep = Report(spec["name"])
    _band(rep, "集齐目标的中位次数", float(np.median(need_runs)), tg.get("runs_p50"), "{:.0f} " + U)
    _band(rep, "集齐目标的 90% 次数", float(np.percentile(need_runs, 90)), tg.get("runs_p90"), "{:.0f} " + U)
    if "min_rate" in tg:
        low = [f"{i} {p[ids.index(i)]:.2%}" for i in goal if p[ids.index(i)] < tg["min_rate"]]
        rep.check(f"每件目标物单次掉率不低于 {tg['min_rate']:.2%}", not low, "、".join(low) or "全部满足")
    sug = []
    if tg.get("runs_p90") and np.percentile(need_runs, 90) > tg["runs_p90"][1]:
        sug.append(f"最后一件总是 {rarest}：给它加保底（pity）或提高权重，比整体加掉率更不影响前期体验。")
    md = "| 物品 | 单次掉率 | 首次掉落中位次数 |\n| --- | --- | --- |\n" + \
         "\n".join(f"| {i if i is not None else '（空）'} | {pp:.2%} | " + (f"{np.median(first[i]):.0f}" if i in first and first[i] else "-") + " |"
                   for i, pp in zip(ids, p)) + \
         f"\n\n每{U}掷 {rolls} 次；集齐目标：中位 {np.median(need_runs):.0f} {U}，90% {np.percentile(need_runs, 90):.0f} {U}，最多 {need_runs.max()} {U}。"
    hist, edges = np.histogram(need_runs, bins=min(40, max(5, len(set(need_runs.tolist())))))
    chart = {"kind": "lines", "title": f"{spec['name']}: runs to complete (histogram)", "x": [int(e) for e in edges[:-1]],
             "series": {"runs": hist.tolist()}}
    return {"rep": rep, "md": md, "summary": f"集齐中位 {np.median(need_runs):.0f} {U}、90% {np.percentile(need_runs, 90):.0f} {U}，最难是 {rarest}",
            "data": {"p50": float(np.median(need_runs)), "p90": float(np.percentile(need_runs, 90)), "rarest": rarest}, "sug": sug, "chart": chart}


def sim_combat(spec, S, rng):
    """Stat duels from a damage formula: one-sided TTK, head-to-head win rates, average win rate, value per cost."""
    tg, base = spec.get("targets", {}), _tenv(S)
    units = _table_rows(spec, S) if spec.get("table") or spec.get("rows") else [Row(u) for u in spec["units"]]
    if spec.get("ids"):
        units = [u for u in units if u.get("id") in spec["ids"]]
    dmg_e = spec.get("damage", "max(1, a.atk*100/(100+(d.armor if 'armor' in d else 0)))")
    int_e = spec.get("interval", "a.interval")
    var, runs, max_t = spec.get("var", 0.1), spec.get("runs", 200), spec.get("max_t", 120)
    hp_c, crit_c, cm_c, cost_c = spec.get("hp_col", "hp"), spec.get("crit_col", "crit"), spec.get("crit_mult_col", "crit_mult"), spec.get("cost_col", "cost")

    def hit(a, d):
        v = float(ev(dmg_e, {**base, "a": a, "d": d})) * rng.uniform(1 - var, 1 + var)
        if rng.random() < float(a.get(crit_c, 0) or 0):
            v *= float(a.get(cm_c, 2) or 2)
        return v

    def iv(a):
        return max(0.05, float(ev(int_e, {**base, "a": a})))

    def ttk(a, d):
        hp, t = float(d[hp_c]), 0.0
        while hp > 0 and t < max_t:
            t += iv(a)
            hp -= hit(a, d)
        return t

    def duel(a, b):
        ha, hb, ia, ib = float(a[hp_c]), float(b[hp_c]), iv(a), iv(b)
        ta, tb = rng.uniform(0, ia), rng.uniform(0, ib)
        while ha > 0 and hb > 0 and min(ta, tb) < max_t:
            if ta <= tb:
                hb -= hit(a, b)
                ta += ia
            else:
                ha -= hit(b, a)
                tb += ib
        return 1.0 if hb <= 0 < ha else (0.0 if ha <= 0 < hb else 0.5)

    n = len(units)
    ids = [str(u.get("id")) for u in units]
    T = np.zeros((n, n))
    W = np.full((n, n), 0.5)
    for i in range(n):
        for j in range(n):
            T[i, j] = np.mean([ttk(units[i], units[j]) for _ in range(max(20, runs // 4))])
            if i < j:
                w = np.mean([duel(units[i], units[j]) for _ in range(runs)])
                W[i, j], W[j, i] = w, 1 - w
    avg = (W.sum(1) - 0.5) / max(1, n - 1)
    costs = np.array([float(u.get(cost_c, 1) or 1) for u in units])
    value = avg / costs
    value_n = value / np.median(value)
    rep = Report(spec["name"])
    if "ttk" in tg:
        a, b = tg["ttk"]
        off = [f"{ids[i]}→{ids[j]} {T[i, j]:.1f}s" for i in range(n) for j in range(n) if i != j and not a <= T[i, j] <= b]
        rep.check(f"单方击杀时间在 {a}–{b} 秒", not off, "、".join(off[:6]) + (f" 等 {len(off)} 组" if len(off) > 6 else "") or f"{T[~np.eye(n, dtype=bool)].min():.1f}–{T.max():.1f} 秒")
    if "max_avg_winrate" in tg:
        top = int(np.argmax(avg))
        rep.check(f"没有单位对全员平均胜率超过 {tg['max_avg_winrate']:.0%}", avg.max() <= tg["max_avg_winrate"], f"{ids[top]} {avg[top]:.0%}")
    if "value_spread" in tg and spec.get("cost_col", "cost") in units[0]:
        hi, lo = int(np.argmax(value_n)), int(np.argmin(value_n))
        rep.check(f"性价比（胜率/费用）最高与中位相差不超过 ×{tg['value_spread']}", value_n.max() <= tg["value_spread"],
                  f"{ids[hi]} ×{value_n[hi]:.2f}，最低 {ids[lo]} ×{value_n[lo]:.2f}")
    dominated = [f"{ids[j]} 被更便宜的 {ids[i]} 稳压（{W[i, j]:.0%}）" for i in range(n) for j in range(n)
                 if i != j and costs[i] < costs[j] and W[i, j] >= 0.75]
    sug = []
    if "max_avg_winrate" in tg and avg.max() > tg["max_avg_winrate"]:
        sug.append(f"{ids[int(np.argmax(avg))]} 太强：降低生命或攻击 10% 左右，或提高费用。")
    if dominated:
        sug.append("有单位被更便宜的单位完全压制（贵的没有存在意义）：" + "；".join(dominated[:3]) + "。给贵的单位一个独特优势。")
    md = "胜率矩阵（行对列，行方胜率）：\n\n| | " + " | ".join(ids) + " | 平均 | 费用 | 性价比 |\n| --- |" + " --- |" * (n + 3) + "\n" + \
         "\n".join(f"| {ids[i]} | " + " | ".join("-" if i == j else f"{W[i, j]:.0%}" for j in range(n)) +
                   f" | {avg[i]:.0%} | {costs[i]:g} | ×{value_n[i]:.2f} |" for i in range(n)) + \
         "\n\n单方击杀时间（秒，行打列）：\n\n| | " + " | ".join(ids) + " |\n| --- |" + " --- |" * n + "\n" + \
         "\n".join(f"| {ids[i]} | " + " | ".join(f"{T[i, j]:.1f}" for j in range(n)) + " |" for i in range(n))
    chart = {"kind": "heat", "title": f"{spec['name']}: win rate (row vs column)", "labels": ids, "matrix": W.tolist()}
    return {"rep": rep, "md": md, "summary": "平均胜率 " + "，".join(f"{ids[i]} {avg[i]:.0%}" for i in range(n)),
            "data": {"avg_win": dict(zip(ids, avg.round(3).tolist())), "value": dict(zip(ids, value_n.round(2).tolist())), "dominated": dominated},
            "sug": sug, "chart": chart}


def sim_pacing(spec, S, rng):
    """Intensity / difficulty over a sequence of levels: rising trend, no spikes, relief beats, final peak."""
    from scipy.stats import spearmanr
    tg, base = spec.get("targets", {}), _tenv(S)
    if spec.get("table") or spec.get("rows"):
        rows = _table_rows(spec, S)
        names = [str(r.get(spec.get("label", "id"), i + 1)) for i, r in enumerate(rows)]
        inten = [float(ev(spec.get("intensity", "intensity"), {**base, **r, "r": r, "i": i})) for i, r in enumerate(rows)]
    else:
        inten = [float(v) for v in spec["values"]]
        names = [str(i + 1) for i in range(len(inten))]
    power = [float(ev(spec["power_expr"], {**base, "i": i, "x": i + 1})) for i in range(len(inten))] if spec.get("power_expr") else None
    diff = np.array([a / b for a, b in zip(inten, power)]) if power else np.array(inten)
    n = len(diff)
    # rest stops (shop, camp, story room): intensity <= rest_below. They count as relief and stay out of trend and jumps.
    rest = [i for i in range(n) if spec.get("rest_below") is not None and diff[i] <= spec["rest_below"]]
    fi = [i for i in range(n) if i not in rest]
    fd = diff[fi]
    rho = float(spearmanr(np.arange(len(fd)), fd)[0]) if len(fd) > 2 else 1.0
    eps = 0.05 * max(float(np.abs(diff).max()), 1e-9)          # rooms with ~0 intensity (entrance) don't make infinite jumps
    jumps = (fd[1:] + eps) / (fd[:-1] + eps) if len(fd) > 1 else np.array([1.0])
    dips = sorted(set([i for i in range(1, n) if diff[i] < diff[i - 1]] + rest))
    rep = Report(spec["name"])
    if "trend_min" in tg:
        rep.check(f"整体上升（秩相关 ≥ {tg['trend_min']}）", rho >= tg["trend_min"], f"{rho:.2f}")
    if "max_jump" in tg:
        i = int(np.argmax(jumps))
        rep.check(f"相邻关卡难度跳变不超过 ×{tg['max_jump']}", jumps.max() <= tg["max_jump"],
                  f"最大 ×{jumps.max():.2f}（{names[fi[i]]}→{names[fi[min(i + 1, len(fi) - 1)]]}）")
    if "relief_every" in tg:
        k = tg["relief_every"]
        gaps = [names[s] for s in range(1, max(1, n - k + 1)) if not any(s <= d < s + k for d in dips)]
        rep.check(f"每 {k} 关里至少有一次喘息（难度回落）", not gaps, f"{len(dips)} 次回落" if not gaps else f"从 {gaps[0]} 起连续 {k} 关只升不降")
    if tg.get("final_peak"):
        rep.check("最后一关是高潮（全程最难的前 10%）", diff[-1] >= np.percentile(diff, 90), f"{diff[-1]:.2f} / 最高 {diff.max():.2f}")
    sug = []
    if "max_jump" in tg and jumps.max() > tg["max_jump"]:
        i = int(np.argmax(jumps))
        sug.append(f"{names[fi[min(i + 1, len(fi) - 1)]]} 难度突然拔高：在它前面插一个过渡关，或把强度分摊到前后两关。")
    if "relief_every" in tg and not all(any(s <= d < s + tg["relief_every"] for d in dips) for s in range(1, max(1, n - tg["relief_every"] + 1))):
        sug.append("长段只升不降容易疲劳：每几关安排一次低强度的奖励/探索关（锯齿形节奏）。")
    md = "| 关卡 | 强度 |" + (" 玩家强度 | 难度 |" if power else "") + " 备注 |\n| --- | --- |" + (" --- | --- |" if power else "") + " --- |\n" + \
         "\n".join(f"| {names[i]} | {inten[i]:g} |" + (f" {power[i]:.1f} | {diff[i]:.2f} |" if power else "") + (" 休整 |" if i in rest else " |") for i in range(n))
    series = {"difficulty": list(diff)} if power else {"intensity": inten}
    chart = {"kind": "lines", "title": f"{spec['name']}: pacing", "x": names, "series": series}
    return {"rep": rep, "md": md, "summary": f"{n} 关（{len(rest)} 个休整点），秩相关 {rho:.2f}，最大跳变 ×{jumps.max():.2f}，回落 {len(dips)} 次",
            "data": {"difficulty": diff.round(3).tolist(), "rho": rho}, "sug": sug, "chart": chart}


KINDS = {"progression": sim_progression, "economy": sim_economy, "gacha": sim_gacha, "drops": sim_drops,
         "combat": sim_combat, "pacing": sim_pacing}
KIND_ZH = {"progression": "成长节奏", "economy": "经济循环", "gacha": "抽卡概率", "drops": "掉落收集", "combat": "战斗数值",
           "pacing": "关卡节奏"}


# ----------------------------------------------------------------- charts

def _font(size=12):
    from PIL import ImageFont
    for f in ("/System/Library/Fonts/Hiragino Sans GB.ttc", "/System/Library/Fonts/STHeiti Medium.ttc",
              "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


COLS = [(190, 74, 47), (18, 78, 137), (62, 137, 72), (160, 110, 20), (120, 60, 150), (30, 140, 150)]


def draw_chart(c, path):
    from PIL import Image, ImageDraw
    W, H, pad = 760, 340, 56
    img = Image.new("RGB", (W, H), (250, 248, 244))
    d, f = ImageDraw.Draw(img), _font(13)
    d.text((pad, 12), c["title"], fill=(40, 40, 40), font=f)
    if c["kind"] == "heat":
        labs, M = c["labels"], np.array(c["matrix"])
        n = len(labs)
        cell = min((W - 2 * pad - 60) / max(n, 1), (H - 2 * pad - 20) / max(n, 1))
        x0, y0 = pad + 60, pad + 10
        for i in range(n):
            d.text((pad - 10, y0 + i * cell + cell / 2 - 7), labs[i][:8], fill=(60, 60, 60), font=f)
            d.text((x0 + i * cell + 2, y0 - 18), labs[i][:6], fill=(60, 60, 60), font=f)
            for j in range(n):
                v = M[i, j]
                col = tuple(int(a + (b - a) * v) for a, b in zip((190, 74, 47), (62, 137, 72)))
                d.rectangle([x0 + j * cell, y0 + i * cell, x0 + (j + 1) * cell - 2, y0 + (i + 1) * cell - 2], fill=col if i != j else (220, 218, 212))
                if cell > 28 and i != j:
                    d.text((x0 + j * cell + 4, y0 + i * cell + cell / 2 - 7), f"{v:.0%}", fill=(255, 255, 255), font=f)
    else:
        xs, series = c["x"], c["series"]
        allv = [v for s in series.values() for v in s if v is not None and math.isfinite(v)]
        lo, hi = min(0, min(allv or [0])), max(allv or [1]) or 1
        n = len(xs)
        def px(i):
            return pad + i * (W - 2 * pad) / max(1, n - 1)
        def py(v):
            return H - pad - (v - lo) / (hi - lo or 1) * (H - 2 * pad - 20)
        d.line([(pad, H - pad), (W - pad, H - pad)], fill=(180, 178, 170))
        d.text((6, py(hi) - 7), f"{hi:g}" if hi < 1e5 else f"{hi:.2g}", fill=(90, 90, 90), font=f)
        d.text((6, py(lo) - 7), f"{lo:g}", fill=(90, 90, 90), font=f)
        step = max(1, n // 10)
        for i in range(0, n, step):
            d.text((px(i) - 8, H - pad + 6), str(xs[i])[:6], fill=(90, 90, 90), font=f)
        for k, (name, s) in enumerate(series.items()):
            col = COLS[k % len(COLS)]
            pts = [(px(i), py(v)) for i, v in enumerate(s) if v is not None and math.isfinite(v)]
            if len(pts) > 1:
                d.line(pts, fill=col, width=3)
            if n <= 40:
                for p in pts:
                    d.ellipse([p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3], fill=col)
            d.text((W - pad - 150, 12 + 16 * k), f"— {name}", fill=col, font=f)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path


# ----------------------------------------------------------------- tools

def _proj(args):
    p = args.get("project", "ember_crypt")
    if not (WORKSHOP / "projects" / p).exists():
        raise ValueError(f"项目 {p} 不存在")
    return p


@tool("numbers_tables", "List every number table in the design docs (source doc, key, columns with inferred types and "
      "ranges, row count) plus the schemas, curves and simulations defined for them. Start here before changing numbers.",
      {"project": PROJ, "table": {"type": "string", "description": "only this table, with all its rows"}})
def numbers_tables(args):
    S = scan(_proj(args))
    out = []
    for name, t in S["tables"].items():
        if args.get("table") and name != args["table"]:
            continue
        rows = t["rows"] if isinstance(t["rows"], list) else []
        cols = {}
        for r in rows:
            for k, v in (r.items() if isinstance(r, dict) else []):
                c = cols.setdefault(k, {"types": set(), "min": None, "max": None, "n": 0})
                c["types"].add(type(v).__name__)
                c["n"] += 1
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    c["min"] = v if c["min"] is None else min(c["min"], v)
                    c["max"] = v if c["max"] is None else max(c["max"], v)
        item = {"table": name, "docs": t["docs"], "key": t["key"], "rows": len(rows) if not t["raw"] else "raw",
                "columns": {k: {"type": "/".join(sorted(c["types"])), "filled": f"{c['n']}/{len(rows)}",
                                **({"range": [c["min"], c["max"]]} if c["min"] is not None else {})} for k, c in cols.items()},
                "schema": S["schemas"].get(name), "curves": [f"{c['column']}: {curve_expr(c) or 'points'}" for c in S["curves"] if c["table"] == name]}
        if args.get("table"):
            item["data"] = t["rows"]
        out.append(item)
    return {"tables": out, "sims": [{"name": s["name"], "kind": s["kind"], "doc": s["doc"]} for s in S["sims"]], "errors": S["errors"]}


@tool("numbers_set", "Edit a number table in the design docs: set cells / add rows (rows: [{id, col: value}]), mass-update a "
      "column with a formula (formula: {column, expr, where?}; expr sees the row's fields, i = row index, T(table,id,col)), "
      "remove rows (remove: [ids]). The doc's format is kept, the change is logged to design/CHANGELOG.md. Then "
      "numbers_check, numbers_sim, design_export.",
      {"project": PROJ, "table": {"type": "string"}, "rows": {"type": "array"}, "formula": {"type": "object"},
       "remove": {"type": "array"}, "doc": {"type": "string", "description": "doc id for a new table (default DATA-<TABLE>)"},
       "key": {"type": "string", "description": "key column for a new table (default id)"}}, ["table"])
def numbers_set(args):
    project, table = _proj(args), args["table"]
    S = scan(project)
    t = S["tables"].get(table)
    if t and t["raw"]:
        raise ValueError(f"{table} 是 raw 表（不是行列表），请直接编辑文稿")
    key = t["key"] if t else args.get("key", "id")
    rows = [dict(r) for r in (t["rows"] if t else [])]
    idx = {str(r.get(key)): r for r in rows}
    changes, touched, curve_cols = [], set(), {c["column"] for c in S["curves"] if c["table"] == table}
    for r in args.get("rows") or []:
        k = r.get(key, r.get("id"))
        if k is None:
            raise ValueError(f"每行都要有主键 {key}")
        cur = idx.get(str(k))
        if cur is None:
            cur = {key: k}
            rows.append(cur)
            idx[str(k)] = cur
            changes.append(f"新增 {table}.{k}")
        for c, v in r.items():
            if c != key and cur.get(c) != v:
                changes.append(f"{table}.{k}.{c}: {cur.get(c)} → {v}")
                touched.add(c)
                cur[c] = v
    fm = args.get("formula")
    if fm:
        for i, r in enumerate(rows):
            env = {**_tenv(S), **r, "r": Row(r), "i": i}
            if fm.get("where") and not ev(fm["where"], env):
                continue
            v = ev(fm["expr"], env)
            if isinstance(v, float):
                v = nice(v, int(fm["nice"])) if fm.get("nice") else (round(v, int(fm["round"])) if "round" in fm else v)
                if fm.get("round") == 0 or (isinstance(v, float) and v.is_integer() and fm.get("int", True)):
                    v = int(v)
            if r.get(fm["column"]) != v:
                changes.append(f"{table}.{r.get(key)}.{fm['column']}: {r.get(fm['column'])} → {v}")
                touched.add(fm["column"])
                r[fm["column"]] = v
    rm = {str(x) for x in args.get("remove") or []}
    if rm:
        changes += [f"删除 {table}.{k}" for k in rm if k in idx]
        rows = [r for r in rows if str(r.get(key)) not in rm]
    warn = [f"{c} 列由曲线生成，下次 numbers_curve apply 会覆盖手改值；要长期改请改曲线" for c in touched & curve_cols]
    path = write_table(project, table, rows, key, args.get("doc"))
    if changes:
        from .design import design_changelog
        design_changelog({"project": project, "note": f"数值：{table}"})
    return {"doc": str(path), "changes": changes, "warnings": warn}


@tool("numbers_curve", "Generate a number column from a curve and keep the curve in the doc (```curve block), so the table "
      "can be regenerated: preset linear|power|exp|logistic|poly|points (params) or expr in x; x range [lo, hi], step, "
      "round or nice (significant figures). Rows missing for an x are created. apply=true regenerates every curve of the project.",
      {"project": PROJ, "table": {"type": "string"}, "column": {"type": "string"},
       "key": {"type": "string", "default": "level"}, "x": {"type": "array"}, "step": {"type": "number"},
       "preset": {"type": "string"}, "params": {"type": "object"}, "expr": {"type": "string"},
       "round": {"type": "integer"}, "nice": {"type": "integer"}, "doc": {"type": "string"},
       "apply": {"type": "boolean", "default": False}, "preview": {"type": "boolean", "default": False}})
def numbers_curve(args):
    project = _proj(args)
    S = scan(project)
    done = []
    if args.get("table"):
        c = {k: args[k] for k in ("key", "x", "step", "preset", "params", "expr", "round", "nice") if k in args}
        c.setdefault("key", S["tables"].get(args["table"], {}).get("key", "level"))
        c.setdefault("x", [1, 10])
        xs, vals = curve_values({**c, "column": args["column"]})
        png = draw_chart({"kind": "lines", "title": f"{args['table']}.{args['column']} = {curve_expr(c) or 'points'}", "x": xs,
                          "series": {args["column"]: vals}}, WORKSHOP / "projects" / project / "review" / "numbers" / f"curve_{args['table']}_{args['column']}.png")
        if args.get("preview"):
            return {"x": xs, "values": vals, "chart": str(png)}
        t = S["tables"].get(args["table"])
        path = Path(t["path"]) if t else _doc_path(project, args.get("doc"), args["table"])
        put_block(path, "curve", {"table": args["table"], "column": args["column"]}, c, {"table": args["table"], "column": args["column"]})
        S = scan(project)
        done.append(f"{args['table']}.{args['column']}")
    elif not args.get("apply"):
        raise ValueError("给出 table + column + 曲线，或 apply=true 重新生成所有曲线")
    targets = [c for c in S["curves"] if args.get("apply") or (c["table"] == args.get("table") and c["column"] == args.get("column"))]
    changed = {}
    for c in targets:
        t = S["tables"].get(c["table"])
        key = c.get("key", t["key"] if t else "level")
        rows = [dict(r) for r in (t["rows"] if t else [])]
        before = json.dumps(rows, sort_keys=True)
        rows = apply_curve(rows, c, key)
        if json.dumps(rows, sort_keys=True) != before:
            write_table(project, c["table"], rows, key, c["doc"])
            changed[f"{c['table']}.{c['column']}"] = len(rows)
            S = scan(project)
    if changed:
        from .design import design_changelog
        design_changelog({"project": project, "note": "数值：曲线 " + "、".join(changed)})
    out = {"curves": done or [f"{c['table']}.{c['column']}" for c in targets], "rewritten": changed}
    if args.get("table"):
        out.update({"x": xs, "values": vals, "chart": str(png)})
    return out


@tool("numbers_check", "Check every number table: valid blocks, unique keys, ```schema rules (type, min/max, enum, cross-table "
      "ref, monotonic), curve columns still match their curves; plus warnings for outliers against the column's trend and "
      "mixed types.", {"project": PROJ})
def numbers_check(args):
    S = scan(_proj(args))
    rep, warns = check_tables(S)
    return {"tables": len(S["tables"]), "schemas": len(S["schemas"]), "curves": len(S["curves"]), "warnings": warns[:30],
            "check": rep.dict(), "check_text": rep.text() + ("\n  提示：" + "\n  提示：".join(warns[:10]) if warns else "")}


def run_sims(project, names=None, seed=7, spec=None):
    S = scan(project)
    sims = [spec] if spec else [s for s in S["sims"] if not names or s["name"] in names]
    rng = np.random.default_rng(seed)
    results = []
    for s in sims:
        s = {**s, "name": s.get("name", s.get("kind", "sim"))}
        if s.get("kind") not in KINDS:
            raise ValueError(f"模拟 {s['name']} 的 kind={s.get('kind')} 不认识，可选 {list(KINDS)}")
        r = KINDS[s["kind"]](s, S, rng)
        r["chart"] = str(draw_chart(r["chart"], WORKSHOP / "projects" / project / "review" / "numbers" / f"{s['name']}.png"))
        r.update(name=s["name"], kind=s["kind"], doc=s.get("doc"))
        results.append(r)
    return S, results


def write_report(project, S, results):
    tab_rep, warns = check_tables(S)
    srcs = sorted({r["doc"] for r in results if r.get("doc")} | {d for t in S["tables"].values() for d in t["docs"]})
    lines = ["---", "id: BAL-NUMBERS", "type: balance", "title: 数值模拟报告", "status: review", "owner: Claude", "generated: true",
             f"links: [{', '.join(srcs)}]", "refs: [Machinations, Ian Schreiber Game Balance Concepts]", "---", "",
             "# 数值模拟报告", "", "由 numbers_sim 生成，不要手改：改数值表或模拟规格后重新运行。", "",
             "## 数值表校验", "", "```", tab_rep.text(), "```", ""]
    if warns:
        lines += ["提示（不算失败）：", ""] + [f"- {w}" for w in warns[:15]] + [""]
    for r in results:
        lines += [f"## {KIND_ZH.get(r['kind'], r['kind'])}：{r['name']}", "", (f"规格写在 [[{r['doc']}]]。" if r.get("doc") else ""),
                  f"图：`{Path(r['chart']).relative_to(WORKSHOP / 'projects' / project)}`。{r['summary']}。", "", r["md"], "",
                  "校验：", "", "```", r["rep"].text(), "```", ""]
        if r["sug"]:
            lines += ["建议：", ""] + [f"- {x}" for x in r["sug"]] + [""]
    p = ddir(project) / "balance" / "bal-numbers.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines) + "\n")
    return p, tab_rep


@tool("numbers_sim", "Run the number simulations defined as ```sim blocks in the design docs (or one inline spec): kinds "
      "progression, economy, gacha, drops, combat, pacing. Each checks its own targets, draws review/numbers/<name>.png and "
      "suggests which number to move; all results go to the generated BAL-NUMBERS doc. See skill gameforge-numbers for specs.",
      {"project": PROJ, "names": {"type": "array", "description": "only these sims"},
       "spec": {"type": "object", "description": "an inline sim spec {kind, name, ...} (not saved)"},
       "seed": {"type": "integer", "default": 7}})
def numbers_sim(args):
    project = _proj(args)
    S, results = run_sims(project, args.get("names"), args.get("seed", 7), args.get("spec"))
    rep = Report(f"numbers:{project}")
    for r in results:
        for it in r["rep"].items:
            rep.check(f"[{r['name']}] {it['check']}", it["ok"], it["detail"])
    doc = None
    if not args.get("spec"):
        doc, tab_rep = write_report(project, S, results)
        for it in tab_rep.items:
            rep.check(f"[表] {it['check']}", it["ok"], it["detail"])
    return {"sims": [{"name": r["name"], "kind": r["kind"], "summary": r["summary"], "passed": r["rep"].passed,
                      "suggestions": r["sug"], "chart": r["chart"], "data": r["data"]} for r in results],
            "doc": str(doc) if doc else None, "check": rep.dict(), "check_text": rep.text()}


EXAMPLES = {
    "progression": {"x": [1, 30], "need": {"table": "levels", "key": "level", "col": "xp"},
                    "income_expr": "1200 + 300*x", "session_minutes": 30, "variance": 0.25,
                    "targets": {"minutes_per_level": [5, 150], "max_step_ratio": 1.8, "days_to_cap": {"普通": [20, 60]}}},
    "economy": {"sessions": 40, "start": {"gold": 0},
                "sources": [{"res": "gold", "amount": "100 + 10*s", "var": 0.2}],
                "upkeep": [{"res": "gold", "amount": "2*s"}],
                "sinks": [{"id": "weapon", "cost": {"gold": "150*1.35**n"}, "max": 8},
                          {"id": "armor", "cost": {"gold": "120*1.3**n"}, "max": 8},
                          {"id": "mine", "cost": {"gold": "400*1.6**n"}, "max": 4, "effect": {"income_mul": {"gold": 0.15}}}],
                "policy": "cheapest", "targets": {"all_bought_session": [25, 40], "hoard_max": 4}},
    "gacha": {"tiers": [{"id": "SSR", "rate": 0.006, "hard": 90, "soft_start": 74, "soft_step": 0.06},
                        {"id": "SR", "rate": 0.051, "hard": 10}],
              "featured_share": 0.5, "guarantee": True, "copies": 1, "cost_per_pull": 160, "budgets": [60, 90, 180],
              "targets": {"effective_rate": [0.012, 0.02], "featured_p90": [120, 180]}},
    "drops": {"items": [{"id": "common_gem", "weight": 60}, {"id": "rare_gem", "weight": 25}, {"id": "epic_gem", "weight": 10},
                        {"id": "legend_gem", "weight": 1}], "nothing": 20, "rolls": 2, "goal": "all", "pity": {"legend_gem": 80},
              "targets": {"runs_p50": [10, 40], "runs_p90": [20, 60]}},
    "combat": {"table": "units", "damage": "max(1, a.atk*100/(100+d.armor))", "interval": "a.interval", "var": 0.1,
               "targets": {"ttk": [2, 40], "value_spread": 1.6}},
    "pacing": {"values": [2, 3, 3, 5, 4, 6, 7, 5, 8, 10], "power_expr": "1 + 0.08*i",
               "targets": {"trend_min": 0.7, "max_jump": 1.6, "relief_every": 4, "final_peak": True}},
}


@tool("numbers_init", "Add a BAL-SIMS doc (or extend it) with example simulation specs for the chosen kinds "
      "(progression, economy, gacha, drops, combat, pacing) and, for progression/combat, a starter levels/units table "
      "from a curve. Edit the specs to your game's numbers, then numbers_sim.",
      {"project": PROJ, "kinds": {"type": "array", "default": ["progression", "economy"]}})
def numbers_init(args):
    project = _proj(args)
    kinds = args.get("kinds") or ["progression", "economy"]
    p = ddir(project) / "balance" / "bal-sims.md"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("---\nid: BAL-SIMS\ntype: balance\ntitle: 数值节奏与模拟规格\nstatus: draft\nowner: Claude\nlinks: [BAL-NUMBERS]\n"
                     "refs: [Machinations, Ian Schreiber Game Balance Concepts]\n---\n\n# 数值节奏与模拟规格\n\n## 目标\n\n"
                     "每个 sim 块写清要验证的体验目标（targets），numbers_sim 逐项检查，结果见 [[BAL-NUMBERS]]。\n\n## 公式\n\n"
                     "曲线和公式写在各数值表旁边的 curve 块里，表达式语法见 gameforge-numbers 技能。\n\n## 参数\n\n"
                     "玩家画像（profiles）默认三档：轻度/新手、普通、核心/熟练；可在每个 sim 里改。\n")
    S = scan(project)
    have = {s["name"] for s in S["sims"]}
    added, extra = [], []
    for k in kinds:
        if k not in EXAMPLES:
            raise ValueError(f"未知模拟 {k}，可选 {list(EXAMPLES)}")
        name = k if k not in have else f"{k}_{len(have) + 1}"
        put_block(p, "sim", {"name": name, "kind": k}, EXAMPLES[k], {"name": name})
        added.append(name)
        if k == "progression" and "levels" not in S["tables"]:
            numbers_curve({"project": project, "table": "levels", "column": "xp", "key": "level", "x": [1, 30],
                           "preset": "power", "params": {"a": 100, "b": 1.6, "c": 200}, "nice": 2, "doc": "DATA-LEVELS"})
            extra.append("levels 表（DATA-LEVELS，xp 由曲线生成）")
        if k == "combat" and "units" not in S["tables"]:
            rows = [{"id": "militia", "hp": 60, "atk": 10, "armor": 5, "interval": 1.0, "cost": 50},
                    {"id": "knight", "hp": 140, "atk": 16, "armor": 40, "interval": 1.3, "cost": 120},
                    {"id": "archer", "hp": 50, "atk": 14, "armor": 0, "interval": 0.9, "crit": 0.15, "cost": 80},
                    {"id": "giant", "hp": 300, "atk": 30, "armor": 20, "interval": 2.2, "cost": 220}]
            write_table(project, "units", rows, "id", "DATA-UNITS")
            put_block(_doc_path(project, "DATA-UNITS", "units"), "schema", {"table": "units"},
                      {"hp": {"type": "number", "min": 1}, "atk": {"type": "number", "min": 0}, "interval": {"type": "number", "min": 0.2, "max": 5},
                       "cost": {"type": "number", "min": 1}}, {"table": "units"})
            extra.append("units 表（DATA-UNITS，带校验规则）")
    return {"doc": str(p), "added": added, "tables": extra, "next": "改 BAL-SIMS 里的规格和目标 → numbers_sim → numbers_check → design_export"}


# game experiments and project invariants register their tools when numbers is loaded (tools.load_all imports numbers)
from . import experiment, invariants  # noqa: E402,F401
