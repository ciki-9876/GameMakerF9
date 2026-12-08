// Sprites made by the gameforge asset tools. Every asset folder assets/<name>/ has <name>.png (sheet), <name>.json
// (cell, origin) and <name>.anim.json (written by web_new from the SpriteFrames: anim → frames [x, y, w, h], fps,
// loop). Kits (side_kit, env_kit, ui) are plain PNG files loaded by path. assets/index.json lists everything.
const images = {};
const meta = {};

export const Assets = {
  images, meta,
  async loadAll(base = "assets/") {
    let idx = { sprites: [], images: [] };
    try { idx = await (await fetch(base + "index.json", { cache: "no-store" })).json(); } catch (e) { return; }
    const img = (src) => new Promise((ok) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = base + src; });
    await Promise.all([
      ...idx.sprites.map(async (s) => {
        meta[s.name] = s;
        images[s.name] = await img(`${s.name}/${s.name}.png`);
      }),
      ...idx.images.map(async (p) => { images[p] = await img(p); }),
    ]);
  },
  has(name) { return !!images[name]; },
  img(path) { return images[path] || null; },
  anims(name) { return meta[name]?.anims || {}; },
};

/** An animated sprite instance: play("run_e"), tick() once per 1/60 s, draw(ctx, x, y). Falls back through
 *  name_e / name_s / name / default so front-facing sprites and single-anim effects just work. */
export class Sprite {
  constructor(name, anim) {
    this.name = name; this.anim = ""; this.t = 0; this.frame = 0; this.done = false;
    this.flip = false; this.alpha = 1; this.sx = 1; this.sy = 1; this.flash = 0; this.visible = true;
    if (anim) this.play(anim);
  }
  has(a) { return !!Assets.anims(this.name)[a]; }
  resolve(a) {
    const A = Assets.anims(this.name);
    if (A[a]) return a;
    const base = a.replace(/_(e|w|n|s|ne|nw|se|sw)$/, "");
    for (const alt of [base + "_s", base, "default", Object.keys(A)[0]]) if (alt && A[alt]) return alt;
    return a;
  }
  play(a, restart = false) {
    const r = this.resolve(a);
    if (r === this.anim && !restart && !this.done) return this;
    if (r === this.anim && !restart && this.done && !Assets.anims(this.name)[r]?.loop) return this;
    this.anim = r; this.t = 0; this.frame = 0; this.done = false;
    return this;
  }
  tick() {
    const a = Assets.anims(this.name)[this.anim];
    if (!a) return;
    this.t += 1 / 60;
    const f = Math.floor(this.t * (a.fps || 10));
    if (a.loop === false) { this.frame = Math.min(f, a.frames.length - 1); this.done = f >= a.frames.length; }
    else this.frame = f % a.frames.length;
    this.sx += (1 - this.sx) * 0.15; this.sy += (1 - this.sy) * 0.15;
    if (this.flash > 0) this.flash -= 1 / 60;
  }
  /** Draw with the asset's origin at (x, y) (feet for characters); effects without an origin are centred. */
  draw(c, x, y) {
    if (!this.visible) return;
    const img = Assets.img(this.name), m = Assets.meta[this.name], a = m?.anims?.[this.anim];
    if (!img || !a) return;
    const [fx, fy, fw, fh] = a.frames[this.frame] || a.frames[0];
    const ox = m.origin ? m.origin[0] : fw / 2, oy = m.origin ? m.origin[1] : fh / 2;
    c.save();
    c.globalAlpha = this.alpha;
    c.translate(Math.round(x), Math.round(y));
    if (this.sx !== 1 || this.sy !== 1) c.scale(this.sx, this.sy);
    c.drawImage(img, fx, fy, fw, fh, -Math.round(ox), -Math.round(oy), fw, fh);
    if (this.flash > 0) {      // white flash: draw the frame again lit up
      c.globalCompositeOperation = "lighter"; c.globalAlpha = Math.min(1, this.flash / 0.1);
      c.drawImage(img, fx, fy, fw, fh, -Math.round(ox), -Math.round(oy), fw, fh);
      c.drawImage(img, fx, fy, fw, fh, -Math.round(ox), -Math.round(oy), fw, fh);
    }
    c.restore();
  }
}

/** One-shot effects (fx_dust, fx_sparkle, …): Fx.spawn(list, "fx_sparkle", x, y); tick and draw the list. */
export const Fx = {
  spawn(list, name, x, y) { if (Assets.has(name)) list.push({ s: new Sprite(name, "default"), x, y }); },
  tick(list) { for (const f of list) f.s.tick(); for (let i = list.length - 1; i >= 0; i--) if (list[i].s.done) list.splice(i, 1); },
  draw(list, c, ox = 0, oy = 0) { for (const f of list) f.s.draw(c, f.x - ox, f.y - oy); },
};
