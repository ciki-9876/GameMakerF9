// Playtest bot: the autopilot holds the magnet whenever a bridge is overhead and must survive 90 s at rising speed.
import { CartSim, botHold } from "../game/cart.js";

export async function run() {
  const out = [];
  for (const seed of [1, 7, 42]) {
    const s = new CartSim(seed);
    let clamps = 0, lands = 0;
    for (let i = 0; i < 60 * 90 && !s.dead; i++) {
      s.step(botHold(s));
      if (s.events.includes("clamp")) clamps++;
      if (s.events.includes("land")) lands++;
    }
    out.push({ seed, alive: !s.dead, distance: s.distance, clamps, lands, speed: +s.speed.toFixed(2) });
  }
  const ok = out.every((r) => r.alive && r.distance > 100 && r.clamps > 10);
  return { ok, won: ok, runs: out, events: out.map((r) => `seed ${r.seed}: ${r.alive ? "alive" : "fell"} ${r.distance} m, ${r.clamps} clamps`) };
}
