// Shared screens (SYS-UI): the title screen with start / settings, the settings menu (music, sound, shake,
// language, fullscreen) and a pause menu. Games pass a backdrop draw function and what "start" does.
import { Engine, W, H } from "./engine.js";
import { Data, tr } from "./data.js";
import { Audio } from "./audio.js";
import { Input } from "./input.js";
import { Menu, text, COL } from "./ui.js";

const pct = (v) => Math.round((v ?? 0.8) * 100) + "%";

export function settingsEntries() {
  const s = () => Data.settings();
  const bump = (k, d) => { Data.saveSettings({ [k]: Math.max(0, Math.min(1, Math.round(((s()[k] ?? 0.8) + d * 0.1) * 10) / 10)) }); Audio.volumes(); };
  const langs = Object.keys(Data.rows("strings")[0] || { zh: 1 }).filter((k) => k !== "id");
  const nextLang = (d) => { const i = langs.indexOf(Data.lang); Data.saveSettings({ lang: langs[(i + d + langs.length) % langs.length] }); };
  return [
    { key: "set.music", value: () => pct(s().music ?? 0.6), step: (d) => bump("music", d), do: () => bump("music", 1) },
    { key: "set.sfx", value: () => pct(s().sfx), step: (d) => bump("sfx", d), do: () => bump("sfx", 1) },
    { key: "set.shake", value: () => tr(s().shake === false ? "set.off" : "set.on"), step: () => { Data.saveSettings({ shake: s().shake === false }); Engine.shakeOn = s().shake !== false; }, do: () => { Data.saveSettings({ shake: s().shake === false }); Engine.shakeOn = s().shake !== false; } },
    { key: "set.language", value: () => tr("lang." + Data.lang), step: nextLang, do: () => nextLang(1) },
    { key: "set.fullscreen", value: () => tr(globalThis.document?.fullscreenElement ? "set.on" : "set.off"), do: () => { const d = globalThis.document; if (!d) return; d.fullscreenElement ? d.exitFullscreen() : d.documentElement.requestFullscreen?.(); } },
  ];
}

/** Settings as a sub-menu that returns to `back` when closed. */
export function settingsMenu(onClose) {
  let m;
  const items = [...settingsEntries(), { key: "menu.back", do: () => { m.closed = true; onClose?.(); } }];
  m = new Menu("menu.settings", items, 180);
  m.onClose = onClose;
  return m;
}

export class TitleScene {
  /** opts: { backdrop(c, t), start(), music } */
  constructor(opts) { this.o = opts; this.name = "title"; this.t = 0; }
  enter() {
    Engine.shakeOn = Data.settings().shake !== false;
    Audio.music(this.o.music || Data.project().music?.title || "music_title");
    this.menu = new Menu(null, [
      { key: "menu.start", do: () => this.o.start() },
      { key: "menu.settings", do: () => { this.sub = settingsMenu(() => (this.sub = null)); } },
    ], 120);
  }
  tick() {
    this.t += 1 / 60;
    if (this.sub) { this.sub.tick(); if (this.sub?.closed) this.sub = null; return; }
    this.menu.tick();
  }
  draw(c) {
    this.o.backdrop?.(c, this.t);
    text(c, tr("title.name"), W / 2, 34, { align: "center", color: COL.fly });
    text(c, tr("title.tagline"), W / 2, 50, { align: "center", color: COL.bone });
    (this.sub || this.menu).draw(c, W / 2, this.sub ? H / 2 : 116);
    if (Data.has("menu.hint")) text(c, tr("menu.hint"), W / 2, H - 14, { align: "center", color: COL.dim });
  }
}

/** Pause menu (resume / settings / title). Returns an object the play scene ticks and draws while paused. */
export function pauseMenu(onResume, onTitle) {
  const p = { sub: null, menu: null };
  p.menu = new Menu("menu.paused", [
    { key: "menu.resume", do: () => onResume() },
    { key: "menu.settings", do: () => { p.sub = settingsMenu(() => (p.sub = null)); } },
    { key: "menu.to_title", do: () => onTitle() },
  ], 140);
  p.menu.onClose = onResume;
  p.tick = () => { if (p.sub) { p.sub.tick(); return; } p.menu.tick(); };
  p.draw = (c) => { c.fillStyle = "rgba(15,11,25,.55)"; c.fillRect(0, 0, W, H); (p.sub || p.menu).draw(c, W / 2, H / 2); };
  return p;
}
export { Input };
