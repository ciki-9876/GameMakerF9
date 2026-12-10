# 游戏工坊 Agent 开发进度

Python：`~/PixelWorkbench/.venv/bin/python`（3.12，numpy/Pillow/scipy，不新装依赖）
Godot：`~/Downloads/Godot.app/Contents/MacOS/Godot`（4.7）
入口：`gameforge/forge.sh list`（命令行）；`.mcp.json` 注册 MCP 服务 `gameforge`；`.claude/skills` → `gameforge/skills`（9 个 skill，总入口 gameforge-studio）；网页面板 `gameforge/studio/start.sh` → http://localhost:8790

## 目录
- `gameforge/forge/`：能力层（命令行优先，30 个工具）
  - 资产：core 风格/调色板/导出；voxel 体素建模+渲染+.vox/.gltf；char 角色骨架+动画；vfx 程序化特效；ui UI 套件+Godot 主题+位图字体；env 地牢瓦片/道具+场景合成；sfx 音效合成+芯片音乐
  - 引擎：godot_tools（godot_new/import/run/test/screenshot）；模板在 `gameforge/templates/godot_forge/`
  - 设计：design（文稿脚手架/检查/导出/索引/变更记录）；story（.dlg 对白脚本编译+检查）；level（关卡生成+检查）；balance（蒙特卡洛数值模型）
  - 验收：qa（一键跑全部检查，写 review/QA_REPORT.md；按题材切换关卡与数值检查）
  - 整体：project（project_new 一句话按题材包建项目；project_build 一键构建资产→关卡→文稿→Godot→QA）
  - 横版：platformer（Celeste 式整数像素物理、手感对标 movement_check、按节奏生成关卡并逐跳模拟 platformer_levels、机器人路线）；side_kit（自动拼接地形、四层视差、装饰、萤火、灯笼、神龛）
- `gameforge/studio/`：网页面板「炉火工坊」（Agent 产品本身）。`studio/start.sh` → http://localhost:8790。server.py 只用标准库（任务队列、事件流 SSE、经验/等级/徽章、读项目数据）；web/ 是无构建步骤的单页应用（index.html、style.css、app.js）。首页 / 是功能介绍落地页（landing.html/css/js，页内演示全部本地绘制与合成），工坊本体在 /studio（旧链接 /#/p/... 自动跳转）
- `gameforge/forge/concept.py`：离线构思 project_concept，按一句话需求选场景主题、给主角和开场 NPC 配色换造型、定音乐调式速度、给关卡起名
- `gameforge/templates/genres/`：题材包（topdown、platformer）：genre.json（替换哪些共用文件）、files/ 覆盖层、design/ 文稿模板、specs/ 资产配方
  - 其他风格：toon（3D 卡通角色/道具 + 动画 glTF + Godot 卡通材质）；lowpoly（程序低模 → glTF + 预览 + 像素化版本）；cloud（写实/二次元/AI 3D/AI 音乐/配音的任务单接口，未接服务商）
- `gameforge/styles/ember.json`：统一风格档案（Endesga-32、色阶、光照、投影）
- `projects/firefly_trail/`：第二个 Demo《萤火小径》（横版平台跳跃），由 project_new + project_build 从一句话生成
- `projects/ember_crypt/`：贯穿 Demo《余烬地窟》。specs/ 配方，assets/ 产出，design/ 设计文稿（唯一数据源），godot/ 可玩工程，review/ 验收图与报告，`build_assets.py` 一键重建资产

## 阶段
- [x] 调研与架构（2026-12-07）
- [x] P0 地基：风格档案、核心库、forge 命令行、MCP 服务（stdio）、skills
- [x] P1 统一像素资产：体素渲染器、角色 6 个（8 方向，idle/walk/attack/hurt/death/roll/cast）、12 种特效、UI 套件、地牢场景件 14 个；自检 20/20
- [x] P2 Godot 框架：自动加载（Events/Data/Game/Audio/Save）、Actor 状态机、受击/伤害盒、数据驱动敌人/房间、HUD、对白运行器、无头测试运行器 + 试玩机器人
- [x] P3 设计文稿管理（13 篇，检查 8/8）+ .dlg 对白（分支/旗标/条件）
- [x] P4 音效 16 个 + 循环音乐（69/69）；关卡生成（难度预算+节奏曲线）；数值模型 7/7（新手 6%/普通 78%/熟练 100%）
- [x] P5 整合验收：`qa_report` 8/8 全部通过；机器人从入口打到 Boss 房通关（剩 3 血，55 秒）；Boss 房录屏 review/p5_warden_3x.png
- [x] P6a lowpoly：6 个户外件（松树、橡树、石头、小屋、水晶、蘑菇），自检 36/36，Godot 导入 0 错误，引擎内截图 review/p6_lowpoly_godot.png；还能转成像素图
- [x] P6b 云服务接口框架：cloud_providers / cloud_generate 写任务单（projects/<p>/cloud_jobs/），服务商待讨论
- [x] P6c 外壳：用户选定继续用 Claude Code（2026-12-08），不做 pi 移植
- [x] P7 美术打磨（2026-12-08）：giant 体型 Boss（更高更宽、肩甲、长剑，碰撞与攻击范围走数据表）；攻击动画加蓄力/前冲/收势，走路前倾；HUD 石质底板；地面纹理减噪。前后对比 review/p6_polish_before_after.png、review/p6_anim_attack_before_after.png；QA 8/8
- [x] P8 中文（2026-12-08）：下载开源像素字体 Fusion Pixel 10px（2.9MB，SIL OFL，放在 vendor/fusion-pixel/）；UI 工具自动接入并生成 Godot 主题，HUD、横幅、守墓人对白改为中文；对白按像素宽度检查；实机截图 review/p7_cjk_dialog_3x.png；QA 8/8
- [x] P9 3D 卡通风格（2026-12-08）：toon_render 生成 Q 版角色（勇者/法师/拳手，三种发型，剑/法杖）、卡通史莱姆和 4 个道具；待机/走/攻击/开箱动画；预览为三段色阶+轮廓光+粗描边；导出带层级和动画的 glTF；Godot 端 core/toon.gd 一键上卡通材质和描边，展示场景截图 review/p9_toon_godot.png；自检全过，QA 8/8
- [x] S1 道具与商店（2026-12-08）：SYS-ITEMS + DATA-ITEMS（6 件：磨刀石、余烬护符、疾风靴、心之容器、铁圆盾、回复药）；Boss 前加商店房（图例 $）；Game.player_cfg()/add_item()/buy()；HUD 显示已有道具和提示；新图标靴子、护符；单元测试 9/9，机器人在商店买了道具并通关；截图 review/p10_shop_3x.png
- [x] S2 局外成长与存档（2026-12-08）：SYS-META + DATA-UPGRADES（体魄、锋刃、步法、钱袋，共 9 级 235 碎片）；Meta 自动加载（碎片、等级、局数、通关数、最远房间，存 user://meta.json）；死亡或通关结算碎片并显示，按 E 进“余烬祭坛”购买升级；升级先于道具叠加到主角参数；数值模型加局外成长模拟：新手买满中位 12 局，买满后新手通关率 6% → 24%；单元测试 12/12；截图 review/s2_altar_3x.png；QA 8/8
- [x] S3 菜单、设置与多语言（2026-12-08）：SYS-UI + DATA-STRINGS（30 条中英文）；Settings 自动加载（音乐/音效音量走独立音频总线、屏幕震动、全屏、语言，存 user://settings.json）；Loc 自动加载用 Godot 翻译系统，道具和升级名字有 name_en；标题画面（勇者站在两盏火盆之间）、暂停菜单（继续/设置/回到标题）、通用菜单组件 ui/menu.gd（键盘 W/S/A/D/E 和鼠标）；验收新增扫描：代码用到的字符串键都在表里、代码里没有写死的中文；单元测试 16/16；截图 review/s3_title_3x.png、s3_menus_board.png；QA 8/8
- [x] S4 打击手感（2026-12-08）：SYS-FEEL（参数表在文稿里）；Feel 自动加载只监听事件总线：命中顿帧（敌人 45 毫秒、主角受伤 90 毫秒、击杀 70 毫秒、Boss 300 毫秒）、创伤值屏幕震动（整像素，设置里可关）、清房慢动作 0.4 秒；角色闪白改为着色器纯白淡出，主角无敌期间半透明闪烁；顿帧结束恢复原时间倍率（测试的 4 倍速不受影响）；单元测试 19/19；连续帧 review/s4_feel_strip.png；QA 8/8
- [x] D1 打磨（2026-12-08）：攻击刀光拖影帧、地面大块装饰（裂缝/地毯/积水等贴花）、受击挤压拉伸与方向火花、音乐重写为分段编曲、对白中英双语（.dlg 的 @en 行）；QA 8/8
- [x] G1 题材包机制（2026-12-08）：共用核心与题材分离；projects/<p>/project.json 清单（题材、UI 套件、场景套件、音乐表）；godot_new 按 genre.json 排除/覆盖文件并写 data/project.json；QA 按题材切换；《余烬地窟》复检 8/8
- [x] G2 横版平台题材包（2026-12-08）：侧视角色（侧脸、鼻子、腮红、飘动围巾，run/jump/fall 动画）；Celeste 式物理（Python 规划器与 GDScript 逐运算一致）手感对标 12/12；关卡按节奏生成并逐跳模拟（可达、无卡死、萤火全可收集、无像素级跳跃、灯笼间距、难度递增）；side_kit 美术套件；踩踏/击退/无敌、灯笼复活、神龛过关、HUD、结算；机器人按规划路线并预判敌人轨迹通关；新音效 4 个、图标 3 个
- [x] G3 整体工具 + 第二个 Demo（2026-12-08）：project_new / project_build；《萤火小径》一句话建项目、一键构建：3 关（林口、暮色栈道、神龛坡），守灯人开场对白；QA 8/8，单元测试 19/19，机器人 3 关零倒下通关（78 秒，萤火 33/50）；截图 projects/firefly_trail/review/shots/

- [x] W1 网页面板「炉火工坊」（2026-12-08）：首页“炉口”一句话开炉（题材卡带、灵感按钮、打字机提示）、游戏货架（封面、8 枚验收印章、悬停倾斜）；项目页左侧 7 盏锻造灯笼逐级点亮、中间 6 个分页（现场卡片流、会动的资产与试听、关卡缩略图、浏览器内重放机器人通关、文稿关系星图与阅读器、8 枚蜡封验收）、右侧“工匠”对话（本机 Claude Code 无头运行，工具调用以小锤子卡片实时显示）；正反馈：每出一个资产弹一张卡并奏一个五声音阶音符（整个构建像一段旋律）、每个阶段完成一个和弦、每道验收盖章声、经验值飘字、升级全屏烟花、8 枚徽章
- [x] W2 盲测与补短板（2026-12-08）：用陌生需求《雨夜灯塔》《极地来信》开炉，均 1–2 分钟出游戏、QA 8/8；发现最大短板是新游戏只换名字、外观和音乐全是模板 → 新增离线构思 project_concept 与开炉时的“工匠定制”（Claude Code 改主角、NPC、场景、音乐、故事文稿），新增 4 套横版场景主题（雨夜海崖 storm、雪山清晨 snow、正午沙漠 desert、紫色洞窟 cavern，装饰花色随主题）

- [x] W3 自由创作模式（2026-12-08）：给有开发基础的用户，不绑题材模板。新增 custom 题材包（共用核心 + 可动的起始场景 + 空白文稿 + 任务看板 plan-tasks）；游戏自己的代码写在 projects/<p>/code/，每次构建最后铺进 Godot 工程；QA 对没有的内容（关卡、敌人、对白）记“免检”而不是失败。工匠换成“开发搭档”提示词：先讨论再落文稿，美术、音效、代码、测试、截图一条龙，每步更新看板。面板：首页“一句话开炉 / 自由创作”切换；项目页变成创作台（左任务看板实时打勾、中间对话支持 Markdown 和图片卡片、右侧画廊/文稿/资产/验收，点图放大）。验收：原创玩法《回声》（黑暗里的蝙蝠，只有发出声波时才看见墙）全程在面板对话里完成，3 轮对话、9 项任务全部完成：3 个洞穴、2 种沉睡者、晶簇检查点、出口和“静默之翼”结算、9 种音效、5 套美术；单元测试 32/32，机器人通关第 1 洞，QA 8/8（3 道免检）

- [x] W4 工匠可换引擎：Claude Code / OpenCode（2026-12-08）：用户拍板用 OpenCode 当开源外壳。
  - 版本：OpenCode 1.19.6（npm `opencode-ai@1.19.6`，约 176MB，装在 ~/.nvm/versions/node/v24.15.0/bin/opencode）。没选 2.0：官方文档仍把 2.0 标为 beta（后台服务 + 新的 HTTP/插件 API 还在变，数据可能被清）；1.x 的 `opencode run --format json` 稳定，和现在调 claude 一样是一次一个子进程，好接、好中止。
  - 配置：工作区新增 opencode.json。gameforge MCP（local，forge.sh mcp）；权限对应原 allowedTools：读写编辑、gameforge 工具放行，skill 只放行 gameforge-*，bash 只允许 forge.sh，其余 bash、联网、工作区外目录一律拒绝。OpenCode 直接认出 .claude/skills 下 9 个 skill。
  - 面板后端：server.py 加 run_agent() 按设置分派，Claude Code 路径原样不动（只多记一笔用量）；新增 studio/agent_backends.py（设置、模型目录、用量、OpenCode 运行）。OpenCode 事件映射成同样的 agent_* 事件；会话按项目、按后端分开续接（studio_state.json 的 oc_sessions）；追加系统提示用 OPENCODE_CONFIG_CONTENT 的 instructions 注入；新增中止（POST /api/agent/stop，对话框红色 ■）。模型不识图时自动提醒工匠改读文字自检结果。
  - 设置面板（顶栏引擎胶囊和 ⚙）：选后端；选提供方（OpenCode Zen 免费模型 / Anthropic / OpenAI / OpenRouter / DeepSeek / Ollama 本地）；模型卡片标出免费、识图、上下文、价格（读 OpenCode 自己的 models.dev 缓存）；填 Key（存 ~/.config/gameforge/studio.json，权限 600，接口只回显末 4 位，只作为环境变量交给 opencode 进程）；测试连接；可给“开炉定制”单独选模型。用量页：累计、按模型、按项目的 token 与花费（studio/usage.jsonl）；每次对话结束显示本次 token 和花费。
  - Ollama：本机没装，没有下载任何模型。验证用 OpenCode Zen 免 Key 的 opencode/deepseek-v4.1-flash-free。
  - 验收：a) Claude 后端对《回声》加一条看板任务，行为与原来一致（3 步，design_lint 8/8）。b) OpenCode 后端在面板里对《回声》：读 skill、改看板文件、调 gameforge 的 design_lint、project_build(design)、qa_report，事件实时显示；QA 8/8（Godot 单元测试 32/32、机器人通关）；“把你刚才加的那条改成 doing”续接会话成功；中止键 2 秒内停下且没有残留进程；用量正确记录（免费模型记 0）。新增 gameforge/tests/test_agent_backends.py 3/3（用假 opencode 脚本，不联网）。验收时加的两条测试任务已从《回声》看板撤回，验收后设置切回 Claude Code。截图 projects/echo/review/w4_opencode/。
  - 已知问题：Claude Code 续接长会话时单次折算花费很高（这次《回声》一轮约 49 万输入 token，折算 $8.6；订阅账号不另扣费）。OpenCode 1.x 只在工具调用完成后才发事件，长工具（如 qa_report）进行中对话里只有“正在输入”的点。免费模型的工具调用稳定性不如 Claude，复杂任务建议填 Key 用强模型。

- [x] W5 网页平台（2026-12-08）：除 Godot 外新增“网页”运行平台，浏览器里直接玩。
  - 技术选型：纯 Canvas 2D + 原生 ES 模块，320×180 像素画布、固定 60 Hz 逻辑步；不用构建工具、不装 npm 包（Node 24 自带的就够跑测试）。游戏逻辑只在 tick() 里推进、不读时钟不碰 DOM，所以 Node 测试、机器人、截图都能精确重放。
  - 共用核心 templates/web_forge：引擎（顿帧、震屏、闪白、整数倍缩放）、输入（键盘和手柄、机器人接管）、数据与多语言（读 design_export 导出的同一份 data/*.json）、精灵（由 Godot SpriteFrames 转成动画表）、音频（WebAudio）、九宫格 UI、菜单、分支对白框、标题/设置/暂停画面、Node 测试运行器。URL 开关 ?bot=1、?level=N、?shot=S、?check=S、?mute=1、?lang=en。
  - 题材包：横版（PixelBody 物理逐句移植 Godot 版，取整、move_toward、位移顺序都一样；路线机器人、敌人预测、6 套场景主题和天气层）和自由创作（可动的起始场景）。俯视角暂时只有 Godot 版。
  - 工具：web_new（组装核心 + 题材包 + 项目自己的 code/）、web_test（Node 跑单元测试和机器人）、web_run（无头浏览器跑一遍收集报错，用本机 Edge）、web_screenshot、web_export（zip）。QA 的“引擎运行”和“测试与试玩”两道对网页项目改用这两个。新 skill：gameforge-web。
  - 面板：开炉和自由创作都多了“运行平台”选择（默认网页）；项目页新增“试玩”页，直接在面板里玩、看机器人通关、选关、全屏、新窗口；货架上有“网页”标签；工匠提示词按平台换代码规则（prompts/code_web.md / code_godot.md）。
  - 顺手修了关卡生成器：规划器以前只从“理想站位”模拟每一步，机器人实际站位会差 ±1 像素和亚像素，少数跳跃因此掉坑（Godot 版同样会掉）。现在规划完会闭环重放机器人（起点和每个存档灯笼各跑一遍），失败的那一步拉黑后重新规划，仍不行就判关卡不合格、换种子重生成。
  - 验收：a) 一句话开炉《沙海信标》（网页横版）QA 8/8，机器人 3 关通关；b) 自由创作《回旋镖花园》（网页，原创玩法：丢回旋镖割会长回来的草，去程回程都算）工匠一轮对话做出完整玩法、12 个单元测试和会玩的机器人（1102 分），QA 8/8，约 10 分钟、折算 $2.2；c) 《萤火小径》网页版和 Godot 版机器人结果完全一致（0 死、2 踩、33/50 萤火、71.4 秒）。

- [x] I1 马上能玩（2026-12-08）：项目页“▶ 在本机运行”（Godot 项目开游戏窗口，网页项目在默认浏览器打开，play_local 工具）；装好 Godot 4.7.2 官方导出模板（下载 1.28 GB，解压后 1.9 GB，磁盘剩 18 GB）；godot_export 工具导出 Mac（ad-hoc 签名的 universal .app，zip，62 MB）、Windows（单个 .exe，111 MB）、Godot 网页版（zip，12 MB），godot_templates 查看/安装模板；模板工程打开了 ETC2/ASTC 导入（Apple 芯片导出必需）。验收页底部“运行与发布”：一键导出、文件卡片点击下载。验收：《萤火小径》三个平台全部导出成功，Mac 版解压后无头运行无报错，签名 adhoc。注意：别的 Mac 第一次打开要右键→打开（没有付费开发者证书，无法公证）。
- [x] I3 快照与回滚（2026-12-08）：每轮工匠对话前后自动给项目文件存快照（projects/<p>/.history，私有 git，不含会重建的 godot/、web/、export/，工作区仓库忽略它）；对话里每轮出现“📸 看改动 / ↶ 撤回这一轮”，🕘 历史面板列出全部快照、改动文件和彩色差异，“回到这一刻”一键回滚（先存“回滚前”快照，可再回来；回滚后自动重建并验收）；🆕 新会话按钮清掉该项目的 Claude/OpenCode 会话，下一轮从头开始，文件不变。
- [x] I2 双后端对比（2026-12-08）：studio/bench.py 用同三项任务分别跑 Claude Code 和 OpenCode（免费的 deepseek-v4.1-flash），报告在 review/bench/12080604/BENCH_REPORT.md。
  - Claude Code：2/3 成功，共 12.8 分钟、152 步、折算 $8.22。一句话开炉（网页横版）首次验收 7/8 未算成功，下一轮改主角后重新验收 8/8；改主角 1.0 分钟；自由创作三轮全成、自写 6 个测试，10.1 分钟、$7.42。
  - OpenCode 免费模型：3/3 成功，共 21.2 分钟、106 步、$0。开炉 3.4 分钟、改主角 0.7 分钟、自由创作三轮全成、自写 5 个测试，17.1 分钟。
  - 结论：简单改动两者都快；自由创作 Claude Code 快约 40%、测试更多，但贵；OpenCode 免费模型够用，适合日常小改和定制开炉。每项只跑一次，样本小，结论仅供参考。
- [x] I4 素材工作台（2026-12-08）：资产页“🎨 素材工作台”。选角色（人形、骷髅、史莱姆、蝙蝠），每个部位用画风的 13 条色带选颜色和明暗，换发型、武器、体型；改动 0.3 秒内渲染到 review/workbench/，改前改后的待机和攻击动画并排对比；“应用到游戏”是一个面板任务：先存快照，写配方、重渲染精灵、重新导入，再存快照（能像对话一样撤回）。后端 studio/workbench.py，只动配方里的颜色和部件字段，其余保持原样。
- [x] I5 新题材（2026-12-08）：两个只出网页版的题材包，首页解锁。
  - 塔防 towerdef：三张地图（6/8/10 波）、箭塔/炮塔（溅射，只打地面）/冰塔（减速）各 3 级、史莱姆/骷髅/蝙蝠（飞行）/蛮兵（首领），造塔、升级、卖塔、提前叫波有奖励、星级评分。键盘和鼠标都能玩。题材自带 check_td.mjs 判关卡关（路连通、路边空地够、最后一波有首领）和数值关（聪明机器人三图全胜、只造最便宜塔不升级的机器人至少输一图、每图总血量递增）。验收：《守塔试炉》QA 8/8，三图剩命 20/20/17，弱机器人 20/10/输。
  - 卡牌 cards：能量 3、手牌 5、16 张牌（攻击、技能、能力，含多段、群攻、易伤、虚弱、消耗）、4 种敌人按行动表出招并头顶亮出意图、五场战斗最后打首领、每胜一场回 12 血并三选一拿牌。题材自带 check_duel.mjs：聪明机器人 40 局胜率要在 40%–95%、随机出牌要低至少 20 个百分点。调数值时发现前三场太简单、首领 130 血打不过（胜率 5%），改成前面加血、首领 95 血并降低蓄力，聪明机器人胜率 75%、随机出牌 0%、每场约 6 回合。验收：《烛火牌局》QA 8/8。
  - 网页核心加入鼠标（悬停、左右键，按游戏像素坐标）；测试运行器支持题材自己的 check_*.mjs；没有对白脚本的题材免检对白关；离线构思会按简介给塔防选地图配色。
- [x] I6 云端接口（2026-12-08，只留接口）：forge/cloud.py 里每家服务商一个占位适配器（Scenario、Leonardo、OpenAI Images、Meshy、Tripo、ElevenLabs、Suno；submit/fetch 两个方法、密钥环境变量名、文档链接），没密钥就报“待接入”，不联网。新工具 cloud_jobs（列任务单和等待导入的文件）、cloud_import（把在别处生成、放进 cloud_jobs/<name>/ 的文件按任务单验收：PNG 尺寸和透明、GLB 面数、WAV 时长和削波，通过后拷进 assets/）。面板资产页“☁️ 云端素材”：服务商是否配好、写任务单、任务单列表和“检查并导入”。要真正接通，需要用户选定服务商并提供对应密钥。

- [x] N1 数值设计模块（2026-12-09）：forge/numbers.py + 技能 gameforge-numbers，任何题材、Godot 和网页通用。数值表仍写在设计文稿的 data 块里（design_export 导到 godot/data，网页版复制同一份），新增三种块：schema（列规则：类型、范围、枚举、跨表引用、单调）、curve（曲线生成列：linear/power/exp/logistic/poly/points 或自写公式，可取整到有效数字）、sim（模拟规格和目标）。6 个 MCP 工具：numbers_tables（看表）、numbers_set（改格子、按公式改整列、删行，保持文稿格式并写变更记录）、numbers_curve（生成/预览/重算曲线）、numbers_check（规则与曲线一致性，离群值提示）、numbers_sim（六种模拟：成长节奏、经济循环〔来源/维护/转换/消耗点与滚雪球〕、抽卡〔软硬保底、50/50 与大保底，马尔可夫精确分布 + 蒙特卡洛核对〕、掉落收集〔权重、保底〕、战斗数值〔伤害公式对决、胜率矩阵、性价比、被便宜单位压制〕、关卡节奏〔趋势、跳变、喘息、终局高潮、休整点〕，出图和 BAL-NUMBERS 报告与建议）、numbers_init（示例规格）。QA 数值关在项目有任何 sim/curve/schema 块时追加运行。调研结论：开源侧没有成熟的通用数值工具（Machinations 闭源；MM-Lib、bazaarBot、CastleDB、Kalivra、mcp-server-gamenumerics、balance-check 技能各管一块且多不活跃），所以自研，只借鉴思路，不加依赖。验收：《余烬地穴》（Godot）加碎片经济、房间节奏和三张表规则，QA 8/8；《烛火牌局》（网页）加对决节奏、稀有卡收集和规则，QA 8/8；Claude Code 和 OpenCode 两个后端都能直接调用新工具；单元测试 tests/test_numbers.py。

- [x] L0 上线差距盘点与排期（2026-12-09）：按“能上线的独立游戏”标准盘点 40 个设计/生产/工程/发布模块（已有 5、薄弱 23、缺失 12），设计知识以 knowledge/ 知识库 + 7 个技能 + 10 个 MCP 工具落地，分 6 阶段约 22–27 天。见 docs/LAUNCH_ROADMAP.md。用户拍板：第三个上线候选 Demo 做类杀戮尖塔卡牌肉鸽；品类手册首批 8 类；试玩数据存放由 Agent 定；暂不用付费服务

- [x] 阶段 1 设计大脑（2026-12-09）：按 docs/LAUNCH_ROADMAP.md 阶段 1 交付。新能力只走 MCP 和 SKILL.md，Claude Code 和 OpenCode 两个后端都验收。
  - 知识库 gameforge/knowledge/（全部用自己的话写，每张卡 sources 标出处，不搬书中原文）：理论卡 15 张（MDA、八种乐趣、心流、自我决定论、玩家类型、反馈回路、兴趣曲线、有意义的选择、涌现、平衡、奖励时间表、循环分层、学习与教学、手感、难度与失败）；自查卡 48 张（体验、机制、玩家、叙事、界面、商业与范围各 8 张，问题自写）；系统模式 10 张（设计支柱、原型假设卡、资源流、成长曲线、教-练-变-考、关卡节拍、风险回报、局外成长、新手引导、范围与里程碑）；暗模式底线 E-DARK（9 条可自动扫描的规则，付费随机奖励不公示概率等为严重级）；品类手册 8 本（类吸血鬼幸存者、横版平台跳跃、箱庭解谜、俯视角弹幕射击、类杀戮尖塔卡牌肉鸽、横版战斗闯关、俯视角生存建造、类灵魂摆渡人剧情闯关），每本有支柱、分层循环图（每个正反馈都有刹车）、必备/可选系统、参数基线（标明对标或经验值）、常见陷阱、对标作品、验收指标，都是机器可读块。
  - 新工具（forge/knowledge.py、forge/review.py，只用标准库）：knowledge_search（按关键词、类别、id 查卡）；genre_playbook（读手册；write=true 给项目生成 VISION、CORE-LOOP、每个必备系统一篇 SYS、PROTO-01 假设卡，不覆盖已有文稿）；loop_map（读 loop 块，`A -> B` 增加、`A -| B` 减少，找出所有回路及正负、滚雪球提示，生成 design/loop/loop-map.md）；design_review（支柱有没有系统撑起、“不做什么”与已有系统矛盾、循环分层、失败与重来、反馈回路、验收指标可度量、边界情况、新手引导、无障碍、原型假设卡、品类必备系统、暗模式规则；分严重/建议/提示三级，每条带依据卡片和改法，写 review/DESIGN_REVIEW.md 和建议任务）。新文稿类型 proto（假设、成功标准、原型做法、判定时长）；CORE-LOOP 模板加“反馈回路”章节。
  - QA 第 9 道关“设计审查”：design_review 没有严重问题才通过（新建自由创作项目的支柱还是模板占位时只记建议，不卡关）。面板验收页、徽章、落地页文案改为九道关。
  - 7 个新技能：gameforge-design-theory（什么时候用哪套框架、模糊需求的设计流程、逐卡评审）、gameforge-genre-playbook、gameforge-level-design、gameforge-narrative、gameforge-ux、gameforge-playtest、gameforge-launch。工匠提示词 pro.md、agent.md 接入设计流程：需求模糊时先定体验目标，再查品类手册、写分层循环和 loop 块、写原型假设卡、跑 design_review，用户同意后再写代码。
  - 决定（用户授权由 Agent 定）：试玩数据只存本地 projects/<p>/playtest/，原始会话 sessions/ 不进 git、只存匿名 id 并事先告知，汇总文件进 git，不用第三方服务。上线平台先 itch.io（网页版直接玩，外加 Mac/Windows 下载），Steam 以后再说（要开发者费和账号，只留接口）；商店图尺寸写在 gameforge-launch，上传前再按官方页面核对。
  - 验收：a) 《余烬地窟》《回声》《烛火牌局》审查报告分别列出 11、12、9 条有依据的问题，例如余烬地窟 VISION 写“不做局外成长”但已有 SYS-META；回声两条支柱没有逐条链到系统；烛火牌局第三条支柱“一手一结算”没有任何系统支撑（严重，已补链接），也没写失败与重来。三个 Demo QA 9/9。b) 故意写的坏文稿（无支撑的支柱、付费十连抽卡不公示概率、“不做商店”却有商店系统、“体验良好”式验收指标）全部被抓，设计审查关不通过。c) 用手册给幸存者、箱庭解谜、生存建造三个新品类生成骨架：design_lint 8/8，design_review 零严重，loop_map 有回路且没有滚雪球。d) 新增单元测试 tests/test_design_brain.py 7 项，全部测试 20/20。e) 两个后端在面板里用同一句模糊需求（关于遗忘的小游戏，小镇慢慢褪色，“具体怎么玩你先帮我想想”）开自由创作项目：Claude Code 3.1 分钟、42 步、折算 $1.22；OpenCode 免费模型 12.3 分钟、31 步、$0。两边都没写游戏代码，都产出了带可观察例子并链到系统的体验支柱、带 loop 块的分层循环和循环图、只验证最危险假设的 PROTO-01，design_review 零问题。项目 projects/accept_claude_12090038、accept_opencode_12090038（本地，未提交），结果 review/brain_accept_12090038.json。

- [x] 阶段 2 验证闭环（2026-12-09）：2.1–2.3 已完成，2.4 真人试玩要等用户找人。新能力只走 MCP 和 SKILL.md，两个后端都验收过。
  - **scope_estimate**（forge/scope.py）
    - 8 本品类手册各加一个 ```scope 块：每样内容的最少量、每小时内容量、Agent 每件分钟数，标明是经验值。
    - 目标时长依次取参数、VISION 的 target_hours、手册默认。
    - 算出需要多少、已有多少、缺多少。已有量从数据表数，可按 boss 等字段筛选。
    - 给五个里程碑（原型、垂直切片、Alpha、Beta、上线），每个写内容目标、退出标准、这一阶段的 Agent 工时、需要用户做的事。
    - 读假设卡的结论。
    - 写 design/scope/scope.md（生成文稿）和 review/scope.json。
  - **playtest_kit**（forge/playtest.py，网页核心 core/playtest.js）
    - 网页核心加 Engine.log 埋点钩子，没开试玩包时什么都不做。
    - 卡牌和横版题材包记录：关卡开始和结束、死亡（横版带坐标）、存档点、选牌、出牌、一局结束。
    - 试玩包放 projects/<p>/playtest/kit/。工作室在 /playtest/<p>/ 提供，并打 zip 到 export/。
    - 开局先弹同意说明，可以选不记录。用匿名随机 id，结尾 6 题问卷。
    - 数据 POST 回工作室 /api/playtest，写进 playtest/sessions/；离线玩就存成 JSON 文件，寄回后放 inbox/。
    - auto_runs=N 让机器人无头试玩。卡牌机器人新增 ?bot=random。
  - **playtest_ingest**
    - 每段统计开始、胜负、失败次数、中位用时、回合数、退出。
    - 按人群（真人、各类机器人）算通关率和漏斗。
    - 另有死亡热图 PNG、选牌率、问卷均值和原话。
    - 把 QA 数值关和机器人关的结果当模拟基线。
    - 下面几种情况会转成建议任务：
      - 卡关点：某段失败占全部失败 ≥40%
      - 段间流失 ≥30%
      - 第一段结束前退出
      - “想再玩”或“知道该做什么”均分低于 3
      - 选项看到多次却从没被选
      - 真人和聪明机器人胜率差 ≥30 点
    - 写 playtest/SUMMARY-<日期>.md 和 review/playtest.json。QA 报告在九道关下面附一行试玩数据，不算关。
  - **设计审查修正**
    - 暗模式扫描跳过“不做什么”和否定句。以前 VISION 写“不做抽卡”会被判严重。
    - 卡牌题材包 VISION 第三条支柱补了系统链接，新卡牌项目不再一建好就卡在设计审查关。
  - **上线候选《烬塔》**（projects/ember_spire）
    - 玩法：提着灯爬烧焦的塔。灯火是第二种资源：烧掉一张手牌换 1 点能量，灯变暗；灯暗只看得见意图种类；灯灭时意图变成问号，但攻击 +3。
    - 设计文稿：
      - VISION 三条支柱
      - 分层循环，每个正反馈都有刹车
      - SYS-LANTERN
      - 6 篇必备系统：按手册生成后改写
      - 3 张假设卡：烧牌是否构成取舍、岔路是否在下注、二十分钟一局是否想再来
    - 状态：design_review 零问题，QA 9/9。
    - 范围：目标 3 小时，约 65 张牌、16 种普通敌人、4 个首领、24 件遗物、12 个事件。剩余 Agent 工作量约 30 小时：原型 3.6，垂直切片 6.0，Alpha 7.5，Beta 9.8，上线 3.0。
    - 灯火规则做进了卡牌题材包，默认关；在 duel 规则行加 lantern 对象就打开。《烛火牌局》不受影响。
    - 机器人结果：聪明机器人烧牌回合占 29%，胜率 88%（关掉灯火时 75%）；随机出牌胜率 8%。
    - 分支地图（PROTO-02）还没做。
    - 试玩包在 export/，3 局机器人基线已生成。
  - **验收**
    - a) 《烛火牌局》跑了聪明机器人 3 局、随机机器人 3 局。Claude 还在面板里亲手走了一遍真人流程：同意 → 打第一场 → 结束试玩 → 填问卷 → 交回。数据都落盘，报告里的胜负、漏斗、选牌率、问卷都对。这一局是流程测试，原话里已标注。横版 web_check 机器人 2 局，数据完整。路线图要求的“本机人工 3 局”只做了 1 局。
    - b) 单元测试新增 tests/test_validation_loop.py 7 项：
      - 范围块
      - 范围计数与筛选、里程碑工时
      - 会话清洗与防覆盖
      - 卡关点、漏斗、问卷、机器人差距、热图、inbox
      - 否定句不误报
    - 卡牌题材包另加灯火测试 1 项。Python 测试 27/27，卡牌、横版、塔防的网页测试全过。
    - c) 两个后端在面板里收到同一句话：为卡牌肉鸽写 3 张假设卡、按 3 小时估范围、做试玩包让机器人试玩 3 局再汇总，先不改代码。
      - Claude Code：1.3 分钟，18 步，$0.60。
      - OpenCode 免费模型：5.5 分钟，33 步，$0。
      - 两边都没改代码，都交出了 3 张假设卡、3 小时的范围估算、试玩包、3 局机器人数据和汇总报告，design_review 零严重。
      - 项目在 projects/accept2_*_12090124（本地，未提交），结果在 review/loop_accept_12090124.json。
  - **还差 2.4**：需要用户找 3–5 人玩《烬塔》试玩包（/playtest/ember_spire/，或 export/ 里的 zip）。收回数据后跑 playtest_ingest，按报告给三张假设卡下结论。

## 面板六项改进（2026-12-09）
- [x] 像素字发糊：原因有三个。居中文字落在半像素上；比例字体的字宽是小数；Chrome 给画布文字做抗锯齿，像素字体也一样。core/ui.js 现在把每个字先画到离屏画布、按透明度二值化成纯色位图（按字和颜色缓存），字宽取整，贴在整像素上。重建后文字区只剩调色板颜色。6 个网页项目已重建。
- [x] 像素字发糊的根因（用户补充要求）：工匠没有自己 fillText，糊字来自两处。一是共用核心 ui.text 本身（上一条已修）；二是模板代码在非整数变换下画字，卡牌包奖励页把带字的卡牌放大 1.5 倍。以前没有任何验收会发现这类问题，工匠照着模板写也就跟着糊。现在四道防线：
  - ui.text 读当前变换，原点贴到整设备像素、按整数倍缩放画字，任何调用都不会糊。
  - 网页引擎检查（web_run，「引擎运行」关）逐帧绘制，记录在非整数缩放、半像素平移下画的字，以及绕开 ui.text 的 fillText/strokeText，带源码行号当错误报出。
  - QA「数据引用」关静态扫描游戏代码里的 fillText/strokeText/ctx.font。
  - code_web 提示词和 gameforge-web 技能写明：只用 ui.text，带字的东西只做整数倍缩放，坐标取整。
  - 卡牌奖励页改成 1:1 绘制；7 个网页项目重建后检查零报错，3 个试玩包已重新生成。
- [x] 文稿数据表可编辑：```data 块变成表格，改格子、加删行、还原；保存走 /api/design/table 面板任务（快照、design.write_table 保持原格式和缩进、lint、导出、重建、快照）。所有项目的数据表原样写回后逐字节相同。
- [x] 文稿批注：选中文字出现“✎ 批注”，写修改要求；多条攒起来一起交给工匠，或单条直接交；批注处用 CSS Highlight 标黄。
- [x] 验收可展开：每道关点开看验收标准、验收过程、结论、逐项结果。qa.json 每道关新增 criteria、process、items；旧报告由面板按 GATE_INFO 补上标准和过程。
- [x] 素材工作台收全部资产：道具、特效、界面、场景套件、音效、配乐都有参数表单和前后对比（音频用播放器），应用时写配方或 project.json 再重渲染；每个资产都能“告诉工匠”。ember_spire 列出 5 个角色和 25 个其他资产。
- [x] 设计系统统一：新增 .field（输入框、下拉、文本框统一一套）、.btn.small、.chip.ghost、.toolbar、.note 等基础件；去掉 14 处临时内联样式和 3 套各自为政的输入框样式；20 多处写死的颜色收进变量；“网页”“自由创作”标签从实心色块改成描边小标签，与按钮垂直居中。
- 测试：新增 tests/test_studio_edit.py（数据表往返、CSV/JSON 改写、工作台列全并预览、每道关有标准）；Python 31/31；ember_spire 九道关全过。

## 素材库与整份文稿编辑（2026-12-09）
- [x] 素材库（顶栏“📚 素材库”，数据在 游戏工坊/library/，不进 git）：资产按类型、应用场景、项目三种分类；搜索、排序、收藏、改名和分类、取用到任何项目（连配方一起，能撤回）、移出库进 .trash。文稿按项目列出所有项目的设计文稿，可打开、可复制到别的项目。素材工作台每个资产有“📚 入库”。
- [x] 入库选项卡：工匠做完新素材调用 library_offer（可带中文名和场景），回合结束对话里出现卡片，名称、类型、场景可改，勾选入库或都不入。工具 library_offer / library_add / library_list / library_use，技能 gameforge-library。
- [x] 整份文稿编辑：读者里“✎ 编辑整份文稿”，保存是面板任务（快照、写入、lint），然后把 diff 自动发给工匠，工匠分“只改文字 / 需要开发”并把开发部分做完。
- 验收（两个后端，同一套话）：
  - 做铜灯笼：Claude Code 0.7 分钟、10 步，OpenCode 1.6 分钟、10 步；两边都先 library_list 再渲染，最后调用 library_offer，卡片正常出现。名称当时没翻成中文，已加 names 参数和词表。
  - 文稿把“手牌最多 10 张”改成 8：Claude Code 1.2 分钟、22 步，OpenCode 3.2 分钟、20 步；两边都先列改动分类，把上限做成数据表字段 max_hand=8，重建后 QA 9/9。
  - Claude Code 顺手改了共用卡牌模板 cards.js（上限改为读数据，默认仍是 10，并加了 test_hand_limit）。改动向后兼容、测试通过，保留；同时在 code_web 规则里禁止改 gameforge/ 下的共用模板，要改就复制到 code/。
- 测试：tests/test_library.py（建议分类、入库/改/取用/移出、提议、文稿列表与复制）；Python 36/36。

## 模块化工坊与界面布局自测（2026-12-10）

- 第三批改进已在 613ca16：15 类模块页、对话绑定模块、多会话与项目记忆、设计图纸、数据表下拉与常驻删除列、云端任务单失败原因与官网链接。
- 双后端验收（Claude Code / OpenCode）：绑定关卡模块做地图 1.5 / 4.4 分钟，文稿落在关卡模块；需求与模块不符时两边都先质疑、没动文件；偏好写进项目记忆；各封装一份图纸并按图纸接入对方项目成功。
- 布局修复：模块页标题被挤成窄条、窄窗口顶栏超宽、数据导出内容把页面撑宽、素材库与历史弹窗窄屏、验收印章、界面语言覆盖条不显示、图纸确认框多出 “null”、模块页敌人预览显示成整张帧图。
- 自查方法：无头浏览器遍历全部页面与弹窗（390/820/1024/1280/1920），检查横向超宽、文字挤成竖条、按钮溢出、同级元素重叠，再看截图。单元测试 41 项通过。

## 阶段 A 协作地基（2026-12-10，docs/ITERATION_PLAN.md）

- A1 记忆：新增「教训」分节；偏好、教训、决定每轮完整注入，约定、事实、待办记忆过长时按整行保留最新；🧠 亮黄点提示“该整理了”。
- A2 决策台账：`forge/ledger.py`，decision_open / close / list，写 `design/plan/plan-decisions.md`（D 编号不复用）；未决事项（≤15 行）每轮注入；对话区上方「待你决定」卡片，【答复 Dxx】在服务端发出时就关闭。
- A3 需求原文：服务端追加到 `projects/<p>/requests.md`，进 git、不进快照、不进提示词。
- A4 交接：改了文件/决策或出错、被停的轮次，服务端写 `handoff.md` 骨架；handoff_note 补下一步/未测/在跑；新会话或后端会话清空后第一轮注入。
- A5 轻量工作单：tasks 表可选列 accept/evidence/untested/decision；task_done 写证据和「实施记录」；playtest_ingest 建议任务进看板；pro.md 换汇报模板。
- A6 忙时回执与状态条：忙时每条消息立即回执（排队数、已跑多久、最近一步），不调模型；顶栏显示用时和最近一步。
- 技能 gameforge-collab；`tests/test_collab.py` 9 项，全部单元测试 50 项通过。新工具从 memory.py 注册，没改 tools.py（避开 PR #1）。
- A7 双后端验收（`bench.py --tasks long`，第 1–2 轮，报告 `review/bench/12100211/`）：

| 后端 | 结果 | 第 1 轮 | 第 2 轮（新会话） | 合计 |
|---|---|---|---|---|
| Claude Code | 8/8 项断言通过 | 2.7 分钟 · 33 步 · $1.03 | 1.6 分钟 · 21 步 · $0.66 | 4.5 分钟 · 54 步 · $1.69 |
| OpenCode（deepseek-v4.1-flash-free） | 8/8 项断言通过 | 11.0 分钟 · 54 步 · $0 | 10.8 分钟 · 102 步 · $0 | 22.3 分钟 · 156 步 · $0 |

  断言：第 1 轮把“弓手该不该后撤”开成 D1、需求进 requests.md、写了交接；第 2 轮在新会话里不读聊天记录就说出 D1 和上一轮停在哪。两个后端都主动调了 handoff_note 和 task_done。

## 自由创作美术风格选择（2026-12-10，docs/ART_STYLES.md）
- 盘点：工坊现在能做 8 种风格。本机能出图 6 种：2D 像素、体素 3D 像素、低多边形 3D、卡通渲染 3D，以及 painted / tsl 两种 three.js 3D（工具包随 PR #2 进 main 前只能记方向）；写实、二次元只有云端任务接口。场景主题（meadow、storm 等）和镜头不算风格。
- 新建自由创作时可选风格（也可不选），按平台禁用不适用项（painted/tsl 只网页）；项目页显示风格标签；对话里也能换。
- 选定后：project.json `art_style`、风格圣经种子 design/content/art-style.md（ART-STYLE，换风格保留「项目补充」）、项目记忆一条决定；工匠每轮多一节「美术风格」（方案、工具、技能、验收、不许混入的风格）；`art_style_check` 写 assets/style_check.txt，进 QA 资产关，用户同意的偏离写进「项目补充」即放行。不选时一切照旧。
- 工具 art_style_list / art_style_set / art_style_check，技能 gameforge-art-style；17 个测试。测试服务器可用 GAMEFORGE_CONF_DIR 隔离后端设置。
- 双后端验收（gameforge/studio/bench_style.py，报告 review/bench/style_12100305/STYLE_REPORT.md）：第 1 轮选“卡通渲染 3D”，消息里不提风格只说“做主角和宝箱”；第 2 轮“换成 2D 像素，重做主角”。

| 后端 | 结果 | 用时 | 步数 | 花费 | 第 1 轮 | 第 2 轮 |
|---|---|---|---|---|---|---|
| Claude Code | 通过 | 3.8 分 | 65 | $2.65 | 7/7 | 5/5 |
| OpenCode（deepseek-v4.1-flash-free） | 通过 | 6.2 分 | 38 | $0 | 7/7 | 5/5 |

  两个后端都只用了 toon_render 出图、自己跑了 art_style_check；换风格时都调了 art_style_set、用 char_render 重做主角，并把旧的卡通资产写进「项目补充」当作保留。第一遍验收（style_12100252）暴露检查器两处误判：新项目自带的界面套件被算成像素、char_render 的 .vox 被算成体素，已修。
- 没改 gameforge/README.md：云端 PR #1 改动了它，等合并后再补一段。

## 对标差距（留给用户后续调）
- 角色表现力仍低于《挺进地牢 Enter the Gungeon》：动作已加蓄力和前冲，但面部细节少、没有刀光拖影帧；Boss 已放大，侧面看仍偏薄
- 地面已减噪、HUD 已加底板；地面仍缺大块变化（裂缝、地毯、积水），不如《Moonlighter》有层次
- 音乐远低于《Celeste》《铲子骑士》，只到 game jam 水平
- 手感已有顿帧、震动、闪白、慢动作、挤压拉伸和方向火花；还缺手柄震动
- 数值模型是抽象模拟，只覆盖 4 种敌人与 5 个房间；机器人是“普通玩家”强度，不能代替真人手感测试
- 《萤火小径》离《Celeste》还差：没有冲刺、蹬墙、攀爬，关卡只有 15–26 秒标准用时、偏短；侧视角色是体素块面，表情和动作幅度不如手绘；蝙蝠用正面图；守灯人造型偏方
- 3D 卡通角色是基本体拼的 Q 版：没有蒙皮骨骼，关节处是球体衔接；面部是贴上去的椭球，表情不能变；离《风之杖》《胡闹厨房》的造型精度还差一截

- 面板网页回放只支持横版；俯视角项目在“试玩”页只显示引擎截图
- 离线构思只改外观、音乐和关卡名；故事和对白要靠工匠（需本机 Claude Code 已登录）改
- 横版场景 6 套都共用松树剪影和同一种地形纹理，雪地、沙漠的远景还不够有辨识度（没有雪粒、沙丘、雨丝等天气层）

## 下一步
最新排期见 docs/ITERATION_PLAN.md（2026-12-10，合并上线路线图与长项目协作适配方案 v2：阶段 A 协作地基 → B 实验与不变量，C 美术音频并行，D《烬塔》垂直切片，E 工程，F 发布，G 运营）。计划开头有全部阶段的总清单：每次交付（推送、开 PR、PR 合并）后，在同一次提交里刷新对应行的状态。下面是更早的候选项。
0. 塔防和卡牌的第二套内容（更多地图、牌和敌人）；《回声》第 2、3 洞的机器人
1. 与用户选定云服务商并配密钥，按官方文档实现对应适配器的 submit/fetch
2. 横版：冲刺/蹬墙跳、更长的关卡与第二套场景主题（ruins 已有配色）
3. 系统模块候选：手柄支持与按键重绑、对白多语言、更多房间与第二区域、成就与统计页
