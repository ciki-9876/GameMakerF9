"""Cloud generation interfaces (frame only, pending discussion with the user).

Styles and asset kinds that this Mac cannot make locally (realistic / anime 2D art, AI 3D meshes, AI music, voice)
go through one interface:

    cloud_generate kind=<image2d|mesh3d|music|voice> style=<realistic|anime|...> prompt=... name=...

Today no provider is configured, so the call validates the request, writes a job file
(projects/<p>/cloud_jobs/<name>.json) with the exact provider-neutral spec, and returns status "pending_provider".
When a provider is chosen, an adapter only has to implement `submit(job) -> result files` and return paths in the
same shape; everything downstream (checks, Godot import, QA) already reads that shape.

Candidate providers are listed for discussion only; nothing here calls the network or reads keys from files.

Until a provider is wired, a job can be finished by hand: generate the file anywhere (a website, another tool), drop
it into projects/<p>/cloud_jobs/<name>/ and run cloud_import, which checks it against the job's acceptance list and
copies it into assets/ where the build picks it up. An adapter later only automates the "drop the file" step.
"""
import json
import os
import re
import time
from pathlib import Path

from .core import WORKSHOP, Report, write_json
from .tools import tool, PROJ

KINDS = {
    "image2d": {"out": ["png"], "fields": ["width", "height", "transparent", "count"],
                "checks": ["尺寸对", "要透明时边缘干净", "和参考图风格一致"]},
    "mesh3d": {"out": ["glb"], "fields": ["tri_budget", "textured", "rigged"],
               "checks": ["面数不超预算", "Y 轴朝上、底部在原点", "导入 Godot 零报错"]},
    "music": {"out": ["ogg", "wav"], "fields": ["seconds", "loop", "bpm", "mood"],
              "checks": ["时长对", "首尾无缝循环", "峰值不超过 -1 dBFS"]},
    "voice": {"out": ["wav"], "fields": ["speaker", "lines"], "checks": ["每句台词一个文件", "不削波"]},
}

STYLES = {
    "realistic": {"benchmark": "The Last of Us Part II / Red Dead Redemption 2 (key art, props)",
                  "prompt_suffix": "photorealistic, physically based materials, soft global illumination",
                  "negative": "cartoon, cel shading, pixel art"},
    "anime": {"benchmark": "Genshin Impact / Honkai: Star Rail",
              "prompt_suffix": "anime game art, clean line art, cel shading, vibrant colours",
              "negative": "photorealistic, 3d render, blurry"},
    "lowpoly": {"benchmark": "A Short Hike", "local": "lowpoly_render"},
    "pixel": {"benchmark": "Enter the Gungeon / Celeste", "local": "char_render / voxel_render / vfx_render / ui_render"},
}

class Adapter:
    """What a provider adapter implements once its key is approved: submit(job) → provider job id, fetch(id, dest)
    → result files written into dest (the same folder cloud_import reads). Nothing here touches the network."""
    name, env, kinds, docs, site = "", "", (), "", ""

    def configured(self):
        return bool(os.environ.get(self.env))

    def submit(self, job):
        raise NotImplementedError(f"{self.name}：接口已留好，需要 {self.env} 和用户同意后按官方文档实现")

    def fetch(self, provider_id, dest):
        raise NotImplementedError(f"{self.name}：同上")


def _adapter(name, env, kinds, docs, site):
    return type(name.replace(" ", ""), (Adapter,), {"name": name, "env": env, "kinds": kinds, "docs": docs, "site": site})()


ADAPTERS = [
    _adapter("Scenario", "SCENARIO_API_KEY", ("image2d",), "https://docs.scenario.com", "https://www.scenario.com"),
    _adapter("Leonardo", "LEONARDO_API_KEY", ("image2d",), "https://docs.leonardo.ai", "https://leonardo.ai"),
    _adapter("OpenAI Images", "OPENAI_API_KEY", ("image2d",), "https://platform.openai.com/docs/guides/images", "https://platform.openai.com"),
    _adapter("Meshy", "MESHY_API_KEY", ("mesh3d",), "https://docs.meshy.ai", "https://www.meshy.ai"),
    _adapter("Tripo", "TRIPO_API_KEY", ("mesh3d",), "https://platform.tripo3d.ai/docs", "https://www.tripo3d.ai"),
    _adapter("ElevenLabs Music", "ELEVENLABS_API_KEY", ("music",), "https://elevenlabs.io/docs", "https://elevenlabs.io/music"),
    _adapter("Suno", "SUNO_API_KEY", ("music",), "https://suno.com", "https://suno.com"),
    _adapter("ElevenLabs", "ELEVENLABS_API_KEY", ("voice",), "https://elevenlabs.io/docs", "https://elevenlabs.io"),
]

PROVIDERS = {   # for discussion; env var names are where a key WOULD be read from once approved
    "image2d": [("Scenario", "SCENARIO_API_KEY"), ("Leonardo", "LEONARDO_API_KEY"), ("OpenAI Images", "OPENAI_API_KEY")],
    "mesh3d": [("Meshy", "MESHY_API_KEY"), ("Tripo", "TRIPO_API_KEY")],
    "music": [("ElevenLabs Music", "ELEVENLABS_API_KEY"), ("Suno", "SUNO_API_KEY")],
    "voice": [("ElevenLabs", "ELEVENLABS_API_KEY")],
}


@tool("cloud_providers", "List the cloud generation interfaces (2D realistic/anime art, AI 3D meshes, AI music, voice): "
      "job spec fields, acceptance checks, benchmark per style, candidate providers and whether any is configured. "
      "Frame only: providers are pending discussion with the user.", {})
def cloud_providers(args):
    out = {}
    for k, spec in KINDS.items():
        out[k] = {**spec, "providers": [{"name": n, "configured": bool(os.environ.get(env))} for n, env in PROVIDERS[k]]}
    return {"kinds": out, "styles": STYLES,
            "status": "frame only: no provider wired yet; cloud_generate writes job files for later"}


@tool("cloud_generate", "Request an asset from a cloud generator (kind image2d|mesh3d|music|voice, style realistic|anime|...). "
      "Validates the request and writes a provider-neutral job file to projects/<p>/cloud_jobs/; returns "
      "status pending_provider until a provider adapter is approved and configured.",
      {"project": PROJ, "kind": {"type": "string", "enum": list(KINDS)}, "style": {"type": "string"},
       "prompt": {"type": "string"}, "name": {"type": "string"}, "params": {"type": "object"}},
      ["kind", "prompt", "name"])
def cloud_generate(args):
    project = args.get("project", "ember_crypt")
    kind, name = args.get("kind"), str(args.get("name", "")).strip()
    title = name
    if not re.fullmatch(r"[a-z0-9_]+", name):        # a Chinese or free-form name becomes the title; the file name is derived
        ascii_part = re.sub(r"[^a-z0-9_]+", "_", name.lower()).strip("_")
        name = ascii_part if len(ascii_part) >= 3 else f"{kind or 'asset'}_{time.strftime('%m%d%H%M%S')}"
    style = args.get("style", "")
    rep = Report(f"cloud:{name}")
    rep.check("资产种类已知", kind in KINDS, str(kind))
    rep.check("文件名只含字母数字下划线", bool(re.fullmatch(r"[a-z0-9_]+", name)), name)
    rep.check("有描述", len(args.get("prompt", "")) >= 8, f"{len(args.get('prompt', ''))} 字")
    st = STYLES.get(style, {})
    if st.get("local"):
        rep.check("该风格本地就能做", False, f"请用 {st['local']}")
    params = args.get("params") or {}
    unknown = [k for k in params if kind in KINDS and k not in KINDS[kind]["fields"]]
    rep.check("参数都认识", not unknown, ", ".join(unknown))
    job = {"name": name, "title": title, "kind": kind, "style": style, "prompt": args.get("prompt"),
           "prompt_full": (args.get("prompt", "") + (", " + st["prompt_suffix"] if st.get("prompt_suffix") else "")),
           "negative": st.get("negative", ""), "params": params, "benchmark": st.get("benchmark", ""),
           "acceptance": KINDS.get(kind, {}).get("checks", []), "created": time.strftime("%Y-%m-%d %H:%M"),
           "status": "pending_provider", "result_files": []}
    path = None
    if rep.passed:
        path = WORKSHOP / "projects" / project / "cloud_jobs" / f"{name}.json"
        write_json(path, job)
    configured = [n for n, env in PROVIDERS.get(kind, []) if os.environ.get(env)]
    return {"status": "pending_provider" if rep.passed else "invalid", "job": str(path) if path else None,
            "configured_providers": configured, "check": rep.dict(), "check_text": rep.text(), "name": name, "title": title,
            "errors": [f"{i['check']}：{i.get('detail', '')}" for i in rep.dict()["items"] if not i["ok"]],
            "note": ("已写好任务单。" + ("" if configured else "现在没有配置任何一家服务商的密钥，所以不会自动生成："
                     f"配好 {' / '.join(sorted({e for _, e in PROVIDERS.get(kind, [])}))} 之一并接入适配器后才会执行；"
                     "也可以把别处生成的文件放进任务文件夹再导入。")) if rep.passed else "任务单没写成，原因见 errors。"}


def _jobs_dir(project):
    return WORKSHOP / "projects" / project / "cloud_jobs"


@tool("cloud_jobs", "List a project's cloud job files (cloud_jobs/<name>.json): kind, style, prompt, status, and the result "
      "files waiting in cloud_jobs/<name>/ to be imported with cloud_import.", {"project": PROJ})
def cloud_jobs(args):
    d = _jobs_dir(args.get("project", "ember_crypt"))
    out = []
    for f in sorted(d.glob("*.json")) if d.exists() else []:
        try:
            j = json.loads(f.read_text())
        except Exception:
            continue
        drop = d / f.stem
        j["waiting"] = sorted(x.name for x in drop.iterdir() if x.is_file()) if drop.is_dir() else []
        j["drop_folder"] = str(drop)
        out.append(j)
    return {"jobs": out, "adapters": [{"name": a.name, "env": a.env, "kinds": list(a.kinds), "configured": a.configured(),
                                       "docs": a.docs, "site": a.site} for a in ADAPTERS]}


def _check_png(f, job, rep):
    from PIL import Image
    im = Image.open(f)
    w, h = im.size
    pw, ph = job["params"].get("width"), job["params"].get("height")
    rep.check(f"{f.name} 尺寸", (not pw or w == pw) and (not ph or h == ph), f"{w}×{h}" + (f"，要 {pw}×{ph}" if pw else ""))
    if job["params"].get("transparent"):
        rep.check(f"{f.name} 有透明通道", im.mode in ("RGBA", "LA") or "transparency" in im.info, im.mode)


def _check_glb(f, job, rep):
    import struct
    b = f.read_bytes()
    ok = b[:4] == b"glTF"
    rep.check(f"{f.name} 是 glb", ok, "")
    if not ok:
        return
    n = struct.unpack_from("<I", b, 12)[0]
    gl = json.loads(b[20:20 + n])
    tris = 0
    for m in gl.get("meshes", []):
        for pr in m.get("primitives", []):
            acc = gl["accessors"][pr["indices"]] if "indices" in pr else gl["accessors"][pr["attributes"]["POSITION"]]
            tris += acc["count"] // 3
    budget = job["params"].get("tri_budget")
    rep.check(f"{f.name} 面数", not budget or tris <= budget, f"{tris} 个三角形" + (f"，上限 {budget}" if budget else ""))


def _check_wav(f, job, rep):
    import wave
    import numpy as np
    with wave.open(str(f)) as w:
        sec = w.getnframes() / w.getframerate()
        raw = w.readframes(w.getnframes())
        width = w.getsampwidth()
    want = job["params"].get("seconds")
    rep.check(f"{f.name} 时长", not want or abs(sec - want) <= max(2, want * 0.1), f"{sec:.1f} 秒" + (f"，要 {want}" if want else ""))
    if width == 2 and raw:
        peak = float(np.abs(np.frombuffer(raw, "<i2")).max()) / 32768
        rep.check(f"{f.name} 不削波", peak < 0.999, f"峰值 {peak:.2f}")


@tool("cloud_import", "Finish a cloud job by hand: check the files dropped into projects/<p>/cloud_jobs/<name>/ against the "
      "job's acceptance list (png size/alpha, glb triangle budget, wav length/clipping) and copy them into the project's "
      "assets (assets/<name>/ for art and meshes, assets/sfx/ for music and voice). Marks the job done.",
      {"project": PROJ, "name": {"type": "string"}}, ["name"])
def cloud_import(args):
    import shutil
    project, name = args.get("project", "ember_crypt"), args["name"]
    d = _jobs_dir(project)
    jf = d / f"{name}.json"
    rep = Report(f"cloud_import:{name}")
    if not rep.check("任务单存在", re.fullmatch(r"[a-z0-9_]+", name or "") and jf.exists(), str(jf)):
        return {"check": rep.dict(), "check_text": rep.text(), "imported": []}
    job = json.loads(jf.read_text())
    drop = d / name
    exts = KINDS[job["kind"]]["out"]
    files = sorted(f for f in drop.glob("*") if f.suffix.lstrip(".").lower() in exts) if drop.is_dir() else []
    if not rep.check("有结果文件", bool(files), f"把 {'/'.join(exts)} 文件放进 {drop}"):
        return {"check": rep.dict(), "check_text": rep.text(), "imported": [], "drop_folder": str(drop)}
    for f in files:
        try:
            {"png": _check_png, "glb": _check_glb, "wav": _check_wav}.get(f.suffix.lstrip(".").lower(), lambda *a: None)(f, job, rep)
        except Exception as e:
            rep.check(f"{f.name} 能读", False, str(e))
    imported = []
    if rep.passed:
        dest = WORKSHOP / "projects" / project / "assets" / ("sfx" if job["kind"] in ("music", "voice") else name)
        dest.mkdir(parents=True, exist_ok=True)
        for i, f in enumerate(files):
            stem = name if len(files) == 1 else f"{name}_{i + 1}"
            t = dest / f"{stem}{f.suffix.lower()}"
            shutil.copy2(f, t)
            imported.append(str(t))
        job["status"], job["result_files"] = "done", imported
        job["imported"] = time.strftime("%Y-%m-%d %H:%M")
        write_json(jf, job)
    return {"check": rep.dict(), "check_text": rep.text(), "imported": imported, "status": job["status"]}
