"""Small building: walls with window and door openings, a flat / gable / shed roof, porch, sign board, chimney.
Works for a roadside shack, a ranger hut, a shop or a station kiosk. Origin at ground centre, front (door side) -Y."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gflib import mat, box, cyl, profile_extrude, boolean, join_body, weather, run  # noqa: E402

PARAMS = {"width": 6.0, "depth": 4.5, "height": 3.0, "roof": "gable", "roof_pitch": 0.45, "windows": 2,
          "porch": True, "sign": True, "chimney": False, "wall": "#b0a088", "roof_color": "#7a3a2a",
          "trim": "#3a2e26", "weathering": 0.8}
SCHEMA = {
    "width": {"type": "float", "label": "宽（米）", "min": 2, "max": 20},
    "depth": {"type": "float", "label": "进深（米）", "min": 2, "max": 16},
    "height": {"type": "float", "label": "墙高（米）", "min": 2.2, "max": 8},
    "roof": {"type": "enum", "label": "屋顶", "options": ["flat", "gable", "shed"]},
    "roof_pitch": {"type": "float", "label": "屋顶坡度", "min": 0.1, "max": 1.0},
    "windows": {"type": "int", "label": "正面窗户数", "min": 0, "max": 6},
    "porch": {"type": "bool", "label": "门廊雨棚"},
    "sign": {"type": "bool", "label": "招牌"},
    "chimney": {"type": "bool", "label": "烟囱"},
    "wall": {"type": "color", "label": "墙色"},
    "roof_color": {"type": "color", "label": "屋顶色"},
    "trim": {"type": "color", "label": "门窗框色"},
    "weathering": {"type": "float", "label": "做旧程度", "min": 0, "max": 1.5},
}


def build(p):
    W, D, H = p["width"], p["depth"], p["height"]
    wall, roofm, trim = mat("wall", p["wall"], 0.85), mat("roof", p["roof_color"], 0.7), mat("trim", p["trim"], 0.6)
    glass, concrete = mat("glass", "#101418", 0.05, 0, 1.0), mat("concrete", "#9a958a", 0.9)
    box("slab", (W + 0.6, D + 0.6, 0.2), (0, 0, 0.1), concrete, 0.03)
    walls = box("walls", (W, D, H), (0, 0, 0.2 + H / 2), wall, 0.04)
    inner = box("cut", (W - 0.3, D - 0.3, H + 1), (0, 0, 0.2 + H / 2), None)
    boolean(walls, inner)
    door_x = -W * 0.25 if p["windows"] else 0
    boolean(walls, box("cut", (1.0, 0.6, 2.1), (door_x, -D / 2, 0.2 + 1.05), None))
    box("door", (0.95, 0.06, 2.05), (door_x, -D / 2 + 0.1, 0.2 + 1.03), trim, 0.02)
    n = int(p["windows"])
    xs = [W * 0.5 * ((i + 1) / (n + 1)) * 2 - W * 0.5 for i in range(n)]
    xs = [x + (W * 0.15 if abs(x - door_x) < 1.0 else 0) for x in xs]
    for x in xs:
        boolean(walls, box("cut", (0.9, 0.6, 0.9), (x, -D / 2, 0.2 + H * 0.58), None))
        box("window", (0.86, 0.04, 0.86), (x, -D / 2 + 0.12, 0.2 + H * 0.58), glass)
        box("window_frame", (1.0, 0.08, 0.08), (x, -D / 2 - 0.02, 0.2 + H * 0.58 - 0.47), trim)
    for s in (-1, 1):
        boolean(walls, box("cut", (0.6, 0.9, 0.8), (s * W / 2, 0, 0.2 + H * 0.58), None))
        box("window", (0.04, 0.86, 0.76), (s * (W / 2 - 0.12), 0, 0.2 + H * 0.58), glass)
    top, over = 0.2 + H, 0.35
    rise = p["roof_pitch"] * D / 2
    if p["roof"] == "flat":
        box("roof", (W + over * 2, D + over * 2, 0.25), (0, 0, top + 0.12), roofm, 0.04)
    elif p["roof"] == "shed":
        r = profile_extrude("roof", [(-D / 2 - over, top), (D / 2 + over, top + rise * 2), (D / 2 + over, top + rise * 2 + 0.2), (-D / 2 - over, top + 0.2)], W + over * 2, roofm)
        r.rotation_euler = (0, 0, math.pi)
        gab = profile_extrude("gable", [(-D / 2, top), (D / 2, top + rise * 2 * (D / (D + 2 * over))), (D / 2, top)], W, wall)
        gab.rotation_euler = (0, 0, math.pi)
    else:
        profile_extrude("roof", [(-D / 2 - over, top - 0.1), (0, top + rise), (D / 2 + over, top - 0.1), (D / 2 + over, top + 0.1), (0, top + rise + 0.2), (-D / 2 - over, top + 0.1)], W + over * 2, roofm)
        profile_extrude("gable", [(-D / 2, top), (0, top + rise), (D / 2, top)], W, wall)
    if p["porch"]:
        box("porch_roof", (W * 0.7, 1.6, 0.12), (door_x * 0.3, -D / 2 - 0.8, top - 0.3), roofm, 0.02, rot=(math.radians(-8), 0, 0))
        for s in (-1, 1):
            cyl("porch_post", 0.07, H - 0.3, (door_x * 0.3 + s * W * 0.32, -D / 2 - 1.5, 0.2 + (H - 0.3) / 2), trim, "Z", 8)
    if p["sign"]:
        box("sign", (min(W * 0.6, 4), 0.1, 0.7), (0, -D / 2 - 0.08, top - 0.6 + (0.9 if p["roof"] == "flat" else 0)), mat("sign", "#d8cfb8", 0.6), 0.02)
    if p["chimney"]:
        box("chimney", (0.5, 0.5, rise + 1.2), (W * 0.3, D * 0.2, top + (rise + 1.2) / 2), mat("brick", "#7a4a3a", 0.9), 0.02)
    body = join_body("body", keep=())
    weather(body, p["weathering"], mud_height=0.9, tint=(1.0, 0.95, 0.88))
    return [body]


if __name__ == "__main__":
    run(PARAMS, SCHEMA, build, "building")
