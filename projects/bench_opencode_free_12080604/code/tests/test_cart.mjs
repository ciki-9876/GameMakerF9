// SYS-CART: track fairness, the magnet, landing, falling into a pit, distance.
import { CartSim, Track, params, botHold } from "../game/cart.js";

export function test_params_loaded(t) {
  const P = params();
  for (const k of ["speed0", "speed_max", "gravity", "pull", "rail_low_y", "rail_high_y", "px_per_m", "gap_min", "lead_margin"])
    t.ok(typeof P[k] === "number", `cart.${k} is a number`);
}

export function test_every_gap_has_a_bridge(t) {
  for (const seed of [1, 2, 3, 99]) {
    const tr = new Track(seed);
    tr.ensure(20000);
    let bad = 0;
    for (const g of tr.gaps) {
      const b = tr.highs.find((h) => h.x0 <= g.x0 - tr.lead && h.x1 >= g.x1);
      if (!b) bad++;
    }
    t.ok(tr.gaps.length > 30, `seed ${seed}: many gaps (${tr.gaps.length})`);
    t.eq(bad, 0, `seed ${seed}: gaps without a bridge starting ${tr.lead}px early`);
  }
}

export function test_no_bridge_over_the_start(t) {
  const tr = new Track(1);
  tr.ensure(2000);
  t.ok(!tr.highAt(20), "no top rail right at the start");
}

export function test_no_input_falls_in_first_gap(t) {
  const s = new CartSim(1);
  const g = s.track.gaps[0];
  let n = 0;
  while (!s.dead && n++ < 3000) s.step(false);
  t.ok(s.dead, "never holding ends the run");
  t.ok(s.x > g.x0 && s.x < g.x1 + 40, `fell at the first gap (x=${Math.round(s.x)}, gap ${g.x0}..${g.x1})`);
}

export function test_holding_under_bridge_clamps_up(t) {
  const s = new CartSim(1);
  const b = s.track.highs[0];
  while (s.x < b.x0 + 2) s.step(false);
  t.eq(s.state, "low", "still on the lower rail before pressing");
  let n = 0;
  while (s.state !== "high" && n++ < 60) s.step(true);
  t.eq(s.state, "high", "the magnet pulls the cart up to the top rail");
  t.ok(n < 30, `rises within half a second (${n} ticks)`);
}

export function test_holding_without_rail_does_nothing(t) {
  const s = new CartSim(1);
  for (let i = 0; i < 30; i++) s.step(true);
  t.eq(s.state, "low", "no top rail overhead: stays on the lower rail");
  t.eq(s.magnet, false, "magnet idle");
}

export function test_release_mid_gap_falls(t) {
  const s = new CartSim(1);
  const g = s.track.gaps[0];
  while (s.x < g.x0 + 10) s.step(botHold(s));
  t.eq(s.state, "high", "hanging over the gap");
  let n = 0;
  while (!s.dead && n++ < 300) s.step(false);
  t.ok(s.dead, "letting go over a gap ends the run");
}

export function test_drops_back_and_lands_after_bridge(t) {
  const s = new CartSim(1);
  const b = s.track.highs[0];
  let landed = false;
  while (s.x < b.x1 + 120 && !s.dead) { s.step(s.x < b.x1); if (s.events.includes("land")) landed = true; }
  t.ok(!s.dead, "survives the first gap");
  t.ok(landed, "lands on the lower rail when the bridge ends");
  t.eq(s.state, "low", "back on the lower rail");
}

export function test_distance_grows_with_travel(t) {
  const s = new CartSim(1);
  for (let i = 0; i < 120; i++) s.step(false);
  t.eq(s.distance, Math.floor(s.x / s.P.px_per_m), "distance is pixels / px_per_m");
  t.ok(s.distance > 5, `rolled a few metres (${s.distance})`);
  t.ok(s.speed > s.P.speed0 && s.speed <= s.P.speed_max, "speeds up within the cap");
}

export function test_bot_survives_30_seconds(t) {
  const s = new CartSim(7);
  let n = 0;
  while (!s.dead && n++ < 1800) s.step(botHold(s));
  t.ok(!s.dead, `autopilot kept riding 30s (x=${Math.round(s.x)})`);
  t.ok(s.distance > 150, `autopilot covered ground (${s.distance} m)`);
}
