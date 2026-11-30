"""town_view.py - the plan of the whole map built as a town in volumes and drawn in flat colour and ink (docs/DESIGN.md 6.12 and 7.16): the streets of tools/layout/study/map_graph.py, the ground
inside the wall as terraces with walls of stone, the ways as paved slabs and stairs as solids, the houses along them and between them in the language of their district (STYLE: walls, roofs,
height, ground, banner), the wall, the Rock and its gorge, the landmarks, the harbour (quay, pier, boats and their wrecks, mole, lighthouse), and the ground outside the wall to the horizon (the
hills, the banks of the bay, the trees), in A and in B, drawn by render3d.py. It is a study: not the game and not the model of the town (tools/layout/city_model.py), with the coordinates of the
plan (x east, z north, y up; metres), so that what is judged here is the shape of the map and the look of its places before anything is modelled.

A house near the camera has the whole front of a house of house_study.py (about 3,000 to 5,000 triangles); the others are a box, a roof and rows of windows (about 100). What a house is in B is
one of three: whole (shutters hanging, a vine), its roof fallen in at one place, or its top storey gone (the storey is a part of A only, and B has its stumps and its heap).

    python tools/layout/study/town_view.py [--out DIR] [--ss 1|2] [VIEW ...]      the views (overview, quay, harbour, market, walk) in A and in B (about 1 minute each at --ss 1)
    python tools/layout/study/town_view.py --stats                               only the numbers of the scene (about 30 s for each view)
    python tools/layout/study/town_view.py --check                               builds the scene of each view and holds it to its checks: a way or a stair over nothing, a house on
                                                                                 a base of more than 2.2 m or buried more than 2.6 m, houses on one another or on the Rock, the edge
                                                                                 of the ground in view, the eye in a wall (exit code 1 when one fails)
"""
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import house_study as hs  # noqa: E402
import map_graph as mg  # noqa: E402
from render3d import Cam, Scene, render, save  # noqa: E402

h01 = hs.h01
PAL = dict(hs.PAL)
PAL.update({"plaster_g": (0.80, 0.80, 0.66), "plaster_w": (0.92, 0.86, 0.76), "plaster_b": (0.86, 0.62, 0.36), "plaster_p": (0.90, 0.66, 0.58), "brick": (0.64, 0.34, 0.26),
            "water": (0.46, 0.62, 0.72), "silt": (0.56, 0.52, 0.44), "stone_wall": (0.78, 0.69, 0.58), "grass": (0.50, 0.56, 0.34)})
KINDS = dict(hs.KINDS)
KINDS.update({"plaster_g": "plaster", "plaster_w": "plaster", "plaster_b": "plaster", "plaster_p": "plaster", "brick": "stone", "stone_wall": "stone", "grass": "plaster", "hill": "plaster"})
PAL.update({"plaster_sand": (0.93, 0.83, 0.64), "plaster_teal": (0.56, 0.74, 0.72), "plaster_ochre": (0.90, 0.68, 0.30), "plaster_pink": (0.93, 0.62, 0.60),
            "plaster_blue": (0.62, 0.72, 0.88), "plaster_terra": (0.86, 0.50, 0.36), "plaster_pale": (0.95, 0.92, 0.84), "plaster_grey": (0.76, 0.78, 0.74),
            "plaster_brick": (0.66, 0.40, 0.32), "slate": (0.36, 0.40, 0.48), "slate_far": (0.42, 0.45, 0.52), "roof_dark": (0.52, 0.26, 0.22),
            "terr_sf": (0.72, 0.64, 0.52), "terr_w": (0.52, 0.60, 0.34), "terr_e": (0.60, 0.50, 0.40), "terr_n": (0.80, 0.76, 0.68), "terr_r": (0.78, 0.72, 0.62),
            "rock": (0.60, 0.54, 0.50), "rock_dark": (0.48, 0.42, 0.40), "sand": (0.84, 0.76, 0.58), "scrub": (0.45, 0.50, 0.30), "pine": (0.22, 0.38, 0.28),
            "boat_hull": (0.46, 0.30, 0.20), "boat_blue": (0.28, 0.44, 0.62), "boat_white": (0.90, 0.90, 0.86), "boat_red": (0.70, 0.26, 0.22), "sail": (0.94, 0.88, 0.74),
            "banner_sf": (0.26, 0.40, 0.62), "banner_w": (0.30, 0.52, 0.34), "banner_e": (0.78, 0.50, 0.20), "banner_n": (0.52, 0.34, 0.62), "banner_r": (0.76, 0.24, 0.20)})
KINDS.update({k: "plaster" for k in ("plaster_sand", "plaster_teal", "plaster_ochre", "plaster_pink", "plaster_blue", "plaster_terra", "plaster_pale", "plaster_grey", "plaster_brick",
                                     "terr_sf", "terr_w", "terr_e", "terr_n", "terr_r", "sand", "scrub", "pine")})
KINDS.update({"slate": "tile", "slate_far": "tile", "roof_dark": "tile", "rock": "stone", "rock_dark": "stone"})
PLASTERS = ("plaster_m", "plaster_l", "plaster_r", "plaster_g", "plaster_w", "plaster_b", "plaster_p")
SHUTTERS = ("shutter_blue", "shutter_green", "shutter_red")

# The language of each district (docs/DESIGN.md 7.16): what its houses are made of, how tall they are, what is on their roofs and what stands at their doors. A reader who is
# put down anywhere in the town should know which district it is from the walls, the roofs and the ground alone.
STYLE = {
    "SF": dict(plasters=("plaster_sand", "plaster_teal", "plaster_ochre", "plaster_pink", "plaster_blue"), shutters=("shutter_blue", "shutter_red", "shutter_green"),
               roof="roof", roof2="roof2", roof_far="roof_far", floors=(3, 4), flat=0.04, pitch=(0.40, 0.55), shop=0.34, balcony=0.12, pergola=0.0, vine=0.1, terr="terr_sf", banner="banner_sf"),
    "W": dict(plasters=("plaster_terra", "plaster_r", "plaster_l", "plaster_m", "plaster_pink"), shutters=("shutter_green", "shutter_green", "shutter_blue"),
              roof="roof", roof2="roof2", roof_far="roof_far", floors=(2, 3), flat=0.34, pitch=(0.34, 0.48), shop=0.12, balcony=0.40, pergola=0.85, vine=0.7, terr="terr_w", banner="banner_w"),
    "E": dict(plasters=("plaster_brick", "plaster_g", "plaster_brick", "plaster_b"), shutters=("shutter_red", "shutter_green", "shutter_blue"),
              roof="roof_dark", roof2="roof_dark", roof_far="roof_dark", floors=(2, 3), flat=0.0, pitch=(0.26, 0.36), shop=0.10, balcony=0.06, pergola=0.0, vine=0.2, terr="terr_e", banner="banner_e"),
    "N": dict(plasters=("plaster_pale", "plaster_w", "plaster_grey", "plaster_pale", "plaster_sand"), shutters=("shutter_blue", "shutter_blue", "shutter_green"),
              roof="slate", roof2="slate", roof_far="slate_far", floors=(3, 5), flat=0.55, pitch=(0.50, 0.68), shop=0.16, balcony=0.30, pergola=0.7, vine=0.4, terr="terr_n", banner="banner_n"),
    "R": dict(plasters=("plaster_pale",), shutters=("shutter_blue",), roof="slate", roof2="slate", roof_far="slate_far", floors=(2, 3), flat=0.0, pitch=(0.5, 0.6), shop=0.0,
              balcony=0.0, pergola=0.0, vine=0.0, terr="terr_r", banner="banner_r"),
}
WALL = [(0, -62), (30, -63), (60, -50), (88, -22), (96, 12), (88, 38), (62, 58), (30, 64), (-20, 65), (-52, 58), (-74, 38), (-88, 10), (-88, -30), (-58, -56)]
LOCKS = ["l1", "l2", "l3", "l4"]
CELL = 1.5           # the cells of the ground inside the wall
LANES = False        # the generated lanes of make_lanes: off (a lane that goes nowhere is worse than none); the houses make their own alleys
SEA_Y = -7.3         # the water
QUAY_Y = -6.0        # the paving of the quay, 1.3 m over the water
STEP = 1.75          # the height of a terrace step of the ground inside the wall (a wall of 1.75 m or two of them: 3.5 m)


# ------------------------------------------------------------------------------------------------------------------------------------- the plan as geometry
def inside_wall(x, z, margin=0.0):
    n = len(WALL)
    inside = False
    for i in range(n):
        (x0, z0), (x1, z1) = WALL[i], WALL[(i + 1) % n]
        if (z0 > z) != (z1 > z) and x < (x1 - x0) * (z - z0) / (z1 - z0 + 1e-12) + x0:
            inside = not inside
    if inside and margin > 0:
        for i in range(n):
            if seg_dist(x, z, WALL[i], WALL[(i + 1) % n]) < margin:
                return False
    return inside


def seg_dist(px, pz, a, b):
    vx, vz = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((px - a[0]) * vx + (pz - a[1]) * vz) / (vx * vx + vz * vz + 1e-12)))
    return math.hypot(px - (a[0] + t * vx), pz - (a[1] + t * vz))


class Street:
    """One way of the plan as a line on the ground: its points, its half width and how the ground along it is made."""

    def __init__(self, a, b, kind, moments):
        self.a, self.b, self.kind, self.moments = a, b, kind, moments
        xa, za, ya = mg.place(a)
        xb, zb, yb = mg.place(b)
        self.ya, self.yb = ya, yb
        # a way eases onto a square: the first and the last 7 m of it that meet a square are level with it
        self.flat_a = 7.0 if mg.NODES[a][5] == "hub" and mg.NODES[a][1] != "R" and kind not in ("stair", "wall") else 0.0
        self.flat_b = 7.0 if mg.NODES[b][5] == "hub" and mg.NODES[b][1] != "R" and kind not in ("stair", "wall") else 0.0
        mx, mz = (xa + xb) / 2.0, (za + zb) / 2.0
        L = math.hypot(xb - xa, zb - za)
        wobble = 0.0 if kind in ("stair", "wall", "link", "lift") else min(3.0, 0.12 * L) * (h01(len(a), xa, zb) - 0.5) * 2.0
        nx, nz = -(zb - za) / (L + 1e-9), (xb - xa) / (L + 1e-9)
        self.pts = [(xa, za), (mx + nx * wobble, mz + nz * wobble), (xb, zb)]
        self.hw = {"walk": 1.9, "gate": 1.9, "stair": 1.6, "wall": 1.3, "link": 1.5, "bonly": 1.6, "aonly": 1.4}.get(kind, 1.5)
        self.cum = [0.0]
        for p, q in zip(self.pts, self.pts[1:]):
            self.cum.append(self.cum[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
        self.length = self.cum[-1]
        self.fa = min(self.flat_a, 0.4 * self.length)
        self.fb = min(self.flat_b, 0.4 * self.length)

    def height(self, s):
        """The height of the way at the distance s along it."""
        lo, hi = self.fa, self.length - self.fb
        if hi - lo < 1e-6:
            return self.ya
        t = min(1.0, max(0.0, (s - lo) / (hi - lo)))
        if self.fa > 0.0 or self.fb > 0.0:
            t = t * t * (3.0 - 2.0 * t) if (self.fa > 0.0 and self.fb > 0.0) else t
        return self.ya + (self.yb - self.ya) * t

    def at(self, s):
        """Point, tangent and height at the distance s along the way."""
        s = max(0.0, min(self.length, s))
        for i in range(2):
            if s <= self.cum[i + 1] + 1e-9:
                p, q = self.pts[i], self.pts[i + 1]
                seg = self.cum[i + 1] - self.cum[i]
                t = (s - self.cum[i]) / (seg + 1e-9)
                tx, tz = (q[0] - p[0]) / (seg + 1e-9), (q[1] - p[1]) / (seg + 1e-9)
                y = self.height(s)
                return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), (tx, tz), y
        return self.pts[-1], (0.0, 1.0), self.yb

    def dist(self, x, z):
        """The distance of (x, z) from the way, the height of the way at the nearest place and the distance along the way there."""
        best = (1e9, 0.0, 0.0)
        for i in range(2):
            p, q = self.pts[i], self.pts[i + 1]
            vx, vz = q[0] - p[0], q[1] - p[1]
            L2 = vx * vx + vz * vz + 1e-12
            t = max(0.0, min(1.0, ((x - p[0]) * vx + (z - p[1]) * vz) / L2))
            d = math.hypot(x - (p[0] + t * vx), z - (p[1] + t * vz))
            if d < best[0]:
                s = self.cum[i] + t * (self.cum[i + 1] - self.cum[i])
                best = (d, self.height(s), s)
        return best


def make_streets():
    out = []
    for a, b, kind, moments, one in mg.EDGES:
        if kind in ("roof", "drop"):
            continue
        if kind in ("lift", "aonly", "bonly", "link"):
            continue
        xa, za, _ = mg.place(a)
        xb, zb, _ = mg.place(b)
        if math.hypot(xb - xa, zb - za) < 1.0:
            continue                      # a stair inside a tower: it has no place on the ground
        out.append(Street(a, b, kind, moments))
    return out + (make_lanes(out) if LANES else [])


class Lane(Street):
    """A lane of the town that the plan does not list (docs/DESIGN.md 7.16: the lanes between the ways): a straight line between two points, a walk or, where it climbs more than 0.28, a stair."""

    def __init__(self, p0, y0, p1, y1):
        self.a = self.b = None
        self.moments = "AB"
        self.lane = True
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        self.kind = "stair" if abs(y1 - y0) / max(L, 1e-6) > 0.28 else "walk"
        self.ya, self.yb = y0, y1
        self.pts = [p0, ((p0[0] + p1[0]) / 2.0, (p0[1] + p1[1]) / 2.0), p1]
        self.hw = 1.15
        self.cum = [0.0, L / 2.0, L]
        self.length = L
        self.flat_a = self.flat_b = 0.0
        self.fa = self.fb = 0.0


def make_lanes(main):
    """The lanes between the ways: rings round the Rock and the streets that join them, cut where a house of the plan, the Rock, a square, a lock or a landmark stands, and joined to a
    way of the plan where they end near it."""
    g = Ground(main)
    keep = [s_ for s_ in main if s_.kind != "wall"]
    hubs = [(v[2], v[3]) for v in mg.NODES.values() if v[5] == "hub" and v[1] != "R"]
    free = [(22.0, 40.0, 17.0), (40.0, 38.0, 6.0), (-52.0, 17.0, 6.0), (84.0, 26.0, 9.0), (14.0, 86.0, 8.0), (6.0, 79.0, 8.0)]

    def snap(p):
        best = (1e9, None, 0.0)
        for st in keep:
            d, y, sp = st.dist(p[0], p[1])
            if d < best[0]:
                best = (d, st, sp)
        d, st, sp = best
        if d < 5.5 and st is not None:
            q, _, y = st.at(sp)
            return q, y, True
        return p, round(g.hill(p[0], p[1]) * 4.0) / 4.0, False

    def point(R, a):
        return (R * 1.08 * math.cos(a), R * 0.94 * math.sin(a))

    def usable(p):
        if not inside_wall(p[0], p[1], 6.0) or math.hypot(p[0], p[1]) < 33.0 or p[1] < -55.0:
            return False
        if any(math.hypot(p[0] - hx, p[1] - hz) < 9.0 for hx, hz in hubs):
            return False
        if any(math.hypot(p[0] - fx, p[1] - fz) < fr for fx, fz, fr in free):
            return False
        return not any(math.hypot(p[0] - mg.NODES[i][2], p[1] - mg.NODES[i][3]) < 11.0 for i in LOCKS)

    out = []
    rings = (37.0, 49.0, 61.0, 73.0, 85.0)
    for ri, R in enumerate(rings):
        n = max(8, int(2 * math.pi * R / 11.0))
        for k in range(n):
            a0 = 2 * math.pi * k / n + 0.31 * ri
            a1 = 2 * math.pi * (k + 1) / n + 0.31 * ri
            if h01(ri, k, 11) < 0.12:
                continue                                        # a gap in the ring: not every lane is closed
            out.append((point(R, a0), point(R, a1)))
        if ri + 1 < len(rings):
            n2 = max(6, int(2 * math.pi * R / 26.0))
            for k in range(n2):
                a = 2 * math.pi * k / n2 + 0.31 * ri + 0.2 * h01(ri, k, 12)
                out.append((point(R, a), point(rings[ri + 1], a + 0.06 * (h01(ri, k, 13) - 0.5))))
    lanes = []
    for (p0, p1) in out:
        if not (usable(p0) and usable(p1)):
            continue
        ok = True
        for t in np.linspace(0.12, 0.88, 7):
            x, z = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            if any(st.dist(x, z)[0] < st.hw + 2.2 for st in keep) or not usable((x, z)):
                ok = False
                break
        if not ok:
            continue
        q0, y0, s0 = snap(p0)
        q1, y1, s1 = snap(p1)
        if math.hypot(q1[0] - q0[0], q1[1] - q0[1]) < 5.0:
            continue
        lanes.append(Lane(q0, y0, q1, y1))
    return lanes


# ------------------------------------------------------------------------------------------------------------------------------------- the ground
class Ground:
    """The height of the ground: the hills of the plan (a weighted mean of the heights of its places and of a ring of hills), the street cut into it along each way, the gorge and
    the Rock, the basins of the locks and the sea; flattened under each house."""

    def __init__(self, streets):
        self.streets = [s for s in streets if s.kind != "wall"]
        self.nodes = np.array([(v[2], v[3], v[4]) for v in mg.NODES.values()], float)
        ring = []
        for k in range(24):
            a = 2 * math.pi * k / 24
            x, z = 130 * math.cos(a), 125 * math.sin(a)
            y = -6.0 if z < -60 else (4.0 + 0.08 * max(0.0, z) + 0.10 * max(0.0, x - 40) if x > -30 else 12.0 + 0.1 * max(0.0, z))
            ring.append((x, z, y))
        self.ctrl = np.vstack([self.nodes, np.array(ring, float)])
        self.lots = []          # (centre x, z, half extent, base y)
        self.hubs = [(v[2], v[3], v[4]) for v in mg.NODES.values() if v[5] == "hub" and v[1] != "R"]

    def hill(self, x, z):
        d2 = (self.ctrl[:, 0] - x) ** 2 + (self.ctrl[:, 1] - z) ** 2 + 9.0
        w = 1.0 / d2 ** 1.25
        return float((w * self.ctrl[:, 2]).sum() / w.sum())

    def y(self, x, z):
        """The smooth ground of the plan (before the terraces): the hills, the way cut into them, the squares."""
        y0 = self.hill(x, z)
        best = (1e9, 0.0)
        for st in self.streets:
            d, ys, _ = st.dist(x, z)
            if d < best[0]:
                best = (d, ys)
        d, ys = best
        if d < 30:
            t = min(1.0, max(0.0, (d - 2.2) / 9.0))
            t = t * t * (3.0 - 2.0 * t)
            y0 = ys + (y0 - ys) * t
        for (hx, hz, hy) in self.hubs:                       # a square is flat
            d = math.hypot(x - hx, z - hz)
            if d < 13.0:
                t = min(1.0, max(0.0, (d - 7.0) / 6.0))
                y0 = hy + (y0 - hy) * t * t * (3.0 - 2.0 * t)
        return y0


# ------------------------------------------------------------------------------------------------------------------------------------- houses
def place(S, mark, F, fwd, base_y, w):
    """Puts what was built since `mark` in a frame with the front wall on z = 0, x from 0 to w, y from 0 at the place F (x, z) facing fwd, base_y high."""
    rx, rz = fwd[1], -fwd[0]
    for i in range(mark, len(S.tris)):
        T = S.tris[i]
        X = T[:, 0] - w / 2.0
        Z = T[:, 2]
        S.tris[i] = np.stack([F[0] + X * rx + Z * fwd[0], base_y + T[:, 1], F[1] + X * rz + Z * fwd[1]], axis=1)


def set_world(S, mark, world):
    for i in range(mark, len(S.tris)):
        if S.worlds[i] == "both":
            S.worlds[i] = world


def stone_band(S, x0, x1, y, zf=0.0):
    S.prism_x([(zf - 0.15, y - 0.10), (zf - 0.15, y), (zf - 0.09, y + 0.08), (zf, y + 0.10), (zf, y - 0.10)], x0, x1, "stone")


def house_near(S, w, d, nf, seed, damage, lit_chance, flat, style=None):
    """A house in the language of house_study.py, in its own frame (front wall on z = 0, x 0..w, y 0 at the door sill). damage: 0 whole, 1 roof fallen in at one place, 2 top storey gone in B."""
    hs.S = S
    rnd = lambda *k: h01(seed, *k)
    st = style or STYLE["SF"]
    mat = st["plasters"][int(rnd(1) * len(st["plasters"])) % len(st["plasters"])]
    shut = st["shutters"][int(rnd(2) * len(st["shutters"])) % len(st["shutters"])]
    shut2 = st["shutters"][(int(rnd(3) * len(st["shutters"])) + 1) % len(st["shutters"])]
    fh = [3.5] + [3.2] * (nf - 1)
    ys = np.cumsum([0.0] + fh)
    H = float(ys[-1])
    ncol = max(1, int(round(w / 2.7)))
    cw = w / ncol
    door = int(rnd(4) * ncol) % ncol
    shop = rnd(5) < st["shop"] and ncol >= 2 and (door + 1) % ncol != door
    cols = []
    for i in range(ncol):
        cx = (i + 0.5) * cw
        ops = []
        for f in range(nf):
            yb = float(ys[f])
            if f == 0:
                if i == door:
                    ops.append({"kind": "arch", "y0": 0.0, "spring": 1.85, "r": 0.55})
                elif shop and i == (door + 1) % ncol:
                    ops.append({"kind": "rect", "y0": 0.75, "y1": 2.45})
                else:
                    ops.append({"kind": "rect", "y0": 1.05, "y1": 2.55})
            else:
                ops.append({"kind": "rect", "y0": yb + 0.85, "y1": yb + 2.3})
        cols.append({"cx": cx, "w": 1.1 if i == door else (min(cw - 0.9, 1.9) if shop and i == (door + 1) % ncol else 0.95), "ops": ops})
    lowest = nf - 1 if (damage == 2 and nf >= 2) else nf
    first = S.mark()
    hs.wall(0.0, w, 0.0, H, cols, mat, zf=0.0)
    S.box(0.0, w, 0.0, H, 0.5, d, mat)                                   # the body behind the front wall
    S.box(0.0, w + 0.05, 0.0, 0.34, -0.08, 0.5, "stone_dark")            # the plinth
    for f in range(1, nf):
        stone_band(S, 0.0, w, float(ys[f]) - 0.05)
    S.prism_x([(-0.36, H - 0.04), (-0.36, H + 0.08), (-0.24, H + 0.20), (0.10, H + 0.24), (0.10, H - 0.04)], 0.0, w, "stone")   # the cornice
    for i, c in enumerate(cols):
        cx = c["cx"]
        for f in range(nf):
            yb = float(ys[f])
            if f == 0 and i == door:
                hs.voussoirs(cx, 1.85, 0.55, 0.0)
                S.box(cx - 0.50, cx + 0.50, 0.0, 1.85, 0.30, 0.38, "door")
                S.box(cx - 0.62, cx + 0.62, 0.0, 0.16, -0.45, 0.0, "stone")
                continue
            if f == 0 and shop and i == (door + 1) % ncol:
                hs.window_set(cx, 0.75, 2.45, c["w"], 0.0, shut2, lit=False, shut=None)
                S.box(cx - c["w"] / 2 - 0.3, cx + c["w"] / 2 + 0.3, 2.2, 2.34, -1.3, 0.0, ("cloth_red", "cloth_blue", "cloth_ochre")[int(rnd(6) * 3) % 3])
                for sx in (-1, 1):
                    S.box(cx + sx * (c["w"] / 2 + 0.25) - 0.04, cx + sx * (c["w"] / 2 + 0.25) + 0.04, 0.0, 2.25, -1.3, -1.22, "wood")
                S.box(cx - c["w"] / 2, cx + c["w"] / 2, 0.0, 0.8, -0.5, -0.1, "wood")
                continue
            sill, top = (1.05, 2.55) if f == 0 else (yb + 0.85, yb + 2.3)
            mode = ("open", "closed", "hang")[int(rnd(10, i, f) * 3) % 3] if rnd(11, i, f) < 0.8 else "open"
            hs.window_set(cx, sill, top, c["w"], 0.0, shut if (i + f) % 2 == 0 else shut2, lit=rnd(12, i, f) < lit_chance, shut=mode)
    if nf >= 2 and rnd(7) < st["balcony"] and ncol >= 2:                             # a balcony on the first floor, over the door
        cx = cols[door]["cx"]
        yb = float(ys[1])
        S.box(cx - 0.95, cx + 0.95, yb - 0.18, yb - 0.02, -0.95, 0.05, "stone")
        hs.balcony_rail(cx, 0.9, yb - 0.02, 0.95, 0.0)
    for k in range(int(rnd(8) * 3)):                                          # pots, a crate, a barrel at the door
        x = cols[door]["cx"] + (-1.1 if k % 2 == 0 else 1.1) * (1 + 0.2 * k)
        if 0.3 < x < w - 0.3:
            hs.pot_plant(x, -0.3, 0.0)
    if rnd(9) < 0.3:
        hs.crate(w - 0.7, -0.6, 0.55)
    # the roof: a flat one with a terrace and a pergola, or a gable along the street
    roof_first = S.mark()
    if flat:
        S.box(0.0, w, H + 0.2, H + 0.32, -0.2, d, "stone")
        S.box(0.0, w, H + 0.32, H + 1.0, -0.2, -0.06, mat)
        S.box(0.0, w, H + 0.32, H + 1.0, d - 0.14, d, mat)
        S.box(0.0, 0.14, H + 0.32, H + 1.0, -0.2, d, mat)
        S.box(w - 0.14, w, H + 0.32, H + 1.0, -0.2, d, mat)
        if rnd(13) < st["pergola"]:
            px0, px1, pz0, pz1 = 0.5, w - 0.5, 0.6, min(d - 0.6, 3.6)
            for xx in np.linspace(px0, px1, max(2, int(w / 2.2) + 1)):
                for zz in (pz0, pz1):
                    S.box(xx - 0.07, xx + 0.07, H + 0.32, H + 2.6, zz - 0.07, zz + 0.07, "wood")
            for zz in np.linspace(pz0, pz1, 5):
                S.box(px0 - 0.1, px1 + 0.1, H + 2.58, H + 2.66, zz - 0.05, zz + 0.05, "wood")
            for xx in np.arange(px0, px1, 0.45):
                S.box(xx - 0.03, xx + 0.03, H + 2.66, H + 2.72, pz0 - 0.1, pz1 + 0.1, "wood")
    else:
        pitch = st["pitch"][0] + (st["pitch"][1] - st["pitch"][0]) * rnd(14)
        zr = d / 2.0
        yE = H + 0.05
        yR = yE + (zr + 0.45) * pitch
        S.prism_x([(0.0, H), (zr, yR - 0.14), (d, H)], 0.0, w, mat)                                                    # the gable ends
        hs.roof_gable(-0.25, w + 0.25, -0.45, yE, zr, yR, st["roof"], rows=True)
        S.prism_x([(zr, yR), (d + 0.45, yE), (d + 0.45, yE - 0.13), (zr, yR - 0.13)], -0.25, w + 0.25, st["roof2"])
        if rnd(15) < 0.6:
            hs.chimney(0.5 + (w - 1.0) * rnd(16), zr + 0.9, yR - 1.2, yR + 0.9)
        if damage == 1:
            # in B the front slope has fallen in at one place: take the front roof out of B and put it back with a gap
            set_world(S, roof_first, "A")
            gx = 0.3 + (w - 1.6) * rnd(17)
            hs.roof_gable(-0.25, w + 0.25, -0.45, yE, zr, yR, st["roof"], rows=True, gap=(gx, gx + 1.3 + 0.8 * rnd(18)), world="B")
            S.box(gx, gx + 1.3, H - 0.3, H + 0.08, 0.7, 2.6, "debris", "B")
    if damage == 2 and nf >= 2:
        # the top storey and the roof are of A; in B the storey under it ends in stumps of wall and a slab, and what fell is a heap in the street
        set_world(S, roof_first, "A")
        # (the openings of the top storey are the ones that were built last: they are of A too)
        hl = float(ys[nf - 1])
        S.box(0.0, w, hl, hl + 0.16, 0.0, d, "stone_dark", "B")
        for k in range(int(w / 0.9)):
            x0 = k * 0.9 + 0.05
            hh = 0.3 + 1.7 * h01(seed, k, 31) * (1.0 if k % 3 else 0.35)
            S.box(x0, min(w, x0 + 0.85), hl + 0.16, hl + 0.16 + hh, 0.0, 0.5, mat, "B")
        S.box(0.0, w, hl + 0.16, hl + 0.2 + 0.4 * h01(seed, 32), d - 0.4, d, mat, "B")
        for k in range(5):
            x = (w - 1.0) * h01(seed, k, 33) + 0.3
            S.box(x, x + 0.5 + 0.6 * h01(seed, k, 34), 0.0, 0.3 + 0.5 * h01(seed, k, 35), -1.2 - 0.6 * h01(seed, k, 36), -0.3, "debris", "B")
        set_world(S, first + 0, "both")
    if (damage != 2 or nf < 2) and rnd(20) < st["vine"]:
        # a vine on the front in B and a weedy step
        hx = 0.4 + (w - 0.8) * rnd(19)
        hs.vine([(hx, 0.2), (hx + 0.1, 1.6), (hx - 0.1, 3.2), (hx + 0.1, min(H - 0.4, 4.6))], 0.0, int(seed * 7) % 97, 0.05, 1.0)
    return H


def far_house(S, w, d, nf, seed, damage, lit_chance, flat, style=None):
    """A house at a distance: the box, the roof and rows of windows."""
    rnd = lambda *k: h01(seed, *k)
    st = style or STYLE["SF"]
    mat = st["plasters"][int(rnd(1) * len(st["plasters"])) % len(st["plasters"])]
    fh = [3.5] + [3.2] * (nf - 1)
    H = float(sum(fh))
    topH = H - (3.2 if (damage == 2 and nf >= 2) else 0.0)
    S.box(0.0, w, 0.0, topH, 0.0, d, mat)
    first = S.mark()
    top = S.mark()
    if damage == 2 and nf >= 2:
        S.box(0.0, w, topH, H, 0.0, d, mat)
        set_world(S, top, "A")
        S.box(0.0, w, topH, topH + 0.15, 0.0, d, "stone_dark", "B")
        for k in range(int(w / 1.2)):
            S.box(k * 1.2, min(w, k * 1.2 + 1.0), topH + 0.15, topH + 0.15 + 0.3 + 0.9 * h01(seed, k, 5), 0.0, 0.4, mat, "B")
    S.box(-0.05, w + 0.05, H - 0.35, H - 0.2, -0.12, d + 0.05, "stone")
    for f in range(nf):
        yb = (3.5 + 3.2 * (f - 1)) if f > 0 else 1.0
        sill = 1.1 if f == 0 else yb + 0.55
        for k in range(max(1, int(round(w / 2.4)))):
            cx = (k + 0.5) * w / max(1, int(round(w / 2.4)))
            lit = h01(seed, k, f, 7) < lit_chance
            quad = ((cx - 0.45, sill, -0.02), (cx + 0.45, sill, -0.02), (cx + 0.45, sill + 1.35, -0.02), (cx - 0.45, sill + 1.35, -0.02))
            wm = len(S.tris)
            S.quad(*quad, "glass_lit" if lit else "glass", "A" if lit else "both")
            if lit:
                S.quad(*quad, "glass", "B")
            if damage == 2 and nf >= 2 and f == nf - 1:
                set_world(S, wm, "A")
    if flat:
        S.box(-0.05, w + 0.05, H, H + 0.7, -0.1, d + 0.1, mat)
        if damage == 2 and nf >= 2:
            pass
    else:
        zr = d / 2.0
        yR = H + 0.1 + (zr + 0.4) * 0.5
        rm = S.mark()
        S.prism_x([(-0.4, H), (zr, yR), (d + 0.4, H)], -0.25, w + 0.25, st["roof_far"])
        if damage == 2 and nf >= 2:
            set_world(S, rm, "A")
        elif damage == 1:
            set_world(S, rm, "A")
            gx = 0.2 + (w - 1.4) * h01(seed, 3)
            S.prism_x([(-0.4, H), (zr, yR), (d + 0.4, H)], -0.25, gx, st["roof_far"], "B")
            S.prism_x([(-0.4, H), (zr, yR), (d + 0.4, H)], gx + 1.4, w + 0.25, st["roof_far"], "B")
    return H


# ------------------------------------------------------------------------------------------------------------------------------------- the ground outside the wall, solids
def wall_dist(x, z):
    return min(seg_dist(x, z, WALL[i], WALL[(i + 1) % len(WALL)]) for i in range(len(WALL)))


def smooth(e0, e1, v):
    t = min(1.0, max(0.0, (v - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def vnoise(x, z, scale, seed=0):
    """A smooth value noise: 0 .. 1, features of about `scale` metres."""
    gx, gz = x / scale, z / scale
    i, j = math.floor(gx), math.floor(gz)
    fx, fz = gx - i, gz - j
    fx, fz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
    a, b, c, d = h01(i, j, seed), h01(i + 1, j, seed), h01(i, j + 1, seed), h01(i + 1, j + 1, seed)
    return (a * (1 - fx) + b * fx) * (1 - fz) + (c * (1 - fx) + d * fx) * fz


def bay_half(z):
    """The half width of the bay at z (the water between the two banks); it opens toward the sea."""
    return 46.0 + 0.30 * max(0.0, -62.0 - z)


class Terrain:
    """The land and the water outside the wall: the hills of the plan carried on into mountains, the banks of the bay (rising from the water to 25 m), the headland of the
    lighthouse on the east bank and the rocks on the west bank. One function, so that the harbour, the views and the checks all read the same ground."""

    def __init__(self, ground):
        self.g = ground

    def land(self, x, z):
        r = math.hypot(x, z)
        y = self.g.hill(x, z) + 70.0 * smooth(110.0, 700.0, r) * (0.55 + 0.45 * vnoise(x, z, 160.0, 2)) + min(40.0, 0.14 * max(0.0, z - 80.0))
        amp = 0.8 + 11.0 * smooth(50.0, 210.0, r)
        return y + amp * (vnoise(x, z, 41.0, 3) - 0.5) + 0.4 * amp * (vnoise(x, z, 13.0, 4) - 0.5)

    def y(self, x, z):
        land = self.land(x, z)
        if z > -45.0:
            return land
        t = smooth(-45.0, -58.0, z)
        w, ax = bay_half(z), abs(x)
        shore = SEA_Y - 1.5 + 0.85 * max(0.0, ax - w) + 5.0 * (vnoise(x, z, 17.0, 5) - 0.5) * smooth(w, w + 30.0, ax)
        shore = min(shore, land + 10.0)
        y = land * (1 - t) + shore * t
        if z < -50.0:
            y += (2.4 * (vnoise(x, z, 6.0, 8) - 0.5) + 1.2 * (vnoise(x, z, 2.7, 9) - 0.5)) * smooth(SEA_Y + 1.0, SEA_Y + 9.0, y)
            y += 26.0 * math.exp(-(((x - 78.0) / 24.0) ** 2 + ((z + 100.0) / 28.0) ** 2))          # the headland of the lighthouse
            y += 7.0 * math.exp(-(((x - 54.0) / 18.0) ** 2 + ((z + 84.0) / 12.0) ** 2))             # its foot, joined to the bank
            y += 8.0 * math.exp(-(((x + 66.0) / 12.0) ** 2 + ((z + 92.0) / 10.0) ** 2))             # the rocks of the west bank
        return y

    def material(self, x, z, slope):
        y = self.y(x, z)
        if y < SEA_Y + 1.1:
            return "sand"
        if slope > 1.25:
            return "rock"
        if slope > 0.92:
            return "rock_dark"
        return "grass"


def stair_solid(S, p0, p1, ya, yb, hw, world="both", mat="stone", cheek="stone_wall", cheeks=True, base=None):
    """A stair as one solid: the treads and risers from a base under the ground up to the top, and a cheek wall of 0.45 m along each side that rises 0.85 m over the treads."""
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    n = max(2, int(round(abs(yb - ya) / 0.19)))
    run = L / n
    base = min(ya, yb) - 1.8 if base is None else base
    prof = [(-L / 2, base)]
    for k in range(n):
        yk = ya + (yb - ya) * (k + 1) / n
        prof += [(-L / 2 + k * run, yk), (-L / 2 + (k + 1) * run, yk)]
    prof.append((L / 2, base))
    m = S.mark()
    S.prism_x(prof, -hw, hw, mat, world)
    if cheeks:
        top = [(-L / 2, ya + 0.85), (L / 2, yb + 0.85)]
        for sx0, sx1 in ((hw, hw + 0.45), (-hw - 0.45, -hw)):
            S.prism_x([(-L / 2, base), (top[0][0], top[0][1]), (top[1][0], top[1][1]), (L / 2, base)], sx0, sx1, cheek, world)
            S.prism_x([(-L / 2, top[0][1]), (-L / 2, top[0][1] + 0.12), (L / 2, top[1][1] + 0.12), (L / 2, top[1][1])], sx0 - 0.06, sx1 + 0.06, "stone", world)
    ang = math.degrees(math.atan2(p1[0] - p0[0], p1[1] - p0[1]))
    S.rot(m, (0, 0, 0), (0, 1, 0), -ang)
    S.shift(m, ((p0[0] + p1[0]) / 2, 0, (p0[1] + p1[1]) / 2))


def tree(S, x, y, z, kind, seed):
    s = 0.8 + 0.5 * h01(seed, 1)
    if kind == "cypress":
        S.cyl(x, z, 0.14 * s, y - 0.2, y + 0.8 * s, 5, "wood")
        S.cyl(x, z, 0.85 * s, y + 0.5 * s, y + 6.5 * s, 7, "leaf_dark", r1=0.06)
    elif kind == "pine":
        S.cyl(x, z, 0.16 * s, y - 0.2, y + 1.6 * s, 5, "wood")
        for k in range(3):
            S.cyl(x, z, (1.9 - 0.45 * k) * s, y + (1.2 + 1.5 * k) * s, y + (3.3 + 1.5 * k) * s, 7, "pine", r1=0.12)
    else:
        S.cyl(x, z, 0.2 * s, y - 0.2, y + 2.0 * s, 5, "wood")
        S.cyl(x, z, 1.9 * s, y + 1.7 * s, y + 3.1 * s, 8, "leaf", r1=1.2 * s)
        S.cyl(x, z, 1.2 * s, y + 3.1 * s, y + 4.0 * s, 8, "leaf", r1=0.15)


def boat(S, x, z, yaw, L, kind, seed, sunk=False):
    """A boat of the harbour in the water at (x, z): a hull of three sections (the belly, the bow, the stern), gunwales, thwarts, a mast and a sail. In B it is a wreck: half sunk, tilted,
    the mast broken and the sail gone. kind: hull colour (boat_hull, boat_blue, boat_white, boat_red)."""
    y0 = SEA_Y + 0.18
    wid = 0.16 * L + 0.55
    m = S.mark()
    secs = [(-0.46 * L, -0.30 * L, 0.78 * wid, 1.05, 0.9), (-0.30 * L, 0.18 * L, wid, 0.78, 0.55), (0.18 * L, 0.36 * L, 0.74 * wid, 0.86, 0.7), (0.36 * L, 0.50 * L, 0.30 * wid, 1.18, 0.95)]
    for (z0, z1, w, ysh, ykeel) in secs:
        S.prism_x([(z0, y0 - 0.55), (z0, y0 + ysh * 0.9 - 0.2), (z1, y0 + ysh), (z1, y0 - 0.55)], -w / 2, w / 2, kind)
    S.box(-wid * 0.43, wid * 0.43, y0 + 0.62, y0 + 0.68, -0.32 * L, 0.30 * L, "wood")                 # the floor boards
    for k in range(3):
        zk = (-0.18 + 0.18 * k) * L
        S.box(-wid * 0.5, wid * 0.5, y0 + 0.78, y0 + 0.86, zk, zk + 0.28, "wood")                         # the thwarts
    S.box(-wid * 0.5, wid * 0.5, y0 + 0.90, y0 + 0.97, -0.46 * L, 0.36 * L, "wood_old")                  # the gunwale (a plank along the top)
    mast = L > 5.0
    if mast:
        S.cyl(0.0, 0.05 * L, 0.06, y0 + 0.6, y0 + 0.6 + (0.3 if sunk else 0.66) * L, 6, "wood")
    if mast and not sunk:
        zz = 0.05 * L
        S.tri((0.0, y0 + 1.3, zz + 0.05), (0.0, y0 + 0.5 + 0.62 * L, zz + 0.05), (0.0, y0 + 1.3, zz + 0.36 * L), "sail")
    ang = math.degrees(yaw)
    if sunk:
        S.rot(m, (0, y0, 0), (0, 0, 1), 24.0 + 18.0 * h01(seed, 3) * (1 if h01(seed, 4) < 0.5 else -1))
        S.rot(m, (0, y0, 0), (1, 0, 0), 7.0 + 8.0 * h01(seed, 5))
        S.shift(m, (0, -0.55, 0))
    S.rot(m, (0, 0, 0), (0, 1, 0), -ang)
    S.shift(m, (x, 0, z))


# ------------------------------------------------------------------------------------------------------------------------------------- the town
class Town:
    def __init__(self, cam_eye=None, near=45.0, seed=3):
        self.S = Scene()
        self.cam_eye = np.asarray(cam_eye, float) if cam_eye is not None else None
        self.near = near
        self.streets = make_streets()
        self.ground = Ground(self.streets)
        self.terrain = Terrain(self.ground)
        self.solids = []         # (what, x, z, the height of its underside, the way): what must stand on the ground (held by `check`)
        self.lots = []
        self.stats = {"near": 0, "far": 0, "damage": [0, 0, 0]}

    @staticmethod
    def rect_points(F, fwd, w, d, n=4):
        rx, rz = fwd[1], -fwd[0]
        return [(F[0] + (a / (n - 1) - 0.5) * w * rx + (b / (n - 1)) * d * fwd[0], F[1] + (a / (n - 1) - 0.5) * w * rz + (b / (n - 1)) * d * fwd[1]) for a in range(n) for b in range(n)]

    @staticmethod
    def rect_has(lot, x, z, margin):
        F, fwd, w, d = lot["F"], lot["fwd"], lot["w"], lot["d"]
        rx, rz = fwd[1], -fwd[0]
        u = (x - F[0]) * rx + (z - F[1]) * rz
        v = (x - F[0]) * fwd[0] + (z - F[1]) * fwd[1]
        return abs(u) < w / 2 + margin and -margin < v < d + margin

    def overlaps(self, F, fwd, w, d, y):
        probe = {"F": F, "fwd": fwd, "w": w, "d": d}
        mine = self.rect_points(F, fwd, w, d)
        for o in self.lots:
            if math.hypot(o["c"][0] - (F[0] + fwd[0] * d / 2), o["c"][1] - (F[1] + fwd[1] * d / 2)) > (max(w, d) + max(o["w"], o["d"])) * 0.75:
                continue
            m_ = 0.3 if abs(o["y"] - y) < 0.5 else 1.3            # houses at the same height may stand close; at another height the ground between them needs room
            if any(self.rect_has(o, x, z, m_) for x, z in mine) or any(self.rect_has(probe, x, z, m_) for x, z in self.rect_points(o["F"], o["fwd"], o["w"], o["d"])):
                return True
        return False

    def lot_ok(self, corners, si, hubs, basins, nodes):
        for (x, z) in corners:
            if math.hypot(x, z) < 30.0 or not inside_wall(x, z, 4.0) or z < -58.0:
                return False
            if any(math.hypot(x - hx, z - hz) < 7.0 for hx, hz in hubs) or any(math.hypot(x - bx, z - bz) < 9.5 for bx, bz in basins):
                return False
            if any(math.hypot(x - nx_, z - nz_) < 2.2 for nx_, nz_ in nodes):
                return False
            for sj, other in enumerate(self.streets):
                if sj != si and other.kind != "wall" and other.dist(x, z)[0] < other.hw + 1.0:
                    return False
            if math.hypot(x - 22.0, z - 40.0) < 16.0 or math.hypot(x - 40.0, z - 38.0) < 6.0 or math.hypot(x + 52.0, z - 17.0) < 6.0:
                return False
        return True

    # ---- the lots along the ways
    def make_lots(self):
        hubs = [(mg.NODES[i][2], mg.NODES[i][3]) for i in mg.NODES if mg.NODES[i][5] == "hub"]
        nodes = [(v[2], v[3]) for v in mg.NODES.values()]
        self.chambers = self.lock_chambers()
        basins = [(mg.NODES[i][2], mg.NODES[i][3]) for i in LOCKS] + [(c["c"][0], c["c"][1]) for c in self.chambers]
        taken = []
        for si, st in enumerate(self.streets):
            if st.kind in ("wall", "link") or st.length < 6:
                continue
            for side in (1, -1):
                s = 1.5
                while s < st.length - 1.5:
                    w = 4.6 + 3.8 * h01(si, side, round(s))
                    d = 7.0 + 3.0 * h01(si, side, round(s), 2)
                    pc, tg, ys = st.at(s + w / 2.0)
                    nx, nz = -tg[1] * side, tg[0] * side
                    F = (pc[0] + nx * (st.hw + 0.4), pc[1] + nz * (st.hw + 0.4))
                    fwd = (nx, nz)
                    rx, rz = fwd[1], -fwd[0]
                    ok = False
                    ylow = min(st.height(min(st.length, s + w / 2.0 + dd_)) for dd_ in np.linspace(-w / 2.0, w / 2.0, 5)) + 0.14
                    for dd in (d, 6.4, 5.4):
                        d = dd
                        corners = [(F[0] + a * rx * w / 2 + b * fwd[0] * d, F[1] + a * rz * w / 2 + b * fwd[1] * d) for a in (-1, 0, 1) for b in (0.0, 0.5, 1.0)]
                        ok = self.lot_ok(corners, si, hubs, basins, nodes)
                        if ok:
                            break
                    if ok:
                        cx, cz = F[0] + fwd[0] * d / 2, F[1] + fwd[1] * d / 2
                        r = math.hypot(w, d) / 2.0
                        if any(math.hypot(cx - ox, cz - oz) < (r + orr) * 0.78 for ox, oz, orr in taken) or self.overlaps(F, fwd, w, d, ylow):
                            ok = False
                    if ok:
                        taken.append((cx, cz, r))
                        self.lots.append({"F": F, "fwd": fwd, "w": w, "d": d, "y": ylow, "seed": 1000 * si + round(s * 3) + (0 if side > 0 else 500), "c": (cx, cz), "r": r})
                        s += w + (0.0 if h01(si, side, round(s), 3) < 0.6 else 0.5)
                    else:
                        s += 1.6
        self.quay_row(taken)
        self.infill(taken, hubs, nodes, basins)
        for lot in self.lots:
            self.ground.lots.append((lot["c"][0], lot["c"][1], lot["r"] * 0.78, lot["y"]))

    def quay_row(self, taken):
        """The houses of the sea front: a row on the terrace behind the sea wall, facing the quay, the customs house and the chandlery on either side of the gate (7.16)."""
        x = -52.0
        k = 0
        while x < 54.0:
            w = 5.2 + 3.4 * h01(k, 41)
            if abs(x + w / 2) < 11.5:
                x += w
                k += 1
                continue
            d = 8.0 + 2.0 * h01(k, 42)
            cx, cz = x + w / 2, -57.4 + d / 2
            if inside_wall(cx, cz, 2.0) and not any(math.hypot(cx - ox, cz - oz) < 3.0 for ox, oz, orr in taken) and not self.overlaps((cx, -57.4), (0.0, 1.0), w, d, -2.6):
                r = math.hypot(w, d) / 2.0
                taken.append((cx, cz, r))
                self.lots.append({"F": (cx, -57.4), "fwd": (0.0, 1.0), "w": w, "d": d, "y": -2.6, "seed": 7000 + k, "c": (cx, cz), "r": r, "quay": True})
            x += w + (0.0 if h01(k, 43) < 0.7 else 0.4)
            k += 1

    def infill(self, taken, hubs, nodes, basins):
        """Houses in the ground between the ways. Candidates on a jittered grid are taken nearest to a way first, each facing the way, and kept where nothing else stands: houses on one terrace
        may touch; between two terraces the ground between them keeps 1.6 m (the alley). The houses make their own alleys."""
        streets = [s_ for s_ in self.streets if s_.kind != "wall"]
        cands = []
        for gz in np.arange(-57.0, 66.0, 3.1):
            for gx in np.arange(-88.0, 96.0, 3.1):
                x = gx + 2.2 * (h01(gx, gz, 1) - 0.5)
                z = gz + 2.2 * (h01(gx, gz, 2) - 0.5)
                if math.hypot(x, z) < 31.0 or not inside_wall(x, z, 5.0):
                    continue
                zone = 0.97 if z < -28 else (0.9 if x < -28 else (0.72 if x > 30 and z < 36 else 0.92))
                if h01(gx, gz, 3) > zone:
                    continue
                if any(math.hypot(x - hx, z - hz) < 9.0 for hx, hz in hubs) or any(math.hypot(x - bx, z - bz) < 12.5 for bx, bz in basins):
                    continue
                if math.hypot(x - 22.0, z - 40.0) < 17.0 or math.hypot(x - 40.0, z - 38.0) < 6.0 or math.hypot(x + 52.0, z - 17.0) < 6.0 or math.hypot(x - 84.0, z - 26.0) < 8.0:
                    continue
                best = (1e9, None, 0.0)
                for st in streets:
                    d, ys, sp = st.dist(x, z)
                    if d < best[0]:
                        best = (d, st, ys)
                d0, st, ys = best
                if d0 < st.hw + 3.0:
                    continue
                cands.append((d0, x, z, gx, gz, st))
        cands.sort(key=lambda c: c[0])
        for d0, x, z, gx, gz, st in cands:
            pc, tg, _ = st.at(st.dist(x, z)[2])
            fx, fz = x - pc[0], z - pc[1]                      # away from the way: from the front of the house to its back
            fl = math.hypot(fx, fz) + 1e-9
            fwd = (fx / fl, fz / fl)
            w = 4.6 + 2.8 * h01(gx, gz, 4)
            d = 6.0 + 2.2 * h01(gx, gz, 5)
            F = (x - fwd[0] * d / 2, z - fwd[1] * d / 2)
            r = math.hypot(w, d) / 2.0
            if any(o.dist(x, z)[0] < o.hw + 1.8 for o in streets):
                continue
            if not self.lot_ok(self.rect_points(F, fwd, w, d, 3), -1, hubs, basins, nodes):
                continue
            t0 = self.terrace(x, z)
            tries = [t0] + sorted({o["y"] for o in self.lots if math.hypot(o["c"][0] - x, o["c"][1] - z) < 11.0 and abs(o["y"] - t0) < 1.9}, key=lambda v: abs(v - t0))
            yy = next((v for v in tries if not self.overlaps(F, fwd, w, d, v)), None)
            if yy is None:
                continue
            taken.append((x, z, r))
            self.lots.append({"F": F, "fwd": fwd, "w": w, "d": d, "y": yy, "seed": 5000 + int(gx * 3 + gz * 7), "c": (x, z), "r": r, "infill": True})

    def damage_of(self, lot):
        z, y = lot["c"][1], lot["y"]
        u = h01(lot["seed"], 77)
        risk = 0.70 if z < -48 else (0.46 if z < -28 else (0.14 if y < 14 else 0.10))
        if u < risk * 0.5:
            return 2
        if u < risk * 0.5 + 0.30:
            return 1
        return 0

    def floors_of(self, lot):
        u = h01(lot["seed"], 78)
        if lot.get("quay"):
            return 3 + (1 if u > 0.55 else 0)
        lo, hi = STYLE[self.district_at(*lot["c"])]["floors"]
        return lo + int(u * (hi - lo + 1)) % (hi - lo + 1) + (1 if h01(lot["seed"], 80) > 0.93 else 0)

    # ---- the terraces: the ground inside the wall as flat cells with walls between them
    def terrace(self, x, z):
        """The height of the terrace that holds the point (x, z): the ground of the plan taken to steps of STEP, with the steps moved by an offset that changes from block to block (13 m), so that the
        walls between the terraces do not run along the contours."""
        base = self.ground.y(x, z)
        off = STEP * 0.95 * (h01(int(math.floor(x / 13.0)), int(math.floor(z / 13.0)), 91) - 0.5)
        return round((base + off) / STEP) * STEP

    def district_at(self, x, z):
        d = (self.node_xy[:, 0] - x) ** 2 + (self.node_xy[:, 1] - z) ** 2
        return self.node_d[int(np.argmin(d))]

    def lock_chambers(self):
        out = []
        for k, i in enumerate(LOCKS):
            lx, lz, ly = mg.place(i)
            j = LOCKS[k + 1] if k + 1 < len(LOCKS) else LOCKS[k - 1]
            jx, jz, _ = mg.place(j)
            dx, dz = (jx - lx), (jz - lz)
            if k + 1 >= len(LOCKS):
                dx, dz = -dx, -dz
            L = math.hypot(dx, dz) + 1e-9
            dx, dz = dx / L, dz / L
            chosen = None
            for sgn in (1.0, -1.0):
                px, pz = dz * sgn, -dx * sgn                         # to the right of the way up, else to its left
                cx, cz = lx + px * 7.2, lz + pz * 7.2
                clear = True
                for a_ in np.linspace(-1.0, 1.0, 5):
                    for b_ in np.linspace(-1.0, 1.0, 5):
                        x = cx + dx * a_ * 5.6 + dz * b_ * 3.9
                        z = cz + dz * a_ * 5.6 - dx * b_ * 3.9
                        for st_ in self.streets:
                            if (st_.a, st_.b) not in ((i, j), (j, i)) and st_.dist(x, z)[0] < st_.hw + 1.2:
                                clear = False
                if clear and chosen is None and inside_wall(cx, cz, 4.0):
                    chosen = {"c": (cx, cz), "ax": (dx, dz), "hl": 5.6, "hw": 3.9, "y": ly}
            if chosen is not None:
                out.append(chosen)
        return out

    def compute_land(self):
        S, G = self.S, self.ground
        xs = np.arange(-120.0, 124.0 + CELL / 2, CELL)
        zs = np.arange(-62.5, 104.0 + CELL / 2, CELL)
        nx, nz = len(xs) - 1, len(zs) - 1
        H = np.full((nz, nx), np.nan)
        K = np.full((nz, nx), "", dtype=object)          # '' outside; void (the Rock and its gorge); hole (under a stair); else the kind of the top
        self.node_xy = np.array([(v[2], v[3]) for v in mg.NODES.values() if v[1] != "R"], float)
        self.node_d = [v[1] for v in mg.NODES.values() if v[1] != "R"]
        streets = G.streets
        chambers = self.chambers
        for j in range(nz):
            for i in range(nx):
                cx, cz = xs[i] + CELL / 2, zs[j] + CELL / 2
                if cz < -61.0 or not inside_wall(cx, cz, 0.0):
                    continue
                r = math.hypot(cx, cz)
                if r < 24.3:
                    K[j, i] = "void"
                    continue
                if r < 27.3:
                    H[j, i], K[j, i] = 14.0, "ground"
                    continue
                dist = self.district_at(cx, cz)
                best = (1e9, None, 0.0)
                for st_ in streets:
                    d, ys, _ = st_.dist(cx, cz)
                    if d - st_.hw < best[0]:
                        best = (d - st_.hw, st_, ys)
                dh, st_, ys = best
                hub = None
                for (hx, hz, hy) in G.hubs:
                    if math.hypot(cx - hx, cz - hz) < 8.2:
                        hub = hy
                chamber = None
                for ch in chambers:
                    u = (cx - ch["c"][0]) * ch["ax"][0] + (cz - ch["c"][1]) * ch["ax"][1]
                    v = -(cx - ch["c"][0]) * ch["ax"][1] + (cz - ch["c"][1]) * ch["ax"][0]
                    if abs(u) < ch["hl"] + 0.6 and abs(v) < ch["hw"] + 0.6:
                        chamber = ch
                if hub is not None and not (st_ is not None and dh < 1.0 and abs(ys - hub) > 0.25):
                    H[j, i], K[j, i] = hub - 0.05, "ground"
                elif st_ is not None and st_.kind == "stair" and dh < 0.7:
                    H[j, i], K[j, i] = ys - 1.8, "hole"
                elif st_ is not None and st_.kind == "stair" and dh < 2.4:
                    H[j, i], K[j, i] = math.floor((ys - 0.45) * 4.0) / 4.0, "ground"          # the ground beside a stair follows it, so that its cheek wall is a low one
                elif st_ is not None and dh < 1.0:
                    H[j, i], K[j, i] = math.floor(ys * 4.0) / 4.0 - 0.04, "ground"
                elif chamber is not None:
                    H[j, i], K[j, i] = chamber["y"] - 2.3, "basin"
                else:
                    H[j, i], K[j, i] = self.terrace(cx, cz), "terr"
        # the lots: flat under each house, on the height of its door
        claimed = set()
        for lot in self.lots:
            F, fwd, w, d = lot["F"], lot["fwd"], lot["w"], lot["d"]
            rx, rz = fwd[1], -fwd[0]
            R = max(w, d) / 2.0 + 2.5
            i0, i1 = int((lot["c"][0] - R - xs[0]) // CELL), int((lot["c"][0] + R - xs[0]) // CELL) + 1
            j0, j1 = int((lot["c"][1] - R - zs[0]) // CELL), int((lot["c"][1] + R - zs[0]) // CELL) + 1
            for j in range(max(0, j0), min(nz, j1 + 1)):
                for i in range(max(0, i0), min(nx, i1 + 1)):
                    if K[j, i] not in ("terr",) or (j, i) in claimed:
                        continue
                    cx, cz = xs[i] + CELL / 2, zs[j] + CELL / 2
                    u = (cx - F[0]) * rx + (cz - F[1]) * rz
                    v = (cx - F[0]) * fwd[0] + (cz - F[1]) * fwd[1]
                    if abs(u) < w / 2 + 1.0 and -1.0 <= v <= d + 1.0:
                        H[j, i], K[j, i] = lot["y"] - 0.06, "terr"
                        claimed.add((j, i))
        self.H, self.K, self.xs, self.zs = H, K, xs, zs

    def emit_land(self):
        S = self.S
        H, K, xs, zs = self.H, self.K, self.xs, self.zs
        nz, nx = H.shape
        # the mesh: a flat top for each cell and a wall wherever a cell stands higher than its neighbour
        wallmat = {"SF": "stone_b", "W": "stone_b", "E": "stone_dark", "N": "stone", "R": "stone_wall"}
        for j in range(nz):
            for i in range(nx):
                k = K[j, i]
                if k in ("", "void", "hole"):
                    continue
                x0, x1, z0, z1 = xs[i], xs[i + 1], zs[j], zs[j + 1]
                h = H[j, i]
                dist = self.district_at(x0 + CELL / 2, z0 + CELL / 2)
                if k == "terr":
                    top = STYLE[dist]["terr"]
                elif k == "basin":
                    top = "silt"
                else:
                    top = "ground"
                S.quad((x0, h, z0), (x0, h, z1), (x1, h, z1), (x1, h, z0), top)
                for (di, dj, face) in ((1, 0, "e"), (-1, 0, "w"), (0, 1, "n"), (0, -1, "s")):
                    ii, jj = i + di, j + dj
                    if 0 <= ii < nx and 0 <= jj < nz:
                        kn = K[jj, ii]
                        if kn == "void":
                            continue
                        lo = H[jj, ii] if kn != "" else h - 2.5
                    else:
                        lo = h - 2.5
                    if not (h > lo + 0.02):
                        continue
                    if face == "e":
                        q = ((x1, lo, z0), (x1, lo, z1), (x1, h, z1), (x1, h, z0))
                    elif face == "w":
                        q = ((x0, lo, z1), (x0, lo, z0), (x0, h, z0), (x0, h, z1))
                    elif face == "n":
                        q = ((x1, lo, z1), (x0, lo, z1), (x0, h, z1), (x1, h, z1))
                    else:
                        q = ((x0, lo, z0), (x1, lo, z0), (x1, h, z0), (x0, h, z0))
                    S.quad(*q, wallmat[dist] if k == "terr" else "stone_wall")
        # trees in the gardens of the west and the cypresses of the terraces
        for j in range(nz):
            for i in range(nx):
                if K[j, i] != "terr":
                    continue
                cx, cz = xs[i] + CELL / 2, zs[j] + CELL / 2
                dist = self.district_at(cx, cz)
                if dist == "W" and h01(i, j, 61) < 0.07 and math.hypot(cx, cz) > 31.0:
                    tree(S, cx, H[j, i], cz, "cypress" if h01(i, j, 62) < 0.5 else "round", i * 131 + j)
                elif dist == "N" and h01(i, j, 63) < 0.025:
                    tree(S, cx, H[j, i], cz, "cypress", i * 131 + j)
                elif dist == "E" and h01(i, j, 64) < 0.03:
                    tree(S, cx, H[j, i], cz, "round", i * 131 + j)

    def prune_lots(self):
        """Takes out the houses that would stand on a base of more than 2.2 m or be buried more than 2.6 m in the slope, and returns how many. Their cells are made again."""
        keep = []
        for lot in self.lots:
            F, fwd, w, d = lot["F"], lot["fwd"], lot["w"], lot["d"]
            rx, rz = fwd[1], -fwd[0]
            hs_ = [self.ground_y(F[0] + a_ * w * rx + b_ * d * fwd[0], F[1] + a_ * w * rz + b_ * d * fwd[1]) for a_ in (-0.5, 0.0, 0.5) for b_ in (0.0, 0.5, 1.0)]
            if lot["y"] - min(hs_) > 2.2 or max(hs_) - lot["y"] > 2.6:
                continue
            keep.append(lot)
        n = len(self.lots) - len(keep)
        self.lots = keep
        return n

    def ground_y(self, x, z):
        i = int(math.floor((x - self.xs[0]) / CELL))
        j = int(math.floor((z - self.zs[0]) / CELL))
        if 0 <= i < len(self.xs) - 1 and 0 <= j < len(self.zs) - 1 and self.K[j, i] not in ("", "void", "hole"):
            return float(self.H[j, i])
        return self.ground.y(x, z) if inside_wall(x, z, 0.0) else self.terrain.y(x, z)

    # ---- the ground outside the wall: the hills, the banks of the bay, the sea
    def build_outer(self):
        S, T = self.S, self.terrain

        def vy(x, z):
            y = T.y(x, z)
            return y - 3.0 if inside_wall(x, z, 0.0) else y

        for (lo, hi, cell, skip_in) in ((-230.0, 230.0, 6.0, True), (-900.0, 900.0, 24.0, False)):
            xs = np.arange(lo, hi + cell / 2, cell)
            zs = np.arange(lo, hi + cell / 2, cell)
            Y = np.array([[vy(x, z) for x in xs] for z in zs])
            for j in range(len(zs) - 1):
                for i in range(len(xs) - 1):
                    x0, x1, z0, z1 = xs[i], xs[i + 1], zs[j], zs[j + 1]
                    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
                    if not skip_in and -232.0 < cx < 232.0 and -232.0 < cz < 232.0:
                        continue
                    if inside_wall(cx, cz, 0.0) and wall_dist(cx, cz) > 3.5:
                        continue
                    ys = (Y[j, i], Y[j + 1, i], Y[j + 1, i + 1], Y[j, i + 1])
                    if max(ys) < SEA_Y - 0.4:
                        continue
                    slope = (max(ys) - min(ys)) / cell
                    S.quad((x0, ys[0], z0), (x0, ys[1], z1), (x1, ys[2], z1), (x1, ys[3], z0), T.material(cx, cz, slope * 1.2))
            # a skirt under the edge where the two meshes meet, so that no crack shows
            if skip_in:
                for (a, b, fixed, axis) in ((lo, hi, lo, "z"), (lo, hi, hi, "z"), (lo, hi, lo, "x"), (lo, hi, hi, "x")):
                    ts = np.arange(a, b, cell)
                    for t in ts:
                        p0 = (t, fixed) if axis == "z" else (fixed, t)
                        p1 = (t + cell, fixed) if axis == "z" else (fixed, t + cell)
                        y0, y1 = vy(*p0), vy(*p1)
                        S.quad((p0[0], y0 - 8.0, p0[1]), (p1[0], y1 - 8.0, p1[1]), (p1[0], y1, p1[1]), (p0[0], y0, p0[1]), "grass")
        S.quad((-1500.0, SEA_Y, -1500.0), (-1500.0, SEA_Y, -40.0), (1500.0, SEA_Y, -40.0), (1500.0, SEA_Y, -1500.0), "sea")        # one sheet: no thin sides to show as a line
        # the pines and the round trees of the slopes, where the ground is not steep
        n = 0
        for k in range(1400):
            x = -230.0 + 460.0 * h01(k, 71)
            z = -230.0 + 460.0 * h01(k, 72)
            if inside_wall(x, z, 0.0) or wall_dist(x, z) < 6.0:
                continue
            y = T.y(x, z)
            if y < SEA_Y + 2.0 or math.hypot(x, z) > 190.0:
                continue
            slope = abs(T.y(x + 2.0, z) - y) / 2.0 + abs(T.y(x, z + 2.0) - y) / 2.0
            if slope > 0.7 or vnoise(x, z, 30.0, 9) < 0.45:
                continue
            tree(S, x, y, z, "pine" if y > 12.0 else ("cypress" if h01(k, 73) < 0.3 else "round"), k)
            n += 1
            if n >= 260:
                break

    # ---- the harbour: the quay, the sea wall, the sea gate, the pier, the boats, the mole and the lighthouse of the headland
    def build_harbour(self):
        S, T = self.S, self.terrain
        hs.S = S
        # the quay: a solid platform with a face of stone to the water and steps down to it
        S.box(-44.0, 40.0, SEA_Y - 5.0, QUAY_Y, -81.0, -61.0, "stone_wall", skip=("top",))
        S.quad((-44.0, QUAY_Y, -81.0), (-44.0, QUAY_Y, -61.0), (40.0, QUAY_Y, -61.0), (40.0, QUAY_Y, -81.0), "ground")
        S.box(-44.0, 40.0, QUAY_Y, QUAY_Y + 0.22, -81.0, -80.5, "stone")                                # the kerb along the water
        S.box(-44.0, -43.5, QUAY_Y, QUAY_Y + 0.22, -81.0, -61.0, "stone")
        S.box(39.5, 40.0, QUAY_Y, QUAY_Y + 0.22, -81.0, -61.0, "stone")
        for sx in (-31.0, 17.0):                                                                        # steps down to the water
            stair_solid(S, (sx, -80.5), (sx, -83.6), QUAY_Y, SEA_Y - 0.5, 1.6, mat="stone", cheeks=True)
        for k in range(-20, 20):                                                                          # bollards and iron rings
            x = 2.0 * k + 1.0
            if abs(x - (-31.0)) < 2.6 or abs(x - 17.0) < 2.6:
                continue
            if k % 3 == 0:
                S.cyl(x, -80.1, 0.22, QUAY_Y, QUAY_Y + 0.62, 8, "iron", r1=0.17)
                S.cyl(x, -80.1, 0.27, QUAY_Y + 0.62, QUAY_Y + 0.72, 8, "iron", r1=0.2)
        # the sea gate: the way through the wall is a ramp of stairs from the quay up to the lane
        stair_solid(S, (0.0, -65.6), (0.0, -61.0), QUAY_Y, -4.4, 1.75, mat="stone", cheeks=False)
        # the quay in A: crates, barrels and nets; in B: the heap of wreck across the west end of it (the first thing that the player sees)
        for k in range(7):
            x = -38.0 + 5.2 * k + 2.0 * h01(k, 81)
            if abs(x) < 6.0:
                continue
            m = S.mark()
            hs.crate(x, -76.0 + 1.2 * h01(k, 82), 0.55 + 0.25 * h01(k, 83), y=QUAY_Y)
            m2 = S.mark()
            hs.barrel(x + 1.1, -75.0, "A")
            S.shift(m2, (0.0, QUAY_Y, 0.0))
            set_world(S, m, "A")
        for k in range(18):
            x = -22.0 + 9.0 * h01(k, 84)
            z = -79.0 + 14.0 * h01(k, 85)
            S.box(x, x + 0.8 + 2.0 * h01(k, 86), QUAY_Y, QUAY_Y + 0.5 + 1.8 * h01(k, 87), z, z + 0.7 + 1.5 * h01(k, 88), ("debris", "wood_old", "rope")[k % 3], "B")
        # the pier: planks on piles, with two boats on each side
        px = -24.0
        S.box(px - 1.5, px + 1.5, QUAY_Y - 0.9, QUAY_Y - 0.65, -105.0, -80.6, "wood")
        for z in np.arange(-104.5, -80.6, 2.6):
            for sx in (-1.4, 1.4):
                S.cyl(px + sx, z, 0.17, SEA_Y - 3.5, QUAY_Y - 0.4, 6, "wood_old")
        for z in np.arange(-103.0, -83.0, 4.0):
            S.box(px - 1.55, px - 1.45, QUAY_Y - 0.65, QUAY_Y + 0.4, z, z + 0.1, "wood", "A")
            S.box(px + 1.45, px + 1.55, QUAY_Y - 0.65, QUAY_Y + 0.4, z, z + 0.1, "wood", "A")
        S.cyl(px, -105.0, 0.3, QUAY_Y - 0.65, QUAY_Y + 2.6, 6, "iron")
        S.cyl(px, -105.0, 0.55, QUAY_Y + 2.6, QUAY_Y + 3.0, 6, "lantern", "A")
        hulls = ("boat_hull", "boat_blue", "boat_white", "boat_red")
        berths = [(px - 3.1, -90.0, 1.5708, 5.2), (px + 3.1, -95.5, 1.5708, 6.0), (px - 3.2, -99.0, 1.5708, 4.8), (px + 3.0, -86.0, 1.5708, 4.6),
                  (-8.0, -90.0, 0.4, 5.4), (6.0, -96.0, -0.3, 7.5), (22.0, -88.0, 1.2, 5.0), (-40.0, -94.0, 0.9, 5.6), (30.0, -104.0, 0.2, 9.5), (-12.0, -108.0, 1.8, 6.4)]
        for k, (x, z, yaw, L) in enumerate(berths):
            m = S.mark()
            boat(S, x, z, yaw, L, hulls[k % 4], k, sunk=False)
            set_world(S, m, "A")
            if k % 2 == 0 or k > 6:
                m = S.mark()
                boat(S, x + 0.6, z - 0.4, yaw + 0.25 * (1 if k % 2 else -1), L, hulls[(k + 1) % 4], k + 50, sunk=True)
                set_world(S, m, "B")
        # the piles of the old wharf in B: a row of black stumps in the water
        for k in range(14):
            x, z = -36.0 + 4.0 * k, -86.0 - 3.0 * (k % 3)
            S.cyl(x, z, 0.2, SEA_Y - 2.0, SEA_Y + 1.1 + 1.0 * h01(k, 89), 6, "wood_old", "B")
        # the mole: a breakwater of stone from the foot of the headland across the mouth of the harbour, with a beacon on its end
        pts = [(58.0, -100.0), (46.0, -114.0), (30.0, -124.0), (12.0, -130.0)]
        for a, b in zip(pts, pts[1:]):
            self.seg_box(a, b, SEA_Y - 4.0, SEA_Y + 3.4, 5.4, "stone_wall")
            o = (-(b[1] - a[1]) / math.hypot(b[0] - a[0], b[1] - a[1]), (b[0] - a[0]) / math.hypot(b[0] - a[0], b[1] - a[1]))
            self.seg_box((a[0] + o[0] * 2.4, a[1] + o[1] * 2.4), (b[0] + o[0] * 2.4, b[1] + o[1] * 2.4), SEA_Y + 3.4, SEA_Y + 4.5, 0.6, "stone_wall")
        S.cyl(12.0, -130.0, 2.0, SEA_Y - 4.0, SEA_Y + 5.2, 10, "stone_wall")
        S.cyl(12.0, -130.0, 2.4, SEA_Y + 5.2, SEA_Y + 5.7, 10, "stone")
        S.cyl(12.0, -130.0, 1.0, SEA_Y + 5.7, SEA_Y + 7.0, 8, "lantern", "A")
        S.cyl(12.0, -130.0, 1.0, SEA_Y + 5.7, SEA_Y + 7.0, 8, "iron", "B")
        S.cyl(12.0, -130.0, 1.5, SEA_Y + 7.0, SEA_Y + 8.4, 8, "roof", r1=0.2)
        # the lighthouse on the headland: a tower of white stone, a gallery, a lantern room, and the keeper's house beside it
        lx, lz = 80.0, -100.0
        ly = max(T.y(lx, lz), T.y(lx + 4, lz), T.y(lx - 4, lz), T.y(lx, lz + 4), T.y(lx, lz - 4)) - 0.3
        S.cyl(lx, lz, 5.2, ly - 3.0, ly + 1.2, 10, "stone_wall")
        S.cyl(lx, lz, 3.4, ly + 1.2, ly + 20.0, 10, "plaster_pale", r1=2.4)
        for k in range(3):
            S.box(lx - 0.25, lx + 0.25, ly + 5.0 + 5.0 * k, ly + 6.4 + 5.0 * k, lz - 3.35 + 0.9 * k * 0.0, lz - 2.9, "glass")
        S.cyl(lx, lz, 3.4, ly + 20.0, ly + 20.5, 10, "stone")
        S.cyl(lx, lz, 3.1, ly + 20.5, ly + 21.1, 10, "iron")
        S.cyl(lx, lz, 2.0, ly + 21.1, ly + 24.0, 10, "lantern", "A", r1=2.0)
        S.cyl(lx, lz, 2.0, ly + 21.1, ly + 24.0, 10, "glass", "B", r1=2.0)
        S.cyl(lx, lz, 2.6, ly + 24.0, ly + 27.0, 10, "roof", r1=0.2)
        S.cyl(lx, lz, 0.1, ly + 27.0, ly + 29.5, 5, "iron")
        hx, hz = lx - 12.0, lz + 6.0
        hyy = T.y(hx, hz)
        S.box(hx - 4.0, hx + 4.0, hyy - 2.0, hyy + 3.6, hz - 3.0, hz + 3.0, "plaster_pale")
        S.prism_x([(hz - 3.5, hyy + 3.6), (hz, hyy + 5.8), (hz + 3.5, hyy + 3.6)], hx - 4.4, hx + 4.4, "roof")
        S.box(hx - 0.5, hx + 0.5, hyy, hyy + 2.0, hz - 3.05, hz - 2.9, "door")

    def build_streets(self):
        S = self.S
        hs.S = S
        self.threshold_count = 0
        for si, st in enumerate(self.streets):
            world = "A" if st.moments == "A" else ("B" if st.moments == "B" else "both")
            xa, za = st.pts[0]
            xb, zb = st.pts[-1]
            if (za + zb) / 2.0 < -61.0:
                continue                                         # the quay is paved by the harbour
            if st.kind == "stair":
                low = min(st.ya, st.yb) - 1.8
                for t in np.linspace(0.0, 1.0, 9):
                    pc_, tg_, _ = st.at(st.length * t)
                    for side in (-1.0, 0.0, 1.0):
                        gx, gz = pc_[0] - tg_[1] * side * (st.hw + 1.6), pc_[1] + tg_[0] * side * (st.hw + 1.6)
                        if inside_wall(gx, gz, 0.0):
                            low = min(low, self.ground_y(gx, gz) - 0.5)
                stair_solid(S, st.pts[0], st.pts[-1], st.ya, st.yb, st.hw, world, base=low)
                self.solids.append(("stair", (xa + xb) / 2, (za + zb) / 2, low, st))
            else:
                steps = max(2, int(st.length / 2.0))
                for k in range(steps):
                    p0, t0, y0 = st.at(st.length * k / steps)
                    p1, t1, y1 = st.at(st.length * (k + 1) / steps)
                    e0 = ((-t0[1], t0[0]), (p0[0], p0[1], y0))
                    e1 = ((-t1[1], t1[0]), (p1[0], p1[1], y1))
                    top = []
                    for (n_, (px, pz, y)) in (e0, e1):
                        top.append(((px + n_[0] * st.hw, y + 0.06, pz + n_[1] * st.hw), (px - n_[0] * st.hw, y + 0.06, pz - n_[1] * st.hw)))
                    S.quad(top[0][0], top[0][1], top[1][1], top[1][0], "ground", world)
                    drop = 0.9 if st.kind == "wall" else 0.6
                    for side in (0, 1):                          # the sides of the slab go down: it is a paved way and not a sheet over the ground
                        a, b = top[0][side], top[1][side]
                        S.quad(a, b, (b[0], b[1] - drop, b[2]), (a[0], a[1] - drop, a[2]), "stone_dark", world)
                        a2 = (a[0] + (top[0][1 - side][0] - a[0]) * 0.07, a[1] + 0.02, a[2] + (top[0][1 - side][2] - a[2]) * 0.07)
                        b2 = (b[0] + (top[1][1 - side][0] - b[0]) * 0.07, b[1] + 0.02, b[2] + (top[1][1 - side][2] - b[2]) * 0.07)
                        S.quad(a, b, b2, a2, "stone", world)       # the kerb along its edge
                    self.solids.append(("slab", p0[0], p0[1], y0 - 0.6, st))
            pc, tg, y = st.at(st.length / 2)
            if getattr(st, "lane", False):
                if st.length > 18.0:
                    pc2, tg2, y2 = st.at(st.length / 2)
                    self.lamp(pc2[0] - tg2[1] * (st.hw + 0.5), y2 + 0.06, pc2[1] + tg2[0] * (st.hw + 0.5))
                continue
            da, db = mg.NODES[st.a][1], mg.NODES[st.b][1]
            if st.kind == "gate":
                self.arch(pc, tg, y, st.hw, "banner_r" if False else STYLE[db if db != "R" else da]["banner"], 4.2)
            elif da != db and st.kind in ("walk", "stair") and "R" not in (da, db):
                other = db if da == "SF" else da
                self.arch(pc, tg, y, st.hw, STYLE[other]["banner"], 4.8)
                self.threshold_count += 1
            nlamp = int(st.length / 13.0)
            for k in range(nlamp):
                pc2, tg2, y2 = st.at(st.length * (k + 0.5) / max(1, nlamp))
                n = (-tg2[1] * (1 if k % 2 else -1), tg2[0] * (1 if k % 2 else -1))
                self.lamp(pc2[0] + n[0] * (st.hw + 0.55), y2 + 0.06, pc2[1] + n[1] * (st.hw + 0.55))
        self.build_lane_arches()

    def arch(self, pc, tg, y, hw, banner, h):
        """A gate across a way: two piers of stone, a lintel with a cap, and a banner of the colour of the district that the way goes into, hung on both faces."""
        S = self.S
        m = S.mark()
        for sx in (-1, 1):
            S.box(sx * (hw + 0.55) - 0.45, sx * (hw + 0.55) + 0.45, y - 0.8, y + h, -0.45, 0.45, "stone_wall")
            S.box(sx * (hw + 0.55) - 0.58, sx * (hw + 0.55) + 0.58, y + h, y + h + 0.18, -0.58, 0.58, "stone")
        S.box(-hw - 1.15, hw + 1.15, y + h, y + h + 0.7, -0.5, 0.5, "stone_wall")
        S.prism_x([(-0.7, y + h + 0.7), (0.0, y + h + 1.3), (0.7, y + h + 0.7)], -hw - 1.3, hw + 1.3, "roof")
        for zz in (-0.52, 0.52):
            S.quad((-0.55, y + h - 0.02, zz), (0.55, y + h - 0.02, zz), (0.55, y + h - 2.0, zz), (-0.55, y + h - 2.0, zz), banner)
        S.rot(m, (0, 0, 0), (0, 1, 0), -math.degrees(math.atan2(tg[0], tg[1])))
        S.shift(m, (pc[0], 0, pc[1]))

    def build_lane_arches(self):
        """A room over a lane, on two piers: a passage of 5.6 m with a chamber over it (two or three of them in the town, where no house stands within 5 m)."""
        S = self.S
        count = 0
        for si, st in enumerate(self.streets):
            if st.kind != "walk" or st.length < 24.0 or h01(si, 55) > 0.45 or count >= 5:
                continue
            for frac in (0.5, 0.38, 0.62):
                pc, tg, y = st.at(st.length * frac)
                if math.hypot(pc[0], pc[1]) < 32.0 or inside_wall(pc[0], pc[1], 6.0) is False:
                    continue
                if any(math.hypot(pc[0] - lot["c"][0], pc[1] - lot["c"][1]) < lot["r"] + 5.0 for lot in self.lots):
                    continue
                if any(o is not st and o.kind != "wall" and o.dist(pc[0], pc[1])[0] < o.hw + 6.0 for o in self.streets):
                    continue
                dist = self.district_at(pc[0], pc[1])
                st_ = STYLE[dist]
                mat = st_["plasters"][int(h01(si, 56) * len(st_["plasters"])) % len(st_["plasters"])]
                hw = st.hw
                m = S.mark()
                for sx in (-1, 1):
                    S.box(sx * (hw + 0.5) - 0.55, sx * (hw + 0.5) + 0.55, y - 0.8, y + 5.6, -1.5, 1.5, "stone_wall")
                S.box(-hw - 1.05, hw + 1.05, y + 5.6, y + 6.3, -1.5, 1.5, "stone_wall")
                S.box(-hw - 1.05, hw + 1.05, y + 6.3, y + 9.3, -1.2, 1.2, mat)
                S.box(-hw - 1.2, hw + 1.2, y + 9.3, y + 9.6, -1.4, 1.4, "stone")
                S.prism_x([(-1.5, y + 9.6), (0.0, y + 10.9), (1.5, y + 9.6)], -hw - 1.3, hw + 1.3, st_["roof"])
                for zz in (-1.22, 1.22):
                    for xx in (-hw * 0.5, hw * 0.5):
                        lit_w = h01(si, 57, xx) < 0.4
                        win = ((xx - 0.45, y + 7.2, zz), (xx + 0.45, y + 7.2, zz), (xx + 0.45, y + 8.6, zz), (xx - 0.45, y + 8.6, zz))
                        S.quad(*win, "glass_lit" if lit_w else "glass", "A" if lit_w else "both")
                        if lit_w:
                            S.quad(*win, "glass", "B")
                S.rot(m, (0, 0, 0), (0, 1, 0), -math.degrees(math.atan2(tg[0], tg[1])))
                S.shift(m, (pc[0], 0, pc[1]))
                count += 1
                break

    def lamp(self, x, y, z):
        S = self.S
        S.cyl(x, z, 0.07, y, y + 3.4, 6, "iron")
        S.cyl(x, z, 0.20, y, y + 0.5, 6, "iron", r1=0.08)
        S.cyl(x, z, 0.28, y + 3.4, y + 4.15, 6, "lantern", "A", r1=0.28)
        S.cyl(x, z, 0.36, y + 4.15, y + 4.3, 6, "iron", "A", r1=0.1)
        for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            S.box(x + sa * 0.26 - 0.02, x + sa * 0.26 + 0.02, y + 3.4, y + 4.15, z + sb * 0.26 - 0.02, z + sb * 0.26 + 0.02, "iron", "B")
        S.cyl(x, z, 0.36, y + 4.15, y + 4.3, 6, "iron", "B", r1=0.1)

    def seg_box(self, a, b, y0, y1, t, mat, world="both"):
        S = self.S
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        m = S.mark()
        S.box(-L / 2 - 0.05, L / 2 + 0.05, y0, y1, -t / 2, t / 2, mat, world)
        S.rot(m, (0, 0, 0), (0, 1, 0), -math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) + 0.0)
        S.shift(m, ((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2))

    def build_wall(self):
        S = self.S
        walk = {}
        for st in self.streets:
            pass
        wallstreets = [Street(a, b, "wall", m) for a, b, k, m, o in mg.EDGES if k == "wall"]
        n = len(WALL)
        for i in range(n):
            a, b = WALL[i], WALL[(i + 1) % n]
            if a[1] < -55 and b[1] < -55:
                continue
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            pieces = max(1, int(L / 4.0))
            for k in range(pieces):
                p0 = (a[0] + (b[0] - a[0]) * k / pieces, a[1] + (b[1] - a[1]) * k / pieces)
                p1 = (a[0] + (b[0] - a[0]) * (k + 1) / pieces, a[1] + (b[1] - a[1]) * (k + 1) / pieces)
                mx, mz = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
                g = self.ground_y(mx, mz)
                top = g + (3.4 if mx < -60 else 4.6)
                for w_ in wallstreets:
                    d, yw, _ = w_.dist(mx - 0.0, mz - 0.0)
                    if d < 7.0:
                        top = max(top, yw - 0.1)
                base = min(self.ground_y(p0[0], p0[1]), self.ground_y(p1[0], p1[1]), g) - 1.0
                self.seg_box(p0, p1, base, top, 2.6, "stone_wall")
                nrm = (b[1] - a[1], -(b[0] - a[0]))
                ln = math.hypot(*nrm) + 1e-9
                o = (nrm[0] / ln * 1.05, nrm[1] / ln * 1.05)                                 # the parapet on the outer side
                self.seg_box((p0[0] + o[0], p0[1] + o[1]), (p1[0] + o[0], p1[1] + o[1]), top, top + 0.95, 0.5, "stone_wall")
        # the towers
        for (x, z) in WALL[1:-1] + [WALL[-1]]:
            g = self.ground_y(x, z)
            top = g + 9.0
            for w_ in wallstreets:
                d, yw, _ = w_.dist(x, z)
                if d < 6.0:
                    top = max(top, yw + 5.5)
            S.cyl(x, z, 3.2, g - 1.5, top, 10, "stone_wall")
            S.cyl(x, z, 3.6, top, top + 0.5, 10, "stone")
            S.cyl(x, z, 3.0, top + 0.5, top + 1.2, 10, "stone_wall", r1=3.0)
            S.cyl(x, z, 3.5, top + 1.2, top + 3.4, 10, "roof", "A", r1=0.3)
        # the sea wall along the south front (5 m over the quay) and the sea gate: an arch in a wall between two towers
        hs.S = S
        S.box(-62.0, 62.0, -8.0, -0.6, -64.6, -61.0, "stone_wall")
        S.box(-62.0, 62.0, -0.6, -0.1, -64.7, -60.8, "stone")
        for k in range(-30, 31):
            if abs(k * 2) > 10:
                S.box(k * 2 - 0.55, k * 2 + 0.55, -0.1, 0.9, -64.5, -63.6, "stone_wall")
        hs.wall(-6.0, 6.0, -6.4, 2.6, [{"cx": 0.0, "w": 3.8, "ops": [{"kind": "arch", "y0": -6.0, "spring": -2.6, "r": 1.9}]}], "stone_wall", zf=-65.2, t=3.9)
        hs.voussoirs(0.0, -2.6, 1.9, -65.2)
        S.prism_x([(-65.5, 2.6), (-65.5, 2.9), (-63.0, 2.9), (-63.0, 2.6)], -6.3, 6.3, "stone")
        for sx in (-1, 1):
            S.cyl(sx * 8.4, -62.8, 3.4, -8.0, 6.5, 10, "stone_wall")
            S.cyl(sx * 8.4, -62.8, 3.9, 6.5, 7.1, 10, "stone")
            S.cyl(sx * 8.4, -62.8, 3.6, 7.1, 11.0, 10, "roof", r1=0.3)
            for k in range(3):
                S.box(sx * 8.4 - 0.18, sx * 8.4 + 0.18, 2.0 + 1.6 * k, 3.0 + 1.6 * k, -66.3, -66.0, "glass")
        S.box(-0.2, 0.2, 2.6, 5.4, -65.4, -65.2, "cloth_red", "A")

    def build_rock(self):
        S = self.S
        G = self.ground
        # the Rock: a solid of stone from the bed of the gorge to the plaza; the paving of the plaza on it
        S.cyl(0, 0, 14.6, 1.0, 14.0, 28, "stone_wall", r1=13.7)
        S.cyl(0, -4, 11.0, 13.8, 14.05, 20, "ground")
        # the gorge: water in A, a dry bed in B, a wall of stone round it (the rim of the town is on the top of it)
        for k in range(28):
            a0, a1 = 2 * math.pi * k / 28, 2 * math.pi * (k + 1) / 28
            r0, r1 = 14.6, 24.3
            q = ((r0 * math.cos(a0), 5.0, r0 * math.sin(a0)), (r1 * math.cos(a0), 5.0, r1 * math.sin(a0)), (r1 * math.cos(a1), 5.0, r1 * math.sin(a1)), (r0 * math.cos(a1), 5.0, r0 * math.sin(a1)))
            S.quad(*q, "water", "A")
            qb = tuple((x, 2.12, z) for x, _, z in q)
            S.quad(*qb, "silt", "B")
            S.quad((r1 * math.cos(a0), 1.0, r1 * math.sin(a0)), (r1 * math.cos(a1), 1.0, r1 * math.sin(a1)), (r1 * math.cos(a1), 14.0, r1 * math.sin(a1)), (r1 * math.cos(a0), 14.0, r1 * math.sin(a0)),
                   "stone_wall")
            S.quad((24.8 * math.cos(a0), 14.0, 24.8 * math.sin(a0)), (24.8 * math.cos(a1), 14.0, 24.8 * math.sin(a1)), (24.3 * math.cos(a1), 14.0, 24.3 * math.sin(a1)), (24.3 * math.cos(a0), 14.0, 24.3 * math.sin(a0)), "stone")
        for k in range(14):
            a = 2 * math.pi * h01(k, 5)
            r = 15.5 + 8 * h01(k, 6)
            S.box(r * math.cos(a) - 0.6, r * math.cos(a) + 0.6, 2.0, 2.0 + 0.5 + 0.6 * h01(k, 7), r * math.sin(a) - 0.5, r * math.sin(a) + 0.5, "debris", "B")
        # the tower: an octagon of stone to the belfry with its arches, a roof in A, the mast with its three lamps
        tz = 8.5
        S.cyl(0, tz, 3.4, 14.0, 38.0, 8, "stone_wall")
        S.cyl(0, tz, 3.8, 38.0, 38.6, 8, "stone")
        for k in range(4):
            a = k * math.pi / 2
            S.box(3.1 * math.cos(a) - (0.1 if k % 2 == 0 else 1.0), 3.1 * math.cos(a) + (0.1 if k % 2 == 0 else 1.0), 34.0, 37.4, tz + 3.1 * math.sin(a) - (1.0 if k % 2 == 0 else 0.1), tz + 3.1 * math.sin(a) + (1.0 if k % 2 == 0 else 0.1), "glass")
        S.cyl(0, tz, 3.7, 38.6, 44.0, 8, "roof", "A", r1=0.35)
        S.cyl(0, tz, 0.12, 44.0, 52.0, 6, "iron")
        for k in range(3):
            S.cyl(0, tz, 0.4, 46.0 + 1.8 * k, 46.9 + 1.8 * k, 8, "lantern", "A")
            S.cyl(0, tz, 0.4, 46.0 + 1.8 * k, 46.9 + 1.8 * k, 8, "iron", "B")
        # in B the breach in the shaft at the height of the church gallery
        S.box(-1.2, 1.2, 24.0, 27.4, tz + 2.9, tz + 3.8, "interior", "B")
        # the church: an octagon of stone with a dome, the gallery round it (a ledge)
        S.cyl(0, 1, 5.4, 14.0, 25.0, 8, "stone_wall")
        S.cyl(0, 1, 6.6, 24.6, 25.0, 8, "stone")
        S.cyl(0, 1, 4.2, 25.0, 27.4, 8, "stone_wall", r1=3.6)
        S.cyl(0, 1, 3.6, 27.4, 29.8, 8, "roof", "A", r1=0.4)
        S.cyl(0, 1, 3.6, 27.4, 28.2, 8, "debris", "B", r1=3.0)
        # the bridges over the gorge: the east one whole, the west one broken in the middle in B
        for sg in (1, -1):
            for (x0, x1) in ((13.0, 21.0), (21.0, 28.0)):
                a, b = sg * x0, sg * x1
                if sg < 0 and x0 == 21.0:
                    S.box(min(a, b), max(a, b), 13.4, 13.9, -1.6, 1.6, "stone_wall", "A")
                    S.box(min(a, b), max(a, b), 3.0, 4.2, -1.6, 1.6, "debris", "B")
                else:
                    S.box(min(a, b), max(a, b), 13.4, 13.9, -1.6, 1.6, "stone_wall")
                S.box(min(a, b), max(a, b), 13.9, 14.7, -1.6, -1.35, "stone_wall")
                S.box(min(a, b), max(a, b), 13.9, 14.7, 1.35, 1.6, "stone_wall")
        # the lift: two posts on the south face, its house at the foot
        for sx in (-1, 1):
            S.box(-5.5 + sx - 0.2, -5.5 + sx + 0.2, 2.0, 17.0, -17.4, -16.6, "stone_dark")
        S.box(-7.0, -4.0, 2.0, 4.6, -20.4, -18.4, "stone_dark")
        S.box(-6.0, -5.0, 14.2, 15.4, -16.4, -15.6, "iron", "A")

    def build_places(self):
        S = self.S
        g = self.ground_y
        # clock tower of the west
        cx, cz = -52.0, 17.0
        y0 = g(cx, cz)
        S.box(cx - 2.2, cx + 2.2, y0 - 1.0, y0 + 16.0, cz - 2.2, cz + 2.2, "stone_wall")
        S.box(cx - 2.5, cx + 2.5, y0 + 16.0, y0 + 16.6, cz - 2.5, cz + 2.5, "stone")
        S.box(cx - 1.7, cx + 1.7, y0 + 16.6, y0 + 19.0, cz - 1.7, cz + 1.7, "stone_wall")
        S.cyl(cx, cz, 2.5, y0 + 19.0, y0 + 24.0, 4, "roof", r1=0.2)
        for (dx, dz) in ((0, -2.25), (2.25, 0), (-2.25, 0), (0, 2.25)):
            r = 1.1
            S.cyl(cx + dx, cz + dz, r, y0 + 11.0, y0 + 11.1, 12, "cloth_cream") if False else None
        S.box(cx - 0.9, cx + 0.9, y0 + 10.0, y0 + 12.0, cz - 2.27, cz - 2.2, "cloth_cream")
        S.box(cx - 2.27, cx - 2.2, y0 + 10.0, y0 + 12.0, cz - 0.9, cz + 0.9, "cloth_cream")
        # the water tower of the east: a stone shaft, the tank over it
        cx, cz = 84.0, 26.0
        y0 = g(cx, cz)
        S.cyl(cx, cz, 3.0, y0 - 1.0, y0 + 14.0, 10, "stone_wall")
        S.cyl(cx, cz, 4.4, y0 + 14.0, y0 + 19.0, 12, "wood")
        S.cyl(cx, cz, 4.7, y0 + 18.6, y0 + 19.0, 12, "iron")
        S.cyl(cx, cz, 4.6, y0 + 19.0, y0 + 21.5, 12, "roof", r1=0.3)
        # the aqueduct: standing in A, fallen into heaps in B
        for k in range(9):
            x = 90.0 + 2.8 * k
            z = 31.0 + 0.45 * k
            S.box(x - 0.6, x + 0.6, g(x, z) - 1.0, 36.6, z - 0.6, z + 0.6, "stone_wall", "A")
        S.box(88.0, 114.0, 36.6, 37.7, 29.6, 36.4, "stone_wall", "A")
        for k in range(7):
            x = 92.0 + 3.0 * k
            S.box(x, x + 1.5, g(x, 32.0), g(x, 32.0) + 0.6 + 1.2 * h01(k, 9), 30.5, 32.2, "debris", "B")
        # the tannery chimney: a tall stack of brick with smoke in A only
        cx, cz = 40.0, 38.0
        y0 = g(cx, cz)
        S.cyl(cx, cz, 1.4, y0 - 1.0, y0 + 4.0, 8, "brick")
        S.cyl(cx, cz, 1.2, y0 + 4.0, y0 + 14.0, 8, "brick", r1=0.8)
        S.cyl(cx, cz, 1.0, y0 + 14.0, y0 + 14.5, 8, "stone")
        for k in range(4):
            S.cyl(cx + 0.7 * k, cz + 0.5 * k, 1.0 + 0.3 * k, y0 + 15.0 + 1.6 * k, y0 + 16.4 + 1.6 * k, 8, "cloth_cream", "A", r1=0.9 + 0.3 * k)
        # the theatre: half rings of seats facing south, a stage, in A the awning poles
        cx, cz = 22.0, 40.0
        y0 = g(cx, cz)
        for ring in range(7):
            r = 7.0 + 1.9 * ring
            n = 16
            for k in range(n):
                a0 = math.pi * k / n
                a1 = math.pi * (k + 1) / n
                p0 = (cx + r * math.cos(a0), cz + r * math.sin(a0))
                p1 = (cx + r * math.cos(a1), cz + r * math.sin(a1))
                self.seg_box(p0, p1, y0 - 0.5, y0 + 0.2 + 0.5 * ring, 1.8, "stone")
        S.box(cx - 5.0, cx + 5.0, y0 - 0.4, y0 + 0.4, cz - 4.0, cz + 0.6, "wood")
        for sx in (-5.0, 5.0):
            S.box(cx + sx - 0.12, cx + sx + 0.12, y0, y0 + 8.0, cz - 4.0, cz - 3.7, "wood", "A")
        # the night bell tower and the watch post on the cliff
        cx, cz = 14.0, 86.0
        y0 = g(cx, cz)
        S.cyl(cx, cz, 2.0, y0 - 1.0, y0 + 9.0, 8, "stone_wall")
        S.cyl(cx, cz, 2.3, y0 + 9.0, y0 + 11.0, 8, "stone")
        S.cyl(cx, cz, 2.2, y0 + 11.0, y0 + 14.0, 8, "roof", "A", r1=0.3)
        cx, cz = 6.0, 79.0
        y0 = g(cx, cz)
        S.box(cx - 3.0, cx + 3.0, y0 - 1.0, y0 + 3.6, cz - 2.5, cz + 2.5, "plaster_w")
        S.prism_x([(cz - 3.0, y0 + 3.6), (cz, y0 + 5.6), (cz + 3.0, y0 + 3.6)], cx - 3.3, cx + 3.3, "roof")
        # the fish market fountain, the great well, the garden
        S.cyl(0, -37, 2.6, 0.0, 0.7, 12, "stone"); S.cyl(0, -37, 2.2, 0.6, 0.72, 12, "water", "A")
        S.cyl(-47, 6, 1.4, 6.0, 7.0, 10, "stone"); S.cyl(-47, 6, 1.1, 6.9, 7.02, 10, "water", "A")
        # the locks: a chamber for each, beside the way up (the cells under it are a basin), water in A, silt in B, a wall of stone round it and a gate at each end
        for ch in self.chambers:
            ly = ch["y"]
            hl, hw = ch["hl"], ch["hw"]
            m = S.mark()
            S.box(-hw, hw, ly - 2.4, ly - 0.45, -hl, hl, "water", "A")
            S.box(-hw, hw, ly - 2.4, ly - 1.7, -hl, hl, "silt", "B")
            for sx in (-1, 1):
                S.box(sx * (hw + 0.3) - 0.3, sx * (hw + 0.3) + 0.3, ly - 2.4, ly + 0.55, -hl - 0.6, hl + 0.6, "stone_wall")
                S.box(sx * (hw + 0.3) - 0.42, sx * (hw + 0.3) + 0.42, ly + 0.55, ly + 0.72, -hl - 0.6, hl + 0.6, "stone")
            for sz in (-1, 1):
                S.box(-hw - 0.5, hw + 0.5, ly - 2.4, ly + 1.3, sz * hl - 0.25, sz * hl + 0.25, "wood", "A")
                S.box(-hw - 0.5, hw + 0.5, ly - 2.4, ly - 0.2, sz * hl - 0.25, sz * hl + 0.25, "wood_old", "B")
                S.box(-hw - 1.9, -hw + 0.4, ly + 1.1, ly + 1.3, sz * hl - 0.12, sz * hl + 0.12, "wood")
            ang = math.degrees(math.atan2(ch["ax"][0], ch["ax"][1]))
            S.rot(m, (0, 0, 0), (0, 1, 0), -ang)
            S.shift(m, (ch["c"][0], 0, ch["c"][1]))

    def build_houses(self):
        S = self.S
        hs.S = S
        for lot in self.lots:
            F, fwd, w, d = lot["F"], lot["fwd"], lot["w"], lot["d"]
            dmg = self.damage_of(lot)
            nf = self.floors_of(lot)
            y = lot["y"]
            lit = 0.28 if lot["c"][1] < -20 else 0.18
            style = STYLE[self.district_at(*lot["c"])]
            flat = h01(lot["seed"], 79) < style["flat"]
            dist = 1e9 if self.cam_eye is None else float(np.linalg.norm(np.array([lot["c"][0], y + 4.0, lot["c"][1]]) - self.cam_eye))
            near = dist < self.near
            m = S.mark()
            if near:
                H = house_near(S, w, d, nf, lot["seed"], dmg, lit, flat, style)
                self.stats["near"] += 1
            else:
                H = far_house(S, w, d, nf, lot["seed"], dmg, lit, flat, style)
                self.stats["far"] += 1
            self.stats["damage"][dmg] += 1
            # a skirt under the house down to the ground at its lowest corner
            rx, rz = fwd[1], -fwd[0]
            low = y
            for a in (0.0, 1.0):
                for b in (0.0, 1.0):
                    x = F[0] + (a - 0.5) * w * rx + b * d * fwd[0]
                    z = F[1] + (a - 0.5) * w * rz + b * d * fwd[1]
                    low = min(low, self.ground_y(x, z))
            if y - low > 0.1:
                S.box(0.0, w, low - y - 0.4, 0.0, 0.0, d, "stone_dark")
            place(S, m, F, fwd, y, w)

    def build(self):
        t = time.time()
        self.make_lots()
        self.compute_land()
        for _ in range(3):
            if self.prune_lots() == 0:
                break
            self.compute_land()
        self.emit_land()
        self.build_outer()
        self.build_harbour()
        self.build_streets()
        self.build_wall()
        self.build_rock()
        self.build_places()
        self.build_houses()
        return time.time() - t


# ------------------------------------------------------------------------------------------------------------------------------------- the views
VIEWS = {
    "quay": dict(cam=Cam((20.0, -3.6, -88.0), (-4.0, 1.5, -52.0), 62, 1400, 800), near=75.0, box=((-50, -9, -84), (50, 40, -30))),
    "walk": dict(cam=Cam((84.0, 33.0, -2.0), (24.0, 9.0, -22.0), 64, 1400, 800), near=62.0, box=((20, -3, -50), (100, 45, 40))),
    "market": dict(cam=Cam((-60.0, 7.9, 1.0), (-52.0, 13.5, 20.0), 64, 1400, 800), near=60.0, box=((-92, -3, -20), (-20, 40, 40))),
    "overview": dict(cam=Cam((70.0, 118.0, -235.0), (16.0, 4.0, -22.0), 42, 1400, 800), near=-1.0, box=((-110, -10, -90), (115, 60, 90)), fog=0.0028),
    "harbour": dict(cam=Cam((-34.0, -3.7, -77.0), (46.0, 3.0, -104.0), 66, 1400, 800), near=40.0, box=((-50, -9, -125), (95, 30, -55))),
}


def view_rays(cam, nu=13, nv=7):
    """The directions of a grid of rays through the picture of a camera (the corners and the edges included)."""
    f, r, u = cam.f, cam.r, cam.u
    th = cam.tan
    asp = cam.aspect
    out = []
    for a in np.linspace(-1.0, 1.0, nu):
        for b in np.linspace(-1.0, 1.0, nv):
            d = f + a * th * asp * r + b * th * u
            out.append(d / np.linalg.norm(d))
    return out


def check(town, name="the town", cam=None):
    """The checks of a built town (about a second after the build): returns the list of what failed. They are the checks of what the player would see and must not: a stair or a paved
    way over nothing, a house on a slope, houses on one another, a house on the Rock, the edge of the ground, a camera in a wall."""
    bad = []
    lots = town.lots
    if len(lots) < 70:
        bad.append("%s has %d houses (at least 70)" % (name, len(lots)))
    for lot in lots:
        if math.hypot(lot["c"][0], lot["c"][1]) < 27.0:
            bad.append("a house stands on the Rock or in the gorge at (%.0f, %.0f)" % lot["c"])
        if not inside_wall(lot["c"][0], lot["c"][1], 0.0):
            bad.append("a house stands outside the wall at (%.0f, %.0f)" % lot["c"])
        F, fwd, w, d = lot["F"], lot["fwd"], lot["w"], lot["d"]
        rx, rz = fwd[1], -fwd[0]
        hs_ = []
        for a_ in (-0.5, 0.0, 0.5):
            for b_ in (0.0, 0.5, 1.0):
                hs_.append(town.ground_y(F[0] + a_ * w * rx + b_ * d * fwd[0], F[1] + a_ * w * rz + b_ * d * fwd[1]))
        if lot["y"] - min(hs_) > 2.2:
            bad.append("a house has a base of %.1f m (at most 2.2 m) at (%.0f, %.0f)" % (lot["y"] - min(hs_), lot["c"][0], lot["c"][1]))
        if max(hs_) - lot["y"] > 2.6:
            bad.append("a house is buried %.1f m in the slope (at most 2.6 m) at (%.0f, %.0f)" % (max(hs_) - lot["y"], lot["c"][0], lot["c"][1]))
    for i, a in enumerate(lots):
        for b in lots[i + 1:]:
            if math.hypot(a["c"][0] - b["c"][0], a["c"][1] - b["c"][1]) < 0.35 * (a["r"] + b["r"]):
                bad.append("two houses on one place at (%.0f, %.0f)" % a["c"])
    if min(town.stats["damage"]) == 0:
        bad.append("B has not all three states of a house: %s" % town.stats["damage"])
    if len(town.S.tris) > 600000:
        bad.append("%d triangles (at most 600,000)" % len(town.S.tris))
    for st in town.streets:
        if st.length < 1.0:
            bad.append("a way of no length")
    # a paved way is on the ground: the cell under it is at most 0.75 m under its top; a stair is a solid that goes under the ground
    floating = 0
    for kind, x, z, y0, st in town.solids:
        if kind == "slab" and st.kind != "wall" and not any(o is not st and o.dist(x, z)[0] < o.hw + 2.5 for o in town.streets):
            g = town.ground_y(x, z)
            if (y0 + 0.6) - g > 1.2 and inside_wall(x, z, 0.0):
                floating += 1
                if floating <= 5:
                    bad.append("a paved way hangs %.1f m over the ground at (%.0f, %.0f)" % ((y0 + 0.6) - g, x, z))
        elif kind == "stair":
            pts = [st.at(st.length * t)[0] for t in (0.0, 0.5, 1.0)]
            ys = [st.at(st.length * t)[2] for t in (0.0, 0.5, 1.0)]
            for (px, pz), y in zip(pts, ys):
                g = town.ground_y(px, pz)
                if y0 > g + 0.1 and inside_wall(px, pz, 0.0) and g > -50:
                    bad.append("a stair does not go under the ground at (%.0f, %.0f)" % (px, pz))
    if floating > 5:
        bad.append("%d paved ways hang over the ground in all" % floating)
    # the ground has no hole under the wall and no edge in view
    if cam is not None:
        eye = cam.eye
        gy = town.ground_y(eye[0], eye[2])
        if eye[1] < min(gy, SEA_Y) + 0.8 and not (eye[2] < -61.0):
            bad.append("the eye of %s is %.1f m under the ground" % (name, gy + 0.8 - eye[1]))
        for lot in lots:
            if math.hypot(eye[0] - lot["c"][0], eye[2] - lot["c"][1]) < lot["r"] * 0.7 and lot["y"] - 1.0 < eye[1] < lot["y"] + 12.0:
                bad.append("the eye of %s is inside a house at (%.0f, %.0f)" % (name, lot["c"][0], lot["c"][1]))
        edge = 0
        for d in view_rays(cam):
            hit = None
            for t in np.arange(8.0, 1900.0, 14.0 if d[1] < -0.02 else 60.0):
                p_ = eye + d * t
                if p_[1] < SEA_Y and p_[2] < -60.0:
                    hit = p_
                    break
                if p_[1] < town.terrain.y(p_[0], p_[2]) and not inside_wall(p_[0], p_[2], 0.0):
                    hit = p_
                    break
            if hit is not None and (abs(hit[0]) > 880.0 or hit[2] > 880.0 or hit[2] < -1480.0):
                edge += 1
        if edge:
            bad.append("the edge of the ground is in view of %s (%d rays)" % (name, edge))
    return bad


def main(argv):
    out = os.path.join(HERE, "..", "..", "..", "docs", "images", "study")
    ss = 2
    if "--out" in argv:
        i = argv.index("--out")
        out = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    if "--ss" in argv:
        i = argv.index("--ss")
        ss = int(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    stats_only = "--stats" in argv or "--check" in argv
    run_check = "--check" in argv
    argv = [a for a in argv if a not in ("--stats", "--check")]
    failed_all = []
    keys = argv or list(VIEWS)
    for k in keys:
        if k not in VIEWS:
            raise SystemExit("no such view: %s (one of %s)" % (k, ", ".join(VIEWS)))
    os.makedirs(out, exist_ok=True)
    for k in keys:
        v = VIEWS[k]
        town = Town(cam_eye=v["cam"].eye, near=v["near"])
        dt = town.build()
        print("%s: %d lots (%d near, %d far; B damage %s), %d triangles, built in %.1f s" % (k, len(town.lots), town.stats["near"], town.stats["far"], town.stats["damage"], len(town.S.tris), dt), flush=True)
        if run_check:
            failed = check(town, k, v["cam"])
            failed_all += failed
            print("  %d checks of %s failed" % (len(failed), k), *failed, sep="\n    " if failed else "")
        if stats_only:
            continue
        for world in "AB":
            t = time.time()
            im = render(town.S, world, v["cam"], PAL, KINDS, hs.EMISSIVE, ss=ss, shadow_res=3072, shadow_box=v["box"], fog=v.get("fog", 0.012), ink_fade=(70.0, 360.0))
            v["cam"].W, v["cam"].H = 1400, 800
            save(im, os.path.join(out, "town_%s_%s.png" % (k, world)))
            print("  %s %s drawn in %.1f s" % (k, world, time.time() - t), flush=True)
    return 1 if failed_all else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
