// QA gates for tower defense (the studio's 关卡 and 数值 gates call these through tests/run.mjs --checks):
//  关卡: every map has one road from S to E, enough road, enough buildable grass next to it, waves for every map,
//        every wave enemy exists, the last wave of each map has a boss (leak ≥ 3).
//  数值: the smart bot wins every map; the weak bot (cheapest tower only, no upgrades) loses at least one; total wave
//        HP rises map by map.
import { Data } from "../core/data.js";
import { Game, parseMap, maps, waveSpawns, TILE } from "../game/td.js";
import { playMap } from "../game/bot.js";

export function check() {
  const out = [];
  const bad = [], info = [];
  const hpOf = (m) => Data.rows("waves").filter((w) => w.map === m.id)
    .reduce((a, w) => a + waveSpawns(w).reduce((b, s) => b + (Data.row("enemies", s.id).hp || 0) * (1 + (m.hp_scale || 0) * (w.n - 1)), 0), 0);
  for (const m of maps(Data)) {
    const p = parseMap(m);
    if (!p.ok) { bad.push(`${m.id}: 路没有从 S 连到 E`); continue; }
    let near = 0;
    for (let y = 0; y < p.h; y++) for (let x = 0; x < p.w; x++) {
      if (!p.buildable(x, y)) continue;
      if (p.path.some(([px, py]) => Math.abs(px - x) + Math.abs(py - y) <= 2)) near++;
    }
    const waves = Data.rows("waves").filter((w) => w.map === m.id).sort((a, b) => a.n - b.n);
    if (p.path.length < 20) bad.push(`${m.id}: 路只有 ${p.path.length} 格`);
    if (near < 15) bad.push(`${m.id}: 路边只有 ${near} 格空地`);
    if (!waves.length) bad.push(`${m.id}: 没有波次`);
    for (const w of waves) for (const [id] of w.groups || []) if (!Data.row("enemies", id).id) bad.push(`${w.id}: 敌人 ${id} 不存在`);
    const last = waves[waves.length - 1];
    if (last && !last.groups.some(([id]) => (Data.row("enemies", id).leak || 1) >= 3)) bad.push(`${m.id}: 最后一波没有首领`);
    info.push(`${Data.field(m, "title")} 路 ${p.path.length} 格、空地 ${near}、${waves.length} 波`);
  }
  out.push({ gate: "关卡", ok: !bad.length, detail: bad.length ? bad.join("；") : info.join("；") });

  const smart = maps(Data).map((m, i) => playMap(Game, Data, i, "smart"));
  const weak = maps(Data).map((m, i) => playMap(Game, Data, i, "weak"));
  const hp = maps(Data).map(hpOf);
  const rising = hp.every((v, i) => i === 0 || v >= hp[i - 1]);
  const nb = [];
  if (!smart.every((r) => r.won)) nb.push(`聪明机器人输了 ${smart.filter((r) => !r.won).map((r) => r.map).join("、")}`);
  if (weak.every((r) => r.won)) nb.push("弱机器人也全赢了，缺挑战");
  if (!rising) nb.push(`各图敌人总血量没有逐图上升 ${hp.map(Math.round)}`);
  out.push({ gate: "数值", ok: !nb.length,
             detail: (nb.length ? nb.join("；") + "；" : "") + `聪明机器人剩余生命 ${smart.map((r) => r.lives).join("/")}，弱机器人 ${weak.map((r) => (r.won ? r.lives : "输")).join("/")}，敌人总血量 ${hp.map(Math.round).join("/")}` });
  return out;
}
