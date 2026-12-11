// 彩绘 3D 工具包（painted）
// 来源：案例研究《Hill Pass Trail》复现 v2 的通用部分（独立实现，非拷贝原作 AGPL 代码）。
// 适合：开阔户外、第三人称/载具、手绘感、白天到黄昏。经典 WebGLRenderer + EffectComposer。
// 用法见 gameforge/skills/gameforge-3d-painted/SKILL.md。
import * as THREE from 'three';
import { Sky } from 'three/addons/objects/Sky.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
export { THREE, mergeGeometries };

// ---------- 随机与噪声（确定性，种子相同画面相同）----------
export function rng(seed){ let s=seed>>>0; return ()=>{ s=(s+0x6D2B79F5)>>>0; let t=s; t=Math.imul(t^t>>>15,t|1); t^=t+Math.imul(t^t>>>7,t|61); return ((t^t>>>14)>>>0)/4294967296; }; }
const perm = new Uint8Array(512); { const r=rng(99); const p=[...Array(256).keys()]; for(let i=255;i>0;i--){ const j=r()*(i+1)|0; [p[i],p[j]]=[p[j],p[i]]; } for(let i=0;i<512;i++) perm[i]=p[i&255]; }
export function vn2(x,y){ const xi=Math.floor(x), yi=Math.floor(y), xf=x-xi, yf=y-yi; const h=(a,b)=>perm[(perm[a&255]+b)&255]/255;
  const u=xf*xf*(3-2*xf), v=yf*yf*(3-2*yf); return (h(xi,yi)*(1-u)+h(xi+1,yi)*u)*(1-v) + (h(xi,yi+1)*(1-u)+h(xi+1,yi+1)*u)*v; }
export const fbm = (x,y,o=4)=>{ let a=0, f=1, s=0.5; for(let i=0;i<o;i++){ a+=vn2(x*f,y*f)*s; f*=2.03; s*=0.5; } return a; };
export const sstep = THREE.MathUtils.smoothstep, clamp = THREE.MathUtils.clamp, lerp = THREE.MathUtils.lerp;
export function canvasTex(w,h,draw,{srgb=true,repeat=false}={}){ const c=document.createElement('canvas'); c.width=w; c.height=h; draw(c.getContext('2d'),w,h);
  const t=new THREE.CanvasTexture(c); if (srgb) t.colorSpace=THREE.SRGBColorSpace; t.anisotropy=8; if (repeat) t.wrapS=t.wrapT=THREE.RepeatWrapping; return t; }

// ---------- 光照预设：天穹颜色、太阳、雾、曝光一起换 ----------
export const TIME_PRESETS = {
  day:      { elev: 38, azim: 145, turb: 6, ray: 1.6, sun: 0xfff1dc, sunI: 2.6, hemiSky: 0xbcd2e8, hemiGround: 0x4a4030, hemiI: 0.75, fog: 0xa9c0cc, fogNear: 110, fogFar: 640, top: 0x3f78bd, hor: 0xc2d8e3, exp: 0.82, clouds: 0.92 },
  dusk:     { elev: 8,  azim: 120, turb: 9, ray: 3.0, sun: 0xffa45c, sunI: 2.6, hemiSky: 0xbcc4e0, hemiGround: 0x4a3020, hemiI: 0.5,  fog: 0xc99682, fogNear: 110, fogFar: 640, top: 0x3b4f86, hor: 0xf0b48c, exp: 0.85, clouds: 0.92 },
  overcast: { elev: 30, azim: 160, turb: 12, ray: 0.6, sun: 0xe8e2d4, sunI: 1.2, hemiSky: 0xc8ccc8, hemiGround: 0x3e3a30, hemiI: 1.1, fog: 0xa8a69a, fogNear: 60, fogFar: 420, top: 0x7d8486, hor: 0xbdb9ab, exp: 0.9, clouds: 1.0 },
  toxic:    { elev: 16, azim: 110, turb: 14, ray: 2.2, sun: 0xffc27a, sunI: 2.8, hemiSky: 0xd0c8a0, hemiGround: 0x4a3a24, hemiI: 0.85, fog: 0xc8a878, fogNear: 60, fogFar: 420, top: 0x5f7276, hor: 0xe8c088, exp: 0.95, clouds: 0.85 },
};

// ---------- 渲染器 + 场景 + 后期（深度描边 → 中景 Kuwahara → 泛光 → ACES → 暗角）----------
export function createPainted(opts={}){
  const o = Object.assign({ fov:58, near:0.25, far:900, pixelRatio:1.5, shadowSize:2048, shadowExtent:45, ink:{ near:6, far:90, amount:0.85, lo:0.06, hi:0.16 },
    kuw:{ in0:22, in1:45, out0:200, out1:320, radius:1.4 }, bloom:[0.32,0.55,0.92], vignette:0.26, time:'day', envIntensity:0.12, parent:document.body }, opts);
  const renderer = new THREE.WebGLRenderer({ antialias:false, powerPreference:'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio, o.pixelRatio)); renderer.setSize(innerWidth, innerHeight);
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;   // r18x 起 PCFSoftShadowMap 已移除
  o.parent.appendChild(renderer.domElement);
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(o.fov, innerWidth/innerHeight, o.near, o.far);
  // 风格化天穹：渐变 + 太阳光晕 + 程序云。不用物理天空直接上屏（太亮、太“写实”）
  const skyDome = new THREE.Mesh(new THREE.SphereGeometry(o.far*0.94, 32, 16), new THREE.ShaderMaterial({ side:THREE.BackSide, depthWrite:false, fog:false,
    uniforms:{ uTop:{value:new THREE.Color()}, uHor:{value:new THREE.Color()}, uSunC:{value:new THREE.Color()}, uSun:{value:new THREE.Vector3()}, uCloud:{value:0.92} },
    vertexShader:`varying vec3 vD; void main(){ vD=normalize(position); vec4 p=projectionMatrix*modelViewMatrix*vec4(position,1.); gl_Position=p.xyww; }`,
    fragmentShader:`uniform vec3 uTop,uHor,uSunC,uSun; uniform float uCloud; varying vec3 vD;
      float h(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
      float n(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y); }
      float fbm(vec2 p){ float a=0.,s=.5; for(int i=0;i<5;i++){ a+=n(p)*s; p*=2.03; s*=.5; } return a; }
      void main(){ vec3 d=normalize(vD); float y=max(d.y,0.); vec3 c=mix(uHor,uTop,pow(y,.55));
        float sd=max(dot(d,normalize(uSun)),0.); c+=uSunC*(pow(sd,8.)*.35+pow(sd,600.)*6.);
        vec2 cp=d.xz/(d.y+.12)*1.6; float cl=smoothstep(.48,.78,fbm(cp*.6+vec2(3.,1.)));
        vec3 cc=mix(vec3(1.),uSunC,.25)*(.92+.25*pow(sd,4.)); cc=mix(cc*.78,cc,smoothstep(.5,.85,fbm(cp*.6+vec2(3.1,1.05))));
        c=mix(c,cc,cl*smoothstep(.02,.18,d.y)*uCloud); if(d.y<0.) c=uHor*.92; gl_FragColor=vec4(c,1.); }` }));
  skyDome.renderOrder=-10; skyDome.frustumCulled=false; scene.add(skyDome);
  const sun = new THREE.DirectionalLight(0xffffff, 2.6); sun.castShadow=true; sun.shadow.mapSize.set(o.shadowSize,o.shadowSize);
  const E=o.shadowExtent; Object.assign(sun.shadow.camera,{ left:-E, right:E, top:E, bottom:-E, near:1, far:E*5 }); sun.shadow.bias=-0.0004; sun.shadow.normalBias=0.04;
  scene.add(sun, sun.target);
  const hemi = new THREE.HemisphereLight(0xffffff, 0x444444, 0.8); scene.add(hemi);
  const pmrem = new THREE.PMREMGenerator(renderer), sky = new Sky(), sunDir = new THREE.Vector3();
  let envRT = null, preset = null;
  function setTime(p){ preset = typeof p === 'string' ? TIME_PRESETS[p] : p; const T=preset, u=sky.material.uniforms;
    u.turbidity.value=T.turb; u.rayleigh.value=T.ray; u.mieCoefficient.value=0.005; u.mieDirectionalG.value=0.82;
    sunDir.setFromSphericalCoords(1, THREE.MathUtils.degToRad(90-T.elev), THREE.MathUtils.degToRad(T.azim)); u.sunPosition.value.copy(sunDir);
    sun.color.set(T.sun); sun.intensity=T.sunI; hemi.color.set(T.hemiSky); hemi.groundColor.set(T.hemiGround); hemi.intensity=T.hemiI;
    scene.fog = new THREE.Fog(T.fog, T.fogNear, T.fogFar);
    const su=skyDome.material.uniforms; su.uTop.value.set(T.top); su.uHor.value.set(T.hor); su.uSunC.value.set(T.sun); su.uSun.value.copy(sunDir); su.uCloud.value=T.clouds??0.92;
    renderer.toneMappingExposure=T.exp;
    // 物理天空只用来生成 PMREM 环境贴图（湿路面/车漆的反射都来自它），环境强度要压低，否则整体发白
    const es=new THREE.Scene(), s2=new Sky(); s2.scale.setScalar(1000); s2.material.uniforms=THREE.UniformsUtils.clone(u); es.add(s2);
    if (envRT) envRT.dispose(); envRT=pmrem.fromScene(es,0,0.1,2000); scene.environment=envRT.texture; scene.environmentIntensity=o.envIntensity;
    scene.traverse(m=>{ if (m.userData.fogTint) m.material.color.set(m.userData.fogTint(T)); });
  }
  // 后期：场景先画进带深度纹理的 HDR 目标，后期同时读颜色和深度（不能把同一张深度又当输入又当输出 → 黑屏）
  const depthRT = new THREE.WebGLRenderTarget(innerWidth, innerHeight, { type:THREE.HalfFloatType }); depthRT.depthTexture = new THREE.DepthTexture(innerWidth, innerHeight);
  const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(innerWidth, innerHeight, { type:THREE.HalfFloatType }));
  composer.addPass({ enabled:true, needsSwap:false, clear:false, renderToScreen:false, setSize(w,h){ depthRT.setSize(w,h); }, dispose(){}, render(r){ r.setRenderTarget(depthRT); r.clear(); r.render(scene,camera); } });
  const I=o.ink, K=o.kuw;
  const paint = new ShaderPass({ uniforms:{ tDiffuse:{value:null}, tDepth:{value:null}, uTexel:{value:new THREE.Vector2()}, uNear:{value:camera.near}, uFar:{value:camera.far}, uInk:{value:1}, uKuw:{value:1}, uInkCol:{value:new THREE.Color(0.16,0.15,0.19)} },
    vertexShader:`varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
    fragmentShader:`uniform sampler2D tDiffuse,tDepth; uniform vec2 uTexel; uniform float uNear,uFar,uInk,uKuw; uniform vec3 uInkCol; varying vec2 vUv;
      float lin(float d){ float z=d*2.-1.; return 2.*uNear*uFar/(uFar+uNear-z*(uFar-uNear)); }
      vec3 kuwahara(vec2 uv){ vec3 best=vec3(0); float bv=1e9;
        for(int q=0;q<4;q++){ vec2 s=vec2((q&1)==0?-1.:1.,(q&2)==0?-1.:1.); vec3 sum=vec3(0),sq=vec3(0);
          for(int j=0;j<=2;j++) for(int i=0;i<=2;i++){ vec3 c=texture2D(tDiffuse,uv+vec2(i,j)*s*uTexel*${K.radius.toFixed(2)}).rgb; c=c/(1.+c); sum+=c; sq+=c*c; }
          vec3 m=sum/9.; float v=dot(sq/9.-m*m,vec3(.299,.587,.114)); if(v<bv){ bv=v; best=m; } }
        return best/max(1.-best,vec3(.04)); }
      void main(){ float d=texture2D(tDepth,vUv).r; vec3 c=texture2D(tDiffuse,vUv).rgb; if(d>=.99999){ gl_FragColor=vec4(c,1.); return; }
        float z=lin(d);
        if(uKuw>.5) c=mix(c,kuwahara(vUv),smoothstep(${K.in0.toFixed(1)},${K.in1.toFixed(1)},z)*(1.-smoothstep(${K.out0.toFixed(1)},${K.out1.toFixed(1)},z)));
        if(uInk>.5){ float dz=0.; vec2 o[4]; o[0]=vec2(1,0); o[1]=vec2(-1,0); o[2]=vec2(0,1); o[3]=vec2(0,-1);
          for(int k=0;k<4;k++){ float zn=lin(texture2D(tDepth,vUv+o[k]*uTexel*1.3).r); dz=max(dz,(zn-z)/max(z,1.)); }
          float ink=smoothstep(${I.lo.toFixed(3)},${I.hi.toFixed(3)},dz)*smoothstep(${I.far.toFixed(1)},${I.near.toFixed(1)},z); c=mix(c,c*uInkCol,ink*${I.amount.toFixed(2)}); }
        gl_FragColor=vec4(c,1.); }` }, 'tNone');
  paint.uniforms.tDiffuse.value=depthRT.texture; paint.uniforms.tDepth.value=depthRT.depthTexture; composer.addPass(paint);
  const bloom = new UnrealBloomPass(new THREE.Vector2(innerWidth,innerHeight), ...o.bloom); composer.addPass(bloom);
  const grade = new ShaderPass({ uniforms:{ tDiffuse:{value:null}, uVig:{value:o.vignette}, uTint:{value:new THREE.Color(1,1,1)}, uSat:{value:1} },
    vertexShader:`varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
    fragmentShader:`uniform sampler2D tDiffuse; uniform float uVig,uSat; uniform vec3 uTint; varying vec2 vUv; void main(){ vec4 c=texture2D(tDiffuse,vUv);
      float l=dot(c.rgb,vec3(.299,.587,.114)); c.rgb=mix(vec3(l),c.rgb,uSat)*uTint; float v=1.-pow(clamp(length(vUv-.5)*1.15,0.,1.),2.4)*uVig; gl_FragColor=vec4(c.rgb*v,c.a); }` });
  composer.addPass(new OutputPass()); composer.addPass(grade);
  const fx = { ink:true, kuw:true, bloom:true, shadow:true, sph:true };
  const sphTargets = [];
  function setFx(k, v){ fx[k] = v ?? !fx[k];
    paint.uniforms.uInk.value=fx.ink?1:0; paint.uniforms.uKuw.value=fx.kuw?1:0; bloom.enabled=fx.bloom;
    if (k==='shadow'){ renderer.shadowMap.enabled=fx.shadow; scene.traverse(m=>{ if (m.material) [].concat(m.material).forEach(x=>x.needsUpdate=true); }); }
    for (const u of sphTargets) u.value = fx.sph?1:0; }
  function resize(){ renderer.setSize(innerWidth,innerHeight); composer.setSize(innerWidth,innerHeight); camera.aspect=innerWidth/innerHeight; camera.updateProjectionMatrix();
    const pr=renderer.getPixelRatio(); paint.uniforms.uTexel.value.set(1/(innerWidth*pr),1/(innerHeight*pr)); }
  addEventListener('resize', resize); resize();
  const timeUniforms = [];
  const P = { THREE, renderer, scene, camera, sun, hemi, sunDir, composer, paint, bloom, grade, fx, setFx, setTime, resize, sphTargets, timeUniforms,
    get preset(){ return preset; },
    followShadow(pos, dist=120){ sun.position.copy(pos).addScaledVector(sunDir, dist); sun.target.position.copy(pos); },
    tick(t){ for (const u of timeUniforms) u.value=t; },
    render(){ composer.render(); window.__frames=(window.__frames||0)+1; } };
  setTime(o.time);
  return P;
}

// 360° 远山剪影：一圈圈噪声山脊，颜色预先混好空气透视（远蓝近绿）
export function ridges(P, rings=[[620,120,0x8fa6bd,3],[470,80,0x7f9a8a,8]]){
  for (const [rad,hgt,col,seed] of rings){ const N=256, pos=[], idx=[];
    for (let i=0;i<=N;i++){ const a=i/N*Math.PI*2, h=hgt*(0.35+0.65*fbm(Math.cos(a)*3+seed, Math.sin(a)*3+seed, 5));
      pos.push(Math.cos(a)*rad,-40,Math.sin(a)*rad, Math.cos(a)*rad,h,Math.sin(a)*rad); if (i<N) idx.push(i*2,i*2+1,i*2+2, i*2+1,i*2+3,i*2+2); }
    const g=new THREE.BufferGeometry(); g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3)); g.setIndex(idx);
    const m=new THREE.Mesh(g,new THREE.MeshBasicMaterial({ color:col, fog:false, side:THREE.DoubleSide })); m.renderOrder=-5; P.scene.add(m); }
}

// ---------- 三阶卡通色带 ----------
let _ramp=null;
export function toonRamp(levels=[105,175,255]){ if (_ramp && levels.join()==='105,175,255') return _ramp;
  const d=new Uint8Array(levels.flatMap(v=>[v,v,v,255])); const t=new THREE.DataTexture(d,levels.length,1); t.minFilter=t.magFilter=THREE.NearestFilter; t.needsUpdate=true;
  if (levels.join()==='105,175,255') _ramp=t; return t; }
export const toon = (params={}) => new THREE.MeshToonMaterial({ gradientMap:toonRamp(), ...params });

// ---------- 程序化 PBR 贴图：逐像素回调 → 反照率 + Sobel 法线 + 粗糙度 ----------
// sample(u,v,x,y) 返回 { c:[r,g,b] (0..1, sRGB), h:高度, r:粗糙度 }
export function pbrTexture({ w=256, h=256, sample, normal=1.2 }){
  const height=new Float32Array(w*h), mk=()=>{ const c=document.createElement('canvas'); c.width=w; c.height=h; return c; };
  const alb=mk(), rough=mk(), nc=mk(), ia=alb.getContext('2d').createImageData(w,h), ir=rough.getContext('2d').createImageData(w,h), inn=nc.getContext('2d').createImageData(w,h);
  for (let y=0;y<h;y++) for (let x=0;x<w;x++){ const s=sample(x/w,y/h,x,y), k=(y*w+x)*4; height[y*w+x]=s.h??0;
    ia.data[k]=clamp(s.c[0],0,1)*255; ia.data[k+1]=clamp(s.c[1],0,1)*255; ia.data[k+2]=clamp(s.c[2],0,1)*255; ia.data[k+3]=255;
    ir.data[k]=ir.data[k+1]=ir.data[k+2]=clamp(s.r??0.9,0,1)*255; ir.data[k+3]=255; }
  const hh=(x,y)=>height[((y+h)%h)*w+((x+w)%w)], v=new THREE.Vector3();
  for (let y=0;y<h;y++) for (let x=0;x<w;x++){
    const dx=(hh(x+1,y-1)+2*hh(x+1,y)+hh(x+1,y+1))-(hh(x-1,y-1)+2*hh(x-1,y)+hh(x-1,y+1)), dy=(hh(x-1,y+1)+2*hh(x,y+1)+hh(x+1,y+1))-(hh(x-1,y-1)+2*hh(x,y-1)+hh(x+1,y-1));
    v.set(-dx*normal,-dy*normal,1).normalize(); const k=(y*w+x)*4; inn.data[k]=(v.x*.5+.5)*255; inn.data[k+1]=(v.y*.5+.5)*255; inn.data[k+2]=(v.z*.5+.5)*255; inn.data[k+3]=255; }
  alb.getContext('2d').putImageData(ia,0,0); rough.getContext('2d').putImageData(ir,0,0); nc.getContext('2d').putImageData(inn,0,0);
  const t=(c,srgb)=>{ const x=new THREE.CanvasTexture(c); x.wrapS=x.wrapT=THREE.RepeatWrapping; x.anisotropy=8; if (srgb) x.colorSpace=THREE.SRGBColorSpace; return x; };
  return { map:t(alb,true), normalMap:t(nc,false), roughnessMap:t(rough,false) };
}

// ---------- 路径：样条 + 每米采样 + 空间哈希找最近点 ----------
export function makePath(ctrl, { closed=true, heightAt=null }={}){
  const curve=new THREE.CatmullRomCurve3(ctrl, closed, 'catmullrom', 0.5), LEN=curve.getLength(), NS=Math.round(LEN), pts=curve.getSpacedPoints(NS);
  if (heightAt) pts.forEach((p,i)=>p.y=heightAt(i/NS, p));
  const tan=i=>curve.getTangentAt(((i%NS)+NS)%NS/NS), BUCK=12, buckets=new Map();
  pts.forEach((p,i)=>{ if (i===NS && closed) return; const k=`${Math.floor(p.x/BUCK)},${Math.floor(p.z/BUCK)}`; (buckets.get(k)||buckets.set(k,[]).get(k)).push(i); });
  function nearest(x,z){ const bx=Math.floor(x/BUCK), bz=Math.floor(z/BUCK); let best=-1, bd=1e9, found=-1;
    for (let r=0; r<60 && (found<0 || r<=found+1); r++) for (let i=-r;i<=r;i++) for (let j=-r;j<=r;j++){ if (Math.max(Math.abs(i),Math.abs(j))!==r) continue;
      const l=buckets.get(`${bx+i},${bz+j}`); if (!l) continue; for (const k of l){ const p=pts[k], d=(p.x-x)**2+(p.z-z)**2; if (d<bd){ bd=d; best=k; } if (found<0) found=r; } }
    return best<0 ? { i:0, d:999, y:0 } : { i:best, d:Math.sqrt(bd), y:pts[best].y }; }
  return { curve, LEN, NS, pts, tan, nearest, closed, at:i=>pts[((i%NS)+NS)%NS], side:i=>{ const t=tan(i); return new THREE.Vector3(-t.z,0,t.x).normalize(); } };
}
// 沿路径的条带网格（路、河、铁轨）。注意绕序：法线朝上，否则整条被背面剔除
export function ribbon(path, width, material, { lift=0.04, uvPerMeter=0.25 }={}){
  const pos=[], uv=[], idx=[], n=path.closed?path.NS:path.NS;
  for (let i=0;i<=n;i++){ const p=path.pts[i%(path.NS+(path.closed?0:1))], s=path.side(i);
    for (const k of [-1,1]){ pos.push(p.x+s.x*k*width/2, p.y+lift, p.z+s.z*k*width/2); uv.push(k<0?0:1, i/width*uvPerMeter); }
    if (i<n) idx.push(i*2,i*2+1,i*2+2, i*2+1,i*2+3,i*2+2); }
  const g=new THREE.BufferGeometry(); g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3)); g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2)); g.setIndex(idx); g.computeVertexNormals();
  const m=new THREE.Mesh(g,material); m.receiveShadow=true; return m;
}
// 高度场地形：顶点色（sRGB 写入！否则整体发白）
export function heightField({ size=760, segs=260, height, color }){
  const g=new THREE.PlaneGeometry(size,size,segs,segs); g.rotateX(-Math.PI/2); const p=g.attributes.position, col=new Float32Array(p.count*3), c=new THREE.Color();
  for (let i=0;i<p.count;i++){ const x=p.getX(i), z=p.getZ(i), y=height(x,z); p.setY(i,y); const rgb=color(x,z,y); c.setRGB(rgb[0],rgb[1],rgb[2],THREE.SRGBColorSpace); col.set([c.r,c.g,c.b],i*3); }
  g.setAttribute('color',new THREE.BufferAttribute(col,3)); g.computeVertexNormals();
  const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial({ vertexColors:true, roughness:0.95, metalness:0 })); m.receiveShadow=true; return m;
}

// ---------- 彩绘树：球面法线叶卡 + 三阶色带 + 风 ----------
// kind: broad 阔叶 | pine 松 | dead 枯树（只有枝干）| bush 灌木
export function leafTex(seed, kind){ const S=128; return canvasTex(S,S,(g)=>{ const r=rng(seed);
  for (let i=0;i<(kind==='pine'?60:46);i++){ const a=r()*Math.PI*2, d=Math.sqrt(r())*S*0.38; g.save(); g.translate(S/2+Math.cos(a)*d, S/2+Math.sin(a)*d); g.rotate(kind==='pine'? -Math.PI/2+(r()-0.5)*0.8 : r()*6.28);
    const v=190+r()*65|0; g.fillStyle=`rgb(${v},${v},${v})`; g.beginPath(); if (kind==='pine') g.ellipse(0,0,10+r()*6,1.8,0,0,7); else g.ellipse(0,0,6+r()*5,3+r()*2.5,0,0,7); g.fill(); g.restore(); } }); }
export function treeGeo(kind, seed, { blobs=null, cards=null, cardSize=1.25 }={}){
  const r=rng(seed);
  const B = blobs || (kind==='pine' ? Array.from({length:6},(_,i)=>[0,2.2+i*1.25,0,2.4-i*0.33])
          : kind==='bush' ? Array.from({length:3},()=>[(r()-0.5)*1.4,0.8+r()*0.4,(r()-0.5)*1.4,0.9+r()*0.4])
          : Array.from({length:5},()=>[(r()-0.5)*2.6,4.2+r()*2.2,(r()-0.5)*2.6,1.8+r()*0.9]));
  const pos=[], nor=[], uv=[], idx=[], sphN=[];
  for (const [bx,by,bz,br] of B){ const nC = cards || (kind==='pine'?26:34);
    for (let c=0;c<nC;c++){ let dx,dy,dz; do{ dx=r()*2-1; dy=r()*2-1; dz=r()*2-1; } while(dx*dx+dy*dy+dz*dz>1);
      const l=Math.hypot(dx,dy,dz)||1, sh=0.55+0.45*Math.cbrt(l), cx=bx+dx/l*br*sh, cy=by+dy/l*br*sh*(kind==='pine'?0.45:0.85), cz=bz+dz/l*br*sh;
      const n=new THREE.Vector3(dx/l, dy/l*0.8+0.3, dz/l).normalize();           // 关键：法线 = 叶卡中心 - 叶团球心
      const q=new THREE.Quaternion().setFromEuler(new THREE.Euler(r()*6.28,r()*6.28,r()*6.28)), sz=cardSize*(kind==='pine'?1.04:1)*(0.8+r()*0.5), base=pos.length/3;
      for (const [ox,oy,u,v] of [[-1,-1,0,0],[1,-1,1,0],[1,1,1,1],[-1,1,0,1]]){ const o=new THREE.Vector3(ox*sz,oy*sz,0).applyQuaternion(q);
        pos.push(cx+o.x,cy+o.y,cz+o.z); uv.push(u,v); sphN.push(n.x,n.y,n.z); const fn=new THREE.Vector3(0,0,1).applyQuaternion(q); nor.push(fn.x,fn.y,fn.z); }
      idx.push(base,base+1,base+2, base,base+2,base+3); } }
  const g=new THREE.BufferGeometry(); g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3)); g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
  g.setAttribute('normal',new THREE.Float32BufferAttribute(sphN,3)); g.setAttribute('flatNormal',new THREE.Float32BufferAttribute(nor,3)); g.setIndex(idx); return g;
}
// 枯树：递归枝干（合并成一个几何体）
export function deadTreeGeo(seed, { height=5.5, depth=3 }={}){
  const r=rng(seed), parts=[];
  function branch(base, dir, len, rad, d){ const end=base.clone().addScaledVector(dir,len);
    const g=new THREE.CylinderGeometry(rad*0.62, rad, len, 6, 1); g.translate(0,len/2,0); g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0,1,0),dir)); g.translate(base.x,base.y,base.z); parts.push(g);
    if (d>0){ const n=d===depth?3:2; for (let k=0;k<n;k++){ const nd=dir.clone().add(new THREE.Vector3((r()-0.5)*1.6,0.2+r()*0.5,(r()-0.5)*1.6)).normalize(); branch(end, nd, len*(0.55+r()*0.2), rad*0.62, d-1); } } }
  branch(new THREE.Vector3(), new THREE.Vector3((r()-0.5)*0.15,1,(r()-0.5)*0.15).normalize(), height*0.5, 0.3, depth);
  return mergeGeometries(parts.map(g=>g.toNonIndexed ? g.toNonIndexed() : g));
}
// 种树：kinds=[{kind,seed,color,trunk?}], list[k] = [[x,y,z,scale,angle],...]
export function plantTrees(P, kinds, lists){
  const out={ leaves:[], meshes:[] }, m4=new THREE.Matrix4(), q=new THREE.Quaternion(), up=new THREE.Vector3(0,1,0), col=new THREE.Color(), r=rng(5);
  const sphU={ value: P.fx.sph?1:0 }, timeU={ value:0 }; P.sphTargets.push(sphU); P.timeUniforms.push(timeU);
  kinds.forEach((K,ki)=>{ const list=lists[ki]; if (!list || !list.length) return;
    if (K.kind==='dead'){ const im=new THREE.InstancedMesh(deadTreeGeo(K.seed), toon({ color:K.color??0x4a3a30 }), list.length);
      list.forEach(([x,y,z,s,a],i)=>im.setMatrixAt(i, m4.compose(new THREE.Vector3(x,y-0.2,z), q.setFromAxisAngle(up,a), new THREE.Vector3(s,s,s)))); im.castShadow=im.receiveShadow=true; P.scene.add(im); out.meshes.push(im); return; }
    const g=treeGeo(K.kind,K.seed,K), map=leafTex(K.seed,K.kind);
    const mat=new THREE.MeshToonMaterial({ color:K.color, map, alphaTest:0.5, side:THREE.DoubleSide, gradientMap:toonRamp() });
    mat.onBeforeCompile=sh=>{ sh.uniforms.uSph=sphU; sh.uniforms.uTime=timeU;
      sh.vertexShader=sh.vertexShader.replace('#include <common>','#include <common>\nattribute vec3 flatNormal; uniform float uSph; uniform float uTime;')
        .replace('#include <beginnormal_vertex>','#include <beginnormal_vertex>\nobjectNormal = normalize(mix(flatNormal, normal, uSph));')
        .replace('#include <begin_vertex>','#include <begin_vertex>\nfloat sw = sin(uTime*1.4 + instanceMatrix[3].x*0.13 + instanceMatrix[3].z*0.1)*0.05*position.y*0.15; transformed.x += sw; transformed.z += sw*0.6;'); };
    const leaves=new THREE.InstancedMesh(g,mat,list.length); leaves.customDepthMaterial=new THREE.MeshDepthMaterial({ depthPacking:THREE.RGBADepthPacking, map, alphaTest:0.5 });
    const tg = K.kind==='pine' ? new THREE.CylinderGeometry(0.12,0.32,8,7).translate(0,4,0) : K.kind==='bush' ? null : new THREE.CylinderGeometry(0.16,0.34,5.4,7).translate(0,2.7,0);
    const trunk = tg && new THREE.InstancedMesh(tg, toon({ color:K.trunk ?? (K.kind==='pine'?0x4a3426:0x6a5040) }), list.length);
    list.forEach(([x,y,z,s,a],i)=>{ m4.compose(new THREE.Vector3(x,y-0.2,z), q.setFromAxisAngle(up,a), new THREE.Vector3(s,s,s)); leaves.setMatrixAt(i,m4); trunk&&trunk.setMatrixAt(i,m4); leaves.setColorAt(i,col.setHSL(0,0,0.85+r()*0.3)); });
    leaves.castShadow=leaves.receiveShadow=true; P.scene.add(leaves); out.leaves.push(leaves); if (trunk){ trunk.castShadow=trunk.receiveShadow=true; P.scene.add(trunk); out.meshes.push(trunk); } });
  return out;
}
// 草丛（法线强制朝上，避免纸片感）+ 小花
export function grassTufts(P, points, { color=0x6d8f3c, flower=0x9a7be0, flowerGlow=0x2a1650, flowerRatio=0.16, seed=31, height=0.7 }={}){
  const blade=new THREE.PlaneGeometry(0.09,height,1,3).translate(0,height/2,0); { const p=blade.attributes.position; for (let i=0;i<p.count;i++){ const y=p.getY(i); p.setX(i,p.getX(i)*(1-y/(height*1.07))); p.setZ(i,y*y*0.3); } }
  const tuft=mergeGeometries([0,1,2,3,4].map(k=>blade.clone().rotateY(k*1.26).translate(Math.sin(k*2.1)*0.12,0,Math.cos(k*1.7)*0.12)));
  const timeU={value:0}; P.timeUniforms.push(timeU);
  const gm=new THREE.MeshToonMaterial({ color, side:THREE.DoubleSide, gradientMap:toonRamp() });
  gm.onBeforeCompile=sh=>{ sh.uniforms.uTime=timeU; sh.vertexShader=sh.vertexShader.replace('#include <common>','#include <common>\nuniform float uTime;')
    .replace('#include <beginnormal_vertex>','vec3 objectNormal = vec3(0.,1.,0.);')
    .replace('#include <begin_vertex>','#include <begin_vertex>\ntransformed.x += sin(uTime*2.2 + instanceMatrix[3].x*0.4 + instanceMatrix[3].z*0.3)*0.12*position.y;'); };
  const fm=new THREE.MeshToonMaterial({ color:flower, emissive:flowerGlow, gradientMap:toonRamp() }), fg=new THREE.IcosahedronGeometry(0.09,0).translate(0,height*0.8,0);
  const r=rng(seed), G=[], F=[]; for (const p of points) (r()<flowerRatio?F:G).push(p);
  const m4=new THREE.Matrix4(), q=new THREE.Quaternion(), up=new THREE.Vector3(0,1,0);
  for (const [list,geo,mat] of [[G,tuft,gm],[F,fg,fm]]){ if (!list.length) continue; const im=new THREE.InstancedMesh(geo,mat,list.length);
    list.forEach(([x,y,z,s,a],i)=>im.setMatrixAt(i, m4.compose(new THREE.Vector3(x,y,z), q.setFromAxisAngle(up,a), new THREE.Vector3(s,s,s)))); im.receiveShadow=true; P.scene.add(im); }
}
// 实例化任意几何体（石头、残骸、栅栏柱）
export function scatter(P, geo, mat, list, { cast=true }={}){ const im=new THREE.InstancedMesh(geo,mat,list.length), m4=new THREE.Matrix4(), q=new THREE.Quaternion(), e=new THREE.Euler();
  list.forEach(([x,y,z,s,a,sx,sy,sz],i)=>im.setMatrixAt(i, m4.compose(new THREE.Vector3(x,y,z), q.setFromEuler(e.set(0,a||0,0)), new THREE.Vector3(s*(sx??1),s*(sy??1),s*(sz??1)))));
  im.castShadow=cast; im.receiveShadow=true; P.scene.add(im); return im; }

// ---------- 载具建模助手（从拉力车总结）----------
// 1) 车身 = 侧面轮廓挤出 + 倒角；轮廓点 [z前后, y高]，挤出方向是车宽 x
export function profileBody(points, width, material, { bevel=0.08 }={}){
  const s=new THREE.Shape(); points.forEach(([x,y],i)=> i?s.lineTo(x,y):s.moveTo(x,y)); s.closePath();
  const g=new THREE.ExtrudeGeometry(s,{ depth:width-bevel*2, bevelEnabled:bevel>0, bevelThickness:bevel, bevelSize:bevel*0.8, bevelSegments:3, curveSegments:6 });
  g.translate(0,0,-(width-bevel*2)/2); g.rotateY(-Math.PI/2); return new THREE.Mesh(g, material); }
// 2) 斜面贴片：沿轮廓上两点 (z0,y0)-(z1,y1) 贴一块板（挡风玻璃、发动机盖条纹）
export function slopePanel(z0,y0,z1,y1,width,material,{ inset=0.86, lift=0.075, thick=0.02 }={}){
  const len=Math.hypot(z1-z0,y1-y0), m=new THREE.Mesh(new THREE.BoxGeometry(width,thick,len*inset),material);
  m.position.set(0,(y0+y1)/2+lift,(z0+z1)/2); m.rotation.x=-Math.atan2(y1-y0,z1-z0); return m; }
// 3) 车轮：轮胎 + 轮辋 + 辐条 + 卡钳；返回 { pivot(转向), spin(滚动) }
export function wheel({ r=0.36, w=0.3, spokes=12, side=1, tire=0x18191b, rim=0xd9dadc, caliper=0xd23a2a, hubcap=false }={}){
  const pivot=new THREE.Group(), spin=new THREE.Group(); pivot.add(spin);
  const rimM=new THREE.MeshStandardMaterial({ color:rim, roughness:0.28, metalness:0.9 });
  spin.add(new THREE.Mesh(new THREE.CylinderGeometry(r,r,w,28).rotateZ(Math.PI/2), new THREE.MeshStandardMaterial({ color:tire, roughness:0.92 })));
  const tread=new THREE.Mesh(new THREE.TorusGeometry(r*0.98,w*0.12,4,28).rotateY(Math.PI/2), new THREE.MeshStandardMaterial({ color:tire, roughness:1 })); spin.add(tread);
  if (hubcap){ const hc=new THREE.Mesh(new THREE.CylinderGeometry(r*0.62,r*0.66,0.04,20).rotateZ(Math.PI/2), rimM); hc.position.x=side*w*0.47; spin.add(hc); }
  else { const ring=new THREE.Mesh(new THREE.TorusGeometry(r*0.7,0.025,6,24).rotateY(Math.PI/2), rimM); ring.position.x=side*w*0.43; spin.add(ring);
    for (let k=0;k<spokes;k++){ const sp=new THREE.Mesh(new THREE.BoxGeometry(0.02,r*0.66,0.035), rimM); sp.position.set(side*w*0.45, Math.cos(k/spokes*6.28)*r*0.36, Math.sin(k/spokes*6.28)*r*0.36); sp.rotation.x=-k/spokes*6.28; spin.add(sp); } }
  const hub=new THREE.Mesh(new THREE.CylinderGeometry(0.07,0.07,0.06,12).rotateZ(Math.PI/2), rimM); hub.position.x=side*w*0.47; spin.add(hub);
  if (caliper!==null){ const c=new THREE.Mesh(new THREE.BoxGeometry(0.06,r*0.44,r*0.33), new THREE.MeshStandardMaterial({ color:caliper, roughness:0.4 })); c.position.set(side*w*0.33,r*0.36,r*0.22); pivot.add(c); }
  return { pivot, spin, r };
}
export const mats = {
  paint:(color,o={})=>new THREE.MeshPhysicalMaterial({ color, roughness:0.42, metalness:0.1, clearcoat:0.8, clearcoatRoughness:0.2, envMapIntensity:0.8, ...o }),
  glass:()=>new THREE.MeshStandardMaterial({ color:0x0b1016, roughness:0.12, metalness:0, envMapIntensity:0.6 }),
  dark:()=>new THREE.MeshStandardMaterial({ color:0x1a1c1f, roughness:0.7 }),
  chrome:()=>new THREE.MeshStandardMaterial({ color:0xcfd3d6, roughness:0.2, metalness:1 }),
  lamp:(c=0xfff0c8,i=1.2)=>new THREE.MeshStandardMaterial({ color:0xfff4d6, emissive:c, emissiveIntensity:i }),
  rust:(seed=3)=>new THREE.MeshStandardMaterial({ map:canvasTex(256,256,(g,w,h)=>{ const r=rng(seed); g.fillStyle='#6a5444'; g.fillRect(0,0,w,h);
      for (let i=0;i<500;i++){ g.fillStyle=['#7a4a2a','#8a5a32','#4a3a30','#9a6a3a','#5a4a3e'][r()*5|0]; g.globalAlpha=0.3+r()*0.5; g.beginPath(); g.ellipse(r()*w,r()*h,2+r()*12,2+r()*8,r()*3,0,7); g.fill(); } }), roughness:0.85, metalness:0.3 }),
};

// ---------- 街机载具：自行车模型 + 侧滑 + 手刹（适用于汽车/房车/卡车，调参即可）----------
export function createDriver(o={}){
  const c=Object.assign({ accel:8.5, boost:14, brake:16, drag:0.04, roll:0.6, wheelbase:2.6, steerMax:0.55, steerFade:0.035, maxReverse:6, pitchK:0.006, rollK:0.004, hand:1.45 }, o);
  const st={ x:0, z:0, yaw:0, v:0, vlat:0, yawRate:0, steer:0, pitch:0, roll:0, acc:0 };
  function step(dt, inp, grip=1){ const thr=inp.throttle||0, brk=inp.brake||0, str=inp.steer||0, hand=inp.hand?1:0;
    st.steer += (str*c.steerMax/(1+st.v*c.steerFade) - st.steer)*Math.min(1,dt*8);
    const acc = thr*(inp.boost?c.boost:c.accel) - brk*(st.v>0?c.brake:5) - st.v*c.drag*(2-grip) - Math.sign(st.v)*c.roll; st.acc=acc;
    st.v = Math.max(-c.maxReverse, st.v+acc*dt); if (Math.abs(st.v)<0.05 && !thr) st.v=0;
    const target=st.v/c.wheelbase*Math.tan(st.steer);
    st.yawRate += (target*(hand?c.hand:1) - st.yawRate)*Math.min(1, dt*(hand?3:7)*grip); st.yaw += st.yawRate*dt;
    st.vlat += (-st.yawRate*st.v*0.09*(hand?2.2:1) - st.vlat)*Math.min(1, dt*(hand?1.2:4)*grip);
    const fx=Math.sin(st.yaw), fz=Math.cos(st.yaw); st.x += (fx*st.v+fz*st.vlat)*dt; st.z += (fz*st.v-fx*st.vlat)*dt;
    st.pitch += (-acc*c.pitchK - st.pitch)*Math.min(1,dt*6); st.roll += (st.yawRate*st.v*c.rollK - st.roll)*Math.min(1,dt*6); }
  // 四点贴地：前后左右采样地面高度 → 位置 + 俯仰 + 侧倾
  function place(obj, groundAt, { halfLen=1.4, halfWid=0.8, body=null, wheels=[], lift=0.02 }={}){
    const fx=Math.sin(st.yaw), fz=Math.cos(st.yaw), rx=fz, rz=-fx;
    const hF=groundAt(st.x+fx*halfLen,st.z+fz*halfLen), hB=groundAt(st.x-fx*halfLen,st.z-fz*halfLen), hL=groundAt(st.x-rx*halfWid,st.z-rz*halfWid), hR=groundAt(st.x+rx*halfWid,st.z+rz*halfWid);
    obj.position.set(st.x,(hF+hB+hL+hR)/4+lift,st.z); obj.rotation.set(0,0,0); obj.rotateY(st.yaw); obj.rotateX(-Math.atan2(hF-hB,halfLen*2)); obj.rotateZ(Math.atan2(hR-hL,halfWid*2));
    if (body) body.rotation.set(st.pitch,0,st.roll);
    for (const w of wheels){ w.spin.rotation.x += st.v*0.016/w.r; if (w.front) w.pivot.rotation.y=st.steer; } }
  // 自动驾驶：看前方 look 米的路径点
  function autopilot(path, cruise=24){ const n=path.nearest(st.x,st.z), p=path.at(n.i+Math.round(12+st.v*0.6)); let a=Math.atan2(p.x-st.x,p.z-st.z)-st.yaw; a=Math.atan2(Math.sin(a),Math.cos(a));
    return { steer:clamp(a*2.2,-1,1), throttle: st.v<cruise-Math.abs(a)*30?1:0, brake: st.v>cruise+4-Math.abs(a)*30?0.6:0 }; }
  return { st, cfg:c, step, place, autopilot };
}
// 追尾相机（chase）/ 引擎盖（hood）/ 环绕展示（orbit）
export function chaseCam(P, { back=7.2, up=2.6, ahead=3, lookUp=1.1, speedBack=0.05, fov=58, fovSpeed=0.18, groundAt=null }={}){
  const pos=new THREE.Vector3(), look=new THREE.Vector3(); let init=false;
  return { mode:'chase', update(dt, target, yaw, v=0, snap=false, o={}){ const fx=Math.sin(yaw), fz=Math.cos(yaw), p=target; let want, lk;
    if (this.mode==='orbit'){ const a=(o.yaw??2.3)+yaw, d=o.dist??7.5; want=new THREE.Vector3(p.x+Math.sin(a)*d, p.y+(o.h??1.9), p.z+Math.cos(a)*d); lk=p.clone().add(new THREE.Vector3(0,o.lookH??0.75,0)); }
    else if (this.mode==='hood'){ want=new THREE.Vector3(p.x+fx*0.4,p.y+(o.hoodH??1.55),p.z+fz*0.4); lk=new THREE.Vector3(p.x+fx*20,p.y+1,p.z+fz*20); }
    else { const b=back+v*speedBack; want=new THREE.Vector3(p.x-fx*b,p.y+up,p.z-fz*b); lk=new THREE.Vector3(p.x+fx*ahead,p.y+lookUp,p.z+fz*ahead); if (groundAt) want.y=Math.max(want.y, groundAt(want.x,want.z)+1.2); }
    const k=(snap||!init)?1:1-Math.exp(-dt*(this.mode==='hood'?30:6)); init=true; pos.lerp(want,k); look.lerp(lk,k);
    P.camera.position.copy(pos); P.camera.lookAt(look); P.camera.fov=(this.mode==='hood'?70:fov)+Math.min(10,Math.abs(v)*fovSpeed); P.camera.updateProjectionMatrix(); } };
}
// 效果开关面板（数字键）
export function fxKeys(P, el, labels={ ink:'深度描边', kuw:'中景油画笔触', bloom:'HDR 泛光', shadow:'阴影贴图', sph:'球面法线树冠' }){
  const keys=Object.keys(labels); const draw=()=>{ el.innerHTML=keys.map((k,i)=>`<div class="${P.fx[k]?'':'off'}">${i+1} ${labels[k]}</div>`).join(''); };
  addEventListener('keydown',e=>{ const i=+e.key-1; if (i>=0 && i<keys.length && e.code.startsWith('Digit')){ P.setFx(keys[i]); draw(); } });
  const Q=new URLSearchParams(location.search); for (const k of keys) if (Q.get(k)==='0') P.setFx(k,false); draw(); return draw;
}

// ---------- 外部模型（Blender 等导出的 GLB）----------
// 资源地址：页面可以在 window.__ASSETS 里放 data: URL（inline_kit.py 打单文件时会自动生成），否则按相对路径加载
export const assetURL = (name) => (window.__ASSETS && window.__ASSETS[name]) || name;
export function loadGLB(name){ return new Promise((ok, bad) => new GLTFLoader().load(assetURL(name), g => ok(g), undefined, bad)); }
// 把 GLB 变成可驾驶的载具：名字以 wheelPrefix 开头的节点当车轮（原点要在轮心），其余是车身。
// 返回 { car, body, wheels }，直接交给 createDriver().place()。frontNames 里的车轮会转向。
export function vehicleFromGLB(gltf, { wheelPrefix='wheel_', frontNames=[], envIntensity=0.8, cast=true }={}){
  const car=new THREE.Group(), body=new THREE.Group(); car.add(body); const wheels=[]; const src=gltf.scene;
  src.traverse(o=>{ if (o.isMesh){ o.castShadow=cast; o.receiveShadow=true; [].concat(o.material).forEach(m=>{ m.envMapIntensity=envIntensity; }); } });
  for (const o of [...src.children]){
    if (o.name.startsWith(wheelPrefix)){ const pivot=new THREE.Group(), spin=new THREE.Group(); pivot.position.copy(o.position); o.position.set(0,0,0); spin.add(o); pivot.add(spin); car.add(pivot);
      const bb=new THREE.Box3().setFromObject(o); wheels.push({ pivot, spin, r:(bb.max.y-bb.min.y)/2, front: frontNames.includes(o.name) }); }
    else body.add(o); }
  return { car, body, wheels };
}
