// Smoke test: data loads, every UI string key the game uses exists, the garden round starts and the hero moves.
import { Data } from "../core/data.js";
import { Game } from "../game/garden.js";

export function test_strings(t) {
  for (const k of ["title.name", "title.tagline", "start.hint", "hud.score", "hud.time", "hud.best", "hud.combo",
    "end.title", "end.score", "end.cut", "end.best", "end.new_best", "end.hint"]) t.ok(Data.has(k), `${k} is in the strings table`);
}

export function test_tuning(t) {
  for (const id of ["player", "boomerang", "weeds", "round"]) t.ok(Data.row("tuning", id).id === id, `tuning.${id} exported`);
}

export function test_hero_moves(t) {
  const g = new Game({ seed: 1 }), x0 = g.p.x;
  for (let i = 0; i < 30; i++) g.tick({ x: 1, y: 0 });
  t.ok(g.p.x > x0, "holding right moves the hero right");
  t.eq([g.p.fx, g.p.fy], [1, 0], "facing follows movement");
}
