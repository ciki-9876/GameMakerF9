// QA gates for card battles on a cave map (the studio's 关卡 and 数值 gates call these through tests/run.mjs check):
//  关卡: the map rows end in a single boss row, every fight's enemies and every starting card exist, enemies have an
//        action pattern, elites are harder than the normal fights of their tier, tier 2 is harder than tier 1, maps from
//        many seeds are connected, the starting deck has at least eight cards.
//  数值: the smart bot wins 40%–95% of 40 runs, the random bot wins at least 20 points less, fights take 2–8 turns,
//        a won run goes through 3 to 7 fights.
import { Data } from "../core/data.js";
import { fights, rules, Run } from "../game/cards.js";
import { winRate } from "../game/bot.js";

export function check() {
  const out = [], bad = [], F = fights(Data), R = rules(Data), rows = Data.rows("map_rows");
  const hpOf = (f) => (f.enemies || []).reduce((a, id) => a + (Data.row("enemies", id).hp || 0), 0);
  const avg = (a) => a.length ? a.reduce((x, f) => x + hpOf(f), 0) / a.length : 0;
  for (const f of F) {
    if (!(f.enemies || []).length) bad.push(`${f.id}: 没有敌人`);
    for (const id of f.enemies || []) {
      const E = Data.row("enemies", id);
      if (!E.id) bad.push(`${f.id}: 敌人 ${id} 不存在`);
      else if (!(E.pattern || []).length) bad.push(`${id}: 没有行动表`);
    }
  }
  const of = (kind, tier) => F.filter((f) => (f.kind || "fight") === kind && (tier == null || f.tier === tier));
  if (!of("boss").length || !of("boss").every((f) => f.enemies.some((id) => Data.row("enemies", id).boss))) bad.push("没有带首领的首领战");
  for (const tier of [1, 2]) {
    if (rows.some((r) => r.tier === tier && r.kinds?.fight) && !of("fight", tier).length) bad.push(`${tier} 档没有普通战斗`);
    if (rows.some((r) => r.tier === tier && r.kinds?.elite) && !of("elite", tier).length) bad.push(`${tier} 档没有精英战斗`);
    if (of("elite", tier).length && avg(of("elite", tier)) <= avg(of("fight", tier))) bad.push(`${tier} 档精英不比普通战斗难`);
  }
  if (avg(of("fight", 2)) <= avg(of("fight", 1))) bad.push("2 档普通战斗不比 1 档难");
  if (rows.length < 5) bad.push(`地图只有 ${rows.length} 层`);
  const last = [...rows].sort((a, b) => a.n - b.n).pop();
  if (!last || last.nodes !== 1 || Object.keys(last.kinds || {}).join() !== "boss") bad.push("地图最后一层不是唯一的首领房");
  for (let s = 1; s <= 30 && !bad.length; s++) {
    const M = new Run(Data, s * 31).map;
    for (let r = 1; r < M.length; r++) for (const n of M[r]) if (!M[r - 1].some((p) => p.next.includes(n.col))) { bad.push(`种子 ${s * 31}: 第 ${r + 1} 层有走不到的房间`); break; }
  }
  for (const id of R.deck || []) if (!Data.row("cards", id).id) bad.push(`起始牌 ${id} 不存在`);
  if ((R.deck || []).length < 8) bad.push(`起始牌组只有 ${(R.deck || []).length} 张`);
  out.push({ gate: "关卡", ok: !bad.length, detail: bad.length ? bad.join("；") :
    `${rows.length} 层地图，${F.length} 种战斗；敌人总血量 1 档 ${Math.round(avg(of("fight", 1)))}/精英 ${Math.round(avg(of("elite", 1)))}，2 档 ${Math.round(avg(of("fight", 2)))}/精英 ${Math.round(avg(of("elite", 2)))}，首领 ${Math.round(avg(of("boss")))}` });

  const s = winRate(Data, "smart", 40), r = winRate(Data, "random", 40), nb = [];
  if (s.rate < 0.4) nb.push(`聪明机器人胜率 ${pct(s.rate)}，太难`);
  if (s.rate > 0.95) nb.push(`聪明机器人胜率 ${pct(s.rate)}，太简单`);
  if (s.rate - r.rate < 0.2) nb.push(`随机出牌胜率 ${pct(r.rate)}，和聪明打法差距不够`);
  if (s.turnsPerFight < 2 || s.turnsPerFight > 8) nb.push(`每场平均 ${s.turnsPerFight.toFixed(1)} 回合`);
  if (s.rate > 0 && (s.fightsPerWin < 3 || s.fightsPerWin > 7)) nb.push(`通关一局平均 ${s.fightsPerWin.toFixed(1)} 场战斗`);
  out.push({ gate: "数值", ok: !nb.length, detail: (nb.length ? nb.join("；") + "。" : "") +
    `聪明机器人胜率 ${pct(s.rate)}（平均走到第 ${s.floor.toFixed(1)} 层，通关一局 ${s.fightsPerWin.toFixed(1)} 场战斗），随机选路随机出牌 ${pct(r.rate)}，每场 ${s.turnsPerFight.toFixed(1)} 回合` });
  return out;
}
const pct = (v) => Math.round(v * 100) + "%";
