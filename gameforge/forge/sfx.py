"""Retro sound effects (sfxr-style synthesis) and a small chiptune loop generator — numpy + the wave module only.

SFX recipe: {"name": "hit", "preset": "hit", "seed": 1, ...overrides}  or a full parameter set:
  variants: n, pitch_jitter: semitones (default 1.5) -> also <name>_v1..vn.wav, small pitch/length/seed changes so a
  sound heard many times does not machine-gun; sfx.json lists them and the web Audio.play picks one at random.
  wave: square|saw|sine|triangle|noise, freq (Hz), slide (octaves/s), vib_depth, vib_rate, duty,
  attack, sustain, decay (s), punch, lowpass (0..1), crush (bits), arp ([semitones...], arp_speed s), volume
"""
import json
import math
import wave
from pathlib import Path

import numpy as np

from .core import WORKSHOP, Report, write_json
from .tools import tool, PROJ

SR = 22050

PRESETS = {
    "hit":         {"wave": "noise", "freq": 900, "slide": -3, "attack": 0, "sustain": .03, "decay": .12, "punch": .5, "lowpass": .6},
    "slash":       {"wave": "noise", "freq": 2400, "slide": -4, "attack": .01, "sustain": .02, "decay": .12, "lowpass": .35},
    "roll":        {"wave": "noise", "freq": 600, "slide": 1.5, "attack": .03, "sustain": .06, "decay": .12, "lowpass": .2},
    "pickup":      {"wave": "square", "freq": 880, "duty": .5, "attack": 0, "sustain": .05, "decay": .12, "arp": [0, 7, 12], "arp_speed": .05},
    "coin":        {"wave": "square", "freq": 1046, "duty": .25, "attack": 0, "sustain": .04, "decay": .2, "arp": [0, 5], "arp_speed": .06},
    "chest":       {"wave": "triangle", "freq": 392, "attack": 0, "sustain": .25, "decay": .3, "arp": [0, 4, 7, 12], "arp_speed": .07},
    "death":       {"wave": "square", "freq": 330, "slide": -1.2, "duty": .5, "attack": 0, "sustain": .2, "decay": .5, "vib_depth": .06, "vib_rate": 12},
    "enemy_swing": {"wave": "noise", "freq": 1500, "slide": -2, "attack": .04, "sustain": .02, "decay": .1, "lowpass": .3},
    "enemy_die":   {"wave": "saw", "freq": 220, "slide": -2.5, "attack": 0, "sustain": .05, "decay": .25, "crush": 6},
    "explosion":   {"wave": "noise", "freq": 300, "slide": -1, "attack": 0, "sustain": .1, "decay": .6, "punch": .6, "lowpass": .5},
    "laser":       {"wave": "saw", "freq": 1400, "slide": -5, "attack": 0, "sustain": .05, "decay": .1},
    "jump":        {"wave": "square", "freq": 300, "slide": 2.5, "duty": .25, "attack": 0, "sustain": .06, "decay": .1},
    "powerup":     {"wave": "square", "freq": 440, "slide": 1.5, "duty": .5, "attack": 0, "sustain": .3, "decay": .2, "vib_depth": .04, "vib_rate": 9},
    "ui_click":    {"wave": "square", "freq": 1200, "duty": .5, "attack": 0, "sustain": .01, "decay": .03},
    "ui_confirm":  {"wave": "square", "freq": 660, "duty": .5, "attack": 0, "sustain": .04, "decay": .08, "arp": [0, 12], "arp_speed": .04},
    "hurt":        {"wave": "square", "freq": 260, "slide": -1.5, "duty": .3, "attack": 0, "sustain": .04, "decay": .15, "crush": 5},
    # platformer genre
    "land":        {"wave": "noise", "freq": 420, "slide": -2, "attack": 0, "sustain": .02, "decay": .07, "lowpass": .22},
    "stomp":       {"wave": "square", "freq": 190, "slide": 3.2, "duty": .5, "attack": 0, "sustain": .04, "decay": .12, "punch": .4},
    "checkpoint":  {"wave": "triangle", "freq": 523, "attack": 0, "sustain": .16, "decay": .35, "arp": [0, 4, 7, 12], "arp_speed": .06},
    "fanfare":     {"wave": "square", "freq": 523, "duty": .25, "attack": 0, "sustain": .55, "decay": .5,
                    "arp": [0, 4, 7, 12, 7, 12, 16, 19, 24], "arp_speed": .08, "vib_depth": .02, "vib_rate": 7},
}


def osc(wave_, phase, duty=.5, rng=None, freq=None):
    if wave_ == "square":
        return np.where((phase % 1.0) < duty, 1.0, -1.0)
    if wave_ == "saw":
        return 2 * (phase % 1.0) - 1
    if wave_ == "triangle":
        return 2 * np.abs(2 * (phase % 1.0) - 1) - 1
    if wave_ == "sine":
        return np.sin(2 * np.pi * phase)
    # noise: sample-and-hold random values at the oscillator frequency (classic sfxr noise)
    idx = np.floor(phase * 2).astype(int)
    vals = rng.uniform(-1, 1, idx.max() + 2)
    return vals[idx]


def synth(p, seed=1):
    rng = np.random.default_rng(seed)
    dur = p.get("attack", 0) + p.get("sustain", .1) + p.get("decay", .2)
    n = max(1, int(dur * SR))
    t = np.arange(n) / SR
    f = p.get("freq", 440) * 2 ** (p.get("slide", 0) * t)
    if p.get("vib_depth"):
        f = f * (1 + p["vib_depth"] * np.sin(2 * np.pi * p.get("vib_rate", 8) * t))
    if p.get("arp"):
        step = (t / p.get("arp_speed", .05)).astype(int)
        semis = np.array(p["arp"])[np.minimum(step, len(p["arp"]) - 1)]
        f = f * 2 ** (semis / 12)
    f = np.clip(f, 20, SR / 2.2)
    phase = np.cumsum(f) / SR
    y = osc(p.get("wave", "square"), phase, p.get("duty", .5), rng)
    a, s, d = p.get("attack", 0), p.get("sustain", .1), p.get("decay", .2)
    env = np.where(t < a, t / max(a, 1e-4), np.where(t < a + s, 1.0, np.clip(1 - (t - a - s) / max(d, 1e-4), 0, 1)))
    if p.get("punch"):
        env = env * np.where((t >= a) & (t < a + s), 1 + p["punch"], 1)
    y = y * env
    if p.get("lowpass") is not None:
        k = p["lowpass"]
        out = np.zeros_like(y)
        acc = 0.0
        for i in range(len(y)):
            acc += k * (y[i] - acc)
            out[i] = acc
        y = out
    if p.get("crush"):
        q = 2 ** p["crush"]
        y = np.round(y * q) / q
    y = y - y.mean()
    peak = np.abs(y).max() or 1
    y = y / peak * 0.89 * p.get("volume", 1.0)      # -1 dBFS
    fade = min(len(y), int(.004 * SR))               # click-free ends
    y[:fade] *= np.linspace(0, 1, fade)
    y[-fade:] *= np.linspace(1, 0, fade)
    return y


# ---------------------------------------------------------------- loudness (C4)
# Integrated loudness here = RMS of the 400 ms windows louder than -50 dBFS, in dBFS (a K-weighting-free stand-in for
# LUFS that is good enough to keep a set of chiptune sounds even). Targets by role:
LOUD = {"music": (-19.0, -13.0), "ui": (-20.0, -12.0), "sfx": (-16.0, -8.0)}
TARGET = {"music": -16.0, "ui": -16.0, "sfx": -12.0}       # what renders aim for; peaks never above -1 dBFS
PRESET_LOUD = {"land": -15.0, "roll": -14.0, "enemy_swing": -14.0, "death": -10.0, "fanfare": -10.0, "explosion": -9.0}
UI_NAMES = ("ui_",)


def loudness(y):
    w = max(1, int(.4 * SR))
    if len(y) <= w:
        r = float(np.sqrt(np.mean(np.square(y)))) if len(y) else 0.0
        return 20 * math.log10(max(r, 1e-9))
    hop = w // 4
    rms = np.array([np.sqrt(np.mean(np.square(y[i:i + w]))) for i in range(0, len(y) - w + 1, hop)])
    db = 20 * np.log10(np.maximum(rms, 1e-9))
    keep = db > -50
    return float(20 * math.log10(max(float(np.sqrt(np.mean(np.square(rms[keep])))) if keep.any() else 1e-9, 1e-9)))


def normalize(y, target, ceiling=0.89):
    """Scale to the target loudness, but never past the peak ceiling (-1 dBFS); ends stay click-free."""
    lv = loudness(y)
    g = 10 ** ((target - lv) / 20)
    pk = float(np.abs(y).max()) or 1.0
    return y * min(g, ceiling / pk)


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32767


def role(name):
    return "music" if name.startswith("music") else "ui" if name.startswith(UI_NAMES) else "sfx"


def loudness_check(sfx_dir):
    """Loudness of every WAV in assets/sfx against its role's range; music tracks within 3 dB of each other, variants
    within 2 dB of their base sound; music layer stems are judged together (their sum). Writes loudness_check.txt."""
    d = Path(sfx_dir)
    meta = json.loads((d / "sfx.json").read_text()) if (d / "sfx.json").exists() else {}
    mus = json.loads((d / "music.json").read_text()) if (d / "music.json").exists() else {}
    stems = {s for song in mus.get("songs", []) for s in (song.get("layers") or {}).values()}
    rep = Report(f"loudness:{d.parent.parent.name}")
    levels, out_of = {}, []
    for f in sorted(d.glob("*.wav")):
        if f.stem in stems:
            continue
        y = read_wav(f)
        lv = loudness(y)
        levels[f.stem] = lv
        lo, hi = LOUD[role(f.stem)]
        if not lo <= lv <= hi:
            out_of.append(f"{f.stem} {lv:.1f} dB（{role(f.stem)} 要 {lo:.0f}…{hi:.0f}）")
    for song in mus.get("songs", []):         # a layered song: all stems playing = the loudest state
        ls = song.get("layers") or {}
        if ls and all((d / f"{s}.wav").exists() for s in ls.values()):
            ys = [read_wav(d / f"{s}.wav") for s in ls.values()]
            n = min(len(y) for y in ys)
            full = sum(y[:n] for y in ys)
            levels[song["name"] + "（全部分轨）"] = loudness(full)
            rep.check(f"{song['name']}: 分轨叠满不削波", float(np.abs(full).max()) <= 0.95,
                      f"峰值 {20 * math.log10(max(float(np.abs(full).max()), 1e-9)):.1f} dBFS")
    rep.check("每个声音的响度在它那类的范围内", not out_of, "；".join(out_of[:8]) or f"{len(levels)} 个")
    mlv = {k: v for k, v in levels.items() if k.startswith("music")}
    if len(mlv) > 1:
        spread = max(mlv.values()) - min(mlv.values())
        rep.check("音乐之间响度差 ≤ 3 dB", spread <= 3.0, f"{spread:.1f} dB")
    bad = []
    for base, n in (meta.get("variants") or {}).items():
        if base in levels:
            for k in range(1, n + 1):
                v = levels.get(f"{base}_v{k}")
                if v is None or abs(v - levels[base]) > 2.0:
                    bad.append(f"{base}_v{k} {'缺失' if v is None else f'{v - levels[base]:+.1f} dB'}")
    if meta.get("variants"):
        rep.check("音效变体与原音响度差 ≤ 2 dB", not bad, "；".join(bad) or f"{sum(meta['variants'].values())} 个变体")
    (d / "loudness_check.txt").write_text(rep.text() + "\n" + "\n".join(f"  {k}: {v:.1f} dB" for k, v in sorted(levels.items())) + "\n",
                                          encoding="utf-8")
    return rep, levels


def variants(p, r):
    """Parameter sets for <name>_v1..vn: pitch jitter in semitones, a little length change, another noise seed."""
    n = int(r.get("variants") or 0)
    jit = float(r.get("pitch_jitter", 1.5))
    out = []
    for k in range(1, n + 1):
        q = dict(p)
        semis = jit * (-1 + 2 * (k - 1) / max(1, n - 1)) if n > 1 else jit
        q["freq"] = p.get("freq", 440) * 2 ** (semis / 12)
        for key in ("sustain", "decay"):
            if key in q:
                q[key] = q[key] * (1 + 0.08 * ((k % 3) - 1))
        out.append((f"{r['name']}_v{k}", q, int(r.get("seed", 1)) + 17 * k))
    return out


def write_sfx_meta(out, files, var):
    """sfx.json: every sound in the folder and the variant counts, merged with what an earlier call wrote."""
    f = Path(out) / "sfx.json"
    old = json.loads(f.read_text()) if f.exists() else {}
    sounds = sorted(set(old.get("sounds", [])) | {Path(x).stem for x in files})
    write_json(f, {"sounds": sounds, "variants": {**old.get("variants", {}), **var}})


def render_set(recipes, out, rep):
    """Render a list of sfx recipes (with variants) into out/, writing sfx.json; returns the file paths."""
    files, var = [], {}
    for r in recipes:
        r = r if isinstance(r, dict) else {"name": r, "preset": r}
        p = dict(PRESETS.get(r.get("preset", r["name"]), {}))
        p.update({k: v for k, v in r.items() if k not in ("name", "preset", "seed", "variants", "pitch_jitter", "loudness")})
        tgt = float(r.get("loudness", PRESET_LOUD.get(r.get("preset", r["name"]), TARGET[role(r["name"])])))
        y = normalize(synth(p, r.get("seed", 1)), tgt)
        check_audio(r["name"], y, rep)
        files.append(str(write_wav(y, Path(out) / f"{r['name']}.wav")))
        vs = variants(p, r)
        for nm, q, seed in vs:
            yv = normalize(synth(q, seed), tgt)
            check_audio(nm, yv, rep)
            files.append(str(write_wav(yv, Path(out) / f"{nm}.wav")))
        if vs:
            var[r["name"]] = len(vs)
            rep.check(f"{r['name']}: {len(vs)} 个变体互不相同", len({round(q['freq'], 2) for _, q, _ in vs}) == len(vs))
    return files, var


def build_audio(root, done=None):
    """Every sound of a project from its specs: specs/sfx.json (or all presets), specs/music/*.json, then the loudness
    check. Returns the reports. done(kind, name, report, folder) is called per sound / song."""
    from . import music
    root = Path(root)
    A, specs = root / "assets", root / "specs"
    sp = specs / "sfx.json"
    names = json.loads(sp.read_text()) if sp.exists() else list(PRESETS)
    rep = Report(f"sfx:{root.name}")
    (A / "sfx").mkdir(parents=True, exist_ok=True)
    files, var = render_set(names, A / "sfx", rep)
    write_sfx_meta(A / "sfx", files, var)
    for n in names:
        done and done("sound", n["name"] if isinstance(n, dict) else n, None, A / "sfx")
    (A / "sfx" / "sfx_check.txt").write_text(rep.text())
    reps = [rep]
    mspecs = [json.loads(f.read_text()) for f in sorted((specs / "music").glob("*.json"))]
    if mspecs:
        _, mreps = music.render_all(mspecs, A / "sfx")
        for r in mreps:
            done and done("music", r.title.split(":", 1)[1], r, A / "sfx")
        (A / "sfx" / "music_check.txt").write_text("\n".join(r.text() for r in mreps))
        reps += mreps
    reps.append(loudness_check(A / "sfx")[0])
    return reps


def write_wav(y, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (np.clip(y, -1, 1) * 32767).astype("<i2").tobytes()
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data)
    return path


def check_audio(name, y, rep, max_len=2.0):
    peak = float(np.abs(y).max())
    rep.check(f"{name}: 不削波（峰值 ≤ -0.5 dBFS）", peak <= 0.95, f"{20 * math.log10(max(peak, 1e-9)):.1f} dBFS")
    rep.check(f"{name}: 无直流偏移", abs(float(y.mean())) < 0.01, f"{y.mean():.4f}")
    rep.check(f"{name}: 时长合理", 0.02 < len(y) / SR <= max_len, f"{len(y) / SR:.2f}s")
    rep.check(f"{name}: 首尾无爆音", abs(y[0]) < 0.01 and abs(y[-1]) < 0.01)


# ---------------------------------------------------------------- music
NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def midi(n):
    return 440 * 2 ** ((n - 69) / 12)


def music_loop(bpm=96, bars=8, key="A", minor=True, seed=3, prog=None):
    """Chiptune loop: square arpeggio lead, triangle bass, noise hats/kick. Returns float array."""
    rng = np.random.default_rng(seed)
    root = 57 + NOTE[key] - 9    # A3 = 57
    prog = prog or ([0, 8, 3, 10] if minor else [0, 7, 9, 5])   # i-VI-III-VII  /  I-V-vi-IV (semitones from root)
    beat = 60 / bpm
    total = int(bars * 4 * beat * SR)
    y = np.zeros(total)
    step = beat / 4
    scale = [0, 2, 3, 5, 7, 8, 10] if minor else [0, 2, 4, 5, 7, 9, 11]
    for bar in range(bars):
        ch = prog[bar % len(prog)]
        third = 3 if (minor and ch in (0, 5, 7)) or (not minor and ch in (2, 4, 9)) else 4
        chord = [ch, ch + third, ch + 7]
        for s in range(16):
            t0 = int(((bar * 16) + s) * step * SR)
            ln = int(step * SR)
            tt = np.arange(ln) / SR
            # arpeggio lead (square 25%)
            note = root + 12 + chord[(s + (bar % 2)) % 3] + (12 if s % 8 in (6, 7) else 0)
            ph = np.cumsum(np.full(ln, midi(note))) / SR
            env = np.clip(1 - tt / (step * 0.9), 0, 1) ** 1.5
            y[t0:t0 + ln] += 0.16 * osc("square", ph, .25) * env
            # bass (triangle) on beats
            if s % 4 == 0:
                bl = int(beat * SR * 0.9)
                tb = np.arange(bl) / SR
                bn = root - 12 + ch + (7 if s == 8 else 0)
                y[t0:t0 + bl] += 0.32 * osc("triangle", np.cumsum(np.full(bl, midi(bn))) / SR) * np.clip(1 - tb / (beat * .95), 0, 1)
            # drums: kick on 0, 8; hat on odd 8ths
            if s in (0, 8, 10):
                kl = int(.12 * SR)
                tk = np.arange(kl) / SR
                y[t0:t0 + kl] += 0.5 * np.sin(2 * np.pi * np.cumsum(120 * 2 ** (-tk * 25)) / SR) * np.exp(-tk * 30)
            if s % 2 == 1:
                hl = int(.03 * SR)
                y[t0:t0 + hl] += 0.06 * rng.uniform(-1, 1, hl) * np.exp(-np.arange(hl) / SR * 150)
            # melody: sparse scale notes on top
            if s in (0, 6, 10) and rng.random() < .8:
                mn = root + 24 + scale[int(rng.integers(0, 7))]
                ml = int(step * SR * (2 if s != 10 else 4))
                tm = np.arange(ml) / SR
                pm = np.cumsum(np.full(ml, midi(mn)) * (1 + .01 * np.sin(2 * np.pi * 6 * tm))) / SR
                end = min(total, t0 + ml)
                y[t0:end] += (0.12 * osc("square", pm, .5) * np.clip(1 - tm / (ml / SR), 0, 1) ** .7)[:end - t0]
    y = y - y.mean()
    y = y / (np.abs(y).max() or 1) * 0.85
    f = int(.005 * SR)
    y[:f] *= np.linspace(0, 1, f)
    y[-f:] *= np.linspace(1, 0, f)
    return y


@tool("sfx_render", "Synthesize retro sound effects to WAV (presets: hit, slash, roll, pickup, coin, chest, death, "
      "enemy_swing, enemy_die, explosion, laser, jump, powerup, ui_click, ui_confirm, hurt, land, stomp, checkpoint, fanfare; "
      "or custom params; variants: n adds <name>_v1..vn with pitch jitter, played at random by the web Audio.play). "
      "Ends with the loudness check (assets/sfx/loudness_check.txt, read by QA). "
      "recipe: list of {name, preset?, ...params}. Also writes a chiptune loop when music={bpm,bars,key,minor}.",
      {"recipe": {"anyOf": [{"type": "array"}, {"type": "string"}]}, "music": {"type": "object"}, "project": PROJ})
def sfx_render(args):
    from .tools import _recipe
    project = args.get("project", "ember_crypt")
    out = WORKSHOP / "projects" / project / "assets" / "sfx"
    sp = WORKSHOP / "projects" / project / "specs" / "sfx.json"
    rs = _recipe(args) if args.get("recipe") else json.loads(sp.read_text()) if sp.exists() else \
        [{"name": k, "preset": k} for k in PRESETS]
    rep = Report(f"sfx:{project}")
    files, var = render_set(rs, out, rep)
    if args.get("music"):
        m = args["music"]
        y = normalize(music_loop(m.get("bpm", 96), m.get("bars", 8), m.get("key", "A"), m.get("minor", True), m.get("seed", 3)), TARGET["music"])
        check_audio("music", y, rep, max_len=60)
        rep.check("music: 循环点无爆音（首尾样本接近）", abs(y[0] - y[-1]) < 0.2)
        files.append(str(write_wav(y, out / f"{m.get('name', 'music_crypt')}.wav")))
    write_sfx_meta(out, files, var)
    (out / "sfx_check.txt").write_text(rep.text())
    lrep, levels = loudness_check(out)
    return {"files": files, "variants": var, "check": rep.dict(), "check_text": rep.text() + "\n" + lrep.text(),
            "loudness": {k: round(v, 1) for k, v in levels.items()}}
