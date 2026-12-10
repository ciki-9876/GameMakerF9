// Driving survival (3D, web): a long road through a wasteland, fuel that runs down, loot to scavenge, a camp to reach.
// Look: the painted kit (gf/painted) by default — renderer, post (ink + Kuwahara + bloom), sky, trees, grass, PBR road
// texture, vehicle handling and chase camera all come from it; this file only shapes the content. Rules: game/logic.js.
// The vehicle is the project's Blender model assets/vehicle/vehicle.glb (specs/blender/vehicle.json) when it exists.
import { THREE, rng, fbm, sstep, canvasTex, createPainted, ridges, toon, pbrTexture, makePath, ribbon, heightField,
  plantTrees, grassTufts, scatter, profileBody, slopePanel, wheel, mats, createDriver, chaseCam, fxKeys, loadGLB, vehicleFromGLB } from "gf/painted";
import { rules, newTrip, tick } from "./logic.js";

let G = null;

export default {
  scene: "road",
  async init(ctx) { G = await build(ctx); },
  update(dt, ctx) { G.step(dt, ctx); },
  render(ctx) { G.draw(ctx); },
  bot(ctx) { G.auto = true; },
  state() { return { fuel: +G.trip.fuel.toFixed(3), loot: G.trip.loot, arrived: G.trip.arrived, speed: +G.st.v.toFixed(2), backend: "WebGL2" }; },
};

async function build(ctx) {
  const { Q, tr } = ctx, proj = ctx.Data.project(), R = rules(ctx.Data);
  const camMode = Q.get("cam") || proj.camera || "chase";
  const P = createPainted({ time: Q.get("time") || "toxic", fov: camMode === "diorama" ? 24 : 56, bloom: [0.3, 0.5, 1.35],
    ink: { near: 6, far: 110, amount: 0.8, lo: 0.06, hi: 0.16 }, envIntensity: 0.14 });
  const { scene } = P;
  ridges(P, [[640, 110, 0xb59a78, 4], [480, 60, 0x9a8466, 9]]);

  // ---------------- road: an old highway looping through the waste ----------------
  const RR = rng(1977), ctrl = [];
  for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2, r = 200 + (RR() - 0.5) * 110; ctrl.push(new THREE.Vector3(Math.cos(a) * r * 1.1, 0, Math.sin(a) * r * 0.7)); }
  const road = makePath(ctrl, { heightAt: (u) => 6 * Math.sin(u * Math.PI * 2 * 2 + 0.4) + 3 * Math.sin(u * Math.PI * 2 * 5) });
  const ROAD_W = 9;
  function terrainH(x, z) {
    const n = road.nearest(x, z);
    const dunes = (fbm(x * 0.008, z * 0.008, 4) - 0.45) * 34 + (fbm(x * 0.06 + 3, z * 0.06, 2) - 0.5) * 2.5;
    const away = sstep(n.d, ROAD_W * 0.5 + 2, 40), sink = 0.5 * (1 - sstep(n.d, ROAD_W * 0.5 + 0.4, ROAD_W * 0.5 + 2.5));
    return { h: n.y - 0.08 - sink + (dunes + Math.min(25, Math.max(0, n.d - 8) * 0.06)) * away, n };
  }
  const groundAt = (x, z) => { const { h, n } = terrainH(x, z); return n.d < ROAD_W * 0.5 ? n.y : h; };

  // cracked asphalt with faded lines, sand drifts and oily puddles (per-pixel rule for the kit's pbrTexture)
  const asphalt = pbrTexture({ w: 256, h: 1024, normal: 1.0, sample: (u, v, x, y) => {
    const vv = v * 4, grain = fbm(x * 0.6, y * 0.6, 2), big = fbm(u * 5, vv * 5, 4);
    const crack = Math.pow(1 - Math.abs(fbm(u * 14 + 1, vv * 14, 3) * 2 - 1), 48) * sstep(big, 0.38, 0.55);
    const lane = Math.abs(u - 0.5) < 0.012 && (vv * 8 % 1) < 0.55 ? 1 : 0;
    const edgeLine = Math.abs(Math.abs(u - 0.5) - 0.43) < 0.01 ? 1 : 0;
    const sand = sstep(Math.abs(u - 0.5), 0.28, 0.5) * 0.8 + sstep(fbm(u * 3 + 5, vv * 3, 3), 0.55, 0.7) * 0.7;
    const puddle = sstep(big + (1 - Math.abs(u - 0.5) * 2) * 0.05, 0.63, 0.66) * (1 - sand);
    const patch = sstep(fbm(u * 2 + 9, vv * 2, 2), 0.62, 0.64);
    let c = [0.20, 0.20, 0.21].map((k) => k * (0.8 + grain * 0.45));
    if (patch) c = c.map((k) => k * 0.7);
    const paint = Math.max(lane * 0.75, edgeLine * 0.6) * (0.4 + 0.6 * sstep(fbm(x * 0.3, y * 0.3, 2), 0.35, 0.6));
    c = c.map((k, i) => k * (1 - paint) + [0.78, 0.62, 0.22][i] * paint);
    c = c.map((k, i) => k * (1 - Math.min(1, sand)) + [0.62, 0.50, 0.34][i] * Math.min(1, sand) * (0.85 + grain * 0.3));
    c = c.map((k) => k * (1 - crack * 0.75) * (1 - puddle * 0.5));
    return { c, h: grain * 0.18 - crack * 0.7 + big * 0.04 - puddle * 0.08, r: 0.85 - puddle * 0.8 - patch * 0.05 };
  } });
  scene.add(ribbon(road, ROAD_W, new THREE.MeshStandardMaterial({ ...asphalt, normalScale: new THREE.Vector2(0.45, 0.45), envMapIntensity: 6,
    polygonOffset: true, polygonOffsetFactor: -2 }), { uvPerMeter: 0.25 }));
  scene.add(heightField({ size: 820, segs: 260, height: (x, z) => terrainH(x, z).h, color: (x, z, h) => {
    const n = road.nearest(x, z), g = fbm(x * 0.04, z * 0.04, 3), sand = sstep(fbm(x * 0.012 + 7, z * 0.012, 3), 0.45, 0.62), rock = sstep(h - n.y, 12, 22);
    let c = [0.50 + g * 0.12, 0.45 + g * 0.10, 0.25 + g * 0.05];
    c = c.map((k, i) => k * (1 - sand) + [0.70, 0.58, 0.40][i] * sand);
    c = c.map((k, i) => k * (1 - rock * 0.8) + [0.55, 0.47, 0.40][i] * rock * 0.8);
    if (n.d < ROAD_W * 0.5 + 1.4) c = [0.48, 0.40, 0.30];
    return c;
  } }));

  // ---------------- vegetation: dead trees, pines, bushes, grass, rocks ----------------
  const kinds = [{ kind: "dead", seed: 3, color: 0x4a3c32 }, { kind: "dead", seed: 8, color: 0x5a4a3c }, { kind: "pine", seed: 13, color: 0x5d6a3a },
    { kind: "bush", seed: 21, color: 0x8a8a4a }, { kind: "broad", seed: 15, color: 0x9a8a3e }];
  const lists = kinds.map(() => []);
  { const r = rng(77);
    for (let k = 0; k < 900; k++) { const x = (r() - 0.5) * 760, z = (r() - 0.5) * 760, { h, n } = terrainH(x, z);
      if (n.d < ROAD_W * 0.5 + 3 || n.d > 180) continue; if (r() > 1.1 - n.d / 120) continue;
      const ki = r() < 0.45 ? (r() < 0.5 ? 0 : 1) : r() < 0.5 ? 3 : r() < 0.6 ? 2 : 4;
      lists[ki].push([x, h, z, (ki === 3 ? 1.2 : 0.75) + r() * 0.6, r() * 6.28]); } }
  plantTrees(P, kinds, lists);
  { const r = rng(5), pts = [];
    for (let k = 0; k < 9000; k++) { const i = r() * road.NS | 0, p = road.at(i), s = road.side(i), sd = r() < 0.5 ? -1 : 1, off = ROAD_W / 2 + 0.6 + Math.pow(r(), 1.5) * 12;
      const x = p.x + s.x * sd * off + (r() - 0.5) * 2, z = p.z + s.z * sd * off + (r() - 0.5) * 2; pts.push([x, terrainH(x, z).h, z, 0.5 + r() * 0.7, r() * 6.28]); }
    grassTufts(P, pts, { color: 0xa89a52, flower: 0xd8b04a, flowerGlow: 0x3a2410, flowerRatio: 0.05, height: 0.8 }); }
  { const r = rng(9), L = []; for (let k = 0; k < 260; k++) { const x = (r() - 0.5) * 700, z = (r() - 0.5) * 700, { h, n } = terrainH(x, z); if (n.d < ROAD_W) continue; L.push([x, h, z, 0.6 + r() * 2.2, r() * 6.28, 1, 0.55 + r() * 0.3, 1]); }
    scatter(P, new THREE.DodecahedronGeometry(1, 0), toon({ color: 0x8a7a68 }), L); }

  // ---------------- props: leaning power poles, wrecks with loot, roadblocks ----------------
  const props = new THREE.Group(); scene.add(props);
  { const r = rng(12), poles = []; for (let i = 0; i < road.NS; i += 26) { const p = road.at(i), s = road.side(i), x = p.x + s.x * (ROAD_W / 2 + 4), z = p.z + s.z * (ROAD_W / 2 + 4); poles.push([x, groundAt(x, z), z, (r() - 0.5) * 0.18, (r() - 0.5) * 0.18]); }
    const poleM = toon({ color: 0x4a3a2e }), wire = [];
    for (const [x, y, z, tx, tz] of poles) { const g = new THREE.Group(); g.position.set(x, y, z); g.rotation.set(tx, 0, tz);
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.16, 9, 6).translate(0, 4.5, 0), poleM); const bar = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.14, 0.14), poleM); bar.position.y = 8.3;
      g.add(pole, bar); g.traverse((o) => o.castShadow = true); props.add(g); g.updateMatrixWorld();
      wire.push(new THREE.Vector3(-1, 8.3, 0).applyMatrix4(g.matrixWorld), new THREE.Vector3(1, 8.3, 0).applyMatrix4(g.matrixWorld)); }
    const wp = []; for (let i = 0; i < poles.length - 1; i++) for (const s of [0, 1]) { const a = wire[i * 2 + s], b = wire[(i + 1) * 2 + s]; if (a.distanceTo(b) > 40) continue;
      for (let k = 0; k < 10; k++) { const f = (t) => a.clone().lerp(b, t).add(new THREE.Vector3(0, -Math.sin(t * Math.PI) * 1.4, 0)); wp.push(...f(k / 10).toArray(), ...f((k + 1) / 10).toArray()); } }
    const wg = new THREE.BufferGeometry(); wg.setAttribute("position", new THREE.Float32BufferAttribute(wp, 3)); props.add(new THREE.LineSegments(wg, new THREE.LineBasicMaterial({ color: 0x1c1612 }))); }
  function wreck(seed) { const r = rng(seed), g = new THREE.Group(), rust = mats.rust(seed), glass = mats.glass();
    const prof = [[-2.1, 0.35], [-2.15, 0.7], [-1.9, 0.85], [-1.2, 0.9], [-0.85, 1.35], [0.6, 1.38], [1.1, 0.92], [2.05, 0.8], [2.15, 0.5], [2.1, 0.35]];
    g.add(profileBody(prof, 1.7, rust, { bevel: 0.06 }));
    g.add(slopePanel(0.6, 1.38, 1.1, 0.92, 1.4, r() < 0.5 ? glass : rust)); g.add(slopePanel(-1.2, 0.9, -0.85, 1.35, 1.4, glass));
    for (const [x, z] of [[0.8, 1.35], [-0.8, 1.35], [0.8, -1.3], [-0.8, -1.3]]) if (r() < 0.6) { const t = new THREE.Mesh(new THREE.CylinderGeometry(0.33, 0.33, 0.25, 14).rotateZ(Math.PI / 2), mats.dark()); t.position.set(x, 0.3, z); g.add(t); }
    g.traverse((o) => { if (o.isMesh) o.castShadow = o.receiveShadow = true; }); return g; }
  const loot = [];
  const canM = new THREE.MeshStandardMaterial({ color: 0xc8402a, roughness: 0.5, metalness: 0.3, emissive: 0x501008, emissiveIntensity: 0.4 });
  function jerrycan() { const g = new THREE.Group(); const b = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.46, 0.16), canM); b.position.y = 0.23; g.add(b);
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.9, 1.05, 32).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xffb04a, transparent: true, opacity: 0.6, depthWrite: false }));
    ring.position.y = 0.05; g.add(ring); g.userData.ring = ring; g.traverse((o) => o.isMesh && (o.castShadow = true)); return g; }
  { const r = rng(44); for (let i = 40; i < road.NS - 20; i += Math.round(R.loot_every * (0.7 + r() * 0.6))) {
      const p = road.at(i), s = road.side(i), t = road.tan(i), sd = r() < 0.5 ? -1 : 1, off = ROAD_W / 2 + 1 + r() * 5;
      const w = wreck(100 + i), x = p.x + s.x * sd * off, z = p.z + s.z * sd * off; w.position.set(x, groundAt(x, z) + (r() < 0.3 ? 0.1 : -0.05), z);
      w.rotation.set((r() - 0.5) * 0.15, Math.atan2(t.x, t.z) + (r() - 0.5) * 1.2, r() < 0.15 ? Math.PI * 0.5 : (r() - 0.5) * 0.2); props.add(w);
      if (r() < 0.75) { const c = jerrycan(), cx = x - s.x * sd * 2.2, cz = z - s.z * sd * 2.2; c.position.set(cx, groundAt(cx, cz), cz); c.rotation.y = r() * 6; props.add(c);
        loot.push({ obj: c, x: cx, z: cz, taken: false, i }); } } }
  { const r = rng(8), blocks = [], drums = []; for (let i = 15; i < road.NS; i += 90) { const p = road.at(i), s = road.side(i), t = road.tan(i);
      for (let k = 0; k < 3; k++) { const sd = (k - 1) * 2.6 + (r() - 0.5); const x = p.x + s.x * sd, z = p.z + s.z * sd; if (Math.abs(sd) < 1.5 && k === 1) continue; blocks.push([x, groundAt(x, z), z, 1, Math.atan2(t.x, t.z) + (r() - 0.5) * 0.5]); }
      for (let k = 0; k < 2; k++) { const off = ROAD_W / 2 + 0.5 + r() * 2, sd = r() < 0.5 ? -1 : 1; const x = p.x + s.x * sd * off, z = p.z + s.z * sd * off; drums.push([x, groundAt(x, z), z, 1, r() * 6]); } }
    scatter(P, new THREE.BoxGeometry(0.6, 0.8, 2.4).translate(0, 0.4, 0), toon({ color: 0xa8a090 }), blocks);
    scatter(P, new THREE.CylinderGeometry(0.3, 0.3, 0.9, 12).translate(0, 0.45, 0), new THREE.MeshStandardMaterial({ color: 0x3a5a6a, roughness: 0.6, metalness: 0.4 }), drums); }

  // ---------------- camp: abandoned gas station + campfire ----------------
  const CAMP_I = Math.round(road.NS * 0.62), camp = new THREE.Group(); scene.add(camp);
  let fire;
  { const p = road.at(CAMP_I), s = road.side(CAMP_I), t = road.tan(CAMP_I), base = p.clone().addScaledVector(s, ROAD_W / 2 + 9);
    camp.position.set(base.x, groundAt(base.x, base.z), base.z); camp.rotation.y = Math.atan2(t.x, t.z);
    const concrete = toon({ color: 0xb0a898 }), rustM = mats.rust(7), red = toon({ color: 0xa8382a }), white = toon({ color: 0xe8e0d0 });
    const slab = new THREE.Mesh(new THREE.BoxGeometry(16, 0.2, 12), concrete); slab.position.y = 0.05; camp.add(slab);
    const roof = new THREE.Mesh(new THREE.BoxGeometry(12, 0.5, 7), white); roof.position.set(0, 4.6, 0); roof.rotation.z = 0.05; camp.add(roof);
    const stripe = new THREE.Mesh(new THREE.BoxGeometry(12.05, 0.22, 7.05), red); stripe.position.set(0, 4.45, 0); stripe.rotation.z = 0.05; camp.add(stripe);
    for (const [x, z] of [[-4, -2], [4, -2], [-4, 2]]) { const c = new THREE.Mesh(new THREE.BoxGeometry(0.4, 4.4, 0.4).translate(0, 2.2, 0), concrete); c.position.set(x, 0, z); camp.add(c); }
    for (const x of [-1.5, 1.5]) { const pump = new THREE.Mesh(new THREE.BoxGeometry(0.8, 1.6, 0.5).translate(0, 0.8, 0), red); pump.position.set(x, 0.15, 0); camp.add(pump); }
    const shop = new THREE.Mesh(new THREE.BoxGeometry(6, 3.2, 4).translate(0, 1.6, 0), rustM); shop.position.set(-1, 0, -6.5); camp.add(shop);
    const board = new THREE.Mesh(new THREE.BoxGeometry(3.4, 1.6, 0.2), new THREE.MeshStandardMaterial({ roughness: 0.8, map: canvasTex(256, 128, (g, w, h) => {
      g.fillStyle = "#d8cfb8"; g.fillRect(0, 0, w, h); g.fillStyle = "#a8382a"; g.fillRect(0, 0, w, 26); g.fillRect(w * 0.3, 52, w * 0.4, 46);
      g.globalAlpha = 0.5; for (let i = 0; i < 200; i++) { g.fillStyle = ["#8a5a32", "#5a4030"][i % 2]; g.fillRect(Math.random() * w, Math.random() * h, 3 + Math.random() * 10, 2 + Math.random() * 6); } }) }));
    board.position.set(7, 6.6, -3); board.rotation.z = -0.12; camp.add(board);
    const signPole = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.15, 7).translate(0, 3.5, 0), rustM); signPole.position.set(7, 0, -3); camp.add(signPole);
    fire = new THREE.Group(); fire.position.set(3, 0.15, 4.2); camp.add(fire);
    for (let k = 0; k < 9; k++) { const a = k / 9 * 6.28, st = new THREE.Mesh(new THREE.DodecahedronGeometry(0.22, 0), toon({ color: 0x6a6258 })); st.position.set(Math.cos(a) * 0.7, 0.1, Math.sin(a) * 0.7); fire.add(st); }
    const flameM = new THREE.MeshStandardMaterial({ color: 0xffa040, emissive: 0xff7a20, emissiveIntensity: 3.2, transparent: true, opacity: 0.9 });
    fire.userData.flames = [0, 1, 2, 3, 4].map((k) => { const f = new THREE.Mesh(new THREE.ConeGeometry(0.22 - k * 0.02, 0.9 + k * 0.1, 7).translate(0, 0.45, 0), flameM); f.position.set((k % 2 - 0.5) * 0.2, 0.15, ((k >> 1) % 2 - 0.5) * 0.2); fire.add(f); return f; });
    const fl = new THREE.PointLight(0xff8a3a, 30, 16, 1.6); fl.position.y = 1.2; fire.add(fl); fire.userData.light = fl;
    const tent = new THREE.Mesh(new THREE.ConeGeometry(1.6, 1.8, 4).translate(0, 0.9, 0), toon({ color: 0x5a6a48 })); tent.position.set(5.5, 0.15, 1.5); tent.rotation.y = 0.5; camp.add(tent);
    camp.traverse((o) => { if (o.isMesh) o.castShadow = o.receiveShadow = true; }); }
  camp.updateMatrixWorld();
  const campPos = new THREE.Vector3(); camp.getWorldPosition(campPos);

  // ---------------- vehicle: the project's Blender model, or a simple van when there is none ----------------
  let V = null;
  const models = await fetch("assets/models/index.json").then((r) => r.json()).catch(() => ({ models: {} }));
  if ((models.models || {}).vehicle || (window.__ASSETS && window.__ASSETS["vehicle.glb"])) {
    const g = await loadGLB(ctx.asset("vehicle"));
    const v = vehicleFromGLB(g, { frontNames: ["wheel_FL", "wheel_FR"], envIntensity: 0.6 });
    V = { car: v.car, body: v.body, wheels: v.wheels };
  } else V = simpleVan();
  scene.add(V.car);
  function simpleVan() {
    const car = new THREE.Group(), body = new THREE.Group(); car.add(body);
    const paint = mats.paint(0xcfc2a4, { roughness: 0.7 });
    body.add(profileBody([[-2.4, 0.45], [-2.45, 2.3], [1.2, 2.3], [2.2, 1.5], [2.45, 1.2], [2.5, 0.45]], 2.0, paint, { bevel: 0.08 }));
    body.add(slopePanel(1.2, 2.3, 2.2, 1.5, 1.8, mats.glass(), { lift: 0.05 }));
    const wheels = [];
    for (const [x, z, front] of [[0.95, 1.6, 1], [-0.95, 1.6, 1], [0.95, -1.6, 0], [-0.95, -1.6, 0]]) {
      const w = wheel({ r: 0.42, w: 0.26, side: Math.sign(x), hubcap: true, rim: 0xcfc8b8, caliper: null }); w.pivot.position.set(x, 0.42, z); car.add(w.pivot); wheels.push({ ...w, front }); }
    car.traverse((o) => { if (o.isMesh) o.castShadow = o.receiveShadow = true; });
    return { car, body, wheels };
  }

  // ---------------- play: driving, fuel, scavenging, the camp ----------------
  const drv = createDriver({ accel: 5.2, boost: 5.2, brake: 10, drag: 0.05, wheelbase: 4.4, steerMax: 0.5, hand: 1.25, pitchK: 0.004, rollK: 0.003 });
  const st = drv.st, trip = newTrip(R);
  function resetTo(i) { const p = road.at(i), t = road.tan(i); st.x = p.x; st.z = p.z; st.yaw = Math.atan2(t.x, t.z); st.v = 0; st.vlat = 0; st.yawRate = 0; }
  resetTo(Q.has("start") ? +Q.get("start") : Math.round(road.NS * 0.5));
  const cam = chaseCam(P, { back: 11, up: 4.2, ahead: 4, lookUp: 1.8, groundAt });
  cam.mode = camMode === "orbit" ? "orbit" : "chase";
  const keys = {};
  const self = { auto: false, trip, st };
  addEventListener("keydown", (e) => { keys[e.code] = true;
    if (e.code === "KeyR") resetTo(road.nearest(st.x, st.z).i);
    if (e.code === "KeyP") self.auto = !self.auto;
    if (e.code === "KeyV") cam.mode = cam.mode === "chase" ? "hood" : cam.mode === "hood" ? "orbit" : "chase"; });
  addEventListener("keyup", (e) => keys[e.code] = false);
  if (Q.get("fx") === "1") { const fxp = ctx.hud.panel("right:16px;top:14px;font-size:12px;line-height:1.7"); fxKeys(P, fxp); }

  // HUD (DOM; every word from the strings table)
  ctx.hud.panel("left:16px;top:14px;font-size:12px;max-width:520px;opacity:.85", tr("start.hint"));
  const hud = ctx.hud.panel("left:16px;bottom:16px;min-width:240px",
    `<div><b style="font-size:34px;font-style:italic" data-k="kmh">0</b> ${tr("hud.kmh")}</div>
     <div style="margin-top:6px">${tr("hud.fuel")}<div class="bar"><i data-k="fuel"></i></div></div>
     <div style="margin-top:6px"><span data-k="loot"></span> · <span data-k="dist"></span></div>`);
  const el = (k) => hud.querySelector(`[data-k="${k}"]`);

  const camOpts = { yaw: +(Q.get("yaw") || 2.3), dist: +(Q.get("dist") || 13), h: +(Q.get("h") || 3.2), lookH: 1.6, hoodH: 3.0 };
  const topCam = (dt) => {   // moba / diorama camera on the painted look: high, fixed-north, following the vehicle
    const d = camMode === "diorama" ? 140 : 46, pitch = camMode === "diorama" ? 0.75 : 0.98;
    P.camera.position.set(V.car.position.x, V.car.position.y + Math.sin(pitch) * d, V.car.position.z + Math.cos(pitch) * d);
    P.camera.lookAt(V.car.position);
  };
  self.step = (dt) => {
    let inp = { throttle: (keys.KeyW || keys.ArrowUp) ? 1 : 0, brake: (keys.KeyS || keys.ArrowDown) ? 1 : 0,
      steer: ((keys.KeyA || keys.ArrowLeft) ? 1 : 0) - ((keys.KeyD || keys.ArrowRight) ? 1 : 0), hand: keys.Space };
    let scavenge = keys.KeyE;
    if (self.auto) {
      inp = drv.autopilot(road, R.cruise);
      const near = loot.find((l) => !l.taken && Math.hypot(l.x - st.x, l.z - st.z) < R.loot_radius - 1);
      if (near) { inp.throttle = 0; inp.brake = st.v > 0.5 ? 1 : 0; scavenge = st.v < R.stop_speed; }
    }
    if (trip.fuel <= 0) inp.throttle = 0;
    drv.step(dt, inp, road.nearest(st.x, st.z).d < ROAD_W * 0.5 ? 1 : 0.6);
    for (const e of tick(trip, R, dt, st, inp.throttle, { scavenge, loot, camp: campPos })) {
      if (e === "loot") ctx.toast(tr("toast.fuel", Math.round(R.loot_fuel * 100) + "%"));
      if (e === "arrived") ctx.toast(tr("toast.arrived"), 3);
      if (e === "empty") ctx.toast(tr("toast.empty"), 3);
    }
    for (const l of loot) if (l.taken) l.obj.visible = false;
    drv.place(V.car, groundAt, { halfLen: 2.6, halfWid: 1.0, body: V.body, wheels: V.wheels });
    V.body.position.y = 0.05 + Math.sin(ctx.t * 17) * 0.006 * Math.min(1, st.v / 8);
    if (camMode === "moba" || camMode === "diorama") topCam(dt); else cam.update(dt, V.car.position, st.yaw, st.v, false, camOpts);
  };
  let first = true;
  self.draw = () => {
    const t = ctx.t;
    if (first) { first = false; if (camMode === "moba" || camMode === "diorama") topCam(0); else cam.update(0, V.car.position, st.yaw, st.v, true, camOpts); }
    P.tick(t);
    for (const l of loot) if (!l.taken) l.obj.userData.ring.material.opacity = 0.35 + 0.3 * Math.sin(t * 3 + l.i);
    fire.userData.flames.forEach((f, k) => { f.scale.set(1, 0.8 + 0.35 * Math.sin(t * 9 + k * 1.7) + 0.15 * Math.sin(t * 23 + k), 1); f.rotation.y = t * (0.5 + k * 0.2); });
    fire.userData.light.intensity = 26 + Math.sin(t * 13) * 5 + Math.sin(t * 7.3) * 4;
    P.followShadow(V.car.position);
    el("kmh").textContent = Math.round(Math.abs(st.v) * 3.6);
    el("fuel").style.width = (trip.fuel * 100) + "%";
    el("loot").textContent = tr("hud.loot", trip.loot);
    el("dist").textContent = tr("hud.dist", Math.round(Math.hypot(campPos.x - st.x, campPos.z - st.z)));
    P.render();
  };
  return self;
}
