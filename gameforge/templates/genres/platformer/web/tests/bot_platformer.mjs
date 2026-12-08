// Playtest bot run (SYS-QA): plays every level in order with the route bot, as a player would (lanterns,
// enemies, respawns), and reports wins, deaths, hits, fireflies and game time. Fails on a timeout or 10+ deaths.
import { Data } from "../core/data.js";
import { LevelSim, levels, totalFireflies } from "../game/sim.js";
import { Bot } from "../game/bot.js";

export async function run() {
  const stats = { deaths: 0, damage_taken: 0, kills: 0, stomps: 0, fireflies: 0 };
  const bot = new Bot(Data), rep = { won: false, levels: 0, per_level: [], events: bot.report.events, stuck: false };
  let ticks = 0;
  for (const [i, lv] of levels(Data).entries()) {
    const s = new LevelSim(Data, lv, i, stats), d0 = stats.deaths;
    bot.attach(s);
    let seen = 0;
    while (!s.done) {
      s.tick(bot.input());
      for (; seen < s.events.length; seen++) {
        const e = s.events[seen];
        bot.onEvent(e);
        if (e.type === "death" && rep.events.length < 30) rep.events.push(`L${i} death (${e.cause}) at ${e.x},${e.y}`);
      }
      if (s.ticks > 90 * 60) { rep.stuck = true; rep.events.push(`level ${i} timed out`); break; }
      if (stats.deaths - d0 > 10) { rep.stuck = true; rep.events.push(`level ${i}: too many deaths`); break; }
    }
    ticks += s.ticks;
    if (rep.stuck) break;
    rep.levels++;
    rep.per_level.push({ level: i, time: Math.round(s.ticks / 6) / 10, deaths: stats.deaths - d0 });
  }
  rep.won = !rep.stuck && rep.levels === levels(Data).length;
  return { ...rep, deaths: stats.deaths, hits: stats.damage_taken, stomps: stats.stomps, waits: bot.report.waits,
    fireflies: `${stats.fireflies}/${totalFireflies(Data)}`, time: Math.round(ticks / 6) / 10, ok: rep.won };
}
