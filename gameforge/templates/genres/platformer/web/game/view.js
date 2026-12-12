// Drawing a platformer level: parallax sky, autotiled terrain from the side kit (same 4-bit mask and variant hash as
// the Godot level and the studio replay), planks, spikes, decor, sprites, weather. Purely visual.
import { Assets, Sprite, Fx } from "../core/assets.js";
import { Data } from "../core/data.js";
import { W, H, rnd, wrapm, clamp } from "../core/engine.js";
import { SOLID, ONEWAY, SPIKE, EMPTY } from "./sim.js";

export function kitName(lv) { return lv.kit || Data.project().side_kit || "meadow_kit"; }
export function kitMeta(kit) { return Data.table("kit/" + kit) || {}; }

/** Hash used to pick tile variants (Godot: absi((x*73856093) ^ (y*19349663)) % n, 64-bit ints). */
function vhash(x, y, n) {
  const v = BigInt.asIntN(64, BigInt(x) * 73856093n) ^ BigInt.asIntN(64, BigInt(y) * 19349663n);
  return Number((v < 0n ? -v : v) % BigInt(n));
}
function dhash(x, y) {
  const v = BigInt.asIntN(64, BigInt(x) * 92837111n) ^ BigInt.asIntN(64, BigInt(y) * 689287499n);
  return Number((v < 0n ? -v : v) % 100n);
}

export class LevelView {
  constructor(sim) {
    this.sim = sim; this.kit = kitName(sim.data); this.meta = kitMeta(this.kit);
    this.fx = []; this.t = 0;
    const g = sim.grid;
    // pre-render the static terrain once
    const terrain = Assets.img(`${this.kit}/terrain.png`), decor = Assets.img(`${this.kit}/decor.png`);
    const cv = globalThis.OffscreenCanvas ? new OffscreenCanvas(g.w * 16, g.h * 16) : Object.assign(document.createElement("canvas"), { width: g.w * 16, height: g.h * 16 });
    const c = cv.getContext("2d");
    const ground = (x, y) => (x < 0 || x >= g.w || y >= g.h ? true : y < 0 ? false : g.at(x, y) === SOLID);
    const vars = this.meta.variants || {};
    if (decor) {
      const n = Math.max(1, Math.floor(decor.width / 16));
      for (let x = 0; x < g.w; x++) for (let y = 1; y < g.h; y++) {
        if (g.at(x, y) !== SOLID || g.at(x, y - 1) !== EMPTY || (sim.data.layout[y - 1][x] || ".") !== ".") continue;
        const hv = dhash(x, y);
        if (hv < 42) c.drawImage(decor, (hv % n) * 16, 0, 16, 16, x * 16, (y - 1) * 16 + 1, 16, 16);
      }
    }
    if (terrain) for (let y = 0; y < g.h; y++) for (let x = 0; x < g.w; x++) {
      const k = g.at(x, y);
      let cx = -1, cy = -1;
      if (k === SOLID) {
        const m = (ground(x, y - 1) ? 1 : 0) | (ground(x + 1, y) ? 2 : 0) | (ground(x, y + 1) ? 4 : 0) | (ground(x - 1, y) ? 8 : 0);
        [cx, cy] = [m % 8, Math.floor(m / 8)];
        const vs = vars[String(m)];
        if (vs?.length) [cx, cy] = vs[vhash(x, y, vs.length)];
      } else if (k === ONEWAY) {
        const l = x > 0 && g.at(x - 1, y) === ONEWAY, r = x < g.w - 1 && g.at(x + 1, y) === ONEWAY;
        [cx, cy] = [l && r ? 1 : r ? 0 : l ? 2 : 3, 3];
      } else if (k === SPIKE) [cx, cy] = [4, 3];
      if (cx >= 0) c.drawImage(terrain, cx * 16, cy * 16, 16, 16, x * 16, y * 16, 16, 16);
    }
    this.terrain = cv;
    // sprites
    this.hero = new Sprite(sim.hero.cfg.sprite || "hero", "idle_e");
    this.critters = sim.critters.map((e) => new Sprite(e.cfg.sprite || e.id, (e.cfg.ai || "walker") === "walker" ? "walk_w" : "idle"));
    this.flies = sim.fireflies.map((f) => { const s = new Sprite("firefly", "default"); s.t = ((f.tx * 7 + f.ty * 3) % 6) / 10; return s; });
    this.lamps = [...sim.lanterns, sim.goal].filter(Boolean).map((l) => new Sprite(l.goal ? "shrine" : "lantern", "off"));
    this.npcs = sim.npcs.map((n) => new Sprite(n.sprite, "idle_w"));
    this.cam = this.camTarget();
  }
  camTarget() {
    const b = this.sim.hero.body, g = this.sim.grid;
    return [clamp(b.x + this.sim.hero.facing * 28 - W / 2, 0, Math.max(0, g.w * 16 - W)), clamp(b.y - 24 - H / 2, 0, Math.max(0, g.h * 16 - H))];
  }
  /** Visual tick: animations, effects, camera. ev = the sim events of this tick. */
  tick(ev) {
    this.t += 1 / 60;
    const s = this.sim, hero = s.hero, b = hero.body;
    for (const e of ev) {
      if (e.type === "jump") { this.hero.sx = 0.8; this.hero.sy = 1.2; Fx.spawn(this.fx, "fx_dust", e.x, e.y - 4); }
      if (e.type === "land") { this.hero.sx = 1.25; this.hero.sy = 0.8; this.landT = 0.25; Fx.spawn(this.fx, "fx_dust", e.x, e.y - 4); }
      if (e.type === "firefly" || e.type === "checkpoint" || e.type === "goal") Fx.spawn(this.fx, "fx_sparkle", e.x, e.y);
      if (e.type === "stomp") Fx.spawn(this.fx, "fx_hit", e.x, e.y - 4);
      if (e.type === "hurt") this.hero.flash = 0.1;
    }
    const dir = hero.facing > 0 ? "e" : "w";
    this.landT = Math.max(0, (this.landT || 0) - 1 / 60);     // landing squash frames, skipped when already running
    const landing = this.landT > 0 && b.grounded() && Math.abs(b.vx) <= 8 && this.hero.has("land_" + dir);
    this.hero.play(hero.hurtT > 0 ? "hurt_" + dir : !b.grounded() ? (b.vy < 0 ? "jump_" : "fall_") + dir : landing ? "land_" + dir
      : Math.abs(b.vx) > 8 ? "run_" + dir : "idle_" + dir);
    this.hero.visible = !hero.dead;
    this.hero.alpha = hero.invuln > 0 && !hero.dead && Math.floor(hero.invuln * 20) % 2 === 0 ? 0.35 : 1;
    this.hero.tick();
    s.critters.forEach((e, i) => { const sp = this.critters[i]; sp.play(((e.cfg.ai || "walker") === "walker" ? "walk_" : "idle_") + (e.dir > 0 ? "e" : "w")); sp.visible = !e.dead; sp.tick(); });
    this.flies.forEach((f, i) => { f.visible = !s.fireflies[i].taken; f.tick(); });
    [...s.lanterns, s.goal].filter(Boolean).forEach((l, i) => { this.lamps[i].play(l.lit ? "on" : "off"); this.lamps[i].tick(); });
    this.npcs.forEach((n) => n.tick());
    Fx.tick(this.fx);
    const [tx, ty] = this.camTarget(), k = 1 - Math.exp(-6 / 60);
    this.cam = [this.cam[0] + (tx - this.cam[0]) * k, this.cam[1] + (ty - this.cam[1]) * k];
  }
  draw(c) {
    const s = this.sim, cx = Math.round(this.cam[0]), cy = Math.round(this.cam[1]);
    const par = this.meta.parallax || {};
    for (const layer of ["parallax_sky", "parallax_far", "parallax_mid", "parallax_near"]) {
      const img = Assets.img(`${this.kit}/${layer}.png`);
      if (!img) continue;
      const off = -Math.round(wrapm(cx * (par[layer] || 0), img.width));
      for (let x = off; x < W; x += img.width) c.drawImage(img, x, 0);
    }
    c.drawImage(this.terrain, cx, cy, W, H, 0, 0, W, H);
    const at = (sp, x, y) => sp.draw(c, x - cx, y - cy);
    [...s.lanterns, s.goal].filter(Boolean).forEach((l, i) => at(this.lamps[i], l.feet[0], l.feet[1]));
    s.npcs.forEach((n, i) => at(this.npcs[i], n.feet[0], n.feet[1]));
    s.fireflies.forEach((f, i) => at(this.flies[i], f.tx * 16 + 8, f.ty * 16 + 8 + Math.round(Math.sin(this.t * 3 + i) * 1.5)));
    s.critters.forEach((e, i) => at(this.critters[i], e.x, e.y));
    at(this.hero, s.hero.body.x, s.hero.body.y);
    Fx.draw(this.fx, c, cx, cy);
    drawWeather(c, this.meta.weather, this.t, cx + W / 2);
  }
}

/** Screen-space weather, same closed-form particles as world/weather.gd and the studio replay. */
export function drawWeather(c, kind, t, cx) {
  if (!kind) return;
  const px = (x, y, w, h, col) => { c.fillStyle = col; c.fillRect(Math.round(x), Math.round(y), w, h); };
  if (kind === "rain") {
    c.lineWidth = 1;
    for (let i = 0; i < 110; i++) {
      const sp = 0.8 + 0.5 * rnd(i, 3);
      const x = wrapm(rnd(i, 1) * 380 - 70 * t * sp - cx * 0.9, 380) - 30, y = wrapm(rnd(i, 2) * 220 + 280 * t * sp, 220) - 20;
      c.strokeStyle = `rgba(191,217,255,${0.28 + 0.2 * rnd(i, 4)})`;
      c.beginPath(); c.moveTo(x, y); c.lineTo(x - 2, y + 7 * sp); c.stroke();
    }
    const slot = Math.floor(t / 6), ph = t - slot * 6;
    if (rnd(slot, 9) < 0.45 && (ph < 0.08 || (ph > 0.16 && ph < 0.22))) px(0, 0, W, H, "rgba(217,230,255,.22)");
  } else if (kind === "snow") {
    for (let i = 0; i < 80; i++) {
      const sp = 0.5 + rnd(i, 3);
      const x = wrapm(rnd(i, 1) * 360 + Math.sin(t * 1.3 + i) * 6 - 8 * t - cx * (0.4 + 0.4 * sp), 360) - 20, y = wrapm(rnd(i, 2) * 200 + 16 * t * sp, 200) - 10;
      const s = sp > 1.2 ? 2 : 1;
      px(x, y, s, s, `rgba(255,255,255,${0.55 + 0.35 * rnd(i, 5)})`);
    }
  } else if (kind === "dust") {
    for (let i = 0; i < 70; i++) {
      const sp = 0.6 + rnd(i, 3);
      const x = wrapm(rnd(i, 1) * 380 - 110 * t * sp - cx * 0.7, 380) - 30, y = rnd(i, 2) * 190 + Math.sin(t * 2 + i) * 3;
      px(x, y, sp < 1.2 ? 1 : 4, 1, `rgba(242,199,133,${0.25 + 0.3 * rnd(i, 4)})`);
    }
  } else if (kind === "motes" || kind === "pollen") {
    const n = kind === "motes" ? 46 : 26;
    for (let i = 0; i < n; i++) {
      const x = wrapm(rnd(i, 1) * 340 + Math.sin(t * 0.7 + i) * 10 - cx * 0.5, 340) - 10, y = wrapm(rnd(i, 2) * 200 - 7 * t * (0.5 + rnd(i, 3)), 200) - 10;
      const a = 0.25 + 0.5 * (0.5 + 0.5 * Math.sin(t * 2 + i * 1.7));
      const col = kind === "motes" ? [219, 115, 204, a] : [255, 235, 128, a * 0.7];
      px(x - 1, y - 1, 3, 3, `rgba(${col[0]},${col[1]},${col[2]},${col[3] * 0.25})`);
      px(x, y, 1, 1, `rgba(${col[0]},${col[1]},${col[2]},${col[3]})`);
    }
  } else if (kind === "leaves") {
    for (let i = 0; i < 18; i++) {
      const x = wrapm(rnd(i, 1) * 360 + Math.sin(t * 1.1 + i) * 14 - 20 * t - cx * 0.8, 360) - 20, y = wrapm(rnd(i, 2) * 200 + 14 * t * (0.6 + rnd(i, 3)), 200) - 10;
      const flip = Math.sin(t * 3 + i) > 0;
      px(x, y, flip ? 2 : 1, flip ? 1 : 2, "rgba(99,199,77,.8)");
    }
  }
}
