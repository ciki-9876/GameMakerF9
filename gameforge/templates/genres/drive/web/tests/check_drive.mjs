// QA gates for the driving genre (the studio's 关卡 and 数值 gates call these through tests/run.mjs check):
//  关卡: the road is long enough to need fuel stops (driving past every loot point runs dry before the camp)
//        and a player who stops at the loot points reaches the camp.
//  数值: arriving with 5%–60% fuel when scavenging (tension without starving), a loot point refuels at least 20 s of driving.
import { Data } from "../core/data.js";
import { rules, simulateTrip } from "../game/logic.js";

export function check() {
  const R = rules(Data), road = { length: 3000, spacing: R.loot_every * 8 };
  const good = simulateTrip(R, { ...road, policy: "scavenge" }), lazy = simulateTrip(R, { ...road, policy: "ignore" });
  const bad = [];
  if (!good.arrived) bad.push(`停下搜刮也开不到营地（开了 ${good.distance} 米）`);
  if (lazy.arrived) bad.push("不搜刮也能开到，补给没有意义");
  const out = [{ gate: "关卡", ok: !bad.length, detail: bad.join("；") || `搜刮能到营地（${good.seconds} 秒，物资 ${good.loot}），不搜刮会在 ${lazy.distance} 米处没油` }];
  const nb = [], perLoot = R.loot_fuel / (R.burn_idle + R.burn_throttle * 0.6);
  if (good.arrived && (good.fuel < 0.05 || good.fuel > 0.6)) nb.push(`到达时剩油 ${Math.round(good.fuel * 100)}%，目标 5%–60%`);
  if (perLoot < 20) nb.push(`一个物资点只够开 ${Math.round(perLoot)} 秒`);
  out.push({ gate: "数值", ok: !nb.length, detail: (nb.length ? nb.join("；") + "。" : "") + `到达剩油 ${Math.round(good.fuel * 100)}%，一个物资点够开 ${Math.round(perLoot)} 秒` });
  return out;
}
