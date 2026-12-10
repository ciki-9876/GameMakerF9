// TSL 场景工具包（tsl-world）
// 来源：案例研究《Kindle》复现 v2 的通用部分（独立实现）。WebGPURenderer + TSL 节点，没有 WebGPU 时自动退回 WebGL2。
// 镜头不是写死的：camRig 提供 diorama（窄视角微缩）、moba（高俯角、固定朝北、平移+缩放）、orbit（第三人称环绕）三种。
// 用法见 gameforge/skills/gameforge-3d-tsl/SKILL.md。
import * as THREE from 'three/webgpu';
import { Fn, uniform, texture, positionWorld, positionLocal, normalView, positionViewDirection, uv, vec2, vec3, vec4, float, color,
  mix, smoothstep, clamp, pow, abs, dot, length, sin, cos, atan, floor, max, min, time, screenUV, screenSize, pass,
  mx_noise_float, mx_fractal_noise_float, reflector, instancedBufferAttribute, luminance, hash } from 'three/tsl';
import { bloom } from 'three/addons/tsl/display/BloomNode.js';
export { THREE };
export * as TSL from 'three/tsl';

export function rng(seed){ let s=seed>>>0; return ()=>{ s=(s+0x6D2B79F5)>>>0; let t=s; t=Math.imul(t^t>>>15,t|1); t^=t+Math.imul(t^t>>>7,t|61); return ((t^t>>>14)>>>0)/4294967296; }; }
export const wave = (x,z) => Math.sin(x*1.7+Math.sin(z*1.3))*0.5 + Math.sin(z*2.1+x*0.7)*0.3 + Math.sin(x*4.3-z*3.7)*0.2;   // 便宜的 CPU 噪声
export const sstep = THREE.MathUtils.smoothstep;

// ---------- 渲染器 + 场景 + 灯 ----------
export async function createWorld(o={}){
  o = Object.assign({ forceWebGL:new URLSearchParams(location.search).get('gl')==='1', pixelRatio:1.75, exposure:1.0, fov:24, near:1, far:260,
    background:{ inner:0x1a2420, outer:0x070a09, center:[0.5,0.45] }, key:{ color:0xffe2b8, intensity:2.4, pos:[-16,28,12], extent:17, size:2048 }, hemi:{ sky:0xb8c8c0, ground:0x3a2c1c, intensity:1.5 } }, o);
  const renderer = new THREE.WebGPURenderer({ antialias:true, forceWebGL:o.forceWebGL });
  renderer.setPixelRatio(Math.min(devicePixelRatio, o.pixelRatio)); renderer.setSize(innerWidth, innerHeight);
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = o.exposure;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
  document.body.appendChild(renderer.domElement); await renderer.init();
  const backend = renderer.backend.isWebGPUBackend ? 'WebGPU' : 'WebGL2';
  const scene = new THREE.Scene();
  if (o.background){ const bi=uniform(color(o.background.inner)), be=uniform(color(o.background.outer)), c=o.background.center;
    scene.backgroundNode = Fn(()=>{ const d=length(screenUV.sub(vec2(c[0],c[1])).mul(vec2(screenSize.x.div(screenSize.y),1))); return mix(bi,be,smoothstep(0.05,0.85,d)); })(); }
  const camera = new THREE.PerspectiveCamera(o.fov, innerWidth/innerHeight, o.near, o.far);
  const K=o.key, key = new THREE.DirectionalLight(K.color, K.intensity); key.position.set(...K.pos); key.castShadow=true; key.shadow.mapSize.set(K.size,K.size);
  Object.assign(key.shadow.camera,{ left:-K.extent, right:K.extent, top:K.extent, bottom:-K.extent, near:1, far:K.extent*6 }); key.shadow.bias=-0.0004; key.shadow.normalBias=0.03; key.shadow.radius=3;
  scene.add(key, key.target);
  const hemi = new THREE.HemisphereLight(o.hemi.sky, o.hemi.ground, o.hemi.intensity); scene.add(hemi);
  const W = { THREE, renderer, scene, camera, key, hemi, backend, pipeline:null,
    onResize:[], render(){ (W.pipeline||renderer).render(...(W.pipeline?[]:[scene,camera])); window.__frames=(window.__frames||0)+1; } };
  addEventListener('resize',()=>{ renderer.setSize(innerWidth,innerHeight); camera.aspect=innerWidth/innerHeight; camera.updateProjectionMatrix(); W.onResize.forEach(f=>f()); });
  return W;
}

// ---------- 镜头 ----------
// diorama：窄视角（24°）+ 远距离 → 微缩感；目标点只跟随角色的一部分（follow），岛整体保持在画面里
// moba：高俯角（约 56°）、朝向固定、可平移和有限缩放；视角 40° 左右，近大远小但不变形
// orbit：第三人称环绕
export function camRig(W, mode='diorama', o={}){
  const P = { diorama:{ fov:24, yaw:Math.PI*0.25, pitch:0.62, dist:74, follow:0.3, lag:3.2, minDist:7, maxDist:90 },
              moba:   { fov:40, yaw:0, pitch:0.98, dist:30, follow:1, lag:6, minDist:18, maxDist:40, pan:22, edge:16, bounds:null },
              orbit:  { fov:50, yaw:0.6, pitch:0.35, dist:8, follow:1, lag:5, minDist:3, maxDist:30 } }[mode];
  const c = Object.assign({ mode, target:new THREE.Vector3(), lookH:0, ...P }, o), keys={}; let mx=0.5, my=0.5, free=false;
  W.camera.fov=c.fov; W.camera.updateProjectionMatrix();
  if (mode==='moba'){
    addEventListener('keydown',e=>{ keys[e.code]=true; if (e.code==='Space') free=false; }); addEventListener('keyup',e=>keys[e.code]=false);
    addEventListener('mousemove',e=>{ mx=e.clientX/innerWidth; my=e.clientY/innerHeight; });
    addEventListener('wheel',e=>{ c.dist=THREE.MathUtils.clamp(c.dist+Math.sign(e.deltaY)*2,c.minDist,c.maxDist); });
  }
  c.update = (dt, focus, snap=false)=>{
    if (mode==='moba'){ // 方向键/屏幕边缘平移 → 进入自由镜头；空格回到英雄
      let px=((keys.ArrowRight?1:0)-(keys.ArrowLeft?1:0)), pz=((keys.ArrowDown?1:0)-(keys.ArrowUp?1:0));
      if (c.edge && document.hasFocus() && !c.noEdge){ if (mx<0.01) px=-1; if (mx>0.99) px=1; if (my<0.01) pz=-1; if (my>0.99) pz=1; }
      if (px||pz){ free=true; c.target.x+=px*c.pan*dt; c.target.z+=pz*c.pan*dt; }
      if (!free && focus) c.target.lerp(new THREE.Vector3(focus.x,0,focus.z), snap?1:1-Math.exp(-dt*c.lag));
      if (c.bounds){ c.target.x=THREE.MathUtils.clamp(c.target.x,-c.bounds,c.bounds); c.target.z=THREE.MathUtils.clamp(c.target.z,-c.bounds,c.bounds); }
    } else if (focus){ const k=snap?1:1-Math.exp(-dt*c.lag); c.target.lerp(new THREE.Vector3(focus.x*c.follow, (focus.y??0)*c.follow+c.lookH, focus.z*c.follow), k); }
    const d=c.dist, t=c.target; W.camera.position.set(t.x+Math.sin(c.yaw)*Math.cos(c.pitch)*d, t.y+Math.sin(c.pitch)*d, t.z+Math.cos(c.yaw)*Math.cos(c.pitch)*d);
    W.camera.lookAt(t);
    // 阴影只覆盖镜头附近：让阴影相机跟着目标走（大地图必需，否则 2048 阴影糊成一片）
    if (c.shadowFollow!==false){ const off=W.key.position.clone().sub(W.key.target.position); W.key.target.position.copy(t); W.key.position.copy(t).add(off); }
  };
  return c;
}

// ---------- 程序化 PBR 贴图（Canvas 画反照率 + 返回高度 → Sobel 法线）----------
export function makeTex(seed, paint, size=256, normal=3){
  const c=document.createElement('canvas'); c.width=c.height=size; const g=c.getContext('2d'), r=rng(seed), hgt=paint(g,size,r);
  const n=document.createElement('canvas'); n.width=n.height=size; const gn=n.getContext('2d'), id=gn.createImageData(size,size), H=(x,y)=>hgt[((y+size)%size)*size+((x+size)%size)], v=new THREE.Vector3();
  for (let y=0;y<size;y++) for (let x=0;x<size;x++){ v.set(-(H(x+1,y)-H(x-1,y))*normal,-(H(x,y+1)-H(x,y-1))*normal,1).normalize(); const k=(y*size+x)*4; id.data[k]=(v.x*.5+.5)*255; id.data[k+1]=(v.y*.5+.5)*255; id.data[k+2]=(v.z*.5+.5)*255; id.data[k+3]=255; }
  gn.putImageData(id,0,0);
  const mk=(cv,srgb)=>{ const t=new THREE.CanvasTexture(cv); t.wrapS=t.wrapT=THREE.RepeatWrapping; t.anisotropy=8; if (srgb) t.colorSpace=THREE.SRGBColorSpace; return t; };
  return { diff:mk(c,true), nor:mk(n,false) };
}
export function blobs(g,S,r,count,cols,rad,hgt,hval){
  for (let i=0;i<count;i++){ const x=r()*S, y=r()*S, rr=rad[0]+r()*rad[1], c=cols[r()*cols.length|0];
    for (const ox of [-S,0,S]) for (const oy of [-S,0,S]){ g.fillStyle=c; g.beginPath(); g.ellipse(x+ox,y+oy,rr,rr*(0.6+r()*0.4),r()*3,0,7); g.fill(); }
    const R=Math.ceil(rr); for (let yy=-R;yy<=R;yy++) for (let xx=-R;xx<=R;xx++){ const d=Math.hypot(xx,yy)/rr; if (d<1){ const k=(((y+yy)|0)+S)%S*S+((((x+xx)|0)+S)%S); hgt[k]=Math.max(hgt[k],hval*(1-d*d)); } } } }
function strokes(g,S,r,n,cols,len,width,h,hv){ for (let i=0;i<n;i++){ const x=r()*S, y=r()*S, l=len[0]+r()*len[1], a=-Math.PI/2+(r()-.5)*1.2; g.strokeStyle=cols[r()*cols.length|0]; g.lineWidth=width;
  g.beginPath(); g.moveTo(x,y); g.lineTo(x+Math.cos(a)*l,y+Math.sin(a)*l); g.stroke(); const k=((y|0)%S)*S+((x|0)%S); h[k]=Math.max(h[k],hv*(0.4+r()*0.6)); } }
// 贴图库：名字 → 画法。可以传 palette 覆盖颜色（同一画法换季节/阵营）
export const TEX_PAINTERS = {
  grass:(p=['#3d5a26','#557a30','#4a6c2a','#6b8f3a','#2f4a1e'])=>(g,S,r)=>{ const h=new Float32Array(S*S); g.fillStyle=p[0]; g.fillRect(0,0,S,S); strokes(g,S,r,2600,p.slice(1),[4,7],1.2,h,1); return h; },
  moss:(p=['#4f5d3a','#5d6e40','#6f8048','#3f4b2c','#7a7a62'])=>(g,S,r)=>{ const h=new Float32Array(S*S); g.fillStyle=p[0]; g.fillRect(0,0,S,S); blobs(g,S,r,260,p.slice(1),[3,9],h,1); return h; },
  mud:(p=['#4a3a2a','#5a4532','#3e3024','#6b5038','#7a5a2e'])=>(g,S,r)=>{ const h=new Float32Array(S*S); g.fillStyle=p[0]; g.fillRect(0,0,S,S); blobs(g,S,r,220,p.slice(1),[2,6],h,0.6); return h; },
  pebbles:(p=['#5a5550','#8a847a','#6e6a62','#9a9488','#5f5a52','#a89f8e'])=>(g,S,r)=>{ const h=new Float32Array(S*S); g.fillStyle=p[0]; g.fillRect(0,0,S,S); blobs(g,S,r,420,p.slice(1),[3,6],h,1); return h; },
  burnt:(p=['#1a1714','#22201c','#2c2824','#141210','#3a332c'])=>(g,S,r)=>{ const h=new Float32Array(S*S); g.fillStyle=p[0]; g.fillRect(0,0,S,S); blobs(g,S,r,300,p.slice(1),[2,7],h,0.5); return h; },
  sand:(p=['#b89a6a','#c8a878','#a88a5a','#d0b488'])=>(g,S,r)=>{ const h=new Float32Array(S*S); g.fillStyle=p[0]; g.fillRect(0,0,S,S); for (let y=0;y<S;y++){ const v=Math.sin(y*0.35+Math.sin(y*0.07)*4)*0.5+0.5; g.fillStyle=`rgba(255,240,210,${v*0.08})`; g.fillRect(0,y,S,1); for(let x=0;x<S;x++) h[y*S+x]=v*0.3; } blobs(g,S,r,500,p.slice(1),[0.6,1.2],h,0.3); return h; },
  // 石板路：不规则石块 + 缝隙（缝隙低、石面高）
  cobble:(p=['#4a443c','#8a8274','#7a7266','#9a9284','#6e675c'])=>(g,S,r)=>{ const h=new Float32Array(S*S); g.fillStyle=p[0]; g.fillRect(0,0,S,S); const n=7, cell=S/n;
    for (let j=0;j<n;j++) for (let i=0;i<n;i++){ const cx=(i+0.5+(j%2)*0.5)*cell+(r()-0.5)*cell*0.2, cy=(j+0.5)*cell+(r()-0.5)*cell*0.2, w=cell*(0.40+r()*0.06), hh=cell*(0.38+r()*0.06), col=p[1+(r()*(p.length-1)|0)];
      for (const ox of [-S,0,S]) for (const oy of [-S,0,S]){ g.fillStyle=col; g.beginPath(); g.roundRect(cx-w+ox,cy-hh+oy,w*2,hh*2,cell*0.18); g.fill(); }
      for (let yy=-hh;yy<hh;yy++) for (let xx=-w;xx<w;xx++){ const k=((((cy+yy)|0)+S)%S)*S+((((cx+xx)|0)+S)%S); h[k]=Math.max(h[k], Math.min(1,Math.min(w-Math.abs(xx),hh-Math.abs(yy))/4)); } }
    blobs(g,S,r,120,['rgba(0,0,0,0.12)','rgba(255,255,255,0.06)'],[2,5],new Float32Array(S*S),0); return h; },
  soil:(p=[[70,50,36],'#5a4130','#3a2a1e','#6e5a48','#80705e'])=>(g,S,r)=>{ const h=new Float32Array(S*S); for (let y=0;y<S;y++){ const v=0.5+0.5*Math.sin(y*0.22+Math.sin(y*0.05)*3); g.fillStyle=`rgb(${p[0][0]+v*30|0},${p[0][1]+v*20|0},${p[0][2]+v*12|0})`; g.fillRect(0,y,S,1); } blobs(g,S,r,180,p.slice(1),[2,7],h,1); return h; },
  rock:(p=['#6a6460','#7a746e','#5a5450','#8a847c','#4a4440'])=>(g,S,r)=>{ const h=new Float32Array(S*S); g.fillStyle=p[0]; g.fillRect(0,0,S,S); blobs(g,S,r,90,p.slice(1),[8,18],h,1); blobs(g,S,r,300,p.slice(1),[1,3],h,0.3); return h; },
};
export function texLib(defs){ const out={}; let s=1; for (const [name,[painter,palette,normal]] of Object.entries(defs)) out[name]=makeTex(s++, TEX_PAINTERS[painter](palette), 256, normal??3); return out; }
// 多层贴图混合（colorNode）：layers=[{tex, uv, w(权重节点)}]，按顺序 mix
export function layerColor(base, layers){ return Fn(()=>{ const c=texture(base.tex.diff, base.uv).rgb.toVar(); for (const L of layers) c.assign(mix(c, L.tint ? texture(L.tex.diff,L.uv).rgb.mul(L.tint) : texture(L.tex.diff,L.uv).rgb, L.w)); return c; })(); }
export const fbmNode = (p2, scale, seed=1.9, oct=4) => mx_fractal_noise_float(vec3(p2.mul(scale), seed), oct, 2.0, 0.55).mul(0.5).add(0.5);

// ---------- 网格场：CPU 上逐格模拟，结果写进 RGBA 数据纹理，着色器按世界坐标采样 ----------
// 用于：火场（燃料/燃烧/焦化/湿）、战争迷雾（可见/探索过）、领地、积雪、溅墨……也可只做静态“刷图”（splat map）
export function gridField({ N=96, half=12, cx=0, cz=0, filter=THREE.LinearFilter }={}){
  const F={ N, half, cell:2*half/N, data:new Uint8Array(N*N*4) }; F.tex=new THREE.DataTexture(F.data,N,N,THREE.RGBAFormat); F.tex.magFilter=F.tex.minFilter=filter;
  F.toCell=v=>Math.max(0,Math.min(N-1,Math.floor((v+half)/F.cell))); F.toWorld=i=>-half+(i+0.5)*F.cell; F.idx=(x,z)=>F.toCell(z-cz)*N+F.toCell(x-cx);
  F.ch=[0,1,2,3].map(()=>new Float32Array(N*N));
  F.write=()=>{ const d=F.data, c=F.ch; for (let k=0;k<N*N;k++){ d[k*4]=c[0][k]*255; d[k*4+1]=c[1][k]*255; d[k*4+2]=c[2][k]*255; d[k*4+3]=c[3][k]*255; } F.tex.needsUpdate=true; };
  F.fill=(fn)=>{ for (let j=0;j<N;j++) for (let i=0;i<N;i++){ const v=fn(F.toWorld(i)+cx,F.toWorld(j)+cz,i,j); for (let c=0;c<4;c++) F.ch[c][j*N+i]=v[c]??0; } F.write(); };
  F.stamp=(x,z,r,fn)=>{ const ci=F.toCell(x-cx), cj=F.toCell(z-cz), R=Math.ceil(r/F.cell); for (let j=cj-R;j<=cj+R;j++) for (let i=ci-R;i<=ci+R;i++){ if (i<0||j<0||i>=N||j>=N) continue; const d=Math.hypot(i-ci,j-cj)/R; if (d<=1) fn(j*N+i,d); } };
  F.uv=()=>positionWorld.xz.sub(vec2(cx,cz)).add(half).div(2*half); F.sample=()=>texture(F.tex, F.uv());
  return F;
}

// ---------- 水面：实时平面反射 + 菲涅尔 + 流动波纹 + 泡沫（几何体任意：河带、湖面）----------
export function waterSurface(parent, geometry, { y=0, deep=[0.02,0.08,0.10], shallow=[0.07,0.24,0.25], resolution=0.45, flow=0.6, foamAmt=0.35, opacityEdge=true, reflectOn=true }={}){
  const m=new THREE.MeshStandardNodeMaterial({ transparent:true, side:THREE.DoubleSide, roughness:0.1, metalness:0 });
  const fl=vec2(uv().x.mul(2.2), uv().y.sub(time.mul(flow))), ripple=mx_noise_float(vec3(fl.mul(vec2(2.5,4)),time.mul(0.4)));
  const foam=smoothstep(0.35,0.75,mx_noise_float(vec3(fl.mul(vec2(3,6)),time.mul(0.3))).mul(0.5).add(0.5).mul(smoothstep(0.35,0.0,abs(uv().x.sub(0.5)).sub(0.15).negate()).oneMinus().add(0.3)));
  const R=reflector({ resolutionScale:resolution, bounces:false }); R.target.rotateX(-Math.PI/2); R.target.position.y=y; R.uvNode=R.uvNode.add(vec2(ripple.mul(0.02),ripple.mul(0.01))); parent.add(R.target);
  const fres=pow(float(1).sub(abs(dot(normalView,positionViewDirection))),3).mul(0.7).add(0.3), on=uniform(reflectOn?1:0);
  m.colorNode=mix(mix(vec3(...deep),vec3(...shallow),smoothstep(0.5,0.1,abs(uv().x.sub(0.5)))), R.rgb, fres.mul(on).mul(0.85)).add(foam.mul(foamAmt));
  m.emissiveNode=vec3(0.04,0.16,0.16).mul(0.3).add(foam.mul(vec3(0.15,0.22,0.22)));
  if (opacityEdge) m.opacityNode=smoothstep(0.0,0.12,float(0.5).sub(abs(uv().x.sub(0.5)))).mul(0.92);
  const mesh=new THREE.Mesh(geometry,m); mesh.position.y=y; mesh.receiveShadow=true; parent.add(mesh); return { mesh, reflection:R, on };
}
// 沿折线/曲线的条带几何（uv.x 横向 0..1，uv.y 沿长度）
export function ribbonGeo(points, width, { uvPerUnit=0.15, widthFn=null }={}){
  const pos=[], uvs=[], idx=[]; let L=0;
  for (let i=0;i<points.length;i++){ const p=points[i], a=points[Math.max(0,i-1)], b=points[Math.min(points.length-1,i+1)], tx=b.x-a.x, tz=b.z-a.z, l=Math.hypot(tx,tz)||1, nx=-tz/l, nz=tx/l;
    if (i) L+=Math.hypot(p.x-points[i-1].x,p.z-points[i-1].z); const w=(widthFn?widthFn(i/(points.length-1)):1)*width/2;
    pos.push(p.x-nx*w,0,p.z-nz*w, p.x+nx*w,0,p.z+nz*w); uvs.push(0,L*uvPerUnit, 1,L*uvPerUnit); if (i<points.length-1) idx.push(i*2,i*2+1,i*2+2, i*2+1,i*2+3,i*2+2); }
  const g=new THREE.BufferGeometry(); g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3)); g.setAttribute('uv',new THREE.Float32BufferAttribute(uvs,2)); g.setIndex(idx); g.computeVertexNormals(); return g;
}

// ---------- 团簇树：球面法线叶卡（叶卡朝外 + 随机扭转）----------
export function leafTex(seed, { light=215 }={}){ const S=128, c=document.createElement('canvas'); c.width=c.height=S; const g=c.getContext('2d'), r=rng(seed);
  for (let i=0;i<26;i++){ const a=r()*6.28, d=Math.sqrt(r())*S*0.3, v=light+r()*40|0; g.fillStyle=`rgb(${v},${v},${v})`; g.beginPath(); g.arc(S/2+Math.cos(a)*d,S/2+Math.sin(a)*d,9+r()*9,0,7); g.fill(); }
  for (let i=0;i<40;i++){ const a=r()*6.28, d=S*0.3+r()*S*0.12; g.save(); g.translate(S/2+Math.cos(a)*d,S/2+Math.sin(a)*d); g.rotate(a); const v=light-15+r()*55|0; g.fillStyle=`rgb(${v},${v},${v})`; g.beginPath(); g.ellipse(0,0,6,3.5,0,0,7); g.fill(); g.restore(); }
  const t=new THREE.CanvasTexture(c); t.colorSpace=THREE.SRGBColorSpace; return t; }
export function clusterTreeGeo(seed, { blobs:nb=6, cards=46, spread=2.4, height=3.3, blobR=[1.15,0.6], cardSize=[0.5,0.25], shape='round' }={}){
  const r=rng(seed), B=shape==='cone' ? Array.from({length:nb},(_,i)=>[0, height*0.55+i*0.75, 0, (blobR[0]+blobR[1])*(1-i/nb*0.75)]) : Array.from({length:nb},()=>[(r()-0.5)*spread, height+r()*1.6, (r()-0.5)*spread, blobR[0]+r()*blobR[1]]);
  const pos=[], nor=[], fnor=[], uvs=[], idx=[];
  for (const [bx,by,bz,br] of B) for (let c=0;c<cards;c++){
    let dx,dy,dz; do{ dx=r()*2-1; dy=r()*2-1; dz=r()*2-1; } while(dx*dx+dy*dy+dz*dz>1);
    const l=Math.hypot(dx,dy,dz)||1, sh=0.6+0.4*Math.cbrt(l), cx=bx+dx/l*br*sh, cy=by+dy/l*br*sh*(shape==='cone'?0.5:0.8), cz=bz+dz/l*br*sh;
    const n=new THREE.Vector3(dx/l,dy/l*0.8+0.35,dz/l).normalize(), out=new THREE.Vector3(dx/l,dy/l,dz/l);
    const q=new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0,0,1), out.lerp(new THREE.Vector3(r()-0.5,r()-0.5,r()-0.5).normalize(),0.35).normalize()).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0,0,1),r()*6.28));
    const sz=cardSize[0]+r()*cardSize[1], base=pos.length/3, fn=new THREE.Vector3(0,0,1).applyQuaternion(q);
    for (const [ox,oy,u,v] of [[-1,-1,0,0],[1,-1,1,0],[1,1,1,1],[-1,1,0,1]]){ const o=new THREE.Vector3(ox*sz,oy*sz,0).applyQuaternion(q); pos.push(cx+o.x,cy+o.y,cz+o.z); uvs.push(u,v); nor.push(n.x,n.y,n.z); fnor.push(fn.x,fn.y,fn.z); }
    idx.push(base,base+1,base+2, base,base+2,base+3); }
  const g=new THREE.BufferGeometry(); g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3)); g.setAttribute('normal',new THREE.Float32BufferAttribute(nor,3)); g.setAttribute('flatNormal',new THREE.Float32BufferAttribute(fnor,3)); g.setAttribute('uv',new THREE.Float32BufferAttribute(uvs,2)); g.setIndex(idx); return g; }
// 一片树林：list=[{x,y,z,s,a,color?}]；返回 { leaves, trunk, setSph(on), setColor(i,c) }
export function forest(parent, list, { geo=null, seed=7, map=null, color=0xf6f3e8, trunkColor=0x3a2a1e, trunkH=3.6, sway=0.045, colorNode=null, shape='round', geoOpts={} }={}){
  const g=geo||clusterTreeGeo(seed,{ shape, ...geoOpts }), mat=new THREE.MeshStandardNodeMaterial({ map:map||leafTex(seed), alphaTest:0.5, side:THREE.DoubleSide, roughness:0.9 });
  mat.positionNode=positionLocal.add(vec3(sin(time.mul(1.3).add(positionWorld.x.mul(0.4)).add(positionWorld.z.mul(0.3))).mul(sway).mul(positionLocal.y.mul(0.2)),0,0));
  if (colorNode) mat.colorNode=colorNode(mat);
  const sphArr=g.attributes.normal.array.slice(), flatArr=g.attributes.flatNormal.array.slice();
  const leaves=new THREE.InstancedMesh(g,mat,list.length), trunk=new THREE.InstancedMesh(new THREE.CylinderGeometry(0.13,0.24,trunkH,7).translate(0,trunkH/2,0), new THREE.MeshStandardNodeMaterial({ color:trunkColor, roughness:1 }), list.length);
  const m4=new THREE.Matrix4(), q=new THREE.Quaternion(), up=new THREE.Vector3(0,1,0), c=new THREE.Color();
  list.forEach((t,i)=>{ m4.compose(new THREE.Vector3(t.x,t.y-0.1,t.z), q.setFromAxisAngle(up,t.a??0), new THREE.Vector3(t.s,t.s,t.s)); leaves.setMatrixAt(i,m4); trunk.setMatrixAt(i,m4); leaves.setColorAt(i,c.set(t.color??color)); });
  leaves.castShadow=leaves.receiveShadow=true; trunk.castShadow=true; parent.add(leaves,trunk);
  return { leaves, trunk, setSph:on=>{ g.attributes.normal.array.set(on?sphArr:flatArr); g.attributes.normal.needsUpdate=true; }, setColor:(i,col)=>{ leaves.setColorAt(i,col); leaves.instanceColor.needsUpdate=true; } };
}
// 实例化任意物体：list=[[x,y,z,s,a,sy?]]
export function scatter(parent, geo, mat, list, { cast=true }={}){ const im=new THREE.InstancedMesh(geo,mat,list.length), m4=new THREE.Matrix4(), q=new THREE.Quaternion(), up=new THREE.Vector3(0,1,0);
  list.forEach(([x,y,z,s,a,sy],i)=>im.setMatrixAt(i, m4.compose(new THREE.Vector3(x,y,z), q.setFromAxisAngle(up,a||0), new THREE.Vector3(s,s*(sy??1),s)))); im.castShadow=cast; im.receiveShadow=true; parent.add(im); return im; }
// 小灯：柱 + 发光灯箱 + 点光源
export function lantern(parent, x, y, z, { color=0xffc06a, intensity=5, range=6, h=1.0 }={}){
  const l=new THREE.PointLight(color,intensity,range,1.6); l.position.set(x,y+h,z); parent.add(l);
  const post=new THREE.Mesh(new THREE.CylinderGeometry(0.04,0.05,h*0.9,6), new THREE.MeshStandardNodeMaterial({ color:0x2b2118 })); post.position.set(x,y+h*0.45,z); parent.add(post);
  const box=new THREE.Mesh(new THREE.BoxGeometry(0.24,0.3,0.24), new THREE.MeshStandardNodeMaterial({ color:0xffd9a0, emissive:color, emissiveIntensity:2.2 })); box.position.set(x,y+h,z); parent.add(box); return l; }

// ---------- 粒子：Sprite 实例化，外形用 TSL 写 ----------
export function spriteSystem(scene, max, shape, blending=THREE.AdditiveBlending, scaleNode=w=>vec2(0.2)){
  const data=new Float32Array(max*4), attr=new THREE.InstancedBufferAttribute(data,4); attr.setUsage(THREE.DynamicDrawUsage);
  const a=instancedBufferAttribute(attr), m=new THREE.SpriteNodeMaterial({ transparent:true, depthWrite:false, blending });
  m.positionNode=a.xyz; m.scaleNode=scaleNode(a.w); m.colorNode=shape(a.w); m.opacityNode=float(1);
  const sp=new THREE.Sprite(m); sp.count=0; sp.frustumCulled=false; scene.add(sp);
  return { data, attr, sp, max, n:0, set(i,x,y,z,w){ data[i*4]=x; data[i*4+1]=y; data[i*4+2]=z; data[i*4+3]=w; }, commit(n){ this.n=n; sp.count=n; attr.needsUpdate=true; } };
}
export const dotShape = () => smoothstep(0.5, 0.15, length(uv().sub(0.5)));       // 圆点（不然是方块）
export const flameShape = w => Fn(()=>{ const p=uv().mul(2).sub(1).toVar(), seed=hash(float(w).mul(977.0));
  p.x.assign(p.x.add(sin(uv().y.mul(6).add(time.mul(9)).add(seed.mul(20))).mul(0.14).mul(uv().y)));
  const s=smoothstep(1.0,0.15,length(vec2(p.x.mul(float(1).add(uv().y.mul(1.2))),p.y.add(0.25).mul(0.9))));
  return mix(vec3(1.0,0.38,0.06),vec3(1.0,0.88,0.5),smoothstep(0.5,1,s)).mul(s).mul(float(w).fract().mul(0.6).add(0.25)); })();
// 简单的粒子列表推进器（位置/速度/寿命 → spriteSystem）
export function particles(sys, gravity=0){ const list=[]; return { list, add(p){ list.push(p); }, update(dt, wFn=q=>q.life){ let n=0;
  for (let i=list.length-1;i>=0;i--){ const q=list[i]; q.life-=dt; if (q.life<=0||n>=sys.max){ list.splice(i,1); continue; } q.vy+=gravity*dt; q.x+=q.vx*dt; q.y+=q.vy*dt; q.z+=q.vz*dt; sys.set(n++,q.x,q.y,q.z,wFn(q)); } sys.commit(n); } }; }

// ---------- 后期链（TSL）：光束/光尘 → 泛光 → 暖调 → 暗角 → 紧迫感 → 颗粒 ----------
export function postChain(W, o={}){
  o=Object.assign({ rays:1, rayOrigin:[1.12,-0.12], rayColor:[1.0,0.89,0.69], bloom:0.4, bloomRadius:0.5, bloomThreshold:0.8, warm:1, vignette:0.38, grain:0.02, tintColor:[0.85,0.27,0.16] }, o);
  const pipeline=new THREE.RenderPipeline(W.renderer), sp=pass(W.scene,W.camera), sc=sp.getTextureNode('output');
  const U={ bloom:uniform(o.bloom), rays:uniform(o.rays), urgency:uniform(0), fade:uniform(0), vignette:uniform(o.vignette), warm:uniform(o.warm) };
  const bp=bloom(sc,1,o.bloomRadius,o.bloomThreshold); bp.strength=U.bloom;
  pipeline.outputNode=Fn(()=>{ const st=screenUV, aspect=vec2(screenSize.x.div(screenSize.y),1); const c=sc.rgb.toVar();
    const p=st.sub(vec2(...o.rayOrigin)).mul(aspect), ang=atan(p.y,p.x), r=length(p);
    const band=mx_noise_float(vec3(ang.mul(7),time.mul(0.04),0)).mul(0.5).add(0.5), fine=mx_noise_float(vec3(ang.mul(38),time.mul(0.06),3)).mul(0.5).add(0.5);
    const rays=pow(band,2.6).mul(fine.mul(0.5).add(0.5)).mul(smoothstep(1.5,0.15,r)).mul(smoothstep(0.0,0.2,r));
    const dust=smoothstep(0.965,1.0,mx_noise_float(vec3(st.mul(aspect).mul(180).add(vec2(time.mul(0.5),time.mul(0.35))),time.mul(0.15)))).mul(rays).mul(1.6);
    c.assign(c.add(vec3(...o.rayColor).mul(rays.mul(0.16).add(dust)).mul(U.rays)));
    c.assign(c.add(bp.rgb));
    const l=luminance(c); c.assign(mix(c, mix(c, c.mul(vec3(1.0,0.985,0.96)).mul(1.03), smoothstep(0.15,0.9,l)), U.warm));
    const d=length(st.sub(0.5).mul(vec2(1,1.1))); c.assign(c.mul(mix(float(1),float(1).sub(U.vignette),smoothstep(0.35,0.95,d))));
    const edge=smoothstep(0.3,0.85,d); c.assign(mix(c,vec3(luminance(c)),edge.mul(U.urgency).mul(0.45))); c.assign(c.add(vec3(...o.tintColor).mul(edge.mul(edge)).mul(U.urgency.mul(0.25))));
    const grain=hash(screenUV.mul(screenSize).dot(vec2(1,4099)).add(floor(time.mul(24)).mul(7919))).sub(0.5).mul(o.grain); c.assign(c.add(grain.mul(smoothstep(0,0.4,l).add(0.3))));
    return vec4(c.mul(float(1).sub(U.fade)),1); })();
  W.pipeline=pipeline; return U;
}
// 边缘光材质助手（角色/精灵/水晶）：rim = (1 - |N·V|)^p
export const rimNode = (p=2.2) => pow(float(1).sub(abs(dot(normalView,positionViewDirection))), p);
// 数字键效果开关：items=[{label, get(), set(v)}]
export function fxKeys(el, items, prefix=''){ const draw=()=>{ el.innerHTML=prefix+items.map((it,i)=>`<div class="${it.get()?'':'off'}">${i+1} ${it.label}</div>`).join(''); };
  addEventListener('keydown',e=>{ if (!e.code.startsWith('Digit')) return; const i=+e.key-1; if (items[i]){ items[i].set(!items[i].get()); draw(); } }); draw(); return draw; }
// 漂浮小岛的切面（土层三平面映射 + 底部参差 + 根须）——只在 diorama 镜头下用
export function islandSides(parent, { half=12, thick=2.6, soil, roots=220 }={}){
  const m=new THREE.MeshStandardNodeMaterial({ roughness:1, side:THREE.DoubleSide }), w=positionWorld, depth=clamp(w.y.negate().div(thick+1),0,1);
  m.colorNode=Fn(()=>{ const c=texture(soil.diff, vec2(w.x.add(w.z),w.y).mul(0.22)).rgb.mul(mix(float(1.05),float(0.28),depth)).toVar(); c.assign(mix(c,vec3(0.10,0.17,0.06),smoothstep(-0.35,0.0,w.y.add(mx_noise_float(vec3(w.x.mul(3),w.z.mul(3),0)).mul(0.1))))); return c; })();
  const g=new THREE.BoxGeometry(2*half,thick,2*half,48,8,48); g.translate(0,-thick/2,0); const p=g.attributes.position;
  for (let i=0;i<p.count;i++){ const x=p.getX(i), y=p.getY(i), z=p.getZ(i); if (y<-thick+0.01){ const e=Math.min(half-Math.abs(x),half-Math.abs(z))/half; p.setY(i,y-0.2-e*1.6-Math.abs(wave(x*0.9,z*0.9))*0.7); } }
  g.computeVertexNormals(); const box=new THREE.Mesh(g,[m,m,new THREE.MeshBasicNodeMaterial({visible:false}),m,m,m]); box.castShadow=box.receiveShadow=true; parent.add(box);
  const r=rng(5), pts=[]; for (let k=0;k<roots;k++){ const side=k%4, t=r()*2-1, len=0.8+r()*3.2, x=side<2?(side===0?-1:1)*(half+0.02):t*half, z=side<2?t*half:(side===2?-1:1)*(half+0.02);
    let px=x, pz=z, y0=-0.3-r()*1.4; for (let s=0;s<7;s++){ const y1=y0-len*s/7, y2=y0-len*(s+1)/7, jx=(r()-0.5)*0.14, jz=(r()-0.5)*0.14; pts.push(px,y1,pz, px+jx,y2,pz+jz); px+=jx; pz+=jz; } }
  const rg=new THREE.BufferGeometry(); rg.setAttribute('position',new THREE.Float32BufferAttribute(pts,3)); const rm=new THREE.LineBasicNodeMaterial({ color:0x2a1d14 }), sw=smoothstep(-0.3,-3.5,positionLocal.y);
  rm.positionNode=positionLocal.add(vec3(sin(time.mul(0.9).add(positionLocal.z.mul(1.3)).add(positionLocal.x)).mul(0.09).mul(sw),0,cos(time.mul(0.7).add(positionLocal.x.mul(1.1))).mul(0.06).mul(sw))); parent.add(new THREE.LineSegments(rg,rm)); return box; }
