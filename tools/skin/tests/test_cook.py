"""Tests of the skin cooker (tools/skin/cook.py), from the project root:  python -m unittest discover -s tools/skin/tests

They cook the generated test figure (tools/skin/figure.py), whose every number is known, and small files built here:
the joints come parents first with the node above them folded in; at rest every skinning matrix is the identity; the
weights of every vertex are bytes that sum to exactly 255; the mirror of a VRM 1.0 / glTF file is in x and of a VRM 0.x
file in z, and keeps every triangle clockwise seen from outside (docs/CONVENTIONS.md); a scale is applied to the places
only; humanoid names name the joints; a VRoid face material is the face, with a sphere on the head; the
file reads back as written; a file the game cannot take is refused.
"""
import os
import pathlib
import sys
import tempfile
import unittest

import numpy as np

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
                         ["hips", "spine", "chest", "leftUpperArm", "rightUpperArm", "head"])
        self.assertEqual([j["parent"] for j in joints], [-1, 0, 1, 2, 2, 2])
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


class Shading(unittest.TestCase):
    def test_face_by_the_words_of_vroid(self):
        for name in ("F00_000_00_FaceMouth_00_FACE (Instance)", "N00_000_00_Face_00_SKIN", "EyeIris", "x.EyeWhite"):
            self.assertTrue(cook.is_face(name), name)
        for name in ("Surface", "Grey_cloth", "N00_000_00_HairBack_00_HAIR", "", None):
            self.assertFalse(cook.is_face(name), name)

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


if __name__ == "__main__":
    unittest.main()
