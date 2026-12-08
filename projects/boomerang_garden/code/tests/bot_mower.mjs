// Playtest bot: plays a full 60 s round with the same bot as ?bot=1 and reports the score.
import { Game, T } from "../game/garden.js";
import { makeBot } from "../game/bot.js";

export async function run() {
  const g = new Game({ seed: T("weeds").seed });
  const bot = makeBot(() => g);
  let regrownCuts = 0;
  const cutBefore = new Set();
  while (!g.over) {
    g.tick(bot());
    for (const e of g.events) if (e.type === "cut") {
      const k = `${e.x},${e.y}`;
      if (cutBefore.has(k)) regrownCuts++;
      cutBefore.add(k);
    }
  }
  const target = T("round").bot_win_score;
  const won = g.score >= target && regrownCuts > 0;
  return {
    ok: won, won, score: g.score, target, throws: g.throws, cut: g.cutCount, best_combo: g.bestCombo, regrown_cuts: regrownCuts,
    events: [`score ${g.score}/${target}, ${g.throws} throws, ${g.cutCount} tufts, best combo ${g.bestCombo}, ${regrownCuts} cuts on regrown weeds`],
  };
}
