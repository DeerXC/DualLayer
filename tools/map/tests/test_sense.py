"""Tests of the audit of sense (tools/map/island/sense.py), from the project root:
    python -m unittest discover -s tools/map/tests -p test_sense.py
"""
import dataclasses
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import dlt  # noqa: E402
from island import borne, drawn, finds, sense, sight, spec, terrain as T  # noqa: E402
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


class Borne(unittest.TestCase):
    """The rule `borne` (island/borne.py): a cliff 5 m high whose edge runs along y = 0, the high ground north of it."""

    def places(self, *drawn):
        z = spec.WATER_Z + 5.0
        self.H = np.where(T.GY >= 0.0, z + 5.0, z)
        return borne.unborne(sense.Town(town([box(x, y, z + up, sx, sy, sz) for x, y, up, sx, sy, sz in drawn]), spec.WATER_Z, self.H, dlt.EVENING), self.H, spec.WATER_Z)

    def test_a_house_half_over_a_cliff_is_found(self):
        self.assertEqual(self.places((0.0, 0.5, 5.0, 4.0, 4.0, 3.0)), [])                      # all of it on the high ground
        (area, reach, _x, y, low, over, _roles), = self.places((0.0, -2.0, 5.0, 4.0, 4.0, 3.0))      # half of it over the edge: it touches the ground, so `stands` passes it
        self.assertGreater(area, 4.0)
        self.assertGreater(reach, 1.4)
        self.assertLess(y, 0.0)
        self.assertAlmostEqual(low, self.H.max(), places=3)
        self.assertAlmostEqual(over, 5.0, places=1)

    def test_a_pier_at_each_corner_carries_it(self):
        house = (0.0, -2.0, 5.0, 4.0, 4.0, 3.0)
        piers = [(x, -2.0, 0.0, 0.6, 0.6, 5.0) for x in (0.0, 3.4)]
        self.assertEqual(self.places(house, *piers), [])
        self.assertEqual(len(self.places(house, piers[0])), 1)                                 # one pier leaves the other corner in the air

    def test_a_pier_back_to_the_cliff_in_steps_carries_it(self):
        house = (0.0, -2.0, 5.0, 4.0, 4.0, 3.0)
        steps = [(x, -2.0 + 0.4 * k, 4.5 - 0.5 * k, 0.6, 3.0 - 0.4 * k, 0.5) for x in (0.0, 3.4) for k in range(5)]
        self.assertEqual(self.places(house, *steps), [])
        self.assertGreater(len(self.places(house, *steps[:1], *steps[5:6])), 0)                # one step alone is a flat underside again

    def test_a_cellar_behind_does_not_carry_a_flat_front(self):
        self.assertEqual(len(self.places((0.0, -2.0, 5.0, 4.0, 4.0, 3.0), (0.0, 0.2, 0.0, 4.0, 1.8, 5.0))), 1)

    def test_the_drawn_ground_counts_and_not_the_map_of_heights(self):
        z = spec.WATER_Z + 5.0
        H = np.full(T.GX.shape, z + 5.0)                                                       # the map says high ground everywhere ...
        soup = town([box(0.0, -2.0, z + 4.0, 4.0, 4.0, 3.0)])
        low, high = (np.array([[(-9, a, h), (9, a, h), (9, b, h)], [(-9, a, h), (9, b, h), (-9, b, h)]], float) for a, b, h in ((-9, 0, z), (0, 9, z + 4.0)))
        soup['soup'] += [(dlt.ALL_STATES, sense.TERRAIN, 0, tri[:, [0, 2, 1]].astype(np.float32)) for tri in (*low, *high)]      # ... and the drawn one falls away south of y = 0
        self.assertEqual(len(borne.unborne(sense.Town(soup, spec.WATER_Z, H, dlt.EVENING), H, spec.WATER_Z)), 1)

    def test_a_ledge_may_reach_out(self):
        self.assertEqual(self.places((0.0, -0.4, 5.0, 4.0, 4.0, 0.2)), [])                     # a slab of 0.2 m, 0.4 m over the edge
        self.assertEqual(len(self.places((0.0, -1.0, 5.0, 4.0, 4.0, 0.2))), 1)                 # and 1 m


class Stands(unittest.TestCase):
    def setUp(self):
        self.H = np.full(T.GX.shape, LOW)
        self.z = spec.WATER_Z + 5.0                                  # over the water, so nothing counts as afloat on it

    def air(self, drawn, colliders=(), H=None, storm=(), state=dlt.EVENING):
        return sense.in_the_air(sense.Town(town(drawn, colliders, storm), spec.WATER_Z, self.H if H is None else H, state))

    def hanging(self, *drawn):
        """The posts of `drawn` (boxes, z over a level ground) whose foot hangs."""
        H = np.full(T.GX.shape, self.z)
        return borne.unfooted(sense.Town(town([box(x, y, self.z + up, sx, sy, sz) for x, y, up, sx, sy, sz in drawn]), spec.WATER_Z, H, dlt.EVENING), H)

    def test_a_post_round_a_wall_has_a_foot(self):
        wall = (0.0, 0.0, -0.5, 3.0, 0.3, 4.0)
        (share, _x, _y, _z, over, _role), = self.hanging(wall, (-0.1, -0.1, 1.0, 0.5, 0.5, 3.0))      # it ends 1 m over the ground: the wall carries it, so `stands` passes it
        self.assertGreater(share, 0.9)
        self.assertAlmostEqual(over, 1.0, places=2)
        self.assertEqual(self.hanging(wall, (-0.1, -0.1, -0.2, 0.5, 0.5, 4.2)), [])                  # it goes down with the wall

    def test_a_post_on_a_wider_stone_is_footed(self):
        self.assertEqual(self.hanging((0.0, 0.0, 0.0, 0.6, 0.6, 0.7), (0.1, 0.1, 0.7, 0.4, 0.4, 2.0)), [])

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
        house = dict(kind='house', tag='fill1', c=(3.0, 2.5), w=6.0, d=5.0, t=(1.0, 0.0), eave=self.z + 6.0)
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


class Led(unittest.TestCase):
    def test_a_light_ahead_is_one_that_is_seen_and_not_the_one_at_hand(self):
        """Far from the island: two ways that meet, and a shrine beside one of them: seen from the meeting; hidden by a house between, and too near to be the next (spec.LIGHT_AHEAD)."""
        ways = [dict(id=i, w=2.0, p=np.array(p, float), z=np.zeros(len(p))) for i, p in (("a", [(200 + x, 0) for x in range(21)]), ("b", [(200, -y) for y in range(21)]))]
        near, away = (dict(finds=[dataclasses.replace(finds.F("s", "story", x, 2.5, prop="shrine", face=(0.0, -1.0)), z=0.0)], ways=ways) for x in (201.0, 220.0))
        open_, shut = drawn.Faces(box(200, 50, 0, 1, 1, 1)), drawn.Faces(box(208, -5, 0, 1, 15, 9))
        self.assertEqual(sight.unlit_junctions(away, open_), [])
        for t, faces in ((away, shut), (near, open_)):
            self.assertEqual([names for *_at, names in sight.unlit_junctions(t, faces)], [["a", "b"]])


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
