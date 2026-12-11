// Branching map (SYS-MAP): a floor is `rows` rows of 2–4 nodes joined by non-crossing paths, then the boss. Nodes are
// fight, elite, campfire, shop, event; the row before the boss is all campfires and the first row all fights. Every
// floor is repaired until it has (a) a route through both a campfire and a shop and (b) two routes whose elite counts
// differ, so the route is a real bet (PROTO-02). Pure logic and seeded: the same seed always draws the same map.
// Turned on by a `map` table (row id "rules"); without it the run stays the old ladder of fights.
import { rng } from "../core/engine.js";

export const MAP = {
  rows: 6, min_width: 2, max_width: 4,
  weights: { fight: 0.5, event: 0.18, elite: 0.15, campfire: 0.1, shop: 0.07 },
  no_elite_rows: 1,                          // the first N rows never have an elite
  ramp: 0.6,                                 // tension rises up the floor: elites ×(1−ramp) early … ×(1+ramp) late, events the other way
  gold: { fight: [10, 16], elite: [25, 32], boss: 60 },
  campfire: { lantern: 2, heal: 0.3 },
  shop: { common: 22, rare: 48, remove: 35, offer: 3 },
  floors: 1,
};
export const KINDS = ["fight", "elite", "campfire", "shop", "event", "boss"];
/** How tense each kind of node is, 1–10 (the beat chart reads these). */
export const INTENSITY = { fight: 5, elite: 8, campfire: 1, shop: 2, event: 3, boss: 10 };

export const mapRules = (Data) => {
  const r = Data.row("map", "rules");
  return r && r.id ? { ...MAP, ...r, weights: { ...MAP.weights, ...(r.weights || {}) }, gold: { ...MAP.gold, ...(r.gold || {}) },
    campfire: { ...MAP.campfire, ...(r.campfire || {}) }, shop: { ...MAP.shop, ...(r.shop || {}) } } : null;
};

function weighted(rand, w) {
  const tot = Object.values(w).reduce((a, b) => a + b, 0);
  let x = rand() * tot;
  for (const [k, v] of Object.entries(w)) { if ((x -= v) <= 0) return k; }
  return Object.keys(w)[0];
}

/** The node mix of row r: no elites before no_elite_rows; with ramp, elites grow and events shrink towards the boss. */
export function rowWeights(R, r) {
  const k = R.rows > 3 ? (r - 1) / (R.rows - 3) : 0.5;          // 0 on the second row … 1 on the row before the campfires
  const g = (R.ramp || 0) * (2 * k - 1);
  const w = { ...R.weights, elite: r < R.no_elite_rows ? 0 : R.weights.elite * (1 + g), event: (R.weights.event || 0) * (1 - g) };
  return w;
}

/** Every route from a first-row node to the boss, as lists of node ids. */
export function routes(m) {
  const out = [];
  const walk = (id, path) => {
    const n = m.nodes[id];
    if (n.kind === "boss") { out.push([...path, id]); return; }
    for (const t of n.next) walk(t, [...path, id]);
  };
  for (const n of m.nodes) if (n.row === 0) walk(n.id, []);
  return out;
}

/** What the generator promises (PROTO-02 success criteria 1); returns a list of problems, empty when fine. */
export function mapProblems(m) {
  const rs = routes(m), bad = [];
  const kinds = (r) => r.map((id) => m.nodes[id].kind);
  if (!rs.some((r) => kinds(r).includes("campfire") && kinds(r).includes("shop"))) bad.push("no route through both a campfire and a shop");
  const elites = new Set(rs.map((r) => kinds(r).filter((k) => k === "elite").length));
  if (elites.size < 2) bad.push("every route has the same number of elites");
  for (const n of m.nodes) if (n.row > 0 && n.kind !== "boss" && !m.nodes.some((p) => p.next.includes(n.id))) bad.push(`node ${n.id} unreachable`);
  for (const n of m.nodes) if (n.kind !== "boss" && !n.next.length) bad.push(`node ${n.id} is a dead end`);
  return bad;
}

/** Draw one floor. fightsBy = {fight: [ids], elite: [ids], boss: [ids]} from the fights table. */
export function buildMap(R, seed, floor = 1, fightsBy = {}) {
  for (let attempt = 0; attempt < 40; attempt++) {
    const rand = rng(seed * 31 + floor * 7 + attempt * 101);
    const nodes = [], rows = [];
    for (let r = 0; r < R.rows; r++) {
      const w = R.min_width + Math.floor(rand() * (R.max_width - R.min_width + 1));
      rows.push([]);
      for (let i = 0; i < w; i++) {
        const kind = r === 0 ? "fight" : r === R.rows - 1 ? "campfire" : weighted(rand, rowWeights(R, r));
        const n = { id: nodes.length, row: r, col: i, w, x: (i + 0.5) / w, kind, next: [] };
        nodes.push(n); rows[r].push(n);
      }
    }
    const boss = { id: nodes.length, row: R.rows, col: 0, w: 1, x: 0.5, kind: "boss", next: [] };
    nodes.push(boss);
    // non-crossing edges: node i of a row reaches the nodes of the next row whose index range overlaps its own share
    for (let r = 0; r < R.rows - 1; r++) {
      const a = rows[r], b = rows[r + 1];
      for (const n of a) {
        const lo = Math.floor((n.col * b.length) / a.length), hi = Math.ceil(((n.col + 1) * b.length) / a.length) - 1;
        for (let j = lo; j <= Math.max(lo, hi); j++) n.next.push(b[j].id);
        const nextLo = Math.floor(((n.col + 1) * b.length) / a.length);          // where the right neighbour starts
        if (hi === lo && rand() < 0.35 && lo + 1 < b.length && nextLo >= lo + 1) n.next.push(b[lo + 1].id);   // an extra fork, never crossing
      }
    }
    for (const n of rows[R.rows - 1]) n.next.push(boss.id);
    // no two campfires or shops in a row on one path (a rest beat should not repeat)
    for (const n of nodes) for (const t of n.next) {
      const m = nodes[t];
      if (["campfire", "shop"].includes(n.kind) && m.kind === n.kind && m.row < R.rows - 1) m.kind = "event";
    }
    const m = { floor, seed, rows: R.rows, nodes };
    // repairs: a shop on some route, then a fork in elite counts
    const rs = routes(m), kinds = (r) => r.map((id) => nodes[id].kind);
    if (!rs.some((r) => kinds(r).includes("shop"))) {
      const mids = nodes.filter((n) => n.row >= 2 && n.row < R.rows - 2 && n.kind !== "elite");
      if (mids.length) mids[Math.floor(rand() * mids.length)].kind = "shop";
    }
    if (new Set(routes(m).map((r) => kinds(r).filter((k) => k === "elite").length)).size < 2) {
      const mids = nodes.filter((n) => n.row >= Math.max(1, R.no_elite_rows) && n.row < R.rows - 1 && n.kind === "fight");
      if (mids.length) mids[Math.floor(rand() * mids.length)].kind = "elite";
    }
    if (mapProblems(m).length) continue;
    // fights are drawn now so the map is fully decided by the seed; a pool is reused only when it runs out
    const bag = {};
    for (const n of nodes) {
      // normal fights: the easy pool in the first half of the floor, the hard pool (tier 2) after it
      const key = n.kind === "fight" && n.row >= Math.floor(R.rows / 2) && (fightsBy.fight_hard || []).length ? "fight_hard" : n.kind;
      const pool = fightsBy[key] || [];
      if (!pool.length || !["fight", "elite", "boss"].includes(n.kind)) continue;
      if (!bag[key]?.length) bag[key] = [...pool];
      const b = bag[key];
      n.fight = b.splice(Math.floor(rand() * b.length), 1)[0];
    }
    m.attempts = attempt + 1;
    return m;
  }
  throw new Error(`map generation failed (seed ${seed}, floor ${floor})`);
}

/** The fights table split by kind (a fight without kind is a normal fight, tier 2 = the hard half of the floor; the
 *  last one by n is the boss when no row says boss). */
export function fightPools(Data, floor = 1) {
  const F = [...Data.rows("fights")].filter((f) => (f.floor || 1) === floor).sort((a, b) => a.n - b.n);
  const by = { fight: [], fight_hard: [], elite: [], boss: [] };
  for (const f of F) by[f.kind === "elite" ? "elite" : f.kind === "boss" ? "boss" : (f.tier || 1) >= 2 ? "fight_hard" : "fight"].push(f.id);
  if (!by.boss.length && F.length) {
    by.boss.push(F[F.length - 1].id);
    for (const k of ["fight", "fight_hard"]) by[k] = by[k].filter((id) => id !== by.boss[0]);
  }
  if (!by.fight.length) { by.fight = by.fight_hard; by.fight_hard = []; }
  if (!by.elite.length) by.elite = by.fight_hard.length ? by.fight_hard : by.fight;   // no elites yet: hardest fights stand in
  return by;
}

/** Route intensity for the beat chart: per row, the mean / min / max intensity over all routes, and the routes'
 *  elite-count spread. */
export function beats(m) {
  const rs = routes(m), rows = [];
  for (let r = 0; r <= m.rows; r++) {
    const ks = m.nodes.filter((n) => n.row === r).map((n) => INTENSITY[n.kind]);
    rows.push({ row: r + 1, mean: ks.reduce((a, b) => a + b, 0) / ks.length, min: Math.min(...ks), max: Math.max(...ks),
                kinds: m.nodes.filter((n) => n.row === r).map((n) => n.kind) });
  }
  const elites = rs.map((r) => r.filter((id) => m.nodes[id].kind === "elite").length);
  return { rows, routes: rs.length, elites: [Math.min(...elites), Math.max(...elites)] };
}
