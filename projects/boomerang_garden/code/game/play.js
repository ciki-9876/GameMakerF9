// Garden scene (one 60 s round) and the result screen. Logic lives in garden.js; this file reads input, turns round
// events into feel (particles, score pops, sound, shake) and draws everything with placeholder pixel shapes.
import { Engine, W, H, rng } from "../core/engine.js";
import { Data, tr, Save } from "../core/data.js";
import { Input, ACTIONS } from "../core/input.js";
import { Audio } from "../core/audio.js";
import { text, panel, icon, COL } from "../core/ui.js";
import { TitleScene, pauseMenu } from "../core/scenes.js";
import { Game, T } from "./garden.js";

// Throw on J / X / Space. The core "jump" action also holds W and Up, so it cannot double as the throw key.
ACTIONS.throw = ["KeyJ", "KeyX", "Space"];

const C = {
  lawn: "#3e8948", lawn2: "#63c74d", deep: "#265c42", dark: "#193c3e", path: "#b86f50", path2: "#e4a672",
  bloom: "#fee761", skin: "#e8b796", hat: "#feae34", hat2: "#f77622", cloth: "#124e89", boom: "#f77622", boom2: "#feae34",
};

let rounds = 0;
const bestScore = () => Save.get("best", 0);

export function backdrop(c, t) {
  c.fillStyle = C.deep; c.fillRect(0, 0, W, H);
  for (let i = 0; i < 70; i++) {
    const x = (i * 53) % W, y = (i * 37 + 7) % H, h = 3 + (i % 4) + Math.round(Math.sin(t * 2 + i) * 1);
    c.fillStyle = i % 3 ? C.lawn : C.lawn2;
    c.fillRect(x, y - h, 1, h); c.fillRect(x + 2, y - h + 2, 1, h - 2);
  }
}
export const title = () => new TitleScene({ backdrop, start: () => Engine.go(new PlayScene()) });

export class PlayScene {
  constructor(opts = {}) {
    this.name = "garden";
    this.game = new Game({ seed: T("weeds").seed + rounds++ });
    this.bot = opts.bot || null;
    this.parts = []; this.pops = []; this.trail = [];
    this.r = rng(this.game.weeds.c.seed * 31 + rounds);
    this.paused = null;
  }
  tick() {
    if (this.paused) { this.paused.tick(); return; }
    if (Input.pressed("pause") && !this.bot) {
      this.paused = pauseMenu(() => (this.paused = null), () => Engine.go(title()));
      return;
    }
    const b = this.bot?.() || Input.bot?.();
    const inp = b || { x: Input.axis("move_left", "move_right"), y: Input.axis("move_up", "move_down"), throw: Input.pressed("throw") || Input.pressed("action") };
    const g = this.game;
    g.tick(inp);
    for (const e of g.events) this.feel(e);
    if (g.boom.flying) this.trail.push({ x: g.boom.x, y: g.boom.y, a: g.boom.angle });
    if (this.trail.length > 4 || (!g.boom.flying && this.trail.length)) this.trail.shift();
    for (const p of this.parts) { p.x += p.vx; p.y += p.vy; p.vy += 0.08; p.life--; }
    this.parts = this.parts.filter((p) => p.life > 0);
    for (const p of this.pops) { p.y -= 0.35; p.life--; }
    this.pops = this.pops.filter((p) => p.life > 0);
    if (g.over) Engine.go(new ResultScene(g, this.bot));
  }
  feel(e) {
    if (e.type === "throw") { Audio.play("jump", 0.5); this.combo = null; }
    else if (e.type === "catch") Audio.play("ui_click", 0.7);
    else if (e.type === "over") Audio.play("fanfare");
    else if (e.type === "cut") {
      Audio.play("hit", 0.4 + 0.15 * e.pts);
      for (let i = 0; i < 3 + e.pts * 2; i++) {
        this.parts.push({ x: e.x + (this.r() - 0.5) * 8, y: e.y - 2, vx: (this.r() - 0.5) * 1.6, vy: -0.6 - this.r() * 1.2,
          life: 18 + Math.floor(this.r() * 14), col: this.r() < 0.5 ? C.lawn2 : e.pts === 3 && this.r() < 0.3 ? C.bloom : C.deep });
      }
      this.pops.push({ x: e.x, y: e.y - 8, s: "+" + e.pts, col: e.pts === 3 ? COL.fly : COL.bone, life: 36 });
      if (e.combo >= this.game.round.combo_shake) {
        Engine.shake(0.18);
        // one combo label per throw, following the latest cut
        if (!this.combo || !this.pops.includes(this.combo)) { this.combo = { col: COL.gold }; this.pops.push(this.combo); }
        Object.assign(this.combo, { x: e.x, y: e.y - 18, s: tr("hud.combo", e.combo), life: 45 });
      }
    }
  }
  draw(c) {
    drawGarden(c, this.game);
    for (const p of this.parts) { c.fillStyle = p.col; c.fillRect(Math.round(p.x), Math.round(p.y), 1, 2); }
    drawGardener(c, this.game);
    drawBoomerang(c, this.game, this.trail);
    for (const p of this.pops) text(c, p.s, p.x, p.y, { align: "center", color: p.col });
    drawHud(c, this.game);
    if (this.game.time < 4) {
      c.fillStyle = "rgba(24,20,37,.7)"; c.fillRect(0, H - 16, W, 16);
      text(c, tr("start.hint"), W / 2, H - 14, { align: "center", color: COL.bone });
    }
    this.paused?.draw(c);
  }
}

export class ResultScene {
  constructor(game, bot = null) {
    this.name = "result"; this.game = game; this.bot = bot; this.t = 0;
    this.best = bestScore();
    this.newBest = game.score > this.best;
    if (this.newBest) { Save.set("best", game.score); this.best = game.score; }
  }
  tick() {
    this.t += 1 / 60;
    if (this.bot) { if (this.t > 4) Engine.go(new PlayScene({ bot: this.bot })); return; }
    if (this.t < 0.6) return;       // don't let a mashed throw key skip the result
    if (Input.pressed("ui_cancel") || Input.pressed("pause")) return Engine.go(title());
    if (Input.pressed("ui_accept") || Input.pressed("throw")) { Audio.play("ui_confirm"); Engine.go(new PlayScene()); }
  }
  draw(c) {
    const g = this.game;
    drawGarden(c, g); drawGardener(c, g); drawHud(c, g);
    c.fillStyle = "rgba(15,11,25,.6)"; c.fillRect(0, 0, W, H);
    const w = 180, h = 104, x = (W - w) / 2, y = 38;
    panel(c, "panel", x, y, w, h);
    text(c, tr("end.title"), W / 2, y + 8, { align: "center", color: COL.gold });
    text(c, tr("end.score", g.score), W / 2, y + 28, { align: "center", color: COL.fly });
    text(c, tr("end.cut", g.cutCount, g.bestCombo), W / 2, y + 44, { align: "center" });
    text(c, tr("end.best", this.best), W / 2, y + 60, { align: "center", color: COL.dim });
    if (this.newBest && Math.floor(this.t * 3) % 2 === 0) text(c, tr("end.new_best"), W / 2, y + 74, { align: "center", color: COL.rose });
    if (this.t >= 0.6) text(c, tr("end.hint"), W / 2, y + h + 8, { align: "center", color: COL.bone });
  }
}

// ---- drawing (placeholder shapes until the art batch lands)

function drawGarden(c, g) {
  const wc = g.weeds.c, gx = wc.left, gy = wc.top, gw = wc.cols * wc.cell, gh = wc.rows * wc.cell;
  c.fillStyle = C.path; c.fillRect(0, 16, W, H - 16);
  c.fillStyle = C.path2;
  for (let i = 0; i < 90; i++) c.fillRect((i * 71) % W, 18 + ((i * 29) % (H - 20)), 2, 1);
  c.fillStyle = C.dark; c.fillRect(gx - 2, gy - 2, gw + 4, gh + 4);
  for (const cell of g.weeds.cells) {
    const x = gx + cell.i * wc.cell, y = gy + cell.j * wc.cell;
    c.fillStyle = (cell.i + cell.j) % 2 ? C.lawn : "#438c4a";
    c.fillRect(x, y, wc.cell, wc.cell);
  }
  for (const cell of g.weeds.cells) drawWeed(c, g.weeds, cell);
}

function drawWeed(c, weeds, cell) {
  const st = weeds.stage(cell), x = Math.round(cell.x), y = Math.round(cell.y) + 5;
  if (!st) {
    if (cell.g > 0.12) { c.fillStyle = C.lawn2; c.fillRect(x - 1, y - 2, 1, 2); c.fillRect(x + 2, y - 1, 1, 1); }
    return;
  }
  const blades = [2, 4, 6][st - 1], hgt = [4, 7, 10][st - 1];
  c.fillStyle = "rgba(25,60,62,.5)"; c.fillRect(x - blades - 1, y, blades * 2 + 3, 2);
  for (let k = 0; k < blades; k++) {
    const bx = x - blades + k * 2 + (k % 2), bh = hgt - ((k * 3) % 3);
    c.fillStyle = C.dark; c.fillRect(bx, y - bh, 2, bh);
    c.fillStyle = k % 2 ? C.deep : C.lawn2; c.fillRect(bx, y - bh, 1, bh - 1);
  }
  if (st === 3) { c.fillStyle = C.bloom; c.fillRect(x - 1, y - hgt - 2, 2, 2); c.fillRect(x + 3, y - hgt + 1, 1, 1); }
}

function drawGardener(c, g) {
  const p = g.p, x = Math.round(p.x), y = Math.round(p.y);
  const bob = p.moving ? Math.floor(g.time * 8) % 2 : 0;
  c.fillStyle = "rgba(24,20,37,.35)"; c.fillRect(x - 5, y - 1, 10, 3);
  c.fillStyle = C.cloth; c.fillRect(x - 4, y - 9 - bob, 8, 8);
  c.fillStyle = "#0099db"; c.fillRect(x - 3, y - 8 - bob, 2, 6);
  c.fillStyle = C.dark; c.fillRect(x - 3, y - 2, 2, 2 - bob); c.fillRect(x + 1, y - 2, 2, 1 + bob);
  c.fillStyle = C.skin; c.fillRect(x - 3, y - 14 - bob, 6, 5);
  c.fillStyle = COL.ink;
  if (p.fy >= 0) { c.fillRect(x - 2 + Math.max(0, p.fx), y - 12 - bob, 1, 1); c.fillRect(x + 1 + Math.min(0, p.fx), y - 12 - bob, 1, 1); }
  c.fillStyle = C.hat2; c.fillRect(x - 6, y - 15 - bob, 12, 2);
  c.fillStyle = C.hat; c.fillRect(x - 3, y - 18 - bob, 6, 3); c.fillRect(x - 5, y - 15 - bob, 10, 1);
  if (!g.boom.flying && !g.over) {
    // aim guide: faint dots along the facing, the boomerang in hand
    const l = Math.hypot(p.fx, p.fy) || 1;
    c.fillStyle = "rgba(234,212,170,.45)";
    for (let s = 16; s <= g.boom.c.range; s += 10) c.fillRect(Math.round(p.x + (p.fx / l) * s), Math.round(g.handY + (p.fy / l) * s), 1, 1);
    boomShape(c, x + Math.sign(p.fx || 1) * 6, y - 7 - bob, 0.6, 0.7);
  }
}

function boomShape(c, x, y, a, scale = 1) {
  c.save();
  c.translate(Math.round(x), Math.round(y)); c.rotate(a); c.scale(scale, scale);
  c.fillStyle = C.dark; c.fillRect(-5, -2, 7, 4); c.fillRect(-2, -5, 4, 7);
  c.fillStyle = C.boom; c.fillRect(-4, -1, 6, 2); c.fillRect(-1, -4, 2, 6);
  c.fillStyle = C.boom2; c.fillRect(-4, -1, 3, 1); c.fillRect(-1, -4, 1, 3);
  c.restore();
}

function drawBoomerang(c, g, trail) {
  if (!g.boom.flying) return;
  trail.forEach((t, i) => { c.globalAlpha = 0.12 + i * 0.08; boomShape(c, t.x, t.y, t.a); });
  c.globalAlpha = 1;
  c.fillStyle = "rgba(24,20,37,.3)"; c.fillRect(Math.round(g.boom.x) - 3, Math.round(g.boom.y) + 6, 6, 2);
  boomShape(c, g.boom.x, g.boom.y, g.boom.angle);
}

function drawHud(c, g) {
  c.fillStyle = "#181425"; c.fillRect(0, 0, W, 16);
  c.fillStyle = "#3a4466"; c.fillRect(0, 16, W, 1);
  text(c, tr("hud.score", g.score), 6, 3, { color: COL.fly });
  text(c, tr("hud.best", bestScore()), W / 2, 3, { align: "center", color: COL.dim });
  const left = Math.ceil(g.left), warn = left <= g.round.warn_seconds;
  const hasIcon = icon(c, "clock", W - 52, 1);
  text(c, tr("hud.time", left), W - 6, 3, { align: "right", color: warn && Math.floor(g.time * 4) % 2 === 0 ? COL.rose : warn ? COL.gold : COL.bone });
  if (!hasIcon) { c.fillStyle = COL.dim; c.fillRect(W - 48, 6, 4, 4); }
  const frac = g.left / g.round.seconds;
  c.fillStyle = warn ? COL.rose : COL.mint; c.fillRect(0, 15, Math.round(W * frac), 1);
}
