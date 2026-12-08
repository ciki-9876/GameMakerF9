"""Cloud generation interfaces (frame only, pending discussion with the user).

Styles and asset kinds that this Mac cannot make locally (realistic / anime 2D art, AI 3D meshes, AI music, voice)
go through one interface:

    cloud_generate kind=<image2d|mesh3d|music|voice> style=<realistic|anime|...> prompt=... name=...

Today no provider is configured, so the call validates the request, writes a job file
(projects/<p>/cloud_jobs/<name>.json) with the exact provider-neutral spec, and returns status "pending_provider".
When a provider is chosen, an adapter only has to implement `submit(job) -> result files` and return paths in the
same shape; everything downstream (checks, Godot import, QA) already reads that shape.

Candidate providers are listed for discussion only; nothing here calls the network or reads keys from files.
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
                "checks": ["size matches", "alpha edge clean when transparent", "style consistency vs reference"]},
    "mesh3d": {"out": ["glb"], "fields": ["tri_budget", "textured", "rigged"],
               "checks": ["tris ≤ budget", "y-up, base at origin", "imports into Godot with 0 errors"]},
    "music": {"out": ["ogg", "wav"], "fields": ["seconds", "loop", "bpm", "mood"],
              "checks": ["length", "seamless loop", "peak ≤ -1 dBFS"]},
    "voice": {"out": ["wav"], "fields": ["speaker", "lines"], "checks": ["one file per line", "no clipping"]},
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
    kind, name = args.get("kind"), args.get("name", "")
    style = args.get("style", "")
    rep = Report(f"cloud:{name}")
    rep.check("资产种类已知", kind in KINDS, str(kind))
    rep.check("名字只含字母数字下划线", bool(re.fullmatch(r"[a-z0-9_]+", name)), name)
    rep.check("有描述", len(args.get("prompt", "")) >= 8, f"{len(args.get('prompt', ''))} 字")
    st = STYLES.get(style, {})
    if st.get("local"):
        rep.check("该风格本地就能做", False, f"请用 {st['local']}")
    params = args.get("params") or {}
    unknown = [k for k in params if kind in KINDS and k not in KINDS[kind]["fields"]]
    rep.check("参数都认识", not unknown, ", ".join(unknown))
    job = {"name": name, "kind": kind, "style": style, "prompt": args.get("prompt"),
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
            "configured_providers": configured, "check": rep.dict(), "check_text": rep.text(),
            "note": "未接入任何云服务：已写好任务单，等确定服务商后由适配器执行。"}
