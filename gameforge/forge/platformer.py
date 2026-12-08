"""Side-view platformer genre: Celeste-style movement model, route planner, level generator and checks.

Movement model
  Bodies have integer pixel positions plus sub-pixel remainders and move one pixel at a time against a 16 px tile grid,
  stepped at a fixed 60 Hz. This is how Celeste and TowerFall move actors (no physics engine). The Godot side
  (world/pixel_body.gd) runs the same arithmetic in the same order, so a route planned here replays exactly in the
  engine. tests/test_movement.gd checks the in-engine jump against data/movement.json written here.

Player parameters (table `player`, row `player`, DATA-PLAYER doc; px, px/s, px/s^2, s):
  run_speed run_accel run_reduce air_mult gravity max_fall half_grav_threshold jump_speed jump_h_boost
  var_jump_time coyote_time jump_buffer corner_correction body_w body_h stomp_bounce invuln_time max_hp

Level layout legend (one char per 16 px tile, rows top to bottom):
  #  ground          =  one-way platform     ^  spikes (on the ground below)
  o  firefly         P  start                C  checkpoint (lantern)        G  goal (shrine)
  any letter in the level's "legend" is an enemy id, e.g. {"w": "slime", "f": "bat"}, or an NPC
  {"K": {"npc": "keeper", "dialogue": "keeper_intro"}}
"""
import heapq
import json
import math

import numpy as np

from .core import WORKSHOP, Report, write_json
from .tools import tool, PROJ

DT = 1.0 / 60.0
TILE = 16
EMPTY, SOLID, ONEWAY, SPIKE = 0, 1, 2, 3

DEFAULT_PLAYER = {
    "id": "player", "sprite": "hero", "max_hp": 3, "speed": 100,
    "run_speed": 100.0, "run_accel": 1000.0, "run_reduce": 400.0, "air_mult": 0.65,
    "gravity": 1000.0, "max_fall": 240.0, "half_grav_threshold": 40.0,
    "jump_speed": 190.0, "jump_h_boost": 30.0, "var_jump_time": 0.18,
    "coyote_time": 0.1, "jump_buffer": 0.1, "corner_correction": 4,
    "body_w": 10, "body_h": 18, "stomp_bounce": 170.0, "invuln_time": 1.0, "knockback": 90.0,
}

# Celeste reference (NoelFB/Celeste, Source/Player/Player.cs constants; normalHitbox 8x11 px, 8 px tiles).
# The jump buffer lives in Celeste's Input class and was not checked, so it is not used as a reference.
CELESTE = {"run_speed": 90.0, "run_accel": 1000.0, "run_reduce": 400.0, "air_mult": 0.65, "gravity": 900.0,
           "max_fall": 160.0, "half_grav_threshold": 40.0, "jump_speed": 105.0, "jump_h_boost": 40.0,
           "var_jump_time": 0.2, "coyote_time": 0.1, "jump_buffer": 0.08, "corner_correction": 4,
           "body_w": 8, "body_h": 11}


# ---------------------------------------------------------------- physics (mirrors world/pixel_body.gd)

def approach(v, target, delta):
    """Godot move_toward()."""
    return target if abs(target - v) <= delta else (v + delta if target > v else v - delta)


def rnd(x):
    """C round() = GDScript roundi(): halves away from zero."""
    return int(math.floor(x + 0.5)) if x >= 0 else -int(math.floor(-x + 0.5))


class Grid:
    def __init__(self, layout):
        self.h = len(layout)
        self.w = max(len(r) for r in layout)
        self.cells = []
        for row in layout:
            r = []
            for c in row.ljust(self.w, "."):
                r.append(SOLID if c == "#" else ONEWAY if c == "=" else SPIKE if c == "^" else EMPTY)
            self.cells.append(r)

    def at(self, tx, ty):
        if tx < 0 or tx >= self.w:
            return SOLID                     # side walls
        if ty < 0 or ty >= self.h:
            return EMPTY                     # open sky above, pit below
        return self.cells[ty][tx]


class Body:
    __slots__ = ("x", "y", "rx", "ry", "vx", "vy", "w", "h", "coyote", "buffer", "var_t", "var_speed")

    def __init__(self, x, y, w=10, h=18):
        self.x, self.y, self.w, self.h = int(x), int(y), int(w), int(h)
        self.rx = self.ry = self.vx = self.vy = 0.0
        self.coyote = self.buffer = self.var_t = self.var_speed = 0.0

    def copy(self):
        b = Body(self.x, self.y, self.w, self.h)
        for k in ("rx", "ry", "vx", "vy", "coyote", "buffer", "var_t", "var_speed"):
            setattr(b, k, getattr(self, k))
        return b


def solid_at(g, x, y, w, h):
    l = x - w // 2
    for ty in range((y - h) >> 4, ((y - 1) >> 4) + 1):
        for tx in range(l >> 4, ((l + w - 1) >> 4) + 1):
            if g.at(tx, ty) == SOLID:
                return True
    return False


def oneway_at(g, x, y, w):
    """A one-way platform's top surface is exactly at feet height y."""
    if y & 15:
        return False
    ty = y >> 4
    l = x - w // 2
    for tx in range(l >> 4, ((l + w - 1) >> 4) + 1):
        if g.at(tx, ty) == ONEWAY:
            return True
    return False


def grounded(b, g):
    return b.vy >= 0 and (solid_at(g, b.x, b.y + 1, b.w, b.h) or oneway_at(g, b.x, b.y, b.w))


def move_x(b, g, amount):
    b.rx += amount
    m = rnd(b.rx)
    if m == 0:
        return False
    b.rx -= m
    s = 1 if m > 0 else -1
    while m != 0:
        if solid_at(g, b.x + s, b.y, b.w, b.h):
            b.rx = 0.0
            return True
        b.x += s
        m -= s
    return False


def move_y(b, g, amount, cc):
    """Returns 1 when stopped by the floor, -1 by the ceiling, 0 otherwise. Upward moves get Celeste's corner
    correction: blocked by a ceiling corner, slide up to cc px sideways (toward vx, both ways when vx == 0)."""
    b.ry += amount
    m = rnd(b.ry)
    if m == 0:
        return 0
    b.ry -= m
    if m > 0:
        while m != 0:
            if solid_at(g, b.x, b.y + 1, b.w, b.h) or oneway_at(g, b.x, b.y, b.w):
                b.ry = 0.0
                return 1
            b.y += 1
            m -= 1
        return 0
    while m != 0:
        if not solid_at(g, b.x, b.y - 1, b.w, b.h):
            b.y -= 1
            m += 1
            continue
        moved = False
        dirs = (-1,) if b.vx < 0 else ((1,) if b.vx > 0 else (-1, 1))
        for d in dirs:
            for i in range(1, cc + 1):
                if not solid_at(g, b.x + d * i, b.y - 1, b.w, b.h):
                    b.x += d * i
                    b.y -= 1
                    m += 1
                    moved = True
                    break
            if moved:
                break
        if not moved:
            b.ry = 0.0
            return -1
    return 0


def step(b, g, P, ix, jump_pressed, jump_held):
    """One 60 Hz tick of the player controller. Returns event names (jump, land, bonk)."""
    ev = []
    ground = grounded(b, g)
    if ground:
        b.coyote = P["coyote_time"]
    elif b.coyote > 0.0:
        b.coyote -= DT
    if jump_pressed:
        b.buffer = P["jump_buffer"]
    elif b.buffer > 0.0:
        b.buffer -= DT
    if b.var_t > 0.0:
        b.var_t -= DT
    mult = 1.0 if ground else P["air_mult"]
    mx = P["run_speed"]
    if abs(b.vx) > mx and ix != 0 and (b.vx > 0.0) == (ix > 0):
        b.vx = approach(b.vx, mx * ix, P["run_reduce"] * mult * DT)
    else:
        b.vx = approach(b.vx, mx * ix, P["run_accel"] * mult * DT)
    if not ground:
        gm = 0.5 if (abs(b.vy) < P["half_grav_threshold"] and jump_held) else 1.0
        b.vy = approach(b.vy, P["max_fall"], P["gravity"] * gm * DT)
    if b.var_t > 0.0:
        if jump_held:
            b.vy = min(b.vy, b.var_speed)
        else:
            b.var_t = 0.0
    if b.buffer > 0.0 and b.coyote > 0.0:
        b.buffer = 0.0
        b.coyote = 0.0
        b.vx += P["jump_h_boost"] * ix
        b.vy = -P["jump_speed"]
        b.var_speed = b.vy
        b.var_t = P["var_jump_time"]
        ev.append("jump")
    if move_x(b, g, b.vx * DT):
        b.vx = 0.0
    r = move_y(b, g, b.vy * DT, int(P["corner_correction"]))
    if r == 1:
        b.vy = 0.0
    elif r == -1:
        b.vy = 0.0
        b.var_t = 0.0
        ev.append("bonk")
    if not ground and b.vy >= 0.0 and grounded(b, g):   # touched down this tick (by collision or by an exact step)
        b.vy = 0.0
        ev.append("land")
    return ev


def body_rect(b):
    return (b.x - b.w // 2, b.y - b.h, b.w, b.h)


def overlap(a, c):
    return a[0] < c[0] + c[2] and c[0] < a[0] + a[2] and a[1] < c[1] + c[3] and c[1] < a[1] + a[3]


def spike_rect(tx, ty):
    return (tx * 16 + 2, ty * 16 + 8, 12, 8)


def coin_rect(tx, ty):
    return (tx * 16 + 3, ty * 16 + 3, 10, 10)


def goal_rect(tx, ty):
    return (tx * 16, ty * 16 - 16, 16, 32)


# ---------------------------------------------------------------- movement metrics + Celeste benchmark

def _flat(width=200):
    return Grid(["." * width] * 30 + ["#" * width] * 2)


def _jump(P, hold, run=0, frames=400):
    """Jump from standing (or after `run` frames at full input) holding jump `hold` frames; returns apex, times, dx."""
    P = dict(DEFAULT_PLAYER, **P)
    g = _flat()
    b = Body(40 * 16, 30 * 16, P["body_w"], P["body_h"])
    ix = 1 if run else 0
    for _ in range(run):
        step(b, g, P, ix, False, False)
    x0, y0 = b.x, b.y
    apex, t_apex, t = 0, 0, 0
    for f in range(frames):
        ev = step(b, g, P, ix, f == 0, f < hold)
        t += 1
        if y0 - b.y > apex:
            apex, t_apex = y0 - b.y, t
        if "land" in ev:
            break
    return {"apex": apex, "frames_to_apex": t_apex, "air_frames": t, "dx": b.x - x0}


def movement_metrics(P):
    P = dict(DEFAULT_PLAYER, **P)
    full = _jump(P, 999)
    hop = _jump(P, 1)
    run = _jump(P, 999, run=60)
    g = _flat()
    b = Body(40 * 16, 30 * 16, P["body_w"], P["body_h"])
    acc = 0
    while b.vx < P["run_speed"] and acc < 300:
        step(b, g, P, 1, False, False)
        acc += 1
    stop = 0
    while b.vx > 0 and stop < 300:
        step(b, g, P, 0, False, False)
        stop += 1
    bh = P["body_h"]
    return {
        "full_jump_px": full["apex"], "full_jump_tiles": round(full["apex"] / TILE, 2),
        "full_jump_bodies": round(full["apex"] / bh, 2), "time_to_apex": round(full["frames_to_apex"] / 60, 3),
        "frames_to_apex": full["frames_to_apex"], "air_time": round(full["air_frames"] / 60, 3),
        "hop_px": hop["apex"], "hop_ratio": round(hop["apex"] / max(1, full["apex"]), 2),
        "run_jump_px": run["dx"], "run_jump_tiles": round(run["dx"] / TILE, 2), "run_jump_bodies": round(run["dx"] / bh, 2),
        "accel_time": round(acc / 60, 3), "stop_time": round(stop / 60, 3),
        "run_bodies_per_s": round(P["run_speed"] / bh, 2), "run_tiles_per_s": round(P["run_speed"] / TILE, 2),
        "fall_jump_ratio": round(P["max_fall"] / P["jump_speed"], 2),
        "coyote_frames": int(round(P["coyote_time"] * 60)), "buffer_frames": int(round(P["jump_buffer"] * 60)),
        "air_mult": P["air_mult"],
        # level design limits derived from the movement (with a safety margin for human players)
        "max_step_tiles": int((full["apex"] - 4) // TILE), "max_gap_tiles": int((run["dx"] - P["body_w"] - 6) // TILE),
    }


MOVE_BANDS = {   # metric: (low, high, what it means)
    "full_jump_bodies": (2.0, 3.5, "满跳高度 / 身高"),
    "time_to_apex": (0.30, 0.50, "起跳到最高点（秒）"),
    "hop_ratio": (0.15, 0.50, "轻点跳 / 满跳（可变跳高要有区分度）"),
    "run_jump_bodies": (3.5, 8.0, "助跑跳远 / 身高"),
    "accel_time": (0.05, 0.20, "起步到满速（秒）"),
    "stop_time": (0.05, 0.25, "满速到停下（秒）"),
    "run_bodies_per_s": (4.0, 10.0, "奔跑速度（身高/秒）"),
    "fall_jump_ratio": (1.2, 2.2, "最大下落速度 / 起跳速度"),
    "coyote_frames": (3, 9, "土狼时间（帧）"),
    "buffer_frames": (3, 9, "跳跃缓冲（帧）"),
    "air_mult": (0.4, 1.0, "空中操控系数"),
}


def movement_check(P):
    m = movement_metrics(P)
    ref = movement_metrics(CELESTE)
    rep = Report("movement")
    rows = []
    for k, (lo, hi, label) in MOVE_BANDS.items():
        ok = lo <= m[k] <= hi
        rep.check(f"{label}：{m[k]}（区间 {lo}–{hi}，Celeste {ref[k]}）", ok)
        rows.append({"metric": k, "label": label, "value": m[k], "low": lo, "high": hi, "celeste": ref[k], "ok": ok})
    rep.check(f"关卡设计上限：最高台阶 {m['max_step_tiles']} 格、最宽沟 {m['max_gap_tiles']} 格（都 ≥ 2）",
              m["max_step_tiles"] >= 2 and m["max_gap_tiles"] >= 2)
    return m, ref, rows, rep


# ---------------------------------------------------------------- route planner (mirrors tests/bot_platformer.gd usage)

JUMP_HOLDS = (2, 6, 11, 30)
RUN_UPS = (0, 8, 16)


class Level:
    def __init__(self, lv, P):
        self.lv = lv
        self.P = dict(DEFAULT_PLAYER, **P)
        self.layout = lv["layout"]
        self.g = Grid(self.layout)
        self.spikes, self.coins, self.checks, self.goal, self.start = [], [], [], None, None
        self.enemies = []
        legend = lv.get("legend", {})
        for ty, row in enumerate(self.layout):
            for tx, c in enumerate(row):
                if c == "^":
                    self.spikes.append(spike_rect(tx, ty))
                elif c == "o":
                    self.coins.append((tx, ty))
                elif c == "C":
                    self.checks.append((tx, ty))
                elif c == "G":
                    self.goal = (tx, ty)
                elif c == "P":
                    self.start = (tx, ty)
                elif c in legend and not isinstance(legend[c], dict):     # dict = NPC {"npc", "dialogue"}
                    self.enemies.append((tx, ty, legend[c]))
        self.goal_r = goal_rect(*self.goal) if self.goal else None
        self.death_y = self.g.h * TILE + 24
        self.coin_at = {c: coin_rect(*c) for c in self.coins}          # tile -> rect, checked only under the body
        self.spike_at = {(r[0] >> 4, r[1] >> 4): r for r in self.spikes}

    def _tiles(self, r):
        for ty in range(r[1] >> 4, ((r[1] + r[3] - 1) >> 4) + 1):
            for tx in range(r[0] >> 4, ((r[0] + r[2] - 1) >> 4) + 1):
                yield (tx, ty)

    def node_of(self, b):
        """The column the body stands on (centre column first, else the other column under its feet)."""
        ty = b.y >> 4
        tx = b.x >> 4
        if self.g.at(tx, ty) in (SOLID, ONEWAY):
            return (tx, ty)
        l = b.x - b.w // 2
        for c in ((l >> 4), ((l + b.w - 1) >> 4)):
            if self.g.at(c, ty) in (SOLID, ONEWAY) and 0 <= c < self.g.w:
                return (c, ty)
        return None

    def standable(self, tx, ty):
        if self.g.at(tx, ty) not in (SOLID, ONEWAY) or not (0 <= tx < self.g.w):
            return False
        x, y = tx * 16 + 8, ty * 16
        if solid_at(self.g, x, y, self.P["body_w"], self.P["body_h"]):
            return False
        r = (x - self.P["body_w"] // 2, y - self.P["body_h"], self.P["body_w"], self.P["body_h"])
        return not any(overlap(r, s) for s in self.spikes)

    def start_node(self):
        tx, ty = self.start
        while ty < self.g.h and self.g.at(tx, ty) == EMPTY:
            ty += 1
        return (tx, ty)

    def body_at(self, node, dx=0):
        b = Body(node[0] * 16 + 8 + dx, node[1] * 16, self.P["body_w"], self.P["body_h"])
        return b

    def _hazard(self, b):
        if b.y > self.death_y:
            return True
        r = body_rect(b)
        for t in self._tiles(r):
            s = self.spike_at.get(t)
            if s and overlap(r, s):
                return True
        return False

    def settle(self, b, target, trace=None, max_frames=120):
        """Closed-loop walk to x = target (±1 px) and stop. Same controller as the in-engine bot."""
        P, g = self.P, self.g
        n = 0
        while n < max_frames:
            pos = b.x + b.rx
            dx = target - pos
            if abs(dx) <= 1.0 and b.vx == 0.0:
                return n
            stop = b.vx * b.vx / (2.0 * P["run_accel"])
            if abs(dx) <= 1.0:
                ix = 0
            elif dx > 0:
                ix = 1 if (b.vx <= 0.0 or stop < dx - 1.0) else 0
            else:
                ix = -1 if (b.vx >= 0.0 or stop < -dx - 1.0) else 0
            step(b, g, P, ix, False, False)
            n += 1
            if trace is not None:
                trace.append(body_rect(b))
            if self._hazard(b):
                return -1
            if not grounded(b, g):
                return -2          # walked off a ledge: caller keeps falling
        return n

    def run_macro(self, node, macro, dx=0, trace=None):
        """Simulate `macro` = [[frames, ix, jump], ...] from the canonical node state, then fall, land and settle.
        Returns (end, frames, coins_touched) with end = node tuple, "G" or None (death / stuck)."""
        P, g = self.P, self.g
        b = self.body_at(node, dx)
        coins = set()
        frames = 0
        prev_jump = False

        def tick(ix, jh, jp):
            nonlocal frames
            step(b, g, P, ix, jp, jh)
            frames += 1
            r = body_rect(b)
            if trace is not None:
                trace.append(r)
            if b.y > self.death_y:
                return "X"
            for t in self._tiles(r):
                c = self.coin_at.get(t)
                if c and t not in coins and overlap(r, c):
                    coins.add(t)
                s = self.spike_at.get(t)
                if s and overlap(r, s):
                    return "X"
            if self.goal_r and overlap(r, self.goal_r):
                return "G"
            return None

        for n, ix, jh in macro:
            for _ in range(n):
                res = tick(ix, bool(jh), bool(jh) and not prev_jump)
                prev_jump = bool(jh)
                if res == "G":
                    return "G", frames, coins
                if res == "X":
                    return None, frames, coins
        # fall until grounded
        guard = 0
        while not grounded(b, g):
            res = tick(0, False, False)
            prev_jump = False
            guard += 1
            if res == "G":
                return "G", frames, coins
            if res == "X" or guard > 240:
                return None, frames, coins
        node2 = self.node_of(b)
        if node2 is None:
            return None, frames, coins
        while True:
            s = self.settle(b, node2[0] * 16 + 8, trace)
            if s == -1:
                return None, frames, coins
            if s == -2:   # rolled off the edge while settling: fall and settle where it lands
                guard = 0
                while not grounded(b, g):
                    step(b, g, P, 0, False, False)
                    guard += 1
                    if self._hazard(b) or guard > 240:
                        return None, frames, coins
                node2 = self.node_of(b)
                if node2 is None:
                    return None, frames, coins
                continue
            frames += s
            if self.goal_r and overlap(body_rect(b), self.goal_r):
                return "G", frames, coins
            return node2, frames, coins

    def bot_replay(self, policy, feet, max_frames=60 * 150):
        """Closed-loop replay of the in-engine route bot (game/bot.js, bot_platformer.gd) without enemies: from
        `feet`, settle on the column (±1 px, leftover sub-pixels and all), play the policy macro, fall, repeat.
        The planner simulates each move from an ideal standing spot; this catches moves that only work from there.
        Returns ("G", frames) on reaching the shrine, ("X", (x, y)) on a death, ("stuck", (x, y)) otherwise."""
        P, g = self.P, self.g
        b = Body(feet[0], feet[1], P["body_w"], P["body_h"])
        keys = [tuple(map(int, k.split(","))) for k in policy]
        frames, prev = 0, False
        self.last_move = None

        def tick(ix, jh):
            nonlocal frames, prev
            step(b, g, P, ix, jh and not prev, jh)
            prev = jh
            frames += 1
            if self._hazard(b):
                return "X"
            if self.goal_r and overlap(body_rect(b), self.goal_r):
                return "G"
            return None

        def settle_x(dx):
            stop = b.vx * b.vx / (2.0 * P["run_accel"])
            if abs(dx) <= 1:
                return 0
            if dx > 0:
                return 1 if (b.vx <= 0 or stop < dx - 1) else 0
            return -1 if (b.vx >= 0 or stop < -dx - 1) else 0

        while frames < max_frames:
            if not grounded(b, g):
                r = tick(0, False)
                if r:
                    return (r, frames if r == "G" else (b.x, b.y))
                continue
            node = self.node_of(b)
            if node is None:
                r = tick(0, False)
                if r:
                    return (r, frames if r == "G" else (b.x, b.y))
                continue
            key = f"{node[0]},{node[1]}"
            if key not in policy:     # landed somewhere the plan never stands: the engine bot would wander
                return ("stuck", (b.x, b.y))
            target, steer = node[0] * 16 + 8, False
            t = 0
            while not ((abs(target - (b.x + b.rx)) <= 1 and b.vx == 0) or t > 180):
                r = tick(settle_x(target - (b.x + b.rx)), False)
                t += 1
                if r:
                    return (r, frames if r == "G" else (b.x, b.y))
                if not grounded(b, g) or (not steer and self.node_of(b) != node):
                    break
            if steer or not grounded(b, g) or self.node_of(b) != node:
                if steer and t > 180:
                    return ("stuck", (b.x, b.y))
                continue
            self.last_move = key
            for n_, ix, jh in policy[key]["m"]:
                for _ in range(int(n_)):
                    r = tick(int(ix), bool(jh))
                    if r:
                        return (r, frames if r == "G" else (b.x, b.y))
        return ("stuck", (b.x, b.y))

    def replay_spawns(self):
        """Feet positions the bot (and a player) starts from: the level start and every lantern (respawn points)."""
        out = [(self.start_node()[0] * 16 + 8, self.start_node()[1] * 16)]
        out += [(tx * 16 + 8, (ty + 1) * 16) for tx, ty in self.checks]
        return out

    def macros(self):
        out = [[[1, 0, 0]]]                             # settle in place (no-op)
        for d in (-1, 1):
            out.append([[10, d, 0]])                    # step / walk off a ledge
        for hold in JUMP_HOLDS:                         # straight up (one-way platforms overhead)
            out.append([[hold, 0, 1]])
        for d in (-1, 1):
            for run in RUN_UPS:
                for hold in JUMP_HOLDS:
                    m = ([[run, d, 0]] if run else []) + [[hold, d, 1]]
                    out.append(m + [[40, d, 0]])        # keep steering
                    out.append(m + [[40, 0, 0]])        # let go after the jump button: shorter landing
        return out

    def edges(self, node):
        """All distinct outcomes from a node: {end: (frames, macro, margin, coins)}; margin = start offsets (of 5,
        -4..+4 px) that reach the same end — 5 is forgiving, 1 means pixel-precise. Every macro is simulated once;
        the margin is only measured for the fastest macros to each end until a forgiving one is found."""
        by_end = {}
        for mac in self.macros()[1:]:
            end, frames, coins = self.run_macro(node, mac)
            if end is None or end == node:
                continue
            by_end.setdefault(end, []).append((frames, mac, coins))
        best = {}
        for end, cands in by_end.items():
            cands.sort(key=lambda c: c[0])
            allcoins = set().union(*(c[2] for c in cands))
            pick = None
            for frames, mac, _c in cands[:6]:
                margin = 1 + sum(1 for dx in (-4, -2, 2, 4) if self.run_macro(node, mac, dx)[0] == end)
                if pick is None or (margin >= 3 and pick[2] < 3):
                    pick = (frames, mac, margin)
                if margin >= 3:
                    break
            best[end] = (pick[0], pick[1], pick[2], allcoins)
        return best

    def analyse(self):
        """Reachability graph from the start, the route to the goal, the next-move policy for every reachable node
        (for the in-engine bot), coins reachable, softlocks."""
        s = self.start_node()
        graph, todo, seen = {}, [s], {s}
        while todo:
            n = todo.pop()
            graph[n] = self.edges(n)
            for e in graph[n]:
                if e != "G" and e not in seen:
                    seen.add(e)
                    todo.append(e)
        # reverse Dijkstra from the goal: robust edges (margin >= 3) cost frames, fragile ones are penalised. Then the
        # route bot is replayed closed-loop from the start and every lantern; a move that fails from where the bot
        # really stands is banned and the policy re-planned (a few rounds).
        banned = set()
        for _round in range(10):
            dist, nxt = self._plan(graph, banned)
            policy = {f"{n[0]},{n[1]}": {"m": v[1], "to": (v[0] if v[0] == "G" else f"{v[0][0]},{v[0][1]}")}
                      for n, v in nxt.items() if n != "G"}
            fails = []
            for f in self.replay_spawns():
                res, _w = self.bot_replay(policy, f)
                if res != "G" and self.last_move:
                    fails.append(self.last_move)
            if not fails:
                break
            new = {(k, policy[k]["to"]) for k in fails if k in policy} - banned
            if not new:
                break
            banned |= new
        return self._result(s, graph, dist, nxt)

    def _plan(self, graph, banned=()):
        rev = {}
        for n, es in graph.items():
            for e, (fr, mac, margin, _c) in es.items():
                ek = e if e == "G" else f"{e[0]},{e[1]}"
                pen = 20000 if (f"{n[0]},{n[1]}", ek) in banned else 0
                rev.setdefault(e, []).append((n, fr + (0 if margin >= 3 else 240) + pen, mac, margin))
        dist, nxt = {"G": 0}, {}
        pq = [(0, "G")]
        while pq:
            d, n = heapq.heappop(pq)
            if d > dist.get(n, 1e18):
                continue
            for (p, c, mac, margin) in rev.get(n, []):
                nd = d + c
                if nd < dist.get(p, 1e18):
                    dist[p] = nd
                    nxt[p] = (n, mac, margin)
                    heapq.heappush(pq, (nd, p))
        return dist, nxt

    def _result(self, s, graph, dist, nxt):
        route, n, guard = [], s, 0
        while n in nxt and n != "G" and guard < 500:
            e, mac, margin = nxt[n]
            route.append({"from": n, "to": e, "macro": mac, "margin": margin, "frames": graph[n][e][0]})
            n = e
            guard += 1
        coins_ok = set()
        for n, es in graph.items():
            for e, (_f, _m, _mg, cs) in es.items():
                if e == "G" or e in dist:
                    coins_ok |= cs
        softlocks = [n for n in graph if n not in dist]
        policy = {f"{n[0]},{n[1]}": {"m": v[1], "to": (v[0] if v[0] == "G" else f"{v[0][0]},{v[0][1]}")}
                  for n, v in nxt.items() if n != "G"}
        return {"start": s, "graph": graph, "route": route, "reached_goal": bool(route) and route[-1]["to"] == "G",
                "coins_ok": coins_ok, "softlocks": softlocks, "policy": policy, "nodes": len(graph)}


def level_metrics(lv, P, a=None):
    L = Level(lv, P)
    a = a or L.analyse()
    route = a["route"]
    jumps = sum(1 for e in route if any(seg[2] for seg in e["macro"]))
    fragile = sum(1 for e in route if e["margin"] < 3)
    precision = sum(5 - e["margin"] for e in route)
    frames = sum(e["frames"] for e in route)
    # checkpoint spacing along the route: replay the route and note the frame each lantern is first touched
    cp_rects = {c: (c[0] * 16, c[1] * 16 - 16, 16, 32) for c in L.checks}
    touched, t0 = {}, 0
    for e in route:
        tr = []
        L.run_macro(e["from"], e["macro"], trace=tr)
        for i, r in enumerate(tr):
            for c, cr in cp_rects.items():
                if c not in touched and overlap(r, cr):
                    touched[c] = t0 + i
        t0 += e["frames"]
    cuts = sorted(touched.values())
    segs = [b - a for a, b in zip([0] + cuts, cuts + [frames])]
    near = lambda x, y: any(abs(x - e["from"][0]) <= 2 for e in route)
    enemies = len(L.enemies)
    hazards = sum(1 for (x, y, w, h) in L.spikes if near(x // 16, y // 16))
    gaps = _gaps(L)
    diff = round(jumps * 0.5 + precision * 0.5 + fragile * 3 + enemies * 1.5 + hazards * 1.0 + max(gaps or [0]) * 1.5, 1)
    return {"cp_missed": [c for c in L.checks if c not in touched], "par_s": round(frames / 60, 1), "jumps": jumps, "fragile": fragile, "precision": precision,
            "enemies": enemies, "spikes": len(L.spikes), "coins": len(L.coins), "checkpoints": len(L.checks),
            "max_gap": max(gaps or [0]), "segments_s": [round(s / 60, 1) for s in segs], "difficulty": diff,
            "width": L.g.w, "height": L.g.h, "nodes": a["nodes"]}


def _gaps(L):
    """Widths of pits (columns with no ground at all) along the level."""
    out, run = [], 0
    for tx in range(L.g.w):
        col = [L.g.at(tx, ty) for ty in range(L.g.h)]
        if not any(c in (SOLID, ONEWAY) for c in col):
            run += 1
        elif run:
            out.append(run)
            run = 0
    return out


def check_levels(levels, P, rep, analyses=None):
    analyses = analyses or [Level(lv, P).analyse() for lv in levels]
    mets = []
    for lv, a in zip(levels, analyses):
        L = Level(lv, P)
        n = lv.get("name", "?")
        rep.check(f"{n}: 起点 P、终点 G 各一个", sum(r.count("P") for r in lv["layout"]) == 1 and sum(r.count("G") for r in lv["layout"]) == 1)
        rep.check(f"{n}: 终点可达（按角色真实跳跃模拟）", a["reached_goal"], f"{a['nodes']} 个落脚点")
        rep.check(f"{n}: 不会卡死（每个能到的落脚点都还能走到终点）", not a["softlocks"],
                  ", ".join(f"{x},{y}" for x, y in a["softlocks"][:6]))
        miss = [c for c in L.coins if c not in a["coins_ok"]]
        rep.check(f"{n}: 萤火虫全部可收集", not miss, ", ".join(f"{x},{y}" for x, y in miss[:6]))
        m = level_metrics(lv, P, a)
        rep.check(f"{n}: 存档灯笼都在通关路线上", not m["cp_missed"], ", ".join(f"{x},{y}" for x, y in m["cp_missed"]))
        rep.check(f"{n}: 存档点间隔 ≤ 25 秒（{m['segments_s']}）", max(m["segments_s"]) <= 25)
        rep.check(f"{n}: 通关路线没有像素级跳跃（容错 ≥ 3/5）", m["fragile"] == 0, f"{m['fragile']} 处")
        bad = []
        for f in L.replay_spawns():
            res, where = L.bot_replay(a["policy"], f)
            if res != "G":
                bad.append(f"从 {f[0]},{f[1]} 出发{'掉落/受伤' if res == 'X' else '卡住'}于 {where[0]},{where[1]}")
        rep.check(f"{n}: 机器人按路线实跑能通关（起点和每个存档点都试）", not bad, "；".join(bad[:3]))
        mets.append(m)
    if len(mets) >= 2:
        d = [m["difficulty"] for m in mets]
        rep.check(f"难度逐关上升：{d}", all(d[i] <= d[i + 1] for i in range(len(d) - 1)))
    return mets


# ---------------------------------------------------------------- level generator (beats on a ground line)

BEATS = {   # name: (first intensity it appears at, weight). A section = one challenge beat + a short rest.
    "step_up": (0, 1.0), "step_down": (0, 0.8), "gap": (0, 1.4), "coin_arc": (0, 0.4), "pillar": (1, 0.8),
    "walker": (1, 1.0), "spikes": (2, 1.0), "stairs": (2, 0.7), "platforms": (3, 1.2), "flyer": (4, 0.9),
    "walker_pair": (4, 0.6), "spike_gap": (5, 1.0),
}


class _Gen:
    def __init__(self, rng, H, lim):
        self.rng, self.H, self.lim = rng, H, lim
        self.cols = []        # per column: {"ground": row or None, "extra": {row: char}}
        self.ground = H - 4

    def col(self, ground="same", extra=None):
        self.cols.append({"ground": self.ground if ground == "same" else ground, "extra": dict(extra or {})})

    def flat(self, n, extra_fn=None):
        for i in range(n):
            self.col(extra=extra_fn(i) if extra_fn else None)

    def pit(self, n, extra_fn=None):
        for i in range(n):
            self.col(ground=None, extra=extra_fn(i) if extra_fn else None)

    def _clamp_ground(self, g):
        return max(5, min(self.H - 2, g))

    def beat(self, name, k):
        r, lim = self.rng, self.lim
        g = self.ground
        ri = lambda a, b: int(r.integers(a, b + 1))
        if name == "step_up":
            dh = ri(1, 1 if k < 2 else min(lim["step"], 2 if k < 5 else 3))
            ng = self._clamp_ground(g - dh)
            if ng == g:
                ng = self._clamp_ground(g + dh)
            self.ground = ng
            self.flat(ri(3, 4))
        elif name == "step_down":
            self.ground = self._clamp_ground(g + ri(1, 3))
            if self.ground == g:
                self.ground = self._clamp_ground(g - 1)
            self.flat(ri(3, 4))
        elif name == "gap":
            w = ri(1, 1) if k < 2 else ri(1, 2) if k < 4 else ri(2, lim["gap"])
            mid = w // 2
            self.pit(w, lambda i: {g - 2: "o"} if i == mid else None)
            if k >= 3 and r.random() < 0.5:
                self.ground = self._clamp_ground(g + int(r.choice([-1, 1])))
            self.flat(3)
        elif name == "coin_arc":
            n = ri(4, 5)
            self.flat(n, lambda i: {g - 2 - (1 if 0 < i < n - 1 else 0): "o"})
        elif name == "pillar":
            h = 1 if k < 3 else ri(1, min(2, lim["step"]))
            self.flat(2)
            self.flat(2, lambda i: {g - j: "#" for j in range(1, h + 1)})
            self.flat(3)
        elif name == "walker":
            n = ri(6, 8)
            self.flat(n, lambda i: {g - 1: "w"} if i == n - 3 else None)
        elif name == "walker_pair":
            n = ri(9, 11)
            self.flat(n, lambda i: {g - 1: "w"} if i in (3, n - 3) else None)
        elif name == "spikes":
            w = 1 if k < 4 else ri(1, 2) if k < 6 else ri(2, min(3, lim["gap"]))
            self.flat(2)
            self.flat(w, lambda i: {g - 1: "^"})
            self.flat(3, lambda i: {g - 3: "o"} if i == 0 and w >= 2 else None)
        elif name == "stairs":   # floating one-way steps up to a higher ledge
            n = ri(2, 3)
            top = self._clamp_ground(g - 2 * n)
            n = max(1, (g - top) // 2)
            self.flat(1)
            for j in range(n):
                self.flat(2, lambda i, j=j: {g - 2 * (j + 1): "="})
            self.ground = g - 2 * n
            self.flat(3, lambda i: {self.ground - 2: "o"} if i == 1 else None)
        elif name == "platforms":   # a pit crossed on one-way stepping stones
            n = ri(2, 3) if k < 6 else ri(3, 4)
            hop = ri(1, 2) if k < 5 else ri(2, min(3, lim["gap"]))
            for j in range(n):
                hh = ri(1, 2) if k < 5 else ri(1, min(3, lim["step"]))
                self.pit(hop)
                self.pit(3, lambda i, hh=hh, j=j: {g - hh: "=", **({g - hh - 2: "o"} if i == 1 else {})})
            self.pit(hop)
            self.flat(3)
        elif name == "flyer":
            w = ri(2, min(3, lim["gap"]))
            self.flat(2)
            self.pit(w, lambda i: {g - 4: "f"} if i == w // 2 else None)
            self.flat(3)
        elif name == "spike_gap":   # pit, a narrow ledge, a spike, then safe ground
            self.pit(ri(2, min(3, lim["gap"])))
            self.flat(2)
            self.flat(1, lambda i: {g - 1: "^"})
            self.flat(3)

    def checkpoint(self):
        self.flat(1)
        self.col(extra={self.ground - 1: "C"})
        self.flat(2)

    def render(self):
        W = len(self.cols)
        rows = [["."] * W for _ in range(self.H)]
        for x, c in enumerate(self.cols):
            if c["ground"] is not None:
                for y in range(c["ground"], self.H):
                    rows[y][x] = "#"
            for y, ch in c["extra"].items():
                if 0 <= y < self.H:
                    rows[y][x] = ch
        return ["".join(r) for r in rows]


def generate_level(name, seed, pacing, P, H=14, legend=None, checkpoint_every=3, npc=None):
    """pacing: intensity per section (0 = tutorial ... 8 = hard). Each section is a challenge beat picked by intensity
    (new mechanics are favoured right where they unlock) and a short rest; a lantern checkpoint after every
    `checkpoint_every` sections."""
    m = movement_metrics(P)
    lim = {"step": max(1, min(3, m["max_step_tiles"])), "gap": max(1, min(4, m["max_gap_tiles"]))}
    legend = dict(legend or {"w": "slime", "f": "bat"})
    rng = np.random.default_rng(seed)
    G = _Gen(rng, H, lim)
    G.flat(2)
    G.col(extra={G.ground - 1: "P"})
    G.flat(4)
    if npc:      # someone to talk to on the starting ledge, three steps ahead of the hero
        G.cols[5]["extra"][G.ground - 1] = "K"
        legend["K"] = {"npc": npc.get("sprite", "keeper"), "dialogue": npc.get("dialogue", "")}
    last = None
    for si, k in enumerate(pacing):
        pool = [(b, w * (2.0 if lo >= k - 1 else 1.0)) for b, (lo, w) in BEATS.items() if lo <= k and b != last]
        names, ws = [b for b, _ in pool], np.array([w for _, w in pool])
        last = str(rng.choice(names, p=ws / ws.sum()))
        G.beat(last, k)
        if k >= 3 and rng.random() < 0.5:     # harder sections chain a second challenge before the rest
            second = [b for b in names if b != last]
            G.beat(str(rng.choice(second)), k)
        rest = int(rng.integers(3, 6))
        if rng.random() < 0.35:
            gg = G.ground
            G.flat(rest, lambda i: {gg - 2 - (1 if 0 < i < rest - 1 else 0): "o"} if 0 < i < rest - 1 else None)
        else:
            G.flat(rest)
        if (si + 1) % checkpoint_every == 0 and si < len(pacing) - 1:
            G.checkpoint()
    G.flat(3)
    G.col(extra={G.ground - 1: "G"})
    G.flat(3)
    return {"name": name, "legend": legend, "layout": G.render()}


def generate_levels(specs, P, tries=12):
    """specs: [{name, seed, pacing}] -> levels that pass every check and get harder level by level; a level's seed is
    re-rolled when a check fails or it comes out easier than the one before."""
    out, notes, prev_d = [], [], -1.0
    for sp in specs:
        best = None
        for t in range(tries):
            lv = generate_level(sp["name"], sp.get("seed", 1) * 101 + t, sp["pacing"], P, sp.get("height", 14), sp.get("legend"),
                                npc=sp.get("npc"))
            lv.update({k: v for k, v in sp.items() if k in ("title", "title_en", "theme", "music", "intro", "kit")})
            a = Level(lv, P).analyse()
            rep = Report("x")
            m = check_levels([lv], P, rep, [a])[0]
            ok = rep.passed and m["difficulty"] >= prev_d
            if ok:
                best = (lv, a, m)
                notes.append(f"{sp['name']}: 第 {t + 1} 次生成通过（难度 {m['difficulty']}）")
                break
            if best is None or (rep.passed and not best[2].get("_ok")):
                best = (lv, a, dict(m, _ok=rep.passed))
        prev_d = best[2]["difficulty"]
        out.append(best[:2])
    return out, notes


# ---------------------------------------------------------------- docs + export

def player_params(project):
    from .design import load_all
    for d in load_all(project):
        for t in d["data"]:
            if t["table"] == "player":
                for r in t["rows"]:
                    if r.get("id") == "player":
                        r = dict(r)
                        if "speed" in r and "run_speed" not in r:   # DATA-PLAYER calls the run speed "speed"
                            r["run_speed"] = r["speed"]
                        return dict(DEFAULT_PLAYER, **r)
    return dict(DEFAULT_PLAYER)


def levels_of(project):
    from .design import load_all
    for d in load_all(project):
        for t in d["data"]:
            if t["table"] == "levels":
                rows = t["rows"]
                return rows["levels"] if isinstance(rows, dict) else rows
    return []


def route_trace(lv, a, P):
    """Feet positions [x, y] for every 60 Hz frame of the planned route (the studio's in-browser replay)."""
    L = Level(lv, P)
    pts = []
    for e in a["route"]:
        tr = []
        L.run_macro(e["from"], e["macro"], trace=tr)
        pts += [[r[0] + r[2] // 2, r[1] + r[3]] for r in tr]
    return pts


def write_routes(project, levels, analyses, P):
    """data/routes.json: per level, the next move from every reachable standing spot (the in-engine bot's policy),
    and data/movement.json: the jump numbers the engine test compares against."""
    gd = WORKSHOP / "projects" / project / "godot" / "data"
    out = {"levels": []}
    for lv, a in zip(levels, analyses):
        out["levels"].append({"name": lv["name"], "start": f"{a['start'][0]},{a['start'][1]}", "policy": a["policy"],
                              "route_frames": sum(e["frames"] for e in a["route"]), "trace": route_trace(lv, a, P)})
    write_json(gd / "routes.json", out)
    m = movement_metrics(P)
    write_json(gd / "movement.json", {"full_jump_px": m["full_jump_px"], "frames_to_apex": m["frames_to_apex"],
                                      "hop_px": m["hop_px"], "run_jump_px": m["run_jump_px"],
                                      "coyote_frames": m["coyote_frames"], "buffer_frames": m["buffer_frames"]})
    return gd / "routes.json"


def write_levels_doc(project, levels, mets, pacing_note=""):
    from .design import ddir
    p = ddir(project) / "level" / "level-platform.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    clean = [{k: v for k, v in lv.items() if k in ("name", "title", "title_en", "theme", "music", "intro", "kit", "legend", "layout")}
             for lv in levels]
    rows = "\n".join(f"| {lv.get('title', lv['name'])} | {m['width']}×{m['height']} | {m['par_s']} 秒 | {m['jumps']} | "
                     f"{m['max_gap']} 格 | {m['enemies']} | {m['spikes']} | {m['coins']} | {m['checkpoints']} | {m['difficulty']} |"
                     for lv, m in zip(levels, mets))
    block = "```data table=levels mode=raw\n" + json.dumps({"levels": clean}, ensure_ascii=False, indent=1) + "\n```"
    p.write_text(f"""---
id: LEVEL-PLATFORM
type: level
title: 关卡
status: review
owner: Claude
links: [CORE-LOOP, SYS-MOVEMENT, DATA-ENEMIES]
refs: [Celeste, Super Mario Bros., Shovel Knight]
---

# 关卡

## 概述

共 {len(levels)} 关，由 `platformer_levels` 按难度节奏生成（种子可复现）。每关都用主角的真实跳跃参数（[[SYS-MOVEMENT]]）模拟过：终点可达、不会卡死、萤火虫都拿得到、通关路线上没有像素级跳跃、两个存档灯笼之间不超过 25 秒。{pacing_note}

## 节奏

难度分 = 跳跃 ×0.5 + 精度要求 ×0.5 + 像素级跳跃 ×3 + 敌人 ×1.5 + 路线旁尖刺 ×1 + 最宽沟 ×1.5，逐关上升（[[CORE-LOOP]]）。

| 关卡 | 尺寸 | 参考用时 | 跳跃 | 最宽沟 | 敌人 | 尖刺 | 萤火虫 | 存档点 | 难度分 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
{rows}

## 图例

`#` 地面、`=` 单向平台（可从下方跳上）、`^` 尖刺、`o` 萤火虫、`P` 起点、`C` 存档灯笼、`G` 终点神龛；图例里的字母是敌人（见 [[DATA-ENEMIES]]）。

## 关卡数据

{block}
""")
    return p


def preview_levels(project, levels, analyses=None, out_name="level_platform.png"):
    """Schematic preview: tiles, entities and the planned route."""
    from PIL import Image, ImageDraw
    col = {"#": (62, 39, 49), "=": (184, 111, 80), "^": (192, 203, 220), "o": (254, 231, 97), "P": (44, 232, 245),
           "C": (247, 118, 34), "G": (254, 174, 52)}
    imgs = []
    for i, lv in enumerate(levels):
        H, W = len(lv["layout"]), max(len(r) for r in lv["layout"])
        s = 4
        im = Image.new("RGB", (W * s, H * s + 10), (24, 20, 37))
        d = ImageDraw.Draw(im)
        for y, row in enumerate(lv["layout"]):
            for x, c in enumerate(row):
                lg = lv.get("legend", {})
                cc = col.get(c, ((99, 199, 77) if isinstance(lg.get(c), dict) else (228, 59, 68)) if c in lg else None)
                if cc:
                    d.rectangle([x * s, y * s + 10, x * s + s - 1, y * s + s - 1 + 10], fill=cc)
        if analyses:
            pts = [(e["from"][0] * s + s // 2, e["from"][1] * s + 10 - 2) for e in analyses[i]["route"]]
            if len(pts) > 1:
                d.line(pts, fill=(99, 199, 77), width=1)
        d.text((2, 0), lv.get("title", lv["name"]), fill=(234, 212, 170))
        imgs.append(im)
    W = max(i.width for i in imgs)
    board = Image.new("RGB", (W, sum(i.height + 4 for i in imgs)), (24, 20, 37))
    y = 0
    for im in imgs:
        board.paste(im, (0, y))
        y += im.height + 4
    out = WORKSHOP / "projects" / project / "review" / out_name
    out.parent.mkdir(parents=True, exist_ok=True)
    board = board.resize((board.width * 2, board.height * 2), Image.NEAREST)
    board.save(out)
    return out


# ---------------------------------------------------------------- tools

@tool("movement_check", "Platformer feel check: simulate the player's jump/run from the DATA-PLAYER numbers (same "
      "integer-pixel physics as the engine) and compare jump height, time to apex, variable-jump range, run-jump "
      "distance, acceleration, coyote time and jump buffer against Celeste-derived bands. Writes the BAL-MOVEMENT doc.",
      {"project": PROJ})
def t_movement_check(args):
    from .design import ddir
    project = args.get("project", "ember_crypt")
    P = player_params(project)
    m, ref, rows, rep = movement_check(P)
    p = ddir(project) / "balance" / "bal-movement.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    table = "\n".join(f"| {r['label']} | {r['value']} | {r['low']}–{r['high']} | {r['celeste']} | {'达标' if r['ok'] else '超出'} |" for r in rows)
    p.write_text(f"""---
id: BAL-MOVEMENT
type: balance
title: 手感参数对标
status: review
owner: Claude
links: [SYS-MOVEMENT]
refs: [Celeste]
---

# 手感参数对标

## 目标

跳跃和奔跑的手感落在 Celeste 一类精确平台跳跃的区间里：跳得够高但不飘，起步和刹车快，松开跳跃键能明显跳低，离开平台边缘和提前按跳都有宽容时间（[[SYS-MOVEMENT]]）。

## 公式

用和引擎完全相同的整数像素物理（60 帧/秒）逐帧模拟：满跳 = 一直按住跳跃键；轻点跳 = 只按 1 帧；助跑跳远 = 满速奔跑后起跳并一直按住方向。长度按角色身高（{P['body_h']} 像素）折算后再和 Celeste（身高 11 像素）比较。

## 参数

| 指标 | 本作 | 合格区间 | Celeste | 结论 |
| --- | --- | --- | --- | --- |
{table}

关卡设计上限（留了安全余量）：最高台阶 {m['max_step_tiles']} 格，最宽沟 {m['max_gap_tiles']} 格。

Celeste 数值来源：官方公开的 Player.cs（NoelFB/Celeste）。
""")
    return {"metrics": m, "celeste": ref, "doc": str(p), "check": rep.dict(), "check_text": rep.text()}


@tool("platformer_levels", "Generate side-view platformer levels by pacing (intensity per section), simulate every "
      "jump with the real movement numbers (goal reachable, no softlock, all fireflies collectable, no pixel-perfect "
      "jumps on the route, checkpoint spacing, rising difficulty), write the LEVEL-PLATFORM doc, the bot's route "
      "policy (godot/data/routes.json) and a preview (review/level_platform.png).",
      {"project": PROJ, "levels": {"type": "array", "description": "[{name, title, title_en?, seed, pacing: [ints], theme?, music?, "
                                                    "intro? (dialogue id played at level start), npc? {sprite, dialogue} "
                                                    "(stands on the starting ledge)}]"},
       "check_only": {"type": "boolean", "default": False, "description": "re-check the levels already in the doc"}})
def t_platformer_levels(args):
    project = args.get("project", "ember_crypt")
    P = player_params(project)
    rep = Report(f"platformer:{project}")
    notes = []
    if args.get("check_only"):
        levels = levels_of(project)
        analyses = [Level(lv, P).analyse() for lv in levels]
    else:
        specs = args.get("levels") or [{"name": "level_1", "seed": 1, "pacing": [0, 0, 1, 1, 2, 2, 2, 3]},
                                       {"name": "level_2", "seed": 2, "pacing": [1, 2, 3, 3, 4, 4, 5, 5]},
                                       {"name": "level_3", "seed": 3, "pacing": [3, 4, 5, 5, 6, 6, 7, 7]}]
        made, notes = generate_levels(specs, P)
        levels, analyses = [m[0] for m in made], [m[1] for m in made]
    mets = check_levels(levels, P, rep, analyses)
    doc = None if args.get("check_only") else write_levels_doc(project, levels, mets)
    routes = write_routes(project, levels, analyses, P)
    prev = preview_levels(project, levels, analyses)
    return {"levels": [{"name": lv["name"], **m} for lv, m in zip(levels, mets)], "doc": str(doc) if doc else None,
            "routes": str(routes), "preview": str(prev), "notes": notes, "check": rep.dict(), "check_text": rep.text()}
