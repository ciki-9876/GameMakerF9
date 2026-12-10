# 案例研究（试点）

把“看到好作品只能收藏”变成“拆得开、做得出、知道差在哪”。

| 文件 | 内容 |
| --- | --- |
| [METHOD.md](METHOD.md) | 方法论文稿：六步流程、两次试点评价、REA 工具评价 |
| [skill/SKILL.md](skill/SKILL.md) | 技能草案 `gameforge-case-study`（评审后再移进 `gameforge/skills/`） |
| [STUDIO_MODULE.md](STUDIO_MODULE.md) | 炉火工坊“案例研究”模块设想（链接 → 报告 → 手法 → 原型 → 图纸） |
| [hillpasstrail/](hillpasstrail/) | 案例一：开源 WebGL2 赛车《Hill Pass Trail》 |
| [kindle/](kindle/) | 案例二：网页 3D 小游戏《Kindle》 |
| [transfer/](transfer/) | 迁移测试：两套方法封装成工具包和技能（`gameforge/kits/three/`、`gameforge/skills/gameforge-3d-*`），再做末路房车和三路 MOBA 地图检验 |
| [V2.md](V2.md) | 第二版复现：补齐六项技术缺口，复刻赛车、水灵、狐狸，附学习效果自评 |

## 两个案例的核心结论

- **Hill Pass Trail**：手绘感的关键是“球面法线叶卡 + 三阶色带”，其次是按深度分区的后期（中景才做油画笔触，描边随距离淡出）。比画面更值得学的是它的工程方法：规格锁、垂直切片、踩坑清单、测试探针，专门用来防止 AI 把效果做坏。
- **Kindle**：微缩感一半来自 24° 窄视角，另一半来自“切开的漂浮岛 + 黑色径向渐变背景”。玩法核心是 96×96 火场元胞自动机，结果写进数据纹理让地面直接采样，模拟和画面共用一份数据。

## 运行原型

- 彩绘树林：直接双击 `hillpasstrail/proto/index.html`（零依赖）。
- 漂浮小岛山火：`kindle/proto/index.html` 需要联网加载 three.js（CDN），或在本目录起一个静态服务器后打开。

- 第二版：`hillpasstrail/proto-v2/`（山道拉力）、`kindle/proto-v2/`（水灵救狐），说明见 [V2.md](V2.md)。

截图用 Playwright + SwiftShader 在云端生成，见各案例的 `shots/`。
