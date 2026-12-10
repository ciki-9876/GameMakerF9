// Card battle rules (SYS-DUEL): a run walks a branching cave map (SYS-MAP) of fight, elite, campfire, treasure and boss
// rooms; each fight the hero draws a hand, spends energy on cards (attack, block, draw, heal, buffs and debuffs), then
// every enemy does what its intent showed. Pure logic, seeded RNG, no clock and no DOM, so the Node tests and the
// playtest bots run the very same rules. Numbers live in the design docs.
import { rng } from "../core/engine.js";

export const rules = (Data) => ({ hp: 60, energy: 3, hand: 5, heal_after: 6, reward_choices: 3, deck: [], lantern: null, ...Data.row("duel", "rules") });
/** Lantern (SYS-LANTERN, optional): rules.lantern = {max, start, burn_energy, per_turn, dark_bonus, after_fight}. Burning a
 *  card from the hand gives energy and dims the lantern; at 1 the intents lose their numbers, at 0 they are hidden but the
 *  hero's attacks hit harder. Without rules.lantern nothing changes. */
export const LANTERN = { max: 5, start: 4, burn_energy: 1, per_turn: 1, dark_bonus: 3, after_fight: 0 };
export const sightOf = (lantern) => lantern == null || lantern >= 2 ? 2 : lantern;
export const fights = (Data) => [...Data.rows("fights")].sort((a, b) => a.n - b.n);
export const card = (Data, id) => Data.row("cards", id);
export const mapRules = (Data) => ({ rest_heal: 18, elite_rare: 0.66, normal_rare: 0.33, treasure_choices: 3, ...Data.row("map", "rules") });
export const FIGHT_KINDS = ["fight", "elite", "boss"];

/** The cave map (SYS-MAP): rows left to right, each node {row, col, kind, fight, next: [cols in the next row]}.
 *  Edges join proportional neighbours so they never cross, every node has a way in, and some get a second way out. */
export function buildMap(Data, rand) {
  const rows = [...Data.rows("map_rows")].sort((a, b) => a.n - b.n), F = Data.rows("fights");
  const pick = (a) => a[Math.floor(rand() * a.length)];
  const map = rows.map((R, r) => {
    const w = Math.max(1, R.nodes || 1), kinds = Object.entries(R.kinds || { fight: 1 }), total = kinds.reduce((a, k) => a + k[1], 0);
    const roll = () => { let x = rand() * total; for (const [k, v] of kinds) if ((x -= v) < 0) return k; return kinds[0][0]; };
    const nodes = Array.from({ length: w }, (_, col) => ({ row: r, col, kind: roll(), fight: null, next: [] }));
    if (R.kinds?.fight && !nodes.some((n) => n.kind === "fight")) nodes[Math.floor(rand() * w)].kind = "fight";
    for (const n of nodes) if (FIGHT_KINDS.includes(n.kind)) {
      const pool = F.filter((f) => (f.kind || "fight") === n.kind && (n.kind === "boss" || !f.tier || f.tier === R.tier));
      n.fight = (pick(pool.length ? pool : F.filter((f) => (f.kind || "fight") === n.kind)) || F[0])?.id;
    }
    return nodes;
  });
  for (let r = 0; r + 1 < map.length; r++) {
    const a = map[r].length, b = map[r + 1].length, to = (i) => a === 1 ? Math.round((b - 1) / 2) : Math.round(i * (b - 1) / (a - 1));
    map[r].forEach((n, i) => n.next.push(to(i)));
    // every node of the next row gets a way in from its nearest node on the left
    for (let j = 0; j < b; j++) if (!map[r].some((n) => n.next.includes(j))) {
      const i = b === 1 ? 0 : Math.round(j * (a - 1) / (b - 1));
      map[r][i].next.push(j);
    }
    // a second way out to the next neighbour down, only when it can't cross the node below's edges
    map[r].forEach((n, i) => {
      const j = Math.max(...n.next) + 1, below = map[r][i + 1];
      if (j < b && (!below || Math.min(...below.next) >= j) && rand() < 0.5) n.next.push(j);
    });
    for (const n of map[r]) n.next.sort((x, y) => x - y);
  }
  return map;
}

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
    this.M = mapRules(Data); this.map = buildMap(Data, this.rand); this.path = [];   // path = [col per row entered]
  }
  /** Columns of the rooms the hero can enter next (all of the first row at the start). */
  choices() {
    if (this.done || this.floor >= this.map.length) return [];
    if (!this.path.length) return this.map[0].map((n) => n.col);
    return this.map[this.path.length - 1][this.path[this.path.length - 1]].next;
  }
  /** Step into a room of the current row; returns the node. */
  enter(col) {
    if (this.path.length !== this.floor || !this.choices().includes(col)) return null;
    this.path.push(col);
    return this.node();
  }
  node() { return this.path.length ? this.map[this.path.length - 1][this.path[this.path.length - 1]] : null; }
  /** Campfire: heal and move on. */
  rest() { const n = Math.min(this.M.rest_heal, this.maxHp - this.hp); this.hp += n; this.advance(); return n; }
  /** Leave a room without a fight (campfire, treasure). */
  advance() { this.floor++; if (this.floor >= this.map.length) { this.done = true; this.won = true; } }
  /** Rare chance of this room's card rewards (elites and treasure pay better). */
  rareChance() { const k = this.node()?.kind; return k === "treasure" ? 1 : k === "elite" ? this.M.elite_rare : this.M.normal_rare; }
  pick(n, pool) {
    const p = [...pool], out = [];
    while (out.length < n && p.length) out.push(p.splice(Math.floor(this.rand() * p.length), 1)[0]);
    return out;
  }
  /** Reward choices after a fight (or in a treasure room): each one is rare with the room's chance. */
  rewards(rareP = this.rareChance()) {
    const cards = this.Data.rows("cards").filter((c) => c.rarity !== "starter");
    const rare = cards.filter((c) => c.rarity === "rare"), common = cards.filter((c) => c.rarity !== "rare");
    const out = [], n = this.node()?.kind === "treasure" ? this.M.treasure_choices : this.R.reward_choices;
    while (out.length < n) {
      let pool = (this.rand() < rareP && rare.length ? rare : common).filter((c) => !out.includes(c.id));
      if (!pool.length && rareP >= 1) break;
      if (!pool.length) pool = cards.filter((c) => !out.includes(c.id));
      if (!pool.length) break;
      out.push(pool[Math.floor(this.rand() * pool.length)].id);
    }
    return out;
  }
  take(id) { if (id) this.deck.push(id); }
  /** The fight of the current room (before entering any room: the first fight-room of the first row). */
  fight() {
    if (!this.node() || this.path.length !== this.floor + 1) this.enter(this.choices().find((c) => this.map[this.floor][c].fight) ?? this.choices()[0]);
    const id = this.node()?.fight;
    return new Fight(this, (id && this.Data.row("fights", id).id ? this.Data.row("fights", id) : null) || fights(this.Data)[0]);
  }
  /** After a fight: heal a little and move on; the boss room ends the run. */
  next(f) {
    this.hp = f.hero.hp;
    if (!f.won) { this.done = true; this.won = false; return; }
    this.hp = Math.min(this.maxHp, this.hp + this.R.heal_after);
    if (this.L) this.lantern = Math.min(this.L.max, this.lantern + (this.L.after_fight || 0));
    if (this.node()?.kind === "boss") { this.floor++; this.done = true; this.won = true; return; }
    this.advance();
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
      if (this.hand.length >= 10) return;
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
