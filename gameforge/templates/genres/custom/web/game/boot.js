// Starter game for a free-creation web project: a title screen, then a room where the hero (assets/hero if it
// exists, else a placeholder block) moves with WASD; Esc returns to the title. Grow the real game from here: put the
// project's own version of this file in code/game/boot.js (and more modules in code/game/), keep logic in tick() and
// drawing in draw(), and keep tests/test_smoke.mjs green.
import { Engine, W, H, clamp } from "../core/engine.js";
import { Data, tr } from "../core/data.js";
import { Input } from "../core/input.js";
import { Assets, Sprite } from "../core/assets.js";
import { text, COL } from "../core/ui.js";
import { TitleScene } from "../core/scenes.js";

export class StartScene {
  constructor() { this.name = "start"; this.x = W / 2; this.y = 100; this.facing = "s"; }
  enter() { this.hero = Assets.has("hero") ? new Sprite("hero", "idle_s") : null; }
  tick() {
    if (Input.pressed("ui_cancel")) return Engine.go(title());
    const b = Input.bot?.() || {};
    const vx = b.x ?? Input.axis("move_left", "move_right"), vy = b.y ?? Input.axis("move_up", "move_down");
    const len = Math.hypot(vx, vy) || 1;
    this.x = clamp(this.x + (vx / len) * 1.5, 8, W - 8);
    this.y = clamp(this.y + (vy / len) * 1.5, 16, H - 4);
    if (vx || vy) this.facing = Math.abs(vx) > Math.abs(vy) ? (vx > 0 ? "e" : "w") : vy > 0 ? "s" : "n";
    this.hero?.play(((vx || vy) ? "walk_" : "idle_") + this.facing);
    this.hero?.tick();
  }
  draw(c) {
    c.fillStyle = "#262b44"; c.fillRect(0, 0, W, H);
    if (this.hero) this.hero.draw(c, this.x, this.y);
    else { c.fillStyle = "#f77622"; c.fillRect(Math.round(this.x) - 5, Math.round(this.y) - 14, 10, 14); }
    text(c, tr("start.hint"), W / 2, H - 20, { align: "center", color: COL.dim });
  }
}

function backdrop(c, t) {
  c.fillStyle = "#181425"; c.fillRect(0, 0, W, H);
  for (let i = 0; i < 60; i++) {
    const x = (i * 53) % W, y = (i * 37) % 120, tw = 0.5 + 0.5 * Math.sin(t * 2 + i);
    c.fillStyle = `rgba(234,212,170,${0.2 + 0.6 * tw})`; c.fillRect(x, y, 1, 1);
  }
}
export const title = () => new TitleScene({ backdrop, start: () => Engine.go(new StartScene()) });

export async function boot(engine) {
  engine.go(engine.query.bot || engine.query.level != null ? new StartScene() : title());
}
