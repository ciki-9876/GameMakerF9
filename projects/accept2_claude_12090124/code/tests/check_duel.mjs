// QA gates for card battles (the studio's 关卡 and 数值 gates call these through tests/run.mjs check):
//  关卡: at least three fights in order, every enemy and card exists, enemies have an action pattern, the last fight
//        has a boss, enemy HP rises over the run, the starting deck has at least eight cards.
//  数值: the smart bot wins 40%–95% of 40 runs, the random bot wins at least 20 points less, fights take 2–8 turns.
import { Data } from "../core/data.js";
import { fights, rules } from "../game/cards.js";
import { winRate } from "../game/bot.js";

export function check() {
  const out = [], bad = [], F = fights(Data), R = rules(Data);
  if (F.length < 3) bad.push(`只有 ${F.length} 场战斗`);
  const hpOf = (f) => (f.enemies || []).reduce((a, id) => a + (Data.row("enemies", id).hp || 0), 0);
  for (const f of F) {
    if (!(f.enemies || []).length) bad.push(`${f.id}: 没有敌人`);
    for (const id of f.enemies || []) {
      const E = Data.row("enemies", id);
      if (!E.id) bad.push(`${f.id}: 敌人 ${id} 不存在`);
      else if (!(E.pattern || []).length) bad.push(`${id}: 没有行动表`);
    }
  }
  const last = F[F.length - 1];
  if (last && !(last.enemies || []).some((id) => Data.row("enemies", id).boss)) bad.push("最后一场没有首领");
  for (let i = 1; i < F.length; i++) if (hpOf(F[i]) < hpOf(F[i - 1]) * 0.8) bad.push(`${F[i].id}: 敌人总血量比上一场少太多`);
  for (const id of R.deck || []) if (!Data.row("cards", id).id) bad.push(`起始牌 ${id} 不存在`);
  if ((R.deck || []).length < 8) bad.push(`起始牌组只有 ${(R.deck || []).length} 张`);
  out.push({ gate: "关卡", ok: !bad.length, detail: bad.length ? bad.join("；") : `${F.length} 场战斗，敌人总血量 ${F.map(hpOf).join(" → ")}，最后一场是首领` });

  const s = winRate(Data, "smart", 40), r = winRate(Data, "random", 40), nb = [];
  if (s.rate < 0.4) nb.push(`聪明机器人胜率 ${pct(s.rate)}，太难`);
  if (s.rate > 0.95) nb.push(`聪明机器人胜率 ${pct(s.rate)}，太简单`);
  if (s.rate - r.rate < 0.2) nb.push(`随机出牌胜率 ${pct(r.rate)}，和聪明打法差距不够`);
  if (s.turnsPerFight < 2 || s.turnsPerFight > 8) nb.push(`每场平均 ${s.turnsPerFight.toFixed(1)} 回合`);
  out.push({ gate: "数值", ok: !nb.length, detail: (nb.length ? nb.join("；") + "。" : "") +
    `聪明机器人胜率 ${pct(s.rate)}（平均打到第 ${s.floor.toFixed(1)} 场），随机出牌 ${pct(r.rate)}，每场 ${s.turnsPerFight.toFixed(1)} 回合` });
  return out;
}
const pct = (v) => Math.round(v * 100) + "%";
