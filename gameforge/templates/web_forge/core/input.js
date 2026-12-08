// Action-based input (same action names as the Godot games): keyboard and gamepad, held state plus a "pressed this
// tick" edge that is latched between ticks so a tap shorter than one frame is never lost. A bot can take over by
// setting Input.bot = () => ({ x, y, jump, pressed, ... }) which games read through Input.axis()/held()/pressed().
export const ACTIONS = {
  move_left: ["KeyA", "ArrowLeft"], move_right: ["KeyD", "ArrowRight"],
  move_up: ["KeyW", "ArrowUp"], move_down: ["KeyS", "ArrowDown"],
  jump: ["Space", "KeyK", "KeyZ", "KeyW", "ArrowUp"], action: ["KeyJ", "KeyX"], interact: ["KeyE"], pause: ["Escape", "KeyP"],
  ui_up: ["KeyW", "ArrowUp"], ui_down: ["KeyS", "ArrowDown"], ui_left: ["KeyA", "ArrowLeft"], ui_right: ["KeyD", "ArrowRight"],
  ui_accept: ["KeyE", "KeyJ", "Space", "Enter"], ui_cancel: ["Escape"],
};
const PAD = { jump: [0], action: [2], interact: [3], pause: [9], ui_accept: [0], ui_cancel: [1],
  move_left: [14], move_right: [15], move_up: [12], move_down: [13], ui_up: [12], ui_down: [13], ui_left: [14], ui_right: [15] };

const keys = new Set();
const latched = new Set();     // keys pressed since the last tick
const padHeld = new Set();
let padPrev = new Set();

export const Input = {
  bot: null,
  attach(el) {
    const tgt = globalThis.window || el;
    tgt.addEventListener("keydown", (e) => {
      if (e.repeat) return;
      keys.add(e.code); latched.add(e.code);
      if (e.code.startsWith("Arrow") || e.code === "Space") e.preventDefault();
    });
    tgt.addEventListener("keyup", (e) => keys.delete(e.code));
    tgt.addEventListener("blur", () => keys.clear());
  },
  poll() {
    padPrev = new Set(padHeld);
    padHeld.clear();
    const pads = globalThis.navigator?.getGamepads?.() || [];
    for (const p of pads) {
      if (!p) continue;
      p.buttons.forEach((b, i) => { if (b.pressed) padHeld.add(i); });
      if (p.axes[0] < -0.5) padHeld.add(14);
      if (p.axes[0] > 0.5) padHeld.add(15);
      if (p.axes[1] < -0.5) padHeld.add(12);
      if (p.axes[1] > 0.5) padHeld.add(13);
    }
  },
  endTick() { latched.clear(); },
  held(a) { return (ACTIONS[a] || []).some((k) => keys.has(k)) || (PAD[a] || []).some((b) => padHeld.has(b)); },
  pressed(a) { return (ACTIONS[a] || []).some((k) => latched.has(k)) || (PAD[a] || []).some((b) => padHeld.has(b) && !padPrev.has(b)); },
  axis(neg, pos) { return (this.held(pos) ? 1 : 0) - (this.held(neg) ? 1 : 0); },
  /** For tests: press/release a key by code. */
  _key(code, down) { if (down) { keys.add(code); latched.add(code); } else keys.delete(code); },
};
