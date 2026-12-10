// Cards (DATA-CARDS): every row of the cards table is playable and explained, the starting deck only names real cards,
// and the reward draw follows rules.rare_chance. Reads the tables only, so it holds for any card list.
import { Data } from "../core/data.js";
import { Run, rules, effects, card } from "../game/cards.js";

const TYPES = ["attack", "skill", "power"], TARGETS = ["enemy", "all", "self"], RARITIES = ["starter", "common", "rare"];

export function test_card_rows(t) {
  const cards = Data.rows("cards");
  t.ok(cards.length > 0, "the cards table has rows");
  for (const C of cards) {
    t.ok(C.name && C.name_en, `${C.id}: has a name in both languages`);
    t.ok((C.cost ?? 1) >= 0, `${C.id}: cost is not negative`);
    t.ok(TYPES.includes(C.type) && TARGETS.includes(C.target) && RARITIES.includes(C.rarity), `${C.id}: type, target and rarity are known`);
    t.ok(effects(C).length > 0 || C.type === "power", `${C.id}: does something`);
  }
}

export function test_effects_have_text(t) {
  for (const C of Data.rows("cards"))
    for (const [k, , hits] of effects(C)) {
      const key = k === "dmg" && hits > 1 ? "card.dmg_hits" : "card." + k;
      t.ok(Data.has(key), `${C.id}: string ${key} exists`);
    }
}

export function test_deck_cards_exist(t) {
  for (const id of rules(Data).deck) t.ok(card(Data, id).id === id, `starting deck card ${id} is in the cards table`);
}

export function test_rare_chance(t) {
  const rares = Data.rows("cards").filter((c) => c.rarity === "rare").map((c) => c.id);
  const run = new Run(Data, 5);
  run.R = { ...run.R, rare_chance: 0 };
  t.ok(run.rewards().every((id) => !rares.includes(id)), "rare_chance 0: no rares offered");
  if (rares.length >= run.R.reward_choices) {
    run.R = { ...run.R, rare_chance: 1 };
    t.ok(run.rewards().every((id) => rares.includes(id)), "rare_chance 1: only rares offered");
  }
}
