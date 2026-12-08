// Tower defense screens: title → map → result. The map is drawn once into an off-screen canvas (ground tiles, road,
// decor, the core); towers, enemies, shots and effects on top; the HUD strip on top of the screen holds lives, gold,
// the wave counter, the tower palette and the next-wave button. Keyboard (cursor + keys), mouse and the bot all work.
import { Engine, W, H, clamp, rnd } from "../core/engine.js";
import { Data, tr, Save } from "../core/data.js";
import { Input } from "../core/input.js";
import { Assets, Sprite, Fx } from "../core/assets.js";
import { Audio } from "../core/audio.js";
import { text, panel, icon, COL, measure } from "../core/ui.js";
import { TitleScene, pauseMenu } from "../core/scenes.js";
import { Game, TILE, MAP_Y, maps, towerStats, upgradeCost, sellValue } from "./td.js";
import { TdBot } from "./bot.js";

const THEMES = {
  meadow: { g: ["#3e8948", "#438f4c", "#4a9a52", "#3a7f44"], road: ["#b86f50", "#c28569", "#a8624a"], edge: "#265c42", deco: ["#265c42", "#193c3e", "#63c74d"], sky: "#193c3e" },
  desert: { g: ["#e4a672", "#d9995f", "#eab485", "#d18d55"], road: ["#b86f50", "#a8624a", "#9b5a43"], edge: "#be4a2f", deco: ["#be4a2f", "#733e39", "#feae34"], sky: "#733e39" },
  snow: { g: ["#c0cbdc", "#d4dce8", "#b6c2d6", "#e2e8f0"], road: ["#8b9bb4", "#7d8da6", "#5a6988"], edge: "#5a6988", deco: ["#3a4466", "#265c42", "#ffffff"], sky: "#3a4466" },
  crypt: { g: ["#3a4466", "#353f5e", "#404b6e", "#323a58"], road: ["#5a6988", "#68779a", "#4e5c7c"], edge: "#262b44", deco: ["#181425", "#262b44", "#feae34"], sky: "#181425" },
};
const theme = (m) => THEMES[m.theme] || THEMES[Data.project().td_theme] || THEMES.meadow;
const mkCanvas = (w, h) => { const c = globalThis.OffscreenCanvas ? new OffscreenCanvas(w, h) : Object.assign(document.createElement("canvas"), { width: w, height: h }); return c; };

function paintMap(g) {
  const m = g.map, th = theme(g.def), cv = mkCanvas(W, H), c = cv.getContext("2d");
  c.fillStyle = th.sky; c.fillRect(0, 0, W, H);
  for (let y = 0; y < m.h; y++) for (let x = 0; x < m.w; x++) {
    const ch = m.grid[y][x], px = x * TILE, py = MAP_Y + y * TILE, road = "#SE".includes(ch);
    const pal = road ? th.road : th.g;
    // one base colour per surface, with soft large patches on grass and pebbles on the road (no checkerboard)
    c.fillStyle = road ? pal[0] : (rnd(Math.floor(x / 3), Math.floor(y / 2)) > 0.55 ? pal[1] : pal[0]); c.fillRect(px, py, TILE, TILE);
    for (let i = 0; i < (road ? 5 : 7); i++) {
      c.fillStyle = pal[1 + ((i + x * 3 + y) % (pal.length - 1))];
      const sx = px + Math.floor(rnd(x * 7 + i, y) * 15), sy = py + Math.floor(rnd(x, y * 5 + i) * 15);
      c.fillRect(sx, sy, road ? 2 : 1, road ? 1 : 2);
    }
    if (road) {                        // darker rim where the road meets grass
      c.fillStyle = "rgba(0,0,0,.18)";
      const g_ = (dx, dy) => !"#SE".includes(m.grid[y + dy]?.[x + dx] ?? "#");
      if (g_(0, -1)) c.fillRect(px, py, TILE, 1);
      if (g_(0, 1)) c.fillRect(px, py + TILE - 1, TILE, 1);
      if (g_(-1, 0)) c.fillRect(px, py, 1, TILE);
      if (g_(1, 0)) c.fillRect(px + TILE - 1, py, 1, TILE);
    } else if (ch === ".") {
      if (rnd(x, y * 3) > 0.7) { c.fillStyle = th.deco[2]; c.fillRect(px + 4 + Math.floor(rnd(y, x) * 8), py + 5 + Math.floor(rnd(x, y) * 7), 1, 2); }
    } else if (rnd(x, y * 9) > 0.45) {  // decor: a round bush (never buildable)
      c.fillStyle = "rgba(0,0,0,.25)"; c.fillRect(px + 3, py + 12, 11, 3);
      for (const [ox, oy, r] of [[5, 8, 4], [10, 8, 4], [8, 5, 4]]) { c.fillStyle = th.deco[0]; c.beginPath(); c.arc(px + ox, py + oy, r, 0, 7); c.fill(); }
      c.fillStyle = th.deco[2]; c.fillRect(px + 6, py + 3, 2, 1); c.fillRect(px + 10, py + 6, 1, 1); c.fillRect(px + 4, py + 7, 1, 1);
    } else {                            // decor: a boulder
      c.fillStyle = "rgba(0,0,0,.25)"; c.fillRect(px + 2, py + 12, 12, 3);
      c.fillStyle = "#5a6988"; c.fillRect(px + 3, py + 5, 10, 8); c.fillRect(px + 4, py + 4, 8, 10);
      c.fillStyle = "#8b9bb4"; c.fillRect(px + 4, py + 5, 6, 3);
      c.fillStyle = "#3a4466"; c.fillRect(px + 4, py + 12, 9, 1); c.fillRect(px + 12, py + 6, 1, 6);
    }
  }
  // buildable cells get a faint grid so players see where towers go
  c.fillStyle = "rgba(255,255,255,.05)";
  for (let y = 0; y < m.h; y++) for (let x = 0; x < m.w; x++) if (m.grid[y][x] === ".") { c.fillRect(x * TILE, MAP_Y + y * TILE, TILE, 1); c.fillRect(x * TILE, MAP_Y + y * TILE, 1, TILE); }
  return cv;
}

export class PlayScene {
  constructor(index = 0, opts = {}) { this.index = index; this.opts = opts; this.name = "play"; }
  enter() {
    this.g = new Game(Data, this.index, { seed: 7 + this.index });
    this.bg = paintMap(this.g);
    this.cur = [Math.floor(this.g.map.w / 2), Math.floor(this.g.map.h / 2)];
    this.sel = Data.rows("towers")[0]?.id; this.fx = []; this.floats = []; this.speed = 1; this.paused = null; this.t = 0;
    this.bot = Engine.query.bot || this.opts.bot ? new TdBot(this.g) : null;
    if (this.bot) this.speed = 2;
    this.sprites = new Map(); this.towerSprites = new Map();
    this.seen = 0; this.banner = { text: tr("td.map", this.index + 1, Data.field(this.g.def, "title")), t: 2.5 };
    Audio.music(Data.project().music?.level || "music_battle");
  }
  tick() {
    if (this.paused) { this.paused.tick(); return; }
    if (Input.pressed("pause")) { this.paused = pauseMenu(() => (this.paused = null), () => Engine.go(title())); return; }
    this.t += 1 / 60;
    this.input();
    for (let i = 0; i < this.speed; i++) { this.bot?.tick(); this.g.tick(); this.react(); }
    for (const s of this.sprites.values()) s.tick();
    Fx.tick(this.fx);
    for (const f of this.floats) { f.t -= 1 / 60; f.y -= 0.3; }
    this.floats = this.floats.filter((f) => f.t > 0);
    if (this.banner) { this.banner.t -= 1 / 60; if (this.banner.t <= 0) this.banner = null; }
    if (this.g.done) { this.endT = (this.endT || 0) + 1 / 60; if (this.endT > 1.2) Engine.go(new ResultScene(this.g, this.opts)); }
  }
  input() {
    const g = this.g, m = Input.mouse, types = Data.rows("towers");
    const mv = (dx, dy) => { this.cur = [clamp(this.cur[0] + dx, 0, g.map.w - 1), clamp(this.cur[1] + dy, 0, g.map.h - 1)]; };
    if (Input.pressed("ui_left")) mv(-1, 0);
    if (Input.pressed("ui_right")) mv(1, 0);
    if (Input.pressed("ui_up")) mv(0, -1);
    if (Input.pressed("ui_down")) mv(0, 1);
    if (m.inside && m.moved && m.y >= MAP_Y) this.cur = [clamp(Math.floor(m.x / TILE), 0, g.map.w - 1), clamp(Math.floor((m.y - MAP_Y) / TILE), 0, g.map.h - 1)];
    types.forEach((t, i) => { if (Input.keyPressed("Digit" + (i + 1))) { this.sel = t.id; Audio.play("ui_click"); } });
    if (Input.keyPressed("KeyF")) { this.speed = this.speed === 1 ? 2 : 1; Audio.play("ui_click"); }
    if (Input.keyPressed("KeyN") || Input.keyPressed("Enter")) this.callWave();
    const clickMap = Input.clicked(0) && m.y >= MAP_Y, clickHud = Input.clicked(0) && m.y < MAP_Y;
    if (clickHud) {
      for (const b of this.hudButtons || []) if (m.x >= b.x && m.x < b.x + b.w) b.do();
    }
    const [x, y] = this.cur;
    if (Input.keyPressed("Space") || Input.keyPressed("KeyJ") || clickMap) {
      if (g.towerAt(x, y)) { if (g.upgrade(x, y)) this.say("+", x, y, COL.fly, "upgrade"); else Audio.play("ui_click"); }
      else if (g.build(x, y, this.sel)) { /* react() plays the sound */ }
      else if (g.map.buildable(x, y)) this.float(tr("td.no_gold"), x * TILE + 8, MAP_Y + y * TILE, COL.rose);
    }
    if (Input.keyPressed("KeyX") || Input.keyPressed("Backspace") || Input.clicked(2)) {
      const t = g.towerAt(x, y);
      if (t && g.sell(x, y)) this.float("+" + sellValue(t), t.x, t.y - 8, COL.fly);
    }
  }
  callWave() { if (this.g.callWave()) Audio.play("ui_confirm"); }
  float(s, x, y, color) { this.floats.push({ s, x, y, color, t: 0.9 }); }
  say(s, x, y, color, snd) { Audio.play(snd); this.float(s, x * TILE + 8, MAP_Y + y * TILE, color); }
  react() {
    const g = this.g;
    for (; this.seen < g.events.length; this.seen++) {
      const e = g.events[this.seen];
      switch (e.type) {
        case "build": Audio.play("build"); Fx.spawn(this.fx, "fx_dust", e.x * TILE + 8, MAP_Y + e.y * TILE + 12); break;
        case "upgrade": Fx.spawn(this.fx, "fx_sparkle", e.x * TILE + 8, MAP_Y + e.y * TILE + 4); break;
        case "sell": Audio.play("coin"); Fx.spawn(this.fx, "fx_smoke", e.x * TILE + 8, MAP_Y + e.y * TILE + 8); break;
        case "shoot": if (this.speed === 1 || this.seen % 3 === 0) Audio.play(Data.row("towers", e.id).sfx || "shoot"); break;
        case "hit": Fx.spawn(this.fx, e.kind === "frost" ? "fx_sparkle" : "fx_hit", e.x, e.y - 4); break;
        case "boom": Fx.spawn(this.fx, "fx_explosion", e.x, e.y - 4); Audio.play("explosion"); Engine.shake(0.08); break;
        case "kill": Fx.spawn(this.fx, "fx_smoke", e.x, e.y - 4); this.float("+" + e.gold, e.x, e.y - 12, COL.fly); Audio.play("coin"); break;
        case "leak": Audio.play("hurt"); Engine.shake(0.3); Engine.flash("#e43b44", 0.25); break;
        case "wave": this.banner = { text: tr("td.wave_in", e.n, e.total), t: 1.6 }; Audio.play("wave"); break;
        case "wave_clear": this.float(tr("td.wave_bonus", e.gold), W / 2, 60, COL.mint); break;
        case "bonus": this.float(tr("td.call_bonus", e.gold), W - 40, 28, COL.fly); break;
        case "win": Audio.play("fanfare"); break;
        case "lose": Audio.play("death"); Engine.flash("#e43b44", 0.5); break;
      }
    }
  }
  sprite(e) {
    let s = this.sprites.get(e.uid);
    if (!s) { s = new Sprite(e.E.sprite || e.id, "walk_e"); this.sprites.set(e.uid, s); }
    s.play("walk_" + e.dir);
    if (e.hurtT > 0.1) s.flash = 0.08;
    return s;
  }
  draw(c) {
    const g = this.g;
    c.drawImage(this.bg, 0, 0);
    // the core at E
    const [ex, ey] = g.map.E || [0, 0], cx = ex * TILE + 8, cy = MAP_Y + ey * TILE + 14;
    if (!this.core) this.core = Assets.has("crystal_core") ? new Sprite("crystal_core", "default") : null;
    if (this.core) { this.core.tick(); this.core.draw(c, cx, cy); }
    else { c.fillStyle = COL.sky; c.fillRect(cx - 4, cy - 14, 8, 12); }
    const [qx, qy] = this.cur, hover = g.towerAt(qx, qy);
    // range ring for the hovered tower, or the tower about to be built
    const T = hover ? hover.T : Data.row("towers", this.sel), lvl = hover ? hover.lvl : 1;
    if (!this.bot && T.id && (hover || g.map.buildable(qx, qy))) ring(c, qx * TILE + 8, MAP_Y + qy * TILE + 8, towerStats(T, lvl).range, hover ? COL.sky : g.canBuild(qx, qy, T.id) ? COL.mint : COL.rose);
    // towers and enemies, back to front
    const things = [...g.towers.map((t) => ({ y: t.y, t })), ...g.enemies.map((e) => ({ y: e.y + (e.air ? 10 : 0), e }))].sort((a, b) => a.y - b.y);
    for (const o of things) {
      if (o.t) this.drawTower(c, o.t);
      else {
        const e = o.e, s = this.sprite(e), lift = e.air ? -6 - Math.sin(this.t * 6 + e.uid) * 2 : 0;
        if (e.air) { c.fillStyle = "rgba(0,0,0,.25)"; c.fillRect(Math.round(e.x) - 4, Math.round(e.y) + 4, 8, 2); }
        s.draw(c, e.x, e.y + 6 + lift);
        if (e.slowT > 0) { c.fillStyle = "rgba(44,232,245,.55)"; c.fillRect(Math.round(e.x) - 5, Math.round(e.y) + 5 + lift, 10, 2); }
        if (e.hp < e.maxHp) bar(c, e.x - 6, e.y - 12 + lift, 12, e.hp / e.maxHp);
      }
    }
    for (const p of g.shots) shot(c, p);
    Fx.draw(this.fx, c);
    for (const f of this.floats) text(c, f.s, f.x, f.y, { align: "center", color: f.color });
    if (!this.bot) cursor(c, qx, qy, this.t);
    this.hud(c, hover);
    if (this.banner) {
      const a = Math.min(1, this.banner.t * 2), w = measure(c, this.banner.text) + 24;
      c.globalAlpha = a; panel(c, "panel", W / 2 - w / 2, 70, w, 22); text(c, this.banner.text, W / 2, 76, { align: "center", color: COL.fly }); c.globalAlpha = 1;
    }
    this.paused?.draw(c);
  }
  drawTower(c, t) {
    let s = this.towerSprites.get(t);
    if (!s) { s = Assets.has(t.T.sprite) ? new Sprite(t.T.sprite, "default") : null; this.towerSprites.set(t, s); }
    c.fillStyle = "rgba(0,0,0,.25)"; c.fillRect(t.x - 6, t.y + 4, 12, 3);
    if (s) s.draw(c, t.x, t.y + 7);
    else { c.fillStyle = t.T.color || COL.bone; c.fillRect(t.x - 5, t.y - 8, 10, 14); }
    for (let i = 0; i < t.lvl; i++) { c.fillStyle = COL.fly; c.fillRect(t.x - 4 + i * 3, t.y + 5, 2, 2); }
  }
  hud(c, hover) {
    const g = this.g, types = Data.rows("towers");
    panel(c, "panel", 0, 0, W, MAP_Y);
    icon(c, "heart", 4, 2) || (c.fillStyle = COL.rose, c.fillRect(6, 6, 8, 8));
    text(c, String(g.lives), 22, 5, { color: g.lives <= 5 ? COL.rose : COL.bone });
    icon(c, "coin", 40, 2) || (c.fillStyle = COL.gold, c.fillRect(42, 6, 8, 8));
    text(c, String(g.gold), 58, 5, { color: COL.fly });
    text(c, tr("td.wave", Math.min(g.wave, g.waves.length), g.waves.length), 92, 5);
    this.hudButtons = [];
    let x = 146;
    types.forEach((T, i) => {
      const on = this.sel === T.id, ok = g.gold >= T.cost, w = 40;
      panel(c, on ? "slot_selected" : "slot", x, 1, w, 18);
      const s = Assets.has(T.sprite) ? (this.icons ||= {})[T.id] ||= new Sprite(T.sprite, "default") : null;
      if (s) { c.save(); c.beginPath(); c.rect(x + 1, 2, 14, 16); c.clip(); s.draw(c, x + 8, 18); c.restore(); }
      text(c, String(T.cost), x + 17, 5, { color: ok ? COL.fly : COL.dim });
      text(c, String(i + 1), x + w - 6, 1, { color: COL.dim, shadow: false });
      this.hudButtons.push({ x, w, do: () => { this.sel = T.id; Audio.play("ui_click"); } });
      x += w + 2;
    });
    const nb = { x: W - 44, w: 42 };
    const canCall = !g.spawns.length && g.wave < g.waves.length;
    panel(c, canCall ? "button_hover" : "button_disabled", nb.x, 2, nb.w, 16);
    text(c, canCall && !g.waveActive ? `▶ ${Math.ceil(g.countdown)}` : this.speed > 1 ? "▶▶" : "▶", nb.x + nb.w / 2, 5, { align: "center", color: canCall ? COL.ink : COL.dim, shadow: false });
    this.hudButtons.push({ ...nb, do: () => this.callWave() });
    // tooltip for the cell under the cursor
    if (!this.bot && hover) {
      const nextC = hover.lvl < g.rules.max_level ? upgradeCost(hover.T, hover.lvl) : null;
      const s = (nextC ? tr("td.upgrade", hover.lvl, nextC) : tr("td.max", hover.lvl)) + "  " + tr("td.sell", sellValue(hover));
      const w = measure(c, s) + 12;
      panel(c, "panel", W / 2 - w / 2, H - 18, w, 16); text(c, s, W / 2, H - 15, { align: "center" });
    } else if (!this.bot && !g.wave && this.t < 8) {
      const s = tr("td.hint"), w = measure(c, s) + 12;
      panel(c, "panel", W / 2 - w / 2, H - 18, w, 16); text(c, s, W / 2, H - 15, { align: "center", color: COL.dim });
    }
  }
}

function ring(c, x, y, r, color) {
  c.save(); c.globalAlpha = 0.5; c.fillStyle = color;
  for (let a = 0; a < Math.PI * 2; a += 0.12) c.fillRect(Math.round(x + Math.cos(a) * r), Math.round(y + Math.sin(a) * r), 1, 1);
  c.globalAlpha = 0.08; c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2); c.fill(); c.restore();
}
function bar(c, x, y, w, k) { c.fillStyle = COL.ink; c.fillRect(Math.round(x) - 1, Math.round(y) - 1, w + 2, 4); c.fillStyle = k > 0.5 ? COL.mint : k > 0.25 ? COL.gold : COL.rose; c.fillRect(Math.round(x), Math.round(y), Math.max(1, Math.round(w * k)), 2); }
function cursor(c, x, y, t) {
  const px = x * TILE, py = MAP_Y + y * TILE, o = Math.floor(t * 3) % 2;
  c.fillStyle = COL.fly;
  for (const [ax, ay, dx, dy] of [[0, 0, 1, 1], [15, 0, -1, 1], [0, 15, 1, -1], [15, 15, -1, -1]]) {
    c.fillRect(px + ax - dx * o, py + ay - dy * o, 4 * dx || 1, 1); c.fillRect(px + ax - dx * o, py + ay - dy * o, 1, 4 * dy || 1);
  }
}
function shot(c, p) {
  const x = Math.round(p.x), y = Math.round(p.y);
  if (p.kind === "cannon") { c.fillStyle = COL.ink; c.fillRect(x - 2, y - 2, 4, 4); c.fillStyle = "#5a6988"; c.fillRect(x - 1, y - 2, 2, 1); }
  else if (p.kind === "frost") { c.fillStyle = COL.sky; c.fillRect(x - 1, y - 1, 3, 3); c.fillStyle = COL.white; c.fillRect(x, y, 1, 1); }
  else { const a = Math.atan2(p.ty - p.y, p.tx - p.x); c.strokeStyle = COL.bone; c.lineWidth = 1; c.beginPath(); c.moveTo(x - Math.cos(a) * 4, y - Math.sin(a) * 4); c.lineTo(x, y); c.stroke(); }
}

/** After a map: stars, then the next map, a retry or the title. */
export class ResultScene {
  constructor(g, opts) { this.g = g; this.opts = opts; this.t = 0; this.name = "result"; }
  enter() {
    const best = Save.get("stars", {});
    if (this.g.won) {
      best[this.g.def.id] = Math.max(best[this.g.def.id] || 0, this.g.stars()); Save.set("stars", best);
      Save.set("map", Math.min(maps(Data).length - 1, Math.max(Save.get("map", 0), this.g.index + 1)));
    }
    this.last = this.g.index >= maps(Data).length - 1;
  }
  tick() {
    this.t += 1 / 60;
    if (this.t < 0.6) return;
    if (Input.pressed("ui_accept") || Input.clicked(0)) {
      if (this.g.won && !this.last) Engine.go(new PlayScene(this.g.index + 1, this.opts));
      else if (this.g.won) Engine.go(title());
      else Engine.go(new PlayScene(this.g.index, this.opts));
    }
    if (Input.pressed("ui_cancel")) Engine.go(title());
  }
  draw(c) {
    c.fillStyle = "#181425"; c.fillRect(0, 0, W, H);
    panel(c, "dialog", 60, 30, 200, 120);
    const g = this.g;
    text(c, tr(g.won ? (this.last ? "td.all_clear" : "td.win") : "td.lose"), W / 2, 42, { align: "center", color: g.won ? COL.fly : COL.rose });
    for (let i = 0; i < 3; i++) star(c, W / 2 - 24 + i * 24, 70, i < g.stars(), Math.min(1, Math.max(0, this.t * 3 - i)));
    text(c, tr("td.result", g.lives, g.stats.kills, g.towers.length), W / 2, 96, { align: "center", color: COL.bone });
    text(c, tr(g.won ? (this.last ? "td.to_title" : "td.next") : "td.retry"), W / 2, 124, { align: "center", color: COL.dim });
  }
}
function star(c, x, y, on, k) {
  const r = 8 * (0.6 + 0.4 * k);
  c.fillStyle = on ? COL.fly : "#3a4466";
  c.beginPath();
  for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + (i * Math.PI) / 5, rr = i % 2 ? r * 0.45 : r; c.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr); }
  c.closePath(); c.fill();
}

function backdrop(c, t) {
  const th = THEMES[Data.project().td_theme] || THEMES.meadow;
  c.fillStyle = th.sky; c.fillRect(0, 0, W, H);
  for (let y = 0; y < 12; y++) for (let x = 0; x < 21; x++) {
    c.fillStyle = th.g[Math.floor(rnd(x, y) * 4)]; c.fillRect(x * 16 - ((t * 6) % 16), 60 + y * 16, 16, 16);
  }
  c.fillStyle = "rgba(24,20,37,.55)"; c.fillRect(0, 0, W, H);
}
export const title = () => new TitleScene({ backdrop, start: () => Engine.go(new PlayScene(Math.min(Save.get("map", 0), maps(Data).length - 1))) });

export async function boot(engine) {
  const q = engine.query;
  engine.go(q.bot || q.level != null ? new PlayScene(+(q.level || 0), { bot: !!q.bot }) : title());
}
