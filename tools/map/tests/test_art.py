"""Tests of the cooker of hand-made art (tools/map/town/art.py, docs/SLICE.md phases 2 and 3), from the project root:  python -m unittest discover -s tools/map/tests

They read the committed art of the slice (art/harbour_west.glb and its occlusion map, written by tools/art/export.py) and the town it is cooked into: the
moments and roles are known, the meshes stand where the slice is, their normals are unit and face the side the game shows as front, the large faces take
the occlusion map, and the plan's solids of what the art replaces are colliders, never drawn.
"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import dlt                                   # noqa: E402
from island import mesh as M, spec           # noqa: E402
from town import art, ROOT, to_game          # noqa: E402


class ArtTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.piece = art.piece(ROOT / spec.ART["harbour_west"]["glb"])

    def test_counts_and_moments(self):
        n = sum(len(m.indices) for m in self.piece)
        self.assertTrue(20000 < n < 80000, n)                                     # a slice of three buildings and the quay: no runaway subdivision
        moments = {m.moment for m in self.piece}
        self.assertTrue(moments <= {dlt.A, dlt.B, dlt.BOTH})
        self.assertIn(dlt.A, moments)                                           # the arch and the stair are of A only
        for m in self.piece:
            self.assertEqual(len(m.positions), len(m.normals))
            self.assertEqual(len(m.positions), len(m.uvs))
            self.assertLess(int(m.indices.max()), len(m.positions))

    def test_where_it_stands(self):
        p = np.concatenate([m.positions for m in self.piece])
        lo, hi = p.min(0), p.max(0)                                             # the island's axes: x east, y north, z up
        self.assertTrue(lo[0] > -24 and hi[0] < -2, (lo, hi))
        self.assertTrue(lo[1] > -31 and hi[1] < -6, (lo, hi))
        self.assertTrue(lo[2] > -1 and hi[2] < 22, (lo, hi))

    def test_colours_and_roles(self):
        roles = {m.role for m in self.piece}
        self.assertTrue(all(0 <= c <= 1 for m in self.piece for c in m.albedo))
        self.assertIn(M.ROLE_ID["plaster"], roles)                               # the washes are painted by the game
        self.assertIn(M.ROLE_ID["lit"], roles)                                   # the lamps' glass glows

    def test_unknown_role(self):
        with self.assertRaises(art.ArtError):
            art.role_of("marble")

    def test_normals_face_the_front(self):
        """In the game's axes, with the winding the cooker writes (town.art_of), the cross product of a triangle's edges points along its normals: the
        side Direct3D shows (clockwise) is the side the normals face. Over nearly all the area: a few slivers of the booleans may lean."""
        agree = total = 0.0
        for m in self.piece:
            self.assertTrue(np.allclose(np.linalg.norm(m.normals, axis=1), 1.0, atol=1e-3))
            if m.both:
                continue
            p, n = to_game(m.positions), to_game(m.normals)
            idx = m.indices[:, [0, 2, 1]]
            t = p[idx]
            cross = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            area = np.linalg.norm(cross, axis=1)
            facing = np.einsum("ij,ij->i", cross, n[idx].sum(axis=1))
            agree += area[facing > 0].sum()
            total += area.sum()
        self.assertGreater(agree / total, 0.99, agree / total)

    def test_occlusion_map(self):
        """The walls take the map and lie in it; the small parts (leaves, louvres, iron) do not."""
        by_role = {}
        for m in self.piece:
            by_role.setdefault(m.role, set()).add(m.mapped)
            if m.mapped:
                self.assertTrue((m.uvs >= 0).all() and (m.uvs <= 1).all())
        self.assertEqual(by_role[M.ROLE_ID["plaster"]], {True})
        self.assertEqual(by_role[M.ROLE_ID["foliage"]], {False})
        self.assertTrue((ROOT / spec.ART["harbour_west"]["ao"]).is_file())

    def test_collider_mode(self):
        m = M.Mesh()
        with m.collider():
            m.tri((0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 1))                        # solid: kept, as a collider
            with m.part("glass", False):
                m.tri((0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 1))                    # drawn only: left out
        m.tri((0, 0, 1), (1, 0, 1), (0, 1, 1), (1, 1, 1))
        self.assertEqual(list(m.arrays()[6]), [M.COLLIDER, 1])


if __name__ == "__main__":
    unittest.main()
