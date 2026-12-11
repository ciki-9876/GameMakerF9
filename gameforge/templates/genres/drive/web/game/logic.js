// Rules of a driving trip, without three.js (Node tests and the QA check run them): fuel, scavenging, arrival.
// Numbers come from the DATA-DRIVE table (design/content/data-drive.md); defaults keep a page without data/ playable.
export const DEFAULTS = { fuel_start: 0.55, burn_idle: 0.0007, burn_throttle: 0.004, loot_fuel: 0.08, loot_radius: 10,
  stop_speed: 1, camp_radius: 22, cruise: 15, loot_every: 75 };

export function rules(Data) {
  const r = { ...DEFAULTS };
  for (const row of Data?.rows?.("drive") || []) if (row.id in r) r[row.id] = +row.value;
  return r;
}

export function newTrip(R) { return { fuel: R.fuel_start, loot: 0, arrived: false, stalled: false, t: 0 }; }

/** Advance one step. car = { x, z, v }, throttle 0..1. Returns the events of this step ("loot", "arrived", "empty"). */
export function tick(trip, R, dt, car, throttle, { scavenge = false, loot = [], camp = null } = {}) {
  const ev = [];
  trip.t += dt;
  const was = trip.fuel;
  trip.fuel = Math.max(0, trip.fuel - dt * (R.burn_idle + R.burn_throttle * throttle));
  if (was > 0 && trip.fuel <= 0) { trip.stalled = true; ev.push("empty"); }
  if (scavenge && Math.abs(car.v) < R.stop_speed) {
    const l = loot.find((l) => !l.taken && Math.hypot(l.x - car.x, l.z - car.z) < R.loot_radius);
    if (l) { l.taken = true; trip.loot++; trip.fuel = Math.min(1, trip.fuel + R.loot_fuel); trip.stalled = false; ev.push("loot"); }
  }
  if (camp && !trip.arrived && Math.hypot(camp.x - car.x, camp.z - car.z) < R.camp_radius) { trip.arrived = true; ev.push("arrived"); }
  return ev;
}

/** A whole trip along a straight road of `length` metres with loot every `spacing` metres, driven at cruise speed.
 *  policy "scavenge" stops at every loot point (30 s detour each), "ignore" drives past. Used by the bot and the check. */
export function simulateTrip(R, { length, spacing, policy = "scavenge", dt = 0.25 }) {
  const trip = newTrip(R), loot = [];
  for (let s = spacing; s < length; s += spacing) loot.push({ x: s, z: 4, taken: false });
  const car = { x: 0, z: 0, v: 0 }, camp = { x: length, z: 0 };
  let stopT = 0;
  while (trip.t < 3600 && !trip.arrived) {
    const near = policy === "scavenge" && loot.find((l) => !l.taken && Math.abs(l.x - car.x) < 2);
    let thr = 0;
    if (near) { car.v = 0; stopT += dt; } else if (trip.fuel > 0) { car.v = R.cruise; thr = 0.6; } else { car.v = 0; break; }
    car.x += car.v * dt;
    tick(trip, R, dt, car, thr, { scavenge: !!near && stopT > 1, loot, camp });
    if (!near) stopT = 0;
  }
  return { arrived: trip.arrived, fuel: trip.fuel, loot: trip.loot, seconds: Math.round(trip.t), distance: Math.round(car.x) };
}
