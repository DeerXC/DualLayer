"""Tests of the skin cooker (tools/skin/cook.py), from the project root:  python -m unittest discover -s tools/skin/tests

They cook the generated test figure (tools/skin/figure.py), whose every number is known, and small files built here:
the joints come parents first with the node above them folded in; at rest every skinning matrix is the identity; the
weights of every vertex are bytes that sum to exactly 255; the mirror of a VRM 1.0 / glTF file is in x and of a VRM 0.x
file in z, and keeps every triangle clockwise seen from outside (docs/CONVENTIONS.md); a scale is applied to the places
only; humanoid names name the joints; a VRoid face material is the face, with a sphere on the head; the
MToon part of a material is read (the schema's defaults for a plain one), BLEND is kept; every tangent is unit, square
to its normal, along growing u, and its sign puts the bitangent on the texture's up, mirrored uvs or not; an
expression's moves are its morph targets times their weights, mirrored, on the cooked vertices even when the pieces
are reordered by material; a spring keeps all but its tail joint, each with the place of the next, its colliders
flattened from its groups, gravity mirrored; a spring on a node outside the skins (but its tail) or not a chain is
refused; the look-at's offset is mirrored; the file reads back as written; a file the game cannot take is refused.
"""
import os
import io
import pathlib
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent.parent))

import cook  # noqa: E402
import figure  # noqa: E402
import glb  # noqa: E402

IDENTITY = np.vstack([np.eye(3), np.zeros(3)])


def figure_file(folder, edit=None):
    """The test figure as a .glb in `folder`; edit(js) may change its json first."""
    path = pathlib.Path(folder) / "figure.glb"
    figure.write_figure(path)
    if edit is not None:
        js, binary = glb.read(path)
        edit(js)
        w = glb.Writer()
        w.js, w.blob = js, bytearray(binary)
        w.save(path)
    return path


def tiny(folder, joint_count=1, extensions=None, weights=None):
    """One triangle on a chain of `joint_count` joints, every corner on the last joint."""
    w = glb.Writer()
    pos = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], float)     # counter-clockwise seen from +Z
    nrm = np.tile([0.0, 0.0, 1.0], (3, 1))
    wgt = np.array(weights if weights is not None else [[1, 0, 0, 0]] * 3, float)
    jnt = np.tile([joint_count - 1, 0, 0, 0], (3, 1))
    nodes = [{"name": "j%d" % k, "translation": [0, 0.01, 0]} for k in range(joint_count)]
    for k in range(joint_count - 1):
        nodes[k]["children"] = [k + 1]
    nodes.append({"mesh": 0, "skin": 0})
    w.js["nodes"] = nodes
    w.js["meshes"] = [{"primitives": [{"attributes": {
        "POSITION": w.array(pos, "VEC3", glb.FLOAT), "NORMAL": w.array(nrm, "VEC3", glb.FLOAT),
        "JOINTS_0": w.array(jnt, "VEC4", glb.USHORT), "WEIGHTS_0": w.array(wgt, "VEC4", glb.FLOAT)},
        "indices": w.array(np.array([[0], [1], [2]]), "SCALAR", glb.UINT)}]}]
    inverse = np.tile(np.eye(4), (joint_count, 1, 1))
    inverse[:, 1, 3] = -0.01 * np.arange(1, joint_count + 1)          # joint k stands (k + 1) * 0.01 m up
    w.js["skins"] = [{"joints": list(range(joint_count)),
                      "inverseBindMatrices": w.array(inverse.transpose(0, 2, 1).reshape(-1, 16), "MAT4", glb.FLOAT)}]
    if extensions:
        w.js["extensions"] = extensions
    path = pathlib.Path(folder) / "tiny.glb"
    w.save(path)
    return path


class Figure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.path = figure_file(cls.folder.name)
        cls.cooked, cls.images = cook.cook(cls.path)
        cls.js, cls.binary = glb.read(cls.path)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def test_joints_parents_first_with_humanoid_names(self):
        joints = self.cooked["joints"]
        self.assertEqual([j["name"] for j in joints],
                         ["hips", "spine", "chest", "leftUpperArm", "rightUpperArm", "head", "tail1", "tail2"])
        self.assertEqual([j["parent"] for j in joints], [-1, 0, 1, 2, 2, 2, 5, 6])
        for k, j in enumerate(joints):
            self.assertLess(j["parent"], k)

    def test_root_carries_the_node_above_it(self):
        # the node "figure" (not a joint) lifts everything 0.05 m: the hips' local bind holds it
        self.assertAlmostEqual(self.cooked["joints"][0]["local"][3][1], 0.05, places=6)

    def test_bind_pose_skins_with_the_identity(self):
        globals_ = cook.bind_globals(self.cooked["joints"])
        for joint, g in zip(self.cooked["joints"], globals_):
            np.testing.assert_allclose(cook.compose(joint["inverse"], g), IDENTITY, atol=1e-6)
        self.assertLess(cook.check_bind(self.cooked), 1e-6)

    def test_arm_is_turned_at_rest_and_mirrored(self):
        # the left arm's +Y points along the file's +X, so along the game's -X after the mirror of x
        g = cook.bind_globals(self.cooked["joints"])[3]
        np.testing.assert_allclose(g[1], [-1, 0, 0], atol=1e-6)
        np.testing.assert_allclose(g[3], [-0.12, 1.40, 0], atol=1e-6)

    def test_weights_are_bytes_summing_to_255(self):
        w = self.cooked["weights"].astype(int)
        self.assertTrue(np.all(w.sum(axis=1) == 255))
        self.assertTrue(np.all(self.cooked["joint_ids"] < len(self.cooked["joints"])))
        # the column is blended across its joints: some vertex has two joints of near half each
        self.assertTrue(np.any((w.max(axis=1) <= 140) & (w.max(axis=1) >= 115)))

    def test_mirror_in_x(self):
        source = glb.accessor(self.js, self.binary, self.js["meshes"][0]["primitives"][0]["attributes"]["POSITION"])
        cooked = self.cooked["positions"][:len(source)]
        np.testing.assert_allclose(cooked, source * [-1, 1, 1], atol=1e-6)

    def test_clockwise_seen_from_outside(self):
        p, n = self.cooked["positions"], self.cooked["normals"]
        tri = self.cooked["indices"].reshape(-1, 3)
        face = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
        towards = np.einsum("ij,ij->i", face, n[tri[:, 0]] + n[tri[:, 1]] + n[tri[:, 2]])
        self.assertTrue(np.all(towards > 0), "the outward normal is cross(v1 - v0, v2 - v0) for every triangle")

    def test_normals_unit(self):
        np.testing.assert_allclose(np.linalg.norm(self.cooked["normals"], axis=1), 1.0, atol=1e-6)

    def test_materials_and_parts(self):
        mats, parts = self.cooked["materials"], self.cooked["parts"]
        self.assertEqual([(m["image"], m["alpha"], m["double"], m["shading"]) for m in mats],
                         [(0, cook.OPAQUE, False, cook.CHARACTER), (1, cook.CUTOUT, True, cook.CHARACTER),
                          (2, cook.OPAQUE, False, cook.FACE)])
        self.assertEqual(parts[0]["first"], 0)
        for before, after in zip(parts, parts[1:]):
            self.assertEqual(after["first"], before["first"] + before["count"])
        self.assertEqual(parts[-1]["first"] + parts[-1]["count"], len(self.cooked["indices"]))
        self.assertEqual([ext for _, ext in self.images], ["png", "png", "png"])

    def test_toon(self):
        cloth, flag, face = (m["toon"] for m in self.cooked["materials"])
        self.assertTrue(cloth["mtoon"] and face["mtoon"])
        np.testing.assert_allclose(cloth["shade"], [0.62, 0.67, 0.93])
        self.assertAlmostEqual(cloth["shift"], -0.05)
        self.assertAlmostEqual(cloth["toony"], 0.95)
        self.assertEqual((cloth["outline_mode"], cloth["outline_width"]), (1, 0.002))
        self.assertEqual(face["shade_image"], 2)          # VRoid multiplies the shade by the base colour texture
        self.assertEqual(face["queue"], -1)
        self.assertAlmostEqual(face["gi"], 0.9)           # left out: the schema's default
        # a plain glTF material: no MToon, the schema's defaults
        self.assertFalse(flag["mtoon"])
        self.assertEqual((flag["shade"], flag["toony"], flag["rim_power"], flag["shade_image"]),
                         ([1.0] * 3, 0.9, 5.0, -1))

    def test_tangents(self):
        t, n = self.cooked["tangents"], self.cooked["normals"]
        np.testing.assert_allclose(np.linalg.norm(t[:, :3], axis=1), 1.0, atol=1e-6)
        self.assertLess(np.abs(np.sum(t[:, :3] * n, axis=1)).max(), 1e-6)
        self.assertTrue(np.all(np.abs(t[:, 3]) == 1.0))

    def test_expressions(self):
        by_name = {e["name"]: e for e in self.cooked["expressions"]}
        self.assertEqual(list(by_name), ["surprised", "nose"])        # presets first, then the custom ones
        surprised, nose = by_name["surprised"], by_name["nose"]
        self.assertEqual(len(surprised["moves"]), 4)                  # the tip of the nose: one corner of 4 facets
        for vertex, delta in surprised["moves"]:
            np.testing.assert_allclose(delta, [0, 0, 0.02], atol=1e-7)   # 4 cm at weight 0.5; z is not mirrored
            self.assertGreater(self.cooked["positions"][vertex][2], figure.HEAD_RADIUS)    # the tip is out front
        self.assertEqual([v for v, _ in nose["moves"]], [v for v, _ in surprised["moves"]])
        self.assertEqual((surprised["binary"], nose["binary"]), (False, True))
        self.assertEqual(nose["overrides"], [cook.OVERRIDES["block"], 0, 0])

    def test_spring_and_colliders(self):
        (spring,) = self.cooked["springs"]
        names = [j["name"] for j in self.cooked["joints"]]
        self.assertEqual([names[r["joint"]] for r in spring["joints"]], ["tail1", "tail2"])   # tail_end is no record
        self.assertEqual(names[spring["centre"]], "hips")
        for r in spring["joints"]:
            np.testing.assert_allclose(r["tail"], [0, 0.2, 0], atol=1e-6)    # the next joint 0.2 m along its +Y
        np.testing.assert_allclose(spring["joints"][0]["gravity_dir"], [-0.6, -0.8, 0], atol=1e-6)   # mirrored x
        self.assertEqual(spring["colliders"], [0, 1])          # groups [head], [back, head] flattened, once each
        sphere, capsule = self.cooked["colliders"]
        self.assertEqual((names[sphere["joint"]], sphere["shape"], sphere["radius"]), ("head", cook.SPHERE, 0.15))
        self.assertEqual((names[capsule["joint"]], capsule["shape"]), ("chest", cook.CAPSULE))
        np.testing.assert_allclose(capsule["offset"], [-0.01, 0.1, -0.1], atol=1e-7)
        np.testing.assert_allclose(capsule["tail"], [-0.01, 0.4, -0.1], atol=1e-7)

    def test_look(self):
        look = self.cooked["look"]
        self.assertEqual(look["type"], cook.LOOK_BONE)
        np.testing.assert_allclose(look["offset"], [-0.01, 0.06, 0.02], atol=1e-7)
        self.assertEqual(look["maps"], [[90, 8], [90, 12], [90, 10], [60, 10]])

    def test_face_sphere_on_the_head(self):
        joint, centre = self.cooked["face_joint"], self.cooked["face_centre"]
        self.assertEqual(self.cooked["joints"][joint]["name"], "head")
        np.testing.assert_allclose(centre, figure.HEAD_CENTRE, atol=0.03)   # the nose moves the box a little forward
        self.assertGreater(centre[2], 0.0, "the figure faces +Z in the game too (a mirror in x)")

    def test_file_reads_back(self):
        with tempfile.TemporaryDirectory(dir=cook.ROOT / "build") as out:
            target = pathlib.Path(out) / "f.dls"
            cooked = cook.cook_file(self.path, target)
            back = cook.read_dls(target)
            self.assertTrue((pathlib.Path(out) / "f_1.png").is_file())
            self.assertTrue(back["materials"][0]["texture"].endswith("/f_0.png"))
            self.assertFalse(os.path.isabs(back["materials"][0]["texture"]))
            for key in ("positions", "normals", "uvs"):
                np.testing.assert_allclose(back[key], cooked[key], atol=1e-6)
            for key in ("joint_ids", "weights", "indices"):
                np.testing.assert_array_equal(back[key], cooked[key])
            self.assertEqual([m["shading"] for m in back["materials"]], [m["shading"] for m in cooked["materials"]])
            self.assertEqual(back["face_joint"], cooked["face_joint"])
            np.testing.assert_allclose(back["face_centre"], cooked["face_centre"], atol=1e-6)
            for a, b in zip(back["joints"], cooked["joints"]):
                self.assertEqual((a["parent"], a["name"]), (b["parent"], b["name"]))
                np.testing.assert_allclose(a["local"], b["local"], atol=1e-6)
            np.testing.assert_allclose(back["tangents"], cooked["tangents"], atol=1e-6)
            face = back["materials"][2]["toon"]
            self.assertTrue(face["mtoon"] and face["shade_texture"].endswith("/f_2.png"))
            np.testing.assert_allclose(face["shade"], [0.93, 0.62, 0.71], atol=1e-6)
            self.assertEqual((face["queue"], back["materials"][0]["toon"]["outline_mode"]), (-1, 1))
            self.assertEqual([(e["name"], e["binary"], e["overrides"], [v for v, _ in e["moves"]])
                              for e in back["expressions"]],
                             [(e["name"], e["binary"], e["overrides"], [v for v, _ in e["moves"]])
                              for e in cooked["expressions"]])
            np.testing.assert_allclose(back["expressions"][0]["moves"][0][1], [0, 0, 0.02], atol=1e-7)
            (spring,), (expected,) = back["springs"], cooked["springs"]
            self.assertEqual((spring["name"], spring["centre"], spring["colliders"]),
                             (expected["name"], expected["centre"], expected["colliders"]))
            for a, b in zip(spring["joints"], expected["joints"]):
                self.assertEqual(a["joint"], b["joint"])
                for key in ("tail", "gravity_dir"):
                    np.testing.assert_allclose(a[key], b[key], atol=1e-6)
                for key in ("hit_radius", "stiffness", "gravity_power", "drag"):
                    self.assertAlmostEqual(a[key], b[key], places=6)
            for a, b in zip(back["colliders"], cooked["colliders"]):
                self.assertEqual((a["joint"], a["shape"]), (b["joint"], b["shape"]))
                np.testing.assert_allclose(a["offset"] + a["tail"] + [a["radius"]],
                                           b["offset"] + b["tail"] + [b["radius"]], atol=1e-6)
            self.assertEqual(back["look"]["type"], cooked["look"]["type"])
            np.testing.assert_allclose(back["look"]["offset"], cooked["look"]["offset"], atol=1e-7)


class Shading(unittest.TestCase):
    def test_face_by_the_words_of_vroid(self):
        for name in ("F00_000_00_FaceMouth_00_FACE (Instance)", "N00_000_00_Face_00_SKIN", "EyeIris", "x.EyeWhite"):
            self.assertTrue(cook.is_face(name), name)
        for name in ("Surface", "Grey_cloth", "N00_000_00_HairBack_00_HAIR", "", None):
            self.assertFalse(cook.is_face(name), name)

    def test_body_by_the_words_of_vroid(self):
        self.assertTrue(cook.is_body("N00_000_00_Body_00_SKIN"))
        self.assertTrue(cook.is_body("N00_000_00_Body_00_SKIN (Instance)"))
        self.assertFalse(cook.is_body("N00_000_00_Face_00_SKIN"))
        self.assertFalse(cook.is_body("N00_007_01_Tops_01_CLOTH"))
        self.assertFalse(cook.is_body("Bodysuit_CLOTH"))
        self.assertFalse(cook.is_body(None))

    def test_no_face_no_sphere(self):
        with tempfile.TemporaryDirectory() as folder:
            cooked, _ = cook.cook(tiny_tall(folder))
        self.assertEqual(cooked["face_joint"], -1)
        self.assertEqual([m["shading"] for m in cooked["materials"]], [cook.CHARACTER])


class Files(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.folder.cleanup()

    def test_the_look_over_the_file(self):
        """A table of the look replaces the values of the materials whose name holds its name, and no others."""
        def material(name):
            return {"name": name, "factor": [1.0] * 4, "toon": {"shade": [1.0] * 3, "shift": 0.0}}
        look = pathlib.Path(self.folder.name) / "look.toml"
        look.write_text("[_HAIR]\nshade = [0.5, 0.6, 0.7]\nshift = -0.2\nfactor = [2, 2, 3, 1]\n")
        hair, skin = material("N00_HairBack_00_HAIR"), material("N00_Body_00_SKIN")
        cook.apply_look([hair, skin], look)
        self.assertEqual((hair["toon"], hair["factor"]), ({"shade": [0.5, 0.6, 0.7], "shift": -0.2}, [2, 2, 3, 1]))
        self.assertEqual(skin, material("N00_Body_00_SKIN"))
        for bad in ("[Shoes]\nshift = 1\n", "[_HAIR]\nshade = 1\n", "[_HAIR]\ncolour = 1\n", "[_HAIR\n"):
            look.write_text(bad)
            with self.assertRaises(cook.CookError):
                cook.apply_look([hair, skin], look)

    def test_the_face_at_rest(self):
        """A resting weight moves the vertices for good, and the expression from there still ends where it did."""
        cooked = {"positions": np.zeros((2, 3)), "expressions": [
            {"name": "blink", "moves": [(1, [0.0, -0.01, 0.0])]}, {"name": "happy", "moves": [(1, [0.0, 0.02, 0.0])]}]}
        cook.rest_face(cooked, {"blink": 0.25})
        np.testing.assert_allclose(cooked["positions"], [[0, 0, 0], [0, -0.0025, 0]])
        np.testing.assert_allclose(cooked["expressions"][0]["moves"][0][1], [0, -0.0075, 0])
        np.testing.assert_allclose(cooked["expressions"][1]["moves"][0][1], [0, 0.02, 0])
        for bad in ({"wink": 0.1}, {"blink": 1.5}):
            with self.assertRaises(cook.CookError):
                cook.rest_face(cooked, bad)

    def test_the_body_tucked_in(self):
        """The body under the cloth moves in along its normal, the body at the hem and beyond the cloth stays."""
        y = [0.5, 1.0, 0.75, 0.5, 0.2]                              # two of the skirt, then the body's: under it, at its hem, below
        cooked = {"positions": np.array([(0.11, v, 0.0) for v in y[:2]] + [(0.10, v, 0.0) for v in y[2:]] + [(0.11, 0.75, 0.0)]),
                  "normals": np.array([(1.0, 0.0, 0.0)] * 6), "indices": np.array([0, 1, 5, 2, 3, 4]),
                  "parts": [{"material": 0, "first": 0, "count": 3}, {"material": 1, "first": 3, "count": 3}],
                  "materials": [{"name": "Bottoms", "body": False}, {"name": "Body", "body": True}]}
        self.assertEqual(cook.tuck_under(cooked, "Bottoms"), 1)
        np.testing.assert_allclose(cooked["positions"][2:5, 0], (0.10 - cook.TUCK, 0.10, 0.10))
        with self.assertRaises(cook.CookError):
            cook.tuck_under(cooked, "Cape")

    def test_the_catchlight(self):
        """A spot lies at its share of each iris, clear around it."""
        picture = np.zeros((40, 80, 4), np.uint8)
        picture[10:30, 10:30] = picture[10:30, 50:70] = 255          # two irises of 20 pixels
        data = io.BytesIO()
        Image.fromarray(picture).save(data, "PNG")
        images = [(data.getvalue(), "png"), (b"", "png")]
        cook.paint_catchlight({"materials": [{"image": 0}, {"image": 1}]}, images, 1, [[0.25, 0.5, 0.2]])
        alpha = np.asarray(Image.open(io.BytesIO(images[1][0])))[..., 3]
        self.assertEqual((alpha[20, 15], alpha[20, 55], alpha[20, 25], alpha[2, 15]), (255, 255, 0, 0))

    def lock(self, drop, ahead):
        """A lock as VRoid writes it: two sheets of 5 rows of three, square to the end, then a cap at each end; it falls by
        `drop` metres from 1.7 and its tip hangs `ahead` (z)."""
        places, uvs, corners = [], [], []
        for side in (1, -1):
            first = len(places)
            for row in range(5):
                for k in (-1, 0, 1):
                    places.append((0.01 * k * side, 1.7 - drop * row / 4, ahead * row / 4 + 0.002 * side * (k == 0)))
                    uvs.append((0.1 + 0.1 * k, row / 4))
            for row in range(4):
                for k in (0, 1):
                    a = first + 3 * row + k
                    corners += [(a, a + 1, a + 3), (a + 1, a + 4, a + 3)]
        for row in (0, 4):                                          # the caps: edge, ridge, edge, ridge
            first = len(places)
            for k in (0, 1, 2, 16):
                places.append(places[3 * row + k])
                uvs.append((0.1, row / 4))
            corners += [(first, first + 1, first + 2), (first, first + 2, first + 3)]
        positions = np.array(places)
        return {"positions": positions, "normals": np.tile([0.0, 0.0, 1.0], (len(positions), 1)), "uvs": np.array(uvs),
                "indices": np.array(corners).reshape(-1), "materials": [{"name": "Hair_00_HAIR"}],
                "parts": [{"material": 0, "first": 0, "count": 3 * len(corners)}],
                "joint_ids": np.arange(4 * len(positions)).reshape(-1, 4), "weights": np.full((len(positions), 4), 64)}

    def test_the_cut(self):
        """A lock of the fringe ends in a point at its height, drawn aside, its root where it was; one further back keeps its
        length and is a point too; a thread is dropped."""
        cooked = self.lock(0.2, 0.08)
        old, tips = cooked["positions"].copy(), [12, 13, 14, 27, 28, 29, 34, 35, 36, 37]
        self.assertEqual(cook.cut_hair(cooked, "Hair", [[-0.1, 1.55, 0.004, 1.0], [0.1, 1.55, 0.004, 1.0]]), (1, 0))
        np.testing.assert_allclose(cooked["positions"][:3], old[:3], atol=1e-9)
        np.testing.assert_allclose(np.ptp(cooked["positions"][tips], 0), 0, atol=1e-9)
        np.testing.assert_allclose(cooked["positions"][12, :2], (0.004, 1.55), atol=1e-6)
        cooked = self.lock(0.2, 0.01)
        self.assertEqual(cook.cut_hair(cooked, "Hair", [[0.0, 1.55, 0.0, 1.0]]), (0, 0))
        np.testing.assert_allclose(cooked["positions"][tips, 1], 1.5, atol=1e-9)
        np.testing.assert_allclose(np.ptp(cooked["positions"][tips], 0), 0, atol=1e-9)
        cooked = self.lock(0.2, 0.01)
        cooked["positions"][:, 0] *= 0.1
        self.assertEqual(cook.cut_hair(cooked, "Hair", [[0.0, 1.55, 0.0, 1.0]]), (0, 1))
        for key in ("positions", "normals", "joint_ids"):           # one point in every pose, whatever its joints do
            np.testing.assert_allclose(np.ptp(cooked[key], 0), 0, atol=1e-9)

    def test_the_band(self):
        """A piece of the band is whole in its middle, comes to nothing at its ends and is not beyond them; its upper edge is
        one arc: it only rises to the middle and falls from it."""
        look = {"band": [50.0, 6.0, 5.0], "pieces": [[-30, 30]]}
        about, turn = np.meshgrid(np.arange(-60, 61), np.arange(30, 80, 0.25))
        band = cook.light_band(look, about.astype(float), turn)
        self.assertGreater(band[(turn == 50) & (about == 0)][0], 0.99)
        self.assertEqual(band[np.abs(about) > 30].max(), 0)
        top = np.array([turn[band[:, k] > 0.5, k].min() for k in range(36, 85)])
        self.assertTrue((np.diff(top[:24]) <= 0).all() and (np.diff(top[25:]) >= 0).all())

    def test_the_hair(self):
        """A lock lies on a strip of its picture from edge to edge, root above tip, lighter at the tip; the same at every cook."""
        look = {"root": [30, 30, 50], "middle": [40, 45, 70], "tip": [80, 90, 130], "deep": [20, 20, 30],
                "band": [70.0, 20.0, 5.0], "pieces": [[-179, 180]]}
        outs = []
        for _ in range(2):
            cooked, images = self.lock(0.2, 0.08), [None, None]
            cooked["materials"][0].update(image=0, toon={"emissive_image": 1})
            cook.paint_hair(cooked, images, 0, look)
            outs.append([np.asarray(Image.open(io.BytesIO(data))).astype(int) for data, _ in images])
        u, v = cooked["uvs"][:15].T
        self.assertTrue(0 < u.min() < u.max() < 1 and (np.diff(v[::3]) > 0).all())
        for k in range(2):
            np.testing.assert_array_equal(outs[0][k], outs[1][k])
        colour = outs[0][0][..., :3].sum(2)
        self.assertGreater(colour[-1].mean(), colour[0].mean())
        self.assertGreater(outs[0][1].max(), 250)

    def test_the_lids(self):
        """A line is drawn where it lies on the face, on both eyes, and what was in the picture before is gone."""
        places = np.array([(x, y, 0.0) for s in (1, -1) for x, y in ((0.02 * s, 1.50), (0.08 * s, 1.50), (0.08 * s, 1.54), (0.02 * s, 1.54))])
        uvs = np.array([(0.05, 0.9), (0.45, 0.9), (0.45, 0.1), (0.05, 0.1), (0.95, 0.9), (0.55, 0.9), (0.55, 0.1), (0.95, 0.1)])
        cooked = {"positions": places, "uvs": uvs, "indices": np.array([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7]),
                  "materials": [{"name": "Eyeline", "image": 0}], "parts": [{"material": 0, "first": 0, "count": 12}]}
        data = io.BytesIO()
        Image.new("RGBA", (128, 64), (255, 0, 0, 255)).save(data, "PNG")
        images = [(data.getvalue(), "png")]
        cook.paint_lids(cooked, images, 0, [[[20, 40, 60], [0.03, 1.52, 0.004], [0.07, 1.52, 0.004]]])
        out = np.asarray(Image.open(io.BytesIO(images[0][0])))
        self.assertEqual(out.shape, (128, 256, 4))
        for column in (64, 192):                                    # the middle of each eye
            self.assertEqual(tuple(out[64, column]), (20, 40, 60, 255))
            self.assertEqual(out[30, column, 3], 0)

    def test_the_ears(self):
        cooked = {"positions": np.array([[0.10, 0, -0.02], [-0.10, 0, -0.02], [0.10, 0, 0.02], [0.05, 0, -0.02]]),
                  "indices": np.arange(4), "materials": [{"name": "N00_000_00_Face_00_SKIN"}],
                  "parts": [{"material": 0, "first": 0, "count": 4}]}
        self.assertEqual(cook.flatten_ears(cooked, side=0.08, behind=0.0, keep=0.5), 2)
        np.testing.assert_allclose(cooked["positions"][:, 0], [0.09, -0.09, 0.10, 0.05])

    def test_the_springs(self):
        cooked = {"springs": [{"name": "Hair", "joints": [{"drag": 0.4, "stiffness": 0.8}]},
                              {"name": "Bust", "joints": [{"drag": 0.1, "stiffness": 0.7}]}]}
        cook.set_springs(cooked, {"Hair": {"drag": 0.5}})
        self.assertEqual(cooked["springs"][0]["joints"][0], {"drag": 0.5, "stiffness": 0.8})
        self.assertEqual(cooked["springs"][1]["joints"][0]["drag"], 0.1)
        for bad in ({"Tail": {"drag": 0.5}}, {"Hair": {"weight": 1}}):
            with self.assertRaises(cook.CookError):
                cook.set_springs(cooked, bad)

    def test_the_ramp(self):
        """The first colour at the top of what the picture shows, the last at its foot, clear parts not counted."""
        picture = np.zeros((40, 8, 4), np.uint8)
        picture[10:30] = (128, 128, 128, 255)
        data = io.BytesIO()
        Image.fromarray(picture).save(data, "PNG")
        images = [(data.getvalue(), "png")]
        cook.paint_ramp(images, 0, [[0.25, 1.0, 1.0], [1.0, 1.0, 0.25]])
        out = np.asarray(Image.open(io.BytesIO(images[0][0]))).astype(int)
        self.assertLess(out[10, 4, 0], 75)
        self.assertGreater(out[29, 4, 0], 126)
        self.assertLess(out[29, 4, 2], 75)

    def test_seen_through_the_hair(self):
        self.assertTrue(cook.shows_through("N00_000_00_FaceBrow_00_FACE"))
        self.assertFalse(cook.shows_through("N00_000_00_FaceEyeline_00_FACE") or cook.shows_through("N00_000_00_Face_00_SKIN"))

    def test_tights_on_the_body(self):
        def body(js):
            js["materials"][0]["name"] = "N00_000_00_Body_00_SKIN"
        source = figure_file(self.folder.name, body)
        mask = pathlib.Path(self.folder.name) / "mask.png"
        Image.new("RGB", (8, 8), (90, 30, 0)).save(mask)
        with tempfile.TemporaryDirectory(dir=cook.ROOT / "build") as out:
            target = pathlib.Path(out) / "f.dls"
            cook.cook_file(source, target, tights=mask)
            back = cook.read_dls(target)
            toons = [m["toon"] for m in back["materials"]]
            self.assertTrue(toons[0]["tights_texture"].endswith("/f_3.png"))
            self.assertEqual([t["tights_texture"] for t in toons[1:]], ["", ""])
            self.assertEqual(Image.open(pathlib.Path(out) / "f_3.png").getpixel((4, 4)), (90, 30, 0))
            # no body material, or a mask that is no PNG: refused
            with self.assertRaises(cook.CookError):
                cook.cook_file(self.path_without_body(), target, tights=mask)
            (pathlib.Path(self.folder.name) / "mask.txt").write_text("not a picture")
            with self.assertRaises(cook.CookError):
                cook.cook_file(source, target, tights=pathlib.Path(self.folder.name) / "mask.txt")
            with self.assertRaises(cook.CookError):  # not there: a CookError, which main() prints as one line
                cook.cook_file(source, target, tights=pathlib.Path(self.folder.name) / "missing.png")

    def path_without_body(self):
        folder = pathlib.Path(self.folder.name) / "plain"
        folder.mkdir(exist_ok=True)
        return figure_file(str(folder))

    def test_vrm0_mirrors_z(self):
        cooked, _ = cook.cook(tiny_tall(self.folder.name, {"VRM": {"humanoid": {"humanBones": [
            {"bone": "hips", "node": 0}]}}}))
        np.testing.assert_allclose(cooked["positions"][:, 2], [0, 0, -0.5], atol=1e-6)
        np.testing.assert_allclose(cooked["positions"][:, 0], [0, 1, 0], atol=1e-6)
        self.assertEqual(cooked["joints"][0]["name"], "hips")

    def test_scale_moves_places_not_turns(self):
        cooked, _ = cook.cook(tiny_tall(self.folder.name), scale=2.0)
        self.assertAlmostEqual(np.ptp(cooked["positions"][:, 1]), 2.0, places=6)
        self.assertAlmostEqual(cooked["joints"][0]["local"][3][1], 0.02, places=6)
        np.testing.assert_allclose(cooked["joints"][0]["local"][:3], np.eye(3), atol=1e-6)
        self.assertLess(cook.check_bind(cooked), 1e-6)

    def test_too_many_joints(self):
        with self.assertRaises(cook.CookError):
            cook.cook(tiny(self.folder.name, joint_count=cook.MAX_JOINTS + 1))

    def test_no_weight(self):
        with self.assertRaises(cook.CookError):
            cook.cook(tiny_tall(self.folder.name, weights=[[0, 0, 0, 0]] * 3))

    def test_no_joints_attribute(self):
        def drop(js):
            del js["meshes"][0]["primitives"][0]["attributes"]["JOINTS_0"]
        with self.assertRaises(cook.CookError):
            cook.cook(figure_file(self.folder.name, drop))

    def test_too_small_asks_for_a_scale(self):
        with self.assertRaises(cook.CookError):
            cook.cook(tiny_tall(self.folder.name), scale=0.01)

    def test_blend_is_kept(self):
        def blend(js):
            js["materials"][1]["alphaMode"] = "BLEND"
        cooked, _ = cook.cook(figure_file(self.folder.name, blend))
        self.assertEqual(cooked["materials"][1]["alpha"], cook.BLEND)

    def test_spring_on_a_node_outside_the_skins(self):
        def outside(js):        # the chain starts at tail_end, which no skin holds, and swings a node below it
            js["nodes"].append({"name": "beyond", "translation": [0, 0.1, 0]})
            js["nodes"][9]["children"] = [len(js["nodes"]) - 1]
            js["extensions"]["VRMC_springBone"]["springs"][0]["joints"] = [{"node": 9}, {"node": len(js["nodes"]) - 1}]
        with self.assertRaises(cook.CookError):
            cook.cook(figure_file(self.folder.name, outside))

    def test_spring_not_a_chain(self):
        def skip(js):           # tail1 straight to tail_end, past tail2
            js["extensions"]["VRMC_springBone"]["springs"][0]["joints"] = [{"node": 7}, {"node": 9}]
        with self.assertRaises(cook.CookError):
            cook.cook(figure_file(self.folder.name, skip))

    def test_expression_on_pieces_reordered(self):
        # two primitives on one vertex array; the second has the lower material, so it is cooked first: the move of
        # source vertex 5 must land on the cooked vertex that sits where vertex 5 was
        path = two_on_one(self.folder.name)
        js, binary = glb.read(path)
        w = glb.Writer()
        w.js, w.blob = js, bytearray(binary)
        delta = np.zeros((7, 3), np.float32)
        delta[5] = (0.1, 0.0, 0.0)
        target = {"POSITION": w.array(delta, "VEC3", glb.FLOAT)}
        first, second = js["meshes"][0]["primitives"]
        first["material"], second["material"] = 1, 0
        first["targets"] = second["targets"] = [target]
        js["materials"] = [{"name": "a"}, {"name": "b"}]
        js["extensions"] = {"VRMC_vrm": {"expressions": {"preset": {"happy": {
            "morphTargetBinds": [{"node": 1, "index": 0, "weight": 1.0}]}}}}}
        w.save(path)
        cooked, _ = cook.cook(path)
        (move,) = cooked["expressions"][0]["moves"]
        vertex, d = move
        np.testing.assert_allclose(cooked["positions"][vertex], [-2, 1.5, 0.5], atol=1e-6)   # vertex 5, x mirrored
        np.testing.assert_allclose(d, [-0.1, 0, 0], atol=1e-7)
        self.assertLess(vertex, 3, "the second primitive comes first: its material is the lower")

    def test_capsule_tail_defaults_to_the_joint(self):
        def no_tail(js):        # the chest's capsule without its tail: from its offset to the joint's origin
            for col in js["extensions"]["VRMC_springBone"]["colliders"]:
                col["shape"].get("capsule", {}).pop("tail", None)
        cooked, _ = cook.cook(figure_file(self.folder.name, no_tail))
        capsule = [col for col in cooked["colliders"] if col["shape"] == cook.CAPSULE][0]
        np.testing.assert_allclose(capsule["tail"], [0, 0, 0], atol=1e-7)
        self.assertGreater(np.linalg.norm(capsule["offset"]), 0.1)

    def test_target_without_positions_moves_nothing(self):
        def normals_only(js):   # the nose's target keeps only normals (glTF allows it)
            for mesh in js["meshes"]:
                for prim in mesh["primitives"]:
                    prim["targets"] = [{"NORMAL": t["POSITION"]} for t in prim.get("targets", [])]
        cooked, _ = cook.cook(figure_file(self.folder.name, normals_only))
        self.assertEqual([len(e["moves"]) for e in cooked["expressions"]], [0, 0])

    def test_long_expression_names_alike_once_cut(self):
        def alike(js):          # two names of 11 kana (33 bytes) with the same first 10 (30 bytes)
            found = js["extensions"]["VRMC_vrm"]["expressions"]
            nose = found["custom"].pop("nose")
            found["custom"] = {"\u3042" * 10 + "\u3044": nose, "\u3042" * 10 + "\u3046": dict(nose)}
        with self.assertRaises(cook.CookError):
            cook.cook(figure_file(self.folder.name, alike))

    def test_shared_vertices_cooked_once(self):
        cooked, _ = cook.cook(two_on_one(self.folder.name))
        self.assertEqual(len(cooked["positions"]), 6)                # 7 shared, 6 used; not 7 per primitive
        self.assertEqual(len(cooked["indices"]), 6)
        corners = cooked["positions"][cooked["indices"]]
        np.testing.assert_allclose(np.sort(corners[:, 1]), [0, 0, 0, 0, 1, 1.5], atol=1e-6)


def tiny_tall(folder, extensions=None, weights=None):
    """tiny() with the triangle 1 m tall (y) and 0.5 m deep (z), so the height check passes."""
    path = tiny(folder, extensions=extensions, weights=weights)
    js, binary = glb.read(path)
    pos = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0.5]], np.float32)
    w = glb.Writer()
    w.js, w.blob = js, bytearray(binary)
    js["meshes"][0]["primitives"][0]["attributes"]["POSITION"] = w.array(pos, "VEC3", glb.FLOAT)
    w.save(path)
    return path


def two_on_one(folder):
    """tiny_tall() made into two primitives on one shared vertex array of 7, the last one unused (as VRoid does)."""
    path = tiny_tall(folder)
    js, binary = glb.read(path)
    pos = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0.5], [2, 0, 0], [3, 0, 0], [2, 1.5, 0.5], [0, 0.5, 0]], np.float32)
    w = glb.Writer()
    w.js, w.blob = js, bytearray(binary)
    attrs = {"POSITION": w.array(pos, "VEC3", glb.FLOAT),
             "NORMAL": w.array(np.tile([0.0, 0.0, 1.0], (7, 1)), "VEC3", glb.FLOAT),
             "JOINTS_0": w.array(np.zeros((7, 4)), "VEC4", glb.USHORT),
             "WEIGHTS_0": w.array(np.tile([1.0, 0, 0, 0], (7, 1)), "VEC4", glb.FLOAT)}
    js["meshes"][0]["primitives"] = [
        {"attributes": attrs, "indices": w.array(np.array([[0], [1], [2]]), "SCALAR", glb.UINT)},
        {"attributes": attrs, "indices": w.array(np.array([[3], [4], [5]]), "SCALAR", glb.UINT)}]
    w.save(path)
    return path


class Tangents(unittest.TestCase):
    """A unit square in the plane z = 0 facing +z, its uvs as an image laid on it: u to the right (+x), v down (-y),
    so the texture's up is +y."""
    POS = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float)
    NRM = np.tile([0.0, 0.0, 1.0], (4, 1))
    TRIS = np.array([0, 2, 1, 0, 3, 2])

    def bitangent(self, t):
        return np.cross(self.NRM, t[:, :3]) * t[:, 3:4]

    def test_along_u_with_up_on_the_texture(self):
        uv = np.column_stack([self.POS[:, 0], 1 - self.POS[:, 1]])
        t = cook.tangents(self.POS, self.NRM, uv, self.TRIS)
        np.testing.assert_allclose(t[:, :3], np.tile([1.0, 0, 0], (4, 1)), atol=1e-9)
        np.testing.assert_allclose(self.bitangent(t), np.tile([0, 1.0, 0], (4, 1)), atol=1e-9)

    def test_mirrored_uvs_turn_the_sign(self):
        uv = np.column_stack([1 - self.POS[:, 0], 1 - self.POS[:, 1]])      # u runs to the left
        t = cook.tangents(self.POS, self.NRM, uv, self.TRIS)
        np.testing.assert_allclose(t[:, :3], np.tile([-1.0, 0, 0], (4, 1)), atol=1e-9)
        self.assertTrue(np.all(t[:, 3] == -1.0))
        np.testing.assert_allclose(self.bitangent(t), np.tile([0, 1.0, 0], (4, 1)), atol=1e-9)

    def test_no_uvs_still_square_to_the_normal(self):
        t = cook.tangents(self.POS, self.NRM, np.zeros((4, 2)), self.TRIS)
        np.testing.assert_allclose(np.linalg.norm(t[:, :3], axis=1), 1.0, atol=1e-9)
        np.testing.assert_allclose(t[:, :3] @ [0, 0, 1.0], 0.0, atol=1e-9)


class Names(unittest.TestCase):
    def test_cut_before_a_character_that_does_not_fit(self):
        data = cook.fixed("\u3042" * 11, 32)    # 33 bytes of UTF-8: the eleventh character does not fit
        self.assertEqual(len(data), 32)
        self.assertEqual(data.split(b"\0")[0].decode("utf-8"), "\u3042" * 10)

    def test_short_name_kept(self):
        self.assertEqual(cook.fixed("hips", 8), b"hips\0\0\0\0")


class Sizes(unittest.TestCase):
    def test_toon_part_is_toon_bytes(self):
        toon = cook.read_toon({}, {})
        self.assertEqual(len(cook.write_toon(toon, lambda image: "")), cook.TOON_BYTES)


class Weights(unittest.TestCase):
    def test_quantize_sums_to_255(self):
        rng = np.random.default_rng(7)
        w = rng.random((1000, 4)) ** 3
        q = cook.quantize_weights(w).astype(int)
        self.assertTrue(np.all(q.sum(axis=1) == 255))
        np.testing.assert_allclose(q / 255.0, w / w.sum(axis=1, keepdims=True), atol=1.0 / 255)

    def test_thirds(self):
        q = cook.quantize_weights([[1, 1, 1, 0]])
        self.assertEqual(sorted(q[0].tolist()), [0, 85, 85, 85])


class HairHits(unittest.TestCase):
    """widen_hits: a strand of one joint hanging down 0.2 m from the origin, its 16 vertices 2 cm round the bone, and
    a ball beside the tail whose surface is `room` metres from it."""

    def cooked(self, room, name="Hair", count=16):
        eye = np.vstack([np.eye(3), np.zeros(3)])
        joints = [{"parent": -1, "name": "J_Sec_Hair1_01", "local": eye, "inverse": eye}]
        a = np.linspace(0.0, 2.0 * np.pi, count, endpoint=False)
        ring = np.stack([0.02 * np.cos(a), -0.1 * np.ones(count), 0.02 * np.sin(a)], axis=1)
        ids = np.zeros((count, 4), np.uint8)
        weights = np.zeros((count, 4), np.uint8)
        weights[:, 0] = 255
        collider = {"joint": 0, "shape": cook.SPHERE, "offset": [0.1 + room, -0.2, 0.0], "tail": [0.0] * 3, "radius": 0.1}
        spring = {"name": name, "centre": -1, "colliders": [0],
                  "joints": [{"joint": 0, "tail": [0.0, -0.2, 0.0], "hit_radius": 0.005}]}
        return {"joints": joints, "positions": ring, "joint_ids": ids, "weights": weights,
                "springs": [spring], "colliders": [collider]}

    def test_strand_thickness_when_there_is_room(self):
        c = self.cooked(room=0.05)
        cook.widen_hits(c)
        self.assertAlmostEqual(c["springs"][0]["joints"][0]["hit_radius"], 0.02, places=6)

    def test_room_at_rest_caps_it(self):
        c = self.cooked(room=0.012)
        cook.widen_hits(c)
        self.assertAlmostEqual(c["springs"][0]["joints"][0]["hit_radius"], 0.012, places=6)

    def test_never_smaller_than_vroid(self):
        c = self.cooked(room=0.001)
        cook.widen_hits(c)
        self.assertAlmostEqual(c["springs"][0]["joints"][0]["hit_radius"], 0.005, places=6)

    def test_a_capsule_caps_it_too(self):
        # the ball made a capsule lying along the bone beside the tail, `room` from it: its middle is nearest the tail
        c = self.cooked(room=0.012)
        col = c["colliders"][0]
        col["shape"] = cook.CAPSULE
        col["offset"] = [0.112, -0.3, 0.0]
        col["tail"] = [0.112, -0.1, 0.0]
        cook.widen_hits(c)
        self.assertAlmostEqual(c["springs"][0]["joints"][0]["hit_radius"], 0.012, places=6)

    def test_other_springs_are_left(self):
        c = self.cooked(room=0.05, name="Skirt")
        cook.widen_hits(c)
        self.assertEqual(c["springs"][0]["joints"][0]["hit_radius"], 0.005)


class EarBalls(unittest.TestCase):
    def test_a_ball_in_each_ear(self):
        # a head 0.1 m wide each side at the joint "head" (1.5 m up); its widest skin, the ears, 0.06 m tall
        at = np.vstack([np.eye(3), [0.0, 1.5, 0.0]])
        inverse = np.vstack([np.eye(3), [0.0, -1.5, 0.0]])
        joints = [{"parent": -1, "name": "head", "local": at, "inverse": inverse}]
        skin = [(x, 1.5 + y, 0.0) for x in (-0.1, -0.05, 0.0, 0.05, 0.1) for y in (-0.03, 0.0, 0.03)]
        weights = np.zeros((len(skin), 4), np.uint8)
        weights[:, 0] = 255
        cooked = {"joints": joints, "positions": np.array(skin), "joint_ids": np.zeros((len(skin), 4), np.uint8),
                  "weights": weights, "indices": np.arange(len(skin), dtype=np.uint32),
                  "parts": [{"material": 0, "first": 0, "count": len(skin)}], "materials": [{"body": True}],
                  "colliders": [], "springs": [{"name": "Hair", "colliders": [], "joints": []},
                                               {"name": "Skirt", "colliders": [], "joints": []}]}
        balls = cook.ear_balls(cooked)
        self.assertEqual(len(balls), 2)
        for (centre, radius), side in zip(balls, (-1, 1)):
            self.assertAlmostEqual(radius, 0.03)
            self.assertAlmostEqual(centre[0] + side * radius, side * 0.1)      # the outer edge on the ear
            self.assertAlmostEqual(centre[1], 1.5)
        self.assertEqual(cooked["springs"][0]["colliders"], [0, 1])
        self.assertEqual(cooked["springs"][1]["colliders"], [])
        np.testing.assert_allclose(cooked["colliders"][1]["offset"], [0.07, 0.0, 0.0], atol=1e-9)


if __name__ == "__main__":
    unittest.main()
