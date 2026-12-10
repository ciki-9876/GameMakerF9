// Card battle rules (SYS-DUEL): turns refill energy and draw a hand, cards cost energy, damage goes through block,
// weak and vulnerable change damage, enemies follow their shown intents, a won fight moves the run on.
import { Data } from "../core/data.js";
import { Run, Fight, damage, rules, fights } from "../game/cards.js";

const fresh = (seed = 3) => new Run(Data, seed);

export function test_start_of_turn(t) {
  const f = fresh().fight(), R = rules(Data);
  t.eq(f.energy, R.energy, "energy is full");
  t.eq(f.hand.length, Math.min(R.hand, R.deck.length), "a full hand is drawn");
  t.ok(f.alive().every((e) => e.intent), "every enemy shows an intent");
}

export function test_cards_cost_energy(t) {
  const f = fresh().fight();
  const c = f.hand.find((x) => (x.C.cost ?? 1) > 0);
  const before = f.energy;
  t.ok(f.play(c, 0), "plays a card");
  t.eq(f.energy, before - (c.C.cost ?? 1), "pays its cost");
  t.ok(!f.hand.includes(c), "the card leaves the hand");
  f.energy = 0;
  const d = f.hand.find((x) => (x.C.cost ?? 1) > 0);
  if (d) t.ok(!f.play(d, 0), "can't play without energy");
}

export function test_block_soaks_damage(t) {
  const f = fresh().fight(), e = f.enemies[0];
  e.block = 4; const hp = e.hp;
  f.hit(f.hero, e, 6);
  t.eq(e.block, 0, "block is used up");
  t.eq(e.hp, hp - 2, "the rest goes through");
}

export function test_weak_and_vulnerable(t) {
  t.eq(damage(8, { weak: 1 }, {}), 6, "weak: 25% less");
  t.eq(damage(8, {}, { vuln: 1 }), 12, "vulnerable: 50% more");
  t.eq(damage(8, { strength: 2 }, {}), 10, "strength adds");
}

export function test_enemies_follow_intents(t) {
  const f = fresh().fight();
  f.hand = [];
  const want = f.incoming(), hp = f.hero.hp;
  f.endTurn();
  t.eq(hp - f.hero.hp, Math.min(hp, want), "the hero takes what the intents showed");
  t.eq(f.turn, 2, "a new turn starts");
}

export function test_reshuffle(t) {
  const f = fresh().fight();
  for (let i = 0; i < 4; i++) { f.hero.hp = 999; f.endTurn(); }
  t.ok(f.draw.length + f.discard.length + f.hand.length + f.exhaust.length === fresh().deck.length, "no card is lost while reshuffling");
}

export function test_run_moves_on(t) {
  const run = fresh(), f = run.fight();
  f.hero.hp = 30;
  for (const e of f.enemies) e.hp = 0;
  f.check();
  t.ok(f.won, "killing every enemy wins");
  run.next(f);
  t.eq(run.floor, 1, "on to the next fight");
  t.ok(run.hp <= run.maxHp && run.hp >= 30, "heals a little");
  const ch = run.rewards();
  t.eq(ch.length, rules(Data).reward_choices, "reward choices");
  t.ok(new Set(ch).size === ch.length, "no duplicates");
  t.ok(fights(Data).length >= 3, "a run has several fights");
}

// SYS-MAP: every room is reachable from the first row and leads on to the boss; rooms move the run on.
export function test_map_connected(t) {
  for (let s = 1; s <= 30; s++) {
    const M = fresh(s * 101).map, last = M.length - 1;
    t.ok(M[last].length === 1 && M[last][0].kind === "boss", `seed ${s}: the last row is one boss`);
    for (let r = 1; r < M.length; r++) for (const n of M[r]) t.ok(M[r - 1].some((p) => p.next.includes(n.col)), `seed ${s}: room ${r}/${n.col} has a way in`);
    for (let r = 0; r < last; r++) for (const n of M[r]) t.ok(n.next.length && n.next.every((j) => j < M[r + 1].length), `seed ${s}: room ${r}/${n.col} has a way out`);
    for (let r = 0; r < last; r++) for (let i = 0; i + 1 < M[r].length; i++) t.ok(Math.max(...M[r][i].next) <= Math.min(...M[r][i + 1].next), `seed ${s}: paths don't cross`);
    for (const row of M) for (const n of row) if (["fight", "elite", "boss"].includes(n.kind)) t.ok(Data.row("fights", n.fight).kind === n.kind, `seed ${s}: ${n.kind} room has a ${n.kind} fight`);
  }
}

export function test_rooms(t) {
  const run = fresh(5);
  t.eq(run.choices().length, run.map[0].length, "any first-row room can be picked");
  t.ok(!run.enter(99), "can't enter a room that isn't linked");
  const col = run.choices()[0], n = run.enter(col);
  t.ok(n && n.row === 0, "enters a first-row room");
  t.eq(JSON.stringify(run.choices()), JSON.stringify(n.next), "next choices follow the paths");
  run.hp = 10; run.floor = 0; run.path = [col]; run.map[0][col].kind = "rest";
  const healed = run.rest();
  t.eq(run.hp, 10 + healed, "the campfire heals");
  t.eq(run.floor, 1, "and moves on");
  const r2 = fresh(6); r2.path = [0]; r2.map[0][0].kind = "treasure";
  const ch = r2.rewards();
  t.ok(ch.length && ch.every((id) => Data.row("cards", id).rarity === "rare"), "treasure offers rare cards");
}

// SYS-LANTERN (optional rule): burning a card gives energy and dims the lantern; the light decides what intents show.
export function test_lantern_burn(t) {
  const run = fresh(), f = run.fight();
  if (!run.L) { run.L = { max: 5, start: 4, burn_energy: 1, per_turn: 1, dark_bonus: 3, after_fight: 1 }; run.lantern = 4; }
  const e0 = f.energy, c = f.hand[0], L0 = run.lantern;
  t.ok(f.burn(c), "burns a card");
  t.eq(f.energy, e0 + run.L.burn_energy, "gains energy");
  t.eq(run.lantern, L0 - 1, "the lantern dims");
  t.ok(f.exhaust.includes(c) && !f.hand.includes(c), "the card is out of this fight");
  t.ok(!f.burn(f.hand[0]), "only one burn per turn");
  run.lantern = 1; t.eq(f.sight(), 1, "dim: intent kinds only");
  run.lantern = 0; t.eq(f.sight(), 0, "dark: intents hidden");
  const e = f.enemies[0], hp = e.hp; e.block = 0; e.vuln = 0; f.hero.strength = 0; f.hero.weak = 0;
  f.hit(f.hero, e, 2);
  t.eq(hp - e.hp, Math.min(hp, 2 + run.L.dark_bonus), "attacks hit harder in the dark");
}
