// SYS-SCORE: ore pickup and score, ore placement, speed by distance, and restarting from the game-over screen.
import { Engine, H } from "../core/engine.js";
import { Input } from "../core/input.js";
import { CartSim, Track, params, botHold } from "../game/cart.js";
import { RunScene } from "../game/boot.js";

export function test_tables_loaded(t) {
  const P = params();
  t.ok(P.ores.ore?.value > 0 && P.ores.gem?.value > P.ores.ore.value, "ore and gem values (gem worth more)");
  t.ok(typeof P.dist_points === "number" && typeof P.speed_ramp_px === "number", "score and speed ramp params");
}

export function test_opening_row_is_collected(t) {
  const s = new CartSim(1);
  const row = s.track.ores.filter((o) => o.x < 300);
  t.eq(row.length, 5, "five ores on the opening stretch");
  while (s.x < 300) s.step(false);
  t.eq(s.picked.ore, 5, "rolling along the lower rail picks them all up");
  t.eq(s.orePoints, 5 * s.P.ores.ore.value, "ore points");
  t.eq(s.score, s.distance * s.P.dist_points + s.orePoints, "score = distance × dist_points + ore points");
}

export function test_ore_counts_once(t) {
  const s = new CartSim(1);
  let picks = 0;
  while (s.x < 300) { s.step(false); picks += s.events.filter((e) => e.pick).length; }
  for (let i = 0; i < 30; i++) s.step(false);
  t.eq(picks, 5, "five pick events, no repeats");
  t.eq(s.track.ores.filter((o) => o.taken).length, 5, "five ores marked taken");
}

export function test_high_lane_needs_the_magnet(t) {
  const s = new CartSim(3);
  const o = s.track.ores.find((r) => r.lane === "high");
  t.ok(!!o, "a top-lane ore exists");
  while (s.x < o.x + 20 && !s.dead) s.step(botHold(s));
  t.ok(o.taken, "hanging from the bridge collects the top-lane ore");
  const low = new CartSim(3), lo = low.track.ores.find((r) => r.lane === "high");
  while (!low.dead && low.x < lo.x + 20) low.step(false);
  t.ok(!lo.taken, "a cart that never uses the magnet cannot reach it");
}

export function test_ore_placement_is_fair(t) {
  for (const seed of [1, 2, 3, 99]) {
    const tr = new Track(seed);
    tr.ensure(20000);
    const lows = tr.ores.filter((o) => o.lane === "low"), highs = tr.ores.filter((o) => o.lane === "high");
    const gems = tr.ores.filter((o) => o.kind === "gem");
    t.ok(lows.every((o) => tr.lowUnder(o.x - 1, o.x + 1)), `seed ${seed}: every low-lane ore sits over solid rail`);
    t.ok(highs.every((o) => tr.highAt(o.x)), `seed ${seed}: every top-lane ore hangs under a bridge`);
    t.ok(gems.length > 5 && gems.every((o) => tr.gaps.some((g) => g.x0 - o.x === tr.P.gem_offset)), `seed ${seed}: gems sit on a gap's lip (${gems.length})`);
  }
}

export function test_speed_grows_with_distance(t) {
  const s = new CartSim(1), P = s.P;
  let last = 0, mono = true;
  for (let i = 0; i < 600; i++) { s.step(botHold(s)); if (s.speed < last) mono = false; last = s.speed; }
  t.ok(!s.dead && mono, "speed never drops");
  t.ok(s.speed > P.speed0 && s.speed < P.speed_max, "faster than the start, below the cap after 10 s");
  const far = new CartSim(1);
  far.x = P.speed_ramp_px + 10; far.step(false);
  t.eq(far.speed, P.speed_max, "top speed once past speed_ramp_px");
}

export function test_space_restarts_after_game_over(t) {
  Input.bot = null;
  const run = new RunScene(1);
  Engine.go(run);
  run.sim.state = "air"; run.sim.y = H + 1;
  run.tick();
  t.ok(run.over > 0 && run.sim.dead, "falling out of the screen ends the run");
  Input._key("Space", true); run.tick(); Input.endTick(); Input._key("Space", false);
  t.ok(Engine.scene === run, "Space right after the fall is ignored (no accidental restart)");
  for (let i = 0; i < 30; i++) run.tick();
  Input._key("Space", true); run.tick(); Input.endTick(); Input._key("Space", false);
  t.ok(Engine.scene !== run && Engine.scene instanceof RunScene, "Space on the results screen starts a new run");
  t.eq(Engine.scene.sim.score, 0, "the new run starts at zero");
}
