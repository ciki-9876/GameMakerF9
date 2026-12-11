"""Shared helpers for gameforge Blender recipes (run inside Blender's Python: `bpy` module or `blender -b -P`).

A recipe is a script in blender/recipes/ with
  PARAMS  dict of defaults            (the recipe's parameters; params.json overrides them)
  SCHEMA  dict name → {type, label, …} (type: color | float | int | bool | enum | text; min/max/options) for forms
  build(p) → list of objects to export (wheels etc. stay separate objects, see NAMING below)
and ends with `run(PARAMS, SCHEMA, build)`.

Command line (forge/blender.py builds it):
  python recipe.py --params p.json --out model.glb [--preview prefix] [--cycles]
  blender -b --factory-startup -P recipe.py -- --params p.json --out model.glb

Conventions (docs/3D_ROLLOUT_PLAN.md §3):
  Blender Z up, the model's front faces -Y  → after glTF export: three.js Y up, front +Z. Units are metres.
  NAMING: wheels are separate objects named wheel_* with their origin at the wheel centre (wheel_FL/FR front);
  materials have stable names (paint, glass, trim…) so model_override can recolour them without re-running.
  Vertex colour attribute 'Col' carries weathering (dirt, mud) and is exported as COLOR_0.
"""
import json
import math
import sys

import bpy  # noqa: I001 - bpy first: it makes bmesh and mathutils importable
import bmesh
from mathutils import Vector

COLL = None


def srgb(h):
    """'#rrggbb' → linear RGB tuple."""
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def reset(name="model"):
    global COLL
    bpy.ops.wm.read_factory_settings(use_empty=True)
    COLL = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(COLL)
    return COLL


def mat(name, color, rough=0.5, metal=0.0, coat=0.0, emit=None, emit_s=0.0):
    """Principled material; color is '#rrggbb' or a linear tuple."""
    if isinstance(color, str):
        color = srgb(color)
    if isinstance(emit, str):
        emit = srgb(emit)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.15
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_s
    return m


def link(o):
    COLL.objects.link(o)
    return o


def mesh_obj(name, bm, m=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = link(bpy.data.objects.new(name, me))
    if m:
        o.data.materials.append(m)
    return o


def select_only(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def apply_mods(o):
    select_only(o)
    for md in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=md.name)


def bevel(o, w=0.05, seg=3, angle=40):
    md = o.modifiers.new("bevel", "BEVEL")
    md.width, md.segments, md.limit_method, md.angle_limit = w, seg, "ANGLE", math.radians(angle)
    apply_mods(o)
    return o


def smooth(o, angle=35):
    select_only(o)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))


def box(name, size, loc, m, bev=0.0, seg=2, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    o = mesh_obj(name, bm, m)
    o.location, o.rotation_euler = loc, rot
    if bev:
        bevel(o, bev, seg)
    smooth(o)
    return o


def cyl(name, r, depth, loc, m, axis="X", verts=24, bev=0.0, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    o = mesh_obj(name, bm, m)
    o.location = loc
    if axis == "X":
        o.rotation_euler = (0, math.pi / 2, 0)
    elif axis == "Y":
        o.rotation_euler = (math.pi / 2, 0, 0)
    if bev:
        bevel(o, bev, 2)
    smooth(o)
    return o


def sphere(name, r, loc, m, segs=16, rings=10, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
    o = mesh_obj(name, bm, m)
    o.location, o.scale = loc, scale
    smooth(o, 60)
    return o


def tube(name, pts, r, m, res=1):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", r, res, True
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
    o = link(bpy.data.objects.new(name, cu))
    o.data.materials.append(m)
    select_only(o)
    bpy.ops.object.convert(target="MESH")
    smooth(o)
    return o


def profile_extrude(name, pts, width, m, x0=None):
    """Side profile pts = [(f, z)] (f = along the length, forward positive → Blender y = -f), extruded along X."""
    bm = bmesh.new()
    x0 = -width / 2 if x0 is None else x0
    face = bm.faces.new([bm.verts.new((x0, -f, z)) for f, z in pts])
    bmesh.ops.recalc_face_normals(bm, faces=[face])
    r = bmesh.ops.extrude_face_region(bm, geom=[face])
    bmesh.ops.translate(bm, verts=[e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)], vec=(width, 0, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return mesh_obj(name, bm, m)


def boolean(o, cutter, op="DIFFERENCE"):
    md = o.modifiers.new("bool", "BOOLEAN")
    md.operation, md.object, md.solver = op, cutter, "EXACT"
    apply_mods(o)
    bpy.data.objects.remove(cutter, do_unlink=True)


def lathe(name, prof, m, segs=32):
    """prof = [(r, x)] revolved around the X axis (wheels, rims, tanks)."""
    bm = bmesh.new()
    rings = [[bm.verts.new((x, r * math.cos(k / segs * 2 * math.pi), r * math.sin(k / segs * 2 * math.pi))) for r, x in prof] for k in range(segs)]
    for k in range(segs):
        A, B = rings[k], rings[(k + 1) % segs]
        for i in range(len(prof) - 1):
            bm.faces.new((A[i], A[i + 1], B[i + 1], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = mesh_obj(name, bm, m)
    smooth(o, 40)
    return o


def join(objs, name):
    select_only(objs[0])
    for o in objs[1:]:
        o.select_set(True)
    bpy.ops.object.join()
    objs[0].name = name
    return objs[0]


def join_body(name="body", keep=("wheel_",)):
    """Join every mesh except the ones whose name starts with a `keep` prefix (they stay separate, e.g. wheels)."""
    objs = [o for o in COLL.objects if o.type == "MESH" and not o.name.startswith(keep)]
    for o in objs:
        select_only(o)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    body = join(objs, name)
    bpy.ops.object.select_all(action="DESELECT")
    return body


def weather(o, strength=1.0, mud_height=1.25, tint=(1.0, 0.94, 0.86)):
    """Vertex colour 'Col': dirt rising from the ground and rain streaks; strength 0 = clean."""
    me = o.data
    attr = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            n = 0.5 + 0.5 * math.sin(v.x * 7.1 + math.sin(v.y * 3.3) * 2) * math.sin(v.y * 5.7 + v.z * 4.1)
            mud = max(0.0, min(1.0, (mud_height - v.z) / 0.8)) * (0.55 + 0.45 * n)
            streak = 0.12 * max(0.0, math.sin(v.y * 23.0)) * max(0.0, min(1.0, (mud_height * 2 - v.z) / 1.2))
            k = 1 - strength * (0.45 * mud + streak)
            attr.data[li].color = (k * tint[0], k * tint[1], k * tint[2], 1)
    me.color_attributes.active_color = attr


def export_glb(path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in COLL.objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True,
                              export_vertex_color="ACTIVE")


def render_previews(prefix, target_z=1.0, dist=None, samples=32):
    """Cycles CPU turnaround: 4 views, prefix_0..3.png (slow; the browser preview in model_preview is the default)."""
    scene = bpy.context.scene
    objs = [o for o in COLL.objects if o.type == "MESH"]
    lo = Vector((min((o.matrix_world @ Vector(c)).x for o in objs for c in o.bound_box), min((o.matrix_world @ Vector(c)).y for o in objs for c in o.bound_box), 0))
    hi = Vector((max((o.matrix_world @ Vector(c)).x for o in objs for c in o.bound_box), max((o.matrix_world @ Vector(c)).y for o in objs for c in o.bound_box),
                 max((o.matrix_world @ Vector(c)).z for o in objs for c in o.bound_box)))
    size = max(hi - lo)
    dist = dist or size * 1.7 + 2
    scene.render.engine = "CYCLES"
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "CPU", samples, True
    scene.render.resolution_x, scene.render.resolution_y = 900, 560
    world = bpy.data.worlds.new("w")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.75, 0.68, 0.55, 1), 0.6
    sun = link(bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")))
    sun.data.energy, sun.rotation_euler = 4.0, (math.radians(50), 0, math.radians(35))
    cam = link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam")))
    scene.camera, cam.data.lens = cam, 50
    scene.view_settings.view_transform = "AgX"
    out = []
    for i, (az, el) in enumerate([(35, 14), (145, 16), (-70, 30), (200, 8)]):
        a, e = math.radians(az), math.radians(el)
        cam.location = (dist * math.cos(e) * math.sin(a), -dist * math.cos(e) * math.cos(a), target_z + dist * math.sin(e))
        cam.rotation_euler = (Vector((0, 0, target_z)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = f"{prefix}_{i}.png"
        bpy.ops.render.render(write_still=True)
        out.append(scene.render.filepath)
    return out


def _args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    opt = {"params": None, "out": "model.glb", "preview": None, "cycles": False}
    i = 0
    while i < len(a):
        k = a[i].lstrip("-")
        if k == "cycles":
            opt["cycles"] = True
        elif k in opt:
            i += 1
            opt[k] = a[i]
        i += 1
    return opt


def run(PARAMS, SCHEMA, build, name="model"):
    """Entry point for a recipe: merge params, build, export, report JSON on the last stdout line."""
    opt = _args()
    p = dict(PARAMS)
    if opt["params"]:
        with open(opt["params"]) as f:
            p.update(json.load(f))
    unknown = sorted(set(p) - set(PARAMS))
    reset(name)
    build(p)
    export_glb(opt["out"])
    rep = {"out": opt["out"], "params": p, "unknown_params": unknown,
           "objects": sorted(o.name for o in COLL.objects if o.type == "MESH"),
           "polys": sum(len(o.data.polygons) for o in COLL.objects if o.type == "MESH")}
    if opt["cycles"] and opt["preview"]:
        rep["previews"] = render_previews(opt["preview"])
    print("GFREPORT " + json.dumps(rep))
