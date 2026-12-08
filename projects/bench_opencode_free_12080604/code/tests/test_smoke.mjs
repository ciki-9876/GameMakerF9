// Smoke test: data loads, the UI strings exist, the run scene rolls forward on its own, and a death can be retried.
import { Data } from "../core/data.js";
import { Input } from "../core/input.js";
import { Engine } from "../core/engine.js";
import { RunScene } from "../game/boot.js";

export function test_strings(t) {
  for (const k of ["title.name", "run.hint", "hud.score", "hud.dist", "hud.best", "over.title", "over.score", "over.ores", "over.retry"])
    t.ok(Data.has(k), `${k} is in the strings table`);
}

export function test_run_scene_rolls(t) {
  const s = new RunScene(1);
  s.enter();
  Input.bot = () => ({ jump: false });
  for (let i = 0; i < 60; i++) s.tick();
  Input.bot = null;
  t.ok(s.sim.x > 60, "the cart moves on its own");
  t.eq(s.over, 0, "still riding after one second");
}

export function test_death_then_space_restarts(t) {
  Input.bot = () => ({ jump: false });
  const s = new RunScene(1);
  s.enter();
  let n = 0;
  while (s.over === 0 && n++ < 600) s.tick();
  t.ok(s.over > 0, "not holding ends the run");
  Input.bot = null;
  for (let i = 0; i < 40; i++) s.tick();
  Input._key("Space", true);
  s.tick();
  Input._key("Space", false);
  Input.endTick();
  t.ok(Engine.scene !== s && Engine.scene?.name === "run" && Engine.scene.over === 0, "Space starts a fresh run");
}
