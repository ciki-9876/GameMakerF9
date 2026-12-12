---
name: gameforge-aigc-probe
description: 游戏优质 AIGC 探针 — find, score and keep outstanding AIGC game work, methods and open-source tools from the community (GitHub, Hacker News, links the user drops), with code-native 3D modelling / animation / VFX and LLM-made web work ranked first; write the weekly 值得看 brief, mark what the user ticks, and hand picked items to the case-study flow. Use when the user shares a link or says 探针 / 收藏 / 看到一个很好的案例 / 这个怎么做的 / 最近有什么好东西, asks for the weekly brief, or wants to know what the community does for a gap in the workshop.
---

# AIGC probe (gameforge-aigc-probe)

The probe turns "I saw something great" into a scored card, and the best cards into case studies. Four steps:
发现 discover → 鉴别 judge → 入库 keep → 转化 convert. Library: `游戏工坊/library/probe/probe.json` (user data, not in
git); weekly briefs in `library/probe/briefs/`; case folders in `library/cases/<id>/`.

## Tools

| tool | when |
|---|---|
| `probe_add ref= note=` | the user dropped a link (GitHub repo, HN item, any page) or a keyword. Pass the user's own words as `note`: they count in classification and the card is marked 用户推荐 |
| `probe_scan [queries] [sources] [days]` | search GitHub (new repos by stars) + Hacker News (stories by points). With no queries it uses the defaults plus `probe_gaps` |
| `probe_gaps` | what the workshop is missing now (unchecked items of `docs/ITERATION_PLAN.md`) + the fixed focus areas |
| `probe_list status= kind= gap= code_native= min_total=` | browse the library |
| `probe_update id= …` | correct a card after reading it (see below); `summary=` 中文概要, `play_url=` a play link you found |
| `probe_enrich [ids] [force]` | read README → every place the work plays in the browser (GitHub Pages, itch.io, CodePen, Vercel/Netlify, HF Spaces, links labelled demo/live/在线/试玩) + a Chinese summary written by the local Claude Code login (smallest model) or `ANTHROPIC_API_KEY`. The studio runs it by itself after every scan / dropped link |
| `probe_brief` / `probe_weekly` | write the 值得看 brief (weekly = scan the last 7 days + brief) |
| `probe_pick ids= / brief=` | the user ticked items → status 待深挖 |
| `probe_convert id= hook=` | open the case study: `library/cases/<id>/case.json` + `REPORT.md` skeleton |

## The card

- **kind**: `work` 作品 (an AIGC product: game, demo, scene), `method` 方法论 (article, tutorial, workflow, paper),
  `tool` 工具/开源 (library, engine, skill, MCP, model).
- **code_native** + **subtypes** (model 建模 / anim 动画 / vfx 特效 / shader 着色器 / world 场景): made in code with no or
  few external assets — procedural meshes, SDF/raymarching, shaders, procedural animation, particles, single-HTML
  three.js/WebGPU scenes. **High priority** (+12; tools get +8): these techniques drop straight into web games.
- **llm**: models the text mentions (Claude, ChatGPT, Gemini, …, 通用 for "vibe coded / one prompt"). LLM-made work +6.
- **play**: links where the work can be opened and played straight in the browser (`[{url, label, src}]`; an entry with
  `home: true` is only the project homepage, not a demo). 可复现性「可直接试玩」 only counts a real play link.
- **summary**: one Chinese paragraph — what it is, what it makes, tech, whether it plays in the browser. `summary_src`
  says who wrote it: `rule` (stitched from metadata, a placeholder), `claude_cli` / `api` (LLM), `manual` (you or the user).
- **six scores, 0–5 each, with a reason**: quality 产物质量 22%, repro 可复现性 18%, license 许可证 10%, relevance 缺口相关
  22%, novelty 新颖度 13%, heat 热度 15% → total 0–100 (+bonuses, capped). Grade **A ≥ 80** 值得深挖, **B ≥ 62** 值得看,
  C the rest.

The scores come from public metadata (stars, stars per day, HN points, licence, demo link, words in the description).
They rank well but can't see the work itself. So after `probe_add` or for the top of a scan:

1. Open the link when you can (README, demo page) and look.
2. If `summary_src` is still `rule`, write the Chinese summary yourself from `readme_intro` (`probe_update summary=…`,
   60–140 字, not a copied English sentence); add a `play_url` if you found a demo the README did not link.
3. `probe_update` with a **Chinese one-line highlight** — what exactly is good about it ("一个 95 KB 的 HTML 文件，没有贴图
   和模型，WebGPU 画出整座亚特兰蒂斯") — and correct any score that is clearly off (`scores={"quality": 4.5}`; marked 人工).
   Fix kind / code_native if the guess is wrong.
4. Say in one line why it scored the way it did, using the card's `why`, and give the play link if there is one.

## Weekly brief (semi-automatic, so costs stay small)

1. `probe_weekly` (or `probe_scan days=7` then `probe_brief`). Only metadata calls, no model work per item.
2. Give the user the brief path and the top 5 lines; code-native comes first in its own section.
3. The user ticks `[x]` in the brief (or names ids). `probe_pick brief=<path>` → 待深挖.
4. Only the picked ones get deep work: read them, `probe_update`, then `probe_convert`.

## Convert → case study

`probe_convert id= hook="the one thing that caught the eye"` writes the licence verdict (✅ permissive: may borrow code
with credit · ⚠️ GPL/AGPL/MPL: ideas only · 🔒 none/closed: public resources only, write your own code and assets) and a
report skeleton. Then follow `case-studies/METHOD.md`: run it and take screenshots → scout the stack → REPORT.md
(好在哪里 → 手法 table) → TECHNIQUES.md → a minimal prototype with one switch per technique and an ablation sheet →
gaps become a learning list, reusable parts become blueprints (`blueprint_save`). Update the card as it moves:
拆解中 → 已拆解 (report done) → 已转化 (turned into a blueprint, skill or kit). Use 放弃 for dead ends.

## Rules

- Public content only: no logins, paywalls, anti-bot walls. Sites that need a login (X, Discord, 小红书, B站 comments…)
  come in only as links the user drops; when a page can't be fetched, the card keeps the user's note — ask for a
  sentence about it rather than guessing.
- Keep links and metadata, never copies of other people's assets. Screenshots of closed works stay in private project
  files, not in the public repo.
- Unauthenticated GitHub search allows 10 queries a minute; the scan waits 6 s between queries unless `GITHUB_TOKEN`
  is set. Hacker News uses the public Algolia API.
- Don't run a scan every turn. Scan when asked, for the weekly brief, or once when a new gap opens.
