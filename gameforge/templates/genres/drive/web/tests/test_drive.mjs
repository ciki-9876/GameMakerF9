// Trip rules: fuel burns faster on the throttle, a stop next to loot refuels, reaching the camp is reported once.
import { Data } from "../core/data.js";
import { rules, newTrip, tick } from "../game/logic.js";

export function test_strings(t) {
  for (const k of ["title.name", "hud.fuel", "hud.kmh", "toast.arrived"]) t.ok(Data.has(k), `${k} is in the strings table`);
}

export function test_fuel_burn(t) {
  const R = rules(Data), a = newTrip(R), b = newTrip(R), car = { x: 0, z: 0, v: 10 };
  for (let i = 0; i < 60; i++) { tick(a, R, 1, car, 0); tick(b, R, 1, car, 1); }
  t.ok(b.fuel < a.fuel, "full throttle burns more than idling");
  t.ok(a.fuel < R.fuel_start, "idling still burns");
}

export function test_scavenge(t) {
  const R = rules(Data), trip = newTrip(R), loot = [{ x: 3, z: 0, taken: false }];
  t.eq(tick(trip, R, 0.1, { x: 0, z: 0, v: 8 }, 0, { scavenge: true, loot }).includes("loot"), false, "no loot while moving");
  const ev = tick(trip, R, 0.1, { x: 0, z: 0, v: 0 }, 0, { scavenge: true, loot });
  t.ok(ev.includes("loot") && trip.loot === 1 && trip.fuel > R.fuel_start, "a stop next to loot refuels");
  t.eq(tick(trip, R, 0.1, { x: 0, z: 0, v: 0 }, 0, { scavenge: true, loot }).includes("loot"), false, "each loot point once");
}

export function test_arrival(t) {
  const R = rules(Data), trip = newTrip(R), camp = { x: 0, z: 5 };
  t.ok(tick(trip, R, 0.1, { x: 0, z: 0, v: 3 }, 0, { camp }).includes("arrived"), "arrives near the camp");
  t.eq(tick(trip, R, 0.1, { x: 0, z: 0, v: 3 }, 0, { camp }).length, 0, "arrival is reported once");
}
