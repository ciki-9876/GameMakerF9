// Map screens (SYS-MAP): the floor map (pick the next node), the campfire (oil or rest), the shop (buy a card, remove
// one) and story events. Used only when the project has a `map` table; boot.js sends the run here between fights.
// Keyboard (←→ / ↑↓ pick, Space / Enter go, S leave), mouse (hover, click) and the bot all work, like the duel screen.
import { Engine, W, H } from "../core/engine.js";
import { Data, tr } from "../core/data.js";
import { Input } from "../core/input.js";
import { Audio } from "../core/audio.js";
import { text, panel, COL, wrap } from "../core/ui.js";
import { pauseMenu } from "../core/scenes.js";
import { DuelScene, ResultScene, title, drawCard, describe } from "./boot.js";
import { pickNode, pickCampfire, shopVisit, pickChoice } from "./bot.js";

// string keys spelled out so the strings check can see them
const KNAME = { fight: "map.k_fight", elite: "map.k_elite", campfire: "map.k_campfire", shop: "map.k_shop", event: "map.k_event", boss: "map.k_boss" };
const GLYPH = { fight: "map.g_fight", elite: "map.g_elite", campfire: "map.g_campfire", shop: "map.g_shop", event: "map.g_event", boss: "map.g_boss" };
const KCOL = { fight: COL.bone, elite: COL.rose, campfire: COL.gold, shop: COL.mint, event: COL.sky, boss: COL.rose };
const MAP_X0 = 34, MAP_X1 = 262, MAP_TOP = 30, MAP_BOT = 150, BOX = 14;

/** The floor's story row (the `floors` table: title, intro, campfire lines, boss line), or {}. */
export const floorRow = (run) => Data.rows("floors").find((f) => (f.n || 1) === run.mapFloor) || {};
const accept = () => Input.pressed("ui_accept");

function nodeXY(m, n) {
  const y = MAP_BOT - (n.row / m.rows) * (MAP_BOT - MAP_TOP);
  return [Math.round(MAP_X0 + n.x * (MAP_X1 - MAP_X0)), Math.round(y)];
}
function statusLine(c, run, y = 3) {
  const parts = [`♥ ${run.hp}/${run.maxHp}`, tr("map.gold", run.gold), tr("map.deck", run.deck.length)];
  if (run.L) parts.push(tr("map.lantern", run.lantern, run.L.max));
  text(c, parts.join("  ·  "), W - 4, y, { align: "right", color: COL.dim });
}

/** Where to go after a fight's reward or a rest stop. */
export function toMap(run, opts) { Engine.go(run.done ? new ResultScene(run, opts) : new MapScene(run, opts)); }

export class MapScene {
  constructor(run, opts = {}) { this.run = run; this.opts = opts; this.name = "map"; }
  enter() {
    this.t = 0; this.sel = 0;
    const first = this.run.at == null;
    this.intro = first && !this.opts.bot ? Data.field(floorRow(this.run), "intro") : "";
    Audio.music(Data.project().music?.title || "music_title");
    Audio.intensity("calm");
    Engine.log("map", { stage: this.run.floor, at: this.run.at ?? -1, choices: this.run.choices() });
  }
  go(id) {
    const n = this.run.go(id);
    Engine.log("route", { stage: this.run.floor, node: id, kind: n.kind, row: n.row });
    Audio.play("ui_confirm");
    const o = this.opts;
    if (n.kind === "campfire") Engine.go(new CampfireScene(this.run, o));
    else if (n.kind === "shop") Engine.go(new ShopScene(this.run, o));
    else if (n.kind === "event") Engine.go(new EventScene(this.run, o));
    else Engine.go(new DuelScene(this.run, o));
  }
  tick() {
    this.t += 1 / 60;
    if (this.paused) { this.paused.tick(); return; }
    if (this.intro) { if (this.t > 0.4 && (accept() || Input.clicked(0))) this.intro = ""; return; }
    if (Input.pressed("pause")) { this.paused = pauseMenu(() => (this.paused = null), () => Engine.go(title())); return; }
    const ch = this.run.choices(), m = this.run.map;
    if (this.opts.bot) { if (this.t > 0.5) this.go(pickNode(this.run, this.opts.bot === "random" ? "random" : "smart")); return; }
    if (Input.pressed("ui_left") || Input.pressed("ui_up")) { this.sel = (this.sel - 1 + ch.length) % ch.length; Audio.play("ui_click"); }
    if (Input.pressed("ui_right") || Input.pressed("ui_down")) { this.sel = (this.sel + 1) % ch.length; Audio.play("ui_click"); }
    const mo = Input.mouse;
    const hit = ch.findIndex((id) => { const [x, y] = nodeXY(m, m.nodes[id]); return Math.abs(mo.x - x) <= BOX / 2 + 1 && Math.abs(mo.y - y) <= BOX / 2 + 1; });
    if (mo.moved && hit >= 0) this.sel = hit;
    if (accept()) this.go(ch[this.sel]);
    else if (Input.clicked(0) && hit >= 0) this.go(ch[hit]);
  }
  draw(c) {
    const run = this.run, m = run.map, ch = run.choices(), fr = floorRow(run);
    c.fillStyle = "#181425"; c.fillRect(0, 0, W, H);
    c.fillStyle = "#1d1a2e"; c.fillRect(MAP_X0 - 22, MAP_TOP - 14, MAP_X1 - MAP_X0 + 44, MAP_BOT - MAP_TOP + 24);
    text(c, tr("map.title", run.mapFloor, Data.field(fr, "title") || ""), 4, 3, { color: COL.gold });
    statusLine(c, run, 3);
    const onPath = new Set(run.path);
    // edges first; the walked ones gold, the ones you can take now bright
    for (const n of m.nodes) for (const t of n.next) {
      const [x0, y0] = nodeXY(m, n), [x1, y1] = nodeXY(m, m.nodes[t]);
      const walked = onPath.has(n.id) && onPath.has(t), live = n.id === run.at && ch.includes(t);
      c.strokeStyle = walked ? COL.gold : live ? COL.bone : "#3a4466"; c.lineWidth = 1;
      c.beginPath(); c.moveTo(x0 + 0.5, y0 - BOX / 2); c.lineTo(x1 + 0.5, y1 + BOX / 2); c.stroke();
    }
    const blink = Math.floor(this.t * 3) % 2 === 0;
    for (const n of m.nodes) {
      const [x, y] = nodeXY(m, n), sel = ch[this.sel] === n.id, can = ch.includes(n.id);
      const big = n.kind === "boss" ? 6 : 0, x0 = x - BOX / 2 - big / 2, y0 = y - BOX / 2 - big / 2, s = BOX + big;
      c.fillStyle = onPath.has(n.id) ? "#3e2731" : can ? "#262b44" : "#1d1a2e"; c.fillRect(x0, y0, s, s);
      c.strokeStyle = n.id === run.at ? COL.gold : sel && blink ? COL.fly : can ? KCOL[n.kind] : "#3a4466";
      c.strokeRect(x0 + 0.5, y0 + 0.5, s - 1, s - 1);
      c.globalAlpha = can || onPath.has(n.id) || n.row > (run.node()?.row ?? -1) ? 1 : 0.45;   // rows behind you fade
      text(c, tr(GLYPH[n.kind]), x, y - 6, { align: "center", color: KCOL[n.kind], shadow: false });
      c.globalAlpha = 1;
    }
    // legend
    let ly = MAP_TOP - 6;
    for (const k of ["fight", "elite", "event", "shop", "campfire", "boss"]) {
      text(c, tr(GLYPH[k]), 276, ly, { color: KCOL[k] }); text(c, tr(KNAME[k]), 290, ly, { color: COL.dim }); ly += 14;
    }
    const sn = m.nodes[ch[this.sel]];
    if (sn && !this.intro) text(c, tr("map.next", tr(KNAME[sn.kind])) + "   " + tr("map.hint"), W / 2, H - 12, { align: "center", color: COL.bone });
    if (this.intro) {
      c.fillStyle = "rgba(24,20,37,.78)"; c.fillRect(0, 0, W, H);
      panel(c, "panel", 30, 40, 260, 100);
      text(c, Data.field(fr, "title") || "", W / 2, 50, { align: "center", color: COL.gold });
      text(c, wrap(c, this.intro, 236).slice(0, 5).join("\n"), W / 2, 68, { align: "center", lh: 12 });
      text(c, tr("map.go_on"), W / 2, 126, { align: "center", color: COL.dim });
    }
    if (this.paused) this.paused.draw(c);
  }
}

export class CampfireScene {
  constructor(run, opts = {}) { this.run = run; this.opts = opts; this.name = "campfire"; }
  enter() {
    this.t = 0; this.sel = 0; this.opts_ = this.run.campfireOptions(); this.done = null;
    const lines = Data.field(floorRow(this.run), "campfire") || [];
    this.line = Array.isArray(lines) && lines.length ? lines[this.run.path.length % lines.length] : "";
    Audio.play("checkpoint");
  }
  pick(k) {
    const before = { hp: this.run.hp, lantern: this.run.lantern };
    this.run.campfire(k);
    Engine.log("campfire", { stage: this.run.floor, choice: k, hp: this.run.hp, lantern: this.run.lantern ?? -1 });
    this.done = k === "lantern" ? tr("campfire.did_lantern", before.lantern, this.run.lantern) : tr("campfire.did_heal", this.run.hp - before.hp);
    this.t = 0; Audio.play(k === "lantern" ? "powerup" : "heal");
  }
  label(k) {
    const r = this.run;
    return k === "lantern" ? tr("campfire.lantern", r.lantern, Math.min(r.L.max, r.lantern + r.M.campfire.lantern))
      : tr("campfire.heal", Math.min(r.maxHp - r.hp, Math.round(r.maxHp * r.M.campfire.heal)));
  }
  box(i) { const n = this.opts_.length, w = 120; return [Math.round(W / 2 - (n * (w + 10) - 10) / 2 + i * (w + 10)), 92, w, 28]; }
  tick() {
    this.t += 1 / 60;
    if (this.done) { if (this.t > (this.opts.bot ? 0.4 : 0.5) && (this.opts.bot || accept() || Input.clicked(0))) toMap(this.run, this.opts); return; }
    if (this.t < 0.3) return;
    if (this.opts.bot) { this.pick(pickCampfire(this.run, this.opts.bot === "random" ? "random" : "smart")); return; }
    const n = this.opts_.length, mo = Input.mouse;
    if (Input.pressed("ui_left")) this.sel = (this.sel - 1 + n) % n;
    if (Input.pressed("ui_right")) this.sel = (this.sel + 1) % n;
    const hit = this.opts_.findIndex((_, i) => { const [x, y, w, h] = this.box(i); return mo.x >= x && mo.x < x + w && mo.y >= y && mo.y < y + h; });
    if (mo.moved && hit >= 0) this.sel = hit;
    if (accept()) this.pick(this.opts_[this.sel]);
    else if (Input.clicked(0) && hit >= 0) this.pick(this.opts_[hit]);
  }
  draw(c) {
    c.fillStyle = "#181425"; c.fillRect(0, 0, W, H);
    const fl = Math.sin(this.t * 10) > 0 ? 1 : 0;      // the fire
    c.fillStyle = "#733e39"; c.fillRect(150, 66, 20, 4);
    c.fillStyle = COL.gold; c.fillRect(154, 52 - fl, 12, 14 + fl); c.fillStyle = COL.fly; c.fillRect(157, 57 - fl, 6, 8);
    c.globalAlpha = 0.1; c.fillStyle = COL.gold; c.beginPath(); c.arc(160, 60, 46, 0, 7); c.fill(); c.globalAlpha = 1;
    text(c, tr("campfire.title"), W / 2, 8, { align: "center", color: COL.gold });
    statusLine(c, this.run, 24);
    if (this.line) text(c, wrap(c, this.line, 280).slice(0, 2).join("\n"), W / 2, 136, { align: "center", color: COL.dim, lh: 12 });
    if (this.done) { text(c, this.done, W / 2, 98, { align: "center", color: COL.fly }); return; }
    this.opts_.forEach((k, i) => {
      const [x, y, w, h] = this.box(i), on = i === this.sel;
      panel(c, on ? "button_hover" : "button_normal", x, y, w, h);
      text(c, this.label(k), x + w / 2, y + 9, { align: "center", color: on ? COL.ink : COL.bone, shadow: !on });
    });
  }
}

export class ShopScene {
  constructor(run, opts = {}) { this.run = run; this.opts = opts; this.name = "shop"; }
  enter() { this.t = 0; this.sel = 0; this.items = this.run.shopOffer(); this.mode = "buy"; this.msg = ""; this.rsel = 0; Audio.play("coin"); }
  slots() { return this.items.length + 2; }     // cards, remove, leave
  depart() { Engine.log("shop", { stage: this.run.floor, gold: this.run.gold, deck: this.run.deck.length }); Audio.play("ui_click"); toMap(this.run, this.opts); }
  act(i) {
    const r = this.run;
    if (i < this.items.length) {
      const it = this.items[i];
      if (!it) return;
      if (r.buy(it)) { Engine.log("buy", { stage: r.floor, card: it.id, price: it.price }); this.items[i] = null; Audio.play("coin"); this.msg = ""; }
      else { this.msg = tr("shop.poor"); Audio.play("ui_click"); }
    } else if (i === this.items.length) {
      if (r.gold < r.M.shop.remove || this.removed) { this.msg = tr("shop.poor"); return; }
      this.mode = "remove"; this.rsel = 0;
    } else this.depart();
  }
  deckList() { const seen = []; for (const id of this.run.deck) if (!seen.includes(id)) seen.push(id); return seen; }
  x(i) { return 20 + i * 62; }
  tick() {
    this.t += 1 / 60;
    if (this.t < 0.3) return;
    if (this.opts.bot) { if (this.t > 0.6) { shopVisit(this.run, this.opts.bot === "random" ? "random" : "smart"); this.depart(); } return; }
    const mo = Input.mouse;
    if (this.mode === "remove") {
      const L = this.deckList();
      if (Input.pressed("ui_up") || Input.pressed("ui_left")) this.rsel = (this.rsel - 1 + L.length) % L.length;
      if (Input.pressed("ui_down") || Input.pressed("ui_right")) this.rsel = (this.rsel + 1) % L.length;
      const hit = L.findIndex((_, i) => mo.x >= 90 && mo.x < 230 && mo.y >= 40 + i * 11 && mo.y < 51 + i * 11);
      if (mo.moved && hit >= 0) this.rsel = hit;
      const go = accept() || (Input.clicked(0) && hit >= 0);
      if (go) { const id = L[this.rsel]; if (this.run.removeCard(id)) { Engine.log("remove", { stage: this.run.floor, card: id }); this.removed = true; Audio.play("hit"); } this.mode = "buy"; }
      if (Input.pressed("ui_cancel") || Input.keyPressed("KeyS")) this.mode = "buy";
      return;
    }
    const n = this.slots();
    if (Input.pressed("ui_left")) this.sel = (this.sel - 1 + n) % n;
    if (Input.pressed("ui_right")) this.sel = (this.sel + 1) % n;
    const hit = [...Array(n).keys()].findIndex((i) => i < this.items.length ? mo.x >= this.x(i) && mo.x < this.x(i) + 44 && mo.y >= 40 && mo.y < 110
      : mo.x >= 210 && mo.x < 310 && mo.y >= (i === this.items.length ? 50 : 80) && mo.y < (i === this.items.length ? 70 : 100));
    if (mo.moved && hit >= 0) this.sel = hit;
    if (Input.keyPressed("KeyS")) this.depart();
    else if (accept()) this.act(this.sel);
    else if (Input.clicked(0) && hit >= 0) this.act(hit);
  }
  draw(c) {
    const r = this.run;
    c.fillStyle = "#181425"; c.fillRect(0, 0, W, H);
    text(c, tr("shop.title"), 4, 3, { color: COL.mint });
    statusLine(c, r, 3);
    if (this.mode === "remove") {
      text(c, tr("shop.pick_remove", r.M.shop.remove), W / 2, 22, { align: "center", color: COL.fly });
      this.deckList().forEach((id, i) => {
        const on = i === this.rsel, k = r.deck.filter((x) => x === id).length;
        text(c, `${on ? "▶ " : ""}${Data.field(Data.row("cards", id), "name")} ×${k}`, W / 2, 40 + i * 11, { align: "center", color: on ? COL.fly : COL.bone });
      });
      return;
    }
    this.items.forEach((it, i) => {
      const x = this.x(i), on = i === this.sel;
      if (!it) { text(c, tr("shop.sold"), x + 22, 66, { align: "center", color: COL.dim }); return; }
      drawCard(c, Data.row("cards", it.id), x, on ? 40 : 44, { on, dim: r.gold < it.price });
      text(c, tr("map.gold", it.price), x + 22, 108, { align: "center", color: r.gold >= it.price ? COL.gold : COL.dim });
    });
    const btn = (i, y, label, ok) => { const on = this.sel === i; panel(c, on ? "button_hover" : "button_normal", 210, y, 100, 20); text(c, label, 260, y + 5, { align: "center", color: on ? COL.ink : ok ? COL.bone : COL.dim, shadow: !on }); };
    btn(this.items.length, 50, tr("shop.remove", r.M.shop.remove), r.gold >= r.M.shop.remove && !this.removed);
    btn(this.items.length + 1, 80, tr("shop.leave"), true);
    const it = this.items[this.sel];
    if (this.sel < this.items.length && it) text(c, wrap(c, describe(Data.row("cards", it.id)), 280).slice(0, 2).join("\n"), W / 2, 128, { align: "center", lh: 12 });
    if (this.msg) text(c, this.msg, W / 2, H - 14, { align: "center", color: COL.rose });
  }
}

export class EventScene {
  constructor(run, opts = {}) { this.run = run; this.opts = opts; this.name = "event"; }
  enter() { this.t = 0; this.sel = 0; this.e = this.run.event(); this.after = null; Audio.play("ui_confirm"); if (!this.e) toMap(this.run, this.opts); }
  pick(ch) {
    if (!ch || !this.run.choose(ch)) { Audio.play("ui_click"); return; }
    Engine.log("event", { stage: this.run.floor, id: this.e.id, choice: Data.field(ch, "label") });
    this.after = Data.field(ch, "result") || tr("map.go_on"); this.t = 0; Audio.play("coin");
  }
  tick() {
    this.t += 1 / 60;
    if (!this.e) return;
    if (this.after) { if (this.t > 0.4 && (this.opts.bot || accept() || Input.clicked(0))) toMap(this.run, this.opts); return; }
    if (this.t < 0.3) return;
    const chs = this.e.choices || [];
    if (this.opts.bot) { this.pick(pickChoice(this.run, this.e, this.opts.bot === "random" ? "random" : "smart") || chs[chs.length - 1]); if (!this.after) toMap(this.run, this.opts); return; }
    if (Input.pressed("ui_up")) this.sel = (this.sel - 1 + chs.length) % chs.length;
    if (Input.pressed("ui_down")) this.sel = (this.sel + 1) % chs.length;
    const mo = Input.mouse, hit = chs.findIndex((_, i) => mo.x >= 30 && mo.x < 290 && mo.y >= this.cy(i) - 2 && mo.y < this.cy(i) + 12);
    if (mo.moved && hit >= 0) this.sel = hit;
    if (accept()) this.pick(chs[this.sel]);
    else if (Input.clicked(0) && hit >= 0) this.pick(chs[hit]);
  }
  cy(i) { return 112 + i * 15; }
  draw(c) {
    c.fillStyle = "#181425"; c.fillRect(0, 0, W, H);
    statusLine(c, this.run, 3);
    if (!this.e) return;
    panel(c, "panel", 16, 16, 288, 150);
    text(c, Data.field(this.e, "title"), W / 2, 24, { align: "center", color: COL.sky });
    text(c, wrap(c, Data.field(this.e, "text"), 260).slice(0, 6).join("\n"), W / 2, 42, { align: "center", lh: 12 });
    if (this.after) { text(c, wrap(c, this.after, 260).slice(0, 3).join("\n"), W / 2, 116, { align: "center", color: COL.fly, lh: 12 }); return; }
    (this.e.choices || []).forEach((ch, i) => {
      const on = i === this.sel, ok = this.run.canChoose(ch);
      if (on) panel(c, "button_hover", 30, this.cy(i) - 2, 260, 14);
      text(c, Data.field(ch, "label"), W / 2, this.cy(i), { align: "center", color: on ? COL.ink : ok ? COL.bone : COL.dim, shadow: !on });
    });
  }
}
