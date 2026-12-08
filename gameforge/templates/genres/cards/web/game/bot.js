// Playtest bots (SYS-QA). "smart" plays like a careful player: powers early, enough block to cover the shown attacks,
// then the most damage per energy on the enemy it can finish (area cards when two or more are up), and takes the best
// reward. "random" plays random affordable cards at random targets and takes a random reward. The numbers gate wants the
// smart bot to win often but not always, and clearly more often than the random one.
import { Run, Fight, effects, needsTarget, damage, fights } from "./cards.js";

const value = (C) => (C.dmg || 0) * (C.hits || 1) * (C.target === "all" ? 1.6 : 1) + (C.block || 0) * 0.9 + (C.draw || 0) * 4 +
  (C.energy || 0) * 5 + (C.heal || 0) * 0.8 + (C.strength || 0) * 6 + (C.turn_block || 0) * 6 + (C.weak || 0) * 3 + (C.vuln || 0) * 4;

export function smartTurn(f) {
  for (let guard = 0; guard < 30 && !f.done; guard++) {
    const playable = f.hand.filter((c) => f.canPlay(c));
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
    if (!playable.length || f.rand() < 0.15) break;
    const c = playable[Math.floor(f.rand() * playable.length)], alive = f.alive();
    f.play(c, alive[Math.floor(f.rand() * alive.length)]?.i);
  }
  if (!f.done) f.endTurn();
}

/** A whole run with a bot. Returns {won, floor, hp, turns, deck}. */
export function playRun(Data, seed, mode = "smart") {
  const run = new Run(Data, seed);
  let turns = 0;
  const perFight = [];
  while (!run.done) {
    const f = run.fight();
    while (!f.done && f.turn < 40) (mode === "smart" ? smartTurn : randomTurn)(f);
    if (!f.done) { f.done = true; f.won = false; }
    turns += f.turn; perFight.push(f.turn);
    run.next(f);
    if (!run.done) {
      const ch = run.rewards();
      if (mode === "smart") run.take(pickReward(Data, ch));
      else run.take(ch[Math.floor(run.rand() * ch.length)]);
    }
  }
  return { won: run.won, floor: run.floor, hp: run.hp, turns, perFight, deck: run.deck.length };
}

/** The reward a careful player takes: the most value per energy. */
export function pickReward(Data, ch) {
  const v = (id) => { const C = Data.row("cards", id); return value(C) / Math.max(0.5, C.cost ?? 1); };
  return [...ch].sort((a, b) => v(b) - v(a))[0];
}

export function winRate(Data, mode, n = 40) {
  let w = 0, floors = 0, turns = 0, fightsN = 0;
  for (let s = 1; s <= n; s++) { const r = playRun(Data, s * 7919, mode); w += r.won; floors += r.floor; turns += r.turns; fightsN += r.perFight.length; }
  return { rate: w / n, floor: floors / n, turnsPerFight: turns / Math.max(1, fightsN), fights: fights(Data).length };
}
export { effects, needsTarget };
