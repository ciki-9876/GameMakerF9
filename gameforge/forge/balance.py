"""Balance tools: closed-form combat formulas + Monte-Carlo encounter/run simulation by player skill profile, reading
the numbers straight from the design docs' data tables. Writes the BAL-CURVES doc (formulas, parameters, results,
verdicts against targets) and a chart (review/balance.png)."""
import json
import math
from pathlib import Path

import numpy as np

from .core import WORKSHOP, Report
from .tools import tool, PROJ

SKILLS = {   # reaction time (s) mean/sd, swing accuracy, dodge execution, contact avoidance
    "新手": {"react": (0.48, 0.12), "acc": 0.55, "dodge": 0.55, "avoid": 0.45},
    "普通": {"react": (0.33, 0.08), "acc": 0.72, "dodge": 0.75, "avoid": 0.65},
    "熟练": {"react": (0.24, 0.05), "acc": 0.88, "dodge": 0.92, "avoid": 0.85},
}
TARGETS = {"ttk_normal": (0.6, 2.0), "ttk_melee": (1.0, 3.0), "ttk_boss": (3.0, 12.0),
           "meta_runs": (6, 15),
           "win": {"新手": (0.05, 0.4), "普通": (0.6, 0.9), "熟练": (0.95, 1.0)}}   # roguelite norm: novices rarely win run 1


def tables(project):
    from .design import load_all
    out = {}
    for d in load_all(project):
        for t in d["data"]:
            if t["table"] in ("enemies", "player", "upgrades"):
                out[t["table"]] = {r["id"]: r for r in t["rows"]}
            if t["table"] == "meta":
                out["meta"] = t["rows"]
            if t["table"] == "rooms":
                out["rooms"] = t["rows"]["rooms"] if isinstance(t["rows"], dict) else t["rows"]
    return out


def encounter(pl, en, skill, rng, max_t=60.0):
    """Simulate one player vs one enemy. Returns (time_to_kill, damage_taken)."""
    hp, t, taken = en["hp"], 0.0, 0
    dmg, cd = pl["attack_damage"], pl["attack_cooldown"]
    S = SKILLS[skill]
    ai = en["ai"]
    t += 1.0 * 16 / max(en["speed"], 1) if ai != "flyer" else 0.6        # closing distance (~1 tile)
    while hp > 0 and t < max_t:
        if ai == "melee":
            W, R = en.get("windup", .4), en.get("recover", .5)
            react = max(0.08, rng.normal(*S["react"]))
            if not (react < W and rng.random() < S["dodge"]):
                taken += en.get("attack_damage", 1)
                t += pl["invuln_time"] * .5
            swings = int(R / cd) + 1
            for _ in range(swings):
                if rng.random() < S["acc"]:
                    hp -= dmg
                    if hp <= 0:
                        break
            t += W + 0.15 + R + 0.3        # windup + strike + recover + re-approach
        elif ai == "hopper":
            I = en.get("hop_interval", .9)
            swings = max(1, int((I - .3) / cd))
            for _ in range(swings):
                if rng.random() < S["acc"]:
                    hp -= dmg
                    if hp <= 0:
                        break
            if hp > 0 and rng.random() > S["avoid"]:
                taken += en.get("contact_damage", 1)
            t += I
        else:  # flyer: erratic, lower accuracy, contact risk per pass
            if rng.random() < S["acc"] * .7:
                hp -= dmg
            elif rng.random() > S["avoid"] + .1:
                taken += en.get("contact_damage", 1)
            t += 0.55
    return t, taken


def run_sim(project, n=2000, seed=1):
    T = tables(project)
    pl, ens = T["player"]["player"], T["enemies"]
    rooms = T.get("rooms", [])
    rng = np.random.default_rng(seed)
    per_enemy = {}
    for eid, en in ens.items():
        per_enemy[eid] = {}
        for sk in SKILLS:
            r = np.array([encounter(pl, en, sk, rng) for _ in range(400)])
            per_enemy[eid][sk] = {"ttk": float(r[:, 0].mean()), "ttk_p90": float(np.percentile(r[:, 0], 90)),
                                  "dmg": float(r[:, 1].mean())}
    runs = {}
    room_dmg = {sk: np.zeros(len(rooms)) for sk in SKILLS}
    for sk in SKILLS:
        wins, deaths_at, times = 0, np.zeros(len(rooms) + 1), []
        for k in range(n):
            won, cleared, kills, tt, dmg = sim_run(pl, ens, rooms, sk, rng)
            room_dmg[sk][:len(dmg)] += dmg
            if won:
                wins += 1
                times.append(tt)
            else:
                deaths_at[cleared] += 1
        runs[sk] = {"win": wins / n, "deaths_by_room": (deaths_at / n).round(3).tolist(),
                    "run_time": float(np.mean(times)) if times else None}
        room_dmg[sk] = (room_dmg[sk] / n).round(2).tolist()
    meta = meta_sim(pl, ens, rooms, T, rng, n=max(200, n // 4)) if T.get("upgrades") and T.get("meta") else None
    return {"per_enemy": per_enemy, "runs": runs, "room_dmg": room_dmg, "rooms": [r["name"] for r in rooms],
            "player": pl, "enemies": ens, "meta": meta}


def sim_run(pl, ens, rooms, sk, rng):
    """One full run. Returns (won, rooms_cleared, kills, time, damage per room)."""
    hp, mhp, tt, kills, dmg_rooms = pl["max_hp"], pl["max_hp"], 0.0, 0, []
    for ri, room in enumerate(rooms):
        ids = [room["legend"][c] for row in room["layout"] for c in row if c in room.get("legend", {}) and room["legend"][c] in ens]
        taken, rt = 0, 0.0
        for i, eid in enumerate(ids):
            tk, dm = encounter(pl, ens[eid], sk, rng)
            pressure = 1 + 0.2 * max(0, len(ids) - 1 - i)            # more enemies alive = more risk
            taken += dm * pressure if rng.random() < .5 else dm * (pressure - (pressure - 1) * .5)
            rt += tk
            hd = ens[eid].get("drops", {}).get("heart")
            if hd:
                hp = min(mhp, hp + int(rng.integers(hd[0], hd[1] + 1)))
        taken = int(round(taken))
        if any(c == "C" for row in room["layout"] for c in row) and rng.random() < .5:
            hp = min(mhp, hp + 1)      # chest heart 0-1
        hp -= taken
        dmg_rooms.append(taken)
        tt += rt + 6.0
        if hp <= 0:
            kills += len(ids) // 2
            return False, ri, kills, tt, np.array(dmg_rooms + [0] * (len(rooms) - len(dmg_rooms)))
        kills += len(ids)
    return True, len(rooms), kills, tt, np.array(dmg_rooms)


def apply_upgrades(pl, ups, levels):
    """Same rule as Meta.apply in Godot: mul first, then add, per level."""
    c = dict(pl)
    for uid, n in levels.items():
        u = ups[uid]
        for k, v in u.get("mul", {}).items():
            c[k] = c.get(k, 0) * v ** n
        for k, v in u.get("add", {}).items():
            c[k] = c.get(k, 0) + v * n
    return c


def meta_sim(pl, ens, rooms, T, rng, n=300, campaigns=200):
    """Meta progression curve (SYS-META): a novice plays runs, banks shards, buys the cheapest affordable upgrade.
    Returns runs needed to max every upgrade, and the novice win rate once maxed."""
    ups, M = T["upgrades"], T["meta"]
    need = []
    for _ in range(campaigns):
        shards, lv, r = 0, {u: 0 for u in ups}, 0
        while any(lv[u] < len(ups[u]["costs"]) for u in ups) and r < 60:
            r += 1
            won, cleared, kills, _, _ = sim_run(apply_upgrades(pl, ups, lv), ens, rooms, "新手", rng)
            shards += int(cleared * M["shards_per_room"] + kills * M["shards_per_kill"] + (M["shards_win"] if won else 0))
            while True:
                cand = sorted((ups[u]["costs"][lv[u]], u) for u in ups if lv[u] < len(ups[u]["costs"]))
                if not cand or cand[0][0] > shards:
                    break
                shards -= cand[0][0]
                lv[cand[0][1]] += 1
        need.append(r)
    full = apply_upgrades(pl, ups, {u: len(ups[u]["costs"]) for u in ups})
    win = sum(sim_run(full, ens, rooms, "新手", rng)[0] for _ in range(n)) / n
    return {"runs_to_max": float(np.median(need)), "runs_p10_p90": [float(np.percentile(need, 10)), float(np.percentile(need, 90))],
            "novice_win_maxed": win, "total_cost": sum(sum(u["costs"]) for u in ups.values())}


def verdicts(res):
    rep = Report("balance")
    for eid, d in res["per_enemy"].items():
        en = res["enemies"][eid]
        lo, hi = TARGETS["ttk_boss"] if en["hp"] >= 8 else (TARGETS["ttk_melee"] if en["ai"] == "melee" else TARGETS["ttk_normal"])
        v = d["普通"]["ttk"]
        rep.check(f"{eid} 击杀时间（普通玩家）在 {lo}–{hi} 秒", lo <= v <= hi, f"{v:.2f} 秒")
    for sk, (lo, hi) in TARGETS["win"].items():
        w = res["runs"][sk]["win"]
        rep.check(f"{sk}玩家通关率在 {lo:.0%}–{hi:.0%}", lo <= w <= hi, f"{w:.0%}")
    m = res.get("meta")
    if m:
        lo, hi = TARGETS["meta_runs"]
        rep.check(f"新手买满局外升级需要 {lo}–{hi} 局", lo <= m["runs_to_max"] <= hi, f"中位 {m['runs_to_max']:.0f} 局")
        base = res["runs"]["新手"]["win"]
        rep.check("买满后新手通关率在基线 +15% 到 75% 之间", base + .15 <= m["novice_win_maxed"] <= .75,
                  f"{base:.0%} → {m['novice_win_maxed']:.0%}")
    return rep


def suggest(res):
    s = []
    w = res["runs"]
    if w["普通"]["win"] < TARGETS["win"]["普通"][0]:
        worst = int(np.argmax(w["普通"]["deaths_by_room"]))
        s.append(f"普通玩家通关率偏低，死亡集中在第 {worst + 1} 个房间（{res['rooms'][worst]}）：降低该房预算 1–2，或主角生命 +1。")
    if w["新手"]["win"] < TARGETS["win"]["新手"][0]:
        worst = int(np.argmax(w["新手"]["deaths_by_room"]))
        s.append(f"新手几乎无法通关，死亡集中在第 {worst + 1} 个房间（{res['rooms'][worst]}）：在中段房间加宝箱（回血），或把骷髅前摇再加 0.05 秒。")
    if w["熟练"]["win"] < TARGETS["win"]["熟练"][0]:
        s.append("熟练玩家也会死：检查最终房间的伤害（骷髅守卫 attack_damage 或 windup 太短）。")
    if w["新手"]["win"] > TARGETS["win"]["新手"][1]:
        s.append("新手通关率过高，难度不足：最后两个房间预算各 +1。")
    for eid, d in res["per_enemy"].items():
        hi = TARGETS["ttk_melee"][1] if res["enemies"][eid]["ai"] == "melee" else TARGETS["ttk_normal"][1]
        if eid != "brute" and d["普通"]["ttk"] > hi:
            s.append(f"{eid} 太肉（{d['普通']['ttk']:.1f} 秒）：hp -1 或缩短 recover 让玩家更好惩罚。")
        if eid != "brute" and d["普通"]["ttk"] < TARGETS["ttk_normal"][0]:
            s.append(f"{eid} 太脆（{d['普通']['ttk']:.1f} 秒）：hp +1。")
    m = res.get("meta")
    if m:
        if m["runs_to_max"] < TARGETS["meta_runs"][0]:
            s.append(f"局外升级买得太快（{m['runs_to_max']:.0f} 局）：提高后几级价格，或降低每间房的碎片。")
        if m["runs_to_max"] > TARGETS["meta_runs"][1]:
            s.append(f"局外升级太慢（{m['runs_to_max']:.0f} 局）：降低价格或提高每间房的碎片。")
        if m["novice_win_maxed"] > .75:
            s.append("买满升级后新手太容易通关：减弱体魄/锋刃每级效果。")
        if m["novice_win_maxed"] < res["runs"]["新手"]["win"] + .15:
            s.append("局外升级对新手帮助太小：体魄多一级或锋刃每级 ×0.85。")
    return s or ["各项指标都在目标区间内，暂不需要调整。"]


def chart(res, path):
    from PIL import Image, ImageDraw
    W, H, pad = 720, 300, 48
    img = Image.new("RGB", (W, H), (250, 248, 244))
    d = ImageDraw.Draw(img)
    cols = {"新手": (190, 74, 47), "普通": (18, 78, 137), "熟练": (62, 137, 72)}
    rooms = res["rooms"]
    # left: expected damage per room (lines), right: win rate bars
    lw = 440
    mx = max(max(v) for v in res["room_dmg"].values()) or 1
    d.text((pad, 10), "Expected damage taken per room", fill=(40, 40, 40))
    for i, r in enumerate(rooms):
        x = pad + i * (lw - pad) / max(1, len(rooms) - 1)
        d.line([(x, H - pad), (x, pad)], fill=(225, 222, 215))
        d.text((x - 14, H - pad + 6), r[:8], fill=(90, 90, 90))
    for sk, v in res["room_dmg"].items():
        pts = [(pad + i * (lw - pad) / max(1, len(v) - 1), H - pad - (y / mx) * (H - 2 * pad)) for i, y in enumerate(v)]
        d.line(pts, fill=cols[sk], width=3)
        for p in pts:
            d.ellipse([p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3], fill=cols[sk])
    d.text((pad - 30, pad - 4), f"{mx:.1f}", fill=(90, 90, 90))
    d.text((pad - 30, H - pad - 6), "0", fill=(90, 90, 90))
    bx = lw + 50
    d.text((bx, 10), "Run win rate", fill=(40, 40, 40))
    for i, (sk, rr) in enumerate(res["runs"].items()):
        y = pad + i * 70
        wv = rr["win"]
        d.rectangle([bx, y, bx + 200 * wv, y + 34], fill=cols[sk])
        lab = {"新手": "novice", "普通": "average", "熟练": "expert"}[sk]
        d.text((bx, y + 38), f"{lab} {wv:.0%}", fill=(40, 40, 40))
    img.save(path)
    return path


@tool("balance_sim", "Run the combat/economy balance model from the design docs' tables (player, enemies, rooms): time-to-kill "
      "and damage per enemy by skill (novice/average/expert), expected damage per room, run win rate; checks targets, "
      "suggests changes, writes the BAL-CURVES doc and review/balance.png.", {"project": PROJ, "n": {"type": "integer", "default": 2000}})
def balance_sim(args):
    project = args.get("project", "ember_crypt")
    res = run_sim(project, args.get("n", 2000))
    rep = verdicts(res)
    sug = suggest(res)
    png = chart(res, WORKSHOP / "projects" / project / "review" / "balance.png")
    pl = res["player"]
    dps = pl["attack_damage"] / pl["attack_cooldown"]
    rows_e = "\n".join(f"| {eid} | {e['hp']} | {e.get('attack_damage', e.get('contact_damage', 0))} | {e['hp'] / dps:.2f} | "
                       f"{res['per_enemy'][eid]['新手']['ttk']:.2f} / {res['per_enemy'][eid]['普通']['ttk']:.2f} / {res['per_enemy'][eid]['熟练']['ttk']:.2f} | "
                       f"{res['per_enemy'][eid]['新手']['dmg']:.2f} / {res['per_enemy'][eid]['普通']['dmg']:.2f} / {res['per_enemy'][eid]['熟练']['dmg']:.2f} |"
                       for eid, e in res["enemies"].items())
    rows_r = "\n".join(f"| {r} | " + " | ".join(f"{res['room_dmg'][sk][i]:.2f}" for sk in SKILLS) + " |" for i, r in enumerate(res["rooms"]))
    rows_w = "\n".join(f"| {sk} | {rr['win']:.0%} | {TARGETS['win'][sk][0]:.0%}–{TARGETS['win'][sk][1]:.0%} | "
                       f"{(rr['run_time'] or 0) / 60:.1f} 分钟 |" for sk, rr in res["runs"].items())
    doc = f"""---
id: BAL-CURVES
type: balance
title: 数值模型
status: review
owner: Claude
links: [SYS-COMBAT, DATA-PLAYER, DATA-ENEMIES, LEVEL-ROOMS, SYS-META, DATA-UPGRADES]
refs: [Vampire Survivors, Brotato, Enter the Gungeon]
---

# 数值模型

## 目标

普通玩家第一次能通关的概率 60%–90%，新手 5%–40%（肉鸽常态：新手首局很少通关），熟练 95% 以上；接触型敌人 0.6–2 秒击杀，近战敌人 1–3 秒（含一次读前摇和惩罚），骷髅守卫 3–12 秒。目标与规则见 [[SYS-COMBAT]]。

## 公式

- 主角理论 DPS = 伤害 / 攻击冷却 = {pl['attack_damage']} / {pl['attack_cooldown']} = {dps:.2f}
- 理论击杀时间 = 敌人生命 / DPS；实际击杀时间由模拟给出（含接近、前摇、命中率）。
- 近战敌人一次出手的命中概率 = 1 − P(反应时间 < 前摇) × 闪避成功率。
- 惩罚窗口挥刀次数 = ⌊硬直 / 攻击冷却⌋ + 1。
- 房间压力：同时存活的敌人每多 1 个，受伤期望 ×1.2。

## 参数

数据来自 [[DATA-PLAYER]]、[[DATA-ENEMIES]]、[[LEVEL-ROOMS]]，玩家水平假设：

| 水平 | 反应时间（秒） | 命中率 | 闪避成功 | 躲接触 |
| --- | --- | --- | --- | --- |
""" + "\n".join(f"| {k} | {v['react'][0]}±{v['react'][1]} | {v['acc']:.0%} | {v['dodge']:.0%} | {v['avoid']:.0%} |" for k, v in SKILLS.items()) + f"""

## 模拟结果

每个敌人 400 次单挑，每种水平 {args.get('n', 2000)} 局完整流程。图：`review/balance.png`。

| 敌人 | 生命 | 伤害 | 理论击杀（秒） | 实际击杀 新手/普通/熟练（秒） | 每次交锋受伤 新手/普通/熟练 |
| --- | --- | --- | --- | --- | --- |
{rows_e}

| 房间 | 新手受伤 | 普通受伤 | 熟练受伤 |
| --- | --- | --- | --- |
{rows_r}

| 水平 | 通关率 | 目标 | 平均通关时长 |
| --- | --- | --- | --- |
{rows_w}
""" + (f"""
局外成长（[[SYS-META]]，新手每局结束后买最便宜的可买升级，模拟 200 次）：买满 {res['meta']['total_cost']} 碎片的全部升级中位需要 {res['meta']['runs_to_max']:.0f} 局（10%–90%：{res['meta']['runs_p10_p90'][0]:.0f}–{res['meta']['runs_p10_p90'][1]:.0f} 局），买满后新手通关率 {res['meta']['novice_win_maxed']:.0%}（基线 {res['runs']['新手']['win']:.0%}）。
""" if res.get("meta") else "") + f"""
## 结论与建议

""" + "\n".join(f"- {x}" for x in sug) + "\n\n校验：\n\n```\n" + rep.text() + "\n```\n"
    p = WORKSHOP / "projects" / project / "design" / "balance" / "bal-curves.md"
    p.write_text(doc)
    return {"runs": res["runs"], "per_enemy": res["per_enemy"], "meta": res.get("meta"), "suggestions": sug, "doc": str(p), "chart": str(png),
            "check": rep.dict(), "check_text": rep.text()}
