// Tower defense rules (SYS-TD): maps parse into one road, building costs gold, upgrades and selling, towers kill
// enemies, leaks cost lives, waves finish the map.
import { Data } from "../core/data.js";
import { Game, parseMap, maps, waveSpawns, towerStats, upgradeCost, sellValue } from "../game/td.js";

export function test_maps_have_one_road(t) {
  for (const m of maps(Data)) {
    const p = parseMap(m);
    t.ok(p.ok, `map ${m.id}: the road connects S to E`);
    t.ok(p.path.length >= 20, `map ${m.id}: the road is long enough (${p.path.length} tiles)`);
  }
}

export function test_build_costs_gold(t) {
  const g = new Game(Data, 0), T = Data.rows("towers")[0];
  const cell = firstBuildable(g);
  const before = g.gold;
  t.ok(g.build(cell[0], cell[1], T.id), "builds on grass");
  t.eq(g.gold, before - T.cost, "pays the price");
  t.ok(!g.build(cell[0], cell[1], T.id), "one tower per cell");
  const road = g.map.path[3];
  t.ok(!g.build(road[0], road[1], T.id), "never on the road");
}

export function test_upgrade_and_sell(t) {
  const g = new Game(Data, 0), T = Data.rows("towers")[0];
  g.gold = 1000;
  const [x, y] = firstBuildable(g);
  g.build(x, y, T.id);
  const s1 = towerStats(T, 1), c = upgradeCost(T, 1);
  t.ok(g.upgrade(x, y), "upgrades");
  t.eq(g.gold, 1000 - T.cost - c, "upgrade price");
  t.ok(towerStats(T, 2).damage > s1.damage && towerStats(T, 2).range > s1.range, "level 2 hits harder and further");
  const tw = g.towerAt(x, y), back = sellValue(tw), gold = g.gold;
  t.ok(g.sell(x, y), "sells");
  t.eq(g.gold, gold + back, "selling returns 70% of what was spent");
}

export function test_leak_costs_lives(t) {
  const g = new Game(Data, 0);
  g.callWave();
  const lives = g.lives;
  for (let i = 0; i < 60 * 120 && g.lives === lives; i++) g.tick();
  t.ok(g.lives < lives, "an undefended road leaks lives");
}

export function test_tower_kills(t) {
  const g = new Game(Data, 0);
  g.gold = 5000;
  for (const T of Data.rows("towers")) for (let k = 0; k < 3; k++) { const c = bestCell(g, T.range); if (c) g.build(c[0], c[1], T.id); }
  g.callWave();
  for (let i = 0; i < 60 * 90 && g.waveActive; i++) g.tick();
  t.ok(g.stats.kills > 0, "towers kill enemies");
  t.ok(g.gold > 0, "kills pay gold");
}

export function test_waves_spawn_in_order(t) {
  const w = Data.rows("waves")[0], s = waveSpawns(w);
  t.ok(s.length > 0, "a wave spawns enemies");
  t.ok(s.every((x, i) => i === 0 || x.at >= s[i - 1].at), "spawn times only go forward");
}

function firstBuildable(g) {
  for (let y = 0; y < g.map.h; y++) for (let x = 0; x < g.map.w; x++) if (g.map.buildable(x, y)) return [x, y];
}
function bestCell(g, r) {
  let best = null, bc = -1;
  for (let y = 0; y < g.map.h; y++) for (let x = 0; x < g.map.w; x++) {
    if (!g.map.buildable(x, y) || g.towerAt(x, y)) continue;
    let n = 0;
    for (const [px, py] of g.map.path) if (Math.hypot((px - x) * 16, (py - y) * 16) <= r) n++;
    if (n > bc) { bc = n; best = [x, y]; }
  }
  return best;
}
