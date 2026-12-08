// Playtest bot (SYS-SCORE acceptance): the skilled autopilot rides 30 s on several seeds without falling,
// grabbing ore and the odd gem along the way. Runs headless in Node; the browser's ?bot=1 uses the same policy.
import { CartSim, botPlay } from "../game/cart.js";

export async function run() {
  const SECONDS = 30;
  const runs = [];
  let ok = true;
  for (const seed of [1, 7, 42]) {
    const s = new CartSim(seed);
    let n = 0;
    while (!s.dead && n++ < SECONDS * 60) s.step(botPlay(s));
    const alive = !s.dead;
    const gotOre = (s.picked.ore || 0) + (s.picked.gem || 0) > 0;
    ok = ok && alive && gotOre;
    runs.push({ seed, alive, seconds: +(n / 60).toFixed(1), distance: s.distance, score: s.score,
                ore: s.picked.ore || 0, gems: s.picked.gem || 0 });
  }
  return { ok, won: ok, bot: "botPlay", seconds: SECONDS, runs };
}
