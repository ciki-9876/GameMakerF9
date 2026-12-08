// Magnet cart logic (SYS-CART, SYS-SCORE): the two-rail track generator with its ore, and the cart simulation.
// Pure logic: no clock, no DOM, so Node tests and the autopilot run it directly and the browser replays the same steps.
// Numbers come from the "cart", "score" and "ores" tables exported from design/ (godot/data/*.json).
import { Data } from "../core/data.js";
import { H, rng } from "../core/engine.js";

/** All cart and score parameters as { id: value }, plus P.ores = { kind: row }. */
export function params() {
  const P = { ores: {} };
  for (const r of Data.rows("cart")) P[r.id] = r.value;
  for (const r of Data.rows("score")) P[r.id] = r.value;
  for (const r of Data.rows("ores")) P.ores[r.id] = r;
  return P;
}

/** Centre y of an ore lane: low rides just above the lower rail, high hangs under the top rail. */
export const laneY = (P, lane) => (lane === "low" ? P.rail_low_y - P.cart_h / 2 : P.rail_high_y + P.cart_h / 2);

const overlaps = (a, x0, x1) => a.x0 < x1 && x0 < a.x1;

/**
 * Lower rail = solid stretches between gaps; top rail = bridges hung over each gap (and a little before/after it).
 * Ore rows and the odd gem are laid down while generating, deterministically by seed.
 */
export class Track {
  constructor(seed, P = params()) {
    this.P = P;
    this.rand = rng(seed);
    this.lows = [{ x0: -400, x1: P.start_flat }];
    this.highs = [];
    this.gaps = [];
    this.ores = [];                    // { x, lane: low|high, kind, taken }
    this.end = P.start_flat;           // the lower rail is generated up to here
    // horizontal distance a cart needs (at top speed) to rise from the lower rail to the top rail
    const rise = Math.sqrt(Math.max(1, 2 * (P.rail_low_y - P.cart_h - P.rail_high_y)) / P.pull);
    this.lead = Math.ceil(rise * P.speed_max + P.lead_margin);
    this.row(200, 5, "low", "ore");    // a first row on the opening stretch teaches "touch to collect"
  }

  row(x, n, lane, kind) {
    for (let i = 0; i < n; i++) this.ores.push({ x: x + i * this.P.ore_spacing, lane, kind, taken: false });
  }

  difficulty(x) { return Math.min(1, Math.max(0, x / this.P.ramp_px)); }

  /** Generate track until the lower rail reaches x. */
  ensure(x) {
    const P = this.P;
    while (this.end < x) {
      const d = this.difficulty(this.end);
      const g0 = this.end;
      const g1 = g0 + Math.round(P.gap_min + (P.gap_max - P.gap_min) * d + this.rand() * P.gap_var);
      const solid = Math.round(P.solid_max - (P.solid_max - P.solid_min) * d + this.rand() * 40);
      const b0 = g0 - this.lead;
      const b1 = g1 + P.tail_min + Math.round(this.rand() * P.tail_var);
      this.gaps.push({ x0: g0, x1: g1 });
      const last = this.highs[this.highs.length - 1];
      if (last && b0 <= last.x1) last.x1 = Math.max(last.x1, b1);   // nearby bridges merge into one
      else this.highs.push({ x0: b0, x1: b1 });
      this.lows.push({ x0: g1, x1: g1 + solid });
      this.end = g1 + solid;

      // ore placement (SYS-SCORE): gem on the gap's lip, a row under the bridge, a row on the stretch after
      if (this.rand() < P.gem_chance) this.ores.push({ x: g0 - P.gem_offset, lane: "low", kind: "gem", taken: false });
      if (this.rand() < P.high_row_chance) {
        const x0 = g0 + Math.round((g1 - g0) * 0.3);
        const n = Math.floor((b1 - 10 - x0) / P.ore_spacing) + 1;
        if (n >= 1) this.row(x0, n, "high", "ore");
      }
      if (this.rand() < P.low_row_chance) {
        const n = Math.min(P.low_row_max, Math.floor((solid - 60) / P.ore_spacing) + 1);
        if (n >= 1) this.row(g1 + 30, n, "low", "ore");
      }
    }
  }

  /** Drop everything that ended before x (keeps arrays short on long runs). */
  prune(x) {
    this.lows = this.lows.filter((s) => s.x1 >= x);
    this.highs = this.highs.filter((s) => s.x1 >= x);
    this.gaps = this.gaps.filter((g) => g.x1 >= x);
    this.ores = this.ores.filter((o) => o.x >= x);
  }

  /** The first gap whose far edge is still ahead of x. */
  nextGap(x) { return this.gaps.find((g) => g.x1 > x); }
  lowUnder(x0, x1) { return this.lows.some((s) => overlaps(s, x0, x1)); }
  highAt(x) { return this.highs.some((s) => s.x0 <= x && x < s.x1); }
}

/** The cart: x is the world x of its centre, y the top edge. state: low | high | air. */
export class CartSim {
  constructor(seed = 1, P = params()) {
    this.P = P;
    this.track = new Track(seed, P);
    this.x0 = 0;
    this.x = 0;
    this.y = P.rail_low_y - P.cart_h;
    this.vy = 0;
    this.speed = P.speed0;
    this.state = "low";
    this.holding = false;
    this.magnet = false;      // holding and a top rail is overhead (the magnet is pulling)
    this.dead = false;
    this.ticks = 0;
    this.orePoints = 0;
    this.picked = { ore: 0, gem: 0 };
    this.events = [];         // this tick's events: "clamp", "land", "drop", "fall", { pick, x, y, value }
    this.track.ensure(this.x + 800);
  }

  get distance() { return Math.floor((this.x - this.x0) / this.P.px_per_m); }
  get score() { return this.distance * this.P.dist_points + this.orePoints; }
  get bottom() { return this.y + this.P.cart_h; }
  footing() { const h = this.P.cart_w / 2 - 2; return this.track.lowUnder(this.x - h, this.x + h); }

  /** One 1/60 s step; hold = the magnet key (Space) is held. */
  step(hold) {
    this.events = [];
    if (this.dead) return;
    const P = this.P;
    this.ticks++;
    this.speed = P.speed0 + (P.speed_max - P.speed0) * Math.min(1, (this.x - this.x0) / P.speed_ramp_px);
    this.x += this.speed;
    this.track.ensure(this.x + 800);
    if (this.ticks % 600 === 0) this.track.prune(this.x - 400);

    this.holding = hold;
    this.magnet = hold && this.track.highAt(this.x);
    if (this.state === "high" && !this.magnet) { this.state = "air"; this.vy = 0; this.events.push("drop"); }
    if (this.state === "low" && (this.magnet || !this.footing())) this.state = "air";
    if (this.state === "air") this.fly();
    this.collect();
    if (this.y > H) { this.dead = true; this.events.push("fall"); }
  }

  fly() {
    const P = this.P, wasBottom = this.bottom;
    this.vy = Math.max(-P.vmax, Math.min(P.vmax, this.vy + (this.magnet ? -P.pull : P.gravity)));
    this.y += this.vy;
    if (this.magnet && this.y <= P.rail_high_y) {
      this.y = P.rail_high_y; this.vy = 0; this.state = "high"; this.events.push("clamp");
    } else if (this.vy > 0 && wasBottom <= P.rail_low_y && this.bottom >= P.rail_low_y && this.footing()) {
      this.y = P.rail_low_y - P.cart_h; this.vy = 0; this.state = "low"; this.events.push("land");
    }
  }

  /** Pick up every ore the cart's box touches (before the pit check, so a last-frame pickup still counts). */
  collect() {
    const P = this.P, cy = this.y + P.cart_h / 2;
    for (const o of this.track.ores) {
      if (o.taken || o.x > this.x + 20) continue;
      const k = P.ores[o.kind], oy = laneY(P, o.lane), r = (k?.size ?? 7) / 2;
      if (Math.abs(o.x - this.x) < P.cart_w / 2 + r && Math.abs(oy - cy) < P.cart_h / 2 + r) {
        o.taken = true;
        const value = k?.value ?? 0;
        this.orePoints += value;
        this.picked[o.kind] = (this.picked[o.kind] || 0) + 1;
        this.events.push({ pick: o.kind, x: o.x, y: oy, value });
      }
    }
  }
}

/** Naive autopilot: hold whenever there is a top rail overhead (bridges only hang over gaps and their lips). */
export const botHold = (sim) => sim.track.highAt(sim.x);

/** Frames the cart takes to fall from the top rail to the lower one. */
const fallTicks = (P) => Math.ceil(Math.sqrt((2 * (P.rail_low_y - P.cart_h - P.rail_high_y)) / P.gravity));

/**
 * Playing autopilot: stays low as long as it safely can (grabs the gem on the lip, presses just before the gap),
 * hangs on while there is still gap below or top-lane ore just ahead, and drops early to catch the low row after.
 */
export function botPlay(sim) {
  const P = sim.P, t = sim.track, x = sim.x, half = P.cart_w / 2;
  const g = t.nextGap(x - half);
  if (!g) return false;                                              // no gap ahead: stay low and collect
  if (x + half > g.x0 - 2 && x - half < g.x1 + 2) return true;       // over the gap or at its lip: hang on
  if (x + half <= g.x0 - 2) return false;                            // still rolling before the lip: wait for it
  // fully past this gap: drop to the lower rail to catch the ore row, unless the next gap is too close to land
  const nb = t.nextGap(g.x1);
  const safe = !nb || x + fallTicks(P) * sim.speed + P.cart_w < nb.x0 - 4;
  return !safe;
}
