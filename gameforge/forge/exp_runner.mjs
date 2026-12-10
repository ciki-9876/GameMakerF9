// Experiment worker (forge/experiment.py runs several of these in parallel, one chunk of seeds each).
//   node exp_runner.mjs <web build dir> <job.json>
// job = {entry: "sim_duel.mjs", seeds: [1, 2, …], arms: [{name, config, patch}]}
// For every arm: the design data (web/data) is reset, the arm's patch applied, then the entry's
// run(config, seed) → {…metrics} is called once per seed. One JSON line per run on stdout: {arm, seed, ...result};
// a run that throws prints {arm, seed, error}. Patch: {"table.rowid.col[.sub…]": value}; a string value "*0.6"
// multiplies the number there, "+2" / "-2" adds; a table without rows (a plain object) is addressed "table.key…".
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const [root, jobFile] = process.argv.slice(2);
const job = JSON.parse(fs.readFileSync(jobFile, "utf8"));
const { Data } = await import(pathToFileURL(path.join(root, "core", "data.js")).href);

const dir = path.join(root, "data");
const idx = JSON.parse(fs.readFileSync(path.join(dir, "index.json"), "utf8"));
const pristine = {};
for (const f of idx.files) pristine[f.replace(/\.json$/, "")] = JSON.parse(fs.readFileSync(path.join(dir, f), "utf8"));
const ai = path.join(root, "assets", "index.json");
if (fs.existsSync(ai)) {
  try {
    const { Assets } = await import(pathToFileURL(path.join(root, "core", "assets.js")).href);
    for (const s of JSON.parse(fs.readFileSync(ai, "utf8")).sprites) Assets.meta[s.name] = s;
  } catch (e) { /* logic-only sims don't need sprites */ }
}

function applyPatch(t, patch) {
  for (const [key, val] of Object.entries(patch || {})) {
    const parts = key.split(".");
    const table = t[parts[0]];
    if (table === undefined) throw new Error(`patch ${key}: no table ${parts[0]}`);
    let obj, rest;
    const rows = Array.isArray(table) ? table : table.rows;
    if (Array.isArray(rows)) {
      obj = rows.find((r) => String(r.id) === parts[1]);
      if (!obj) throw new Error(`patch ${key}: no row ${parts[1]} in ${parts[0]}`);
      rest = parts.slice(2);
    } else { obj = table; rest = parts.slice(1); }
    if (!rest.length) throw new Error(`patch ${key}: no column`);
    for (const p of rest.slice(0, -1)) {
      if (obj[p] == null || typeof obj[p] !== "object") obj[p] = {};
      obj = obj[p];
    }
    const last = rest[rest.length - 1];
    if (typeof val === "string" && /^[*+-]-?\d/.test(val)) {
      const cur = Number(obj[last]);
      if (!Number.isFinite(cur)) throw new Error(`patch ${key}: ${obj[last]} is not a number`);
      const n = Number(val.slice(1));
      obj[last] = val[0] === "*" ? cur * n : val[0] === "+" ? cur + n : cur - n;
      if (Number.isInteger(cur) && val[0] !== "*") obj[last] = Math.round(obj[last]);
    } else obj[last] = val;
  }
}

const mod = await import(pathToFileURL(path.join(root, "tests", job.entry)).href);
if (typeof mod.run !== "function") { console.log(JSON.stringify({ fatal: `${job.entry} has no export run(config, seed)` })); process.exit(0); }
for (const arm of job.arms) {
  const t = structuredClone(pristine);
  try { applyPatch(t, arm.patch); }
  catch (e) { console.log(JSON.stringify({ fatal: String(e.message || e) })); process.exit(0); }
  Data.use(t);
  for (const seed of job.seeds) {
    let line;
    try {
      const r = await mod.run({ ...(arm.config || {}) }, seed);
      line = { ...(r || {}), arm: arm.name, seed };
    } catch (e) { line = { arm: arm.name, seed, error: String(e.stack || e).slice(0, 300) }; }
    console.log(JSON.stringify(line));
  }
}
