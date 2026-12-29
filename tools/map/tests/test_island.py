"""Tests of the island generator, from the project root:  python -m unittest discover -s tools/map/tests

They hold what the generator must keep: the same plan gives the same island, no house stands on a way, and the town file is read back
by the rules of the game's parser. They do not play the game: that is tests/test_town.cpp, test_things.cpp and test_route.cpp.
"""
import math
import os
import sys
import unittest

import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely import affinity, contains_xy
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import dlt  # noqa: E402
import kept  # noqa: E402
import town  # noqa: E402
from island import checks, finds, ground, land, lots, net, sight, spec, terrain, ways, world  # noqa: E402
from island.mesh import Mesh  # noqa: E402
from island.parts import beacon, beds, church, cutwalls, edges, flights, houses, lighthouse, planting, rockskin, scenes, stage, terraces, tubs  # noqa: E402
from town import plants  # noqa: E402


def tub_outline(tub):
    """The ground a holder takes, as a polygon."""
    _kind, _size, holder, x, y, _z, turn = tub
    h = land.PLANTS["holders"][holder]
    if holder == "pot":
        return Point(x, y).buffer(h["r"])
    long, wide = (h["long"], h["wide"]) if holder == "planter" else (h["side"], h["side"])
    return affinity.rotate(box(x - long / 2, y - wide / 2, x + long / 2, y + wide / 2), turn, origin=(x, y), use_radians=True)


def behind(p, triangle, out, reach=0.15):
    """Whether the point `p`, moved along -out by at most `reach` (or a little forward), meets the triangle."""
    d = np.array([*out, 0.0])
    a, b, c = triangle
    m = np.stack([b - a, c - a, d], axis=1)
    if abs(np.linalg.det(m)) < 1e-9:
        return False
    u, v, t = np.linalg.solve(m, p - a)
    return u >= -1e-6 and v >= -1e-6 and u + v <= 1 + 1e-6 and -reach <= t <= reach


class IslandTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t, cls.blds = kept.world()

    def test_paper_gate(self):
        results, _ = checks.run(self.t, self.blds, art=town.art_triangles())
        _, bad = checks.report(results)
        self.assertEqual(bad, 0, [r for r in results if not r[1] and not checks.known_open(checks.KNOWN_OPEN, r[0], r[2])])

    def test_the_same_plan_gives_the_same_island(self):
        t2, b2 = world.build_world()                         # built now; the first is the kept one (kept.py)
        self.assertTrue(np.array_equal(self.t["Hc"], t2["Hc"]))
        self.assertTrue(all(np.array_equal(a["p"], b["p"]) and np.array_equal(a["z"], b["z"]) for a, b in zip(self.t["ways"], t2["ways"])))
        a = world.objects(self.t, self.blds, world.shared(self.t, self.blds))
        b = world.objects(t2, b2, world.shared(t2, b2))
        self.assertTrue(np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1]))

    def test_no_house_stands_on_a_way(self):
        named = ("office", "hut", "hall", "church", "tower", "cottage")
        bad = [b["row"] for b in self.blds if b["kind"] not in named and b["row"] not in ("quay", "gate") and lots.on_a_way(b, self.t["ways"])]
        self.assertEqual(bad, [])

    def test_a_house_draws_the_same_without_another(self):
        """Every random draw is seeded by what it makes (DESIGN 7.10): each house drawn alone is the same as in the row with one fill house fewer."""
        fill = [b for b in self.blds if b.get("row") == "fill"]
        rest = [b for b in self.blds if b is not fill[0]]

        def drawn(bs):
            m = world.M.Mesh()
            world.draw_houses(m, self.t, bs)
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
            return sorted(p for p in world.planting.grow(t, self.blds) if np.hypot(p.x - px, p.y - py) > 20.0)
        a, b = far(self.t), far(t2)
        self.assertGreater(len(a), 0)
        self.assertEqual(a, b)

    def test_the_island_is_green(self):
        """The counts of DESIGN 6.13: about 50 trees and 60 shrubs in the soil, each kind among them; every tub of the squares has its plants."""
        kinds = [p.kind for p in self.t["plants"] if not p.key.startswith("tub")]
        self.assertEqual(len(self.t["plants"]) - len(kinds), sum(len(land.PLANTS["holders"][tub[4]]["at"]) for tub in land.PLANTS["tubs"]))
        self.assertEqual(set(kinds), set(land.PLANTS["kinds"]))
        self.assertTrue(45 <= len(kinds) - kinds.count("shrub") <= 65, kinds.count("shrub"))
        self.assertTrue(50 <= kinds.count("shrub") <= 75, kinds.count("shrub"))

    def test_the_tubs_stand_out_of_the_way(self):
        """Every pot, planter and pit of the squares (land.PLANTS tubs) stands on level paving, clear of the walls and of the middle of the ways at its height."""
        for tub in tubs.tubs(self.t):
            area, z = tub_outline(tub), tub[5]
            for x, y in list(area.exterior.coords) + [area.centroid.coords[0]]:
                self.assertTrue(self.t["paved"][terrain.cell(x, y)], tub)
                self.assertAlmostEqual(float(terrain.height_at(self.t["Hc"], x, y)), z, delta=0.1, msg=str(tub))
            self.assertFalse(any(b["poly"].intersects(area) for b in self.blds), tub)
            for way in self.t["ways"]:
                near = [p for p in way["p"] if area.distance(Point(p[0], p[1])) < land.PLANTS["aisle"]]
                self.assertFalse([p for p in near if abs(float(terrain.height_at(self.t["Hc"], p[0], p[1])) - z) < 0.3], (tub, way.get("id")))

    def test_no_crown_hides_what_an_overlook_promises(self):
        """What the first frame and the overlooks see of an island without plants they see with them (sight.promised, DESIGN 7.10)."""
        bare = {k: v for k, v in self.t.items() if k != "plants"}
        self.assertEqual(sight.promised(bare, self.blds), sight.promised(self.t, self.blds))

    def test_no_crown_of_a_tree_grows_into_a_way(self):
        """A crown hangs over a way as high as a head needs, or stays off it and off the wall of a stair: an olive grew through the wall beside the steps of the sheds."""
        room = planting.Room(self.t, self.blds)
        for p in self.t["plants"]:
            if p.kind != "shrub" and not p.key.startswith("tub"):
                r, base, _top = p.crown()
                self.assertFalse(room.in_a_way(Point(p.x, p.y), r, base), p.key)

    def test_the_prototypes_fill_their_crowns(self):
        """Each prototype of art/plants/look.py keeps to the crown of land.PLANTS that the planting and the sight lines count with, but for the leaves that stand off it."""
        for name, (v, _tri, _solid) in plants.prototypes().items():
            if name.split("_")[0] in land.FLOWERS["kinds"]:
                continue
            crown, card = land.PLANTS["kinds"][name.split("_")[0]]["crown"], 0.6
            leaf = v[v[:, 9] > 0.5]
            self.assertLess(np.hypot(leaf[:, 0], leaf[:, 1]).max(), crown["r"] + card, name)
            self.assertLess(leaf[:, 2].max(), crown["top"] + card, name)
            self.assertGreater(leaf[:, 2].max(), crown["top"] - card, name)

    def test_the_flowers_keep_to_their_wall(self):
        """Each prototype of land.FLOWERS keeps to the box it is given there, but for the leaves that stand off it, and what grows on a wall does not go into it."""
        for name, (v, _tri, _solid) in plants.prototypes().items():
            f = land.FLOWERS["kinds"].get(name.split("_")[0])
            if f is None:
                continue
            leaf, card = v[v[:, 9] > 0.5], 0.25
            self.assertLess(np.abs(leaf[:, 0]).max(), f["wide"] / 2 + card, name)
            self.assertLess(-leaf[:, 1].min(), f["deep"] + card, name)
            self.assertGreater(leaf[:, 2].min(), f["base"] - card, name)
            self.assertLess(leaf[:, 2].max(), f["top"] + card, name)
            self.assertEqual(bool(f["petals"]), bool((leaf[:, 9] >= 2.0).any()), name)

    def test_the_climbers_stand_against_a_wall(self):
        """Behind the foot of every climber placed by hand (land.FLOWERS placed) lies a drawn wall within 0.15 m that faces the same way, on both sides of its stem and up to half its height."""
        tri = town.art_triangles()
        houses = [b["poly"] for b in self.blds]
        for kind, x, y, z, faces, size, _petals in land.FLOWERS["placed"]:
            out = np.array([math.cos(math.radians(faces)), math.sin(math.radians(faces))])
            f = land.FLOWERS["kinds"][kind]
            near = tri[((tri[..., :2].min(axis=1) < np.array([x, y]) + 1.0) & (tri[..., :2].max(axis=1) > np.array([x, y]) - 1.0)).all(axis=1)]
            n = np.cross(near[:, 1] - near[:, 0], near[:, 2] - near[:, 0])
            n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
            wall = near[n[:, :2] @ out > 0.99]
            for along, up in ((-0.3, 0.5), (0.3, 0.5), (0.0, 0.5 * f["top"])):
                p = np.array([x - out[1] * along * size, y + out[0] * along * size, z + up * size])
                self.assertTrue(any(behind(p, t, out) for t in wall), (kind, x, y, along, up))
            self.assertFalse(any(poly.buffer(-0.3).contains(Point(x + 0.3 * out[0], y + 0.3 * out[1])) for poly in houses), (kind, x, y))

    def test_no_climber_covers_what_is_read(self):
        """No leaf of a plant on a wall or in a pot (land.FLOWERS), by hand or of the art, comes within 0.15 m of a thing that is read: an ivy once lay over half of a
        mark on a wall, whose prompt showed all the same."""
        shapes = plants.prototypes()
        grown = []
        for p in planting.flowers(town.art_marks()) + planting.borders(self.t, self.blds) + planting.falls(self.t):
            v, tri, _solid = shapes["%s_%d" % (p.kind, p.shape + 1)]
            c, s = math.cos(p.yaw), math.sin(p.yaw)
            grown.append((v[tri, :3] * p.size) @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) + (p.x, p.y, p.z))
        tri = np.concatenate(grown)
        for name, verb, _handle, boxes, *_rest in town.things_of(self.t, self.blds, town.Materials(dlt.TownFile())):
            for _state, _states, _mat, c, half, _yaw, _parts in boxes if verb == "read" else ():
                r = math.hypot(half[0], half[2])
                at, reach = np.array([c[0], c[2], c[1]]), np.array([r, r, half[1]]) + 0.15
                over = ((tri.min(axis=1) < at + reach) & (tri.max(axis=1) > at - reach)).all(axis=1)
                self.assertFalse(over.any(), name)

    def test_the_borders_run_along_the_foot_of_things(self):
        """Each border of low plants (land.FLOWERS borders) has a row of them, on the ground under their feet, none in a way, a house or at a find; and the rows are the same each time."""
        b, grown = land.FLOWERS["borders"], planting.borders(self.t, self.blds)
        self.assertEqual(grown, planting.borders(self.t, self.blds))
        ways = planting.ways_of(self.t)
        for row in b["lines"]:
            self.assertGreaterEqual(sum(p.key.startswith("border %s " % row["name"]) for p in grown), 2, row["name"])
        for p in grown:
            at = Point(p.x, p.y)
            self.assertFalse(ways.contains(at) or any(h["poly"].contains(at) for h in self.blds), p)
            self.assertGreaterEqual(min(math.hypot(p.x - f.xy[0], p.y - f.xy[1]) for f in self.t["finds"]), b["find"] - 0.01, p)
            self.assertLessEqual(p.z, terrain.surface(self.t["Hc"], p.x, p.y) + 0.001, p)

    def test_what_falls_over_a_wall_hangs_free(self):
        """What hangs over the walls of the terraces (land.FLOWERS falls) has its foot on the edge of a wall, ends over the lower tread, stays out of the ways, and is seen from one."""
        f, grown = land.FLOWERS["falls"], planting.falls(self.t)
        ways = planting.ways_of(self.t)
        self.assertTrue(20 <= len(grown) <= 90, len(grown))
        tops = [(q, top) for _name, q, _n, top, _high in planting.edges_of_walls(self.t)]
        for p in grown:
            self.assertTrue(any((np.hypot(*(q - (p.x, p.y)).T) + np.abs(top - p.z) < 0.01).any() for q, top in tops), p)
            out = (math.sin(p.yaw), -math.cos(p.yaw))                  # the way it faces: its own -y turned by its yaw
            lower = terrain.surface(self.t["Hc"], p.x + 0.45 * out[0], p.y + 0.45 * out[1])
            self.assertGreater(p.z + land.FLOWERS["kinds"][p.kind]["base"] * p.size, lower - 0.1, p)
            self.assertTrue(f["clear"] < ways.distance(Point(p.x + 0.3 * out[0], p.y + 0.3 * out[1])) < f["way"], p)

    def test_no_boulder_stands_in_the_lighthouse(self):
        """DESIGN 7.13: a boulder stood on the first steps of the lighthouse's stair."""
        for px, py, _z, r, _seed in self.t["boulders"]:
            self.assertGreaterEqual(beacon.taken().distance(Point(px, py)), r)

    def test_trees_and_stones_stand_on_the_ground_under_all_of_their_foot(self):
        """No plant, boulder or stone of a path hangs over its low side or stands on ground steeper than land.STEEP; every plant by hand found its place."""
        H = self.t["Hc"]
        ground = lambda x, y: terrain.surface(H, x, y)
        paths = [(*item[1], item[2]) for item in edges.plan_stairs_walls(self.t, self.blds) if item[0] == "stone"]
        soil = [p for p in self.t["plants"] if not p.key.startswith("tub")]
        feet = [(p.x, p.y, p.z, planting.under(H, p.kind, p.x, p.y, p.size)) for p in soil]
        feet += [(x, y, z, terrain.footing(ground, x, y, r)) for x, y, z, r, _seed in self.t["boulders"] + self.t["scree"]]
        kerb = [(x, y, z, terrain.footing(ground, x, y, r)) for x, y, z, r in paths]           # a kerb stone may lie lower, on the level of its way
        for x, y, z, (low, steep) in feet + kerb:
            self.assertLessEqual(z, low + 0.001, (x, y))
            self.assertLessEqual(steep, land.STEEP, (x, y))
        for x, y, z, (low, _steep) in feet:
            self.assertAlmostEqual(z, low, places=3, msg=(x, y))
        for p in soil:                                                     # what stands in the orchard grows from the top of a terrace, over the ground cut down under it
            if any(o["x0"] < p.x < o["x1"] and o["y0"] < p.y < o["y1"] for o in spec.ORCHARD):
                self.assertIn(p.z, [o["top"] for o in spec.ORCHARD], p.key)
        self.assertEqual(sum(p.key.startswith("placed") for p in soil), len(land.PLANTS["placed"]))

    def test_the_ground_of_a_flight_lies_on_its_line(self):
        """The body walks the ground and the treads are laid on the line of the way (DESIGN 7.13): a ground 3 cm off it lifts the feet from the stones of a whole stair. At the ends and
        where it turns the ground is eased over some centimetres, so the middle of all its points is held, and each point to 7 cm."""
        for w in self.t["ways"]:
            if w["kind"] != "stair" or w.get("aloft"):
                continue
            off = [float(terrain.surface(self.t["Hc"], *p)) - z for p, z in zip(w["p"][1:-1], w["z"][1:-1])]
            self.assertLess(abs(np.median(off)), 0.002, w["id"])
            self.assertLess(np.abs(off).max(), 0.07, w["id"])

    def test_the_walls_beside_a_flight_meet_at_every_turn(self):
        """Two cheeks that go on from each other share the two corners between them and the height of their tops (edges.mitred), and none is turned inside out."""
        cheeks = [item for item in edges.plan_stairs_walls(self.t, self.blds) if item[0] == "cheek"]
        joints = 0
        for one, two in zip(cheeks, cheeks[1:]):
            (a, na), (b, nb) = one[6]
            self.assertGreater((b - a) @ (math.cos(one[3]), math.sin(one[3])), 0.0, one[1])
            (c, nc), (d, _nd) = two[6]
            if np.linalg.norm(c - b) < 0.6 and (b - a) @ (d - c) > 0.0 and abs(two[5][0] - one[5][1]) < 0.3:
                joints += 1
                self.assertTrue(np.allclose([b - 0.15 * nb, b + 0.15 * nb], [c - 0.15 * nc, c + 0.15 * nc]), one[1])
                self.assertAlmostEqual(one[5][1], two[5][0])
        self.assertGreater(joints, 150)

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
        world.objects(t2, self.blds, sh)
        self.assertNotIn(f.id, sh.homeless)
        z = next(m[4] for m in sh.marks if m[0] == "prop" and m[1] == f.id)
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

    def test_the_treads_of_the_cliff_stair_lie_square(self):
        """Where feet can stand, 0.4 m off the ends of a tread, the ramp that carries them lies level with the tread (blocks.flight_treads): the turns had been averaged over whole flights."""
        ground = lambda x, y: terrain.surface(self.t["Hc"], x, y)
        plan = edges.plan_stairs_walls(self.t, self.blds)
        item = flights.flights_of(self.t, plan)["cliffstair_w"]
        for q in flights.laid(plan, item, ground):
            off = [float(ground(*q.at(f, q.deep / 2))) - q.top for f in (0.4 / q.wide, 0.5, 1.0 - 0.4 / q.wide)]
            self.assertLess(np.abs(off).max(), 0.2, q.a0)

    def test_a_parapet_stands_only_over_a_drop(self):
        """Beside a lane that is walked, with ground `fall` m or more under it on the far side; the pieces of a run meet in one line and at one height (land.PARAPET)."""
        c = land.PARAPET
        walls = [item for item in edges.plan_stairs_walls(self.t, self.blds) if item[0] == "wall" and len(item) > 5]
        self.assertGreater(len(walls), 3)
        lanes = [w for w in self.t["ways"] if not w.get("closed")]
        ends = []
        for _kind, at, size, turn, _tone, tops in walls:
            way = min(lanes, key=lambda w: np.hypot(*(w["p"] - np.array(at[:2])).T).min())
            near = way["p"][np.hypot(*(way["p"] - np.array(at[:2])).T).argmin()]
            out = np.array([-np.sin(turn), np.cos(turn)])
            out *= np.sign(out @ (np.array(at[:2]) - near))
            level = sum(tops) / 2 - c["high"]
            self.assertGreaterEqual(level - terrain.height_at(self.t["Hc"], *(np.array(at[:2]) + out * c["past"])), c["fall"] - 0.05, at)
            go = np.array([np.cos(turn), np.sin(turn)]) * size[0] / 2
            ends += [(*(np.array(at[:2]) + go * k), top) for k, top in zip((-1, 1), tops)]
        for x, y, top in ends:
            for x1, y1, top1 in ends:
                if np.hypot(x - x1, y - y1) < 0.2:
                    self.assertLess(abs(top - top1), 0.05, (round(x, 1), round(y, 1)))

    def test_the_foot_of_shira_is_held(self):
        """The house over the north cliff shows no more of its foot than a plinth is `deep` (land.PLINTH): the shelf under it is held by a wall."""
        house = next(b for b in self.blds if b.get("tag") == "shira")
        edge = house["poly"].buffer(0.1).exterior
        low = min(terrain.height_at(self.t["Hc"], *edge.interpolate(d).coords[0]) for d in np.arange(0.0, edge.length, 0.25))
        self.assertGreater(low, house["pad"] - land.PLINTH["deep"])

    def test_the_walls_beside_a_flight_stand_in_the_ground(self):
        for item in edges.plan_stairs_walls(self.t, self.blds):
            if item[0] == "cheek":
                (x, y, z), (_long, _thick, high) = item[1], item[2]
                self.assertLess(z - high / 2, terrain.height_at(self.t["Hc"], x, y), (round(x, 2), round(y, 2)))

    def test_no_earth_comes_through_the_flags_of_a_road(self):
        """Every triangle of every flag, of a road and of a court, lies over the ground at its corners, the middles of its sides and its middle, and close to it."""
        flags = [np.array(item[4]) for item in edges.plan_stairs_walls(self.t, self.blds) if item[0] == "flag"]
        self.assertGreater(len(flags), 100)
        for tris in flags:
            x, y, z = np.concatenate([tris, (tris + np.roll(tris, 1, axis=1)) / 2, tris.mean(axis=1, keepdims=True)], axis=1).reshape(-1, 3).T
            over = z - terrain.surface(self.t["Hc"], x, y)
            self.assertGreater(over.min(), land.ROAD_FLAGS["over"][0] - 0.002, tris[0, 0])
            self.assertLess(over.max(), 0.15, tris[0, 0])

    def test_a_lane_meets_the_flight_it_crosses(self):
        ways_ = {w["id"]: w for w in self.t["ways"]}
        for c in land.CROSSING:
            flight, lane = ways_[c["flight"]], ways_[c["lane"]]
            inner = [k for k in range(2, len(flight["p"]) - 2) if np.min(np.linalg.norm(lane["p"] - flight["p"][k], axis=1)) < lane["w"] / 2]
            self.assertTrue(inner)
            for k in inner:                                                  # 0.2 m past the flight's edge on both sides: no step over the treads
                d = flight["p"][k + 1] - flight["p"][k - 1]
                across = np.array([-d[1], d[0]]) / np.linalg.norm(d) * (flight["w"] / 2 + 0.2)
                for side in (-1, 1):
                    x, y = flight["p"][k] + side * across
                    self.assertLess(terrain.height_at(self.t["Hc"], x, y) - flight["z"][k], 0.2, (c["flight"], round(float(x), 2), round(float(y), 2)))

    def test_a_holding_wall_goes_from_the_ground_to_over_the_road(self):
        for w in land.HOLDING_WALLS:
            a, b = np.array(w["a"]), np.array(w["b"])
            out = np.array([-(b - a)[1], (b - a)[0]]) / np.linalg.norm(b - a) * (land.HOLDING_WALL["thick"] / 2 + 0.25)
            drops = 0
            for f in np.linspace(0.1, 0.9, 9):
                low, high = sorted(float(terrain.height_at(self.t["Hc"], *(a + (b - a) * f + s * out))) for s in (-1, 1))
                self.assertLess(w["foot"], low)
                if high - low > 0.4 * (w["top"] - w["foot"]):                                        # (elsewhere the wall runs into the bank)
                    drops += 1
                    self.assertGreater(w["top"], high + (0.4 if high - low > 3.0 else -0.05))      # (over a deep drop it is a parapet too)
            self.assertTrue(drops)

    def test_rocks_that_meet_shade_each_other(self):
        """One rock alone in the air sees the whole sky with every corner; a second one half a metre beside it takes some from both, and never more than land.CONTACT leaves."""
        def rocks(*places):
            n = len(places)
            axes = {k: np.tile(np.eye(3)[i], (n, 1)) for i, k in enumerate("tun")}
            return dict(at=np.array(places, float), size=np.full((n, 3), 2.0), shape=np.zeros(n, int), var=np.full(n, 0.5), **axes)
        alone = beds.as_drawn(rocks((0, 0, 200)), self.t["Hc"])[3]
        self.assertAlmostEqual(float(alone.min()), 1.0)
        pair = beds.as_drawn(rocks((0, 0, 200), (1.6, 0, 200)), self.t["Hc"])[3]
        self.assertLess(pair.min(), 0.75)
        self.assertGreaterEqual(pair.min(), land.CONTACT["least"] - 1e-9)
        self.assertAlmostEqual(float(pair.max()), 1.0)

    def test_the_rock_keeps_clear(self):
        """No rock over the ground stands in a way, a house, the round of the lighthouse, at a find or on a plant put by hand (parts/clearance.py): a bench for a story stood
        behind a wall of rock, and 29 plants inside it."""
        rock, H = self.t["rock"], self.t["Hc"]
        mid = rock.tris.mean(axis=1)
        over = mid[:, 2] - beds.at_grid(H, mid[:, 0], mid[:, 1]) > 0.3
        clear = clearance.Clearance(self.t, self.blds)(mid[over, :2], mid[over, 2] - 0.2)            # (0.2: the top of the rock under a house lies at the edge of a storey)
        self.assertGreater(over.sum(), 10000)
        self.assertGreater(clear.min(), -0.15)                                       # (half a cell of the lattice)
        keys = {p.key for p in self.t["plants"]}
        self.assertEqual([k for k in range(len(land.PLANTS["placed"])) if "placed %d" % k not in keys], [])
        buried = [p.key for p in self.t["plants"] if rock.height(p.x, p.y) > p.z + 1.0 and p.kind != "shrub"]
        self.assertEqual(buried, [])

    def test_no_rock_hangs(self):
        """Every piece of rock goes down into the ground: the lowest point of what holds together in the mesh lies in it, and no stone stands in the air."""
        rock = self.t["rock"]
        points, at = np.unique(np.round(rock.positions, 3), axis=0, return_inverse=True)
        f = at.reshape(-1)[rock.indices]
        sides = np.concatenate([f[:, :2], f[:, 1:]])
        _n, piece = connected_components(coo_matrix((np.ones(len(sides)), (sides[:, 0], sides[:, 1])), shape=(len(points), len(points))), directed=False)
        over = points[:, 2] - beds.at_grid(self.t["Hc"], points[:, 0], points[:, 1])
        low = np.full(piece.max() + 1, 99.0)
        np.minimum.at(low, piece[f.ravel()], over[f.ravel()])
        drawn = np.unique(piece[f.ravel()])
        self.assertEqual([points[piece == k].mean(axis=0).round(1).tolist() for k in drawn if low[k] > 0.05], [])

    def test_the_walls_of_the_cuts_are_straight_and_stand_off_the_ways(self):
        """A wall that holds a bank (parts/cutwalls.py) is high enough to be one, bends only at corners, and its foot leaves the ways free; no rock comes through its face."""
        c, face = land.CUT_WALL, land.TERRACE_WALL
        walls = self.t["cut_walls"]
        self.assertGreater(sum(LineString(pc["p"]).length for pc in walls), 100.0)
        paved = unary_union([LineString(w["p"]).buffer(w["w"] / 2 - 0.1) for w in self.t["ways"] if not (w.get("closed") or w.get("aloft"))])
        for k, pc in enumerate(walls):
            high = pc["top"] - pc["low"]
            self.assertGreater(high.min(), 0.4, pc["p"][0])
            if k < len(walls) - len(c["placed"]):                                       # (those set by hand come last)
                self.assertLessEqual(high.max(), c["most"] + 0.5, pc["p"][0])
            foot = LineString(pc["p"] - terraces.normals(pc["p"]) * (face["front"] + c["batter"] * c["most"]))
            if not pc.get("flush"):                                                     # (a wall under the edge of a way stands in nobody's way)
                self.assertLess(foot.intersection(paved).length, 0.1 * foot.length, pc["p"][0])
        mid = self.t["rock"].tris.mean(axis=1)
        mid = mid[mid[:, 2] - beds.at_grid(self.t["Hc"], mid[:, 0], mid[:, 1]) > 0.3]
        points = shapely.points(mid[:, :2])
        for pc in walls:
            line = LineString(pc["p"])
            along = shapely.line_locate_point(line, points)
            before = (along > 0.5) & (along < line.length - 0.5) & (mid[:, 2] < pc["top"].max())        # (at its ends the rock closes up to it)
            self.assertGreater(shapely.distance(line, points[before]).min(initial=9.0), 0.3, pc["p"][0])

    def test_no_earth_shows_at_the_tip_of_a_hairpin(self):
        """Where the two walls inside a hairpin of a stair meet in one post, the treads come up to the walls and the post all round: with flights that climb there, earth stood as a wedge over the treads."""
        plan = edges.plan_stairs_walls(self.t, self.blds)
        seen = 0
        for wid, item in flights.flights_of(self.t, plan).items():
            w = {**land.STAIR_WALL["all"], **land.STAIR_WALL.get(land.FLIGHTS[wid], {})}
            if land.FLIGHTS[wid] == "timber":
                continue
            treads = flights.laid(plan, item, lambda x, y: terrain.surface(self.t["Hc"], x, y))
            steps = unary_union([flights.footprint(tr.a0, tr.b0, tr.a1, tr.b1).buffer(0.01) for tr in treads])
            runs = flights.runs_of(plan, wid)
            walls = unary_union([LineString(run.c).buffer(w["thick"] / 2, cap_style="flat") for _side, run in runs])
            for c, *_ in flights.jointed(runs, w)[1]:
                post = Point(*c).buffer(w["pier"] / 2, cap_style="square")
                inner = Point(*c).buffer(0.6).intersection(LineString(item[2]).buffer(item[4] / 2))      # on the inside of the turn alone the way comes this near
                if inner.area < 0.3:
                    continue
                seen += 1
                self.assertLess(inner.difference(unary_union([steps, walls, post])).area, 0.1, (wid, c.round(2)))
        self.assertGreaterEqual(seen, 2)

    def test_sora_walks_on_the_ground(self):
        """The points of data/sora.tsv and the lines between them keep within 1 m of the ground (a step of a stair is no more): she walks along them as they are, so a ground that was changed under
        them left her in the air or in the hill."""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "data", "sora.tsv"), encoding="utf-8") as file:
            rows = [line.rstrip("\n").split("\t") for line in file if line[0] == "N"]
        self.assertEqual(len(rows), 4)
        for photo, points in rows:
            p = np.array([[float(v) for v in point.split()] for point in points.split(";")])
            for a, b in zip(p, p[1:]):
                for x, y, z in np.linspace(a, b, 2 + int(4 * np.linalg.norm(b - a))):
                    self.assertLess(abs(y - self.t["Hc"][terrain.cell(x, z)]), 1.0, (photo, round(x, 1), round(z, 1)))

    def test_a_free_end_of_a_wall_of_a_cut_goes_into_the_bank(self):
        """As it is built, a wall of a cut that ends in the open goes round a corner (cutwalls.winged): its last point lies in the bank, or the bank could not be reached in `turn` m; the
        line that was planned is kept."""
        turned = cutwalls.winged(self.t, self.blds, [])
        reached = 0
        for plan, built in zip(self.t["cut_walls"], turned):
            self.assertEqual(len(built["p"]), len(built["low"]))
            self.assertEqual(len(built["p"]), len(built["top"]))
            line = LineString(built["p"])
            self.assertLess(max(line.distance(Point(q)) for q in plan["p"]), 1e-6)
            for e, end in ((0, plan["p"][0]), (-1, plan["p"][-1])):
                more = float(np.hypot(*(built["p"][e] - end)))
                self.assertLessEqual(more, land.CUT_WALL["turn"] + 1e-6)
                reached += more > 0.0 and built["top"][e] - built["low"][e] < 2 * land.CUT_WALL["turn_foot"]
        self.assertGreater(reached, 8)

    def test_the_skin_of_a_block_is_closed_and_sharp(self):
        """The skin of one box is closed (every edge has two triangles) and keeps the corners of the box, which lie between the points of the lattice: dual contouring puts a point where
        the planes of a cell meet. The flat cells are joined, so it needs few triangles."""
        size = np.array([1.37, 0.91, 1.13])
        planes = np.concatenate([np.c_[np.eye(3), size], np.c_[-np.eye(3), size]])
        bl = dict(planes=[planes], box=np.array([[-size - 0.6, size + 0.6]]), bed=np.zeros(1, int), var=np.zeros(1))
        room = lambda p, z: np.full(len(p), 9.0)
        tris, _of = rockskin.skin(bl, *rockskin.field(bl, room), room)
        points, index = np.unique(np.round(tris.reshape(-1, 3), 5), axis=0, return_inverse=True)
        index = index.reshape(-1, 3)
        edges_ = np.sort(np.concatenate([index[:, [0, 1]], index[:, [1, 2]], index[:, [2, 0]]]), axis=1)
        self.assertEqual(set(np.unique(edges_, axis=0, return_counts=True)[1]), {2})
        for corner in np.array(np.meshgrid(*[(-1, 1)] * 3)).reshape(3, -1).T * size:
            self.assertLess(np.linalg.norm(points - corner, axis=1).min(), 0.03)
        out = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        self.assertTrue(((out * tris.mean(axis=1)).sum(axis=1) > 0).all())            # they look outward
        self.assertLess(len(tris), 0.6 * 2 * 8 * (size[0] * size[1] + size[1] * size[2] + size[0] * size[2]) / land.ROCKSKIN["cell"] ** 2)

    def test_ledges_carry_plants(self):
        """What grows on the ledges stands on the rock, off the ways, the same each time."""
        grown, f = planting.ledges(self.t), land.FLOWERS["ledges"]
        self.assertEqual(grown, planting.ledges(self.t))
        self.assertGreater(len(grown), 150)
        ways = planting.ways_of(self.t)
        for p in grown:
            self.assertGreaterEqual(p.z, f["above"] - f["sunk"] - 0.1)
            self.assertGreater(ways.distance(Point(p.x, p.y)), f["clear"] - 0.2)

    def test_the_lighthouse_holds_its_furniture(self):
        """The barrels and the table of the ground room stand inside its round wall, every corner of them."""
        mesh = Mesh()
        for f in self.t["finds"]:
            if f.id in ("oil barrels", "keeper supper"):
                getattr(scenes, f.prop)(mesh, *f.xy, f.z, np.random.default_rng(1), **f.args)
        corners = np.asarray(mesh.arrays()[0]).reshape(-1, 3)
        inner = (lighthouse.radius(1.0) - spec.LIGHT["wall"]) * math.cos(math.pi / lighthouse.N)     # to the middle of a side, where the wall is nearest; they are under 1 m high
        self.assertGreater(len(corners), 100)
        self.assertLess(np.hypot(*(corners[:, :2] - spec.LIGHTHOUSE).T).max(), inner)

    def test_the_scripted_walk_stays_on_the_pier(self):
        """tests/play_pier.txt holds W and D together for 0.8 s (about 3.5 m) from the start, which is on a pier 2.4 m wide with the sea on both sides. The walk is along the pier,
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
        """Every row has a moment, a scene that exists when the row is of A (the island is A's), a question that the notebook has for a line that is read, and a place that is not the same as another's."""
        from island import finds
        from island.parts import scenes
        fs = finds.all_finds()
        self.assertEqual(len({f.id for f in fs}), len(fs))
        for f in fs:
            self.assertTrue(set(f.moments) <= set("AB") and f.moments, f.id)
            self.assertTrue(not f.prop or "A" not in f.moments or f.prop in scenes.BUILDERS, f.id)
            self.assertTrue(not f.read or f.question in ("Q2", "Q4"), f.id)
            self.assertTrue(not f.read or len(f.read) < 140, f.id)
        self.assertGreaterEqual(sum(1 for f in fs if f.read), 3)
        self.assertGreaterEqual(len(fs), 70)

    def closing(self, wid, state):
        """The island with way `wid` not walked in prop state `state` (open in the other three)."""
        return dict(self.t, ways=[dict(w, states=dlt.ALL_STATES & ~state) if w["id"] == wid else w for w in self.t["ways"]])

    def test_every_way_is_reached_in_each_moment(self):
        """The reach of DESIGN 7.10 is walked again in each moment over the ways open in it: the stall stair down in the night cuts nothing off (the long way
        round exists), the middle of the quay closed in the night cuts the west quay off, and the stall stair is excepted only in the night."""
        def failed(t):
            return [(n, d) for n, ok, d in checks.reach_by_moment(t) if not ok]
        self.assertEqual(failed(self.t), [])
        self.assertIn("stallstair", net.unreached(self.t, dlt.STORM))      # the stair is down in the night of the built island, and excepted
        self.assertEqual(failed(self.closing("stallstair", dlt.STORM)), [])
        self.assertEqual(failed(self.closing("quay_mid", dlt.STORM)), [("every way is reached from the quay in the night", "quay_mid, quay_w")])
        self.assertEqual(failed(self.closing("stallstair", dlt.NOON)), [("every way is reached from the quay at noon", "stallstair")])

    def test_every_thread_has_clues_in_two_districts(self):
        """Every clue has its two tags, a thread of DESIGN 8.8 to 8.11 and a district; a thread whose clues all stand in one district fails (7.10)."""
        tags = finds.clues(finds.all_finds())
        self.assertTrue(tags)
        self.assertTrue(all(th in finds.THREADS and d for _, th, d in tags))
        result = {n: (ok, d) for n, ok, d in checks.clues_by_thread([("a", "aerial", "harbour"), ("b", "aerial", "harbour"), ("c", "family", "harbour"), ("d", "family", "summit")])}
        self.assertEqual(result["the aerial thread (8.8) has two or more clues in more than one district"], (False, "2 clues in harbour"))
        self.assertEqual(result["the family thread (8.11) has two or more clues in more than one district"], (True, "2 clues in harbour, summit"))
        self.assertEqual(result["the sea watch thread (8.9) has two or more clues in more than one district"], (False, "0 clues"))

    def test_the_second_street_is_built(self):
        """The floors that the plan names are in the world: the fair's crates, the gangway to the mole, the orchard."""
        sh = world.shared(self.t, self.blds)
        a = world.objects(self.t, self.blds, sh, art=town.art_triangles())[0]      # (with the art's walls: what leans on one is not made without it)

        def tops(v, x0, x1, y0, y1):
            inside = (v[:, :, 0] > x0).all(1) & (v[:, :, 0] < x1).all(1) & (v[:, :, 1] > y0).all(1) & (v[:, :, 1] < y1).all(1)
            return v[inside][:, :, 2].max() if inside.any() else -1.0
        self.assertGreater(tops(a, 33.4, 35.2, -27.8, -25.2), 2.0)               # the crates by the crane
        self.assertGreater(tops(a, 45.25, 47.05, -33.2, -31.4), 1.1)             # the middle of the gangway
        self.assertGreater(tops(a, 35.6, 44.0, -4.4, -0.4), 9.3)                  # the middle terrace of the orchard

    def test_the_nave_is_level(self):
        """No ground comes up through the floor of the nave: under every cell inside its walls it lies at the church's floor or under it."""
        t, blds = kept.world()
        inside = contains_xy(next(b for b in blds if b["kind"] == "church")["poly"], terrain.GX, terrain.GY)
        self.assertGreater(inside.sum(), 300)
        self.assertLessEqual(float(t["Hc"][inside].max()), spec.CHURCH_FLOOR + 1e-6)

    def test_the_town_file_is_read_back(self):
        self.assertFalse(kept.stale(), "data/town.dlt is missing or was not built from the island as it is: python tools/dlmap.py build")
        summary = dlt.read(kept.TOWN_FILE, geometry=True)
        self.assertEqual(len(summary["things"]), 29)      # the marks and lines of the table of finds, the stair's two, the log of the lamp room, the aerial of the evening and of the night, the torn flags on it, the radio room, the notice at its door, the church board, the tin box, the door of the studio and what the storm left at it, the two of the sea watch, the two at home, the three of the favours, the wind cloth
        self.assertEqual(summary["start"], 0)                # the game opens in A
        self.assertGreater(summary["polygons"], 100000)
        states = [lamp[-1] for lamp in summary["lamp_list"]]  # the nights a lamp is dark (spec.LAMP_NIGHTS): in the storm only the church's burn
        candles = [s for s in states if s == dlt.STORM]      # the candles of the church (spec.CHURCH_CANDLES) and the red lamp of the darkroom burn in the storm's state alone
        self.assertEqual(len(candles), len(church.candle_lights()) + 1 + 1)      # and the light that falls out of the radio's window (spec.OFFICE radio spill)
        self.assertEqual(sum(bool(s & dlt.STORM) for s in states), len(spec.LAMP_NIGHTS["storm_lit"]) + len(candles))
        self.assertEqual(sum(not s & dlt.FESTIVAL for s in states), len(spec.LAMP_NIGHTS["festival_dark"]) + len(candles) + 2)     # the mason's lantern and the one Suzu practises by burn in the evening alone
        self.assertEqual(sum(not s & dlt.EVENING for s in states), len(spec.LAMP_NIGHTS["strings_dark"]) + len(candles) + len(stage.lights()))
        names = [s[0] for s in summary["streets"]]
        self.assertIn("the pier", names)
        pier = next(s for s in summary["streets"] if s[0] == "the pier")
        self.assertEqual(pier[1] >> 2, dlt.ALL_STATES)    # all four prop states (the one island)


if __name__ == "__main__":
    unittest.main()
