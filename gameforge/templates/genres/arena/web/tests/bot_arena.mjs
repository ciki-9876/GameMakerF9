// Playtest bot (rules level): a hero follows its mid wave for five minutes.
import { Data } from "../core/data.js";
import { rules, LANES, polyLen, simulateLane } from "../game/logic.js";

export async function run() {
  const r = simulateLane(rules(Data), { length: polyLen(LANES.mid), seconds: 300, hero: true });
  return { ok: r.lostB >= 1 && r.lostA === 0, won: r.lostB >= 1, events: [`推掉敌塔 ${r.lostB}，自家掉塔 ${r.lostA}，兵线位置 ${Math.round(r.front * 100)}%`] };
}
