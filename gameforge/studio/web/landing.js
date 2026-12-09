/* 游戏工坊 — landing page. No build step, no dependencies, nothing leaves this machine.
   Every demo here is drawn and synthesised in the page: pixel scenes on tiny canvases, voxels projected by hand,
   chiptune from WebAudio oscillators. The only server call is /api/projects, for the shelf of real games. */
"use strict";

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
function h(tag, attrs = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === "class") e.className = v;
    else if (k === "style" && typeof v === "object") for (const [sk, sv] of Object.entries(v)) sk.startsWith("--") ? e.style.setProperty(sk, sv) : (e.style[sk] = sv);
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k === "html") e.innerHTML = v;
    else e.setAttribute(k, v === true ? "" : v);
  }
  for (const k of kids.flat()) if (k != null && k !== false) e.append(k.nodeType ? k : document.createTextNode(String(k)));
  return e;
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const rnd = (a, b) => a + Math.random() * (b - a);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;
const PAL = { ember: "#f77622", gold: "#feae34", fly: "#fee761", mint: "#63c74d", leaf: "#3e8948", sky: "#2ce8f5", blue: "#0099db", rose: "#e43b44",
  plum: "#b55088", violet: "#68386c", wine: "#3e2731", bone: "#ead4aa", paper: "#e4a672", slate: "#262b44", slate2: "#3a4466", mist: "#8b9bb4",
  night: "#0f0b19", brown: "#743f39", brown2: "#b86f50", dark: "#181425", white: "#ffffff", teal: "#124e89", forest: "#265c42", sand: "#e8b796" };

/* ================================================================ sound */
const Sound = {
  on: localStorage.getItem("studio.sound") !== "off", ctx: null,
  init() { if (!this.ctx) { try { this.ctx = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { this.on = false; } } if (this.ctx?.state === "suspended") this.ctx.resume(); },
  live() { return this.on && this.ctx && this.ctx.state === "running"; },
  tone(freq, dur = 0.18, type = "square", vol = 0.05, when = 0, slide = 0) {
    if (!this.on) return; this.init(); if (!this.ctx) return;
    const t = this.ctx.currentTime + when, o = this.ctx.createOscillator(), g = this.ctx.createGain();
    o.type = type; o.frequency.setValueAtTime(freq, t); if (slide) o.frequency.exponentialRampToValueAtTime(Math.max(20, freq * slide), t + dur);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + 0.008); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g).connect(this.ctx.destination); o.start(t); o.stop(t + dur + 0.02);
  },
  noise(dur = 0.2, vol = 0.1, when = 0, hp = 800, sweep = 1) {
    if (!this.on) return; this.init(); if (!this.ctx) return;
    const c = this.ctx, t = c.currentTime + when, n = Math.floor(c.sampleRate * dur), b = c.createBuffer(1, n, c.sampleRate), d = b.getChannelData(0);
    for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
    const s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain();
    s.buffer = b; f.type = "bandpass"; f.frequency.setValueAtTime(hp, t); f.frequency.exponentialRampToValueAtTime(Math.max(60, hp * sweep), t + dur);
    g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    s.connect(f).connect(g).connect(c.destination); s.start(t);
  },
  midi: (n) => 440 * Math.pow(2, (n - 69) / 12),
  click() { this.tone(1200, 0.03, "square", 0.02); },
  chord(root = 60) { [0, 4, 7, 12].forEach((d, i) => this.tone(this.midi(root + d), 0.6, "triangle", 0.045, i * 0.06)); },
  fanfare() { [60, 64, 67, 72, 76, 79, 84].forEach((n, i) => this.tone(this.midi(n), i === 6 ? 0.9 : 0.16, "square", 0.035, i * 0.09)); },
  stamp() { this.tone(110, 0.16, "sine", 0.16, 0, 0.5); this.tone(1400, 0.04, "square", 0.02); },
  whoosh() { this.noise(0.6, 0.18, 0, 300, 8); },
  sfx: {
    slash: () => Sound.noise(0.16, 0.25, 0, 3000, 0.25),
    jump: () => Sound.tone(260, 0.14, "square", 0.04, 0, 2.6),
    pickup: () => { Sound.tone(Sound.midi(84), 0.07, "square", 0.035); Sound.tone(Sound.midi(91), 0.12, "square", 0.035, 0.06); },
    coin: () => { Sound.tone(Sound.midi(83), 0.06, "square", 0.035); Sound.tone(Sound.midi(88), 0.25, "square", 0.035, 0.06); },
    chest: () => [72, 76, 79, 84, 88].forEach((n, i) => Sound.tone(Sound.midi(n), 0.2, "triangle", 0.05, i * 0.06)),
    hurt: () => { Sound.tone(420, 0.18, "sawtooth", 0.05, 0, 0.35); Sound.noise(0.08, 0.08, 0, 1200); },
    boom: () => { Sound.noise(0.7, 0.4, 0, 900, 0.08); Sound.tone(90, 0.5, "sine", 0.25, 0, 0.3); },
    laser: () => Sound.tone(1500, 0.22, "square", 0.03, 0, 0.12),
  },
};

/* ================================================================ embers in the background + bursts on top */
const Embers = (() => {
  const c = $("#embers"), x = c.getContext("2d"), fx = $("#fx"), fxx = fx.getContext("2d");
  let W, H, ps = [], bursts = [], heat = 0, mx = -999, my = -999;
  const size = () => { W = c.width = fx.width = innerWidth; H = c.height = fx.height = innerHeight; };
  addEventListener("resize", size); size();
  addEventListener("pointermove", (e) => { mx = e.clientX; my = e.clientY; if (!REDUCED && Math.random() < 0.25) trail(mx, my); });
  const spawn = () => ({ x: Math.random() * W, y: H + 10, vx: (Math.random() - 0.5) * 0.3, vy: -(0.3 + Math.random() * 0.9), life: 0, max: 300 + Math.random() * 500, s: Math.random() < 0.15 ? 3 : 2, hue: Math.random() });
  for (let i = 0; i < 40; i++) { const p = spawn(); p.y = Math.random() * H; ps.push(p); }
  function trail(px, py) { bursts.push({ x: px, y: py, vx: rnd(-0.5, 0.5), vy: rnd(-1.4, -0.4), g: -0.01, life: 0, max: 40, c: Math.random() < 0.5 ? PAL.gold : PAL.ember, s: 2 }); }
  function frame() {
    x.clearRect(0, 0, W, H);
    const want = REDUCED ? 16 : 40 + heat * 70; while (ps.length < want) ps.push(spawn());
    heat *= 0.994;
    ps = ps.filter((p) => {
      p.life++;
      const dx = p.x - mx, dy = p.y - my, d2 = dx * dx + dy * dy;
      if (d2 < 9000) { p.vx += dx / d2 * 2; p.vy += dy / d2 * 2; }          // embers shy away from the cursor
      p.vx *= 0.98;
      p.x += p.vx + Math.sin((p.life + p.hue * 100) / 40) * 0.25; p.y += p.vy * (1 + heat);
      const a = Math.sin(Math.PI * p.life / p.max) * 0.8;
      x.fillStyle = p.hue < 0.55 ? `rgba(247,118,34,${a})` : p.hue < 0.85 ? `rgba(254,174,52,${a})` : `rgba(254,231,97,${a})`;
      x.fillRect(p.x | 0, p.y | 0, p.s, p.s);
      return p.life < p.max && p.y > -10;
    });
    fxx.clearRect(0, 0, W, H);
    bursts = bursts.filter((p) => {
      p.life++; p.vy += p.g; p.x += p.vx; p.y += p.vy; p.vx *= 0.985;
      fxx.fillStyle = p.c; fxx.globalAlpha = Math.max(0, 1 - p.life / p.max); fxx.fillRect(p.x | 0, p.y | 0, p.s, p.s);
      return p.life < p.max;
    });
    fxx.globalAlpha = 1;
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
  return {
    burst(cx, cy, n = 40, colors = [PAL.fly, PAL.gold, PAL.ember], power = 6) {
      for (let i = 0; i < n; i++) { const a = Math.random() * Math.PI * 2, v = Math.random() * power; bursts.push({ x: cx, y: cy, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 2, g: 0.15, life: 0, max: 40 + Math.random() * 40, c: colors[i % colors.length], s: Math.random() < 0.3 ? 4 : 3 }); }
    },
    heat(v = 0.5) { heat = Math.min(1.5, heat + v); },
  };
})();
function burstAt(el, n, colors, power) { const r = el.getBoundingClientRect(); Embers.burst(r.left + r.width / 2, r.top + r.height / 2, n, colors, power); }

/* pixel flame logo */
(function logoFlame() {
  const c = $("#logoFlame"), x = c.getContext("2d");
  const cols = ["#3e2731", "#9e2835", "#e43b44", "#f77622", "#feae34", "#fee761", "#ffffff"];
  let t = 0;
  (function f() {
    t++; x.clearRect(0, 0, 15, 15);
    for (let yy = 0; yy < 15; yy++) for (let xx = 0; xx < 15; xx++) {
      const dx = (xx - 7) / 7, dy = (14 - yy) / 14, w = 1 - dy * 0.9 + Math.sin(t / 6 + yy * 0.7) * 0.08;
      let v = (1 - Math.abs(dx) / Math.max(0.05, w)) * (1.15 - dy) + Math.sin(t / 4 + xx * 1.3 + yy) * 0.07;
      if (yy > 12) v = Math.abs(dx) < 0.75 ? 0.3 : -1;
      if (v <= 0.05) continue;
      x.fillStyle = cols[Math.min(6, Math.floor(v * 7))]; x.fillRect(xx, yy, 1, 1);
    }
    setTimeout(() => requestAnimationFrame(f), 70);
  })();
})();

/* canvases only animate while on screen */
const Visible = new WeakMap();
const visIO = new IntersectionObserver((es) => es.forEach((e) => Visible.set(e.target, e.isIntersecting)), { rootMargin: "80px" });
function loop(canvas, fn, fps = 30) {
  visIO.observe(canvas);
  let last = 0, t = 0;
  (function f(now) {
    if (Visible.get(canvas) !== false && now - last >= 1000 / fps - 2) { last = now; fn(t++); }
    requestAnimationFrame(f);
  })(0);
}
function flame(x, cx, by, w, hgt, t, scale = 1) { // a little pixel fire rooted at (cx, by)
  const cols = ["#9e2835", "#e43b44", "#f77622", "#feae34", "#fee761", "#ffffff"];
  for (let yy = 0; yy < hgt; yy++) for (let xx = -w; xx <= w; xx++) {
    const dy = yy / hgt, ww = (1 - dy) * w + Math.sin(t / 5 + yy * 0.8) * 0.8;
    let v = (1 - Math.abs(xx) / Math.max(0.6, ww)) * (1.1 - dy) + Math.sin(t / 3 + xx * 1.7 + yy * 1.3) * 0.12;
    if (v <= 0.08) continue;
    x.fillStyle = cols[Math.min(5, Math.floor(v * 6))]; x.fillRect(cx + xx * scale, by - yy * scale, scale, scale);
  }
}

/* ================================================================ chrome: bar, nav, heat gauge, reveals */
const bar = $("#bar"), heatEl = $("#heat"), heatTxt = $("#heatTxt");
const navLinks = $$(".nav a");
function onScroll() {
  const y = scrollY, max = document.documentElement.scrollHeight - innerHeight, p = max > 0 ? y / max : 0;
  bar.classList.toggle("solid", y > 40);
  heatEl.style.height = (p * 100).toFixed(1) + "%"; heatTxt.textContent = Math.round(20 + p * 1180) + "°";
  document.documentElement.style.setProperty("--glow", p.toFixed(3));
  let cur = null; for (const a of navLinks) { const s = $(a.getAttribute("href")); if (s && s.getBoundingClientRect().top < innerHeight * 0.4) cur = a; }
  navLinks.forEach((a) => a.classList.toggle("on", a === cur));
}
addEventListener("scroll", onScroll, { passive: true }); onScroll();

const revealIO = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("in"); revealIO.unobserve(e.target); } }), { threshold: 0.12 });
$$(".reveal").forEach((el) => revealIO.observe(el));
function onceVisible(el, fn, threshold = 0.35) {
  const io = new IntersectionObserver((es) => { if (es[0].isIntersecting) { io.disconnect(); fn(); } }, { threshold });
  io.observe(el);
}
onceVisible($(".facts"), () => $$(".facts b[data-count]").forEach((b) => {
  const n = +b.dataset.count; let i = 0; const id = setInterval(() => { b.textContent = ++i; if (i >= n) clearInterval(id); }, 120);
}), 0.5);

const sb = $("#soundBtn");
const syncSound = () => { sb.textContent = Sound.on ? "♪" : "×"; sb.style.color = Sound.on ? PAL.gold : ""; };
sb.onclick = () => { Sound.on = !Sound.on; localStorage.setItem("studio.sound", Sound.on ? "on" : "off"); syncSound(); if (Sound.on) Sound.chord(67); };
syncSound();
addEventListener("pointerdown", () => Sound.on && Sound.init(), { once: true });

// entering the workshop: the forge swallows the screen
$$("[data-enter]").forEach((a) => a.addEventListener("click", (e) => {
  if (e.metaKey || e.ctrlKey || e.shiftKey) return;
  e.preventDefault();
  const r = a.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
  Sound.whoosh(); Sound.chord(64);
  Embers.burst(cx, cy, 120, [PAL.fly, PAL.gold, PAL.ember, PAL.rose], 10);
  const v = h("div", { class: "exit-veil", style: { "--x": cx + "px", "--y": cy + "px" } });
  document.body.append(v);
  setTimeout(() => (location.href = a.getAttribute("href")), REDUCED ? 0 : 520);
}));
addEventListener("pageshow", () => $$(".exit-veil").forEach((v) => v.remove())); // back button from the studio

// pointer tilt for cards
function tilt(el, deg = 8) {
  el.addEventListener("pointermove", (e) => {
    const r = el.getBoundingClientRect(), px = (e.clientX - r.left) / r.width, py = (e.clientY - r.top) / r.height;
    el.style.transform = `rotateX(${(0.5 - py) * deg}deg) rotateY(${(px - 0.5) * deg}deg) translateY(-3px)`;
    el.style.setProperty("--mx", px * 100 + "%"); el.style.setProperty("--my", py * 100 + "%");
  });
  el.addEventListener("pointerleave", () => (el.style.transform = ""));
}
$$("[data-tilt]").forEach((el) => tilt(el));

/* ================================================================ pixel hero (shared by several demos) */
const HERO = {
  front: ["....HHHH....", "...HHHHHH...", "..HHHHHHHH..", "..HSSSSSSH..", "..SSESSESS..", "..SSSSSSSS..", "...SSSSSS...", "..CCCCCCCC..",
    ".CCCcCCcCCC.", ".SCCcCCcCCS.", ".S.BBBBBB.S.", "...CCCCCC...", "...PP..PP...", "...PP..PP...", "...KK..KK...", "..KKK..KKK.."],
  side: ["....HHHH....", "...HHHHHH...", "..HHHHHHHH..", "..HHHSSSSS..", "..HHSSSSES..", "..HHSSSSSS..", "....SSSSS...", "...CCCCCC...",
    "...CCCCCCC..", "...CCcCCSS..", "...BBBBBB...", "...CCCCCC...", "....PPPP....", "....PP.PP...", "....KK.KK...", "...KKK.KKK.."],
  back: ["....HHHH....", "...HHHHHH...", "..HHHHHHHH..", "..HHHHHHHH..", "..HHHHHHHH..", "..SHHHHHHS..", "...SSSSSS...", "..CCCCCCCC..",
    ".CCCCCCCCCC.", ".SCCcccCCCS.", ".S.BBBBBB.S.", "...CCCCCC...", "...PP..PP...", "...PP..PP...", "...KK..KK...", "..KKK..KKK.."],
  legs: { front: ["...PP..PP...", "...PP...PP..", "...KK...KK..", "..KKK...KK.."], back: ["...PP..PP...", "..PP...PP...", "..KK...KK...", "..KK..KKK..."],
    side: ["....PPPP....", "...PP..PP...", "..KK....KK..", "..KK....KK.."] },
};
const SKINS = [
  { name: "炉火学徒", H: "#743f39", S: "#e8b796", E: "#181425", C: "#e43b44", c: "#9e2835", B: "#feae34", P: "#3a4466", K: "#3e2731" },
  { name: "雪原信使", H: "#ead4aa", S: "#f2c9a0", E: "#124e89", C: "#0099db", c: "#124e89", B: "#ffffff", P: "#262b44", K: "#5a6988" },
  { name: "林地游侠", H: "#be4a2f", S: "#e4a672", E: "#181425", C: "#3e8948", c: "#265c42", B: "#b86f50", P: "#743f39", K: "#3e2731" },
  { name: "星砂邮差", H: "#68386c", S: "#f2c9a0", E: "#181425", C: "#feae34", c: "#f77622", B: "#2ce8f5", P: "#3a4466", K: "#181425" },
  { name: "灯塔机器人", H: "#8b9bb4", S: "#c0cbdc", E: "#2ce8f5", C: "#5a6988", c: "#3a4466", B: "#fee761", P: "#262b44", K: "#181425" },
  { name: "苔藓骑士", H: "#63c74d", S: "#c0cbdc", E: "#181425", C: "#8b9bb4", c: "#5a6988", B: "#3e8948", P: "#3a4466", K: "#262b44" },
];
let skin = 0;
function drawHero(x, px, py, s = 1, view = "side", flip = false, frame = 0, sk = SKINS[skin]) {
  const rows = HERO[view].slice();
  if (frame % 2) { const l = HERO.legs[view]; rows.splice(12, 4, ...l); }
  const bob = frame % 2 ? s : 0;
  for (let r = 0; r < 16; r++) for (let c = 0; c < 12; c++) {
    const k = rows[r][flip ? 11 - c : c]; if (k === ".") continue;
    x.fillStyle = sk[k]; x.fillRect(px + c * s, py + r * s + (r < 12 ? bob : 0), s, s);
  }
}

/* ================================================================ hero: a night forge you can stir with the mouse */
(function heroScene() {
  const c = $("#forge"), x = c.getContext("2d"), W = 240, H = 135;
  let mx = 0.5, my = 0.5, scrollP = 0;
  addEventListener("pointermove", (e) => { mx = e.clientX / innerWidth; my = e.clientY / innerHeight; });
  addEventListener("scroll", () => (scrollP = Math.min(1, scrollY / innerHeight)), { passive: true });
  const stars = Array.from({ length: 70 }, () => ({ x: rnd(0, W), y: rnd(0, 70), p: rnd(0, 6), b: Math.random() < 0.15 }));
  const ridge = (seed, amp, base, rough) => Array.from({ length: W + 60 }, (_, i) => base + Math.sin(i * rough + seed) * amp + Math.sin(i * rough * 2.7 + seed * 3) * amp * 0.4 + Math.sin(i * rough * 7.1) * amp * 0.12);
  const far = ridge(1, 10, 72, 0.035), mid = ridge(4, 8, 92, 0.05), near = ridge(9, 5, 112, 0.08);
  const flies = Array.from({ length: 26 }, () => ({ x: rnd(0, W), y: rnd(60, 130), vx: 0, vy: 0, p: rnd(0, 6) }));
  const sparks = [];
  loop(c, (t) => {
    x.clearRect(0, 0, W, H);
    const ox = (mx - 0.5), sy = scrollP * 30;
    for (const s of stars) { const a = 0.4 + Math.sin(t / 12 + s.p) * 0.35; x.fillStyle = `rgba(234,212,170,${a})`; x.fillRect((s.x - ox * 4 + W) % W | 0, s.y - sy * 0.2 | 0, 1, 1); if (s.b && a > 0.6) { x.fillRect(s.x - ox * 4 - 1 | 0, s.y - sy * 0.2 | 0, 3, 1); } }
    // moon
    x.fillStyle = "#ead4aa"; x.beginPath(); x.arc(196 - ox * 6, 26 - sy * 0.3, 9, 0, 7); x.fill();
    x.fillStyle = "#1a1530"; x.beginPath(); x.arc(200 - ox * 6, 23 - sy * 0.3, 8, 0, 7); x.fill();
    const layer = (arr, col, par, dy) => { x.fillStyle = col; for (let i = 0; i < W; i++) { const v = arr[(i + Math.round(ox * par) + 30) | 0]; x.fillRect(i, v + dy | 0, 1, H); } };
    layer(far, "#262b44", 10, -sy * 0.3); layer(mid, "#2a1f3d", 18, -sy * 0.15);
    // the forge: a stone furnace with a mouth of fire
    const fx = 120 - ox * 26 | 0, fy = 118;
    x.fillStyle = "#3e2731"; x.fillRect(fx - 16, fy - 22, 32, 24); x.fillStyle = "#5a3a45"; x.fillRect(fx - 16, fy - 22, 32, 2);
    x.fillStyle = "#3e2731"; x.fillRect(fx - 5, fy - 40, 10, 18); x.fillStyle = "#5a3a45"; x.fillRect(fx - 6, fy - 42, 12, 3);
    for (let i = 0; i < 4; i++) { x.fillStyle = "#2a1f2a"; x.fillRect(fx - 16 + i * 8 + (i % 2) * 2, fy - 14, 1, 6); }
    x.fillStyle = "#120a10"; x.fillRect(fx - 9, fy - 14, 18, 14);
    flame(x, fx, fy - 1, 7, 14 + Math.sin(t / 7) * 2, t);
    // glow
    const g = x.createRadialGradient(fx, fy - 6, 2, fx, fy - 6, 60); g.addColorStop(0, "rgba(247,118,34,.35)"); g.addColorStop(1, "rgba(247,118,34,0)");
    x.fillStyle = g; x.fillRect(fx - 60, fy - 66, 120, 80);
    // chimney sparks
    if (t % 3 === 0) sparks.push({ x: fx + rnd(-2, 2), y: fy - 42, vx: rnd(-0.2, 0.2) + ox * -0.4, vy: rnd(-0.9, -0.5), l: 0, m: rnd(40, 90) });
    for (let i = sparks.length - 1; i >= 0; i--) { const s = sparks[i]; s.l++; s.x += s.vx + Math.sin(s.l / 8) * 0.2; s.y += s.vy; x.fillStyle = s.l < s.m * 0.4 ? PAL.fly : s.l < s.m * 0.75 ? PAL.gold : PAL.ember; x.fillRect(s.x | 0, s.y | 0, 1, 1); if (s.l > s.m) sparks.splice(i, 1); }
    layer(near, "#181425", 34, 0);
    // a little smith at the anvil, hammering
    const ax = fx + 26; x.fillStyle = "#3a4466"; x.fillRect(ax - 4, 112, 9, 3); x.fillRect(ax - 2, 115, 5, 4); x.fillStyle = "#5a6988"; x.fillRect(ax - 4, 112, 9, 1);
    const hit = (t % 16) < 3; drawHero(x, ax + 6, 100, 1, "side", true, 0);
    x.fillStyle = "#8b9bb4"; if (hit) x.fillRect(ax + 2, 110, 4, 2); else x.fillRect(ax + 4, 104, 3, 2);
    if (t % 16 === 2) for (let i = 0; i < 5; i++) sparks.push({ x: ax, y: 111, vx: rnd(-1, 1), vy: rnd(-1.2, -0.3), l: 0, m: rnd(8, 18) });
    // fireflies follow the pointer a little
    const tx = mx * W, ty = my * H;
    for (const f of flies) {
      f.vx += (tx - f.x) * 0.0004 + Math.sin(t / 30 + f.p) * 0.02; f.vy += (ty - f.y) * 0.0004 + Math.cos(t / 25 + f.p) * 0.02;
      f.vx *= 0.96; f.vy *= 0.96; f.x += f.vx; f.y += f.vy;
      const a = 0.45 + Math.sin(t / 8 + f.p) * 0.45; x.fillStyle = `rgba(254,231,97,${a})`; x.fillRect(f.x | 0, f.y | 0, 1, 1);
      if (a > 0.7) { x.fillStyle = `rgba(254,231,97,${a * 0.25})`; x.fillRect(f.x - 1 | 0, f.y - 1 | 0, 3, 3); }
    }
  }, 24);
})();

/* typed briefs */
const BRIEFS = [
  "暴雨夜，守塔的小机器人沿着悬崖一路点亮熄灭的航标灯。",
  "被诅咒的甜品店地下室，学徒挥着擀面杖打退软糖怪。",
  "一只看不见的小蝙蝠，靠回声在漆黑的洞穴里找出口。",
  "沙漠绿洲的最后一口井，沿峡谷造塔挡住一波波沙虫。",
  "地下洞穴里的烛火剑士，用一副小小的牌组连打五场。",
  "在漂浮群岛之间送信的小邮差，靠二段跳找到每一位收件人。",
];
(async function typer() {
  const el = $("#typed"); let i = 0;
  if (REDUCED) { el.textContent = BRIEFS[0]; return; }
  for (;;) {
    const s = BRIEFS[i++ % BRIEFS.length];
    for (let k = 1; k <= s.length; k++) { el.textContent = s.slice(0, k); await sleep(55 + Math.random() * 60); }
    await sleep(2200);
    for (let k = s.length; k >= 0; k -= 2) { el.textContent = s.slice(0, k); await sleep(18); }
    await sleep(300);
  }
})();

/* ================================================================ 01 demo: one sentence → one game */
const THEMES = [
  { k: /雨|雷|风暴|港|灯塔|海/, name: "雨夜", sky: ["#0b1020", "#1b2540"], hill: "#202a44", ground: "#3a4466", top: "#5a6988", fx: "rain", accent: PAL.fly, root: 57 },
  { k: /雪|冰|极地|冬/, name: "雪原", sky: ["#1a2a4a", "#4a6a9a"], hill: "#7f93b8", ground: "#c0cbdc", top: "#ffffff", fx: "snow", accent: PAL.sky, root: 62 },
  { k: /沙|漠|绿洲|峡谷/, name: "沙海", sky: ["#3e2731", "#c0603a"], hill: "#9a5a3a", ground: "#be772b", top: "#e8b796", fx: "dust", accent: PAL.gold, root: 55 },
  { k: /洞|窟|地下|地牢|蝙蝠|黑/, name: "洞穴", sky: ["#08060d", "#1c1427"], hill: "#2a1f3d", ground: "#3e2731", top: "#68386c", fx: "drip", accent: PAL.plum, root: 52 },
  { k: /糖|甜|果|花|森|林|苔|草/, name: "草地", sky: ["#2a4a7a", "#7ab6d8"], hill: "#3e8948", ground: "#743f39", top: "#63c74d", fx: "petal", accent: PAL.rose, root: 64 },
  { k: /./, name: "星夜", sky: ["#120e1d", "#3a2a5a"], hill: "#262b44", ground: "#3e2731", top: "#b55088", fx: "stars", accent: PAL.fly, root: 60 },
];
const STEPS = [
  ["概念", "读懂这句话", (b, th) => `主题定为「${th.name}」，主角、配色、关卡名随之确定`],
  ["文稿", "愿景 · 系统 · 数值", () => "写好 7 份设计文稿，数值表可直接导出"],
  ["角色", "8 方向动画", (b) => `主角「${SKINS[skin].name}」：待机、奔跑、跳跃，共 8 个方向`],
  ["场景", "瓷砖 · 视差 · 道具", (b, th) => `画好${th.name}地形、三层视差背景和 12 件道具`],
  ["音乐", "芯片音乐 · 音效", () => "合成一首循环曲和 14 个音效，削波与静音检查通过"],
  ["关卡", "按难度曲线生成", () => "生成 3 关，每一跳都模拟过，终点全部可达"],
  ["代码", "工程与玩法", () => "组装工程、接好资产，运行没有脚本错误"],
  ["验收", "机器人试玩 · 8 道验收", () => "试玩机器人通关 3 关，8/8 验收通过"],
];
const Demo = { step: -1, theme: THEMES[5], running: false, bot: 0, plats: [], notes: [] };
(function demoInit() {
  const ta = $("#dBrief"), chips = $("#dChips"), steps = $("#dSteps"), log = $("#dLog"), tag = $("#dTag"), go = $("#dGo");
  [["雨夜灯塔", BRIEFS[0]], ["糖果地牢", BRIEFS[1]], ["回声洞穴", BRIEFS[2]], ["沙海守井", BRIEFS[3]], ["雪原来信", "极地小邮局的信使，踩着冰面把最后一封信送到灯塔。"]]
    .forEach(([n, b]) => chips.append(h("button", { class: "chip", onclick: () => { ta.value = b; Sound.click(); preview(); } }, n)));
  STEPS.forEach(([n, s]) => steps.append(h("li", {}, h("i"), h("b", {}, n), h("span", {}, s))));
  const pickTheme = () => THEMES.find((t) => t.k.test(ta.value)) || THEMES[5];
  const preview = () => { if (!Demo.running) { Demo.theme = pickTheme(); Demo.step = -1; $$("li", steps).forEach((l) => l.className = ""); tag.textContent = `主题预判：${Demo.theme.name}`; } };
  ta.addEventListener("input", preview); preview();
  function line(html, ok) { log.append(h("p", { class: ok ? "ok" : "", html })); while (log.children.length > 9) log.firstChild.remove(); }
  go.onclick = async () => {
    if (Demo.running) return;
    const brief = ta.value.trim() || BRIEFS[0];
    Demo.running = true; go.disabled = true; Demo.theme = pickTheme(); Demo.step = -1; Demo.bot = 0;
    Sound.init(); Sound.whoosh(); Embers.heat(1); burstAt(go, 60);
    log.innerHTML = ""; line(`<b>开炉</b> “${brief.replace(/[<>&]/g, "")}”`);
    Demo.plats = genPlats(3, 24, 192); skin = (brief.length * 7) % SKINS.length;
    const lis = $$("li", steps); lis.forEach((l) => (l.className = ""));
    for (let i = 0; i < STEPS.length; i++) {
      lis[i].className = "run"; tag.textContent = `${STEPS[i][0]}中…`; Demo.step = i - 0.5;
      await sleep(REDUCED ? 100 : 650 + Math.random() * 400);
      Demo.step = i; lis[i].className = "done"; line(`<b>${STEPS[i][0]}</b> ${STEPS[i][2](brief, Demo.theme)}`, true);
      Sound.tone(Sound.midi(Demo.theme.root + [0, 2, 4, 7, 9, 12, 14, 16][i]), 0.22, "triangle", 0.06);
      if (i === 4) playTheme(Demo.theme.root);
      burstAt(lis[i], 14, [PAL.fly, PAL.gold]);
    }
    tag.textContent = "8/8 验收通过 · 可以玩了"; Sound.fanfare(); burstAt($("#dCanvas"), 120, [PAL.fly, PAL.gold, PAL.mint, PAL.sky], 9);
    go.disabled = false; Demo.running = false; go.textContent = "再 开 一 炉";
  };
})();
function playTheme(root) { const m = [0, 4, 7, 12, 11, 7, 4, 7, 0, 5, 9, 12, 14, 12, 7, 4]; m.forEach((d, i) => { Sound.tone(Sound.midi(root + 12 + d), 0.14, "square", 0.025, i * 0.13); if (i % 4 === 0) Sound.tone(Sound.midi(root - 12 + [0, 5, 7, 0][i / 4]), 0.45, "triangle", 0.06, i * 0.13); }); }
function genPlats(diff, x0, W, y0 = 84) { // platforms for a side-view level: [x, y, w]
  const ps = [[0, y0, x0 + 10]]; let x = x0 + 10, y = y0;
  while (x < W - 30) { const gap = 6 + Math.random() * (5 + diff * 3), w = 14 + Math.random() * (26 - diff * 3); y = clamp(y + rnd(-10, 10), y0 - 34, y0); x += gap; ps.push([x | 0, y | 0, w | 0]); x += w; }
  ps.push([x + 6 | 0, y0, W]); return ps;
}
(function demoCanvas() {
  const c = $("#dCanvas"), x = c.getContext("2d"), W = 192, H = 108;
  const parts = [];
  Demo.plats = genPlats(3, 24, W);
  loop(c, (t) => {
    const th = Demo.theme, st = Demo.step;
    // sky
    const g = x.createLinearGradient(0, 0, 0, H); g.addColorStop(0, th.sky[0]); g.addColorStop(1, th.sky[1]); x.fillStyle = g; x.fillRect(0, 0, W, H);
    if (st < 0) { // empty forge: a blueprint grid waiting for work
      x.strokeStyle = "rgba(139,155,180,.12)"; for (let i = 0; i < W; i += 8) { x.beginPath(); x.moveTo(i + 0.5, 0); x.lineTo(i + 0.5, H); x.stroke(); } for (let j = 0; j < H; j += 8) { x.beginPath(); x.moveTo(0, j + 0.5); x.lineTo(W, j + 0.5); x.stroke(); }
      flame(x, W / 2, 70, 6, 14, t, 2); return;
    }
    if (st >= 0) { x.fillStyle = th.accent; x.globalAlpha = 0.8; x.beginPath(); x.arc(160, 20, 7, 0, 7); x.fill(); x.globalAlpha = 1; }
    if (st >= 3) { // parallax hills
      x.fillStyle = th.hill; for (let i = 0; i < W; i++) { const v = 62 + Math.sin((i + t * 0.2) * 0.05) * 7 + Math.sin(i * 0.13) * 3; x.fillRect(i, v | 0, 1, H); }
    }
    if (st >= 1 && st < 3) { // design docs flying in
      for (let i = 0; i < 7; i++) { const k = Math.min(1, Math.max(0, (st - 1) * 1.6 - i * 0.12)); const px = 20 + i * 22, py = 30 + (1 - k) * 60 + Math.sin(t / 10 + i) * 2;
        x.globalAlpha = k; x.fillStyle = PAL.bone; x.fillRect(px, py, 16, 20); x.fillStyle = PAL.paper; for (let l = 0; l < 4; l++) x.fillRect(px + 3, py + 4 + l * 4, 10 - (l % 2) * 4, 1); x.globalAlpha = 1; }
    }
    const plats = Demo.plats;
    if (st >= 3) for (const [px, py, pw] of plats) { x.fillStyle = th.ground; x.fillRect(px, py, pw, H - py); x.fillStyle = th.top; x.fillRect(px, py, pw, 2); for (let k = 0; k < pw; k += 6) { x.fillStyle = "rgba(0,0,0,.18)"; x.fillRect(px + k + 2, py + 5 + (k % 12 ? 4 : 0), 2, 2); } }
    if (st >= 5) { // level: jump arcs + goal flag + lanterns
      x.fillStyle = "rgba(254,231,97,.5)";
      for (let i = 0; i < plats.length - 1; i++) { const a = plats[i], b = plats[i + 1], x1 = a[0] + a[2] - 4, y1 = a[1] - 6, x2 = b[0] + 4, y2 = b[1] - 6;
        for (let s = 0; s <= 1; s += 0.08) { const px = x1 + (x2 - x1) * s, py = y1 + (y2 - y1) * s - Math.sin(Math.PI * s) * 16; if ((t / 2 | 0) % 2 === Math.round(s * 12) % 2) x.fillRect(px | 0, py | 0, 1, 1); } }
      const last = plats[plats.length - 1]; x.fillStyle = PAL.bone; x.fillRect(last[0] + 10, last[1] - 18, 1, 18); x.fillStyle = th.accent; x.fillRect(last[0] + 11, last[1] - 18 + (t / 6 % 2 | 0), 7, 4);
      plats.slice(1, -1).forEach(([px, py, pw], i) => { if (i % 2) return; const lit = st >= 7; x.fillStyle = "#3a4466"; x.fillRect(px + pw / 2 | 0, py - 8, 1, 8); x.fillStyle = lit ? PAL.fly : "#5a6988"; x.fillRect((px + pw / 2 | 0) - 1, py - 11, 3, 3); });
    }
    if (st >= 2) { // the hero: idles on the first platform until the code exists, then the bot runs the level
      let hx = 10, hy = plats[0][1] - 16, fr = (t / 6 | 0) % 2, view = "side";
      if (st >= 6.5) {
        Demo.bot = (Demo.bot + 0.9) % (W + 20);
        hx = Demo.bot - 10; const xc = hx + 6;
        let ground = H + 20; for (const [px, py, pw] of plats) if (xc >= px - 2 && xc <= px + pw + 2) ground = Math.min(ground, py);
        // jump over gaps: interpolate between platforms
        let air = 0; for (let i = 0; i < plats.length - 1; i++) { const a = plats[i], b = plats[i + 1], x1 = a[0] + a[2] - 4, x2 = b[0] + 4;
          if (xc > x1 && xc < x2) { const s = (xc - x1) / (x2 - x1); ground = a[1] + (b[1] - a[1]) * s - Math.sin(Math.PI * s) * 16; air = 1; } }
        hy = ground - 16; fr = air ? 1 : (t / 3 | 0) % 2;
        if (air && Math.random() < 0.3) parts.push({ x: xc, y: hy + 16, vx: rnd(-0.3, 0.3), vy: rnd(0, 0.4), l: 0, c: th.accent });
      } else if (st < 2.5) { view = "front"; }
      drawHero(x, hx | 0, hy | 0, 1, view, false, fr);
    }
    if (st >= 4) { // music: notes rising off the stage
      if (t % 14 === 0) Demo.notes.push({ x: rnd(20, W - 20), y: H - 10, l: 0 });
      Demo.notes = Demo.notes.filter((n) => { n.l++; n.y -= 0.4; const a = 1 - n.l / 120; x.fillStyle = `rgba(254,231,97,${a * 0.8})`; x.fillRect(n.x | 0, n.y | 0, 2, 2); x.fillRect((n.x | 0) + 1, (n.y | 0) - 4, 1, 4); x.fillRect((n.x | 0) + 1, (n.y | 0) - 4, 2, 1); return n.l < 120; });
    }
    // weather
    if (st >= 3) {
      if (th.fx === "rain") { x.fillStyle = "rgba(139,155,180,.5)"; for (let i = 0; i < 40; i++) { const px = (i * 47 + t * 3) % W, py = (i * 31 + t * 6) % H; x.fillRect(px | 0, py | 0, 1, 3); } }
      if (th.fx === "snow") { x.fillStyle = "rgba(255,255,255,.8)"; for (let i = 0; i < 40; i++) { const px = (i * 47 + Math.sin(t / 20 + i) * 6 + t * 0.3) % W, py = (i * 31 + t * 0.6) % H; x.fillRect(px | 0, py | 0, 1, 1); } }
      if (th.fx === "dust") { x.fillStyle = "rgba(232,183,150,.45)"; for (let i = 0; i < 30; i++) { const px = (i * 47 + t * 1.5) % W, py = (i * 29 + Math.sin(t / 15 + i) * 4) % H; x.fillRect(px | 0, py | 0, 2, 1); } }
      if (th.fx === "petal") { x.fillStyle = "rgba(228,59,68,.6)"; for (let i = 0; i < 16; i++) { const px = (i * 47 + t * 0.6) % W, py = (i * 31 + t * 0.5 + Math.sin(t / 10 + i) * 3) % H; x.fillRect(px | 0, py | 0, 2, 1); } }
      if (th.fx === "drip") { x.fillStyle = "rgba(181,80,136,.6)"; for (let i = 0; i < 10; i++) { const px = (i * 41) % W, py = (t * 1.2 + i * 37) % H; x.fillRect(px | 0, py | 0, 1, 2); } }
      if (th.fx === "stars") { for (let i = 0; i < 26; i++) { x.fillStyle = `rgba(254,231,97,${0.3 + Math.sin(t / 9 + i) * 0.3})`; x.fillRect((i * 53) % W, (i * 17) % 50, 1, 1); } }
    }
    for (let i = parts.length - 1; i >= 0; i--) { const p = parts[i]; p.l++; p.x += p.vx; p.y += p.vy; x.fillStyle = p.c; x.globalAlpha = 1 - p.l / 20; x.fillRect(p.x | 0, p.y | 0, 1, 1); x.globalAlpha = 1; if (p.l > 20) parts.splice(i, 1); }
  }, 30);
})();

/* ================================================================ 02 modes */
(function modes() {
  const sw = $(".switch"), btns = $$("button", sw), modes = $$(".mode");
  let typing = 0;
  btns.forEach((b, i) => b.onclick = () => {
    sw.dataset.on = i; btns.forEach((o) => o.classList.toggle("on", o === b)); modes.forEach((m) => m.classList.toggle("on", m.dataset.m === b.dataset.m)); Sound.click();
    if (b.dataset.m === "free") typeReply(++typing);
  });
  async function typeReply(id) {
    const el = $("#freeReply"), s = "可以。声波碰到“沉睡体”时让它醒来并朝声源移动。我先加进设计文稿和任务板，再写代码和一个测试：同一处连续发两次声波，石像应该开始移动。";
    el.textContent = ""; for (let k = 1; k <= s.length; k++) { if (id !== typing) return; el.textContent = s.slice(0, k); await sleep(REDUCED ? 0 : 26); }
  }
  // genre cards: tiny looping scenes
  const G = [["俯视角动作", "房间 · 近战 · 掉落", drawTop], ["横版平台", "精准跳跃 · 收集 · 检查点", drawPlat], ["塔防", "造塔 · 升级 · 波次", drawTD], ["卡牌构筑", "能量 · 意图 · 每战选牌", drawCards]];
  const grid = $("#genreGrid");
  for (const [n, s, fn] of G) {
    const c = h("canvas", { class: "px", width: 96, height: 48 }), x = c.getContext("2d");
    const card = h("div", { class: "genre" }, c, h("b", {}, n), h("span", {}, s)); grid.append(card); tilt(card, 10);
    loop(c, (t) => fn(x, t), 20);
  }
  function drawTop(x, t) {
    x.fillStyle = "#2a1f3d"; x.fillRect(0, 0, 96, 48);
    for (let i = 0; i < 12; i++) for (let j = 0; j < 6; j++) { x.fillStyle = (i + j) % 2 ? "#3e2731" : "#46303b"; x.fillRect(i * 8, j * 8, 8, 8); }
    x.fillStyle = "#181425"; x.fillRect(0, 0, 96, 6); x.fillRect(0, 42, 96, 6);
    const hx = 30 + Math.sin(t / 14) * 14, hy = 22 + Math.cos(t / 18) * 6; drawHero(x, hx | 0, hy - 8 | 0, 1, "front", false, (t / 4 | 0) % 2);
    for (let k = 0; k < 2; k++) { const sx = 64 + k * 14 + Math.sin(t / 9 + k) * 3, sy = 18 + k * 12; x.fillStyle = PAL.mint; x.fillRect(sx | 0, sy | 0, 7, 5); x.fillStyle = "#265c42"; x.fillRect(sx | 0, sy + 4 | 0, 7, 1); x.fillStyle = "#fff"; x.fillRect(sx + 1 | 0, sy + 1 | 0, 1, 1); x.fillRect(sx + 4 | 0, sy + 1 | 0, 1, 1); }
    if ((t / 6 | 0) % 4 === 0) { x.fillStyle = PAL.white; x.fillRect(hx + 10 | 0, hy | 0, 8, 1); x.fillRect(hx + 12 | 0, hy - 2 | 0, 5, 1); }
  }
  function drawPlat(x, t) {
    const g = x.createLinearGradient(0, 0, 0, 48); g.addColorStop(0, "#2a4a7a"); g.addColorStop(1, "#7ab6d8"); x.fillStyle = g; x.fillRect(0, 0, 96, 48);
    x.fillStyle = "#3e8948"; for (let i = 0; i < 96; i++) x.fillRect(i, 30 + Math.sin(i / 9 + t / 40) * 3 | 0, 1, 20);
    const ps = [[0, 40, 26], [34, 32, 16], [58, 26, 14], [80, 36, 16]];
    for (const [px, py, pw] of ps) { x.fillStyle = "#743f39"; x.fillRect(px, py, pw, 48); x.fillStyle = "#63c74d"; x.fillRect(px, py, pw, 2); }
    const s = (t % 90) / 90, path = [[8, 40], [40, 32], [64, 26], [86, 36]], seg = Math.min(2, Math.floor(s * 3)), k = s * 3 - seg;
    const [ax, ay] = path[seg], [bx, by] = path[seg + 1]; const hx = ax + (bx - ax) * k, hy = ay + (by - ay) * k - Math.sin(Math.PI * k) * 12;
    drawHero(x, hx - 6 | 0, hy - 16 | 0, 1, "side", false, 1);
    x.fillStyle = `rgba(254,231,97,${0.5 + Math.sin(t / 5) * 0.5})`; x.fillRect(48, 18, 2, 2); x.fillRect(72, 14, 2, 2);
  }
  function drawTD(x, t) {
    x.fillStyle = "#3e8948"; x.fillRect(0, 0, 96, 48);
    x.fillStyle = "#c28569"; x.fillRect(0, 20, 40, 8); x.fillRect(32, 8, 8, 20); x.fillRect(32, 8, 40, 8); x.fillRect(64, 8, 8, 32); x.fillRect(64, 32, 32, 8);
    const tw = [[18, 32], [48, 22], [80, 22]];
    for (const [tx, ty] of tw) { x.fillStyle = "#5a6988"; x.fillRect(tx - 3, ty - 3, 7, 8); x.fillStyle = PAL.gold; x.fillRect(tx - 1, ty - 5, 3, 3); }
    for (let i = 0; i < 4; i++) { const p = ((t * 0.9 + i * 30) % 160); let ex, ey;
      if (p < 36) { ex = p; ey = 24; } else if (p < 48) { ex = 36; ey = 24 - (p - 36); } else if (p < 80) { ex = 36 + (p - 48); ey = 12; } else if (p < 104) { ex = 68; ey = 12 + (p - 80); } else { ex = 68 + (p - 104); ey = 36; }
      x.fillStyle = PAL.rose; x.fillRect(ex - 2 | 0, ey - 2 | 0, 4, 4);
      if ((t + i * 7) % 20 < 3) { x.strokeStyle = PAL.fly; x.beginPath(); x.moveTo(48.5, 19.5); x.lineTo(ex + 0.5, ey + 0.5); x.stroke(); } }
  }
  function drawCards(x, t) {
    x.fillStyle = "#2a1f3d"; x.fillRect(0, 0, 96, 48); x.fillStyle = "#3e2731"; x.fillRect(0, 36, 96, 12);
    const cols = [PAL.rose, PAL.blue, PAL.mint, PAL.gold, PAL.plum];
    for (let i = 0; i < 5; i++) { const a = (i - 2) * 0.18, lift = (t / 12 | 0) % 5 === i ? 5 : 0, cx = 48 + (i - 2) * 11, cy = 34 - lift + Math.abs(i - 2) * 2;
      x.save(); x.translate(cx, cy); x.rotate(a); x.fillStyle = "#ead4aa"; x.fillRect(-6, -9, 12, 17); x.fillStyle = cols[i]; x.fillRect(-4, -7, 8, 7); x.fillStyle = "#743f39"; x.fillRect(-4, 2, 8, 1); x.fillRect(-4, 4, 6, 1); x.restore(); }
    x.fillStyle = "#68386c"; x.fillRect(70, 4, 14, 14); x.fillStyle = PAL.rose; x.fillRect(73, 8, 2, 2); x.fillRect(79, 8, 2, 2); x.fillStyle = PAL.fly; x.font = "7px monospace"; x.fillText("⚔", 85, 10);
  }
})();

/* ================================================================ 03 art: hero turnaround, voxels, sequencer, SFX */
(function art() {
  const c = $("#hero8"), x = c.getContext("2d");
  const VIEWS = [["front", false], ["side", false], ["back", false], ["side", true]];
  let view = 1, run = true;
  $("#heroSkin").onclick = (e) => { skin = (skin + 1) % SKINS.length; Sound.sfx.pickup(); burstAt(c, 30, [SKINS[skin].C, SKINS[skin].B, SKINS[skin].H]); syncSwatches(); };
  $("#heroTurn").onclick = () => { view = (view + 1) % 4; Sound.click(); };
  c.onclick = () => { run = !run; Sound.sfx.jump(); };
  loop(c, (t) => {
    x.clearRect(0, 0, 32, 32);
    x.fillStyle = "rgba(0,0,0,.3)"; x.fillRect(11, 26, 10, 1);
    const [v, f] = VIEWS[view]; drawHero(x, 10, 10, 1, v, f, run ? (t / 4 | 0) % 2 : 0);
  }, 20);
  // voxel models, projected by hand and drawn small so they come out as 3D pixel sprites
  const MODELS = [
    ["小树", () => { const v = []; for (let y = 0; y < 4; y++) for (const [a, b] of [[3, 3], [4, 3], [3, 4], [4, 4]]) v.push([a, y, b, y % 2 ? "#743f39" : "#8a4b3f"]);
      for (let a = 0; a < 8; a++) for (let y = 3; y < 9; y++) for (let b = 0; b < 8; b++) { const d = Math.hypot(a - 3.5, (y - 5.5) * 1.15, b - 3.5); if (d < 3.4 && Math.random() > 0.06) v.push([a, y, b, d > 2.6 ? "#265c42" : y > 6 ? "#63c74d" : "#3e8948"]); } return v; }],
    ["小屋", () => { const v = []; for (let a = 0; a < 7; a++) for (let b = 0; b < 6; b++) for (let y = 0; y < 4; y++) if (a === 0 || a === 6 || b === 0 || b === 5) { const door = b === 0 && a === 3 && y < 2, win = (a === 0 || a === 6) && b === 2 && y === 2; v.push([a, y, b, door ? "#743f39" : win ? "#fee761" : y === 0 ? "#b86f50" : "#ead4aa"]); }
      for (let k = 0; k < 4; k++) for (let a = k - 1; a < 8 - k; a++) for (const b of [k, 5 - k]) v.push([a, 4 + k, b, k % 2 ? "#be4a2f" : "#e43b44"]); v.push([5, 7, 3, "#5a6988"]); v.push([5, 8, 3, "#5a6988"]); return v; }],
    ["水晶", () => { const v = []; for (let y = 0; y < 10; y++) { const r = y < 3 ? y + 1 : Math.max(0, 4 - (y - 3) * 0.6); for (let a = 0; a < 8; a++) for (let b = 0; b < 8; b++) if (Math.abs(a - 3.5) + Math.abs(b - 3.5) <= r) v.push([a, y, b, y > 6 ? "#ffffff" : (a + y) % 3 ? "#2ce8f5" : "#0099db"]); }
      for (let a = 0; a < 8; a++) for (let b = 0; b < 8; b++) if (Math.hypot(a - 3.5, b - 3.5) < 4) v.push([a, -1, b, "#5a6988"]); return v; }],
    ["蘑菇", () => { const v = []; for (let y = 0; y < 4; y++) for (let a = 3; a < 5; a++) for (let b = 3; b < 5; b++) v.push([a, y, b, "#ead4aa"]);
      for (let a = 0; a < 8; a++) for (let b = 0; b < 8; b++) for (let y = 4; y < 7; y++) { const d = Math.hypot(a - 3.5, b - 3.5); if (d < 4 - (y - 4) * 1.2) v.push([a, y, b, (a * 3 + b * 5 + y) % 7 === 0 ? "#ffffff" : "#e43b44"]); } return v; }],
    ["宝箱", () => { const v = []; for (let a = 0; a < 7; a++) for (let b = 0; b < 5; b++) for (let y = 0; y < 5; y++) { const edge = a === 0 || a === 6 || y === 2 || y === 4; const lock = b === 0 && a === 3 && (y === 2 || y === 3); v.push([a, y, b, lock ? "#fee761" : edge ? "#feae34" : y > 2 ? "#b86f50" : "#743f39"]); } return v; }],
  ];
  const vc = $("#vox"), vx = vc.getContext("2d"), off = document.createElement("canvas"), ox = off.getContext("2d");
  off.width = 100; off.height = 81; vx.imageSmoothingEnabled = false;
  let mi = 0, vox = MODELS[0][1](), angle = 0.6, spin = 0.012, drag = null;
  const shade = (hex, k) => { const n = parseInt(hex.slice(1), 16); const r = Math.min(255, (n >> 16) * k | 0), g = Math.min(255, (n >> 8 & 255) * k | 0), b = Math.min(255, (n & 255) * k | 0); return `rgb(${r},${g},${b})`; };
  let set = new Set();
  const build = () => { set = new Set(vox.map(([a, y, b]) => `${a},${y},${b}`)); };
  build();
  $("#voxNext").onclick = () => { mi = (mi + 1) % MODELS.length; vox = MODELS[mi][1](); build(); Sound.sfx.coin(); burstAt(vc, 24, [PAL.sky, PAL.fly]); };
  vc.addEventListener("pointerdown", (e) => { drag = { x: e.clientX, a: angle }; vc.setPointerCapture(e.pointerId); spin = 0; });
  vc.addEventListener("pointermove", (e) => { if (drag) angle = drag.a + (e.clientX - drag.x) * 0.012; });
  vc.addEventListener("pointerup", () => { drag = null; spin = 0.012; });
  const FACES = [[1, 0, "x+"], [-1, 0, "x-"], [0, 1, "z+"], [0, -1, "z-"]];
  loop(vc, () => {
    angle += spin;
    const s = 4.2, el = 0.55, ca = Math.cos(angle), sa = Math.sin(angle), cx = 50, cy = 56;
    const P = (a, y, b) => { const u = a - 3.5, w = b - 3.5, ru = u * ca - w * sa, rw = u * sa + w * ca; return [cx + ru * s, cy + rw * s * el - y * s * 0.86, rw]; };
    const items = vox.map((v) => { const [, , d] = P(v[0] + 0.5, v[1], v[2] + 0.5); return [d + v[1] * 0.001, v]; }).sort((p, q) => p[0] - q[0]);
    ox.clearRect(0, 0, off.width, off.height);
    ox.fillStyle = "rgba(0,0,0,.35)"; ox.beginPath(); ox.ellipse(cx, cy + 4, 20, 8, 0, 0, 7); ox.fill();
    const quad = (pts, col) => { ox.fillStyle = col; ox.beginPath(); ox.moveTo(pts[0][0], pts[0][1]); for (const p of pts.slice(1)) ox.lineTo(p[0], p[1]); ox.closePath(); ox.fill(); };
    for (const [, [a, y, b, col]] of items) {
      for (const [dx, dz] of FACES) {
        if (set.has(`${a + dx},${y},${b + dz}`)) continue;
        const nw = dx * sa + dz * ca; if (nw <= 0) continue;                 // faces turned toward the camera only
        const fx = dx === 1 ? a + 1 : a, fz = dz === 1 ? b + 1 : b;
        const pts = dx ? [P(fx, y, b), P(fx, y, b + 1), P(fx, y + 1, b + 1), P(fx, y + 1, b)] : [P(a, y, fz), P(a + 1, y, fz), P(a + 1, y + 1, fz), P(a, y + 1, fz)];
        const nu = dx * ca - dz * sa; quad(pts, shade(col, 0.62 + 0.22 * (nu > 0 ? nu : nu * 0.6) + 0.1 * nw));
      }
      if (!set.has(`${a},${y + 1},${b}`)) quad([P(a, y + 1, b), P(a + 1, y + 1, b), P(a + 1, y + 1, b + 1), P(a, y + 1, b + 1)], shade(col, 1.12));
    }
    vx.clearRect(0, 0, vc.width, vc.height); vx.imageSmoothingEnabled = false;
    vx.drawImage(off, 0, 0, off.width, off.height, 10, 0, 300, 243);
    vx.fillStyle = "rgba(234,212,170,.55)"; vx.font = "12px 'Fusion Pixel', monospace"; vx.fillText(`${MODELS[mi][0]} · ${vox.length} 个体素`, 14, 250);
  }, 30);

  // step sequencer
  const ROWS = 8, STEPS16 = 16, NOTES = [84, 81, 79, 76, 74, 72, 69, 67], COLS = [PAL.fly, PAL.gold, PAL.ember, PAL.rose, PAL.plum, PAL.sky, PAL.blue, PAL.mint];
  const seq = $("#seq"), grid = Array.from({ length: ROWS }, () => Array(STEPS16).fill(false));
  const PRESET = [[5, 0], [3, 2], [2, 4], [0, 6], [1, 7], [2, 8], [3, 10], [5, 12], [4, 14], [6, 15]];
  PRESET.forEach(([r, s]) => (grid[r][s] = true));
  const cells = [];
  for (let r = 0; r < ROWS; r++) for (let s = 0; s < STEPS16; s++) {
    const b = h("button", { style: { "--c": COLS[r] }, "aria-label": `第 ${r + 1} 行第 ${s + 1} 拍`, onclick: () => { grid[r][s] = !grid[r][s]; b.classList.toggle("on", grid[r][s]); if (grid[r][s]) Sound.tone(Sound.midi(NOTES[r]), 0.15, "square", 0.04); } });
    b.classList.toggle("on", grid[r][s]); seq.append(b); cells.push(b);
  }
  let playing = null, pos = 0;
  const playBtn = $("#seqPlay");
  const stop = () => { clearInterval(playing); playing = null; playBtn.textContent = "▶ 播放"; cells.forEach((c) => c.classList.remove("now", "col")); };
  playBtn.onclick = () => {
    if (playing) return stop();
    Sound.init(); pos = 0; playBtn.textContent = "■ 停止";
    playing = setInterval(() => {
      cells.forEach((c) => c.classList.remove("now", "col"));
      for (let r = 0; r < ROWS; r++) { const cell = cells[r * STEPS16 + pos]; cell.classList.add("col"); if (grid[r][pos]) { cell.classList.add("now"); Sound.tone(Sound.midi(NOTES[r]), 0.16, "square", 0.03); Sound.tone(Sound.midi(NOTES[r] - 12), 0.1, "triangle", 0.03); } }
      if (pos % 4 === 0) Sound.tone(110, 0.12, "sine", 0.12, 0, 0.4);
      if (pos % 8 === 4) Sound.noise(0.06, 0.06, 0, 5000);
      pos = (pos + 1) % STEPS16;
    }, 130);
  };
  $("#seqRand").onclick = () => { const sc = [0, 2, 3, 5, 7]; for (let r = 0; r < ROWS; r++) grid[r].fill(false); for (let s = 0; s < STEPS16; s++) if (Math.random() < 0.7) grid[sc[Math.random() * 5 | 0] + (Math.random() < 0.3 ? 1 : 0)][s] = true; cells.forEach((c, i) => c.classList.toggle("on", grid[i / STEPS16 | 0][i % STEPS16])); Sound.click(); };
  $("#seqClear").onclick = () => { grid.forEach((r) => r.fill(false)); cells.forEach((c) => c.classList.remove("on")); Sound.click(); };
  onceVisible(seq, () => {}, 0); // (kept for symmetry; the sequencer never autoplays: sound only on a click)
  new IntersectionObserver((es) => { if (!es[0].isIntersecting && playing) stop(); }).observe(seq);

  const sfx = $("#sfx");
  [["⚔", "挥砍", "slash"], ["⤴", "跳跃", "jump"], ["✦", "拾取", "pickup"], ["◎", "金币", "coin"], ["▣", "宝箱", "chest"], ["✕", "受伤", "hurt"], ["✺", "爆炸", "boom"], ["⚡", "激光", "laser"]]
    .forEach(([i, n, k]) => { const b = h("button", { onclick: () => { Sound.init(); Sound.sfx[k](); b.classList.add("hit"); setTimeout(() => b.classList.remove("hit"), 120); burstAt(b, k === "boom" ? 50 : 14, k === "boom" ? [PAL.ember, PAL.gold, PAL.rose] : [PAL.fly, PAL.gold], k === "boom" ? 9 : 4); } }, h("i", {}, i), n); sfx.append(b); });
})();

/* ================================================================ 04 docs: a live data table + level generator */
(function docs() {
  const E = [{ n: "软糖怪", hp: 18, atk: 4, spd: 2 }, { n: "骷髅兵", hp: 26, atk: 6, spd: 3 }, { n: "沙虫", hp: 40, atk: 9, spd: 2 }, { n: "蛮兵首领", hp: 120, atk: 14, spd: 4 }];
  const tb = $("#enemyTbl tbody");
  const rows = E.map((e) => { const tr = h("tr", {}, h("td", {}, e.n), ...["hp", "atk", "spd"].map((k) => { const td = h("td", { class: "num", "data-k": k }, e[k]); drag(td, e, k); return td; })); tb.append(tr); return tr; });
  function drag(td, e, k) {
    let sx = 0, sv = 0;
    td.addEventListener("pointerdown", (ev) => { sx = ev.clientX; sv = e[k]; td.setPointerCapture(ev.pointerId); });
    td.addEventListener("pointermove", (ev) => { if (!td.hasPointerCapture(ev.pointerId)) return; const step = k === "hp" ? 2 : 1, nv = clamp(Math.round(sv + (ev.clientX - sx) / 6) * 1, 1, k === "hp" ? 300 : k === "atk" ? 40 : 8); if (nv !== e[k]) { e[k] = nv; td.textContent = nv; Sound.tone(300 + nv * (k === "hp" ? 3 : 30), 0.03, "square", 0.015); sim(); } void step; });
  }
  function sim() { // Monte Carlo-ish: novice player, 100 HP, 12 damage a swing, dodges 40%
    let wins = 0; const N = 400;
    for (let i = 0; i < N; i++) {
      let hp = 100;
      for (const e of E) { const swings = Math.ceil(e.hp / (12 * rnd(0.8, 1.2))); const hits = swings * e.spd * 0.5; for (let k = 0; k < hits; k++) if (Math.random() > 0.4) hp -= e.atk * 0.55; hp += 8; }
      if (hp > 0) wins++;
    }
    const p = wins / N, b = $("#winBar");
    b.style.width = (p * 100).toFixed(0) + "%";
    b.style.background = p >= 0.6 && p <= 0.8 ? `linear-gradient(90deg, ${PAL.leaf}, ${PAL.mint})` : p < 0.6 ? `linear-gradient(90deg, ${PAL.rose}, ${PAL.ember})` : `linear-gradient(90deg, ${PAL.gold}, ${PAL.fly})`;
    $("#winTxt").textContent = Math.round(p * 100) + "%";
    $("#winTxt").title = p >= 0.6 && p <= 0.8 ? "在目标 60%–80% 之内" : p < 0.6 ? "太难了：模拟会建议降低攻击或生命" : "太简单了：可以加点难度";
  }
  onceVisible(tb, sim, 0.3);

  const c = $("#lvlCanvas"), x = c.getContext("2d"), W = 240, H = 96;
  let plats = [], t0 = 0, diff = 2;
  const diffIn = $("#lvlDiff"), checks = $$("#lvlChecks li");
  diffIn.oninput = () => { $("#lvlDiffTxt").textContent = diffIn.value; };
  async function gen() {
    diff = +diffIn.value; plats = genPlats(diff, 20, W, 80); t0 = 0; Sound.whoosh();
    checks.forEach((l) => l.classList.remove("ok"));
    for (const l of checks) { await sleep(REDUCED ? 0 : 260); l.classList.add("ok"); Sound.tone(Sound.midi(76 + checks.indexOf(l) * 2), 0.1, "triangle", 0.04); }
  }
  $("#lvlGen").onclick = gen;
  onceVisible(c, gen, 0.4);
  loop(c, (t) => {
    t0++;
    const g = x.createLinearGradient(0, 0, 0, H); g.addColorStop(0, "#1a2a4a"); g.addColorStop(1, "#3a4466"); x.fillStyle = g; x.fillRect(0, 0, W, H);
    x.fillStyle = "#262b44"; for (let i = 0; i < W; i++) x.fillRect(i, 50 + Math.sin(i * 0.04) * 8 + Math.sin(i * 0.11) * 3 | 0, 1, H);
    plats.forEach(([px, py, pw], i) => {
      const k = clamp((t0 - i * 4) / 10, 0, 1); if (!k) return; const yy = py + (1 - k) * 20;
      x.globalAlpha = k; x.fillStyle = "#3e2731"; x.fillRect(px, yy, pw, H - py); x.fillStyle = "#b55088"; x.fillRect(px, yy, pw, 2); x.globalAlpha = 1;
      if (i > 0 && i < plats.length - 1 && i % 3 === 0 && k === 1) { x.fillStyle = PAL.bone; x.fillRect(px + 3, py - 10, 1, 10); x.fillStyle = PAL.mint; x.fillRect(px + 4, py - 10, 4, 3); }
      if (i > 0 && i % 2 && k === 1) { x.fillStyle = `rgba(254,231,97,${0.5 + Math.sin(t / 6 + i) * 0.5})`; x.fillRect(px + pw / 2 | 0, py - 14, 2, 2); }
    });
    // arcs, drawn after the platforms land
    const shown = clamp(Math.floor((t0 - plats.length * 4 - 10) / 3), 0, plats.length - 1);
    for (let i = 0; i < shown; i++) { const a = plats[i], b = plats[i + 1], x1 = a[0] + a[2] - 3, y1 = a[1] - 3, x2 = b[0] + 3, y2 = b[1] - 3;
      for (let s = 0; s <= 1; s += 0.06) { const px = x1 + (x2 - x1) * s, py = y1 + (y2 - y1) * s - Math.sin(Math.PI * s) * (14 + diff * 2); x.fillStyle = s > 0.5 ? "rgba(44,232,245,.8)" : "rgba(254,231,97,.8)"; x.fillRect(px | 0, py | 0, 1, 1); } }
    if (plats.length) { const l = plats[plats.length - 1]; x.fillStyle = PAL.fly; x.fillRect(l[0] + 12, l[1] - 16, 1, 16); x.fillRect(l[0] + 13, l[1] - 16 + (t / 8 % 2 | 0), 6, 4); }
  }, 30);
})();

/* ================================================================ 05 QA: the playtest bot and eight seals */
(function qa() {
  const c = $("#botCanvas"), x = c.getContext("2d"), W = 256, H = 80, tag = $("#botTag");
  const scoreEl = $("#botScore"); let cleared = 0;
  let level = 1, plats = genPlats(2, 30, W * 3, 66), cam = 0, bx = 10, by = 50, vy = 0, onGround = true, gems = [], score = 0, trail = [];
  const reset = () => { plats = genPlats(1 + (level % 4), 30, W * 3, 66); cam = 0; bx = 10; by = 50; vy = 0; gems = plats.slice(1, -1).map(([px, py, pw]) => ({ x: px + pw / 2, y: py - 14, got: false })); tag.textContent = `试玩机器人 · 第 ${level} 关`; };
  reset();
  loop(c, (t) => {
    // bot: run right, jump at the edge of a platform
    const feet = bx + 6;
    const under = plats.find(([px, , pw]) => feet >= px && feet <= px + pw);
    const ahead = plats.find(([px, , pw]) => feet + 8 >= px && feet + 8 <= px + pw);
    if (onGround && (!ahead || (ahead && under && ahead[1] < under[1] - 2))) { vy = -3.4; onGround = false; }
    bx += 1.5; vy += 0.18; by += vy;
    const land = plats.find(([px, py, pw]) => feet >= px - 1 && feet <= px + pw + 1 && by + 16 >= py && by + 16 - vy <= py + 2);
    if (land && vy >= 0) { by = land[1] - 16; vy = 0; onGround = true; }
    if (by > H + 20) { by = 20; vy = 0; }
    cam = Math.max(0, bx - 70);
    for (const g of gems) if (!g.got && Math.abs(g.x - feet) < 6 && Math.abs(g.y - (by + 8)) < 10) { g.got = true; score++; }
    if (bx > plats[plats.length - 1][0] + 20) { level = level % 3 + 1; cleared++; reset(); }
    trail.push([bx + 6, by + 14]); if (trail.length > 30) trail.shift();
    // draw
    x.fillStyle = "#120e1d"; x.fillRect(0, 0, W, H);
    for (let i = 0; i < 40; i++) { x.fillStyle = `rgba(234,212,170,${0.2 + (i % 3) * 0.15})`; x.fillRect(((i * 61 - cam * 0.2) % W + W) % W | 0, (i * 23) % 40, 1, 1); }
    x.fillStyle = "#1f1830"; for (let i = 0; i < W; i++) x.fillRect(i, 44 + Math.sin((i + cam * 0.4) * 0.05) * 6 | 0, 1, H);
    for (const [px, py, pw] of plats) { const sx = px - cam; if (sx > W || sx + pw < 0) continue; x.fillStyle = "#3e2731"; x.fillRect(sx | 0, py, pw, H); x.fillStyle = PAL.plum; x.fillRect(sx | 0, py, pw, 2); }
    for (const g of gems) if (!g.got) { x.fillStyle = PAL.sky; x.fillRect(g.x - cam - 1 | 0, g.y - 1 + Math.sin(t / 6 + g.x) | 0, 3, 3); }
    x.fillStyle = "rgba(254,174,52,.35)"; trail.forEach(([tx, ty], i) => i % 3 || x.fillRect(tx - cam | 0, ty | 0, 1, 1));
    drawHero(x, bx - cam | 0, by | 0, 1, "side", false, onGround ? (t / 3 | 0) % 2 : 1, SKINS[4]);
    // goal
    const gl = plats[plats.length - 1]; const gx = gl[0] + 16 - cam; if (gx < W) { x.fillStyle = PAL.bone; x.fillRect(gx | 0, gl[1] - 18, 1, 18); x.fillStyle = PAL.mint; x.fillRect(gx + 1 | 0, gl[1] - 18, 7, 5); }
    if (t % 10 === 0) scoreEl.textContent = `萤火 ${score} · 通关 ${cleared} · 卡住 0`;
  }, 40);

  const GATES = [["资产", "尺寸·调色板"], ["数据引用", "表与资源对得上"], ["设计文档", "格式与状态"], ["剧情对白", "分支可达"], ["关卡", "可达·无卡死"], ["数值", "通关率在目标内"], ["引擎运行", "无脚本错误"], ["测试与试玩", "单测 + 机器人"]];
  const seals = $("#seals"), els = GATES.map(([n, s]) => { const e = h("div", { class: "seal", title: s }, h("div", {}, n, h("small", {}, s))); seals.append(e); return e; });
  let busy = false;
  async function stampAll() {
    if (busy) return; busy = true;
    els.forEach((e) => e.classList.remove("ok"));
    await sleep(300);
    for (const e of els) { e.classList.add("ok"); if (Sound.live()) Sound.stamp(); burstAt(e, 16, [PAL.fly, PAL.gold, PAL.mint], 4); await sleep(REDUCED ? 0 : 380); }
    if (Sound.live()) Sound.fanfare(); busy = false;
  }
  onceVisible(seals, stampAll, 0.6);
  seals.onclick = () => { Sound.init(); stampAll(); };
  seals.title = "点一下再验一遍";
})();

/* ================================================================ 07 snapshots timeline + workbench swatches */
(function undo() {
  const ROUNDS = [
    ["第 1 轮 · 开炉", "+ design/vision.md\n+ specs/char/hero.json\n+ assets/tiles/ground.png", 0],
    ["第 2 轮 · 主角会跳了", "+ code/player.gd  (二段跳)\n~ design/systems.md\n+ assets/sfx/jump.wav", 1],
    ["第 3 轮 · 点亮航标灯", "+ code/lantern.gd\n+ assets/props/lantern.png\n~ levels/level_1.json", 2],
    ["第 4 轮 · 下起暴雨", "+ assets/vfx/rain.png\n~ assets/music/theme.wav\n~ design/levels.md", 3],
    ["第 5 轮 · 灯塔与结局", "+ assets/props/lighthouse.png\n+ story/ending.dlg\n- levels/level_0.json", 4],
  ];
  const rg = $("#tlRange"), marks = $("#tlMarks"), cv = $("#tlCanvas"), x = cv.getContext("2d");
  const lis = ROUNDS.map(([n], i) => { const li = h("li", { onclick: () => { rg.value = i; upd(); } }, n.split(" · ")[0]); marks.append(li); return li; });
  let cur = 4;
  function upd() {
    cur = +rg.value; lis.forEach((l, i) => l.classList.toggle("on", i === cur));
    $("#tlTitle").textContent = ROUNDS[cur][0];
    $("#tlDiff").innerHTML = ROUNDS[cur][1].split("\n").map((l) => `<span class="${l[0] === "+" ? "add" : l[0] === "-" ? "del" : ""}">${l.replace(/</g, "&lt;")}</span>`).join("\n");
    cv.classList.toggle("past", cur < 4); Sound.tone(Sound.midi(64 + cur * 3), 0.06, "triangle", 0.03);
  }
  rg.oninput = upd; upd();
  $("#tlBack").onclick = (e) => {
    burstAt(cv, 50, [PAL.sky, PAL.blue, PAL.fly], 6); Sound.whoosh(); setTimeout(() => Sound.chord(60 + cur * 2), 150);
    const b = e.currentTarget; b.textContent = `已回到${ROUNDS[cur][0].split(" · ")[0]}（演示）`; setTimeout(() => (b.textContent = "回退到这一轮"), 1800);
  };
  const W = 96, H = 54;
  loop(cv, (t) => {
    const r = cur;
    const g = x.createLinearGradient(0, 0, 0, H); g.addColorStop(0, r >= 3 ? "#0b1020" : "#1a2a4a"); g.addColorStop(1, r >= 3 ? "#1b2540" : "#3a4466"); x.fillStyle = g; x.fillRect(0, 0, W, H);
    x.fillStyle = "#262b44"; for (let i = 0; i < W; i++) x.fillRect(i, 30 + Math.sin(i * 0.08) * 4 | 0, 1, H);
    x.fillStyle = "#3a4466"; x.fillRect(0, 44, W, 10); x.fillStyle = "#5a6988"; x.fillRect(0, 44, W, 1);
    if (r >= 4) { x.fillStyle = "#ead4aa"; x.fillRect(80, 18, 8, 26); x.fillStyle = "#e43b44"; for (let k = 0; k < 26; k += 6) x.fillRect(80, 18 + k, 8, 3); x.fillStyle = "#3a4466"; x.fillRect(78, 14, 12, 4);
      x.fillStyle = (t / 10 | 0) % 2 ? PAL.fly : PAL.gold; x.fillRect(82, 10, 4, 4); x.fillStyle = "rgba(254,231,97,.18)"; x.beginPath(); x.moveTo(84, 12); x.lineTo(0, (t * 0.5) % 40); x.lineTo(0, (t * 0.5) % 40 + 10); x.fill(); }
    if (r >= 2) for (const lx of [24, 52]) { x.fillStyle = "#3a4466"; x.fillRect(lx, 36, 1, 8); x.fillStyle = PAL.fly; x.fillRect(lx - 1, 33, 3, 3); }
    const jump = r >= 1 ? Math.abs(Math.sin(t / 10)) * 8 : 0;
    drawHero(x, 36, 28 - jump | 0, 1, "side", false, r >= 1 ? (t / 4 | 0) % 2 : 0);
    if (r >= 3) { x.fillStyle = "rgba(139,155,180,.55)"; for (let i = 0; i < 30; i++) x.fillRect((i * 37 + t * 2) % W, (i * 23 + t * 4) % H, 1, 2); }
  }, 24);

  const sw = $("#swatches");
  SKINS.forEach((s, i) => sw.append(h("button", { title: s.name, style: { background: `linear-gradient(135deg, ${s.C} 50%, ${s.H} 50%)`, "--c": s.C }, onclick: (e) => { skin = i; syncSwatches(); Sound.sfx.pickup(); burstAt(e.currentTarget, 16, [s.C, s.B]); } })));
  syncSwatches();
})();
function syncSwatches() { $$("#swatches button").forEach((b, i) => b.classList.toggle("on", i === skin)); }

/* ================================================================ 08 engines */
(function engines() {
  const tg = $(".eng-toggle"), btns = $$("button", tg), term = $("#term"), dl = $("#engDl"), title = $("#termTitle");
  const E = {
    cc: { title: "工匠 · Claude Code", lines: [
      ["f", "$ claude -p --allowedTools mcp__gameforge__*"], ["k", "› 读设计文稿 design/systems.md"], ["c", "  调用 char_render  hero.json → 8 方向 × 4 动作"],
      ["c", "  调用 platformer_levels  难度曲线 1→3"], ["c", "  写入 code/lantern.gd"], ["c", "  调用 qa_report"], ["g", "✓ 验收 8/8  · 快照已保存"]],
      dl: [["登录", "本机 claude 登录，不用 API Key"], ["模型", "跟随你的 Claude 订阅"], ["擅长", "一次想清楚，改动更少"], ["实测", "<b>3 题过 2</b> · 约 12.8 分钟"]] },
    oc: { title: "工匠 · OpenCode", lines: [
      ["f", "$ opencode run --model opencode/free"], ["k", "› 读设计文稿 design/systems.md"], ["c", "  tool gameforge.char_render  ok"],
      ["c", "  tool gameforge.platformer_levels  ok"], ["c", "  edit code/lantern.gd"], ["c", "  tool gameforge.qa_report"], ["g", "✓ 验收 8/8  · 快照已保存"]],
      dl: [["登录", "开源 OpenCode，本机运行"], ["模型", "免费模型，或填你自己的 Key"], ["擅长", "零花费，慢一点也能做完"], ["实测", "<b>3 题过 3</b> · $0 · 约 21.2 分钟"]] },
  };
  let run = 0;
  async function show(k) {
    const id = ++run, e = E[k]; title.textContent = e.title;
    dl.innerHTML = e.dl.map(([a, b]) => `<dt>${a}</dt><dd>${b}</dd>`).join("");
    term.innerHTML = "";
    for (const [cls, s] of e.lines) {
      const sp = h("span", { class: cls }); term.append(sp, "\n");
      for (let i = 1; i <= s.length; i++) { if (id !== run) return; sp.textContent = s.slice(0, i); if (!REDUCED) await sleep(cls === "f" ? 22 : 12); }
      if (!REDUCED) await sleep(260);
    }
  }
  btns.forEach((b, i) => b.onclick = () => { tg.dataset.on = i; btns.forEach((o) => o.classList.toggle("on", o === b)); Sound.click(); show(b.dataset.e); });
  onceVisible(term, () => show("cc"), 0.4);
})();

/* ================================================================ 09 shelf: real games made on this Mac */
(async function shelf() {
  try {
    const r = await fetch("/api/projects", { cache: "no-store" }); if (!r.ok) return;
    const ps = await r.json(), seen = new Set();
    const pick = ps.filter((p) => p.cover && !/assets_board/.test(p.cover) && !/check|bench|test/.test(p.id) && !seen.has(p.title) && seen.add(p.title)).slice(0, 8);
    if (pick.length < 2) return;
    const box = $("#shelf");
    const GN = { topdown: "俯视角动作", platformer: "横版平台", towerdef: "塔防", cards: "卡牌构筑", custom: "自由创作" };
    for (const p of pick) {
      const img = h("img", { src: p.cover, alt: p.title, loading: "lazy" });
      const a = h("a", { class: "cart", href: "/studio#/p/" + p.id }, img, h("div", {}, h("b", {}, p.title), h("span", {}, `${GN[p.genre] || p.genre} · ${p.platform === "web" ? "网页" : "Godot"}`)));
      img.onerror = () => a.remove();
      tilt(a, 10); box.append(a);
    }
    const sec = $("#shelfSec"); sec.hidden = false; $$(".reveal", sec).forEach((el) => revealIO.observe(el));
  } catch (e) { /* the page works without the server's data */ }
})();

/* ================================================================ final: the furnace, hotter when you near the button */
(function furnace() {
  const c = $("#furnace"), x = c.getContext("2d"), W = 64, H = 48, btn = $(".final .enter");
  let heat = 0, want = 0;
  btn.addEventListener("pointerenter", () => { want = 1; Embers.heat(0.6); });
  btn.addEventListener("pointerleave", () => (want = 0));
  loop(c, (t) => {
    heat += (want - heat) * 0.08;
    x.clearRect(0, 0, W, H);
    x.fillStyle = "#3e2731"; x.fillRect(12, 18, 40, 30); x.fillStyle = "#5a3a45"; x.fillRect(10, 16, 44, 3);
    x.fillStyle = "#3e2731"; x.fillRect(26, 2, 12, 15); x.fillStyle = "#5a3a45"; x.fillRect(25, 0, 14, 3);
    for (let j = 0; j < 4; j++) for (let i = 0; i < 5; i++) { x.fillStyle = "#2c1d26"; x.fillRect(12 + i * 8 + (j % 2) * 4, 22 + j * 7, 1, 6); x.fillRect(12, 21 + j * 7, 40, 1); }
    x.fillStyle = "#120a10"; x.beginPath(); x.moveTo(20, 48); x.lineTo(20, 34); x.quadraticCurveTo(32, 24, 44, 34); x.lineTo(44, 48); x.fill();
    flame(x, 32, 47, 9 + heat * 3, 14 + heat * 8 + Math.sin(t / 6) * 1.5, t);
    if (Math.random() < 0.3 + heat * 0.5) { x.fillStyle = Math.random() < 0.5 ? PAL.fly : PAL.gold; x.fillRect(29 + rnd(0, 6) | 0, rnd(0, 6) | 0, 1, 1); }
  }, 20);
})();
