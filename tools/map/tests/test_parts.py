"""Tests of the parts library's solids (tools/map/island/solids/parts.py), from the project root:  python -m unittest discover -s tools/map/tests"""
import math
import os
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np  # noqa: E402
from shapely.geometry import LineString, MultiPoint, Point, Polygon  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

import kept  # noqa: E402
from island import finds, land, lots, spec, terrain, world  # noqa: E402
from island.geo import spline  # noqa: E402
from island.mesh import COLLIDER, ROLE_ID, Mesh  # noqa: E402
from island.parts import aerial, blocks, boats, church, edges, favours, ferry, goods, harbour, home, lighthouse, lintel, looks, pieces as close, radio_room, scenes, sea_watch, stage, stalls, studio, terraces, trades, wreck  # noqa: E402
from island.solids import church as CH, cottage, office, parts  # noqa: E402
from island.solids.parts import Face  # noqa: E402


def lamps_h(name):
    """The number that src/scene/Lamps.h gives a constant of the lighthouse's lantern."""
    text = (Path(__file__).resolve().parents[3] / "src/scene/Lamps.h").read_text(encoding="utf-8")
    return float(re.search(r"%s = ([\d.]+)f;" % name, text).group(1))


class LanternTest(unittest.TestCase):
    def test_the_clear_panes_stand_where_the_frame_is_open(self):
        L, top = spec.LANTERN, spec.LIGHT_TOP
        self.assertAlmostEqual(lamps_h("kPaneFoot"), top + L["sill"], places=3)
        self.assertAlmostEqual(lamps_h("kPaneHead"), top + L["head"], places=3)
        self.assertAlmostEqual(lamps_h("kPaneFoot") + lamps_h("kPaneDoor"), top + L["door"], places=3)
        self.assertAlmostEqual(0.49 * lamps_h("kPaneAcross"), L["r"], delta=0.01)

    def test_the_light_burns_in_every_ring_of_the_lens(self):
        """The rings lie on one another and lean in from the belt of the middle, the widest; the game's table has each of them, as wide as its wider end."""
        text = (Path(__file__).resolve().parents[3] / "src/scene/Lamps.h").read_text(encoding="utf-8")
        table = re.search(r"kLens\[\] = \{(.*?)\n\};", text, re.S).group(1)
        lit = [tuple(map(float, re.findall(r"([\d.]+)f", row))) for row in table.strip().splitlines()]
        rings, top = spec.LAMP["rings"], spec.LIGHT_TOP
        self.assertEqual(len(lit), len(rings))
        for (foot, head, r, *_), (z0, z1, r0, r1) in zip(lit, rings):
            for a, b in ((foot, top + z0), (head, top + z1), (r, max(r0, r1))):
                self.assertAlmostEqual(a, b, places=3)
        for under, over in zip(rings, rings[1:]):
            self.assertEqual(under[1], over[0])
        for ring in rings[4:]:
            self.assertGreater(ring[2], ring[3])
        self.assertAlmostEqual(float(re.search(r"kLanternAt\{[-\d.]+f, ([\d.]+)f", text).group(1)), top + 0.5 * sum(rings[3][:2]), places=3)

    def test_the_dome_and_the_glass_show_from_the_town(self):
        """Over the edge of the gallery half of the glass, over the gutter two thirds of the dome's rise, for an eye on the quay and on the mole (DESIGN 7.13); the band under the gallery clears the windows."""
        L, top = spec.LANTERN, spec.LIGHT_TOP
        (r, low, rise), lip = L["dome"], max(q for q, _ in L["cornice"])
        for x, y, z in ((38.0, -23.5, 2.6), (15.0, -43.0, 3.0)):
            away = math.dist((x, y), spec.LIGHTHOUSE)
            hidden = (top - z) / (away - lip) * (away - L["r"]) - (top - z)
            self.assertLess(hidden - L["sill"], 0.5 * (L["head"] - L["sill"]))
            self.assertGreater(math.sin(math.atan(rise * away / (r * (top + low - z)))), 0.66)
        head = max(spring + half + 0.24 for _, half, _, spring in spec.BEACON["windows"])
        self.assertGreater(spec.LIGHT["top"] + min(z for _, z in L["cornice"]), head)

    def test_a_door_is_as_wide_on_both_sides(self):
        L = spec.LANTERN
        self.assertEqual(L["posts"][0], -(L["posts"][-1] - 360.0))                       # a door is as wide on both sides of the east


def public_seats():
    """The places in the public's boats: (boat, feet x, y, z, the way they look in radians from east): two on a thwart, facing the bow."""
    out = []
    for k in range(len(spec.STAGE_PUBLIC["boats"])):
        (x, y), way, (_long, _beam, depth, _bow) = stage.public_place(k)
        ca, sa = math.cos(way), math.sin(way)
        for u in spec.STAGE_PUBLIC["thwarts"]:
            for v in (0.5 * spec.STAGE_PUBLIC["apart"], -0.5 * spec.STAGE_PUBLIC["apart"]):
                a = u + spec.STAGE_PUBLIC["feet"]
                out.append((k, x + a * ca - v * sa, y + a * sa + v * ca, stage.FLOOR * depth, way))
    return out


class FaceTest(unittest.TestCase):
    def test_out_of_the_wall_is_out_on_every_side(self):
        """A block 1 m out from a face (v from -1 to 0) lies on the outer side of the face, whichever way the face looks."""
        for side, outer in (("south", lambda b: b.y1 <= 10.0), ("north", lambda b: b.y0 >= 10.0),
                            ("east", lambda b: b.x0 >= 10.0), ("west", lambda b: b.x1 <= 10.0)):
            b = parts.block(Face(side, 10.0), "stone", "test", 1.0, 3.0, -1.0, 0.0, 0.0, 1.0)
            self.assertTrue(outer(b), side)
            self.assertAlmostEqual(abs((b.x1 - b.x0) * (b.y1 - b.y0)), 2.0)

    def test_a_face_looks_to_the_compass(self):
        with self.assertRaises(ValueError):
            parts.block(Face("up", 0.0), "stone", "test", 0, 1, -1, 0, 0, 1)


class ShrineTest(unittest.TestCase):
    def test_the_pier_of_a_shrine_reaches_the_ground_under_all_of_it(self):
        """On a slope the pier ends under the ground at each of its corners, and its shrine keeps the height of the floor of its place."""
        soil = lambda x, y: 5.0 + 0.8 * x - 0.5 * y
        for facing in ((0.0, -1.0), (1.0, 0.0), (-0.6, 0.8)):
            m = Mesh()
            scenes.shrine(m, 1.0, 2.0, 5.0, np.random.default_rng(0), facing=facing, pier=True, soil=soil)
            pier = np.asarray(m.V, float).reshape(-1, 3)[:36]                # the first box of it, the shaft
            low = pier[pier[:, 2] < pier[:, 2].min() + 1e-6]
            self.assertTrue(all(z < soil(x, y) for x, y, z in low), facing)
            self.assertAlmostEqual(pier[:, 2].max(), 5.0 + 0.88)              # the sill of the shrine lies on it


class AerialTest(unittest.TestCase):
    def test_a_hand_reaches_the_knot_and_a_body_passes(self):
        """The knot at a hand's height in both shapes; 0.8 m free (bent, 0.7) between the mast and the rail of the office's stair, as high as two bodies (4 m)."""
        rail = spec.OFFICE["y0"] - spec.OFFICE["stair"]["out"]
        for bent in (False, True):
            self.assertAlmostEqual(aerial.point(spec.AERIAL["knot"], bent)[2] - spec.QUAY_Z, 1.4, delta=0.05)
            for k in range(41):
                self.assertGreaterEqual(rail - aerial.point(0.1 * k, bent)[1] - spec.AERIAL["radius"], 0.7 if bent else 0.8)

    def test_the_bend_goes_toward_the_hook(self):
        """Bent, its head hangs more than 2.5 m toward the ring that the line pulls from; straight, it stands over its foot, over every lamp of the quay."""
        head, (x, y) = aerial.point(spec.AERIAL["length"], True), spec.AERIAL["foot"]
        ux, uy = aerial.toward()
        self.assertGreater((head[0] - x) * ux + (head[1] - y) * uy, 2.5)
        self.assertAlmostEqual((head[0] - x) * uy - (head[1] - y) * ux, 0.0)
        self.assertGreater(head[2] - spec.QUAY_Z, 2 * spec.QUAY_LAMPS["height"])
        self.assertEqual(tuple(aerial.point(spec.AERIAL["length"], False)[:2]), (x, y))

    def test_the_rope_lies_on_the_mast(self):
        """Each point of the rope is its own thickness off the mast, and the loose end begins where the last turn stops."""
        turns = aerial.wound(1.9, 1.1, aerial.TURNS, 0.0)
        for p in turns:
            gap = min(float(((p - aerial.point(0.01 * k, True)) ** 2).sum()) ** 0.5 for k in range(90, 220))
            self.assertAlmostEqual(gap, spec.AERIAL["radius"] + 0.012, delta=0.005)

    def test_each_look_fits_the_file(self):
        for thing in aerial.aerial_things():
            for box in thing["boxes"]:
                self.assertLessEqual(len(box[6]), 32)


    def test_the_flags_are_a_thing_of_their_own(self):
        """The night's pole has no bunting among its boxes, so that it can stand bent without it; without the bunting there is nothing at all."""
        things = {t["name"]: t for t in aerial.aerial_things()}
        self.assertEqual([(b[0], b[1]) for b in things["aerial flags"]["boxes"]], [(0, "B")] * 4)
        self.assertEqual([(b[0], b[1]) for b in things["aerial night"]["boxes"]], [(0, "B")] * 2 + [(1, "B")] * 2)


class FavoursTest(unittest.TestCase):
    """The things of the favours (docs/DESIGN.md 8.6; parts/favours.py)."""
    SHED = dict(c=(25.85, -16.55), w=5.0, d=7.0, t=(0.995, -0.1))

    def test_the_candles_stand_under_the_open_sky_and_the_lamps_wait_in_the_porch(self):
        p = spec.PORCH

        def under(x, y):
            return p["x0"] < x < p["x1"] and p["y0"] < y < p["y1"]
        D = spec.DOOR_CANDLES
        self.assertFalse(any(under(*at) for at in D["at"]))
        self.assertTrue(all(under(*at) for at in D["lamps"]))
        for (_, y0), (_, y1) in zip(D["at"], D["at"][1:]):                 # the way to the door is free between them
            self.assertGreater(y1 - y0 - 2 * D["half"], 2.0)

    def test_the_board_of_the_oilskins_lies_on_the_wall(self):
        """It stood 19 cm off the round wall, then in it: its back lies on the flat side of the lime, and it is no wider than that side."""
        f, = [g for g in finds.all_finds() if g.prop == 'oilskins']
        side = (lighthouse.radius(1.72) - spec.LIGHT['wall']) * math.cos(math.pi / 18)
        self.assertAlmostEqual(math.dist(f.xy, spec.LIGHTHOUSE), side, places=3)
        mesh = Mesh()
        scenes.oilskins(mesh, 0.0, 0.0, 0.0, None)
        points = np.asarray(mesh.V, float).reshape(-1, 3)
        self.assertAlmostEqual(points[:, 1].max(), 0.0, places=3)                    # nothing goes into the wall
        board = points[points[:, 1] > -0.001]
        self.assertLess(np.ptp(board[:, 0]), 2 * side * math.tan(math.pi / 18))

    def test_a_flame_burns_in_the_storm_only_under_glass(self):
        for state, burns in ((0, False), (1, True)):
            glows = [part[6] for b in favours.candles_thing()["boxes"] if b[:2] == (state, "B") for part in b[6]]
            self.assertEqual(max(glows) > 0.0, burns)

    def test_the_lantern_burns_in_the_storm_only_under_the_hood(self):
        D, boxes = spec.DOOR_LANTERN, favours.lantern_thing()["boxes"]
        for state, burns in ((0, False), (1, True)):
            self.assertEqual(max(p[6] for b in boxes if b[:2] == (state, "B") for p in b[6]) > 0.0, burns)
        x = spec.LIGHTHOUSE[0] + D["hood_at"][0]
        under = lambda at: abs(at[0] - x) < D["hood"][0] and abs(at[1] - spec.LIGHTHOUSE[1]) < D["hood"][1]
        self.assertTrue(under(D["hook"]) and not under(D["at"]))

    def test_the_lantern_hangs_beside_the_door_where_the_clip_reaches(self):
        D = spec.DOOR_LANTERN
        door = spec.LIGHT["r0"] * math.sin(math.pi / lighthouse.N)           # half its width: one side of the tower
        for at in (D["at"], D["hook"]):
            self.assertGreater(abs(at[1] - spec.LIGHTHOUSE[1]) - 0.5 * D["wide"], door + 0.1)
        for at in (D["at"], D["hook"][:2]):                                  # her body (0.35) comes as near as her hands need, corners and all
            self.assertLess(0.35 + math.hypot(D["solid"], D["solid"]), math.hypot(0.16, 0.40))
        self.assertAlmostEqual(D["stand"][0] - D["hook"][0], 0.43)           # the clip has the hook at 0.40
        self.assertAlmostEqual(D["hook"][1] - D["stand"][1], 0.08)
        self.assertLess(0.35 + D["solid"], 0.4001)

    def test_the_line_of_the_storms_is_over_the_surge_and_waves(self):
        m = Mesh()
        favours.tide_line(m, self.SHED)
        z = np.asarray(m.arrays()[0]).reshape(-1, 3)[:, 2]
        self.assertGreater(z.max(), spec.TIDE_LINE["line"])
        self.assertLess(z.min(), spec.QUAY_Z + 0.5)

    def test_each_look_fits_the_file(self):
        for thing in (favours.candles_thing(), favours.lantern_thing()):
            for b in thing["boxes"]:
                self.assertLessEqual(len(b[6]), 32)


class OfficeTest(unittest.TestCase):
    def test_the_stair_climbs_to_the_landing(self):
        O = spec.OFFICE
        T = office.stair_treads()
        self.assertEqual(len(T), O["stair"]["n"])
        self.assertAlmostEqual(T[-1][1], O["landing"]["x"][0])
        self.assertAlmostEqual(T[-1][2], office.SILL_Z)
        for (_, _, low), (_, _, high) in zip(T, T[1:]):
            self.assertLessEqual(high - low, 0.45)                        # a step the body walks (DESIGN 3.7)

    def test_the_corbels_hold_the_landing(self):
        slab, *corbels = office.landing()
        self.assertEqual(len(corbels), 2)
        for c in corbels:
            self.assertAlmostEqual(c.z1, slab.z0)
            self.assertTrue(slab.x0 <= c.x0 and c.x1 <= slab.x1)
            self.assertEqual(c.y1, slab.y1)                                # on the wall

    def test_the_storm_opens_the_way_up(self):
        """By day the gate closes the foot of the stair and the leaves close the upper door; in the storm night a body 0.7 m wide passes between what is left of both."""
        O = spec.OFFICE
        day, night = ({name: [b for b in boxes if b[1] == moment] for name, boxes in (("gate", radio_room.gate_boxes()), ("door", radio_room.door_boxes()))} for moment in "AB")

        def corners(box):
            (x, y, _z), (hu, hv, _h), yaw = box[3], box[4], box[5]
            return [(x + a * hu * math.cos(yaw) - b * hv * math.sin(yaw), y + a * hu * math.sin(yaw) + b * hv * math.cos(yaw)) for a in (-1, 1) for b in (-1, 1)]
        ys = [y for _x, y in corners(day["gate"][0])]
        self.assertAlmostEqual(max(ys) - min(ys), O["stair"]["out"])
        self.assertLess(max(y for _x, y in corners(night["gate"][0])), O["y0"] - O["stair"]["out"])        # outside the stair and its screen
        u0, u1 = O["upper"]
        west, east = ([x for x, _y in corners(b)] for b in night["door"])
        self.assertGreater(min(east) - max(west), 0.9)  # 0.1 m of air on each side of the body
        self.assertLess(sum(max(xs) - min(xs) for xs in ([x for x, _y in corners(b)] for b in day["door"])) - (u1 - u0), 0.0)

    def test_the_papers_of_the_radio_room(self):
        """Two papers in one place: the noise while the aerial of the night is bent, the warning once it is straight; both and the radio on the table."""
        things = {t["name"]: t for t in radio_room.room_things()}
        noise, clear = things["log paper noise"], things["log paper clear"]
        self.assertEqual((noise["after"], clear["after"]), ("!aerial night", "aerial night"))
        self.assertEqual(noise["handle"], clear["handle"])
        a, b, c, d, _h = spec.OFFICE["upper_room"]["table"]
        for t in (noise, clear, things["radio"]):
            (x, y, _z), half = t["boxes"][0][3], t["boxes"][0][4]
            self.assertTrue(a <= x - half[0] and x + half[0] <= b and c <= y - spec.OFFICE["y0"] - half[1] and y - spec.OFFICE["y0"] + half[1] <= d)
        for t in things.values():
            for box in t["boxes"]:
                self.assertLessEqual(len(box[6]), 32)


class StudioTest(unittest.TestCase):
    def test_the_door_fills_its_hole_and_opens_into_the_hall(self):
        """Shut, the leaf fills the hole but for a finger; opened it swings into the hall, clear of its walls, and leaves the hole free but for its own thickness; forced by the
        sea it leaves less than a body is wide. Between the leaf and the counter there is room for one who stands inside."""
        S = spec.STUDIO
        (u0, u1), (h0, h1), (v0, _v1) = S["door"]["u"], S["hall"]["u"], S["hall"]["v"]
        t, n, c = studio.front()
        thing, storm = studio.door_things()
        self.assertEqual((thing["text"], thing["verb"]), ("", "open"))
        reach = {}
        for state, moment, _mat, at, half, turn, look in thing["boxes"]:
            self.assertLessEqual(len(look), 32)
            q = [np.array(at[:2]) + a * half[0] * np.array([np.cos(turn), np.sin(turn)]) + b * half[1] * np.array([-np.sin(turn), np.cos(turn)]) - c for a in (-1, 1) for b in (-1, 1)]
            u, v = [p @ t for p in q], [p @ n for p in q]
            self.assertTrue(h0 < min(u) and max(u) < h1 and 0.0 < min(v) and max(v) < S["hall"]["counter"][0], (state, moment))
            reach[state, moment] = max(u)
        self.assertLess(u1 - reach[0, "A"], 0.03)
        self.assertGreater(u1 - reach[1, "A"], 0.85)
        self.assertLess(u1 - reach[0, "B"], 0.6)
        self.assertLess(v0, S["niche"])
        self.assertEqual(storm["after"], "!studio door")
        self.assertTrue(all(b[1] == "B" and len(b[6]) <= 32 for b in storm["boxes"]))

    def test_the_darkroom_is_shut_in_its_house(self):
        """The darkroom lies inside the walls of its house behind the hall, its eyes keep off its walls, and the pool of its lamp ends before the hall."""
        D, S = spec.DARKROOM, spec.STUDIO
        (u, v, _z), (long, deep, _high) = D["origin"], D["size"]
        x0, x1 = next((r[0], r[1]) for r in lots.QUAY_ROW if r[5].get("tag") == S["tag"])
        half, depth = 0.5 * (x1 - x0) - 0.3, spec.QUAY_HOUSE["depth"] - 0.3      # inside walls of 0.3 m
        self.assertTrue(-half < u and u + long < half and S["hall"]["v"][1] + 0.3 < v and v + deep < depth)
        for _name, (a, b, _h), _at in D["cameras"]:
            self.assertGreaterEqual(min(a, b, long - a, deep - b), D["wall"])
        eye, at = next(c[1:] for c in D["cameras"] if c[0] == "sora")               # the picture of Sora has no part of her sister, who stands beside it (a body 0.25 m round)
        nagi = next(p[1] for p in D["people"] if p[0] == "nagi")
        to, off = np.subtract(at[:2], eye[:2]), np.subtract(nagi, eye[:2])
        turn = math.acos(to @ off / (np.linalg.norm(to) * np.linalg.norm(off))) - math.asin(0.25 / np.linalg.norm(off))
        self.assertGreater(math.degrees(turn), 41.0)
        a, b, h = D["lamp"]["at"]
        self.assertGreater(v + b - S["hall"]["v"][1], 0.45 * D["lamp"]["range"])


class BoatTest(unittest.TestCase):
    def test_no_wave_reaches_the_floor_or_leaves_the_keel(self):
        """The sea has no hole where a boat floats: what lies under a wave has water on it, and a hull over a trough shows its lower edge. The waves are the swell of each
        moment (config/default.ini), which moves by the sum of its parts at most (shaders/seawaves.hlsli kSeaWaves), about the game's sea (town/__init__.py)."""
        root = os.path.join(os.path.dirname(__file__), "..", "..", "..")
        with open(os.path.join(root, "config", "default.ini"), encoding="utf-8") as f:
            swell = max(float(h) for h in re.findall(r"^swell = ([\d.]+)", f.read(), re.M))
        with open(os.path.join(root, "shaders", "seawaves.hlsli"), encoding="utf-8") as f:
            table = f.read().split("kSeaWaves[SEA_WAVES] = {")[1].split("};")[0]
        wave = swell * sum(float(row.split(",")[2].rstrip("f) ")) for row in table.split("float3(")[1:])
        sea, depth = -0.2, spec.BOAT["depth"]
        self.assertGreater(boats.FLOOR * depth, sea + wave)
        for t in np.linspace(-1.0, 1.0, 9):
            half, gunwale, keel = boats.hull_section(t, spec.BOAT["beam"], depth)
            self.assertLess(-keel, sea - wave)
            self.assertGreater(gunwale, boats.FLOOR * depth + 0.2)


class BerthTest(unittest.TestCase):
    """The boats that lie in the harbour in the storm night of a mended aerial (spec.BERTHS and the outer ones)."""

    @staticmethod
    def plan(x, y, way):
        b, t = spec.BOAT, np.linspace(-1.0, 1.0, 11)
        half = np.array([boats.hull_section(s, b["beam"], b["depth"])[0] for s in t])
        q = np.linspace(-1.0, 1.0, 7)[1:-1]                             # the stern bulges aft between its corners
        u = np.concatenate([np.concatenate([t, t[::-1]]) * b["length"] / 2, [-b["length"] / 2 - boats.stern(e) for e in q]])
        v = np.concatenate([half, -half[::-1], q * half[0]])
        return Polygon(np.stack([x + u * math.cos(way) - v * math.sin(way), y + u * math.sin(way) + v * math.cos(way)], axis=1))

    def setUp(self):
        by_day = harbour.day_spots(range(len(harbour.BOAT_SPOTS) + len(spec.FAIR_BOATS)))
        self.outer = {k: self.plan(x, y, a) for k, x, y, a in by_day if k not in spec.BERTHS}
        self.night = {**self.outer, **{k: self.plan(x, y, a) for k, x, y, a in harbour.berths()}}
        self.day = {k: self.plan(x, y, a) for k, x, y, a in by_day}

    def test_no_boat_touches_another_or_the_quay(self):
        for hulls in (self.day, self.night):
            for i in hulls:
                self.assertTrue(all(hulls[i].distance(hulls[j]) > 0.05 for j in hulls if j < i), i)
                self.assertTrue(all(y < terrain.quay_face(x) - spec.QUAY_STONE["front"] - spec.QUAY_STONE["proud"] - 0.3 for x, y in hulls[i].exterior.coords), i)

    def test_the_ropes_hold_at_both_ends_and_cross_no_boat(self):
        """From the turns on a bollard over the coping to the post at the stern or the bow of the boat's own hull."""
        for boat in harbour.berths():
            for post, line in zip(spec.BERTHS[boat[0]][2:], harbour.moorings(*boat)):
                turn, edge, end = line
                self.assertIn(post, spec.ART["harbour"]["bollards"])
                self.assertAlmostEqual(math.hypot(turn[0] - post, turn[1] - terrain.quay_face(post) - 0.7), spec.ROPE["round"])
                self.assertGreater(edge[2], spec.QUAY_Z + spec.QUAY_STONE["lip"])
                self.assertLess(self.night[boat[0]].distance(Point(*end[:2])), 0.02)
                path = LineString([p[:2] for p in line])
                self.assertTrue(all(path.distance(hull) > 0.3 for k, hull in self.night.items() if k != boat[0]))

    def test_the_ropes_run_over_the_gunwale(self):
        """Where a rope crosses the edge of its own boat, it hangs over the wood."""
        b = spec.BOAT
        tied = [(boat, line, spec.ROPE["sag"]) for boat in harbour.berths() for line in harbour.moorings(*boat)]
        tied += [(boat, line, spec.ROPE["slack"]) for boat in harbour.day_spots(harbour.FAIR) for _pile, line, _end in harbour.pier_moorings(*boat)]
        self.assertEqual(len(tied), 2 * (len(spec.BERTHS) + len(spec.FAIR_BOATS)))
        for boat, line, sag in tied:
            hull, (_k, x, y, way) = self.night[boat[0]], boat
            with self.subTest(boat=boat[0]):
                m = Mesh()
                boats.rope(m, line, sag)
                over = [p for p in m.arrays()[0].reshape(-1, 3) if hull.exterior.distance(Point(*p[:2])) < 0.12]
                self.assertTrue(over)
                for px, py, pz in over:
                    t = ((px - x) * math.cos(way) + (py - y) * math.sin(way)) / (b["length"] / 2)
                    self.assertGreater(pz, spec.WATER_Z + boats.hull_section(max(-1.0, min(1.0, t)), b["beam"], b["depth"])[1])


SEA = -0.2      # the sea of the game under the water of the harbour (town/__init__.py make_town)


class WreckTest(unittest.TestCase):
    def test_it_lies_in_the_water_off_the_stone(self):
        """The sea runs in over the gunwale of the stern and leaves that of the bow a metre and more over it; the hull is clear of the quay and the bed."""
        t, _ = kept.world()
        m = Mesh()
        wreck.boat(m)
        V, _c, _e, _k, _s, _r, solid = m.arrays()
        hull = V[solid == COLLIDER].reshape(-1, 3)
        self.assertLess(hull[:, 2].min(), -0.8)
        for s in (1, -1):
            edge = [wreck.turned([wreck.HULL.side(t, 0, s)])[0][2] for t in wreck.HULL.t]
            self.assertLess(edge[0], SEA)
            self.assertGreater(edge[-1], SEA + 1.0)
        self.assertGreater(hull[:, 2].max(), 1.0)
        for x, y, z in hull:
            self.assertLess(y, terrain.quay_face(x) - spec.QUAY_STONE["front"] - spec.QUAY_STONE["proud"] - 0.3)
            self.assertGreater(z, terrain.height_at(t["Hc"], x, y))


class BenchTest(unittest.TestCase):
    """What a body meets of the benches of the overlooks and of the things before the quay row (spec.BENCH, spec.QUAY_THINGS)."""

    def bodies(self, make):
        """The outlines of the solid blocks that `make` puts into a mesh."""
        m = Mesh()
        make(m)
        V, _c, _e, _k, _s, _r, solid = m.arrays()
        sides = unary_union([MultiPoint(b[:, :2]).convex_hull.buffer(0.01, join_style='mitre') for b in V[solid == COLLIDER]])
        return list(sides.geoms)

    def test_every_bench_stops_a_body_and_leaves_its_overlook_free(self):
        t, _blds = kept.world()
        found = self.bodies(lambda m: edges.benches(m, t))
        self.assertEqual(len(found), sum(1 for i in t['overlooks'] if i != 'o2'))                    # (o2 is on a roof, away from the ground)
        for o in t['overlooks'].values():
            self.assertTrue(all(b.distance(Point(o['xy'])) > 0.4 for b in found))                    # the body's radius is 0.35 m

    def test_the_things_of_the_quay_leave_it_open(self):
        found = self.bodies(harbour.quay_things)
        self.assertEqual(len(found), sum(kind != 'net' for kind, *_ in spec.QUAY_THINGS))
        for b in found:
            self.assertTrue(all(y > terrain.quay_face(x) + 5.0 for x, y in b.exterior.coords))


class NightBenchTest(unittest.TestCase):
    """The father's bench (finds `keeper bench`, `keeper bench night`, spec.NIGHT_BENCH): beside the keeper's stair until the storm, on the upper north lane in its night."""

    @classmethod
    def setUpClass(cls):
        cls.t, cls.blds = kept.world()
        sh = world.shared(cls.t, cls.blds)
        world.objects(cls.t, cls.blds, sh)
        cls.finds = {f.id: f for f in cls.t["finds"]}
        cls.made = {moment: sh.by_moment[moment].arrays() for moment in "AB"}

    def test_one_bench_in_every_state(self):
        for moment, name in (("A", "keeper bench"), ("B", "keeper bench night")):
            f, (V, _c, _e, _k, _s, _r, solid) = self.finds[name], self.made[moment]
            self.assertEqual(f.moments, moment)
            at = V.reshape(-1, 3, 3)[:, :, :2]
            others = [g.xy for g in self.finds.values() if g.alone and g.moments == moment and g is not f]
            bench = np.hypot(*(at - f.xy).transpose(2, 0, 1)).max(axis=1) < 1.0
            rest = np.array([np.hypot(*(at - xy).transpose(2, 0, 1)).max(axis=1) < 5.0 for xy in others]).any(axis=0) if others else np.zeros(len(at), bool)
            rest |= np.array([np.hypot(*(at - (x, y)).transpose(2, 0, 1)).max(axis=1) < 4.0 for x, y, *_ in spec.SQUARE_STALLS]).any(axis=0)      # the market of the day, or what the wind left of it
            for tag, shop in spec.TRADES.items():                                                    # and the five shops of the quay, open or shut
                rest |= np.hypot(*(at - trades.shop_frame(None, tag).pt(0.0, 2.0, 0.0)[:2]).transpose(2, 0, 1)).max(axis=1) < 3.5
            self.assertTrue((bench | rest).all())                                                # the mesh of the moment holds it, and what else the table gives to that moment alone
            self.assertTrue((solid[bench] == COLLIDER).any())

    def test_the_stair_opens_to_it_at_noon(self):
        """Its legs stand on the ground, and no wall of the stair stands between the flight and its seat."""
        f, seat = self.finds["keeper bench"], land.STAIR_SEAT
        V = self.made["A"][0].reshape(-1, 3, 3)[self.made["A"][6] != COLLIDER].reshape(-1, 3)
        V = V[np.hypot(*(V[:, :2] - f.xy).T) < 1.0]
        for x, y, z in V[V[:, 2] < V[:, 2].min() + 0.01]:
            self.assertAlmostEqual(z, terrain.height_at(self.t["Hc"], x, y), delta=0.15)
        ahead = np.array([math.sin(seat["facing"]), -math.cos(seat["facing"])])
        way = LineString([f.xy + 0.3 * ahead, f.xy + 2.2 * ahead]).buffer(0.35)                   # a body's width, from the seat onto the treads
        cheeks = [item for item in edges.plan_stairs_walls(self.t, self.blds) if item[0] == "cheek"]
        self.assertTrue(cheeks)
        for _kind, (x, y, _z), (long, thick, _h), ang, *_ in cheeks:
            u = np.array([math.cos(ang), math.sin(ang)]) * long / 2
            self.assertFalse(LineString([(x, y) - u, (x, y) + u]).buffer(thick / 2, cap_style=2).intersects(way))

    def night_bench(self):
        """The triangles of the bench in the mesh of the night, which holds the wrecks of the quay too, and the solid of each."""
        V, solid = self.made["B"][0].reshape(-1, 3, 3), self.made["B"][6]
        near = np.hypot(*(V[:, :, :2] - self.finds["keeper bench night"].xy).transpose(2, 0, 1)).max(axis=1) < 1.0
        return V[near], solid[near]

    def test_a_body_passes_it_on_the_lane(self):
        lane = next(w for w in self.t["ways"] if w["id"] == "northup")
        bench = MultiPoint(self.night_bench()[0].reshape(-1, 3)[:, :2]).convex_hull
        edge = LineString(lane["p"]).parallel_offset(lane["w"] / 2, "left")                          # its lower edge, the north one: the line runs from west to east
        self.assertGreaterEqual(bench.distance(edge), spec.NIGHT_BENCH["free"])
        self.assertTrue(LineString(lane["p"]).buffer(lane["w"] / 2).contains(bench))              # none of it in the bank

    def test_its_legs_stand_on_the_ground(self):
        V, solid = self.night_bench()
        V = V[solid != COLLIDER].reshape(-1, 3)                                                  # what is drawn of it
        feet = V[V[:, 2] < V[:, 2].min() + 0.01]
        self.assertEqual(len(np.unique(feet[:, :2].round(3), axis=0)), 8)                         # two legs as deep as the seat, four corners each
        for x, y, z in feet:
            self.assertAlmostEqual(z, terrain.height_at(self.t["Hc"], x, y), delta=0.03)


class StageTest(unittest.TestCase):
    """The stage of the sea watch (parts/stage.py, spec.STAGE), its public's boats, and what the storm night has left of them."""

    def solids(self, make):
        m = Mesh()
        make(m)
        V, _c, _e, _k, _s, _r, solid = m.arrays()
        self.assertLessEqual(set(solid.tolist()), {0, COLLIDER})
        return V[solid == COLLIDER].reshape(-1, 3)

    @staticmethod
    def plans():
        """The hulls of the two workboats and of the public's boats in plan."""
        out = [((*stage.on_stage(s, n, 0)[:2],), stage.ALONG + math.pi, size) for s, n, *size in (b[:6] for b in spec.STAGE["boats"])]
        out += [stage.public_place(k) for k in range(len(spec.STAGE_PUBLIC["boats"]))]
        polygons = []
        for (x, y), way, (long, beam, depth, bow) in out:
            t = np.linspace(-1.0, 1.0, 11)
            half = np.array([boats.hull_section(q, beam, depth, bow)[0] for q in t])
            u, v = np.concatenate([t, t[::-1]]) * long / 2, np.concatenate([half, -half[::-1]])
            polygons.append(Polygon(np.stack([x + u * math.cos(way) - v * math.sin(way), y + u * math.sin(way) + v * math.cos(way)], axis=1)))
        return polygons

    def test_the_boats_float_free(self):
        """No boat of the stage touches another, one of the basin, the pier or the quay; none lies where the last ferry lands her people (x 6 .. 12, y -34 .. -29)."""
        hulls = self.plans()
        others = [BerthTest.plan(x, y, a) for _k, x, y, a in harbour.day_spots(range(len(harbour.BOAT_SPOTS) + len(spec.FAIR_BOATS)))]
        pier = Polygon([(spec.PIER_X - 1.2, -26), (spec.PIER_X + 1.2, -26), (spec.PIER_X + 1.2, -38.8), (spec.PIER_X - 1.2, -38.8)])
        for i, hull in enumerate(hulls):
            with self.subTest(boat=i):
                self.assertTrue(all(hull.distance(h) > 0.1 for h in hulls[:i] + others))
                self.assertGreater(hull.distance(pier), 0.5)
                self.assertFalse(hull.intersects(Polygon([(6, -34), (12, -34), (12, -29), (6, -29)])))
                self.assertTrue(all(y < terrain.quay_face(x) - harbour.coping_front() - 0.1 for x, y in hull.exterior.coords))

    @staticmethod
    def watchers(*groups):
        """The figures of data/opening.tsv of these groups: (name, x, y)."""
        rows = (line.split("\t") for line in (Path(__file__).resolve().parents[3] / "data" / "opening.tsv").read_text(encoding="utf-8").splitlines())
        return [(row[1], *(float(v) for v in row[2].split()[::2])) for row in rows if row[0] == "figure" and row[4] in groups]

    def test_the_audience_stands_on_the_quay(self):
        """The people of data/opening.tsv who watch stand on the quay behind its edge, a step from each other, off the gangway and out of the benches; seven, and with those afloat and the player of the drum eleven, no two of one face."""
        feet = [place[1:] for place in self.watchers("audience", "leaving:watch")]
        names = [name for name, _x, _y in self.watchers("audience", "leaving:watch", "afloat", "player:stand:drum")]
        self.assertEqual((len(feet), len(names), len(set(names))), (7, 11, 11))
        a, b, wide = stage.boarding()
        way = LineString([a[:2], b[:2]]).buffer(0.5 * wide)
        long, deep = spec.STAGE["bench"][:2]
        seats = [LineString([(x - 0.5 * long * math.sin(math.radians(w)), y + 0.5 * long * math.cos(math.radians(w))),
                             (x + 0.5 * long * math.sin(math.radians(w)), y - 0.5 * long * math.cos(math.radians(w)))]).buffer(0.5 * deep) for x, y, w in spec.STAGE["benches"]]
        for i, (x, y) in enumerate(feet):
            with self.subTest(name=names[i]):
                self.assertGreater(y, terrain.quay_face(x) - harbour.coping_front() + 0.25)
                self.assertTrue(all(math.dist((x, y), other) > 0.7 for other in feet[:i]))
                self.assertGreater(way.distance(Point(x, y)), 0.3)
                self.assertTrue(all(seat.distance(Point(x, y)) > 0.15 for seat in seats))

    def test_the_lit_place_lies_on_the_cloth(self):
        """The three places the water mirrors the sail from: the side level with the middle, the top over it, all within 0.6 m of the plane of the cloth."""
        middle, side, top = (np.array(p) for p in stage.lit_place())
        self.assertGreater(top[2] - middle[2], 0.8)
        self.assertGreater(math.dist(side[:2], middle[:2]), 1.0)
        for u, w in ((0.3, 0.6), (0.5, 0.9), (0.7, 0.7)):
            p = np.array(stage.sail_point(u, w)) - middle
            along = (side - middle)[:2] / math.dist(side[:2], middle[:2])
            self.assertLess(abs(p[0] * along[1] - p[1] * along[0]), 0.6)

    def test_the_public_sits_and_looks_at_the_singer(self):
        """Two on a thwart, 0.55 m of width each and 0.6 m free before their thwart; each bow points to the singer within 25 degrees and no two alike; the feet are inside the hull."""
        p, singer = spec.STAGE_PUBLIC, stage.on_stage(*spec.STAGE["singer"], spec.STAGE["deck"])
        self.assertGreaterEqual(p["apart"], 0.55)
        self.assertGreaterEqual(min(b - a for a, b in zip(p["thwarts"], p["thwarts"][1:])) - p["wide"], 0.6)
        hulls, turns = self.plans()[2:], []
        for k, boat in enumerate(p["boats"]):
            off = math.degrees(math.atan2(singer[1] - boat[0][1], singer[0] - boat[0][0])) - boat[1] - 180.0
            turns.append((off + 180.0) % 360.0 - 180.0)
            self.assertLessEqual(abs(turns[-1]), 25.0)
            self.assertGreaterEqual(0.33 * boat[2] - 0.31 - p["thwarts"][-1] - 0.5 * p["wide"], 0.6)
        self.assertEqual(len({round(t) for t in turns}), len(turns))
        self.assertTrue(all(hulls[k].contains(Point(x, y)) for k, x, y, _z, _way in public_seats()))

    def test_no_bow_hides_who_sings(self):
        """Nothing of a hull stands higher than the head of its stem, 0.2 m over the gunwale at the bow: the shots of the song look over the bows."""
        hulls = [(boat[2:6], lambda m, k=k: stage.public_hull(m, k)) for k, boat in enumerate(spec.STAGE_PUBLIC["boats"])]
        hulls.append((max((boat[2:6] for boat in spec.STAGE["boats"]), key=lambda size: size[2] * 0.58 + size[3]), stage.stage_hulls))
        for k, ((_long, beam, depth, bow), build) in enumerate(hulls):
            m = Mesh()
            build(m)
            with self.subTest(hull=k):
                top = m.arrays()[0].reshape(-1, 3)[:, 2].max()
                self.assertLess(top, spec.WATER_Z + boats.hull_section(1.0, beam, depth, bow)[1] + 0.21)

    def test_the_drum_stands_before_its_player(self):
        """The drum stands on the floor within the reach of who strikes it, its near skin between the hip and the chest, and leaves the singer her place."""
        m = Mesh()
        stage.drum(m)
        points = np.asarray(m.V, float).reshape(-1, 3)
        floor, d = spec.STAGE["deck"], spec.STAGE["drum"]
        self.assertAlmostEqual(points[:, 2].min(), floor, delta=0.03)
        singer = np.array(stage.on_stage(*spec.STAGE["singer"], floor))
        self.assertGreater(np.hypot(*(points[:, :2] - singer[:2]).T).min(), 0.45)
        tilt = math.radians(d["tilt"])
        self.assertLess(d["ahead"] - 0.5 * d["long"] * math.cos(tilt), 0.45)
        self.assertTrue(0.6 < d["high"] + 0.5 * d["long"] * math.sin(tilt) < 1.1)

    def test_the_lanterns_of_the_public_hang_over_the_water(self):
        """Every boat of the public has its lanterns, all above the water, and one of them on the foredeck."""
        for k in range(len(spec.STAGE_PUBLIC["boats"])):
            tops = stage.public_lanterns(k)
            self.assertEqual(len(tops), 1 + 2 * len(spec.STAGE_PUBLIC["lanterns"]))
            self.assertGreater(min(top[2] for top in tops) - 2.5 * 0.15, 0.1)

    def test_the_storm_leaves_boats_that_were_there(self):
        """The two hulls of the public that lie about in the storm night have the size and the colours of boats that lay before the stage."""
        there = [(*boat[2:6], *boat[6:8]) for boat in spec.STAGE_PUBLIC["boats"]]
        for name in ("capsized", "thrown"):
            lost = spec.STAGE_STORM[name]
            with self.subTest(boat=name):
                self.assertIn((*lost["size"], *lost["look"][:2]), there)

    def test_the_models_afloat_have_seats(self):
        """Those of data/opening.tsv who sit in the public's boats are on seats, one each."""
        hips = [(x - spec.STAGE_PUBLIC["feet"] * math.cos(w), y - spec.STAGE_PUBLIC["feet"] * math.sin(w)) for _boat, x, y, _z, w in public_seats()]
        taken = [min(range(len(hips)), key=lambda i: math.dist(place, hips[i])) for place in [place[1:] for place in self.watchers("afloat")]]
        self.assertEqual(len(set(taken)), 3)
        self.assertTrue(all(math.dist(place, hips[i]) < 0.05 for place, i in zip([place[1:] for place in self.watchers("afloat")], taken)))

    def test_it_is_walked_up_by_its_gangway(self):
        """From the coping onto the floor on a slope that is walked, clear of the bollards."""
        a, b, wide = stage.boarding()
        self.assertLess((b[2] - a[2]) / np.hypot(*(b - a)[:2]), 0.25)
        self.assertTrue(-harbour.coping_front() < a[1] - terrain.quay_face(a[0]) < 0.0)
        self.assertTrue(all(math.dist(a[:2], (x, terrain.quay_face(x) + 0.7)) > 0.5 * wide + 1.0 for x in (-7.0, -0.5)))

    def test_the_singer_stands_before_the_bright_place(self):
        """She and who listens stand on the floor, clear of the players; from the pier's head and from the quay's edge the bright place of the sail is behind her, the mast's shadow is not."""
        s0, s1, n0, n1, _count = spec.STAGE["floor"]
        for s, n in (spec.STAGE["singer"], spec.STAGE["listener"]):
            self.assertTrue(s0 + 0.5 < s < s1 - 0.5 and n0 + 0.5 < n < n1 - 0.5)
            self.assertTrue(all(math.dist((s, n), p[:2]) > 0.9 for p in spec.STAGE["players"]))
        s, n = spec.STAGE["singer"]
        for eye in ((9.0, -35.5), (0.6, -27.1)):
            rel = np.subtract(eye, spec.STAGE["c"])
            es, en = rel @ stage.D, rel @ stage.N
            behind = s + (s - es) * (n + 1.55) / (en - n)
            u = (behind + 3.6) / 7.3
            with self.subTest(eye=eye):
                self.assertGreater(stage.shine(u, spec.STAGE["pool"][1]), 0.7)

    def test_the_quay_keeps_its_ways_and_its_photos(self):
        """The benches and the board stand clear of the gangway, of each other, and of the places and the lines of the photos of the quay (data/photos.tsv E1, E2)."""
        long, deep = spec.STAGE["bench"][:2]
        plans = []
        for x, y, way in spec.STAGE["benches"]:
            a = math.radians(way) + math.pi / 2
            along, across = np.array([math.cos(a), math.sin(a)]) * long / 2, np.array([-math.sin(a), math.cos(a)]) * deep / 2
            plans.append(Polygon([np.array([x, y]) + i * along + j * across for i, j in ((1, 1), (1, -1), (-1, -1), (-1, 1))]))
        plans.append(Point(spec.STAGE["board"][:2]).buffer(0.4))
        for i, plan in enumerate(plans):
            with self.subTest(thing=i):
                self.assertTrue(all(plan.distance(p) > 0.8 for p in plans[:i]))
                self.assertGreater(plan.distance(Point(*stage.boarding()[0][:2])), 1.1)
        singer = stage.on_stage(*spec.STAGE["singer"], 0)[:2]
        for line in (LineString([(0.6, -27.1), singer]).buffer(0.4), LineString([(5.2, -26.9), (1.6, -21.55)]).buffer(0.3)):
            self.assertFalse(any(line.intersects(plan) for plan in plans))

    def test_the_storm_leaves_the_ways_free(self):
        """The one boat on the quay leaves 2.5 m to the houses; nothing stands in the view of the ending over the boats that came home (data/ending.tsv harbour_boats) or in their berths."""
        V = self.solids(stage.broken)
        self.assertTrue(all(y < terrain.quay_face(x) + land.QUAY_DEPTH - 2.5 for x, y, _z in V))
        m = Mesh()
        stage.broken(m)
        stage.washed_up(m)
        for make, hull, _x, _y, _share in stage.adrift():
            if not hull:
                make(m)
        V = m.arrays()[0].reshape(-1, 3)
        plan = [Point(*p[:2]) for p in V[V[:, 2] > 0.3]]
        view = LineString([(4.0, -28.3), (-9.0, -33.5)]).buffer(1.2)
        self.assertFalse(any(view.contains(p) for p in plan))
        for _k, x, y, a in harbour.berths():
            self.assertTrue(all(BerthTest.plan(x, y, a).distance(p) > 0.2 for p in plan))


class SeaWatchThingsTest(unittest.TestCase):
    def test_the_highest_water_stood_over_a_head(self):
        """The lines go up from a knee to over the head of a body (1.72 m), each clear of the next with its sign."""
        levels = [line[0] for line in spec.WATER_LINES["lines"]]
        self.assertGreater(levels[-1], 1.72)
        self.assertTrue(all(b - a > 0.2 for a, b in zip(levels, levels[1:])))

    def test_both_are_read_in_the_night_alone(self):
        for thing in (sea_watch.lines_thing(), sea_watch.bag_thing()):
            self.assertEqual(thing["verb"], "read")
            self.assertEqual({moment for _state, moment, *_rest in thing["boxes"]}, {"B"})

    def test_the_bag_stands_on_the_form(self):
        """The form's top is under the whole bag and what lies beside it; the bag, the clothes and the shoes are parts of the look of the thing."""
        u0, u1, v0, v1, top = spec.HALL_UPPER["furniture"][spec.SUZU_BAG["on"]]
        _x, y, z = sea_watch.form()
        self.assertAlmostEqual(z, spec.HALL_UPPER["floor"] + top)
        self.assertGreaterEqual(y - spec.SUZU_BAG["clothes"] - 0.2, -3.4 + v0)
        self.assertLessEqual(y + 0.5 * spec.SUZU_BAG["size"][0], -3.4 + v1)


    def test_the_letter_lies_before_the_bag(self):
        """The sheet that is read is boxes[0] (the view centres it): on the form, clear of the bag, and at the bag's middle along the form."""
        b, box = spec.SUZU_BAG, sea_watch.bag_thing()["boxes"][0]
        x, y, _z = sea_watch.form()
        (lx, ly, _lz), (hx, _hy, hz) = box[3], box[4]
        self.assertLess(hz, 0.02)                                                    # a sheet that lies flat (TownSessionBeats kSheetThick)
        self.assertAlmostEqual(ly, y)
        self.assertGreater(lx - hx - 0.01, x - b["back"] + 0.5 * b["size"][1])
        u0, u1 = spec.HALL_UPPER["furniture"][b["on"]][:2]
        self.assertLess(lx + hx + 0.01, x + 0.5 * (u1 - u0))
        self.assertLessEqual(len(box[6]), 32)


class HomeTest(unittest.TestCase):
    def test_both_are_read_in_the_night_alone_inside_the_room(self):
        """The names are those of data/clues.tsv; each is read from the floor of the room, in reach (1.6 m) of what is seen, and not from the path before the door."""
        self.assertEqual([thing["name"] for thing in home.things()], ["key hook", "chalk drawings", "home note", "home supper"])
        x0, x1, y0, y1 = cottage.cottage_x(-cottage.HALF), cottage.cottage_x(cottage.HALF), cottage.cottage_y(0.0), cottage.cottage_y(cottage.D)
        for thing in home.things()[:2]:                                              # the last two are seen and never read
            self.assertEqual(thing["verb"], "read")
            self.assertEqual({moment for _state, moment, *_rest in thing["boxes"]}, {"B"})
            x, y, _z = thing["handle"]
            self.assertTrue(x0 < x < x1 and y0 < y < y1)
            self.assertLess(math.dist((x, y), thing["boxes"][0][3][:2]), 1.8)
        x, y, _z = home.things()[0]["handle"]
        self.assertGreater(math.dist((x, y), (cottage.cottage_x(0.0), y1 + 0.2)), 1.6)

    def test_the_trace_of_the_missing_keys_fills_the_empty_place(self):
        """It lies under its own hook, on the board, clear of its neighbours', and the mark of the night has the same pieces."""
        k = spec.HOME["hooks"]
        m = Mesh()
        home.pale_trace(m)
        V = np.array(m.V).reshape(-1, 3) - home.door_wall().at(0.0, 0.0)
        a, w = home.hook_places()[k["empty"]]
        self.assertTrue(a - k["step"] < V[:, 0].min() and V[:, 0].max() < a + k["step"])
        self.assertTrue(w + k["over"] - k["board"] < V[:, 2].min() and V[:, 2].max() < w + 0.01)
        self.assertLess(V[:, 1].max(), 0.0)                       # off the wall, toward the room
        self.assertEqual(sum(map(len, home.trace())), len(home.hook_thing()["boxes"][0][-1]))


class FerryTest(unittest.TestCase):
    def test_the_ferry_lies_off_the_mole(self):
        """The hull clears the outer side of the mole by the pier end's gap at the least, yet near enough to throw a rope; its bow is nearer than its stern."""
        f, half = ferry.Berth(spec.DAY_FERRY["c"], spec.DAY_FERRY["heading"]), spec.DAY_FERRY["length"] / 2
        hull = Polygon(ferry.deck_outline(f))
        mole = LineString(spline(spec.MOLE, 60)).buffer(spec.MOLE_WIDTH / 2, cap_style="flat")
        self.assertTrue(hull.is_valid)
        self.assertGreater(hull.distance(mole), 4.4)
        self.assertLess(hull.distance(mole), 6.0)
        self.assertLess(Point(f.at(half, 0, 0)[:2]).distance(mole), Point(f.at(-half, 0, 0)[:2]).distance(mole))

    def test_the_sheets_of_the_wash_stay_under_the_water(self):
        """The foam is the sea's own (it breaks over less than 0.6 m of water): the sheets nowhere come up to the sea's level (-0.2 m), and their outer side is
        past that depth."""
        wash = spec.DAY_FERRY["wash"]
        self.assertLess(max(w for _u, _out, w in wash["stern"]), -0.2)
        self.assertLessEqual(wash["edge"], -0.8)

    def test_its_solids_are_never_drawn(self):
        for make in (ferry.day_ferry, ferry.last_ferry):
            self.assertLessEqual({0, COLLIDER}, set(make().arrays()[6].tolist()))

    def test_the_last_ferry_lies_at_the_mole_behind_the_pier(self):
        """The hull is off the mole by its fenders (0.35 m) and no more than a step, the brow and the gangway land on the mole where it has no parapet, and no boat lies in the way."""
        f, line = ferry.Berth(spec.LAST_FERRY["c"], spec.LAST_FERRY["heading"]), spline(spec.MOLE, 60)
        mole = LineString(line).buffer(spec.MOLE_WIDTH / 2, cap_style="flat")
        self.assertTrue(0.35 < Polygon(ferry.deck_outline(f)).distance(mole) < 0.7)
        brow, way = spec.LAST_FERRY["brow"], spec.LAST_FERRY["gangway"]
        foot = f.at(brow["u"], ferry.half_beam(2 * brow["u"] / spec.DAY_FERRY["length"]) + brow["run"], 0)[:2]
        w = spec.MOLE_WALL
        for p in (foot, way["b"], *(post for _bitt, post in spec.LAST_FERRY["lines"])):
            self.assertTrue(mole.contains(Point(p)))
            i = int(np.argmin(np.hypot(*((line[1:] + line[:-1]) / 2 - p).T)))
            self.assertGreaterEqual((i + w["phase"]) % w["every"], w["run"])
        deck = LineString([way["a"], way["b"]]).buffer(way["width"] / 2, cap_style="flat")
        for _k, x, y, a in harbour.day_spots(range(len(harbour.BOAT_SPOTS) + len(spec.FAIR_BOATS))):
            u = 0.5 * spec.BOAT["length"] * np.array([math.cos(a), math.sin(a)])
            boat = LineString([(x, y) - u, (x, y) + u]).buffer(spec.BOAT["beam"] / 2, cap_style="flat")
            self.assertGreater(deck.distance(boat), 0.3)


class NightThingsTest(unittest.TestCase):
    def test_the_candles_of_the_church(self):
        """Every candle stands inside the walls of the nave and burns with its two parts, and each light is near a flame or over the pews; all in the storm alone."""
        candles, brackets = church.candle_places()
        self.assertEqual(len(brackets), 2 * len(spec.CHURCH_CANDLES['brackets']))
        for x, y, _z, _high in candles:
            self.assertTrue(CH.X0 < x < CH.X1 and CH.Y0 + CH.TH < y < CH.Y1 - CH.TH)
        for part in range(len(church.FLAME)):
            self.assertEqual(len(church.nave_flames(part).V), len(candles) * 24)
        for x, y, z, _range, _strength, _flicker, dark in church.candle_lights():
            self.assertLess(min(math.dist((x, y, z), c[:3]) for c in candles), 4.0)
            self.assertNotIn('storm', dark)
            self.assertEqual(len(dark), 3)

    def test_the_panes_look_into_the_room(self):
        """The panes of the windows as the room sees them: every triangle of them faces the middle of the nave."""
        mesh = Mesh()
        church.nave_panes(mesh)
        middle = np.array([*spec.CHURCH['c'], spec.CHURCH_FLOOR + 4.0])
        for a, b, c in np.array(mesh.V):
            self.assertGreater(np.dot(np.cross(b - a, c - a), middle - a), 0.0)

    def test_no_wall_of_the_cemetery_in_the_nave(self):
        """The line of the cemetery's east wall runs through the church, and no piece of it stands there."""
        t, _blds = kept.world()
        mesh = Mesh()
        edges.cemetery(mesh, t['Hc'], np.random.default_rng(1), t)
        at = np.array(mesh.V).reshape(-1, 3)
        inside = (at[:, 0] > CH.X0) & (at[:, 0] < CH.X1) & (at[:, 1] > CH.Y0) & (at[:, 1] < CH.Y1)
        self.assertFalse(inside.any())

    def test_the_leaves_of_the_church_door(self):
        """Each open leaf stands inside the opening, clear of its reveal, and the way between the two is wide enough for the body (balls of 0.35 m, src/scene/Player.h) with room to spare."""
        south, north = CH.door_leaves(spec.CHURCH_FLOOR)
        self.assertTrue(CH.DA < south.y0 < south.y1 < north.y0 < north.y1 < CH.DB)
        self.assertGreater(north.y0 - south.y1, 2 * 0.35 + 1.0)
        self.assertLess(north.x1, CH.X1 - CH.TH + 1e-9)

    def test_the_church_board(self):
        """The board leaves the door's way free, its lists lie on the panel between the posts, and its face looks at the square."""
        B, (x, y) = spec.CHURCH_BOARD, spec.CHURCH_BOARD["c"]
        for u in (-0.5 * B["roof"][0], 0.5 * B["roof"][0]):
            self.assertLess(church.on_board(u, 0.0, 0.0)[1] + 0.7, spec.CHURCH_DOOR[1])            # a body passes between it and the door's far side
        self.assertGreater(church.on_board(0.0, 1.0, 0.0)[0] - x, 0.9)
        self.assertGreater(y - 0.5 * B["w"], spec.PORCH["y0"])
        thing, = church.board_things()
        self.assertTrue(thing["text"])                                    # a mark with no line is read by no hand
        for box in thing["boxes"]:
            self.assertLessEqual(len(box[6]), 32)
            for _shape, (u, _v, w), (su, _sv, sw), *_rest in box[6]:
                if sw > 0.3:                                              # a list
                    self.assertLessEqual(abs(u) + 0.5 * su, 0.5 * B["w"] - B["post"])
                    self.assertLessEqual(abs(w) + 0.5 * sw, 0.5 * (B["high"] - B["low"]))

    def test_the_tin_box(self):
        """On the gallery between the parapet and the rail, shut in one box, open in two, all in the storm night, no line of text."""
        thing, = lighthouse.tin_things()
        self.assertEqual((thing["text"], [(b[0], b[1]) for b in thing["boxes"]]), ("", [(0, "B"), (1, "B"), (1, "B")]))
        (r, _deg), (_long, deep, _high) = spec.TIN_BOX["at"], spec.TIN_BOX["size"]
        self.assertGreater(r - 0.5 * deep, spec.LANTERN["r"] + 0.15)
        self.assertLessEqual(r + 0.5 * deep, 2.65)
        for box in thing["boxes"]:
            self.assertLessEqual(len(box[6]), 32)


def table(name):
    """The rows of data/`name`, each its cells split at the tabs, a cell of numbers as a tuple."""
    def cell(text):
        try:
            return tuple(map(float, text.split()))
        except ValueError:
            return text
    lines = (Path(__file__).resolve().parents[3] / "data" / name).read_text(encoding="utf-8").splitlines()
    return [[cell(c) for c in line.split("\t")] for line in lines if line and not line.startswith("#")]


def links():
    """The two ends (x, y, z, yaw) of each row of data/links.tsv, by its name, in the game's axes; a `view` is how a ladder is seen and no link."""
    return {r[0]: r[2:4] for r in table("links.tsv") if r[1] != "view"}


class LighthouseRoomsTest(unittest.TestCase):
    """The rooms of the tower (DESIGN 7.13): the ground room, the keeper's room, the ladder and the hatch into the lamp room."""
    BODY = 0.35                                                            # UNITS: metres: the radius of the walking body

    def inner(self, z):
        """The wall's inner side at the height z over the door, at the middle of a side of the tower, where it is nearest."""
        return (lighthouse.radius(z) - spec.LIGHT["wall"]) * math.cos(math.pi / lighthouse.N)

    def test_the_rooms_fit_under_the_lamp_room(self):
        L = spec.LIGHT
        self.assertAlmostEqual(spec.LIGHT_TOP, 58.4)
        self.assertAlmostEqual(L["room"][1] + L["slab"], L["top"])
        self.assertGreater(L["ground"], 2.4 + 0.5)                          # over the head of the door
        self.assertLess(L["ground"] + L["slab"], L["room"][0] - L["slab"])

    def test_the_furniture_stands_inside_the_wall(self):
        K, low = spec.KEEPER, spec.LIGHT["room"][0]
        for x0, x1, y0, y1, high in (K["bed"], K["table"]):
            self.assertLess(max(math.hypot(x, y) for x in (x0, x1) for y in (y0, y1)), self.inner(low + high) - 0.02)

    def test_the_hatch_is_clear(self):
        """0.80 m square, inside the glass and clear of the lamp's stand; the ladder stands at its east side, the floor behind it holds a body."""
        x0, x1, y0, y1 = spec.KEEPER["hatch"]
        D = spec.KEEPER["ladder"]
        self.assertAlmostEqual(x1 - x0, 0.80)
        self.assertAlmostEqual(y1 - y0, 0.80)
        self.assertAlmostEqual(D["x"], x1)
        self.assertAlmostEqual(D["y"], 0.5 * (y0 + y1))
        self.assertLess(y1 + 0.04, -spec.LAMP["r"])
        self.assertLess(math.hypot(x0, y0), spec.LANTERN["r"] * math.cos(math.pi / 18))
        self.assertGreaterEqual(min(y1 - D["y"], D["y"] - y0) - D["stile"] - 0.5 * D["thick"], D["free"])
        self.assertAlmostEqual(lighthouse.hatch()[1] - x1 - 0.5 * D["thick"], D["free"])
        self.assertLess(math.hypot(lighthouse.hatch()[1] + self.BODY, D["y"]) + self.BODY, spec.LANTERN["r"] * math.cos(math.pi / 18))

    def test_the_ladder_is_whole_steps(self):
        """The lamp room's floor is its last step, and a cycle of the climb is two of them; she stands in the hatch's opening and steps off to a floor that holds her."""
        rung = spec.KEEPER["ladder"]["rung"]
        steps = (spec.LIGHT["top"] - spec.LIGHT["room"][0]) / rung
        self.assertAlmostEqual(steps, round(steps))
        self.assertEqual([r[2] for r in table("clockwork.tsv") if r[:2] == ["climb", "lamp_ladder"]], [(round(2 * rung, 3),)])
        (x, y, low), (off, _y, high) = lighthouse.climb()
        self.assertAlmostEqual(high - low, 3.60)
        x0, x1, y0, y1 = spec.KEEPER["hatch"]
        self.assertTrue(x0 < x - spec.LIGHTHOUSE[0] < x1 and y0 < y - spec.LIGHTHOUSE[1] < y1)
        self.assertGreater(off - spec.LIGHTHOUSE[0] - lighthouse.hatch()[1], self.BODY)

    def test_a_body_comes_up_beside_the_trap(self):
        """She arrives before the open side of the trap's rail, clear of the ladder and the furniture, with 1.4 m behind her for the camera."""
        K = spec.KEEPER
        x0, x1, y0, y1 = K["trap"]
        x, y = K["rise"]
        D, low = K["ladder"], spec.LIGHT["room"][0]
        self.assertLess(max(math.hypot(x1 + 0.04, v) for v in (y0 - 0.04, y1 + 0.04)), self.inner(low + D["over"]))
        self.assertTrue(self.BODY < x0 - x < 0.9 and y0 < y < y1)
        _half, down = K["shaft"]
        weight, slab = spec.LAMP["weight"], spec.LIGHT["slab"]
        self.assertGreater(slab + down, weight["travel"] + weight["high"] - weight["top"])      # the weight ends in its box, and she walks under it
        self.assertGreater(spec.LIGHT["room"][1] - down - low, spec.ROOM_LAMPS["clear"])
        self.assertGreater(K["bed"][2] - y, self.BODY)
        self.assertGreater(math.hypot(x - D["x"], y - D["y"]), 1.0)          # neither in the hands' free space nor offered the ladder
        _up, down = (links()[k] for k in ("tower_up", "tower_down"))
        yaw = math.radians(_up[1][3])
        back = (-math.sin(yaw), -math.cos(yaw))
        wall = self.inner(low + 1.5)
        self.assertLess(math.hypot(x + 1.4 * back[0], y + 1.4 * back[1]), wall)
        came = lighthouse.rise()
        leaves = (spec.LIGHTHOUSE[0] + x0, spec.LIGHTHOUSE[1] + 0.5 * (y0 + y1), came[2])     # the middle of the open side: all of the trap is in reach
        for end, (px, py, pz) in ((_up[1], came), (down[0], leaves)):
            for a, b in zip(end[:3], (px, pz, py)):
                self.assertAlmostEqual(a, b)

    def test_the_ladder_of_the_links_is_the_built_one(self):
        for end, (x, y, z) in zip(links()["lamp_ladder"], lighthouse.climb()):
            for a, b in zip(end[:3], (x, z, y)):
                self.assertAlmostEqual(a, b)

    def test_the_floor_is_whole_but_for_its_hole(self):
        """The strips of a floor cover the round less the hole, and none lies over the hatch."""
        r = 2.4
        hole = lighthouse.hatch()
        area = 0.0
        for q in lighthouse.strips(r, (hole,)):
            area += 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1]))
            u, v = (sum(p[k] for p in q) / 4 for k in (0, 1))
            self.assertFalse(hole[0] < u < hole[1] and hole[2] < v < hole[3])
        whole = math.pi * r * r - (hole[1] - hole[0]) * (hole[3] - hole[2])
        self.assertLess(area, whole)
        self.assertGreater(area, 0.97 * whole)

    def test_a_body_stands_at_the_south_window(self):
        x, y = spec.KEEPER["view"]
        self.assertLess(math.hypot(x, y) + self.BODY, self.inner(spec.LIGHT["room"][0] + 1.0))
        D = spec.KEEPER["ladder"]
        self.assertGreater(D["x"] - x, self.BODY)


class ClockworkTest(unittest.TestCase):
    """data/clockwork.tsv, the parts that the game moves, against the plan (spec.LAMP) that the drawn tower goes by."""

    def setUp(self):
        self.rows = table("clockwork.tsv")
        self.move = {r[1]: r for r in self.rows if r[0] == "move"}

    def game(self, x, y, z):
        """A place from the tower's axis and the lamp room's floor, in the game's axes."""
        return (spec.LIGHTHOUSE[0] + x, spec.LIGHT_TOP + z, spec.LIGHTHOUSE[1] + y)

    def parts(self, name):
        return [r for r in self.rows if r[0] == "part" and r[1] == name]

    def end(self, part, axis):
        """The far end of a part along an axis, from the origin of what moves."""
        return part[3][axis] + 0.5 * part[4][axis]

    def near(self, a, b):
        self.assertEqual(len(a), len(b))
        for p, q in zip(a, b):
            self.assertAlmostEqual(p, q, places=4)

    def test_the_crank_stands_on_the_axle_of_the_plan(self):
        c = spec.LAMP["crank"]
        _move, _name, how, at, yaw, radius = self.move["crank"]
        self.assertEqual((how, yaw), ("turn", (180.0,)))
        self.near(at, self.game(*c["at"]))
        self.near(radius, (c["arm"],))
        handle = [r for r in self.parts("crank") if r[2] == "rod" and r[3][0] > 0.01 and r[3][1] > 0.0]
        for r in handle:
            self.near(r[3][1:], (c["arm"], 0.0))
        self.near((max(self.end(r, 0) for r in handle) - min(r[3][0] - 0.5 * r[4][0] for r in handle),), (c["handle"],))
        north, up = spec.LAMP["hold"]
        hold, = (r for r in self.rows if r[0] == "hold")
        self.near(hold[2], self.game(c["at"][0], c["at"][1] + north, up))
        self.assertGreater(north, c["arm"] + 0.05)                           # the arm turns past the hand

    def test_the_ratchet_wheel_turns_clear_of_the_housing(self):
        c, case = spec.LAMP["crank"]["at"], spec.LAMP["case"]
        teeth, = (r for r in self.parts("crank") if r[6] == (12.0,))
        self.assertGreater(c[2] - math.hypot(self.end(teeth, 1), 0.5 * teeth[4][2]), case[5] + 0.02)
        self.assertLess(case[0], c[0] - teeth[3][0])                         # it stands over the housing, behind the plate for the hand

    def test_the_housing_hides_no_turn_of_the_crank(self):
        """The arm turns over the housing and before it, and she stands clear of it."""
        c, case = spec.LAMP["crank"], spec.LAMP["case"]
        self.assertLess(case[5], c["at"][2] - c["arm"])
        self.assertGreater(case[0], c["at"][0] + 0.03)
        self.assertGreater(case[0] - (c["at"][0] - 0.42), LighthouseRoomsTest.BODY)

    def test_the_weight_goes_down_in_sight(self):
        w, lamp = spec.LAMP["weight"], spec.LAMP
        _move, _name, how, at, _yaw, travel = self.move["weight"]
        self.assertEqual(how, "slide")
        self.near(at, self.game(0.0, 0.0, w["top"]))
        self.near(travel, (w["travel"],))
        parts = self.parts("weight")
        self.near((max(self.end(p, 1) for p in parts),), (0.0,))             # its origin is its upper end
        self.near((min(p[3][1] - 0.5 * p[4][1] for p in parts),), (-w["high"],))
        self.near((max(p[4][0] for p in parts),), (2 * w["r"],))
        self.assertGreater(w["top"] - w["travel"], 0.0)                      # the eye stays in sight at the end
        self.assertLess(w["r"] + 0.03, lamp["hole"])

    def test_the_rope_hangs_from_the_side_of_the_drum(self):
        d, w = spec.LAMP["drum"], spec.LAMP["weight"]
        _move, _name, how, at, yaw, radius = self.move["drum"]
        self.assertEqual((how, yaw), ("turn", (0.0,)))
        self.near(at, self.game(0.0, d["y"], d["high"]))
        self.near(radius, (d["r"],))
        self.assertAlmostEqual(d["y"], d["r"])                               # so that the rope falls on the axis, where the weight goes down
        parts = self.parts("drum")
        rim = max(0.5 * p[4][1] for p in parts)
        self.near((max(self.end(p, 0) for p in parts),), (d["half"],))
        self.assertLess(d["high"] + rim, spec.LAMP["high"] - 0.05)           # under the plate that carries the lens
        self.assertGreater(d["high"] - rim, w["top"])                        # and over the weight that is wound up
        rope, = (r for r in self.rows if r[0] == "rope")
        self.assertEqual(rope[1:3], ["weight", "drum"])
        self.assertGreater(2 * d["half"], 3 * rope[3][0] + 0.03)             # three turns lie on it


class ThrownCartTest(unittest.TestCase):
    def test_what_lies_loose_touches_the_tread_under_it(self):
        """In the storm night every wheel and stone of the cart nobody pushed lies within 1 cm of the tread at its own place, or of the stone it fell on, and no corner
        of the stone on the stair is in a higher tread."""
        t, blds = kept.world()
        plan = world.shared(t, blds).plan
        treads = lintel.stall_treads(t, plan)
        cart = next(th for th in lintel.stall_things(t, plan) if th["name"] == "lintel block")
        across, wide, _along = spec.CART["wheel"]
        size_of = {shape: (across, across, wide) for shape, _c in close.close_meshes()["cart wheel"]}
        for k, stone in enumerate(spec.CART["stones"]):
            size_of.update({shape: (*stone[:2], stone[2] - spec.CART["joint"]) for shape, _c in close.close_meshes()["thrown stone %d" % (k + 1)]})
        pieces = []                                                         # (middle, size, turn, foot, top) of each, in the island's axes
        for state, moment, mat, centre, _half, ang, look in cart["boxes"]:
            if (state, moment, mat) != (0, "B", "block"):
                continue
            seen = set()
            for shape, (u, v, w), _size, turn, roll, _colour, _glow in look:
                if shape in size_of and (size_of[shape], u, v) not in seen: # a wheel, or a stone, a part for each of its colours: the rest is the frame of the cart
                    size = size_of[shape]
                    seen.add((size, u, v))
                    x, y = centre[0] + u * math.cos(ang) - v * math.sin(ang), centre[1] + u * math.sin(ang) + v * math.cos(ang)
                    high = lintel.half_height(size, roll)
                    pieces.append(((x, y), size, ang + turn, centre[2] + w - high, centre[2] + w + high))
        self.assertEqual(len(pieces), 5)
        for (x, y), _size, _turn, foot, _top in pieces:
            under = [lintel.tread_top(treads, x, y, "a piece")] + [top for at, _s, _t, low, top in pieces if low < foot - 0.2 and math.dist(at, (x, y)) < 0.3]
            self.assertLess(abs(foot - max(under)), 0.01, (x, y))
        (x, y), (long, broad, _high), turn, foot, _top = pieces[3]          # the stone that rolled down the stair
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            u, v = 0.5 * a * long, 0.5 * b * broad
            corner = lintel.tread_top(treads, x + u * math.cos(turn) - v * math.sin(turn), y + u * math.sin(turn) + v * math.cos(turn), "a corner")
            self.assertLess(corner, foot + 0.01)

    def test_a_part_beside_the_stair_is_named(self):
        t, blds = kept.world()
        with self.assertRaisesRegex(SystemExit, "the loose stone"):
            lintel.tread_top(lintel.stall_treads(t, world.shared(t, blds).plan), 0.0, 0.0, "the loose stone")


class Recorded(Mesh):
    """A mesh that notes, for every solid piece, its triangles and who made it: the names of the functions of parts/ on the way to it and the name of the block of
    solids/ or the holder of a plant (`pieces`: (first, end, names))."""

    def __init__(self):
        super().__init__()
        self.pieces, self.inside = [], False


def recorded(name):
    make = getattr(Mesh, name)

    def made(self, *args, **kwargs):
        if self.inside:
            return make(self, *args, **kwargs)
        self.inside, first = True, len(self.V)
        try:
            return make(self, *args, **kwargs)
        finally:
            self.inside = False
            if self.solid and len(self.V) > first:
                names, frame = set(), sys._getframe(1)
                while frame:
                    if ".parts." in frame.f_globals.get("__name__", ""):
                        names |= {frame.f_code.co_name, getattr(frame.f_locals.get("b"), "what", None), frame.f_locals.get("holder")}
                    frame = frame.f_back
                self.pieces.append((first, len(self.V), names))
    return made


for _name in ("box", "wedge", "ramp", "prism", "tube", "cyl", "cone", "blob"):
    setattr(Recorded, _name, recorded(_name))


class StopTest(unittest.TestCase):
    """Goods and furniture stop a body (docs/DESIGN.md 7.4)."""
    # what may be walked on though it is no higher than a step: the makers (of parts/, the block of solids/, or the holder of a plant)
    WALKED = {"tread", "stair", "step", "hall_stair", "emit_stairs_walls", "pit",                                # treads, the cheeks of stairs, low walls, kerbs
              "floor", "under door", "wing", "orchard", "shell", "quay_stone", "pier_and_harbour", "north_landing", "batter", "stone_pile",     # floors, copings, a heap of stones
              "house", "cemetery", "lintel", "east pier",                                      # walls: their foot goes into rising ground
              "cellar", "cupboard"}                                                            # what stands in a room under or beside higher ground outside

    @classmethod
    def setUpClass(cls):
        cls.t, cls.blds = kept.world()
        sh = world.shared(cls.t, cls.blds)
        made = []

        def new():
            made.append(Recorded())
            return made[-1]
        with mock.patch.object(world.M, "Mesh", side_effect=new) as fake:
            fake.floor_under = Mesh.floor_under
            world.objects(cls.t, cls.blds, sh)
        cls.mesh = max(made, key=lambda m: len(m.V))
        cls.plan = sh.plan
        V = np.asarray(cls.mesh.V, float)
        cls.tops = V[:, :, 2].max(axis=1)
        cls.owner = np.full(len(V), -1)
        cls.walked = np.ones(len(V), bool)                                     # the floors: the walls' and the walked pieces' tops, and no goods or furniture
        for k, (first, end, names) in enumerate(cls.mesh.pieces):
            cls.owner[first:end] = k
            cls.walked[first:end] = bool(names & cls.WALKED)
        cls.floors = cls.mesh.floor_index()

    def floor(self, x, y, top, piece=-1):
        """The highest floor under `top` at (x, y), the drawn ground or a piece that is walked, and none of `piece`; and whether something lies over `top` there."""
        cell = self.floors["cell"]
        ks = [k for k in self.floors["grid"].get((int(np.floor(x / cell)), int(np.floor(y / cell))), ()) if self.owner[k] != piece or piece < 0]
        only = lambda keep: dict(self.floors, grid={(int(np.floor(x / cell)), int(np.floor(y / cell))): keep})
        ground = float(terrain.surface(self.t["Hc"], x, y))
        fall = math.hypot(*(float(terrain.surface(self.t["Hc"], x + u, y + v)) - ground for u, v in ((0.1, 0.0), (0.0, 0.1)))) / 0.1
        under = [ground] if ground < top - 0.02 and fall < math.tan(math.radians(53.0)) else []      # what is steeper holds no body (src/scene/Player.h)
        for k in ks:
            if self.walked[k]:
                h = Mesh.floor_under(only([k]), x, y, top - 0.02, below=2.0, above=0.0)
                under += [] if h is None else [h]
        over = Mesh.floor_under(only(ks), x, y, top + 0.02, below=0.0, above=0.6) is not None or ground > top + 0.02
        return max(under, default=None), over

    def rise(self, points, top, piece=-1):
        """The least height of `top` over a floor a hand outside the outline of the points; None where no body can stand on it."""
        shape = MultiPoint(points).convex_hull
        if shape.geom_type != "Polygon" or self.floor(shape.centroid.x, shape.centroid.y, top, piece)[1]:
            return None
        ring = shape.buffer(0.15).exterior
        around = [self.floor(*ring.interpolate(s, normalized=True).coords[0], top, piece)[0] for s in np.linspace(0.0, 1.0, 16, endpoint=False)]
        return min((top - z for z in around if z is not None), default=None)

    def test_no_goods_and_no_furniture_is_a_step(self):
        """Every solid of the island whose top a body could step on is of a kind that is meant to be walked."""
        steps = []
        for k, (first, end, names) in enumerate(self.mesh.pieces):
            if names & self.WALKED or {"hut", "bed"} <= names:                 # the lock keeper's bed: the bank rises behind the wall it stands at
                continue
            p = np.asarray(self.mesh.V[first:end], float).reshape(-1, 3)
            rise = self.rise(p[:, :2], p[:, 2].max(), k)
            if rise is not None and rise <= spec.STEP + 0.02:
                steps.append((sorted(filter(None, names)), p.mean(axis=0).round(1).tolist(), round(rise, 2)))
        self.assertEqual(steps, [])

    def test_no_thing_that_is_opened_or_pushed_is_a_step(self):
        """The same of the boxes of the things that are solid (src/scene/Things.h IsSolid): but what is left of the lintel and a crate after the storm is walked over."""
        town_things = [favours.candles_thing(), favours.lantern_thing()] + lintel.stall_things(self.t, self.plan)
        for thing in town_things:
            for _state, moment, kind, (x, y, z), (hx, hy, hz), *rest in thing["boxes"]:
                if hz <= 0.08 or (thing["name"] == "lintel block" and moment == "B"):
                    continue
                c, s = math.cos(rest[0]), math.sin(rest[0])
                corners = [(x + u * hx * c - v * hy * s, y + u * hx * s + v * hy * c) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                rise = self.rise(corners, z + hz)
                self.assertTrue(rise is None or rise > spec.STEP + 0.02, (thing["name"], kind, (x, y, z), rise))

    def test_what_is_drawn_of_the_goods_lies_in_their_body(self):
        """No crate, sack, seat or pot stands out of the body that stops her by more than a finger: no shoe stands in what is drawn."""
        soil = lambda x, y: 0.0
        makers = [("stock " + what, lambda m, what=what: (blocks.stop(m, 0.0, 0.0, 0.0, *spec.FAIR_STALL["stock"][2:4]), stalls.stock(goods.At(m, (0.0, 0.0, 0.0)), what, np.random.default_rng(1)))) for what in stalls.GOODS]
        makers += [(name, lambda m, make=make: make(m, 0.0, 0.0, 0.0, np.random.default_rng(1), soil=soil)) for name, make in (("bench", scenes.bench), ("trough", scenes.trough), ("pews", scenes.pews))]
        for name, make in makers:
            m = Mesh()
            make(m)
            tri, body = np.asarray(m.V, float), np.asarray(m.X) == COLLIDER
            low = tri[~body].reshape(-1, 3)
            low = low[low[:, 2] < spec.STEP]
            if name == "trough":
                low = low[low[:, 0] < 0.95]                                    # the post of the pump beside it
            reach = unary_union([MultiPoint(t[:, :2]).convex_hull for t in tri[body]]).buffer(0.02)
            self.assertTrue(all(reach.covers(Point(p)) for p in low[:, :2]), name)
            self.assertGreaterEqual(tri[body][:, :, 2].max(), spec.BLOCK, name)


class TerraceEndTest(unittest.TestCase):
    def test_a_step_is_a_slope_past_the_end_of_its_wall(self):
        """A step of 1.5 m along y = 0 with a wall on its left half: past the wall no cell is steeper than 45 degrees, along the wall and on the ways nothing moves."""
        step = np.where(terrain.GY > 0.0, 1.5, 0.0)
        none = np.zeros(step.shape, bool)
        kept_ground = (terrain.GX > 8.0) & (terrain.GX < 10.0)
        t = dict(Hc=step.copy(), steps=[([(-12.0, 0.0), (12.0, 0.0)], 1.5)], cut_walls=[], kept=kept_ground, footprint=none, hole=none, land=~none)
        terraces.ease(t, [dict(p=np.array([(-12.0, 0.0), (0.0, 0.0)]))])
        rise = np.abs(np.diff(t["Hc"], axis=0)) / terrain.RES
        past = (terrain.GX[0] > 0.5) & (terrain.GX[0] < 7.5)
        near = np.abs(terrain.GY[1:, 0]) < 1.0
        self.assertLess(rise[near][:, past].max(), 1.0)
        still = ((terrain.GX > -11.5) & (terrain.GX < -0.5)) | kept_ground
        np.testing.assert_array_equal(t["Hc"][still], step[still])


class SceneTest(unittest.TestCase):
    def test_the_cut_stones_of_the_mason_lie_side_by_side(self):
        """The pile was six boxes at random turns, each through the next; then three blocks a body could walk through."""
        m = Mesh()
        scenes.stone_pile(m, 0.0, 0.0, 0.0, np.random.default_rng(1))
        solid, role = np.asarray(m.X), np.asarray(m.R)
        self.assertTrue((solid == COLLIDER).any())
        tri = np.asarray(m.V, float)[(solid != COLLIDER) & (role == ROLE_ID['stone'])]
        stones = [tri[k:k + 12].reshape(-1, 3) for k in range(0, len(tri), 12)]
        self.assertEqual(len(stones), 3)
        for k, a in enumerate(stones):
            for b in stones[k + 1:]:
                if min(a[:, 2].max(), b[:, 2].max()) - max(a[:, 2].min(), b[:, 2].min()) > 0.001:
                    self.assertLess(MultiPoint(a[:, :2]).convex_hull.intersection(MultiPoint(b[:, :2]).convex_hull).area, 1e-6)

    def test_no_prop_lies_under_the_roof_that_is_walked(self):
        """The rope of the sheds was put at the height of the ground, 0.7 m under the slabs."""
        t, blds = kept.world()
        roofs = [b["poly"] for b in blds if b.get("tag") in ("shed1", "shed2", "shed3")]
        for f in t["finds"]:
            if f.prop and any(r.contains(Point(f.xy)) for r in roofs):
                self.assertGreaterEqual(f.z, spec.SHEDROOF_Z - 0.01, f.id)


class RoomTest(unittest.TestCase):
    def test_a_lamp_in_a_room_is_told_from_one_outside(self):
        """The plan's rooms: the office on both floors, the lock keeper's hut, the darkroom, the nave and the keeper's room of the lighthouse; outside, a lamp of the quay, the stage, the arcade
        under the market hall and the lanterns beside the door of the church."""
        _t, blds = kept.world()
        O = spec.OFFICE
        inside = [office.room_lamp("ground_room"), (O["radio"]["light"][0], O["y0"] + O["radio"]["light"][1], office.SILL_Z + O["radio"]["light"][2]), (1.1, -12.4, 7.8),
                  (*spec.HUT["c"], spec.QUAY_Z + 2.0), studio.safelight()[:3], (*spec.CHURCH["c"], spec.CHURCH_FLOOR + 3.0), (spec.LIGHTHOUSE[0] + 1.0, spec.LIGHTHOUSE[1] + 0.5, spec.LIGHT["floor"] + spec.LIGHT["room"][0] + 2.7)]
        outside = [*(lamp[:3] for lamp in harbour.town_lamps()[:len(harbour.lamp_spots())]), stage.lights()[0][:3], (15.1, 1.0, 11.1), (-38.7, 2.5, 27.0), (-38.7, 5.5, 27.0)]
        for at in inside:
            self.assertTrue(world.in_a_room(blds, *at), at)
        for at in outside:
            self.assertFalse(world.in_a_room(blds, *at), at)

    def test_the_lights_of_the_shrines_and_the_suppers(self):
        """Each by its name in the table of finds: the suppers are laid in rooms, but for the table on the open roof of the corner house; the shrines are out of doors."""
        t, blds = kept.world()
        sh = world.shared(t, blds)
        world.objects(t, blds, sh)
        at = {key: place for kind, key, *place in sh.marks if kind == "prop"}
        found = {f.id: world.in_a_room(blds, at[f.id][0], at[f.id][1], at[f.id][2] + scenes.LIT[f.prop][0]) for f in t["finds"] if f.prop in ("shrine", "table_supper", "lamp_bench") and f.id in at}
        self.assertEqual(found, {"hut supper": True, "hall table": True, "keeper work": True, "cottage table": True, "corner supper": False,
                                 "hall shrine": False, "niche": False, "mule shrine": False, "lane shrine": False, **{row[0]: False for row in spec.WAYSIDE}})


if __name__ == "__main__":
    unittest.main()
