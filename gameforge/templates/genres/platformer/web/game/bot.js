// Playtest bot (SYS-QA): follows the route policy forge/platformer.py planned (data/routes.json: the next move from
// every standable column), one input per 60 Hz tick, the same procedure the planner simulated. Before each move it
// looks ahead with the same PixelBody maths against the enemies' predicted paths and waits, dodges or stomps instead
// of walking into one. Used by the Node test (tests/bot_platformer.mjs) and in the browser with ?bot=1.
const MAX_WAIT = 300, LOOK_FALL = 120;

export class Bot {
  constructor(Data) {
    this.plans = Data.table("routes").levels || [];
    this.report = { waits: 0, dodges: 0, events: [] };
    this.level = null;
  }
  attach(level) {
    this.level = level; this.hero = level.hero; this.queue = []; this.mode = "air"; this.waited = 0;
    this.prevJump = false; this.settleT = 0; this.targetX = 0;
    this.policy = (this.plans.find((p) => p.name === level.data.name) || {}).policy || {};
    if (!Object.keys(this.policy).length) this.report.events.push(`no route plan for level ${level.data.name}`);
  }
  onEvent(e) {
    if (e.type === "stomp" && this.mode === "macro") { this.queue = []; this.mode = "air"; }
    if (e.type === "respawn") { this.queue = []; this.mode = "air"; }
  }
  /** The input for this tick. */
  input() {
    const b = this.hero.body;
    if (this.hero.hurtT > 0) { this.queue = []; this.mode = "air"; }
    if (this.mode === "macro") {
      if (this.queue.length) return this.press(this.queue.shift());
      this.mode = "air";
    }
    if (this.mode === "air" || !b.grounded()) {
      this.mode = "air";
      if (!b.grounded()) return this.press([0, false]);
      const key = b.nodeKey();
      if (!key) return this.press([0, false]);
      this.targetX = +key.split(",")[0] * 16 + 8;
      this.mode = "settle"; this.settleT = 0;
    }
    const dx = this.targetX - (b.x + b.rx);
    if ((Math.abs(dx) <= 1 && b.vx === 0) || this.settleT > 180) return this.startMove(b);
    this.settleT++;
    return this.press([this.settleX(b, dx), false]);
  }
  settleX(b, dx) {
    const stop = (b.vx * b.vx) / (2 * +b.P.run_accel);
    if (Math.abs(dx) <= 1) return 0;
    if (dx > 0) return b.vx <= 0 || stop < dx - 1 ? 1 : 0;
    return b.vx >= 0 || stop < -dx - 1 ? -1 : 0;
  }
  press([x, jh]) { const d = { x, jump: jh, pressed: jh && !this.prevJump }; this.prevJump = jh; return d; }
  startMove(b) {
    const key = b.nodeKey(), p = this.policy[key];
    if (!p) {
      const n = this.nearestPlanned(key);
      if (!n) return this.press([0, false]);
      this.targetX = +n.split(",")[0] * 16 + 8; this.settleT = 0;
      return this.press([this.settleX(b, this.targetX - (b.x + b.rx)), false]);
    }
    const inputs = expand(p.m);
    if (this.waited >= MAX_WAIT || this.lookAhead(inputs).hurt < 0) return this.go(inputs);
    if (this.lookAhead(hold(30, 0, false)).hurt < 0) {
      if (this.waited === 0) this.report.waits++;
      this.waited++;
      return this.press([this.settleX(b, this.targetX - (b.x + b.rx)), false]);
    }
    for (const alt of dodges()) if (this.lookAhead(alt).hurt < 0) { this.report.dodges++; return this.go(alt); }
    return this.go(inputs);
  }
  go(inputs) {
    this.waited = 0; this.queue = inputs.slice(); this.mode = "macro";
    if (!this.queue.length) { this.mode = "air"; return this.press([0, false]); }
    return this.press(this.queue.shift());
  }
  nearestPlanned(key) {
    let tx = this.hero.body.x >> 4, ty = this.hero.body.y >> 4;
    if (key) [tx, ty] = key.split(",").map(Number);
    let best = "", bd = 1 << 30;
    for (const k of Object.keys(this.policy)) {
      const [x, y] = k.split(",").map(Number), d = Math.abs(x - tx) + 4 * Math.abs(y - ty);
      if (d < bd) { bd = d; best = k; }
    }
    return best;
  }
  lookAhead(inputs) {
    const res = { hurt: -1, stomp: -1 }, b = this.hero.body.clone(), n = inputs.length + LOOK_FALL;
    const paths = this.level.critters.filter((e) => !e.dead && Math.abs(e.x - b.x) < 240).map((e) => e.predict(n));
    if (!paths.length) return res;
    let prev = this.prevJump, inv = this.hero.invuln;
    for (let k = 0; k < n; k++) {
      let ix = 0, jh = false;
      if (k < inputs.length) [ix, jh] = inputs[k];
      else if (b.grounded()) break;
      b.step(ix, jh && !prev, jh);
      prev = jh; inv -= 1 / 60;
      const hr = b.rect();
      for (const path of paths) {
        const er = path[k];
        if (hr.x < er.x + er.w && er.x < hr.x + hr.w && hr.y < er.y + er.h && er.y < hr.y + hr.h) {
          if (b.vy > 0 && b.y - er.y <= 6) { res.stomp = k; return res; }
          if (inv <= 0) { res.hurt = k; return res; }
        }
      }
    }
    return res;
  }
}
const hold = (n, x, j) => Array.from({ length: n }, () => [x, j]);
const expand = (m) => m.flatMap(([n, x, j]) => hold(n | 0, x | 0, !!j));
const dodges = () => [hold(30, 0, true), hold(11, 0, true), ...[1, -1].flatMap((d) => [[...hold(30, d, true), ...hold(30, d, false)], hold(14, d, false)])];
