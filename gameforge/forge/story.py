"""Narrative tools: a small branching-dialogue script language (.dlg) compiled to the JSON graph the Godot dialogue
runner plays, plus a linter (reachability, endings, flags set/used, line length) and a branch graph (mermaid).

.dlg syntax (indentation = 4 spaces for choice bodies):
    === keeper_intro                     # dialogue id (one or more per file)
    Old Keeper: The crypt wakes again.   # line: Speaker: text  (fullwidth ： works too; speaker carries over if omitted)
    <<set met_keeper=true>>              # set a flag (true/false/number/word)
    <<if quest_ember>>                   # following lines until <<endif>> only when flag is true
    <<endif>>
    -> I will. [set quest_ember=true]    # choice; body indented below; [if flag] shows it only when flag true
        Old Keeper: Clear the rooms.
        <<end>>
    -> Not yet.
        <<jump wait>>                    # jump to a label
    == wait                              # label
    Old Keeper: Then I will wait.
    <<end>>
Translations: a line "@en <text>" right after a line or a choice gives its English version (speaker optional,
carried over like the original). Compiled nodes then carry text_en / speaker_en, choices text_en; the game picks
the column for the current language (Loc.field). The linter checks every line has every language used.
"""
import json
import re
from pathlib import Path

from .core import WORKSHOP, write_json, Report
from .tools import tool, PROJ

BOX_W, BOX_LINES = 260, 2   # dialogue text area (px) and lines per page
LINE_MAX = BOX_W * BOX_LINES


def text_width(t):
    """Pixel width with the 10px pixel font: CJK/fullwidth glyphs 10px, Latin ~5px."""
    return sum(10 if ord(c) >= 0x2E80 else 5 for c in t)


TR_SEP, TR_KV = "\x1f", "\x1e"


def _split_tr(text):
    """'text<US>en<RS>translation...' -> (text, {lang: translation})."""
    parts = text.split(TR_SEP)
    tr = {}
    for p in parts[1:]:
        lang, _, t = p.partition(TR_KV)
        tr[lang] = t
    return parts[0], tr


def _val(v):
    v = v.strip()
    if v in ("true", "false"):
        return v == "true"
    try:
        return int(v)
    except ValueError:
        return v


def _sets(s):
    out = {}
    for part in re.findall(r"(\w+)\s*=\s*([\w\-]+)", s or ""):
        out[part[0]] = _val(part[1])
    return out


class _Compiler:
    def __init__(self, did):
        self.did, self.nodes, self.n, self.labels, self.pending_jumps = did, {}, 0, {}, []
        self.speaker = ""
        self.speaker_tr = {}

    def new(self, **kw):
        self.n += 1
        nid = f"n{self.n}"
        self.nodes[nid] = kw
        return nid

    def block(self, lines, cont=None, cond=None):
        """Compile a list of (indent, text) into a chain; returns (first_id, list_of_open_tail_ids)."""
        first, tails = None, []
        def link(nid):
            nonlocal first, tails
            if first is None:
                first = nid
            for t in tails:
                self.nodes[t]["next"] = nid
            tails = [nid]
        i = 0
        pending_set, pending_label = {}, None
        while i < len(lines):
            ind, text = lines[i]
            if text.startswith("== "):
                pending_label = text[3:].strip()
                i += 1
                continue
            if text.startswith("<<set"):
                pending_set.update(_sets(text[5:-2]))
                i += 1
                continue
            if text.startswith("<<if"):
                flag = text[4:-2].strip()
                body, j = [], i + 1
                while j < len(lines) and not lines[j][1].startswith("<<endif"):
                    body.append(lines[j]); j += 1
                f, t = self.block(body)
                if f:
                    hub = self.new(branch=[{"if": {flag: True}, "next": f}])
                    link(hub)
                    tails = [hub] + t
                i = j + 1
                continue
            if text == "<<end>>":
                if tails:
                    for t in tails:
                        self.nodes[t]["end"] = True
                    tails = []
                i += 1
                continue
            if text.startswith("<<jump"):
                target = text[6:-2].strip()
                for t in tails:
                    self.pending_jumps.append((t, target))
                if first is None:
                    first = ("jump", target)
                tails = []
                i += 1
                continue
            if text.startswith("->"):
                # gather consecutive choices at this indent
                choices = []
                while i < len(lines) and lines[i][1].startswith("->") and lines[i][0] == ind:
                    ctext, ctr = _split_tr(lines[i][1][2:].strip())
                    cond = dict((k, True) for k in re.findall(r"\[if\s+(\w+)\]", ctext))
                    cset = _sets(" ".join(re.findall(r"\[set\s+([^\]]+)\]", ctext)))
                    ctext = re.sub(r"\[(if|set)[^\]]*\]", "", ctext).strip()
                    body, j = [], i + 1
                    while j < len(lines) and lines[j][0] > ind:
                        body.append(lines[j]); j += 1
                    choices.append((ctext, cond, cset, body, ctr))
                    i = j
                if not tails:   # a choice needs a prompt node to hang from
                    link(self.new(speaker=self.speaker, text="…"))
                prompt = tails[-1]
                self.nodes[prompt]["choices"] = []
                new_tails = []
                for ctext, cond, cset, body, ctr in choices:
                    f, t = self.block(body)
                    ch = {"text": ctext}
                    for lang, tt in ctr.items():
                        ch[f"text_{lang}"] = re.sub(r"\[(if|set)[^\]]*\]", "", tt).strip()
                    if cond:
                        ch["if"] = cond
                    if cset:
                        ch["set"] = cset
                    if isinstance(f, tuple):
                        ch["next"] = f"@{f[1]}"
                    elif f:
                        ch["next"] = f
                    else:
                        ch["next"] = ""
                    self.nodes[prompt]["choices"].append(ch)
                    new_tails += t
                tails = new_tails
                continue
            text, tr = _split_tr(text)
            m = re.match(r"^([^:：]{0,40})[:：]\s*(.+)$", text)   # ASCII or fullwidth colon
            if m:
                if m.group(1).strip():
                    self.speaker = m.group(1).strip()
                node = {"speaker": self.speaker, "text": m.group(2).strip()}
            else:
                node = {"speaker": self.speaker, "text": text}
            for lang, tt in tr.items():
                mt = re.match(r"^([^:：]{0,40})[:：]\s*(.+)$", tt)
                if mt and mt.group(1).strip():
                    self.speaker_tr[lang] = mt.group(1).strip()
                node[f"speaker_{lang}"] = self.speaker_tr.get(lang, node["speaker"])
                node[f"text_{lang}"] = (mt.group(2) if mt else tt).strip()
            if pending_set:
                node["set"] = pending_set
                pending_set = {}
            nid = self.new(**node)
            if pending_label:
                self.labels[pending_label] = nid
                pending_label = None
            link(nid)
            i += 1
        return first, tails


def compile_text(src):
    graphs = {}
    cur, lines = None, []
    def flush():
        if cur is None:
            return
        c = _Compiler(cur)
        first, tails = c.block(lines)
        for t in tails:
            c.nodes[t]["end"] = True
        for nid, target in c.pending_jumps:
            c.nodes[nid]["next"] = c.labels.get(target, f"@missing:{target}")
        for n in c.nodes.values():
            for ch in n.get("choices", []):
                if str(ch.get("next", "")).startswith("@"):
                    ch["next"] = c.labels.get(ch["next"][1:], f"@missing:{ch['next'][1:]}")
        graphs[cur] = {"id": cur, "start": first if isinstance(first, str) else c.labels.get(first[1], ""), "nodes": c.nodes}
    for raw in src.splitlines():
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        if raw.startswith("=== "):
            flush()
            cur, lines = raw[4:].strip(), []
            continue
        mtr = re.match(r"^@([a-z]{2})\s+(.*)$", raw.strip())
        if mtr:            # translation of the previous line / choice
            if lines:
                pi, pt = lines[-1]
                lines[-1] = (pi, pt + TR_SEP + mtr.group(1) + TR_KV + mtr.group(2))
            continue
        ind = (len(raw) - len(raw.lstrip(" "))) // 4
        lines.append((ind, raw.strip()))
    flush()
    return graphs


def lint_graph(g, rep, known_flags=None):
    nodes = g["nodes"]
    did = g["id"]
    seen, stack, ends = set(), [g["start"]], 0
    while stack:
        n = stack.pop()
        if n in seen or n not in nodes:
            continue
        seen.add(n)
        node = nodes[n]
        if node.get("end"):
            ends += 1
        if node.get("next"):
            stack.append(node["next"])
        for c in node.get("choices", []) + node.get("branch", []):
            stack.append(c.get("next", ""))
    missing = [f"{k}->{v}" for k, n in nodes.items() for v in [n.get("next")] + [c.get("next") for c in n.get("choices", []) + n.get("branch", [])]
               if v and v not in nodes]
    rep.check(f"{did}: 跳转目标都存在", not missing, ", ".join(missing))
    rep.check(f"{did}: 所有节点可达", len(seen) == len(nodes), f"{len(seen)}/{len(nodes)}")
    rep.check(f"{did}: 至少一个结局", ends > 0, f"{ends}")
    dead = [k for k, n in nodes.items() if not n.get("end") and not n.get("next") and not n.get("choices") and not n.get("branch")]
    rep.check(f"{did}: 没有死胡同", not dead, ", ".join(dead))
    langs = sorted({k[5:] for n in nodes.values() for k in n if k.startswith("text_")} |
                   {k[5:] for n in nodes.values() for c in n.get("choices", []) for k in c if k.startswith("text_")})
    if langs:
        miss = [f"{k}:{l}" for k, n in nodes.items() if "text" in n and n.get("text") != "…" for l in langs if f"text_{l}" not in n] + \
               [f"{k}/{c['text']}:{l}" for k, n in nodes.items() for c in n.get("choices", []) for l in langs if f"text_{l}" not in c]
        rep.check(f"{did}: 每句台词和选项都有 {'/'.join(langs)} 译文", not miss, ", ".join(miss[:6]))
    long_ = [f"{k}({text_width(n.get(t, ''))}px)" for k, n in nodes.items() for t in ["text"] + [f"text_{l}" for l in langs]
             if text_width(n.get(t, "")) > LINE_MAX]
    rep.check(f"{did}: 台词不超过对话框容量（{BOX_LINES} 行 × {BOX_W}px）", not long_, ", ".join(long_))
    sets = {k for n in nodes.values() for k in (n.get("set") or {})} | \
           {k for n in nodes.values() for c in n.get("choices", []) for k in (c.get("set") or {})}
    used = {k for n in nodes.values() for c in n.get("choices", []) + n.get("branch", []) for k in (c.get("if") or {})}
    return sets, used


@tool("story_compile", "Compile .dlg dialogue scripts (projects/<p>/design/narrative/dialogue/*.dlg) into the JSON graphs "
      "the game plays (godot/data/dialogue/<id>.json), lint them (reachability, endings, dead ends, line length, flags "
      "used but never set) and write a branch graph (mermaid).", {"project": PROJ})
def story_compile(args):
    project = args.get("project", "ember_crypt")
    src_dir = WORKSHOP / "projects" / project / "design" / "narrative" / "dialogue"
    out_dir = WORKSHOP / "projects" / project / "godot" / "data" / "dialogue"
    rep = Report(f"story:{project}")
    graphs = {}
    for f in sorted(src_dir.glob("*.dlg")):
        graphs.update(compile_text(f.read_text()))
    all_sets, all_used = set(), set()
    mer = ["graph TD"]
    for did, g in graphs.items():
        write_json(out_dir / f"{did}.json", g)
        s, u = lint_graph(g, rep)
        all_sets |= s
        all_used |= u
        for k, n in g["nodes"].items():
            label = ("if " + ",".join(k for b in n["branch"] for k in b["if"]) if n.get("branch") else
                     (n.get("speaker", "") + ": " + n.get("text", ""))[:28]).replace('"', "'")
            mer.append(f'  {did}_{k}["{label}"]')
            if n.get("next"):
                mer.append(f"  {did}_{k} --> {did}_{n['next']}")
            for c in n.get("choices", []):
                mer.append(f'  {did}_{k} -- "{c["text"][:16]}" --> {did}_{c.get("next")}')
            for c in n.get("branch", []):
                mer.append(f'  {did}_{k} -. yes .-> {did}_{c.get("next")}')
    rep.check("条件里用到的旗标都有地方设置", all_used <= all_sets, ", ".join(sorted(all_used - all_sets)))
    rep.check("至少有一段对白", bool(graphs), f"{len(graphs)} 段")
    gp = WORKSHOP / "projects" / project / "design" / "narrative" / "dialogue_graph.md"
    gp.parent.mkdir(parents=True, exist_ok=True)
    gp.write_text("---\nid: dialogue-graph\ntype: narrative\ntitle: 对白分支图\nstatus: review\ngenerated: true\n---\n"
                  "# 对白分支图（自动生成）\n\n由 story_compile 从 [[story-chars]] 的 .dlg 脚本生成，勿手改。\n\n```mermaid\n" + "\n".join(mer) + "\n```\n")
    return {"dialogues": sorted(graphs), "flags_set": sorted(all_sets), "out": str(out_dir), "graph": str(gp),
            "check": rep.dict(), "check_text": rep.text()}
