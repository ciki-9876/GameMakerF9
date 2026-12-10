// Map layout and lane-push rules of the arena (three-lane, MOBA-like), without three.js: Node tests and the QA check
// run them, game/boot.js builds the 3D map from the same layout. Numbers come from the DATA-ARENA table.
export const HALF = 32;
export const BASE = { A: [-26, 26], B: [26, -26] };
export const LANES = {
  top: [[-25, 21], [-26.5, 4], [-27, -12], [-24.5, -24.5], [-12, -27], [4, -26.5], [21, -25]],
  mid: [[-21, 21], [-11, 10], [0, 0.5], [10, -10], [21, -21]],
  bot: [[-21, 25], [-4, 26.5], [12, 27], [24.5, 24.5], [27, 12], [26.5, -4], [25, -21]],
};
export const RIVER = [[-40, -24], [-28, -16.5], [-16, -9], [-6, -3.5], [0, 0], [6, 3.5], [16, 9], [28, 16.5], [40, 24]];
export const CAMPS = [[-14, 2], [-4, 14], [-18, -6], [8, 18], [14, -2], [4, -14], [18, 6], [-8, -18]];
export const TOWER_AT = [0.14, 0.30, 0.44];   // lane fractions of the three towers each team owns per lane

export const DEFAULTS = { wave_every: 22, wave_size: 4, minion_hp: 550, ranged_hp: 300, minion_dmg: 20, ranged_dmg: 24, minion_speed: 2.0,
  attack_every: 1.1, tower_hp: 1300, tower_dmg: 110, tower_every: 1.2, tower_range: 6.2, hero_dmg: 55, hero_every: 0.9 };

export function rules(Data) {
  const r = { ...DEFAULTS };
  for (const row of Data?.rows?.("arena") || []) if (row.id in r) r[row.id] = +row.value;
  return r;
}

export function polyLen(pts) { let L = 0; for (let i = 0; i < pts.length - 1; i++) L += Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]); return L; }
export function distToPoly(pts, x, z) {
  let best = Infinity;
  for (let i = 0; i < pts.length - 1; i++) {
    const [ax, az] = pts[i], [bx, bz] = pts[i + 1], dx = bx - ax, dz = bz - az, L2 = dx * dx + dz * dz;
    const u = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / L2));
    best = Math.min(best, Math.hypot(x - ax - dx * u, z - az - dz * u));
  }
  return best;
}

/** One lane pushed for `seconds`: minion waves from both ends, towers at TOWER_AT, optional hero on team A.
 *  1D along the lane (t = metres from base A). Returns towers lost per team and where the fighting ended up. */
export function simulateLane(R, { length, seconds = 300, hero = false, dt = 0.1 }) {
  const towers = [];
  for (const f of TOWER_AT) { towers.push({ team: "A", t: length * f, hp: R.tower_hp, cd: 0 }); towers.push({ team: "B", t: length * (1 - f), hp: R.tower_hp, cd: 0 }); }
  let units = [], waveT = 0, heroCd = 0;
  const H = hero ? { team: "A", t: length * 0.3, hp: Infinity } : null;
  for (let time = 0; time < seconds; time += dt) {
    if ((waveT -= dt) <= 0) {
      waveT = R.wave_every;
      for (const team of ["A", "B"]) for (let i = 0; i < R.wave_size; i++) {
        const ranged = i === R.wave_size - 1, off = 1.5 + i * 0.9;
        units.push({ team, ranged, t: team === "A" ? off : length - off, hp: ranged ? R.ranged_hp : R.minion_hp, cd: 0 });
      }
    }
    const foesOf = (team) => [...units.filter((u) => u.team !== team && u.hp > 0), ...towers.filter((w) => w.team !== team && w.hp > 0)];
    for (const u of units) {
      if (u.hp <= 0) continue;
      u.cd -= dt;
      const dir = u.team === "A" ? 1 : -1, range = u.ranged ? 3.2 : 1.0;
      let foe = null, fd = 4.2;
      for (const e of foesOf(u.team)) { const d = Math.abs(e.t - u.t); if (d < fd) { fd = d; foe = e; } }
      if (foe) { if (fd > range + (foe.cd !== undefined && foe.hp > 1000 ? 1 : 0.2)) u.t += Math.sign(foe.t - u.t) * R.minion_speed * dt;
        else if (u.cd <= 0) { u.cd = R.attack_every; foe.hp -= u.ranged ? R.ranged_dmg : R.minion_dmg; } }
      else u.t = Math.max(0, Math.min(length, u.t + dir * R.minion_speed * dt));
    }
    for (const w of towers) {
      if (w.hp <= 0 || (w.cd -= dt) > 0) continue;
      const tgt = units.filter((u) => u.team !== w.team && u.hp > 0 && Math.abs(u.t - w.t) < R.tower_range).sort((a, b) => Math.abs(a.t - w.t) - Math.abs(b.t - w.t))[0];
      if (tgt) { w.cd = R.tower_every; tgt.hp -= R.tower_dmg; }
    }
    if (H && (heroCd -= dt) <= 0) {   // the hero walks with the front of its wave and hits whatever is closest
      const front = units.filter((u) => u.team === "A" && u.hp > 0).sort((a, b) => b.t - a.t)[0];
      if (front) H.t = front.t - 1.6;
      const tgt = foesOf("A").filter((e) => Math.abs(e.t - H.t) < 3.6).sort((a, b) => Math.abs(a.t - H.t) - Math.abs(b.t - H.t))[0];
      if (tgt) { heroCd = R.hero_every; tgt.hp -= R.hero_dmg; }
    }
    units = units.filter((u) => u.hp > 0);
  }
  const lost = (team) => towers.filter((w) => w.team === team && w.hp <= 0).length;
  const front = units.length ? units.reduce((a, u) => a + u.t, 0) / units.length / length : 0.5;
  return { lostA: lost("A"), lostB: lost("B"), front: +front.toFixed(2), units: units.length };
}
