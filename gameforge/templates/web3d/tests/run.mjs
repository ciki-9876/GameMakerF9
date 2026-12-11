// Headless test runner (Node, no browser): loads data/ and the asset index, then runs every tests/test_*.mjs
// (each exported function named test_* gets t with t.ok(cond, msg) / t.eq(got, want, msg)) and every tests/bot_*.mjs
// (export async function run() → a report with ok/won) and tests/check_*.mjs (export check() → [{gate, ok, detail}],
// the genre's own QA gates). Prints one JSON object: {unit: [...], bots: [...], checks: [...]}.
//   node tests/run.mjs [filter]
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { Data } from "../core/data.js";
import { Assets } from "../core/assets.js";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const filter = process.argv[2] || "";

function loadData() {
  const dir = path.join(root, "data");
  const idx = JSON.parse(fs.readFileSync(path.join(dir, "index.json"), "utf8"));
  const t = {};
  for (const f of idx.files) t[f.replace(/\.json$/, "")] = JSON.parse(fs.readFileSync(path.join(dir, f), "utf8"));
  Data.use(t);
  const ai = path.join(root, "assets", "index.json");
  if (fs.existsSync(ai)) for (const s of JSON.parse(fs.readFileSync(ai, "utf8")).sprites) Assets.meta[s.name] = s;
}

const out = { unit: [], bots: [], checks: [] };
try { loadData(); } catch (e) { out.unit.push({ name: "load data", ok: false, msg: String(e) }); }
const files = fs.readdirSync(path.join(root, "tests")).filter((f) => /^(test|bot|check)_.*\.mjs$/.test(f) && f.includes(filter)
  && (!f.startsWith("check_") || filter.startsWith("check"))).sort();   // checks only when asked: they replay bots
for (const f of files) {
  let mod;
  try { mod = await import(pathToFileURL(path.join(root, "tests", f)).href); }
  catch (e) { out.unit.push({ name: f, ok: false, msg: "import failed: " + (e.stack || e).toString().slice(0, 400) }); continue; }
  if (f.startsWith("check_")) {        // genre QA gates: export function check() → [{gate, ok, detail}]
    try { for (const c of await mod.check()) out.checks.push({ file: f, ...c }); }
    catch (e) { out.checks.push({ file: f, gate: "?", ok: false, detail: String(e.stack || e).slice(0, 400) }); }
    continue;
  }
  if (f.startsWith("bot_")) {
    const t0 = Date.now();
    try { const r = await mod.run(); out.bots.push({ name: f, file: f, ...r, ok: r.ok ?? r.won, wall_s: (Date.now() - t0) / 1000 }); }
    catch (e) { out.bots.push({ name: f, file: f, ok: false, won: false, events: [String(e.stack || e).slice(0, 400)] }); }
    continue;
  }
  for (const [name, fn] of Object.entries(mod)) {
    if (!name.startsWith("test_") || typeof fn !== "function") continue;
    const checks = [];
    const t = {
      ok: (c, msg = "") => checks.push({ ok: !!c, msg }),
      eq: (got, want, msg = "") => checks.push({ ok: JSON.stringify(got) === JSON.stringify(want), msg: `${msg}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}` }),
    };
    try { await fn(t); } catch (e) { checks.push({ ok: false, msg: "threw: " + (e.stack || e).toString().slice(0, 400) }); }
    const bad = checks.filter((c) => !c.ok);
    out.unit.push({ name: `${f.replace(/\.mjs$/, "")}::${name}`, ok: checks.length > 0 && !bad.length, checks: checks.length, msg: bad.map((c) => c.msg).join("; ") || (checks.length ? "" : "no checks") });
  }
}
console.log(JSON.stringify(out));
