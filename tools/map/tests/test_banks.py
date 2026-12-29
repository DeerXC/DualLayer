"""Tests of the banks beside the ways (tools/map/island/parts/banks.py), from the project root:
    python -m unittest discover -s tools/map/tests -p test_banks.py
"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from island import land as L, mesh as M, terrain as T  # noqa: E402
from shapely.geometry import box  # noqa: E402
from island.parts import banks  # noqa: E402


def world(high, way=2.0):
    """A level lane `way` m wide along y at x 0, and a sheer step of `high` m beside it: (t, the triangles of the ground round it)."""
    edge = way / 2
    H = np.where(T.GX > edge + 0.25, high, 0.0)
    none = np.zeros(H.shape, bool)
    t = dict(Hc=H, lane=np.abs(T.GX) <= edge, quay=none, flights=none, land=~none)
    x = np.array([-1.0, edge, edge + 0.05, 4.0]); z = np.array([0.0, 0.0, high, high])
    tris = []
    for y in np.arange(-3.0, 3.0, 0.5):
        for i in range(3):
            a, b, c, d = (x[i], y, z[i]), (x[i + 1], y, z[i + 1]), (x[i + 1], y + 0.5, z[i + 1]), (x[i], y + 0.5, z[i])
            tris += [(a, b, c), (a, c, d)]
    return t, np.array(tris, float)


class Banks(unittest.TestCase):
    def test_a_sheer_step_beside_a_lane_is_a_wall_and_the_level_ground_is_none(self):
        t, tris = world(3.0)
        face = banks.bank_faces(tris, t)
        sheer = np.ptp(tris[:, :, 2], axis=1) > 1.0
        self.assertTrue(sheer.any())
        np.testing.assert_array_equal(face, sheer)

    def test_a_kerb_and_a_crag_are_none(self):
        for high in (0.8 * L.BANKS['high'], 1.2 * L.BANKS['most']):
            t, tris = world(high)
            self.assertFalse(banks.bank_faces(tris, t).any(), high)

    def test_a_slope_is_none_however_steep_it_is_for_grass(self):
        t, tris = world(3.0)
        tris[..., 0] = np.where((tris[..., 2] > 1.0) & (tris[..., 0] < 2.0), 2.8, tris[..., 0])      # 59 degrees
        self.assertFalse(banks.bank_faces(tris, t).any())

    def test_a_face_with_nothing_built_near_is_bare_rock(self):
        t, tris = world(3.0)
        t['cut_walls'] = []
        face = banks.bank_faces(tris, t)
        for off, wanted in ((0.5 * L.BANKS['held'], True), (3.0 * L.BANKS['held'], False)):
            house = dict(poly=box(1.0 + off, -3.0, 6.0 + off, 3.0))
            np.testing.assert_array_equal(banks.walled(tris, face, t, [house]), face & wanted)

    def test_the_harbour_is_left(self):
        t, tris = world(3.0)
        x0, y0, x1, y1 = L.BANKS['leave'][0]
        tris[..., 1] += y1 - 3.5 - tris[..., 1].min()                      # a part of the step in the box, a part north of it
        face, mid = banks.bank_faces(tris, t), tris.mean(axis=1)
        self.assertFalse(face[mid[:, 1] < y1].any())
        self.assertTrue(face[mid[:, 1] > y1 + 0.5].any())

    def test_the_coping_follows_a_dip_of_the_brim(self):
        t, tris = world(3.0)
        dip = 0.4 * np.maximum(0.0, 1.0 - np.abs(tris[..., 1]))            # the brim is straight in plan and sinks in the middle
        tris[..., 2] -= np.where(tris[..., 2] > 2.0, dip, 0.0)
        m = M.Mesh()
        banks.lay_coping(m, tris, banks.bank_faces(tris, t), t)
        V = np.asarray(m.V, float).reshape(-1, 3)
        self.assertLess(V[np.abs(V[:, 1]) < 0.05, 2].max(), 3.0 - 0.4 + L.BANKS['over'] + 0.05)

    def test_the_coping_lies_along_the_brim_and_off_the_lane(self):
        t, tris = world(3.0)
        m = M.Mesh()
        banks.lay_coping(m, tris, banks.bank_faces(tris, t), t)
        V = np.asarray(m.V, float).reshape(-1, 3)
        self.assertGreater(len(V), 0)
        self.assertGreater(V[:, 2].min(), 3.0 - L.BANKS['thick'])
        self.assertGreater(V[:, 0].min(), 1.0 - 2 * L.BANKS['proud'])
        self.assertAlmostEqual(np.ptp(V[:, 1]), 6.0, delta=0.1)


if __name__ == "__main__":
    unittest.main()
