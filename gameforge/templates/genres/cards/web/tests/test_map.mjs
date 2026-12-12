// SYS-MAP: the branching map keeps its promises for any seed, the same seed draws the same floor, and a run walks
// node to node (fights, campfire, shop, events) to the boss. Uses the project's `map` table, or the defaults.
import { Data } from "../core/data.js";
import { MAP, mapRules, buildMap, fightPools, mapProblems, routes } from "../game/map.js";
import { Run } from "../game/cards.js";
import { playRun } from "../game/bot.js";

// a project whose own code/ replaces game/cards.js with another map keeps its own tests: skip these
const OURS = typeof Run.prototype.campfire === "function" && typeof Run.prototype.choices === "function";

/** Run fn with a map table in Data (the project's own, else the defaults), then put Data back. */
function withMap(fn) {
  if (!OURS) return;
  const had = Data.tables.map;
  if (!mapRules(Data)) Data.use({ map: [{ id: "rules" }] });
  try { return fn(mapRules(Data)); } finally { if (!had) delete Data.tables.map; }
}

export function test_map_promises(t) {
  if (!OURS) return t.ok(true, "the project's own game code has its own map");
  withMap((R) => {
    let bad = 0;
    for (let s = 1; s <= 200; s++) {
      const m = buildMap(R, s, 1, fightPools(Data, 1));
      if (mapProblems(m).length) bad++;
      const row = (r) => m.nodes.filter((n) => n.row === r);
      if (!row(0).every((n) => n.kind === "fight")) bad++;
      if (!row(R.rows - 1).every((n) => n.kind === "campfire")) bad++;
      if (m.nodes.some((n) => n.kind === "elite" && n.row < R.no_elite_rows)) bad++;
      if (row(R.rows).length !== 1 || row(R.rows)[0].kind !== "boss") bad++;
    }
    t.eq(bad, 0, "200 floors: no broken map, two elite counts, a campfire+shop route, fights first, campfires before the boss");
  });
}

export function test_map_is_seeded(t) {
  if (!OURS) return t.ok(true, "the project's own game code has its own map");
  withMap((R) => {
    const a = buildMap(R, 42, 1, fightPools(Data, 1)), b = buildMap(R, 42, 1, fightPools(Data, 1)), c = buildMap(R, 43, 1, fightPools(Data, 1));
    t.eq(JSON.stringify(a.nodes), JSON.stringify(b.nodes), "same seed, same map");
    t.ok(JSON.stringify(a.nodes) !== JSON.stringify(c.nodes), "another seed, another map");
    t.ok(routes(a).length >= 2, "more than one route");
  });
}

export function test_run_walks_the_map(t) {
  if (!OURS) return t.ok(true, "the project's own game code has its own map");
  withMap(() => {
    for (const s of [3, 5, 8]) {
      const r = playRun(Data, s, "smart");
      t.ok(r.route[0] === "fight", "the first step is a fight");
      t.ok(!r.won || r.route[r.route.length - 1] === "boss", "a won run ends on the boss");
    }
    const run = new Run(Data, 9);
    t.ok(run.choices().length >= 2, "two or more ways in");
    let threw = false;
    try { run.go(run.map.nodes.length - 1); } catch (e) { threw = true; }
    t.ok(threw, "can't jump straight to the boss");
  });
}

export function test_campfire_shop_event(t) {
  if (!OURS) return t.ok(true, "the project's own game code has its own map");
  withMap((R) => {
    const run = new Run(Data, 2);
    run.hp = 10;
    run.campfire("heal");
    t.eq(run.hp, Math.min(run.maxHp, 10 + Math.round(run.maxHp * R.campfire.heal)), "rest heals a share of max HP");
    if (run.L) { run.lantern = 1; run.campfire("lantern"); t.eq(run.lantern, Math.min(run.L.max, 1 + R.campfire.lantern), "oil fills the lantern"); }
    run.gold = 0;
    const item = run.shopOffer()[0];
    t.ok(!run.buy(item), "no gold, no card");
    run.gold = 500;
    const n = run.deck.length;
    t.ok(run.buy(item) && run.deck.length === n + 1, "buying adds the card");
    t.ok(run.removeCard(run.deck[0]) && run.deck.length === n, "removal takes one out");
    t.ok(!run.canChoose({ gold: -9999 }), "a choice you can't pay for is locked");
    run.gold = 0;
    run.choose({ gold: 10, max_hp: 4 });
    t.eq(run.gold, 10, "event gold");
  });
}

export function test_without_map_table_the_ladder_stays(t) {
  if (Data.tables.map) return t.ok(true, "this project has a map");
  const run = new Run(Data, 1);
  t.ok(!run.M && !run.map, "no map table: the old ladder of fights");
  t.ok(MAP.rows >= 3, "defaults exist");
}
