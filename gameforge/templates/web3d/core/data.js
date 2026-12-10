// Game data exported from the design docs (data/<table>.json, listed in data/index.json) and settings.
// Data.table(name) → the whole JSON; Data.row(table, id) → one row of a {rows: [...]} table; Data.tr(key, ...args) →
// the UI string in the current language with %s/%d filled in. Works in the browser (fetch) and in Node (Data.use()).
const tables = {};
let strings = {};

const SETTINGS_KEY = "gameforge.settings";
const store = globalThis.localStorage;

export const Data = {
  lang: "zh",
  tables,
  async load(base = "data/") {
    const idx = await (await fetch(base + "index.json", { cache: "no-store" })).json();
    await Promise.all(idx.files.map(async (f) => {
      const r = await fetch(base + f, { cache: "no-store" });
      tables[f.replace(/\.json$/, "")] = await r.json();
    }));
    this._index();
    const s = this.settings();
    if (s.lang) this.lang = s.lang;
  },
  /** Node / tests: hand the tables over directly ({ "player": {...}, "dialogue/keeper_intro": {...} }). */
  use(t) { Object.assign(tables, t); this._index(); },
  _index() {
    strings = {};
    for (const r of tables.strings?.rows || []) strings[r.id] = r;
  },
  table(name) { return tables[name] ?? {}; },
  rows(name) { const t = tables[name]; return Array.isArray(t) ? t : t?.rows || t?.levels || []; },
  row(name, id) { return this.rows(name).find((r) => r.id === id) || {}; },
  project() { return tables.project || {}; },
  has(key) { return key in strings; },
  tr(key, ...args) {
    const r = strings[key];
    let s = r ? (r[this.lang] ?? r.zh ?? key) : key;
    let i = 0;
    return String(s).replace(/%0?\d*[sd]/g, (m) => (i < args.length ? (m.endsWith("d") ? String(Math.trunc(args[i++])) : String(args[i++])) : m));
  },
  /** A data row's localized field: field_en when the language is English and it exists. */
  field(row, f) { return (this.lang !== "zh" && row?.[`${f}_${this.lang}`]) || row?.[f] || ""; },
  settings() { try { return JSON.parse(store?.getItem(SETTINGS_KEY) || "{}"); } catch (e) { return {}; } },
  saveSettings(patch) { const s = { ...this.settings(), ...patch }; store?.setItem(SETTINGS_KEY, JSON.stringify(s)); if (s.lang) this.lang = s.lang; return s; },
};
export const tr = (...a) => Data.tr(...a);

/** Save slots in localStorage, namespaced by game (SYS-SAVE). */
export const Save = {
  ns() { return "gameforge." + (Data.project().name || "game") + "."; },
  get(key, dflt = null) { try { const v = store?.getItem(this.ns() + key); return v == null ? dflt : JSON.parse(v); } catch (e) { return dflt; } },
  set(key, v) { store?.setItem(this.ns() + key, JSON.stringify(v)); },
};
