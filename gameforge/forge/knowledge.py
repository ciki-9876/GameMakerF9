"""Design knowledge base (gameforge/knowledge/): theory cards, self-check lenses, genre playbooks, system patterns, ethics.

Cards are Markdown with front matter (id/kind/title/tags/sources/related/use_when). Lens files hold several cards, one per
`### L-XXX-NN title` heading. Genre playbooks carry machine-readable blocks: ```pillars ```loop ```systems ```baseline
```metrics (JSON except loop). Everything here is our own wording with sources listed on each card.

Tools: knowledge_search (find cards by keyword / id / kind) and genre_playbook (read a playbook, or scaffold a project's
design docs from it: VISION, CORE-LOOP with loop blocks, one SYS doc per must-have system, a prototype hypothesis card).
"""
import json
import re
from pathlib import Path

from .core import WORKSHOP
from .tools import tool

KDIR = Path(__file__).resolve().parent.parent / "knowledge"
KINDS = ("theory", "lens", "genre", "pattern", "ethics")

# project genre pack / common names -> playbook id
GENRE_ALIASES = {
    "cards": "G-DECKBUILDER", "deckbuilder": "G-DECKBUILDER", "slay": "G-DECKBUILDER", "卡牌": "G-DECKBUILDER",
    "platformer": "G-PLATFORMER", "平台": "G-PLATFORMER", "横版平台": "G-PLATFORMER",
    "survivors": "G-SURVIVORS", "幸存者": "G-SURVIVORS", "割草": "G-SURVIVORS",
    "puzzle-box": "G-PUZZLEBOX", "puzzlebox": "G-PUZZLEBOX", "puzzle": "G-PUZZLEBOX", "箱庭": "G-PUZZLEBOX", "解谜": "G-PUZZLEBOX", "解密": "G-PUZZLEBOX",
    "shooter": "G-SHOOTER", "bullet": "G-SHOOTER", "弹幕": "G-SHOOTER", "射击": "G-SHOOTER",
    "brawler": "G-BRAWLER", "side-brawler": "G-BRAWLER", "横版战斗": "G-BRAWLER", "清版": "G-BRAWLER",
    "survival": "G-SURVIVAL", "survival-craft": "G-SURVIVAL", "生存": "G-SURVIVAL", "建造": "G-SURVIVAL",
    "narrative": "G-NARRATIVE-JOURNEY", "narrative-journey": "G-NARRATIVE-JOURNEY", "摆渡": "G-NARRATIVE-JOURNEY", "剧情": "G-NARRATIVE-JOURNEY",
}


def _front(txt):
    meta, body = {}, txt
    m = re.match(r"^---\n(.*?)\n---\n", txt, re.S)
    if m:
        body = txt[m.end():]
        for line in m.group(1).splitlines():
            if ":" not in line:
                continue
            k, v = line.split(":", 1)
            v = v.strip()
            if v.startswith("["):
                try:
                    v = json.loads(v)
                except json.JSONDecodeError:
                    v = [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
            meta[k.strip()] = v
    return meta, body


def blocks(body, lang=None):
    """Fenced blocks: [{lang, attrs, raw}]."""
    out = []
    for m in re.finditer(r"```(\w+)([^\n]*)\n(.*?)```", body, re.S):
        if lang and m.group(1) != lang:
            continue
        out.append({"lang": m.group(1), "attrs": dict(re.findall(r"(\w+)=([^\s]+)", m.group(2))), "raw": m.group(3)})
    return out


def json_block(body, lang, default=None):
    for b in blocks(body, lang):
        try:
            return json.loads(b["raw"])
        except json.JSONDecodeError as e:
            raise ValueError(f"```{lang} block is not valid JSON: {e}")
    return default


_CACHE = {}


def load_cards():
    stamp = max((p.stat().st_mtime for p in KDIR.rglob("*.md")), default=0)
    if _CACHE.get("stamp") == stamp:
        return _CACHE["cards"]
    cards = []
    for p in sorted(KDIR.rglob("*.md")):
        if p.name == "README.md":
            continue
        meta, body = _front(p.read_text())
        rel = str(p.relative_to(KDIR))
        if meta.get("kind") == "lens":
            for m in re.finditer(r"^### (L-[A-Z]+-\d+)\s+(.+?)\n(.*?)(?=^### |\Z)", body, re.S | re.M):
                cards.append({"id": m.group(1), "kind": "lens", "title": m.group(2).strip(), "group": meta.get("title"),
                              "tags": meta.get("tags", []), "sources": meta.get("sources", []), "related": [],
                              "use_when": meta.get("use_when", ""), "path": rel, "body": m.group(3).strip()})
            continue
        cards.append({**{k: meta.get(k) for k in ("id", "kind", "title", "use_when")},
                      "tags": meta.get("tags", []), "sources": meta.get("sources", []), "related": meta.get("related", []),
                      "aka": meta.get("aka", []), "refs": meta.get("refs", []), "aesthetics": meta.get("aesthetics", []),
                      "packs": meta.get("packs", []), "platforms": meta.get("platforms", []), "path": rel, "body": body.strip()})
    _CACHE.update(stamp=stamp, cards=cards)
    return cards


def card(cid):
    for c in load_cards():
        if c["id"] == cid:
            return c
    return None


def _terms(q):
    q = q.lower()
    out = set()
    for tok in re.split(r"[\s,，。；;、/|:：()（）\"'“”]+", q):
        if not tok:
            continue
        out.add(tok)
        cjk = re.findall(r"[一-鿿]+", tok)
        for run in cjk:
            if len(run) > 2:
                out.update(run[i:i + 2] for i in range(len(run) - 1))
    return out


def search(query, kind=None, limit=8):
    terms = _terms(query)
    scored = []
    for c in load_cards():
        if kind and c["kind"] != kind:
            continue
        title = (c["title"] or "").lower()
        tags = " ".join(map(str, c["tags"] + c.get("aka", []) + c.get("refs", []))).lower()
        body = c["body"].lower()
        s = 0.0
        for t in terms:
            w = 1.0 if len(t) > 1 else 0.3
            s += w * (6 * title.count(t) + 3 * tags.count(t) + min(body.count(t), 6) * 0.5)
            if t == (c["id"] or "").lower():
                s += 50
        if s > 0:
            scored.append((s, c))
    scored.sort(key=lambda x: -x[0])
    return [c for _, c in scored[:limit]]


def _snippet(c, n=260):
    t = re.sub(r"```.*?```", "", c["body"], flags=re.S)
    t = re.sub(r"\s+", " ", t)
    return t[:n] + ("…" if len(t) > n else "")


@tool("knowledge_search", "Search the design knowledge base (gameforge/knowledge): theory cards (MDA, flow, motivation, "
      "feedback loops, interest curve, meaningful choice…), self-check lenses, genre playbooks, system patterns and the "
      "dark-pattern baseline. Give query (Chinese or English keywords), optionally kind=theory|lens|genre|pattern|ethics; "
      "or id=<card id> for the full card. Cite card ids and their sources when you use them.",
      {"query": {"type": "string"}, "kind": {"type": "string"}, "id": {"type": "string"},
       "limit": {"type": "integer", "default": 6}})
def knowledge_search(args):
    if args.get("id"):
        c = card(args["id"])
        if not c:
            return {"error": f"no card {args['id']}", "ids": sorted(x["id"] for x in load_cards())}
        return {"card": {k: v for k, v in c.items()}, "file": str(KDIR / c["path"])}
    cards = load_cards()
    if not args.get("query"):
        by = {}
        for c in cards:
            by.setdefault(c["kind"], []).append(f"{c['id']} {c['title']}")
        return {"counts": {k: len(v) for k, v in by.items()}, "cards": by}
    hits = search(args["query"], args.get("kind"), int(args.get("limit", 6)))
    return {"query": args["query"], "hits": [{"id": c["id"], "kind": c["kind"], "title": c["title"],
                                               "use_when": c.get("use_when"), "sources": c["sources"],
                                               "snippet": _snippet(c), "file": str(KDIR / c["path"])} for c in hits]}


# ---------------------------------------------------------------- genre playbooks

def resolve_genre(name):
    if not name:
        return None
    n = str(name).strip()
    if card(n.upper()) and card(n.upper())["kind"] == "genre":
        return n.upper()
    if n.lower() in GENRE_ALIASES:
        return GENRE_ALIASES[n.lower()]
    for k, v in GENRE_ALIASES.items():
        if k in n:
            return v
    for c in load_cards():
        if c["kind"] == "genre" and (n in c["title"] or any(n.lower() == str(a).lower() for a in c.get("aka", []))):
            return c["id"]
    return None


def playbook(gid):
    c = card(gid)
    if not c or c["kind"] != "genre":
        raise KeyError(f"unknown genre playbook {gid}")
    body = c["body"]
    secs = {m.group(1).strip(): m.group(2).strip() for m in re.finditer(r"^## (.+?)\n(.*?)(?=^## |\Z)", body, re.S | re.M)}
    loops = [{"name": b["attrs"].get("name", "loop"), "layer": b["attrs"].get("layer", ""), "raw": b["raw"].strip()}
             for b in blocks(body, "loop")]
    return {"id": gid, "title": c["title"], "aka": c.get("aka", []), "refs": c.get("refs", []),
            "aesthetics": c.get("aesthetics", []), "packs": c.get("packs", []), "platforms": c.get("platforms", []),
            "sources": c["sources"], "one_line": secs.get("一句话", ""),
            "pillars": json_block(body, "pillars", []), "loops": loops,
            "systems": json_block(body, "systems", []), "baseline": json_block(body, "baseline", []),
            "metrics": json_block(body, "metrics", []), "scope": json_block(body, "scope", {}),
            "traps": re.sub(r"\n+", "\n", secs.get("常见陷阱", "")), "file": str(KDIR / c["path"])}


def project_playbook(project):
    """The playbook a project follows: VISION front matter `playbook:`, project.json "playbook", or its genre pack."""
    root = WORKSHOP / "projects" / project
    v = root / "design" / "vision" / "vision.md"
    if v.exists():
        meta, _ = _front(v.read_text())
        if meta.get("playbook"):
            return resolve_genre(meta["playbook"])
    pj = root / "project.json"
    if pj.exists():
        d = json.loads(pj.read_text())
        if d.get("playbook"):
            return resolve_genre(d["playbook"])
        for c in load_cards():
            if c["kind"] == "genre" and d.get("genre") in (c.get("packs") or []):
                return c["id"]
    return None


def _fm(i, typ, title, links, extra=""):
    return (f"---\nid: {i}\ntype: {typ}\ntitle: {title}\nstatus: draft\nowner: 工匠\nlinks: [{', '.join(links)}]\nrefs: []\n"
            f"{extra}---\n\n# {title}\n\n")


def _sys_id(s):
    return "SYS-" + re.sub(r"[^A-Z0-9]+", "-", s["id"].upper()).strip("-")


def scaffold(pb, project, title=None):
    d = WORKSHOP / "projects" / project / "design"
    title = title or project
    must = [s for s in pb["systems"] if s.get("must")]
    sys_ids = [_sys_id(s) for s in must]
    base = {b["param"]: b for b in pb["baseline"]}
    files = {}
    pill = "\n".join(f"{i}. **{p['name']}**：{p['desc']}。" for i, p in enumerate(pb["pillars"], 1))
    refs = "\n".join(f"| {r} | （按品类手册：写清楚从它取什么、放弃什么） |" for r in pb["refs"][:4])
    scope = "\n".join(f"- {b['param']}：{b['value']}" for b in pb["baseline"][:5])
    files["vision/vision.md"] = _fm("VISION", "vision", "愿景与范围", ["CORE-LOOP", "PROTO-01"] + sys_ids,
                                    f"playbook: {pb['id']}\n") + f"""## 一句话

《{title}》：{pb['one_line']}

## 目标玩家

主乐趣：{'、'.join(pb['aesthetics'])}。先写一个具体画像：他们最近玩过 {'、'.join(pb['refs'][:2])} 这类游戏，一次玩 20–40 分钟，用键鼠或手柄，在电脑或浏览器上玩。

## 体验支柱

{pill}

每条支柱由下面的系统撑起：{'、'.join(f'[[{i}]]' for i in sys_ids)}；循环见 [[CORE-LOOP]]，第一个要验证的假设见 [[PROTO-01]]。

## 对标游戏

| 对标 | 我们取什么 |
| --- | --- |
{refs}

## 范围

从品类手册 {pb['id']} 的参数基线起步，原型验证后再改：

{scope}

## 不做什么

首个版本不做多人、不做付费随机奖励、不做手机版。
"""
    loops = "\n\n".join(f"```loop name={l['name']} layer={l['layer']}\n{l['raw']}\n```" for l in pb["loops"])
    files["loop/core-loop.md"] = _fm("CORE-LOOP", "loop", "核心循环", sys_ids) + f"""## 循环

按时间层写（见知识卡 T-LOOPS）。下面的循环图来自品类手册，`A -> B` 表示 A 增加会让 B 增加，`A -| B` 表示让 B 减少；用 loop_map 画图并检查正负反馈。

{loops}

涉及的系统：{'、'.join(f'[[{i}]]' for i in sys_ids)}。

## 时长

{chr(10).join(f'- {b["param"]}：{b["value"]}' for b in pb['baseline'] if any(w in b['param'] for w in ('时长', '时间', '回合')))  or '- 一次遭遇几十秒，一局 15–30 分钟（原型阶段用机器人或试玩核对）'}

## 动机

每一层都给下一层喂奖励：操作层的成功带来遭遇层的胜利，遭遇的战利品推动一局的成长，一局的结算解锁局外的新选择。

## 失败与重来

失败后几秒内可以重来，失败原因在画面上看得见（见知识卡 T-DIFFICULTY）。无障碍基线：设置里能关闭震屏和闪光，关键信息不只靠颜色区分。

## 反馈回路

正反馈负责成长感，负反馈负责刹车；用 loop_map 列出所有回路，确认每个正反馈都有对应的刹车。
"""
    for s, sid in zip(must, sys_ids):
        params = [base[p] for p in s.get("params", []) if p in base]
        rows = "\n".join(f"| {p['param']} | {p['value']} | {p.get('note', '')} |" for p in params) or "| （原型阶段确定） | | |"
        others = [i for i in sys_ids if i != sid][:3]
        pillar = pb["pillars"][min(len(pb["pillars"]) - 1, must.index(s) % max(1, len(pb["pillars"])))]["name"] if pb["pillars"] else ""
        files[f"system/{sid.lower()}.md"] = _fm(sid, "system", s["name"], ["CORE-LOOP"] + others,
                                                f"pillars: [{pillar}]\n") + f"""## 目的

{s.get('why', '')}。服务支柱「{pillar}」。

## 玩家体验

{s.get('experience') or s.get('why', '')}。

## 规则

{s.get('rules') or '按品类手册的做法写出规则，并标出玩家要做的取舍。'}

## 参数

| 参数 | 起点 | 说明 |
| --- | --- | --- |
{rows}

## 与其他系统的关系

参与 [[CORE-LOOP]] 的循环；与 {'、'.join(f'[[{o}]]' for o in others) or '其他系统'} 互相影响。

## 边界情况

{s.get('edge') or '同时触发、数值为零、达到上限时的处理在实现前写清楚。'}

## 验收指标

{s.get('metric') or '原型阶段用机器人或试玩测出一个可计数的指标（例如 80% 的试玩者能复述规则）。'}
"""
    files["proto/proto-01.md"] = _fm("PROTO-01", "proto", "原型假设：核心循环好玩吗", ["CORE-LOOP"]) + f"""## 假设

如果玩家只玩核心循环最小的一版（{'、'.join(s['name'] for s in must[:2])}），他们会在第一局结束后主动再来一局，因为支柱「{pb['pillars'][0]['name'] if pb['pillars'] else '核心体验'}」在 10 分钟内就能被感受到。

## 成功标准

5 个试玩者里至少 4 个自发开第二局；机器人跑通一局无报错。

## 原型做法

灰盒：方块角色、无美术、只做一种敌人或一种关卡；不做局外成长、菜单和剧情。

## 判定时长

两天内给出结论。

## 结论

（试玩后填写：成立 / 不成立 / 需要换个问法，以及下一步）
"""
    made, kept = [], []
    for rel, txt in files.items():
        p = d / rel
        if p.exists():
            kept.append(str(p))
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(txt)
        made.append(str(p))
    return made, kept


@tool("genre_playbook", "Genre playbooks from the knowledge base (8 genres: survivors-like, platformer, puzzle-box, "
      "top-down bullet shooter, Slay-the-Spire-like deckbuilder, side-view brawler, top-down survival craft, "
      "Spiritfarer-like narrative journey). No genre: list them. genre=<id or name>: pillars, layered loops, must/optional "
      "systems, parameter baselines, traps, acceptance metrics. With project=<p> and write=true it scaffolds that project's "
      "design docs from the playbook (VISION with playbook:, CORE-LOOP with loop blocks, one SYS doc per must-have system, "
      "PROTO-01 hypothesis card); existing docs are never overwritten.",
      {"genre": {"type": "string"}, "project": {"type": "string"}, "write": {"type": "boolean", "default": False},
       "title": {"type": "string"}})
def genre_playbook(args):
    if not args.get("genre"):
        return {"playbooks": [{"id": c["id"], "title": c["title"], "aka": c.get("aka", []), "packs": c.get("packs", []),
                               "refs": c.get("refs", [])} for c in load_cards() if c["kind"] == "genre"]}
    gid = resolve_genre(args["genre"])
    if not gid:
        return {"error": f"no playbook matches {args['genre']}",
                "playbooks": [c["id"] for c in load_cards() if c["kind"] == "genre"]}
    pb = playbook(gid)
    res = {"playbook": pb}
    if args.get("write"):
        if not args.get("project"):
            return {"error": "write=true needs project"}
        made, kept = scaffold(pb, args["project"], args.get("title"))
        res.update(created=made, kept=kept, next="edit the docs into your game, then design_lint and design_review")
    return res
