"""Build every P1 asset for Ember Crypt from its recipe, then compose an acceptance board.
Run:  ~/PixelWorkbench/.venv/bin/python build_assets.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "gameforge"))

from PIL import Image, ImageDraw  # noqa: E402

from forge import char, env, ui, vfx, voxel  # noqa: E402
from forge.core import Style, contact_sheet  # noqa: E402

A = HERE / "assets"
REVIEW = HERE / "review"
REVIEW.mkdir(exist_ok=True)


def main():
    st = Style.load("ember")
    reports = []
    chars = {}
    for f in sorted((HERE / "specs/char").glob("*.json")):
        r = json.loads(f.read_text())
        res = char.render(r, A / r["name"])
        chars[r["name"]] = res
        reports.append(res["report"])
    props = {}
    for f in sorted((HERE / "specs/voxel").glob("*.json")):
        spec = json.loads(f.read_text())
        res = voxel.render(spec, A / spec["name"])
        props[spec["name"]] = res
        reports.append(res["report"])
    fx = {}
    for r in json.loads((HERE / "specs/vfx/set.json").read_text()):
        res = vfx.render(r, A / r["name"])
        fx[r["name"]] = res["frames"]
        reports.append(res["report"])
    tiles, krep = env.render_kit(A / "crypt_kit")
    reports.append(krep)
    u = ui.render({"name": "ember_ui", "material": "stone"}, A / "ember_ui")
    reports.append(u["report"])

    # ---------------- scene
    layout = ["##T####B####D####T##",
              "#..................#",
              "#..................#",
              "#..................#",
              "#..................#",
              "#..................#",
              "#..................#",
              "#..................#",
              "#..................#",
              "####################"]
    def frame(name, anim, i=0):
        res = chars[name] if name in chars else props[name]
        return res["frames"][anim][i], res["origin"]
    actors = []
    def add(img, x, y, origin=None):
        ox, oy = origin if origin else (img.width / 2, img.height)
        actors.append((img, x, y, ox, oy))
    h, o = frame("hero", ("attack", "se"), 3); add(h, 150, 112, o)
    add(fx["fx_slash"][2], 166, 108, (16, 22))
    s1, o = frame("skeleton", ("walk", "w"), 2); add(s1, 186, 116, o)
    add(fx["fx_hit"][1], 183, 101, (10, 10))
    s2, o = frame("skeleton", ("idle", "s"), 0); add(s2, 236, 84, o)
    sl, o = frame("slime", ("walk", "w"), 2); add(sl, 210, 150, o)
    sl2, o = frame("slime", ("idle", "s"), 1); add(sl2, 268, 128, o)
    bt, o = frame("bat", ("idle", "s"), 1); add(bt, 120, 70, o)
    kp, o = frame("keeper", ("cast", "s"), 3); add(kp, 64, 74, o)
    add(fx["fx_portal"][2], 64, 82, (16, 24))
    ch, o = frame("chest", ("open", "s"), 5); add(ch, 280, 62, o)
    add(fx["fx_sparkle"][2], 282, 46, (6, 6))
    for (k, x, y) in (("barrel", 36, 150), ("crate", 52, 152), ("pot", 300, 150), ("bones", 120, 150),
                      ("pillar", 104, 78), ("pillar", 216, 78), ("brazier", 160, 44)):
        add(tiles[k], x, y)
    add(fx["fx_flame"][1], 160, 34)
    add(fx["fx_dust"][1], 142, 114, (8, 12))
    scene = env.compose(layout, tiles, actors, style=st)
    scene = scene.crop((0, 0, 320, 180))
    hud = ui.hud_mockup(st, u["parts"], {k[5:]: v for k, v in u["parts"].items() if k.startswith("icon_")}, bg=scene, dialog=False)
    hud.save(REVIEW / "p1_scene.png")
    hud.resize((960, 540), Image.NEAREST).save(REVIEW / "p1_scene_3x.png")

    # ---------------- reference side by side
    refs = HERE.parent.parent / "pixel-refs"
    pairs = [("itch_0x72_dungeontileset2_1.gif", "0x72 Dungeon Tileset II（俯视地牢像素标杆）"),
             ("steam_moonlighter_1.jpg", "Moonlighter（Steam 截图）")]
    board_w = 960
    imgs = [(hud.resize((960, 540), Image.NEAREST), "本次产出：余烬地窟 P1 合成截图（320x180，3 倍）")]
    for fn, label in pairs:
        p = next(refs.glob(fn.replace(".jpg", ".*")), None) or (refs / fn)
        if p.exists():
            im = Image.open(p).convert("RGB")
            sc = 540 / im.height
            imgs.append((im.resize((int(im.width * sc), 540), Image.NEAREST), label))
    rows = []
    for im, label in imgs:
        canvas = Image.new("RGB", (max(board_w, im.width), im.height + 28), (24, 20, 37))
        canvas.paste(im, (0, 28))
        ImageDraw.Draw(canvas).text((8, 8), label, fill=(234, 212, 170))
        rows.append(canvas)
    W = max(r.width for r in rows)
    board = Image.new("RGB", (W, sum(r.height for r in rows)), (24, 20, 37))
    y = 0
    for r in rows:
        board.paste(r, (0, y)); y += r.height
    board.save(REVIEW / "p1_vs_refs.png")

    # ---------------- sheets overview
    items = []
    for n, res in chars.items():
        for (an, d), fr in res["frames"].items():
            if d in ("s", "se", "e") and an in ("idle", "walk", "attack", "cast"):
                items.append((f"{n} {an}_{d}", fr[0]))
    contact_sheet(items, cols=10, scale=3).save(REVIEW / "p1_characters.png")

    # ---------------- music (specs/music/*.json -> assets/sfx/*.wav, seamless loops)
    from forge import music
    for f in sorted((HERE / "specs/music").glob("*.json")):
        reports.append(music.render_song(json.loads(f.read_text()), A / "sfx")["report"])

    lines = [r.text() for r in reports]
    ok = sum(r.passed for r in reports)
    summary = f"P1 资产自检：{ok}/{len(reports)} 组全部通过\n\n" + "\n".join(lines)
    (REVIEW / "p1_checks.txt").write_text(summary)
    print(summary.splitlines()[0])
    for r in reports:
        if not r.passed:
            print(r.text())


if __name__ == "__main__":
    main()
