// Side-view platformer simulation (SYS-MOVEMENT, SYS-COMBAT, SYS-CHECKPOINT, SYS-COLLECT). Pure logic, no drawing:
// it runs in the browser, in Node tests and in the playtest bot alike. PixelBody is the same arithmetic, in the
// same order, as forge/platformer.py (route planner) and the Godot PixelBody, so a planned route replays exactly.
import { DT, moveToward, roundAway, rectsHit } from "../core/engine.js";

export const EMPTY = 0, SOLID = 1, ONEWAY = 2, SPIKE = 3;
const half = (n) => Math.trunc(n / 2);

/** Tile grid: "#" ground, "=" one-way, "^" spikes. Sides are walls, the sky is open, below the map is a pit. */
export class Grid {
  constructor(layout) {
    this.h = layout.length;
    this.w = Math.max(...layout.map((r) => r.length));
    this.cells = new Uint8Array(this.w * this.h);
    layout.forEach((row, y) => {
      for (let x = 0; x < this.w; x++) {
        const c = row[x] || ".";
        this.cells[y * this.w + x] = c === "#" ? SOLID : c === "=" ? ONEWAY : c === "^" ? SPIKE : EMPTY;
      }
    });
  }
  at(tx, ty) {
    if (tx < 0 || tx >= this.w) return SOLID;
    if (ty < 0 || ty >= this.h) return EMPTY;
    return this.cells[ty * this.w + tx];
  }
}

export class PixelBody {
  constructor(grid, P, x, y) {
    Object.assign(this, { grid, P, x, y, rx: 0, ry: 0, vx: 0, vy: 0, coyote: 0, buffer: 0, var_t: 0, var_speed: 0 });
    this.w = Math.trunc(P.body_w ?? 10);
    this.h = Math.trunc(P.body_h ?? 18);
  }
  clone() { const c = new PixelBody(this.grid, this.P, this.x, this.y); for (const k of ["rx", "ry", "vx", "vy", "coyote", "buffer", "var_t", "var_speed"]) c[k] = this[k]; return c; }
  rect() { return { x: this.x - half(this.w), y: this.y - this.h, w: this.w, h: this.h }; }
  solidAt(px, py) {
    const l = px - half(this.w);
    for (let ty = (py - this.h) >> 4; ty <= (py - 1) >> 4; ty++)
      for (let tx = l >> 4; tx <= (l + this.w - 1) >> 4; tx++)
        if (this.grid.at(tx, ty) === SOLID) return true;
    return false;
  }
  onewayAt(px, py) {
    if (py & 15) return false;
    const ty = py >> 4, l = px - half(this.w);
    for (let tx = l >> 4; tx <= (l + this.w - 1) >> 4; tx++) if (this.grid.at(tx, ty) === ONEWAY) return true;
    return false;
  }
  grounded() { return this.vy >= 0 && (this.solidAt(this.x, this.y + 1) || this.onewayAt(this.x, this.y)); }
  moveX(amount) {
    this.rx += amount;
    let m = roundAway(this.rx);
    if (m === 0) return false;
    this.rx -= m;
    const s = m > 0 ? 1 : -1;
    while (m !== 0) {
      if (this.solidAt(this.x + s, this.y)) { this.rx = 0; return true; }
      this.x += s; m -= s;
    }
    return false;
  }
  /** 1 = stopped by the floor, -1 = by the ceiling, 0 = free. Upward moves get Celeste's corner correction. */
  moveY(amount, cc) {
    this.ry += amount;
    let m = roundAway(this.ry);
    if (m === 0) return 0;
    this.ry -= m;
    if (m > 0) {
      while (m !== 0) {
        if (this.solidAt(this.x, this.y + 1) || this.onewayAt(this.x, this.y)) { this.ry = 0; return 1; }
        this.y += 1; m -= 1;
      }
      return 0;
    }
    while (m !== 0) {
      if (!this.solidAt(this.x, this.y - 1)) { this.y -= 1; m += 1; continue; }
      let moved = false;
      const dirs = this.vx < 0 ? [-1] : this.vx > 0 ? [1] : [-1, 1];
      for (const d of dirs) {
        for (let i = 1; i <= cc; i++) {
          if (!this.solidAt(this.x + d * i, this.y - 1)) { this.x += d * i; this.y -= 1; m += 1; moved = true; break; }
        }
        if (moved) break;
      }
      if (!moved) { this.ry = 0; return -1; }
    }
    return 0;
  }
  /** One 60 Hz tick. ix: -1/0/1. Returns events ("jump", "land", "bonk"). */
  step(ix, jumpPressed, jumpHeld) {
    const P = this.P, ev = [];
    const ground = this.grounded();
    if (ground) this.coyote = +P.coyote_time;
    else if (this.coyote > 0) this.coyote -= DT;
    if (jumpPressed) this.buffer = +P.jump_buffer;
    else if (this.buffer > 0) this.buffer -= DT;
    if (this.var_t > 0) this.var_t -= DT;
    const mult = ground ? 1 : +P.air_mult;
    const mx = +P.run_speed;
    if (Math.abs(this.vx) > mx && ix !== 0 && (this.vx > 0) === (ix > 0)) this.vx = moveToward(this.vx, mx * ix, +P.run_reduce * mult * DT);
    else this.vx = moveToward(this.vx, mx * ix, +P.run_accel * mult * DT);
    if (!ground) {
      const gm = Math.abs(this.vy) < +P.half_grav_threshold && jumpHeld ? 0.5 : 1;
      this.vy = moveToward(this.vy, +P.max_fall, +P.gravity * gm * DT);
    }
    if (this.var_t > 0) {
      if (jumpHeld) this.vy = Math.min(this.vy, this.var_speed);
      else this.var_t = 0;
    }
    if (this.buffer > 0 && this.coyote > 0) {
      this.buffer = 0; this.coyote = 0;
      this.vx += +P.jump_h_boost * ix;
      this.vy = -(+P.jump_speed);
      this.var_speed = this.vy;
      this.var_t = +P.var_jump_time;
      ev.push("jump");
    }
    if (this.moveX(this.vx * DT)) this.vx = 0;
    const r = this.moveY(this.vy * DT, Math.trunc(P.corner_correction));
    if (r === 1) this.vy = 0;
    else if (r === -1) { this.vy = 0; this.var_t = 0; ev.push("bonk"); }
    if (!ground && this.vy >= 0 && this.grounded()) { this.vy = 0; ev.push("land"); }
    return ev;
  }
  bounce(speed) { this.vy = -speed; this.var_speed = this.vy; this.var_t = +this.P.var_jump_time; this.coyote = 0; this.buffer = 0; }
  /** "tx,ty" of the ground tile the body stands on, "" when airborne (same rule as the planner). */
  nodeKey() {
    const ty = this.y >> 4, tx = this.x >> 4, g = this.grid;
    const ok = (c) => c === SOLID || c === ONEWAY;
    if (ok(g.at(tx, ty))) return `${tx},${ty}`;
    const l = this.x - half(this.w);
    for (const c of [l >> 4, (l + this.w - 1) >> 4]) if (c >= 0 && c < g.w && ok(g.at(c, ty))) return `${c},${ty}`;
    return "";
  }
}

/** Movement numbers: data/player.json row "player" (DATA-PLAYER calls the run speed "speed"). */
export function playerCfg(Data) {
  const p = { ...Data.row("player", "player") };
  if (p.run_speed == null) p.run_speed = p.speed ?? 100;
  return p;
}

export class Hero {
  constructor(level, feet) {
    this.level = level; this.cfg = playerCfg(level.Data);
    this.body = new PixelBody(level.grid, this.cfg, feet[0], feet[1]);
    this.maxHp = Math.trunc(this.cfg.max_hp ?? 3); this.hp = this.maxHp;
    this.facing = 1; this.dead = false; this.invuln = 0; this.hurtT = 0; this.prevJump = false; this.input = null;
  }
  tick(inp) {
    if (this.dead) return [];
    let ix = inp.x | 0, jh = !!inp.jump, jp = !!inp.pressed || (jh && !this.prevJump);
    this.prevJump = jh;
    if (this.hurtT > 0) { this.hurtT -= DT; ix = 0; jp = false; }
    const ev = this.body.step(ix, jp, jh);
    if (ix !== 0) this.facing = ix;
    if (this.invuln > 0) this.invuln -= DT;
    if (this.body.y > this.body.grid.h * 16 + 24) this.die("pit");
    else if (this.onSpikes()) this.die("spikes");
    return ev;
  }
  onSpikes() {
    const r = this.body.rect(), g = this.body.grid;
    for (let ty = r.y >> 4; ty <= (r.y + r.h - 1) >> 4; ty++)
      for (let tx = r.x >> 4; tx <= (r.x + r.w - 1) >> 4; tx++)
        if (g.at(tx, ty) === SPIKE && rectsHit(r, { x: tx * 16 + 2, y: ty * 16 + 8, w: 12, h: 8 })) return true;
    return false;
  }
  hurt(amount, fromX) {
    if (this.dead || this.invuln > 0) return false;
    this.hp -= amount;
    this.level.stats.damage_taken += amount;
    this.invuln = +(this.cfg.invuln_time ?? 1); this.hurtT = 0.2;
    const away = this.body.x >= fromX ? 1 : -1;
    this.body.vx = away * +(this.cfg.knockback ?? 90); this.body.vy = -120; this.body.var_t = 0;
    this.level.emit("hurt", { x: this.body.x, y: this.body.y, away });
    if (this.hp <= 0) this.die("hurt");
    return true;
  }
  die(cause) {
    if (this.dead) return;
    this.dead = true;
    this.level.stats.deaths += 1;
    this.level.emit("death", { cause, x: this.body.x, y: this.body.y });
  }
  respawn(feet) {
    const b = this.body;
    Object.assign(b, { x: feet[0], y: feet[1], rx: 0, ry: 0, vx: 0, vy: 0, var_t: 0, buffer: 0 });
    this.dead = false; this.hp = this.maxHp; this.invuln = 0.6; this.hurtT = 0; this.prevJump = true;
    this.level.emit("respawn", {});
  }
}

/** Enemy: "walker" patrols its ledge, turning at walls, drop-offs and spikes; "flyer" drifts in a figure-eight. */
export class Critter {
  constructor(level, id, feet) {
    this.id = id; this.cfg = level.Data.row("enemies", id); this.grid = level.grid;
    this.x = feet[0]; this.y = feet[1]; this.home = [...feet]; this.rx = 0; this.dir = -1; this.t = 0; this.dead = false;
    this.w = Math.trunc(this.cfg.w ?? 12); this.h = Math.trunc(this.cfg.h ?? 10); this.hp = Math.trunc(this.cfg.hp ?? 1);
  }
  rect(s = this) { return { x: s.x - half(this.w), y: s.y - this.h, w: this.w, h: this.h }; }
  advance(s) {
    s.t += 1;
    const speed = +(this.cfg.speed ?? 30), g = this.grid;
    if ((this.cfg.ai || "walker") === "walker") {
      s.rx += speed * DT;
      while (s.rx >= 1) {
        s.rx -= 1;
        const front = s.x + s.dir * (half(this.w) + 1);
        const wall = g.at(front >> 4, (s.y - 1) >> 4) === SOLID || g.at(front >> 4, (s.y - this.h) >> 4) === SOLID;
        const fl = g.at(front >> 4, s.y >> 4);
        const ledge = !(fl === SOLID || fl === ONEWAY);
        const spike = g.at(front >> 4, (s.y - 1) >> 4) === SPIKE;
        if (wall || ledge || spike) s.dir = -s.dir; else s.x += s.dir;
      }
    } else {
      const r = +(this.cfg.range ?? 28);
      const a = s.t * DT * speed / Math.max(r, 1);
      s.x = this.home[0] + roundAway(Math.sin(a) * r);
      s.y = this.home[1] + roundAway(Math.sin(a * 2) * 5);
      s.dir = Math.cos(a) >= 0 ? 1 : -1;
    }
  }
  tick() { if (!this.dead) this.advance(this); }
  /** Hit rects for the next n ticks (bots look ahead with these). */
  predict(n) {
    if (this.dead) return [];
    const s = { x: this.x, y: this.y, rx: this.rx, dir: this.dir, t: this.t }, out = [];
    for (let i = 0; i < n; i++) { this.advance(s); out.push(this.rect(s)); }
    return out;
  }
}

/** One level: build from a data/levels.json entry, tick() at 60 Hz. One tick = hero, enemies, then touches
 *  (stomps, hits, fireflies, lanterns, goal) — the order the route planner assumes. Events go to level.events. */
export class LevelSim {
  constructor(Data, lv, index = 0, stats = null) {
    this.Data = Data; this.data = lv; this.index = index;
    this.grid = new Grid(lv.layout);
    this.stats = stats || { deaths: 0, damage_taken: 0, kills: 0, stomps: 0, fireflies: 0 };
    this.critters = []; this.fireflies = []; this.lanterns = []; this.npcs = []; this.goal = null;
    this.ticks = 0; this.done = false; this.respawnIn = -1; this.events = [];
    const legend = lv.legend || {};
    let start = [2, 2];
    lv.layout.forEach((row, ty) => {
      for (let tx = 0; tx < row.length; tx++) {
        const c = row[tx];
        if (c === "P") start = [tx, ty];
        else if (c === "o") this.fireflies.push({ tx, ty, taken: false, rect: { x: tx * 16 + 3, y: ty * 16 + 3, w: 10, h: 10 } });
        else if (c === "C" || c === "G") {
          const l = { tx, ty, lit: false, goal: c === "G", feet: [tx * 16 + 8, (ty + 1) * 16], rect: { x: tx * 16, y: ty * 16 - 16, w: 16, h: 32 } };
          if (c === "G") this.goal = l; else this.lanterns.push(l);
        } else if (legend[c] != null) this.spawnLegend(legend[c], tx, ty);
      }
    });
    const feet = this.groundBelow(start);
    this.hero = new Hero(this, feet);
    this.checkpoint = feet;
    this.totalFireflies = this.fireflies.length;
  }
  emit(type, d) { this.events.push({ type, ...d, tick: this.ticks }); }
  groundBelow([tx, ty]) {
    while (ty < this.grid.h && this.grid.at(tx, ty) === EMPTY) ty++;
    return [tx * 16 + 8, ty * 16];
  }
  spawnLegend(v, tx, ty) {
    if (typeof v === "object" && v.npc) { this.npcs.push({ sprite: v.npc, dialogue: v.dialogue || "", feet: this.groundBelow([tx, ty]) }); return; }
    const cfg = this.Data.row("enemies", String(v));
    if (!cfg.id) throw new Error(`level ${this.data.name}: unknown enemy ${v}`);
    const feet = (cfg.ai || "walker") === "walker" ? this.groundBelow([tx, ty]) : [tx * 16 + 8, ty * 16 + 12];
    this.critters.push(new Critter(this, String(v), feet));
  }
  tick(inp = {}) {
    this.ticks++;
    if (this.respawnIn >= 0 && --this.respawnIn < 0) this.hero.respawn(this.checkpoint);
    if (this.done) return;
    const hero = this.hero;
    const wasDead = hero.dead;
    for (const e of hero.tick(inp)) this.emit(e, { x: hero.body.x, y: hero.body.y });
    if (!wasDead && hero.dead) this.respawnIn = 45;
    for (const c of this.critters) c.tick();
    if (hero.dead) return;
    const hr = hero.body.rect(), falling = hero.body.vy > 0;
    let stomped = false;
    for (const e of this.critters) {
      if (e.dead) continue;
      const er = e.rect();
      if (!rectsHit(hr, er)) continue;
      if (falling && hero.body.y - er.y <= 6) {
        e.dead = true; stomped = true; this.stats.kills++; this.stats.stomps++;
        this.emit("stomp", { x: e.x, y: e.y, id: e.id });
      } else if (!stomped && hero.hurt(Math.trunc(e.cfg.damage ?? 1), e.x)) {
        if (hero.dead) this.respawnIn = 45;
      }
    }
    if (stomped) { hero.body.bounce(+(hero.cfg.stomp_bounce ?? 170)); }
    for (const f of this.fireflies) if (!f.taken && rectsHit(hr, f.rect)) { f.taken = true; this.stats.fireflies++; this.emit("firefly", { x: f.tx * 16 + 8, y: f.ty * 16 + 8 }); }
    for (const l of this.lanterns) if (!l.lit && rectsHit(hr, l.rect)) {
      l.lit = true; this.checkpoint = l.feet; hero.hp = hero.maxHp; this.emit("checkpoint", { x: l.feet[0], y: l.feet[1] - 20 });
    }
    if (this.goal && rectsHit(hr, this.goal.rect)) { this.done = true; this.goal.lit = true; this.emit("goal", { x: this.goal.feet[0], y: this.goal.feet[1] - 20 }); }
  }
  npcNear(r = 20) { const b = this.hero.body; return this.npcs.find((n) => Math.hypot(n.feet[0] - b.x, n.feet[1] - b.y) <= r) || null; }
}

export const levels = (Data) => Data.table("levels").levels || [];
export const totalFireflies = (Data) => levels(Data).reduce((n, lv) => n + lv.layout.join("").split("o").length - 1, 0);
