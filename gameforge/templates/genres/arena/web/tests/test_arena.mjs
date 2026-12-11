// Arena rules: the layout is mirror-fair, waves alone stall, a hero tips the lane.
import { Data } from "../core/data.js";
import { rules, LANES, BASE, polyLen, simulateLane } from "../game/logic.js";

export function test_strings(t) {
  for (const k of ["title.name", "hud.team_a", "hud.team_b", "hud.hero", "start.hint"]) t.ok(Data.has(k), `${k} is in the strings table`);
}

export function test_bases_opposite(t) {
  t.eq(BASE.A[0], -BASE.B[0], "bases mirror in x");
  t.eq(BASE.A[1], -BASE.B[1], "bases mirror in z");
}

export function test_waves_stall(t) {
  const r = simulateLane(rules(Data), { length: polyLen(LANES.mid), seconds: 180 });
  t.eq(r.lostA + r.lostB, 0, "no tower falls to minions alone in 3 minutes");
}

export function test_hero_pushes(t) {
  const r = simulateLane(rules(Data), { length: polyLen(LANES.mid), seconds: 300, hero: true });
  t.ok(r.lostB >= 1 && r.front > 0.5, "a hero on mid pushes the front forward and takes a tower");
}
