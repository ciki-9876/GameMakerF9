// Smoke test: data loads, the UI strings exist, and the run scene starts and rolls forward.
import { Data } from "../core/data.js";
import { Input } from "../core/input.js";
import { RunScene } from "../game/boot.js";

export function test_strings(t) {
  for (const k of ["title.name", "run.hint", "hud.dist", "over.title", "over.retry"]) t.ok(Data.has(k), `${k} is in the strings table`);
}

export function test_run_scene_rolls(t) {
  const s = new RunScene(1);
  s.enter();
  Input.bot = () => ({ jump: false });
  for (let i = 0; i < 60; i++) s.tick();
  Input.bot = null;
  t.ok(s.sim.x > 60, "the cart moves on its own");
}
