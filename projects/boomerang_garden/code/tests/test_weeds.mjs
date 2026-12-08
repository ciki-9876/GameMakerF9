// SYS-WEEDS: stages and points, regrow delay and grow time, the 60 s round.
import { Weeds, Game, T } from "../game/garden.js";

export function test_layout(t) {
  const w = new Weeds(T("weeds"), 7), c = T("weeds");
  t.eq(w.cells.length, c.cols * c.rows, "one cell per grid square");
  const grown = w.cells.filter((x) => w.stage(x) > 0).length;
  t.ok(grown > w.cells.length * (c.fill - 0.15) && grown < w.cells.length * (c.fill + 0.15), `about ${c.fill * 100}% start grown (${grown})`);
  const w2 = new Weeds(T("weeds"), 7);
  t.eq(w2.cells.map((x) => x.g), w.cells.map((x) => x.g), "same seed, same garden");
}

export function test_points_by_stage(t) {
  const w = new Weeds(T("weeds"), 7), cell = w.cells[0], c = T("weeds");
  for (const [g, pts] of [[c.stage1, 1], [c.stage2, 2], [1, 3]]) {
    cell.g = g;
    const hits = w.cut(cell.x, cell.y, 1);
    t.eq(hits.map((h) => h.pts), [pts], `growth ${g} is worth ${pts}`);
  }
  cell.g = c.stage1 - 0.01;
  t.eq(w.cut(cell.x, cell.y, 1).length, 0, "bare ground cannot be cut");
}

export function test_regrow(t) {
  const c = T("weeds"), w = new Weeds(c, 7), cell = w.cells[5];
  cell.g = 1;
  w.cut(cell.x, cell.y, 1);
  for (let i = 0; i < Math.floor(c.regrow_delay * 60) - 2; i++) w.tick(1 / 60);
  t.eq(cell.g, 0, "nothing grows during the regrow delay");
  for (let i = 0; i < Math.ceil((c.grow_time + 0.2) * 60) + 4; i++) w.tick(1 / 60);
  t.eq(w.stage(cell), 3, "full tuft again after delay + grow time");
}

export function test_round_ends(t) {
  const g = new Game({ seed: 3 }), n = T("round").seconds * 60;
  let overAt = -1;
  for (let i = 0; i < n + 10; i++) { g.tick({}); if (overAt < 0 && g.events.some((e) => e.type === "over")) overAt = i + 1; }
  t.eq(overAt, n, "round ends exactly at 60 s");
  t.ok(g.over && g.left === 0, "time left is 0");
  const s = g.score; g.tick({ throw: true });
  t.eq(g.score, s, "nothing happens after the round");
}
