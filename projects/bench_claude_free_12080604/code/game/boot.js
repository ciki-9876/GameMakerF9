// Magnet Cart: title → endless run (SYS-CART). The cart rolls right on its own; hold Space (the "jump" action) to let
// the magnet pull it up to the bridge rail over a gap, release to drop back down. Falling into a pit ends the run.
// Logic lives in cart.js; this file only wires input, feedback and drawing.
import { Engine, W, H, rnd, wrapm } from "../core/engine.js";
import { Data, tr, Save } from "../core/data.js";
import { Input } from "../core/input.js";
import { Audio } from "../core/audio.js";
import { Assets, Sprite } from "../core/assets.js";
import { text, COL } from "../core/ui.js";
import { TitleScene, pauseMenu } from "../core/scenes.js";
import { CartSim, botPlay, laneY } from "./cart.js";

const C = { rock: "#262b44", rockHi: "#3a4466", rail: "#8b9bb4", railHi: "#c0cbdc", tie: "#733e39", chain: "#5a6988",
  cart: "#be4a2f", cartDk: "#733e39", wheel: "#181425", magnet: "#e43b44", tip: "#c0cbdc", field: "#fee761", pit: "#0f0b19" };

export class RunScene {
  constructor(seed = 1) { this.name = "run"; this.seed = seed; }
  enter() {
    this.sim = new CartSim(this.seed);
    this.best = Save.get("best_score", 0);
    this.over = 0;            // ticks since the run ended (0 = still running)
    this.newBest = false;
    this.pause = null;
    this.pops = [];           // "+10" pickup popups: { x (world), y, text, color, t }
    // sprites from specs/voxel (cart: 3-frame roll; gold_ore: the ore prop); drawn as blocks when missing
    this.cartSpr = Assets.has("cart") ? new Sprite("cart", "roll") : null;
    this.oreSpr = Assets.has("gold_ore") ? new Sprite("gold_ore", "idle") : null;
  }
  tick() {
    if (this.pause) { this.pause.tick(); return; }
    const s = this.sim;
    for (const p of this.pops) { p.t++; p.y -= 0.5; }
    this.pops = this.pops.filter((p) => p.t < 40);
    if (this.over) {
      this.over++;
      if (Input.pressed("ui_cancel")) return Engine.go(title());
      const again = Input.bot ? this.over > 60 : this.over > 30 && Input.pressed("jump");
      if (again) Engine.go(new RunScene(this.seed + 1));
      return;
    }
    if (Input.pressed("pause")) {
      this.pause = pauseMenu(() => (this.pause = null), () => Engine.go(title()));
      return;
    }
    const b = Input.bot?.();
    s.step(b ? !!b.jump : Input.held("jump"));
    if (s.state !== "air") this.cartSpr?.tick();       // wheels only turn on a rail
    for (const e of s.events) {
      if (e === "clamp") { Audio.play("jump", 0.7); Engine.flash(C.field, 0.12); }
      if (e === "land") { Audio.play("land"); Engine.shake(0.25); }
      if (e === "fall") this.end();
      if (e.pick) {
        const k = s.P.ores[e.pick];
        Audio.play("coin", e.pick === "gem" ? 1 : 0.6);
        this.pops.push({ x: e.x, y: e.y - 8, text: "+" + e.value, color: k?.shine || COL.fly, t: 0 });
        if (e.pick === "gem") Engine.flash(k?.color || COL.sky, 0.15);
      }
    }
  }
  end() {
    const score = this.sim.score;
    this.over = 1;
    this.newBest = score > this.best;
    if (this.newBest) { this.best = score; Save.set("best_score", score); }
    Audio.play("death");
    Engine.shake(0.5);
    Engine.stop(0.08);
  }

  draw(c) {
    const s = this.sim, P = s.P, cam = Math.round(s.x - P.cart_screen_x);
    drawCave(c, cam, Engine.frame);
    drawRails(c, s, cam);
    drawOres(c, s, cam, Engine.frame, this.oreSpr);
    drawCart(c, s, P.cart_screen_x, Engine.frame, this.cartSpr);
    for (const p of this.pops) text(c, p.text, p.x - cam, p.y, { align: "center", color: p.color });
    text(c, tr("hud.score", s.score), 6, 3, { color: COL.fly });
    text(c, tr("hud.dist", s.distance), 6, 15, { color: COL.dim });
    text(c, tr("hud.best", Math.max(this.best, s.score)), W - 6, 3, { align: "right", color: COL.dim });
    if (s.ticks < 300 && !this.over) text(c, tr("run.hint"), W / 2, H - 16, { align: "center", color: COL.bone });
    if (this.over) {
      c.fillStyle = "rgba(15,11,25,.65)"; c.fillRect(0, 0, W, H);
      text(c, tr("over.title"), W / 2, 40, { align: "center", color: COL.rose });
      text(c, tr("over.score", s.score), W / 2, 60, { align: "center", color: COL.fly });
      text(c, tr("over.dist", s.distance), W / 2, 76, { align: "center" });
      text(c, tr("over.ores", s.picked.ore || 0, s.picked.gem || 0), W / 2, 88, { align: "center" });
      text(c, this.newBest ? tr("over.new") : tr("hud.best", this.best), W / 2, 104, { align: "center", color: this.newBest ? COL.fly : COL.dim });
      if (this.over > 30) text(c, tr("over.retry"), W / 2, 130, { align: "center", color: COL.dim });
    }
    this.pause?.draw(c);
  }
}

function drawCave(c, cam, f) {
  c.fillStyle = "#181425"; c.fillRect(0, 0, W, H);
  // far rock speckles, half-speed parallax
  for (let i = 0; i < 40; i++) {
    const x = wrapm(rnd(i, 1) * 640 - cam * 0.5, 640) - 160, y = 20 + rnd(i, 2) * 120;
    c.fillStyle = "#262b44"; c.fillRect(Math.round(x), Math.round(y), 2 + Math.round(rnd(i, 3) * 6), 2 + Math.round(rnd(i, 4) * 3));
  }
  // ceiling with stalactites
  c.fillStyle = C.rock; c.fillRect(0, 0, W, 14);
  for (let x = -(cam % 16) - 16; x < W; x += 16) {
    const k = Math.floor((x + cam) / 16), h = 2 + Math.round(rnd(k, 7) * 8);
    c.fillRect(Math.round(x) + 4, 14, 8, h); c.fillRect(Math.round(x) + 6, 14 + h, 4, 3);
  }
}

function drawRails(c, s, cam) {
  const P = s.P, ly = P.rail_low_y, hy = P.rail_high_y;
  for (const r of s.track.lows) {
    const x0 = Math.max(-4, r.x0 - cam), x1 = Math.min(W + 4, r.x1 - cam);
    if (x1 <= x0) continue;
    c.fillStyle = C.rockHi; c.fillRect(x0, ly + 4, x1 - x0, H - ly);
    c.fillStyle = C.rock; c.fillRect(x0, ly + 10, x1 - x0, H - ly);
    c.fillStyle = C.tie;
    for (let x = Math.ceil((r.x0) / 10) * 10; x < r.x1; x += 10) if (x - cam > -4 && x - cam < W) c.fillRect(x - cam, ly + 2, 4, 3);
    c.fillStyle = C.rail; c.fillRect(x0, ly, x1 - x0, 2);
    c.fillStyle = C.railHi; c.fillRect(x0, ly, x1 - x0, 1);
  }
  for (const r of s.track.highs) {
    const x0 = Math.max(-4, r.x0 - cam), x1 = Math.min(W + 4, r.x1 - cam);
    if (x1 <= x0) continue;
    c.fillStyle = C.chain;
    for (let x = Math.ceil((r.x0 + 6) / 24) * 24; x < r.x1 - 4; x += 24) {
      const sx = x - cam;
      if (sx < -2 || sx > W) continue;
      for (let y = 14; y < hy - 3; y += 4) c.fillRect(sx + (y % 8 ? 1 : 0), y, 1, 3);
    }
    c.fillStyle = C.rail; c.fillRect(x0, hy - 3, x1 - x0, 3);
    c.fillStyle = C.railHi; c.fillRect(x0, hy - 1, x1 - x0, 1);
  }
}

function drawOres(c, s, cam, f, spr) {
  const m = spr && Assets.meta.gold_ore, fh = m?.anims?.idle?.frames?.[0]?.[3] ?? 0;
  const oy = m?.origin ? m.origin[1] - fh / 2 : 0;           // centre the prop on the lane
  for (const o of s.track.ores) {
    const sx = Math.round(o.x - cam);
    if (o.taken || sx < -8 || sx > W + 8) continue;
    const k = s.P.ores[o.kind] || {}, r = Math.floor((k.size ?? 7) / 2);
    const y = Math.round(laneY(s.P, o.lane) + (Math.floor((f + o.x) / 20) % 2));      // gentle bob
    if (o.lane === "high") { c.fillStyle = C.chain; c.fillRect(sx, s.P.rail_high_y, 1, y - r - s.P.rail_high_y + 1); }
    if (o.kind === "ore" && spr) { spr.draw(c, sx, y + oy); continue; }
    c.fillStyle = k.color || COL.gold;
    if (o.kind === "gem") {                                     // diamond
      for (let i = -r; i <= r; i++) { const w = r - Math.abs(i); c.fillRect(sx - w, y + i, w * 2 + 1, 1); }
    } else c.fillRect(sx - r, y - r + 1, r * 2 + 1, r * 2 - 1);
    c.fillStyle = k.shine || COL.fly; c.fillRect(sx - 1, y - r + 1, 2, 1);
  }
}

function drawCart(c, s, sx, f, spr) {
  const P = s.P, w = P.cart_w, h = P.cart_h, x = Math.round(sx - w / 2), y = Math.round(s.y);
  if (s.magnet && s.state !== "high") {        // field sparks between the magnet and the rail
    c.fillStyle = C.field;
    for (let i = 0; i < 4; i++) {
      const yy = P.rail_high_y + wrapm(f * 3 + i * 9, Math.max(1, y - P.rail_high_y));
      c.fillRect(x + 4 + ((i * 5 + f) % 10), Math.round(yy), 1, 2);
    }
  }
  if (spr) { spr.draw(c, sx, y + h); return; }   // sprite origin = wheels on the rail
  c.fillStyle = C.magnet; c.fillRect(x + 5, y - 1, 8, 4);          // magnet on the roof
  c.fillStyle = C.tip; c.fillRect(x + 5, y - 1, 2, 2); c.fillRect(x + 11, y - 1, 2, 2);
  c.fillStyle = C.cartDk; c.fillRect(x, y + 3, w, h - 6);
  c.fillStyle = C.cart; c.fillRect(x + 1, y + 4, w - 2, h - 9);
  c.fillStyle = "#e4a672"; c.fillRect(x + 3, y + 3, 3, 2); c.fillRect(x + 9, y + 2, 4, 3);   // ore heap
  c.fillStyle = C.wheel; const spin = (Math.floor(s.x / 3) % 2);
  c.fillRect(x + 2, y + h - 3, 4, 3); c.fillRect(x + w - 6, y + h - 3, 4, 3);
  c.fillStyle = C.rail; c.fillRect(x + 3 + spin, y + h - 2, 1, 1); c.fillRect(x + w - 5 + spin, y + h - 2, 1, 1);
}

function backdrop(c, t) { drawCave(c, Math.floor(t * 40), Math.floor(t * 60)); }
export const title = () => new TitleScene({ backdrop, start: () => Engine.go(new RunScene(Engine.frame)) });

export async function boot(engine) {
  if (engine.query.bot) Input.bot = () => ({ jump: engine.scene?.sim ? botPlay(engine.scene.sim) : false });
  engine.go(engine.query.bot ? new RunScene(1) : title());
}
