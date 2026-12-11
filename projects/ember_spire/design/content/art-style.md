---
id: ART-STYLE
type: note
title: 美术风格：2D 像素
status: draft
module: art
generated: true
links: []
---

# 美术风格：2D 像素

新建项目时选定，是后续所有资产方案的主要依据。换风格用 art_style_set，这一页会跟着重写（「项目补充」一节保留）。

## 风格

逐像素精灵：角色 4/8 方向动画、特效序列帧、像素界面、瓦片。全部走同一份调色板（styles/ember.json，Endesga-32 色阶），光从左上来，角色外描边用最深色。

对标：Enter the Gungeon（角色、界面）/ Celeste（横版）/ Dead Cells（明暗分层）

调色板：gameforge/styles/ember.json（project.json 的 style 字段），颜色写成色阶名 ramp:level。

## 资产方案

- 先 style_show 看色阶，配方里颜色一律写 "ramp:level"，不写十六进制
- 角色 char_render（view side|top，dirs 4/8），道具 voxel_render（体素建模后输出像素图），特效 vfx_render，界面 ui_render，地牢瓦片 env_kit
- 要换整体色调时复制 styles/ember.json 改调色板，再在 project.json 的 style 指向它；一款游戏只用一份调色板
- 3D 工具（lowpoly/toon）的产出只取它的像素版（*_pixel.png），不直接放 3D 模型

## 工具与技能

- 工具：style_show、char_render、voxel_render、vfx_render、ui_render、env_kit
- 技能：gameforge-pixel-assets、gameforge-platformer（横版场景套件）

## 验收

- 每份资产的 *_check.txt 全过（在调色板内、无半透明、有描边）
- assets/ 里没有直接使用的 3D 模型或云端写实/二次元图
- 每批资产后跑 art_style_check，结果写进 assets/style_check.txt，随 QA 资产关一起看

## 项目补充

（这里写本项目自己的风格细则：主色、禁用色、参考图、角色比例等。）
