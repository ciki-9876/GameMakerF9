// SYS-SCORE: ore placement is reachable, pickups add up once, and the score formula is distance + ore.
import { CartSim, Track, params, botHold } from "../game/cart.js";

export function test_initial_row_collected(t) {
  const s = new CartSim(1);
  let n = 0;
  while (s.x < 290 && n++ < 400) s.step(false);
  t.ok(!s.dead, "the opening stretch is safe to grab ore on");
  t.eq(s.picked.ore, 5, "the opening row has 5 ore and all are collected");
  t.eq(s.orePoints, 50, "each ore is worth 10");
}

export function test_score_formula(t) {
  const s = new CartSim(1);
  let n = 0;
  while (s.x < 290 && n++ < 400) s.step(false);
  t.eq(s.score, s.distance * s.P.dist_points + s.orePoints, "score = distance*points + ore");
  t.ok(s.score > s.distance, "ore adds to the distance score");
}

export function test_ore_placement(t) {
  const P = params();
  for (const seed of [1, 2, 3, 99]) {
    const tr = new Track(seed);
    tr.ensure(20000);
    let bad = 0, gems = 0, ore = 0;
    for (const o of tr.ores) {
      if (o.lane !== "low" && o.lane !== "high") bad++;
      if (o.kind === "gem") {
        gems++;
        const onLip = tr.gaps.some((g) => Math.abs(o.x - (g.x0 - P.gem_offset)) <= 1);
        if (!onLip || o.lane !== "low") bad++;
      } else ore++;
      if (o.lane === "low" && !tr.lowUnder(o.x - 2, o.x + 2)) bad++;   // never floats over a pit
      if (o.lane === "high" && !tr.highAt(o.x)) bad++;                 // always hangs under a bridge
    }
    t.ok(tr.ores.length > 50, `seed ${seed}: lots of ore (${tr.ores.length})`);
    t.ok(gems > 0, `seed ${seed}: some gems (${gems})`);
    t.ok(ore > 30, `seed ${seed}: plenty of plain ore (${ore})`);
    t.eq(bad, 0, `seed ${seed}: every ore sits on a reachable rail`);
  }
}

export function test_taken_ore_never_recounted(t) {
  const s = new CartSim(3);
  const seen = new Set();
  let dup = 0;
  for (let i = 0; i < 900; i++) {
    s.step(botHold(s));
    for (const e of s.events) {
      if (!e.pick) continue;
      const key = e.x + ":" + e.kind;
      if (seen.has(key)) dup++;
      seen.add(key);
    }
  }
  t.eq(dup, 0, "no ore is scored twice");
  t.eq(s.orePoints, (s.picked.ore || 0) * 10 + (s.picked.gem || 0) * 50, "points match the pickups");
}
