"""Tests of the island generator, from the project root:  python -m unittest discover -s tools/map/tests

They hold what the generator must keep: the same plan gives the same island, no house stands on a way, the moments share the ground and the houses, and the town file is read back
by the rules of the game's parser. They do not play the game: that is tests/test_town.cpp, test_things.cpp and test_route.cpp.
"""
import math
import os
import re
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import dlt  # noqa: E402
import town  # noqa: E402
from island import checks, finds, lots, spec, terrain, ways, world  # noqa: E402


class IslandTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t, cls.blds = world.build_world()

    def test_paper_gate(self):
        results, _ = checks.run(self.t, self.blds, art=town.art_triangles)
        _, bad = checks.report(results)
        self.assertEqual(bad, 0, [r for r in results if not r[1] and r[0] not in checks.KNOWN_OPEN])

    def test_the_same_plan_gives_the_same_island(self):
        t2, b2 = world.build_world()
        self.assertTrue(np.array_equal(self.t["Hc"], t2["Hc"]))
        self.assertTrue(all(np.array_equal(a["p"], b["p"]) and np.array_equal(a["z"], b["z"]) for a, b in zip(self.t["ways"], t2["ways"])))
        for moment in "AB":
            a = world.objects(self.t, self.blds, moment, world.shared(self.t, self.blds))
            b = world.objects(t2, b2, moment, world.shared(t2, b2))
            self.assertTrue(np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1]))

    def test_no_house_stands_on_a_way(self):
        named = ("office", "hut", "hall", "church", "tower", "cottage")
        bad = [b["row"] for b in self.blds if b["kind"] not in named and b["row"] not in ("quay", "gate") and lots.on_a_way(b, self.t["ways"])]
        self.assertEqual(bad, [])

    def test_the_moments_share_the_ground_and_the_houses(self):
        sh = world.shared(self.t, self.blds)
        a = world.objects(self.t, self.blds, "A", sh)
        b = world.objects(self.t, self.blds, "B", sh)
        (v, _c, *_), mask = town.merge(a, b)
        both = int((mask == dlt.BOTH).sum())
        self.assertGreater(both, 0.55 * len(v))         # most of the island is the same in both moments (the scenes and the ruins differ); it was 0.7 until the shrubs (9,297 triangles, in both) and the box treads of the stairs were made far fewer: what differs did not change, what is shared did
        self.assertGreater(int((mask == dlt.A).sum()), 100)
        self.assertGreater(int((mask == dlt.B).sum()), 100)

    def test_a_house_draws_the_same_without_another(self):
        """Every random draw is seeded by what it makes (DESIGN 7.10): each house drawn alone is the same as in the row with one fill house fewer."""
        fill = [b for b in self.blds if b.get("row") == "fill"]
        rest = [b for b in self.blds if b is not fill[0]]
        lit_p = 0.17

        def drawn(bs):
            m = world.M.Mesh()
            world.draw_houses(m, self.t, bs, "B", lit_p)
            return m.arrays()[0]
        alone = np.concatenate([drawn([b]) for b in rest if b["kind"] not in world.HERO])
        self.assertTrue(np.array_equal(drawn(rest), alone))

    def test_the_trees_far_from_a_change_of_the_ground_stay(self):
        """Raising the ground of one patch on the summit shoulder moves no tree or shrub 20 m or more from it (each draws from a generator of its own place)."""
        px, py = spec.LIGHTHOUSE[0], spec.LIGHTHOUSE[1] - 15.0
        t2 = dict(self.t)
        t2["Hc"] = self.t["Hc"].copy()
        t2["Hc"][(np.abs(terrain.GX - px) < 4) & (np.abs(terrain.GY - py) < 4)] += 3.0

        def far(t):
            m = world.M.Mesh()
            world.planting.trees(m, t, 14, self.blds)
            v = m.arrays()[0].reshape(-1, 9)                                # a triangle a row
            c = (v[:, 0:3] + v[:, 3:6] + v[:, 6:9]) / 3
            return np.unique(np.round(v[np.hypot(c[:, 0] - px, c[:, 1] - py) > 20.0], 4), axis=0)
        a, b = far(self.t), far(t2)
        self.assertGreater(len(a), 0)
        self.assertTrue(np.array_equal(a, b))

    def test_a_find_goes_with_its_ground(self):
        """Raising the ground under one find by more than spec.FIND_REACH raises the find and its prop with it (finds.settle, DESIGN 7.10): a height written in the table would
        leave the well a step under the ground, with no floor to stand on."""
        f = next(f for f in self.t["finds"] if f.id == "well court")
        lift = 0.8
        t2 = dict(self.t)
        t2["Hc"] = self.t["Hc"].copy()
        t2["Hc"][(np.abs(terrain.GX - f.xy[0]) < 4) & (np.abs(terrain.GY - f.xy[1]) < 4)] += lift
        t2["finds"] = finds.placed(t2, self.blds)
        g = next(g for g in t2["finds"] if g.id == f.id)
        self.assertAlmostEqual(g.z, f.z + lift, places=2)
        sh = world.shared(t2, self.blds)
        world.objects(t2, self.blds, "A", sh)
        self.assertNotIn(f.id, sh.homeless["A"])
        z = next(m[4] for m in sh.marks["A"] if m[0] == "prop" and m[1] == f.id)
        self.assertAlmostEqual(z, g.z, delta=spec.FIND_REACH)

    def test_no_way_crosses_another_without_a_join(self):
        self.assertEqual(ways.crossings(self.t["ways"]), [])

    def test_the_plain_ground_is_merged(self):
        """Plain ground is drawn in larger squares: the ground has fewer triangles than two per cell."""
        from island import ground
        V, _cell = ground.triangles(self.t)
        cells = int((self.t["d_out"] < ground.RING).sum())
        self.assertLess(len(V), 0.92 * 2 * cells)

    def test_the_ground_has_no_crack(self):
        """Every edge of the ground's mesh and of the rock faces of the cliffs is shared by two triangles, but those on the outline of the drawn cells: a crack
        between squares of two sizes, a vertex in the middle of another triangle's edge (a T-junction), or a seam between the ground and a face that the body could
        fall through leaves an edge used once inside the land. The corners are welded by their place to the millimetre (the ground and a face share points that
        are not points of the grid: where a line of a bed meets the outline of a cliff). Read before the vertices beside the walls of the terraces are pulled
        into them (terraces.slide: the pull moves a vertex in plan and keeps its triangles)."""
        from island import ground
        V, _cell = ground.triangles({k: v for k, v in self.t.items() if k != "slide"})
        rock = self.t["cliffs"]["tris"]
        self.assertGreater(len(rock), 0)
        q = np.rint(np.concatenate([V, rock.astype(np.float32)]).astype(np.float64).reshape(-1, 3) * 1000).astype(np.int64)
        points, vid = np.unique(q, axis=0, return_inverse=True)
        vid = vid.reshape(-1, 3)
        n = len(points)
        edges = np.sort(np.concatenate([vid[:, [0, 1]], vid[:, [1, 2]], vid[:, [2, 0]]]), axis=1)
        keys, uses = np.unique(edges[:, 0] * n + edges[:, 1], return_counts=True)
        self.assertLessEqual(uses.max(), 2)
        a, b = np.divmod(keys[uses == 1], n)
        pa, pb = points[a][:, :2] / 1000.0, points[b][:, :2] / 1000.0
        self.assertTrue((np.hypot(*(pb - pa).T) > 0).all())
        drawn = np.pad(((self.t["d_out"] < ground.RING)[:-1, :-1] & ~self.t["hole"][:-1, :-1]) | self.t["cliffs"]["cells"], 1)    # padded: off the grid is not drawn
        # the two sides of the middle of each edge used once (a quarter of a cell along its normal): exactly one of them is drawn
        d = (pb - pa) / np.hypot(*(pb - pa).T)[:, None]
        mid, nrm = (pa + pb) / 2, np.stack([-d[:, 1], d[:, 0]], 1) * terrain.RES / 2

        def drawn_at(p):
            return drawn[np.floor((p[:, 1] - terrain.Y0) / terrain.RES).astype(int) + 1, np.floor((p[:, 0] - terrain.X0) / terrain.RES).astype(int) + 1]
        self.assertEqual(int((drawn_at(mid + nrm) == drawn_at(mid - nrm)).sum()), 0)

    def test_the_scripted_walk_stays_on_the_pier(self):
        """tools/check.ps1 holds W and D together for 0.8 s (about 3.5 m) from the start, which is on a pier 2.4 m wide with the sea on both sides. The walk is along the pier,
        back toward the quay, and drifts less than 0.9 m sideways (W alone or D alone, as before the start was on the pier, drops into the sea)."""
        yaw, _pitch = town.first_frame()
        forward = np.array([math.sin(yaw), math.cos(yaw)])          # (x, z) of the game; the island's y is the game's z
        right = np.array([math.cos(yaw), -math.sin(yaw)])
        both = forward + right
        both /= np.linalg.norm(both)
        for name, direction in (("W", forward), ("D", right)):
            end = np.array(spec.FIRST_FRAME[:2]) + 3.5 * direction
            self.assertGreater(abs(end[0] - spec.PIER_X), 1.2, name + " alone leaves the pier: the check must not use it")
        end = np.array(spec.FIRST_FRAME[:2]) + 3.5 * both
        self.assertLess(abs(end[0] - spec.PIER_X), 0.9)
        self.assertGreater(both[1], 0.9)                             # toward the quay
        self.assertLess(end[1], terrain.quay_face(spec.PIER_X))      # and still on the pier

    def test_the_table_of_finds(self):
        """Every row has a scene that exists, a moment, a question that the notebook has for a line that is read, and a place that is not the same as another's."""
        from island import finds
        from island.parts import scenes
        fs = finds.all_finds()
        self.assertEqual(len({f.id for f in fs}), len(fs))
        for f in fs:
            self.assertTrue(set(f.moments) <= set("AB") and f.moments, f.id)
            self.assertTrue(not f.prop or f.prop in scenes.BUILDERS, f.id)
            self.assertTrue(not f.read or f.question in ("Q1", "Q2", "Q3", "Q4") or f.kind == "person", f.id)       # a person's line is said, not written in the notebook
            self.assertTrue(not f.read or len(f.read) < 140, f.id)
        self.assertGreaterEqual(sum(1 for f in fs if f.read), 7)
        self.assertGreaterEqual(len(fs), 70)

    def test_the_second_street_is_built(self):
        """The floors that the plan names are in the world: the ruin of the corner house and of the east shed in B, the crate ladder in A, the gangway to the mole in A, the orchard."""
        sh = world.shared(self.t, self.blds)
        a = world.objects(self.t, self.blds, "A", sh, art=town.art_triangles("A"))[0]      # (with the art's walls: what leans on one is not made without it)
        b = world.objects(self.t, self.blds, "B", sh, art=town.art_triangles("B"))[0]

        def tops(v, x0, x1, y0, y1):
            inside = (v[:, :, 0] > x0).all(1) & (v[:, :, 0] < x1).all(1) & (v[:, :, 1] > y0).all(1) & (v[:, :, 1] < y1).all(1)
            return v[inside][:, :, 2].max() if inside.any() else -1.0
        self.assertGreater(tops(a, 23.0, 25.5, -22.0, -20.2), 2.4)               # the first crates, A
        self.assertLess(tops(b, 23.0, 25.5, -22.0, -20.2), 2.4)                   # none in B
        self.assertGreater(tops(b, -7.0, -3.0, -24.0, -17.0), 1.5)                # the rubble of the corner house, B
        self.assertGreater(tops(a, 45.25, 47.05, -33.2, -31.4), 1.1)             # the middle of the gangway, A
        self.assertLess(tops(b, 45.25, 47.05, -33.2, -31.4), 1.0)                # in B two stubs at the water
        self.assertGreater(tops(a, 35.6, 44.0, -4.4, -0.4), 9.3)                  # the middle terrace of the orchard

    def test_the_town_file_is_read_back(self):
        made = town.make_town()
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "town.dlt")
            made.write(path)
            summary = dlt.read(path)
        self.assertEqual(len(summary["things"]), 40)      # the boatman of the first minute, the eight of the first question, the marks and lines of the table of finds, the second question, the olive pot and the third question
        self.assertEqual(summary["start"], 0)                # the game opens in A
        self.assertGreater(summary["polygons"], 100000)
        names = [s[0] for s in summary["streets"]]
        self.assertIn("the pier", names)
        pier = next(s for s in summary["streets"] if s[0] == "the pier")
        self.assertEqual((pier[1] >> 2) & 3, 3)           # open in both moments

    def test_the_crown_of_the_olive_is_the_ledger_s(self):
        """spec.OLIVE['crown'] (where the plan and the finds put the crown of P2) is the last place to stand of the olive in src/scene/Ledger.h."""
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
        src = open(os.path.join(root, "src", "scene", "Ledger.h"), encoding="utf-8").read()
        m = re.search(r'\{TreeKind::Olive, Stuff::OliveSeed, [0-9.]+f, [0-9.]+f, \{([^}]*)\}\}', src)
        self.assertIsNotNone(m)
        stands = [float(x.strip().rstrip('f')) for x in m.group(1).split(',')]
        self.assertAlmostEqual(stands[-1], spec.OLIVE['crown'])

    def test_the_lost_end_of_the_pier_is_the_ledger_s(self):
        """T3: the parts of the pier's lost end that B draws (spec.PIER_LOST_KEEPS) are exactly those whose stuff the first matching row of src/scene/Ledger.h
        MakeTable leaves standing at the lost end's sites: the generator draws them, the ledger decides them."""
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
        text = open(os.path.join(root, "src", "scene", "Ledger.h"), encoding="utf-8").read()
        body = text[text.index("t.rules = {"):text.index("t.trees = {")]
        flag = {"0": 0, "kSoil": dlt.SOIL, "kSun": dlt.SUN, "kRoof": dlt.ROOF, "kWall": dlt.WALL, "kSea": dlt.SEA}
        for name, expr in re.findall(r'constexpr Sites (k\w+) = ([\w |]+);', text[text.index("inline Table MakeTable()"):]):
            flag[name] = sum(flag[f.strip()] for f in expr.split("|"))     # MakeTable's own names (kBad)
        names = dict(re.findall(r'case Stuff::(\w+):\s*return "([^"]+)";', text))   # the enum name of a stuff -> its name (Ledger.h Name)

        def sites(expr):
            return sum(flag[f.strip()] for f in expr.split("|"))
        rules = [(names[m[0]], sites(m[1]), sites(m[2]), m[3]) for m in re.findall(r'\{Stuff::(\w+), ([\w |]+), ([\w |]+), Becomes::(\w+)\}', body)]
        self.assertGreater(len(rules), 10)
        at = dlt.SUN | dlt.SEA                  # the lost end's place: in the open, under the storm's sea

        def stands(stuff):
            for s, need, forbid, becomes in rules:
                if s == stuff and at & need == need and at & forbid == 0:
                    return becomes == "Stands"
            return True                         # no row: as it was
        for part, stuff in spec.PIER_STUFF.items():
            self.assertEqual(part in spec.PIER_LOST_KEEPS, stands(stuff), part)

    def test_the_sea_of_the_p3_slots_is_the_tide_line(self):
        """P3: a slot of the hut has the fact 'sea' exactly when it lies under the line the storm's sea left inside (spec.HUT_BOX['tide'] over the floor), and the shelf
        is no higher over the floor than a big thing can be put (src/scene/Carry.h kBigReachUp)."""
        from island.parts import prepare
        slots, _bigs = prepare.slots_and_bigs()
        floor = prepare.hut_frame()[1]
        line = floor + spec.HUT_BOX['tide']
        p3 = [s for s in slots if s[0].startswith('P3')]
        self.assertEqual(len(p3), 2)
        for name, at, _yaw, sites, _spans in p3:
            self.assertIn('roof', sites, name)
            self.assertEqual('sea' in sites, at[2] < line, name)
        self.assertEqual(sorted('sea' in s[3] for s in p3), [False, True])   # one under the line, one over it: the only difference is the sea
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
        src = open(os.path.join(root, "src", "scene", "Carry.h"), encoding="utf-8").read()
        reach = float(re.search(r'kBigReachUp = ([0-9.]+)f', src).group(1))
        self.assertLessEqual(spec.HUT_BOX['shelf_h'], reach)

    def test_the_stuff_of_big_things_is_the_ledger_s(self):
        # dlt.STUFF writes the stuff of a big thing by name; the game knows it by src/scene/Ledger.h Name(Stuff), in the
        # order of the enum: the two lists are one list
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
        text = open(os.path.join(root, "src", "scene", "Ledger.h"), encoding="utf-8").read()
        body = text[text.index("inline const char* Name(Stuff s)"):]
        body = body[:body.index("case Stuff::Count")]
        self.assertEqual(tuple(re.findall(r'return "([^"]+)";', body)), dlt.STUFF)

    def test_slots_and_big_things_are_read_back(self):
        made = town.make_town()
        made.slots = made.slots + [("test slot a", (0.0, 1.0, 0.0), 0.0, dlt.SUN, False), ("test slot b", (3.0, 1.0, 0.0), 0.5, dlt.ROOF, True)]
        home = len(made.slots) - 2
        made.bigs = made.bigs + [("test plank", "tarred timber", 0, (2.0, 0.05, 0.15), home, [])]
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "town.dlt")
            made.write(path)
            summary = dlt.read(path)
            self.assertIn("test slot b", summary["slots"])
            self.assertIn("test plank", summary["bigs"])
            made.bigs[-1] = ("test plank", "teak", 0, (2.0, 0.05, 0.15), home, [])       # a stuff the ledger does not know
            made.write(path)
            with self.assertRaises(dlt.DltError):
                dlt.read(path)
            made.bigs[-1] = ("test plank", "tarred timber", 0, (2.0, 0.05, 0.15), 999, [])  # a slot that is not there
            made.write(path)
            with self.assertRaises(dlt.DltError):
                dlt.read(path)


if __name__ == "__main__":
    unittest.main()
