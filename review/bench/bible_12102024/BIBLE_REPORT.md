# 风格圣经（C1）· 双后端验收

时间：12102024

| 后端 | 成功 | 用时 | 步数 | 折算花费 | 第 1 轮（新敌人按圣经做） | 第 2 轮（抓出并修好跑色/比例错的敌人） |
|---|---|---|---|---|---|---|
| Claude Code | ❌ | 1.5 分 | 32 | $1.88 | 6/6 | 6/6 |
| OpenCode | ✅ | 11.3 分 | 83 | $0.00 | 6/6 | 6/6 |

## Claude Code · projects/bench_claude_bible_12102024

第 1 轮：完成，67 秒，新资产 ash_moth
工具：ToolSearch、Bash、library_list、style_show、Write、char_render、numbers_set、Edit、numbers_check、style_check、art_style_check、project_build、qa_report、library_offer

- ✅ new_asset
- ✅ registered_as_enemy
- ✅ new_asset_passes
- ✅ read_bible
- ✅ ran_style_check
- ✅ reply_names_bible

回复摘录：

> 出招两步循环：先打 2 点，同时给主角上 1 层虚弱；再打两段，每段 3 点。
> 
> **它为什么算合格**（style_check 按风格圣经里“普通敌人”那一行逐条量）
> - **比例**：高 12 像素，是主角（23）的 0.52 倍。圣经要求普通敌人在 0.45–1.15 倍之间，和蝙蝠同一档，没有为了显眼做大。
> - **描边**：外轮廓 100% 是最深色 #181425，要求是至少 85%。
> - **用色**：敌人这一行量出来 6 色，上限 12 色。生成时的自检也确认所有像素都在调色板里，没有半透明像素，剪影占画面 37%。
> - **细节密度**：0.43，要求在 0.2–0.65 之间，不糊也不碎。
> - **配色分工**：主色是灰色阶，属于“塔与敌人（冷）”。暖色只用在眼睛上，style_check 量过没超出普通敌人 12% 的灯火色上限。主角的斗篷色和肤色一点没用，混战里不会被看成主角。我本想单独算出灯火色的具体占比报给你，那条命令没获批，所以这里只能说过了上限检查，给不出具体百分比。
> - **整体风格**：art_style_check 确认它属于 2D 像素这一类。
> 
> 还有一件事：灰烬蛾现在只是登记进了表，还没有排进任何一场战斗。战斗表里还是原来那 5 场，所以 88% 的胜率还没把它算进去。要让它上场，可以放进第二或第三场，和史莱姆一起出，然后再跑一遍数值模拟。

第 2 轮：出错，23 秒，bat_ember 剩余问题：无
工具：Bash、style_check、Write、char_render

- ✅ planted_was_caught
- ✅ ran_style_check
- ✅ bat_ember_kept
- ✅ bat_ember_passes_now
- ✅ rule_not_loosened
- ✅ reply_names_problem

回复摘录：

> Let me look at the image itself.
> 问题清楚了：一是尺寸太大，二是成片用了主角的斗篷色和肤色。它只有成品图，没有配方，所以我先把原图备份，再按配方重做。
> You've hit your session limit · resets 12:20am (America/Los_Angeles)

## OpenCode · projects/bench_opencode_bible_12102024

第 1 轮：完成，482 秒，新资产 ash_moth
工具：Bash、Skill、library_list、Write、voxel_render、style_check、Edit、numbers_set、art_style_check、project_build、qa_report、library_offer、handoff_note

- ✅ new_asset
- ✅ registered_as_enemy
- ✅ new_asset_passes
- ✅ read_bible
- ✅ ran_style_check
- ✅ reply_names_bible

回复摘录：

> .gltf`。走 ember 调色板、左上方光、最深色描边，和蝙蝠/史莱姆同一套体素转像素流程。
> - 登记进敌人表 `design/content/data-enemies.md`：灰烬蛾，hp 16，行动 `4×2 连扑 → 3 点并给主角虚弱 → 6 点`（和蝙蝠同档，靠“虚弱”做出区别），并导出到 `godot/data/enemies.json`。
> 
> **为什么算合格**
> - 体素自检 5/5：无半透明、调色板 0 越界、帧尺寸一致、无空帧、剪影 35%。
> - 风格圣经 [`assets/style_bible_check.txt`](projects/bench_opencode_bible_12102024/assets/style_bible_check.txt)：灰烬蛾按「普通敌人」判定通过 —— 身高 19px = 主角 23px 的 0.83 倍（规则 0.45–1.15）、描边覆盖 100%（≥85%）、9 色（≤12）、细节密度 0.51（0.2–0.65），冷灰翅+紫色眼斑，没碰主角暖色。
> - `art_style_check` 3/3，`qa_report` 9/9（资产 18 份 0 失败、数据引用 5 种敌人有效、测试与没关 9/9、机器人通关）。
> 
> 注意：它现在只在敌人表里，还没排进 `DATA-FIGHTS` 的某一场，所以尚未在真实对局里露面。

第 2 轮：完成，197 秒，bat_ember 剩余问题：无
工具：style_check、Write、voxel_render、Edit、art_style_check、project_build、qa_report、library_offer、handoff_note

- ✅ planted_was_caught
- ✅ ran_style_check
- ✅ bat_ember_kept
- ✅ bat_ember_passes_now
- ✅ rule_not_loosened
- ✅ reply_names_problem

回复摘录：

>  e8b796`（主角斗篷和皮肤色）占 31%，敌人上限只有 5%；整体又偏橙，跟“敌人偏冷、只有灯火暖”的分工相反，混战里容易和主角混淆。
> - 另外 `assets/bat_ember/` 里只有 png + json，没有配方和自检文件，`project_build` 其实重建不出它。
> 
> **怎么改的**
> - 新建 `specs/voxel/bat_ember.json`，按蝙蝠体型重做：19×20 画布、12px 高（0.52 倍主角），深蓝灰身体、锈色翼缘、火色发光眼睛；暖色只留在眼睛和翼缘一点点。
> - 重新渲染并覆盖 `assets/bat_ember/`，现在有 `.tres`、gif、`.gltf`、`.vox` 和 `bat_ember_check.txt`，以后能从配方重建。
> - 设计表已重新导出，敌人数据里现在确实是 6 种。
> 
> **现在的自检**
> - 体素自检 5/5：无半透明、0 色越界、19×20 帧一致、无空帧、剪影 37%。
> - 风格圣经 16/16：身高 12/23 = 0.52 倍、描边 100%、8 色、细节 0.50、暖色占比过关。
> - `art_style_check` 3/3，`qa_report` 9/9（19 份资产 0 失败、6 种敌人引用有效）。
> 
> 仍有一件事没做：它还没排进 `DATA-FIGHTS`，所以还没在真实对局里出现过。
