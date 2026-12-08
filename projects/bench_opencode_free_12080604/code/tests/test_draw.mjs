// The scene must draw a live frame and the game-over frame without throwing (the canvas is stubbed in Node).
import { Input } from "../core/input.js";
import { RunScene } from "../game/boot.js";

function stubCtx() {
  const g = { fillStyle: "", strokeStyle: "", font: "", textAlign: "", textBaseline: "",
    globalAlpha: 1, globalCompositeOperation: "" };
  g.fillRect = () => {}; g.strokeRect = () => {}; g.fillText = () => {}; g.drawImage = () => {};
  g.save = () => {}; g.restore = () => {}; g.translate = () => {}; g.scale = () => {}; g.setTransform = () => {};
  g.measureText = (s) => ({ width: String(s).length * 6 });
  return g;
}

export function test_draw_live_and_over(t) {
  Input.bot = () => ({ jump: false });
  const s = new RunScene(1);
  s.enter();
  for (let i = 0; i < 60; i++) s.tick();
  let threw = null;
  try { s.draw(stubCtx()); } catch (e) { threw = e; }
  t.ok(!threw, "draws a live frame" + (threw ? ": " + threw.message : ""));
  let n = 0;
  while (s.over === 0 && n++ < 600) s.tick();
  t.ok(s.over > 0, "the run ended without holding");
  threw = null;
  try { s.draw(stubCtx()); } catch (e) { threw = e; }
  t.ok(!threw, "draws the game-over frame" + (threw ? ": " + threw.message : ""));
  Input.bot = null;
}
