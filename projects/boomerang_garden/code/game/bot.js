// Playtest bot: picks a standing spot and a direction whose throw line crosses the most weed points (minus the walk
// there), walks to it, throws, and walks toward the next spot while the boomerang comes back.
// makeBot(() => game) returns an Input.bot-style function giving {x, y, throw}.
import { FIELD } from "./garden.js";

const DIRS = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];

/** Weed points along a straight throw from (sx, sy) in direction (dx, dy). */
export function lineValue(game, sx, sy, dx, dy) {
  const w = game.weeds, wc = w.c, b = game.boom.c, l = Math.hypot(dx, dy), seen = new Set();
  let v = 0;
  for (let s = 0; s <= b.range; s += 4) {
    const x = sx + (dx / l) * s, y = sy - 6 + (dy / l) * s;
    if (x < 0 || x > 320 || y < 16 || y > 180) break;
    const ci = Math.floor((x - wc.left) / wc.cell), cj = Math.floor((y - wc.top) / wc.cell);
    for (let j = cj - 1; j <= cj + 1; j++) for (let i = ci - 1; i <= ci + 1; i++) {
      if (i < 0 || j < 0 || i >= wc.cols || j >= wc.rows) continue;
      const c = w.at(i, j);
      if (seen.has(c) || Math.hypot(c.x - x, c.y - y) > b.hit_radius) continue;
      seen.add(c); v += w.stage(c);
    }
  }
  return v;
}

/** Best {x, y, dx, dy, v} plan from the player's position. */
export function plan(game) {
  const p = game.p, half = game.boom.c.range / 2;
  let best = null;
  for (const c of game.weeds.cells) {
    if (game.weeds.stage(c) < 2) continue;
    for (const [dx, dy] of DIRS) {
      const l = Math.hypot(dx, dy), sx = c.x - (dx / l) * half, sy = c.y + 6 - (dy / l) * half;
      if (sx < FIELD.x0 || sx > FIELD.x1 || sy < FIELD.y0 || sy > FIELD.y1) continue;
      const v = lineValue(game, sx, sy, dx, dy) - Math.hypot(sx - p.x, sy - p.y) * 0.08;
      if (!best || v > best.v) best = { x: sx, y: sy, dx, dy, v };
    }
  }
  return best;
}

export function makeBot(getGame) {
  let target = null, age = 0;
  return () => {
    const g = getGame();
    if (!g || g.over) return { x: 0, y: 0 };
    const p = g.p;
    if (g.boom.state === "out") return { x: 0, y: 0 };
    if (!target || ++age > 30) { target = plan(g); age = 0; }
    if (!target) return { x: 0, y: 0 };
    const ex = target.x - p.x, ey = target.y - p.y;
    const near = Math.abs(ex) <= 1.5 && Math.abs(ey) <= 1.5;
    if (near && !g.boom.flying) {
      const t = target; target = null;
      return { x: t.dx, y: t.dy, throw: true };
    }
    return { x: Math.abs(ex) > 1 ? Math.sign(ex) : 0, y: Math.abs(ey) > 1 ? Math.sign(ey) : 0 };
  };
}
