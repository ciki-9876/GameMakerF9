// Action-based input (same action names as the Godot games): keyboard and gamepad, held state plus a "pressed this
// tick" edge that is latched between ticks so a tap shorter than one frame is never lost. A bot can take over by
// setting Input.bot = () => ({ x, y, jump, pressed, ... }) which games read through Input.axis()/held()/pressed().
// The mouse (Input.mouse in game pixels, Input.clicked(btn)) is for board games, tower defense, cards and menus.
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

const clicks = new Set();     // mouse buttons clicked since the last tick (0 left, 2 right)

export const Input = {
  bot: null,
  /** Pointer in game pixels (320×180), or -1 when it has never been over the canvas. */
  mouse: { x: -1, y: -1, inside: false, moved: false, down: false },
  attach(el) {
    const tgt = globalThis.window || el;
    if (el?.addEventListener) {
      const at = (e) => {
        const r = el.getBoundingClientRect();
        this.mouse.x = Math.floor(((e.clientX - r.left) / r.width) * (el.width || 320));
        this.mouse.y = Math.floor(((e.clientY - r.top) / r.height) * (el.height || 180));
        this.mouse.inside = true; this.mouse.moved = true;
      };
      el.addEventListener("pointermove", at);
      el.addEventListener("pointerdown", (e) => { at(e); clicks.add(e.button); if (e.button === 0) this.mouse.down = true; el.focus?.(); });
      el.addEventListener("pointerup", (e) => { if (e.button === 0) this.mouse.down = false; });
      el.addEventListener("pointerleave", () => { this.mouse.inside = false; this.mouse.down = false; });
      el.addEventListener("contextmenu", (e) => e.preventDefault());
    }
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
  endTick() { latched.clear(); clicks.clear(); this.mouse.moved = false; },
  /** A mouse click this tick: 0 = left, 2 = right. */
  clicked(btn = 0) { return clicks.has(btn); },
  held(a) { return (ACTIONS[a] || []).some((k) => keys.has(k)) || (PAD[a] || []).some((b) => padHeld.has(b)); },
  pressed(a) { return (ACTIONS[a] || []).some((k) => latched.has(k)) || (PAD[a] || []).some((b) => padHeld.has(b) && !padPrev.has(b)); },
  /** A raw key by KeyboardEvent.code ("Digit1", "KeyF", "Enter"…) for game-specific shortcuts. */
  keyPressed(code) { return latched.has(code); },
  keyHeld(code) { return keys.has(code); },
  axis(neg, pos) { return (this.held(pos) ? 1 : 0) - (this.held(neg) ? 1 : 0); },
  /** For tests: press/release a key by code. */
  _key(code, down) { if (down) { keys.add(code); latched.add(code); } else keys.delete(code); },
  /** For tests: a click at game pixel (x, y). */
  _click(x, y, btn = 0) { this.mouse.x = x; this.mouse.y = y; this.mouse.inside = true; this.mouse.moved = true; clicks.add(btn); },
};
