// gameforge web3d core: boots a 3D game module and runs it in one of three modes, chosen by the URL.
//   normal       requestAnimationFrame loop (dt clamped to 1/20 s)
//   ?check=S     headless check: S seconds of game time at a fixed 60 Hz (render every 10th step), then
//                document.title = "CHECK:" + JSON {ok, errors, frames, scene, state}  (read back by web_run)
//   ?shot=T      screenshot: T seconds of game time, then a few rendered frames and title "SHOT"  (web_screenshot)
//   ?bot=1       the game's own autopilot plays (game.bot(ctx, dt) each step)
//   ?gl=1        force WebGL2 in the tsl style (headless browsers have no WebGPU adapter)
// A game module default-exports { scene, async init(ctx), update(dt, ctx), render(ctx), bot?(ctx, dt), state?(ctx) }.
// ctx: { Q, Data, tr, hud, asset(name), bot, t, toast(text) }. UI text goes through tr() and the strings table.
import { Data, tr } from "./data.js";

export const Q = new URLSearchParams(location.search);
window.__engine = true;
const errors = [];
const note = (e) => { if (errors.length < 40) errors.push(String(e && (e.stack || e.message) || e).slice(0, 400)); };
addEventListener("error", (e) => note(e.error || e.message));
addEventListener("unhandledrejection", (e) => note(e.reason));
const cerr = console.error.bind(console);
console.error = (...a) => { note(a.map(String).join(" ")); cerr(...a); };

/** Asset URL: single-file builds embed assets in window.__ASSETS; otherwise assets/models/<name>. */
export function asset(name) {
  if (window.__ASSETS && window.__ASSETS[name]) return window.__ASSETS[name];
  return /[/.]/.test(name) && !name.endsWith(".glb") ? name : "assets/models/" + (name.endsWith(".glb") ? name : name + ".glb");
}

function hudApi() {
  const root = document.getElementById("hud");
  let toastEl = null, toastT = 0;
  return {
    root,
    panel(css, html = "") { const d = document.createElement("div"); d.className = "panel"; d.style.cssText = css; d.innerHTML = html; root.appendChild(d); return d; },
    toast(text, sec = 2.2) {
      if (!toastEl) { toastEl = document.createElement("div"); toastEl.className = "toast"; root.appendChild(toastEl); }
      toastEl.textContent = text; toastEl.style.opacity = 1; toastT = sec;
    },
    tick(dt) { if (toastEl && toastT > 0 && (toastT -= dt) <= 0) toastEl.style.opacity = 0; },
  };
}

export async function start(game) {
  const boot = document.getElementById("boot");
  const check0 = Q.has("check"), shot0 = Q.has("shot");
  if (check0 || shot0) {   // hold the load event until the run is done (the test server answers __hold when we call __done)
    const img = new Image(); img.src = "__hold?" + Date.now(); img.style.display = "none"; document.body.appendChild(img);
  }
  try { await Data.load("data/"); } catch (e) { /* a page opened on its own (no data/) still runs with key fallbacks */ }
  document.title = tr("title.name") !== "title.name" ? tr("title.name") : document.title;
  const hud = hudApi();
  const ctx = { Q, Data, tr, hud, asset, bot: Q.get("bot") === "1", t: 0, toast: (s, d) => hud.toast(s, d), errors };
  const check = Q.has("check") ? +Q.get("check") || 8 : null;
  const shot = Q.has("shot") ? +Q.get("shot") || 0 : null;
  try {
    await game.init(ctx);
  } catch (e) {
    note(e);
    if (check !== null) return finish(game, ctx, 0);
    boot.textContent = "failed to start: " + (e.message || e);
    throw e;
  }
  boot.remove();
  const step = (dt) => {
    if (ctx.bot && game.bot) game.bot(ctx, dt);
    game.update(dt, ctx);
    hud.tick(dt);
    ctx.t += dt;
  };
  if (check !== null || shot !== null) {
    const n = Math.round((check ?? shot) * 60);
    let i = 0;
    for (; i < n; i++) {
      try { step(1 / 60); if (check !== null && i % 10 === 0) game.render(ctx); }
      catch (e) { note(e); break; }
      if (i % 120 === 119) await new Promise((r) => setTimeout(r, 0));
    }
    if (check !== null) return finish(game, ctx, i);
    // keep drawing the frozen frame: a headless screenshot grabs whichever frame is current, and a WebGL canvas
    // without preserveDrawingBuffer is blank between frames
    let k = 0;
    const hold = () => { try { game.render(ctx); } catch (e) { note(e); } if (++k === 3) { document.title = "SHOT"; window.__shot = true; fetch("__done").catch(() => {}); } requestAnimationFrame(hold); };
    requestAnimationFrame(hold);
    return;
  }
  let last = performance.now();
  const loop = (now) => {
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    try { step(dt); game.render(ctx); } catch (e) { note(e); cerr(e); }
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
}

function finish(game, ctx, frames) {
  let state = null;
  try { state = game.state ? game.state(ctx) : null; } catch (e) { note(e); }
  document.title = "CHECK:" + JSON.stringify({ ok: errors.length === 0, errors, frames, scene: game.scene || "main", state });
  fetch("__done").catch(() => {});
}
