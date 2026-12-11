"""3D in the browser (docs/3D_ROLLOUT_PLAN.md, phase H): project fields, web3d assembly, GLB checks and quick edits,
Blender recipes, the 3D genre packs' Node tests and QA checks, the library's model facts.

  .venv/bin/python -m unittest gameforge.tests.test_web3d -v      (or discover -s gameforge/tests)

No browser. Steps that need something optional skip instead of failing: Node (pack tests), a cached or downloadable
three.js (offline vendoring), headless Blender (recipe builds). Throwaway projects under projects/ are deleted.
"""
import json
import shutil
import struct
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

GF = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GF))

from forge import tools  # noqa: E402

tools.load_all()
from forge import blender as BL, web3d as W3, library as L  # noqa: E402
from forge.core import WORKSHOP  # noqa: E402
from forge.web_tools import node_bin  # noqa: E402


def call(name, **a):
    return tools.call(name, a)


def tiny_glb(path, names=("body",), size=(2.0, 1.0, 4.0), lift=0.0):
    """A GLB of one box-shaped triangle soup per node (just enough for model_check: accessors with min/max)."""
    sx, sy, sz = size
    pos = [(-sx / 2, lift, -sz / 2), (sx / 2, lift, -sz / 2), (sx / 2, lift + sy, sz / 2)]
    nrm = [(0, 1, 0)] * 3
    binc = b"".join(struct.pack("<3f", *p) for p in pos) + b"".join(struct.pack("<3f", *n) for n in nrm)
    js = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": list(range(len(names)))}],
          "nodes": [{"name": n, "mesh": 0, **({"translation": [0, 0, 0]})} for n in names],
          "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1}, "material": 0}]}],
          "materials": [{"name": "paint", "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, 1]}}],
          "buffers": [{"byteLength": len(binc)}],
          "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": 36}, {"buffer": 0, "byteOffset": 36, "byteLength": 36}],
          "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3",
                         "min": [-sx / 2, lift, -sz / 2], "max": [sx / 2, lift + sy, sz / 2]},
                        {"bufferView": 1, "componentType": 5126, "count": 3, "type": "VEC3"}]}
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    BL.write_glb(path, js, binc)
    return path


class Temp(unittest.TestCase):
    def setUp(self):
        self.pids = []
        self.tmp = Path(tempfile.mkdtemp(prefix="gf3d_"))

    def tearDown(self):
        for p in self.pids:
            shutil.rmtree(WORKSHOP / "projects" / p, ignore_errors=True)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def new(self, genre, **kw):
        pid = f"zz_{genre}_{uuid.uuid4().hex[:6]}"
        self.pids.append(pid)
        return pid, call("project_new", project=pid, genre=genre, title="测试", **kw)


class ProjectFields(Temp):
    def test_defaults_by_genre(self):
        _, r = self.new("drive")
        m = r["manifest"]
        self.assertEqual((m["platform"], m["render"], m["style3d"], m["camera"]), ("web", "web3d", "painted", "chase"))
        _, r = self.new("arena")
        self.assertEqual((r["manifest"]["style3d"], r["manifest"]["camera"]), ("tsl", "moba"))

    def test_axes_are_independent(self):
        _, r = self.new("drive", style3d="tsl", camera="moba")
        self.assertEqual((r["manifest"]["style3d"], r["manifest"]["camera"]), ("tsl", "moba"))

    def test_rejects(self):
        with self.assertRaises(ValueError):
            self.new("drive", platform="godot")
        with self.assertRaises(ValueError):
            self.new("drive", camera="fps")
        with self.assertRaises(ValueError):
            self.new("platformer", render="web3d")

    def test_2d_unchanged(self):
        _, r = self.new("cards")
        self.assertNotIn("render", r["manifest"])


class Assemble(Temp):
    def test_web_new_web3d(self):
        try:
            W3.ensure_three()
        except Exception as e:  # noqa: BLE001
            self.skipTest(f"three.js not cached and no network: {e}")
        pid, _ = self.new("drive")
        tiny_glb(WORKSHOP / "projects" / pid / "assets" / "crate" / "crate.glb")
        r = call("web_new", project=pid)
        d = Path(r["web"])
        self.assertTrue(r["check"]["passed"], r["check"])
        self.assertTrue(r["offline"])
        for f in ("core/engine3d.js", "kits/painted.js", "kits/tsl-world.js", "game/boot.js", "game/logic.js",
                  "vendor/three/build/three.module.js", "vendor/three/examples/jsm/loaders/GLTFLoader.js", "assets/models/crate.glb"):
            self.assertTrue((d / f).exists(), f)
        self.assertEqual(json.loads((d / "assets/models/index.json").read_text())["models"], {"crate": "assets/models/crate.glb"})
        self.assertLess(r["vendor_files"], 80, "only the imported closure of three.js is copied")
        pj = json.loads((d / "data/project.json").read_text())
        self.assertEqual((pj["render"], pj["camera"]), ("web3d", "chase"))

    def test_pack_tests_and_checks(self):
        if not node_bin():
            self.skipTest("node not installed")
        for genre in W3.WEB3D_GENRES:
            pid, _ = self.new(genre)
            call("project_build", project=pid, steps=["design"])
            try:
                call("web_new", project=pid)
            except Exception:  # noqa: BLE001 - offline: fall back to the CDN importmap, Node tests do not need three
                pass
            r = call("web_test", project=pid)
            self.assertTrue(r["check"]["passed"], (genre, r["check"]))
            checks = call("web_test", project=pid, filter="check_")["results"]["checks"]
            self.assertEqual({c["gate"] for c in checks}, {"关卡", "数值"}, genre)
            self.assertTrue(all(c["ok"] for c in checks), (genre, checks))


class Models(Temp):
    def test_check_vehicle(self):
        p = tiny_glb(self.tmp / "car.glb", names=("body", "wheel_FL", "wheel_FR", "wheel_RL", "wheel_RR"))
        r = call("model_check", path=str(p))
        self.assertTrue(r["check"]["passed"], r["check_text"])
        self.assertEqual(r["model"]["subtype"], "vehicle")
        self.assertTrue((self.tmp / "car_check.txt").exists())

    def test_check_catches_problems(self):
        p = tiny_glb(self.tmp / "bad.glb", names=("body", "wheel_1", "wheel_2", "wheel_3"), size=(4.0, 1.0, 2.0), lift=-3.0)
        r = call("model_check", path=str(p), subtype="vehicle", budget_tris=0)
        fails = {i["check"] for i in r["check"]["items"] if not i["ok"]}
        self.assertTrue({"三角形在预算内", "原点在底部（放在地面上）", "前轮命名 wheel_FL / wheel_FR", "车头朝 +Z（车长沿 Z）"} <= fails, fails)

    def test_override(self):
        p = tiny_glb(self.tmp / "m.glb")
        call("model_override", path=str(p), materials={"paint": {"color": "#ff0000", "roughness": 0.3}})
        js, _ = BL.read_glb(p)
        pbr = js["materials"][0]["pbrMetallicRoughness"]
        self.assertEqual(pbr["baseColorFactor"][:3], [1.0, 0.0, 0.0])
        self.assertEqual(pbr["roughnessFactor"], 0.3)
        self.assertTrue(p.with_suffix(".glb.bak").exists())
        with self.assertRaises(ValueError):
            call("model_override", path=str(p), materials={"nope": {"color": "#000000"}})

    def test_recipes_and_params(self):
        rs = {r["recipe"]: r for r in call("blender_recipes")["recipes"]}
        self.assertTrue({"vehicle_rv", "building_shack", "tree_cluster"} <= set(rs))
        for r in rs.values():
            self.assertEqual(set(r["params"]), set(r["schema"]), r["recipe"])
            self.assertEqual(BL.validate_params(r, r["params"]), [], r["recipe"])
        self.assertTrue(BL.validate_params(rs["tree_cluster"], {"kind": "palm", "height": 99, "nope": 1}))

    def test_blender_build(self):
        if not BL.find_blender():
            self.skipTest("no headless Blender (blender_setup)")
        r = call("blender_build", recipe="tree_cluster", params={"kind": "pine", "height": 4}, out=str(self.tmp / "t.glb"), preview=False)
        self.assertTrue(r["check"]["passed"], r["check_text"])
        self.assertEqual(json.loads((self.tmp / "t_params.json").read_text())["params"]["kind"], "pine")


class Library3D(Temp):
    def test_model_meta_and_use(self):
        old = L.LIB
        L.LIB = self.tmp / "library"
        try:
            a, _ = self.new("drive")
            b, _ = self.new("arena")
            d = WORKSHOP / "projects" / a / "assets" / "van"
            tiny_glb(d / "van.glb", names=("body", "wheel_FL", "wheel_FR", "wheel_RL"))
            (WORKSHOP / "projects" / a / "specs" / "blender" / "van.json").write_text(json.dumps({"name": "van", "recipe": "vehicle_rv"}))
            m = L.add(a, "van")
            self.assertEqual((m["type"], m["recipe"], m["model"]["subtype"], m["model"]["style3d"]), ("model", "blender", "vehicle", ["painted"]))
            u = L.use(m["id"], b)
            self.assertEqual(u["recipe"], "specs/blender/van.json")
            self.assertIn("painted", u.get("note", ""))
        finally:
            L.LIB = old


if __name__ == "__main__":
    unittest.main()
