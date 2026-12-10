"""Stylized tree: a tapering, slightly bent trunk with a few branches and a crown of clustered blobs (round) or
stacked cones (pine), or bare branches (dead). Origin at the trunk base. Low poly, for scattering by the hundred."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gflib import mat, cyl, sphere, tube, join_body, weather, run  # noqa: E402

PARAMS = {"kind": "round", "height": 5.0, "crown": 2.2, "clusters": 7, "trunk_color": "#4a3628",
          "leaf_color": "#5a7a38", "leaf_color2": "#7a9a44", "bend": 0.25, "seed": 3}
SCHEMA = {
    "kind": {"type": "enum", "label": "树形", "options": ["round", "pine", "dead"]},
    "height": {"type": "float", "label": "高度（米）", "min": 1.5, "max": 20},
    "crown": {"type": "float", "label": "树冠半径（米）", "min": 0.5, "max": 8},
    "clusters": {"type": "int", "label": "树冠团数", "min": 1, "max": 16},
    "trunk_color": {"type": "color", "label": "树干色"},
    "leaf_color": {"type": "color", "label": "叶色"},
    "leaf_color2": {"type": "color", "label": "亮部叶色"},
    "bend": {"type": "float", "label": "树干弯曲", "min": 0, "max": 1},
    "seed": {"type": "int", "label": "随机种子", "min": 0, "max": 9999},
}


def build(p):
    r = random.Random(p["seed"])
    H, C = p["height"], p["crown"]
    bark = mat("bark", p["trunk_color"], 0.9)
    leaf, leaf2 = mat("leaves", p["leaf_color"], 0.8), mat("leaves_light", p["leaf_color2"], 0.8)
    th = H * (0.55 if p["kind"] == "round" else 0.85 if p["kind"] == "pine" else 0.9)
    bx, by = (r.random() - 0.5) * p["bend"], (r.random() - 0.5) * p["bend"]
    pts = [(bx * (k / 6) ** 2, by * (k / 6) ** 2, th * k / 6) for k in range(7)]
    for k in range(6):
        a, b = pts[k], pts[k + 1]
        rad = H * 0.035 * (1 - k / 7) + 0.03
        cyl("trunk", rad, math.dist(a, b) + 0.05, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2), bark, "Z", 8, r2=rad * 0.85)
    top = pts[-1]
    nb = 5 if p["kind"] == "dead" else 0 if p["kind"] == "pine" else 3
    for i in range(nb):
        a = r.random() * 6.28
        z = th * (0.45 + r.random() * 0.45)
        L = C * (0.6 + r.random() * 0.6) * (1.2 if p["kind"] == "dead" else 0.6)
        tube("branch", [(bx * 0.5, by * 0.5, z), (math.cos(a) * L * 0.6, math.sin(a) * L * 0.6, z + L * 0.35), (math.cos(a) * L, math.sin(a) * L, z + L * 0.5)],
             H * 0.012 + 0.02, bark)
    if p["kind"] == "round":
        for i in range(int(p["clusters"])):
            a, d = r.random() * 6.28, C * 0.55 * math.sqrt(r.random())
            rr = C * (0.45 + r.random() * 0.3)
            z = top[2] + C * 0.35 + (r.random() - 0.3) * C * 0.6
            sphere("crown", rr, (top[0] + math.cos(a) * d, top[1] + math.sin(a) * d, z), leaf2 if z > top[2] + C * 0.5 else leaf, 10, 7, (1, 1, 0.8))
    elif p["kind"] == "pine":
        n = max(3, int(p["clusters"]) // 2 + 2)
        for i in range(n):
            f = i / n
            cyl("crown", C * (1 - f * 0.8), H * 0.32, (top[0] * f, top[1] * f, H * 0.3 + f * H * 0.62), leaf2 if i == n - 1 else leaf, "Z", 9, r2=0.02)
    body = join_body("body", keep=())
    weather(body, 0.4, mud_height=0.6, tint=(1, 1, 1))
    return [body]


if __name__ == "__main__":
    run(PARAMS, SCHEMA, build, "tree")
