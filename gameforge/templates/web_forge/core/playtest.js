// Playtest telemetry (only loaded in playtest kits made by the playtest_kit tool, which sets window.GF_PLAYTEST).
// Privacy (knowledge card E-DARK): nothing is recorded before the player agrees; ids are random and anonymous; no names,
// no contact details, no browser fingerprint. The session goes back to the developer's own studio (same-origin POST to
// cfg.endpoint) or, when the kit is played elsewhere, as a JSON file the player sends back by hand. No third parties.
// All visible text comes from cfg.text so the kit can be localised by the tool (no hard-coded UI strings here).

const cfg = globalThis.GF_PLAYTEST || {};
if (/[?&]pt_auto=1/.test(globalThis.location?.search || "")) cfg.auto = true;   // unattended runs (playtest_kit auto_runs)
const T = cfg.text || {};
const KEY = "gf_playtest_" + (cfg.project || "game");
const MAX_EVENTS = 6000;
let S = null;       // the current session
let E = null;       // Engine
let done = false;

const rid = () => Math.random().toString(36).slice(2, 10);
const anon = () => { try { let a = localStorage.getItem("gf_playtest_anon"); if (!a) { a = "p_" + rid(); localStorage.setItem("gf_playtest_anon", a); } return a; } catch (_) { return "p_" + rid(); } };
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (_) { /* storage full or blocked */ } };

function el(tag, css, html) { const d = document.createElement(tag); if (css) d.style.cssText = css; if (html != null) d.innerHTML = html; return d; }
const BOX = "position:fixed;inset:0;display:grid;place-items:center;background:rgba(15,11,25,.92);z-index:50;font:14px 'FusionPixel',monospace;color:#e8e1d3;letter-spacing:1px";
const CARD = "max-width:520px;padding:22px 26px;border:2px solid #3a2f55;background:#1a1428;line-height:1.7";
const BTN = "font:inherit;margin:10px 10px 0 0;padding:6px 14px;border:2px solid #f2a65a;background:#2b2140;color:#ffd79a;cursor:pointer";

function consent() {
  if (cfg.auto) return Promise.resolve(true);
  return new Promise((res) => {
    const box = el("div", BOX), card = el("div", CARD);
    card.append(el("div", "font-size:18px;color:#ffd79a;margin-bottom:8px", T.title || ""), el("div", "", T.consent || ""));
    const yes = el("button", BTN, T.agree || "OK"), no = el("button", BTN + ";border-color:#5a4d75;color:#b8acd0", T.decline || "No");
    yes.onclick = () => { box.remove(); res(true); };
    no.onclick = () => { box.remove(); res(false); };
    card.append(el("div", "", ""), yes, no);
    box.append(card);
    document.body.append(box);
  });
}

function endButton() {
  if (cfg.auto) return;
  const b = el("button", "position:fixed;right:8px;bottom:8px;z-index:40;font:12px 'FusionPixel',monospace;padding:4px 10px;" +
    "border:1px solid #5a4d75;background:#1a1428;color:#b8acd0;opacity:.75;cursor:pointer", T.end || "End");
  b.onclick = () => finish("button");
  document.body.append(b);
}

function survey() {
  const qs = cfg.survey || [];
  if (cfg.auto || !qs.length) return Promise.resolve(null);
  return new Promise((res) => {
    const box = el("div", BOX), card = el("div", CARD + ";max-height:90vh;overflow:auto");
    card.append(el("div", "font-size:18px;color:#ffd79a;margin-bottom:6px", T.survey_title || ""), el("div", "color:#b8acd0;margin-bottom:8px", T.survey_hint || ""));
    const answers = {};
    for (const q of qs) {
      const row = el("div", "margin:12px 0 4px", q.q);
      card.append(row);
      if (q.kind === "scale") {
        const line = el("div", "");
        for (let v = 1; v <= 5; v++) {
          const b = el("button", BTN + ";margin:4px 6px 0 0;padding:2px 10px", String(v));
          b.onclick = () => { answers[q.id] = v; [...line.children].forEach((c, i) => (c.style.background = i + 1 === v ? "#f2a65a" : "#2b2140")); };
          line.append(b);
        }
        card.append(line);
      } else {
        const t = el("textarea", "width:100%;height:46px;font:inherit;background:#0f0b19;color:#e8e1d3;border:1px solid #3a2f55");
        t.oninput = () => (answers[q.id] = t.value.slice(0, 500));
        card.append(t);
      }
    }
    const send = el("button", BTN, T.submit || "Send"), skip = el("button", BTN + ";border-color:#5a4d75;color:#b8acd0", T.skip || "Skip");
    send.onclick = () => { box.remove(); res(answers); };
    skip.onclick = () => { box.remove(); res(null); };
    card.append(el("div", "", ""), send, skip);
    box.append(card);
    document.body.append(box);
  });
}

async function upload(payload) {
  const body = JSON.stringify(payload);
  if (cfg.endpoint && /^https?:/.test(location.protocol)) {
    try {
      const r = await fetch(cfg.endpoint, { method: "POST", headers: { "Content-Type": "application/json" }, body });
      if (r.ok) return "sent";
    } catch (_) { /* fall through to a file */ }
  }
  if (cfg.auto) return "failed";
  const a = el("a", "");
  a.href = URL.createObjectURL(new Blob([body], { type: "application/json" }));
  a.download = `playtest_${cfg.project}_${payload.session}.json`;
  document.body.append(a); a.click(); a.remove();
  return "file";
}

function notice(text) {
  if (cfg.auto) return;
  const n = el("div", "position:fixed;left:50%;top:12px;transform:translateX(-50%);z-index:60;padding:8px 14px;font:13px 'FusionPixel',monospace;" +
    "background:#1a1428;border:2px solid #f2a65a;color:#ffd79a", text);
  document.body.append(n);
  setTimeout(() => n.remove(), 6000);
}

function payload(reason, answers) {
  return { ...S, ended: new Date().toISOString(), end_reason: reason, game_time: E ? Math.round(E.time * 10) / 10 : 0, survey: answers };
}

/** Called by main.js before boot(): asks consent, starts recording. */
export async function start(engine) {
  E = engine;
  const ok = await consent();
  S = { v: 1, project: cfg.project, build: cfg.build || "", session: "s_" + rid(), player: anon(), consent: ok,
        started: new Date().toISOString(), mode: cfg.auto ? "auto" : "human", bot: engine.query.bot || "", screen: [innerWidth, innerHeight], events: [] };
  if (ok) {
    engine.taps.push((e) => {
      if (done || S.events.length >= MAX_EVENTS) return;
      S.events.push(e);
      if (e.type === "run_end" && !cfg.auto) setTimeout(() => finish("run_end"), 1500);
      if (S.events.length % 20 === 0) save();
    });
    addEventListener("blur", () => engine.log("blur"));
    addEventListener("focus", () => engine.log("focus"));
  }
  addEventListener("pagehide", () => {
    if (done) return;
    engine.log("quit");
    save();
    if (cfg.endpoint && navigator.sendBeacon) navigator.sendBeacon(cfg.endpoint, new Blob([JSON.stringify(payload("quit", null))], { type: "application/json" }));
  });
  save();
  endButton();
  globalThis.GF_PT = { finish, session: () => S };
}

/** Ends the session: questionnaire (human mode), then hand the data back. */
export async function finish(reason = "button") {
  if (done || !S) return;
  done = true;
  const answers = await survey();
  const how = await upload(payload(reason, answers));
  try { localStorage.removeItem(KEY); } catch (_) { /* ignore */ }
  notice(how === "sent" ? T.sent || "" : how === "file" ? T.file || "" : T.failed || "");
  if (cfg.auto) document.documentElement.dataset.playtest = how;
  return how;
}
