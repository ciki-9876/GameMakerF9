// QA gates for the arena genre (the studio's 关卡 and 数值 gates call these through tests/run.mjs check):
//  关卡: every lane runs from base A to base B, crosses the river, and the two outer lanes are equally long
//        (fair map); jungle camps stay off the lanes.
//  数值: without heroes the waves hold each other (no tower falls in 5 minutes on any lane); a hero on mid takes at
//        least one enemy tower in 5 minutes and loses none (the hero matters, the lane alone does not snowball).
import { Data } from "../core/data.js";
import { rules, LANES, RIVER, CAMPS, BASE, polyLen, distToPoly, simulateLane } from "../game/logic.js";

export function check() {
  const bad = [];
  for (const [k, pts] of Object.entries(LANES)) {
    const [s, e] = [pts[0], pts[pts.length - 1]];
    if (Math.hypot(s[0] - BASE.A[0], s[1] - BASE.A[1]) > 9) bad.push(`${k} 路起点离基地 A 太远`);
    if (Math.hypot(e[0] - BASE.B[0], e[1] - BASE.B[1]) > 9) bad.push(`${k} 路终点离基地 B 太远`);
    if (!pts.some((p) => distToPoly(RIVER, p[0], p[1]) < 3) && !RIVER.some((p) => distToPoly(pts, p[0], p[1]) < 3)) bad.push(`${k} 路不过河`);
    for (const c of CAMPS) if (distToPoly(pts, c[0], c[1]) < 3) bad.push(`野怪营地 ${c} 压在 ${k} 路上`);
  }
  const lt = polyLen(LANES.top), lb = polyLen(LANES.bot);
  if (Math.abs(lt - lb) / Math.max(lt, lb) > 0.05) bad.push(`上下路长度差 ${Math.round(Math.abs(lt - lb))} 米`);
  const out = [{ gate: "关卡", ok: !bad.length, detail: bad.join("；") || `三路都连通两座基地并过河，上路 ${lt.toFixed(0)} 米、中路 ${polyLen(LANES.mid).toFixed(0)} 米、下路 ${lb.toFixed(0)} 米` }];
  const R = rules(Data), nb = [], parts = [];
  for (const [k, pts] of Object.entries(LANES)) {
    const r = simulateLane(R, { length: polyLen(pts) });
    if (r.lostA || r.lostB) nb.push(`${k} 路没有英雄也掉了塔（A ${r.lostA}、B ${r.lostB}）`);
  }
  const h = simulateLane(R, { length: polyLen(LANES.mid), hero: true });
  if (h.lostB < 1) nb.push("英雄在中路 5 分钟推不掉塔");
  if (h.lostA > 0) nb.push("英雄在场还掉了自家的塔");
  parts.push(`无英雄时三路僵持`, `英雄在中路 5 分钟推掉 ${h.lostB} 座塔`);
  out.push({ gate: "数值", ok: !nb.length, detail: (nb.length ? nb.join("；") + "。" : "") + parts.join("，") });
  return out;
}
