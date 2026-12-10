// Playtest bot run (SYS-QA): the smart bot plays whole runs with a few seeds; the report says how far it got.
import { Data } from "../core/data.js";
import { playRun } from "../game/bot.js";

export async function run() {
  const seeds = [7919, 15838, 23757, 31676, 39595];
  const per = seeds.map((s) => playRun(Data, s, "smart"));
  const wins = per.filter((r) => r.won).length;
  return { won: wins > 0, ok: wins > 0, levels: Math.max(...per.map((r) => r.floor)), wins: `${wins}/${seeds.length}`,
           hp: per.map((r) => r.hp).join("/"), turns: per.map((r) => r.turns).join("/"),
           routes: per.map((r) => r.rooms.join(">")),
           events: per.map((r, i) => r.won ? null : `seed ${seeds[i]}: lost on floor ${r.floor + 1}`).filter(Boolean) };
}
