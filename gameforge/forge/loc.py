"""Localisation workflow (LAUNCH_ROADMAP 4.6): export every player-facing text of a project for one language, import the
translations back into the design docs / dialogue scripts, and check them (coverage, placeholders, missing glyphs in the
font the game ships, text that grows too wide for the space the existing languages fit in).

What counts as translatable text (the design docs stay the single source of truth):
  - the strings table (DATA-STRINGS): one column per language (zh, en, ja …)
  - any other data-table field that already has a translated twin (name → name_en): the new language goes in name_<lang>
  - .dlg dialogue lines and choices: the new language is a "@<lang> text" line after the line (after its @en line)

Unit ids:  strings:<key>   <table>:<row key>:<field>   dlg:<file stem>:<n> (n = n-th text line or choice in the file)
Files:     projects/<p>/loc/<lang>.csv  (id, context, source, en, target, max_px) — open in any spreadsheet.
"""
import csv
import io
import re
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .core import WORKSHOP, ROOT, Report, write_json
from .design import ddir, load_all, write_table
from .tools import tool, PROJ

SOURCE = "zh"
LANG_NAMES = {"zh": "中文", "en": "English", "ja": "日本語", "ko": "한국어", "fr": "Français", "de": "Deutsch",
              "es": "Español", "ru": "Русский", "pt": "Português", "it": "Italiano"}
PLACEHOLDER = re.compile(r"%0?\d*[sd]|\{[a-zA-Z_0-9]*\}")
FONT_SIZE = 10          # the shipped pixel font is drawn at 10px
GROW = 1.15             # a translation may be this much wider than the widest existing language before it is flagged
BASELINE = (SOURCE, "en")   # languages the screens were laid out for
COLS = ["id", "context", "source", "en", "target", "max_px"]


def pdir(project):
    return WORKSHOP / "projects" / project


def _skip_dlg(s):
    return (not s or s.startswith("#") or s.startswith("===") or s.startswith("==") or s.startswith("<<")
            or s.startswith("@"))


def _dlg_units(path):
    """[(n, line index of the source line, source text, {lang: (line index, text)})] for one .dlg file."""
    lines = Path(path).read_text().splitlines()
    out, n = [], 0
    for i, raw in enumerate(lines):
        s = raw.strip()
        if _skip_dlg(s):
            if s.startswith("@") and out and re.match(r"^@([a-z]{2})\s+", s):
                m = re.match(r"^@([a-z]{2})\s+(.*)$", s)
                last = out[-1]
                if i - 1 == max([last[1]] + [v[0] for v in last[3].values()]):   # directly below the unit
                    last[3][m.group(1)] = (i, m.group(2))
            continue
        n += 1
        text = s[2:].strip() if s.startswith("->") else s
        text = re.sub(r"\s*\[(set|if)[^\]]*\]\s*$", "", text)     # choice conditions are not text
        out.append((n, i, text, {}))
    return out


def dialogue_files(project):
    return sorted((ddir(project) / "narrative").rglob("*.dlg")) if (ddir(project) / "narrative").exists() else []


def languages(project):
    """Languages the project already has: the strings table columns (source first)."""
    for d in load_all(project):
        for blk in d["data"]:
            if blk["table"] == "strings" and blk["rows"]:
                langs = []
                for r in blk["rows"]:
                    langs += [k for k in r if k != "id" and k not in langs]
                return sorted(langs, key=lambda l: (l != SOURCE, l != "en", l))
    return [SOURCE, "en"]


def collect(project, lang):
    """Every translatable unit: {id, context, source, en, target, kind, where…}."""
    units = []
    for d in load_all(project):
        for bi, blk in enumerate(d["data"]):
            rows, key = blk["rows"], blk["key"]
            if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
                continue
            if blk["table"] == "strings":
                for r in rows:
                    units.append({"id": f"strings:{r.get('id')}", "context": f"界面字符串（{d['meta'].get('id')}）",
                                  "source": str(r.get(SOURCE, "")), "en": str(r.get("en", "")),
                                  "target": str(r.get(lang, "") or ""), "kind": "strings", "doc": d["path"], "block": bi})
                continue
            fields = sorted({k[:-3] for r in rows for k in r if k.endswith("_en") and k[:-3] in r})
            for r in rows:
                for f in fields:
                    if not str(r.get(f, "")).strip():
                        continue
                    units.append({"id": f"{blk['table']}:{r.get(key)}:{f}",
                                  "context": f"数据表 {blk['table']} 的 {f}（{d['meta'].get('id')}）",
                                  "source": str(r.get(f, "")), "en": str(r.get(f + "_en", "")),
                                  "target": str(r.get(f"{f}_{lang}", "") or ""), "kind": "field", "doc": d["path"],
                                  "block": bi, "row": r.get(key), "key": key, "field": f})
    from .story import LINE_MAX
    for f in dialogue_files(project):
        for n, _i, text, tr in _dlg_units(f):
            units.append({"id": f"dlg:{f.stem}:{n}", "context": f"对白 {f.name} 第 {n} 句", "source": text,
                          "en": tr.get("en", (0, ""))[1], "target": tr.get(lang, (0, ""))[1] if lang != SOURCE else text,
                          "kind": "dlg", "file": str(f), "n": n, "max_px": LINE_MAX})
    return units


# ---------- font: glyph coverage and pixel widths ----------

def shipped_font(project=None):
    """The font file the game actually ships (web build or template), else the bundled Fusion Pixel zh_hans."""
    cands = []
    if project:
        cands += sorted((pdir(project) / "web" / "font").glob("*.woff2"))
    cands += sorted((ROOT / "templates" / "web_forge" / "font").glob("*.woff2"))
    cands += sorted((WORKSHOP / "vendor" / "fusion-pixel").glob("*zh_hans*.woff2"))
    return cands[0] if cands else None


@lru_cache(maxsize=8)
def _font(path):
    return ImageFont.truetype(str(path), FONT_SIZE)


def _raster(font, ch):
    img = Image.new("L", (32, 20))
    ImageDraw.Draw(img).text((4, 2), ch, font=font, fill=255)
    return img.tobytes()


@lru_cache(maxsize=8)
def _notdef(path):
    f = _font(path)
    return _raster(f, chr(0x10FFFD)), _raster(f, chr(0xFFFF))


def missing_glyphs(text, font_path):
    f, nd = _font(font_path), _notdef(font_path)
    bad = []
    for ch in dict.fromkeys(PLACEHOLDER.sub("", text)):
        if ch.isspace() or ord(ch) < 0x21:
            continue
        r = _raster(f, ch)
        if r in nd or not any(r):
            bad.append(ch)
    return bad


def width(text, font_path):
    if not font_path:
        from .story import text_width
        return text_width(text)
    return max((round(_font(font_path).getlength(line)) for line in str(text).split("\n")), default=0)


def _placeholders(s):
    return sorted(PLACEHOLDER.findall(s or ""))


def _put(row, key, val, after):
    """Set row[key], placing a new key right after `after` so the docs read zh, en, ja … side by side."""
    if key in row or after not in row:
        row[key] = val
        return row
    items = list(row.items())
    i = [k for k, _ in items].index(after) + 1
    row.clear()
    row.update(items[:i] + [(key, val)] + items[i:])
    return row


# ---------- tools ----------

@tool("loc_export", "Export every player-facing text of a project for one language to projects/<p>/loc/<lang>.csv "
      "(id, context, source=zh, en, target, max_px): the strings table, translated data fields (name → name_<lang>) "
      "and .dlg dialogue lines. Existing translations are filled in; only_missing=true keeps just the untranslated ones.",
      {"project": PROJ, "lang": {"type": "string", "description": "language code, e.g. ja, ko, fr"},
       "only_missing": {"type": "boolean", "default": False}}, ["project", "lang"])
def loc_export(args):
    project, lang = args["project"], args["lang"].strip().lower()
    if not re.fullmatch(r"[a-z]{2}", lang):
        raise ValueError("lang must be a two-letter code such as ja")
    font = shipped_font(project)
    units = collect(project, lang)
    if lang != SOURCE and not any(u["id"] == f"strings:lang.{lang}" for u in units) and any(u["kind"] == "strings" for u in units):
        units.append({"id": f"strings:lang.{lang}", "context": "设置里显示的语言名（所有语言列都写这个名字）",
                      "source": LANG_NAMES.get(lang, lang), "en": LANG_NAMES.get(lang, lang), "target": "", "kind": "strings"})
    for u in units:
        if u["kind"] != "dlg":
            u["max_px"] = int(max(width(u["source"], font), width(u["en"], font)) * GROW) or ""
    if args.get("only_missing"):
        units = [u for u in units if not u["target"].strip()]
    out = pdir(project) / "loc"
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{lang}.csv"
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, COLS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(units)
    kinds = {k: sum(u["kind"] == k for u in units) for k in ("strings", "field", "dlg")}
    return {"file": str(path), "units": len(units), "kinds": kinds,
            "translated": sum(bool(u["target"].strip()) for u in units),
            "hint": f"填 target 列后调用 loc_import(project, lang='{lang}')；也可以直接把 rows=[{{id, target}}] 传给 loc_import"}


def _read_rows(args, project, lang):
    if args.get("rows"):
        return args["rows"]
    f = Path(args.get("file") or pdir(project) / "loc" / f"{lang}.csv").expanduser()
    if not f.is_absolute():
        f = WORKSHOP / f
    return list(csv.DictReader(io.StringIO(f.read_text(encoding="utf-8-sig"))))


@tool("loc_import", "Write translations for one language back into the project: strings table column <lang>, data "
      "fields <field>_<lang>, and '@<lang> …' lines in .dlg files. Reads projects/<p>/loc/<lang>.csv (or `file`, or "
      "inline `rows`: [{id, target}]). Empty targets are skipped. Then run design_export / project_build and loc_check.",
      {"project": PROJ, "lang": {"type": "string"}, "file": {"type": "string"},
       "rows": {"type": "array", "items": {"type": "object"}}}, ["project", "lang"])
def loc_import(args):
    project, lang = args["project"], args["lang"].strip().lower()
    if not re.fullmatch(r"[a-z]{2}", lang) or lang == SOURCE:
        raise ValueError("lang must be a two-letter code other than the source language")
    given = {str(r.get("id", "")).strip(): str(r.get("target", "") or "").strip() for r in _read_rows(args, project, lang)}
    given = {k: v for k, v in given.items() if k and v}
    units = {u["id"]: u for u in collect(project, lang)}
    unknown = [k for k in given if k not in units and not k.startswith("strings:")]
    written, per_doc, per_dlg = 0, {}, {}
    strings_doc = next((u for u in units.values() if u["kind"] == "strings"), None)
    for k, v in given.items():
        u = units.get(k)
        if u is None and k.startswith("strings:") and strings_doc:        # a new key such as lang.ja
            per_doc.setdefault((strings_doc["doc"], strings_doc["block"]), []).append(("new", k[8:], v))
        elif u is None:
            continue
        elif u["kind"] in ("strings", "field"):
            per_doc.setdefault((u["doc"], u["block"]), []).append((u["kind"], u, v))
        else:
            per_dlg.setdefault(u["file"], {})[u["n"]] = v
    langs = languages(project)
    for (doc, bi), changes in per_doc.items():
        d = next(x for x in load_all(project) if x["path"] == doc)
        rows = d["data"][bi]["rows"]
        key = d["data"][bi]["key"]
        for kind, u, v in changes:
            if kind == "new":
                row = next((r for r in rows if str(r.get("id")) == u), None)
                if row is None:
                    rows.append({"id": u, **{l: v for l in langs if l != lang}, lang: v})
                else:
                    _put(row, lang, v, langs[-1])
            else:
                rk = u["id"].split(":", 1)[1] if kind == "strings" else u["row"]
                row = next(r for r in rows if str(r.get("id" if kind == "strings" else key)) == str(rk))
                if kind == "strings":
                    _put(row, lang, v, [l for l in langs if l in row][-1] if any(l in row for l in langs) else "id")
                else:
                    _put(row, f"{u['field']}_{lang}", v, f"{u['field']}_en")
            written += 1
        if any(k == "strings" or k == "new" for k, _, _ in changes):
            for r in rows:                      # keep every row with the same column set
                _put(r, lang, r.get(lang, ""), [l for l in langs if l in r and l != lang][-1])
        write_table(doc, bi, rows)
    for f, tr in per_dlg.items():
        lines = Path(f).read_text().splitlines()
        units_f = _dlg_units(f)
        inserts = []
        for n, i, _t, have in units_f:
            if n not in tr:
                continue
            ind = re.match(r"^\s*", lines[i]).group(0)
            if lang in have:
                lines[have[lang][0]] = f"{ind}@{lang} {tr[n]}"
            else:
                after = max([i] + [p for p, _ in have.values()])
                inserts.append((after, f"{ind}@{lang} {tr[n]}"))
            written += 1
        for after, line in sorted(inserts, reverse=True):
            lines.insert(after + 1, line)
        Path(f).write_text("\n".join(lines) + "\n")
    return {"written": written, "unknown_ids": unknown[:20], "docs": sorted({d for d, _ in per_doc}),
            "dialogue_files": sorted(per_dlg), "next": "design_export / project_build，然后 loc_check"}


@tool("loc_check", "Check a project's translations for each language: every text translated, placeholders (%d, %s, {x}) "
      "kept, every character present in the font the game ships (missing glyphs show as boxes), and translations not "
      "much wider than the space the existing languages fit in (max_px). Writes review/LOC_CHECK.md and review/loc.json.",
      {"project": PROJ, "langs": {"type": "array", "items": {"type": "string"}},
       "font": {"type": "string", "description": "font file to check glyphs against (default: the one the game ships)"}},
      ["project"])
def loc_check(args):
    project = args["project"]
    langs = [l for l in (args.get("langs") or languages(project))]
    font = Path(args["font"]).expanduser() if args.get("font") else shipped_font(project)
    rep = Report(f"loc:{project}")
    res = {"font": str(font) if font else None, "langs": {}}
    for lang in langs:
        units = collect(project, lang)
        if not units:
            continue
        miss, ph, glyph, wide = [], [], {}, []
        for u in units:
            t = u["source"] if lang == SOURCE else u["target"]
            if not t.strip():
                if lang != SOURCE:
                    miss.append(u["id"])
                continue
            if lang != SOURCE and _placeholders(t) != _placeholders(u["source"]):
                ph.append(f"{u['id']}：{_placeholders(u['source'])} → {_placeholders(t)}")
            if font:
                for ch in missing_glyphs(t, font):
                    glyph.setdefault(ch, u["id"])
            if lang not in BASELINE:       # zh and en are what the layout was made for; others must fit there
                if u["kind"] == "dlg":
                    limit = u["max_px"]
                else:
                    limit = int(max(width(u["source"], font), width(u["en"], font)) * GROW)
                w = width(t, font)
                if limit and w > limit and w - limit >= 6:
                    wide.append(f"{u['id']}：{w}px > {limit}px「{t[:24]}」")
        n = len(units)
        done = n - len(miss)
        res["langs"][lang] = {"units": n, "translated": done, "missing": miss[:50], "placeholders": ph[:50],
                              "missing_glyphs": "".join(glyph), "glyph_examples": dict(list(glyph.items())[:10]),
                              "too_wide": wide[:50]}
        name = LANG_NAMES.get(lang, lang)
        rep.check(f"{name}（{lang}）全部翻译", not miss, f"{done}/{n}" + (f"，缺 {', '.join(miss[:5])}" if miss else ""))
        rep.check(f"{name}（{lang}）占位符一致", not ph, "；".join(ph[:3]))
        rep.check(f"{name}（{lang}）字体有全部字形", not glyph,
                  (f"缺 {len(glyph)} 个字：{''.join(list(glyph)[:20])}（例如 {next(iter(glyph.values()))}）" if glyph
                   else f"字体 {font.name if font else '未找到'}"))
        if lang not in BASELINE:  # width is advice: a wide string may still fit; it is listed for a screenshot check
            res["langs"][lang]["width_ok"] = not wide
    out = pdir(project) / "review"
    out.mkdir(parents=True, exist_ok=True)
    md = [f"# 多语言检查：{project}", "", f"字体：`{Path(res['font']).name if res['font'] else '未找到'}`", "",
          "```", rep.text(), "```", ""]
    for lang, r in res["langs"].items():
        if r["too_wide"]:
            md += [f"## {LANG_NAMES.get(lang, lang)}：可能放不下（比现有语言宽 {int((GROW - 1) * 100)}% 以上，请截图确认）", ""]
            md += [f"- {w}" for w in r["too_wide"][:30]] + [""]
    (out / "LOC_CHECK.md").write_text("\n".join(md))
    write_json(out / "loc.json", res)
    res["check"] = rep.dict()
    res["check_text"] = rep.text()
    res["report"] = str(out / "LOC_CHECK.md")
    return res
