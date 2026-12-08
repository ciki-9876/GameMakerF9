// SYS-MOVEMENT parity and feel: the web PixelBody must reproduce the jump numbers forge/platformer.py measured
// (data/movement.json, checked against the Celeste benchmark), and the assists must work: coyote time, jump
// buffer, variable jump, corner correction, one-way platforms.
import { Data } from "../core/data.js";
import { Grid, PixelBody, playerCfg } from "../game/sim.js";

const flat = (above = 30) => [...Array(above).fill(".".repeat(200)), "#".repeat(200), "#".repeat(200)];

function jump(P, hold, run = 0) {
  const b = new PixelBody(new Grid(flat()), P, 640, 480), ix = run > 0 ? 1 : 0;
  for (let i = 0; i < run; i++) b.step(ix, false, false);
  const x0 = b.x, y0 = b.y;
  let apex = 0, tApex = 0, t = 0;
  for (let f = 0; f < 400; f++) {
    const ev = b.step(ix, f === 0, f < hold);
    t++;
    if (y0 - b.y > apex) { apex = y0 - b.y; tApex = t; }
    if (ev.includes("land")) break;
  }
  return { apex, frames_to_apex: tApex, dx: b.x - x0 };
}

export function test_jump_matches_planner(t) {
  const m = Data.table("movement");
  t.ok(m && m.full_jump_px != null, "data/movement.json present (platformer_levels writes it)");
  if (m?.full_jump_px == null) return;
  const P = playerCfg(Data), full = jump(P, 999), hop = jump(P, 1), run = jump(P, 999, 60);
  t.eq(full.apex, +m.full_jump_px, "full jump height (px)");
  t.eq(full.frames_to_apex, +m.frames_to_apex, "frames to apex");
  t.eq(hop.apex, +m.hop_px, "tap hop height (px)");
  t.eq(run.dx, +m.run_jump_px, "running jump distance (px)");
  t.ok(hop.apex < full.apex * 0.6, "variable jump: a tap is much lower than a held jump");
}

function ledgeWalk(P, after) {
  const rows = flat();
  rows[30] = rows[31] = "#".repeat(40) + ".".repeat(160);
  const b = new PixelBody(new Grid(rows), P, 600, 480);
  let air = 0;
  for (let f = 0; f < 120; f++) {
    const g = b.grounded();
    if (!g) air++;
    const press = air === after && !g;
    if (b.step(1, press, press).includes("jump")) return true;
    if (b.y > 520) return false;
  }
  return false;
}
export function test_coyote_time(t) {
  const P = playerCfg(Data), cf = Math.round(P.coyote_time * 60);
  t.ok(ledgeWalk(P, 2), "jump 2 ticks after running off a ledge still works");
  t.ok(!ledgeWalk(P, cf + 4), `jump ${cf + 4} ticks after leaving the ledge does not`);
}

function buffered(P, early) {
  const g = new Grid(flat());
  const probe = new PixelBody(g, P, 640, 440);
  let land = -1;
  for (let f = 0; f < 120; f++) if (probe.step(0, false, false).includes("land")) { land = f; break; }
  const b = new PixelBody(g, P, 640, 440);
  for (let f = 0; f < land + 4; f++) if (b.step(0, f === land - early, false).includes("jump")) return true;
  return false;
}
export function test_jump_buffer(t) {
  const P = playerCfg(Data), bf = Math.round(P.jump_buffer * 60);
  t.ok(buffered(P, 3), "jump pressed 3 ticks before landing fires on landing");
  t.ok(!buffered(P, bf + 4), `jump pressed ${bf + 4} ticks early is dropped`);
}

function ceilingJump(P, overlap) {
  const rows = flat();
  rows[27] = ".".repeat(41) + "#".repeat(159);
  const bw = P.body_w ?? 10;
  const x = 656 + overlap - 1 - (bw - Math.trunc(bw / 2) - 1);
  const b = new PixelBody(new Grid(rows), P, x, 480);
  let top = b.y - b.h, bonk = false;
  for (let f = 0; f < 60; f++) { const ev = b.step(0, f === 0, true); top = Math.min(top, b.y - b.h); if (ev.includes("bonk")) bonk = true; }
  return { top, bonk };
}
export function test_corner_correction(t) {
  const P = playerCfg(Data), cc = P.corner_correction ?? 4;
  const slip = ceilingJump(P, 2);
  t.ok(!slip.bonk && slip.top < 448, "clipping a ceiling corner by 2 px slides past it");
  t.ok(ceilingJump(P, cc + 2).bonk, `a ${cc + 2} px overlap still bonks`);
}

export function test_one_way_platform(t) {
  const rows = flat();
  rows[28] = ".".repeat(38) + "=====" + ".".repeat(157);
  const b = new PixelBody(new Grid(rows), playerCfg(Data), 648, 480);
  let landed = -1;
  for (let f = 0; f < 120; f++) if (b.step(0, f === 0, true).includes("land")) { landed = b.y; break; }
  t.eq(landed, 448, "jumps up through a one-way platform and lands on top of it");
  t.eq(b.nodeKey(), "40,28", "stands on the platform's column");
}

export function test_stand_key(t) {
  const b = new PixelBody(new Grid(flat()), playerCfg(Data), 640, 480);
  t.ok(b.grounded(), "standing on the floor");
  t.eq(b.nodeKey(), "40,30", "standing column key");
}
