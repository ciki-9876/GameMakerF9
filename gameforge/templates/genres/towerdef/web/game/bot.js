// Playtest bot (SYS-QA): builds and upgrades towers the way a sensible player would, and calls each wave as soon as
// the field is clear. "smart" spends everything: towers on the cells that cover the most road, a mix of every tower
// type (air-capable towers first when flyers are coming), upgrades once the good cells are taken. "weak" only buys the
// cheapest tower and never upgrades: the numbers gate expects it to lose somewhere, or the game has no challenge.
import { coverage, towerStats, upgradeCost } from "./td.js";

export class TdBot {
  constructor(game, mode = "smart") {
    this.g = game; this.mode = mode; this.cool = 0; this.order = 0;
    const types = game.Data.rows("towers");
    this.types = types;
    this.cells = [];
    for (let y = 0; y < game.map.h; y++) for (let x = 0; x < game.map.w; x++) if (game.map.buildable(x, y)) this.cells.push([x, y]);
  }
  /** Air enemies in the current or next wave. */
  airSoon() {
    const g = this.g, w = g.waves[g.wave] || g.waveDef;
    return !!w?.groups?.some(([id]) => g.Data.row("enemies", id).ai === "flyer") || g.enemies.some((e) => e.air);
  }
  pickType() {
    const g = this.g, airOk = this.towersHittingAir();
    if (this.mode === "weak") return [...this.types].sort((a, b) => a.cost - b.cost)[0];
    if (this.airSoon() && airOk < 2) return this.types.find((t) => t.air) || this.types[0];
    const cycle = this.types.map((t, i) => [t, i]).flatMap(([t, i]) => (i === 0 ? [t, t] : [t]));
    return cycle[this.order % cycle.length];
  }
  towersHittingAir() { return this.g.towers.filter((t) => t.T.air).length; }
  bestCell(T) {
    const g = this.g, r = T.range;
    let best = null, bc = 0;
    for (const [x, y] of this.cells) {
      if (g.towerAt(x, y)) continue;
      const c = coverage(g.map, x, y, r);
      if (c > bc) { bc = c; best = [x, y]; }
    }
    return best && bc >= 3 ? { cell: best, cov: bc } : null;
  }
  /** One decision every few ticks: build, upgrade, or call the next wave. */
  tick() {
    const g = this.g;
    if (g.done || --this.cool > 0) return;
    this.cool = 6;
    const T = this.pickType(), spot = this.bestCell(T);
    if (spot && g.gold >= T.cost && (this.mode === "smart" || g.towers.length < 6)) {
      g.build(spot.cell[0], spot.cell[1], T.id); this.order++; return;
    }
    if (this.mode === "smart" && (!spot || g.towers.length >= 10)) {
      // upgrade the tower that sees the most road, cheapest level first
      const ups = g.towers.filter((t) => t.lvl < g.rules.max_level)
        .map((t) => ({ t, v: coverage(g.map, t.tx, t.ty, towerStats(t.T, t.lvl).range) / t.lvl, c: upgradeCost(t.T, t.lvl) }))
        .sort((a, b) => b.v - a.v);
      if (ups.length && g.gold >= ups[0].c) { g.upgrade(ups[0].t.tx, ups[0].t.ty); return; }
    }
    if (!g.waveActive && g.wave < g.waves.length) {
      const cheapest = Math.min(...this.types.map((t) => t.cost));
      if (g.wave === 0 ? g.gold < cheapest : true) g.callWave();
    }
  }
}

/** Play one map to the end with a bot. Returns a report. */
export function playMap(Game, Data, index, mode = "smart", seed = 7) {
  const g = new Game(Data, index, { seed });
  const bot = new TdBot(g, mode);
  const cap = 60 * 60 * 15;
  while (!g.done && g.ticks < cap) { bot.tick(); g.tick(); }
  return { map: g.def.id, won: g.won, lives: g.lives, waves: `${Math.min(g.wave, g.waves.length)}/${g.waves.length}`, towers: g.towers.length,
           upgrades: g.stats.upgrades, kills: g.stats.kills, leaks: g.stats.leaks, time: Math.round(g.ticks / 6) / 10, timeout: !g.done, stars: g.stars() };
}
