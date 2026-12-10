# 用 Blender（bpy 模块）脚本建一辆 Class C 房车，导出 GLB 并渲染预览。
# 坐标：Blender Z 向上，车头朝 -Y（导出 glTF 后 = three.js 的 +Z 朝前），X 为车宽。
# 用法：python build_rv.py <out.glb> [预览图前缀]
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix
OUT = sys.argv[1] if len(sys.argv) > 1 else 'rv.glb'
PREV = sys.argv[2] if len(sys.argv) > 2 else None

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------------- 材质 ----------------
def mat(name, color, rough=0.5, metal=0.0, coat=0.0, emit=None, emit_s=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.15
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = emit_s
    if alpha < 1: b.inputs['Alpha'].default_value = alpha; m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
    return m
def srgb(h):  # '#rrggbb' → 线性
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return tuple(x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4 for x in c)
M = {
  'paint': mat('paint_cream', srgb('#d6cbb0'), 0.38, 0, 0.5),
  'paint2': mat('paint_lower', srgb('#c4b896'), 0.45, 0, 0.3),
  'brown': mat('stripe_brown', srgb('#6e4026'), 0.4, 0, 0.5),
  'orange': mat('stripe_orange', srgb('#cf7a2e'), 0.4, 0, 0.5),
  'trim': mat('trim_black', srgb('#1c1d1f'), 0.65),
  'rubber': mat('rubber', srgb('#151516'), 0.92),
  'chrome': mat('chrome', srgb('#d8dadc'), 0.12, 1.0),
  'alu': mat('aluminium', srgb('#a8aaa8'), 0.35, 1.0),
  'glass': mat('glass', srgb('#0e1418'), 0.04, 0.0, 1.0),
  'lamp': mat('lamp', srgb('#fff4dc'), 0.1, 0, 0, srgb('#fff0c8'), 3.0),
  'tail': mat('taillight', srgb('#c0200c'), 0.2, 0, 0, srgb('#ff2a10'), 2.0),
  'amber': mat('amber', srgb('#e08a1c'), 0.2, 0, 0, srgb('#ff9a20'), 1.0),
  'canvas': mat('awning', srgb('#4a6a58'), 0.8),
  'solar': mat('solar', srgb('#1a2a4a'), 0.15, 0.4),
  'tank': mat('jerrycan', srgb('#a83820'), 0.5, 0.2),
  'olive': mat('olive', srgb('#4a5636'), 0.6),
  'tarp': mat('tarp', srgb('#6a5a3a'), 0.95),
  'plate': mat('plate', srgb('#e8e0c8'), 0.5),
  'rim': mat('rim', srgb('#cfc8b6'), 0.3, 0.8),
}

# ---------------- 工具函数 ----------------
coll = bpy.data.collections.new('RV'); scene.collection.children.link(coll)
def link(o): coll.objects.link(o); return o
def mesh_obj(name, bm, m=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); link(o)
    if m: o.data.materials.append(m)
    return o
def select_only(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True); bpy.context.view_layer.objects.active = o
def apply_mods(o):
    select_only(o)
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
def bevel(o, w=0.05, seg=3, angle=40, apply=True):
    md = o.modifiers.new('bevel', 'BEVEL'); md.width = w; md.segments = seg; md.limit_method = 'ANGLE'; md.angle_limit = math.radians(angle); md.harden_normals = False
    if apply: apply_mods(o)
    return o
def smooth(o, angle=35):
    select_only(o); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
def box(name, size, loc, m, bev=0.0, seg=2, rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x*size[0], v.co.y*size[1], v.co.z*size[2]))
    o = mesh_obj(name, bm, m); o.location = loc; o.rotation_euler = rot
    if bev: bevel(o, bev, seg)
    smooth(o); return o
def cyl(name, r, depth, loc, m, axis='X', verts=24, bev=0.0, r2=None):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=r, radius2=r2 if r2 is not None else r, depth=depth)
    o = mesh_obj(name, bm, m); o.location = loc
    if axis == 'X': o.rotation_euler = (0, math.pi/2, 0)
    elif axis == 'Y': o.rotation_euler = (math.pi/2, 0, 0)
    if bev: bevel(o, bev, 2)
    smooth(o); return o
def tube(name, pts, r, m, res=8):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 1; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(pts)-1)
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
    o = bpy.data.objects.new(name, cu); link(o); o.data.materials.append(m)
    select_only(o); bpy.ops.object.convert(target='MESH'); smooth(o); return o
def profile_extrude(name, pts, width, m, x0=None):
    """pts = [(f, z)]，f 为沿车长、向前为正 → Blender y = -f。沿 X 挤出 width。"""
    bm = bmesh.new(); x0 = -width/2 if x0 is None else x0
    vs = [bm.verts.new((x0, -f, z)) for f, z in pts]; face = bm.faces.new(vs)
    bmesh.ops.recalc_face_normals(bm, faces=[face])
    r = bmesh.ops.extrude_face_region(bm, geom=[face]); nv = [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=nv, vec=(width, 0, 0)); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return mesh_obj(name, bm, m)
def boolean(o, cutter, op='DIFFERENCE'):
    md = o.modifiers.new('bool', 'BOOLEAN'); md.operation = op; md.object = cutter; md.solver = 'EXACT'
    apply_mods(o); bpy.data.objects.remove(cutter, do_unlink=True)
def lathe(name, prof, m, segs=32, axis='X'):
    """prof = [(r, x)] 绕 X 轴旋转一圈。"""
    bm = bmesh.new(); prev = None; rings = []
    for k in range(segs):
        a = k/segs*2*math.pi; rings.append([bm.verts.new((x, r*math.cos(a), r*math.sin(a))) for r, x in prof])
    for k in range(segs):
        A, B = rings[k], rings[(k+1) % segs]
        for i in range(len(prof)-1): bm.faces.new((A[i], A[i+1], B[i+1], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = mesh_obj(name, bm, m); smooth(o, 40); return o
def join(objs, name):
    select_only(objs[0])
    for o in objs[1:]: o.select_set(True)
    bpy.ops.object.join(); objs[0].name = name; return objs[0]

FA, RA = 2.55, -1.55    # 前轴、后轴的 f 坐标
WR = 0.47               # 车轮半径
HW = 1.2                # 车厢半宽
CW = 1.06               # 驾驶室半宽

# ---------------- 1. 车厢（含驾驶室上方的床铺凸顶）----------------
house = profile_extrude('house', [(-3.62, 0.62), (-3.62, 3.08), (2.55, 3.08), (3.02, 2.82), (3.12, 2.52), (3.0, 2.28), (1.78, 2.22), (1.78, 0.62)], HW*2, M['paint'])
bevel(house, 0.13, 4, 30)
# 轮拱、侧窗凹槽、床铺前窗：布尔挖出来
for f in (RA,):
    c = cyl('cut', WR+0.12, 3.0, (0, -f, WR-0.02), None, 'X', 40); boolean(house, c)
for (f0, f1, z0, z1) in [(-3.05, -2.0, 1.72, 2.5), (-1.25, 0.1, 1.72, 2.5), (0.55, 1.45, 1.82, 2.5)]:
    for s in (-1, 1):
        c = box('cut', (0.08, f1-f0, z1-z0), (s*HW, -(f0+f1)/2, (z0+z1)/2), None, 0.04); boolean(house, c)
smooth(house, 32)
# 床铺前窗（贴在斜面上）
bw = box('bunk_window', (1.7, 0.05, 0.32), (0, -3.06, 2.62), M['glass'], 0.02, rot=(math.radians(-22), 0, 0))
# ---------------- 2. 驾驶室（比车厢窄）----------------
cab = profile_extrude('cab', [(1.6, 0.5), (1.6, 2.24), (2.02, 2.24), (2.72, 1.5), (3.42, 1.36), (3.62, 1.12), (3.66, 0.52)], CW*2, M['paint'])
bevel(cab, 0.1, 4, 30)
c = cyl('cut', WR+0.1, 3.0, (0, -FA, WR-0.02), None, 'X', 40); boolean(cab, c)
for s in (-1, 1):   # 驾驶室侧窗（梯形用斜着的盒子近似：先挖一个，再补玻璃）
    c = box('cut', (0.08, 0.62, 0.5), (s*CW, -2.08, 1.86), None, 0.03); boolean(cab, c)
smooth(cab, 32)
# 前挡风：沿斜面的玻璃 + 黑色胶条
ws_len = math.hypot(2.72-2.02, 2.24-1.5); ws_ang = math.atan2(2.24-1.5, 2.72-2.02)
ws = box('windshield', (CW*2-0.14, ws_len*0.86, 0.03), (0, -(2.02+2.72)/2-0.035, (2.24+1.5)/2+0.035), M['glass'], 0.012, rot=(-ws_ang, 0, 0))
wsf = box('windshield_frame', (CW*2-0.06, ws_len*0.93, 0.02), (0, -(2.02+2.72)/2-0.02, (2.24+1.5)/2+0.02), M['trim'], 0.01, rot=(-ws_ang, 0, 0))
# 雨刷
for x in (-0.45, 0.35): tube('wiper', [(x, -2.62, 1.6), (x+0.42, -2.42, 1.86)], 0.012, M['trim'])
# ---------------- 3. 玻璃、窗框 ----------------
for (f0, f1, z0, z1) in [(-3.05, -2.0, 1.72, 2.5), (-1.25, 0.1, 1.72, 2.5), (0.55, 1.45, 1.82, 2.5)]:
    for s in (-1, 1):
        box('window', (0.03, f1-f0-0.02, z1-z0-0.02), (s*(HW-0.05), -(f0+f1)/2, (z0+z1)/2), M['glass'], 0.01)
        frame = box('window_frame', (0.04, f1-f0+0.1, z1-z0+0.1), (s*(HW-0.005), -(f0+f1)/2, (z0+z1)/2), M['alu'], 0.02)
        inner = box('cut', (0.2, f1-f0-0.02, z1-z0-0.02), (s*HW, -(f0+f1)/2, (z0+z1)/2), None); boolean(frame, inner)
        if f1-f0 > 1.2:   # 推拉窗中梃
            box('mullion', (0.035, 0.04, z1-z0), (s*(HW-0.02), -(f0+f1)/2, (z0+z1)/2), M['alu'])
for s in (-1, 1):
    box('cab_window', (0.03, 0.6, 0.48), (s*(CW-0.05), -2.08, 1.86), M['glass'], 0.01)
# ---------------- 4. 车门、行李舱门、腰线、立体字 ----------------
s = 1   # 乘客门在 +X 侧
door = box('door', (0.03, 0.72, 1.62), (s*(HW+0.005), -0.33, 1.42), M['paint'], 0.03)
box('door_window', (0.035, 0.42, 0.36), (s*(HW+0.01), -0.33, 1.95), M['glass'], 0.015)
box('door_handle', (0.05, 0.14, 0.04), (s*(HW+0.03), -0.05, 1.35), M['chrome'], 0.012)
box('door_step', (0.32, 0.7, 0.05), (s*(HW+0.1), -0.33, 0.55), M['alu'], 0.01)
for (f0, f1) in [(-3.3, -2.5), (-1.1, -0.75), (0.35, 1.5)]:
    for sd in (-1, 1):
        if sd == 1 and f0 == -1.1: continue
        box('hatch', (0.025, f1-f0, 0.48), (sd*(HW+0.004), -(f0+f1)/2, 0.95), M['paint2'], 0.02)
        box('hatch_lock', (0.03, 0.06, 0.06), (sd*(HW+0.02), -(f0+f1)/2, 1.1), M['chrome'], 0.01)
for sd in (-1, 1):
    # 两道腰线 + 一道从车尾上扬到床铺的弧线（曲线挤成扁带）
    box('stripe_b', (0.012, 5.25, 0.13), (sd*(HW+0.004), -(-3.55+1.72)/2, 1.5), M['brown'], 0.004)
    box('stripe_o', (0.012, 5.25, 0.05), (sd*(HW+0.004), -(-3.55+1.72)/2, 1.36), M['orange'], 0.004)
    pts = [(sd*(HW+0.006), -(-3.55+k*0.25), 1.58 + 0.9*max(0, (k*0.25-3.6)/2.4)**1.6) for k in range(25)]
    sw = tube('swoosh', pts, 0.07, M['brown']); sw.scale = (0.06/0.07, 1, 1)
    box('stripe_cab', (0.012, 1.95, 0.13), (sd*(CW+0.004), -2.6, 1.25 if False else 1.0), M['brown'], 0.004)
    box('skirt', (0.06, 5.4, 0.16), (sd*(HW-0.01), -(-3.6+1.8)/2, 0.68), M['trim'], 0.03)
# 立体字 NOMAD 77（Blender 文字对象转网格并挤出）
for sd in (-1, 1):
    cu = bpy.data.curves.new('logo', 'FONT'); cu.body = 'NOMAD 77'; cu.extrude = 0.008; cu.size = 0.3; cu.align_x = 'CENTER'; cu.shear = 0.25
    t = bpy.data.objects.new('logo', cu); link(t); t.data.materials.append(M['brown'])
    t.rotation_euler = (math.pi/2, 0, sd*math.pi/2); t.location = (sd*(HW+0.012), 1.6, 2.68)
    select_only(t); bpy.ops.object.convert(target='MESH')
# ---------------- 5. 车顶：空调、天窗、太阳能板、行李架、油桶、篷布 ----------------
ac = box('ac_unit', (0.85, 1.05, 0.3), (0, 0.6, 3.25), M['paint'], 0.08, 3)
for k in range(7): box('ac_slat', (0.7, 0.025, 0.02), (0, 0.6-0.4+k*0.13, 3.405), M['trim'])
for f in (-2.7, 1.6):
    box('vent_base', (0.48, 0.48, 0.06), (0, -f, 3.12), M['trim'], 0.02)
    dome = cyl('vent_dome', 0.2, 0.1, (0, -f, 3.2), M['alu'], 'Z', 16, 0.03, r2=0.12)
sp = box('solar_panel', (1.1, 1.5, 0.04), (0.25, 2.0, 3.16), M['solar'], 0.01); sp.rotation_euler = (math.radians(3), 0, 0)
for k in range(1, 6): box('solar_grid', (1.08, 0.012, 0.045), (0.25, 2.0-0.75+k*0.25, 3.165), M['alu'])
box('solar_grid', (0.012, 1.48, 0.045), (0.25, 2.0, 3.165), M['alu'])
for x in (-0.95, 0.95): tube('rack_rail', [(x, 1.25, 3.1), (x, 1.25, 3.32), (x, -2.25, 3.32), (x, -2.25, 3.1)], 0.025, M['alu'])
for f in (-1.15, -1.75, -2.25): tube('rack_cross', [(-0.95, -f, 3.32), (0.95, -f, 3.32)], 0.02, M['alu'])
for k in range(4):
    jc = box('jerrycan', (0.16, 0.34, 0.46), (-0.6+k*0.38, -2.0, 3.55), M['tank'] if k % 2 == 0 else M['olive'], 0.025)
    box('jc_cap', (0.05, 0.05, 0.06), (-0.6+k*0.38, -2.1, 3.8), M['trim'], 0.01)
tarp = box('tarp', (1.4, 0.7, 0.35), (0, -1.45, 3.5), M['tarp'], 0.12, 3)
for x in (-0.45, 0.45): tube('strap', [(x, -1.1, 3.33), (x, -1.1, 3.68), (x, -1.8, 3.68), (x, -1.8, 3.33)], 0.012, M['trim'])
# ---------------- 6. 遮阳篷 ----------------
tube_ = cyl('awning_roller', 0.11, 4.6, (-(HW+0.13), 0.6, 2.82), M['canvas'], 'Y', 20)
cyl('awning_case', 0.13, 4.7, (-(HW+0.12), 0.6, 2.86), M['alu'], 'Y', 20).scale = (1, 1, 0.5)
for f in (-2.6, 1.6):
    tube('awning_arm', [(-(HW+0.02), -f, 2.8), (-(HW+0.12), -f, 2.4), (-(HW+0.05), -f, 0.9)], 0.02, M['alu'])
# ---------------- 7. 车头：格栅、大灯、保险杠、牛栏、号牌、后视镜 ----------------
gf = 3.665
box('grille_frame', (1.3, 0.05, 0.42), (0, -gf, 0.92), M['chrome'], 0.03)
for k in range(5): box('grille_slat', (1.18, 0.04, 0.035), (0, -gf-0.02, 0.76+k*0.075), M['trim'], 0.008)
for sd in (-1, 1):
    cyl('headlight_bezel', 0.15, 0.06, (sd*0.82, -gf+0.01, 0.95), M['chrome'], 'Y', 24, 0.015)
    cyl('headlight', 0.12, 0.05, (sd*0.82, -gf-0.03, 0.95), M['lamp'], 'Y', 24)
    box('turn_signal', (0.16, 0.04, 0.07), (sd*0.82, -gf+0.0, 0.74), M['amber'], 0.01)
bmp = box('bumper_f', (2.25, 0.26, 0.24), (0, -3.72, 0.55), M['chrome'], 0.08, 3)
box('plate_f', (0.5, 0.02, 0.17), (0, -3.86, 0.55), M['plate'], 0.01)
for x in (-0.95, 0.95): tube('bullbar_v', [(x, -3.75, 0.45), (x, -3.95, 0.6), (x, -3.95, 1.25), (x, -3.75, 1.42)], 0.045, M['trim'])
tube('bullbar_h', [(-0.95, -3.95, 1.05), (0.95, -3.95, 1.05)], 0.04, M['trim'])
tube('bullbar_h2', [(-0.95, -3.95, 1.25), (0.95, -3.95, 1.25)], 0.04, M['trim'])
for x in (-0.6, 0.6): cyl('fog_lamp', 0.08, 0.08, (x, -3.98, 0.82), M['amber'], 'Y', 16, 0.01)
for sd in (-1, 1):
    tube('mirror_arm', [(sd*CW, -2.55, 1.7), (sd*(CW+0.3), -2.6, 1.75), (sd*(CW+0.3), -2.6, 2.05)], 0.018, M['chrome'])
    box('mirror', (0.1, 0.16, 0.42), (sd*(CW+0.33), -2.6, 1.9), M['trim'], 0.04)
# 驾驶室上方的灯排
box('lightbar', (1.6, 0.12, 0.1), (0, -3.0, 2.92), M['trim'], 0.03)
for x in (-0.6, -0.2, 0.2, 0.6): cyl('roof_lamp', 0.08, 0.08, (x, -3.08, 2.95), M['lamp'], 'Y', 16, 0.01)
# ---------------- 8. 车尾：尾灯、备胎、梯子、保险杠、拖钩 ----------------
for sd in (-1, 1):
    box('tail_housing', (0.2, 0.06, 0.66), (sd*1.0, 3.64, 1.1), M['chrome'], 0.03)
    box('tail_lens', (0.15, 0.04, 0.28), (sd*1.0, 3.67, 1.2), M['tail'], 0.02)
    box('tail_amber', (0.15, 0.04, 0.18), (sd*1.0, 3.67, 0.92), M['amber'], 0.02)
box('rear_window', (0.8, 0.03, 0.4), (0.3, 3.635, 2.5), M['glass'], 0.02)
for x in (-0.75, -0.45): tube('ladder_rail', [(x, 3.62, 0.9), (x, 3.75, 0.95), (x, 3.75, 3.0), (x, 3.62, 3.2)], 0.022, M['alu'])
for k in range(9): tube('ladder_rung', [(-0.75, 3.75, 1.05+k*0.23), (-0.45, 3.75, 1.05+k*0.23)], 0.016, M['alu'])
box('bumper_r', (2.35, 0.24, 0.2), (0, 3.72, 0.52), M['trim'], 0.05)
cyl('hitch', 0.05, 0.4, (0, 3.9, 0.42), M['chrome'], 'Y', 12)
box('plate_r', (0.5, 0.02, 0.17), (0.5, 3.66, 0.72), M['plate'], 0.01)
# ---------------- 9. 底盘、油箱、排气、挡泥板 ----------------
box('chassis', (1.9, 6.9, 0.3), (0, 0.0, 0.5), M['trim'], 0.04)
cyl('fuel_tank', 0.22, 1.1, (0.55, -0.3, 0.42), M['alu'], 'Y', 20)
tube('exhaust', [(-0.6, 1.2, 0.38), (-0.6, 3.5, 0.38), (-0.6, 3.75, 0.32)], 0.04, M['chrome'])
for sd in (-1, 1): box('mudflap', (0.5, 0.025, 0.4), (sd*0.92, -RA+0.68, 0.33), M['rubber'], 0.02)

# ---------------- 10. 车轮：轮胎（车床旋转体 + 胎纹块）、轮辋（碟形 + 螺母 + 中心盖）----------------
def make_wheel(name, side, dual=False):
    w = WR; tw = 0.27
    tire_prof = [(w*0.66, -tw/2), (w*0.83, -tw/2-0.012), (w*0.96, -tw/2+0.01), (w, -tw/2+0.05), (w, tw/2-0.05), (w*0.96, tw/2-0.01), (w*0.83, tw/2+0.012), (w*0.66, tw/2)]
    parts = [lathe('tire', tire_prof, M['rubber'], 36)]
    for k in range(36):   # 胎纹块
        a = k/36*2*math.pi; o = box('tread', (tw*0.42, 0.055, 0.03), (0, 0, 0), M['rubber'])
        for off in (-tw*0.22, tw*0.22):
            b = o.copy(); b.data = o.data.copy(); link(b); aa = a + (0.087 if off > 0 else 0)
            b.location = (off, math.cos(aa)*(w+0.006), math.sin(aa)*(w+0.006)); b.rotation_euler = (aa+math.pi/2, 0, 0); parts.append(b)
        bpy.data.objects.remove(o, do_unlink=True)
    rim_prof = [(w*0.05, side*0.06), (w*0.18, side*0.065), (w*0.22, side*0.05), (w*0.5, side*0.03), (w*0.6, side*0.06), (w*0.66, side*0.1), (w*0.66, side*0.08), (w*0.66, -side*0.12)]
    parts.append(lathe('rim', rim_prof, M['rim'], 28))
    for k in range(8):
        a = k/8*2*math.pi; parts.append(cyl('lug', 0.018, 0.04, (side*0.075, math.cos(a)*w*0.3, math.sin(a)*w*0.3), M['chrome'], 'X', 6))
    parts.append(cyl('cap', w*0.15, 0.05, (side*0.085, 0, 0), M['chrome'], 'X', 20, 0.015))
    o = join(parts, name); return o
wheels = []
for (nm, f, x, side) in [('wheel_FL', FA, CW-0.18, 1), ('wheel_FR', FA, -(CW-0.18), -1), ('wheel_RL', RA, HW-0.24, 1), ('wheel_RR', RA, -(HW-0.24), -1), ('wheel_RL2', RA, HW-0.53, -1), ('wheel_RR2', RA, -(HW-0.53), 1)]:
    wobj = make_wheel(nm, side); wobj.location = (x, -f, WR); wheels.append(wobj)

# ---------------- 合并车身（同材质的放一起，减少 draw call），车轮保持独立以便转动 ----------------
body_objs = [o for o in coll.objects if o.type == 'MESH' and not o.name.startswith('wheel_')]
for o in body_objs: select_only(o); bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
body = join(body_objs, 'body')
bpy.ops.object.select_all(action='DESELECT')
import random
random.seed(7)
def weather(o, strength=1.0):
    me = o.data; attr = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            n = 0.5 + 0.5*math.sin(v.x*7.1 + math.sin(v.y*3.3)*2) * math.sin(v.y*5.7 + v.z*4.1)
            mud = max(0.0, min(1.0, (1.25 - v.z)/0.8)) * (0.55 + 0.45*n)
            streak = 0.12*max(0.0, math.sin(v.y*23.0))*max(0.0, min(1.0, (2.4 - v.z)/1.2))
            k = 1 - strength*(0.45*mud + streak)
            attr.data[li].color = (k*1.0, k*0.94, k*0.86, 1)
    me.color_attributes.active_color = attr
weather(body)
print('body polys', len(body.data.polygons), 'wheel polys', sum(len(w.data.polygons) for w in wheels))

# ---------------- 导出 GLB ----------------
for o in coll.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_vertex_color='ACTIVE')
print('exported', OUT)

# ---------------- 预览渲染（Cycles CPU）----------------
if PREV:
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = 48; scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 900, 560
    world = bpy.data.worlds.new('w'); scene.world = world; world.use_nodes = True
    bg = world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.75, 0.68, 0.55, 1); bg.inputs['Strength'].default_value = 0.6
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); link(sun); sun.data.energy = 4.0; sun.rotation_euler = (math.radians(50), 0, math.radians(35)); sun.data.angle = math.radians(3)
    gp = bpy.data.objects.new('ground', bpy.data.meshes.new('g')); link(gp)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=30); bm.to_mesh(gp.data); bm.free(); gp.data.materials.append(mat('ground', srgb('#8a7a60'), 0.9))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); link(cam); scene.camera = cam; cam.data.lens = 50
    scene.view_settings.view_transform = 'AgX'
    for i, (az, el, d) in enumerate([(35, 14, 12.5), (145, 16, 12.5), (-70, 30, 13), (200, 8, 11)]):
        a, e = math.radians(az), math.radians(el)
        cam.location = (d*math.cos(e)*math.sin(a), -d*math.cos(e)*math.cos(a), 1.4 + d*math.sin(e))
        direction = Vector((0, 0, 1.5)) - cam.location; cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = f'{PREV}_{i}.png'; bpy.ops.render.render(write_still=True); print('rendered', scene.render.filepath)
