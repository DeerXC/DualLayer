"""Tests of the audit of clashes (tools/map/island/clash.py), from the project root:
    python -m unittest discover -s tools/map/tests -p test_clash.py
"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import dlt  # noqa: E402
from island import clash, sense, spec, terrain as T  # noqa: E402
from island.solids.rooms import entered_rooms  # noqa: E402

Z = spec.WATER_Z + 5.0      # UNITS: metres: over the water


def box(x, y, z, sx, sy, sz):
    """The 12 triangles of a box, each counter-clockwise seen from outside, on the island's axes."""
    c = np.array([[x + dx * sx, y + dy * sy, z + dz * sz] for dz in (0, 1) for dy in (0, 1) for dx in (0, 1)], float)
    faces = [(0, 3, 1), (0, 2, 3), (4, 5, 7), (4, 7, 6), (0, 1, 5), (0, 5, 4), (2, 7, 3), (2, 6, 7), (0, 4, 6), (0, 6, 2), (1, 3, 7), (1, 7, 5)]
    return c[np.array(faces)]


def found(*boxes, table=()):
    """The findings of a town of boxes (role, triangles)."""
    names = sorted({role for role, _ in boxes})
    soup = [(dlt.ALL_STATES, sense.SOLID, names.index(role), tri[:, [0, 2, 1]].astype(np.float32)) for role, b in boxes for tri in b]
    tw = sense.Town(dict(materials=names, soup=soup, art_meshes=[], box_list=[], plants=[]), spec.WATER_Z, np.full(T.GX.shape, -100.0), dlt.NOON)
    return clash.clashes(tw, table=table)


WALL = ('plaster', box(0, 0, Z, 4, 0.5, 3))


class Clash(unittest.TestCase):
    def test_a_crate_run_through_a_wall_is_found_with_its_place_and_depth(self):
        rows = found(WALL, ('wood', box(1.0, -0.3, Z + 0.5, 0.5, 0.5, 0.5)))      # 0.2 m of it in the wall
        self.assertEqual([r[0] for r in rows], ['crossing'])
        _, x, y, z, deep, share, _size, role, into, _n = rows[0]
        self.assertAlmostEqual(deep, 0.2, delta=0.04)
        self.assertTrue(1.0 <= x <= 1.5 and 0.1 <= y <= 0.25 and Z + 0.5 <= z <= Z + 1.0)
        self.assertEqual((role, into), ('wood', 'plaster'))

    def test_a_crate_against_the_wall_is_none(self):
        self.assertEqual(found(WALL, ('wood', box(1.0, -0.52, Z, 0.5, 0.5, 0.5))), [])

    def test_a_crate_in_two_walls_at_once_is_in_a_wall(self):
        rows = found(WALL, ('masonry', box(0.5, 0.05, Z, 2, 0.6, 3)), ('wood', box(1.0, -0.3, Z + 0.5, 0.5, 0.5, 0.5)))
        self.assertEqual(len(rows), 1)

    def test_what_is_meant_is_left_out(self):
        crate = ('wood', box(1.0, -0.3, Z + 0.5, 0.5, 0.5, 0.5))
        self.assertEqual(found(WALL, crate, table=(('wood', 0, -1, Z, 2, 1, Z + 2, 'a beam set in the wall'),)), [])

    def test_a_crate_wholly_in_the_rock_is_hidden(self):
        self.assertEqual([r[0] for r in found(('rock', box(0, 0, Z, 3, 3, 3)), ('wood', box(1.0, 1.0, Z + 1, 0.5, 0.5, 0.5)))], ['hidden'])

    def test_a_crate_in_an_open_boat_is_in_nothing(self):
        hull = box(0, 0, Z, 3, 3, 1)
        self.assertEqual(found(('stone', hull[[0, 1, 4, 5, 6, 7, 8, 9, 10, 11]]), ('wood', box(1.0, 1.0, Z + 0.1, 0.5, 0.5, 0.5))), [])

    def test_a_chair_in_a_room_is_in_no_mass(self):
        room = entered_rooms()[0]
        house = ('stone', box(room.x0 - 1, room.y0 - 1, room.floor - 1, room.x1 - room.x0 + 2, room.y1 - room.y0 + 2, 6))
        self.assertEqual(found(house, ('wood', box(room.x0 + 1, room.y0 + 1, room.floor + 0.2, 0.5, 0.5, 0.5))), [])

    def test_a_window_with_a_rock_before_it_is_covered(self):
        pane = ('glass', box(1, 0, Z + 1, 1, 0.01, 1)[4:6])                       # the face toward -y
        self.assertEqual([r[0] for r in found(pane, ('rock', box(0.5, -0.8, Z, 2, 0.5, 3)))], ['covered'])
        self.assertEqual(found(pane, ('rock', box(0.5, -1.8, Z, 2, 0.5, 3))), [])


if __name__ == "__main__":
    unittest.main()
