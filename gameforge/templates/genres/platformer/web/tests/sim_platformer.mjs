// Experiment entry (SYS-QA, forge experiment_run): the route bot plays every level, no browser. The levels and the
// physics have no randomness, so the seed drives a "human slip" model instead: on each tick, with probability
// config.slip (default 0.02), the bot's input is replaced by 1–config.slip_ticks (default 6) ticks of doing nothing —
// a late jump, a hesitation. That turns the one deterministic route into a spread of runs an experiment can measure.
// Result fields: won (0/1), levels (cleared), deaths, hits, time (seconds of game time), slips.
import { Data } from "../core/data.js";
import { rng } from "../core/engine.js";
import { LevelSim, levels } from "../game/sim.js";
import { Bot } from "../game/bot.js";

export function run(config = {}, seed = 1) {
  const slip = config.slip ?? 0.02, slipTicks = config.slip_ticks ?? 6, R = rng(seed);
  const stats = { deaths: 0, damage_taken: 0, kills: 0, stomps: 0, fireflies: 0 };
  const bot = new Bot(Data);
  let ticks = 0, cleared = 0, slips = 0, idle = 0, stuck = false;
  for (const [i, lv] of levels(Data).entries()) {
    const s = new LevelSim(Data, lv, i, stats), d0 = stats.deaths;
    bot.attach(s);
    let seen = 0;
    while (!s.done) {
      let inp = bot.input();
      if (idle > 0) { idle--; inp = { x: 0, jump: false, pressed: false }; }
      else if (R() < slip) { idle = 1 + Math.floor(R() * slipTicks); slips++; }
      s.tick(inp);
      for (; seen < s.events.length; seen++) bot.onEvent(s.events[seen]);
      if (s.ticks > 90 * 60 || stats.deaths - d0 > 10) { stuck = true; break; }
    }
    ticks += s.ticks;
    if (stuck) break;
    cleared++;
  }
  return { won: !stuck && cleared === levels(Data).length ? 1 : 0, levels: cleared, deaths: stats.deaths,
           hits: stats.damage_taken, time: Math.round(ticks / 6) / 10, slips };
}
