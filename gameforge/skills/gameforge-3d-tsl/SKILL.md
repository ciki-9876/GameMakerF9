---
name: gameforge-3d-tsl
description: Build a stylized 3D web scene on three.js WebGPU + TSL nodes (WebGL2 fallback) from the gameforge tsl-world kit — multi-layer procedural PBR ground blending, grid-field simulations written to data textures (fire, fog of war, territory, splat maps), reflective water, sphere-normal cluster trees, sprite particles, a post chain (bloom, god rays, vignette, urgency tint, grain) and switchable camera rigs (diorama miniature, MOBA top-down, orbit). Use for strategy/MOBA maps, diorama or tabletop scenes, and any web 3D game whose ground needs to react to simulation.
---

# TSL 场景（tsl-world 工具包）

来源：案例研究《Kindle》复现 v2。工具包在 `gameforge/kits/three/tsl-world.js`。
迁移验证：`case-studies/transfer/moba-map/`（三路 MOBA 地图，刀塔式镜头），只用工具包做的。

## 镜头只是参数（不是方法论本身）
`camRig(W, mode, opts)`：
- `diorama`：视角 24°、距离 74、俯角 0.62 rad、目标只跟随角色 30%。整块场景像桌上的模型。要配 `islandSides` 和径向渐变背景。
- `moba`：视角 40°、俯角约 0.98 rad（56°）、朝向固定、跟随英雄；方向键/屏幕边缘平移、滚轮在 18–40 之间缩放、空格回到英雄；`bounds` 限制平移范围。
- `orbit`：第三人称环绕。
- 镜头会带着阴影相机走（`shadowFollow`）。大地图必须这样，否则 2048 的阴影铺满全图会糊。

## 页面骨架
```html
<script type="importmap">{ "imports": {
  "three": "https://cdn.jsdelivr.net/npm/three@0.187.0/build/three.webgpu.js",
  "three/webgpu": "https://cdn.jsdelivr.net/npm/three@0.187.0/build/three.webgpu.js",
  "three/tsl": "https://cdn.jsdelivr.net/npm/three@0.187.0/build/three.tsl.js",
  "three/addons/": "https://cdn.jsdelivr.net/npm/three@0.187.0/examples/jsm/",
  "gfkit/tsl-world": "<相对路径>/gameforge/kits/three/tsl-world.js" } }</script>
<script type="module">
import { THREE, TSL, createWorld, camRig, texLib, layerColor, gridField, waterSurface, ribbonGeo, forest, spriteSystem, postChain } from 'gfkit/tsl-world';
const W = await createWorld({ fov: 40 });
const cam = camRig(W, 'moba');
const post = postChain(W, { rays: 0 });
W.renderer.setAnimationLoop(() => { cam.update(dt, hero.position); W.render(); });
</script>
```

## 部件一览
| 部件 | 作用 |
|---|---|
| `createWorld(o)` | WebGPURenderer（`?gl=1` 强制 WebGL2）、径向渐变背景、主光阴影、半球光 |
| `texLib({名字:[画法, 调色板?, 法线强度?]})` | 程序 PBR 贴图库。画法有 grass/moss/mud/pebbles/burnt/sand/cobble/soil/rock，换调色板就是另一套季节或阵营 |
| `layerColor(base, layers)` | 多层贴图按权重节点依次混合，权重可以来自噪声（`fbmNode`）、高度、网格场 |
| `gridField({N, half})` | CPU 网格场 → RGBA 数据纹理。`fill` 做静态刷图（兵线/河岸/阵营），`stamp`+`write` 做动态模拟（火场、战争迷雾）。着色器里 `F.sample()` 按世界坐标采样 |
| `waterSurface(parent, geo, o)` | 实时平面反射 + 菲涅尔 + 流动波纹 + 泡沫，几何体任意（`ribbonGeo` 做河，`widthFn` 让河宽有变化） |
| `forest(parent, list, o)` | 团簇树（球面法线叶卡），`shape:'round'|'cone'`，每棵可以单独着色，`setSph` 对照 |
| `scatter / lantern` | 实例化道具、灯 |
| `spriteSystem / particles / dotShape / flameShape` | 实例化 Sprite 粒子，外形用 TSL 写 |
| `postChain(W, o)` | 光束与光尘（`rays`，俯视时关掉）→ 泛光 → 暖调 → 暗角 → 紧迫感 → 颗粒，返回可调 uniform |
| `rimNode / fxKeys / islandSides` | 边缘光、数字键开关、漂浮岛切面（只在微缩镜头下用） |

## 做法
1. 先定镜头和比例：角色多大、一屏看多大范围。MOBA 用 64×64 的地图、角色高约 1，镜头距离 26 左右。
2. 布局用数据写（折线、点位），地形高度、刷图、植被、塔位全部从同一份布局算出来，改布局就全改了。
3. 地面：静态 `gridField` 当刷图，加 `layerColor` 多层混合，再乘动态网格场（迷雾、焦土）。
4. 模型：用几何体拼。阵营色、发光宝石用 `rimNode` 做边缘光，靠泛光出效果，点光源要省着用。
5. 截图：至少要有一张玩法中、一张全景、一张关键效果关掉的对照。

## 踩过的坑
- WebGPU 和 WebGL2 是同一份代码；云端无头浏览器只有 WebGL2，截图加 `?gl=1`。
- 地图外圈的“垫底平面”必须低于最低的地形（河床），否则所有低洼处会被盖成黑块。
- 俯视时水面反射的是天空，也就是背景节点。背景是黑色渐变时河会变成一条黑带，要给一个天色背景，水体颜色也要压暗。
- 雾的远近要跟镜头距离走（`fog.near = dist+25`），否则拉远看全图时一片黑。
- WebGL2 下一个片元着色器最多 16 张贴图：地面混合不要超过约 10 层（还要留给阴影、网格场）。
- 粒子不写 `dotShape()` 就是方块。
- 点光源在 WebGL2 下按数量算开销：一张地图控制在 6 个以内，其余用自发光加泛光。
- 页面用 ES 模块相对导入，`file://` 双击打不开。给人试玩用 `case-studies/tools/inline_kit.py` 打成单文件。
