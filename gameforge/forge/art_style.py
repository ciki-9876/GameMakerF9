"""Art style of a project: one choice from the styles the workshop can actually make, picked when a free-creation
project is made (or later in chat). The choice is the main basis for every asset plan that follows: it is stored in
project.json ("art_style"), written to a style-bible seed doc (design/content/art-style.md, id ART-STYLE), noted in the
project memory, put into the craftsman's instructions every turn, and checked by art_style_check, whose report lands in
assets/style_check.txt so the QA 资产 gate reads it with every other asset check. No style chosen = nothing changes.

The catalog (STYLES) is the inventory of what gameforge can make today; docs/ART_STYLES.md explains each entry."""
import datetime
import json
import re

from .core import WORKSHOP, ROOT, Report, write_json
from .tools import tool, PROJ

KITS = ROOT / "kits" / "three"

# id → what it is, what makes it, how assets are planned, how they are checked. Order = order in the picker.
STYLES = {
    "pixel": {
        "label": "2D 像素", "family": "2d", "icon": "👾",
        "summary": "逐像素精灵：角色 4/8 方向动画、特效序列帧、像素界面、瓦片。全部走同一份调色板（styles/ember.json，Endesga-32 色阶），光从左上来，角色外描边用最深色。",
        "benchmark": "Enter the Gungeon（角色、界面）/ Celeste（横版）/ Dead Cells（明暗分层）",
        "tools": ["style_show", "char_render", "voxel_render", "vfx_render", "ui_render", "env_kit"],
        "skills": ["gameforge-pixel-assets", "gameforge-platformer（横版场景套件）"],
        "platforms": ["web", "godot"],
        "plan": ["先 style_show 看色阶，配方里颜色一律写 \"ramp:level\"，不写十六进制",
                 "角色 char_render（view side|top，dirs 4/8），道具 voxel_render（体素建模后输出像素图），特效 vfx_render，界面 ui_render，地牢瓦片 env_kit",
                 "要换整体色调时复制 styles/ember.json 改调色板，再在 project.json 的 style 指向它；一款游戏只用一份调色板",
                 "3D 工具（lowpoly/toon）的产出只取它的像素版（*_pixel.png），不直接放 3D 模型"],
        "qa": ["每份资产的 *_check.txt 全过（在调色板内、无半透明、有描边）", "assets/ 里没有直接使用的 3D 模型或云端写实/二次元图"],
        "allow": {"pixel", "voxel"},
    },
    "voxel": {
        "label": "体素 3D 像素", "family": "3d", "icon": "🧊",
        "summary": "先用体素搭模型，再按斜投影渲染成像素图（8 方向、带动画），同一个模型也导出 .vox / .gltf，可以直接放进 3D 场景。1 体素 = 1 像素，调色板同 2D 像素。",
        "benchmark": "Crossy Road（体素造型）/ Dead Cells（3D 转像素的明暗）",
        "tools": ["style_show", "voxel_render", "char_render", "vfx_render", "ui_render"],
        "skills": ["gameforge-pixel-assets"],
        "platforms": ["web", "godot"],
        "plan": ["场景、道具、角色都先写体素配方（specs/voxel/），用 voxel_render 出像素图和 .gltf",
                 "网页版用渲染好的像素图；Godot 版可以直接用 .gltf 搭 3D 体素场景（体素尺寸 voxel_size 统一）",
                 "特效和界面仍用像素工具（vfx_render / ui_render），与体素共用调色板"],
        "qa": ["每份资产的 *_check.txt 全过", "所有模型的体素尺寸一致，颜色都在调色板内"],
        "allow": {"pixel", "voxel"},
    },
    "lowpoly": {
        "label": "低多边形 3D", "family": "3d", "icon": "🔺",
        "summary": "少量大平面、每个模型 3–5 种颜色、轮廓带一点抖动、阴影偏冷。产出 glTF（平面法线）、四视角预览和一张像素版。",
        "benchmark": "A Short Hike",
        "tools": ["lowpoly_render"],
        "skills": ["gameforge-3d-styles"],
        "platforms": ["godot", "web"],
        "plan": ["道具、建筑、植被写 lowpoly 配方（cyl/cone/sphere/box/prism 拼装，单位米，y 朝上），lowpoly_render 出 .gltf",
                 "Godot 版直接用 .gltf；网页版（2D 画布）用它的预览图或 *_pixel.png 当精灵",
                 "角色没有低多边形角色生成器：用 toon_render 的 Q 版角色，或拼装 lowpoly 配方，在汇报里说明"],
        "qa": ["每个模型 ≤ 3000 三角形、≤ 12 种颜色、底在地面、法线朝外（*_check.txt）", "同一场景的模型配色一致"],
        "allow": {"lowpoly", "toon"},
    },
    "toon": {
        "label": "卡通渲染 3D", "family": "3d", "icon": "🎎",
        "summary": "大头 Q 版角色、三段明暗、粗墨线、冷色阴影，带骨骼层级和 idle/walk/attack 动画的 glTF。Godot 里用 Toon.apply 上卡通材质和描边。",
        "benchmark": "塞尔达：风之杖 / Overcooked",
        "tools": ["toon_render"],
        "skills": ["gameforge-3d-styles"],
        "platforms": ["godot", "web"],
        "plan": ["角色写 chibi 配方（hair、weapon、colors、anims），怪物用 blob，道具用 parts + anims",
                 "Godot 版：导入后 Toon.apply(model) 上材质，Toon.player(model) 播动画；网页版用渲染出的序列帧预览图",
                 "场景道具可以混用 lowpoly_render，但要用同一套颜色"],
        "qa": ["每个模型 ≤ 8000 三角形、有墨线、明暗分层清楚、每个动画都在动（*_check.txt）"],
        "allow": {"toon", "lowpoly"},
    },
    "painted": {
        "label": "彩绘 3D（painted）", "family": "3d", "icon": "🖌️", "style3d": "painted",
        "summary": "three.js 网页 3D：墨线、Kuwahara 笔触、卡通分层树、湿润 PBR 路面、泛光。看起来像插画而不是写实，适合户外、公路、开阔场地，镜头任选。",
        "benchmark": "Hill Pass Trail（案例研究复现）",
        "tools": ["web_new", "web_run", "web_screenshot"],
        "skills": ["gameforge-3d-painted", "gameforge-web"],
        "platforms": ["web"], "requires": "painted.js",
        "plan": ["只做网页版；场景由 gameforge/kits/three/painted.js 的部件拼（地形、道路、树、天空、车），游戏代码只写内容",
                 "镜头是独立参数（追尾、环绕、俯视、微缩），按玩法选",
                 "小道具可以用 lowpoly_render 出 glTF 再交给工具包上色，颜色跟场景走"],
        "qa": ["web_screenshot 截图符合风格（墨线、笔触、泛光都在）", "导出包断网能打开"],
        "allow": {"lowpoly", "toon"},
    },
    "tsl": {
        "label": "风格化 PBR 3D（TSL）", "family": "3d", "icon": "🗺️", "style3d": "tsl",
        "summary": "three.js WebGPU + TSL 节点（自动退回 WebGL2）：多层程序纹理地面、写进数据纹理的格子模拟（火、战争迷雾、领地）、反射水面、粒子和后处理链。适合策略、MOBA、桌面沙盘。",
        "benchmark": "Kindle（案例研究复现）",
        "tools": ["web_new", "web_run", "web_screenshot"],
        "skills": ["gameforge-3d-tsl", "gameforge-web"],
        "platforms": ["web"], "requires": "tsl-world.js",
        "plan": ["只做网页版；地面、水、树、粒子、后处理用 gameforge/kits/three/tsl-world.js 的部件，游戏代码只写内容和模拟规则",
                 "会变化的地面（火、迷雾、领地）写进格子模拟的数据纹理，不逐个摆模型",
                 "镜头 camRig 可选微缩、MOBA 俯视、环绕"],
        "qa": ["web_screenshot 在 WebGL2 回退下也成画", "导出包断网能打开"],
        "allow": {"lowpoly"},
    },
    "realistic": {
        "label": "写实（云端）", "family": "cloud", "icon": "📷", "cloud": True,
        "summary": "写实立绘、道具和 3D 网格，本机做不了，走云端任务接口。服务商还没定，任务会停在“等服务商”，也可以把别处做好的文件放进任务文件夹导入。",
        "benchmark": "The Last of Us Part II / Red Dead Redemption 2",
        "tools": ["cloud_generate", "cloud_jobs", "cloud_import"],
        "skills": ["gameforge-3d-styles"],
        "platforms": ["godot", "web"],
        "plan": ["每个资产写一个云端任务：cloud_generate kind=image2d|mesh3d style=realistic，提示词写清材质、光线、构图",
                 "服务商接好之前，先用像素或低多边形占位图把玩法做出来，占位图在任务清单里标明会被替换",
                 "外部做好的文件放进 cloud_jobs/<名字>/，cloud_import 检查尺寸/面数后导入"],
        "qa": ["导入的文件过 cloud_import 的检查", "占位资产都有对应的云端任务"],
        "allow": {"realistic", "pixel", "lowpoly"},
    },
    "anime": {
        "label": "二次元（云端）", "family": "cloud", "icon": "🌸", "cloud": True,
        "summary": "日式动画风立绘和场景：干净线稿、赛璐璐上色、高饱和。本机做不了，走云端任务接口，服务商还没定。",
        "benchmark": "原神 / 崩坏：星穹铁道",
        "tools": ["cloud_generate", "cloud_jobs", "cloud_import", "toon_render"],
        "skills": ["gameforge-3d-styles"],
        "platforms": ["godot", "web"],
        "plan": ["立绘和场景图写云端任务：cloud_generate kind=image2d style=anime",
                 "3D 角色可以先用 toon_render 的卡通渲染顶上（同样是赛璐璐明暗）",
                 "服务商接好之前用占位图推进玩法，占位图在任务清单里标明"],
        "qa": ["导入的文件过 cloud_import 的检查", "占位资产都有对应的云端任务"],
        "allow": {"anime", "toon", "pixel"},
    },
}
NONE = ("", "none", "无", "不选")


def available(sid, platform=None):
    """(ok, why) — can this machine make the style for that platform right now."""
    s = STYLES[sid]
    if platform and platform not in s["platforms"]:
        return False, f"{s['label']}只支持{'/'.join('网页' if p == 'web' else 'Godot' for p in s['platforms'])}版"
    if s.get("requires") and not (KITS / s["requires"]).exists():
        return False, f"工具包 kits/three/{s['requires']} 还没进 main（3D 风格计划 H 阶段，随云端 PR #2 合并）"
    if s.get("cloud"):
        try:
            from .cloud import ADAPTERS
            if not any(a.configured() for a in ADAPTERS):
                return True, "只有任务接口：云端服务商还没接，先用占位资产推进"
        except Exception:
            return True, "只有任务接口"
    return True, ""


def sample_info(sid):
    """The style's pure-art sample (forge/style_samples.py), or None when it has not been built."""
    try:
        from .style_samples import info
        return info(sid)
    except Exception:
        return None


def catalog(platform=None):
    out = []
    for sid, s in STYLES.items():
        ok, why = available(sid, platform)
        out.append({"id": sid, **{k: v for k, v in s.items() if k != "allow"}, "available": ok, "note": why,
                    "sample": sample_info(sid)})
    return out


def _root(project):
    root = WORKSHOP / "projects" / project
    if not (root / "project.json").exists():
        raise ValueError(f"no project {project}")
    return root


def get(project):
    """The chosen style id, or None."""
    try:
        sid = json.loads((_root(project) / "project.json").read_text()).get("art_style")
    except (ValueError, OSError):
        return None
    return sid if sid in STYLES else None


DOC = "design/content/art-style.md"
KEEP = "## 项目补充"


def bible(project, sid, platform):
    """The style-bible seed: generated part from the catalog, plus whatever the project wrote under 项目补充."""
    s = STYLES[sid]
    f = _root(project) / DOC
    extra = ""
    if f.exists():
        old = f.read_text(encoding="utf-8")
        if KEEP in old:
            extra = old[old.index(KEEP):].strip()
    ok, why = available(sid, platform)
    lines = ["---", "id: ART-STYLE", "type: note", f"title: 美术风格：{s['label']}", "status: draft", "module: art",
             "generated: true", "links: []", "---", "", f"# 美术风格：{s['label']}", "",
             "新建项目时选定，是后续所有资产方案的主要依据。换风格用 art_style_set，这一页会跟着重写（「项目补充」一节保留）。", "",
             "## 风格", "", s["summary"], "", f"对标：{s['benchmark']}", ""]
    if why:
        lines += [f"可用性：{why}", ""]
    if sid in ("pixel", "voxel"):
        lines += ["调色板：gameforge/styles/ember.json（project.json 的 style 字段），颜色写成色阶名 ramp:level。", ""]
    lines += ["## 资产方案", ""] + [f"- {p}" for p in s["plan"]] + ["",
              "## 工具与技能", "", "- 工具：" + "、".join(s["tools"]), "- 技能：" + "、".join(s["skills"]), "",
              "## 验收", ""] + [f"- {q}" for q in s["qa"]] + ["- 每批资产后跑 art_style_check，结果写进 assets/style_check.txt，随 QA 资产关一起看", ""]
    lines += [extra if extra else KEEP + "\n\n（这里写本项目自己的风格细则：主色、禁用色、参考图、角色比例等。）", ""]
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("\n".join(lines), encoding="utf-8")
    return f


def set_style(project, sid, note=""):
    root = _root(project)
    sid = (sid or "").strip()
    mp = root / "project.json"
    m = json.loads(mp.read_text())
    from . import memory as MEM
    MEM.forget(project, "美术风格定为")
    if sid.lower() in NONE:
        m.pop("art_style", None)
        write_json(mp, m)
        return {"project": project, "art_style": None, "text": "已取消风格选择，恢复默认（按需求挑工具，默认像素调色板）"}
    if sid not in STYLES:
        raise ValueError(f"unknown style {sid}; choose one of {list(STYLES)} or none")
    ok, why = available(sid, m.get("platform"))
    if not ok and "只支持" in why:
        raise ValueError(why)
    m["art_style"] = sid
    write_json(mp, m)
    doc = bible(project, sid, m.get("platform"))
    s = STYLES[sid]
    MEM.note(project, f"美术风格定为「{s['label']}」（{sid}）：资产方案、工具和自检都按它走，细则见 [[ART-STYLE]]" + (f"；{note}" if note else ""),
             "decision")
    return {"project": project, "art_style": sid, "label": s["label"], "doc": str(doc.relative_to(root)), "note": why}


def for_prompt(project):
    """The section the craftsman gets every turn when a style is chosen; '' when not."""
    from . import style_bible
    sb = style_bible.for_prompt(project)
    sid = get(project)
    if not sid:
        return sb
    s = STYLES[sid]
    m = json.loads((_root(project) / "project.json").read_text())
    ok, why = available(sid, m.get("platform"))
    others = [STYLES[o]["label"] for o in STYLES if o not in s["allow"]]
    out = [f"用户选定的美术风格：{s['label']}（{sid}）。这是所有资产方案的主要依据：出资产前先按它定方案，选工具、选技能、自检都按它来。",
           f"- 风格：{s['summary']}（对标 {s['benchmark']}）"]
    if why:
        out.append(f"- 可用性：{why}")
    out += ["- 资产方案：" + "；".join(s["plan"]),
            "- 工具：" + "、".join(s["tools"]) + "；先读技能 " + "、".join(s["skills"]),
            "- 验收：" + "；".join(s["qa"]) + "；每批资产做完跑 art_style_check（结果进 QA 资产关）",
            "- 不要混进其他风格（" + "、".join(others) + "），用户明确要求时才破例，并在汇报里写明“偏离风格：…”",
            "- 风格细则（风格圣经）在 design/content/art-style.md（[[ART-STYLE]]），新定下的细则写进它的「项目补充」；用户要换风格时用 art_style_set"]
    if sb:              # the bible proper lives in STYLE-BIBLE; ART-STYLE is then the plan of tools
        out[-1] = out[-1].replace("风格细则（风格圣经）在", "风格方案在")
        out.append(sb)
    return "\n".join(out)


def _families(asset_dir):
    """What made an asset folder, from its files: pixel | lowpoly | toon | None. char_render and voxel_render both
    write .vox next to their sprites, so pixel and voxel are one family here (each style allows the other)."""
    names = [f.name for f in asset_dir.iterdir() if f.is_file()]
    has = lambda pat: any(re.search(pat, n) for n in names)
    if has(r"\.vox$"):
        return "pixel"
    if has(r"\.gltf$|\.glb$"):
        return "lowpoly" if has(r"_pixel\.png$") else "toon"
    if has(r"\.(png|tres)$"):
        return "pixel"
    return None


def _asset_dirs(adir, skip=()):
    """(folder name, family) for every asset; lowpoly_render / toon_render keep theirs under assets/lowpoly, assets/toon.
    Audio and the starter UI kit every new project gets (project.json ui_kit) belong to no style."""
    for d in sorted(adir.iterdir()) if adir.is_dir() else []:
        if not d.is_dir() or d.name in ("sfx", "music", *skip):
            continue
        if d.name in ("lowpoly", "toon"):
            for sub in sorted(x for x in d.iterdir() if x.is_dir()):
                yield f"{d.name}/{sub.name}", d.name
        else:
            fam = _families(d)
            if fam:
                yield d.name, fam


def check(project):
    """Do the project's assets follow its chosen style? Writes assets/style_check.txt (read by the QA 资产 gate)."""
    root = _root(project)
    sid = get(project)
    rep = Report(f"style:{sid or '未选'}")
    out = root / "assets" / "style_check.txt"
    if not sid:
        if out.exists():
            out.unlink()
        return {"project": project, "art_style": None, "skipped": True, "text": "没选风格，不检查"}
    s = STYLES[sid]
    m = json.loads((root / "project.json").read_text())
    ok, why = available(sid, m.get("platform"))
    rep.check("风格适用于本项目平台", ok or "只支持" not in why, why)
    rep.check("风格圣经 ART-STYLE 存在", (root / DOC).exists(), DOC)
    off, seen = [], {}
    doc = (root / DOC).read_text(encoding="utf-8") if (root / DOC).exists() else ""
    agreed = doc[doc.index(KEEP):] if KEEP in doc else ""      # deviations the user agreed to are named there
    for name, fam in _asset_dirs(root / "assets", [m["ui_kit"]] if m.get("ui_kit") else []):
        seen.setdefault(fam, []).append(name)
        if fam not in s["allow"] and name.split("/")[-1] not in agreed:
            off.append(f"{name}（{STYLES[fam]['label']}）")
    if s.get("cloud"):
        jobs = list((root / "cloud_jobs").glob("*.json")) if (root / "cloud_jobs").is_dir() else []
        bad = [j.stem for j in jobs if json.loads(j.read_text()).get("style") not in (sid, "")]
        rep.check("云端任务都用选定风格", not bad, "、".join(bad))
    rep.check("资产都属于选定风格", not off, "偏离：" + "、".join(off[:12]) + "（用户同意的偏离请写进 ART-STYLE 的项目补充）" if off else
              f"{sum(len(v) for v in seen.values())} 份资产")
    if seen:                    # the QA 资产 gate counts this file: only write it once there are assets to judge
        out.write_text(rep.text() + "\n", encoding="utf-8")
    elif out.exists():
        out.unlink()
    return {"project": project, "art_style": sid, "passed": rep.passed, "check_text": rep.text(), "check": rep.dict(),
            "families": seen, "file": str(out.relative_to(root))}


@tool("art_style_list", "List every art style the workshop can make (2D pixel, voxel 3D pixel, low-poly, toon, painted "
      "3D, TSL stylized PBR, cloud realistic / anime) with tools, skills, asset plan, QA checks and whether it is "
      "available for a platform; plus the project's chosen style when project is given.",
      {"project": {"type": "string", "default": ""}, "platform": {"type": "string", "default": ""}})
def t_list(args):
    p = args.get("project") or ""
    plat = args.get("platform") or None
    if p and not plat:
        plat = json.loads((_root(p) / "project.json").read_text()).get("platform")
    return {"styles": catalog(plat), "chosen": get(p) if p else None}


@tool("art_style_set", "Choose (or clear with style=none) a project's art style. Writes project.json art_style, the "
      "style-bible seed design/content/art-style.md (ART-STYLE) and a project-memory decision; from then on every "
      "asset plan, tool and QA check follows that style. Use when the user picks or changes the look of the game.",
      {"project": PROJ, "style": {"type": "string", "enum": list(STYLES) + ["none"]},
       "note": {"type": "string", "default": ""}}, ["project", "style"])
def t_set(args):
    return set_style(args["project"], args["style"], args.get("note", ""))


@tool("art_style_check", "Check that a project's assets follow its chosen art style (asset families present vs the "
      "style, platform fit, cloud job styles, style bible present). Writes assets/style_check.txt, which the QA 资产 "
      "gate reads. Run after each batch of assets.", {"project": PROJ}, ["project"])
def t_check(args):
    return check(args["project"])
