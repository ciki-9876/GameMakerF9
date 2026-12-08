// Smoke test for a free-creation web project: data loads, the UI strings exist, and the starter scene moves.
import { Data } from "../core/data.js";
import { Input } from "../core/input.js";
import { StartScene } from "../game/boot.js";

export function test_strings(t) {
  t.ok(Data.has("title.name"), "title.name is in the strings table");
  t.ok(Data.tr("title.name") !== "title.name", "title.name has text");
}

export function test_start_scene_moves(t) {
  const s = new StartScene();
  s.enter();
  const x0 = s.x;
  Input.bot = () => ({ x: 1, y: 0 });
  for (let i = 0; i < 30; i++) s.tick();
  Input.bot = null;
  t.ok(s.x > x0, "holding right moves the hero right");
}
