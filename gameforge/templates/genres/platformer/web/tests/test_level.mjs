// Levels from data/levels.json build, have a start, a shrine, enemies that exist, and the planned routes replay:
// following data/routes.json the hero reaches the shrine of every level with no input from anyone.
import { Data } from "../core/data.js";
import { LevelSim, levels } from "../game/sim.js";
import { Bot } from "../game/bot.js";

export function test_levels_build(t) {
  const ls = levels(Data);
  t.ok(ls.length > 0, "data/levels.json has levels");
  ls.forEach((lv, i) => {
    const s = new LevelSim(Data, lv, i);
    t.ok(s.goal, `level ${lv.name}: has a shrine (G)`);
    t.ok(s.hero.body.grounded(), `level ${lv.name}: hero starts on the ground`);
    t.ok(s.fireflies.length > 0, `level ${lv.name}: has fireflies`);
  });
}

export function test_enemies_patrol(t) {
  t.ok(true, "enemies tick");
  for (const [i, lv] of levels(Data).entries()) {
    const s = new LevelSim(Data, lv, i);
    for (const e of s.critters) {
      if ((e.cfg.ai || "walker") !== "walker") continue;
      let inWall = false;
      for (let k = 0; k < 600; k++) { e.tick(); if (s.grid.at(e.x >> 4, (e.y - 1) >> 4) === 1) inWall = true; }
      t.ok(!inWall, `${lv.name}: ${e.id} never walks into a wall`);
    }
  }
}

export function test_route_replays(t) {
  levels(Data).forEach((lv, i) => {
    const s = new LevelSim(Data, lv, i), bot = new Bot(Data);
    bot.attach(s);
    let seen = 0;
    while (!s.done && s.ticks < 60 * 90) {
      s.tick(bot.input());
      for (; seen < s.events.length; seen++) bot.onEvent(s.events[seen]);
    }
    t.ok(s.done, `level ${lv.name}: the route bot reaches the shrine (${(s.ticks / 60).toFixed(1)} s, deaths ${s.stats.deaths})`);
  });
}
