"""Tests of the cooker of hand-made art (tools/map/town/art.py, docs/ARCHITECTURE.md, Hand-made art), from the project root:  python -m unittest discover -s tools/map/tests

They read the committed art of the harbour (the pieces of art/harbour_baked, each a .glb and its occlusion map, written by tools/art/export.py) and the town it is cooked into: the
roles are known, the meshes stand along the quay row, their normals are unit and face the side the game shows as front, the large faces take
the occlusion map, the plan's solids of what the art replaces are colliders, never drawn, and the plan's numbers the look script copies (art/harbour/plan.py)
are the plan's.
"""
import importlib.util
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from island import lots, mesh as M, spec, terrain, world            # noqa: E402
from island.geo import place, seeded         # noqa: E402
from island.parts import edges, harbour, houses, lighthouse         # noqa: E402
from town import art, ROOT, to_game          # noqa: E402


def art_plan(area="harbour"):
    """art/AREA/plan.py, loaded by its path (the art's folder is not a package)."""
    spec_ = importlib.util.spec_from_file_location("art_plan_" + area, ROOT / "art" / area / "plan.py")
    module = importlib.util.module_from_spec(spec_)
    spec_.loader.exec_module(module)
    return module


def market_piece(name):
    """The triangles (n, 3, 3) of a baked piece of the market, on the island's axes."""
    return np.concatenate([m.positions[m.indices] for piece, meshes, _ao in art.baked(ROOT / spec.ART["market"]["baked"]) if piece == name for m in meshes]).astype(np.float64)


def in_house(h, points):
    """(u, v) of points in the frame of a house by its frame (art/AREA/plan.py): along its front from the middle, and in from it."""
    d = np.asarray(points)[:, :2] - np.array(h["front"])
    c, s = np.cos(h["turn"]), np.sin(h["turn"])
    return d @ (c, s), d @ (-s, c)


def stall_flight(t, blds):
    """The treads of the stall stair as drawn (parts/edges.py): (left and right of the lower edge, left and right of the upper edge, the height of the top) of each."""
    from island.parts import blocks
    plan = edges.plan_stairs_walls(t, blds)
    _kind, _id, p, z, width, clip = next(item for item in plan if item[0] == "flight" and item[1] == "stallstair")
    return [tread[:5] for tread in blocks.flight_treads(p, z, width, lambda x, y: terrain.surface(t["Hc"], x, y), clip)]


def in_a_building(points):
    """Which points (n, 3) lie inside the market hall, the keeper's cottage or a house of the stall stair, where the art draws no rock (art/market/terrain.py clear_of)."""
    from island.solids import cottage, hall
    x, y = points[:, 0], points[:, 1]
    out = np.zeros(len(points), bool)
    for x0, x1, y0, y1 in ((hall.X0, hall.X1, hall.Y0, hall.Y1),
                           (cottage.cottage_x(-cottage.HALF), cottage.cottage_x(cottage.HALF), cottage.cottage_y(0.0), cottage.cottage_y(cottage.D))):
        out |= (x > x0) & (x < x1) & (y > y0) & (y < y1)
    for h in (art_plan("courts").FRAMES[tag] for tag in ("stall_w", "stall_e")):
        u, v = in_house(h, points)
        out |= (abs(u) < h["w"] / 2) & (v > 0.0) & (v < h["d"])
    return out


def highest(tris, corners, inset=0.0):
    """The highest point of the triangles (n, 3, 3) over a quadrilateral of the plan, drawn in by `inset`; -inf where none lies over it. Upright triangles are left out."""
    from shapely.geometry import Polygon
    area = Polygon(corners).buffer(-inset)
    x0, y0, x1, y1 = area.bounds
    lo, hi = tris[..., :2].min(axis=1), tris[..., :2].max(axis=1)
    best = -np.inf
    for tri in tris[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > y0) & (lo[:, 1] < y1)]:
        shadow = Polygon(tri[:, :2])
        common = area.intersection(shadow) if shadow.area > 1e-7 else shadow
        if shadow.area <= 1e-7 or common.area < 1e-6:
            continue
        a, b, c = np.linalg.solve(np.c_[tri[:, :2], np.ones(3)], tri[:, 2])
        best = max(best, max(a * x + b * y + c for part in getattr(common, "geoms", [common]) if part.geom_type == "Polygon" for x, y in part.exterior.coords))
    return best


class ArtTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pieces = art.baked(ROOT / spec.ART["harbour"]["baked"])
        cls.piece = [m for _name, meshes, _ao in cls.pieces for m in meshes]

    def test_counts(self):
        n = sum(len(m.indices) for m in self.piece)
        self.assertTrue(40000 < n < 250000, n)                                    # the buildings, the quay and the hut: no runaway subdivision
        for m in self.piece:
            self.assertEqual(len(m.positions), len(m.normals))
            self.assertEqual(len(m.positions), len(m.uvs))
            self.assertLess(int(m.indices.max()), len(m.positions))

    def test_where_it_stands(self):
        p = np.concatenate([m.positions for m in self.piece])
        lo, hi = p.min(0), p.max(0)                                             # the island's axes: x east, y north, z up
        self.assertTrue(lo[0] > -30 and hi[0] < 52.5, (lo, hi))                  # from the sea gate to the east end of the quay (the last eave's corner)
        self.assertTrue(lo[1] > -42 and hi[1] < -6, (lo, hi))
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
        """The walls take the map and lie in it; the small parts (iron, louvres) do not."""
        by_role = {}
        for m in self.piece:
            by_role.setdefault(m.role, set()).add(m.mapped)
            if m.mapped:
                self.assertTrue((m.uvs >= 0).all() and (m.uvs <= 1).all())
        self.assertEqual(by_role[M.ROLE_ID["plaster"]], {True})
        self.assertEqual(by_role[M.ROLE_ID["iron"]], {False})
        for name, meshes, ao in self.pieces:
            self.assertEqual(ao is not None, any(m.mapped for m in meshes), name)    # a piece with a mapped mesh has its map, and only such a piece

    def test_atlas(self):
        """The maps of the pieces packed into the town's one map: squares of powers of two that do not overlap, and the coordinates of a mesh moved
        into its square (a corner of its own map lands on the corner of its square)."""
        (wide, high), at = art.pack([1024, 256, 2048, 256, 256, 256])
        self.assertEqual((wide & (wide - 1), high & (high - 1)), (0, 0))
        self.assertGreaterEqual(wide * high, sum(s * s for s in [1024, 256, 2048, 256, 256, 256]))
        boxes = [(x, y, s) for (x, y), s in zip(at, [1024, 256, 2048, 256, 256, 256])]
        for i, (x, y, s) in enumerate(boxes):
            self.assertTrue(0 <= x and 0 <= y and x + s <= wide and y + s <= high)
            for (x2, y2, s2) in boxes[i + 1:]:
                self.assertTrue(x + s <= x2 or x2 + s2 <= x or y + s <= y2 or y2 + s2 <= y)
        rows, moved = art.atlas(self.pieces)
        self.assertEqual(len(moved), len(self.piece))
        self.assertIn(rows.shape[1], (rows.shape[0], 2 * rows.shape[0]))
        for m in moved:
            if m.mapped:
                self.assertTrue((m.uvs >= 0).all() and (m.uvs <= 1).all())
        with self.assertRaises(art.ArtError):                                # two pieces of one name: one would take the meshes of the other
            art.atlas([self.pieces[0], self.pieces[0]])

    def test_ungrain(self):
        """The grain of the bake goes and the edges stay: on a noisy half of 200 beside a noisy half of 60 (two walls of the map, or a wall and its
        contact) the noise falls to a quarter or less, up to the edge itself, and neither half takes on the other's value."""
        rng = np.random.default_rng(1)
        flat = np.where(np.arange(64) < 32, 200.0, 60.0) * np.ones((64, 1))
        grey = np.clip(np.rint(flat + rng.normal(0.0, 6.0, flat.shape)), 0, 255).astype(np.uint8)
        grain = spec.ART_MAP["grain"]
        off = art.ungrain(grey, grain["reach"], grain["tone"]) - flat
        self.assertLess(off.std(), 6.0 / 4.0)
        self.assertLess(abs(off[:, 28:32].mean()), 1.5)                                  # the four columns each side of the edge
        self.assertLess(abs(off[:, 32:36].mean()), 1.5)
        ramp = np.tile(np.linspace(100.0, 220.0, 64), (64, 1))                          # a soft shadow keeps its slope away from the border of the map
        off = art.ungrain(np.rint(ramp).astype(np.uint8), grain["reach"], grain["tone"]) - ramp
        self.assertLess(np.abs(off[:, 8:-8]).max(), 1.5)

    def test_atlas_budget(self):
        """The town's map is held to spec.ART_MAP side: four maps of 4096 fill 8192, a fifth would need 16384 and is refused; the real town is within it,
        and the budget says how full the map is and what it costs on the GPU."""
        limit = spec.ART_MAP["side"]
        self.assertEqual(art.pack([4096] * 4, limit)[0], (8192, 8192))
        self.assertEqual(art.pack([4096, 4096], limit)[0], (8192, 4096))             # the lower half is empty and is not kept
        with self.assertRaises(art.ArtError):
            art.pack([4096] * 5, limit)
        wide, high, filled, mb = art.budget([2048, 2048, 2048, 1024])
        self.assertEqual((wide, high), (4096, 4096))
        self.assertAlmostEqual(filled, 13 / 16)
        self.assertAlmostEqual(mb, 4096 * 4096 / 2 * 4 / 3 / 2 ** 20)                 # BC4: half a byte a texel, and a third more for the mips
        rows, _moved = art.atlas(self.pieces)
        self.assertLessEqual(max(rows.shape), limit)

    def test_plan_copies(self):
        """What the look script copies from the plan is the plan's: the houses' extent, front and eave, the arches over the lanes, the props of the quay
        and the line of passage_w; and spec.ART replaces what the art draws, no more and no less."""
        P, piece = art_plan(), spec.ART["harbour"]
        t, blds = world.build_world()
        self.assertEqual(P.QUAY_Z, spec.QUAY_Z)
        row = {opt["tag"]: (x0, x1) for (x0, x1, _k, _s, _r, opt) in lots.QUAY_ROW if "tag" in opt}
        tagged = {b["tag"]: b for b in blds if b.get("tag")}
        self.assertEqual(set(P.HOUSES) | set(P.ROOF_HOUSES) | set(P.SHEDS), set(piece["houses"]))
        for tag, h in {**P.HOUSES, **P.ROOF_HOUSES, **P.SHEDS}.items():
            self.assertEqual((h["x0"], h["x1"]), row[tag], tag)
            front = lots.quay_frame(0.5 * (h["x0"] + h["x1"]))[2]
            self.assertAlmostEqual(h["front_y"], front[1], delta=0.01, msg=tag)
        for tag, h in P.HOUSES.items():
            b = tagged[tag]
            self.assertAlmostEqual(h["eave"], b["eave"] - spec.QUAY_Z, delta=0.01, msg=tag)
            self.assert_house_copy(t, b, dict(h, front=lots.quay_frame(0.5 * (h["x0"] + h["x1"]))[2],
                                              ridge=h["ridge"] + spec.QUAY_Z, chimney=h["chimney"] and dict(h["chimney"], top=h["chimney"]["top"] + spec.QUAY_Z)),
                                   tag, roof_only=True)
        for tag, h in P.ROOF_HOUSES.items():                                     # a walked roof is the plan's to the centimetre: it is a way
            b = tagged[tag]
            self.assertTrue(b.get("walk"), tag)
            self.assertEqual((h["roof"], h["storeys"], P.HOUSE_D), (b["eave"], b["storeys"], b["d"]), tag)
        for tag in P.SHEDS:
            self.assertEqual((P.SHED_D, P.SHEDROOF_Z), (tagged[tag]["d"], tagged[tag]["eave"]), tag)
        a = spec.PROCIDA["arch"]
        self.assertEqual(P.DOOR_ARCH, {k: a[k] for k in P.DOOR_ARCH})
        self.assertEqual(P.WALK_PARAPET, spec.PROCIDA["walk_parapet"])
        arches = {a["way"]: a for a in t["arches"] if a.get("way")}
        self.assertEqual(set(P.ARCHES), set(piece["arches"]))
        for way, a in P.ARCHES.items():
            b = arches[way]
            for key in ("o", "t"):
                self.assertTrue(np.allclose(a[key], b[key], atol=0.002), (way, key, b[key]))
            for key in ("gap", "spring", "top"):
                self.assertAlmostEqual(a[key], b[key], delta=0.002, msg=(way, key))
            self.assertTrue(np.allclose(a["eaves"], b["eaves"], atol=0.002), (way, b["eaves"]))
            self.assertEqual(a["sides"], b["sides"], way)
        self.assertEqual(piece["pieces"], ("office", "gate", "hut", "loft"))
        self.assertEqual(P.LOFT, spec.LOFT)
        lane = spec.PROCIDA["lane_arch"]
        self.assertEqual((P.ARCH_DEPTH, P.ARCH_OVERLAP), (lane["depth"], lane["overlap"]))
        self.assertTrue(all(abs(b["zbot"] - P.ARCH_ZBOT) < 1e-6 for b in arches.values()))
        self.assertEqual(P.BOLLARDS, tuple(float(x) for x in np.arange(-20, 44, 6.5)))
        self.assertEqual(P.BOLLARDS, piece["bollards"])
        spots = harbour.lamp_spots()
        self.assertEqual(P.LAMPS, tuple(x for x, _y in spots))
        self.assertEqual(P.LAMPS, piece["lamps"])
        self.assertTrue(all(abs(y - P.quay_face(x) - P.LAMP_IN) < 1e-6 for x, y in spots))
        q = spec.QUAY_LAMPS
        self.assertEqual(P.LAMP_H, q["height"])
        way = next(w for w in t["ways"] if w["id"] == "passage_w")
        self.assertAlmostEqual(P.PASSAGE["z0"], way["z"][0], delta=0.01)
        self.assertAlmostEqual(P.PASSAGE["z1"], way["z"][-1], delta=0.01)

    def assert_house_copy(self, t, b, h, tag, roof_only=False):
        """A copy of a house of the plan (art/AREA/plan.py) against the house as built: the frame of the front, the size, the foot, the pad and the eave,
        and the roof and the chimney the generator draws for it (its collider): a ridge or a chimney of the art off the collider's would show the body
        standing in the air."""
        front = np.array(b["front"])
        along = np.array([-front[1], front[0]])                                 # the frame's u: the front turned a quarter left, v goes in
        middle = np.array(b["c"]) + front * b["d"] / 2
        self.assertTrue(np.allclose(h["front"], middle, atol=0.002), (tag, middle))
        self.assertAlmostEqual(float(front @ np.array(b["t"])), 0.0, delta=1e-6, msg=tag)        # its walls stand square to its front, as the art draws them
        if roof_only:                                                           # a house of the quay row (art/harbour/plan.py): its roof and chimney
            return self.assert_roof_copy(t, b, h, tag, front, along)
        self.assertAlmostEqual(h["turn"], np.arctan2(along[1], along[0]), delta=1e-4, msg=tag)
        self.assertEqual((round(h["w"], 3), round(h["d"], 3)), (round(b["w"], 3), round(b["d"], 3)), tag)
        self.assertAlmostEqual(h["foot"], houses.wall_foot(t["Hc"], b, t.get("hole")), delta=0.002, msg=tag)
        self.assertAlmostEqual(h["pad"], b["pad"], delta=0.002, msg=tag)
        self.assertAlmostEqual(h["eave"], b["eave"], delta=0.002, msg=tag)
        self.assertEqual(h["over"], houses.roof_numbers(b)["over"], tag)
        self.assert_roof_copy(t, b, h, tag, front, along)

    def assert_roof_copy(self, t, b, h, tag, front, along):
        """The roof and the chimney of a copy of a house (assert_house_copy) against the collider the generator draws for it."""
        m = M.Mesh()
        houses.house(m, b, t, seeded(spec.HOUSE_SEED, "look", place(b["c"])))
        V, roles = m.arrays()[0].reshape(-1, 3), np.asarray(m.arrays()[5])
        roles = np.repeat(roles, 3) if len(roles) * 3 == len(V) else roles
        roof = V[roles == M.ROLE_ID["roof"]]
        ridge = roof[:, 2].max() if len(roof) else b["eave"]                    # a flat roof has no tile: its top is the eave
        self.assertAlmostEqual(h["ridge"], ridge, delta=0.01, msg=tag)
        if "roof" in h:                                                         # the plain houses: the kind, the ridge's way, the floors
            self.assertEqual(h["roof"], b["roof"], tag)
            self.assertEqual(h["storeys"], b["storeys"], tag)
            if h["roof"] in ("gable", "hip", "mansard"):
                q = roof[roof[:, 2] > ridge - 0.02][:, :2] - np.array(h["front"])
                self.assertEqual(h["along"], bool(np.ptp(q @ along) >= np.ptp(q @ front)), tag)
        high = V[(roles == M.ROLE_ID["plaster"]) & (V[:, 2] > max(h["ridge"], h["eave"] + spec.HOUSE["parapet"]["h"]) + 0.05)]  # the chimney: the only plaster over the top
        if h["chimney"] is None:
            self.assertEqual(len(high), 0, tag)
            return
        self.assertAlmostEqual(h["chimney"]["top"], high[:, 2].max(), delta=0.01, msg=tag)
        q = high[:, :2].mean(0) - np.array(h["front"])
        self.assertAlmostEqual(h["chimney"]["u"], q @ along, delta=0.05, msg=tag)
        self.assertAlmostEqual(h["chimney"]["v"], -(q @ front), delta=0.05, msg=tag)

    def test_plain_house_copies(self):
        """The plain houses (art/houses) stand where the plan puts them, each one of the plan's plain rows (lots.PLAIN_ROWS), all of them drawn."""
        P, piece = art_plan("houses"), spec.ART["houses"]
        t, blds = world.build_world()
        plain = {b["tag"]: b for b in blds if b["row"] in lots.PLAIN_ROWS}
        self.assertEqual(set(P.HOUSES), set(plain))
        self.assertEqual(set(P.HOUSES), set(piece["houses"]))
        for tag, h in P.HOUSES.items():
            self.assert_house_copy(t, plain[tag], h, tag)

    def test_court_houses(self):
        """The houses of the courts (art/courts) stand where the plan puts them, with its eave, roof and chimney (directions.py)."""
        P, piece = art_plan("courts"), spec.ART["courts"]
        t, blds = world.build_world()
        mine = {b["tag"]: b for b in blds if b.get("look")}
        self.assertEqual(set(P.FRAMES), set(mine))
        self.assertEqual(set(P.FRAMES), set(piece["houses"]))
        for tag, h in P.houses().items():
            self.assert_house_copy(t, mine[tag], h, tag)

    def test_homes_have_doors_and_panes(self):
        """The doors of the homes (town/homes_tsv.py, data/doors.tsv): each home of data/homes.tsv that has a house on a court has one door, before the door of its front on the
        court's floor, and one or two panes, just before a wall of its house and turned away from it."""
        from town import homes_tsv
        _t, blds = world.build_world()
        mine = {b["tag"]: b for b in blds if b.get("look")}
        rows = homes_tsv.home_rows(blds)
        doors = {r[1]: tuple(map(float, r[2].split())) for r in rows if r[0] == "door"}
        panes = [(r[1], tuple(map(float, r[2].split())), tuple(map(float, r[3].split()))) for r in rows if r[0] == "pane"]
        self.assertEqual(set(doors), set(homes_tsv.homes()) & set(mine))
        self.assertEqual(len(rows), len(doors) + len(panes))
        for home, (x, up, y) in doors.items():
            b = mine[home]
            self.assertAlmostEqual((np.array((x, y)) - b["c"]) @ np.array(b["front"]) - b["d"] / 2, homes_tsv.KNOCK, delta=0.02)
            self.assertAlmostEqual(up, b["pad"], delta=0.01)
            self.assertIn(sum(1 for p in panes if p[0] == home), (1, 2), home)
        for home, (x, up, y), (_wide, _high, yaw) in panes:
            b, way = mine[home], np.array((np.sin(np.radians(yaw)), np.cos(np.radians(yaw))))
            away = (np.array((x, y)) - b["c"]) @ way - (b["d"] if abs(way @ np.array(b["front"])) > 0.5 else b["w"]) / 2
            self.assertTrue(-0.6 < away < 1.2 and b["pad"] < up < b["eave"] + b["rise"], (home, away, up))

    def test_plain_roofs(self):
        """The roofs of the plain houses (DESIGN 6.12) as the generator builds them: all pitched, hipped, gabled or mansards; every slope at
        about 40 degrees (a mansard's lower slopes steep), so no flat top shows from above; a low square chimney on most."""
        t, blds = world.build_world()
        plain = [b for b in blds if b.get("tag") in spec.ART["houses"]["houses"]]
        kinds = [b["roof"] for b in plain]
        self.assertTrue(set(kinds) <= {"gable", "hip", "mansard"}, kinds)
        lo, hi = spec.PLAIN["roof"]["pitch"]
        steep = spec.PLAIN["roof"]["mansard"]["steep"]
        chimneys = 0
        for b in plain:
            m = M.Mesh()
            houses.house(m, b, t, seeded(spec.HOUSE_SEED, "look", place(b["c"])))
            V, roles = m.arrays()[0].reshape(-1, 3), np.asarray(m.arrays()[5])
            roles = np.repeat(roles, 3) if len(roles) * 3 == len(V) else roles
            tris = V[roles == M.ROLE_ID["roof"]].reshape(-1, 3, 3)
            nrm = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
            keep = np.linalg.norm(nrm, axis=1) > 1e-6
            angle = np.degrees(np.arccos(np.abs(nrm[keep, 2]) / np.linalg.norm(nrm[keep], axis=1)))
            pitched = (angle > lo - 0.5) & (angle < hi + 0.5)
            if b["roof"] == "mansard":
                pitched |= np.abs(angle - steep) < 0.5
            self.assertTrue(pitched.all(), (b["tag"], b["roof"], sorted(set(np.round(angle, 1)))))
            ridge = tris[:, :, 2].max()
            high = V[(roles == M.ROLE_ID["plaster"]) & (V[:, 2] > ridge + 0.05)]
            if len(high):
                chimneys += 1
                self.assertLess(high[:, 2].max() - ridge, 0.8, b["tag"])         # low
        self.assertGreater(chimneys, len(plain) // 2)

    def test_quay_roofs(self):
        """The roofs of the quay's hand-made buildings (DESIGN 6.12, spec.QUAY_LOOK) as the plan builds them: every one not walked pitched at about 40
        degrees (spec.PLAIN roof pitch) on every slope, the row's gables, the houses on the arches, the office and the hut; the walked ones flat."""
        from island.parts import procida
        from island.solids import hut as HS, office as OS
        t, blds = world.build_world()
        lo, hi = spec.PLAIN["roof"]["pitch"]

        def angles(tris):
            tris = np.asarray(tris, float).reshape(-1, 3, 3)
            nrm = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
            nrm = nrm[np.linalg.norm(nrm, axis=1) > 1e-6]
            return np.degrees(np.arccos(np.abs(nrm[:, 2]) / np.linalg.norm(nrm, axis=1)))

        def roof_of(draw):
            m = M.Mesh()
            draw(m)
            V, roles = m.arrays()[0].reshape(-1, 3), np.asarray(m.arrays()[5])
            roles = np.repeat(roles, 3) if len(roles) * 3 == len(V) else roles
            return V[roles == M.ROLE_ID["roof"]]
        tagged = {b["tag"]: b for b in blds if b.get("tag")}
        found = {}
        for tag, (_wall, roof, _trim, _shutters) in spec.QUAY_LOOK.items():
            if tag in tagged:
                b = tagged[tag]
                if roof is None:
                    self.assertIn(b["roof"], ("flat", "terrace"), tag)
                    continue
                found[tag] = angles(roof_of(lambda m: houses.house(m, b, t, seeded(spec.HOUSE_SEED, "look", place(b["c"])))))
        for a in t["arches"]:
            if a.get("way") in spec.QUAY_LOOK:
                found[a["way"]] = angles(roof_of(lambda m: procida.lane_arch(m, a)))
        slopes, _gables = OS.roof()
        found["office"] = angles([(p, q, r) for (p, q, r, _s) in slopes])
        slopes, ends = HS.hut_roof()
        found["hut"] = angles([(p, q, r) for (p, q, r, _s) in slopes] + list(ends))
        self.assertEqual(set(found), {k for k, v in spec.QUAY_LOOK.items() if v[1] is not None})
        for tag, a in found.items():
            self.assertTrue(len(a) and ((a > lo - 1.0) & (a < hi + 1.0)).all(), (tag, sorted(set(np.round(a, 1)))))

    def test_quay_looks(self):
        """The baked hand-made buildings of the quay (art/harbour_baked) in the plain houses' look (DESIGN 6.12, spec.QUAY_LOOK): each wall and each roof
        that is not walked one of spec.PLAIN's colours as QUAY_LOOK names it, each piece with the mouldings (base course, string course, cornice, quoins)
        and windows of white bars on stone sills; along the quay, west to east, neighbours differ by 45 degrees of hue or 0.12 of lightness (6.2)."""
        from town import materials as mats
        folder = ROOT / spec.ART["harbour"]["baked"]
        names = dict(row=dict(quay_west="quay_west_A", quay_store="quay_store_A", quay_pier="quay_pier_A", quay_east="quay_east_A"),
                     lanes={w: w + "_A" for w in ("passage_w", "seastair", "eaststair")}, office=dict(office="office_A"), hut=dict(hut="hut_A"),
                     second={t: t for t in ("corner", "sea_roof", "shed1", "shed2", "shed3")})
        P = spec.PLAIN
        for piece, tags in names.items():
            js, _binary = art.read_glb(folder / ("%s.glb" % piece))
            mats_ = {m["name"]: tuple(m.get("extras", {}).get("albedo", ())) for m in js["materials"]}
            for tag, key in tags.items():
                wall, roof, _trim, _shutters = spec.QUAY_LOOK[tag]
                self.assertEqual(mats_.get("wash_" + key), tuple(P["walls"][wall]), (piece, tag))
                if roof is not None:
                    self.assertEqual(mats_.get("tile_" + key), tuple(P["roofs"][roof]), (piece, tag))
                parts = ("base_course_",) if tag.startswith("shed") else ("wash_cornice_", "wash_quoin_") if piece == "hut" else \
                    ("base_course_", "wash_course_", "wash_cornice_", "wash_quoin_")       # a shed: one floor under a stone band; the hut: on a plinth of rubble
                for part in parts:
                    self.assertIn(part + key, mats_, (piece, tag, part))
            for part in ("stone_sill", "casing_white"):
                self.assertTrue(any(name.startswith(part) for name in mats_), (piece, part))
        x = {t: 0.5 * (h["x0"] + h["x1"]) for t, h in {**art_plan().HOUSES, **art_plan().ROOF_HOUSES, **art_plan().SHEDS}.items()}
        x.update({w: a["o"][0] for w, a in art_plan().ARCHES.items()}, office=0.5 * (spec.OFFICE["x0"] + spec.OFFICE["x1"]), hut=spec.HUT["c"][0])
        order = sorted(spec.QUAY_LOOK, key=x.get)
        for a, b in zip(order, order[1:]):
            (La, _Ca, ha), (Lb, _Cb, hb) = (mats.to_lch(P["walls"][spec.QUAY_LOOK[t][0]]) for t in (a, b))
            self.assertTrue(abs((ha - hb + 180.0) % 360.0 - 180.0) >= 45.0 or abs(La - Lb) >= 0.12, (a, b, La, Lb, ha, hb))

    def test_the_free_ends_are_no_blank_walls(self):
        """The ends that stand free over a lower neighbour (spec.PLAIN["free_ends"], DESIGN 6.12) have what makes a front in the baked art: string courses, blind arches in a shade of their own
        wall, a stain a step under it; no arch crosses a course."""
        for tag, piece in dict(quay_pier=("harbour", "row"), hall=("market", "hall")).items():
            end = spec.PLAIN["free_ends"][tag]
            js, _binary = art.read_glb(ROOT / spec.ART[piece[0]]["baked"] / ("%s.glb" % piece[1]))
            colour = {m["name"]: m.get("extras", {}).get("albedo") for m in js["materials"]}
            wall = colour.get("wash_%s_A" % tag)                         # (the hall's wall has a name of its own)
            shade, stain = colour["wash_shade_%s_A" % tag], colour["wash_stain_%s_A" % tag]
            self.assertTrue(all(a < b for a, b in zip(shade, stain)), tag)
            self.assertTrue(wall is None or all(0.85 * w < s < w for s, w in zip(stain, wall)), tag)
            for u, foot, spring, wide in end["arches"]:
                self.assertFalse(any(foot - 0.2 < z < spring + wide / 2 + 0.2 for z in end["course"]), (tag, u))

    def test_plain_house_looks(self):
        """The baked plain houses (art/houses_baked) as DESIGN 6.12 draws them: each roof one of the three colours of spec.PLAIN,
        neighbours in a row apart; each wall one of the six pale colours; every house has a string course, a cornice, quoins and a light stone base course (OKLab
        lightness 0.6 to 0.8, a warm hue),
        stone sills and windows of white bars on all four of its faces (no large blank wall), whose rows of panes lean so they mirror the sky from the
        horizon up."""
        folder = ROOT / spec.ART["houses"]["baked"]
        roofs, walls = {}, {}
        for tag in sorted(spec.ART["houses"]["houses"]):
            js, _binary = art.read_glb(folder / ("%s.glb" % tag))
            mats = {m["name"]: tuple(m.get("extras", {}).get("albedo", ())) for m in js["materials"]}
            roofs[tag] = mats.get("tile_%s_A" % tag)
            walls[tag] = mats.get("wash_%s_A" % tag)
            for part in ("wash_course_%s_A" % tag, "wash_cornice_%s_A" % tag, "wash_quoin_%s_A" % tag, "base_course_%s_A" % tag):
                self.assertTrue(any(name.startswith(part) for name in mats), (tag, part))
            from town import materials as tm
            base = next(c for name, c in mats.items() if name.startswith("base_course_%s_A" % tag))
            light, _chroma, hue = tm.to_lch(base)
            self.assertTrue(0.6 <= light <= 0.8 and 40.0 <= hue <= 90.0, (tag, base))      # the house stands on pale warm stone, no black stripe at night
            for part in ("stone_sill", "casing_white"):
                self.assertTrue(any(name.startswith(part) for name in mats), (tag, part))
            tris = np.concatenate([m.positions[m.indices] for m in art.piece(folder / ("%s.glb" % tag)) if m.role == M.ROLE_ID["glass"]])
            cross = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
            big = np.linalg.norm(cross, axis=1) / 2 > 0.03                     # the faces of the panes, not their thin edges
            glass = cross[big] / np.linalg.norm(cross[big], axis=1, keepdims=True)
            flat = glass[:, :2] / np.maximum(np.linalg.norm(glass[:, :2], axis=1, keepdims=True), 1e-9)
            facing = {tuple(np.round(f, 1)) for f in flat[np.abs(glass[:, 2]) < 0.5]}
            self.assertGreaterEqual(len(facing), 4, (tag, facing))
            lean = np.sin(np.radians(spec.PLAIN["tilt"] * (spec.PLAIN["panes"][1] - 1)))
            self.assertGreater(glass[:, 2].max(), 0.9 * lean, tag)
        self.assertTrue(all(tuple(c) in [tuple(r) for r in spec.PLAIN["roofs"]] for c in roofs.values()), roofs)
        self.assertTrue(all(tuple(c) in [tuple(w) for w in spec.PLAIN["walls"]] for c in walls.values()), walls)
        self.assertEqual(len(set(walls.values())), min(len(walls), len(spec.PLAIN["walls"])))
        for row in lots.PLAIN_ROWS:
            tags = sorted(t for t in roofs if t.startswith(row))
            for a, b in zip(tags, tags[1:]):
                self.assertNotEqual(roofs[a], roofs[b], (a, b))

    def test_plain_wall_colours(self):
        """The six pale walls of the plain houses (DESIGN 6.12, 6.2): pale (OKLab chroma 0.02 to 0.06), their values spread apart (0.04 or more between any
        two, 0.2 from the lightest to the darkest) so they stay apart in the evening and at night, and each two taken in turn differ by 45 degrees of hue
        or 0.12 of lightness; the brick and the red-brown roofs saturated (chroma 0.06 to 0.10), the slate a blue-grey (chroma 0.02 to 0.03, hue 220 to 270)."""
        from town import materials as mats
        lch = [mats.to_lch(c) for c in spec.PLAIN["walls"]]
        self.assertEqual(len(lch), 6)
        self.assertTrue(all(0.02 <= C <= 0.06 for _L, C, _h in lch), lch)
        Ls = sorted(L for L, _C, _h in lch)
        self.assertGreaterEqual(min(b - a for a, b in zip(Ls, Ls[1:])), 0.04, Ls)
        self.assertGreaterEqual(Ls[-1] - Ls[0], 0.2, Ls)
        for (La, _Ca, ha), (Lb, _Cb, hb) in zip(lch, lch[1:] + lch[:1]):
            self.assertTrue(abs((ha - hb + 180.0) % 360.0 - 180.0) >= 45.0 or abs(La - Lb) >= 0.12, (ha, hb, La, Lb))
        slate, *saturated = [mats.to_lch(c) for c in spec.PLAIN["roofs"]]
        self.assertTrue(0.02 <= slate[1] <= 0.03 and 220.0 <= slate[2] <= 270.0, slate)
        self.assertTrue(all(0.06 <= C <= 0.105 for _L, C, _h in saturated), saturated)

    @staticmethod
    def corners(area, piece):
        """(the corners of every triangle (n, 3, 3) of a piece, the material's sides aside; their normals)."""
        (_name, meshes, _ao), = [p for p in art.baked(ROOT / spec.ART[area]["baked"]) if p[0] == piece]
        return (np.concatenate([m.positions[m.indices] for m in meshes]),
                np.concatenate([m.normals[m.indices] for m in meshes]))

    @staticmethod
    def inside(tris, lo, hi, step=0.05):
        """How many points of the triangles, taken about every `step` m, lie in the box."""
        n = 0
        for t in tris[(tris.min(1) < hi).all(1) & (tris.max(1) > lo).all(1)]:
            k = int(np.ceil(np.linalg.norm(t - np.roll(t, 1, axis=0), axis=1).max() / step)) + 1
            u, v = np.meshgrid(np.linspace(0, 1, k), np.linspace(0, 1, k))
            u, v = u[u + v <= 1 + 1e-9], v[u + v <= 1 + 1e-9]
            p = t[0] + u[:, None] * (t[1] - t[0]) + v[:, None] * (t[2] - t[0])
            n += int(((p > lo) & (p < hi)).all(1).sum())
        return n

    def test_lighthouse_is_round(self):
        """DESIGN 6.12: the tower is drawn with four sides to each of the collider's, shaded round (the normals of a
        side's corners differ), its trim reaches at most 0.35 m out of the collider where a body walks, and the way in
        at the door is free of it."""
        tris, normals = self.corners("summit", "lighthouse")
        (cx, cy), L = spec.LIGHTHOUSE, spec.LIGHT
        r = np.hypot(tris[..., 0] - cx, tris[..., 1] - cy)
        z = tris[..., 2] - L["floor"]
        shaft = (np.abs(r - [[lighthouse.radius(h) for h in row] for row in z]) < 0.005).all(1) & (z.min(1) > 4.0) & (z.max(1) < 17.5)
        angles = np.degrees(np.arctan2(tris[shaft][..., 1] - cy, tris[shaft][..., 0] - cx))
        self.assertGreaterEqual(len(np.unique(np.rint(angles) % 360)), 4 * lighthouse.N)
        self.assertLess(float(np.abs((normals[shaft] * normals[shaft][:, :1]).sum(-1)).min()), 0.9999)
        low = (z > 0.05) & (z < 2.0)
        self.assertLess(float((r[low] - np.array([lighthouse.radius(h) for h in z[low]])).max()), 0.35)
        half = 3.6 * np.tan(np.pi / lighthouse.N) - 0.03                             # the reveals run toward the middle
        self.assertEqual(self.inside(tris, np.array([cx + 3.6, cy - half, L["floor"] + 0.1]),
                                     np.array([cx + 5.0, cy + half, L["floor"] + 2.3])), 0)

    def test_gallery_slab_ends_within_the_tower_wall(self):
        """DESIGN 7.13: the slab of the gallery began on the inner side of the wall and showed through the lime
        inside; no stone at its height comes within the wall."""
        (cx, cy), L, high = spec.LIGHTHOUSE, spec.LIGHT, spec.LIGHT_TOP - spec.LIGHT["floor"]
        inner = lighthouse.radius(high) - L["wall"]
        (_name, meshes, _ao), = [p for p in art.baked(ROOT / spec.ART["summit"]["baked"]) if p[0] == "lighthouse"]
        stone = np.concatenate([m.positions for m in meshes if m.role == M.ROLES.index("stone")])
        at = stone[(stone[:, 2] > L["floor"] + high - 0.45) & (stone[:, 2] < L["floor"] + high - 0.2)]
        self.assertGreater(len(at), 0)
        self.assertGreater(float(np.hypot(at[:, 0] - cx, at[:, 1] - cy).min()), inner + 0.1)

    def test_porch_arches_leave_the_ways(self):
        """DESIGN 6.12: the arches between the porch's piers are drawn only, so they keep over a head: no art in the
        front and the side openings up to 2.2 m, nor in the door."""
        P, foot = spec.PORCH, spec.CHURCH_Z + 0.4
        tris = np.concatenate([self.corners("church", piece)[0] for piece in ("porch", "church")])
        y0, y1, x0, x1 = P["y0"] + 0.9, P["y1"] - 0.9, P["x0"] + 0.9, P["x1"] - 0.9
        for lo, hi in (((x1, y0, foot), (P["x1"] + 0.3, y1, foot + 1.8)),
                       ((x0, P["y0"] - 0.3, foot), (x1, y0, foot + 1.8)),
                       ((x0, y1, foot), (x1, P["y1"] + 0.3, foot + 1.8))):
            self.assertEqual(self.inside(tris, np.array(lo), np.array(hi)), 0, (lo, hi))
        x = spec.CHURCH["c"][0] + 0.5 * spec.CHURCH["w"]
        self.assertEqual(self.inside(tris, np.array([x, spec.CHURCH_DOOR[0] + 0.02, foot]),
                                     np.array([x + 0.4, y1, foot + 2.2])), 0)

    def test_market_plan_copies(self):
        """The fallen house stands where edges.fallen_house puts it, and the hall's stair reaches the lane where landmarks.hall_stair does."""
        P, piece = art_plan("market"), spec.ART["market"]
        t, _blds = world.build_world()
        self.assertEqual(piece["houses"], ())
        self.assertEqual(set(piece["pieces"]), {"hall", P.FALLEN["way"], "orchard"})
        F, f = P.FALLEN, spec.FALLEN_HOUSE
        way = next(w for w in t["ways"] if w["id"] == F["way"])
        p, z = way["p"], way["z"]
        i0, i1 = int(0.3 * len(p)), int(0.7 * len(p))
        L = float(np.linalg.norm(p[i1] - p[i0]))
        u = (p[i1] - p[i0]) / L
        n = np.array([-u[1], u[0]])
        self.assertAlmostEqual(F["w"], L, delta=0.002)
        self.assertAlmostEqual(F["d"], way["w"] + f["over"], delta=0.002)
        self.assertEqual(F["way_w"], way["w"])
        self.assertTrue(np.allclose(F["front"], 0.5 * (p[i0] + p[i1]) + n * F["d"] / 2, atol=0.002))
        along = np.array([-n[1], n[0]])                                            # the front faces n (west); u is it turned a quarter left
        self.assertAlmostEqual(F["turn"], np.arctan2(along[1], along[0]), delta=1e-4)
        self.assertAlmostEqual(F["foot"], z[i0] - 0.5, delta=0.002)
        self.assertAlmostEqual(F["pad"], z[i0], delta=0.002)
        self.assertAlmostEqual(F["eave"], z[i1] + f["eave"], delta=0.002)
        self.assertAlmostEqual(F["ridge"], z[i1] + f["eave"] + f["rise"], delta=0.002)
        self.assertEqual(F["over"], f["eave_over"])
        self.assertTrue(np.allclose(F["stumps"], [np.interp(k / 3.0, (0, 1), (z[i0], z[i1])) for k in range(4)], atol=0.002))
        lane = next(w for w in t["ways"] if w["id"] == "halllane")
        x, _ya, yb = spec.HALL_UPPER["stair"]
        self.assertAlmostEqual(P.HALL_LANE_Z, float(lane["z"][int(np.argmin(np.hypot(*(lane["p"] - np.array([x, yb])).T)))]), delta=0.002)

    def test_art_ground_is_the_plans(self):
        """The ground the art draws lies on the ground the body walks on (spec.ART ground, DESIGN 7.13): the art's triangles are the plan's drawn ground in the area
        (not the rock, which the art draws as beds), every corner within 1 mm, so no foot floats or sinks and no seam opens where the terrain outside meets it."""
        from island import ground as G
        t, _blds = world.build_world()
        gv, _cell = G.triangles(t)
        under = gv[world.in_art_ground(gv.mean(axis=1)) & ~G.drawn_as_rock(G.kinds(t), gv)]
        drawn = [m for area in spec.ART.values() if area["ground"] for _n, meshes, _ao in art.baked(ROOT / area["baked"]) for m in meshes
                 if m.role == M.ROLE_ID["grass"]]
        tris = np.concatenate([m.positions[m.indices] for m in drawn])
        self.assertEqual(len(tris), len(under))
        from scipy.spatial import cKDTree
        art_p, plan_p = np.asarray(tris, np.float64).reshape(-1, 3), np.asarray(under, np.float64).reshape(-1, 3)
        self.assertLess(cKDTree(art_p).query(plan_p)[0].max(), 1e-3)                  # every corner of each within a millimetre of one of the other's
        self.assertLess(cKDTree(plan_p).query(art_p)[0].max(), 1e-3)                  # (rounded to the millimetre, 32 and 64 bits fell either side of a half)

    def test_art_rock_meets_the_ground(self):
        """The rock the art draws reaches the ground the art draws (DESIGN 7.13): the plan's two kinds of ground share a line of corners, and each of them lies on an
        edge of the drawn rock (art/market/terrain.py pushes no bed out there), so a bake of one without the other leaves a hole that this finds. Not inside the market
        hall, the keeper's cottage and the houses of the stall stair, where the art draws no rock (clear_of)."""
        from island import ground as G
        from scipy.spatial import cKDTree
        t, _blds = world.build_world()
        gv, _cell = G.triangles(t)
        inside, rock = world.in_art_ground(gv.mean(axis=1)), G.drawn_as_rock(G.kinds(t), gv)
        gentle, steep = gv[inside & ~rock].reshape(-1, 3), gv[inside & rock].reshape(-1, 3)
        line = np.unique(gentle[cKDTree(steep).query(gentle)[0] < 1e-6], axis=0)
        line = line[~in_a_building(line)]
        tris = market_piece("rock")
        a = tris.reshape(-1, 3)
        ab = np.roll(tris, -1, axis=1).reshape(-1, 3) - a                                       # the three edges of every triangle
        long2 = np.maximum((ab * ab).sum(axis=1), 1e-12)
        self.assertGreater(len(line), 400)                                                        # the line was found at all: 487 corners on 2026-12-26
        for p in line:
            k = np.clip(((p - a) * ab).sum(axis=1) / long2, 0.0, 1.0)
            gap = np.sqrt((((a + ab * k[:, None]) - p) ** 2).sum(axis=1).min())
            self.assertLess(gap, 0.02, p)                                                       # faces that turn less than FLAT are merged: 15 mm at the most

    def test_market_rock_faces_out(self):
        """Before every steep triangle of the plan in the market the drawn rock has a face that is seen from outside (DESIGN 7.13): the plan's cliff faces are wound the other way
        round than its steep ground, so their beds went into the rock, and the faces that turned away left holes with the sky in them."""
        from island import ground as G
        t, _blds = world.build_world()
        gv, _cell = G.triangles(t)
        steep = gv[world.in_art_ground(gv.mean(axis=1)) & G.drawn_as_rock(G.kinds(t), gv)]
        steep = steep[~in_a_building(steep.mean(axis=1))]
        tris = market_piece("rock")
        a, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
        n = np.cross(e1, e2)
        holes = []
        for tri in steep:
            out = np.cross(tri[1] - tri[0], tri[2] - tri[0])
            out *= np.sign(out[2]) / np.linalg.norm(out)
            faces = n @ out                                                          # the drawn faces turned to one who looks along -out
            k = np.flatnonzero(faces > 1e-9)
            s = tri.mean(axis=0) + out * 0.6 - a[k]                                  # from 0.6 m before the plan's face to 0.3 m behind it
            depth = (s * n[k]).sum(axis=1) / faces[k]
            u = (np.cross(s, e2[k]) @ out) / faces[k]
            v = (np.cross(e1[k], s) @ out) / faces[k]
            if not ((depth > 0.0) & (depth < 0.9) & (u > -1e-6) & (v > -1e-6) & (u + v < 1.0 + 1e-6)).any():
                holes.append(tuple(np.round(tri.mean(axis=0), 2)))
        self.assertGreater(len(steep), 100)
        self.assertEqual(holes, [])

    def test_no_ground_lies_on_a_flight(self):
        """No drawn ground lies over a tread of any flight, but the last tread of each, which lies in the way it reaches (DESIGN 7.13): the ramp of the ground, which the
        treads cross at their middles, came through the back of each. What is cut covers the plan as before: no gap beside the treads."""
        from island import ground as G, land
        from island.parts import blocks
        import shapely
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        t, blds = world.build_world()
        plan, skip = world.shared(t, blds).plan, world.art_replaces("flights")
        treads = edges.flight_covers(plan, t["Hc"], skip)
        outline = unary_union([cover for cover, _sides, _top in treads])
        gv, _cell = G.triangles(t)
        sheets = (gv[~world.in_art_ground(gv.mean(axis=1))], market_piece("ground"))
        shown = []
        for tris in sheets:
            cut, drawn, walls = G.under_flights(tris, treads, land.STAIR["under"])
            self.assertTrue(cut.any())
            area = lambda v: shapely.area(shapely.polygons(v[..., :2])).sum()
            self.assertGreater(area(drawn), area(np.asarray(tris[cut], np.float64)) - 1e-3)
            shown.append(drawn)
            rim = outline.boundary.intersection(unary_union([Polygon(tri[:, :2]) for tri in np.asarray(tris[cut], np.float64)])).length
            self.assertGreater(np.linalg.norm((walls[:, 1] - walls[:, 0])[:len(walls) // 2, :2], axis=1).sum(), 0.95 * rim)       # a wall all along the cut
        shown = np.concatenate(shown)
        for _kind, wid, p, z, width, clip in (item for item in plan if item[0] == "flight" and item[1] not in skip):
            for a0, b0, a1, b1, top, _below in blocks.flight_treads(p, z, width, lambda x, y: terrain.surface(t["Hc"], x, y), clip)[:-1]:
                near = shown[(np.abs(shown[..., :2] - (a0 + b1) / 2).max(axis=2) < 3.0).any(axis=1)]
                self.assertLess(highest(near, (b0, b1, a1, a0), inset=0.01), top - 0.02, (wid, round(top, 2)))

    def test_stall_stair_has_edges(self):
        """The edge of every tread of the stall stair stands out over its riser, level with the tread (land.STAIR nose, DESIGN 7.13): seen from the square the upper flight
        shows its risers only, and without the edges it read as a smooth ramp."""
        from island import land
        from island.parts import blocks
        t, blds = world.build_world()
        flight = stall_flight(t, blds)
        m = M.Mesh()
        blocks.flight_noses(m, [(*tread, 0.0) for tread in flight], (1.0, 1.0, 1.0))
        tris, (out, high) = np.array(m.V, np.float64), land.STAIR["nose"]
        self.assertEqual(len(tris), 10 * len(flight))
        for a0, b0, a1, b1, top in flight:
            down = (np.add(a0, b0) - np.add(a1, b1)) / 2
            front = np.add(a0, b0) / 2 + down / np.linalg.norm(down) * out / 2          # half way out from the riser
            d = out / 8
            over = highest(tris, [front + (x, y) for x, y in ((-d, -d), (d, -d), (d, d), (-d, d))])
            self.assertAlmostEqual(over, top, delta=1e-6)
            self.assertLess(high, land.STAIR["riser"] / 2)

    def test_market_rock_behind_the_plinths(self):
        """The rock and the ground of the market keep to the plan's at the plinths of the houses of the stall stair (DESIGN 7.13): right outside a plinth's face the drawn rock
        stands no higher than the plan's ground within 0.3 m of it, and before the store of the west house, under its lantern, all is as level as the square. The beds
        of the bank under a house came out through its walls as spikes."""
        from island import ground as G
        t, _blds = world.build_world()
        gv, _cell = G.triangles(t)
        plan_ = np.concatenate([gv, np.asarray(t["cliffs"]["tris"], np.float64)])
        rock, ground = market_piece("rock"), market_piece("ground")
        out, reach = spec.PLAIN["base"]["out"], 0.05
        for tag in ("stall_w", "stall_e"):
            h = art_plan("courts").FRAMES[tag]
            along = np.array([np.cos(h["turn"]), np.sin(h["turn"])])
            into = np.array([-along[1], along[0]])
            at = lambda u, v: np.array(h["front"]) + along * u + into * v
            w, d = h["w"] / 2, h["d"]
            for (a, b), way in ((((-w, 0.0), (w, 0.0)), (0, -1)), (((w, 0.0), (w, d)), (1, 0)), (((w, d), (-w, d)), (0, 1)), (((-w, d), (-w, 0.0)), (-1, 0))):
                a, b, way = np.array(a), np.array(b), np.array(way)
                n = int(np.ceil(np.linalg.norm(b - a) / 0.25))
                for k in range(n):
                    p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
                    strip = [at(*(p + way * (out + reach))), at(*(q + way * (out + reach))), at(*(q + way * out)), at(*(p + way * out))]
                    near = [at(*(p + way * (out + 0.3))), at(*(q + way * (out + 0.3))), strip[2], strip[3]]
                    rise = highest(rock, strip)
                    self.assertLess(rise, highest(plan_, near) + 0.05, (tag, k, strip[0]))
                    if tag == "stall_w" and way[1] == 1 and min(p[0], q[0]) > -1.12:            # before its porch, up to the bank of the stair
                        self.assertLess(max(rise, highest(ground, strip)), spec.SQUARE_Z + 0.02, strip[0])

    def test_market_views_stand_on_a_floor(self):
        """Every view of the market (spec.ART views, tools/shots.py) starts with the feet on a floor and room for the body over it: one stood in the water of the harbour, one in
        the counter of a stall."""
        import dlt
        town_file = ROOT / "data" / "town.dlt"
        if not town_file.exists():
            self.skipTest("no data/town.dlt: python tools/dlmap.py build")
        solid = [v[:3] for states, kind, _material, v in dlt.read(str(town_file), geometry=True)["soup"] if states & dlt.NOON and kind in (dlt.SOLID, dlt.COLLIDER)]
        tris = np.array(solid, np.float64)[..., [0, 2, 1]]                                          # the island's axes
        for piece, views in spec.ART["market"]["views"].items():
            for name, (x, z, y, *_turn) in views:
                strip = [(x - 0.2, y - 0.2), (x + 0.2, y - 0.2), (x + 0.2, y + 0.2), (x - 0.2, y + 0.2)]
                levels = [highest(tris[(tris[..., 2].max(axis=1) < top) & (tris[..., 2].min(axis=1) > z - 0.6)], strip) for top in (z + 0.4, z + 1.6)]
                self.assertGreater(levels[0], z - 0.6, (piece, name))
                self.assertLess(levels[1], z + 0.4, (piece, name))

    def test_collider_mode(self):
        m = M.Mesh()
        with m.collider():
            m.tri((0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 1))                        # solid: kept, as a collider
            with m.part("glass", False):
                m.tri((0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 1))                    # drawn only: left out
        m.tri((0, 0, 1), (1, 0, 1), (0, 1, 1), (1, 1, 1))
        self.assertEqual(list(m.arrays()[6]), [M.COLLIDER, 1])

    def test_windows(self):
        """The glass of the office cut into windows (town/art.py window_meshes): the panes of a window one mesh; the glass
        that glows at the storm night (spec.WINDOWS night) is one window of the office, its upper front one over the quay."""
        office = next(meshes for name, meshes, _ao in self.pieces if name == "office")
        cut = [w for m in office for w in art.window_meshes(m, spec.WINDOWS["join"])]
        glass = [w for w in cut if w.role == M.ROLE_ID["glass"]]
        self.assertEqual(sum(len(w.indices) for w in glass), sum(len(m.indices) for m in office if m.role == M.ROLE_ID["glass"]))   # no triangle lost
        widths = [np.ptp(w.positions[:, :2], axis=0).max() for w in glass]
        self.assertEqual(len(glass), 19)                                          # 16 windows of panes, two dormers and a lamp's glass
        self.assertTrue(max(widths) < 3.0, max(widths))
        self.assertTrue(sum(w > 0.8 for w in widths) >= 14, widths)               # the panes of a window kept together
        night = art.night_glass("office", cut)
        self.assertEqual(sum(night), 1)
        lit = cut[night.index(True)].positions.mean(axis=0)
        self.assertTrue(np.linalg.norm(lit - np.asarray(spec.WINDOWS["night"]["office"])) < 0.6, lit)
        self.assertTrue(lit[2] > 5.0)                                            # upstairs
        self.assertFalse(any(art.night_glass("hut", cut)))

    def test_cafe_window_lit(self):
        """The cafe by the pier (plan.HOUSES quay_pier) keeps a lit window on the clear night (DESIGN 6.11): of its tall glass, the doors onto its
        balcony, at least one has a draw under that night's share (config/default.ini [light.clear] windows). The draw of a window is the
        golden-ratio sequence over the glass of the town file in its order (scene/SceneData.h WindowDraw), so a piece that adds or splits glass
        before the cafe moves it; this catches that."""
        import configparser
        import town
        ini = configparser.ConfigParser(inline_comment_prefixes=("#",))
        ini.read(ROOT / "config" / "default.ini", encoding="utf-8")
        share = float(ini["light.clear"]["windows"])
        cafe = art_plan().HOUSES["quay_pier"]
        glass = [w for _n, meshes, _ao in town.art_pieces() for m in meshes for w in art.window_meshes(m, spec.WINDOWS["join"])
                 if w.role == M.ROLE_ID["glass"]]
        draws = []
        for number, w in enumerate(glass):
            x, y, _z = w.positions.mean(axis=0)
            if cafe["x0"] < x < cafe["x1"] and abs(y - cafe["front_y"]) < 0.5 and np.ptp(w.positions[:, 2]) > 1.8:
                golden = (number + 1) * 0.6180339887498949
                draws.append(golden - np.floor(golden))
        self.assertEqual(len(draws), 2, draws)                                   # two doors onto the balcony
        self.assertTrue(min(draws) < share, (draws, share))


if __name__ == "__main__":
    unittest.main()
