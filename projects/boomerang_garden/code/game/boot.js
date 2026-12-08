// Boomerang Garden: title screen, then a 60 s garden round (play.js). ?bot=1 skips the title and lets the playtest
// bot (bot.js) play round after round (the result screen restarts with the same bot).
import { PlayScene, title } from "./play.js";
import { makeBot } from "./bot.js";

export async function boot(engine) {
  if (engine.query.bot) return engine.go(new PlayScene({ bot: makeBot(() => engine.scene?.game) }));
  engine.go(title());
}
