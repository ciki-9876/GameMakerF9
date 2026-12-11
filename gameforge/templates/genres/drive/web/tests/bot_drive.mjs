// Playtest bot (rules level): drives a 3 km road at cruise speed and stops at every loot point.
import { Data } from "../core/data.js";
import { rules, simulateTrip } from "../game/logic.js";

export async function run() {
  const R = rules(Data), r = simulateTrip(R, { length: 3000, spacing: R.loot_every * 8 });
  return { ok: r.arrived, won: r.arrived, events: [`${r.distance} 米，${r.seconds} 秒，物资 ${r.loot}，剩油 ${Math.round(r.fuel * 100)}%`] };
}
