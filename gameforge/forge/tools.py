"""Tool registry shared by the CLI and the MCP server. Each tool: name, description, JSON schema, handler(args)->dict.
Handlers take either a recipe file path or an inline recipe object, and return paths + a check report."""
import json
from pathlib import Path

from .core import WORKSHOP

TOOLS = {}


def tool(name, description, props, required=()):
    def deco(fn):
        TOOLS[name] = {"name": name, "description": description, "handler": fn,
                       "inputSchema": {"type": "object", "properties": props, "required": list(required)}}
        return fn
    return deco


def _recipe(args, key="recipe"):
    r = args.get(key)
    if isinstance(r, str):
        p = Path(r).expanduser()
        if not p.is_absolute():
            p = WORKSHOP / p
        return json.loads(p.read_text())
    return r


def _out(args, default):
    o = Path(args.get("out") or default).expanduser()
    return o if o.is_absolute() else WORKSHOP / o


RECIPE = {"description": "recipe JSON object, or path to a .json file (relative paths are from 游戏工坊/)",
          "anyOf": [{"type": "object"}, {"type": "string"}]}
OUT = {"type": "string", "description": "output folder (default under projects/<project>/assets/<name>)"}
PROJ = {"type": "string", "description": "project folder name under 游戏工坊/projects", "default": "ember_crypt"}


def _summary(res, out):
    rep = res.get("report")
    files = sorted(str(p) for p in Path(out).glob("*")) if out and Path(out).exists() else []
    return {"name": res.get("name"), "out": str(out), "files": files,
            "check": rep.dict() if rep else None, "check_text": rep.text() if rep else ""}


@tool("voxel_render", "Build a voxel model from a spec (shape ops, parts, keyframe anims) and render on-palette pixel "
      "sprites (1/4/8 directions) + Godot SpriteFrames + .vox + .gltf. See skill gameforge-voxel for the spec format.",
      {"recipe": RECIPE, "out": OUT, "project": PROJ}, ["recipe"])
def t_voxel(args):
    from . import voxel
    spec = _recipe(args)
    out = _out(args, f"projects/{args.get('project', 'ember_crypt')}/assets/{spec['name']}")
    return _summary(voxel.render(spec, out), out)


@tool("char_render", "Build an animated character from a short recipe (rig humanoid|skeleton|slime|bat, colors, hair, "
      "weapon, anims, dirs) and render 8-direction sprite sheets for Godot.", {"recipe": RECIPE, "out": OUT, "project": PROJ}, ["recipe"])
def t_char(args):
    from . import char
    r = _recipe(args)
    out = _out(args, f"projects/{args.get('project', 'ember_crypt')}/assets/{r['name']}")
    return _summary(char.render(r, out), out)


@tool("vfx_render", "Render a pixel VFX sprite sheet (slash, hit, explosion, smoke, dust, sparkle, flame, orb, ring, heal, "
      "muzzle, lightning). Recipe: {name, effect, size, frames, ramp?, fps?}. A list renders several.",
      {"recipe": {"anyOf": [{"type": "object"}, {"type": "array"}, {"type": "string"}]}, "out": OUT, "project": PROJ}, ["recipe"])
def t_vfx(args):
    from . import vfx
    rs = _recipe(args)
    rs = rs if isinstance(rs, list) else [rs]
    outs = []
    for r in rs:
        out = _out({"out": None}, f"projects/{args.get('project', 'ember_crypt')}/assets/{r['name']}") if not args.get("out") \
            else _out(args, "") / r["name"]
        outs.append(_summary(vfx.render(r, out), out))
    return {"effects": outs}


@tool("ui_render", "Render a pixel UI kit (9-slice panel/dialog, 4-state buttons, bars, slots, cursor, 5x7 font, voxel "
      "icons) + Godot Theme .tres + BMFont, plus a HUD mockup. Recipe: {name, material: stone|wood|parchment|night}.",
      {"recipe": RECIPE, "out": OUT, "project": PROJ}, ["recipe"])
def t_ui(args):
    from . import ui
    r = _recipe(args)
    out = _out(args, f"projects/{args.get('project', 'ember_crypt')}/assets/{r['name']}")
    res = ui.render(r, out)
    return _summary(res, out)


@tool("env_kit", "Render the dungeon environment kit (floors, walls, torch/banner walls, door, pillar, barrel, crate, pot, "
      "bones, brazier) with the shared style.", {"out": OUT, "project": PROJ})
def t_env(args):
    from . import env
    out = _out(args, f"projects/{args.get('project', 'ember_crypt')}/assets/crypt_kit")
    tiles, rep = env.render_kit(out)
    return {"out": str(out), "tiles": sorted(tiles), "check_text": rep.text(), "check": rep.dict()}


@tool("style_show", "Show a style profile (palette, ramps, light, projection) so new recipes use the right colour names.",
      {"style": {"type": "string", "default": "ember"}})
def t_style(args):
    from .core import Style
    return Style.load(args.get("style", "ember")).data


def call(name, args):
    if name not in TOOLS:
        raise KeyError(f"unknown tool {name}; known: {sorted(TOOLS)}")
    return TOOLS[name]["handler"](args or {})


def load_all():
    """Import optional tool modules so they register themselves."""
    import importlib
    for mod in ("godot_tools", "design", "story", "balance", "numbers", "knowledge", "review", "playtest", "scope", "library", "modules", "memory", "blueprints", "level", "sfx", "music", "qa", "lowpoly", "cloud", "toon", "platformer", "project", "concept", "web_tools", "release", "probe", "loc", "launch", "blender", "style_samples", "style_bible", "side_kit", "cards_map"):
        try:
            importlib.import_module(f"forge.{mod}")
        except ModuleNotFoundError as e:
            if e.name != f"forge.{mod}":
                raise
