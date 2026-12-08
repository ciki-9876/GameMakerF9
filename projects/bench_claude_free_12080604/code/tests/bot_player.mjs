// Playing bot (SYS-SCORE): presses late to grab gems, drops early for the low rows. It must survive 40 s on three
// seeds, collect ore, and outscore the "hold under every bridge" autopilot over the same stretch.
import { CartSim, botPlay, botHold } from "../game/cart.js";

const SECONDS = 40;

function play(seed, policy) {
  const s = new CartSim(seed);
  for (let i = 0; i < 60 * SECONDS && !s.dead; i++) s.step(policy(s));
  return { alive: !s.dead, seconds: +(s.ticks / 60).toFixed(1), score: s.score, distance: s.distance, ore: s.picked.ore || 0, gems: s.picked.gem || 0 };
}

export async function run() {
  const runs = [1, 7, 42].map((seed) => ({ seed, bot: play(seed, botPlay), holder: play(seed, botHold).score }));
  const ok = runs.every((r) => r.bot.alive && r.bot.seconds >= 30 && r.bot.ore >= 15 && r.bot.score > r.holder);
  return {
    ok, won: ok, runs,
    events: runs.map((r) => `seed ${r.seed}: ${r.bot.alive ? "alive" : "fell"} ${r.bot.seconds}s, ${r.bot.score} pts ` +
      `(${r.bot.distance} m, ${r.bot.ore} ore, ${r.bot.gems} gems) vs holder ${r.holder}`),
  };
}
