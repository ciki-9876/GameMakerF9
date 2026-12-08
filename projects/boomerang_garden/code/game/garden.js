// Garden round logic (SYS-BOOMERANG, SYS-WEEDS): the gardener, one boomerang that cuts on the way out and on the way
// back, a grid of weeds that regrow, score and the 60 s timer. Pure logic: no clock, no DOM, runs in Node.
// Numbers come from the "tuning" table (design/system/sys-boomerang.md).
import { Data } from "../core/data.js";
import { DT, clamp, rng } from "../core/engine.js";

export const T = (id) => Data.row("tuning", id);

// Field bounds: the player walks inside, the boomerang turns back at the outer edge.
export const FIELD = { x0: 8, y0: 22, x1: 312, y1: 176 };
const EDGE = { x0: 2, y0: 18, x1: 318, y1: 179 };

export class Weeds {
  constructor(cfg = T("weeds"), seed = cfg.seed) {
    this.c = cfg;
    this.cells = [];
    const r = rng(seed), grown = [cfg.stage1 + 0.05, cfg.stage2 + 0.05, 1];
    for (let j = 0; j < cfg.rows; j++) for (let i = 0; i < cfg.cols; i++) {
      const has = r() < cfg.fill;
      this.cells.push({
        i, j, x: cfg.left + i * cfg.cell + cfg.cell / 2, y: cfg.top + j * cfg.cell + cfg.cell / 2,
        g: has ? grown[Math.floor(r() * 3)] : r() * cfg.stage1, wait: 0,
      });
    }
  }
  /** 0 bare, 1 sprout, 2 grown, 3 full tuft — also the points a cut is worth. */
  stage(cell) { return cell.g >= 1 ? 3 : cell.g >= this.c.stage2 ? 2 : cell.g >= this.c.stage1 ? 1 : 0; }
  tick(dt = DT) {
    for (const cell of this.cells) {
      if (cell.wait > 0) cell.wait -= dt;
      else cell.g = Math.min(1, cell.g + dt / this.c.grow_time);
    }
  }
  /** Cut every cuttable cell whose centre is within r of (x, y); returns [{cell, pts}]. Bare cells are left alone. */
  cut(x, y, r) {
    const out = [];
    for (const cell of this.cells) {
      const pts = this.stage(cell);
      if (!pts || Math.hypot(cell.x - x, cell.y - y) > r) continue;
      cell.g = 0; cell.wait = this.c.regrow_delay;
      out.push({ cell, pts });
    }
    return out;
  }
  at(i, j) { return this.cells[j * this.c.cols + i]; }
}

export class Boomerang {
  constructor(cfg = T("boomerang")) {
    this.c = cfg;
    this.state = "held";      // held | out | back
    this.x = 0; this.y = 0; this.dx = 1; this.dy = 0; this.speed = 0; this.traveled = 0; this.angle = 0; this.combo = 0;
    this.decel = (cfg.throw_speed * cfg.throw_speed) / (2 * cfg.range);
  }
  get flying() { return this.state !== "held"; }
  throw(x, y, dx, dy) {
    const l = Math.hypot(dx, dy) || 1;
    this.state = "out"; this.x = x; this.y = y; this.dx = dx / l; this.dy = dy / l;
    this.speed = this.c.throw_speed; this.traveled = 0; this.combo = 0;
  }
  /** One step toward/away from the player at (px, py). Returns "caught" on the step it is caught. */
  tick(px, py) {
    if (this.state === "held") return "";
    this.angle += this.c.spin;
    if (this.state === "out") {
      this.x += this.dx * this.speed; this.y += this.dy * this.speed;
      this.traveled += this.speed;
      this.speed -= this.decel;
      const edge = this.x < EDGE.x0 || this.x > EDGE.x1 || this.y < EDGE.y0 || this.y > EDGE.y1;
      if (this.speed <= 0 || this.traveled >= this.c.range || edge) {
        this.state = "back"; this.speed = 0;
        this.x = clamp(this.x, EDGE.x0, EDGE.x1); this.y = clamp(this.y, EDGE.y0, EDGE.y1);
      }
      return "";
    }
    this.speed = Math.min(this.c.return_speed, this.speed + this.c.return_accel);
    const ddx = px - this.x, ddy = py - this.y, d = Math.hypot(ddx, ddy);
    if (d <= this.c.catch_radius) { this.state = "held"; return "caught"; }
    const s = Math.min(this.speed, d);
    this.x += (ddx / d) * s; this.y += (ddy / d) * s;
    return "";
  }
}

/** One 60-second round. tick(input) with input = {x, y, throw}; events of the last tick are in this.events. */
export class Game {
  constructor(opts = {}) {
    this.round = T("round");
    this.pc = T("player");
    this.weeds = new Weeds(T("weeds"), opts.seed ?? T("weeds").seed);
    this.boom = new Boomerang();
    this.p = { x: 160, y: 100, fx: 1, fy: 0, moving: false };
    this.frames = 0; this.time = 0; this.score = 0; this.cutCount = 0; this.throws = 0; this.bestCombo = 0; this.over = false;
    this.events = [];
  }
  get left() { return Math.max(0, this.round.seconds - this.time); }
  get handY() { return this.p.y - 6; }
  tick(inp = {}) {
    this.events = [];
    if (this.over) return;
    const p = this.p, ix = Math.sign(inp.x || 0), iy = Math.sign(inp.y || 0);
    p.moving = !!(ix || iy);
    if (p.moving) {
      const l = Math.hypot(ix, iy);
      p.x = clamp(p.x + (ix / l) * this.pc.speed, FIELD.x0, FIELD.x1);
      p.y = clamp(p.y + (iy / l) * this.pc.speed, FIELD.y0, FIELD.y1);
      p.fx = ix; p.fy = iy;
    }
    if (inp.throw && !this.boom.flying) {
      this.boom.throw(p.x, this.handY, p.fx, p.fy);
      this.throws++;
      this.events.push({ type: "throw" });
    }
    if (this.boom.flying) {
      const phase = this.boom.state;
      const st = this.boom.tick(p.x, this.handY);
      for (const h of this.weeds.cut(this.boom.x, this.boom.y, this.boom.c.hit_radius)) {
        this.score += h.pts; this.cutCount++; this.boom.combo++;
        this.bestCombo = Math.max(this.bestCombo, this.boom.combo);
        this.events.push({ type: "cut", x: h.cell.x, y: h.cell.y, pts: h.pts, phase, combo: this.boom.combo });
      }
      if (st === "caught") this.events.push({ type: "catch", combo: this.boom.combo });
    }
    this.weeds.tick(DT);
    this.frames++;
    this.time = this.frames * DT;
    if (this.frames >= Math.round(this.round.seconds * 60)) { this.over = true; this.time = this.round.seconds; this.events.push({ type: "over" }); }
  }
}
