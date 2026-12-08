// Drawing: the run scene draws whole frames (cart and ore sprites, HUD, results screen) without throwing.
// web_run only steps the logic, so a draw() error would otherwise show up only as a blank screenshot.
import { H } from "../core/engine.js";
import { Assets } from "../core/assets.js";
import { Input } from "../core/input.js";
import { RunScene } from "../game/boot.js";

/** A canvas context that accepts every call and counts drawImage. */
function stubCtx() {
  const calls = { drawImage: 0 };
  const ctx = new Proxy({}, {
    get(o, k) {
      if (k in o) return o[k];
      if (k === "measureText") return () => ({ width: 0 });
      return (...a) => { if (k === "drawImage") calls.drawImage++; };
    },
    set(o, k, v) { o[k] = v; return true; },
  });
  return { ctx, calls };
}

export function test_sprite_meta_present(t) {
  for (const n of ["cart", "gold_ore"]) {
    t.ok(!!Assets.meta[n]?.origin, `${n} has an origin in assets/index.json`);
  }
  t.eq(Assets.meta.cart?.anims?.roll?.frames?.length, 3, "cart roll has 3 frames");
}

export function test_run_scene_draws_with_sprites(t) {
  Assets.images.cart = {}; Assets.images.gold_ore = {};       // pretend the PNGs loaded
  const s = new RunScene(1);
  s.enter();
  t.ok(!!s.cartSpr && !!s.oreSpr, "scene picks up the cart and ore sprites");
  Input.bot = () => ({ jump: false });
  const { ctx, calls } = stubCtx();
  let err = null;
  try {
    for (let i = 0; i < 60; i++) { s.tick(); s.draw(ctx); }
    s.sim.state = "air"; s.sim.y = H + 1; s.tick();
    for (let i = 0; i < 40; i++) { s.tick(); s.draw(ctx); }
  } catch (e) { err = String(e.stack || e).slice(0, 300); }
  Input.bot = null;
  delete Assets.images.cart; delete Assets.images.gold_ore;
  t.eq(err, null, "draw() never throws, running or on the results screen");
  t.ok(calls.drawImage >= 100, `sprites were drawn (${calls.drawImage} drawImage calls)`);
}
