"""Chiptune songwriter: a short song spec -> a 4-channel NES-style arrangement -> seamless WAV loop.

Benchmarks: Shovel Knight / Celeste. What we copy from them is structure, not notes:
  - a one-bar motif that comes back (memorable), varied to fit each chord (not monotone),
  - periods of 4 bars ending in a cadence (half cadence at bar 4, full cadence at bar 8),
  - A-B-A' form with the return slightly embellished,
  - classic NES channel roles: pulse lead with a fake echo, quiet pulse arpeggio, triangle bass, noise + kick drums.

Song spec (JSON, specs/music/<name>.json):
{
  "name": "music_crypt", "bpm": 100, "key": "A", "mode": "minor", "seed": 7, "feel": "explore",
  "sections": {"A": {"chords": ["i","VI","III","VII","i","VI","iv","V"], "bass": "pulse", "drums": "walk", "arp": false},
               "B": {"chords": [...], "bass": "walk", "drums": "drive", "arp": true}},
  "form": ["A", "B", "A'"],                 # A' = A again with echo, arpeggio and a new final cadence
  "motif_from": "music_title",              # optional: open with the title theme's motif (theme reuse across songs)
  "layers": true | {"base": [...], "melody": [...], "drive": [...]}   # optional: also write synced stems (below)
}
Layered (adaptive) music: with "layers" the song is also written as stems of equal length that loop together —
<name>_base.wav (bass, kick, hats), <name>_melody.wav (lead, echo), <name>_drive.wav (arpeggio, snare and extra
percussion from "layer_drums", default drive). music.json lists them with the states the game switches between
(calm = base, explore = base + melody, combat = all); the web Audio.music plays them in sync and Audio.intensity(state)
fades layers in and out on the beat.
Chords are roman numerals on the mode's degrees; UPPER case = major triad, lower = minor, "o" suffix = diminished,
so "V" in a minor key is the harmonic-minor dominant (raised leading tone).
"""
import math
from pathlib import Path

import numpy as np

from .core import WORKSHOP, Report, write_json
from .sfx import SR, NOTE, midi, osc, write_wav, check_audio, normalize, loudness, TARGET
from .tools import tool, PROJ

MODES = {"major": [0, 2, 4, 5, 7, 9, 11], "minor": [0, 2, 3, 5, 7, 8, 10], "dorian": [0, 2, 3, 5, 7, 9, 10],
         "phrygian": [0, 1, 3, 5, 7, 8, 10], "mixolydian": [0, 2, 4, 5, 7, 9, 10]}
ROMAN = ["i", "ii", "iii", "iv", "v", "vi", "vii"]

# one-bar rhythm templates (16 steps): n > 0 = note of n steps, -n = rest of n steps, 0 = continuation
RHYTHMS = {
    "explore": [[4, 0, 0, 0, 2, 0, 2, 0, 3, 0, 0, 1, 4, 0, 0, 0], [2, 0, 2, 0, 4, 0, 0, 0, 2, 0, 1, 1, 4, 0, 0, 0],
                [3, 0, 0, 1, 2, 0, 2, 0, 6, 0, 0, 0, 0, 0, 2, 0], [-2, 0, 2, 0, 2, 0, 2, 0, 4, 0, 0, 0, 4, 0, 0, 0]],
    "calm": [[6, 0, 0, 0, 0, 0, 2, 0, 8, 0, 0, 0, 0, 0, 0, 0], [4, 0, 0, 0, 4, 0, 0, 0, 6, 0, 0, 0, 0, 0, 2, 0],
             [8, 0, 0, 0, 0, 0, 0, 0, 4, 0, 0, 0, 4, 0, 0, 0]],
    "drive": [[2, 0, 1, 1, 2, 0, 2, 0, 1, 1, 2, 0, 2, 0, 2, 0], [1, 1, 1, 1, 2, 0, 2, 0, 4, 0, 0, 0, 2, 0, 2, 0],
              [3, 0, 0, 3, 0, 0, 2, 0, 3, 0, 0, 3, 0, 0, 2, 0]],
}
CADENCE = {"explore": [4, 0, 0, 0, 2, 0, 2, 0, 8, 0, 0, 0, 0, 0, 0, 0],
           "calm": [8, 0, 0, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0],
           "drive": [2, 0, 2, 0, 2, 0, 2, 0, 8, 0, 0, 0, 0, 0, 0, 0]}
DRUMS = {   # step -> instrument per bar; "fill" bars replace the second half with a snare roll
    "none": {},
    "soft": {"hat": [0, 4, 8, 12], "kick": [0]},
    "walk": {"kick": [0, 8], "snare": [4, 12], "hat": [2, 6, 10, 14]},
    "drive": {"kick": [0, 3, 8, 11], "snare": [4, 12], "hat": list(range(0, 16, 2))},
    "boss": {"kick": [0, 3, 6, 8, 11, 14], "snare": [4, 12], "hat": list(range(16))},
}
MIX = {"lead": 0.24, "echo": 0.09, "arp": 0.08, "bass": 0.34, "kick": 0.5, "snare": 0.22, "hat": 0.06}


# ------------------------------------------------------------------ theory
def chord_tones(sym, root_pc, scale):
    """Roman numeral -> (chord root pitch class offset, [semitone offsets of the triad])."""
    s = sym.rstrip("7")
    dim = s.endswith("o")
    s = s.rstrip("o")
    deg = ROMAN.index(s.lower())
    r = scale[deg]
    third = 4 if s.isupper() else 3
    fifth = 6 if dim else 7
    tones = [r, r + third, r + fifth]
    if sym.endswith("7"):
        tones.append(r + (10 if s.isupper() or not dim else 9))
    return r, tones


def pitch_palette(tones, scale, lo, hi, root_pc):
    """Allowed melody pitches over a chord: scale tones that do not clash (a semitone above/below a chord tone),
    plus the chord tones themselves (so the raised leading tone over V is allowed)."""
    ct = {(root_pc + t) % 12 for t in tones}
    sc = {(root_pc + t) % 12 for t in scale}
    ok = set(ct)
    for p in sc:
        if any(((p - c) % 12) in (1, 11) for c in ct) and p not in ct:
            continue
        ok.add(p)
    pal = [m for m in range(lo, hi + 1) if m % 12 in ok]
    chord = [m for m in pal if m % 12 in ct]
    return pal, chord


# ------------------------------------------------------------------ melody
def _nearest(cands, x):
    return min(cands, key=lambda m: (abs(m - x), m))


def make_motif(rng, feel, avoid=()):
    pool = [r for r in RHYTHMS[feel] if r not in avoid] or RHYTHMS[feel]
    rhythm = list(pool[int(rng.integers(0, len(pool)))])
    n = sum(1 for v in rhythm if v > 0)
    steps = rng.choice([-2, -1, -1, 0, 1, 1, 2, 3, -3], size=n, p=[.12, .17, .17, .06, .17, .17, .1, .02, .02])
    steps[0] = 0
    return {"rhythm": rhythm, "steps": [int(s) for s in steps]}


def realize_bar(rhythm, steps, palette, chord, start, rng, end_on=None, center=None, span=9):
    """Turn a rhythm + contour (palette-index steps) into notes over one chord.
    Strong beats (steps 0 and 8) land on chord tones; the last note can be forced (cadence)."""
    notes = []
    cur = _nearest(chord, start)
    onsets = [(i, v) for i, v in enumerate(rhythm) if v != 0]
    k = 0
    for j, (i, v) in enumerate(onsets):
        if v < 0:
            continue
        step = steps[k] if k < len(steps) else 0
        k += 1
        idx = palette.index(_nearest(palette, cur))
        idx = int(np.clip(idx + step, 0, len(palette) - 1))
        p = palette[idx]
        if center is not None and abs(p - center) > span:                # gravity back to the middle of the range
            idx = int(np.clip(idx - np.sign(p - center) * 2, 0, len(palette) - 1))
            p = palette[idx]
        if i in (0, 8):
            p = _nearest(chord, p)
        last = all(v2 <= 0 for _, v2 in onsets[j + 1:])
        if last and end_on is not None:
            p = _nearest([m for m in chord if m % 12 == end_on % 12] or chord, p)
        notes.append((i, v, p))
        cur = p
    return notes


def compose(spec):
    """Returns the arrangement: list of bars, each {"chord", "lead": [(step, len, midi)], "bass": [...], "arp": bool,
    "drums": name, "fill": bool}."""
    rng = np.random.default_rng(spec.get("seed", 1))
    feel = spec.get("feel", "explore")
    scale = MODES[spec.get("mode", "minor")]
    root_pc = NOTE[spec.get("key", "A")]
    center = 60 + root_pc + (12 if root_pc < 5 else 0)
    lo, hi = center - 9, center + 10
    bass_root = 36 + root_pc
    motifs = {}
    bars = []
    prev = center
    form = spec.get("form", ["A", "B", "A'"])
    for si, sec_name in enumerate(form):
        base = sec_name.rstrip("'")
        sec = spec["sections"][base]
        reprise = sec_name.endswith("'")
        if base not in motifs:     # each section gets its own pair of motifs with different rhythms
            used = [m["rhythm"] for pair in motifs.values() for m in pair]
            a = make_motif(rng, feel, used)
            if not motifs and spec.get("motif"):            # theme reuse: open with another song's motif
                a = {"rhythm": list(spec["motif"]["rhythm"]), "steps": list(spec["motif"]["steps"])}
            motifs[base] = [a, make_motif(rng, feel, used + [a["rhythm"]])]
            if len(motifs) == 1:
                spec["_motif"] = a
        m1, m2 = motifs[base]
        chords = sec["chords"]
        for b, sym in enumerate(chords):
            r, tones = chord_tones(sym, root_pc, scale)
            pal, ch = pitch_palette(tones, scale, lo, hi, root_pc)
            phrase_pos = b % 4
            last_of_section = b == len(chords) - 1
            if phrase_pos == 3:                                    # cadence bar: long note on a chord tone
                rhythm = CADENCE[feel]
                steps = [int(x) for x in rng.choice([-1, 1, -2, 2], size=8)]
                end = root_pc if (last_of_section and si == len(form) - 1 and sym.lower().startswith("i")) else None
                if reprise and last_of_section:
                    steps = [1, 1, 1, 2, 0, 0, 0, 0]               # rising tag on the reprise ending
                notes = realize_bar(rhythm, steps, pal, ch, prev, rng, end_on=end, center=center)
            elif phrase_pos in (0, 1):                             # motif, then motif again over the next chord
                notes = realize_bar(m1["rhythm"], m1["steps"], pal, ch, prev, rng, center=center)
            else:                                                  # contrasting bar (second motif)
                mm = m2 if not (reprise and b >= 4) else make_motif(rng, feel, [m1["rhythm"]])
                notes = realize_bar(mm["rhythm"], mm["steps"], pal, ch, prev, rng, center=center)
            if notes:
                prev = notes[-1][2]
            bass = bass_line(sec.get("bass", "pulse"), bass_root + r, tones, rng)
            bars.append({"section": sec_name, "chord": sym, "tones": [root_pc + t for t in tones], "lead": notes,
                         "bass": bass, "arp": bool(sec.get("arp")) or reprise, "echo": reprise or bool(sec.get("echo")),
                         "drums": sec.get("drums", "walk"), "fill": last_of_section and sec.get("drums", "walk") != "none",
                         "scale": [(root_pc + t) % 12 for t in scale], "palette": [m % 12 for m in pal]})
    return bars


def bass_line(kind, root, tones, rng):
    r = root - 12 if root - 12 >= 33 else root
    fifth = r + (tones[2] - tones[0])
    if kind == "hold":
        return [(0, 16, r)]
    if kind == "half":
        return [(0, 8, r), (8, 8, fifth)]
    if kind == "walk":
        third = r + (tones[1] - tones[0])
        return [(0, 4, r), (4, 4, third), (8, 4, fifth), (12, 4, r + 12)]
    if kind == "octave":
        return [(i, 2, r + (12 if (i // 2) % 2 else 0)) for i in range(0, 16, 2)]
    return [(0, 3, r), (3, 3, r), (6, 2, fifth), (8, 3, r), (11, 3, r), (14, 2, fifth)]   # "pulse"


# ------------------------------------------------------------------ synthesis
def _env(n, a=.004, d=.08, s=.6, r=.03):
    t = np.arange(n) / SR
    dur = n / SR
    e = np.where(t < a, t / a, np.where(t < a + d, 1 - (1 - s) * (t - a) / d, s))
    rel = np.clip((dur - t) / r, 0, 1)
    return e * rel


def tone(wave_, f, n, duty=.5, vib=0.0, a=.004, d=.08, s=.6, r=.03):
    t = np.arange(n) / SR
    if vib:
        f = f * (1 + vib * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - .18) / .15, 0, 1))   # delayed vibrato
    ph = np.cumsum(np.full(n, 1.0) * f) / SR
    return osc(wave_, ph, duty) * _env(n, a, d, s, r)


def kick(n):
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(150 * 2 ** (-t * 22) + 45) / SR) * np.exp(-t * 18)


def snare(n, rng):
    t = np.arange(n) / SR
    noise = np.repeat(rng.uniform(-1, 1, n // 2 + 1), 2)[:n]
    return (0.8 * noise + 0.4 * np.sin(2 * np.pi * 185 * t)) * np.exp(-t * 22)


def hat(n, rng):
    x = rng.uniform(-1, 1, n)
    x = np.diff(np.concatenate([[0], x]))
    return x * np.exp(-np.arange(n) / SR * 90) * .5


LAYERS = {"base": ["bass", "kick", "hat"], "melody": ["lead", "echo"], "drive": ["arp", "snare", "perc"]}
LAYER_GAIN = {"drive": 3.2}      # the drive layer is sparse; lift it so combat is clearly bigger than explore
STATES = {"calm": ["base"], "explore": ["base", "melody"], "combat": ["base", "melody", "drive"]}


def render(spec, stems=False):
    """The song as a mono mix (y, bars); with stems=True also {layer: stem} that sum to the same mix."""
    bars = compose(spec)
    rng = np.random.default_rng(spec.get("seed", 1) + 99)
    step = 60 / spec.get("bpm", 100) / 4
    S = int(round(step * SR))
    total = len(bars) * 16 * S
    tail = 32 * S
    ch = {k: np.zeros(total + tail) for k in ("lead", "echo", "arp", "bass", "kick", "snare", "hat", "perc")}
    layered = bool(spec.get("layers")) and stems
    lead_duty = {"calm": .5, "explore": .5, "drive": .25}.get(spec.get("feel", "explore"), .5)
    for bi, bar in enumerate(bars):
        b0 = bi * 16 * S
        for st, ln, m in bar["lead"]:
            n = ln * S
            y = tone("square", midi(m), n, lead_duty, vib=.008 if ln >= 4 else 0, s=.55)
            ch["lead"][b0 + st * S: b0 + st * S + n] += y
            if bar["echo"]:
                e0 = b0 + (st + 3) * S
                ch["echo"][e0:e0 + n] += tone("square", midi(m), n, .125, s=.5)
        for st, ln, m in bar["bass"]:
            n = ln * S
            ch["bass"][b0 + st * S: b0 + st * S + n] += tone("triangle", midi(m), n, d=.02, s=.9, r=.02)
        if bar["arp"]:
            tones = bar["tones"]
            for k in range(16):
                m = 60 + tones[k % len(tones)] % 12 + (12 if k % 8 >= 4 else 0)
                ch["arp"][b0 + k * S: b0 + (k + 1) * S] += tone("square", midi(m), S, .125, d=.03, s=.3, r=.01)
        pat = DRUMS.get(bar["drums"], {})
        for inst, steps in pat.items():
            for k in steps:
                if bar["fill"] and k >= 8:
                    continue
                p0 = b0 + k * S
                n = int((.16 if inst == "kick" else .12 if inst == "snare" else .04) * SR)
                ch[inst][p0:p0 + n] += {"kick": lambda: kick(n), "snare": lambda: snare(n, rng), "hat": lambda: hat(n, rng)}[inst]() * \
                    (1.0 if inst != "hat" or k % 4 == 0 else .6)
        if layered:                                           # extra percussion only the drive layer carries
            extra = DRUMS.get(spec.get("layer_drums", "drive"), {})
            for inst, steps in extra.items():
                for k in steps:
                    if k in pat.get(inst, []) or (bar["fill"] and k >= 8):
                        continue
                    p0 = b0 + k * S
                    n = int((.16 if inst == "kick" else .12 if inst == "snare" else .04) * SR)
                    ch["perc"][p0:p0 + n] += {"kick": lambda: kick(n), "snare": lambda: snare(n, rng), "hat": lambda: hat(n, rng)}[inst]() * \
                        (MIX[inst] / MIX["snare"]) * .8
        if bar["fill"]:                                       # snare roll into the next section
            for j, k in enumerate([8, 10, 12, 13, 14, 15]):
                p0 = b0 + k * S
                n = int(.1 * SR)
                ch["snare"][p0:p0 + n] += snare(n, rng) * (.5 + .1 * j)
    MIX.setdefault("perc", MIX["snare"])
    for v in ch.values():                                     # wrap echo/release tails: seamless loop
        v[:tail] += v[total:total + tail]
    y = sum(MIX[k] * v[:total] for k, v in ch.items() if k != "perc")
    y = y - y.mean()
    y = np.tanh(1.4 * y / (np.abs(y).max() or 1)) / math.tanh(1.4)
    y = normalize(y, TARGET["music"])                         # loudness target, peaks ≤ -1 dBFS
    if not layered:
        return (y, bars, None) if stems else (y, bars)
    groups = spec["layers"] if isinstance(spec["layers"], dict) else LAYERS
    raw = {name: LAYER_GAIN.get(name, 1.0) * sum(MIX[k] * ch[k][:total] for k in keys) for name, keys in groups.items()}
    full = sum(raw.values())
    full = full - full.mean()
    g = 10 ** ((TARGET["music"] - loudness(full)) / 20)
    g = min(g, 0.89 / (float(np.abs(full).max()) or 1))       # all layers on together stays under -1 dBFS
    st = {name: (v - v.mean()) * g for name, v in raw.items()}
    return y, bars, st


def check_song(spec, y, bars, rep):
    name = spec["name"]
    peak = float(np.abs(y).max())
    rep.check(f"{name}: 不削波（峰值 ≤ -0.5 dBFS）", peak <= 0.95, f"{20 * math.log10(max(peak, 1e-9)):.1f} dBFS")
    rep.check(f"{name}: 无直流偏移", abs(float(y.mean())) < 0.01, f"{y.mean():.4f}")
    rep.check(f"{name}: 时长 20–120 秒", 20 <= len(y) / SR <= 120, f"{len(y) / SR:.1f}s")
    w = int(.05 * SR)                                   # loop seam: loudness just before and after the wrap match
    r_end, r_start = float(np.sqrt(np.mean(y[-w:] ** 2))), float(np.sqrt(np.mean(y[:w] ** 2)))
    ratio = r_start / max(r_end, 1e-6)
    rep.check(f"{name}: 循环接缝无断层（首尾响度比 0.4–2.5）", 0.4 <= ratio <= 2.5, f"{ratio:.2f}")
    lead = [m for b in bars for (_, _, m) in b["lead"]]
    out = [m for b in bars for (_, _, m) in b["lead"] if m % 12 not in b["palette"]]
    rep.check(f"{name}: 旋律音都在调内或和弦内", not out, f"{len(out)} 个越界")
    rep.check(f"{name}: 旋律音域 ≤ 1.5 个八度", max(lead) - min(lead) <= 19, f"{max(lead) - min(lead)} 个半音")
    rhythms = [tuple(v for _, v, _ in b["lead"]) for b in bars]
    body = [r for b, r in zip(bars, rhythms) if r != tuple(v for v in CADENCE[spec.get("feel", "explore")] if v)]
    main = max(set(body), key=body.count) if body else ()
    motif = rhythms.count(main) / len(bars)
    rep.check(f"{name}: 主动机反复出现（占 30%–70% 小节）", .3 <= motif <= .7, f"{motif:.0%}")
    seen, dup = set(), 0
    for b in bars:
        k = tuple((st, v, m) for st, v, m in b["lead"])
        dup += k in seen
        seen.add(k)
    rep.check(f"{name}: 不单调（完全相同的小节 ≤ 50%）", dup / len(bars) <= .5, f"{dup / len(bars):.0%}")
    rep.check(f"{name}: 段落结构 {'-'.join(spec.get('form', []))}", len(set(b['section'] for b in bars)) >= 2)
    first = bars[0]["chord"].lower().rstrip("7")
    rep.check(f"{name}: 以主和弦开始（循环回到家）", first == "i", bars[0]["chord"])
    bpm = spec.get("bpm", 100)
    lo, hi = {"calm": (60, 100), "explore": (85, 125), "drive": (125, 180)}.get(spec.get("feel", "explore"), (60, 180))
    rep.check(f"{name}: 速度符合情绪（{spec.get('feel')} {lo}–{hi} bpm）", lo <= bpm <= hi, f"{bpm} bpm")
    return rep


def piano_roll(bars, path, scale_px=4):
    """Review image: lead (gold), bass (blue), chords as labels; one column per 16th."""
    from PIL import Image, ImageDraw
    allm = [m for b in bars for (_, _, m) in b["lead"] + b["bass"]]
    lo, hi = min(allm) - 1, max(allm) + 1
    W, H = len(bars) * 16 * scale_px, (hi - lo + 1) * scale_px + 14
    im = Image.new("RGB", (W, H), (24, 20, 37))
    d = ImageDraw.Draw(im)
    for bi, b in enumerate(bars):
        x0 = bi * 16 * scale_px
        d.line([(x0, 0), (x0, H)], fill=(58, 68, 102) if bi % 4 else (139, 155, 180))
        d.text((x0 + 2, H - 12), b["chord"], fill=(192, 203, 220))
        for col, key in (((254, 174, 52), "lead"), ((0, 153, 219), "bass")):
            for st, ln, m in b[key]:
                y = (hi - m) * scale_px
                d.rectangle([x0 + st * scale_px, y, x0 + (st + ln) * scale_px - 2, y + scale_px - 1], fill=col)
    im.save(path)
    return path


def render_song(spec, out_dir):
    y, bars, st = render(spec, stems=True)
    rep = Report(f"music:{spec['name']}")
    check_song(spec, y, bars, rep)
    path = write_wav(y, Path(out_dir) / f"{spec['name']}.wav")
    piano_roll(bars, Path(out_dir) / f"{spec['name']}_roll.png")
    layers = {}
    if st:
        n = {len(v) for v in st.values()}
        rep.check(f"{spec['name']}: 分轨等长、同起点（能一起循环）", len(n) == 1, f"{len(st)} 轨")
        for name, v in st.items():
            layers[name] = f"{spec['name']}_{name}"
            write_wav(v, Path(out_dir) / f"{layers[name]}.wav")
            live = float(np.sqrt(np.mean(v ** 2)))
            rep.check(f"{spec['name']}_{name}: 分轨有声音", live > 10 ** (-45 / 20), f"{20 * math.log10(max(live, 1e-9)):.0f} dB")
            jump = abs(float(v[0] - v[-1]))                  # a stem may be silent in one section: judge the click
            rep.check(f"{spec['name']}_{name}: 循环接缝无爆音", jump < 0.1, f"首尾样本差 {jump:.3f}")
        full = sum(st.values())
        rep.check(f"{spec['name']}: 分轨叠满不削波", float(np.abs(full).max()) <= 0.95)
        lv = {s: loudness(sum(st[k] for k in ks)) for s, ks in STATES.items() if all(k in st for k in ks)}
        if len(lv) == 3:
            rep.check(f"{spec['name']}: 层越多越响（平静 < 探索 < 战斗，每级 ≥ 0.8 dB）",
                      lv["explore"] - lv["calm"] >= .8 and lv["combat"] - lv["explore"] >= .8,
                      "、".join(f"{k} {v:.1f} dB" for k, v in lv.items()))
    if spec.get("motif_from"):
        m = spec.get("motif") or {}
        rep.check(f"{spec['name']}: 主题动机取自 {spec['motif_from']}", bool(m) and spec.get("_motif", {}).get("rhythm") == m.get("rhythm"),
                  "找不到来源曲的动机（先渲染来源曲）" if not m else "")
    return {"file": str(path), "seconds": round(len(y) / SR, 1), "bars": len(bars), "report": rep, "layers": layers,
            "states": {s: [layers[k] for k in ks if k in layers] for s, ks in STATES.items()} if layers else {},
            "motif": spec.get("_motif")}


def render_all(specs, out_dir):
    """Render songs, sources of motif_from first; writes music.json (songs, layers, states, motifs) and returns
    (songs, reports)."""
    out_dir = Path(out_dir)
    by = {s["name"]: s for s in specs}
    order, seen = [], set()

    def visit(s):
        if s["name"] in seen:
            return
        seen.add(s["name"])
        src = by.get(s.get("motif_from"))
        if src:
            visit(src)
        order.append(s)
    for s in specs:
        visit(s)
    old = {}
    mf = out_dir / "music.json"
    if mf.exists():
        import json
        old = json.loads(mf.read_text()).get("motifs", {})
    motifs, songs, reps = dict(old), [], []
    for s in order:
        s = dict(s)
        if s.get("motif_from") and s["motif_from"] in motifs:
            s["motif"] = motifs[s["motif_from"]]
        r = render_song(s, out_dir)
        if r["motif"]:
            motifs[s["name"]] = r["motif"]
        songs.append({"name": s["name"], "file": r["file"], "seconds": r["seconds"], "bars": r["bars"],
                      **({"layers": r["layers"], "states": r["states"]} if r["layers"] else {}),
                      **({"motif_from": s["motif_from"]} if s.get("motif_from") else {})})
        reps.append(r["report"])
    write_json(mf, {"songs": songs, "motifs": motifs})
    return songs, reps


@tool("music_render", "Compose and render chiptune music loops from song specs (key, mode, bpm, feel calm|explore|drive, "
      "sections with roman-numeral chords, bass and drum styles, form like A-B-A'; motif_from reuses another song's "
      "theme motif; layers: true also writes synced stems base/melody/drive for adaptive music). Writes seamless WAV loops to "
      "assets/sfx/ (and music.json) with checks (clipping, loop seam, notes in key, range, motif repetition, form, tempo vs mood). "
      "Reads projects/<p>/specs/music/*.json when no spec is given.",
      {"project": PROJ, "spec": {"type": "object", "description": "one song spec; omit to render every specs/music/*.json"}})
def music_render(args):
    import json
    project = args.get("project", "ember_crypt")
    root = WORKSHOP / "projects" / project
    specs = [args["spec"]] if args.get("spec") else [json.loads(p.read_text()) for p in sorted((root / "specs/music").glob("*.json"))]
    out = root / "assets" / "sfx"
    rep = Report(f"music:{project}")
    songs, reps = render_all(specs, out)
    for r in reps:
        for it in r.items:
            rep.check(it["check"], it["ok"], it.get("detail", ""))
    (out / "music_check.txt").write_text(rep.text())
    from .sfx import loudness_check
    lrep, levels = loudness_check(out)
    return {"songs": songs, "check": rep.dict(), "check_text": rep.text() + "\n" + lrep.text(),
            "loudness": {k: round(v, 1) for k, v in levels.items()}}
