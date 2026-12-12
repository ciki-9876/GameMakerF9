// Map statistics for the beat chart and PROTO-02 (forge map_beats runs this): draws the floor for many seeds and
// plays the smart and random bots on it. Prints one JSON object. Not a test file (the runner skips it).
//   node tests/map_stats.mjs [seeds=200] [floor=1]
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { Data } from "../core/data.js";
import { mapRules, buildMap, fightPools, mapProblems, beats, routes, INTENSITY } from "../game/map.js";
import { playRun } from "../game/bot.js";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const t = {};
for (const f of JSON.parse(fs.readFileSync(path.join(root, "data", "index.json"), "utf8")).files)
  t[f.replace(/\.json$/, "")] = JSON.parse(fs.readFileSync(path.join(root, "data", f), "utf8"));
Data.use(t);
const N = +(process.argv[2] || 200), floor = +(process.argv[3] || 1);
const R = mapRules(Data);
if (!R) { console.log(JSON.stringify({ error: "no map table" })); process.exit(0); }
const pools = fightPools(Data, floor);
const out = { seeds: N, rows: R.rows, intensity: INTENSITY, problems: 0, attempts: 0, elite_fork: 0, camp_shop: 0,
              kinds: {}, rows_mean: [], rows_rest: [], routes: 0, sample: null, bots: {} };
const sums = Array(R.rows + 1).fill(0), rest = Array(R.rows + 1).fill(0), counts = Array(R.rows + 1).fill(0);
for (let s = 1; s <= N; s++) {
  const m = buildMap(R, s * 7919, floor, pools);
  out.attempts += m.attempts;
  if (mapProblems(m).length) out.problems++;
  const rs = routes(m), kinds = (r) => r.map((id) => m.nodes[id].kind);
  out.routes += rs.length;
  // a breather (campfire, shop or event) within every 3 steps of a route
  const calm = (k) => ["campfire", "shop", "event"].includes(k);
  for (const r of rs) { const ks = kinds(r); out.route_n = (out.route_n || 0) + 1;
    if (ks.slice(0, -1).every((_, i, a) => i > a.length - 3 || a.slice(i, i + 3).some(calm))) out.breather3 = (out.breather3 || 0) + 1; }
  if (new Set(rs.map((r) => kinds(r).filter((k) => k === "elite").length)).size >= 2) out.elite_fork++;
  if (rs.some((r) => kinds(r).includes("campfire") && kinds(r).includes("shop"))) out.camp_shop++;
  for (const n of m.nodes) {
    out.kinds[n.kind] = (out.kinds[n.kind] || 0) + 1;
    sums[n.row] += INTENSITY[n.kind]; counts[n.row]++;
    if (["campfire", "shop", "event"].includes(n.kind)) rest[n.row]++;
  }
  if (s === 1) out.sample = { nodes: m.nodes.map((n) => ({ id: n.id, row: n.row, x: n.x, kind: n.kind, next: n.next, fight: n.fight || null })), beats: beats(m) };
}
out.rows_mean = sums.map((v, i) => +(v / counts[i]).toFixed(2));
out.rows_rest = rest.map((v, i) => +(v / counts[i]).toFixed(2));
out.routes = +(out.routes / N).toFixed(1);
out.breather3 = +((out.breather3 || 0) / out.route_n).toFixed(3);
for (const mode of ["smart", "random"]) {
  const per = [];
  for (let s = 1; s <= N; s++) per.push(playRun(Data, s * 7919, mode));
  const types = { many_elites: 0, no_elites: 0, one_elite: 0 }, camp = { lantern: 0, heal: 0 };
  for (const p of per) types[p.elites >= 2 ? "many_elites" : p.elites === 0 ? "no_elites" : "one_elite"]++;
  out.bots[mode] = { win: per.filter((p) => p.won).length / N, elites: per.reduce((a, p) => a + p.elites, 0) / N,
                     route_types: types, shop: per.filter((p) => p.route.includes("shop")).length / N,
                     campfire: per.reduce((a, p) => a + p.route.filter((k) => k === "campfire").length, 0) / N,
                     event: per.reduce((a, p) => a + p.route.filter((k) => k === "event").length, 0) / N,
                     hp_end: per.reduce((a, p) => a + p.hp, 0) / N, gold_end: per.reduce((a, p) => a + p.gold, 0) / N };
}
console.log(JSON.stringify(out));
