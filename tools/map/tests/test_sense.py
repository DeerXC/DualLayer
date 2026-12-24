"""Tests of the audit of sense (tools/map/island/sense.py), from the project root:
    python -m unittest discover -s tools/map/tests -p test_sense.py
"""
import os
import sys
import unittest

import numpy as np
from shapely.geometry import Polygon

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import dlt  # noqa: E402
from island import sense, spec, terrain as T  # noqa: E402
from island.solids.rooms import Room  # noqa: E402

LOW = -100.0      # UNITS: metres: the ground of these tests, far under every piece


def box(x, y, z, sx, sy, sz):
    """The 12 triangles of a box with its least corner at (x, y, z) and sides sx, sy, sz, on the island's axes."""
    c = np.array([[x + dx * sx, y + dy * sy, z + dz * sz] for dz in (0, 1) for dy in (0, 1) for dx in (0, 1)])
    faces = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    return c[np.array(faces)]


def town(drawn, colliders=(), storm=()):
    """What sense.Town reads of a town file (dlt.read with its geometry), in the game's axes: the boxes of `drawn` and of `colliders` in every prop state,
    and the boxes of `storm` in the night alone."""
    soup = [(states, kind, 0, tri[:, [0, 2, 1]].astype(np.float32)) for states, kind, boxes in (
        (dlt.ALL_STATES, sense.SOLID, drawn), (dlt.ALL_STATES, sense.COLLIDER, colliders), (dlt.STORM, sense.SOLID, storm)) for b in boxes for tri in b]
    return dict(materials=['stone'], soup=soup, art_meshes=[], box_list=[], plants=[])


class Stands(unittest.TestCase):
    def setUp(self):
        self.H = np.full(T.GX.shape, LOW)
        self.z = spec.WATER_Z + 5.0                                  # over the water, so nothing counts as afloat on it

    def air(self, drawn, colliders=(), H=None, storm=(), state=dlt.EVENING):
        return sense.in_the_air(sense.Town(town(drawn, colliders, storm), spec.WATER_Z, self.H if H is None else H, state))

    def test_what_stands_on_the_ground_carries_what_stands_on_it(self):
        H = np.full(T.GX.shape, self.z)
        deck = box(0.0, 0.0, self.z, 4.0, 4.0, 0.2)                 # a deck on the ground
        crate = box(0.5, 0.5, self.z + 0.2, 0.3, 0.3, 0.5)          # a crate standing on it
        hanging = box(10.0, 10.0, self.z + 3.0, 0.5, 0.5, 0.5)      # a box in the air
        found = self.air([deck, crate, hanging], H=H)
        self.assertEqual(len(found), 1)
        self.assertAlmostEqual(found[0][2], self.z + 3.0, places=5)
        self.assertEqual(found[0][5], 12)

    def test_two_pieces_that_hold_only_each_other_are_in_the_air(self):
        post = box(0.0, 0.0, self.z, 0.2, 0.2, 2.0)                 # a post on nothing ...
        lamp = box(0.0, 0.0, self.z + 2.05, 0.2, 0.2, 0.2)          # ... and a lamp 5 cm over it
        found = self.air([post, lamp])
        self.assertEqual(len(found), 1)                              # one group of the two
        self.assertEqual(found[0][5], 24)

    def test_a_collider_carries_nothing(self):
        H = np.full(T.GX.shape, self.z)
        wall = box(0.0, 0.0, self.z, 4.0, 0.3, 3.0)                 # a wall that only the body meets: it is never drawn
        hook = box(1.0, -0.1, self.z + 2.0, 0.1, 0.1, 0.1)          # a hook on it
        self.assertEqual(len(self.air([hook], [wall], H=H)), 1)
        self.assertEqual(self.air([wall, hook], H=H), [])           # on a drawn wall it holds

    def test_a_prop_of_one_moment_carries_nothing_in_another(self):
        H = np.full(T.GX.shape, self.z)
        heap = box(0.0, 0.0, self.z, 2.0, 2.0, 1.0)                 # a heap of the night alone
        crate = box(0.5, 0.5, self.z + 1.0, 0.5, 0.5, 0.5)         # a crate of every moment on it
        self.assertEqual(self.air([crate], H=H, storm=[heap], state=dlt.STORM), [])
        self.assertEqual(len(self.air([crate], H=H, storm=[heap], state=dlt.EVENING)), 1)

    def test_a_loose_thing_inside_a_wall_is_found(self):
        house = dict(kind='house', tag='fill1', poly=Polygon([(0, 0), (6, 0), (6, 5), (0, 5)]), eave=self.z + 6.0)
        soup = town([box(1.0, 1.0, self.z, 0.5, 0.5, 0.5), box(5.8, 1.0, self.z, 0.5, 0.5, 0.5)])      # a crate in the mass, and one half out of the wall
        soup['materials'] = ['wood']
        found = sense.in_a_wall(sense.Town(soup, spec.WATER_Z, self.H, dlt.EVENING), [house])
        self.assertEqual([(f[0], round(f[1], 1)) for f in found], [('fill1', 1.0)])

    def test_a_layer_over_the_floor_of_a_room_is_found(self):
        room = Room('nave', 0.0, 0.0, 10.0, 6.0, self.z)
        flags, walls = box(0.0, 0.0, self.z - 0.1, 10.0, 6.0, 0.13), box(-0.5, -0.5, self.z - 0.1, 11.0, 0.6, 5.0)
        course = box(-0.5, -0.5, self.z - 0.5, 11.0, 7.0, 0.8)          # a course of the outer wall drawn as one block over the whole room
        for drawn, found in (([flags, walls], []), ([flags, walls, course], [('nave', 1.0, 0.3)])):
            tri, role, _kind = sense.town_triangles(town(drawn), dlt.NOON)
            self.assertEqual([(name, round(share, 2), round(high, 2)) for name, share, high in sense.over_a_floor(tri, role, [room])], found)

    def test_the_water_holds(self):
        boat = box(0.0, 0.0, spec.WATER_Z - 0.3, 2.0, 1.0, 0.8)     # its lowest point under the water's face
        self.assertEqual(self.air([boat]), [])


class View(unittest.TestCase):
    def test_what_hangs_low_over_a_way_is_found(self):
        """A sheet between the head of a body and the eye that follows it; one over that eye, one beside the way and a stall that stands on it are none."""
        z = spec.WATER_Z + 5.0
        H = np.full(T.GX.shape, z)
        way = dict(p=np.stack([np.linspace(0, 10, 41), np.zeros(41)], 1), z=np.full(41, z), w=2.0)
        sheet, high, beside = box(2.0, 0.0, z + 2.0, 0.5, 1.0, 0.4), box(4.0, 0.0, z + 2.8, 0.5, 1.0, 0.4), box(6.0, 4.0, z + 2.0, 0.5, 1.0, 0.4)
        stall, roof = box(8.0, 0.0, z, 0.5, 0.5, 2.2), box(8.0, 0.0, z + 2.2, 0.9, 0.9, 0.1)
        found = sense.low_over_ways(sense.Town(town([sheet, high, beside, stall, roof]), spec.WATER_Z, H, dlt.EVENING), [way])
        self.assertEqual(len(found), 1)
        self.assertAlmostEqual(found[0][3], 2.0, places=2)


if __name__ == "__main__":
    unittest.main()
