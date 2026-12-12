// Card battle screens: title → fight → reward → … → result. The hero stands left, enemies right with their next move
// shown above their heads; the hand fans out along the bottom with the energy orb on the left and the end-turn button
// on the right. Keyboard (A/D pick, Space/J play, E end turn), mouse (hover, click, click an enemy) and the bot all work.
import { Engine, W, H, clamp } from "../core/engine.js";
import { Data, tr } from "../core/data.js";
import { Input } from "../core/input.js";
import { Assets, Sprite, Fx } from "../core/assets.js";
import { Audio } from "../core/audio.js";
import { text, panel, icon, COL, measure, wrap } from "../core/ui.js";
import { TitleScene, pauseMenu } from "../core/scenes.js";
import { Run, fights, effects, needsTarget } from "./cards.js";
import { smartTurn, randomTurn, pickReward } from "./bot.js";
import { MapScene, toMap } from "./mapview.js";

/** A new run starts on the map when the project has one (SYS-MAP), else at the first fight. */
export const startScene = (run, opts = {}) => (run.M ? new MapScene(run, opts) : new DuelScene(run, opts));

const CW = 44, CH = 58, HAND_Y = 122, FEET = 92, HERO_X = 62;

/** One line per effect of a card, from the strings table. */
export function describe(C) {
  const out = effects(C).map(([k, v, hits]) => k === "dmg" && hits > 1 ? tr("card.dmg_hits", v, hits) : tr("card." + k, v));
  if (C.type === "power") out.push(tr("card.power"));
  else if (C.exhaust) out.push(tr("card.exhaust"));
  return out.join("\n");
}

// characters are drawn at 2×; their head sits roughly three quarters of the origin height above the feet
const scaleOf = () => 2;
const headOf = (name) => Math.round((Assets.meta[name]?.origin?.[1] || 24) * 0.75 * 2);
function drawBig(c, s, x, y, k) { c.save(); c.translate(Math.round(x), Math.round(y)); c.scale(k, k); s.draw(c, 0, 0); c.restore(); }
function bar(c, x, y, w, hp, max, block) {
  c.fillStyle = COL.ink; c.fillRect(x - 1, y - 1, w + 2, 6);
  const k = Math.max(0, hp / max);
  c.fillStyle = block > 0 ? "#5a6988" : "#3a4466"; c.fillRect(x, y, w, 4);
  c.fillStyle = block > 0 ? COL.sky : k > 0.5 ? COL.mint : k > 0.25 ? COL.gold : COL.rose; c.fillRect(x, y, Math.max(hp > 0 ? 1 : 0, Math.round(w * k)), 4);
  text(c, `${Math.max(0, Math.round(hp))}/${max}`, x + w / 2, y + 6, { align: "center", color: COL.bone });
  if (block > 0) {
    icon(c, "shield", x - 18, y - 6) || (c.fillStyle = COL.sky, c.fillRect(x - 14, y - 2, 8, 8));
    text(c, String(block), x - 10, y + 6, { align: "center", color: COL.sky });
  }
}
function statuses(c, u, x, y) {
  const tags = [];
  if (u.strength) tags.push([`+${u.strength}`, COL.gold]);
  if (u.turn_block) tags.push([`▣${u.turn_block}`, COL.sky]);
  if (u.weak > 0) tags.push([tr("duel.tag_weak") + u.weak, COL.dim]);
  if (u.vuln > 0) tags.push([tr("duel.tag_vuln") + u.vuln, COL.rose]);
  let xx = x;
  for (const [s, col] of tags) { text(c, s, xx, y, { color: col }); xx += measure(c, s) + 4; }
}

export function drawCard(c, C, x, y, o = {}) {
  x = Math.round(x); y = Math.round(y);
  panel(c, o.on ? "slot_selected" : "slot", x, y, CW, CH);
  if (C.rarity === "rare") { c.fillStyle = COL.gold; c.fillRect(x + CW - 9, y + 3, 6, 2); c.fillRect(x + CW - 7, y + 2, 2, 4); }
  if (o.dim) { c.fillStyle = "rgba(24,20,37,.55)"; c.fillRect(x, y, CW, CH); }
  // type stripe
  c.fillStyle = C.type === "attack" ? COL.rose : C.type === "power" ? COL.gold : COL.sky; c.fillRect(x + 3, y + CH - 5, CW - 6, 2);
  // cost gem
  c.fillStyle = COL.ink; c.beginPath(); c.arc(x + 7, y + 7, 6, 0, 7); c.fill();
  c.fillStyle = o.dim ? COL.dim : COL.fly; c.beginPath(); c.arc(x + 7, y + 7, 5, 0, 7); c.fill();
  text(c, String(C.cost ?? 1), x + 7, y + 2, { align: "center", color: COL.ink, shadow: false });
  icon(c, C.icon || "sword", x + CW / 2 - 8, y + 9);
  text(c, Data.field(C, "name"), x + CW / 2, y + 27, { align: "center", color: C.rarity === "rare" ? COL.fly : COL.bone });
  const e = effects(C)[0];
  if (e) {
    const big = e[0].startsWith("dmg") ? (e[2] > 1 ? `${e[1]}×${e[2]}` : `${e[1]}`) : `${e[1]}`;
    const col = e[0].startsWith("dmg") ? COL.rose : e[0] === "block" || e[0] === "turn_block" ? COL.sky : e[0] === "heal" ? COL.mint : COL.gold;
    text(c, (e[0] === "dmg_all" ? tr("duel.tag_all") : "") + big, x + CW / 2, y + 40, { align: "center", color: col });
  }
}

function intentDraw(c, it, x, y, sight = 2) {
  if (!it) return;
  if (sight === 0) { text(c, "?", x, y, { align: "center", color: COL.dim }); return; }
  const parts = [];
  if (it.atk) parts.push(["sword", it.hits > 1 ? `${it.atk}×${it.hits}` : String(it.atk), COL.rose]);
  if (it.blk) parts.push(["shield", String(it.blk), COL.sky]);
  if (it.buff) parts.push(["amulet", "↑" + it.buff, COL.gold]);
  if (it.weak || it.vuln) parts.push(["potion", tr(it.weak ? "duel.tag_weak" : "duel.tag_vuln"), COL.dim]);
  if (sight === 1) for (const p of parts) p[1] = "";
  const w = parts.reduce((a, p) => a + 16 + measure(c, p[1]) + 2, 0);
  let xx = x - w / 2;
  for (const [ic, s, col] of parts) { icon(c, ic, xx, y - 3) || (c.fillStyle = col, c.fillRect(xx + 3, y, 10, 10)); text(c, s, xx + 16, y, { color: col }); xx += 16 + measure(c, s) + 2; }
}

export class DuelScene {
  constructor(run, opts = {}) { this.run = run; this.opts = opts; this.name = "duel"; }
  enter() {
    this.f = this.run.fight();
    this.bot = !!this.opts.bot;
    this.sel = 0; this.targeting = null; this.tsel = 0; this.t = 0; this.seen = 0; this.fx = []; this.floats = [];
    this.endT = 0; this.botT = 0;
    this.hero = new Sprite("hero", "idle_e");
    this.foes = this.f.enemies.map((e) => ({ s: new Sprite(e.E.sprite || e.id, "idle_w"), shown: e.hp, lunge: 0 }));
    this.heroShown = this.f.hero.hp; this.heroLunge = 0;
    const boss = this.f.enemies.some((e) => e.E.boss);
    Audio.music(boss ? Data.project().music?.boss || "music_boss" : Data.project().music?.level || "music_duel");
    this.banner = { text: tr("duel.fight", this.run.floor + 1, Data.field(this.f.def, "title")), t: 2 };
    Engine.log("stage_start", { stage: this.run.floor, id: this.f.def?.id || "", hp: this.f.hero.hp, deck: this.run.deck?.length });
    this.layout();
  }
  layout() {
    const n = this.f.enemies.length, span = 220 - 40;
    this.f.enemies.forEach((e, i) => { e.x = n === 1 ? 236 : 160 + (span / Math.max(1, n - 1)) * i * (n > 2 ? 0.75 : 0.6) + (n > 2 ? 0 : 20); });
  }
  handPos(i, n) {
    const step = Math.min(CW + 4, (W - 120) / Math.max(1, n)), w = step * (n - 1) + CW;
    return [W / 2 - w / 2 + step * i, HAND_Y];
  }
  tick() {
    // layered music (if the track has stems): every layer in a boss fight or when the hero is low, else explore
    const low = this.f.hero.hp > 0 && this.f.hero.hp <= this.f.hero.maxHp * 0.4;
    Audio.intensity(this.f.enemies.some((e) => e.E.boss || e.E.elite) || low ? "combat" : "explore");
    if (this.paused) { this.paused.tick(); return; }
    if (Input.pressed("pause") && !this.targeting) { this.paused = pauseMenu(() => (this.paused = null), () => Engine.go(title())); return; }
    this.t += 1 / 60;
    const f = this.f;
    if (!f.done) this.bot ? this.botTick() : this.input();
    this.react();
    this.hero.tick(); for (const o of this.foes) o.s.tick();
    this.heroShown += (f.hero.hp - this.heroShown) * 0.2;
    f.enemies.forEach((e, i) => { this.foes[i].shown += (e.hp - this.foes[i].shown) * 0.2; this.foes[i].lunge *= 0.85; });
    this.heroLunge *= 0.85;
    Fx.tick(this.fx);
    for (const fl of this.floats) { if (fl.delay > 0) { fl.delay -= 1 / 60; continue; } fl.t -= 1 / 60; fl.y -= 0.35; }
    this.floats = this.floats.filter((fl) => fl.t > 0);
    if (this.banner) { this.banner.t -= 1 / 60; if (this.banner.t <= 0) this.banner = null; }
    if (f.done) {
      this.endT += 1 / 60;
      if (this.endT > 1.4) {
        this.run.next(f);
        Engine.go(this.run.done ? new ResultScene(this.run, this.opts) : new RewardScene(this.run, this.opts));
      }
    }
  }
  botTick() {
    this.botT += 1 / 60;
    if (this.botT < 0.9) return;
    this.botT = 0;
    (this.opts.bot === "random" ? randomTurn : smartTurn)(this.f);
  }
  playable(c) { return this.f.canPlay(c); }
  tryPlay(c) {
    const f = this.f;
    if (!c) return;
    if (!f.canPlay(c)) { this.float(tr("duel.no_energy"), W / 2, HAND_Y - 14, COL.rose); Audio.play("ui_click"); return; }
    const alive = f.alive();
    if (needsTarget(c.C) && alive.length > 1) { this.targeting = c; this.tsel = alive[0].i; Audio.play("ui_click"); return; }
    this.commit(c, alive[0]?.i);
  }
  commit(c, target) {
    this.targeting = null;
    this.f.play(c, target);
    this.sel = clamp(this.sel, 0, Math.max(0, this.f.hand.length - 1));
  }
  endTurn() { if (!this.f.done) { this.targeting = null; Audio.play("ui_confirm"); this.f.endTurn(); this.sel = 0; } }
  input() {
    const f = this.f, m = Input.mouse, n = f.hand.length;
    const hitCard = () => { for (let i = n - 1; i >= 0; i--) { const [x, y] = this.handPos(i, n), up = i === this.sel ? 10 : 0; if (m.x >= x && m.x < x + CW && m.y >= y - up && m.y < y + CH) return i; } return -1; };
    const hitFoe = () => f.alive().find((e) => Math.abs(m.x - e.x) < 22 && m.y > 30 && m.y < FEET + 16);
    const endBtn = m.x >= W - 50 && m.y >= H - 24 && m.y < H - 4;
    if (this.targeting) {
      const alive = f.alive(), k = alive.findIndex((e) => e.i === this.tsel);
      if (Input.pressed("ui_left")) this.tsel = alive[(k - 1 + alive.length) % alive.length].i;
      if (Input.pressed("ui_right")) this.tsel = alive[(k + 1) % alive.length].i;
      if (m.moved && hitFoe()) this.tsel = hitFoe().i;
      if (Input.keyPressed("Space") || Input.keyPressed("KeyJ") || Input.keyPressed("Enter")) this.commit(this.targeting, this.tsel);
      else if (Input.clicked(0)) { const e = hitFoe(); if (e) this.commit(this.targeting, e.i); else this.targeting = null; }
      else if (Input.pressed("ui_cancel") || Input.clicked(2)) this.targeting = null;
      return;
    }
    if (Input.pressed("ui_left") && n) { this.sel = (this.sel - 1 + n) % n; Audio.play("ui_click"); }
    if (Input.pressed("ui_right") && n) { this.sel = (this.sel + 1) % n; Audio.play("ui_click"); }
    if (m.inside && m.moved) { const i = hitCard(); if (i >= 0) this.sel = i; }
    if (Input.keyPressed("Space") || Input.keyPressed("KeyJ") || Input.keyPressed("Enter")) this.tryPlay(f.hand[this.sel]);
    if (Input.clicked(0)) {
      if (endBtn) this.endTurn();
      else { const i = hitCard(); if (i >= 0) { this.sel = i; this.tryPlay(f.hand[i]); } }
    }
    if (Input.keyPressed("KeyE")) this.endTurn();
    if (this.f.run.L) {
      const burnBtn = m.x >= W - 50 && m.y >= H - 44 && m.y < H - 26;
      if (Input.keyPressed("KeyB") || (Input.clicked(0) && burnBtn)) this.tryBurn(f.hand[this.sel]);
    }
  }
  tryBurn(c) {
    if (!c) return;
    if (!this.f.canBurn(c)) { this.float(tr("duel.burn_used"), W / 2, HAND_Y - 14, COL.rose); Audio.play("ui_click"); return; }
    this.f.burn(c);
    this.sel = clamp(this.sel, 0, Math.max(0, this.f.hand.length - 1));
  }
  float(s, x, y, color, delay = 0) { this.floats.push({ s, x, y, color, t: 0.9, delay }); }
  posOf(who) { return who === "hero" ? [HERO_X, FEET - 30] : [this.f.enemies[who]?.x ?? W / 2, FEET - 30]; }
  react() {
    const f = this.f;
    let delay = 0;
    for (; this.seen < f.events.length; this.seen++) {
      const e = f.events[this.seen];
      switch (e.type) {
        case "play": {
          Engine.log("card", { stage: this.run.floor, id: e.id, turn: this.f.turn });
          const C = Data.row("cards", e.id);
          Audio.play(C.dmg ? "slash" : "card");
          if (C.dmg) { this.heroLunge = 10; this.hero.play("attack_e", true); }
          break;
        }
        case "hit": {
          const [x, y] = this.posOf(e.who);
          if (e.n > 0) this.float("-" + e.n, x, y, COL.rose, delay); else if (e.blocked) this.float("▣", x, y, COL.sky, delay);
          if (e.who === "hero") { Audio.play(e.n ? "hurt" : "block"); if (e.n) { Engine.shake(0.25); Engine.flash("#e43b44", 0.15); this.hero.flash = 0.12; } }
          else { Fx.spawn(this.fx, "fx_slash", x, y + 6); Audio.play("hit"); Engine.shake(0.1); this.foes[e.who].s.flash = 0.12; }
          break;
        }
        case "block": { const [x, y] = this.posOf(e.who); this.float("+" + e.n, x - 14, y + 10, COL.sky, delay); if (e.who === "hero") Audio.play("block"); break; }
        case "heal": this.float("+" + e.n, HERO_X, FEET - 40, COL.mint); Fx.spawn(this.fx, "fx_heal", HERO_X, FEET - 16); Audio.play("heal"); break;
        case "buff": { const [x, y] = this.posOf(e.who); Fx.spawn(this.fx, "fx_sparkle", x, y); Audio.play("powerup"); break; }
        case "debuff": { const [x, y] = this.posOf(e.target); Fx.spawn(this.fx, "fx_flame", x, y + 8); break; }
        case "kill": this.foes[e.who].s.play("death_w", true); Fx.spawn(this.fx, "fx_explosion", this.f.enemies[e.who].x, FEET - 16); Audio.play("death"); break;
        case "act": this.foes[e.who].lunge = 10; this.foes[e.who].s.play("attack_w", true); if (e.intent.atk) Audio.play("enemy_attack"); delay += 0.25; break;
        case "burn": Engine.log("burn", { stage: this.run.floor, id: e.id, lantern: e.lantern, turn: this.f.turn }); Audio.play("card"); Fx.spawn(this.fx, "fx_flame", 18, HAND_Y + 14); this.float(e.lantern === 0 ? tr("duel.dark") : "+1", 18, HAND_Y + 6, e.lantern === 0 ? COL.rose : COL.gold); break;
        case "turn": if (e.n > 1) this.banner = { text: tr("duel.your_turn"), t: 1 }; break;
        case "win": Engine.log("stage_end", { stage: this.run.floor, won: true, hp: this.f.hero.hp, turns: this.f.turn }); Audio.play("fanfare"); this.banner = { text: tr("duel.win"), t: 3 }; break;
        case "lose": Engine.log("stage_end", { stage: this.run.floor, won: false, hp: 0, turns: this.f.turn }); Engine.log("death", { stage: this.run.floor, id: this.f.def?.id || "" }); Audio.play("death"); Engine.flash("#e43b44", 0.5); this.hero.play("death_e", true); break;
      }
    }
    // idle again after one-shot animations
    if (this.hero.done && this.f.hero.hp > 0) this.hero.play("idle_e");
    this.foes.forEach((o, i) => { if (o.s.done && this.f.enemies[i].hp > 0) o.s.play("idle_w"); });
  }
  draw(c) {
    const f = this.f;
    backdrop(c, this.t, true);
    // hero
    const hk = scaleOf();
    c.fillStyle = "rgba(0,0,0,.3)"; c.fillRect(HERO_X - 12, FEET - 2, 24, 4);
    drawBig(c, this.hero, HERO_X + this.heroLunge, FEET, hk);
    bar(c, HERO_X - 22, FEET + 6, 44, this.heroShown, f.hero.maxHp, f.hero.block);
    statuses(c, f.hero, HERO_X - 22, FEET - headOf("hero") - 12);
    // enemies
    f.enemies.forEach((e, i) => {
      const o = this.foes[i], k = scaleOf(), dead = e.hp <= 0;
      if (dead && o.s.done) return;
      const x = e.x - o.lunge, air = e.E.sprite === "bat" ? -16 - Math.sin(this.t * 5 + i) * 3 : 0;
      c.fillStyle = "rgba(0,0,0,.3)"; c.fillRect(e.x - 12, FEET - 2, 24, 4);
      drawBig(c, o.s, x, FEET + air, k);
      if (dead) return;
      bar(c, e.x - 20, FEET + 6, 40, o.shown, e.maxHp, e.block);
      const top = FEET - headOf(e.E.sprite || e.id) - 14 + air;
      if (!f.done) intentDraw(c, e.intent, e.x, top, f.sight());
      statuses(c, e, e.x - 18, top + 12);
      if (this.targeting && this.tsel === e.i) {
        const b = Math.floor(this.t * 4) % 2;
        c.fillStyle = COL.fly; c.fillRect(e.x - 14 - b, FEET + 2, 4, 1); c.fillRect(e.x + 10 + b, FEET + 2, 4, 1);
        text(c, "▼", e.x, top - 12 - b, { align: "center", color: COL.fly });
      }
    });
    Fx.draw(this.fx, c);
    for (const fl of this.floats) if (!(fl.delay > 0)) text(c, fl.s, fl.x, fl.y, { align: "center", color: fl.color });
    this.hud(c);
    if (this.banner) {
      const a = Math.min(1, this.banner.t * 2), w = measure(c, this.banner.text) + 24;
      c.globalAlpha = a; panel(c, "panel", W / 2 - w / 2, 56, w, 20); text(c, this.banner.text, W / 2, 61, { align: "center", color: COL.fly }); c.globalAlpha = 1;
    }
    this.paused?.draw(c);
  }
  hud(c) {
    const f = this.f, n = f.hand.length;
    // top strip: fight and deck sizes
    text(c, tr("duel.fight", this.run.floor + 1, Data.field(f.def, "title")), 4, 3, { color: COL.dim });
    text(c, tr("duel.draw_pile", f.draw.length) + "  " + tr("duel.discard_pile", f.discard.length), W - 4, 3, { align: "right", color: COL.dim });
    // energy orb
    const ex = 18, ey = HAND_Y + 30;
    c.fillStyle = COL.ink; c.beginPath(); c.arc(ex, ey, 13, 0, 7); c.fill();
    c.fillStyle = f.energy > 0 ? COL.gold : "#3a4466"; c.beginPath(); c.arc(ex, ey, 11, 0, 7); c.fill();
    text(c, `${f.energy}/${this.run.R.energy}`, ex, ey - 5, { align: "center", color: COL.ink, shadow: false });
    if (this.run.L) {   // lantern: one pip per step, the label says what the light still shows
      const L = this.run.L, lx = 4, ly = HAND_Y - 6;
      for (let k = 0; k < L.max; k++) { c.fillStyle = k < this.run.lantern ? COL.gold : "#3a4466"; c.fillRect(lx + k * 6, ly, 4, 4); }
      text(c, tr(["duel.lantern_0", "duel.lantern_1", "duel.lantern_2"][f.sight()]), lx, ly - 10, { color: this.run.lantern >= 2 ? COL.gold : this.run.lantern === 1 ? COL.dim : COL.rose });
      const bx = W - 50, by = H - 44, can = f.hand.length && f.canBurn(f.hand[clamp(this.sel, 0, f.hand.length - 1)]);
      panel(c, can ? "button_normal" : "button_disabled", bx, by, 46, 16);
      text(c, tr("duel.burn"), bx + 23, by + 2, { align: "center", color: can ? COL.ink : COL.dim, shadow: false });
    }
    // hand
    for (let i = 0; i < n; i++) {
      const c_ = f.hand[i], [x, y] = this.handPos(i, n), on = !this.bot && i === this.sel && !f.done;
      if (on) continue;
      drawCard(c, c_.C, x, y, { dim: !this.playable(c_) });
    }
    if (!this.bot && n && !f.done) {
      const i = clamp(this.sel, 0, n - 1), c_ = f.hand[i], [x, y] = this.handPos(i, n);
      drawCard(c, c_.C, x, y - 10, { on: true, dim: !this.playable(c_) });
      // the full card text in a strip under the top line (plus the controls on the first turn)
      const line = Data.field(c_.C, "name") + "：" + describe(c_.C).split("\n").join(" · ");
      const hint = !this.targeting && f.turn === 1 && this.t < 12 ? tr(this.run.L ? "duel.hint_lantern" : "duel.hint") : null;
      const w = Math.max(measure(c, line), hint ? measure(c, hint) : 0) + 12, h = hint ? 30 : 18;
      panel(c, "panel", W / 2 - w / 2, 14, w, h); text(c, line, W / 2, 18, { align: "center" });
      if (hint) text(c, hint, W / 2, 30, { align: "center", color: COL.dim });
    }
    // end turn
    const bx = W - 50, by = H - 24, hot = Input.mouse.x >= bx && Input.mouse.y >= by && Input.mouse.y < by + 20;
    panel(c, f.done ? "button_disabled" : hot ? "button_hover" : "button_normal", bx, by, 46, 18);
    text(c, tr("duel.end_turn"), bx + 23, by + 3, { align: "center", color: f.done ? COL.dim : COL.ink, shadow: false });
    if (this.targeting) text(c, tr("duel.pick_target"), W / 2, HAND_Y - 14, { align: "center", color: COL.fly });
  }
}

/** After a win: pick one of three cards (or skip). */
export class RewardScene {
  constructor(run, opts = {}) { this.run = run; this.opts = opts; this.name = "reward"; }
  enter() { this.ch = this.run.rewards(); this.sel = 0; this.t = 0; Audio.play("chest"); }
  take(id) { Engine.log("pick", { stage: this.run.floor, card: id || "", offered: this.ch }); this.run.take(id); Audio.play(id ? "coin" : "ui_click"); if (this.run.M) toMap(this.run, this.opts); else Engine.go(new DuelScene(this.run, this.opts)); }
  tick() {
    this.t += 1 / 60;
    if (this.t < 0.4) return;
    const n = this.ch.length, m = Input.mouse;
    if (this.opts.bot) { if (this.t > 1.2) { this.take(pickReward(Data, this.ch)); } return; }
    if (Input.pressed("ui_left")) this.sel = (this.sel - 1 + n) % n;
    if (Input.pressed("ui_right")) this.sel = (this.sel + 1) % n;
    const hit = () => this.ch.findIndex((_, i) => { const x = this.x(i); return m.x >= x && m.x < x + CW && m.y >= 50 && m.y < 56 + CH; });
    if (m.moved && hit() >= 0) this.sel = hit();
    if (Input.keyPressed("Space") || Input.keyPressed("KeyJ") || Input.keyPressed("Enter") || Input.keyPressed("KeyE")) this.take(this.ch[this.sel]);
    else if (Input.clicked(0)) { const i = hit(); if (i >= 0) this.take(this.ch[i]); else if (m.y > 150) this.take(null); }
    else if (Input.keyPressed("KeyS")) this.take(null);
  }
  x(i) { const n = this.ch.length, w = CW + 20; return Math.round(W / 2 - (n * w - 20) / 2 + i * w); }
  draw(c) {
    backdrop(c, this.t, false);
    c.fillStyle = "rgba(24,20,37,.6)"; c.fillRect(0, 0, W, H);
    text(c, tr("duel.reward"), W / 2, 18, { align: "center", color: COL.fly });
    text(c, `♥ ${this.run.hp}/${this.run.maxHp}  ·  ${this.run.deck.length}`, W / 2, 32, { align: "center", color: COL.dim });
    this.ch.forEach((id, i) => {
      const C = Data.row("cards", id), x = this.x(i), on = i === this.sel, y = on ? 50 : 56;   // drawn 1:1 (a 1.5x zoom blurred the card text)
      drawCard(c, C, x, y, { on });
      if (on) {
        const lines = wrap(c, describe(C), 200).slice(0, 3);
        text(c, lines.join("\n"), W / 2, 126, { align: "center", lh: 12 });
      }
    });
    text(c, tr("duel.skip"), W / 2, H - 12, { align: "center", color: COL.dim });
  }
}

export class ResultScene {
  constructor(run, opts) { this.run = run; this.opts = opts; this.t = 0; this.name = "result"; }
  enter() { Engine.log("run_end", { won: !!this.run.won, stage: this.run.floor }); Audio.music(Data.project().music?.title || "music_title"); }
  tick() {
    this.t += 1 / 60;
    if (this.t < 0.8) return;
    if (Input.pressed("ui_accept") || Input.clicked(0)) Engine.go(startScene(new Run(Data, Date.now() % 100000), this.opts));
    if (Input.pressed("ui_cancel")) Engine.go(title());
  }
  draw(c) {
    c.fillStyle = "#181425"; c.fillRect(0, 0, W, H);
    panel(c, "dialog", 60, 36, 200, 108);
    const r = this.run;
    text(c, tr(r.won ? "duel.win" : "duel.lose"), W / 2, 50, { align: "center", color: r.won ? COL.fly : COL.rose });
    if (r.M) text(c, tr("map.result", r.path.length, r.deck.length, r.gold), W / 2, 80, { align: "center" });
    else text(c, tr("duel.result", Math.min(r.floor + (r.won ? 0 : 1), fights(Data).length), r.deck.length), W / 2, 80, { align: "center" });
    text(c, tr("duel.again"), W / 2, 116, { align: "center", color: COL.dim });
  }
}

function backdrop(c, t, floor) {
  // a dusky cave: gradient bands, a few hanging stalactites, a lit floor
  const bands = ["#181425", "#1d1a2e", "#262b44", "#2c3050"];
  bands.forEach((col, i) => { c.fillStyle = col; c.fillRect(0, i * 24, W, 24); });
  c.fillStyle = "#3a4466"; c.fillRect(0, 96, W, H - 96);
  c.fillStyle = "#262b44";
  for (let i = 0; i < 14; i++) { const x = (i * 53 + 17) % W, h = 8 + ((i * 37) % 22); c.fillRect(x, 0, 6, h); c.fillRect(x + 2, h, 2, 4); }
  for (let i = 0; i < 40; i++) { c.fillStyle = i % 3 ? "#414c70" : "#323a58"; c.fillRect((i * 71) % W, 100 + ((i * 13) % 18), 3, 1); }
  // two torches
  for (const x of [26, W - 26]) {
    c.fillStyle = "#733e39"; c.fillRect(x - 1, 46, 3, 14);
    const fl = Math.sin(t * 9 + x) > 0 ? 1 : 0;
    c.fillStyle = COL.gold; c.fillRect(x - 2, 40 - fl, 5, 6); c.fillStyle = COL.fly; c.fillRect(x - 1, 42 - fl, 3, 3);
    c.globalAlpha = 0.08; c.fillStyle = COL.gold; c.beginPath(); c.arc(x, 44, 26, 0, 7); c.fill(); c.globalAlpha = 1;
  }
  if (floor) { c.fillStyle = "rgba(24,20,37,.65)"; c.fillRect(0, HAND_Y - 6, W, H - HAND_Y + 6); }
}

export const title = () => new TitleScene({ backdrop: (c, t) => backdrop(c, t, false), start: () => Engine.go(startScene(new Run(Data, Date.now() % 100000))) });

export async function boot(engine) {
  const q = engine.query;
  const seed = +(q.seed || 7);
  if (q.level != null || q.bot) {
    const run = new Run(Data, seed);
    // ?level=N jumps to fight N with the bot's deck from the fights before it (for screenshots and testing)
    const opts = { bot: q.bot ? (q.bot === "random" ? "random" : "smart") : false };
    if (run.M) {   // ?level=N walks N nodes down the smart bot's route first (fights count as won) — screenshots and tests
      for (let i = 0; i < +(q.level || 0) && !run.done; i++) { const n = run.go(run.choices()[0]); if (n.kind === "boss") break; if (["fight", "elite"].includes(n.kind)) { run.floor++; run.take(run.rewards()[0]); } }
      engine.go(q.level != null && run.node() && ["fight", "elite", "boss"].includes(run.node().kind) ? new DuelScene(run, opts) : new MapScene(run, opts));
      return;
    }
    for (let i = 0; i < +(q.level || 0); i++) { run.floor = i + 1; run.take(run.rewards()[0]); }
    engine.go(new DuelScene(run, opts));
  } else engine.go(title());
}
