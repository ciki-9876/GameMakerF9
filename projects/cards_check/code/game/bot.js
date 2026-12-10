// Playtest bots (SYS-QA). "smart" plays like a careful player: powers early, enough block to cover the shown attacks,
// then the most damage per energy on the enemy it can finish (area cards when two or more are up), and takes the best
// reward. "random" plays random affordable cards at random targets and takes a random reward. The numbers gate wants the
// smart bot to win often but not always, and clearly more often than the random one.
import { Run, Fight, effects, needsTarget, damage, fights } from "./cards.js";

const value = (C) => (C.dmg || 0) * (C.hits || 1) * (C.target === "all" ? 1.6 : 1) + (C.block || 0) * 0.9 + (C.draw || 0) * 4 +
  (C.energy || 0) * 5 + (C.heal || 0) * 0.8 + (C.strength || 0) * 6 + (C.turn_block || 0) * 6 + (C.weak || 0) * 3 + (C.vuln || 0) * 4;

/** Lantern: burn the weakest other card when the extra energy pays for a card we can't afford yet, and either the
 *  lantern stays bright enough to read intents or that card finishes an enemy. */
function smartBurn(f) {
  const L = f.run.L;
  if (!L || f.burnedThisTurn >= L.per_turn || f.hand.length < 2) return false;
  const short = f.hand.filter((c) => !f.canPlay(c) && (c.C.cost ?? 1) <= f.energy + L.burn_energy);
  if (!short.length) return false;
  const alive = f.alive();
  const lethal = (c) => c.C.dmg && alive.some((e) => damage(c.C.dmg + (f.run.lantern === 1 ? L.dark_bonus : 0), f.hero, e) * (c.C.hits || 1) >= e.hp + e.block);
  const want = short.sort((a, b) => value(b.C) - value(a.C))[0];
  if (f.run.lantern <= 2 && !lethal(want)) return false;
  const fuel = f.hand.filter((c) => c !== want).sort((a, b) => value(a.C) / Math.max(0.5, a.C.cost ?? 1) - value(b.C) / Math.max(0.5, b.C.cost ?? 1))[0];
  return fuel ? f.burn(fuel) : false;
}

export function smartTurn(f) {
  for (let guard = 0; guard < 30 && !f.done; guard++) {
    let playable = f.hand.filter((c) => f.canPlay(c));
    if (smartBurn(f)) playable = f.hand.filter((c) => f.canPlay(c));
    if (!playable.length) break;
    const alive = f.alive(), need = Math.max(0, f.incoming() - f.hero.block);
    let pick = null;
    // free cards and powers first (powers only if the fight isn't nearly won)
    pick = playable.find((c) => (c.C.cost ?? 1) === 0) ||
      playable.find((c) => c.C.type === "power" && alive.reduce((a, e) => a + e.hp, 0) > 15);
    if (!pick && need > 0) {
      const blocks = playable.filter((c) => c.C.block).sort((a, b) => b.C.block / Math.max(1, b.C.cost) - a.C.block / Math.max(1, a.C.cost));
      // only block if attacking can't end the threat this turn
      const lethal = alive.length === 1 && playable.some((c) => c.C.dmg && damage(c.C.dmg, f.hero, alive[0]) * (c.C.hits || 1) >= alive[0].hp + alive[0].block);
      if (blocks.length && !lethal) pick = blocks[0];
    }
    if (!pick) {
      const atk = playable.filter((c) => c.C.dmg || c.C.vuln || c.C.weak || c.C.draw || c.C.energy || c.C.heal && f.hero.hp < f.hero.maxHp - c.C.heal)
        .sort((a, b) => score(f, b) - score(f, a));
      pick = atk[0] || (need > 0 ? playable.find((c) => c.C.block) : null);
    }
    if (!pick) break;
    f.play(pick, target(f, pick.C));
  }
  if (!f.done) f.endTurn();
}
function score(f, c) {
  const C = c.C, alive = f.alive();
  let v = value(C);
  if (C.target === "all" && alive.length < 2) v /= 1.6;
  if (C.vuln && alive.some((e) => e.vuln > 0)) v -= C.vuln * 4;
  return v / Math.max(0.5, C.cost ?? 1);
}
function target(f, C) {
  const alive = f.alive();
  if (!alive.length) return 0;
  if (C.dmg) {   // finish whatever dies to this card, else hit the most dangerous enemy
    const d = (e) => damage(C.dmg, f.hero, e) * (C.hits || 1);
    const killable = alive.filter((e) => d(e) >= e.hp + e.block).sort((a, b) => (b.intent?.atk || 0) - (a.intent?.atk || 0));
    if (killable.length) return killable[0].i;
    return [...alive].sort((a, b) => ((b.intent?.atk || 0) * (b.intent?.hits || 1)) - ((a.intent?.atk || 0) * (a.intent?.hits || 1)) || a.hp - b.hp)[0].i;
  }
  return alive[0].i;
}

export function randomTurn(f) {
  for (let guard = 0; guard < 30 && !f.done; guard++) {
    const playable = f.hand.filter((c) => f.canPlay(c));
    if (f.run.L && f.hand.length > 1 && f.rand() < 0.2) f.burn(f.hand[Math.floor(f.rand() * f.hand.length)]);
    if (!playable.length || f.rand() < 0.15) break;
    const c = playable[Math.floor(f.rand() * playable.length)], alive = f.alive();
    f.play(c, alive[Math.floor(f.rand() * alive.length)]?.i);
  }
  if (!f.done) f.endTurn();
}

/** Map route (SYS-MAP). "smart" rests when hurt, takes elites when healthy, likes treasure; "random" picks any room. */
export function choosePath(run, mode = "smart") {
  const ch = run.choices();
  if (!ch.length) return null;
  if (mode !== "smart") return ch[Math.floor(run.rand() * ch.length)];
  const h = run.hp / run.maxHp, row = run.map[run.floor];
  const want = { rest: h < 0.5 ? 4 : 0.2, elite: h > 0.75 ? 3 : h > 0.5 ? 1 : 0.1, treasure: 2.5, fight: 1.5, boss: 1 };
  return [...ch].sort((a, b) => (want[row[b].kind] ?? 1) - (want[row[a].kind] ?? 1))[0];
}

/** A whole run with a bot. Returns {won, floor, hp, turns, deck, rooms}. */
export function playRun(Data, seed, mode = "smart") {
  const run = new Run(Data, seed);
  let turns = 0;
  const perFight = [], rooms = [];
  const takeFrom = (ch) => run.take(mode === "smart" ? pickReward(Data, ch) : ch[Math.floor(run.rand() * ch.length)]);
  while (!run.done) {
    const node = run.enter(choosePath(run, mode));
    if (!node) break;
    rooms.push(node.kind);
    if (node.kind === "rest") { run.rest(); continue; }
    if (node.kind === "treasure") { const ch = run.rewards(); if (ch.length) takeFrom(ch); run.advance(); continue; }
    const f = run.fight();
    while (!f.done && f.turn < 40) (mode === "smart" ? smartTurn : randomTurn)(f);
    if (!f.done) { f.done = true; f.won = false; }
    turns += f.turn; perFight.push(f.turn);
    run.next(f);
    if (!run.done) takeFrom(run.rewards());
  }
  return { won: run.won, floor: run.floor, hp: run.hp, turns, perFight, deck: run.deck.length, burns: run.burns, rooms };
}

/** The reward a careful player takes: the most value per energy. */
export function pickReward(Data, ch) {
  const v = (id) => { const C = Data.row("cards", id); return value(C) / Math.max(0.5, C.cost ?? 1); };
  return [...ch].sort((a, b) => v(b) - v(a))[0];
}

export function winRate(Data, mode, n = 40) {
  let w = 0, floors = 0, turns = 0, fightsN = 0, burns = 0, wonFights = 0;
  for (let s = 1; s <= n; s++) {
    const r = playRun(Data, s * 7919, mode);
    w += r.won; floors += r.floor; turns += r.turns; fightsN += r.perFight.length; burns += r.burns;
    if (r.won) wonFights += r.perFight.length;
  }
  return { rate: w / n, floor: floors / n, turnsPerFight: turns / Math.max(1, fightsN), fights: fights(Data).length,
           fightsPerWin: wonFights / Math.max(1, w), burnShare: burns / Math.max(1, turns) };
}
export { effects, needsTarget };
