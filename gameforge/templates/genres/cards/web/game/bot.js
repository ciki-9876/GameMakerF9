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

/** Map mode decisions (SYS-MAP). The smart bot reads its own state: hurt → campfire / avoid elites, healthy → elites
 *  for the better rewards, gold for a rare → shop. The random bot walks anywhere. Returns a node id. */
export function pickNode(run, mode = "smart") {
  const ch = run.choices();
  if (mode !== "smart") return ch[Math.floor(run.rand() * ch.length)];
  const hp = run.hp / run.maxHp, N = run.map.nodes;
  const score = (n) => ({
    elite: hp > 0.7 ? 3 : hp > 0.5 ? 0 : -4,
    fight: 1,
    campfire: hp < 0.5 ? 4 : run.L && run.lantern <= 2 ? 2 : 0,
    shop: run.gold >= (run.M.shop.rare || 48) ? 3 : run.gold >= (run.M.shop.common || 22) ? 1.5 : -1,
    event: 1.2,
    boss: 0,
  }[n.kind] ?? 0);
  // one step of look-ahead: the best follow-up counts half
  const total = (id) => score(N[id]) + 0.5 * Math.max(0, ...N[id].next.map((t) => score(N[t])));
  return [...ch].sort((a, b) => total(b) - total(a) || a - b)[0];
}
export function pickCampfire(run, mode = "smart") {
  const o = run.campfireOptions();
  if (mode !== "smart") return o[Math.floor(run.rand() * o.length)];
  if (!o.includes("lantern") || run.hp / run.maxHp < 0.6) return "heal";
  return run.lantern <= 2 ? "lantern" : "heal";
}
export function shopVisit(run, mode = "smart") {
  const offer = run.shopOffer();
  if (mode !== "smart") { const it = offer[Math.floor(run.rand() * offer.length)]; run.buy(it); return; }
  const v = (id) => { const C = run.Data.row("cards", id); return value(C) / Math.max(0.5, C.cost ?? 1); };
  for (const it of [...offer].sort((a, b) => v(b.id) - v(a.id))) if (run.buy(it)) break;
  const starters = run.deck.filter((id) => run.Data.row("cards", id).rarity === "starter").sort((a, b) => v(a) - v(b));
  if (starters.length) run.removeCard(starters[0]);
}
export function pickChoice(run, e, mode = "smart") {
  const ok = (e.choices || []).filter((c) => run.canChoose(c));
  if (!ok.length) return null;
  if (mode !== "smart") return ok[Math.floor(run.rand() * ok.length)];
  const hp = run.hp / run.maxHp;
  const s = (c) => (c.hp || 0) * (hp < 0.5 ? 1.5 : 0.6) + (c.max_hp || 0) * 1.2 + (c.gold || 0) * 0.15 + (c.lantern || 0) * 3 +
    (c.card === "rare" ? 9 : c.card ? 5 : 0) + (c.remove ? 6 : 0);
  return [...ok].sort((a, b) => s(b) - s(a))[0];
}

/** A whole run with a bot. Returns {won, floor, hp, turns, deck, route}. */
export function playRun(Data, seed, mode = "smart") {
  const run = new Run(Data, seed);
  let turns = 0;
  const perFight = [], route = [];
  const fightOnce = () => {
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
  };
  if (run.M) {
    while (!run.done) {
      const n = run.go(pickNode(run, mode));
      route.push(n.kind);
      if (["fight", "elite", "boss"].includes(n.kind)) fightOnce();
      else if (n.kind === "campfire") run.campfire(pickCampfire(run, mode));
      else if (n.kind === "shop") shopVisit(run, mode);
      else if (n.kind === "event") { const e = run.event(); const c = e && pickChoice(run, e, mode); if (c) run.choose(c); }
    }
  } else while (!run.done) fightOnce();
  return { won: run.won, floor: run.floor, hp: run.hp, turns, perFight, deck: run.deck.length, burns: run.burns, route,
           gold: run.gold ?? 0, elites: route.filter((k) => k === "elite").length };
}

/** The reward a careful player takes: the most value per energy. */
export function pickReward(Data, ch) {
  const v = (id) => { const C = Data.row("cards", id); return value(C) / Math.max(0.5, C.cost ?? 1); };
  return [...ch].sort((a, b) => v(b) - v(a))[0];
}

export function winRate(Data, mode, n = 40) {
  let w = 0, floors = 0, turns = 0, fightsN = 0, burns = 0;
  for (let s = 1; s <= n; s++) { const r = playRun(Data, s * 7919, mode); w += r.won; floors += r.floor; turns += r.turns; fightsN += r.perFight.length; burns += r.burns; }
  return { rate: w / n, floor: floors / n, turnsPerFight: turns / Math.max(1, fightsN), fights: fights(Data).length, burnShare: burns / Math.max(1, turns) };
}
export { effects, needsTarget };
