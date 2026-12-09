// Entry point of a gameforge web game. Loads data and assets, then hands over to the game's boot() (game/boot.js,
// supplied by the genre pack or by the project's own code/ folder). URL switches, for people and for the studio:
//   ?level=N   start at level N        ?bot=1   let the playtest bot play     ?lang=en   language
//   ?mute=1    no sound                ?shot=S  run S seconds instantly, draw one frame, then stop (screenshots)
//   ?check=S   run S seconds instantly and report errors in document.title (the studio's "engine run" gate)
// Playtest kits (playtest_kit) set window.GF_PLAYTEST before this script; core/playtest.js then records anonymous
// events (Engine.log) after the player agrees, asks the short questionnaire and hands the session back.
import { Engine } from "./core/engine.js";
import { Data } from "./core/data.js";
import { Assets } from "./core/assets.js";
import { boot } from "./game/boot.js";
import { TEXT_ISSUES } from "./core/ui.js";

const q = Engine.query;
const errors = [];
const fail = (msg) => { errors.push(String(msg).slice(0, 300)); if (Engine.mode !== "play") return; console.error(msg); };
addEventListener("error", (e) => fail(`${e.message} @ ${(e.filename || "").split("/").pop()}:${e.lineno}`));
addEventListener("unhandledrejection", (e) => fail(e.reason?.stack || e.reason));
Engine.errors = errors;

(async () => {
  try {
    await Data.load();
    if (q.lang) Data.lang = q.lang;
    await Promise.all([Assets.loadAll(), document.fonts.load('10px "FusionPixel"').catch(() => null)]);
    document.title = Data.tr("title.name");
    Engine.init(document.getElementById("screen"));
    document.getElementById("boot").remove();
    const pt = globalThis.GF_PLAYTEST ? await import("./core/playtest.js") : null;
    if (pt) await pt.start(Engine);
    if (q.check != null) {        // text drawn around ui.text (own fillText / font) skips the crisp pixel font
      const P = CanvasRenderingContext2D.prototype;
      for (const fn of ["fillText", "strokeText"]) {
        const orig = P[fn];
        P[fn] = function (...a) {
          const st = new Error().stack || "";
          if (!/core\/ui\.js/.test(st) && TEXT_ISSUES.length < 20) {
            const at = st.split("\n")[2]?.trim().replace(/^at /, "").replace(/https?:\/\/[^/]+\//, "") || "";
            const msg = `blurry text: ${fn} called directly at ${at} (draw text with ui.text)`;
            if (!TEXT_ISSUES.includes(msg)) TEXT_ISSUES.push(msg);
          }
          return orig.apply(this, a);
        };
      }
    }
    await boot(Engine);
    if (q.check != null) {
      const secs = Number(q.check) || 5;      // tick and draw (every 6th frame), so drawing code is checked too
      for (let i = 0; i < secs * 10 && !Engine.errors.length; i++) {
        Engine.runFor(0.1);
        try { Engine.draw(); } catch (e) { Engine.errors.push(String(e.stack || e).slice(0, 300)); }
      }
      for (const t of TEXT_ISSUES) errors.push(t);
      if (pt) await pt.finish("check");
      document.title = "CHECK:" + JSON.stringify({ ok: errors.length === 0, errors, frames: Engine.frame, scene: Engine.scene?.name || "" });
    } else if (q.shot != null) {
      Engine.runFor(Number(q.shot) || 0);
      Engine.draw();
      document.title = "SHOT_READY";
    } else Engine.start();
  } catch (e) {
    fail(e.stack || e);
    document.title = "CHECK:" + JSON.stringify({ ok: false, errors, frames: Engine.frame, scene: "" });
    const b = document.getElementById("boot"); if (b) b.textContent = "error: " + e.message;
  }
})();
