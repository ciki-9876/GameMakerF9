// Three-lane arena (3D, web): two bases on the diagonal, minion waves, towers, a river, jungle camps, fog of war, a
// minimap and a click-to-move hero, seen through a MOBA camera (high, fixed north, pan and zoom).
// Look: the tsl kit (gf/tsl) by default — renderer (WebGPU, WebGL2 fallback), camera rigs, procedural PBR texture library
// and layer blending, grid fields (splat map and fog of war), reflective water, cluster trees, particles and the post
// chain all come from it. Layout and lane rules: game/logic.js (shared with the tests and the QA check).
import { THREE, TSL, rng, wave, sstep, createWorld, camRig, texLib, layerColor, fbmNode, gridField, waterSurface, ribbonGeo,
  forest, leafTex, scatter, spriteSystem, dotShape, particles, postChain, rimNode, fxKeys } from 'gf/tsl';
import { HALF, BASE, LANES, RIVER, CAMPS, TOWER_AT, rules } from "./logic.js";

let G = null;

export default {
  scene: "map",
  async init(ctx) { G = await build(ctx); },
  update(dt, ctx) { G.step(dt, ctx); },
  render(ctx) { G.draw(ctx); },
  bot(ctx) { G.auto = true; },
  state() { return G.state(); },
};

const CSS = `
  #top{position:fixed;left:50%;top:0;transform:translateX(-50%);display:flex;align-items:center;gap:18px;background:linear-gradient(#0b0f0dee,#0b0f0daa);padding:6px 22px 8px;border:1px solid #6a5a3a;border-top:0;border-radius:0 0 10px 10px;font-weight:700;letter-spacing:.06em}
  #top .a{color:#62e0cf} #top .b{color:#ee7a5a} #clock{font-size:18px;min-width:60px;text-align:center}
  #mini{position:fixed;left:14px;bottom:14px;width:200px;height:200px;border:2px solid #6a5a3a;border-radius:4px;background:#101810;box-shadow:0 0 0 3px #0b0f0d;pointer-events:auto}
  #heroP{position:fixed;left:50%;bottom:14px;transform:translateX(-50%);background:#0b0f0de6;border:1px solid #6a5a3a;border-radius:8px;padding:8px 14px;min-width:320px}
  #heroP .name{font-size:12px;letter-spacing:.2em;color:#d8c89a} #heroP .hb{height:12px;background:#222;border:1px solid #000;margin-top:5px;position:relative} #heroP .hb i{display:block;height:100%}
  #hp i{background:linear-gradient(#5be05b,#2a9a2a)} #mp i{background:linear-gradient(#5aa8ff,#2a5ac0)} #heroP .hb span{position:absolute;inset:0;font-size:10px;text-align:center;line-height:12px;text-shadow:0 1px 0 #000}
  #help{position:fixed;right:14px;bottom:14px;font-size:11px;line-height:1.7;background:#0b0f0dcc;border:1px solid #3a3426;padding:6px 10px;border-radius:6px;text-align:right;max-width:340px}`;

async function build(ctx) {
{ const st = document.createElement("style"); st.textContent = CSS; document.head.appendChild(st);
  ctx.hud.root.insertAdjacentHTML("beforeend", `<div id="top"><span class="a">${ctx.tr("hud.team_a")} <b id="ka">0</b></span><span id="clock">0:00</span><span class="b"><b id="kb">0</b> ${ctx.tr("hud.team_b")}</span></div>
    <canvas id="mini" width="200" height="200"></canvas>
    <div id="heroP"><div class="name" id="heroName"></div><div class="hb" id="hp"><i></i><span></span></div><div class="hb" id="mp"><i></i><span></span></div></div>
    <div id="help">${ctx.tr("start.hint")}</div>`); }
const { Fn, texture, positionWorld, vec2, vec3, float, mix, smoothstep, uniform, time, sin } = TSL;

const { Q, tr } = ctx, frozen = null, LR = rules(ctx.Data);
const A = new THREE.Vector3(BASE.A[0], 0, BASE.A[1]), B = new THREE.Vector3(BASE.B[0], 0, BASE.B[1]);
const W = await createWorld({ fov: 40, near: 1, far: 200, exposure: 1.05, background: { inner: 0x7a929a, outer: 0x46606a, center: [0.5, 0.2] },
  key: { color: 0xfff0d8, intensity: 2.6, pos: [-14, 30, 12], extent: 26, size: 2048 }, hemi: { sky: 0xc8d8e0, ground: 0x3a3020, intensity: 1.25 } });
const { scene, camera } = W;
scene.fog = new THREE.Fog(0x0e140e, 55, 95);
const world = new THREE.Group(); scene.add(world);

// ================= 布局：三条兵线 + 河 =================
const P = (x, z) => new THREE.Vector3(x, 0, z);
const LANE_V = Object.fromEntries(Object.entries(LANES).map(([k, v]) => [k, v.map(([x, z]) => P(x, z))]));
const RIVER_V = RIVER.map(([x, z]) => P(x, z));
function smoothLine(pts, n = 12){ const c = new THREE.CatmullRomCurve3(pts, false, 'catmullrom', 0.5); return c.getSpacedPoints(Math.round(c.getLength()*n/6)); }
const laneDense = Object.fromEntries(Object.entries(LANE_V).map(([k, v]) => [k, smoothLine(v)]));
const riverDense = smoothLine(RIVER_V, 10);
function distTo(pts, x, z){ let best = 1e9, t = 0, acc = 0, bestT = 0; for (let i = 0; i < pts.length-1; i++){ const a = pts[i], b = pts[i+1], dx = b.x-a.x, dz = b.z-a.z, L = Math.hypot(dx, dz);
  const u = Math.max(0, Math.min(1, ((x-a.x)*dx + (z-a.z)*dz)/(L*L))), px = a.x+dx*u, pz = a.z+dz*u, d = Math.hypot(x-px, z-pz); if (d < best){ best = d; bestT = acc + L*u; } acc += L; } return { d: best, t: bestT, len: acc }; }
const laneDist = (x, z) => Math.min(...Object.values(laneDense).map(l => distTo(l, x, z).d));
const riverDist = (x, z) => distTo(riverDense, x, z).d;
const side = (x, z) => (x - z) / Math.SQRT2;                       // >0 偏向暮影（右上），<0 偏向晨曦（左下）
const baseD = (x, z) => Math.min(Math.hypot(x-A.x, z-A.z), Math.hypot(x-B.x, z-B.z));
const CAMP_V = CAMPS.map(([x, z]) => P(x, z));
// 地形高度：基地高地 + 河床 + 野区小丘
function groundH(x, z){ let y = 0.12*wave(x*0.35, z*0.35);
  y += 1.1*(1 - sstep(baseD(x, z), 8.5, 11.5));
  const rd = riverDist(x, z); y -= 0.55*(1 - sstep(rd, 1.6, 3.2));
  const ld = laneDist(x, z); y += 0.7*sstep(ld, 3.5, 7)*sstep(rd, 3, 6)*sstep(wave(x*0.17+3, z*0.17-1), 0.15, 0.6);
  return y; }

// ================= 刷图（网格场当 splat map）：兵线 / 河岸 / 阵营 / 基地广场 =================
const splat = gridField({ N: 256, half: HALF });
splat.fill((x, z) => { const ld = laneDist(x, z), rd = riverDist(x, z), bd = baseD(x, z);
  return [1 - sstep(ld, 1.2, 2.2), 1 - sstep(rd, 2.0, 3.6), sstep(side(x, z), -6, 6), 1 - sstep(bd, 6.5, 8)]; });

// ================= 地面：多层 PBR 混合（工具包贴图库 + layerColor），再乘战争迷雾 =================
const TEX = texLib({ grassA: ['grass'], grassB: ['grass', ['#4a4228', '#6a5a30', '#5a4a2a', '#7a6438', '#3a3020']], moss: ['moss'], cobble: ['cobble'], plaza: ['cobble', ['#3a3a40', '#8a8898', '#7a7888', '#9a98a8', '#6a6878']], pebbles: ['pebbles'], mud: ['mud'], rock: ['rock'] });
const fog = gridField({ N: 96, half: HALF });           // r=当前可见 g=探索过
const fogOn = uniform(Q.get('fog') === '0' ? 0 : 1);
const fogMul = () => { const f = fog.sample(); return mix(float(1), mix(float(0.32), float(1), f.r.max(f.g.mul(0.55))), fogOn); };
{
  const g = new THREE.PlaneGeometry(2*HALF, 2*HALF, 220, 220); g.rotateX(-Math.PI/2);
  const p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setY(i, groundH(p.getX(i), p.getZ(i))); g.computeVertexNormals();
  const m = new THREE.MeshStandardNodeMaterial({ roughness: 0.95, metalness: 0 });
  const S = splat.sample(), wp = positionWorld.xz, nBig = fbmNode(wp, 0.12), nMid = fbmNode(wp, 0.7, 5.3, 3);
  const base = layerColor({ tex: TEX.grassA, uv: wp.mul(0.45) }, [
    { tex: TEX.grassB, uv: wp.mul(0.45), w: S.b },                                          // 暮影一侧：枯黄草
    { tex: TEX.moss, uv: wp.mul(0.35), w: smoothstep(0.58, 0.72, nBig).mul(0.8) },
    { tex: TEX.mud, uv: wp.mul(0.5), w: smoothstep(0.55, 0.7, nMid).mul(0.5).mul(S.r.oneMinus()) },
    { tex: TEX.pebbles, uv: wp.mul(0.6), w: S.g },                                           // 河岸卵石
    { tex: TEX.cobble, uv: wp.mul(0.42), w: smoothstep(0.25, 0.75, S.r.mul(nMid.mul(0.6).add(0.7))) },   // 兵线石板路（边缘被草啃掉）
    { tex: TEX.plaza, uv: wp.mul(0.3), w: S.a },
    { tex: TEX.rock, uv: wp.mul(0.25), w: smoothstep(0.45, 0.75, positionWorld.y).mul(S.a.oneMinus()) },   // 野区小丘露岩
  ]);
  m.colorNode = Fn(() => { const c = base.toVar(); c.assign(mix(c, c.mul(vec3(1.05, 0.9, 0.85)), S.b.mul(0.5))); return c.mul(fogMul()); })();
  const top = new THREE.Mesh(g, m); top.receiveShadow = true; world.add(top);
  // 地图外圈：深色地面 + 密林，让地图边缘自然收住
  const outer = new THREE.Mesh(new THREE.RingGeometry(HALF*1.38, 140, 64, 1).rotateX(-Math.PI/2), new THREE.MeshStandardNodeMaterial({ color: 0x18220f, roughness: 1 }));
  outer.position.y = -0.15; world.add(outer);
  const rim = new THREE.Mesh(new THREE.PlaneGeometry(2*HALF*1.4, 2*HALF*1.4).rotateX(-Math.PI/2), new THREE.MeshStandardNodeMaterial({ color: 0x1c2612, roughness: 1 })); rim.position.y = -1.2; world.add(rim);   // 注意：必须低于河床，否则会盖住地图里所有低洼处
}
// 河：工具包的反射水面 + 河带几何
const water = waterSurface(world, ribbonGeo(riverDense, 4.6, { uvPerUnit: 0.12, widthFn: u => 0.8 + 0.35*Math.sin(u*31) + 0.15*Math.sin(u*73) }), { y: -0.3, deep: [0.02, 0.06, 0.08], shallow: [0.06, 0.18, 0.19], resolution: 0.4, flow: 0.4, foamAmt: 0.25 });

// ================= 野区树林（团簇树，两侧不同色调）=================
const treeList = { A: [], B: [] }; {
  const r = rng(29);
  for (let k = 0; k < 4200 && treeList.A.length + treeList.B.length < 620; k++){
    const x = (r()*2-1)*(HALF+6), z = (r()*2-1)*(HALF+6);
    const inMap = Math.abs(x) < HALF-1 && Math.abs(z) < HALF-1;
    if (inMap){ if (laneDist(x, z) < 3.4 || riverDist(x, z) < 3.6 || baseD(x, z) < 11 || CAMP_V.some(c => Math.hypot(c.x-x, c.z-z) < 3.2)) continue;
      if (r() < 0.25) continue; }
    const y = inMap ? groundH(x, z) : 0, s = 0.42 + r()*0.28, sd = side(x, z) + (r()-0.5)*6;
    (sd < 0 ? treeList.A : treeList.B).push({ x, y, z, s, a: r()*6.28, color: sd < 0 ? new THREE.Color().setHSL(0.28 + r()*0.06, 0.45, 0.42 + r()*0.12) : new THREE.Color().setHSL(0.04 + r()*0.05, 0.5, 0.38 + r()*0.1) });
  }
}
const forestA = forest(world, treeList.A, { seed: 7, map: leafTex(7, { light: 200 }), geoOpts: { blobs: 4, cards: 30 }, colorNode: null, trunkColor: 0x3a2a1e });
const forestB = forest(world, treeList.B, { seed: 9, map: leafTex(9, { light: 200 }), shape: 'cone', geoOpts: { blobs: 5, cards: 26, height: 2.2, blobR: [1.3, 0.3] }, trunkColor: 0x2a1e18 });
// 野怪营地：石圈 + 小灯笼 → 用 scatter 撒石头
{ const r = rng(3), stones = []; for (const c of CAMP_V) for (let k = 0; k < 7; k++){ const a = k/7*6.28 + r()*0.3, d = 2.2 + r()*0.4; const x = c.x + Math.cos(a)*d, z = c.z + Math.sin(a)*d; stones.push([x, groundH(x, z), z, 0.3 + r()*0.25, r()*6, 0.7]); }
  for (let k = 0; k < 120; k++){ const x = (r()*2-1)*HALF, z = (r()*2-1)*HALF; if (laneDist(x, z) < 2.5 || riverDist(x, z) > 3.5) continue; stones.push([x, groundH(x, z), z, 0.2 + r()*0.4, r()*6, 0.6]); }
  scatter(world, new THREE.DodecahedronGeometry(1, 0), new THREE.MeshStandardNodeMaterial({ map: TEX.rock.diff, roughness: 0.9 }), stones); }

// ================= 防御塔与基地水晶（自建模型）=================
const TEAM = { A: { col: 0x4fe0cf, hex: '#62e0cf', dark: 0x1e4a48 }, B: { col: 0xff6a3a, hex: '#ee7a5a', dark: 0x4a2418 } };
const stoneM = new THREE.MeshStandardNodeMaterial({ map: TEX.plaza.diff, roughness: 0.8 }), woodM = new THREE.MeshStandardNodeMaterial({ color: 0x4a3426, roughness: 0.9 });
function crystalMat(team){ const m = new THREE.MeshStandardNodeMaterial({ roughness: 0.15, metalness: 0.1 }); const c = new THREE.Color(TEAM[team].col);
  m.colorNode = vec3(c.r, c.g, c.b).mul(0.5); m.emissiveNode = vec3(c.r, c.g, c.b).mul(rimNode(1.6).mul(2.2).add(0.6)).mul(sin(time.mul(2)).mul(0.15).add(1)); return m; }
const CRY = { A: crystalMat('A'), B: crystalMat('B') };
function buildTower(team){
  const g = new THREE.Group();
  const base = new THREE.Mesh(new THREE.CylinderGeometry(1.05, 1.25, 0.6, 8), stoneM); base.position.y = 0.3; g.add(base);
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.85, 2.6, 8), stoneM); shaft.position.y = 1.9; g.add(shaft);
  for (let k = 0; k < 4; k++){ const a = k/4*6.28 + 0.4, b = new THREE.Mesh(new THREE.BoxGeometry(0.28, 2.9, 0.28), stoneM); b.position.set(Math.cos(a)*0.85, 1.75, Math.sin(a)*0.85); b.rotation.set(Math.sin(a)*0.08, 0, -Math.cos(a)*0.08); g.add(b); }
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.78, 0.12, 6, 16).rotateX(Math.PI/2), new THREE.MeshStandardNodeMaterial({ color: TEAM[team].dark, roughness: 0.5, metalness: 0.5 })); ring.position.y = 3.25; g.add(ring);
  const cup = new THREE.Mesh(new THREE.CylinderGeometry(0.9, 0.55, 0.5, 8, 1, true), stoneM); cup.position.y = 3.5; g.add(cup);
  const gem = new THREE.Mesh(new THREE.OctahedronGeometry(0.55, 0), CRY[team]); gem.position.y = 4.4; gem.scale.y = 1.5; g.add(gem);
  for (let k = 0; k < 3; k++){ const s = new THREE.Mesh(new THREE.OctahedronGeometry(0.16, 0), CRY[team]); s.userData.k = k; g.add(s); g.userData['s'+k] = s; }
  const banner = new THREE.Mesh(new THREE.PlaneGeometry(0.5, 1.2), new THREE.MeshStandardNodeMaterial({ color: TEAM[team].dark, side: THREE.DoubleSide })); banner.position.set(0, 2.4, 0.9); g.add(banner);
  g.traverse(o => { if (o.isMesh){ o.castShadow = true; o.receiveShadow = true; } }); g.userData.gem = gem; return g;
}
function buildAncient(team){
  const g = new THREE.Group();
  for (let k = 0; k < 3; k++){ const s = new THREE.Mesh(new THREE.CylinderGeometry(3.2 - k*0.8, 3.5 - k*0.8, 0.45, 10), stoneM); s.position.y = 0.22 + k*0.45; g.add(s); }
  for (let k = 0; k < 6; k++){ const a = k/6*6.28, pil = new THREE.Mesh(new THREE.BoxGeometry(0.4, 2.6, 0.4), stoneM); pil.position.set(Math.cos(a)*2.7, 1.5, Math.sin(a)*2.7); pil.rotation.y = -a; g.add(pil);
    const cap = new THREE.Mesh(new THREE.OctahedronGeometry(0.22, 0), CRY[team]); cap.position.set(Math.cos(a)*2.7, 3.0, Math.sin(a)*2.7); g.add(cap); }
  const core = new THREE.Mesh(new THREE.OctahedronGeometry(1.1, 0), CRY[team]); core.scale.y = 1.8; core.position.y = 3.9; g.add(core); g.userData.core = core;
  const halo = new THREE.Mesh(new THREE.TorusGeometry(1.9, 0.06, 6, 40).rotateX(Math.PI/2), CRY[team]); halo.position.y = 3.6; g.add(halo); g.userData.halo = halo;
  const l = new THREE.PointLight(TEAM[team].col, 40, 16, 1.6); l.position.y = 4; g.add(l);
  g.traverse(o => { if (o.isMesh){ o.castShadow = true; o.receiveShadow = true; } }); return g;
}
const towers = [];
function placeTower(team, x, z, hp = LR.tower_hp){ const t = buildTower(team); t.position.set(x, groundH(x, z), z); world.add(t); towers.push({ team, obj: t, x, z, hp, max: hp, cd: 0, alive: true, r: LR.tower_range }); }
for (const [k, lane] of Object.entries(laneDense)){ const L = distTo(lane, 0, 0).len, at = s => { let acc = 0; for (let i = 0; i < lane.length-1; i++){ const d = lane[i].distanceTo(lane[i+1]); if (acc + d >= s) return lane[i].clone().lerp(lane[i+1], (s-acc)/d); acc += d; } return lane.at(-1); };
  for (const f of TOWER_AT){ const pa = at(L*f), pb = at(L*(1-f)); const off = k === 'mid' ? 1.9 : 2.0;
    const sa = lane[Math.min(lane.length-1, Math.round(f*lane.length)+1)].clone().sub(pa).normalize(), sb = lane[Math.max(0, Math.round((1-f)*lane.length)-1)].clone().sub(pb).normalize();
    placeTower('A', pa.x + sa.z*off, pa.z - sa.x*off); placeTower('B', pb.x - sb.z*off, pb.z + sb.x*off); } }
for (const [t, c, s] of [['A', A, 1], ['B', B, -1]]){ placeTower(t, c.x + s*6.5, c.z - s*2.2, 1600); placeTower(t, c.x + s*2.2, c.z - s*6.5, 1600); }
const ancients = { A: buildAncient('A'), B: buildAncient('B') }; ancients.A.position.set(A.x, groundH(A.x, A.z) - 0.1, A.z); ancients.B.position.set(B.x, groundH(B.x, B.z) - 0.1, B.z); world.add(ancients.A, ancients.B);
// 基地里的火盆（点光源有数量预算：每个基地 2 个）
for (const [c, s, col] of [[A, 1, 0x6af0e0], [B, -1, 0xff8a4a]]) for (const o of [[6, 2], [2, 6]]){ const x = c.x + s*o[0], z = c.z - s*o[1]; const l = new THREE.PointLight(col, 18, 9, 1.6); l.position.set(x, groundH(x, z) + 1.4, z); world.add(l);
  const bowl = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.25, 0.4, 8), stoneM); bowl.position.set(x, groundH(x, z) + 0.8, z); world.add(bowl);
  const stand = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.12, 0.8, 6), woodM); stand.position.set(x, groundH(x, z) + 0.4, z); world.add(stand);
  const flame = new THREE.Mesh(new THREE.ConeGeometry(0.3, 0.7, 7), new THREE.MeshStandardNodeMaterial({ color: col, emissive: col, emissiveIntensity: 3 })); flame.position.set(x, groundH(x, z) + 1.3, z); world.add(flame); }

// ================= 单位：小兵与英雄（自建模型）=================
const unitM = { A: { body: new THREE.MeshStandardNodeMaterial({ color: 0x2f6a64, roughness: 0.6 }), trim: new THREE.MeshStandardNodeMaterial({ color: 0xd8c89a, roughness: 0.4, metalness: 0.6 }) },
                B: { body: new THREE.MeshStandardNodeMaterial({ color: 0x7a3022, roughness: 0.6 }), trim: new THREE.MeshStandardNodeMaterial({ color: 0x3a3238, roughness: 0.4, metalness: 0.6 }) } };
const skinM = new THREE.MeshStandardNodeMaterial({ color: 0xc8a888, roughness: 0.7 });
function buildMinion(team, ranged){
  const g = new THREE.Group(), M = unitM[team], s = ranged ? 0.9 : 1;
  const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.17*s, 0.22*s, 4, 8), M.body); body.position.y = 0.34*s; g.add(body);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.13*s, 10, 8), team === 'A' ? skinM : new THREE.MeshStandardNodeMaterial({ color: 0x5a4a52, roughness: 0.7 })); head.position.y = 0.66*s; g.add(head);
  const helm = new THREE.Mesh(team === 'A' ? new THREE.SphereGeometry(0.14*s, 10, 6, 0, 6.28, 0, 1.5) : new THREE.ConeGeometry(0.15*s, 0.22*s, 6), M.trim); helm.position.y = team === 'A' ? 0.68*s : 0.8*s; g.add(helm);
  if (ranged){ const staff = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.8, 5), woodM); staff.position.set(0.2, 0.45, 0.05); g.add(staff);
    const orb = new THREE.Mesh(new THREE.SphereGeometry(0.06, 8, 6), CRY[team]); orb.position.set(0.2, 0.88, 0.05); g.add(orb); }
  else { const shield = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.15, 0.04, 10).rotateX(Math.PI/2), M.trim); shield.position.set(-0.2, 0.36, 0.08); shield.rotation.y = -0.5; g.add(shield);
    const sword = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.03, 0.42), M.trim); sword.position.set(0.2, 0.36, 0.18); g.add(sword); g.userData.weapon = sword; }
  for (const x of [-0.08, 0.08]){ const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.04, 0.2, 5), M.trim); leg.position.set(x, 0.1, 0); g.add(leg); }
  g.traverse(o => { if (o.isMesh) o.castShadow = true; }); g.scale.setScalar(1.45); return g;
}
function buildHero(){
  const g = new THREE.Group(), inner = new THREE.Group(); g.add(inner);
  const cloakM = new THREE.MeshStandardNodeMaterial({ color: 0x2a5a3a, roughness: 0.85 }), leather = new THREE.MeshStandardNodeMaterial({ color: 0x6a4a2e, roughness: 0.7 }), gold = new THREE.MeshStandardNodeMaterial({ color: 0xd8b25a, roughness: 0.3, metalness: 0.9 });
  const cloak = new THREE.Mesh(new THREE.ConeGeometry(0.42, 1.0, 10, 1, true), cloakM); cloak.position.y = 0.55; cloak.material.side = THREE.DoubleSide; inner.add(cloak);
  const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.18, 0.3, 4, 10), leather); torso.position.y = 0.85; inner.add(torso);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.15, 12, 10), skinM); head.position.y = 1.22; inner.add(head);
  const hood = new THREE.Mesh(new THREE.SphereGeometry(0.19, 12, 8, 0, 6.28, 0, 1.9), cloakM); hood.position.set(0, 1.25, -0.03); hood.rotation.x = -0.3; inner.add(hood);
  for (const s of [-1, 1]){ const pad = new THREE.Mesh(new THREE.SphereGeometry(0.13, 10, 6, 0, 6.28, 0, 1.3), gold); pad.position.set(s*0.23, 1.02, 0); pad.rotation.z = -s*0.5; inner.add(pad); }
  const staff = new THREE.Group(); staff.position.set(0.32, 0.75, 0.1); inner.add(staff);
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.03, 1.5, 6), woodM); staff.add(shaft);
  for (let k = 0; k < 3; k++){ const leaf = new THREE.Mesh(new THREE.ConeGeometry(0.05, 0.22, 4), cloakM); leaf.position.set(Math.cos(k*2.1)*0.06, 0.72, Math.sin(k*2.1)*0.06); leaf.rotation.set(Math.sin(k*2.1)*0.6, 0, -Math.cos(k*2.1)*0.6); staff.add(leaf); }
  const orb = new THREE.Mesh(new THREE.SphereGeometry(0.09, 12, 10), CRY.A); orb.position.y = 0.78; staff.add(orb);
  const light = new THREE.PointLight(0x6af0e0, 6, 5, 1.6); light.position.y = 1.5; g.add(light);
  const sel = new THREE.Mesh(new THREE.RingGeometry(0.55, 0.65, 32).rotateX(-Math.PI/2), new THREE.MeshBasicNodeMaterial({ color: 0x7af0e0, transparent: true, opacity: 0.7, depthWrite: false })); sel.position.y = 0.04; g.add(sel);
  g.traverse(o => { if (o.isMesh && o !== sel) o.castShadow = true; }); g.userData = { inner, staff, orb }; g.scale.setScalar(1.6); return g;
}
// 血条：面向镜头的两层薄片（MOBA 镜头朝向固定，所以只需按俯角翻转一次）
const hpBg = new THREE.MeshBasicNodeMaterial({ color: 0x101010, depthTest: false, transparent: true }), hpFg = { A: new THREE.MeshBasicNodeMaterial({ color: 0x5be05b, depthTest: false, transparent: true }), B: new THREE.MeshBasicNodeMaterial({ color: 0xe0503a, depthTest: false, transparent: true }) };
function hpBar(team, w = 0.9){ const g = new THREE.Group(), bg = new THREE.Mesh(new THREE.PlaneGeometry(w+0.06, 0.14), hpBg), fg = new THREE.Mesh(new THREE.PlaneGeometry(w, 0.09), hpFg[team]);
  fg.position.z = 0.001; fg.geometry.translate(w/2, 0, 0); fg.position.x = -w/2; bg.renderOrder = 10; fg.renderOrder = 11; g.add(bg, fg); g.userData.fg = fg; scene.add(g); return g; }
for (const t of towers){ t.bar = hpBar(t.team, 1.6); }

// ================= 粒子：投射物、命中火花 =================
const shotSys = { A: spriteSystem(scene, 300, w => vec3(0.4, 1.0, 0.9).mul(3).mul(dotShape()), THREE.AdditiveBlending, () => vec2(0.32)),
                  B: spriteSystem(scene, 300, w => vec3(1.0, 0.45, 0.2).mul(3).mul(dotShape()), THREE.AdditiveBlending, () => vec2(0.32)) };
const sparkSys = spriteSystem(scene, 400, w => vec3(1.0, 0.85, 0.5).mul(2.4).mul(dotShape()), THREE.AdditiveBlending, w => vec2(float(w).mul(0.25)));
const sparks = particles(sparkSys, -6);
const shots = [];

// ================= 对推逻辑 =================
const units = [];
const rnd = rng(5);
function laneAt(lane, t){ let acc = 0; for (let i = 0; i < lane.length-1; i++){ const d = lane[i].distanceTo(lane[i+1]); if (acc + d >= t) return lane[i].clone().lerp(lane[i+1], (t-acc)/d); acc += d; } return lane.at(-1).clone(); }
function spawnWave(){ for (const [k, lane] of Object.entries(laneDense)){ const L = distTo(lane, 0, 0).len;
  for (const team of ['A', 'B']) for (let i = 0; i < LR.wave_size; i++){ const ranged = i === LR.wave_size - 1, obj = buildMinion(team, ranged); scene.add(obj);
    const t0 = 1.5 + i*0.9; const u = { team, lane, L, t: team === 'A' ? t0 : L - t0, dir: team === 'A' ? 1 : -1, obj, hp: ranged ? LR.ranged_hp : LR.minion_hp, max: ranged ? LR.ranged_hp : LR.minion_hp, dmg: ranged ? LR.ranged_dmg : LR.minion_dmg, range: ranged ? 3.2 : 1.0, cd: rnd(), alive: true, ranged, bar: hpBar(team, 0.7), x: 0, z: 0, off: (rnd()-0.5)*1.2, swing: 0 };
    const p = laneAt(lane, u.t); u.x = p.x + u.off*0.5; u.z = p.z; units.push(u); } } }
const hero = { team: 'A', obj: buildHero(), x: A.x + 5, z: A.z - 5, hp: 900, max: 900, mp: 400, mpMax: 400, dmg: LR.hero_dmg, range: 3.6, cd: 0, alive: true, target: null, goal: null, lv: 4, gold: 600, qcd: 0, bar: null };
hero.obj.position.set(hero.x, groundH(hero.x, hero.z), hero.z); scene.add(hero.obj); hero.bar = hpBar('A', 1.1);
const score = { A: 0, B: 0 };
function enemiesOf(team){ return [...units.filter(u => u.alive && u.team !== team), ...towers.filter(t => t.alive && t.team !== team), ...(hero.alive && team !== 'A' ? [hero] : [])]; }
function nearest(list, x, z, r){ let best = null, bd = r; for (const e of list){ const d = Math.hypot(e.x - x, e.z - z); if (d < bd){ bd = d; best = e; } } return best; }
function fire(from, to, team, dmg, y0 = 1.0, speed = 14){ shots.push({ x: from.x, y: groundH(from.x, from.z) + y0, z: from.z, to, team, dmg, speed }); }
function hit(e, dmg, by){ e.hp -= dmg; for (let k = 0; k < 4; k++) sparks.add({ x: e.x, y: groundH(e.x, e.z) + 0.6, z: e.z, vx: (rnd()-0.5)*3, vy: 2 + rnd()*2, vz: (rnd()-0.5)*3, life: 0.4 });
  if (e.hp <= 0 && e.alive){ e.alive = false; if (e.obj && !e.sinking){ e.sinking = 0; } if (by === hero){ hero.gold += e.max > 1000 ? 200 : 38; }
    if (e === hero){ score.B++; } else if (!towers.includes(e)) { score[e.team === 'A' ? 'B' : 'A'] += 0; } } }
let waveT = 0, simT = 0, fogT = 0, botGoalT = 0;
function step(dt, auto){
  simT += dt; waveT -= dt; if (waveT <= 0){ spawnWave(); waveT = LR.wave_every; }
  // 小兵：沿兵线走；遇敌停下打
  for (const u of units){ if (!u.alive) continue; u.cd -= dt; u.swing = Math.max(0, u.swing - dt*4);
    const foe = nearest(enemiesOf(u.team), u.x, u.z, 4.2);
    if (foe){ const d = Math.hypot(foe.x - u.x, foe.z - u.z), reach = u.range + (foe.max > 1000 ? 1.0 : 0.2);
      if (d > reach){ u.x += (foe.x - u.x)/d*LR.minion_speed*dt; u.z += (foe.z - u.z)/d*LR.minion_speed*dt; } else if (u.cd <= 0){ u.cd = LR.attack_every; u.swing = 1; if (u.ranged) fire(u, foe, u.team, u.dmg, 0.8, 10); else hit(foe, u.dmg, u); }
      u.face = Math.atan2(foe.x - u.x, foe.z - u.z); }
    else { u.t = Math.max(0, Math.min(u.L, u.t + u.dir*LR.minion_speed*dt)); const p = laneAt(u.lane, u.t), q = laneAt(u.lane, u.t + u.dir*0.6); const sx = -(q.z - p.z), sz = q.x - p.x, sl = Math.hypot(sx, sz) || 1;
      const tx = p.x + sx/sl*u.off, tz = p.z + sz/sl*u.off; const d = Math.hypot(tx - u.x, tz - u.z); if (d > 0.05){ u.x += (tx - u.x)/d*Math.min(d, 2.4*dt); u.z += (tz - u.z)/d*Math.min(d, 2.4*dt); } u.face = Math.atan2(q.x - p.x, q.z - p.z); } }
  // 小兵之间互相推开一点（不然叠成一坨）
  const alive = units.filter(u => u.alive); for (let i = 0; i < alive.length; i++) for (let j = i+1; j < alive.length; j++){ const a = alive[i], b = alive[j], dx = b.x - a.x, dz = b.z - a.z, d = Math.hypot(dx, dz); if (d < 0.55 && d > 1e-4){ const k = (0.55 - d)*0.5/d; a.x -= dx*k; a.z -= dz*k; b.x += dx*k; b.z += dz*k; } }
  // 塔：打范围内最近的敌人（小兵优先）
  for (const t of towers){ if (!t.alive) continue; t.cd -= dt; if (t.cd > 0) continue; const foes = enemiesOf(t.team); const tgt = nearest(foes.filter(f => f !== hero && !towers.includes(f)), t.x, t.z, t.r) || nearest(foes.filter(f => !towers.includes(f)), t.x, t.z, t.r);
    if (tgt){ t.cd = LR.tower_every; shots.push({ x: t.x, y: groundH(t.x, t.z) + 4.4, z: t.z, to: tgt, team: t.team, dmg: LR.tower_dmg, speed: 16 }); } }
  // 英雄：点地移动；没有目标点时攻击范围内的敌人
  if (auto){ botGoalT -= dt; if (botGoalT <= 0){ botGoalT = 1; const wave = units.filter(u => u.alive && u.team === 'A' && u.lane === laneDense.mid).sort((a, b) => b.t - a.t)[0]; hero.goal = wave ? new THREE.Vector3(wave.x - 1.6, 0, wave.z + 1.6) : new THREE.Vector3(-8, 0, 8); } }
  if (hero.alive){ hero.cd -= dt; hero.qcd -= dt; hero.mp = Math.min(hero.mpMax, hero.mp + dt*4);
    const foe = nearest(enemiesOf('A'), hero.x, hero.z, hero.range);
    if (hero.goal){ const d = Math.hypot(hero.goal.x - hero.x, hero.goal.z - hero.z); if (d > 0.2){ hero.x += (hero.goal.x - hero.x)/d*Math.min(d, 4.2*dt); hero.z += (hero.goal.z - hero.z)/d*Math.min(d, 4.2*dt); hero.face = Math.atan2(hero.goal.x - hero.x, hero.goal.z - hero.z); hero.moving = true; } else { hero.goal = null; hero.moving = false; } }
    if (foe && (!hero.goal || auto) && hero.cd <= 0){ hero.cd = LR.hero_every; fire(hero, foe, 'A', hero.dmg, 1.6, 18); hero.face = Math.atan2(foe.x - hero.x, foe.z - hero.z); hero.cast = 1; }
    if ((keysDown.KeyQ || (auto && foe && hero.mp > 120)) && hero.qcd <= 0 && hero.mp >= 100){ hero.qcd = 6; hero.mp -= 100; keysDown.KeyQ = false;
      for (const e of enemiesOf('A')) if (!towers.includes(e) && Math.hypot(e.x - hero.x, e.z - hero.z) < 4){ hit(e, 160, hero); }
      for (let k = 0; k < 40; k++){ const a = k/40*6.28; sparks.add({ x: hero.x + Math.cos(a)*0.6, y: groundH(hero.x, hero.z) + 0.3, z: hero.z + Math.sin(a)*0.6, vx: Math.cos(a)*7, vy: 1.5, vz: Math.sin(a)*7, life: 0.5 }); } }
    hero.cast = Math.max(0, (hero.cast||0) - dt*3); }
  // 投射物
  for (let i = shots.length-1; i >= 0; i--){ const s = shots[i], to = s.to; const ty = groundH(to.x, to.z) + 0.6, dx = to.x - s.x, dy = ty - s.y, dz = to.z - s.z, d = Math.hypot(dx, dy, dz);
    if (!to.alive){ shots.splice(i, 1); continue; } if (d < 0.3){ hit(to, s.dmg, s.team === 'A' && s.dmg === hero.dmg ? hero : null); shots.splice(i, 1); continue; }
    const k = Math.min(1, s.speed*dt/d); s.x += dx*k; s.y += dy*k; s.z += dz*k; }
  // 战争迷雾（晨曦视角）：每 0.15 秒重算可见区，探索过的区域保留一半亮度
  fogT -= dt; if (fogT <= 0){ fogT = 0.15; const vis = fog.ch[0], exp = fog.ch[1]; vis.fill(0);
    const eyes = [...units.filter(u => u.alive && u.team === 'A').map(u => [u.x, u.z, 4.5]), ...towers.filter(t => t.alive && t.team === 'A').map(t => [t.x, t.z, 7]), [A.x, A.z, 12], ...(hero.alive ? [[hero.x, hero.z, 6.5]] : [])];
    for (const [x, z, r] of eyes) fog.stamp(x, z, r, (k, d) => { const v = 1 - sstep(d, 0.75, 1); vis[k] = Math.max(vis[k], v); exp[k] = Math.max(exp[k], v); });
    fog.write(); }
}
// ================= 输入 =================
const keysDown = {}; addEventListener('keydown', e => keysDown[e.code] = true); addEventListener('keyup', e => keysDown[e.code] = false);
const ray = new THREE.Raycaster(), ground = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), mouse = new THREE.Vector2();
const clickFx = new THREE.Mesh(new THREE.RingGeometry(0.2, 0.32, 24).rotateX(-Math.PI/2), new THREE.MeshBasicNodeMaterial({ color: 0x7af0e0, transparent: true, depthWrite: false })); clickFx.visible = false; scene.add(clickFx);
function onClick(e){ if (e.target.id === 'mini') return; mouse.set(e.clientX/innerWidth*2-1, -(e.clientY/innerHeight)*2+1); ray.setFromCamera(mouse, camera); const p = new THREE.Vector3(); if (ray.ray.intersectPlane(ground, p)){ hero.goal = p; clickFx.position.set(p.x, groundH(p.x, p.z) + 0.05, p.z); clickFx.visible = true; clickFx.userData.t = 0.5; } }
addEventListener('contextmenu', e => { e.preventDefault(); onClick(e); }); addEventListener('mousedown', e => { if (e.button === 0) onClick(e); });
// ================= 镜头：刀塔式（高俯角、朝北固定、跟随英雄 / 边缘平移 / 有限缩放）=================
const cam = camRig(W, 'moba', { dist: +(Q.get('dist') || 26), pitch: +(Q.get('pitch') || 0.98), bounds: 28, noEdge: frozen !== null });
if (Q.has('cx')){ cam.noEdge = true; }
// ================= 后期：泛光 + 轻暖调 + 暗角 + 颗粒（光束关掉：俯视地图不需要）=================
const post = postChain(W, { rays: 0, bloom: 0.35, bloomThreshold: 0.85, vignette: 0.3, grain: 0.012 });
const fx = { bloom: true, refl: Q.get('refl') !== '0', fog: Q.get('fog') !== '0', sph: Q.get('sph') !== '0' };
if (Q.get('fx') === '1') fxKeys(ctx.hud.panel('right:14px;top:12px;font-size:11px;line-height:1.6;text-align:right'), [
  { label: tr('fx.bloom'), get: () => fx.bloom, set: v => { fx.bloom = v; post.bloom.value = v ? 0.35 : 0; } },
  { label: tr('fx.reflection'), get: () => fx.refl, set: v => { fx.refl = v; water.on.value = v ? 1 : 0; } },
  { label: tr('fx.fog'), get: () => fx.fog, set: v => { fx.fog = v; fogOn.value = v ? 1 : 0; } },
  { label: tr('fx.trees'), get: () => fx.sph, set: v => { fx.sph = v; forestA.setSph(v); forestB.setSph(v); } },
], `${W.backend} · TSL<br>`);
if (!fx.sph){ forestA.setSph(false); forestB.setSph(false); }
if (Q.get('refl') === '0'){ fx.refl = false; water.on.value = 0; }
// ================= 小地图 =================
const mini = document.getElementById('mini').getContext('2d'), mm = v => (v + HALF)/(2*HALF)*200;
const miniBg = document.createElement('canvas'); miniBg.width = miniBg.height = 200; { const g = miniBg.getContext('2d'), img = g.createImageData(200, 200);
  for (let j = 0; j < 200; j++) for (let i = 0; i < 200; i++){ const x = i/200*2*HALF - HALF, z = j/200*2*HALF - HALF, k = (j*200 + i)*4; const s = splat.ch, ci = splat.toCell(x), cj = splat.toCell(z), kk = cj*splat.N + ci;
    let c = [36, 58, 30]; if (s[2][kk] > 0.5) c = [62, 52, 30]; if (s[1][kk] > 0.6) c = [40, 90, 100]; if (s[0][kk] > 0.5) c = [140, 128, 104]; if (s[3][kk] > 0.5) c = [110, 108, 120];
    img.data[k] = c[0]; img.data[k+1] = c[1]; img.data[k+2] = c[2]; img.data[k+3] = 255; } g.putImageData(img, 0, 0); }
document.getElementById('mini').addEventListener('mousedown', e => { const r = e.target.getBoundingClientRect(); cam.target.set((e.clientX - r.left)/200*2*HALF - HALF, 0, (e.clientY - r.top)/200*2*HALF - HALF); cam.free = true; });
function drawMini(){ mini.drawImage(miniBg, 0, 0); const v = fog.ch;
  mini.fillStyle = 'rgba(0,0,0,0.45)'; for (let j = 0; j < fog.N; j += 2) for (let i = 0; i < fog.N; i += 2){ const k = j*fog.N + i; if (fx.fog && v[0][k] < 0.3) mini.fillRect(i/fog.N*200, j/fog.N*200, 200/fog.N*2, 200/fog.N*2); }
  for (const t of towers) if (t.alive){ if (t.team === 'B' && fx.fog && v[1][fog.idx(t.x, t.z)] < 0.3) continue; mini.fillStyle = TEAM[t.team].hex; mini.fillRect(mm(t.x) - 3, mm(t.z) - 3, 6, 6); }
  for (const u of units) if (u.alive){ if (u.team === 'B' && fx.fog && v[0][fog.idx(u.x, u.z)] < 0.3) continue; mini.fillStyle = TEAM[u.team].hex; mini.fillRect(mm(u.x) - 1.5, mm(u.z) - 1.5, 3, 3); }
  mini.fillStyle = '#fff'; mini.beginPath(); mini.arc(mm(hero.x), mm(hero.z), 4, 0, 7); mini.fill();
  const t = cam.target, d = cam.dist; mini.strokeStyle = '#fff'; mini.lineWidth = 1; mini.strokeRect(mm(t.x) - d*0.55*200/64, mm(t.z) - d*0.42*200/64, d*1.1*200/64, d*0.62*200/64); }
// ================= 每帧把模拟状态同步到模型 =================
const up = new THREE.Vector3(0, 1, 0);
function syncVisuals(t, dt){
  const vis = fog.ch[0];
  for (const u of units){ const o = u.obj;
    if (!u.alive){ u.sinking = (u.sinking ?? 0) + dt; o.position.y -= dt*0.8; o.rotation.z = Math.min(1.5, u.sinking*4); u.bar.visible = false; if (u.sinking > 1.2 && o.parent){ scene.remove(o); scene.remove(u.bar); } continue; }
    const y = groundH(u.x, u.z); o.position.set(u.x, y + Math.abs(Math.sin(t*9 + u.off*10))*0.04, u.z); o.rotation.y = u.face ?? 0;
    if (o.userData.weapon) o.userData.weapon.rotation.x = -u.swing*1.2;
    const seen = u.team === 'A' || !fx.fog || vis[fog.idx(u.x, u.z)] > 0.3; o.visible = seen;
    u.bar.visible = seen && u.hp < u.max; u.bar.position.set(u.x, y + 1.25, u.z); u.bar.rotation.x = -cam.pitch; u.bar.userData.fg.scale.x = Math.max(0.001, u.hp/u.max); }
  for (const tw of towers){ const o = tw.obj; if (!tw.alive){ o.position.y = Math.max(groundH(tw.x, tw.z) - 4.6, o.position.y - dt*1.5); tw.bar.visible = false; continue; }
    o.userData.gem.rotation.y = t*0.8; for (let k = 0; k < 3; k++){ const s = o.userData['s'+k], a = t*1.5 + k*2.09; s.position.set(Math.cos(a)*0.9, 4.4 + Math.sin(t*2 + k)*0.2, Math.sin(a)*0.9); }
    tw.bar.visible = tw.hp < tw.max; tw.bar.position.set(tw.x, groundH(tw.x, tw.z) + 5.6, tw.z); tw.bar.rotation.x = -cam.pitch; tw.bar.userData.fg.scale.x = Math.max(0.001, tw.hp/tw.max); }
  for (const a of Object.values(ancients)){ a.userData.core.rotation.y = t*0.4; a.userData.core.position.y = 3.9 + Math.sin(t*1.2)*0.15; a.userData.halo.rotation.z = Math.sin(t*0.7)*0.1; }
  const h = hero.obj, hy = groundH(hero.x, hero.z); h.position.set(hero.x, hy, hero.z); let d = (hero.face ?? 0) - h.rotation.y; d = Math.atan2(Math.sin(d), Math.cos(d)); h.rotation.y += d*Math.min(1, dt*12 || 1);
  h.userData.inner.position.y = hero.moving ? Math.abs(Math.sin(t*10))*0.05 : Math.sin(t*2)*0.015; h.userData.staff.rotation.x = -(hero.cast||0)*0.9;
  hero.bar.position.set(hero.x, hy + 2.3, hero.z); hero.bar.rotation.x = -cam.pitch; hero.bar.userData.fg.scale.x = hero.hp/hero.max;
  for (const team of ['A', 'B']){ const sys = shotSys[team]; let n = 0; for (const s of shots) if (s.team === team && n < sys.max) sys.set(n++, s.x, s.y, s.z, 1); sys.commit(n); }
  sparks.update(dt, q => q.life*3);
  if (clickFx.visible){ clickFx.userData.t -= dt; clickFx.scale.setScalar(1 + (0.5 - clickFx.userData.t)*2); if (clickFx.userData.t <= 0) clickFx.visible = false; }
}

// ================= main loop hooks (engine3d calls update/render) =================
const self = { auto: false };
if (Q.has('cx')) cam.target.set(+Q.get('cx'), 0, +Q.get('cz')); else cam.target.set(hero.x, 0, hero.z);
cam.update(0, Q.has('cx') ? null : hero.obj.position, true); if (Q.has('cx')) { cam.target.set(+Q.get('cx'), 0, +Q.get('cz')); cam.update(0, null, true); }
self.step = (dt) => {
  step(dt, self.auto); syncVisuals(ctx.t, dt);
  if (keysDown.Space) cam.target.set(hero.x, 0, hero.z);
  if (!Q.has('cx')) cam.update(dt, hero.obj.position, false);
};
self.draw = () => {
  const s = Math.floor(simT); document.getElementById('clock').textContent = `${Math.floor(s/60)}:${String(s%60).padStart(2, '0')}`;
  document.getElementById('ka').textContent = towers.filter(x => x.team === 'B' && !x.alive).length; document.getElementById('kb').textContent = towers.filter(x => x.team === 'A' && !x.alive).length;
  document.querySelector('#hp i').style.width = (hero.hp/hero.max*100) + '%'; document.querySelector('#hp span').textContent = `${Math.max(0, hero.hp|0)} / ${hero.max}`;
  document.querySelector('#mp i').style.width = (hero.mp/hero.mpMax*100) + '%'; document.querySelector('#mp span').textContent = `${hero.mp|0} / ${hero.mpMax}`;
  document.getElementById('heroName').textContent = tr('hud.hero', hero.lv, hero.gold);
  scene.fog.near = cam.dist + 25; scene.fog.far = cam.dist + 70;   // fog follows the camera distance so a zoomed-out view is not black
  drawMini(); W.render();
};
self.state = () => ({ backend: W.backend, time: Math.round(simT), units: units.filter(u => u.alive).length,
  towersA: towers.filter(t => t.team === 'A' && t.alive).length, towersB: towers.filter(t => t.team === 'B' && t.alive).length, hero: Math.round(hero.hp) });
return self;
}
