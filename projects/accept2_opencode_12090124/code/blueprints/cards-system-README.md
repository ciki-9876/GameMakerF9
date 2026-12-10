# 数据驱动卡牌系统（牌组战斗 · 物品与卡牌）

## 用途

一套纯逻辑 + Canvas 渲染的数据驱动卡牌/牌组系统：一局是一串战斗（`fights` 表），每场战斗抽手牌、花能量打牌（攻击、格挡、抽牌、治疗、增益、减益、多段、群体），敌人按「意图」行动；打赢后从奖励池三选一进牌组。所有卡牌规则和数值都从设计文稿的数据表读取，代码里不写死牌名、稀有度池或数字。

适合：单机牌组构筑（类《杀戮尖塔》）、卡牌对战小游戏、任何需要「能量—出牌—意图—奖励」循环的项目。

## 结构（文件与职责）

- `code/game/cards.js` — 纯规则，无时钟无 DOM，可被 Node 测试直接跑。
  - `rules(Data)`：读 `duel` 表 `rules` 行并合并默认值。
  - `effects(C)` / `needsTarget(C)`：把一张卡的字段翻译成界面用的效果列表和「是否需要选目标」。
  - `damage(base, from, to)`：力量、虚弱、易伤结算。
  - `class Run`：一局的状态（血量、牌组、层数、奖励池 `rewards()`、`take()`、`next()`）。
  - `class Fight`：一场战斗（手牌/抽牌/弃牌/消耗堆、能量、出牌 `play()`、敌人意图 `intentOf()`、回合结束 `endTurn()`、可选「灯笼」弃牌换能量规则）。
- `code/game/boot.js` — 画面：牌桌场景 `DuelScene`、奖励 `RewardScene`、结算 `ResultScene`，以及 `drawCard()` 牌面渲染、`describe()` 文案、`intentDraw()` 意图显示、`backdrop()` 背景。
- `code/game/bot.js` — 两个试玩机器人（`smart` / `random`）与 `winRate()`，供数值门槛和自动试玩使用。
- `code/tests/test_duel.mjs` — 规则单测（能量、格挡、虚弱/易伤、意图、洗牌、手牌上限、进程、灯笼）。
- `code/tests/check_duel.mjs` — 关卡 + 数值 QA 门槛检查。
- `code/tests/bot_duel.mjs` — 机器人整局跑几个种子的报告。
- `design/content/data-cards.md` — 卡牌数据表 `cards`（样例牌组），是数值与牌面的唯一来源。

## 数据表与参数

`cards` 表（`design/content/data-cards.md` 的 ```data table=cards key=id 块）字段：

| 字段 | 含义 |
| --- | --- |
| `id` | 唯一键 |
| `name` / `name_en` | 中英双语名（界面按语言取，见依赖） |
| `cost` | 能量消耗（缺省 1） |
| `type` | `attack` / `skill` / `power`（power 打出后消耗） |
| `target` | `enemy` / `all` / `self` |
| `dmg` / `hits` | 伤害 / 段数 |
| `block` | 立即格挡 |
| `draw` / `energy` | 抽牌 / 回能 |
| `heal` | 治疗 |
| `strength` / `turn_block` | 力量 / 每回合格挡 |
| `weak` / `vuln` | 施加的弱化 / 易伤回合 |
| `exhaust` | true = 打完消耗 |
| `icon` | 牌面图标（UI 套件里的 `icon_*`） |
| `rarity` | `starter` / `common` / `rare`（`starter` 不进奖励池，`rare` 约 1/3 概率出现） |

可选 `duel` 表：`rules` 行可覆盖默认规则（`hp 60, energy 3, hand 5, max_hand 10, heal_after 6, reward_choices 3, deck [...], lantern null`）；`rules.lantern` 非空则启用弃牌换能量的「灯笼」规则（`LANTERN = {max 5, start 4, burn_energy 1, per_turn 1, dark_bonus 3, after_fight 0}`）。

换项目复用前要改的地方：
- 卡牌数据和牌组（`cards` 表、`duel.rules.deck`）——本图纸附带的是样例。
- 依赖的图片图标（`icon_*`）、角色精灵名（`hero`、敌人 `sprite`）、音乐键（`project.json` 的 `music.title/level/boss`），在 `boot.js` 里按名字引用。
- 配色在 `boot.js` 的 `backdrop()` 和 UI 主题里（本项目要求暖色调，换项目按需改）。

## 接入步骤

1. 用 `gameforge_web_new`（或 `project_build` 的 `godot` 步骤，web 项目）先把项目的 web 骨架建好。
2. 把本图纸的文件拷到项目同名路径：`code/game/cards.js`、`code/game/boot.js`、`code/game/bot.js`、`code/tests/test_duel.mjs`、`code/tests/check_duel.mjs`、`code/tests/bot_duel.mjs`，以及 `design/content/data-cards.md`。
3. 准备数据：`cards` 表（每张牌一行）、`fights` 表（战斗顺序与出场敌人）、`enemies` 表（敌人 hp 与 `pattern` 意图）、可选 `duel.rules`。
4. 在 `design/content/data-strings.md` 里补齐 `card.*`（`card.dmg`、`card.dmg_hits`、`card.block`、`card.draw`、`card.energy`、`card.heal`、`card.strength`、`card.turn_block`、`card.weak`、`card.vuln`、`card.power`、`card.exhaust`）和 `duel.*`（`duel.fight`、`duel.win`、`duel.lose`、`duel.reward`、`duel.skip`、`duel.end_turn`、`duel.tag_all`、`duel.tag_weak`、`duel.tag_vuln`、`duel.lantern_*`、`duel.hint`、`duel.no_energy` 等）两套中英文案。界面文字必须中英双语。
5. `gameforge_design_export` 导出数据 → `gameforge_web_new` 重装 → `gameforge_web_test` / `gameforge_web_run` 验证。

## 依赖

- 共用 web 内核：`core/engine.js`（`rng`/`Engine`/`W`/`H`/`clamp`）、`core/data.js`（`Data`/`tr`）、`core/input.js`、`core/assets.js`（`Assets`/`Sprite`/`Fx`）、`core/audio.js`、`core/ui.js`（`text`/`panel`/`icon`/`COL`/`measure`/`wrap`）、`core/scenes.js`（`TitleScene`/`pauseMenu`）。这些由框架提供，不用复制。
- 数据表：`cards`（必需）、`fights`、`enemies`（战斗必需）、`duel.rules`（可选）、`strings` 的 `card.*` / `duel.*` 键（界面必需）。
- 资产：`icon_*` UI 图标、`hero` 与敌人精灵、`fx_*` 特效、`music_*` 音乐、`sfx`（`slash`/`hit`/`heal`/`hurt`/`block`/`death`/`fanfare`/`chest`/`coin`/`ui_click`/`ui_confirm`/`card`）。名字按 `boot.js` 引用改。

## 验收方法

- `gameforge_web_test`：`test_duel` 全过（能量、格挡、虚弱/易伤、意图、洗牌、手牌上限、进程、灯笼），`bot_duel` 至少赢一局。
- `gameforge_qa_report`：关卡门槛（≥3 场、每场有敌人、敌人有 `pattern`、最后有首领、敌人总血量递增、起始牌组 ≥8）与数值门槛（聪明机器人胜率 40%–95%、比随机高 ≥20 点、每场 2–8 回合）均通过。
- 手动：`gameforge_web_run` / `gameforge_web_screenshot` 打开牌桌，确认手牌、能量、意图、奖励三选一和目标选择都正常。
