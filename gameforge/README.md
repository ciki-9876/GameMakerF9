# gameforge：游戏工坊 Agent 的能力层

在 Claude Code 里用（skills 在 `skills/`，MCP 服务 `gameforge`），或者命令行 `./forge.sh <工具> key=value`，`./forge.sh list` 看全部工具。

## 新电脑环境准备

克隆仓库后在仓库根目录运行一次（可重复运行）：

```bash
./gameforge/setup.sh          # Python 依赖 + 工坊自带的 OpenCode，并检查 Godot、Claude Code
./gameforge/studio/start.sh   # 打开 http://localhost:8790/studio
```

| 依赖 | 要不要自己装 | 说明 |
| --- | --- | --- |
| Python 3.10+（numpy、Pillow、scipy） | 只要有 `python3` | setup.sh 发现缺包时在仓库里建 `.venv` 装好。脚本按 `$FORGE_PYTHON` → `~/PixelWorkbench/.venv` → 仓库 `.venv` → `python3` 的顺序选（`gameforge/pyenv.sh`）。 |
| OpenCode 1.19.6 | 不用 | 工坊自带：第一次启动面板（或运行 setup.sh）时，把固定版本的单文件程序从 npm 官方源下载到 `.tools/opencode/`（约 200 MB，只下一次，校验 sha512，不进 git；npmjs 慢时换 npmmirror）。面板优先用这一份，没有才用电脑上装的 `opencode`。手动：`python3 gameforge/studio/opencode_bundle.py`。 |
| Claude Code | 可选 | 要用你自己的账号登录，所以没法打包：`curl -fsSL https://claude.ai/install.sh \| bash`，再运行一次 `claude` 登录。不装也能用，面板里选 OpenCode。面板会按终端的 PATH 和常见安装位置（`~/.local/bin`、Homebrew、npm 全局、nvm 等）找它。 |
| Godot 4.7 | 做 Godot 版才要 | 网页版游戏（塔防、卡牌、横版网页版）不需要。从 godotengine.org 下载，放进 `/Applications` 或 `~/Downloads` 都能找到，也可以设 `GODOT_BIN`。导出 Mac/Windows 包还要导出模板，面板的“运行与发布”里会提示。 |
| Aseprite、mflux（本地 AI 出图） | 不用 | 工坊的像素资产是 Python 程序化生成的，不依赖它们。 |

## 从一句话到可玩的游戏

```bash
./forge.sh project_new project=my_game title=我的游戏 title_en="My Game" genre=platformer brief="一句话简介"
./forge.sh project_build project=my_game
```

加 `platform=web`（横版和自由创作可用；塔防 `genre=towerdef` 和卡牌 `genre=cards` 只有网页版）就做成浏览器里直接玩的网页游戏：纯 Canvas + ES 模块，不用构建工具也不装 npm 包，产物在 `projects/<p>/web/`，`./forge.sh web_export project=my_game` 打成能传 itch.io 的 zip。网页版的横版物理和 Godot 版逐帧一致，同一条机器人路线两边都能通关。

`project_new` 按题材包（`templates/genres/topdown` 俯视角动作肉鸽、`templates/genres/platformer` 横版平台跳跃、`towerdef` 塔防、`cards` 卡牌构筑）写出项目清单、整套设计文稿和资产配方；`project_build` 依次生成资产、关卡、导出设计数据、组装 Godot 4.7 工程、导入，并跑 8 道 QA（资产、数据引用、文稿、对白、关卡、数值/手感、引擎运行、单元测试与试玩机器人），报告在 `projects/<p>/review/QA_REPORT.md`。

## 网页面板「炉火工坊」

```bash
./studio/start.sh      # 然后打开 http://localhost:8790（介绍页），工坊在 http://localhost:8790/studio
```

一句话开炉，看着工坊把角色、音乐、关卡、文稿、工程一件件做出来并通过 8 道验收；在项目页里看会动的资产、试听音乐、在浏览器里重放机器人通关，在右侧对“工匠”说想改什么。

首页切到「自由创作」是给有开发基础的人的：没有题材模板，写下自己的原创玩法，工匠先把它整理成愿景、核心循环和任务看板，然后在对话里一项项出美术、写文稿、写 Godot 代码（`projects/<p>/code/`）和测试；项目页变成创作台（左侧任务看板实时更新、中间对话、右侧画廊收集工匠做出的每张图和截图）。工匠用本机的 Claude Code（`claude -p` 无头模式），不需要 API Key；未登录时开炉仍可用，只做离线构思（`project_concept`）。

每个项目页都有“▶ 在本机运行”（Godot 项目开一个游戏窗口，网页项目在默认浏览器打开）；验收页底部的“运行与发布”可以导出 Mac（ad-hoc 签名的 universal .app，zip）、Windows（单个 .exe）和网页版，导出的文件点一下就能下载。网页项目的“试玩”页直接在面板里玩，也能看机器人通关。

和工匠聊天时，每轮前后会自动给项目文件存快照（`projects/<p>/.history`，不含会重建的 godot/、web/）：对话里点“看改动”看这一轮改了哪些文件和具体差异，点“↶ 撤回这一轮”或在 🕘 历史里“回到这一刻”一键回滚（回滚前会先存一份，回滚后自动重新构建和验收）。🆕 新会话让工匠忘掉之前的对话从头开始，文件不变；对话越长每轮越贵，换话题时用它。

资产页的“🎨 素材工作台”：选一个角色，用画风色带换每个部位的颜色、换发型/武器/体型，右边立刻渲染出改前和改后的对比（只写到 `review/workbench/`）；点“应用到游戏”才改配方和精灵并重新导入，前后都存快照，可以像对话一样撤回。
工作台收了项目的全部资产：角色（色带、部件）、道具（材料色带）、特效（效果、色带、尺寸、帧数、种子）、界面套件（材质）、横版场景套件（主题）、音效（基础音色、波形、音高、包络、种子）、配乐（BPM、调、调式、情绪、种子）；没有配方的资产（云端导入、手做）也列出来。每个资产都有“告诉工匠”框，写一句怎么改，就带着资产名、类型和配方路径交给工匠。资产卡片右上角的“调整”直接打开这个资产。

文稿页：```data 表渲染成可编辑表格，改格子、加行、删行，“保存并重建”是一个面板任务（快照 → 改写这一块、保持原来的 JSON 或 CSV 格式 → design_lint → 导出 → 重建 → 快照）。在文稿里选中一段文字会出现“✎ 批注”，写下怎么改，可以攒几条一起“全部交给工匠”，也可以单条直接交。

验收页的每道关都能点开：验收标准、验收过程、结论和逐项结果（失败项排在前面）。标准和过程写在 `forge/qa.py` 的 `GATE_INFO`。

顶栏“📚 素材库”：所有项目共用的资产和文稿（`游戏工坊/library/`，用户数据，不进 git）。
- 资产有三种看法：按资产类型（图片、动画、模型、音效、音乐）、按应用场景（角色、怪物、NPC、场景、道具、特效、界面、战斗、氛围）、按项目。可以搜索、按最新/名称/用得最多排序、收藏，详情里改名称、分类和标签，取用到任何项目（文件和配方一起复制，取用是一个能撤回的面板任务，之后还能在素材工作台继续调），移出库时放进 `library/.trash`。
- 文稿按项目列出所有项目的设计文稿（实时读取，不会过期），可以打开，或复制到另一个项目当起点。
- 工匠做出新素材后调用 `library_offer`，对话里出现入库选项卡：名称、类型、场景都由工匠先猜好，可以改，勾选后入库或都不入。素材工作台里每个资产也有“📚 入库”。工具：library_offer / library_add / library_list / library_use，技能 gameforge-library。
- **游戏优质 AIGC 探针**（技能 gameforge-aigc-probe）：用户丢链接或关键词，或每周扫 GitHub、Hacker News，给社区里的 AIGC 作品、方法论、工具打分入库（纯代码建模/动画/特效、大模型做的网页作品优先），出「值得看」周报，勾选的转入案例研究。探针库在 `library/probe/`。面板顶栏「🔭 探针」：贴链接或关键词出打分卡，卡片墙按类别、纯代码、状态筛选，详情里拖滑块改分、写亮点，周报页勾选后标「待深挖」或直接转案例研究。工具：probe_add / probe_scan / probe_weekly / probe_brief / probe_pick / probe_update / probe_list / probe_convert / probe_gaps。

文稿除了框选批注，还能“✎ 编辑整份文稿”：直接改 Markdown（含 front matter 和数据表），保存是一个面板任务：存快照、写入、design_lint，然后把前后对比（diff）连同说明自动发给工匠，工匠先列出改动并分成“只改文字”和“需要开发”，再把需要开发的部分做完并验收。

项目页的“模块”：一款游戏拆成 15 种模块（构思与核心循环、系统、关卡与地图、角色、敌人与首领、物品与卡牌、数值与成长、剧情与对白、界面与文本、美术与场景、音频、技术与存档、发行与成就、联机与社交、商业化），项目按需启用（project.json 的 modules）。每个模块一页：总览图（系统关系图、地图节点图或按生成规则摆出的示意地图、遭遇顺序、卡牌/敌人卡片、数值曲线、多语言覆盖率），下面是这个模块的文稿、可直接编辑的数据表、资产和代码。归属规则在 forge/modules.py：文稿 front matter 的 `module:` 优先，其次看类型、编号和标题；代码用 `module_link` 登记。
- 对话可以绑定模块（输入框上方“🔗 绑定模块”，或模块页“💬 绑定到对话”）：工匠先判断需求属不属于这个模块，不属于就先提出来；属于就按这个模块设计并落盘。
- 模块页“📐 保存为设计图纸”：工匠把这个模块的功能封装成可复用的技术方案（代码、文稿、README、接入步骤、验证方法），存进图纸库（`library/blueprints/`）。顶栏“📐 图纸库”可以浏览，选一个项目“按图纸接入”，工匠会把文件放进去、接进游戏、重建并验收。工具：blueprint_save / blueprint_list / blueprint_apply。
- 对话支持多个会话：每个会话有自己的上下文和记录（`studio/chats/`，不进 git），可以新建、切换、改名、删除。所有会话共用项目记忆 `projects/<p>/memory.md`（🧠 按钮查看和编辑；快照回滚不会动它），工匠每轮都会读，听到长期有效的偏好和决定会用 memory_note 记下。技能 gameforge-modules。
- 项目记忆分偏好、教训、决定、约定、事实、待办六节。偏好、教训、决定每轮完整带给工匠；记忆很长时，约定、事实、待办按整行保留最新的，🧠 按钮亮黄点并提示“该整理了”。

长项目协作（技能 gameforge-collab，自由创作模式完整开启，模板模式只在工匠真开了决策时出现）：
- **待你决定**：工匠用 `decision_open` 把需要你拍板的事记进决策台账（`design/plan/plan-decisions.md` 的 decisions 表，编号 D1、D2… 不复用），对话区上方出现“待你决定 N”卡片：同意建议、选一个选项或自己写回复，都会发出一条“【答复 Dxx】…”消息，服务端立刻关闭那条决策。未决事项（最多 15 行）每轮写进工匠的指令，所以新会话也答得出“有什么在等我”。工具：decision_open / decision_close / decision_list。
- **需求原文**：你在面板里发的每条消息都由服务端原样追加到 `projects/<p>/requests.md`（进 git，快照回滚不动它，不进提示词）；面板自动生成的长消息只存显示的那句并标来源。
- **交接**：改了文件、开关了决策、出错或被停下的那一轮结束时，服务端自动重写 `projects/<p>/handoff.md`（上一轮需求、结果、改动文件、在做的任务、未决事项），工匠用 `handoff_note` 补“下一步 / 没测的 / 还在跑的”。新建会话或后端会话被清后的第一轮会带上它，说“接着做”就能接上。纯问答轮不改它。
- **轻量工作单**：任务表可选列 accept（验收标准）/ evidence（证据）/ untested（未测）/ decision（依赖的决策）；`task_done` 写证据和未测项，并在对应文稿末尾追加“## 实施记录”。看板卡片上显示证据和未测项。`playtest_ingest` 的建议任务自动进看板（试玩类、待做）。自由创作的汇报按“做了什么 / 关键数字 / 已测 / 未测 / 与设计的出入 / 需要你决定 / 下一步”。
- **忙时回执**：工匠在忙时你发的每条消息立刻收到服务端回执（前面还有几件、当前这轮跑了多久、最近一步做什么），不调用模型；顶栏状态条一直显示“工匠在干活 · 用时 · 最近一步 · 排队数”。

云端素材的任务单写不成时会列出原因；没配服务商密钥时会明确说明“不会自动生成”，服务商名字可直接点开官网。

“☁️ 云端素材”是本机做不了的风格（写实、二次元 2D、AI 3D 模型、AI 音乐、配音）的接口：每家服务商（Scenario、Leonardo、OpenAI Images、Meshy、Tripo、ElevenLabs、Suno）都有占位适配器，显示是否配了密钥；现在都没接，写下的需求会变成任务单（`projects/<p>/cloud_jobs/<name>.json`）。在别处生成好的文件放进 `cloud_jobs/<name>/`，点“检查并导入”按任务单验收（尺寸、透明、面数、时长、削波）后拷进 `assets/`。

### 切换模型（工匠的引擎）

面板右上角的引擎胶囊或 ⚙ 打开设置：

- **Claude Code**（默认）：调本机 `claude` 命令行，用你登录的账号，行为和以前一样。
- **OpenCode**：开源 Agent 外壳，工坊自带固定版本 1.19.6（见上面“新电脑环境准备”，还没下载完时设置里会显示进度，也可以点“现在准备 OpenCode”），可接 75+ 家模型。选提供方和模型，填 Key 后点“测试连接”，再点“换上这个引擎”。
  - OpenCode Zen 里带 free 的模型不用 Key，可以直接试；Anthropic、OpenAI、OpenRouter、DeepSeek 要填各自的 API Key。
  - Ollama 本地模型：装好 Ollama 并 `ollama pull <模型>` 后会出现在列表里。
  - Key 只存在本机 `~/.config/gameforge/studio.json`（权限 600），面板只显示末 4 位。
  - 可以给“开炉定制”单独选一个（比如便宜的）模型。
- 两个引擎读同一套 skill（`.claude/skills`）和同一个 gameforge MCP；OpenCode 的配置在工作区的 `opencode.json`（只允许 gameforge 工具、读写文件和 `forge.sh`）。
- “用量”页显示每次运行的 token 和花费，按模型、按项目累计（记录在 `studio/usage.jsonl`）。对话框里的红色 ■ 可以让工匠中途停下。
- 命令行也能直接用：在工作区运行 `opencode`（交互界面）或 `opencode run -m opencode/deepseek-v4.1-flash-free "…"`。

## 模块

| 方向 | 工具 |
| --- | --- |
| 像素资产 | voxel_render、char_render、vfx_render、ui_render、env_kit、style_show |
| 其他风格 | toon_render（3D 卡通）、lowpoly_render、cloud_generate / cloud_providers（写实、二次元、AI 3D、配音的任务单接口） |
| 音频 | sfx_render、music_render |
| 设计 | design_init / lint / export / index / changelog、story_compile |
| 设计大脑 | knowledge_search（查知识库）、genre_playbook（8 类品类手册，可直接生成文稿骨架）、loop_map（循环图与正负反馈）、design_review（按知识库审查文稿，严重问题让 QA 设计审查关不通过）。知识库在 `knowledge/`：理论卡 15、自查卡 48、品类手册 8、系统模式 10、暗模式底线，全部自写并标出处。技能 gameforge-design-theory、gameforge-genre-playbook、gameforge-level-design、gameforge-narrative、gameforge-ux、gameforge-playtest、gameforge-launch |
| 验证闭环 | scope_estimate（按品类手册的范围块估内容量和 Agent 工作量，写原型 → 垂直切片 → Alpha → Beta → 上线里程碑）、playtest_kit（网页试玩包：先征得同意，匿名记录关卡、死亡位置、选择、用时，结尾 6 题问卷，数据只回本机工作室或存成文件寄回；可让机器人自动试玩）、playtest_ingest（卡关点、死亡热图、漏斗、选择率、问卷、模拟基线、真人与机器人对照 → 建议任务）。游戏用 `Engine.log` 埋点。技能 gameforge-playtest |
| 关卡与数值 | level_generate、balance_sim（俯视角）；platformer_levels、movement_check（横版） |
| 数值设计（任意题材） | numbers_tables、numbers_set、numbers_curve、numbers_check、numbers_sim、numbers_init：数值表留在文稿里，曲线生成列、列规则护栏，成长/经济/抽卡/掉落/战斗/关卡节奏六种模拟（技能 gameforge-numbers） |
| 多语言 | loc_export（界面字符串、带译名的数据字段、.dlg 对白导出成某语言的 CSV）、loc_import（译文写回文稿和对白脚本）、loc_check（漏译、占位符、发布字体缺字、比现有语言宽太多）。技能 gameforge-localize |
| 发布 | store_kit（itch.io 封面、Steam 各尺寸胶囊图和库图、16:9 截图，全部整数倍放大不糊，商店文案草稿来自 VISION）、release_check（QA、版本号、更新说明、致谢与字体授权、存档版本、基本设置、多语言、网页版不连外部网址、暗模式、商店页、正式包；另列人工项）。不上传任何东西。技能 gameforge-launch |
| 引擎 | godot_new、godot_import、godot_run、godot_test、godot_screenshot |
| 整体 | project_new、project_concept（按需求选场景、配色、音乐、关卡名）、project_build、qa_report |

设计文稿是数值和关卡的唯一来源；横版的关卡规划器（Python）和引擎物理（GDScript）逐运算一致，规划出的路线在游戏里逐帧重放。

示例项目：`../projects/ember_crypt`《余烬地窟》、`../projects/firefly_trail`《萤火小径》。
