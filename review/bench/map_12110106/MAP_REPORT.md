# 分支地图、塔中叙事与节拍图（D1）· 双后端验收

时间：12110106

| 后端 | 成功 | 用时 | 步数 | 折算花费 | 检查 | QA |
|---|---|---|---|---|---|---|
| Claude Code | ✅ | 1.2 分 | 15 | $0.61 | 8/8 | 9/9 |
| OpenCode | ✅ | 3.5 分 | 27 | $0.00 | 8/8 | 9/9 |

## Claude Code · projects/bench_claude_map_12110106

完成，71 秒，产物 {"new_events": ["守灯人的画像", "留下的灯油"], "no_elite_rows": 2}
工具：ToolSearch、Bash、Edit、project_build、map_beats、qa_report、design_review

- ✅ two_new_events
- ✅ new_event_touches_lantern
- ✅ elites_later
- ✅ beat_chart_regenerated
- ✅ map_beats_passes
- ✅ qa_passes
- ✅ web_has_new_events
- ✅ reply_talks_beats

回复摘录：

> **：守灯人给后来的人留了小半壶油。两个选项：
>   - 灌进自己的灯（灯火 +2）
>   - 添一句“我也上去了”再留下（最大生命 +3）
> 
> 两个事件都有一个和灯火有关的选项，也都有一个不扣血的选项，符合事件表的写法。
> 
> **精英后移**：`sys-map` 里的 `no_elite_rows` 从 1 改成了 2。第一行本来就全是战斗，所以实际变化是第二行不再出精英，精英最早出现在第三行。单元测试会检查这条规则，也通过了。
> 
> **节拍图变化**（200 个种子，新旧对比）
> - 第 2 拍：强度 3.89 → 3.79，喘息占比 50% → 49%。这一行的精英被换成了普通战斗和事件，所以紧张度降了一点。开局战斗之后的回落比原来深，“先选路、后加压”的形状更明显。
> - 第 3 到 7 拍：基本没变（4.25 / 4.50 / 5.04 / 1 / 10），整体仍然逐步上升，首领还是最紧张的一拍。
> - 聪明机器人：
>   - 每局打的精英 1.13 → 1.04 个，胜率 92% → 90.5%
>   - 路线类型：多精英 26% → 21%，不打精英 14% → 18%，一个精英仍是 61%，没有一类超过 70%
>   - 平均每局进事件 0.98 → 1.01 次
> 
> 节拍图在 `design/level/lvl-floor1.md`，图在 `review/map_floor1.png`。

## OpenCode · projects/bench_opencode_map_12110106

完成，211 秒，产物 {"new_events": ["守灯人的点灯簿", "熄不灭的灯"], "no_elite_rows": 2}
工具：Bash、module_list、Edit、design_export、web_new、map_beats、qa_report、handoff_note

- ✅ two_new_events
- ✅ new_event_touches_lantern
- ✅ elites_later
- ✅ beat_chart_regenerated
- ✅ map_beats_passes
- ✅ qa_passes
- ✅ web_has_new_events
- ✅ reply_talks_beats

回复摘录：

> and move elites back.
> 做完了。
> 
> **加的两个事件（第一层，守灯人线）**
> - 守灯人的点灯簿：续写簿子（最大生命 +3）／撕页引火（灯火 +2）
> - 熄不灭的灯：提走它（灯火 +3，最大生命 −4）／吹灭它（灯火 −2，金币 +25）
> 
> **精英挪后**：`no_elite_rows` 由 1 改为 2，前两行彻底不出精英（生成器的修补也不会再把精英塞进第二行）。
> 
> **节拍图变化**（200 种子重跑）
> - 第 2 拍：强度 3.89→3.79、喘息 50%→49%，开局回落更明显；第 3/4/5 拍基本持平（4.24→4.25、4.49→4.50、5.02→5.04），精英整体压到后半段。
> - 聪明机器人：每局精英 1.13→1.02，不打精英的路线 14%→20%、多精英 26%→21%，胜率 92%→90%；每 3 步内有喘息的路线 60%→59%。
> - 首领仍是最紧张的一拍、首领前一拍是全篝火；形状没变。
> 
> **验收**：`map_beats` 检查 12/12 全过；整体 `qa_report` 9/9 全过（单元测试 14/14、机器人通关、不变量 2/2）。新事件已进入网页构建 `web/data/events.json`，节拍图在 `design/level/lvl-floor1.md` 与 `review/map_floor1.png`。
