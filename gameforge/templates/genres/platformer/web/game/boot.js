// Platformer game flow: title → levels from data/levels.json (HUD, intro dialogue, lanterns, shrine, level-clear
// banner) → results → title. ?level=N starts at a level, ?bot=1 lets the route bot play (the studio's replay).
import { Engine, W, H } from "../core/engine.js";
import { Data, tr } from "../core/data.js";
import { Input } from "../core/input.js";
import { Audio } from "../core/audio.js";
import { Assets } from "../core/assets.js";
import { DialogueBox, text, icon, panel, COL } from "../core/ui.js";
import { TitleScene, pauseMenu } from "../core/scenes.js";
import { LevelSim, levels, totalFireflies } from "./sim.js";
import { LevelView, kitName } from "./view.js";
import { Bot } from "./bot.js";

const SFX = { jump: "jump", land: "land", stomp: "stomp", firefly: "coin", checkpoint: "checkpoint", goal: "fanfare", hurt: "hurt", death: "death" };

export class PlayScene {
  constructor(opts = {}) {
    this.name = "play";
    this.useBot = !!opts.bot;
    this.stats = { deaths: 0, damage_taken: 0, kills: 0, stomps: 0, fireflies: 0, time: 0 };
    this.flags = {};
    this.dialog = new DialogueBox(this.flags);
    this.bot = this.useBot ? new Bot(Data) : null;
    this.index = opts.level || 0;
    this.results = false;
    this.report = { won: false, levels: 0, per_level: [] };
  }
  enter() { this.load(this.index); }
  load(i) {
    const ls = levels(Data);
    if (i >= ls.length) return this.finish();
    this.index = i;
    this.sim = new LevelSim(Data, ls[i], i, this.stats);
    this.view = new LevelView(this.sim);
    this.banner = null; this.nextIn = -1; this.levelDeaths = 0;
    this.bot?.attach(this.sim);
    Engine.log("stage_start", { stage: i, id: ls[i].name || String(i) });
    Audio.music(ls[i].music || Data.project().music?.level || "music_level");
    const intro = ls[i].intro;
    if (intro && !this.useBot && !this.flags["seen_" + intro]) { this.flags["seen_" + intro] = true; this.dialog.open(intro); }
  }
  finish() {
    this.results = true; this.report.won = true;
    Engine.log("run_end", { won: true, stage: this.index });
    Audio.play("fanfare");
    Engine.onFinish?.(this.report);
  }
  tick() {
    if (this.results) { if (Input.pressed("interact") || Input.pressed("ui_accept")) Engine.go(title()); return; }
    if (this.pause) { this.pause.tick(); return; }
    if (this.dialog.active) { this.dialog.tick(); return; }
    if (Input.pressed("pause")) { this.pause = pauseMenu(() => (this.pause = null), () => Engine.go(title())); return; }
    const near = this.sim.npcNear();
    if (near && Input.pressed("interact") && near.dialogue) { this.dialog.open(near.dialogue); return; }
    const inp = this.bot ? this.bot.input() : { x: Input.axis("move_left", "move_right"), jump: Input.held("jump"), pressed: Input.pressed("jump") };
    const before = this.sim.events.length;
    this.sim.tick(inp);
    const ev = this.sim.events.slice(before);
    for (const e of ev) {
      if (SFX[e.type]) Audio.play(SFX[e.type]);
      if (e.type === "stomp") { Engine.stop(0.045); Engine.shake(0.2); }
      if (e.type === "hurt") { Engine.stop(0.09); Engine.shake(0.35); }
      if (e.type === "death") { Engine.shake(0.4); this.levelDeaths++; Engine.log("death", { stage: this.index, x: Math.round(e.x), y: Math.round(e.y), cause: e.cause }); }
      if (e.type === "checkpoint") Engine.log("checkpoint", { stage: this.index, x: Math.round(e.x), y: Math.round(e.y) });
      if (e.type === "checkpoint") this.toast = { t: 1.6, s: tr("toast.checkpoint") };
      this.bot?.onEvent(e);
    }
    if (!this.sim.hero.dead) this.stats.time += 1 / 60;
    // layered music (if the track has stems): combat when a live enemy is within 6 tiles, explore otherwise
    const h = this.sim.hero, foe = (this.sim.critters || []).some((e) => !e.dead && Math.abs(e.x - h.x) < 96 && Math.abs(e.y - h.y) < 64);
    Audio.intensity(this.sim.done ? "calm" : foe ? "combat" : "explore");
    this.view.tick(ev);
    if (this.toast && (this.toast.t -= 1 / 60) <= 0) this.toast = null;
    if (this.sim.done && this.nextIn < 0) {
      const got = this.sim.fireflies.filter((f) => f.taken).length;
      this.banner = tr("level.clear") + "\n" + tr("run.fireflies", got, this.sim.totalFireflies);
      this.nextIn = 132;
      this.report.levels++;
      this.report.per_level.push({ level: this.index, time: Math.round((this.sim.ticks / 60) * 10) / 10, deaths: this.levelDeaths });
      Engine.log("stage_end", { stage: this.index, won: true, time: Math.round((this.sim.ticks / 60) * 10) / 10, deaths: this.levelDeaths });
    }
    if (this.nextIn > 0 && --this.nextIn === 0) this.load(this.index + 1);
  }
  draw(c) {
    this.view.draw(c);
    this.hud(c);
    const near = this.sim.npcNear();
    if (near && !this.dialog.active) text(c, "E", near.feet[0] - Math.round(this.view.cam[0]) - 2, near.feet[1] - Math.round(this.view.cam[1]) - 40, { color: COL.fly });
    if (this.banner) text(c, this.banner, W / 2, 64, { align: "center", color: COL.fly });
    if (this.toast) text(c, this.toast.s, W / 2, 30, { align: "center", color: COL.gold });
    if (this.results) {
      const t = Math.floor(this.stats.time);
      panel(c, "panel", 70, 40, 180, 100);
      text(c, tr("run.won") + "\n" + tr("run.time", `${Math.floor(t / 60)}:${String(t % 60).padStart(2, "0")}`) + "\n" + tr("run.deaths", this.stats.deaths) + "\n" + tr("run.fireflies", this.stats.fireflies, totalFireflies(Data)) + "\n\n" + tr("run.press_e"), W / 2, 50, { align: "center" });
    }
    this.dialog.draw(c);
    this.pause?.draw(c);
  }
  hud(c) {
    const h = this.sim.hero;
    for (let i = 0; i < h.maxHp; i++) if (!icon(c, i < h.hp ? "heart" : "heart_empty", 6 + i * 13, 6)) { c.fillStyle = i < h.hp ? COL.rose : "#3a4466"; c.fillRect(6 + i * 13, 6, 10, 9); }
    const got = this.sim.fireflies.filter((f) => f.taken).length;
    const x = W - 46;
    if (!icon(c, "firefly", x, 5)) { c.fillStyle = COL.fly; c.fillRect(x + 3, 9, 4, 4); }
    text(c, `${got}/${this.sim.totalFireflies}`, x + 14, 6);
    text(c, Data.field(this.sim.data, "title"), W / 2, 6, { align: "center", color: COL.dim });
  }
}

function backdrop(c, t) {
  const kit = kitName(levels(Data)[0] || {});
  for (const [i, layer] of ["parallax_sky", "parallax_far", "parallax_mid", "parallax_near"].entries()) {
    const img = Assets.img(`${kit}/${layer}.png`);
    if (!img) continue;
    const off = -Math.round((t * 6 * i) % img.width);
    for (let x = off; x < W; x += img.width) c.drawImage(img, x, 0);
  }
}
export const title = () => new TitleScene({ backdrop, start: () => Engine.go(new PlayScene()) });

export async function boot(engine) {
  const q = engine.query;
  if (q.bot || q.level != null) engine.go(new PlayScene({ bot: !!q.bot, level: +(q.level || 0) }));
  else engine.go(title());
}
