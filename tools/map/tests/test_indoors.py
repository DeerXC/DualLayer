"""Tests of what a room is made of (tools/map/town/indoors.py), from the project root:
    python -m unittest discover -s tools/map/tests -p test_indoors.py
"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from island import mesh as M  # noqa: E402
from island.solids.rooms import entered_rooms  # noqa: E402
from town import indoors  # noqa: E402


def wall(room, low, high):
    """The west wall of a room from `low` to `high` m over its floor, two triangles that look east, into it."""
    a, b, c, d = ((room.x0, y, room.floor + z) for y, z in ((room.y0, low), (room.y1, low), (room.y1, high), (room.y0, high)))
    return np.array([(a, b, c), (a, c, d)], float)


class Indoors(unittest.TestCase):
    def test_a_wall_is_washed_on_the_side_of_the_room_alone(self):
        for room in entered_rooms():
            tris = wall(room, -1.0, 4.0)
            roles, grey = [M.ROLE_ID["plaster"]] * 2, [(0.5, 0.5, 0.5)] * 2
            got, colours = indoors.of_triangles(tris, roles, grey)
            self.assertEqual(got.tolist(), [M.ROLE_ID["limewash"]] * 2, room.name)
            self.assertTrue((colours > 0.5).all())
            got, colours = indoors.of_triangles(tris[:, ::-1], roles, grey)
            self.assertEqual(got.tolist(), roles, room.name)
            np.testing.assert_array_equal(colours, grey)

    def test_only_plaster_and_wood_change(self):
        room = entered_rooms()[0]
        for role, wanted in (("wood", "wood_in"), ("stone", "stone"), ("glass", "glass")):
            got, colours = indoors.of_triangles(wall(room, 0.0, 3.0), [M.ROLE_ID[role]] * 2, [(0.4, 0.3, 0.2)] * 2)
            self.assertEqual(got.tolist(), [M.ROLE_ID[wanted]] * 2)
            np.testing.assert_array_equal(colours, [(0.4, 0.3, 0.2)] * 2)


if __name__ == "__main__":
    unittest.main()
