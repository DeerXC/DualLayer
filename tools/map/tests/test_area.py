"""Tests of the blockout export for Blender (tools/map/town/area.py, docs/ARCHITECTURE.md, Hand-made art), from the project root:  python -m unittest discover -s tools/map/tests

A small town file made by hand, so that the test needs no island: the file is a glTF 2.0 binary whose chunks, views and accessors hold together, the axes are mirrored
as glTF wants them, only what lies in the area is kept, and the camera looks where the game's first frame looks.
"""
import json
import math
import os
import struct
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import dlt  # noqa: E402
from town import area  # noqa: E402


def read_glb(data):
    """(json document, binary chunk) of a .glb."""
    magic, version, length = struct.unpack_from("<III", data, 0)
    if magic != 0x46546C67 or version != 2 or length != len(data):
        raise ValueError("not a glTF 2.0 binary")
    jlen, jtype = struct.unpack_from("<II", data, 12)
    doc = json.loads(data[20:20 + jlen].decode("utf-8"))
    blen, btype = struct.unpack_from("<II", data, 20 + jlen)
    if jtype != 0x4E4F534A or btype != 0x004E4942:
        raise ValueError("chunks out of order")
    return doc, data[28 + jlen:28 + jlen + blen]


def positions(doc, binary, mesh_name):
    """The POSITION array (n, 3) of the mesh `mesh_name`."""
    mesh = next(m for m in doc["meshes"] if m["name"] == mesh_name)
    acc = doc["accessors"][mesh["primitives"][0]["attributes"]["POSITION"]]
    view = doc["bufferViews"][acc["bufferView"]]
    return np.frombuffer(binary, np.float32, acc["count"] * 3, view["byteOffset"]).reshape(-1, 3)


def small_town():
    t = dlt.TownFile()
    stone = t.add_material("stone", (0.8, 0.7, 0.6), (0.3, 0.3, 0.4))
    ground = t.add_material("ground", (0.5, 0.5, 0.3), (0.2, 0.2, 0.3))
    inside = np.array([[[1, 0, 1], [2, 0, 1], [1, 3, 2]]], np.float32)          # game axes: x, up, z
    outside = np.array([[[50, 0, 50], [51, 0, 50], [50, 0, 51]]], np.float32)
    floor = np.array([[[0, 0, 0], [4, 0, 0], [0, 0, 4]]], np.float32)
    t.add_triangles(np.concatenate([inside, outside]), np.array([dlt.ALL_STATES, dlt.ALL_STATES]), np.array([dlt.SOLID, dlt.SOLID]), np.array([stone, stone]))
    t.add_triangles(floor, np.array([dlt.INTACT]), np.array([dlt.TERRAIN]), np.array([ground]))
    t.add_triangles(inside, np.array([dlt.NOON]), np.array([dlt.SOLID]), np.array([stone]))      # a mask that names no moment
    t.streets = [("the lane", 0, 2.0, np.array([[0, 0, 2], [3, 0, 2], [9, 0, 2]], np.float32))]
    t.spawn, t.yaw, t.pitch = (1.0, 0.0, 1.0), 0.6, 0.3
    return t


class MaskTest(unittest.TestCase):
    def test_a_polygon_is_in_one_night_or_in_both(self):
        """A polygon may have the bit of one of the two nights in the place of the storm's (dlt.POLYGON_MASKS), never two of the three; or states before the storm with a look of the sail."""
        def summary(mask):
            t = small_town()
            t.add_triangles(np.zeros((1, 3, 3), np.float32), np.array([mask]), np.array([dlt.OVERLAY]), np.array([0]))
            t.plan = (1.0, 0.0, 0.0, 1, 1, np.zeros((1, 1), np.uint8))
            return dlt.read(t.to_bytes())
        for mask in (dlt.INTACT | dlt.NIGHT_MENDED, dlt.NIGHT_BROKEN, dlt.FESTIVAL | dlt.SAIL_UP):
            self.assertEqual(summary(mask)["masks"][mask - 1], 1)      # (the counts start at mask 1)
        for mask in (0, dlt.STORM | dlt.NIGHT_MENDED, dlt.NIGHT_MENDED | dlt.NIGHT_BROKEN, 64, dlt.STORM | dlt.SAIL_DOWN):
            self.assertRaises(dlt.DltError, summary, mask)


class AreaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.summary = area.export(small_town(), -1, -1, 5, 5)
        cls.doc, cls.bin = read_glb(cls.data)

    def test_the_chunks_views_and_accessors_hold_together(self):
        self.assertEqual(len(self.data) % 4, 0)
        self.assertEqual(self.doc["buffers"][0]["byteLength"], len(self.bin))
        for v in self.doc["bufferViews"]:
            self.assertEqual(v["byteOffset"] % 4, 0)
            self.assertLessEqual(v["byteOffset"] + v["byteLength"], len(self.bin))
        for a in self.doc["accessors"]:
            v = self.doc["bufferViews"][a["bufferView"]]
            self.assertEqual(a["count"] * 12, v["byteLength"])
        for m in self.doc["meshes"]:
            acc = self.doc["accessors"][m["primitives"][0]["attributes"]["POSITION"]]
            p = positions(self.doc, self.bin, m["name"])
            np.testing.assert_allclose(acc["min"], p.min(axis=0))
            np.testing.assert_allclose(acc["max"], p.max(axis=0))

    def test_only_the_area_by_kind_and_moment(self):
        self.assertEqual(self.summary, {"solid_AB": 1, "solid_m4": 1, "terrain_A": 1, "way_the lane": 2})

    def test_axes_mirror_z(self):
        p = positions(self.doc, self.bin, "solid_AB")
        np.testing.assert_allclose(p, [[1, 0, -1], [2, 0, -1], [1, 3, -2]])

    def test_a_way_lies_over_its_line_and_stops_at_the_area(self):
        p = positions(self.doc, self.bin, "way_the lane")
        self.assertTrue(np.allclose(p[:, 1], area.WAY_LIFT))
        self.assertLessEqual(p[:, 0].max(), 3.0 + 1e-6)              # the point at x 9 is outside the area
        np.testing.assert_allclose(sorted(set(np.round(-p[:, 2], 3))), [1.0, 3.0])     # 2 m across its line z = 2

    def test_the_camera_looks_where_the_game_looks(self):
        node = next(n for n in self.doc["nodes"] if n.get("name") == "first_frame")
        np.testing.assert_allclose(node["translation"], [1.0, area.EYE, -1.0])
        x, y, z, w = node["rotation"]
        # -Z turned by the quaternion
        v = np.array([0.0, 0.0, -1.0])
        q = np.array([x, y, z])
        f = v + 2 * np.cross(q, np.cross(q, v) + w * v)
        yaw, pitch = 0.6, 0.3
        np.testing.assert_allclose(f, [math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch)], atol=1e-6)


class NameTest(unittest.TestCase):
    def test_a_text_the_file_cannot_hold_is_refused(self):
        self.assertEqual(dlt._name("a" * 255)[:1], b"\xff")
        for text in ("a" * 256, "caf\u00e9"):
            with self.assertRaises(dlt.DltError):
                dlt._name(text)


class NumberTest(unittest.TestCase):
    def test_a_number_the_game_refuses_is_refused(self):
        def reader(*values):
            return dlt._Reader(np.array(values, "<f4").tobytes())
        self.assertEqual(reader(dlt.LARGEST, -dlt.LARGEST).unpack("<2f"), (dlt.LARGEST, -dlt.LARGEST))
        self.assertEqual(reader(1.0, 2.0).floats(2).tolist(), [1.0, 2.0])
        for wrong in (2.0 * dlt.LARGEST, -2.0 * dlt.LARGEST, math.inf, math.nan):
            self.assertRaises(dlt.DltError, reader(wrong).unpack, "<f")
            self.assertRaises(dlt.DltError, reader(0.0, wrong).floats, 2)


if __name__ == "__main__":
    unittest.main()
