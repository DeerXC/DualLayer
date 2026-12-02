"""town_export.py - the town of the game (data/town.dlt, read by src/scene/Town.h), made from the map study: `dlmap build` writes it, `dlmap play` starts the game on it.

Every triangle of the town of town_view.py and of the six puzzle scenes of puzzle_view.py becomes a polygon of three vertices in the moment that its world says (A, B, both). The scenes have a
before and an after in B (`B0`, `B1`); the file has one of them (`state`, b0 by default: the ruin before the act). The places of the plan (map_graph.py) are the places of the game, its ways are
the streets, its reveals are the overlooks of the map (M), and the lanterns of the study are lamps.

What is played: the sea gate (T3): its portcullis shuts the only way from the quay into the town in both moments, and the winch on the quay, turned in A, raises it in A and in B; it is the
first step of the main path, the guidance leans toward it, and tests/test_route.cpp proves that nothing of the town is reached before it. The end of the pier (T4): its last 4.6 m are gone in B,
and the lantern set down on it in A holds them (the game's own lantern). The three lamps of the signal mast are the emblems of the game, dark until the keepers' bells, which are not built.
The other puzzles of the cards are drawn in their two states and not played.

The colour of a material is the one of the study in A and, in B, what `render3d.Look("B").albedo` makes of it, so that the game and the pictures of the study agree. What a body goes through
(leaves, cloth, rope, foam, the ring of the lantern) is an overlay (drawn, not solid).
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dlt  # noqa: E402
import map_graph as mg  # noqa: E402
import render3d  # noqa: E402
import town_view as tv  # noqa: E402

SKIP = {"sea"}                                           # the game draws its own sea (at the level of `sea`)
SOFT = {"leaf", "leaf_dark", "olive_leaf", "bloom", "bloom2", "scrub", "pine", "cloth_blue", "cloth_cream", "cloth_ochre", "cloth_red", "banner_e", "banner_n", "banner_r", "banner_sf",
        "banner_w", "rope", "sail", "puddle", "foam", "ring", "mast", "mast_glass", "paving", "kerb"}
GROUND = {"ground", "ramp"}                                      # what a street or a square is paved with: the plan shows it as a street
TERRAINISH = {"ramp", "ground", "grass", "sand", "hill", "terr_e", "terr_n", "terr_r", "terr_sf", "terr_w", "rock", "rock_dark", "silt", "bed"}
WATER = {"water"}
SHINES_A = {"glass_lit", "lantern", "ring"}
SHINES_B = {"glass_warm", "lantern", "ring"}
MOMENT = {"both": dlt.BOTH, "A": dlt.A, "B": dlt.B}
LANTERN_CELL = 2.0                                       # the lamps of the study: its lantern triangles within one cell are one lamp
TERRAIN_FLAT = 0.5                                       # a terrain triangle steeper than this (the y of its normal) is solid: a wall of earth is seen from both sides
CLIFF_NY = 0.55                                          # and is a cliff on the plan


def moment_of(world, state):
    """The moment (1 A, 2 B, 3 both) of a world label of the study, or 0 when it is not in this file: B0 and B1 are the two states of B, `gone` is nothing."""
    if world in MOMENT:
        return MOMENT[world]
    if world == "B0":
        return dlt.B if state == "b0" else 0
    if world == "B1":
        return dlt.B if state == "b1" else 0
    return 0


def normals(T):
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    ln = np.linalg.norm(n, axis=1)
    return n / np.maximum(ln, 1e-12)[:, None], ln


def make_town(world, state="b0", at=None, layer="B"):
    """The `dlt.TownFile` of a built study town. `world` is a `town_view.Town` (with the puzzle scenes in it if they are to be seen), `state` b0 (the ruin before the act) or b1 (after it),
    `at` the place of the plan where the body starts (None: the quay of the first frame), `layer` the moment it starts in (the game starts in B: docs/DESIGN.md 10.6)."""
    S = world.S
    T = np.asarray(S.tris, np.float64)
    mats = np.asarray(S.mats)
    moments = np.array([moment_of(w, state) for w in S.worlds], np.uint8)
    for first, end in getattr(S, "picture_only", []):                # the traveller and the lantern of the pictures: the game has its own
        moments[first:end] = 0
    keep = (moments > 0) & ~np.isin(mats, list(SKIP))
    T, mats, moments = T[keep], mats[keep], moments[keep]
    n, ln = normals(T)
    area_ok = ln > 1e-9
    T, mats, moments, n = T[area_ok], mats[area_ok], moments[area_ok], n[area_ok]

    kinds = np.full(len(T), dlt.SOLID, np.uint8)
    kinds[np.isin(mats, list(SOFT)) | np.char.startswith(mats.astype(str), "tread_")] = dlt.OVERLAY
    kinds[np.isin(mats, list(WATER))] = dlt.WATER
    flat_terrain = np.isin(mats, list(TERRAINISH)) & (np.abs(n[:, 1]) > TERRAIN_FLAT) & (kinds == dlt.SOLID)
    kinds[flat_terrain] = dlt.TERRAIN

    out = dlt.TownFile(sea=tv.SEA_Y)
    look = render3d.Look("B")
    index = {}
    for name in sorted(set(mats.tolist())):
        a = np.asarray(tv.PAL.get(name, (0.6, 0.6, 0.6)), float)
        b = a if name in render3d.KEEP_COLOUR else look.albedo(a)
        index[name] = out.add_material(name, a, b, name in SHINES_A, name in SHINES_B)
    out.lamps = lamps_of(T, mats, moments)                           # first: a lamp lit in B gives its glass to B
    out.add_triangles(T, moments, kinds, np.array([index[m] for m in mats], np.uint16))

    out.places = [(name, float(x), float(y), float(z)) for (name, _, x, z, y, _) in mg.NODES.values()]
    out.streets = street_list(world)
    out.plan = plan_of(T, mats, moments, kinds, n, world)
    walkable = (kinds != dlt.OVERLAY) & (kinds != dlt.WATER) & (n[:, 1] > 0.6) & ((moments & (dlt.B if layer.upper() == "B" else dlt.A)) != 0)
    floors = Floors(T[walkable])
    gold = out.add_material("iron_gold", (0.96, 0.70, 0.26), (0.40, 0.34, 0.26), True, False)
    out.things, out.steps = things_of(gold)
    out.emblems = emblems_of()
    out.overlooks = overlooks_of()
    set_start(out, at, layer, floors)
    return out


class Floors:
    """The floors of a moment (the triangles that face up), to find the height of the ground under a point."""

    def __init__(self, T):
        self.T = T
        self.lo = T.min(axis=1)
        self.hi = T.max(axis=1)

    def under(self, x, z, y0, y1):
        """The highest floor at (x, z) between y0 and y1, or None."""
        m = np.where((self.lo[:, 0] <= x) & (self.hi[:, 0] >= x) & (self.lo[:, 2] <= z) & (self.hi[:, 2] >= z))[0]
        best = None
        for i in m:
            a, b, c = self.T[i]
            d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
            if abs(d) < 1e-9:
                continue
            u = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / d
            v = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / d
            if u >= -1e-6 and v >= -1e-6 and u + v <= 1.0 + 1e-6:
                y = u * a[1] + v * b[1] + (1.0 - u - v) * c[1]
                if y0 <= y <= y1 and (best is None or y > best):
                    best = y
        return best


def street_list(world):
    """The ways of the plan as the streets of the game: a stair is a stair; a way that is only in one moment or is a drop or a link is still a line to be walked.
    A way that the town builds on the ground follows the line it is built on (its middle bends a little: town_view.Street), every 1.5 m, at the height a body
    walks there (the ground carved to the ways); the others are the straight line between their places."""
    built = {(st.a, st.b): st for st in world.streets} if hasattr(world, "streets") else {}
    out = []
    for a, b, kind, moments, one in mg.EDGES:
        st = built.get((a, b))
        if st is not None and kind not in ("stair", "wall"):
            n = max(2, int(math.ceil(st.length / 1.5)) + 1)
            pts = []
            for k in range(n):
                (x, z), _, y = st.at(st.length * k / (n - 1))
                pts.append((x, world.way_height(x, z, y), z))
            line = np.array(pts, np.float32)
        else:
            (xa, za, ya), (xb, zb, yb) = mg.place(a), mg.place(b)
            line = np.array([(xa, ya, za), (xb, yb, zb)], np.float32)
        out.append(("%s-%s %s" % (a, b, kind), 1 if kind == "stair" else 2, 2.4, line))
    return out


LIT_IN_B = 4.0       # UNITS: metres: a lamp this near to the main ways of the plan (or the quay) is lit in the ruin too: a trail of pools (docs/DESIGN.md 6.3)


def main_path_segments():
    """The main ways of the plan as segments (x0, z0, x1, z1), and the quay."""
    segs = [(mg.place(a)[0], mg.place(a)[1], mg.place(b)[0], mg.place(b)[1]) for seq in mg.MAIN_WAYS.values() for a, b in zip(seq, seq[1:])]
    qx, qz, _ = mg.place("q")
    return segs + [(qx - 40.0, qz, qx + 30.0, qz)]


def near_main_path(x, z, segs):
    for x0, z0, x1, z1 in segs:
        dx, dz = x1 - x0, z1 - z0
        t = max(0.0, min(1.0, ((x - x0) * dx + (z - z0) * dz) / max(dx * dx + dz * dz, 1e-9)))
        if math.hypot(x - (x0 + t * dx), z - (z0 + t * dz)) < LIT_IN_B:
            return True
    return False


def lamps_of(T, mats, moments):
    """A light for each lantern of the study: its triangles are grouped by a cell of 2 m and the lamp is at the middle of the group. A lamp of A near the main path
    is lit in B as well, and its glass is given to B (`moments` is changed for it)."""
    sel = np.where(mats == "lantern")[0]
    cells = {}
    for i in sel:
        c = T[i].mean(axis=0)
        key = (int(round(c[0] / LANTERN_CELL)), int(round(c[1] / LANTERN_CELL)), int(round(c[2] / LANTERN_CELL)))
        cells.setdefault(key, []).append(i)
    segs = main_path_segments()
    lamps = []
    for key in sorted(cells):
        idx = cells[key]
        c = T[idx].mean(axis=(0, 1))
        moment = int(np.bitwise_or.reduce(moments[idx]))
        if moment == dlt.A and near_main_path(c[0], c[2], segs):
            moment = dlt.BOTH
            moments[idx] = dlt.BOTH
        lamps.append((float(c[0]), float(c[1]), float(c[2]), 14.0, (1.0, 0.80, 0.55), 18.0, 0.06, moment, 0))
    return lamps[:dlt.MAX_LAMPS - 1]


def plan_box():
    xs = [mg.place(i)[0] for i in mg.NODES]
    zs = [mg.place(i)[1] for i in mg.NODES]
    return min(xs) - 40.0, min(zs) - 40.0, max(xs) + 40.0, max(zs) + 40.0


def plan_of(T, mats, moments, kinds, n, world, cell=0.5):
    """The plan of both moments for the map of the game (M): a class for each cell, from the triangles seen from above. Approximate: a street is what is paved with `ground`, a building is
    any other solid face that looks up or sideways, a cliff is earth that is steep, water is water, and the sea is water in both moments where nothing else is and the land outside the
    wall lies under its level (the game draws the sea itself, so it has no triangle of its own here)."""
    x0, z0, x1, z1 = plan_box()
    cell = max(cell, math.ceil(max(x1 - x0, z1 - z0) / dlt.MAX_PLAN * 100.0) / 100.0)
    nx, nz = int(math.ceil((x1 - x0) / cell)), int(math.ceil((z1 - z0) / cell))
    sheets = [np.zeros((nz, nx), np.uint8), np.zeros((nz, nx), np.uint8)]
    ny = np.abs(n[:, 1])
    terrain = np.isin(mats, list(TERRAINISH)) & (kinds != dlt.OVERLAY)
    cls = np.zeros(len(T), np.uint8)
    cls[(kinds == dlt.SOLID) & (ny > 0.25)] = dlt.PLAN_BUILDING
    cls[terrain & (ny > CLIFF_NY)] = 0                                 # ground that can be walked is not drawn: the streets and the buildings are
    cls[terrain & (ny <= CLIFF_NY)] = dlt.PLAN_CLIFF
    cls[np.isin(mats, list(GROUND)) & (ny > 0.8) & (kinds != dlt.OVERLAY)] = dlt.PLAN_STREET
    cls[kinds == dlt.WATER] = dlt.PLAN_WATER
    near = (T[:, :, 0].max(axis=1) >= x0) & (T[:, :, 0].min(axis=1) <= x1) & (T[:, :, 2].max(axis=1) >= z0) & (T[:, :, 2].min(axis=1) <= z1)
    sel = np.where((cls > 0) & near)[0]
    flat = [sheet.reshape(-1) for sheet in sheets]
    P = T[sel][:, :, [0, 2]]
    small = (P.max(axis=1) - P.min(axis=1)).max(axis=1) <= 1.5 * cell
    for i in sel[~small]:                                          # a large triangle: every cell whose middle is inside it
        p = T[i][:, [0, 2]]
        lo, hi = p.min(axis=0), p.max(axis=0)
        i0, i1 = max(int((lo[0] - x0) // cell), 0), min(int((hi[0] - x0) // cell), nx - 1)
        j0, j1 = max(int((lo[1] - z0) // cell), 0), min(int((hi[1] - z0) // cell), nz - 1)
        if i1 < i0 or j1 < j0:
            continue
        gx, gz = np.meshgrid(x0 + (np.arange(i0, i1 + 1) + 0.5) * cell, z0 + (np.arange(j0, j1 + 1) + 0.5) * cell)
        d = (p[1][1] - p[2][1]) * (p[0][0] - p[2][0]) + (p[2][0] - p[1][0]) * (p[0][1] - p[2][1])
        if abs(d) < 1e-9:
            continue
        u = ((p[1][1] - p[2][1]) * (gx - p[2][0]) + (p[2][0] - p[1][0]) * (gz - p[2][1])) / d
        v = ((p[2][1] - p[0][1]) * (gx - p[2][0]) + (p[0][0] - p[2][0]) * (gz - p[2][1])) / d
        inside = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1.0 + 1e-6)
        for w, sheet in ((dlt.A, sheets[0]), (dlt.B, sheets[1])):
            if moments[i] & w:
                block = sheet[j0:j1 + 1, i0:i1 + 1]
                np.maximum(block, np.where(inside, cls[i], 0).astype(np.uint8), out=block)
    ps = P[small]                                                  # a small triangle: its corners, the middles of its edges and its middle
    pts = np.concatenate([ps, 0.5 * (ps + np.roll(ps, 1, axis=1)), ps.mean(axis=1, keepdims=True)], axis=1)
    ci = np.floor((pts[:, :, 0] - x0) / cell).astype(np.int64)
    cj = np.floor((pts[:, :, 1] - z0) / cell).astype(np.int64)
    ok = (ci >= 0) & (ci < nx) & (cj >= 0) & (cj < nz)
    index = cj * nx + ci
    klass = np.broadcast_to(cls[sel[small]][:, None], index.shape)
    mom = np.broadcast_to(moments[sel[small]][:, None], index.shape)
    for w, f in ((dlt.A, flat[0]), (dlt.B, flat[1])):
        m = ok & ((mom & w) != 0)
        np.maximum.at(f, index[m], klass[m].astype(np.uint8))
    step = 4                                                                     # the sea: south of the town only, decided for blocks of 4 x 4 cells (2 m)
    for j in range(0, nz, step):
        cz = z0 + (j + step / 2.0) * cell
        if cz > -40.0:
            break
        for i in range(0, nx, step):
            cx = x0 + (i + step / 2.0) * cell
            if tv.inside_wall(cx, cz, 0.0) or world.terrain.y(cx, cz) >= tv.SEA_Y - 0.1:
                continue
            for sheet in sheets:
                block = sheet[j:j + step, i:i + step]
                block[block == 0] = dlt.PLAN_WATER
    return cell, x0, z0, nx, nz, sheets[0], sheets[1]


def yaw_toward(at):
    """The yaw (0 looks along +z, + turns to +x) from the place `at` toward the way that leaves it: the first way of the plan that starts or ends there."""
    x, z, _ = mg.place(at)
    for a, b, *_ in mg.EDGES:
        other = b if a == at else a if b == at else None
        if other is not None:
            ox, oz, _ = mg.place(other)
            return math.atan2(ox - x, oz - z)
    return 0.0


def stand_at(floors, x, z, y):
    """Where a body can stand near the place (x, z) of the plan at its level y: the plan says the middle of a square, and a fountain may stand there. The point itself if there is a floor within
    0.4 m of the level with room over it, else the nearest of rings round it (1.5, 3 and 4.5 m), else the level itself."""
    for radius in (0.0, 1.5, 3.0, 4.5):
        for k in range(1 if radius == 0.0 else 8):
            px, pz = x + radius * math.cos(k * math.pi / 4.0), z + radius * math.sin(k * math.pi / 4.0)
            h = floors.under(px, pz, y - 0.4, y + 0.4)
            if h is not None and floors.under(px, pz, h + 0.35, h + 2.0) is None:       # and nothing over it that a body would stand in (a basin rim, a table, a low roof)
                return px, h, pz
    return x, y, z


# the first frame (docs/DESIGN.md 10.6): on the quay south-east of the sea gate, where the line to the lamps of the mast passes east of the gate block and clears the sea wall and the houses
# of the lower town in both moments (tests/test_firstminute.cpp casts the rays), and the winch, the arch and the lamps are in one picture
SPAWN = (20.0, -78.0, -0.60, 0.31)      # x, z, yaw (0 looks north, + toward the east), pitch (+ up)


def things_of(gold):
    """The things that the game plays and the steps of the main path: the sea gate (T3). Its portcullis is shut in both moments (state 0) and raised into the slot over the arch when open
    (state 1); the handle is the winch on the quay."""
    gx, gz = tv.SEA_GATE
    wx, wz = tv.WINCH
    floor = tv.QUAY_Y
    shut = (0, dlt.BOTH, gold, (gx, (floor - 0.7) / 2.0, gz), (2.2, (-0.7 - floor) / 2.0 + 0.05, 0.12), 0.0)
    raised = (1, dlt.BOTH, gold, (gx, -0.3, gz), (2.2, 0.35, 0.12), 0.0)
    handle = (wx, floor + 1.1, wz)
    return [("sea gate", "open", handle, [shut, raised])], [("sea gate", dlt.STEP_THING, handle)]


KEEPERS_OF_LAMPS = (("sphere", "gate warden", 0), ("column", "watch captain", 1), ("box", "lockmaster", 2))   # west, north, east (docs/DESIGN.md 10.5): the bell is the keeper's, not built


def emblems_of():
    """The three lamps of the signal mast, on the yard of the mast of landmarks.tower_rock: dark until the bell named (no such thing yet: they stay dark)."""
    x, z, y0 = tv.TOWER
    y = y0 + tv.lm.MAST_LAMP_Y
    return [(glyph, bell, x + dx, y, z, 3.0, shape) for (glyph, bell, shape), dx in zip(KEEPERS_OF_LAMPS, (-tv.lm.MAST_YARD, 0.0, tv.lm.MAST_YARD))]


def overlooks_of():
    """The reveals of the plan and its views: standing there shows the map round them (docs/DESIGN.md 10.4)."""
    out = []
    for where, *_ in mg.VISTAS:
        x, z, y = mg.place(where)
        out.append((mg.NODES[where][0], float(x), float(y) + 1.0, float(z), 60.0))
    for key, (name, _, x, z, y, kind) in mg.NODES.items():
        if kind == "view" and key not in [v[0] for v in mg.VISTAS]:
            out.append((name, float(x), float(y) + 1.0, float(z), 35.0))
    return out[:dlt.MAX_OVERLOOKS - 1]


def set_start(out, at, layer, floors):
    if at is None:
        x, z, out.yaw, out.pitch = SPAWN
        y = floors.under(x, z, tv.QUAY_Y - 0.5, tv.QUAY_Y + 0.5)
        if y is None:
            raise dlt.DltError("the start of the first frame (%.1f, %.1f) has no floor on the quay" % (x, z))
    else:
        if at not in mg.NODES:
            raise dlt.DltError("no such place: %s (the places of the plan: %s)" % (at, " ".join(mg.NODES)))
        px, pz, py = mg.place(at)
        x, y, z = stand_at(floors, px, pz, py)
        out.yaw, out.pitch = yaw_toward(at), 0.12
    out.spawn = (float(x), float(y) + 0.05, float(z))
    out.start = 1 if layer.upper() == "B" else 0
