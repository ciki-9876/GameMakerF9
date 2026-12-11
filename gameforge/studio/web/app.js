/* 游戏工坊 Studio — single-page app, no build step, no dependencies.
   Home (the forge mouth + shelf) → project (lantern pipeline · stage tabs · the craftsman chat).
   Every server event becomes something you can see or hear: cards pop, lanterns light, seals stamp, notes play. */
"use strict";

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
function h(tag, attrs = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === "class") e.className = v;
    else if (k === "style" && typeof v === "object") Object.assign(e.style, v);
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k === "html") e.innerHTML = v;
    else e.setAttribute(k, v === true ? "" : v);
  }
  for (const k of kids.flat()) if (k != null && k !== false) e.append(k.nodeType ? k : document.createTextNode(String(k)));
  return e;
}
const api = {
  get: (u) => fetch(u, { cache: "no-store" }).then((r) => (r.ok ? r.json() : Promise.reject(r.status))),
  post: (u, b) => fetch(u, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(b) }).then((r) => r.json()),
};
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const PAL = { ember: "#f77622", gold: "#feae34", fly: "#fee761", mint: "#63c74d", sky: "#2ce8f5", rose: "#e43b44", plum: "#b55088", bone: "#ead4aa", blue: "#0099db" };

/* ================================================================ sound: the build plays a melody */
const Sound = {
  on: localStorage.getItem("studio.sound") !== "off", ctx: null, step: 0,
  scale: [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24],
  init() { if (!this.ctx) { try { this.ctx = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { this.on = false; } } if (this.ctx?.state === "suspended") this.ctx.resume(); },
  tone(freq, dur = 0.18, type = "square", vol = 0.05, when = 0, slide = 0) {
    if (!this.on) return; this.init(); if (!this.ctx) return;
    const t = this.ctx.currentTime + when, o = this.ctx.createOscillator(), g = this.ctx.createGain();
    o.type = type; o.frequency.setValueAtTime(freq, t); if (slide) o.frequency.exponentialRampToValueAtTime(freq * slide, t + dur);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + 0.008); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g).connect(this.ctx.destination); o.start(t); o.stop(t + dur + 0.02);
  },
  midi: (n) => 440 * Math.pow(2, (n - 69) / 12),
  note() { const n = 72 + this.scale[this.step++ % this.scale.length]; this.tone(this.midi(n), 0.22, "triangle", 0.07); this.tone(this.midi(n + 12), 0.08, "square", 0.015, 0.01); },
  chord(root = 60) { [0, 4, 7, 12].forEach((d, i) => this.tone(this.midi(root + d), 0.6, "triangle", 0.045, i * 0.06)); },
  fanfare() { [60, 64, 67, 72, 76, 79, 84].forEach((n, i) => this.tone(this.midi(n), i === 6 ? 0.9 : 0.16, "square", 0.04, i * 0.09)); },
  stamp() { this.tone(110, 0.16, "sine", 0.16, 0, 0.5); this.tone(1400, 0.04, "square", 0.02); },
  fail() { this.tone(220, 0.25, "sawtooth", 0.04, 0, 0.6); },
  click() { this.tone(1200, 0.03, "square", 0.02); },
  chime() { this.tone(this.midi(88 + [0, 3, 5, 7][Math.random() * 4 | 0]), 0.12, "triangle", 0.03); },
  jump() { this.tone(300, 0.09, "square", 0.018, 0, 2.2); },
  whoosh() { if (!this.on) return; this.init(); if (!this.ctx) return; const t = this.ctx.currentTime, b = this.ctx.createBuffer(1, this.ctx.sampleRate * 0.8, this.ctx.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / d.length); const s = this.ctx.createBufferSource(), f = this.ctx.createBiquadFilter(), g = this.ctx.createGain(); s.buffer = b; f.type = "bandpass"; f.frequency.setValueAtTime(300, t); f.frequency.exponentialRampToValueAtTime(2400, t + 0.6); g.gain.value = 0.25; s.connect(f).connect(g).connect(this.ctx.destination); s.start(t); },
};
let playingAudio = null;
function playUrl(url, card) {
  if (playingAudio) { playingAudio.a.pause(); playingAudio.card?.classList.remove("playing"); if (playingAudio.url === url) { playingAudio = null; return; } }
  const a = new Audio(url); a.volume = 0.7; a.play().catch(() => {});
  card?.classList.add("playing"); playingAudio = { a, card, url };
  a.onended = () => { card?.classList.remove("playing"); playingAudio = null; };
}

/* ================================================================ background embers + burst particles */
const Embers = (() => {
  const c = $("#embers"), x = c.getContext("2d"), fx = $("#fx"), fxx = fx.getContext("2d");
  let W, H, ps = [], bursts = [], heat = 0;
  const size = () => { W = c.width = fx.width = innerWidth; H = c.height = fx.height = innerHeight; };
  addEventListener("resize", size); size();
  const spawn = () => ({ x: Math.random() * W, y: H + 10, vx: (Math.random() - 0.5) * 0.3, vy: -(0.3 + Math.random() * 0.9), life: 0, max: 300 + Math.random() * 500, s: Math.random() < 0.15 ? 3 : 2, hue: Math.random() });
  for (let i = 0; i < 40; i++) { const p = spawn(); p.y = Math.random() * H; ps.push(p); }
  function frame(t) {
    x.clearRect(0, 0, W, H);
    const want = 46 + heat * 60; while (ps.length < want) ps.push(spawn());
    heat *= 0.995;
    ps = ps.filter((p) => { p.life++; p.x += p.vx + Math.sin((p.life + p.hue * 100) / 40) * 0.25; p.y += p.vy * (1 + heat); const a = Math.sin(Math.PI * p.life / p.max) * 0.8; x.fillStyle = p.hue < 0.5 ? `rgba(247,118,34,${a})` : p.hue < 0.85 ? `rgba(254,174,52,${a})` : `rgba(254,231,97,${a})`; x.fillRect(p.x | 0, p.y | 0, p.s, p.s); return p.life < p.max && p.y > -10; });
    fxx.clearRect(0, 0, W, H);
    bursts = bursts.filter((p) => { p.life++; p.vy += p.g; p.x += p.vx; p.y += p.vy; p.vx *= 0.985; const a = 1 - p.life / p.max; fxx.fillStyle = p.c; fxx.globalAlpha = Math.max(0, a); fxx.fillRect(p.x | 0, p.y | 0, p.s, p.s); return p.life < p.max; });
    fxx.globalAlpha = 1;
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
  return {
    burst(cx, cy, n = 40, colors = [PAL.fly, PAL.gold, PAL.ember], power = 6) {
      for (let i = 0; i < n; i++) { const a = Math.random() * Math.PI * 2, v = Math.random() * power; bursts.push({ x: cx, y: cy, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 2, g: 0.15, life: 0, max: 40 + Math.random() * 40, s: Math.random() < 0.3 ? 4 : 3, c: colors[i % colors.length] }); }
    },
    heat(v = 0.5) { heat = Math.min(1.5, heat + v); },
  };
})();
const mb = (n) => (n ? (n / 1048576).toFixed(0) + " MB" : "");
const pct = (b) => (b && b.total ? Math.round(100 * b.done / b.total) + "%" : "");
function copyRow(cmd) {
  const b = h("button", { class: "btn", onclick: async () => { try { await navigator.clipboard.writeText(cmd); b.textContent = "已复制 ✓"; Sound.chime(); } catch (e) { b.textContent = "请手动选中复制"; } setTimeout(() => (b.textContent = "复制"), 1600); } }, "复制");
  return h("div", { class: "row copy" }, h("code", { class: "cmd" }, cmd), b);
}
function burstAt(el, n, colors) { const r = el.getBoundingClientRect(); Embers.burst(r.left + r.width / 2, r.top + r.height / 2, n, colors); }

/* pixel flame logo, drawn on a 15×15 canvas */
(function logoFlame() {
  const c = $("#logoFlame"), x = c.getContext("2d");
  const cols = ["#3e2731", "#9e2835", "#e43b44", "#f77622", "#feae34", "#fee761", "#ffffff"];
  let t = 0;
  (function f() {
    t++; x.clearRect(0, 0, 15, 15);
    for (let yy = 0; yy < 15; yy++) for (let xx = 0; xx < 15; xx++) {
      const dx = (xx - 7) / 7, dy = (14 - yy) / 14;
      const w = 1 - dy * 0.9 + Math.sin(t / 6 + yy * 0.7) * 0.08;
      let v = (1 - Math.abs(dx) / Math.max(0.05, w)) * (1.15 - dy) + Math.sin(t / 4 + xx * 1.3 + yy) * 0.07;
      if (yy > 12) v = Math.abs(dx) < 0.75 ? 0.3 : -1;
      if (v <= 0.05) continue;
      x.fillStyle = cols[Math.min(6, Math.floor(v * 7))]; x.fillRect(xx, yy, 1, 1);
    }
    setTimeout(() => requestAnimationFrame(f), 70);
  })();
})();

/* ================================================================ sprite animator (one RAF for every sprite on screen) */
const Img = {}; // url → HTMLImageElement promise
function loadImg(url) { if (!Img[url]) Img[url] = new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = url; }); return Img[url]; }
const Sprites = new Set();
function pickAnim(sp, prefer) {
  const names = sp.anims.map((a) => a.name);
  for (const n of prefer || ["idle_e", "idle_se", "idle_s", "idle", "walk_s", "run_e", "on", "default"]) if (names.includes(n)) return n;
  return names[0];
}
function spriteCanvas(sp, size = 112, prefer) {
  const c = h("canvas", { class: "px", width: size, height: size });
  const s = { c, x: c.getContext("2d"), sp, anim: pickAnim(sp, prefer), t0: performance.now(), img: null, size };
  loadImg(sp.png).then((i) => { s.img = i; }).catch(() => {});
  Sprites.add(s); c._s = s;
  return c;
}
(function animate(now) {
  for (const s of Sprites) {
    if (!s.c.isConnected) { if (s.img) Sprites.delete(s); continue; }
    if (!s.img) continue;
    const a = s.sp.anims.find((a) => a.name === s.anim) || s.sp.anims[0]; if (!a) continue;
    const [cw, ch] = s.sp.cell, el = (now - s.t0) / 1000;
    let f = Math.floor(el * (a.fps || 8));
    f = a.loop === false ? (f % (a.count + Math.round((a.fps || 8) * 0.8))) : f % a.count; // one-shots replay after a short rest
    f = Math.min(f, a.count - 1);
    const sc = Math.max(1, Math.floor(Math.min(s.size * 0.8 / cw, s.size * 0.8 / ch)));
    const x = s.x; x.imageSmoothingEnabled = false; x.clearRect(0, 0, s.size, s.size);
    const dx = (s.size - cw * sc) / 2 | 0, dy = (s.size - ch * sc) / 2 | 0;
    x.fillStyle = "rgba(0,0,0,.35)"; x.beginPath(); x.ellipse(s.size / 2, dy + ch * sc * 0.93, cw * sc * 0.3, 3, 0, 0, 7); x.fill();
    x.drawImage(s.img, f * cw, (a.row || 0) * ch, cw, ch, dx, dy, cw * sc, ch * sc);
  }
  requestAnimationFrame(animate);
})(performance.now());

/* ================================================================ workshop state: level, XP, badges */
const ICONS = { spark: "🔥", hero: "🗡️", note: "🎵", flag: "🚩", seal: "🏵️", worlds: "🌗", chat: "💬", shelf: "📚" };
const W = { state: null, level: 1, jobs: {}, mine: new Set(), feed: {}, busy: null };
async function loadState() {
  const s = await api.get("/api/state"); W.state = s; W.level = s.level; renderLevel(s); setBusy(s.busy, s.queued, s.busy_since); if (s.step) W.step = s.step; return s;
}
function renderLevel(s) {
  $("#lvlNum").textContent = s.level; $("#xpBar").style.width = (100 * s.into / s.need).toFixed(1) + "%"; $("#xpText").textContent = `Lv.${s.level} · ${s.into} / ${s.need} XP`;
}
/* 正在跑: the header bar says what is running, for how long, the last step and how many wait behind it */
function setBusy(job, queued, since) {
  if (job !== W.busy) { W.busySince = since ? since * 1000 : Date.now(); W.step = null; }
  else if (since) W.busySince = since * 1000;
  W.busy = job; W.queued = queued || 0; $("#busy").classList.toggle("on", !!job);
  clearInterval(W.busyTick); if (job) W.busyTick = setInterval(drawBusy, 1000);
  drawBusy();
}
function drawBusy() {
  const job = W.busy;
  if (!job) { $("#busyText").textContent = ""; return clearInterval(W.busyTick); }
  const s = Math.max(0, Math.round((Date.now() - W.busySince) / 1000)), t = s < 60 ? `${s} 秒` : `${Math.floor(s / 60)} 分 ${s % 60} 秒`;
  $("#busyText").textContent = [(job.startsWith("agent") ? "工匠在干活" : job.startsWith("forge") ? "炉火正旺" : "重新锻造中") + " · " + t,
    W.step ? "最近：" + W.step : "", W.queued ? `排队 ${W.queued}` : ""].filter(Boolean).join(" · ");
}
$("#lvl").onclick = () => {
  const old = $(".drawer"); if (old) return old.remove();
  const s = W.state, got = new Set((s.badges || []).map((b) => b.key));
  const d = h("div", { class: "drawer" }, h("h4", {}, `工坊 Lv.${s.level} · 徽章 ${got.size}/${s.all_badges.length}`),
    h("div", { class: "badges" }, s.all_badges.map((b) => h("div", { class: "badge" + (got.has(b.key) ? " got" : ""), title: b.desc }, h("i", {}, ICONS[b.icon] || "★"), b.title))));
  document.body.append(d);
  setTimeout(() => document.addEventListener("click", function off(e) { if (!d.contains(e.target)) { d.remove(); document.removeEventListener("click", off); } }), 0);
};
const sb = $("#soundBtn");
const syncSound = () => { sb.textContent = Sound.on ? "♪" : "×"; sb.style.color = Sound.on ? PAL.gold : ""; };
sb.onclick = () => { Sound.on = !Sound.on; localStorage.setItem("studio.sound", Sound.on ? "on" : "off"); syncSound(); if (Sound.on) Sound.chord(67); };
syncSound();
$("#logo").onclick = () => (location.hash = "#/");

function floater(text, el, color) {
  const r = el ? el.getBoundingClientRect() : $("#lvl").getBoundingClientRect();
  const f = h("div", { class: "floater", style: { left: r.left + r.width / 2 - 20 + (Math.random() * 30 - 15) + "px", top: r.top + "px", color } }, text);
  document.body.append(f); setTimeout(() => f.remove(), 1300);
}
function toast(icon, title, desc) {
  const t = h("div", { class: "toast" }, h("div", { class: "medal" }, icon), h("div", {}, h("b", {}, title), h("span", {}, desc)));
  $("#toasts").append(t); setTimeout(() => { t.classList.add("out"); setTimeout(() => t.remove(), 450); }, 4200);
}
function levelUp(n) {
  Sound.fanfare(); Embers.burst(innerWidth / 2, innerHeight / 2, 160, [PAL.fly, PAL.gold, PAL.ember, PAL.mint, PAL.sky], 11);
  const o = h("div", { class: "levelup", onclick: () => o.remove() }, h("div", {}, h("span", {}, "工坊升级"), h("b", {}, `Lv.${n}`), h("span", {}, "炉火更旺了")));
  document.body.append(o); setTimeout(() => o.remove(), 2600);
}

/* ================================================================ event stream */
const STAGE_NAMES = { concept: "构思", art: "美术", audio: "声音", levels: "关卡", design: "文稿", engine: "工程", qa: "验收" };
function connect(since) {
  const es = new EventSource("/api/events?since=" + since);
  let last = since;
  es.onmessage = (m) => { const ev = JSON.parse(m.data); last = ev.seq; try { onEvent(ev); } catch (e) { console.error(e, ev); } };
  es.onerror = () => {
    es.close();
    setTimeout(async () => {
      // the server may have restarted: its event numbers start again from 0 and nothing is running
      try { const st = await loadState(); if (st.last_seq < last) { last = 0; W.bootSeq = 0; } } catch (e) { /* still down */ }
      connect(last);
    }, 1500);
  };
}
function jobProject(ev) { return ev.project || W.jobs[ev.job]; }
function onEvent(ev) {
  const old = ev.seq <= (W.bootSeq || 0);
  if (ev.project && !W.jobs[ev.job]) W.jobs[ev.job] = ev.project;
  if (ev.type === "job_start" && ev.req?.project) W.jobs[ev.job] = ev.req.project;
  const p = jobProject(ev);
  switch (ev.type) {
    case "queued": if (old) break; setBusy(W.busy || ev.job, ev.position); break;
    case "job_start": setBusy(ev.job, 0, ev.t); Embers.heat(0.6); break;
    case "agent_tool": if (!old) { W.step = ev.name + (ev.file ? " " + ev.file.split("/").pop() : ""); drawBusy(); } break;
    case "status": if (W.mine.has(ev.job) && ev.project) { W.pendingForge = ev.project; } break;
    case "plan": (W.planned ||= {})[ev.job] = ev.project; if (W.mine.has(ev.job) && route().view !== "p") { location.hash = "#/p/" + ev.project; } break;
    case "xp": {
      if (old) break;
      W.state && Object.assign(W.state, { level: ev.level, into: ev.into, need: ev.need }); renderLevel(ev);
      if (ev.amount >= 20) floater(`+${ev.amount} XP`, null, ev.amount >= 100 ? PAL.mint : PAL.fly);
      if (ev.level > W.level) { W.level = ev.level; setTimeout(() => levelUp(ev.level), 400); }
      break;
    }
    case "settings": if (!old) Engine.set(ev); break;
    case "badge": if (old) break; Sound.chord(72); toast(ICONS[ev.icon] || "★", "徽章 · " + ev.title, ev.desc); W.state?.badges.push({ key: ev.key, title: ev.title, desc: ev.desc, icon: ev.icon }); break;
    case "job_done": case "job_error":
      setBusy(null, 0);
      if (ev.type === "job_done" && !old && W.seed?.[ev.job] && ev.project) { const m = W.seed[ev.job]; delete W.seed[ev.job]; api.post("/api/agent", { project: ev.project, message: m }).then((r) => { W.jobs[r.job] = ev.project; W.mine.add(r.job); }); }
      if (ev.type === "job_error" && !old) toast("⚠️", "炉子卡住了", ev.text.slice(0, 120));
      break;
  }
  if (p) { (W.feed[p] ||= []).push(ev); if (P && P.id === p) P.onEvent(ev, old); }
  if (!old && route().view === "home" && ev.type === "job_done") Home.refreshShelf();
}

/* ================================================================ router */
function route() {
  if (/^#\/probe/.test(location.hash)) return { view: "probe" };
  const l = location.hash.match(/^#\/library(?:\/(\w+))?/);
  if (l) return { view: "library", tab: l[1] };
  const m = location.hash.match(/^#\/p\/([\w]+)(?:\/(\w+))?(?:\/(\w+))?/);
  return m ? { view: "p", id: m[1], tab: m[2], sub: m[3] } : { view: "home" };
}
let P = null;
async function render() {
  const r = route(), app = $("#app");
  $$(".modal, .convmenu").forEach((m) => m.remove());     // a sheet or menu belongs to the page it was opened on
  if (r.view === "p") { if (P && P.id === r.id) { if (r.tab) P.tab(r.tab, false, r.sub); return; } P = new ProjectView(r.id, r.tab, r.sub); app.replaceChildren(P.el); await P.load(); }
  else if (r.view === "probe") { P = null; app.replaceChildren(Probe.el()); }
  else if (r.view === "library") { P = null; if (r.tab) { Library.tab = r.tab; Library.cat = ""; } app.replaceChildren(Library.el()); }
  else { P = null; app.replaceChildren(Home.el()); Home.refreshShelf(); }
  scrollTo({ top: 0 });
}
addEventListener("hashchange", render);
/* Code updates need nothing from the user: the panel process restarts itself once the new code passes a start check
   and nothing is running (server.py watch_code), and this page reloads itself when the process or its own files change.
   The bar below only says what is happening; it asks for a manual step only from a panel started before this feature. */
const Up = {
  base: null, state: "", fails: 0,
  async check() {
    let o = null;
    try { const r = await fetch("/api/health", { cache: "no-store" }); o = r.ok ? await r.json() : { legacy404: true }; }
    catch { Up.fails++; if (Up.base && Up.fails > 1) Up.show("down"); return; }
    Up.fails = 0;
    if (o.legacy404) return;
    if (!Up.base) Up.base = o;
    if (o.started !== Up.base.started || (o.web && Up.base.web && o.web > Up.base.web + 0.5)) return Up.reload();
    if (o.autoreload === undefined) return Up.show(o.stale ? "legacy" : "");
    if (o.broken) return Up.show("broken", o.broken);
    if (o.restart_pending) return Up.show(o.busy ? "waiting" : "restarting");
    Up.show("");
  },
  reload() {
    const a = document.activeElement, typing = a && /^(INPUT|TEXTAREA)$/.test(a.tagName) && a.value.trim();
    if (typing || $(".modal")) return Up.show("ready");
    location.reload();
  },
  show(kind, detail) {
    if (kind === Up.state && kind !== "broken") return;
    Up.state = kind;
    $("#upbar")?.remove();
    if (!kind) return;
    const T = {
      waiting: ["🔄", "工坊有更新", "等手上的任务做完，面板会自动重启并刷新这个页面，不用你操作。"],
      restarting: ["🔄", "正在换上新版本", "几秒后自动刷新。"],
      down: ["⏳", "面板后台暂时连不上", "如果是刚更新，几秒后会自动恢复；一直这样的话，请确认运行面板的窗口还开着。"],
      ready: ["✨", "新版本已就绪", "你正在输入，所以没有自动刷新。"],
      broken: ["⚠️", "新代码没能启动，先继续用旧版本", (detail || "").split("\n").filter(Boolean).slice(-2).join(" ")],
      legacy: ["⚠️", "最后一次需要手动重启", "这个面板后台是在“自动更新”功能之前启动的：关掉运行面板的终端窗口，再运行 gameforge/studio/start.sh。之后有更新会自动重启，不用再手动。"],
    }[kind];
    const bar = h("div", { id: "upbar", class: "upbar " + kind }, h("span", { class: "i" }, T[0]), h("b", {}, T[1]), h("span", {}, T[2]),
      kind === "ready" ? h("button", { class: "btn small", onclick: () => location.reload() }, "刷新") : null,
      kind === "broken" ? h("button", { class: "btn small ghost", title: "修好代码后再试一次", onclick: async () => { const r = await api.post("/api/restart", {}); if (r.error) toast("⚠️", "还不能重启", r.error); } }, "重试") : null,
      ["ready", "broken", "legacy"].includes(kind) ? h("button", { class: "iconbtn", title: "先不管", onclick: () => bar.remove() }, "✕") : null);
    document.body.append(bar);
  },
};
Up.check(); setInterval(Up.check, 4000);

/* ================================================================ home: the forge mouth */
const GENRES = [
  { id: "topdown", name: "俯视角动作", sub: "房间 · 近战 · 掉落", draw: drawTopdown },
  { id: "platformer", name: "横版平台", sub: "精准跳跃 · 收集 · 检查点", draw: drawPlatformer },
  { id: "towerdef", name: "塔防", sub: "造塔 · 升级 · 波次", draw: drawTD },
  { id: "cards", name: "卡牌构筑", sub: "能量 · 意图 · 每战选牌", draw: drawCards },
  { id: "anime", name: "二次元画风", sub: "需接入云端模型", locked: true, draw: drawAnime },
];
const IDEAS = [
  { title: "雨夜灯塔", en: "Rain Lighthouse", genre: "platformer", brief: "暴雨夜，守塔的小机器人沿着悬崖一路点亮熄灭的航标灯，把迷航的渔船引回港口。" },
  { title: "糖果地牢", en: "Candy Crypt", genre: "topdown", brief: "被诅咒的甜品店地下室，挥着擀面杖的学徒要打退软糖怪，找回师父的配方书。" },
  { title: "纸鸢归途", en: "Kite Home", genre: "platformer", brief: "断了线的纸鸢少女乘着风穿过屋檐与竹林，在日落前回到放风筝的孩子身边。" },
  { title: "苔藓骑士", en: "Moss Knight", genre: "topdown", brief: "沉睡百年的苔藓骑士醒来，发现城堡被蘑菇占领，只好一间一间地打回去。" },
  { title: "星砂邮差", en: "Stardust Post", genre: "platformer", brief: "在漂浮的群岛之间送信的小邮差，靠二段跳和风铃找到每一位收件人。" },
  { title: "沙丘守望", en: "Dune Watch", genre: "towerdef", brief: "沙漠绿洲的最后一口井，商队的守卫要沿着峡谷造塔，挡住一波波沙虫和骷髅。" },
  { title: "烛火牌局", en: "Candle Duel", genre: "cards", brief: "地下洞穴里的烛火剑士，用一副小小的牌组连打五场，最后击败蛮兵首领。" },
];
const FREE_IDEAS = [
  { title: "回声", en: "Echo", brief: "一只看不见的小蝙蝠在漆黑的洞穴里飞。按键发出声波，声波碰到的墙壁会亮起来再慢慢暗下去；声波也会惊醒沉睡的东西。找到出口。" },
  { title: "停时潜行", en: "Still Time", brief: "只有你移动时时间才会流动。守卫、激光和落石都在等你迈出下一步，每一步都是一道解谜题。" },
  { title: "影子桥", en: "Shadow Bridge", brief: "把灯笼放在不同位置，物体投下的影子会变成可以行走的平台。用光造路。" },
  { title: "镜像双生", en: "Mirror Twins", brief: "两个角色共用一套按键，一个在镜子的这边，一个在那边，方向相反。让两人同时踩上各自的出口。" },
];
/* where the game runs: Godot project, or a web build you play right in the panel */
const PLATFORMS = [["web", "网页", "浏览器里直接玩"], ["godot", "Godot", "Godot 4.7 工程"]];
function platformPick(getGenre) {
  const el = h("div", { class: "plat" }, h("span", {}, "运行平台"));
  const sync = () => {
    const g = getGenre(), webOk = g !== "topdown", godotOk = !["towerdef", "cards"].includes(g);
    let cur = localStorage.getItem("studio.platform") || "web";
    if (!webOk && cur === "web") cur = "godot";
    if (!godotOk) cur = "web";
    $$("button", el).forEach((b) => {
      b.classList.toggle("on", b.dataset.p === cur);
      b.disabled = b.dataset.p === "web" ? !webOk : !godotOk;
      b.title = !b.disabled ? "" : b.dataset.p === "web" ? "俯视角题材暂时只有 Godot 版" : "这个题材只有网页版";
    });
    el.value = cur;
  };
  for (const [id, nm, ds] of PLATFORMS) el.append(h("button", { "data-p": id, onclick: () => { localStorage.setItem("studio.platform", id); sync(); Sound.click(); } }, h("b", {}, nm), h("small", {}, ds)));
  el.sync = sync; sync();
  return el;
}
/* free creation: the art style every later asset plan follows (forge/art_style.py); "不选" keeps today's behaviour */
function stylePick(getPlatform) {
  const el = h("div", { class: "stylepick" }, h("span", {}, "美术风格"));
  const row = h("div", { class: "styles" });
  const info = h("p", { class: "styleinfo" });
  const prev = h("div", { class: "stylesample" });       // the style's pure-art sample (forge/style_samples.py)
  el.append(row, info, prev);
  let list = [], cur = localStorage.getItem("studio.artStyle") || "";
  const show = () => {
    const s = list.find((x) => x.id === cur);
    $$("button", row).forEach((b) => b.classList.toggle("on", b.dataset.s === cur));
    info.textContent = s ? `${s.summary}　对标：${s.benchmark}${s.note ? "　·　" + s.note : ""}` : "不选：工匠按需求挑工具，默认像素调色板。选了以后，资产方案、工具、技能和自检都按这个风格走，之后也能在对话里换。";
    el.value = s && !s.disabled ? cur : "";
    const m = s && s.sample;
    prev.replaceChildren(...(!m || !m.images.length ? [] : [
      h("a", { class: "ssimg" + (m.placeholder ? " ph" : ""), href: m.live || m.images[0], target: "_blank", rel: "noopener", title: m.live ? "打开实时演示" : "看大图" },
        h("img", { src: m.images[0], alt: s.label + " 样例", loading: "lazy" }), m.placeholder ? h("span", { class: "ssph" }, "占位预览") : null),
      h("div", { class: "sstext" }, h("b", {}, m.placeholder ? "占位预览（云端风格，本机做不出实物）" : "风格样例"), h("p", {}, m.caption),
        h("small", {}, "做法：" + m.made_with.join("、")),
        m.live ? h("a", { class: "btn small", href: m.live, target: "_blank", rel: "noopener" }, "▶ 打开实时演示") : null)]));
  };
  const draw = () => {
    row.replaceChildren(h("button", { "data-s": "", onclick: () => { cur = ""; localStorage.setItem("studio.artStyle", ""); show(); Sound.click(); } }, h("b", {}, "不选")),
      ...list.map((s) => {
        s.disabled = !s.available && /只支持/.test(s.note || "");
        const b = h("button", { "data-s": s.id, class: "fam-" + s.family + (s.available ? "" : " pending"), title: s.note || s.summary, disabled: s.disabled,
          onclick: () => { cur = s.id; localStorage.setItem("studio.artStyle", s.id); show(); Sound.click(); } },
          h("i", {}, s.icon), h("b", {}, s.label), s.cloud ? h("small", {}, "云端") : !s.available ? h("small", {}, "待接入") : null);
        return b;
      }));
    if (list.find((x) => x.id === cur)?.disabled) cur = "";
    show();
  };
  el.sync = async () => {
    try { list = (await api.get("/api/styles?platform=" + encodeURIComponent(getPlatform() || ""))).styles || []; } catch { list = []; }
    draw();
  };
  el.sync();
  return el;
}
const Home = {
  genre: "platformer",
  mode: localStorage.getItem("studio.mode") || "forge",
  el() {
    let typing;
    const brief = h("textarea", { id: "brief", rows: 3, placeholder: "" });
    const title = h("input", { id: "title", placeholder: "游戏名（中文）", maxlength: 20 });
    const titleEn = h("input", { id: "titleEn", placeholder: "English title", maxlength: 40 });
    const go = h("button", { class: "ignite", id: "ignite" }, "开 炉");
    const custom = h("input", { type: "checkbox", id: "custom", checked: localStorage.getItem("studio.custom") !== "off", onchange: (e) => localStorage.setItem("studio.custom", e.target.checked ? "on" : "off") });
    const plat = platformPick(() => this.genre);
    const customRow = h("label", { class: "custom" }, custom, h("span", {}, "让工匠按描述定制主角、场景、音乐和故事"), h("small", {}, "用本机 Claude Code，约多 2 分钟"));
    const cards = h("div", { class: "genres" }, GENRES.map((g) => {
      const cv = h("canvas", { class: "px", width: 120, height: 54 });
      const el = h("button", { class: "genre" + (g.locked ? " locked" : "") + (g.id === this.genre ? " on" : ""), "data-g": g.id,
        onclick: () => { if (g.locked) { Sound.fail(); return; } this.genre = g.id; $$(".genre").forEach((x) => x.classList.toggle("on", x.dataset.g === g.id)); plat.sync(); Sound.click(); } },
        cv, h("b", {}, g.name), h("span", {}, g.sub), g.locked ? h("i", { class: "lock" }, "🔒") : null);
      miniLoop(cv, g.draw);
      return el;
    }));
    const ideas = h("div", { class: "ideas" }, h("span", { class: "chip ghost" }, "没灵感？试试 →"),
      IDEAS.map((i) => h("button", { class: "chip", onclick: () => { brief.value = i.brief; title.value = i.title; titleEn.value = i.en; this.genre = i.genre; $$(".genre").forEach((x) => x.classList.toggle("on", x.dataset.g === i.genre)); plat.sync(); Sound.note(); brief.focus(); } }, i.title)));
    go.onclick = async () => {
      if (!brief.value.trim()) { brief.focus(); brief.placeholder = "先说一句：这是个什么样的游戏？"; Sound.fail(); return; }
      Sound.init(); Sound.whoosh(); setTimeout(() => Sound.chord(60), 200); burstAt(go, 90); Embers.heat(1.2);
      go.disabled = true; go.textContent = "点火中…";
      const t = title.value.trim() || brief.value.trim().slice(0, 6);
      const r = await api.post("/api/forge", { title: t, title_en: titleEn.value.trim(), genre: this.genre, brief: brief.value.trim(), custom: custom.checked, platform: plat.value });
      W.mine.add(r.job);
      if (W.planned?.[r.job]) location.hash = "#/p/" + W.planned[r.job];
    };
    // free creation: no template, you bring the design, the craftsman brings art, docs, code and tests
    const fTitle = h("input", { class: "field", placeholder: "游戏名", maxlength: 20 }), fEn = h("input", { class: "field", placeholder: "English title", maxlength: 40 });
    const fPitch = h("textarea", { rows: 4, placeholder: "你的玩法构想：核心操作、胜负条件、想要的感觉……越具体越好。写不全也没关系，工匠会先和你一起把框架定下来。" });
    const fSeed = h("input", { type: "checkbox", checked: true });
    const fGo = h("button", { class: "ignite free" }, "开 工");
    fGo.onclick = async () => {
      if (!fTitle.value.trim() && !fPitch.value.trim()) { fPitch.focus(); Sound.fail(); return; }
      Sound.init(); Sound.whoosh(); setTimeout(() => Sound.chord(64), 200); burstAt(fGo, 90, [PAL.sky, PAL.blue, PAL.fly]); Embers.heat(1);
      fGo.disabled = true; fGo.textContent = "备料中…";
      const t = fTitle.value.trim() || fPitch.value.trim().slice(0, 6);
      const r = await api.post("/api/create", { title: t, title_en: fEn.value.trim(), brief: fPitch.value.trim(), platform: fPlat.value, art_style: fStyle.value || "" });
      W.mine.add(r.job);
      if (fSeed.checked && fPitch.value.trim()) (W.seed ||= {})[r.job] = `这是我的玩法构想：${fPitch.value.trim()}\n先和我把玩法框架定下来：写进愿景和核心循环文稿，把第一批任务排上看板，再告诉我需要我拍板的点。`;
      if (W.planned?.[r.job]) location.hash = "#/p/" + W.planned[r.job];
    };
    const fPlat = platformPick(() => "custom");
    const fStyle = stylePick(() => fPlat.value);
    fPlat.addEventListener("click", () => fStyle.sync());
    const freeMouth = h("div", { class: "mouth free" }, fPitch, h("div", { class: "row" }, fTitle, fEn, fGo), fPlat, fStyle,
      h("label", { class: "custom" }, fSeed, h("span", {}, "开工后让工匠先把构想整理成愿景、核心循环和任务看板"), h("small", {}, "之后美术、文稿、代码、测试都在对话里推进")));
    const freeIdeas = h("div", { class: "ideas" }, h("span", { class: "chip ghost" }, "原创玩法种子 →"),
      FREE_IDEAS.map((i) => h("button", { class: "chip", onclick: () => { fPitch.value = i.brief; fTitle.value = i.title; fEn.value = i.en; Sound.note(); fPitch.focus(); } }, i.title)));
    const perks = h("div", { class: "perks" }, [["🎨", "美术", "角色动画、道具、特效、界面、低多边形，统一调色板"], ["📜", "文稿", "愿景、循环、系统、数据表，互相链接、自动检查"], ["⌨️", "开发", "网页版或 Godot 版，代码写进 code/，共用核心直接调用"], ["🏵️", "验证", "单元测试、截图、九道关验收，免检项自动跳过"]]
      .map(([i, t, d]) => h("div", {}, h("i", {}, i), h("b", {}, t), h("span", {}, d))));
    const forgePane = h("div", { class: "pane" }, h("div", { class: "mouth" }, brief, h("div", { class: "row" }, title, titleEn, go), plat, customRow), cards, ideas);
    const freePane = h("div", { class: "pane" }, freeMouth, perks, freeIdeas);
    const sub = h("p", { class: "sub" });
    const h1 = h("h1", {});
    const modes = h("div", { class: "modes" }, [["forge", "一句话开炉", "选题材，一句话出一款"], ["free", "自由创作", "原创玩法，和工匠一起做"]].map(([id, nm, ds]) =>
      h("button", { "data-m": id, onclick: () => { setMode(id); Sound.click(); } }, h("b", {}, nm), h("span", {}, ds))));
    const setMode = (m) => {
      this.mode = m; localStorage.setItem("studio.mode", m);
      $$("button", modes).forEach((b) => b.classList.toggle("on", b.dataset.m === m));
      forgePane.hidden = m !== "forge"; freePane.hidden = m !== "free";
      h1.replaceChildren(...(m === "free" ? ["你的玩法，", h("em", { class: "cool" }, "我来落地"), "。"] : ["今天，做一款", h("em", {}, "什么游戏"), "？"]));
      sub.textContent = m === "free" ? "没有模板也没关系。你定玩法，工匠画美术、管文稿、写代码、跑测试，像和一位主程兼美术总监结对开发。" : "说一句话。工坊里的工匠会画角色、写音乐、搭关卡、写文稿、组工程，再亲自通关一遍。";
    };
    setMode(this.mode);
    const wrap = h("div", { class: "view" },
      h("section", { class: "hero" }, h1, sub, modes, forgePane, freePane),
      h("h2", { class: "sec" }, "工坊货架", h("small", { id: "shelfCount" }, "")),
      h("div", { class: "shelf", id: "shelf" }));
    // typewriter placeholder cycling through ideas
    let i = 0, k = 0, dir = 1;
    typing = setInterval(() => {
      if (!brief.isConnected) return clearInterval(typing);
      if (brief.value) return;
      const s = "例如：" + IDEAS[i % IDEAS.length].brief; k += dir;
      if (k > s.length + 30) dir = -3; if (k <= 0) { dir = 1; i++; k = 0; }
      brief.placeholder = s.slice(0, Math.min(k, s.length)) + (k % 2 ? "▌" : "");
    }, 55);
    brief.addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) go.click(); });
    return wrap;
  },
  async refreshShelf() {
    const shelf = $("#shelf"); if (!shelf) return;
    const ps = await api.get("/api/projects");
    $("#shelfCount").textContent = `${ps.length} 款游戏`;
    const seen = JSON.parse(localStorage.getItem("studio.seen") || "[]");
    shelf.replaceChildren(...ps.map((p, idx) => {
      const seals = h("div", { class: "seals", title: p.qa ? `验收 ${p.qa.ok}/${p.qa.total}` : "还没验收" }, Array.from({ length: 8 }, (_, j) => h("i", { class: p.qa && j < p.qa.ok ? "ok" : "" })));
      const c = h("div", { class: "cart" + (!seen.includes(p.id) ? " new" : ""), style: { animation: `pop .6s ${idx * 0.07}s both cubic-bezier(.2,1.3,.3,1)` }, onclick: () => { localStorage.setItem("studio.seen", JSON.stringify([...new Set([...seen, p.id])])); location.hash = "#/p/" + p.id; } },
        p.cover ? h("img", { class: "cover", src: p.cover, loading: "lazy" }) : h("div", { class: "cover" }),
        h("div", { class: "shine" }),
        h("div", { class: "info" }, h("h3", {}, p.title, h("small", {}, p.title_en)), h("p", {}, p.brief || "—"),
          h("div", { class: "tagrow" }, h("span", { class: "tag genre-" + p.genre }, GENRES.find((g) => g.id === p.genre)?.name || (p.genre === "custom" ? "自由创作" : p.genre)), p.platform === "web" ? h("span", { class: "tag web" }, "网页") : null, h("span", { class: "tag" }, `${p.assets} 资产`), h("span", { class: "tag" }, `${p.docs} 文稿`), seals)));
      c.addEventListener("mousemove", (e) => { const r = c.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height; c.style.transform = `rotateY(${(x - 0.5) * 10}deg) rotateX(${(0.5 - y) * 8}deg) translateY(-4px)`; c.style.setProperty("--mx", x * 100 + "%"); c.style.setProperty("--my", y * 100 + "%"); });
      c.addEventListener("mouseleave", () => { c.style.transform = ""; });
      return c;
    }));
    if (!ps.length) shelf.append(h("div", { class: "empty" }, h("div", {}, h("b", {}, "货架还空着"), "开第一炉吧。")));
  },
};

/* tiny looping scenes on the genre cartridges */
function miniLoop(cv, draw) { const x = cv.getContext("2d"); x.imageSmoothingEnabled = false; let t = 0; (function f() { if (!cv.isConnected && t > 5) return; t++; draw(x, t, cv.width, cv.height); setTimeout(() => requestAnimationFrame(f), 50); })(); }
function drawPlatformer(x, t, w, hh) {
  const g = x.createLinearGradient(0, 0, 0, hh); g.addColorStop(0, "#3a4466"); g.addColorStop(1, "#b55088"); x.fillStyle = g; x.fillRect(0, 0, w, hh);
  x.fillStyle = "#262b44"; for (let i = 0; i < 8; i++) x.fillRect(((i * 37 - t * 0.5) % (w + 40) + w + 40) % (w + 40) - 20, 26 + (i % 3) * 4, 22, 30);
  x.fillStyle = "#3e8948"; x.fillRect(0, 46, w, 8); x.fillRect(48, 34, 26, 4); x.fillStyle = "#63c74d"; x.fillRect(0, 46, w, 2); x.fillRect(48, 34, 26, 1);
  const p = (t * 1.2) % (w + 20) - 10, jy = p > 40 && p < 80 ? Math.sin((p - 40) / 40 * Math.PI) * 18 : 0;
  x.fillStyle = "#e43b44"; x.fillRect(p | 0, 39 - jy | 0, 5, 7); x.fillStyle = "#ead4aa"; x.fillRect(p + 1 | 0, 40 - jy | 0, 3, 2);
  for (let i = 0; i < 5; i++) { x.fillStyle = (t + i * 7) % 20 < 10 ? "#fee761" : "#feae34"; x.fillRect((i * 29 + 10) % w, 14 + Math.sin(t / 8 + i) * 4 | 0, 2, 2); }
}
function drawTopdown(x, t, w, hh) {
  x.fillStyle = "#181425"; x.fillRect(0, 0, w, hh);
  for (let yy = 0; yy < hh; yy += 8) for (let xx = 0; xx < w; xx += 8) { x.fillStyle = (xx / 8 + yy / 8) % 2 ? "#3a4466" : "#262b44"; x.fillRect(xx, yy, 8, 8); }
  x.fillStyle = "#5a6988"; x.fillRect(0, 0, w, 6); x.fillRect(0, hh - 4, w, 4);
  const fl = 0.6 + Math.sin(t / 3) * 0.2; x.fillStyle = `rgba(247,118,34,${fl * 0.3})`; x.beginPath(); x.arc(20, 10, 14, 0, 7); x.fill(); x.fillStyle = "#feae34"; x.fillRect(19, 6, 2, 3);
  const hx = 60 + Math.cos(t / 20) * 30, hy = 30 + Math.sin(t / 14) * 10; x.fillStyle = "#0099db"; x.fillRect(hx | 0, hy | 0, 5, 6); x.fillStyle = "#ead4aa"; x.fillRect(hx + 1 | 0, hy | 0, 3, 2);
  const sx = 90 + Math.cos(t / 9) * 8; x.fillStyle = "#63c74d"; x.fillRect(sx | 0, 36, 6, 4); x.fillRect(sx + 1 | 0, 35, 4, 1);
  if (t % 40 < 6) { x.fillStyle = "#fee761"; x.fillRect(hx + 6 | 0, hy - 2 | 0, 6, 1); x.fillRect(hx + 8 | 0, hy | 0, 6, 1); }
}
function drawCards(x, t, w, hh) { x.fillStyle = "#181425"; x.fillRect(0, 0, w, hh); for (let i = 0; i < 4; i++) { const a = (i - 1.5) * 0.25 + Math.sin(t / 20) * 0.05; x.save(); x.translate(w / 2, 62); x.rotate(a); x.fillStyle = "#ead4aa"; x.fillRect(-9, -46, 18, 26); x.fillStyle = ["#e43b44", "#0099db", "#63c74d", "#b55088"][i]; x.fillRect(-7, -44, 14, 10); x.restore(); } }
function drawTD(x, t, w, hh) { x.fillStyle = "#3e8948"; x.fillRect(0, 0, w, hh); x.fillStyle = "#c28569"; x.fillRect(0, 22, w, 10); for (let i = 0; i < 4; i++) { x.fillStyle = "#e43b44"; x.fillRect(((t * 0.8 + i * 30) % (w + 10)) - 5 | 0, 25, 4, 4); } x.fillStyle = "#5a6988"; x.fillRect(30, 8, 8, 10); x.fillRect(80, 36, 8, 10); }
function drawAnime(x, t, w, hh) { const g = x.createLinearGradient(0, 0, w, hh); g.addColorStop(0, "#f6757a"); g.addColorStop(1, "#68386c"); x.fillStyle = g; x.fillRect(0, 0, w, hh); for (let i = 0; i < 12; i++) { x.fillStyle = "rgba(255,255,255,.7)"; x.fillRect((i * 23 + t) % w, (i * 13 + t * 0.6) % hh, 2, 2); } x.fillStyle = "#181425"; x.beginPath(); x.arc(w / 2, 40, 14, Math.PI, 0); x.fill(); }

/* ================================================================ project view */
const TABS = [["live", "现场"], ["modules", "模块"], ["assets", "资产"], ["play", "试玩"], ["docs", "文稿"], ["qa", "验收"]];
const THEMES = { meadow: "黄昏草地", ruins: "青色遗迹", storm: "雨夜海崖", snow: "雪山清晨", desert: "正午沙漠", cavern: "紫色洞窟" };
const KIND = { character: "角色", prop: "道具", vfx: "特效", ui: "界面", tiles: "场景", audio: "声音", sprite: "精灵" };
const STUDIO_TABS = [["gallery", "画廊"], ["modules", "模块"], ["play", "试玩"], ["docs", "文稿"], ["assets", "资产"], ["qa", "验收"], ["live", "现场"]];
const AREA = { design: "设计", art: "美术", audio: "声音", code: "代码", test: "测试", qa: "验收", level: "关卡", ui: "界面", playtest: "试玩" };
const SUGGEST = {
  custom: ["把玩法写成核心循环文稿", "给主角画一套动作", "实现第一个系统并写测试", "截一张图看看现在的样子", "做一组音效", "下一步该做什么？"],
  platformer: ["主角换成蓝色头发", "第二关再难一点", "加一个会跳的新敌人", "把守林人的对白改得更俏皮", "跳得更高一点", "多放些萤火"],
  towerdef: ["加一种会飞的快速敌人", "第一张地图简单一点", "冰塔的减速再强一点", "加一座会连锁闪电的塔", "地图换成雪地"],
  cards: ["加一张会吸血的攻击牌", "首领再难一点", "加一种会召唤小怪的敌人", "起始牌组多一张格挡", "每赢一场多回点血"],
  topdown: ["主角的剑换成斧头", "加一种会远程攻击的敌人", "让骷髅更耐打", "把开场对白改得更俏皮", "多做一个宝箱房"],
};

class ProjectView {
  constructor(id, tab, sub) {
    this.id = id; this.cur = tab === "levels" ? "modules" : tab || "live"; this.modSub = tab === "levels" ? "level" : sub; this.v = null; this.stageState = {}; this.gates = {}; this.liveCount = 0;
    this.el = h("div", { class: "view" });
  }
  async loadMods() {
    try { const o = await api.get("/api/modules/" + this.id); if (!o.error) { this.mods = o; this.counts?.(); this.chat?.drawBind(); } } catch (e) { /* the modules tab retries */ }
    return this.mods;
  }
  async load() {
    try { this.v = await api.get("/api/project/" + this.id); }
    catch (e) { this.v = null; }
    this.loadMods();
    this.build();
    // replay events from this page session (a forge that started on the home page)
    for (const ev of W.feed[this.id] || []) this.onEvent(ev, true);
  }
  async refresh() {
    try { this.v = await api.get("/api/project/" + this.id); } catch (e) { return; }
    if (this.cur !== "modules") this.loadMods();
    this.chat.renderSugg();
    if (this.studio && !this.boardEl) { this.build(); return; }
    this.drawBoard(); this.head(); this.counts(); if (this.cur !== "live" && this.cur !== "play") this.tab(this.cur, true);
  }
  get studio() { return this.v?.genre === "custom"; }
  build() {
    if (this.studio) return this.buildStudio();
    const v = this.v || { title: "锻造中…", title_en: "", brief: "", genre: "" };
    this.pipeEl = h("div", { class: "panel pipe" }, h("h4", {}, "锻造流程"));
    for (const [id, nm] of Object.entries(STAGE_NAMES)) {
      const ds = { concept: "愿景 · 系统 · 故事", art: "角色 · 道具 · 特效", audio: "音效 · 配乐", levels: "生成 · 逐跳验证", design: "对白 · 数据导出", engine: "Godot 工程", qa: "九道关" }[id];
      this.pipeEl.append(h("div", { class: "stage idle", "data-s": id }, h("div", { class: "lamp" }, h("b"), h("i")), h("div", {}, h("div", { class: "nm" }, nm), h("div", { class: "ds" }, ds)), h("span", { class: "cnt" }, "")));
    }
    this.tabsEl = h("div", { class: "tabs" }, TABS.map(([id, nm]) => h("button", { "data-t": id, onclick: () => { Sound.click(); location.hash = `#/p/${this.id}/${id}`; } }, nm, h("span", { class: "n" }, ""))));
    this.box = h("div", { class: "panel stagebox" });
    this.liveEl = h("div", {});
    this.chat = new Chat(this);
    this.headEl = h("div", { class: "phead" });
    this.el.replaceChildren(this.headEl, h("div", { class: "forge" }, this.pipeEl, h("div", {}, this.tabsEl, this.box), this.chat.el));
    this.head(); this.counts(); this.initPipe(); this.tab(this.cur, true);
  }
  /* ---- 创作台: free creation. The conversation is the workbench; the board, docs and gallery fill in around it. */
  buildStudio() {
    if (!STUDIO_TABS.some(([id]) => id === this.cur) || (this.cur === "live" && !this.liveCount)) this.cur = "gallery";
    this.boardEl = h("div", { class: "panel board" });
    this.tabsEl = h("div", { class: "tabs" }, STUDIO_TABS.map(([id, nm]) => h("button", { "data-t": id, onclick: () => { Sound.click(); location.hash = `#/p/${this.id}/${id}`; } }, nm, h("span", { class: "n" }, ""))));
    this.box = h("div", { class: "panel stagebox" });
    this.pipeEl = h("div");
    this.chat = new Chat(this);
    this.headEl = h("div", { class: "phead" });
    this.el.replaceChildren(this.headEl, h("div", { class: "studio" }, this.boardEl, this.chat.el, h("div", { class: "side" }, this.tabsEl, this.box)));
    this.head(); this.counts(); this.drawBoard(true); this.tab(this.cur, true);
  }
  drawBoard(quiet) {
    if (!this.boardEl) return;
    const rows = this.v?.tasks || [], prev = this.taskState || {};
    const col = { todo: [], doing: [], done: [] };
    for (const t of rows) (col[t.status] || col.todo).push(t);
    const pct = rows.length ? Math.round((col.done.length / rows.length) * 100) : 0;
    const fresh = [];
    const card = (t) => {
      const was = prev[t.id], el = h("div", { class: "task " + t.status + (was && was !== t.status ? " moved" : "") }, h("span", { class: "tid" }, t.id), h("span", { class: "tt" }, t.title), h("span", { class: "ta" }, AREA[t.area] || t.area || ""),
        ...[t.evidence ? ["ev", "✓ " + t.evidence] : null, t.untested && t.untested !== "无" ? ["un", "未测：" + t.untested] : null, t.decision ? ["dc", "依赖 " + t.decision] : null]
          .filter(Boolean).map(([k, x]) => h("span", { class: "tx " + k, title: x }, x)));
      if (t.accept) el.title = "验收标准：" + t.accept;
      if (was && was !== t.status && t.status === "done") fresh.push(el);
      return el;
    };
    this.boardEl.replaceChildren(...[
      h("h4", {}, "任务看板", h("small", {}, `${col.done.length}/${rows.length}`)),
      h("div", { class: "prog" }, h("i", { style: { width: pct + "%" } })),
      ...[["doing", "进行中"], ["todo", "待办"], ["done", "完成"]].map(([k, nm]) => col[k].length ? h("div", { class: "lane " + k }, h("div", { class: "lh" }, nm, h("b", {}, col[k].length)), col[k].map(card)) : null).filter(Boolean),
      rows.length ? null : h("div", { class: "note pad" }, "看板还空着。和工匠聊聊玩法，任务会出现在这里。"),
      h("h4", { class: "mt" }, "文稿", h("small", {}, (this.v?.design || []).length)),
      h("div", { class: "minidocs" }, (this.v?.design || []).map((d) => h("button", { onclick: () => { location.hash = `#/p/${this.id}/docs`; setTimeout(() => this.openDoc?.(d), 30); } }, h("i", { class: "dot " + (d.status || "") }), d.title || d.id)))].filter(Boolean));
    this.taskState = Object.fromEntries(rows.map((t) => [t.id, t.status]));
    if (!quiet) fresh.forEach((el, i) => setTimeout(() => { Sound.stamp(); burstAt(el, 30, [PAL.mint, PAL.fly]); floater("+任务完成", el, PAL.mint); }, 200 + i * 250));
  }
  /* ---- 画廊: every picture the craftsman made or captured, newest first */
  galleryView() {
    const v = this.v, wrap = h("div", {});
    const made = [...(this.images || [])].reverse();
    const shots = v.review.filter((u) => /shots\//.test(u));
    const assets = v.asset_list.filter((a) => a.kind !== "audio");
    if (made.length) wrap.append(h("div", { class: "grouph" }, `本次对话 · ${made.length}`), h("div", { class: "pics" }, made.map((u) => pic(u))));
    if (shots.length) wrap.append(h("div", { class: "grouph" }, `引擎截图 · ${shots.length}`), h("div", { class: "pics wide" }, shots.map((u) => pic(u))));
    if (assets.length) wrap.append(h("div", { class: "grouph" }, `资产 · ${assets.length}`), h("div", { class: "gal" }, assets.map((a) => this.assetCard(a))));
    const au = v.asset_list.find((a) => a.kind === "audio");
    if (au) wrap.append(h("div", { class: "grouph" }, `声音 · ${au.sounds.length}`), h("div", { class: "gal" }, au.sounds.slice(0, 12).map((s) => this.soundCard(s))));
    if (!made.length && !shots.length && assets.length < 2) wrap.prepend(h("div", { class: "empty compact" }, h("div", {}, h("b", {}, "画廊等你开张"), "让工匠画个角色、做个特效，或者截一张图。")));
    return wrap;
  }
  addImages(urls, quiet) {
    this.images ||= [];
    for (const u of urls) if (!this.images.includes(u)) this.images.push(u);
    if (this.cur === "gallery" && !quiet) this.tab("gallery", true);
    this.counts();
  }
  head() {
    const v = this.v || { title: "锻造中…", title_en: "", brief: "" };
    this.headEl.replaceChildren(
      h("button", { class: "iconbtn back", title: "回货架", onclick: () => (location.hash = "#/") }, "←"),
      h("div", {}, h("h1", {}, v.title, h("small", {}, v.title_en || "")), h("p", {}, v.brief || "")),
      h("div", { class: "acts" },
        this.studio ? h("span", { class: "tag free" }, "自由创作") : null,
        v.art_style ? h("span", { class: "tag artstyle", title: "美术风格：资产方案、工具和自检都按它走。想换就在对话里说，比如“换成低多边形风格”。风格细则在文稿 ART-STYLE。" }, v.art_style.icon + " " + v.art_style.label) : null,
        v.platform === "web" ? h("span", { class: "tag web" }, "网页") : null,
        this.v ? h("button", { class: "btn", title: v.platform === "web" ? "在默认浏览器里打开" : "用 Godot 在本机窗口里运行", onclick: () => this.runLocal() }, "▶ 在本机运行") : null,
        h("button", { class: "btn", onclick: () => this.rebuild(["qa"]) }, "重新验收"),
        v.invariants ? h("button", { class: "btn", title: "跑全部项目不变量（包括平时不在验收里跑的慢项），结果逐条显示", onclick: () => this.rebuild(["invariants"]) }, `🛡 守住不变量 ${v.invariants}`) : null,
        this.studio ? h("button", { class: "btn hot", onclick: (e) => { burstAt(e.currentTarget, 50); this.rebuild(["assets", "design", "godot", "qa"]); } }, "⚙ 构建并验收")
          : h("button", { class: "btn hot", onclick: (e) => { burstAt(e.currentTarget, 50); this.rebuild(); } }, "🔥 重新锻造")));
  }
  async runLocal(bot) {
    Sound.click();
    const r = await api.post("/api/run_local", { project: this.id, bot: !!bot });
    if (r.error) toast("⚠️", "没能运行", r.error);
    else toast("▶", r.platform === "web" ? "已在浏览器打开" : "游戏窗口启动中", r.platform === "web" ? r.opened : "Godot 窗口几秒后出现");
  }
  async exportBuild(targets) {
    Sound.whoosh();
    const r = await api.post("/api/export", { project: this.id, targets });
    W.jobs[r.job] = this.id; W.mine.add(r.job);
    this.exporting = true; if (this.cur === "qa") this.tab("qa", true);
  }
  /* 发布: run here, export builds, download what was exported */
  releaseView() {
    const v = this.v, web = v.platform === "web", tp = v.templates;
    const files = (v.exports || []).map((f) => h("a", { class: "expfile", href: f.url, download: f.name },
      h("b", {}, { mac: "🍎 Mac", windows: "🪟 Windows", web: "🌐 网页" }[f.target] || (f.name.endsWith("_web.zip") ? "🌐 网页" : "📦")), h("span", {}, f.name), h("small", {}, `${f.mb} MB`)));
    const ready = web || tp?.installed;
    return h("div", { class: "release" },
      h("div", { class: "grouph" }, "运行与发布"),
      h("div", { class: "row" },
        h("button", { class: "btn hot", onclick: () => this.runLocal() }, "▶ 在本机运行"),
        v.levels ? h("button", { class: "btn", onclick: () => this.runLocal(true) }, "🤖 本机看机器人玩") : null,
        h("button", { class: "btn", disabled: !ready || this.exporting, onclick: () => this.exportBuild() }, this.exporting ? "导出中…" : web ? "📦 打包网页版（zip）" : "📦 导出 Mac / Windows / 网页"),
        !web && !tp?.installed ? h("span", { class: "k" }, `还没装 Godot ${tp?.version || ""} 导出模板（约 1.3 GB）`) : null),
      files.length ? h("div", { class: "expfiles" }, files) : h("div", { class: "k" }, web ? "打包后的 zip 可以直接传到 itch.io（HTML 游戏）或任何静态网站。" : "导出的文件会出现在这里，点一下下载。"));
  }
  async rebuild(steps) { Sound.whoosh(); const r = await api.post("/api/rebuild", { project: this.id, steps }); W.jobs[r.job] = this.id; W.mine.add(r.job); this.resetPipe(steps); this.tab("live"); }
  counts() {
    const v = this.v; if (!v) return;
    const n = { gallery: (this.images?.length || 0) + v.review.filter((u) => /shots\//.test(u)).length || "", assets: v.asset_list?.length, levels: (v.levels || v.rooms || []).length, modules: this.mods?.enabled?.length || "", docs: v.design?.length, qa: v.qa ? `${v.qa.gates.filter((g) => g.ok).length}/${v.qa.gates.length}` : "" };
    $$("button", this.tabsEl).forEach((b) => { $(".n", b).textContent = n[b.dataset.t] ?? ""; });
  }
  initPipe() {
    const v = this.v; if (!v) return;
    const done = { concept: v.design?.length, art: v.asset_list?.length, audio: v.asset_list?.some((a) => a.kind === "audio"), levels: v.levels || v.rooms, design: v.design?.length, engine: v.qa, qa: v.qa?.passed };
    for (const [s, ok] of Object.entries(done)) this.setStage(s, ok ? "done" : "idle", true);
    if (v.qa) for (const g of v.qa.gates) this.gates[g.gate] = g;
  }
  resetPipe(steps) { for (const s of Object.keys(STAGE_NAMES)) if (!steps || steps.includes(s) || (steps.includes("assets") && (s === "art" || s === "audio"))) this.setStage(s, "idle", true); this.stageCounts = {}; }
  setStage(s, state, quiet) {
    const el = $(`.stage[data-s="${s}"]`, this.pipeEl); if (!el) return;
    el.className = "stage " + state;
    if (!quiet && state === "done") { Sound.chord([60, 62, 64, 65, 67, 69, 72][Object.keys(STAGE_NAMES).indexOf(s)]); burstAt($(".lamp", el), 26); }
  }
  bumpStage(s) { this.stageCounts ||= {}; this.stageCounts[s] = (this.stageCounts[s] || 0) + 1; const el = $(`.stage[data-s="${s}"] .cnt`, this.pipeEl); if (el) el.textContent = "×" + this.stageCounts[s]; }

  tab(id, force, sub) {
    if (id === "levels") { id = "modules"; sub = "level"; }
    if (id === "modules" && sub && sub !== this.modSub) { this.modSub = sub; force = true; }
    if (!force && id === this.cur && this.box.childElementCount) return;
    if (this.studio && id === "play" && !this.v?.play_url) id = "gallery";
    this.cur = id; $$("button", this.tabsEl).forEach((b) => b.classList.toggle("on", b.dataset.t === id));
    if (this.player && id !== "play") { this.player.stop(); this.player = null; }
    const v = this.v;
    if (id === "live") return this.box.replaceChildren(this.liveView());
    if (!v) return this.box.replaceChildren(h("div", { class: "empty" }, h("div", {}, h("b", {}, "还在锻造"), "完成后这里就有东西了。")));
    if (id === "play" && this.studio && !v.play_url) id = "gallery";
    this.box.replaceChildren({ gallery: () => this.galleryView(), assets: () => this.assetsView(), levels: () => this.levelsView(), modules: () => this.modulesView(), play: () => this.playView(), docs: () => this.docsView(), qa: () => this.qaView() }[id]());
  }

  /* ---- 现场: live feed while building, a highlight reel when idle */
  liveView() {
    const v = this.v, wrap = h("div", {});
    this.feedEl = h("div", { class: "feed" });
    this.statusEl = h("div", { class: "grouph row" }, "");
    wrap.append(this.statusEl, this.feedEl);
    if (this.liveCount) { for (const c of this.liveCards || []) this.feedEl.append(c); this.statusEl.textContent = this.liveStatus || ""; return wrap; }
    this.statusEl.textContent = "成品一览";
    if (!v) return h("div", { class: "empty" }, h("div", {}, h("b", {}, "炉子刚点着"), "第一张卡片马上就到。"));
    const shots = v.review.filter((u) => u.includes("/shots/"));
    if (shots.length) this.feedEl.append(...shots.slice(0, 4).map((u, i) => h("div", { class: "card wide", style: { animationDelay: i * 0.06 + "s" } }, h("img", { class: "th", src: u, style: { aspectRatio: "16/9", objectFit: "cover" } }), h("div", { class: "t" }, u.includes("title") ? "标题画面" : u.includes("levels") ? "关卡总览" : u.includes("dialogue") ? "开场对白" : "机器人试玩"))));
    const stat = (big, t, k) => h("div", { class: "card metric" }, h("div", { class: "big" }, big), h("div", { class: "t" }, t), h("div", { class: "k" }, k));
    this.feedEl.append(stat(v.asset_list.length, "份资产", "ASSETS"), stat(v.design.length, "篇文稿", "DOCS"), stat((v.levels || v.rooms || []).length, v.levels ? "个关卡" : "个房间", "LEVELS"),
      stat(v.qa ? `${v.qa.gates.filter((g) => g.ok).length}/${v.qa.gates.length}` : "—", "验收印章", "QA"));
    for (const a of v.asset_list.filter((a) => a.kind === "character").slice(0, 6)) this.feedEl.append(this.assetCard(a));
    return wrap;
  }
  liveCard(card) {
    this.liveCards ||= []; this.liveCards.push(card); this.liveCount++;
    if (this.cur === "live" && this.feedEl) { if (this.liveCount === 1) this.feedEl.replaceChildren(); this.feedEl.prepend(card); }
  }
  onEvent(ev, replay) {
    const quiet = !!replay;
    const live = (card) => { this.liveCard(card); if (!quiet) { Sound.note(); setTimeout(() => card.isConnected && burstAt(card, 14, [PAL.fly, PAL.gold]), 80); } };
    switch (ev.type) {
      case "job_start": this.liveCards = []; this.liveCount = 0; if (this.feedEl && this.cur === "live") this.feedEl.replaceChildren(); break;
      case "plan": this.resetPipe(ev.stages.map((s) => s.id)); if (!this.v) this.refresh(); this.setLive("开炉：" + ev.stages.map((s) => s.name).join(" → ")); break;
      case "stage":
        this.setStage(ev.stage, ev.state, quiet);
        if (ev.state === "run") this.setLive(`${STAGE_NAMES[ev.stage]}中…`);
        if (ev.state === "done" && ev.stage === "concept" && !this.v) this.refresh();
        break;
      case "item": this.bumpStage(ev.stage); live(this.itemCard(ev)); break;
      case "gate_start": this.gates[ev.gate] = { gate: ev.gate, run: true }; if (this.cur === "qa") this.drawSeals(); break;
      case "gate":
        this.gates[ev.gate] = ev; if (!quiet) (ev.ok ? Sound.stamp() : Sound.fail());
        live(h("div", { class: "card" + (ev.ok ? "" : " doc") }, h("div", { class: "seal mini " + (ev.ok ? "ok" : "no") }, h("div", { class: "wax" }, ev.skipped ? "免" : ev.ok ? "印" : "✕")), h("div", { class: "t" }, "验收 · " + ev.gate), h("div", { class: "k" }, (ev.detail || "").slice(0, 40))));
        if (this.cur === "qa") this.drawSeals();
        break;
      case "job_done": if (ev.kind === "export") { this.exporting = false; this.refresh().then(() => this.cur === "qa" && this.tab("qa", true)); break; }
        this.setLive(`完成，用时 ${ev.seconds} 秒`); this.refresh().then(() => { if (!quiet && ev.kind === "forge") this.reveal(ev.seconds); }); if (!quiet && ev.kind !== "agent") { Embers.heat(1); Sound.fanfare(); } break;
      case "job_error": this.setLive("出错了：" + ev.text); for (const s of Object.keys(STAGE_NAMES)) { const el = $(`.stage[data-s="${s}"]`, this.pipeEl); if (el?.classList.contains("run")) this.setStage(s, "fail", true); } break;
      case "log": this.setLive(ev.text); break;
      case "decisions": if (!quiet) this.chat?.loadDecisions(); break;
      case "library_used": if (!quiet) ev.ok ? toast("📚", `「${ev.name}」已放进项目`, (ev.copied || []).join("、")) : toast("⚠️", "没能取用", ev.error || ""); break;
      case "doc_saved":
        if (!quiet && ev.ok && ev.changed) toast("📄", `${ev.path} 已保存`, `+${ev.added} / -${ev.removed} 行` + (ev.lint_ok ? "，文稿检查通过" : "，文稿检查有问题，工匠会一起看"));
        else if (!quiet && !ev.ok) toast("⚠️", "文稿没保存", ev.error || "");
        if (ev.ok && ev.changed) this.refresh(); break;
      case "table_saved":
        if (!quiet) ev.ok ? toast("📋", `数据表 ${ev.table} 已保存`, ev.lint_ok ? "文稿检查通过，正在导出并重建" : "文稿检查有问题：" + (ev.warnings || []).join("；").slice(0, 120)) : toast("⚠️", "数据表没保存", ev.error || "");
        this.tableSaved?.(ev); break;
      case "workbench": if (!quiet) toast("🎨", `${ev.name} 换好了`, Object.entries(ev.changed || {}).map(([k, x]) => `${k}=${x}`).join("，") || "没有变化"); Workbench.done?.(ev); break;
      case "export":
        if (!quiet) ev.ok ? toast("📦", `${{ mac: "Mac", windows: "Windows", web: "网页" }[ev.target] || ""} 版导出好了`, `${ev.mb} MB`) : toast("⚠️", "导出没成功", (ev.text || "").slice(0, 100));
        break;
    }
    if (ev.type.startsWith("agent") || ev.type === "snapshot" || ev.type === "rolled_back" || ev.type === "library_offer") this.chat?.onEvent(ev, quiet);
  }
  /* the cartridge comes out of the forge: cover, seals, and the two things you want to do next */
  reveal(seconds) {
    const v = this.v; if (!v) return;
    const cover = v.review.find((u) => u.includes("/shots/title")) || v.cover;
    const ok = v.qa ? v.qa.gates.filter((g) => g.ok).length : 0;
    const o = h("div", { class: "reveal" }, h("div", { class: "rv" },
      h("div", { class: "rv-k" }, "新游戏出炉"),
      cover ? h("img", { src: cover }) : null,
      h("h2", {}, v.title, h("small", {}, v.title_en)),
      h("div", { class: "seals big" }, Array.from({ length: 8 }, (_, i) => h("i", { class: i < ok ? "ok" : "", style: { animationDelay: 0.5 + i * 0.12 + "s" } }))),
      h("p", {}, `${v.asset_list.length} 份资产 · ${v.design.length} 篇文稿 · ${(v.levels || v.rooms || []).length} 个关卡 · 用时 ${Math.round(seconds)} 秒`),
      h("div", { class: "rv-b" },
        h("button", { class: "btn hot", onclick: () => { o.remove(); location.hash = `#/p/${this.id}/play`; } }, "▶ 看它被通关"),
        h("button", { class: "btn", onclick: () => o.remove() }, "留在工坊"))));
    document.body.append(o);
    for (let i = 0; i < 8; i++) if (i < ok) setTimeout(() => Sound.stamp(), 500 + i * 120);
    setTimeout(() => { Sound.fanfare(); Embers.burst(innerWidth / 2, innerHeight / 2, 200, [PAL.fly, PAL.gold, PAL.ember, PAL.mint, PAL.sky, PAL.plum], 13); }, 1500);
  }
  setLive(t) { this.liveStatus = t; if (this.statusEl) this.statusEl.textContent = t; }

  itemCard(ev) {
    const k = ev.kind;
    if (ev.asset) return this.assetCard(ev.asset);
    if (k === "doc") return h("div", { class: "card doc" }, h("div", { class: "k" }, "文稿"), h("div", { class: "t" }, ev.name));
    if (k === "sound" || k === "music") return this.soundCard({ name: ev.name, url: ev.url, music: k === "music" });
    if (k === "board" || k === "image") return h("div", { class: "card wide" }, h("img", { class: "th free", src: ev.url }), h("div", { class: "t" }, k === "board" ? "资产总览" : "关卡预览"));
    if (k === "shots") return h("div", { class: "card wide" }, h("img", { class: "th cover", src: ev.urls[ev.urls.length - 1] }), h("div", { class: "t" }, "试玩截图 ×" + ev.urls.length));
    if (k === "level") return h("div", { class: "card metric" }, h("div", { class: "k" }, "关卡"), h("div", { class: "big" }, ev.par + "s"), h("div", { class: "t" }, ev.name), h("div", { class: "diff" }, h("i", { style: { width: Math.min(100, ev.difficulty * 2.5) + "%" } })), h("div", { class: "k" }, `萤火 ${ev.coins} · 敌人 ${ev.enemies}`));
    if (k === "feel") return h("div", { class: "card metric wide" }, h("div", { class: "k" }, "手感对标 Celeste"), h("div", { class: "t wrap-text" }, `满跳 ${ev.metrics.full_jump_px}px（${ev.metrics.full_jump_bodies} 个身高）· 助跑跳远 ${ev.metrics.run_jump_px}px · 土狼 ${ev.metrics.coyote_frames} 帧 · 缓冲 ${ev.metrics.buffer_frames} 帧`), h("span", { class: "ok" + (ev.ok ? "" : " no") }, ev.ok ? "✓" : "!"));
    if (k === "concept") return h("div", { class: "card metric wide" }, h("div", { class: "k" }, "工匠定制"), h("div", { class: "big" }, THEMES[ev.theme] || ev.theme || "✓"), h("div", { class: "t wrap-text" }, (ev.levels || []).join(" · ")));
    const label = { story: "对白编译", table: "数据表", lint: "文稿检查", engine: "Godot 工程", import: "导入资源", note: "说明" }[k] || k;
    const big = k === "table" ? (typeof ev.rows === "number" ? ev.rows : "表") : k === "engine" || k === "import" ? ev.files : k === "story" ? (ev.flags || []).length : ev.ok ? "✓" : "…";
    return h("div", { class: "card metric" }, h("div", { class: "k" }, label), h("div", { class: "big" }, big), h("div", { class: "t" }, ev.name), ev.ok != null ? h("span", { class: "ok" + (ev.ok ? "" : " no") }, ev.ok ? "✓" : "!") : null);
  }
  assetCard(a) {
    if (a.kind === "audio") return h("div", { class: "card" }, h("div", { class: "k" }, "声音"), h("div", { class: "big" }, a.sounds.length));
    let vis;
    if (a.sprite && a.sprite.anims?.length) vis = spriteCanvas(a.sprite, 112);
    else vis = h("img", { class: "th", src: a.preview || "", loading: "lazy" });
    const card = h("div", { class: "card" }, vis, h("div", { class: "t" }, a.name), h("div", { class: "k" }, KIND[a.kind] || a.kind), a.ok != null ? h("span", { class: "ok" + (a.ok ? "" : " no"), title: a.check }, a.ok ? "✓" : "!") : null);
    card.append(h("button", { class: "btn small wbedit", title: "在素材工作台里调参数，或告诉工匠怎么改", onclick: (e) => { e.stopPropagation(); Workbench.open(this, a.name); } }, "调整"));
    if (vis._s) {
      const s = vis._s, names = a.sprite.anims.map((x) => x.name);
      const shown = names.filter((n) => !/_(w|nw|sw|n|ne)$/.test(n)).slice(0, 8);
      const row = h("div", { class: "anims" }, shown.map((n) => h("button", { class: n === s.anim ? "on" : "", onclick: (e) => { e.stopPropagation(); s.anim = n; s.t0 = performance.now(); $$("button", row).forEach((b) => b.classList.toggle("on", b.textContent === n)); Sound.click(); } }, n)));
      if (shown.length > 1) card.append(row);
    }
    return card;
  }
  soundCard(s) {
    const bars = Array.from({ length: 18 }, (_, i) => h("i", { style: { height: 20 + Math.abs(Math.sin(i * 1.7 + s.name.length)) * 80 + "%", animationDelay: (i % 5) * 0.07 + "s" } }));
    const c = h("div", { class: "card sound" + (s.music ? " music" : "") }, h("div", { class: "wave" }, bars), h("div", {}, h("div", { class: "t" }, (s.music ? "♫ " : "♪ ") + s.name), h("div", { class: "k" }, s.music ? "配乐" : "音效")),
      h("button", { class: "btn small wbedit", title: "在素材工作台里调音色，或告诉工匠怎么改", onclick: (e) => { e.stopPropagation(); Workbench.open(this, s.name); } }, "调整"));
    c.onclick = () => playUrl(s.url, c);
    return c;
  }

  /* ---- 资产 */
  assetsView() {
    const v = this.v, wrap = h("div", {});
    wrap.append(h("div", { class: "toolbar" },
      h("button", { class: "btn", onclick: () => Workbench.open(this) }, "🎨 素材工作台"),
      h("button", { class: "btn", onclick: () => Cloud.open(this) }, "☁️ 云端素材"),
      h("span", { class: "hint" }, "每个资产都能进工作台：调颜色、参数、音色，前后对比；也可以选中后告诉工匠怎么改")));
    const groups = ["character", "prop", "vfx", "tiles", "ui", "sprite"];
    for (const g of groups) {
      const as = v.asset_list.filter((a) => a.kind === g); if (!as.length) continue;
      wrap.append(h("div", { class: "grouph" }, `${KIND[g]} · ${as.length}`), h("div", { class: "gal" }, as.map((a) => {
        const c = this.assetCard(a);
        if (g === "tiles" || g === "ui") { c.classList.add("wide"); const img = $("img", c); if (img) Object.assign(img.style, { aspectRatio: "auto", maxHeight: "220px" }); }
        return c;
      })));
    }
    const au = v.asset_list.find((a) => a.kind === "audio");
    if (au) wrap.append(h("div", { class: "grouph" }, `声音 · ${au.sounds.length}（点一下试听）`), h("div", { class: "gal" }, au.sounds.sort((a, b) => b.music - a.music).map((s) => this.soundCard(s))));
    return wrap;
  }

  /* ---- 关卡 */
  levelsView() {
    const v = this.v;
    if (v.levels) return h("div", { class: "levels" }, v.levels.map((l, i) => {
      const cv = h("canvas", { class: "px" }); drawMinimap(cv, l);
      const solid = l.layout.join("").split("").filter((c) => c === "o").length;
      return h("div", { class: "lvcard", style: { animation: `pop .5s ${i * 0.08}s both` } }, cv, h("div", {},
        h("h5", {}, `${i + 1}. ${l.title}`), h("div", { class: "note s" }, l.title_en),
        h("div", { class: "st" }, h("div", {}, h("b", {}, l.layout[0].length + "×" + l.layout.length), "格"), h("div", {}, h("b", {}, solid), "萤火"),
          h("div", {}, h("b", {}, (l.trace.length / 60).toFixed(1) + "s"), "机器人用时"), h("div", {}, h("b", {}, l.intro ? "有" : "—"), "开场对白")),
        h("button", { class: "btn hot", onclick: () => { this.playLevel = i; location.hash = `#/p/${this.id}/play`; } }, "▶ 看机器人通关")));
    }));
    if (v.rooms) {
      const imgs = v.review.filter((u) => /level|rooms|scene/.test(u));
      return h("div", {}, h("div", { class: "grouph" }, `${v.rooms.length} 个房间（由设计文稿 LEVEL-ROOMS 定义）`), h("div", { class: "shots" }, imgs.map((u) => h("img", { src: u }))));
    }
    return h("div", { class: "empty" }, "还没有关卡");
  }

  /* ---- 试玩 */
  playView() {
    const v = this.v;
    if (v.play_url) return this.webPlay(v);
    if (v.levels && v.side_kit) { this.player = new Replay(v, this.playLevel || 0); return this.player.el; }
    if (v.rooms && v.manifest?.env_kit) { this.player = new Tour(v); return this.player.el; }
    const shots = v.review.filter((u) => /shots|scene|title|altar|warden|shop/.test(u)).slice(0, 12);
    return h("div", {}, h("div", { class: "grouph" }, "这个题材的网页回放还没做，先看引擎里的实机截图"), h("div", { class: "shots" }, shots.map((u) => h("img", { src: u }))));
  }

  /* ---- 网页版: the real game, in the page. Watch the route bot, or play it yourself. */
  webPlay(v) {
    const frame = h("iframe", { class: "gameframe", allow: "autoplay; fullscreen; gamepad", title: v.title });
    const load = (q) => { frame.src = v.play_url + "?" + q + "&t=" + Date.now(); setTimeout(() => frame.focus(), 300); Sound.click(); };
    const btn = (label, q, hot) => h("button", { class: "btn" + (hot ? " hot" : ""), onclick: () => { $$(".playbar .btn", wrap).forEach((b) => b.classList.remove("on")); load(q); } }, label);
    const hasBot = !!(v.levels || this.studio === false);
    const wrap = h("div", { class: "webplay" },
      h("div", { class: "playbar" },
        btn("▶ 自己玩", "", true),
        v.levels ? btn("🤖 看机器人通关", "bot=1&mute=0") : null,
        v.levels ? h("select", { class: "field", onchange: (e) => load("level=" + e.target.value) }, h("option", { value: "", disabled: true, selected: true }, "从某一关开始…"), v.levels.map((l, i) => h("option", { value: i }, `${i + 1}. ${l.title}`))) : null,
        h("span", { class: "grow" }),
        h("a", { class: "btn", href: v.play_url, target: "_blank" }, "↗ 新窗口"),
        h("button", { class: "btn", onclick: () => frame.requestFullscreen?.() }, "⛶ 全屏")),
      frame,
      h("div", { class: "note s mt" }, "WASD / 方向键移动 · 空格跳 · E 交互 · Esc 暂停。点一下画面再操作。"));
    load(hasBot && !this.studio ? "bot=1" : "");
    return wrap;
  }

  /* ---- 文稿 */
  dataGrid(d, i) {
    const t = d.data?.[i];
    if (!t || !Array.isArray(t.rows) || !t.rows.every((r) => r && typeof r === "object" && !Array.isArray(r)))
      return h("pre", {}, JSON.stringify(t?.rows ?? null, null, 1));
    const show = (x) => (x === null || x === undefined ? "" : typeof x === "object" ? JSON.stringify(x) : String(x));
    const parse = (s, old) => {
      s = s.trim();
      if (s === "") return typeof old === "number" ? 0 : "";
      if (/^-?\d+(\.\d+)?$/.test(s)) return Number(s);
      if (s === "true" || s === "false") return s === "true";
      if (/^[[{]/.test(s)) { try { return JSON.parse(s); } catch { /* keep text */ } }
      return s;
    };
    let rows = t.rows.map((r) => ({ ...r })), busy = false;
    const cols = [...new Set(rows.flatMap((r) => Object.keys(r)))];
    if (!cols.length) cols.push(t.key || "id");
    const el = h("div", { class: "dgrid" });
    const dirty = () => JSON.stringify(rows) !== JSON.stringify(t.rows);
    /* Choice columns: rules in the docs (```schema enum / ref) win; otherwise a text column whose short values repeat
       (type, target, rarity, icon…) is edited with a dropdown too. New options can be typed in. */
    const rules = (this.v.column_options || {})[t.table] || {};
    const choiceCols = {};
    for (const c of cols) {
      if (c === t.key) continue;
      if (rules[c]) { choiceCols[c] = { fixed: rules[c].options, source: rules[c].source, ref: rules[c].ref }; continue; }
      const vals = t.rows.map((r) => r[c]).filter((x) => x !== undefined && x !== null && x !== "");
      if (vals.length < 3 || !vals.every((x) => typeof x === "string" && x.length <= 24 && !/\s{2}|[，。,.!?！？]/.test(x))) continue;
      const uniq = new Set(vals);
      if (uniq.size <= 12 && uniq.size <= Math.max(2, Math.ceil(vals.length * 0.6))) choiceCols[c] = { fixed: [], source: "guess" };
    }
    const optionsOf = (c) => [...new Set([...(choiceCols[c].fixed || []), ...rows.map((r) => r[c]).filter((x) => typeof x === "string" && x !== "")])];
    const choiceCell = (r, c, cls) => {
      const cur = r[c] == null ? "" : String(r[c]);
      const opts = optionsOf(c);
      const sel = h("select", { class: "dsel", title: choiceCols[c].source === "guess" ? "从这一列已有的值里选，或新建一个选项" : choiceCols[c].source === "ref" ? `引用 ${choiceCols[c].ref} 的主键` : "文稿规则里规定的选项" },
        h("option", { value: "" }, "—"), opts.map((o) => h("option", { value: o, selected: o === cur }, o)),
        choiceCols[c].source === "ref" ? "" : h("option", { value: "\u0000new" }, "＋ 新选项…"));
      sel.value = cur;
      const td = h("td", { class: cls + " choice" }, sel);
      sel.onchange = () => {
        if (sel.value !== "\u0000new") { if (sel.value !== cur) { r[c] = sel.value; draw(); } return; }
        const inp = h("input", { class: "dnew", placeholder: "新选项", value: "" });
        const done = (ok) => { const v = inp.value.trim(); if (ok && v) { r[c] = v; } draw(); };
        inp.onkeydown = (e) => { if (e.key === "Enter") { e.preventDefault(); done(true); } if (e.key === "Escape") done(false); };
        inp.onblur = () => done(true);
        td.replaceChildren(inp); inp.focus();
      };
      return td;
    };
    const draw = () => {
      const head = h("tr", {}, h("th", { class: "rn" }, "#"), cols.map((c) => h("th", { class: (c === t.key ? "key" : "") + (choiceCols[c] ? " choiceh" : ""), title: choiceCols[c] ? "下拉选择，可新建选项" : "" }, c, choiceCols[c] ? h("i", {}, " ▾") : "")), h("th", { class: "rx" }, ""));
      const body = rows.map((r, ri) => h("tr", {}, h("td", { class: "rn" }, ri + 1), cols.map((c) => {
        const orig = t.rows[ri];
        const changed = !orig || show(orig[c]) !== show(r[c]);
        const cls = (changed ? "changed" : "") + (c === t.key ? " key" : "");
        if (choiceCols[c] && (r[c] == null || typeof r[c] === "string")) return choiceCell(r, c, cls);
        return h("td", { class: cls, contenteditable: "plaintext-only", spellcheck: "false",
          onkeydown: (e) => { if (e.key === "Enter") { e.preventDefault(); e.target.blur(); } if (e.key === "Escape") { e.target.textContent = show(r[c]); e.target.blur(); } },
          onblur: (e) => { const nv = parse(e.target.textContent, r[c]); if (show(nv) !== show(r[c])) { r[c] = nv; draw(); } } }, show(r[c]));
      }), h("td", { class: "rx" }, h("button", { class: "iconbtn s", title: "删除这一行", onclick: () => { rows.splice(ri, 1); draw(); } }, "✕"))));
      const d0 = dirty();
      el.replaceChildren(
        h("div", { class: "dbar" }, h("b", {}, `数据表 ${t.table || ""}`), h("span", { class: "note s" }, `${rows.length} 行 · 主键 ${t.key} · ${t.fmt === "csv" ? "CSV" : "JSON"}`),
          h("span", { class: "grow" }),
          h("button", { class: "btn small", onclick: () => { const blank = Object.fromEntries(cols.map((c) => [c, typeof rows.at(-1)?.[c] === "number" ? 0 : ""])); blank[t.key] = `new_${rows.length + 1}`; rows.push(blank); draw(); } }, "＋ 加一行"),
          h("button", { class: "btn small", disabled: !d0, onclick: () => { rows = t.rows.map((r) => ({ ...r })); draw(); } }, "还原"),
          h("button", { class: "btn small hot", disabled: !d0 || busy, onclick: save }, busy ? "保存中…" : "保存并重建")),
        h("div", { class: "dscroll" }, h("table", {}, h("thead", {}, head), h("tbody", {}, body))));
    };
    const save = async () => {
      const keys = rows.map((r) => String(r[t.key] ?? ""));
      const dup = keys.find((k, i) => !k || keys.indexOf(k) !== i);
      if (dup !== undefined) return toast("⚠️", "主键有问题", dup ? `「${dup}」重复了` : `有一行的 ${t.key} 是空的`);
      busy = true; draw(); Sound.whoosh();
      const r = await api.post("/api/design/table", { project: this.id, path: d.path, index: i, table: t.table, rows });
      if (r.error) { busy = false; draw(); return toast("⚠️", "没能保存", r.error); }
      W.jobs[r.job] = this.id; W.mine.add(r.job);
      this.tableSaved = (ev) => { busy = false; if (ev.ok) { t.rows = rows.map((x) => ({ ...x })); } draw(); };
    };
    draw();
    return el;
  }

  docsView() {
    const v = this.v, wrap = h("div", {});
    const cv = h("canvas", { class: "const" }); wrap.append(cv);
    this.reader = h("div", { class: "reader hidden" });
    const notes = [];                       // annotations on the open doc: {quote, note, range}
    let doc = null;
    const tray = h("div", { class: "notetray" });
    const page = h("div", { class: "rpage" });
    const tip = h("div", { class: "seltip hidden" });
    const paint = () => {
      if (!window.CSS?.highlights) return;
      CSS.highlights.set("doc-note", new Highlight(...notes.map((n) => n.range)));
    };
    const drawTray = () => {
      paint();
      if (!notes.length) return tray.replaceChildren(h("span", { class: "note" }, "选中文稿里的一段文字，可以批注并交给工匠修改；数据表的格子可以直接改。"));
      tray.replaceChildren(h("div", { class: "row" }, h("b", {}, `批注 · ${notes.length}`), h("span", { class: "grow" }),
        h("button", { class: "btn small", onclick: () => { notes.length = 0; drawTray(); } }, "清空"),
        h("button", { class: "btn small hot", onclick: () => sendNotes() }, "全部交给工匠")),
        ...notes.map((n, i) => h("div", { class: "noteitem" }, h("q", {}, n.quote.length > 80 ? n.quote.slice(0, 80) + "…" : n.quote), h("span", {}, n.note),
          h("button", { class: "iconbtn s", title: "删除这条批注", onclick: () => { notes.splice(i, 1); drawTray(); } }, "✕"))));
    };
    const sendNotes = (extra) => {
      const all = extra ? [...notes, extra] : notes;
      if (!all.length) return;
      const lines = all.map((n, i) => `${i + 1}. 原文：「${n.quote}」\n   修改要求：${n.note}`);
      this.chat.ask(`请按批注修改设计文稿 ${doc.id}（${doc.path}）：\n${lines.join("\n")}\n只改批注涉及的地方，改完运行 design_lint，告诉我改了什么。`);
      toast("💬", "批注已交给工匠", `${all.length} 条 · ${doc.id}`);
      notes.length = 0; drawTray(); hideTip();
    };
    const hideTip = () => { tip.classList.add("hidden"); tip.replaceChildren(); };
    const showTip = (range) => {
      const quote = range.toString().trim(); if (!quote) return hideTip();
      const r = range.getBoundingClientRect(), box = this.reader.getBoundingClientRect();
      tip.style.left = Math.max(8, Math.min(box.width - 300, r.left - box.left + r.width / 2 - 40)) + "px";
      tip.style.top = r.bottom - box.top + this.reader.scrollTop + 8 + "px";
      const saved = range.cloneRange();
      const ask = () => {
        const ta = h("textarea", { class: "field", rows: 3, placeholder: "这段要怎么改？例如：数值改成 3、语气更克制、补一条边界情况" });
        const add = () => { const t = ta.value.trim(); if (!t) return ta.focus(); notes.push({ quote, note: t, range: saved }); drawTray(); hideTip(); getSelection().removeAllRanges(); };
        ta.onkeydown = (e) => { if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) add(); if (e.key === "Escape") hideTip(); };
        tip.replaceChildren(h("q", {}, quote.length > 60 ? quote.slice(0, 60) + "…" : quote), ta,
          h("div", { class: "row" }, h("span", { class: "note s grow" }, "⌘↵ 加入批注"),
            h("button", { class: "btn small", onclick: add }, "加入批注"),
            h("button", { class: "btn small hot", onclick: () => { const t = ta.value.trim(); if (!t) return ta.focus(); sendNotes({ quote, note: t }); } }, "直接交给工匠")));
        tip.classList.add("open"); setTimeout(() => ta.focus(), 0);
      };
      tip.classList.remove("open");
      tip.replaceChildren(h("button", { class: "btn small hot", onmousedown: (e) => e.preventDefault(), onclick: ask }, "✎ 批注"));
      tip.classList.remove("hidden");
    };
    page.addEventListener("mouseup", () => setTimeout(() => {
      const s = getSelection();
      if (!s.rangeCount || s.isCollapsed || !page.contains(s.anchorNode) || s.anchorNode.parentElement?.closest(".dgrid")) return tip.classList.contains("open") ? null : hideTip();
      showTip(s.getRangeAt(0));
    }, 0));
    const bar = h("div", { class: "rbar" });
    const edit = async () => {
      const r = await api.get(`/api/design/raw?project=${encodeURIComponent(this.id)}&path=${encodeURIComponent(doc.path)}`);
      if (r.error) return toast("⚠️", "打不开文稿", r.error);
      const ta = h("textarea", { class: "field rawedit", spellcheck: "false", value: r.text });
      ta.value = r.text;
      const dirty = () => ta.value !== r.text;
      const leave = () => { if (dirty() && !confirm("放弃这次修改？")) return; open(doc); };
      const save = async (btn) => {
        if (!dirty()) return open(doc);
        btn.disabled = true;
        const j = await api.post("/api/design/doc", { project: this.id, path: doc.path, text: ta.value });
        if (j.error) { btn.disabled = false; return toast("⚠️", "没能保存", j.error); }
        W.jobs[j.job] = this.id; W.mine.add(j.job);
        toast("📄", "文稿已保存，交给工匠", "工匠会对比前后版本，把需要开发的改动做出来");
        doc.body = ta.value.replace(/^---\n[\s\S]*?\n---\n/, ""); open(doc);
      };
      ta.onkeydown = (e) => { if (e.key === "s" && (e.metaKey || e.ctrlKey)) { e.preventDefault(); save(saveBtn); } };
      const saveBtn = h("button", { class: "btn small hot", onclick: (e) => save(e.currentTarget) }, "保存并交给工匠");
      bar.replaceChildren(h("b", {}, "编辑整份文稿"), h("span", { class: "note s grow" }, `${doc.path} · Markdown，含开头的 front matter 和数据表 · ⌘S 保存`),
        h("button", { class: "btn small", onclick: leave }, "取消"), saveBtn);
      tray.classList.add("hidden"); hideTip();
      page.replaceChildren(ta);
      ta.focus();
    };
    const open = this.openDoc = (d) => {
      doc = d; notes.length = 0; hideTip();
      tray.classList.remove("hidden");
      bar.replaceChildren(h("b", {}, d.title || d.id), h("span", { class: "note s grow" }, "选中文字可批注；数据表格子可直接改"),
        h("button", { class: "btn small", title: "整份文稿进入编辑；保存后工匠会对比前后版本，开发涉及的改动", onclick: edit }, "✎ 编辑整份文稿"));
      this.reader.classList.remove("hidden");
      page.innerHTML = `<div class="rmeta">${esc(d.id)} · ${esc(d.type || "")} · ${esc(d.status || "")} · ${esc(d.path || "")}</div>` + md(d.body, { data: true });
      $$(".dslot", page).forEach((el, i) => el.replaceWith(dataGrid(d, i)));
      drawTray();
      this.reader.scrollIntoView({ behavior: "smooth", block: "nearest" }); Sound.click();
    };
    const dataGrid = (d, i) => this.dataGrid(d, i);
    this.reader.append(h("div", { class: "rhead" }, bar, tray), page, tip);
    wrap.append(h("div", { class: "doclist" }, v.design.map((d) => h("button", { class: "doc", onclick: () => open(d) }, h("b", {}, d.title || d.id), h("span", {}, `${d.id} · ${d.type || ""} · ${d.links.length} 个链接` + (d.tables?.length ? ` · ${d.tables.length} 张表` : ""))))), this.reader);
    requestAnimationFrame(() => constellation(cv, v.design, open));
    if (Library.openAfter) { const d = v.design.find((x) => x.path === Library.openAfter); Library.openAfter = null; if (d) setTimeout(() => open(d), 60); }
    return wrap;
  }

  /* ---- 验收 */
  qaView() { this.qaEl = h("div", {}); this.drawSeals(); return h("div", {}, this.qaEl, this.releaseView()); }
  drawSeals() {
    if (!this.qaEl) return;
    const order = ["资产", "数据引用", "设计文档", "设计审查", "剧情对白", "关卡", "数值", "引擎运行", "测试与试玩"];
    const gs = order.map((n) => this.gates[n] || { gate: n });
    const ok = gs.filter((g) => g.ok).length, all = gs.every((g) => g.ok);
    const open = this.openGate;
    const seal = (g, i) => h("button", { class: "seal " + (g.run ? "run" : g.skipped ? "ok skip" : g.ok ? "ok" : g.ok === false ? "no" : "") + (open === g.gate ? " open" : ""),
      style: { animationDelay: i * 0.1 + "s" }, title: "展开看验收标准和过程", onclick: () => { Sound.click(); this.openGate = open === g.gate ? null : g.gate; this.drawSeals(); } },
      h("div", { class: "wax", style: { animationDelay: i * 0.12 + "s" } }, g.skipped ? "免" : g.ok ? "印" : g.ok === false ? "✕" : i + 1), h("b", {}, g.gate),
      h("span", {}, g.skipped ? "这款游戏没有这一项，免检" : g.detail || (g.run ? "检查中…" : "等待验收")), h("i", { class: "more" }, open === g.gate ? "收起 ▴" : "标准与过程 ▾"));
    const panel = (g) => {
      const items = g.items || [], bad = items.filter((x) => !x.ok);
      return h("div", { class: "gatepanel" },
        h("div", { class: "gp-hd" }, h("b", {}, g.gate), h("span", { class: "tag" + (g.ok ? " ok" : g.ok === false ? " no" : "") }, g.skipped ? "免检" : g.ok ? "通过" : g.ok === false ? "未通过" : "未验收"),
          g.seconds != null ? h("span", { class: "note" }, `用时 ${g.seconds} 秒`) : null),
        h("div", { class: "gp-cols" },
          h("div", {}, h("h5", {}, "验收标准"), h("ul", {}, (g.criteria || []).map((c) => h("li", {}, c)))),
          h("div", {}, h("h5", {}, "验收过程"), h("ol", {}, (g.process || []).map((c) => h("li", {}, c))))),
        h("h5", {}, "结论"), h("p", { class: "gp-detail" }, g.detail || "还没跑过这一关"),
        items.length ? h("div", {}, h("h5", {}, `逐项结果 · ${items.length - bad.length}/${items.length} 通过`),
          h("div", { class: "gp-items" }, [...bad, ...items.filter((x) => x.ok)].map((x) => h("div", { class: "gp-item" + (x.ok ? "" : " no") },
            h("i", {}, x.ok ? "✓" : "✕"), h("b", {}, x.check), x.detail ? h("span", {}, x.detail) : null)))) : null);
    };
    const grid = gs.map(seal), idx = gs.findIndex((g) => g.gate === open);
    if (idx >= 0) grid.splice(Math.min(gs.length, (Math.floor(idx / 4) + 1) * 4), 0, panel(gs[idx]));
    this.qaEl.replaceChildren(
      h("div", { class: "verdict" + (all ? "" : " no") }, all ? (gs.some((g) => g.skipped) ? `🏵️ ${gs.filter((g) => !g.skipped).length} 道关通过，${gs.filter((g) => g.skipped).length} 道免检，可以交付` : `🏵️ ${gs.length} 道关全部通过，可以交付`) : `${ok} / ${gs.length} 道关通过`),
      h("div", { class: "sealgrid" }, grid));
  }
}

/* ================================================================ craftsman chat */
class Chat {
  constructor(pv) {
    this.pv = pv;
    this.msgs = h("div", { class: "msgs" });
    const pro = pv.studio;
    this.input = h("textarea", { placeholder: pro ? "说说你的想法、要的资产或下一个功能。Shift+Enter 换行" : "想改哪里？说一句就行。例如：主角换成蓝色头发", onkeydown: (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); this.send(); } } });
    const avatar = h("canvas", { class: "px", width: 40, height: 40 });
    this.sugg = h("div", { class: "sugg" });
    this.el = h("div", { class: "panel chat" },
      h("div", { class: "hd" }, avatar, h("div", { class: "grow" }, h("b", {}, pro ? "工匠 · 开发搭档" : "工匠"), h("span", {}, pro ? "你定玩法，我出美术、写文稿和代码，每步都验证" : "说出你想改的地方，我来动手，改完再验收一遍")),
        h("button", { class: "iconbtn small", title: "改动历史：每轮对话一个快照，可看差异、一键回滚", onclick: () => History.open(this.pv) }, "🕘"),
        this.memBtn = h("button", { class: "iconbtn small mem", title: "项目记忆：所有会话共用的偏好、教训、决定和约定，工匠每轮都会读", onclick: () => Memory.open(this.pv) }, "🧠"),
        this.engine = h("button", { class: "engine mini" + (Engine.s?.backend === "opencode" ? " oc" : ""), title: "换模型", onclick: () => Settings.open() }, h("i", { class: "dot" }), h("span", {}, engineLabel(true)))),
      this.convBar = h("div", { class: "convbar" }), this.decEl = h("div", { class: "decstrip" }),
      this.msgs, this.sugg, this.bindRow = h("div", { class: "bindrow" }), h("div", { class: "compose" }, this.input,
        this.stopBtn = h("button", { class: "stop", title: "让工匠停下", onclick: () => this.stop() }, "■"),
        h("button", { onclick: () => this.send(), title: "发送" }, "➤")));
    Engine.views.add(this);
    loadImg(`/files/${pv.id}/assets/keeper/keeper.png`).catch(() => null);
    this.avatar(avatar);
    this.say("sys", "工匠在炉边等你");
    if (pro) this.say("ai", `《${pv.v.title}》的工作台搭好了：${pv.v.platform === "web" ? "网页版（浏览器里直接玩）" : "Godot 工程"}、共用核心、空白文稿和任务看板都在。\n先跟我说说玩法：玩家按什么、为了什么、怕什么？我会把它写成文稿，再一项项做出来。`);
    else this.say("ai", pv.v ? `《${pv.v.title}》在这儿了。想改角色、关卡、数值、对白，直接告诉我。` : "炉子正热着，做好后可以在这儿让我改任何地方。");
    this.renderSugg();
    this.cur = null;
    this.seen = new Set(); this.conv = null; this.module = null; this.convs = [];
    this.greet = [...this.msgs.childNodes];
    this.drawBind();
    this.initConvs();
    this.decisions = []; this.loadDecisions();
  }
  /* ---- 待你决定: open decisions from the ledger, above the chat; hidden while there are none */
  async loadDecisions() {
    const [r, m] = await Promise.all([api.get(`/api/decisions/${this.pv.id}`), api.get(`/api/memory/${this.pv.id}`)]);
    if (!r.error) { this.decisions = r.pending || []; this.drawDecisions(); }
    if (!m.error && this.memBtn) { const over = m.stats?.over; this.memBtn.classList.toggle("warn", !!over); this.memBtn.title = over ? "项目记忆该整理了：较早的几条这轮没带上。点开整理" : "项目记忆：所有会话共用的偏好、教训、决定和约定，工匠每轮都会读"; }
  }
  drawDecisions() { this.decEl.replaceChildren(...Decisions.strip(this, this.decisions)); this.decEl.classList.toggle("on", this.decisions.length > 0); }
  /* ---- conversations: several per project, each with its own context; the project memory is shared */
  async initConvs() {
    const r = await api.get(`/api/chats/${this.pv.id}`);
    if (r.error) return;
    this.convs = r.chats || []; this.running = r.running;
    const want = localStorage.getItem("studio.conv." + this.pv.id);
    const c = this.convs.find((x) => x.id === want) || this.convs[0];
    if (c) await this.openConv(c.id, true);
  }
  async openConv(id, first) {
    const r = await api.get(`/api/chats/${this.pv.id}/${id}`);
    if (r.error) return toast("⚠️", "打不开这个会话", r.error);
    this.conv = id; this.module = r.conv.module || null;
    localStorage.setItem("studio.conv." + this.pv.id, id);
    const i = this.convs.findIndex((x) => x.id === id); if (i >= 0) this.convs[i] = r.conv; else this.convs.unshift(r.conv);
    this.typing?.remove(); this.typing = null; this.lastTool = null;
    this.msgs.replaceChildren(...this.greet.map((n) => n.cloneNode(true)));
    this.seen = new Set();
    for (const ev of r.events) this.onEvent(ev, true);
    if (r.events.length) this.msgs.append(h("div", { class: "sessionline" }, h("span", {}, `以上是「${r.conv.title}」的记录 · 工匠记得这个会话的上下文`)));
    if (this.running === id) { this.setRunning(true); this.typing = h("div", { class: "typing" }, h("i"), h("i"), h("i")); this.msgs.append(this.typing); }
    this.msgs.scrollTop = 1e9;
    this.drawConv(); this.drawBind();
    if (!first) Sound.click();
  }
  drawConv() {
    const c = this.convs.find((x) => x.id === this.conv);
    const mod = (id) => (this.pv.mods?.modules || []).find((m) => m.id === id);
    this.convBar.replaceChildren(
      h("button", { class: "convsel", title: "切换会话", onclick: (e) => this.convMenu(e.currentTarget) }, h("span", { class: "ci" }, "💬"), h("b", {}, c ? c.title : "会话"), h("i", {}, `${this.convs.length} 个会话 ▾`)),
      h("button", { class: "btn small", title: "新会话：从头开始一段新的上下文（项目文件和项目记忆都在）。对话越长每轮越贵，换个话题时开新会话更省", onclick: () => this.newSession() }, "＋ 新会话"));
    void mod;
  }
  convMenu(anchor) {
    document.querySelector(".convmenu")?.remove();
    const ago = (t) => { const d = (Date.now() / 1000 - t) / 60; return d < 1 ? "刚刚" : d < 60 ? `${Math.round(d)} 分钟前` : d < 1440 ? `${Math.round(d / 60)} 小时前` : `${Math.round(d / 1440)} 天前`; };
    const mods = Object.fromEntries((this.pv.mods?.modules || []).map((m) => [m.id, m]));
    const menu = h("div", { class: "convmenu" },
      h("div", { class: "cmhd" }, h("b", {}, "会话"), h("span", {}, "每个会话有自己的上下文；项目记忆所有会话共用")),
      ...this.convs.map((c) => h("div", { class: "cmrow" + (c.id === this.conv ? " on" : "") },
        h("button", { class: "cmopen", onclick: () => { menu.remove(); if (c.id !== this.conv) this.openConv(c.id); } },
          h("b", {}, c.title), h("span", {}, [ago(c.updated), `${c.turns || 0} 轮`, c.module && mods[c.module] ? `${mods[c.module].icon} ${mods[c.module].name}` : "", this.running === c.id ? "进行中" : ""].filter(Boolean).join(" · "))),
        h("button", { class: "iconbtn s", title: "重命名", onclick: async () => {
          const t = prompt("会话名称", c.title); if (!t || !t.trim()) return;
          const r = await api.post("/api/chats/rename", { project: this.pv.id, id: c.id, title: t.trim() });
          if (r.error) return toast("⚠️", "没能改名", r.error);
          Object.assign(c, r.conv); menu.remove(); this.drawConv();
        } }, "✎"),
        h("button", { class: "iconbtn s", title: "删除会话（记录移到回收站，项目文件不变）", onclick: async () => {
          if (!confirm(`删除会话「${c.title}」？对话记录会移到回收站，项目文件和项目记忆不受影响。`)) return;
          const r = await api.post("/api/chats/delete", { project: this.pv.id, id: c.id });
          if (r.error) return toast("⚠️", "没能删除", r.error);
          this.convs = this.convs.filter((x) => x.id !== c.id); menu.remove();
          if (c.id === this.conv) { if (this.convs.length) this.openConv(this.convs[0].id); else this.newSession(); } else this.drawConv();
        } }, "🗑"))));
    const r = anchor.getBoundingClientRect();
    menu.style.left = Math.max(8, Math.min(innerWidth - 340, r.left)) + "px"; menu.style.top = r.bottom + 6 + "px";
    document.body.append(menu);
    setTimeout(() => addEventListener("pointerdown", function off(e) { if (!menu.contains(e.target)) { menu.remove(); removeEventListener("pointerdown", off); } }), 0);
  }
  /* ---- module binding: the next turns land in this module; the craftsman questions asks that don't fit it */
  drawBind() {
    const m = (this.pv.mods?.modules || []).find((x) => x.id === this.module);
    this.bindRow.replaceChildren(...[this.module
      ? h("span", { class: "bindchip on", title: "这个会话绑定了模块：工匠会按这个模块设计并把产出放进去；需求和模块不匹配时会先提出来" },
        h("span", {}, `${m?.icon || "🔗"} 绑定：${m?.name || this.module}`), h("button", { title: "解除绑定", onclick: () => this.bind(null) }, "✕"))
      : h("button", { class: "bindchip", title: "把对话绑定到一个模块：产出按这个模块设计并落盘", onclick: (e) => this.bindMenu(e.currentTarget) }, "🔗 绑定模块"),
      this.module ? h("button", { class: "bindchip ghost", onclick: (e) => this.bindMenu(e.currentTarget) }, "换一个") : null].filter(Boolean));
  }
  async bindMenu(anchor) {
    document.querySelector(".convmenu")?.remove();
    const o = this.pv.mods || await this.pv.loadMods();
    if (!o) return;
    const en = o.modules.filter((m) => o.enabled.includes(m.id)), off = o.modules.filter((m) => !o.enabled.includes(m.id));
    const row = (m) => h("button", { class: "cmopen" + (m.id === this.module ? " on" : ""), onclick: () => { menu.remove(); this.bind(m.id); } }, h("b", {}, `${m.icon} ${m.name}`), h("span", {}, m.desc));
    const menu = h("div", { class: "convmenu bindmenu" }, h("div", { class: "cmhd" }, h("b", {}, "绑定模块"), h("span", {}, "这个会话之后的需求都按所选模块设计、落盘")),
      ...en.map(row), off.length ? h("div", { class: "cmsub" }, "未启用的模块（绑定后自动启用）") : null, ...off.map(row));
    const r = anchor.getBoundingClientRect();
    menu.style.left = Math.max(8, Math.min(innerWidth - 340, r.left)) + "px"; menu.style.bottom = innerHeight - r.top + 6 + "px";
    document.body.append(menu);
    setTimeout(() => addEventListener("pointerdown", function off(e) { if (!menu.contains(e.target)) { menu.remove(); removeEventListener("pointerdown", off); } }), 0);
  }
  async bind(id) {
    this.module = id; this.drawBind(); Sound.click();
    if (id && this.pv.mods && !this.pv.mods.enabled.includes(id)) { await api.post("/api/modules/enable", { project: this.pv.id, module: id, on: true }); await this.pv.loadMods(); if (this.pv.cur === "modules") this.pv.tab("modules", true); }
    if (this.conv) api.post("/api/chats/bind", { project: this.pv.id, id: this.conv, module: id });
    if (id) this.input.focus();
  }
  avatar(cv) {
    // the craftsman: the project's hero sprite if there is one, else a little flame
    const v = this.pv.v, hero = v?.asset_list?.find((a) => a.kind === "character" && a.sprite);
    if (hero) { const c = spriteCanvas(hero.sprite, 40); c.className = "px"; c.style.cssText = "width:40px;height:40px;border-radius:12px;background:radial-gradient(circle at 50% 80%, rgba(247,118,34,.5), rgba(15,11,25,.4))"; cv.replaceWith(c); }
  }
  renderSugg() { const g = this.pv.v?.genre; this.sugg.replaceChildren(...(SUGGEST[g] || SUGGEST.platformer).slice(0, 4).map((s) => h("button", { class: "chip", onclick: () => { this.input.value = s; this.input.focus(); } }, s))); }
  say(who, text, rich) {
    const m = h("div", { class: "msg " + who + (rich && this.pv.studio ? " md" : "") });
    if (rich && this.pv.studio) m.innerHTML = md(text.replace(/(?:\/[^\s`]*?)?projects\/[a-z0-9_]+\/([^\s`)]+)/g, "$1")); else m.textContent = text;
    this.msgs.append(m); this.msgs.scrollTop = 1e9; return m;
  }
  ask(t) { this.input.value = t; this.send(); }
  async send() {
    const t = this.input.value.trim(); if (!t) return;
    if (!this.pv.v) { this.say("sys", "项目还没做好，稍等"); return; }
    this.input.value = ""; this.say("me", t); this.lastSent = t; Sound.click();
    this.typing = h("div", { class: "typing" }, h("i"), h("i"), h("i")); this.msgs.append(this.typing); this.msgs.scrollTop = 1e9;
    const r = await api.post("/api/agent", { project: this.pv.id, message: t, conv: this.conv, module: this.module || "" });
    W.jobs[r.job] = this.pv.id; W.mine.add(r.job);
    if (r.closed?.length) { this.decisions = this.decisions.filter((d) => !r.closed.includes(d.id)); this.drawDecisions(); toast("✅", `${r.closed.join("、")} 已答复`, "工匠会按你的答复去做"); }
    if (r.receipt) this.say("sys", r.receipt); else if (W.busy && W.busy !== r.job) this.say("sys", "前面还有活儿，排队中…");
  }
  async newSession(module) {
    Sound.click();
    const r = await api.post("/api/chats/new", { project: this.pv.id, module: module || null });
    if (r.error) return toast("⚠️", "没能开新会话", r.error);
    this.convs.unshift(r.conv);
    await this.openConv(r.conv.id);
    this.msgs.append(h("div", { class: "sessionline" }, h("span", {}, "新会话 · 工匠从这里重新开始；项目文件和项目记忆都在")));
    this.input.focus();
  }
  async stop() { Sound.click(); const r = await api.post("/api/agent/stop", {}); if (!r.stopped) this.say("sys", "工匠现在没在干活"); }
  setRunning(on) { this.stopBtn.classList.toggle("on", !!on); }
  onEvent(ev, quiet) {
    if (ev.conv) {
      if (ev.type === "agent_start") this.running = ev.conv;
      if (ev.type === "agent_done" && this.running === ev.conv) this.running = null;
      if (ev.conv !== this.conv) {
        if (!quiet && ev.type === "agent_done") { const c = this.convs.find((x) => x.id === ev.conv); if (c) toast("💬", `会话「${c.title}」这一轮做完了`, "在会话列表里切过去看"); }
        return;
      }
      const c = this.convs.find((x) => x.id === ev.conv);
      if (c && ev.type === "agent_start" && !quiet) { c.updated = Date.now() / 1000; c.turns = (c.turns || 0) + 1; if (c.title === "新会话" && ev.message) { c.title = ev.message.replace(/\s+/g, " ").slice(0, 24); this.drawConv(); } }
    }
    if (ev.seq) { if (this.seen.has(ev.seq)) return; this.seen.add(ev.seq); }
    const stopTyping = () => { this.typing?.remove(); this.typing = null; };
    switch (ev.type) {
      case "agent_start":
        if (ev.message && (quiet || ev.message !== this.lastSent)) this.say("me", ev.message);
        if (ev.module) { const m = (this.pv.mods?.modules || []).find((x) => x.id === ev.module); this.msgs.append(h("div", { class: "bindnote" }, `🔗 按「${m ? m.icon + " " + m.name : ev.module}」模块来做`)); }
        if (!ev.message) this.say("sys", "工匠开始按你的描述定制");
        if (ev.backend === "opencode") this.say("sys", "OpenCode · " + shortModel(ev.model));
        this.setRunning(!quiet);
        if (!quiet && !this.typing) { this.typing = h("div", { class: "typing" }, h("i"), h("i"), h("i")); this.msgs.append(this.typing); this.msgs.scrollTop = 1e9; }
        break;
      case "agent_text": stopTyping(); this.say("ai", ev.text, true); if (!quiet) Sound.tone(880, 0.05, "triangle", 0.03); break;
      case "agent_image": {
        stopTyping();
        const row = h("div", { class: "msg pics" }, ev.urls.map((u) => pic(u)));
        this.msgs.append(row); this.msgs.scrollTop = 1e9;
        this.pv.addImages?.(ev.urls, quiet);
        if (!quiet) { Sound.chime?.(); setTimeout(() => row.isConnected && burstAt(row, 24, [PAL.fly, PAL.sky]), 60); }
        break;
      }
      case "agent_tool": {
        stopTyping();
        const nice = { godot_screenshot: "截图", godot_test: "跑测试", godot_run: "试运行", voxel_render: "做道具", vfx_render: "做特效", ui_render: "做界面", lowpoly_render: "做 3D 模型", toon_render: "做卡通模型", design_export: "导出数据", godot_import: "导入资源", Bash: "运行", project_build: "构建", qa_report: "验收", char_render: "画角色", platformer_levels: "搭关卡", Edit: "改文件", Write: "写文件", Read: "翻阅", Grep: "查找", Glob: "查找", sfx_render: "做音效", music_render: "写曲子", design_lint: "检查文稿", movement_check: "测手感" }[ev.name] || ev.name;
        this.lastToolKey = (ev.file || "") + " " + ev.name;
        const t = h("div", { class: "tool" }, h("span", { class: "hm" }, "🔨"), nice, h("code", {}, ev.file ? ev.file.replace(/^projects\/[^/]+\//, "") : toolArg(ev))); this.msgs.append(t); this.msgs.scrollTop = 1e9; this.lastTool = t;
        this.typing = h("div", { class: "typing" }, h("i"), h("i"), h("i")); this.msgs.append(this.typing);
        break;
      }
      case "agent_result":
        if (this.lastTool) { this.lastTool.classList.add("done"); $(".hm", this.lastTool).textContent = ev.ok ? "✓" : "!"; }
        // docs and the task board update live while the craftsman works
        if (!quiet && this.pv.studio && /design\/|project_build|design_export|qa_report/.test(this.lastToolKey || "")) { clearTimeout(this.rt); this.rt = setTimeout(() => this.pv.refresh(), 400); }
        break;
      case "snapshot": {
        if (!ev.changed) break;
        const row = h("div", { class: "snapline" }, h("span", {}, "📸 已存快照"),
          h("button", { onclick: () => History.open(this.pv, ev.id) }, "看改动"),
          ev.before ? h("button", { onclick: () => History.rollback(this.pv, ev.before, "撤回这一轮的全部改动？当前状态会先存成快照，随时能再回来。") }, "↶ 撤回这一轮") : null);
        this.msgs.append(row); this.msgs.scrollTop = 1e9;
        break;
      }
      case "library_offer": stopTyping(); this.msgs.append(Library.offerCard(this.pv, ev.offer)); this.msgs.scrollTop = 1e9; if (!quiet) Sound.chime?.(); break;
      case "rolled_back": this.msgs.append(h("div", { class: "sessionline" }, h("span", {}, `↶ 已回到快照 ${ev.id.slice(0, 7)}，正在重新构建`))); this.msgs.scrollTop = 1e9; break;
      case "agent_done": stopTyping(); this.setRunning(false); if (ev.stopped) this.say("sys", "工匠停下了"); else if (ev.error) this.say("sys", "工匠这次没做完"); else { this.say("sys", `完成 · ${ev.turns || "?"} 步${usageLine(ev)}`); if (!quiet) { Sound.chord(67); burstAt(this.el, 40); } } this.pv.refresh(); if (!quiet) this.loadDecisions(); break;
    }
  }
}

/* ================================================================ 素材库: assets kept across projects
   Two ways to browse: by asset type (图片 / 动画 / 模型 / 音效 / 音乐) and by use (角色 / 怪物 / 场景 …). Items come in
   from the craftsman's "add to library?" cards, or from the asset workbench; any item can be copied into a project. */
const Library = {
  by: localStorage.getItem("studio.lib.by") || "type", tab: "assets", sort: "new", starOnly: false,
  cat: "", q: "",
  el() {
    const wrap = h("div", { class: "view libview" });
    Library.load(wrap);
    return wrap;
  },
  async load(wrap) {
    const [o, dd, bp] = await Promise.all([api.get("/api/library"), api.get("/api/library/docs"), api.get("/api/blueprints")]);
    Library.o = o; o.docs = dd.projects || []; Library.nbp = (bp.blueprints || []).length;
    if (Library.tab === "blueprints") return Blueprints.render(wrap, o, bp);
    const tabs = Library.tab === "docs" ? "docs" : "assets";
    const grid = h("div", { class: "libgrid" }), side = h("div", { class: "libside" });
    const search = h("input", { class: "field", placeholder: tabs === "docs" ? "按文稿标题、编号搜索" : "按名称、资产名或标签搜索", value: Library.q, oninput: (e) => { Library.q = e.target.value.trim().toLowerCase(); draw(); } });
    const sort = h("select", { class: "field", onchange: (e) => { Library.sort = e.target.value; draw(); } },
      [["new", "最新入库"], ["name", "按名称"], ["used", "用得最多"]].map(([k, n]) => h("option", { value: k, selected: (Library.sort || "new") === k }, n)));
    const projTitle = Object.fromEntries(o.projects.map((p) => [p.id, p.title]));
    const facets = { type: ["按类型", o.types, (m) => m.type], scene: ["按场景", o.scenes, (m) => m.scene],
      project: ["按项目", Object.fromEntries([...new Set(o.items.map((m) => m.source.project))].map((p) => [p, projTitle[p] || p])), (m) => m.source.project] };
    const drawDocs = () => {
      const q = Library.q, ps = o.docs.map((p) => ({ ...p, docs: p.docs.filter((d) => !q || (d.title + " " + d.id + " " + p.title).toLowerCase().includes(q)) })).filter((p) => p.docs.length);
      const total = o.docs.reduce((n, p) => n + p.docs.length, 0);
      side.replaceChildren(h("button", { class: "libcat" + (Library.cat ? "" : " on"), onclick: () => { Library.cat = ""; draw(); } }, h("span", {}, "全部项目"), h("b", {}, total)),
        ...o.docs.map((p) => h("button", { class: "libcat" + (Library.cat === p.project ? " on" : ""), onclick: () => { Library.cat = p.project; Sound.click(); draw(); } }, h("span", {}, p.title), h("b", {}, p.docs.length))));
      const shown = ps.filter((p) => !Library.cat || p.project === Library.cat);
      grid.className = "libdocs";
      grid.replaceChildren(...(shown.length ? shown.map((p) => h("div", { class: "libdocproj" }, h("div", { class: "grouph" }, `${p.title} · ${p.docs.length} 篇`),
        h("div", { class: "doclist" }, p.docs.map((d) => h("div", { class: "doc" },
          h("b", {}, d.title), h("span", {}, `${d.id} · ${d.type || "note"} · ${d.status || "—"}${d.tables ? ` · ${d.tables} 张表` : ""} · ${d.updated}`),
          h("div", { class: "row" },
            h("button", { class: "btn small", onclick: () => { location.hash = `#/p/${p.project}/docs`; Library.openAfter = d.path; } }, "打开"),
            h("button", { class: "btn small ghost", title: "把这篇文稿复制到另一个项目，当作起点", onclick: () => Library.copyDoc(p.project, d) }, "复制到项目…")))))))
        : [h("div", { class: "empty compact" }, "没有找到文稿")]));
    };
    const draw = () => {
      if (tabs === "docs") return drawDocs();
      grid.className = "libgrid";
      const by = facets[Library.by] ? Library.by : "type", [, cats, keyOf] = facets[by];
      const match = (m) => (!Library.q || (m.name + " " + m.asset + " " + (m.tags || []).join(" ") + " " + m.source.project).toLowerCase().includes(Library.q)) && (!Library.starOnly || m.star);
      const pool = o.items.filter(match);
      const order = { new: (a, b) => (b.created || "").localeCompare(a.created || ""), name: (a, b) => a.name.localeCompare(b.name, "zh"), used: (a, b) => (b.used_in?.length || 0) - (a.used_in?.length || 0) }[Library.sort || "new"];
      const shown = pool.filter((m) => !Library.cat || keyOf(m) === Library.cat).sort(order);
      side.replaceChildren(
        h("div", { class: "seg three" }, Object.entries(facets).map(([k, [n]]) =>
          h("button", { class: by === k ? "on" : "", onclick: () => { Library.by = k; Library.cat = ""; localStorage.setItem("studio.lib.by", k); Sound.click(); draw(); } }, n))),
        h("button", { class: "libcat" + (Library.cat ? "" : " on"), onclick: () => { Library.cat = ""; draw(); } }, h("span", {}, "全部"), h("b", {}, pool.length)),
        ...Object.entries(cats).map(([k, n]) => {
          const c = pool.filter((m) => keyOf(m) === k).length;
          return h("button", { class: "libcat" + (Library.cat === k ? " on" : "") + (c ? "" : " zero"), onclick: () => { Library.cat = k; Sound.click(); draw(); } }, h("span", {}, n), h("b", {}, c));
        }),
        h("label", { class: "libstar" }, h("input", { type: "checkbox", checked: !!Library.starOnly, onchange: (e) => { Library.starOnly = e.target.checked; draw(); } }), "只看收藏 ★"));
      grid.replaceChildren(...(shown.length ? shown.map((m) => Library.card(m, () => Library.load(wrap))) :
        [h("div", { class: "empty compact" }, h("div", {}, h("b", {}, o.items.length ? "这一类还没有资产" : "素材库还空着"),
          o.items.length ? "换个分类或搜索词看看" : "工匠做出新素材后，会在对话里问你要不要入库；素材工作台里也可以手动入库。"))]));
    };
    const ndocs = o.docs.reduce((n, p) => n + p.docs.length, 0);
    wrap.replaceChildren(
      h("div", { class: "phead" }, h("button", { class: "iconbtn back", title: "回货架", onclick: () => (location.hash = "#/") }, "←"),
        h("div", {}, h("h1", {}, "素材库", h("small", {}, "Library")), h("p", {}, `${o.items.length} 件资产、${ndocs} 篇文稿，所有项目共用。工匠做的新素材经你确认后存到这里，可以取用到任何项目。`))),
      Library.tabsBar(wrap, tabs, o.items.length, ndocs),
      h("div", { class: "libbody" }, side, h("div", {}, h("div", { class: "toolbar" }, search, tabs === "assets" ? sort : null), grid)));
    draw();
  },
  tabsBar(wrap, cur, nItems, nDocs) {
    return h("div", { class: "tabs libtabs" }, [["assets", "资产", nItems], ["docs", "文稿", nDocs], ["blueprints", "📐 设计图纸", Library.nbp ?? ""]].map(([k, n, c]) =>
      h("button", { class: cur === k ? "on" : "", onclick: () => { Library.tab = k; Library.cat = ""; Library.q = ""; Sound.click(); history.replaceState(null, "", k === "blueprints" ? "#/library/blueprints" : "#/library"); Library.load(wrap); } }, n, h("span", { class: "n" }, c))));
  },
  async copyDoc(project, d) {
    const o = Library.o;
    const to = h("select", { class: "field" }, o.projects.filter((p) => p.id !== project).map((p) => h("option", { value: p.id }, `${p.title} · ${p.id}`)));
    const { close, body } = Sheet.open(`复制「${d.title}」`, `${project}/${d.path} → 另一个项目的同一位置；目标项目已有同名文稿时不会覆盖`);
    body.append(h("div", { class: "row" }, to, h("button", { class: "btn hot", onclick: async () => {
      const r = await api.post("/api/library/doc_copy", { project, path: d.path, to: to.value });
      if (r.error) return toast("⚠️", "没能复制", r.error);
      toast("📄", "已复制", `${r.project}/${r.copied}`); close();
    } }, "复制")));
  },
  media(m, big) {
    const u = m.preview_url;
    if (!u) return h("div", { class: "libthumb empty" }, "无预览");
    if (/\.(wav|mp3|ogg)$/.test(u)) return h("div", { class: "libthumb audio" }, h("span", {}, m.type === "music" ? "♫" : "♪"), big ? h("audio", { controls: true, src: u }) : null);
    return h("div", { class: "libthumb" }, h("img", { class: "px", src: u, loading: "lazy" }));
  },
  card(m, reload) {
    const star = h("span", { class: "libstarbtn" + (m.star ? " on" : ""), title: m.star ? "取消收藏" : "收藏", onclick: async (e) => {
      e.stopPropagation(); const r = await api.post("/api/library/update", { id: m.id, star: !m.star }); if (!r.error) { m.star = r.item.star; star.classList.toggle("on", m.star); Sound.click(); } } }, "★");
    return h("button", { class: "libcard", onclick: () => Library.detail(m, reload) }, star,
      Library.media(m), h("div", { class: "t" }, m.name), h("div", { class: "tagrow" }, h("span", { class: "tag" }, m.type_label), h("span", { class: "tag" }, m.scene_label)),
      h("small", { class: "note s" }, `${m.asset} · 来自 ${m.source.project}`));
  },
  detail(m, reload) {
    const o = Library.o;
    const name = h("input", { class: "field", value: m.name });
    const type = h("select", { class: "field" }, Object.entries(o.types).map(([k, n]) => h("option", { value: k, selected: k === m.type }, n)));
    const scene = h("select", { class: "field" }, Object.entries(o.scenes).map(([k, n]) => h("option", { value: k, selected: k === m.scene }, n)));
    const tags = h("input", { class: "field", value: (m.tags || []).join("，"), placeholder: "标签，用逗号分开" });
    const proj = h("select", { class: "field" }, o.projects.map((p) => h("option", { value: p.id, selected: p.id === P?.id }, `${p.title} · ${p.id}`)));
    const { close, body } = Sheet.open(m.name, `${m.asset} · ${m.type_label} · ${m.scene_label}${m.recipe ? " · 带配方，可在素材工作台继续调" : ""}`);
    body.append(
      h("div", { class: "libdetail" }, Library.media(m, true),
        h("div", { class: "libform" },
          h("label", {}, "名称"), name, h("label", {}, "资产类型"), type, h("label", {}, "应用场景"), scene, h("label", {}, "标签"), tags,
          h("div", { class: "row end" },
            h("button", { class: "btn small ghost", onclick: async () => {
              if (!confirm(`把「${m.name}」移出素材库？文件会放进 library/.trash，不会删除。`)) return;
              const r = await api.post("/api/library/remove", { id: m.id }); if (r.error) return toast("⚠️", "没能移出", r.error);
              toast("📚", "已移出素材库", m.name); close(); reload();
            } }, "移出库"),
            h("button", { class: "btn small hot", onclick: async () => {
              const r = await api.post("/api/library/update", { id: m.id, name: name.value, type: type.value, scene: scene.value, tags: tags.value.split(/[,，\s]+/) });
              if (r.error) return toast("⚠️", "没能保存", r.error); toast("📚", "已保存", r.item.name); close(); reload();
            } }, "保存")))),
      h("div", { class: "grouph" }, "取用到项目"),
      h("div", { class: "row" }, proj, h("button", { class: "btn hot", onclick: async () => {
        const r = await api.post("/api/library/use", { id: m.id, project: proj.value });
        if (r.error) return toast("⚠️", "没能取用", r.error);
        W.jobs[r.job] = proj.value; W.mine.add(r.job); toast("📚", `正在把「${m.name}」放进 ${proj.value}`, "复制文件和配方，然后重新导入"); close();
      } }, "取用")),
      h("p", { class: "note" }, `来自 ${m.source.project} · 入库于 ${m.created}` + (m.used_in?.length ? ` · 用在 ${m.used_in.join("、")}` : "")));
  },
  /* the form behind both the chat card and the workbench's 入库 button: one row per asset, all editable */
  rows(items, types, scenes) {
    return items.map((s) => {
      const on = h("input", { type: "checkbox", checked: !s.in_library });
      const name = h("input", { class: "field", value: s.name });
      const type = h("select", { class: "field" }, Object.entries(types).map(([k, n]) => h("option", { value: k, selected: k === s.type }, n)));
      const scene = h("select", { class: "field" }, Object.entries(scenes).map(([k, n]) => h("option", { value: k, selected: k === s.scene }, n)));
      const prev = s.preview_url ? (/\.(wav|mp3|ogg)$/.test(s.preview_url) ? h("audio", { controls: true, src: s.preview_url }) : h("img", { class: "px", src: s.preview_url })) : h("i", { class: "dot" });
      const el = h("div", { class: "librow" }, on, h("div", { class: "libprev" }, prev), h("div", { class: "libfields" }, name, h("div", { class: "row" }, type, scene),
        h("small", { class: "note s" }, s.asset + (s.in_library ? " · 库里已有一份" : ""))));
      return { el, get: () => (on.checked ? { asset: s.asset, name: name.value.trim(), type: type.value, scene: scene.value, tags: s.tags || [] } : null) };
    });
  },
  /* the craftsman's offer, shown in the chat */
  offerCard(pv, offer) {
    const T = Library.o?.types, S = Library.o?.scenes;
    const box = h("div", { class: "msg libofferbox" });
    const done = (txt) => box.replaceChildren(h("div", { class: "libdone" }, "📚 ", txt));
    const draw = (types, scenes) => {
      const rows = Library.rows(offer.items, types, scenes);
      box.replaceChildren(h("div", { class: "libofferhd" }, h("b", {}, "📚 要把这些新素材存进素材库吗？"), h("small", { class: "note s" }, offer.note || "名称和分类是工匠猜的，可以改")),
        ...rows.map((r) => r.el),
        h("div", { class: "row end" },
          h("button", { class: "btn small ghost", onclick: async () => { await api.post("/api/library/dismiss", { project: pv.id, offer: offer.id }); done("这次不入库"); } }, "都不入"),
          h("button", { class: "btn small hot", onclick: async (e) => {
            const items = rows.map((r) => r.get()).filter(Boolean);
            if (!items.length) return toast("📚", "没选中任何素材", "勾选要入库的素材");
            e.currentTarget.disabled = true;
            const r = await api.post("/api/library/add", { project: pv.id, offer: offer.id, items });
            if (r.error) { e.currentTarget.disabled = false; return toast("⚠️", "没能入库", r.error); }
            Sound.chime?.(); burstAt(box, 24); done(`已入库：${r.added.map((a) => a.name).join("、")}`);
          } }, "入库所选")));
    };
    if (T && S) draw(T, S);
    else api.get("/api/library").then((o) => { Library.o = o; draw(o.types, o.scenes); });
    // a card replayed from history shows what was decided
    api.get(`/api/library/offers/${pv.id}`).then((r) => { const o = (r.offers || []).find((x) => x.id === offer.id);
      if (o?.status === "done") done(`已入库 ${o.added?.length || 0} 件`); else if (o?.status === "dismissed") done("这次不入库"); });
    return box;
  },
  /* 入库 from the asset workbench / asset cards */
  async addFromProject(pv, asset) {
    const s = await api.post("/api/library/suggest", { project: pv.id, asset });
    if (s.error) return toast("⚠️", "没法入库", s.error);
    const { close, body } = Sheet.open("存进素材库", "名称和分类已经猜好，可以改；会复制文件和配方");
    const [row] = Library.rows([s], s.types, s.scenes);
    body.append(row.el, h("div", { class: "row end" }, h("button", { class: "btn hot", onclick: async () => {
      const it = row.get(); if (!it) return close();
      const r = await api.post("/api/library/add", { project: pv.id, items: [it] });
      if (r.error) return toast("⚠️", "没能入库", r.error);
      toast("📚", "已入库", r.added[0].name); close();
    } }, "入库")));
  },
};

/* a plain sheet (modal) with a title line: used by the library */
const Sheet = {
  open(title, sub) {
    const body = h("div", { class: "sheet-body" });
    const box = h("div", { class: "hbox sheet" }, h("div", { class: "sheet-hd" }, h("div", {}, h("b", {}, title), h("span", {}, sub || "")), h("button", { class: "iconbtn", onclick: () => close() }, "✕")), body);
    const veil = h("div", { class: "modal", onclick: (e) => { if (e.target === veil) close(); } }, box);
    const escKey = (e) => { if (e.key === "Escape") close(); };
    const close = () => { veil.remove(); removeEventListener("keydown", escKey); };
    addEventListener("keydown", escKey);
    document.body.append(veil);
    return { close, body };
  },
};

/* ================================================================ 改动历史: snapshots, diffs, rollback */
/* asset workbench: every asset of the project. Characters: colours from the style's ramps and parts; other recipe-backed
   assets (props, VFX, UI kit, scene kit, sounds, music): a form built from the recipe. Live preview next to the current
   version, apply as one undoable step, and for any asset a box to tell the craftsman what to change. */
const Workbench = {
  async open(pv, pickName) {
    Sound.click();
    const o = await api.get(`/api/workbench/${pv.id}`);
    if (o.error) return toast("🎨", "打不开素材工作台", o.error);
    const N = o.names || {};
    const items = [...(o.chars || []).map((c) => ({ ...c, id: "char:" + c.name, kind: "character", kind_label: "角色", char: true })), ...(o.assets || [])];
    if (!items.length) return toast("🎨", "还没有资产", "先构建一次项目");
    let it = items.find((x) => x.name === pickName) || items[0], change = {}, busy = false, timer = null;
    const list = h("div", { class: "wblist" }), ctl = h("div", { class: "wbctl" }), cmp = h("div", { class: "wbcmp" });
    const box = h("div", { class: "hbox wb" },
      h("div", { class: "mhd" }, h("b", {}, "素材工作台"), h("span", {}, "选一个资产：直接调参数看前后对比，满意再应用（会存快照，能撤回）；也可以告诉工匠怎么改"), h("button", { class: "iconbtn", onclick: () => close() }, "✕")),
      h("div", { class: "hbody" }, list, ctl, cmp));
    const veil = h("div", { class: "modal", onclick: (e) => { if (e.target === veil) close(); } }, box);
    const close = () => { veil.remove(); removeEventListener("keydown", escKey); Workbench.done = null; };
    const escKey = (e) => { if (e.key === "Escape") close(); };
    addEventListener("keydown", escKey);
    document.body.append(veil);
    const blank = () => (it.char ? { colors: {}, parts: {} } : {});
    change = blank();
    const dirty = () => (it.char ? Object.keys(change.colors).length + Object.keys(change.parts).length : Object.keys(change).length) > 0;
    const media = (imgs) => {
      if (!imgs) return [];
      if (imgs.audio) return [h("audio", { controls: true, src: imgs.audio })];
      const pick = it.char ? [imgs.idle || imgs.sheet, imgs.attack] : Object.values(imgs).filter((u) => /\.(png|gif)/.test(u)).sort((x, y) => /\.gif/.test(y) - /\.gif/.test(x)).slice(0, it.kind === "prop" ? 2 : 1);
      return pick.filter(Boolean).map((u) => h("img", { class: "px", src: u }));
    };
    const pic = (imgs, label, empty) => { const m = media(imgs); return h("figure", {}, ...(m.length ? m : [h("div", { class: "empty" }, empty)]), h("figcaption", {}, label)); };
    const drawCmp = (after, note) => {
      cmp.replaceChildren(h("div", { class: "pair" }, pic(it.current, "现在", "还没渲染"), pic(after, dirty() ? "改后" : "改后（还没改）", note || (it.editable === false ? "这个资产没有配方，只能请工匠改" : "改点什么，这里会出现预览"))),
        h("div", { class: "wbact" },
          h("button", { class: "btn", disabled: !dirty(), onclick: () => { change = blank(); drawCtl(); drawCmp(); } }, "还原"),
          h("button", { class: "btn hot", disabled: !dirty() || busy, onclick: apply }, busy ? "应用中…" : "应用到游戏")));
    };
    const body = () => (it.char ? { project: pv.id, name: it.name, ...change } : { project: pv.id, id: it.id, values: change });
    const preview = () => {
      clearTimeout(timer);
      if (!dirty()) return drawCmp();
      drawCmp(null, "渲染中…");
      timer = setTimeout(async () => {
        const r = await api.post("/api/workbench/preview", body());
        if (r.error) return drawCmp(null, r.error);
        drawCmp(r.images, r.ok ? "" : "自检有问题：" + (r.check || "").split("\n").filter((l) => l.includes("FAIL")).join("；"));
      }, 300);
    };
    const apply = async () => {
      busy = true; drawCmp(null, "应用中…"); Sound.whoosh();
      const r = await api.post("/api/workbench/apply", body());
      if (r.error) { busy = false; drawCmp(); return toast("⚠️", "没能应用", r.error); }
      W.jobs[r.job] = pv.id; W.mine.add(r.job);
    };
    Workbench.done = async (ev) => {
      if (ev.project !== pv.id || ev.name !== it.name) return;
      busy = false;
      const fresh = await api.get(`/api/workbench/${pv.id}`);
      if (!fresh.error) {
        const all = [...fresh.chars.map((c) => ({ ...c, id: "char:" + c.name, kind: "character", kind_label: "角色", char: true })), ...fresh.assets];
        items.splice(0, items.length, ...all);
        it = items.find((x) => x.id === it.id) || items[0];
      }
      change = blank(); drawList(); drawCtl(); drawCmp();
    };
    const thumb = (x) => {
      const u = x.char ? x.current?.idle : Object.values(x.current || {}).find((v) => /\.(png|gif)/.test(v));
      return u ? h("img", { class: "px", src: u }) : h("i", { class: "dot" + (x.current?.audio ? " audio" : "") }, x.current?.audio ? "♪" : "");
    };
    const drawList = () => {
      const groups = {};
      for (const x of items) (groups[x.kind_label] ||= []).push(x);
      list.replaceChildren(...Object.entries(groups).flatMap(([g, xs]) => [h("div", { class: "wbgroup" }, `${g} · ${xs.length}`),
        ...xs.map((x) => h("button", { class: "hitem" + (x === it ? " on" : ""), onclick: () => { if (busy) return; it = x; change = blank(); drawList(); drawCtl(); drawCmp(); } },
          thumb(x), h("div", {}, h("b", {}, x.name), h("small", {}, x.char ? ({ humanoid: "人形", skeleton: "骷髅", slime: "史莱姆", bat: "蝙蝠" }[x.rig] || x.rig) : x.kind_label))))]));
    };
    const rampPicker = (val, set) => {
      const [ramp, lv] = val && val.includes(":") ? val.split(":") : [null, null];
      return [h("div", { class: "ramps" }, Object.entries(o.ramps).map(([name, hexes]) =>
        h("button", { class: "ramp" + (name === ramp ? " on" : ""), title: name, onclick: () => set(`${name}:${Math.min(+lv || 2, hexes.length - 1)}`) }, hexes.map((x) => h("i", { style: { background: "#" + x } }))))),
        ramp && o.ramps[ramp] ? h("div", { class: "levels" }, o.ramps[ramp].map((x, i) =>
          h("button", { class: "lv" + (String(i) === lv ? " on" : ""), style: { background: "#" + x }, title: `${ramp}:${i}`, onclick: () => set(`${ramp}:${i}`) }))) : null];
    };
    const askBox = () => {
      const ta = h("textarea", { class: "field", rows: 3, placeholder: `告诉工匠怎么改「${it.name}」，例如：颜色更暖一点、加一帧收尾、音高低一点` });
      const send = h("button", { class: "btn hot", onclick: () => {
        const t = ta.value.trim(); if (!t) return ta.focus();
        const where = it.char ? `配方 specs/char/${it.file}` : it.spec ? `配方 ${it.spec}` : `文件夹 assets/${it.name}/`;
        pv.chat.ask(`请修改资产「${it.name}」（${it.kind_label}，${where}）：${t}\n改完重新渲染这个资产并验收，告诉我改了什么。`);
        toast("💬", "已交给工匠", it.name); close();
      } }, "交给工匠");
      const keep = h("button", { class: "btn", title: "复制这个资产（和它的配方）到素材库，所有项目都能取用", onclick: () => Library.addFromProject(pv, it.name) }, "📚 入库");
      return h("div", { class: "wbask" }, h("div", { class: "grouph" }, "告诉工匠"), ta, h("div", { class: "wbact" }, keep, send));
    };
    const drawCtl = () => {
      if (it.char) {
        const rows = it.slots.map((sl) => {
          const val = change.colors[sl.key] ?? sl.value;
          return h("div", { class: "slot" + (change.colors[sl.key] ? " changed" : "") }, h("label", {}, sl.label, h("code", {}, val)),
            ...rampPicker(val, (v) => { if (v === sl.value) delete change.colors[sl.key]; else change.colors[sl.key] = v; Sound.click(); drawCtl(); preview(); }));
        });
        const parts = Object.entries(it.parts).map(([k, pt]) => {
          const val = change.parts[k] ?? pt.value;
          return h("div", { class: "slot" + (change.parts[k] ? " changed" : "") }, h("label", {}, N[k] || k),
            h("div", { class: "chips" }, pt.choices.map((c) => h("button", { class: "chip" + (c === val ? " on" : ""), onclick: () => { if (c === pt.value) delete change.parts[k]; else change.parts[k] = c; drawCtl(); preview(); } }, N[c] || c))));
        });
        return ctl.replaceChildren(parts.length ? h("div", { class: "grouph" }, "部件") : "", ...parts, h("div", { class: "grouph" }, "颜色（左右是同一色带的明暗）"), ...rows, askBox());
      }
      const set = (f, v) => { if (v === f.value) delete change[f.key]; else change[f.key] = v; drawCtl(); preview(); };
      const rows = it.fields.map((f) => {
        const val = change[f.key] ?? f.value;
        let input;
        if (f.type === "ramp") input = rampPicker(val, (v) => { Sound.click(); set(f, v); });
        else if (f.type === "enum") input = [h("div", { class: "chips" }, f.choices.map((c) => h("button", { class: "chip" + (c === val ? " on" : ""), onclick: () => { Sound.click(); set(f, c); } }, c)))];
        else {
          const inp = h("input", { class: "field", type: "number", value: val, step: f.type === "int" ? 1 : "any", min: f.min, max: f.max,
            onchange: (e) => { const x = f.type === "int" ? parseInt(e.target.value, 10) : parseFloat(e.target.value); if (!Number.isNaN(x)) set(f, x); } });
          input = [inp];
        }
        return h("div", { class: "slot" + (f.key in change ? " changed" : "") }, h("label", {}, f.label, h("code", {}, String(val))), ...input);
      });
      ctl.replaceChildren(h("div", { class: "grouph" }, it.spec ? `参数 · ${it.spec}` : "参数"), ...(rows.length ? rows : [h("div", { class: "empty" }, "这个资产没有可直接调的参数")]), askBox());
    };
    drawList(); drawCtl(); drawCmp();
  },
};

/* cloud interfaces: styles this Mac can't make locally. No provider is wired yet: a request becomes a job sheet, and a
   file made anywhere can be dropped into the job's folder and imported with checks. */
const Cloud = {
  async open(pv) {
    Sound.click();
    const KN = { image2d: "2D 图（写实 / 二次元）", mesh3d: "AI 3D 模型", music: "AI 音乐", voice: "配音" };
    const body = h("div", { class: "cloudbody" });
    const box = h("div", { class: "hbox cloud" },
      h("div", { class: "mhd" }, h("b", {}, "云端素材"), h("span", {}, "本机做不了的风格走这里：写任务单，配好服务商密钥后自动生成；没配密钥时，可以把别处生成的文件放进任务文件夹再导入"), h("button", { class: "iconbtn", onclick: () => close() }, "✕")),
      body);
    const veil = h("div", { class: "modal", onclick: (e) => { if (e.target === veil) close(); } }, box);
    const close = () => { veil.remove(); removeEventListener("keydown", escKey); };
    const escKey = (e) => { if (e.key === "Escape") close(); };
    addEventListener("keydown", escKey);
    document.body.append(veil);
    let keepMsg = null;
    const load = async (keep) => {
      const o = await api.get(`/api/cloud/${pv.id}`);
      if (o.error) return body.replaceChildren(h("div", { class: "empty" }, o.error));
      const kind = h("select", { class: "field" }, Object.keys(o.kinds).map((k) => h("option", { value: k }, KN[k] || k)));
      const style = h("select", { class: "field" }, h("option", { value: "" }, "（不指定风格）"), Object.entries(o.styles).filter(([, s]) => !s.local).map(([k, s]) => h("option", { value: k }, `${{ realistic: "写实", anime: "二次元" }[k] || k} · 对标 ${s.benchmark.split("(")[0]}`)));
      const name = h("input", { class: "field", placeholder: "名字，如 公主立绘 或 princess_portrait" }), prompt = h("textarea", { class: "field", rows: 2, placeholder: "要什么：一句话描述画面、物体或曲子（至少 8 个字）" });
      const msg = keep && keepMsg ? keepMsg : h("div", { class: "cloudmsg" });
      keepMsg = msg;
      const say = (cls, title, lines) => msg.replaceChildren(h("div", { class: "cloudnote " + cls }, h("b", {}, title), ...lines.map((l) => h("div", {}, l))));
      const make = h("button", { class: "btn hot", onclick: async () => {
        msg.replaceChildren();
        const r = await api.post("/api/cloud/job", { project: pv.id, kind: kind.value, style: style.value, name: name.value.trim(), prompt: prompt.value.trim() });
        if (r.error) { say("bad", "任务单没写成", [r.error]); Sound.fail(); return; }
        if (r.status === "invalid") { say("bad", "任务单没写成，原因：", r.errors?.length ? r.errors : (r.check?.items || []).filter((i) => !i.ok).map((i) => i.check + (i.detail ? "：" + i.detail : ""))); Sound.fail(); return; }
        const keyless = !(r.configured_providers || []).length;
        say(keyless ? "warn" : "ok", keyless ? `任务单「${r.title || r.name}」写好了，但不会自动生成` : `任务单「${r.title || r.name}」写好了`,
          keyless ? ["原因：这一类还没有配置任何一家服务商的密钥。", "可以去上面的服务商官网申请密钥；也可以先在别处生成，把文件放进下面任务单的文件夹，再点“检查并导入”。"] : [r.note || ""]);
        toast("☁️", "任务单写好了", keyless ? "还没配置服务商密钥，需要手动放文件导入" : "等服务商生成"); load(true);
      } }, "写任务单");
      const providers = h("div", { class: "prov" }, Object.entries(o.kinds).map(([k, spec]) => h("div", { class: "pk" }, h("b", {}, KN[k] || k),
        h("div", {}, o.adapters.filter((a) => a.kinds.includes(k)).map((a) => h("a", { class: "tag provlink" + (a.configured ? " ok" : ""), href: a.site || a.docs, target: "_blank", rel: "noopener",
          title: (a.configured ? "已配置密钥" : `还没配置密钥：申请后设置环境变量 ${a.env}`) + " · 点开官网" }, (a.configured ? "● " : "○ ") + a.name + " ↗"))),
        h("div", { class: "provdocs" }, o.adapters.filter((a) => a.kinds.includes(k) && a.docs).map((a) => h("a", { href: a.docs, target: "_blank", rel: "noopener" }, a.name + " 文档"))),
        h("small", {}, "验收：" + spec.checks.join("、")))));
      const jobs = h("div", { class: "jobs" }, o.jobs.length ? o.jobs.map((j) => h("div", { class: "job " + j.status },
        h("div", {}, h("b", {}, j.title || j.name), h("span", { class: "tag" }, KN[j.kind] || j.kind), j.style ? h("span", { class: "tag" }, j.style) : "", h("span", { class: "tag" }, j.status === "done" ? "已导入" : "等服务商")),
        h("div", { class: "k" }, j.prompt),
        j.status === "done" ? h("div", { class: "k" }, `${j.result_files.length} 个文件已进 assets/`) :
          h("div", { class: "drop" }, h("code", {}, j.drop_folder.replace(/^.*\/projects\//, "projects/")), j.waiting.length ? ` · 等待导入：${j.waiting.join("、")}` : " · 把文件放进这个文件夹",
            h("button", { class: "btn small", onclick: async () => {
              const r = await api.post("/api/cloud/import", { project: pv.id, name: j.name });
              if (r.imported?.length) { toast("☁️", `${j.name} 导入了`, `${r.imported.length} 个文件，重建后进游戏`); load(); }
              else { toast("⚠️", "还不能导入", (r.check?.items || []).filter((i) => !i.ok).map((i) => i.check + "：" + i.detail).join("；")); Sound.fail(); }
            } }, "检查并导入")))) : h("div", { class: "empty" }, "还没有任务单"));
      body.replaceChildren(h("div", { class: "grouph" }, "服务商（● 已配置 ○ 缺密钥）"), providers,
        h("div", { class: "grouph" }, "新任务单"), h("div", { class: "form" }, kind, style, name, prompt, make, msg),
        h("div", { class: "grouph" }, "本项目的任务单"), jobs);
    };
    load();
  },
};

const History = {
  async open(pv, focus) {
    Sound.click();
    const list = h("div", { class: "hlist" }), view = h("div", { class: "hdiff" }, h("div", { class: "empty" }, "选一个快照看改了什么"));
    const box = h("div", { class: "hbox" },
      h("div", { class: "mhd" }, h("b", {}, "改动历史"), h("span", {}, "每轮对话前后自动存快照；回滚前也会先存一份，随时能回来"), h("button", { class: "iconbtn", onclick: () => close() }, "✕")),
      h("div", { class: "hbody" }, list, view));
    const veil = h("div", { class: "modal", onclick: (e) => { if (e.target === veil) close(); } }, box);
    const close = () => { veil.remove(); removeEventListener("keydown", escKey); };
    const escKey = (e) => { if (e.key === "Escape") close(); };
    addEventListener("keydown", escKey);
    document.body.append(veil);
    const r = await api.get(`/api/history/${pv.id}`);
    const snaps = r.snapshots || [];
    if (!snaps.length) { list.append(h("div", { class: "empty" }, "还没有快照。和工匠聊一轮就会有。")); return; }
    const label = { base: "对话前", turn: "工匠改动", safety: "回滚前", rollback: "回滚" };
    const NL = String.fromCharCode(10);
    const show = async (sn, el) => {
      list.querySelectorAll(".hitem").forEach((x) => x.classList.toggle("on", x === el));
      view.replaceChildren(h("div", { class: "empty" }, "读取中…"));
      const d = await api.get(`/api/history/${pv.id}/${sn.id}`);
      const files = h("div", { class: "hfiles" }, d.files.map((f) => h("div", {}, h("code", {}, f.file), h("span", { class: "add" }, f.add == null ? "二进制" : "+" + f.add), h("span", { class: "del" }, f.del == null ? "" : "−" + f.del))));
      const pre = h("pre", { class: "dtext" });
      for (const line of d.diff.split(NL)) pre.append(h("span", { class: line.startsWith("+") && !line.startsWith("+++") ? "a" : line.startsWith("-") && !line.startsWith("---") ? "d" : line.startsWith("@@") ? "h" : line.startsWith("diff ") ? "f" : "" }, line + NL));
      view.replaceChildren(h("div", { class: "hact" }, h("b", {}, sn.msg), h("span", { class: "grow" }),
        h("button", { class: "btn hot", onclick: () => History.rollback(pv, sn.id, `让项目文件回到「${sn.msg}」这一刻？当前状态会先存成快照。`, close) }, "↶ 回到这一刻")),
        files, d.truncated ? h("div", { class: "k" }, "差异太长，只显示前一部分") : "", pre);
    };
    snaps.forEach((sn, i) => {
      const el = h("button", { class: "hitem " + sn.kind, onclick: () => show(sn, el) },
        h("i", { class: "dot" }), h("div", {}, h("b", {}, sn.msg), h("small", {}, `${label[sn.kind] || sn.kind} · ${new Date(sn.time * 1000).toLocaleString("zh-CN", { month: "numeric", day: "numeric", hour: "2-digit", minute: "2-digit" })}${i === 0 ? " · 当前" : ""}`), h("small", {}, sn.stat || "")));
      list.append(el);
      if (sn.id === focus || (!focus && i === 0)) setTimeout(() => show(sn, el));
    });
  },
  async rollback(pv, id, question, after) {
    if (!confirm(question)) return;
    Sound.whoosh();
    const r = await api.post("/api/rollback", { project: pv.id, id });
    if (r.error) return toast("⚠️", "没能回滚", r.error);
    W.jobs[r.job] = pv.id; W.mine.add(r.job);
    after?.();
    toast("↶", "回滚中", "文件回到快照后会自动重新构建和验收");
  },
};

/* what a tool call is about, in a few characters */
function toolArg(ev) {
  let i = {}; try { i = JSON.parse(ev.input || "{}"); } catch (e) { return ev.name; }
  const v = i.command || i.skill || i.spec || i.name || i.recipe || (i.steps && i.steps.join("+")) || i.pattern || i.scene || i.project || ev.name;
  return String(typeof v === "object" ? ev.name : v).replace(/\/Users\/[^ ]*?游戏工坊\//g, "").replace(/projects\/[^/\s]+\//g, "").slice(0, 48);
}
/* a picture you can click to see big, pixel-crisp */
function pic(u) {
  const img = h("img", { src: u, loading: "lazy", class: "pic", onclick: (e) => { e.stopPropagation(); lightbox(u); } });
  img.onload = () => { if (img.naturalWidth <= 64 && img.naturalHeight <= 64) img.classList.add("tiny"); };
  return img;
}
function lightbox(u) {
  Sound.click();
  const o = h("div", { class: "lightbox", onclick: () => o.remove() }, h("img", { src: u }), h("div", { class: "cap" }, decodeURIComponent(u.split("?")[0].replace(/^\/files\/[^/]+\//, ""))));
  addEventListener("keydown", function k(e) { if (e.key === "Escape") { o.remove(); removeEventListener("keydown", k); } });
  document.body.append(o);
}

/* ================================================================ tiny markdown for the doc reader */
function md(src, opt = {}) {
  const lines = String(src || "").split("\n"), out = []; let inCode = false, list = false, table = [], inData = false;
  const inline = (s) => esc(s).replace(/`([^`]+)`/g, "<code>$1</code>").replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>").replace(/\[\[([^\]]+)\]\]/g, "<code>$1</code>");
  const flushTable = () => { if (!table.length) return; const rows = table.filter((r) => !/^\|\s*-/.test(r)).map((r) => r.replace(/^\||\|$/g, "").split("|")); out.push("<table>" + rows.map((r, i) => "<tr>" + r.map((c) => `<${i ? "td" : "th"}>${inline(c.trim())}</${i ? "td" : "th"}>`).join("") + "</tr>").join("") + "</table>"); table = []; };
  for (const l of lines) {
    if (inData) { if (l.startsWith("```")) inData = false; continue; }
    if (opt.data && !inCode && l.startsWith("```data")) { flushTable(); out.push('<div class="dslot"></div>'); inData = true; continue; }
    if (l.startsWith("```")) { flushTable(); out.push(inCode ? "</pre>" : "<pre>"); inCode = !inCode; continue; }
    if (inCode) { out.push(esc(l)); continue; }
    if (l.trim().startsWith("|")) { table.push(l.trim()); continue; } else flushTable();
    const li = l.match(/^\s*(?:[-*]|\d+[.)]) /);
    if (li) { if (!list) { out.push("<ul>"); list = true; } out.push("<li>" + inline(l.slice(li[0].length)) + "</li>"); continue; } else if (list) { out.push("</ul>"); list = false; }
    const m = l.match(/^(#{1,4}) (.*)/);
    if (m) out.push(`<h${Math.min(m[1].length, 3)}>${inline(m[2])}</h${Math.min(m[1].length, 3)}>`);
    else if (l.trim()) out.push("<p>" + inline(l) + "</p>");
  }
  flushTable(); if (list) out.push("</ul>");
  return out.join("\n");
}

/* ================================================================ design constellation: docs as stars, links as threads */
function constellation(cv, docs, open) {
  const r = cv.getBoundingClientRect(), dpr = devicePixelRatio || 1; cv.width = r.width * dpr; cv.height = r.height * dpr;
  const x = cv.getContext("2d"); x.scale(dpr, dpr);
  const W_ = r.width, H_ = r.height, col = { vision: PAL.gold, system: PAL.sky, content: PAL.mint, narrative: PAL.plum, level: PAL.ember, tech: PAL.bone, balance: PAL.rose };
  const ns = docs.map((d, i) => ({ d, x: W_ / 2 + Math.cos(i * 2.4) * 120 * Math.sqrt(i / docs.length + 0.1), y: H_ / 2 + Math.sin(i * 2.4) * 100 * Math.sqrt(i / docs.length + 0.1), vx: 0, vy: 0, c: col[(d.type || "").split("-")[0]] || PAL.fly }));
  const byId = Object.fromEntries(ns.map((n) => [n.d.id, n]));
  const es = []; for (const n of ns) for (const l of n.d.links || []) if (byId[l]) es.push([n, byId[l]]);
  for (const n of ns) n.deg = es.filter((e) => e[0] === n || e[1] === n).length;
  let hover = null, drag = null, t = 0;
  cv.onmousemove = (e) => { const b = cv.getBoundingClientRect(), mx = e.clientX - b.left, my = e.clientY - b.top; if (drag) { drag.x = mx; drag.y = my; } hover = ns.find((n) => Math.hypot(n.x - mx, n.y - my) < 10 + n.deg); cv.style.cursor = hover ? "pointer" : "grab"; };
  cv.onmousedown = () => { drag = hover; }; cv.onmouseup = () => { if (drag && hover === drag) open(drag.d); drag = null; };
  (function step() {
    if (!cv.isConnected) return; t++;
    for (const a of ns) { for (const b of ns) { if (a === b) continue; const dx = a.x - b.x, dy = a.y - b.y, d2 = dx * dx + dy * dy + 0.01; a.vx += dx / d2 * 60; a.vy += dy / d2 * 60; } a.vx += (W_ / 2 - a.x) * 0.002; a.vy += (H_ / 2 - a.y) * 0.003; }
    for (const [a, b] of es) { const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 1, f = (d - 90) * 0.004; a.vx += dx / d * f * d * 0.1; a.vy += dy / d * f * d * 0.1; b.vx -= dx / d * f * d * 0.1; b.vy -= dy / d * f * d * 0.1; }
    for (const n of ns) { if (n === drag) continue; n.vx *= 0.82; n.vy *= 0.82; n.x = Math.max(30, Math.min(W_ - 30, n.x + n.vx)); n.y = Math.max(20, Math.min(H_ - 20, n.y + n.vy)); }
    x.clearRect(0, 0, W_, H_);
    for (const [a, b] of es) { const lit = hover && (a === hover || b === hover); x.strokeStyle = lit ? "rgba(254,231,97,.8)" : "rgba(139,155,180,.18)"; x.lineWidth = lit ? 1.5 : 1; x.beginPath(); x.moveTo(a.x, a.y); x.lineTo(b.x, b.y); x.stroke();
      if (lit || (t / 2 + es.indexOf([a, b])) % 1 === 0) { const k = ((t * 0.01) + ns.indexOf(a) * 0.13) % 1; x.fillStyle = "rgba(254,231,97,.7)"; x.fillRect(a.x + (b.x - a.x) * k - 1, a.y + (b.y - a.y) * k - 1, 2, 2); } }
    for (const n of ns) {
      const rr = 3 + Math.min(6, n.deg) * 0.8, tw = 0.7 + Math.sin(t / 20 + n.x) * 0.3;
      const g = x.createRadialGradient(n.x, n.y, 0, n.x, n.y, rr * 4); g.addColorStop(0, n.c); g.addColorStop(1, "transparent");
      x.globalAlpha = (n === hover ? 0.9 : 0.35) * tw; x.fillStyle = g; x.beginPath(); x.arc(n.x, n.y, rr * 4, 0, 7); x.fill(); x.globalAlpha = 1;
      x.fillStyle = n.c; x.beginPath(); x.arc(n.x, n.y, rr, 0, 7); x.fill();
      x.font = (n === hover ? "13px " : "11px ") + "'Fusion Pixel', sans-serif"; x.fillStyle = n === hover ? "#fff" : "rgba(234,212,170,.75)"; x.textAlign = "center"; x.fillText(n.d.title || n.d.id, n.x, n.y + rr + 13);
    }
    requestAnimationFrame(step);
  })();
}

/* ================================================================ level minimap */
function drawMinimap(cv, l) {
  const rows = l.layout, w = rows[0].length, hh = rows.length, s = 3; cv.width = w * s; cv.height = hh * s;
  const x = cv.getContext("2d"); const g = x.createLinearGradient(0, 0, 0, hh * s); g.addColorStop(0, "#262b44"); g.addColorStop(1, "#68386c"); x.fillStyle = g; x.fillRect(0, 0, w * s, hh * s);
  const C = { "#": "#3e8948", "=": "#c28569", "^": "#e43b44", o: "#fee761", C: "#feae34", G: "#2ce8f5", P: "#ffffff" };
  rows.forEach((r, y) => [...r].forEach((c, xx) => { const col = C[c] || (l.legend?.[c] ? (typeof l.legend[c] === "object" ? "#ead4aa" : "#b55088") : null); if (!col) return; x.fillStyle = col; if (c === "#" && rows[y - 1]?.[xx] !== "#") { x.fillStyle = "#63c74d"; } x.fillRect(xx * s, y * s, s, c === "=" ? 1 : s); }));
  if (l.trace?.length) { x.strokeStyle = "rgba(254,231,97,.55)"; x.lineWidth = 1; x.beginPath(); l.trace.forEach((p, i) => { const px = p[0] / 16 * s, py = (p[1] - 8) / 16 * s; i ? x.lineTo(px, py) : x.moveTo(px, py); }); x.stroke(); }
}

/* ================================================================ browser replay of the planned route (platformer)
   Same autotile rules as world/level.gd, same enemy rules as entities/critter.gd, hero feet from routes.json "trace". */
class Replay {
  constructor(v, li) {
    this.v = v; this.li = li; this.speed = 1; this.playing = true;
    this.cv = h("canvas", { class: "px", width: 320, height: 180 }); this.x = this.cv.getContext("2d"); this.x.imageSmoothingEnabled = false;
    this.range = h("input", { type: "range", min: 0, max: 1, value: 0, oninput: (e) => { this.seek(+e.target.value); } });
    this.tm = h("span", { class: "tm" }, "");
    this.pp = h("button", { class: "iconbtn", onclick: () => { this.playing = !this.playing; this.pp.textContent = this.playing ? "❚❚" : "▶"; } }, "❚❚");
    this.sp = h("button", { class: "btn", onclick: () => { this.speed = this.speed === 1 ? 2 : this.speed === 2 ? 0.5 : 1; this.sp.textContent = this.speed + "×"; } }, "1×");
    this.banner = h("div", { class: "banner" }, "");
    this.lvsel = h("div", { class: "lvsel" }, v.levels.map((l, i) => h("button", { onclick: () => this.load(i) }, `${i + 1}`)));
    this.el = h("div", {}, h("div", { class: "player" }, this.cv, this.banner, this.lvsel, h("div", { class: "ctl" }, this.pp, this.range, this.sp, this.tm)),
      h("div", { class: "grouph mt" }, "这是关卡生成器规划好的通关路线，在网页里按游戏同样的规则重放：地形自动拼接、敌人巡逻、萤火收集、灯笼点亮。"));
    this.alive = true; this.ready = this.assets().then(() => { this.load(li); this.loop(); });
  }
  stop() { this.alive = false; }
  async assets() {
    const v = this.v, base = v.side_kit.base, A = {};
    const L = (u) => loadImg(u).catch(() => null);
    [A.terrain, A.decor, A.sky, A.far, A.mid, A.near] = await Promise.all(["terrain", "decor", "parallax_sky", "parallax_far", "parallax_mid", "parallax_near"].map((n) => L(`${base}/${n}.png`)));
    this.sprites = {};
    for (const a of v.asset_list) if (a.sprite) { this.sprites[a.name] = { ...a.sprite, img: await L(a.sprite.png) }; }
    const ff = v.asset_list.find((a) => a.name === "firefly"); if (ff) this.sprites.firefly = { png: ff.preview, img: await L(`/files/${v.id}/assets/firefly/firefly.png`), cell: [10, 10], origin: [5, 5], anims: [{ name: "default", row: 0, count: 6, fps: 8, loop: true }] };
    this.A = A;
  }
  load(i) {
    this.li = i; const l = this.v.levels[i]; this.l = l; $$("button", this.lvsel).forEach((b, j) => b.classList.toggle("on", j === i));
    const rows = l.layout; this.gw = rows[0].length; this.gh = rows.length;
    this.at = (x, y) => (x < 0 || y < 0 || x >= this.gw || y >= this.gh ? "#" : rows[y][x] || ".");
    this.trace = l.trace.length ? l.trace : [[32, 32]]; this.range.max = this.trace.length - 1;
    this.terrain = this.paintTerrain();
    this.reset(); this.seek(0, true);
    this.showBanner(l.title, 1600);
  }
  showBanner(t, ms) { this.banner.textContent = t; this.banner.classList.add("on"); clearTimeout(this._bt); this._bt = setTimeout(() => this.banner.classList.remove("on"), ms); }
  solid(c) { return c === "#"; }
  paintTerrain() {
    const { gw, gh } = this, c = document.createElement("canvas"); c.width = gw * 16; c.height = gh * 16;
    const x = c.getContext("2d"), T = this.A.terrain, D = this.A.decor, meta = this.v.side_kit.meta, vars = meta.variants || {};
    const ground = (xx, yy) => (xx < 0 || xx >= gw || yy >= gh ? true : yy < 0 ? false : this.l.layout[yy][xx] === "#");
    const hash = (a, b, p, q) => Number((BigInt(a) * BigInt(p)) ^ (BigInt(b) * BigInt(q)));
    for (let yy = 0; yy < gh; yy++) for (let xx = 0; xx < gw; xx++) {
      const ch = this.l.layout[yy][xx];
      if (ch === "#" && T) {
        const m = (ground(xx, yy - 1) ? 1 : 0) | (ground(xx + 1, yy) ? 2 : 0) | (ground(xx, yy + 1) ? 4 : 0) | (ground(xx - 1, yy) ? 8 : 0);
        let cx = m % 8, cy = m >> 3; const vs = vars[String(m)];
        if (vs?.length) { const k = Math.abs(hash(xx, yy, 73856093, 19349663)) % vs.length; [cx, cy] = vs[k]; }
        x.drawImage(T, cx * 16, cy * 16, 16, 16, xx * 16, yy * 16, 16, 16);
      } else if (ch === "=" && T) {
        const L = xx > 0 && this.l.layout[yy][xx - 1] === "=", R = xx < gw - 1 && this.l.layout[yy][xx + 1] === "=";
        const piece = L && R ? 1 : R ? 0 : L ? 2 : 3; x.drawImage(T, piece * 16, 48, 16, 16, xx * 16, yy * 16, 16, 16);
      } else if (ch === "^" && T) x.drawImage(T, 64, 48, 16, 16, xx * 16, yy * 16, 16, 16);
    }
    if (D) { const n = D.width / 16 | 0;
      for (let xx = 0; xx < gw; xx++) for (let yy = 1; yy < gh; yy++) {
        if (this.l.layout[yy][xx] !== "#" || this.l.layout[yy - 1][xx] !== ".") continue;
        const hv = Math.abs(hash(xx, yy, 92837111, 689287499)) % 100; if (hv >= 42) continue;
        x.drawImage(D, (hv % n) * 16, 0, 16, 16, xx * 16, (yy - 1) * 16 + 1, 16, 16);
      } }
    return c;
  }
  groundBelow(tx, ty) { while (ty < this.gh && ![..."#=^"].includes(this.at(tx, ty))) ty++; return [tx * 16 + 8, ty * 16]; }
  reset() {
    const l = this.l, en = Object.fromEntries((this.v.enemies || []).map((e) => [e.id, e]));
    this.fireflies = []; this.lanterns = []; this.critters = []; this.npcs = []; this.goal = null; this.got = 0; this.fx = []; this.face = 1; this.anim = "idle"; this.animT = 0;
    l.layout.forEach((row, ty) => [...row].forEach((c, tx) => {
      if (c === "o") this.fireflies.push({ x: tx * 16 + 8, y: ty * 16 + 8, f: (tx * 7 + ty * 3) % 6, got: false });
      else if (c === "C" || c === "G") { const o = { x: tx * 16 + 8, y: (ty + 1) * 16, on: false, goal: c === "G", t: 0 }; c === "G" ? (this.goal = o) : this.lanterns.push(o); }
      else if (l.legend?.[c] != null) {
        const v = l.legend[c];
        if (typeof v === "object" && v.npc) { const [fx, fy] = this.groundBelow(tx, ty); this.npcs.push({ x: fx, y: fy, sprite: v.npc }); }
        else { const cfg = en[v] || { ai: "walker", speed: 30, w: 12, h: 10, sprite: v }; const feet = cfg.ai === "flyer" ? [tx * 16 + 8, ty * 16 + 12] : this.groundBelow(tx, ty);
          this.critters.push({ cfg, x: feet[0], y: feet[1], rx: 0, dir: -1, t: 0, home: feet, dead: false, deadT: 0 }); }
      }
    }));
    this.f = 0; this.cam = null;
  }
  advance(s) {
    const cfg = s.cfg, w = cfg.w || 12, hh = cfg.h || 10; s.t++;
    if ((cfg.ai || "walker") === "walker") {
      s.rx += (cfg.speed || 30) / 60;
      while (s.rx >= 1) { s.rx -= 1; const front = s.x + s.dir * ((w >> 1) + 1);
        const wall = this.at(front >> 4, (s.y - 1) >> 4) === "#" || this.at(front >> 4, (s.y - hh) >> 4) === "#";
        const fl = this.at(front >> 4, s.y >> 4); const ledge = !(fl === "#" || fl === "="); const spike = this.at(front >> 4, (s.y - 1) >> 4) === "^";
        if (wall || ledge || spike) s.dir = -s.dir; else s.x += s.dir; }
    } else {
      const r = cfg.range || 28, a = s.t / 60 * (cfg.speed || 30) / Math.max(r, 1);
      s.x = s.home[0] + Math.round(Math.sin(a) * r); s.y = s.home[1] + Math.round(Math.sin(a * 2) * 5); s.dir = Math.cos(a) >= 0 ? 1 : -1;
    }
  }
  tick(fx) {
    const tr = this.trace, i = Math.min(this.f, tr.length - 1), [hx, hy] = tr[i], prev = tr[Math.max(0, i - 1)];
    const dx = hx - prev[0], dy = hy - prev[1];
    if (dx) this.face = dx > 0 ? 1 : -1;
    const onGround = [..."#="].includes(this.at(hx >> 4, hy >> 4)) && (hy & 15) === 0;
    const an = dy < 0 ? "jump" : dy > 0 && !onGround ? "fall" : dx ? "run" : "idle";
    if (an !== this.anim) { if (fx && an === "jump" && this.anim !== "jump") Sound.jump(); this.anim = an; this.animT = 0; } else this.animT++;
    for (const c of this.critters) { if (c.dead) { c.deadT++; continue; } this.advance(c);
      const w = c.cfg.w || 12, ch = c.cfg.h || 10;
      if (hx + 4 > c.x - w / 2 && hx - 4 < c.x + w / 2 && hy > c.y - ch && hy - 12 < c.y && dy > 0 && hy <= c.y - ch + 6) { c.dead = true; if (fx) { Sound.tone(160, 0.12, "square", 0.04, 0, 0.5); this.puff(c.x, c.y - 6, PAL.bone); } } }
    for (const f of this.fireflies) if (!f.got && Math.abs(f.x - hx) < 9 && hy - 14 < f.y + 5 && hy > f.y - 5) { f.got = true; this.got++; if (fx) { Sound.chime(); this.puff(f.x, f.y, PAL.fly); } }
    for (const l of [...this.lanterns, this.goal].filter(Boolean)) if (!l.on && Math.abs(l.x - hx) < 10 && Math.abs(l.y - hy) < 24) { l.on = true; if (fx) { l.goal ? (Sound.fanfare(), this.showBanner("通关！", 2200)) : Sound.chord(67); this.puff(l.x, l.y - 18, PAL.gold, 18); } }
    for (const l of [...this.lanterns, this.goal].filter(Boolean)) if (l.on) l.t++;
    this.f++;
  }
  puff(x, y, c, n = 10) { for (let i = 0; i < n; i++) { const a = Math.random() * 7; this.fx.push({ x, y, vx: Math.cos(a) * 1.2, vy: Math.sin(a) * 1.2 - 0.6, life: 30, c }); } }
  seek(f, snap) { if (f < this.f) this.reset(); while (this.f < f) this.tick(false); this.cam = null; this.range.value = f; }
  loop() {
    let last = performance.now(), acc = 0, endWait = 0;
    const step = (now) => {
      if (!this.alive || !this.cv.isConnected) return;
      const dt = Math.min(0.1, (now - last) / 1000); last = now;
      if (this.playing) {
        if (this.f >= this.trace.length) { endWait += dt; if (endWait > 2.6) { endWait = 0; this.load((this.li + 1) % this.v.levels.length); } }
        else { acc += dt * 60 * this.speed; while (acc >= 1 && this.f < this.trace.length) { this.tick(true); acc -= 1; } this.range.value = this.f; }
      }
      this.draw(dt); requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }
  spr(name, anim, t, x, y, flip) {
    const s = this.sprites[name]; if (!s?.img) return false;
    const names = s.anims.map((a) => a.name);
    let n = anim; for (const alt of [anim + "_s", anim.replace(/_[ew]$/, ""), anim.replace(/_[ew]$/, "") + "_s", "idle_e", "idle", "default", names[0]]) { if (names.includes(n)) break; n = alt; }
    const a = s.anims.find((q) => q.name === n); if (!a) return false;
    let f = Math.floor(t / 60 * (a.fps || 8)); f = a.loop === false ? Math.min(f, a.count - 1) : f % a.count;
    const [cw, ch] = s.cell, [ox, oy] = s.origin || [cw / 2, ch];
    this.x.drawImage(s.img, f * cw, (a.row || 0) * ch, cw, ch, Math.round(x - ox), Math.round(y - oy), cw, ch);
    return true;
  }
  draw(dt) {
    const x = this.x, A = this.A, tr = this.trace, i = Math.min(this.f, tr.length - 1), [hx, hy] = tr[i];
    const maxX = Math.max(0, this.gw * 16 - 320), maxY = Math.max(0, this.gh * 16 - 180);
    const tx = Math.max(0, Math.min(maxX, hx - 160)), ty = Math.max(0, Math.min(maxY, hy - 20 - 90));
    if (!this.cam) this.cam = [tx, ty]; else { const k = 1 - Math.exp(-6 * dt * this.speed); this.cam[0] += (tx - this.cam[0]) * k; this.cam[1] += (ty - this.cam[1]) * k; }
    const cx = Math.round(this.cam[0]), cy = Math.round(this.cam[1]);
    x.fillStyle = "#181425"; x.fillRect(0, 0, 320, 180);
    for (const [img, f] of [[A.sky, 0], [A.far, 0.08], [A.mid, 0.25], [A.near, 0.5]]) { if (!img) continue; const off = -((cx * f) % 320); for (let k = -1; k < 3; k++) x.drawImage(img, Math.round(off + k * 320), 0); }
    x.drawImage(this.terrain, -cx, -cy);
    x.save(); x.translate(-cx, -cy);
    const T = this.f;
    for (const l of [...this.lanterns, this.goal].filter(Boolean)) {
      if (l.on) { const g = x.createRadialGradient(l.x, l.y - 16, 0, l.x, l.y - 16, 40); g.addColorStop(0, "rgba(254,174,52,.35)"); g.addColorStop(1, "transparent"); x.fillStyle = g; x.fillRect(l.x - 40, l.y - 56, 80, 80); }
      this.spr(l.goal ? "shrine" : "lantern", l.on ? "on" : "off", l.t, l.x, l.y);
    }
    for (const n of this.npcs) this.spr(n.sprite, "idle_w", T, n.x, n.y);
    for (const f of this.fireflies) if (!f.got) {
      const g = x.createRadialGradient(f.x, f.y, 0, f.x, f.y, 10); g.addColorStop(0, "rgba(254,231,97,.35)"); g.addColorStop(1, "transparent"); x.fillStyle = g; x.fillRect(f.x - 10, f.y - 10, 20, 20);
      const s = this.sprites.firefly; if (s?.img) x.drawImage(s.img, ((Math.floor(T / 7.5) + f.f) % 6) * 10, 0, 10, 10, f.x - 5, f.y - 5 + Math.round(Math.sin((T + f.f * 10) / 20)), 10, 10);
      else { x.fillStyle = PAL.fly; x.fillRect(f.x - 1, f.y - 1, 3, 3); }
    }
    for (const c of this.critters) {
      if (c.dead && c.deadT > 40) continue;
      const nm = c.cfg.sprite || c.cfg.id, base = c.dead ? "death" : c.cfg.ai === "walker" ? "walk" : "idle";
      this.spr(nm, `${base}_${c.dir > 0 ? "e" : "w"}`, c.dead ? c.deadT : c.t, c.x, c.y);
    }
    const anim = { idle: "idle", run: "run", jump: "jump", fall: "fall" }[this.anim] + (this.face > 0 ? "_e" : "_w");
    x.fillStyle = "rgba(0,0,0,.3)"; x.fillRect(hx - 5, hy - 1, 10, 2);
    if (!this.spr("hero", anim, this.animT, hx, hy)) { x.fillStyle = PAL.rose; x.fillRect(hx - 4, hy - 14, 8, 14); }
    this.fx = this.fx.filter((p) => { p.x += p.vx; p.y += p.vy; p.vy += 0.03; p.life--; x.globalAlpha = p.life / 30; x.fillStyle = p.c; x.fillRect(Math.round(p.x), Math.round(p.y), 2, 2); return p.life > 0; }); x.globalAlpha = 1;
    x.restore();
    this.wt = (this.wt || 0) + dt;
    drawWeather(x, this.v.side_kit.meta.weather || ({ storm: "rain", snow: "snow", desert: "dust", cavern: "motes", meadow: "pollen", ruins: "leaves" })[this.v.side_kit.meta.theme], this.wt, cx + 160);
    // HUD
    x.fillStyle = "rgba(15,11,25,.6)"; x.fillRect(4, 4, 62, 13);
    const ff = this.sprites.firefly; if (ff?.img) x.drawImage(ff.img, (Math.floor(T / 8) % 6) * 10, 0, 10, 10, 6, 5, 10, 10);
    x.font = "10px 'Fusion Pixel', monospace"; x.fillStyle = PAL.fly; x.textBaseline = "top"; x.fillText(`${this.got}/${this.fireflies.length}`, 19, 5);
    x.fillStyle = "rgba(234,212,170,.8)"; x.textAlign = "right"; x.fillText(`${this.li + 1}. ${this.l.title}`, 316, 166); x.textAlign = "left";
    this.tm.textContent = `${(this.f / 60).toFixed(1)}s / ${(tr.length / 60).toFixed(1)}s`;
  }
}


/* ================================================================ top-down room tour
   Draws each room with the same rules as world/room.gd (floor variants, walls, props, torches) and stages a little run:
   the hero walks a shortest path to every enemy, strikes it, then heads for the exit. A dramatisation, not a bot log. */
class Tour {
  constructor(v) {
    this.v = v; this.ri = 0; this.speed = 1; this.playing = true; this.alive = true;
    this.cv = h("canvas", { class: "px", width: 320, height: 180 }); this.x = this.cv.getContext("2d"); this.x.imageSmoothingEnabled = false;
    this.banner = h("div", { class: "banner" }, "");
    this.pp = h("button", { class: "iconbtn", onclick: () => { this.playing = !this.playing; this.pp.textContent = this.playing ? "❚❚" : "▶"; } }, "❚❚");
    this.sp = h("button", { class: "btn", onclick: () => { this.speed = this.speed === 1 ? 2 : 1; this.sp.textContent = this.speed + "×"; } }, "1×");
    this.tm = h("span", { class: "tm" }, "");
    this.lvsel = h("div", { class: "lvsel" }, v.rooms.map((r, i) => h("button", { onclick: () => this.load(i) }, `${i + 1}`)));
    this.el = h("div", {}, h("div", { class: "player" }, this.cv, this.banner, this.lvsel, h("div", { class: "ctl" }, this.pp, h("span", { class: "grow note" }, "房间巡礼"), this.sp, this.tm)),
      h("div", { class: "grouph mt" }, "按游戏里同样的规则摆出每个房间，并演示一遍：主角沿最短路线清掉敌人，再走向出口。这是示意演出，真实试玩数据看「验收」页里的机器人报告。"));
    this.assets().then(() => { this.load(0); this.loop(); });
  }
  stop() { this.alive = false; }
  async assets() {
    const v = this.v, kit = v.manifest.env_kit, L = (u) => loadImg(u).catch(() => null);
    this.k = {};
    for (const n of ["wall", "wall_torch", "wall_banner", "door", "floor_0", "floor_1", "floor_2", "floor_3", "barrel", "crate", "pot", "pillar", "brazier", "bones"]) this.k[n] = await L(`/files/${v.id}/assets/${kit}/${n}/${n}.png`);
    this.sprites = {};
    for (const a of v.asset_list) if (a.sprite) this.sprites[a.name] = { ...a.sprite, img: await L(a.sprite.png) };
    this.en = Object.fromEntries((v.enemies || []).map((e) => [e.id, e]));
  }
  load(i) {
    this.ri = i; const r = this.v.rooms[i]; this.r = r; $$("button", this.lvsel).forEach((b, j) => b.classList.toggle("on", j === i));
    this.lay = r.layout; this.gw = Math.max(...r.layout.map((l) => l.length)); this.gh = r.layout.length;
    this.ents = []; this.hero = null; this.exit = null; this.fx = []; this.t = 0; this.done = 0;
    this.lay.forEach((row, y) => [...row].forEach((c, x) => {
      const p = [x * 16 + 8, y * 16 + 12];
      if (c === "P") this.hero = { x: p[0], y: p[1], dir: "s", anim: "idle", at: 0, path: [], hit: 0 };
      else if (c === "E") this.exit = [x, y];
      else if (c === "K") this.ents.push({ kind: "npc", sprite: "keeper", x: p[0], y: p[1] });
      else if (c === "C") this.ents.push({ kind: "chest", sprite: "chest", x: p[0], y: p[1] });
      else if (r.legend?.[c]) { const cfg = this.en[r.legend[c]] || {}; this.ents.push({ kind: "enemy", sprite: cfg.sprite || r.legend[c], x: p[0], y: p[1], hx: p[0], hy: p[1], dir: "s", dead: false, dt: 0, gx: x, gy: y, boss: (cfg.hp || 0) >= 8 }); }
    }));
    if (!this.hero) this.hero = { x: 24, y: 28, dir: "s", anim: "idle", at: 0, path: [], hit: 0 };
    this.ox = Math.round((320 - this.gw * 16) / 2); this.oy = Math.round((180 - this.gh * 16) / 2) + 6;
    this.plan(); this.showBanner(r.title || r.name, 1400);
  }
  showBanner(t, ms) { this.banner.textContent = t; this.banner.classList.add("on"); clearTimeout(this._bt); this._bt = setTimeout(() => this.banner.classList.remove("on"), ms); }
  open(x, y) { const c = this.lay[y]?.[x]; return c != null && !"#TBDoc pIFxC".replace(" ", "").includes(c) && c !== " " && c !== "K"; }
  bfs(from, goalFn) {
    const key = (x, y) => y * 1000 + x, prev = new Map([[key(...from), null]]), q = [from];
    while (q.length) { const [x, y] = q.shift(); if (goalFn(x, y)) { const path = []; let k = key(x, y), c = [x, y]; while (c) { path.unshift(c); const pk = prev.get(key(...c)); c = pk; } return path; }
      for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const nx = x + dx, ny = y + dy; if (prev.has(key(nx, ny)) || !this.open(nx, ny)) continue; prev.set(key(nx, ny), [x, y]); q.push([nx, ny]); } }
    return null;
  }
  plan() {
    // visit enemies nearest-first, then the exit
    let cur = [Math.floor(this.hero.x / 16), Math.floor(this.hero.y / 16)]; this.script = [];
    const left = this.ents.filter((e) => e.kind === "enemy");
    while (left.length) {
      left.sort((a, b) => Math.hypot(a.gx - cur[0], a.gy - cur[1]) - Math.hypot(b.gx - cur[0], b.gy - cur[1]));
      const e = left.shift(); const path = this.bfs(cur, (x, y) => Math.abs(x - e.gx) + Math.abs(y - e.gy) <= 1);
      if (!path) continue; this.script.push({ path, target: e }); cur = path[path.length - 1];
    }
    if (this.exit) { const path = this.bfs(cur, (x, y) => x === this.exit[0] && y === this.exit[1]) || this.bfs(cur, (x, y) => Math.abs(x - this.exit[0]) + Math.abs(y - this.exit[1]) <= 1); if (path) this.script.push({ path, exit: true }); }
    this.step = 0; this.wp = 1;
  }
  tick(dt) {
    this.t += dt; const H = this.hero; H.at += dt;
    for (const e of this.ents) if (e.kind === "enemy") {
      if (e.dead) { e.dt += dt; continue; }
      const a = this.t * 1.3 + e.gx; e.x = e.hx + Math.round(Math.sin(a) * 5); e.y = e.hy + Math.round(Math.sin(a * 0.7) * 3);
      const dx = H.x - e.x, dy = H.y - e.y; e.dir = Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? "e" : "w") : dy > 0 ? "s" : "n";
    }
    if (H.hit > 0) { H.hit -= dt; return; }
    const s = this.script[this.step];
    if (!s) { this.done += dt; if (this.done > 1.6) this.load((this.ri + 1) % this.v.rooms.length); return; }
    const wp = s.path[Math.min(this.wp, s.path.length - 1)], tx = wp[0] * 16 + 8, ty = wp[1] * 16 + 12, dx = tx - H.x, dy = ty - H.y, d = Math.hypot(dx, dy), v = 64 * dt;
    if (d > 0.5 && s.path.length > 1) { H.x += dx / d * Math.min(v, d); H.y += dy / d * Math.min(v, d); H.dir = dirOf(dx, dy); this.setAnim("walk"); }
    else if (this.wp < s.path.length - 1) this.wp++;
    else if (s.target) {
      const e = s.target; H.dir = dirOf(e.x - H.x, e.y - H.y); this.setAnim("attack"); H.hit = 0.42; e.dead = true; e.dt = 0;
      Sound.tone(200, 0.08, "square", 0.04, 0, 0.5); setTimeout(() => Sound.tone(90, 0.12, "sine", 0.08), 120);
      for (let i = 0; i < 12; i++) { const a = Math.random() * 7; this.fx.push({ x: e.x, y: e.y - 8, vx: Math.cos(a) * 1.4, vy: Math.sin(a) * 1.4 - 0.5, life: 26, c: i % 2 ? PAL.gold : PAL.ember }); }
      this.step++; this.wp = 1;
    } else { this.setAnim("idle"); this.step++; this.wp = 1; if (s.exit) { Sound.chord(67); this.showBanner("通往下一间", 1200); } }
  }
  setAnim(a) { if (this.hero.anim !== a) { this.hero.anim = a; this.hero.at = 0; } }
  spr(name, anim, dir, t, x, y) {
    const s = this.sprites[name]; if (!s?.img) return false;
    const names = s.anims.map((a) => a.name);
    let n = `${anim}_${dir}`; for (const alt of [`${anim}_${dir[0]}`, `${anim}_s`, anim, `idle_${dir}`, "idle_s", "closed", names[0]]) { if (names.includes(n)) break; n = alt; }
    const a = s.anims.find((q) => q.name === n); if (!a) return false;
    let f = Math.floor(t * (a.fps || 8)); f = a.loop === false ? Math.min(f, a.count - 1) : f % a.count;
    const [cw, ch] = s.cell, [ox, oy] = s.origin || [cw / 2, ch];
    this.x.drawImage(s.img, f * cw, (a.row || 0) * ch, cw, ch, Math.round(x - ox), Math.round(y - oy), cw, ch); return true;
  }
  draw() {
    const x = this.x, K = this.k, ox = this.ox, oy = this.oy, T = this.t;
    x.fillStyle = "#0f0b19"; x.fillRect(0, 0, 320, 180);
    x.save(); x.translate(ox, oy);
    const fl = ["floor_0", "floor_0", "floor_0", "floor_0", "floor_1", "floor_2", "floor_3", "floor_3"];
    this.lay.forEach((row, yy) => [...row].forEach((c, xx) => { if (c === " ") return; const im = K[fl[(xx * 7 + yy * 13 + (xx * yy) % 5) % fl.length]]; if (im) x.drawImage(im, xx * 16, yy * 16); }));
    if (this.exit) { const g = x.createRadialGradient(this.exit[0] * 16 + 8, this.exit[1] * 16 + 8, 0, this.exit[0] * 16 + 8, this.exit[1] * 16 + 8, 16); g.addColorStop(0, `rgba(44,232,245,${0.35 + 0.15 * Math.sin(T * 4)})`); g.addColorStop(1, "transparent"); x.fillStyle = g; x.fillRect(this.exit[0] * 16 - 8, this.exit[1] * 16 - 8, 32, 32); }
    // y-sorted: walls, props, entities, hero
    const items = [];
    const W = { "#": "wall", T: "wall_torch", B: "wall_banner", D: "door" }, PR = { o: "barrel", c: "crate", p: "pot", I: "pillar", F: "brazier", x: "bones" };
    this.lay.forEach((row, yy) => [...row].forEach((c, xx) => {
      if (W[c]) items.push([yy * 16 + 16, () => { const im = K[W[c]]; if (im) x.drawImage(im, xx * 16, yy * 16 + 16 - 32); if (c === "T") this.flame(xx * 16 + 8, yy * 16 - 2); }]);
      else if (PR[c]) items.push([yy * 16 + 14, () => { const im = K[PR[c]]; if (im) x.drawImage(im, xx * 16 + 8 - (im.width >> 1), yy * 16 + 14 - im.height); if (c === "F") this.flame(xx * 16 + 8, yy * 16 - 12 + 14 - 16); }]);
    }));
    for (const e of this.ents) {
      if (e.kind === "enemy" && e.dead && e.dt > 1) continue;
      items.push([e.y, () => this.spr(e.sprite, e.kind === "chest" ? "closed" : e.dead ? "death" : e.kind === "enemy" ? "walk" : "idle", e.dir || "s", e.dead ? e.dt : T + (e.gx || 0) * 0.3, e.x, e.y)]);
    }
    const H = this.hero;
    items.push([H.y, () => { x.fillStyle = "rgba(0,0,0,.3)"; x.beginPath(); x.ellipse(H.x, H.y, 6, 2.5, 0, 0, 7); x.fill(); this.spr("hero", H.anim, H.dir, H.at, H.x, H.y); }]);
    items.sort((a, b) => a[0] - b[0]).forEach((i) => i[1]());
    this.fx = this.fx.filter((p) => { p.x += p.vx; p.y += p.vy; p.life--; x.globalAlpha = p.life / 26; x.fillStyle = p.c; x.fillRect(Math.round(p.x), Math.round(p.y), 2, 2); return p.life > 0; }); x.globalAlpha = 1;
    x.restore();
    // warm vignette
    const g = x.createRadialGradient(160, 90, 60, 160, 90, 200); g.addColorStop(0, "transparent"); g.addColorStop(1, "rgba(15,11,25,.65)"); x.fillStyle = g; x.fillRect(0, 0, 320, 180);
    drawWeather(x, "motes", T, 0);
    x.font = "10px 'Fusion Pixel', monospace"; x.textBaseline = "top"; x.fillStyle = "rgba(234,212,170,.85)"; x.textAlign = "right"; x.fillText(`${this.ri + 1}. ${this.r.title || this.r.name}`, 316, 166); x.textAlign = "left";
    const left = this.ents.filter((e) => e.kind === "enemy" && !e.dead).length; x.fillStyle = PAL.rose; x.fillText(`敌人 ${left}`, 6, 5);
    this.tm.textContent = `${this.ri + 1} / ${this.v.rooms.length}`;
  }
  flame(px, py) { const s = this.sprites.fx_flame; const T = this.t; if (s?.img) { const f = Math.floor(T * 10 + px) % 6; this.x.drawImage(s.img, f * 16, 0, 16, 16, px - 8, py - 12, 16, 16); } const g = this.x.createRadialGradient(px, py, 0, px, py, 22); g.addColorStop(0, `rgba(247,118,34,${0.25 + 0.05 * Math.sin(T * 9 + px)})`); g.addColorStop(1, "transparent"); this.x.fillStyle = g; this.x.fillRect(px - 22, py - 22, 44, 44); }
  loop() {
    let last = performance.now();
    const step = (now) => { if (!this.alive || !this.cv.isConnected) return; const dt = Math.min(0.05, (now - last) / 1000) * this.speed; last = now; if (this.playing) this.tick(dt); this.draw(); requestAnimationFrame(step); };
    requestAnimationFrame(step);
  }
}
function dirOf(dx, dy) { const a = Math.atan2(dy, dx), k = Math.round(a / (Math.PI / 4)); return ["e", "se", "s", "sw", "w", "nw", "n", "ne"][(k + 8) % 8]; }

/* ================================================================ weather: same closed-form particles as world/weather.gd */
const wrnd = (i, k) => { const v = Math.sin(i * 12.9898 + k * 78.233) * 43758.5453; return v - Math.floor(v); };
const wwrap = (v, m) => v - Math.floor(v / m) * m;
function drawWeather(c, kind, t, cx) {
  const rect = (x, y, w, h, col) => { c.fillStyle = col; c.fillRect(x, y, w, h); };
  if (kind === "rain") {
    c.lineWidth = 1;
    for (let i = 0; i < 110; i++) { const sp = 0.8 + 0.5 * wrnd(i, 3), x = wwrap(wrnd(i, 1) * 380 - 70 * t * sp - cx * 0.9, 380) - 30, y = wwrap(wrnd(i, 2) * 220 + 280 * t * sp, 220) - 20;
      c.strokeStyle = `rgba(191,217,255,${0.28 + 0.2 * wrnd(i, 4)})`; c.beginPath(); c.moveTo(x + 0.5, y); c.lineTo(x - 1.5, y + 7 * sp); c.stroke(); }
    const slot = Math.floor(t / 6), ph = t - slot * 6; if (wrnd(slot, 9) < 0.45 && (ph < 0.08 || (ph > 0.16 && ph < 0.22))) rect(0, 0, 320, 180, "rgba(217,230,255,.22)");
  } else if (kind === "snow") {
    for (let i = 0; i < 80; i++) { const sp = 0.5 + wrnd(i, 3), x = wwrap(wrnd(i, 1) * 360 + Math.sin(t * 1.3 + i) * 6 - 8 * t - cx * (0.4 + 0.4 * sp), 360) - 20, y = wwrap(wrnd(i, 2) * 200 + 16 * t * sp, 200) - 10, s = sp > 1.2 ? 2 : 1;
      rect(Math.round(x), Math.round(y), s, s, `rgba(255,255,255,${0.55 + 0.35 * wrnd(i, 5)})`); }
  } else if (kind === "dust") {
    for (let i = 0; i < 70; i++) { const sp = 0.6 + wrnd(i, 3), x = wwrap(wrnd(i, 1) * 380 - 110 * t * sp - cx * 0.7, 380) - 30, y = wrnd(i, 2) * 190 + Math.sin(t * 2 + i) * 3;
      rect(Math.round(x), Math.round(y), sp < 1.2 ? 1 : 4, 1, `rgba(242,199,133,${0.25 + 0.3 * wrnd(i, 4)})`); }
  } else if (kind === "motes" || kind === "pollen") {
    const n = kind === "motes" ? 46 : 26;
    for (let i = 0; i < n; i++) { const x = Math.round(wwrap(wrnd(i, 1) * 340 + Math.sin(t * 0.7 + i) * 10 - cx * 0.5, 340) - 10), y = Math.round(wwrap(wrnd(i, 2) * 200 - 7 * t * (0.5 + wrnd(i, 3)), 200) - 10);
      const a = 0.25 + 0.5 * (0.5 + 0.5 * Math.sin(t * 2 + i * 1.7)), rgb = kind === "motes" ? "219,115,204" : "255,235,128", aa = kind === "motes" ? a : a * 0.7;
      rect(x - 1, y - 1, 3, 3, `rgba(${rgb},${aa * 0.25})`); rect(x, y, 1, 1, `rgba(${rgb},${aa})`); }
  } else if (kind === "leaves") {
    for (let i = 0; i < 18; i++) { const x = wwrap(wrnd(i, 1) * 360 + Math.sin(t * 1.1 + i) * 14 - 20 * t - cx * 0.8, 360) - 20, y = wwrap(wrnd(i, 2) * 200 + 14 * t * (0.6 + wrnd(i, 3)), 200) - 10, f = Math.sin(t * 3 + i) > 0;
      rect(Math.round(x), Math.round(y), f ? 2 : 1, f ? 1 : 2, "rgba(99,199,77,.8)"); }
  }
}

/* ================================================================ settings: which engine the craftsman runs on, keys, usage */
const fmtTok = (n) => (n >= 1e6 ? (n / 1e6).toFixed(1) + "M" : n >= 1e3 ? (n / 1e3).toFixed(1) + "k" : String(n || 0));
const fmtCost = (c) => (c ? "$" + (c < 0.01 ? c.toFixed(4) : c.toFixed(2)) : "免费");
const shortModel = (m) => String(m || "").replace(/^[^/]+\//, "").replace(/-free$/, " (free)");
function engineLabel(mini) { const s = Engine.s; return !s || s.backend !== "opencode" ? "Claude Code" : (mini ? "" : "OpenCode · ") + shortModel(s.model); }
function usageLine(ev) {
  const t = ev.tokens; if (!t) return ev.cost ? ` · ${fmtCost(ev.cost)}` : "";
  return ` · ${fmtTok(t.input)} 入 / ${fmtTok(t.output)} 出 · ${ev.backend === "claude" && ev.cost ? "$" + ev.cost.toFixed(3) : fmtCost(ev.cost)}`;
}
const Engine = {
  s: null, views: new Set(),
  async load() { try { this.set(await api.get("/api/settings")); } catch (e) { /* server without settings */ } },
  set(s) {
    this.s = { ...(this.s || {}), ...s };
    const oc = this.s.backend === "opencode";
    $("#engineText").textContent = engineLabel(); $("#engineBtn").classList.toggle("oc", oc);
    for (const v of this.views) { if (!v.el.isConnected) { this.views.delete(v); continue; } $("span", v.engine).textContent = engineLabel(true); v.engine.title = engineLabel() + " · 点这里换模型"; v.engine.classList.toggle("oc", oc); }
  },
};
$("#engineBtn").onclick = () => Settings.open();
$("#gearBtn").onclick = () => Settings.open();

const Settings = {
  async open(tab = "engine", backend) {
    $(".modal")?.remove(); Sound.click();
    const box = h("div", { class: "sheet panel" }, h("div", { class: "loading" }, "正在清点工具…"));
    const o = h("div", { class: "modal", onclick: (e) => { if (e.target === o) this.close(); } }, box);
    document.body.append(o); this.o = o; this.box = box;
    addEventListener("keydown", this.esc = (e) => { if (e.key === "Escape") this.close(); });
    let m, u;
    try { [m, u] = await Promise.all([api.get("/api/models"), api.get("/api/usage")]); } catch (e) { box.replaceChildren(h("p", {}, "设置读取失败：" + e)); return; }
    this.cat = m.providers; this.s = m.settings; this.u = u;
    this.draft = { backend: backend || this.s.backend, model: this.s.model, concept_model: this.s.concept_model || "" };
    this.prov = (this.draft.model || "opencode/").split("/")[0];
    this.render(tab);
  },
  close() { this.o?.remove(); this.o = null; removeEventListener("keydown", this.esc); },
  render(tab) {
    this.tabName = tab || this.tabName || "engine";
    const tabs = h("div", { class: "tabs" }, [["engine", "工匠的引擎"], ["usage", "用量"]].map(([k, n]) => h("button", { class: this.tabName === k ? "on" : "", onclick: () => this.render(k) }, n)));
    const body = this.tabName === "usage" ? this.usageView() : this.engineView();
    this.box.replaceChildren(h("div", { class: "sheet-hd" }, h("div", {}, h("b", {}, "设置"), h("span", {}, "选一个大脑给工匠：Claude Code 原样不变，或者让 OpenCode 接任意模型")), tabs,
      h("button", { class: "iconbtn", onclick: () => this.close(), title: "关闭" }, "×")), body);
  },
  engineView() {
    const d = this.draft, oc = this.s.opencode || {}, cc = !!this.s.claude;
    const card = (id, title, sub, ok, note) => h("button", { class: "eng" + (d.backend === id ? " on" : "") + (ok ? "" : " off"), onclick: () => { d.backend = id; Sound.jump(); this.render(); } },
      h("b", {}, title), h("span", {}, sub), h("em", {}, note));
    const ocNote = oc.installed ? "v" + oc.version + (oc.bundled ? " · 自带" : "")
      : oc.bundle?.state === "downloading" ? "准备中 " + pct(oc.bundle) : "点我准备";
    const wrap = h("div", { class: "sheet-body" },
      h("div", { class: "engs" },
        card("claude", "Claude Code", "本机 claude 命令行 · 原来的工匠", cc, cc ? "用你的 Claude 登录" : "未安装"),
        card("opencode", "OpenCode", "开源外壳 · 75+ 家模型 · 可本地", oc.installed, ocNote)));
    if (d.backend === "opencode") wrap.append(oc.installed ? this.ocView() : this.ocPrepView(oc));
    else if (!cc) wrap.append(this.claudeSetupView());
    else wrap.append(h("p", { class: "note" }, "工匠调用本机的 Claude Code，用你登录的账号，行为和以前完全一样。费用在 Claude 那边结算，面板只记录每次的 token 和花费。"));
    const ready = d.backend === "opencode" ? oc.installed : cc;
    const saveBtn = h("button", { class: "btn hot", disabled: !ready, title: ready ? "" : "这个引擎还没准备好", onclick: () => this.save(saveBtn) }, "换上这个引擎");
    wrap.append(h("div", { class: "row end" }, h("button", { class: "btn", onclick: () => this.close() }, "取消"), saveBtn));
    return wrap;
  },
  // OpenCode ships with the workshop: a pinned build is fetched into .tools/ on first launch. This shows that fetch.
  ocPrepView(oc) {
    const b = oc.bundle || {}, cmd = "python3 gameforge/studio/opencode_bundle.py";
    const bar = h("div", { class: "prep-bar" }, h("i", { style: { width: (b.total ? Math.round(100 * b.done / b.total) : 4) + "%" } }));
    const start = h("button", { class: "btn hot", onclick: async () => { start.disabled = true; this.s.opencode = { ...oc, bundle: await api.post("/api/opencode/install", {}) }; Sound.chord(64); this.render(); } },
      b.state === "error" ? "↻ 再试一次" : "⬇ 现在准备 OpenCode");
    const body = b.state === "downloading"
      ? [h("p", { class: "note" }, `工坊自带的 OpenCode ${b.version} 正在下载到项目的 .tools/（只下一次，${mb(b.total) || "约 200 MB"}）${b.source ? " · 来自 " + b.source : ""}`), bar,
         h("p", { class: "note" }, `${b.done ? mb(b.done) + " / " + (mb(b.total) || "…") : "正在连接…"} · 下好会自动切到模型选择，不用装任何东西`)]
      : b.state === "error"
      ? [h("p", { class: "note bad" }, "下载没成功：" + b.error), h("div", { class: "row" }, start),
         h("p", { class: "note" }, "也可以在项目目录的终端里运行这一行，然后回来刷新："), copyRow(cmd)]
      : !b.package
      ? [h("p", { class: "note bad" }, "这台电脑的系统/架构没有现成的 OpenCode 包。"), copyRow("npm i -g opencode-ai@" + (b.version || "1.19.6"))]
      : [h("p", { class: "note" }, `OpenCode 是工坊自带的，不用自己安装。点一下就把固定版本 ${b.version} 下载到项目的 .tools/（约 200 MB，只下一次，不进 git）。`), h("div", { class: "row" }, start)];
    if (b.state === "downloading") this.poll ??= setTimeout(async () => {
      this.poll = null; if (!this.o) return;
      const st = await api.get("/api/opencode/status").catch(() => null); if (!st || !this.o) return;
      if (st.installed) { Sound.fanfare(); toast("⚙️", "OpenCode 准备好了", "v" + st.version + " · 选个模型就能用"); return this.open("engine", "opencode"); }
      this.s.opencode = st; if (this.tabName === "engine" && this.draft.backend === "opencode") this.render();
    }, 800);
    return h("div", { class: "oc prep" }, ...body);
  },
  claudeSetupView() {
    return h("div", { class: "oc prep" },
      h("p", { class: "note" }, "这台电脑上没找到 claude 命令。Claude Code 要用你自己的账号登录，所以没法跟工坊一起打包：在终端运行下面这行安装，再运行一次 claude 按提示登录，然后重启面板。"),
      copyRow(this.s.claude_install || "curl -fsSL https://claude.ai/install.sh | bash"),
      h("p", { class: "note" }, "不想装的话，点右边的 OpenCode：工坊自带，带 free 的模型不用 Key。"));
  },
  ocView() {
    const d = this.draft, P = this.cat.find((p) => p.id === this.prov) || this.cat[0];
    const provs = h("div", { class: "provs" }, this.cat.map((p) => h("button", { class: "chip" + (p.id === P.id ? " on" : ""), onclick: () => { this.prov = p.id; Sound.click(); this.render(); } },
      p.name, p.has_key || (p.local && p.models.length) || p.key_optional ? h("i", { class: "ok" }, "●") : null)));
    const q = h("input", { class: "field search", placeholder: `在 ${P.models.length} 个模型里找…`, oninput: () => fill() });
    const list = h("div", { class: "models" });
    const fill = () => {
      const k = q.value.trim().toLowerCase();
      const ms = P.models.filter((m) => !k || (m.id + m.name).toLowerCase().includes(k)).slice(0, 60);
      list.replaceChildren(...(ms.length ? ms.map((m) => h("button", { class: "model" + (d.model === m.id ? " on" : ""), onclick: () => { d.model = m.id; Sound.chime(); fill(); this.renderPick(); } },
        h("b", {}, m.name), h("code", {}, m.id),
        h("span", { class: "tags" }, m.free ? h("i", { class: "t free" }, "免费") : null, m.local ? h("i", { class: "t" }, "本地") : null,
          m.vision ? h("i", { class: "t eye" }, "识图") : h("i", { class: "t dim" }, "不识图"),
          m.context ? h("i", { class: "t" }, fmtTok(m.context) + " 上下文") : null,
          m.cost_in != null && !m.free ? h("i", { class: "t" }, `$${m.cost_in}/$${m.cost_out} 每百万`) : null)))
        : [h("p", { class: "note" }, P.local ? (P.installed ? "Ollama 里还没有模型。终端运行 ollama pull qwen3 之类拉一个，再回来。" : "这台电脑没装 Ollama。装好并拉取模型后，这里会列出来。") : "没有找到")]));
    };
    fill();
    const key = this.keyRow(P);
    this.pickEl = h("div", { class: "pick" }); this.renderPick();
    return h("div", { class: "oc" }, h("label", {}, "提供方"), provs, h("p", { class: "note" }, P.hint), key, h("label", {}, "模型"), q, list, this.pickEl);
  },
  keyRow(P) {
    if (!P.env) return null;
    const saved = this.s.keys?.[P.id];
    const inp = h("input", { type: "password", class: "field key", autocomplete: "off", placeholder: saved ? `已保存 ${saved}，留空不改` : (P.key_optional ? "可不填" : `填 ${P.name} 的 API Key`) });
    const put = h("button", { class: "btn", onclick: async () => { if (!inp.value.trim()) return; const s = await api.post("/api/settings", { keys: { [P.id]: inp.value.trim() } }); inp.value = ""; this.s = { ...this.s, ...s }; P.has_key = true; Sound.chord(72); toast("🔑", "Key 存好了", `${P.name} · 只存在这台电脑上`); this.render(); } }, "保存 Key");
    const clr = saved ? h("button", { class: "btn ghost", onclick: async () => { const s = await api.post("/api/settings", { clear_keys: [P.id] }); this.s = { ...this.s, ...s }; P.has_key = false; this.render(); } }, "清除") : null;
    return h("div", { class: "row" }, inp, put, clr);
  },
  renderPick() {
    const d = this.draft, res = h("span", { class: "result" });
    const test = h("button", { class: "btn", onclick: async () => {
      test.disabled = true; test.classList.add("busy"); res.className = "result"; res.textContent = "正在敲门…";
      const r = await api.post("/api/settings/test", { model: d.model }); test.disabled = false; test.classList.remove("busy");
      if (r.ok) { res.className = "result ok"; res.textContent = `通了 · ${r.seconds}s · 回答「${r.reply}」`; Sound.fanfare(); burstAt(test, 50, [PAL.mint, PAL.fly, PAL.sky]); }
      else { res.className = "result bad"; res.textContent = r.error || "没通"; Sound.fail(); }
    } }, "测试连接");
    const concept = h("select", { class: "field", onchange: (e) => (d.concept_model = e.target.value) },
      h("option", { value: "" }, "开炉定制：跟上面同一个"),
      this.cat.flatMap((p) => p.models.filter((m) => m.free || p.has_key || m.local).slice(0, 25).map((m) => h("option", { value: m.id, selected: d.concept_model === m.id }, `开炉定制：${p.name} · ${m.name}`))));
    this.pickEl.replaceChildren(h("div", { class: "row" }, h("b", { class: "cur" }, "当前：" + d.model), test, res), h("div", { class: "row" }, concept));
  },
  async save(btn) {
    const s = await api.post("/api/settings", this.draft); this.s = { ...this.s, ...s }; Engine.set(s);
    Sound.fanfare(); burstAt(btn, 80, [PAL.fly, PAL.gold, PAL.ember, PAL.sky]);
    toast(s.backend === "opencode" ? "⚙️" : "🔥", "工匠换上了新引擎", s.backend === "opencode" ? "OpenCode · " + shortModel(s.model) : "Claude Code");
    setTimeout(() => this.close(), 450);
  },
  usageView() {
    const u = this.u || {}, t = u.total || {};
    const stat = (n, l, c) => h("div", { class: "stat" }, h("b", { style: { color: c } }, n), h("span", {}, l));
    const table = (obj, label) => h("table", { class: "utab" }, h("tr", {}, h("th", {}, label), h("th", {}, "次数"), h("th", {}, "输入"), h("th", {}, "输出"), h("th", {}, "花费")),
      Object.entries(obj || {}).sort((a, b) => (b[1].input + b[1].output) - (a[1].input + a[1].output)).map(([k, v]) =>
        h("tr", {}, h("td", {}, k), h("td", {}, v.runs), h("td", {}, fmtTok(v.input)), h("td", {}, fmtTok(v.output)), h("td", {}, fmtCost(v.cost)))));
    const last = u.recent?.[0];
    return h("div", { class: "sheet-body" },
      h("div", { class: "stats" }, stat(t.runs || 0, "次工匠运行", PAL.fly), stat(fmtTok(t.input), "输入 token", PAL.sky), stat(fmtTok(t.output), "输出 token", PAL.mint), stat(fmtCost(t.cost), "累计花费", PAL.ember)),
      last ? h("p", { class: "note" }, `最近一次：${last.project} · ${last.backend} · ${shortModel(last.model)} · ${fmtTok(last.input)} 入 / ${fmtTok(last.output)} 出 · ${fmtCost(last.cost)}${last.error ? " · 没做完" : ""}`) : h("p", { class: "note" }, "还没有记录：让工匠干一次活就有了"),
      h("label", {}, "按模型"), table(u.by_model, "后端 · 模型"), h("label", {}, "按项目"), table(u.by_project, "项目"),
      h("p", { class: "note" }, "Claude Code 的花费是它按 API 价格折算的参考值，用订阅账号登录时不会另外扣钱；OpenCode 的花费按所选模型的标价计算，免费模型记为 0。"));
  },
};

/* ================================================================ boot */
(async function boot() {
  let s = { last_seq: 0 };
  try { s = await loadState(); } catch (e) { console.warn(e); }
  W.bootSeq = s.last_seq || 0;
  connect(Math.max(0, (s.last_seq || 0) - 400)); // catch up on the recent past so a running job's progress shows
  Engine.load();
  render();
  document.addEventListener("pointerdown", () => Sound.init(), { once: true });
})();
