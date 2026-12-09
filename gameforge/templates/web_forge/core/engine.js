// gameforge web core: a 320×180 pixel canvas, a fixed 60 Hz simulation and a stack-free scene switcher.
// A scene is any object with optional enter(), tick() (one 1/60 s step, pure game logic), draw(ctx) and leave().
// Game logic never reads the clock: it only advances in tick(), so bots, tests (Node) and screenshots replay exactly.
import { Input } from "./input.js";
import { Audio } from "./audio.js";

export const W = 320, H = 180, DT = 1 / 60;

const query = (() => {
  const out = {};
  const s = globalThis.location?.search || "";
  for (const [k, v] of new URLSearchParams(s)) out[k] = v === "" ? "1" : v;
  return out;
})();

export const Engine = {
  W, H, DT, query,
  mode: query.check != null ? "check" : query.shot != null ? "shot" : "play",
  canvas: null, ctx: null, scene: null, frame: 0, time: 0, errors: [],
  hitstop: 0, trauma: 0, shakeOn: true, flashA: 0, flashColor: "#fff", timeScale: 1,
  _acc: 0, _last: 0, _raf: 0, scale: 1,
  taps: [],

  /** Playtest telemetry: games call Engine.log(type, data) at moments worth counting (stage start/end, death, pick,
   *  run end). A no-op unless a listener is attached (core/playtest.js, only in playtest kits). */
  log(type, d = {}) {
    if (!this.taps.length) return;
    const e = { type, t: Math.round(this.time * 100) / 100, ...d };
    for (const f of this.taps) { try { f(e); } catch (_) { /* telemetry never breaks the game */ } }
  },

  init(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.ctx.imageSmoothingEnabled = false;
    Input.attach(canvas);
    if (this.mode !== "play" || query.mute) Audio.muted = true;
    const fit = () => {
      const r = Math.min(innerWidth / W, innerHeight / H);
      const s = r >= 2 ? Math.floor(r) : Math.max(0.5, r);     // whole pixels when big enough, else fill the frame
      this.scale = s;
      canvas.style.width = W * s + "px";
      canvas.style.height = H * s + "px";
    };
    addEventListener("resize", fit);
    fit();
    canvas.focus();
  },

  go(scene) {
    this.scene?.leave?.();
    this.scene = scene;
    this.log("scene", { name: scene.name || "" });
    scene.enter?.();
  },

  /** One fixed step: input edge latches, hit-stop, scene tick. */
  step() {
    Input.poll();
    if (this.hitstop > 0) { this.hitstop -= DT; Input.endTick(); return; }
    this.frame++;
    this.time += DT;
    this.scene?.tick?.();
    this.trauma = Math.max(0, this.trauma - DT * 1.6);
    this.flashA = Math.max(0, this.flashA - DT * 4);
    Input.endTick();
  },

  draw() {
    const c = this.ctx;
    c.setTransform(1, 0, 0, 1, 0, 0);
    c.fillStyle = "#0f0b19";
    c.fillRect(0, 0, W, H);
    const t = this.shakeOn ? this.trauma * this.trauma : 0;
    if (t > 0) c.translate(Math.round((Math.random() * 2 - 1) * 6 * t), Math.round((Math.random() * 2 - 1) * 4 * t));
    this.scene?.draw?.(c);
    c.setTransform(1, 0, 0, 1, 0, 0);
    if (this.flashA > 0) { c.globalAlpha = this.flashA; c.fillStyle = this.flashColor; c.fillRect(0, 0, W, H); c.globalAlpha = 1; }
  },

  /** Advance `seconds` of game time instantly (screenshots, the QA run check). */
  runFor(seconds) {
    const n = Math.round(seconds * 60);
    for (let i = 0; i < n; i++) {
      try { this.step(); } catch (e) { this.errors.push(String(e.stack || e).slice(0, 300)); break; }
    }
  },

  start() {
    this._last = performance.now();
    const loop = (now) => {
      this._raf = requestAnimationFrame(loop);
      let dt = Math.min(0.1, (now - this._last) / 1000);
      this._last = now;
      this._acc += dt * this.timeScale;
      let n = 0;
      while (this._acc >= DT - 1e-6 && n < 6) { this._acc -= DT; this.step(); n++; }
      if (n === 6) this._acc = 0;
      this.draw();
    };
    this._raf = requestAnimationFrame(loop);
  },

  // ---- feel (SYS-FEEL): hit-stop, trauma shake, screen flash
  stop(seconds) { this.hitstop = Math.max(this.hitstop, seconds); },
  shake(amount) { this.trauma = Math.min(1, this.trauma + amount); },
  flash(color = "#fff", a = 0.5) { this.flashColor = color; this.flashA = a; },
};

// ---- small helpers shared by games
export const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export const lerp = (a, b, t) => a + (b - a) * t;
/** Godot's move_toward. */
export const moveToward = (v, to, d) => (Math.abs(to - v) <= d ? to : v + Math.sign(to - v) * d);
/** Godot's round()/roundi(): halves away from zero (Math.round rounds -0.5 up). */
export const roundAway = (v) => (v < 0 ? -Math.round(-v) : Math.round(v));
export const rectsHit = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
/** Deterministic hash noise in [0, 1) (same formula as the studio's weather and the Godot weather layer). */
export const rnd = (i, k) => { const v = Math.sin(i * 12.9898 + k * 78.233) * 43758.5453; return v - Math.floor(v); };
export const wrapm = (v, m) => v - Math.floor(v / m) * m;
/** Seeded RNG (mulberry32) for anything random in game logic. */
export function rng(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
