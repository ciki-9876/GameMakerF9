// Card battle rules (SYS-DUEL): a run is a ladder of fights; each fight the hero draws a hand, spends energy on cards
// (attack, block, draw, heal, buffs and debuffs), then every enemy does what its intent showed. Pure logic, seeded RNG,
// no clock and no DOM, so the Node tests and the playtest bots run the very same rules. Numbers live in the design docs.
import { rng } from "../core/engine.js";
import { mapRules, buildMap, fightPools } from "./map.js";

export const rules = (Data) => ({ hp: 60, energy: 3, hand: 5, max_hand: 10, heal_after: 6, reward_choices: 3, deck: [], lantern: null, ...Data.row("duel", "rules") });
/** Lantern (SYS-LANTERN, optional): rules.lantern = {max, start, burn_energy, per_turn, dark_bonus, after_fight}. Burning a
 *  card from the hand gives energy and dims the lantern; at 1 the intents lose their numbers, at 0 they are hidden but the
 *  hero's attacks hit harder. Without rules.lantern nothing changes. */
export const LANTERN = { max: 5, start: 4, burn_energy: 1, per_turn: 1, dark_bonus: 3, after_fight: 0 };
export const sightOf = (lantern) => lantern == null || lantern >= 2 ? 2 : lantern;
export const fights = (Data) => [...Data.rows("fights")].sort((a, b) => a.n - b.n);
export const card = (Data, id) => Data.row("cards", id);

/** Effects of a card as [kind, value] pairs (the UI shows them as icons; the text comes from the strings table). */
export function effects(C) {
  const out = [];
  if (C.dmg) out.push([C.target === "all" ? "dmg_all" : "dmg", C.dmg, C.hits || 1]);
  if (C.block) out.push(["block", C.block]);
  if (C.draw) out.push(["draw", C.draw]);
  if (C.energy) out.push(["energy", C.energy]);
  if (C.heal) out.push(["heal", C.heal]);
  if (C.strength) out.push(["strength", C.strength]);
  if (C.turn_block) out.push(["turn_block", C.turn_block]);
  if (C.weak) out.push(["weak", C.weak]);
  if (C.vuln) out.push(["vuln", C.vuln]);
  return out;
}
export const needsTarget = (C) => !!C.dmg && C.target !== "all" || (!C.dmg && (C.weak || C.vuln) && C.target !== "all");

export function damage(base, from, to) {
  let d = base + (from.strength || 0);
  if (from.weak > 0) d *= 0.75;
  if (to.vuln > 0) d *= 1.5;
  return Math.max(0, Math.floor(d));
}

export class Run {
  constructor(Data, seed = 1) {
    this.Data = Data; this.R = rules(Data); this.rand = rng(seed); this.seed = seed;
    this.hp = this.R.hp; this.maxHp = this.R.hp; this.deck = [...this.R.deck];
    this.floor = 0; this.done = false; this.won = false; this.log = [];
    this.L = this.R.lantern ? { ...LANTERN, ...this.R.lantern } : null;
    this.lantern = this.L ? this.L.start : null;
    this.burns = 0;
    // branching map (SYS-MAP), only when the project has a map table: the run walks node to node instead of a ladder
    this.M = mapRules(Data);
    if (this.M) {
      this.gold = this.M.start_gold || 0; this.mapFloor = 1; this.at = null; this.path = []; this.seenEvents = [];
      this.map = buildMap(this.M, seed, 1, fightPools(Data, 1));
    }
  }
  /** Map mode: the nodes the hero can walk to next. */
  choices() { return this.at == null ? this.map.nodes.filter((n) => n.row === 0).map((n) => n.id) : this.map.nodes[this.at].next; }
  node() { return this.at == null ? null : this.map.nodes[this.at]; }
  go(id) {
    if (!this.choices().includes(id)) throw new Error(`node ${id} is not reachable from here`);
    this.at = id; this.path.push(id);
    return this.map.nodes[id];
  }
  /** Campfire: "lantern" adds oil, "heal" restores part of the max HP (without a lantern rule only heal is offered). */
  campfireOptions() { return this.L ? ["lantern", "heal"] : ["heal"]; }
  campfire(choice) {
    const c = this.M.campfire;
    if (choice === "lantern" && this.L) this.lantern = Math.min(this.L.max, this.lantern + c.lantern);
    else this.hp = Math.min(this.maxHp, this.hp + Math.round(this.maxHp * c.heal));
    this.log.push(["campfire", choice]);
  }
  /** Shop: `offer` cards with prices (rares cost more) and one card removal. */
  shopOffer() {
    const S = this.M.shop, ids = this.rewardsFrom(S.offer, 0.33);
    return ids.map((id) => ({ id, price: this.Data.row("cards", id).rarity === "rare" ? S.rare : S.common }));
  }
  buy(item) { if (!item || this.gold < item.price) return false; this.gold -= item.price; this.deck.push(item.id); this.log.push(["buy", item.id]); return true; }
  removeCard(id) {
    const S = this.M.shop, i = this.deck.indexOf(id);
    if (i < 0 || this.gold < S.remove || this.deck.length <= 5) return false;
    this.gold -= S.remove; this.deck.splice(i, 1); this.log.push(["remove", id]); return true;
  }
  /** Event at an event node: a story beat from the events table not seen this run (floor filter), drawn by the seed. */
  event() {
    const all = this.Data.rows("events").filter((e) => (e.floor || 1) === this.mapFloor);
    const fresh = all.filter((e) => !this.seenEvents.includes(e.id));
    const pool = fresh.length ? fresh : all;
    if (!pool.length) return null;
    const e = pool[Math.floor(this.rand() * pool.length)];
    this.seenEvents.push(e.id);
    return e;
  }
  /** Can the hero take this event choice (enough gold / HP)? */
  canChoose(ch) { return (ch.gold || 0) >= 0 || this.gold >= -ch.gold; }
  choose(ch) {
    if (!this.canChoose(ch)) return false;
    if (ch.max_hp) { this.maxHp += ch.max_hp; this.hp += Math.max(0, ch.max_hp); }
    if (ch.hp) this.hp = Math.max(1, Math.min(this.maxHp, this.hp + ch.hp));
    if (ch.gold) this.gold += ch.gold;
    if (ch.lantern && this.L) this.lantern = Math.max(0, Math.min(this.L.max, this.lantern + ch.lantern));
    if (ch.card) this.deck.push(ch.card === "rare" || ch.card === "random" ? this.rewardsFrom(1, ch.card === "rare" ? 1 : 0.33)[0] : ch.card);
    if (ch.remove) { const st = this.deck.findIndex((id) => this.Data.row("cards", id).rarity === "starter"); if (st >= 0 && this.deck.length > 5) this.deck.splice(st, 1); }
    this.log.push(["event", ch.label || ""]);
    return true;
  }
  pick(n, pool) {
    const p = [...pool], out = [];
    while (out.length < n && p.length) out.push(p.splice(Math.floor(this.rand() * p.length), 1)[0]);
    return out;
  }
  /** Reward choices after a fight: rares show up a third of the time. */
  rewards() { return this.rewardsFrom(this.R.reward_choices, this.node()?.kind === "elite" ? 0.67 : 0.33); }
  rewardsFrom(n, rareChance) {
    const cards = this.Data.rows("cards").filter((c) => c.rarity !== "starter");
    const rare = cards.filter((c) => c.rarity === "rare"), common = cards.filter((c) => c.rarity !== "rare");
    const out = [];
    while (out.length < n) {
      const pool = (this.rand() < rareChance && rare.length ? rare : common).filter((c) => !out.includes(c.id));
      if (!pool.length) break;
      out.push(pool[Math.floor(this.rand() * pool.length)].id);
    }
    return out;
  }
  take(id) { if (id) this.deck.push(id); }
  fight() {
    const n = this.M && this.node();                 // map mode: the fight drawn for this node (tests may fight before moving)
    if (n?.fight) return new Fight(this, this.Data.row("fights", n.fight));
    return new Fight(this, fights(this.Data)[this.floor]);
  }
  /** After a fight: heal a little and move on. */
  next(f) {
    this.hp = f.hero.hp;
    if (!f.won) { this.done = true; this.won = false; return; }
    this.floor++;
    this.hp = Math.min(this.maxHp, this.hp + this.R.heal_after);
    if (this.L) this.lantern = Math.min(this.L.max, this.lantern + (this.L.after_fight || 0));
    if (this.M && this.node()) {
      const k = this.node().kind, g = this.M.gold[k];
      this.gold += Array.isArray(g) ? g[0] + Math.floor(this.rand() * (g[1] - g[0] + 1)) : g || 0;
      if (k === "boss") { this.done = true; this.won = true; }
      return;
    }
    if (this.floor >= fights(this.Data).length) { this.done = true; this.won = true; }
  }
}

export class Fight {
  constructor(run, def) {
    this.run = run; this.Data = run.Data; this.def = def; this.rand = run.rand;
    this.hero = { hp: run.hp, maxHp: run.maxHp, block: 0, strength: 0, weak: 0, vuln: 0, turn_block: 0 };
    this.enemies = (def.enemies || []).map((id, i) => {
      const E = this.Data.row("enemies", id);
      return { i, id, E, hp: E.hp, maxHp: E.hp, block: 0, strength: 0, weak: 0, vuln: 0, step: Math.floor(this.rand() * 2) % Math.max(1, (E.pattern || []).length), intent: null };
    });
    for (const e of this.enemies) if (e.E.boss) e.step = 0;
    this.draw = this.shuffle(run.deck.map((id, k) => ({ id, uid: k, C: card(this.Data, id) })));
    this.discard = []; this.hand = []; this.exhaust = [];
    this.turn = 0; this.done = false; this.won = false; this.events = [];
    this.startTurn();
  }
  emit(type, d = {}) { this.events.push({ type, ...d }); }
  shuffle(a) { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(this.rand() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }
  alive() { return this.enemies.filter((e) => e.hp > 0); }
  drawCards(n) {
    for (let k = 0; k < n; k++) {
      if (!this.draw.length) { if (!this.discard.length) return; this.draw = this.shuffle(this.discard); this.discard = []; this.emit("reshuffle"); }
      if (this.hand.length >= this.run.R.max_hand) return;
      this.hand.push(this.draw.pop());
    }
  }
  intentOf(e) { const p = e.E.pattern || [{ atk: 5 }]; return p[e.step % p.length]; }
  startTurn() {
    this.turn++;
    const h = this.hero;
    h.block = h.turn_block || 0;
    this.energy = this.run.R.energy;
    for (const e of this.alive()) e.intent = this.intentOf(e);
    this.burnedThisTurn = 0;
    this.drawCards(this.run.R.hand);
    this.emit("turn", { n: this.turn });
  }
  /** 2 = intents in full, 1 = kind only, 0 = hidden (lantern rule). */
  sight() { return sightOf(this.run.lantern); }
  canBurn(c) { const L = this.run.L; return !!L && !this.done && !!c && this.hand.includes(c) && this.burnedThisTurn < L.per_turn; }
  /** Burn a card from the hand: out of this fight, +energy, the lantern dims one step. */
  burn(c) {
    if (!this.canBurn(c)) return false;
    const L = this.run.L;
    this.hand.splice(this.hand.indexOf(c), 1);
    this.exhaust.push(c);
    this.burnedThisTurn++;
    this.run.burns++;
    this.energy += L.burn_energy;
    if (this.run.lantern > 0) this.run.lantern--;
    this.emit("burn", { id: c.C.id, uid: c.uid, lantern: this.run.lantern });
    return true;
  }
  canPlay(c) { return !this.done && c && this.hand.includes(c) && (c.C.cost ?? 1) <= this.energy; }
  /** Play a card from the hand; target = enemy index for single-target cards (defaults to the first alive). */
  play(c, target) {
    if (!this.canPlay(c)) return false;
    const C = c.C, h = this.hero;
    this.energy -= C.cost ?? 1;
    this.hand.splice(this.hand.indexOf(c), 1);
    const alive = this.alive();
    let tgt = this.enemies[target];
    if (!tgt || tgt.hp <= 0) tgt = alive[0];
    this.emit("play", { id: C.id, uid: c.uid, target: tgt?.i });
    if (C.dmg) {
      const ts = C.target === "all" ? alive : tgt ? [tgt] : [];
      for (let k = 0; k < (C.hits || 1); k++) for (const t of ts) if (t.hp > 0) this.hit(h, t, C.dmg);
    }
    if (C.block) { h.block += C.block; this.emit("block", { who: "hero", n: C.block }); }
    if (C.heal) { const n = Math.min(C.heal, h.maxHp - h.hp); h.hp += n; this.emit("heal", { n }); }
    if (C.strength) { h.strength += C.strength; this.emit("buff", { who: "hero", n: C.strength }); }
    if (C.turn_block) { h.turn_block += C.turn_block; this.emit("buff", { who: "hero", n: C.turn_block, kind: "turn_block" }); }
    if (C.energy) this.energy += C.energy;
    const debuffTargets = C.target === "all" ? this.alive() : tgt ? [tgt] : [];
    if (C.weak) for (const t of debuffTargets) { t.weak += C.weak; this.emit("debuff", { target: t.i, kind: "weak" }); }
    if (C.vuln) for (const t of debuffTargets) { t.vuln += C.vuln; this.emit("debuff", { target: t.i, kind: "vuln" }); }
    if (C.draw) this.drawCards(C.draw);
    (C.exhaust || C.type === "power" ? this.exhaust : this.discard).push(c);
    this.check();
    return true;
  }
  hit(from, to, base) {
    if (from === this.hero && this.run.L && this.run.lantern === 0) base += this.run.L.dark_bonus;
    let d = damage(base, from, to);
    const blocked = Math.min(to.block, d);
    to.block -= blocked; d -= blocked;
    to.hp = Math.max(0, to.hp - d);
    const who = to === this.hero ? "hero" : to.i;
    this.emit("hit", { who, n: d, blocked });
    if (to.hp <= 0 && to !== this.hero) this.emit("kill", { who: to.i, id: to.id });
  }
  check() {
    if (this.hero.hp <= 0) { this.done = true; this.won = false; this.emit("lose"); }
    else if (!this.alive().length) { this.done = true; this.won = true; this.emit("win"); }
  }
  endTurn() {
    if (this.done) return;
    this.discard.push(...this.hand); this.hand = [];
    const h = this.hero;
    if (h.weak > 0) h.weak--;
    if (h.vuln > 0) h.vuln--;
    for (const e of this.alive()) {
      e.block = 0;
      const it = e.intent || this.intentOf(e);
      this.emit("act", { who: e.i, intent: it });
      if (it.blk) { e.block += it.blk; this.emit("block", { who: e.i, n: it.blk }); }
      if (it.buff) { e.strength += it.buff; this.emit("buff", { who: e.i, n: it.buff }); }
      if (it.weak) { h.weak += it.weak; this.emit("debuff", { target: "hero", kind: "weak" }); }
      if (it.vuln) { h.vuln += it.vuln; this.emit("debuff", { target: "hero", kind: "vuln" }); }
      if (it.atk) for (let k = 0; k < (it.hits || 1) && h.hp > 0; k++) this.hit(e, h, it.atk);
      if (e.weak > 0) e.weak--;
      if (e.vuln > 0) e.vuln--;
      e.step++;
      this.check();
      if (this.done) return;
    }
    this.startTurn();
  }
  /** Damage the hero would take from the shown intents this turn (after block). */
  incoming() {
    let n = 0;
    for (const e of this.alive()) { const it = e.intent; if (it?.atk) n += damage(it.atk, e, this.hero) * (it.hits || 1); }
    return n;
  }
}
