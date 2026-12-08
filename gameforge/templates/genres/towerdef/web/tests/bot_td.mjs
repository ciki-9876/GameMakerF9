// Playtest bot run (SYS-QA): the smart bot plays every map in order. Fails if it loses a map or a map times out.
import { Data } from "../core/data.js";
import { Game, maps } from "../game/td.js";
import { playMap } from "../game/bot.js";

export async function run() {
  const per = maps(Data).map((m, i) => playMap(Game, Data, i, "smart"));
  const won = per.every((r) => r.won);
  return { won, ok: won && !per.some((r) => r.timeout), levels: per.filter((r) => r.won).length,
           lives: per.map((r) => r.lives).join("/"), stars: per.map((r) => r.stars).join("/"),
           towers: per.map((r) => r.towers).join("/"), time: Math.round(per.reduce((a, r) => a + r.time, 0)),
           events: per.filter((r) => !r.won).map((r) => `${r.map}: lost at wave ${r.waves}, ${r.leaks} leaks`) };
}
