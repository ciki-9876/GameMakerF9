// Tower defense rules (SYS-TD): the map grid and its path, waves, enemies walking the path, towers that aim, shoot and
// upgrade, projectiles, gold and lives. Pure logic at a fixed 1/60 s step: no clock, no DOM, so the Node tests and the
// playtest bot run the very same game. Numbers come from the design docs (data/towers, enemies, waves, maps).
import { rng } from "../core/engine.js";

export const TILE = 16, MAP_Y = 20, DT = 1 / 60;
export const COLS = 20, ROWS = 10;

export const maps = (Data) => Data.rows("maps");
export const towerTypes = (Data) => Data.rows("towers");

/** Parse a map layout: buildable cells, the ordered path from S to E (tile centres in pixels). */
export function parseMap(m) {
  const rows = m.layout, grid = [];
  let S = null, E = null;
  for (let y = 0; y < rows.length; y++) {
    grid.push([]);
    for (let x = 0; x < rows[y].length; x++) {
      const c = rows[y][x];
      grid[y].push(c);
      if (c === "S") S = [x, y];
      if (c === "E") E = [x, y];
    }
  }
  const isPath = (x, y) => "#SE".includes(grid[y]?.[x] ?? "x");
  const path = [], seen = new Set();
  let cur = S;
  while (cur) {
    path.push(cur); seen.add(cur.join(","));
    if (E && cur[0] === E[0] && cur[1] === E[1]) break;
    const next = [[1, 0], [-1, 0], [0, 1], [0, -1]].map(([dx, dy]) => [cur[0] + dx, cur[1] + dy])
      .filter(([x, y]) => isPath(x, y) && !seen.has(x + "," + y));
    cur = next.length === 1 ? next[0] : next.length ? next.sort((a, b) => (grid[b[1]][b[0]] === "E") - (grid[a[1]][a[0]] === "E"))[0] : null;
  }
  const ok = !!(S && E && path.length > 1 && path[path.length - 1][0] === E[0] && path[path.length - 1][1] === E[1]);
  const pts = path.map(([x, y]) => [x * TILE + 8, MAP_Y + y * TILE + 8]);
  // spawn just off the map edge so enemies walk in
  if (pts.length > 1) {
    const [a, b] = [pts[0], pts[1]];
    pts.unshift([a[0] - (b[0] - a[0]), a[1] - (b[1] - a[1])]);
  }
  const buildable = (x, y) => grid[y]?.[x] === ".";
  let len = 0;
  for (let i = 1; i < pts.length; i++) len += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
  return { grid, S, E, path, pts, ok, buildable, length: len, w: rows[0]?.length || 0, h: rows.length };
}

/** "slime*8" groups of a wave → spawn list [{id, at}] (seconds from the wave start). */
export function waveSpawns(w) {
  const out = [];
  let t = 0;
  for (const g of w.groups || []) {
    const [id, n, gap] = g;
    for (let i = 0; i < n; i++) { out.push({ id, at: t }); t += gap; }
    t += w.pause ?? 1.5;
  }
  return out;
}

export function towerStats(T, lvl) {
  const k = lvl - 1, up = T.upgrade || {};
  return {
    damage: T.damage * Math.pow(up.damage ?? 1.5, k), range: T.range + (up.range ?? 6) * k, rate: T.rate * Math.pow(up.rate ?? 0.9, k),
    splash: T.splash || 0, slow: T.slow || 0, slow_time: T.slow_time || 0, air: !!T.air, ground: T.ground !== false,
  };
}
export const upgradeCost = (T, lvl) => Math.round(T.cost * (T.upgrade?.cost ?? 0.8) * lvl);
export const sellValue = (t) => Math.floor(t.spent * 0.7);

export class Game {
  /** One map: index into data/maps. opts.seed for anything random. */
  constructor(Data, index, opts = {}) {
    this.Data = Data; this.index = index; this.def = maps(Data)[index];
    this.map = parseMap(this.def);
    const P = Data.row("td", "rules");
    this.rules = { lives: P.lives ?? 20, gold: P.gold ?? 120, call_bonus: P.call_bonus ?? 1, between: P.between ?? 12, max_level: P.max_level ?? 3 };
    this.lives = this.def.lives ?? this.rules.lives; this.gold = this.def.gold ?? this.rules.gold;
    this.waves = Data.rows("waves").filter((w) => w.map === this.def.id).sort((a, b) => a.n - b.n);
    this.wave = 0; this.spawns = []; this.waveT = 0; this.countdown = this.rules.between;
    this.enemies = []; this.towers = []; this.shots = []; this.events = []; this.ticks = 0;
    this.done = false; this.won = false; this.rand = rng(opts.seed ?? 7);
    this.stats = { kills: 0, leaks: 0, built: 0, upgrades: 0, sold: 0, gold_earned: 0, called_early: 0 };
    this.nextId = 1;
  }
  emit(type, d = {}) { this.events.push({ type, tick: this.ticks, ...d }); }
  get waveActive() { return this.spawns.length > 0 || this.enemies.length > 0; }
  towerAt(x, y) { return this.towers.find((t) => t.tx === x && t.ty === y); }
  canBuild(x, y, id) {
    const T = this.Data.row("towers", id);
    return !!T.id && this.map.buildable(x, y) && !this.towerAt(x, y) && this.gold >= T.cost && !this.done;
  }
  build(x, y, id) {
    if (!this.canBuild(x, y, id)) return false;
    const T = this.Data.row("towers", id);
    this.gold -= T.cost;
    this.towers.push({ id, T, tx: x, ty: y, x: x * TILE + 8, y: MAP_Y + y * TILE + 8, lvl: 1, cd: 0, spent: T.cost, aim: 0, kills: 0 });
    this.stats.built++;
    this.emit("build", { id, x, y });
    return true;
  }
  upgrade(x, y) {
    const t = this.towerAt(x, y);
    if (!t || t.lvl >= this.rules.max_level) return false;
    const c = upgradeCost(t.T, t.lvl);
    if (this.gold < c) return false;
    this.gold -= c; t.spent += c; t.lvl++; this.stats.upgrades++;
    this.emit("upgrade", { id: t.id, x, y, lvl: t.lvl });
    return true;
  }
  sell(x, y) {
    const t = this.towerAt(x, y);
    if (!t) return false;
    this.gold += sellValue(t); this.stats.sold++;
    this.towers.splice(this.towers.indexOf(t), 1);
    this.emit("sell", { id: t.id, x, y });
    return true;
  }
  /** Start the next wave now (early calls pay a bonus for every second left on the countdown). */
  callWave() {
    if (this.wave >= this.waves.length || this.spawns.length || this.done) return false;
    if (!this.waveActive && this.countdown > 0 && this.wave > 0) {
      const bonus = Math.floor(this.countdown * this.rules.call_bonus);
      if (bonus > 0) { this.gold += bonus; this.stats.called_early++; this.emit("bonus", { gold: bonus }); }
    }
    const w = this.waves[this.wave++];
    this.spawns = waveSpawns(w); this.waveT = 0; this.waveDef = w;
    this.emit("wave", { n: this.wave, total: this.waves.length });
    return true;
  }
  spawn(id) {
    const E = this.Data.row("enemies", id);
    const scale = 1 + (this.def.hp_scale ?? 0) * (this.wave - 1);
    const hp = Math.round((E.hp || 10) * scale);
    const [x, y] = this.map.pts[0];
    this.enemies.push({ uid: this.nextId++, id, E, x, y, seg: 1, hp, maxHp: hp, speed: E.speed, slowT: 0, slowK: 0,
                        air: E.ai === "flyer", dist: 0, hurtT: 0, dir: "e" });
  }
  tick() {
    if (this.done) return;
    this.ticks++;
    // waves
    if (this.spawns.length) {
      this.waveT += DT;
      while (this.spawns.length && this.spawns[0].at <= this.waveT) this.spawn(this.spawns.shift().id);
    } else if (!this.enemies.length && this.wave < this.waves.length) {
      this.countdown -= DT;
      if (this.countdown <= 0) { this.countdown = 0; this.callWave(); this.countdown = this.rules.between; }
    }
    if (!this.waveActive && this.spawns.length === 0 && this.lastActive) {
      this.countdown = this.rules.between;
      if (this.waveDef?.bonus) { this.gold += this.waveDef.bonus; this.emit("wave_clear", { n: this.wave, gold: this.waveDef.bonus }); }
    }
    this.lastActive = this.waveActive;
    // enemies walk the path
    const pts = this.map.pts;
    for (const e of this.enemies) {
      if (e.slowT > 0 && (e.slowT -= DT) <= 0) e.slowK = 0;
      e.hurtT = Math.max(0, e.hurtT - DT);
      let step = e.speed * (e.slowT > 0 ? 1 - e.slowK : 1) * DT;
      while (step > 0 && e.seg < pts.length) {
        const [tx, ty] = pts[e.seg], dx = tx - e.x, dy = ty - e.y, d = Math.hypot(dx, dy);
        if (d <= step) { e.x = tx; e.y = ty; e.seg++; step -= d; e.dist += d; }
        else { e.x += (dx / d) * step; e.y += (dy / d) * step; e.dist += step; step = 0; }
        if (Math.abs(dx) > Math.abs(dy)) e.dir = dx > 0 ? "e" : "w"; else if (d > 0) e.dir = dy > 0 ? "s" : "n";
      }
      if (e.seg >= pts.length) e.leaked = true;
    }
    for (const e of this.enemies.filter((e) => e.leaked)) {
      this.lives = Math.max(0, this.lives - (e.E.leak ?? 1)); this.stats.leaks++;
      this.emit("leak", { id: e.id, lives: this.lives });
    }
    this.enemies = this.enemies.filter((e) => !e.leaked);
    // towers aim at the enemy furthest along the path in range
    for (const t of this.towers) {
      const s = towerStats(t.T, t.lvl);
      t.cd -= DT;
      let best = null;
      for (const e of this.enemies) {
        if ((e.air && !s.air) || (!e.air && !s.ground)) continue;
        if (Math.hypot(e.x - t.x, e.y - t.y) > s.range) continue;
        if (!best || e.dist > best.dist) best = e;
      }
      if (best) t.aim = Math.atan2(best.y - t.y, best.x - t.x);
      if (best && t.cd <= 0) {
        t.cd = s.rate;
        const spd = t.T.shot_speed || 220;
        this.shots.push({ kind: t.T.projectile || t.id, x: t.x, y: t.y - 6, target: best.uid, tx: best.x, ty: best.y, spd, s, from: t, lob: !!s.splash });
        this.emit("shoot", { id: t.id, x: t.x, y: t.y });
      }
    }
    // projectiles (homing; splash shots land where the target was when they arrive)
    for (const p of this.shots) {
      const tgt = this.enemies.find((e) => e.uid === p.target);
      if (tgt) { p.tx = tgt.x; p.ty = tgt.y; }
      const dx = p.tx - p.x, dy = p.ty - p.y, d = Math.hypot(dx, dy), st = p.spd * DT;
      if (d <= st) { p.hit = true; this.impact(p, tgt); }
      else { p.x += (dx / d) * st; p.y += (dy / d) * st; }
    }
    this.shots = this.shots.filter((p) => !p.hit);
    // deaths and the end
    for (const e of this.enemies.filter((e) => e.hp <= 0)) {
      this.gold += e.E.reward ?? 5; this.stats.kills++; this.stats.gold_earned += e.E.reward ?? 5;
      this.emit("kill", { id: e.id, x: e.x, y: e.y, gold: e.E.reward ?? 5 });
    }
    this.enemies = this.enemies.filter((e) => e.hp > 0);
    if (this.lives <= 0) { this.done = true; this.won = false; this.emit("lose"); }
    else if (this.wave >= this.waves.length && !this.waveActive) { this.done = true; this.won = true; this.emit("win", { lives: this.lives }); }
  }
  impact(p, tgt) {
    const s = p.s;
    const hit = (e, dmg) => {
      e.hp -= dmg; e.hurtT = 0.12;
      if (s.slow) { e.slowK = Math.max(e.slowT > 0 ? e.slowK : 0, s.slow); e.slowT = Math.max(e.slowT, s.slow_time); }
      if (e.hp <= 0 && !e.counted) { e.counted = true; p.from.kills++; }
    };
    if (s.splash) {
      for (const e of this.enemies) if (!e.air && Math.hypot(e.x - p.tx, e.y - p.ty) <= s.splash) hit(e, s.damage);
      this.emit("boom", { x: p.tx, y: p.ty, kind: p.kind });
    } else if (tgt) {
      hit(tgt, s.damage);
      this.emit("hit", { x: tgt.x, y: tgt.y, kind: p.kind });
    }
  }
  stars() { return !this.won ? 0 : this.lives >= this.rules.lives * 0.9 ? 3 : this.lives >= this.rules.lives * 0.5 ? 2 : 1; }
}

/** Path tiles within a tower's reach of cell (x, y): how much of the road it covers. */
export function coverage(map, x, y, range) {
  const cx = x * TILE + 8, cy = MAP_Y + y * TILE + 8;
  let n = 0;
  for (const [px, py] of map.path) if (Math.hypot(px * TILE + 8 - cx, MAP_Y + py * TILE + 8 - cy) <= range) n++;
  return n;
}
