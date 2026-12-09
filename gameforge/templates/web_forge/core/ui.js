// UI drawing on the pixel canvas: pixel-font text, nine-slice panels from the project's UI kit (ui_render), a keyboard
// menu and the branching dialogue box (data/dialogue/<id>.json compiled from .dlg by story_compile).
import { Assets } from "./assets.js";
import { Data, tr } from "./data.js";
import { Input } from "./input.js";
import { Audio } from "./audio.js";

export const FONT = '10px "FusionPixel", monospace';
export const COL = { ink: "#181425", bone: "#ead4aa", gold: "#feae34", fly: "#fee761", dim: "#8b9bb4", rose: "#e43b44", mint: "#63c74d", sky: "#2ce8f5", white: "#ffffff" };

// Every glyph is placed on a whole pixel: the proportional pixel font has fractional advances (spaces, punctuation),
// and centring an odd-width line lands on half a pixel; either one makes the canvas anti-alias the glyphs (blurry text).
const ADV = new Map();
function adv(c, ch) {
  let w = ADV.get(ch);
  if (w === undefined) { w = Math.round(c.measureText(ch).width); ADV.set(ch, w); }
  return w;
}
function lineWidth(c, l) { let w = 0; for (const ch of l) w += adv(c, ch); return w; }
// Browsers anti-alias canvas text even for a pixel font, so each glyph is rasterised once per colour into a small
// bitmap with its alpha snapped to 0/255, then stamped with drawImage on a whole pixel.
const GLYPH = new Map();
function glyph(c, ch, color) {
  const key = ch + "|" + color;
  let g = GLYPH.get(key);
  if (g) return g;
  const w = adv(c, ch) + 4, h = 16;
  g = document.createElement("canvas"); g.width = w; g.height = h;
  const x = g.getContext("2d");
  x.font = FONT; x.textBaseline = "top"; x.textAlign = "left"; x.fillStyle = color;
  x.fillText(ch, 2, 2);
  const img = x.getImageData(0, 0, w, h), d = img.data;
  for (let i = 3; i < d.length; i += 4) d[i] = d[i] >= 128 ? 255 : 0;
  x.putImageData(img, 0, 0);
  GLYPH.set(key, g);
  return g;
}
// Text is stamped in device pixels: the context's transform is read, the origin snapped to a whole device pixel and the
// glyphs drawn at a whole-number scale. A fractional scale or offset (translate(x, 46.5), scale(1.5)) would otherwise
// resample the glyph bitmaps unevenly. Such calls are still drawn crisp, and recorded in TEXT_ISSUES with the caller so
// the engine check (?check=S, the "引擎运行" gate) fails and the layout gets fixed instead of hidden.
export const TEXT_ISSUES = [];
function noteIssue(why) {
  if (TEXT_ISSUES.length >= 20) return;
  const at = (new Error().stack || "").split("\n").slice(1).find((l) => !/core\/ui\.js/.test(l)) || "";
  const msg = `${why} at ${at.trim().replace(/^at /, "").replace(/https?:\/\/[^/]+\//, "")}`;
  if (!TEXT_ISSUES.includes(msg)) TEXT_ISSUES.push(msg);
}
function glyphs(c, l, x, y) {
  const color = c.fillStyle;
  if (typeof document === "undefined" || !c.getTransform) {           // Node tests: plain text calls on a stub context
    let xx = x;
    for (const ch of l) { if (ch !== " ") c.fillText(ch, xx, y); xx += adv(c, ch); }
    return;
  }
  const m = c.getTransform();
  const k = Math.max(1, Math.floor(Math.abs(m.a) + 1e-6));
  const ox = Math.round((m.a * x + m.c * y + m.e) / k), oy = Math.round((m.b * x + m.d * y + m.f) / k);
  c.save();
  c.setTransform(k, 0, 0, k, 0, 0);
  let xx = ox;
  for (const ch of l) {
    if (ch !== " ") c.drawImage(glyph(c, ch, color), xx - 2, oy - 2);
    xx += adv(c, ch);
  }
  c.restore();
}
function checkTransform(c) {
  if (!c.getTransform) return;
  const m = c.getTransform();
  if (m.b || m.c || m.a !== m.d || !Number.isInteger(m.a)) noteIssue(`blurry text: drawn under scale ${+m.a.toFixed(3)}x${+m.d.toFixed(3)} (use whole-number scales for anything with text)`);
  else if (!Number.isInteger(m.e) || !Number.isInteger(m.f)) noteIssue(`blurry text: drawn under a fractional translate(${+m.e.toFixed(2)}, ${+m.f.toFixed(2)}) (round it)`);
}

export function text(c, s, x, y, o = {}) {
  checkTransform(c);
  c.font = FONT;
  c.textBaseline = "top";
  c.textAlign = "left";
  const lines = String(s).split("\n");
  lines.forEach((l, i) => {
    const yy = Math.round(y + i * (o.lh || 12)), w = lineWidth(c, l);
    const x0 = Math.round(o.align === "center" ? x - w / 2 : o.align === "right" ? x - w : x);
    if (o.shadow !== false) { c.fillStyle = o.shadowColor || COL.ink; glyphs(c, l, x0 + 1, yy + 1); }
    c.fillStyle = o.color || COL.bone;
    glyphs(c, l, x0, yy);
  });
}
export const measure = (c, s) => { c.font = FONT; return Math.max(0, ...String(s).split("\n").map((l) => lineWidth(c, l))); };

/** Wrap text to a pixel width (CJK can break anywhere, latin at spaces). */
export function wrap(c, s, w) {
  c.font = FONT;
  const out = [];
  for (const para of String(s).split("\n")) {
    let line = "";
    for (const tok of para.match(/[　-鿿＀-￯]|[^\s　-鿿＀-￯]+\s*|\s+/g) || [""]) {
      if (c.measureText(line + tok).width > w && line) { out.push(line.trimEnd()); line = tok.trimStart(); }
      else line += tok;
    }
    out.push(line);
  }
  return out;
}

function kit() { return Data.project().ui_kit || "ember_ui"; }
export function uiImg(part) { return Assets.img(`${kit()}/${part}.png`); }

/** Nine-slice panel from the UI kit (panel, dialog, button_normal, slot…); a flat panel if the kit is missing. */
export function panel(c, part, x, y, w, h) {
  const img = uiImg(part);
  x = Math.round(x); y = Math.round(y); w = Math.round(w); h = Math.round(h);
  if (!img) { c.fillStyle = "rgba(24,20,37,.92)"; c.fillRect(x, y, w, h); c.strokeStyle = "#5a6988"; c.strokeRect(x + 0.5, y + 0.5, w - 1, h - 1); return; }
  const s = { panel: 6, dialog: 8, bar_frame: 2 }[part] || 4, iw = img.width, ih = img.height;
  const P = [[0, s, 0], [s, iw - 2 * s, s], [iw - s, s, w - s]];
  const Q = [[0, s, 0], [s, ih - 2 * s, s], [ih - s, s, h - s]];
  for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) {
    const [sx, sw, dx] = P[i], [sy, sh, dy] = Q[j];
    const dw = i === 1 ? w - 2 * s : s, dh = j === 1 ? h - 2 * s : s;
    if (dw > 0 && dh > 0) c.drawImage(img, sx, sy, sw, sh, x + dx, y + dy, dw, dh);
  }
}
export function icon(c, name, x, y) { const i = uiImg("icon_" + name); if (i) c.drawImage(i, Math.round(x), Math.round(y)); return !!i; }

/** Vertical menu: items [{key|label, do, value?: () => string}]; up/down + accept, cancel closes. */
export class Menu {
  constructor(titleKey, items, w = 140) { this.titleKey = titleKey; this.items = items; this.sel = 0; this.w = w; this.closed = false; }
  tick() {
    if (Input.pressed("ui_down")) { this.sel = (this.sel + 1) % this.items.length; Audio.play("ui_click"); }
    if (Input.pressed("ui_up")) { this.sel = (this.sel + this.items.length - 1) % this.items.length; Audio.play("ui_click"); }
    const it = this.items[this.sel];
    if (Input.pressed("ui_accept")) { Audio.play("ui_confirm"); it.do?.(this); }
    else if ((Input.pressed("ui_left") || Input.pressed("ui_right")) && it.step) { it.step(Input.pressed("ui_right") ? 1 : -1); Audio.play("ui_click"); }
    else if (Input.pressed("ui_cancel")) { this.closed = true; this.onClose?.(); }
  }
  draw(c, cx = 160, cy = 90) {
    const h = 26 + this.items.length * 16, x = cx - this.w / 2, y = cy - h / 2;
    panel(c, "panel", x, y, this.w, h);
    if (this.titleKey) text(c, tr(this.titleKey), cx, y + 7, { align: "center", color: COL.gold });
    this.items.forEach((it, i) => {
      const yy = y + 22 + i * 16, on = i === this.sel;
      if (on) panel(c, "button_hover", x + 8, yy - 2, this.w - 16, 15);
      const label = (it.key ? tr(it.key) : it.label) + (it.value ? "  " + it.value() : "");
      text(c, label, cx, yy, { align: "center", color: on ? COL.ink : COL.bone, shadow: !on });
    });
  }
}

/** Branching dialogue (SYS-DIALOGUE): open(id, flags) shows nodes, choices, sets flags; tick() handles input. */
export class DialogueBox {
  constructor(flags = {}) { this.flags = flags; this.active = false; this.graph = null; this.node = null; this.shown = 0; this.choice = 0; }
  open(id) {
    const g = Data.table("dialogue/" + id);
    if (!g?.nodes) return false;
    this.graph = g; this.active = true; this.show(g.start || "start");
    return true;
  }
  ok(cond) { return !cond || Object.entries(cond).every(([k, v]) => (this.flags[k] ?? false) === v); }
  apply(set) { if (set) Object.assign(this.flags, set); }
  show(id) {
    let n = this.graph.nodes[id];
    for (let guard = 0; n && n.branch && guard < 20; guard++) {
      const b = n.branch.find((x) => this.ok(x.if));
      id = b ? b.next : n.next; n = this.graph.nodes[id];
    }
    if (!n) return this.close();
    this.node = n; this.shown = 0; this.choice = 0;
    this.apply(n.set);
  }
  choices() { return (this.node?.choices || []).filter((ch) => this.ok(ch.if)); }
  full() { return this.shown >= Data.field(this.node, "text").length; }
  advance() {
    if (!this.full()) { this.shown = 1e9; return; }
    const ch = this.choices();
    if (ch.length) return this.choose(this.choice);
    if (this.node.end || !this.node.next) return this.close();
    this.show(this.node.next);
  }
  choose(i) { const ch = this.choices()[i]; if (!ch) return; this.apply(ch.set); ch.next ? this.show(ch.next) : this.close(); }
  close() { this.active = false; this.onClose?.(this.graph?.id); }
  tick() {
    if (!this.active) return;
    this.shown += 0.75;
    const ch = this.choices();
    if (this.full() && ch.length) {
      if (Input.pressed("ui_down")) this.choice = (this.choice + 1) % ch.length;
      if (Input.pressed("ui_up")) this.choice = (this.choice + ch.length - 1) % ch.length;
    }
    if (Input.pressed("ui_accept") || Input.pressed("jump")) { Audio.play("ui_click"); this.advance(); }
  }
  draw(c) {
    if (!this.active) return;
    const x = 12, y = 112, w = 296, h = 60;
    panel(c, "dialog", x, y, w, h);
    const sp = Data.field(this.node, "speaker");
    if (sp) text(c, sp, x + 10, y + 6, { color: COL.gold });
    const body = Data.field(this.node, "text").slice(0, Math.floor(this.shown));
    wrap(c, body, w - 20).slice(0, 3).forEach((l, i) => text(c, l, x + 10, y + 20 + i * 12));
    if (this.full()) {
      const ch = this.choices();
      ch.forEach((o, i) => text(c, (i === this.choice ? "▶ " : "  ") + Data.field(o, "text"), x + w - 10, y + 6 + i * 12 - (ch.length - 1) * 12, { align: "right", color: i === this.choice ? COL.fly : COL.dim }));
      if (!ch.length && Math.floor(Date.now() / 300) % 2) text(c, "▼", x + w - 14, y + h - 14, { color: COL.gold });
    }
  }
}
