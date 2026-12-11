---
name: gameforge-3d-painted
description: Build a hand-painted-looking 3D web scene with three.js — ink outlines, painterly mid-ground, toon-banded trees, wet PBR roads, HDR bloom, shadows, a driveable vehicle — from the gameforge painted kit (gameforge/kits/three/painted.js). Use for outdoor driving, road-trip, open-field or third-person web games that should look illustrated rather than realistic, any camera.
---

# 彩绘 3D（painted 工具包）

来源：案例研究《Hill Pass Trail》复现 v2。工具包把“好看的部分”收在 `gameforge/kits/three/painted.js`，游戏文件只写内容。
迁移验证：`case-studies/transfer/rv-wasteland/`（末路房车），只用工具包做的、和原作题材无关的场景。

## 什么时候用
- 户外、开阔、有远景和天空；第三人称、追尾、引擎盖、环绕展示等镜头都行（`chaseCam` 三种模式，或自己摆相机）。
- 想要“插画/手绘”而不是写实：描边 + 中景笔触 + 三阶色带的树。
- 有载具：拿 `profileBody / slopePanel / wheel / mats` 搭车，用 `createDriver` 开。
- 需要微缩、俯视战场、纯夜景发光等，先看 gameforge-3d-tsl。

## 页面骨架
```html
<script type="importmap">{ "imports": {
  "three": "https://cdn.jsdelivr.net/npm/three@0.187.0/build/three.module.js",
  "three/addons/": "https://cdn.jsdelivr.net/npm/three@0.187.0/examples/jsm/",
  "gfkit/painted": "<相对路径>/gameforge/kits/three/painted.js" } }</script>
<script type="module">
import { THREE, createPainted, ridges, pbrTexture, makePath, ribbon, heightField, plantTrees, grassTufts, chaseCam, createDriver, fxKeys } from 'gfkit/painted';
const P = createPainted({ time: 'day' });       // 渲染器 + 天空 + 太阳/半球光 + 后期全在里面
// …搭内容…
function frame(now){ P.tick(now/1000); P.followShadow(player.position); P.render(); requestAnimationFrame(frame); }
</script>
```

## 部件一览
| 部件 | 作用 | 常调参数 |
|---|---|---|
| `createPainted(o)` | WebGL 渲染器、风格化天穹、PMREM 环境、太阳阴影、后期链 | `time`（day/dusk/overcast/toxic 或自定义对象）、`bloom:[强度,半径,阈值]`、`ink:{near,far,amount}`、`kuw:{in0,in1,out0,out1}`、`envIntensity`、`shadowExtent` |
| `P.setTime(preset)` | 一次换天色、太阳、雾、曝光、环境贴图 | 预设字段见 `TIME_PRESETS` |
| `ridges(P, rings)` | 360° 远山剪影 | `[半径, 高度, 颜色, 种子]` |
| `pbrTexture({sample})` | 逐像素写规则 → 反照率 + Sobel 法线 + 粗糙度 | `sample(u,v,x,y)→{c,h,r}`、`normal` |
| `makePath / ribbon` | 样条路径 + 每米采样 + 最近点查询；沿路条带网格 | `heightAt`、`uvPerMeter` |
| `heightField` | 高度场地形，顶点色按 sRGB 写入 | `height(x,z)`、`color(x,z,h)` |
| `plantTrees` | 球面法线叶卡树（broad/pine/bush）和枯树（dead），带风 | kinds 的 `color/seed`、每棵 `[x,y,z,s,a]` |
| `grassTufts / scatter` | 草丛小花、任意实例化道具 | `color/flower/height` |
| `profileBody / slopePanel / wheel / mats` | 载具建模：侧轮廓挤出、斜面玻璃、轮胎轮毂卡钳、车漆/玻璃/锈 | 轮廓点 `[z,y]`（+z 朝前） |
| `createDriver` | 街机载具：自行车模型 + 侧滑 + 手刹 + 自动驾驶 + 四点贴地 | `accel/brake/wheelbase/steerMax/hand` |
| `chaseCam` | chase / hood / orbit | `back/up/ahead/fov` |
| `loadGLB / vehicleFromGLB / assetURL` | 载入 Blender 导出的 GLB；名字以 `wheel_` 开头的节点自动变成可转的车轮 |
| `fxKeys` | 数字键开关 描边/笔触/泛光/阴影/球面法线，URL `?ink=0` 同效 | — |

## 主角模型：优先用 Blender 脚本，不要在页面里拼几何体
在页面里用方块、圆柱拼的车近看有积木感。硬表面物体（车、房子、塔、武器）用 Blender 脚本建模，质量明显更好：
- 云端可以直接 `pip install bpy`（Blender 5.x 的 Python 模块版，不用装 GUI）。
- 范例：`case-studies/transfer/rv-wasteland/blender/build_rv.py`，有侧轮廓挤出 + 倒角修改器、布尔挖轮拱和窗洞、文字对象转网格做立体字、车床旋转体做轮胎和轮辋、顶点色风化，导出 GLB，用 Cycles 渲染四个角度自查。
- 约定：Blender 里 Z 向上、车头朝 -Y（导出后就是 three.js 的 +Z 朝前）；车轮单独成对象，名字用 `wheel_` 开头，原点在轮心；车身合并成一个对象，减少绘制调用。
- 页面里 `const v = vehicleFromGLB(await loadGLB('rv.glb'), { frontNames:['wheel_FL','wheel_FR'] })`，再把 `v.car / v.body / v.wheels` 交给 `createDriver().place()`。
- 页面头部写 `<meta name="gf-assets" content="rv.glb">`，`inline_kit.py` 打单文件时会把模型一起内嵌。
- 有机体（人、动物）用拼几何体或 Blender 脚本都难做好，要用 AI 生成 3D 或开源素材打底。

## 做法（按这个顺序）
1. 先定光：选一个 `time` 预设，截一张空场景图，看天色和雾对不对。
2. 地面和路：`heightField` + `makePath/ribbon` + 一张 `pbrTexture`。路面高度贴图要“平”（法线强度 ≤1，材质 `normalScale` 0.4–0.8），不然像起伏的泥浆。
3. 植被和道具：`plantTrees`、`grassTufts`、`scatter`。路边更密、远处稀疏。
4. 主角模型：用 Blender 脚本建（见上一节），先在 Blender 里渲染多角度自查，再放进场景用 orbit 模式截 3 个角度。
5. 玩法，然后 `fxKeys` 消融截图：全关一张、全开一张，确认每项都在起作用。

## 踩过的坑（迁移时又遇到的也记在这里）
- 后期必须先把场景画进“带深度纹理的 HDR 目标”，再在后期里读颜色和深度；同一张深度既当输入又当输出会黑屏。工具包已处理。
- 物理天空做环境贴图会很亮：`envIntensity` 0.1–0.15，否则整体发白。
- 顶点色要用 `setRGB(..., SRGBColorSpace)` 写入，否则发灰发白。
- 条带网格绕序反了会被背面剔除（整条路消失）。工具包的 `ribbon` 已朝上。
- three r18x 起 `PCFSoftShadowMap` 已移除，用 `PCFShadowMap`。
- 浅色大面（白车身、奶油色房车）在强太阳下亮度超过 1，会被泛光吃成一团白：把 `bloom` 阈值提到 1.2–1.4，或把颜色压暗、清漆关小。
- 地形压低 0.5、路面抬高 0.04，不然地形会从路面里扎出来。
- 页面是 ES 模块 + 相对路径导入，双击 `file://` 打不开（浏览器拦截）。要给人试玩，用 `case-studies/tools/inline_kit.py` 打成单文件。
