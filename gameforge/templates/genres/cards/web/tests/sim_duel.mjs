// Experiment entry (SYS-QA, forge experiment_run): one whole run with a bot, no browser. The experiment runner loads
// the design data, applies the arm's data patch and calls run(config, seed) once per seed; the same seed always plays
// the same run (Run uses only its own seeded RNG). config.bot: "smart" (default) or "random".
// Result fields an experiment can measure: won (0/1), floor (fights won), hp (left at the end), turns, fights,
// turns_per_fight, burns, burn_share (share of turns with a burned card, lantern rule), deck (size at the end).
import { Data } from "../core/data.js";
import { playRun } from "../game/bot.js";

export function run(config = {}, seed = 1) {
  const r = playRun(Data, seed, config.bot || "smart");
  const fights = r.perFight.length;
  return { won: r.won ? 1 : 0, floor: r.floor, hp: r.hp, turns: r.turns, fights,
           turns_per_fight: fights ? r.turns / fights : 0, burns: r.burns || 0,
           burn_share: r.turns ? (r.burns || 0) / r.turns : 0, deck: r.deck };
}
