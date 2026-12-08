// SYS-BOOMERANG: out-and-back flight, catching, one boomerang at a time, cuts on both legs.
import { Game, Boomerang, T } from "../game/garden.js";

function bareGarden(g) { for (const c of g.weeds.cells) { c.g = 0; c.wait = 999; } }

export function test_flies_out_then_returns(t) {
  const b = new Boomerang(T("boomerang"));
  b.throw(100, 100, 1, 0);
  let maxX = 100, turned = -1, caught = -1;
  for (let i = 0; i < 400 && caught < 0; i++) {
    const st = b.tick(100, 100);
    maxX = Math.max(maxX, b.x);
    if (turned < 0 && b.state === "back") turned = i;
    if (st === "caught") caught = i;
  }
  const r = T("boomerang").range;
  t.ok(turned > 0, "turns back");
  t.ok(maxX - 100 >= r * 0.9 && maxX - 100 <= r + 5, `flies about range (${(maxX - 100).toFixed(1)} vs ${r})`);
  t.ok(caught > turned, "comes back and is caught");
  t.eq(b.state, "held", "held after catch");
}

export function test_turns_back_at_edge(t) {
  const b = new Boomerang(T("boomerang"));
  b.throw(300, 100, 1, 0);
  for (let i = 0; i < 60 && b.state === "out"; i++) b.tick(300, 100);
  t.eq(b.state, "back", "edge of the field turns it back");
  t.ok(b.traveled < T("boomerang").range / 2, `turned early (${b.traveled.toFixed(1)} px)`);
  t.ok(b.x <= 320, "stays on screen");
}

export function test_one_at_a_time(t) {
  const g = new Game({ seed: 1 });
  g.tick({ throw: true });
  t.eq(g.throws, 1, "first throw goes");
  for (let i = 0; i < 10; i++) g.tick({ throw: true });
  t.eq(g.throws, 1, "no second throw while flying");
  for (let i = 0; i < 300 && g.boom.flying; i++) g.tick({});
  t.ok(!g.boom.flying, "caught");
  g.tick({ throw: true });
  t.eq(g.throws, 2, "can throw again after the catch");
}

export function test_throw_uses_held_direction(t) {
  const g = new Game({ seed: 1 });
  g.tick({ x: 0, y: -1, throw: true });
  for (let i = 0; i < 10; i++) g.tick({});
  t.ok(g.boom.y < g.p.y - 20 && Math.abs(g.boom.x - g.p.x) < 1, "thrown up when up is held");
}

export function test_cuts_on_both_legs(t) {
  const g = new Game({ seed: 1 });
  bareGarden(g);
  const wc = g.weeds.c, j = Math.floor((g.handY - wc.top) / wc.cell);
  g.p.y = wc.top + j * wc.cell + wc.cell / 2 + 6;          // hand on the row centre
  const row = (i) => g.weeds.at(i, j);
  const i0 = Math.floor((g.p.x - wc.left) / wc.cell);
  const out = row(i0 + 3);
  out.g = 1; out.wait = 0;
  g.tick({ x: 1, y: 0, throw: true });
  const phases = [];
  let regrown = false;
  for (let i = 0; i < 300 && g.boom.flying; i++) {
    if (!regrown && g.boom.state === "back") { out.g = 1; out.wait = 999; regrown = true; }   // regrow it for the return leg
    g.tick({});
    for (const e of g.events) if (e.type === "cut") phases.push(e.phase);
  }
  t.ok(phases.includes("out"), "cuts on the way out");
  t.ok(phases.includes("back"), "cuts on the way back");
  t.eq(g.score, 6, "two full tufts = 6 points");
  t.eq(g.bestCombo, 2, "both cuts count to the same throw's combo");
}
