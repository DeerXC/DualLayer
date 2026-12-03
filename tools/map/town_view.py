"""town_view.py - the plan of the whole map built as a town in volumes and drawn in flat colour and ink (docs/DESIGN.md 6.12 and 7.14): the streets of tools/map/map_graph.py, the
terrain between them, the houses along them (built with the parts of house_study.py: reveals, sills, voussoirs, shutters, balconies, tiles laid in rows, pergolas), the wall, the
Rock and the landmarks, in A and in B, drawn by render3d.py. It is a study: not the game and not the model of the town (tools/layout/city_model.py), with the coordinates of the plan
(x east, z north, y up; metres), so that what is judged here is the shape of the map and the look of its places before anything is modelled.

A house near the camera has the whole front of a house of house_study.py (about 3,000 to 5,000 triangles); the others are a box, a roof and rows of windows (about 100). What a house
is in B is one of three: whole (shutters hanging, a vine), its roof fallen in at one place, or its top storey gone (the storey is a part of A only, and B has its stumps and its heap).

    python tools/dlmap.py view quay walk ...     the views (overview, quay, harbour, market, walk, rock, outside, gate, cove, reveal_*) in A and in B (1 to 4 minutes each)
    python tools/dlmap.py check --full            builds the scene of each view and holds it to its checks (about 40 s each)
"""
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import house_study as hs  # noqa: E402
import landmarks as lm  # noqa: E402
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
            "foam": (0.95, 0.96, 0.93), "banner_sf": (0.26, 0.40, 0.62), "banner_w": (0.30, 0.52, 0.34), "banner_e": (0.78, 0.50, 0.20), "banner_n": (0.52, 0.34, 0.62), "banner_r": (0.76, 0.24, 0.20)})
KINDS.update({k: "plaster" for k in ("plaster_sand", "plaster_teal", "plaster_ochre", "plaster_pink", "plaster_blue", "plaster_terra", "plaster_pale", "plaster_grey", "plaster_brick",
                                     "terr_sf", "terr_w", "terr_e", "terr_n", "terr_r", "sand", "scrub", "pine")})
PAL.update({"mast": PAL["iron"], "mast_glass": PAL["glass"], "ramp": PAL["stone_dark"]})
PAL.update({"paving": PAL["ground"], "kerb": PAL["stone"]})          # the paving and the kerb laid on the carved ground of a way: drawn, not solid
KINDS.update({"paving": KINDS.get("ground", "stone"), "kerb": KINDS.get("stone", "stone")})
PAL.update({"tread_" + k: v for k, v in list(PAL.items())})
KINDS.update({"tread_" + k: v for k, v in list(KINDS.items())})
KINDS.update({"foam": "plaster", "slate": "tile", "slate_far": "tile", "roof_dark": "tile", "rock": "stone", "rock_dark": "stone"})

# The language of each district (docs/DESIGN.md 7.16): what its houses are made of, how tall they are, what is on their roofs and what stands at their doors.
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
WALL = [(60, -62.5), (60, -50), (88, -22), (96, 12), (88, 38), (62, 58), (30, 64), (36, 78), (32, 98), (12, 106), (-6, 98), (-10, 74), (-20, 65), (-52, 58), (-74, 38), (-88, 10), (-88, -30), (-58, -56), (-58, -62.5)]   # the south edge is the sea wall; the north has the cliff citadel (the watch post and the night bell tower stand inside it)
LOCKS = ["l1", "l2", "l3", "l4"]
CELL = 1.5           # the cells of the base layer of the ground inside the wall (the terraces, the lots)
RIM_IN = 23.55       # the inner edge of the rim of the Rock: the walls of the gorge stand inside it (the cells of the old ground reached this far)
VCELL = 0.75         # the vertices of the ground field: half a cell, so that a terrace step is a slope one VCELL wide (land_field)
SEA_Y = -7.3         # the water
QUAY_Y = -6.0        # the paving of the quay, 1.3 m over the water
STEP = 1.75          # the height of a terrace step of the ground inside the wall
WALK_H = 5.5         # the walk of the wall over the ground inside it (more where the ground is low)
DITCH_W = 10.0       # the floor of the ditch at the foot of the wall: from the line of the wall to its counterscarp (8 m clear of the wall)
SCARP_H = 4.5        # the counterscarp: the outer wall of the ditch, rising from its floor in under a metre (no body that jumps 1.8 m climbs it)
JUMP = 1.8           # the full jump of the body (docs/DESIGN.md 3.7)
GATE = (-63.0, 48.0)  # the land gate, on the north-west edge of the wall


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

    def __init__(self, a, b, kind, moments, bend=1.0):
        self.a, self.b, self.kind, self.moments = a, b, kind, moments
        xa, za, ya = mg.place(a)
        xb, zb, yb = mg.place(b)
        self.ya, self.yb = ya, yb
        self.flat_a = 7.0 if mg.NODES[a][5] == "hub" and mg.NODES[a][1] != "R" and kind not in ("stair", "wall") else 0.0
        self.flat_b = 7.0 if mg.NODES[b][5] == "hub" and mg.NODES[b][1] != "R" and kind not in ("stair", "wall") else 0.0
        mx, mz = (xa + xb) / 2.0, (za + zb) / 2.0
        L = math.hypot(xb - xa, zb - za)
        wobble = 0.0 if kind in ("stair", "wall", "link", "lift") else bend * min(3.0, 0.12 * L) * (h01(len(a), xa, zb) - 0.5) * 2.0
        nx, nz = -(zb - za) / (L + 1e-9), (xb - xa) / (L + 1e-9)
        self.pts = [(xa, za), (mx + nx * wobble, mz + nz * wobble), (xb, zb)]
        self.hw = HALF_WIDTH.get(kind, 1.4)
        self.cum = [0.0]
        for p, q in zip(self.pts, self.pts[1:]):
            self.cum.append(self.cum[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
        self.length = self.cum[-1]
        if kind == "stair":                              # a stair starts and ends on a landing, as long as its flight stays within 32 degrees (docs/DESIGN.md 11)
            land = max(0.0, min(LANDING, (self.length - abs(yb - ya) / math.tan(math.radians(32.0))) / 2.0))
            self.flat_a = self.flat_b = land
        self.fa = min(self.flat_a, 0.4 * self.length)
        self.fb = min(self.flat_b, 0.4 * self.length)

    def height(self, s):
        """The height of the way at the distance s along it (level for the last 7 m next to a square)."""
        lo, hi = self.fa, self.length - self.fb
        if hi - lo < 1e-6:
            return self.ya
        t = min(1.0, max(0.0, (s - lo) / (hi - lo)))
        if self.fa > 0.0 and self.fb > 0.0 and self.kind != "stair":
            t = t * t * (3.0 - 2.0 * t)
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


def barycentric(x, z, xz):
    """The barycentric weights of (x, z) in the triangle of the points xz."""
    (x0, z0), (x1, z1), (x2, z2) = xz
    d = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
    a = ((z1 - z2) * (x - x2) + (x2 - x1) * (z - z2)) / d
    b = ((z2 - z0) * (x - x2) + (x0 - x2) * (z - z2)) / d
    return (a, b, 1.0 - a - b)


def clip_by(poly, vals):
    """Cuts a convex polygon (points as barycentric weights) by the linear function with the values `vals` at the corners of its triangle: (the part where it
    is negative, the part where it is positive, the cut segment (wa, wb) or None)."""
    f = [p[0] * vals[0] + p[1] * vals[1] + p[2] * vals[2] for p in poly]
    neg, pos, cut = [], [], []
    n = len(poly)
    for q in range(n):
        p, fp = poly[q], f[q]
        r, fr = poly[(q + 1) % n], f[(q + 1) % n]
        (neg if fp < 0.0 else pos).append(p)
        if (fp < 0.0) != (fr < 0.0):
            t = fp / (fp - fr)
            m = tuple(p[c] + (r[c] - p[c]) * t for c in range(3))
            neg.append(m)
            pos.append(m)
            cut.append(m)
    neg = neg if len(neg) >= 3 else []
    pos = pos if len(pos) >= 3 else []
    return neg, pos, (tuple(cut[:2]) if len(cut) >= 2 and neg and pos else None)


def street_field(st, X, Z):
    """Street.dist for arrays of points: (the distance from the way, the height of the way at the nearest place)."""
    best_d = np.full(np.shape(X), np.inf)
    best_s = np.zeros(np.shape(X))
    for i in range(2):
        p, q = st.pts[i], st.pts[i + 1]
        vx, vz = q[0] - p[0], q[1] - p[1]
        L2 = vx * vx + vz * vz + 1e-12
        t = np.clip(((X - p[0]) * vx + (Z - p[1]) * vz) / L2, 0.0, 1.0)
        d = np.hypot(X - (p[0] + t * vx), Z - (p[1] + t * vz))
        s = st.cum[i] + t * (st.cum[i + 1] - st.cum[i])
        take = d < best_d
        best_d = np.where(take, d, best_d)
        best_s = np.where(take, s, best_s)
    lo, hi = st.fa, st.length - st.fb
    if hi - lo < 1e-6:
        return best_d, np.full(np.shape(X), st.ya)
    t = np.clip((best_s - lo) / (hi - lo), 0.0, 1.0)
    if st.fa > 0.0 and st.fb > 0.0 and st.kind != "stair":
        t = t * t * (3.0 - 2.0 * t)
    return best_d, st.ya + (st.yb - st.ya) * t


# the half widths of the ways (docs/DESIGN.md 7.11 R6: a lane is 2.4 to 3 m; a gate passes a cart; the walk of the wall is narrow)
HALF_WIDTH = {"walk": 1.5, "gate": 1.5, "stair": 1.4, "wall": 1.3, "link": 1.4, "bonly": 1.4, "aonly": 1.2}
LANDING = 1.5        # UNITS: metres of level ground at each end of a stair
JUNCTION = 5.0       # UNITS: metres past their half widths within which two ways that share a place meet (a junction)
CLEAR = 0.6          # UNITS: metres: two ways that do not meet keep at least this much between their edges (a wall, a parapet)


def way_overlaps(a, b, step=0.5):
    """Where two ways come within their half widths and CLEAR of each other away from a place they share: [(x, z, the difference of their heights)]. Near a
    shared place they meet on purpose (a junction)."""
    shared = [mg.place(n) for n in {a.a, a.b} & {b.a, b.b}]
    out = []
    k = 1
    while k * step < a.length:
        (x, z), _, ya = a.at(k * step)
        k += 1
        if any(math.hypot(x - p[0], z - p[1]) < a.hw + b.hw + JUNCTION for p in shared):
            continue
        d, yb, _ = b.dist(x, z)
        if d < a.hw + b.hw + CLEAR:
            out.append((x, z, abs(ya - yb)))
    return out


def way_conflicts(streets=None):
    """Every pair of built ways that come together away from a place they share: [(the larger difference of height, how many places of 0.5 m, way, way,
    x, z)]. Two ways meet only at a place of the plan (a junction); where the plan crosses two ways at different heights it says so (a bridge, a roof) and
    those are not built on the ground. `dlmap check` fails on any."""
    streets = make_streets() if streets is None else streets
    out = []
    for i, a in enumerate(streets):
        for b in streets[i + 1:]:
            o = way_overlaps(a, b)
            if o:
                out.append((max(p[2] for p in o), len(o), "%s-%s %s" % (a.a, a.b, a.kind), "%s-%s %s" % (b.a, b.b, b.kind), o[0][0], o[0][1]))
    return sorted(out, reverse=True)


def make_streets():
    """The ways of the plan that are built on the ground. Each way that may bend (docs/DESIGN.md 7.13: streets follow the ground, not a ruler) bends as far as it
    can without coming near another way: the full bend, half of it, or none."""
    out = []
    for a, b, kind, moments, _ in mg.EDGES:
        if kind in ("roof", "drop", "lift", "aonly", "bonly", "link", "arcade"):
            continue
        xa, za, _ = mg.place(a)
        xb, zb, _ = mg.place(b)
        if math.hypot(xb - xa, zb - za) < 1.0:
            continue                      # a stair inside a tower: it has no place on the ground
        if mg.NODES[a][4] < -3.5 and mg.NODES[a][1] == "SF" and za < -62.5 or mg.NODES[b][4] < -3.5 and zb < -62.5:
            continue                      # the quay is paved by the harbour
        out.append((a, b, kind, moments))
    straight = [Street(a, b, k, m, 0.0) for a, b, k, m in out]
    built = []
    for n, (a, b, k, m) in enumerate(out):
        others = straight[:n] + straight[n + 1:]
        base = len([1 for o in others for _ in way_overlaps(straight[n], o)])
        for bend in (1.0, 0.5, 0.0):
            st = Street(a, b, k, m, bend)
            if bend == 0.0 or len([1 for o in others for _ in way_overlaps(st, o)]) <= base:
                break
        built.append(st)
    return built


# ------------------------------------------------------------------------------------------------------------------------------------- the ground
# the north scarp (docs/DESIGN.md 7.16, the ground): a face of dressed masonry between the middle tier and the upper, so that the three tiers read from the sea. Two
# runs, west and east of the theatre, whose platform (a pad of 26 m) is the scarp between them. Each run is (x, z of the line, height under it, height over it), west to
# east; the plan crosses it only by drops and links, and the wall walk goes round it.
SCARPS = [[(-74.0, 38.0, 14.0, 24.0), (-55.0, 36.0, 14.0, 24.0), (-30.0, 40.0, 15.5, 26.0), (-8.0, 40.0, 17.0, 26.0)],
          [(44.0, 32.0, 19.0, 26.0), (60.0, 35.0, 19.0, 26.0), (80.0, 36.5, 21.0, 29.0)]]   # the east run ends short of wall tower 3: from there the town wall is the face, and the ways to the tower keep their stairs
SCARP_HOLD = 4.0     # UNITS: metres from the line: the ground is held fully to the level of its side
SCARP_FADE = 10.0    # UNITS: metres from the line: from here on the ground is the plan's
SCARP_TERRACE = 6.0  # UNITS: metres north of the line kept free of houses, so the face is not hidden by a row of houses on its edge
SCARP_STEP = 3.0     # UNITS: metres of a bay of the face along its line
SCARP_GAP = 2.5      # UNITS: metres of the face left open on each side of a way that crosses it (over the half width of the way)


def scarp_at(x):
    """(z of the line, level under it, level over it) at x, or None where no run is."""
    for run in SCARPS:
        for (x0, z0, lo0, hi0), (x1, z1, lo1, hi1) in zip(run, run[1:]):
            if x0 <= x <= x1:
                t = (x - x0) / (x1 - x0)
                return z0 + (z1 - z0) * t, lo0 + (lo1 - lo0) * t, hi0 + (hi1 - hi0) * t
    return None


def scarp_grid(X, Z, Y):
    """Y held to the levels of the scarp near its line (arrays)."""
    for run in SCARPS:
        xs = np.array([p[0] for p in run])
        zl = np.interp(X, xs, [p[1] for p in run])
        lo = np.interp(X, xs, [p[2] for p in run])
        hi = np.interp(X, xs, [p[3] for p in run])
        d = Z - zl
        w = 1.0 - np.clip((np.abs(d) - SCARP_HOLD) / (SCARP_FADE - SCARP_HOLD), 0.0, 1.0)
        w = np.where((X < xs[0]) | (X > xs[-1]), 0.0, w * w * (3.0 - 2.0 * w))
        held = np.where(d < 0.0, np.minimum(Y, lo), np.maximum(Y, hi))
        Y = Y + (held - Y) * w
    return Y


def scarp(x, z, y):
    return float(scarp_grid(np.array([x]), np.array([z]), np.array([y]))[0])


def scarp_side(x, z):
    """The signed distance north of the scarp at x (None where no run is)."""
    a = scarp_at(x)
    return None if a is None else z - a[0]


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
            y = -6.0 if z < -60 else (4.0 + 0.08 * max(0.0, z) + 0.10 * max(0.0, x - 40) if x > -30 else 3.0 + 9.0 * smooth01(-20.0, 60.0, z) + 0.1 * max(0.0, z))   # low on the south-west: no mountain beside the harbour
            ring.append((x, z, y))
        along = []                                            # the ground takes its height from the ways: a point every 4 m along each, so that no street stands far over or under the ground beside it
        for st in self.streets:
            for k in range(int(st.length / 4.0) + 1):
                pc, _, y = st.at(min(st.length, 4.0 * k))
                along.append((pc[0], pc[1], y))
        self.ctrl = np.vstack([self.nodes, np.array(ring, float)] + ([np.array(along, float)] if along else []))
        self.lots = []
        self.hubs = [(v[2], v[3], v[4]) for v in mg.NODES.values() if v[5] == "hub" and v[1] != "R"]

    def hill(self, x, z):
        d2 = (self.ctrl[:, 0] - x) ** 2 + (self.ctrl[:, 1] - z) ** 2 + 9.0
        w = 1.0 / d2 ** 1.25
        return float((w * self.ctrl[:, 2]).sum() / w.sum())

    def y(self, x, z):
        """The smooth ground of the plan (before the terraces): the hills, the ways cut into them, the squares."""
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
        return scarp(x, z, y0)


# ------------------------------------------------------------------------------------------------------------------------------------- houses
def frame_into(S, mark, F, fwd, base_y, w):
    """Puts what was built since `mark` in a frame with the front wall on z = 0, x from 0 to w, y from 0 at the place F (x, z) facing fwd, base_y high."""
    rx, rz = fwd[1], -fwd[0]
    for i in range(mark, len(S.tris)):
        T = S.tris[i]
        X = T[:, 0] - w / 2.0
        Z = T[:, 2]
        S.tris[i] = np.stack([F[0] + X * rx + Z * fwd[0], base_y + T[:, 1], F[1] + X * rz + Z * fwd[1]], axis=1)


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
            S.retag(roof_first, "A")
            gx = 0.3 + (w - 1.6) * rnd(17)
            hs.roof_gable(-0.25, w + 0.25, -0.45, yE, zr, yR, st["roof"], rows=True, gap=(gx, gx + 1.3 + 0.8 * rnd(18)), world="B")
            S.box(gx, gx + 1.3, H - 0.3, H + 0.08, 0.7, 2.6, "debris", "B")
    if damage == 2 and nf >= 2:
        # the top storey and the roof are of A; in B the storey under it ends in stumps of wall and a slab, and what fell is a heap in the street
        S.retag(roof_first, "A")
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
        S.retag(first + 0, "both")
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
    top = S.mark()
    if damage == 2 and nf >= 2:
        S.box(0.0, w, topH, H, 0.0, d, mat)
        S.retag(top, "A")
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
                S.retag(wm, "A")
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
            S.retag(rm, "A")
        elif damage == 1:
            S.retag(rm, "A")
            gx = 0.2 + (w - 1.4) * h01(seed, 3)
            S.prism_x([(-0.4, H), (zr, yR), (d + 0.4, H)], -0.25, gx, st["roof_far"], "B")
            S.prism_x([(-0.4, H), (zr, yR), (d + 0.4, H)], gx + 1.4, w + 0.25, st["roof_far"], "B")
    return H


# ------------------------------------------------------------------------------------------------------------------------------------- the ground outside the wall, solids
TOWER = (0.0, 8.5, 14.0)                         # the tower of the Rock: x, z and the floor of its foot (the signal mast stands on it)
SEA_GATE = (0.0, -64.9)                          # the portcullis of the sea gate: x of its middle and z of its plane, in the arch of the sea wall (1.9 m each side, its apex at -0.7)
HEAP_X = 11.0                                    # the middle of the heap of wreck across the quay in B (puzzle T1): between the start and the winch
WINCH = (3.4, -66.8)                             # the winch of the sea gate on the quay, east of the arch (its handle: puzzle T3)
QUAY_X0, QUAY_X1, QUAY_Z0 = -44.0, 40.0, -81.0      # the quay: a platform between two walls of stone, 18 m deep, from the sea wall to the water's edge
BAY_XC = (QUAY_X0 + QUAY_X1) / 2.0
COVE = (-92.0, -176.0, 20.0)      # the cove of the west shore: a beach, a jetty and a hamlet of fishermen (seen from the quay and the mole, never reached)


def wall_dist(x, z):
    return min(seg_dist(x, z, WALL[i], WALL[(i + 1) % len(WALL)]) for i in range(len(WALL)))


def smooth01(e0, e1, v):
    t = min(1.0, max(0.0, (v - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def value_noise(x, z, scale, seed=0):
    """A smooth value noise: 0 .. 1, features of about `scale` metres."""
    gx, gz = x / scale, z / scale
    i, j = math.floor(gx), math.floor(gz)
    fx, fz = gx - i, gz - j
    fx, fz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
    a, b, c, d = h01(i, j, seed), h01(i + 1, j, seed), h01(i, j + 1, seed), h01(i + 1, j + 1, seed)
    return (a * (1 - fx) + b * fx) * (1 - fz) + (c * (1 - fx) + d * fx) * fz


def bay_half(z):
    """The half width of the water at z: the width of the quay at the wall, opening to the sea beyond the mouth of the harbour."""
    return 43.0 + 0.55 * max(0.0, -100.0 - z)


class WallModel:
    """The wall as data (docs/DESIGN.md 7.16, rule 15): a sample every 1.5 m along it (the sea wall of the harbour is made with the harbour) with its outward normal, the height of
    its walk, the floor of the ditch at its foot and what is seen of it from the ditch. The wall is high from outside and low from inside: the walk is 5.5 m over the ground inside
    (more where that is low) and the ditch is cut 20 m under it (26 in the north), so that the town stands on a rock over its valley and the wall is a cliff of masonry.
    It is also the one source of truth: the terrain, the wall, the counterscarp, the checks and the proof that no way leads out of the town all read it."""

    def __init__(self, ground, wall_streets):
        pts, nrm, edge = [], [], []
        n = len(WALL)
        for i in range(n):
            a, b = WALL[i], WALL[(i + 1) % n]
            if a[1] == b[1] == -62.5:
                continue
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            m = max(1, int(L / 1.5))
            for k in range(m):
                pts.append((a[0] + (b[0] - a[0]) * k / m, a[1] + (b[1] - a[1]) * k / m))
                nrm.append((uz, -ux))                                # outward (the wall runs counter-clockwise)
                edge.append(i)
        pts.append(WALL[-1])
        nrm.append(nrm[-1])
        edge.append(edge[-1])
        self.P = np.array(pts, float)
        self.N = np.array(nrm, float)
        self.E = np.array(edge, int)
        g = np.array([ground.y(x, z) for x, z in pts], float)
        raw = np.empty(len(pts))
        for k, (x, z) in enumerate(pts):
            wh = WALK_H + 3.5 * smooth01(6.0, -4.0, g[k])
            top = g[k] + wh
            for w_ in wall_streets:
                d, yw, _ = w_.dist(x, z)
                if d < 7.0:
                    top = max(top, yw - 0.1)
            raw[k] = top
        r = 5
        avg = np.array([raw[max(0, k - r):k + r + 1].mean() for k in range(len(raw))])
        self.G = g
        self.TOP = np.maximum.reduce([avg, g + WALK_H - 0.7, raw])
        z = self.P[:, 1]
        self.HVIS = 21.0 + 5.0 * np.array([smooth01(30.0, 60.0, v) for v in z]) - 7.0 * np.array([smooth01(-25.0, -50.0, v) for v in z])
        fl = np.maximum(self.TOP - self.HVIS, SEA_Y - 0.6)
        wet = np.array([smooth01(-40.0, -50.0, v) for v in z])               # towards the sea the ditch is the sea: the moat of the two corners of the harbour is full of it, so that no body that falls from the wall finds ground there
        fl = np.array([fl[max(0, k - 6):k + 7].mean() for k in range(len(fl))])                     # the floor of the ditch runs smoothly along the wall
        self.FLOOR = fl * (1.0 - wet) + (SEA_Y - 0.9) * wet
        self.ng = len(self.P)

    def nearest(self, x, z):
        d2 = (self.P[:, 0] - x) ** 2 + (self.P[:, 1] - z) ** 2
        k = int(np.argmin(d2))
        return k, math.sqrt(float(d2[k]))

    def side(self, x, z, k):
        """The signed distance of (x, z) from the wall line near sample k: positive outside."""
        return (x - self.P[k, 0]) * self.N[k, 0] + (z - self.P[k, 1]) * self.N[k, 1]


class Terrain:
    """The land and the water outside the wall: a ditch at the foot of the wall (a floor of 6 m, and a counterscarp of 4.5 m that no body climbs), a valley round the town that falls
    away from it and rises again to the mountains, the banks of the bay (rock beside the walls of the quay that sinks to the ground behind it by the corner towers), the headland of
    the lighthouse and the rocks of the west bank. One function, so that the harbour, the views and the checks all read the same ground."""

    def __init__(self, ground, wall_streets):
        self.g = ground
        self.wm = WallModel(ground, wall_streets)
        gk, _ = self.wm.nearest(*GATE)                                # the road of the land gate: an embankment that climbs from the valley to the far side of the ditch, level with the sill
        self.road_c = (float(self.wm.P[gk, 0]), float(self.wm.P[gk, 1]))
        self.road_n = (float(self.wm.N[gk, 0]), float(self.wm.N[gk, 1]))
        self.road_y = float(self.wm.G[gk]) - 0.8

    def ridge(self, x, z, scale, seed):
        """0 .. 1: a ridged noise (a line of crests and the valleys between them), features of about `scale` metres."""
        return 1.0 - abs(2.0 * value_noise(x, z, scale, seed) - 1.0)

    def raw(self, x, z):
        """The hills before the ditch and the valley are cut: the ground of the plan under the town, a backdrop of ridge to the north of the cliff, and the mountains far off."""
        r = math.hypot(x, z)
        y = self.g.hill(x, z) + 38.0 * smooth01(80.0, 150.0, z) * (0.55 + 0.45 * self.ridge(x, z, 110.0, 12)) + 110.0 * smooth01(170.0, 560.0, r) * (0.30 + 0.70 * self.ridge(x, z, 260.0, 13))
        amp = 0.8 + 11.0 * smooth01(50.0, 210.0, r)
        return y + amp * (value_noise(x, z, 41.0, 3) - 0.5) + 0.4 * amp * (value_noise(x, z, 13.0, 4) - 0.5)

    def scarp_abs(self, x, z):
        """The level of the counterscarp at (x, z): 4.5 m over the highest floor of the ditch within 19 m of it along the wall, so that it stands 4.5 m over the floor wherever the floor
        rises or the wall turns (at a reflex corner the two ditches meet) and no body that walks the ditch can step out of it."""
        wm = self.wm
        d2 = (wm.P[:, 0] - x) ** 2 + (wm.P[:, 1] - z) ** 2
        near = d2 <= (DITCH_W + 9.0) ** 2
        if not near.any():
            return float(wm.FLOOR[int(np.argmin(d2))]) + SCARP_H
        return float(wm.FLOOR[near].max()) + SCARP_H

    def land(self, x, z):
        """The ground outside the wall: the floor of the ditch at the wall, the counterscarp, then the valley that falls away from the town and rises to the hills."""
        wm = self.wm
        k, d = wm.nearest(x, z)
        fl = float(wm.FLOOR[k])
        if d <= DITCH_W:
            return fl
        cs = self.scarp_abs(x, z)
        if d <= DITCH_W + 0.05:
            return fl + (cs - fl) * smooth01(DITCH_W, DITCH_W + 0.05, d)
        y = self.raw(x, z)
        valley = 11.0 * smooth01(-42.0, -18.0, z) * math.exp(-((d - 56.0) / 26.0) ** 2) * smooth01(DITCH_W + 14.0, DITCH_W + 36.0, d)
        foot = 26.0 * smooth01(70.0, 175.0, d) * (0.30 + 0.70 * self.ridge(x, z, 85.0, 14)) * smooth01(-30.0, 10.0, z)       # the foothills: they rise from the valley, in ridges and spurs, from 70 m out
        base = cs + (y - cs) * smooth01(DITCH_W + 3.0, 135.0, d) - valley + foot
        if d < DITCH_W + 14.0:
            base = max(base, cs)
        rx, rz = x - self.road_c[0], z - self.road_c[1]
        along = rx * self.road_n[0] + rz * self.road_n[1]
        lat = abs(-rx * self.road_n[1] + rz * self.road_n[0])
        if DITCH_W + 0.5 <= along <= 80.0 and lat < 16.0:               # the embankment of the road: 10 m wide on top, revetted sides that fall 1.2 m in 1, falling by 1 in 3 away from the
            level = self.road_y - 0.32 * (along - DITCH_W - 0.5)        # gate (steep, so that the ground beside the gate stays 5 m under the walk: docs/DESIGN.md 7.16, rule 15)
            base = max(base, level - max(0.0, lat - 5.0) * 1.2)
        return max(base, cs - 9.0 * smooth01(-30.0, 0.0, z), SEA_Y + 1.4 if z > -40.0 else -1e9)

    def y(self, x, z):
        land = self.land(x, z)
        if z > -45.0:
            return land
        k, dwall = self.wm.nearest(x, z)
        if dwall <= DITCH_W + 0.05:
            return land                                         # the ditch is the ditch, to the sea: at the two corners of the harbour it is the sea
        t = smooth01(-45.0, -58.0, z)
        w, ax = bay_half(z), abs(x - BAY_XC)
        shore = SEA_Y - 1.8 + 4.5 * max(0.0, ax - w) + 3.5 * (value_noise(x, z, 17.0, 5) - 0.5) * smooth01(w, w + 30.0, ax)
        dq = max(0.0, QUAY_X0 - 3.2 - x, x - (QUAY_X1 + 3.2))                     # the distance from the outer face of the nearer wall of the quay
        shore = min(shore, max(land, QUAY_Y + 9.0 * (1.0 - smooth01(2.0, 22.0, dq))) + 0.4)   # rock beside the walls of the quay (as high as their tops) that sinks to the ground behind
        y = land * (1 - t) + shore * t
        if z < -50.0:
            y += (2.4 * (value_noise(x, z, 6.0, 8) - 0.5) + 1.2 * (value_noise(x, z, 2.7, 9) - 0.5)) * smooth01(SEA_Y + 1.0, SEA_Y + 9.0, y)
            y += 17.0 * math.exp(-(((x - 86.0) / 20.0) ** 2 + ((z + 104.0) / 22.0) ** 2))          # the headland of the lighthouse
            y += 8.0 * math.exp(-(((x + 74.0) / 12.0) ** 2 + ((z + 98.0) / 10.0) ** 2))             # the rocks of the west bank
        if dwall < DITCH_W + 14.0:
            y = max(y, self.scarp_abs(x, z))                    # near the wall the ground is never lower than the counterscarp
        return y

    def material(self, x, z, slope):
        y = self.y(x, z)
        if y < SEA_Y + 2.6 and z < -50.0:
            return "sand" if math.hypot(x - COVE[0], z - COVE[1]) < COVE[2] else "rock_dark"      # the shore is wet rock, and sand only in the cove
        if y < SEA_Y + 0.9:
            return "sand"
        if slope > 1.25:
            return "rock"
        if slope > 0.92:
            return "rock_dark"
        return "grass"


def stair_solid(S, p0, p1, ya, yb, hw, world="both", mat="stone", cheek="stone_wall", cheeks=True, base=None):
    # The steps are of the material "tread_" + mat and the game draws them and does not stand on them; under the line of their noses is a ramp ("ramp") that it stands
    # on, as the body of the game has no step up (src/scene/Player.h: a riser is a wall; the model of the game did the same). town_export.py makes the treads an overlay.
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
    S.prism_x(prof, -hw, hw, "tread_" + mat, world)                    # the steps are drawn ...
    S.prism_x([(-L / 2, ya - 0.02), (L / 2, yb - 0.02), (L / 2, base), (-L / 2, base)], -hw + 0.02, hw - 0.02, "ramp", world)   # ... and the body walks the ramp under their noses
    if cheeks:                                            # the cheek walls stop short of each end, where the stair meets its landings and the ways that join there
        cut = min(1.5, 0.2 * L)
        c0, c1 = -L / 2 + cut, L / 2 - cut
        y0c, y1c = ya + (yb - ya) * cut / L + 0.85, yb - (yb - ya) * cut / L + 0.85
        for sx0, sx1 in ((hw, hw + 0.45), (-hw - 0.45, -hw)):
            S.prism_x([(c0, base), (c0, y0c), (c1, y1c), (c1, base)], sx0, sx1, cheek, world)
            S.prism_x([(c0, y0c), (c0, y0c + 0.12), (c1, y1c + 0.12), (c1, y1c)], sx0 - 0.06, sx1 + 0.06, "stone", world)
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


def boat(S, x, z, yaw, L, kind, seed, sunk=False, masts=1):
    """A boat of the harbour in the water at (x, z): a hull of four sections, gunwales, thwarts, mast(s) and a sail (a triangle). In B it is a wreck: half sunk, tilted, the mast
    broken and the sail gone. kind: hull colour (boat_hull, boat_blue, boat_white, boat_red). A long hull (L > 12) is a ship: a deck, a cabin aft and two masts."""
    y0 = SEA_Y + 0.18
    wid = 0.16 * L + 0.55
    m = S.mark()
    secs = [(-0.46 * L, -0.30 * L, 0.78 * wid, 1.05), (-0.30 * L, 0.18 * L, wid, 0.78), (0.18 * L, 0.36 * L, 0.74 * wid, 0.86), (0.36 * L, 0.50 * L, 0.30 * wid, 1.18)]
    if L > 12.0:
        secs = [(s_[0], s_[1], s_[2], s_[3] + 0.9) for s_ in secs]
    for (z0, z1, w, ysh) in secs:
        S.prism_x([(z0, y0 - 0.55), (z0, y0 + ysh * 0.9 - 0.2), (z1, y0 + ysh), (z1, y0 - 0.55)], -w / 2, w / 2, kind)
    S.box(-wid * 0.43, wid * 0.43, y0 + 0.62, y0 + 0.68, -0.32 * L, 0.30 * L, "wood")
    for k in range(3):
        zk = (-0.18 + 0.18 * k) * L
        S.box(-wid * 0.5, wid * 0.5, y0 + 0.78, y0 + 0.86, zk, zk + 0.28, "wood")
    S.box(-wid * 0.5, wid * 0.5, y0 + 0.90, y0 + 0.97, -0.46 * L, 0.36 * L, "wood_old")
    zs = [0.05 * L] if L <= 12.0 else [-0.2 * L, 0.18 * L]
    if L > 5.0:
        for zz in zs:
            S.cyl(0.0, zz, 0.06 if L <= 12.0 else 0.11, y0 + 0.6, y0 + 0.6 + (0.3 if sunk else 0.66) * L, 6, "wood")
            if not sunk:
                S.tri((0.0, y0 + 1.3, zz + 0.05), (0.0, y0 + 0.5 + 0.62 * L, zz + 0.05), (0.0, y0 + 1.3, zz + 0.36 * L), "sail")
                if L > 12.0:
                    S.box(-0.9, 0.9, y0 + 0.5 + 0.45 * L, y0 + 0.5 + 0.47 * L, zz - 0.04, zz + 0.04, "wood")
    if L > 12.0:                                                                                           # the cabin aft and a flag
        S.box(-wid * 0.36, wid * 0.36, y0 + 1.0, y0 + 2.6, -0.45 * L, -0.30 * L, "plaster_pale")
        S.box(-wid * 0.4, wid * 0.4, y0 + 2.6, y0 + 2.75, -0.46 * L, -0.29 * L, "wood")
    ang = math.degrees(yaw)
    if sunk:
        S.rot(m, (0, y0, 0), (0, 0, 1), 24.0 + 18.0 * h01(seed, 3) * (1 if h01(seed, 4) < 0.5 else -1))
        S.rot(m, (0, y0, 0), (1, 0, 0), 7.0 + 8.0 * h01(seed, 5))
        S.shift(m, (0, -0.55, 0))
    S.rot(m, (0, 0, 0), (0, 1, 0), -ang)
    S.shift(m, (x, 0, z))



# ------------------------------------------------------------------------------------------------------------------------------------- the town
class Town:
    def __init__(self, cam_eye=None, near=45.0):
        self.S = Scene()
        self.cam_eye = np.asarray(cam_eye, float) if cam_eye is not None else None
        self.near = near
        self.streets = make_streets()
        self.ground = Ground(self.streets)
        self.wall_streets = [s_ for s_ in self.streets if s_.kind == "wall"]
        self.terrain = Terrain(self.ground, self.wall_streets)
        self.wm = self.terrain.wm
        self.solids = []         # (what, x, z, the height of its underside, the way): what must stand on the ground (held by `check`)
        self.lots = []
        self.chambers = []
        # the flat places of the towers that are built in the world: (x, z, radius, height of the floor)
        self.stairs = [s_ for s_ in self.ground.streets if s_.kind == "stair"]
        self.pads = [(-52.0, 17.0, 5.5, 9.0), (84.0, 26.0, 6.0, 21.0), (40.0, 38.0, 3.2, 26.0), (22.0, 40.0, 19.0, 26.0)]
        self.keepout = [(GATE[0] + 3.4, GATE[1] - 3.7, 11.0)]          # the court inside the land gate: no house stands on it
        self.stats = {"near": 0, "far": 0, "damage": [0, 0, 0], "landmarks": 0}
        self.pier_gap = (-99.7, -104.3)         # the last 4.6 m of the west pier (puzzle_cards.py T4): z of the two ends of what is gone in B

    # ---- the lots: footprints of the houses and of the buildings of landmarks.py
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

    def overlaps(self, F, fwd, w, d, y, ignore_quay=False):
        probe = {"F": F, "fwd": fwd, "w": w, "d": d}
        mine = self.rect_points(F, fwd, w, d)
        for o in self.lots:
            if ignore_quay and o.get("quay"):
                continue
            if math.hypot(o["c"][0] - (F[0] + fwd[0] * d / 2), o["c"][1] - (F[1] + fwd[1] * d / 2)) > (max(w, d) + max(o["w"], o["d"])) * 0.75:
                continue
            m_ = 0.3 if abs(o["y"] - y) < 0.5 else 1.3         # houses at one height may stand close; at another the ground between them needs room
            if o.get("lm"):
                m_ = max(m_, 1.6)
            if any(self.rect_has(o, x, z, m_) for x, z in mine) or any(self.rect_has(probe, x, z, m_) for x, z in self.rect_points(o["F"], o["fwd"], o["w"], o["d"])):
                return True
        return False

    def lot_ok(self, corners, si, hubs, basins, nodes):
        sides = [scarp_side(x, z) for x, z in corners]
        if any(d is not None and abs(d) < 2.0 for d in sides) or (all(d is not None for d in sides) and min(sides) < 0.0 < max(sides)):
            return False                                     # a house does not stand across the north scarp
        if si >= 0 and min(x for x, _ in corners) > SCARPS[0][-1][0] and any(d is not None and 0.0 <= d < SCARP_TERRACE for d in sides):
            return False                                     # nor on the terrace at the top of the east run (a landmark may: it is one building, not a row): the face and its parapet read from the sea (7.16). The west
                                                             # run keeps its houses on the edge: they hide the mast and the clock tower from the wall lane, before the land gate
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
            if any(math.hypot(x - px, z - pz) < pr + 0.5 for px, pz, pr, py in self.pads) or any(math.hypot(x - kx, z - kz) < kr for kx, kz, kr in self.keepout):
                return False
        return True

    def lot_context(self):
        hubs = [(mg.NODES[i][2], mg.NODES[i][3]) for i in mg.NODES if mg.NODES[i][5] == "hub"]
        nodes = [(v[2], v[3]) for v in mg.NODES.values()]
        basins = [(mg.NODES[i][2], mg.NODES[i][3]) for i in LOCKS] + [(c["c"][0], c["c"][1]) for c in self.chambers]
        return hubs, nodes, basins

    def make_lots(self):
        self.chambers = self.lock_chambers()
        hubs, nodes, basins = self.lot_context()
        taken = []
        self.quay_row(taken)
        self.landmark_lots(hubs, nodes, basins)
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
        self.infill(taken, hubs, nodes, basins)

    # the sites of the buildings of landmarks.py: a target on the plan and a search outward for the nearest free ground that faces a way
    LM_SITES = (("fish_hall", (-13.0, -39.0)), ("tavern", (-15.0, -48.0)), ("market_hall", (-36.0, 19.0)), ("chapel", (-71.0, 5.0)),
                ("mill", (73.0, 1.0)), ("tannery", (31.0, 33.0)))

    def landmark_lots(self, hubs, nodes, basins):
        # the stage house of the theatre: fixed, its front to the seats (north)
        w, d = lm.BUILDERS["theatre_stage"][1:]
        F, fwd = (22.0, 37.8), (0.0, -1.0)
        self.lots.append({"F": F, "fwd": fwd, "w": w, "d": d, "y": 26.0, "seed": 9100, "c": (22.0, 35.3), "r": math.hypot(w, d) / 2.0, "lm": "theatre_stage"})
        streets = [s_ for s_ in self.streets if s_.kind != "wall"]
        for key, (tx, tz) in self.LM_SITES:
            fn, w, d = lm.BUILDERS[key]
            cands = [(tx, tz)] + [(tx + R * math.cos(math.radians(a)), tz + R * math.sin(math.radians(a))) for R in (2.0, 4.0, 6.0, 8.0, 10.0, 12.0, 14.0, 16.0, 18.0, 21.0, 24.0, 28.0, 32.0, 36.0) for a in range(0, 360, 20)]
            for (x, z) in cands:
                best = min(((st.dist(x, z)[0], st) for st in streets), key=lambda t: t[0])
                st = best[1]
                pc, tg, _ = st.at(st.dist(x, z)[2])
                fx, fz = x - pc[0], z - pc[1]
                fl = math.hypot(fx, fz)
                if fl < 1e-3:
                    continue
                fwd = (fx / fl, fz / fl)
                F = (x - fwd[0] * d / 2, z - fwd[1] * d / 2)
                if not self.lot_ok(self.rect_points(F, fwd, w, d, 4), -1, hubs, basins, nodes):
                    continue
                yy = self.terrace(x, z)
                if self.overlaps(F, fwd, w, d, yy):
                    continue
                self.lots.append({"F": F, "fwd": fwd, "w": w, "d": d, "y": yy, "seed": 9200 + len(self.lots), "c": (x, z), "r": math.hypot(w, d) / 2.0, "lm": key})
                break

    FORECOURT = 21.0                                     # the half width of the forecourt of the sea gate: no house stands within it
    QUAY_RUNS = ((QUAY_X0, -FORECOURT), (FORECOURT, QUAY_X1))     # the two runs of the sea front: from the west wall of the quay to the forecourt, and from it to the east wall

    def quay_row(self, taken):
        """The front of the town on the quay (docs/DESIGN.md 7.16, rule 14): not a row of houses but the buildings that a working harbour has on its quay, with fronts on the line of the sea wall,
        arcades and doors on the quay, the ground floor at the level of the paving. West of the forecourt of the sea gate the warehouse and the inn of the sailors; east of it the customs
        house. The houses of the town stand behind them, a terrace up, with their doors on the streets. Between the two runs the gate stands in its wall, between two tall towers,
        and in front of it the forecourt: no house touches the gate."""
        for key, x0, w, d in (("warehouse", QUAY_X0, 14.0, 8.0), ("tavern", QUAY_X0 + 14.0, 9.0, 8.0), ("customs", self.FORECOURT, QUAY_X1 - self.FORECOURT, 9.0)):
            cx = x0 + w / 2.0
            F = (cx, -64.6)
            r = math.hypot(w, d) / 2.0
            taken.append((cx, F[1] + d / 2, r))
            self.lots.append({"F": F, "fwd": (0.0, 1.0), "w": w, "d": d, "y": QUAY_Y + 0.15, "seed": 7100 + len(self.lots), "c": (cx, F[1] + d / 2), "r": r, "quay": True, "lm": key})

    def infill(self, taken, hubs, nodes, basins):
        """Houses in the ground between the ways. Candidates on a jittered grid are taken nearest to a way first, each facing the way, and kept where nothing else stands: houses on one
        terrace may touch; between two terraces the ground between them keeps 1.3 m (the alley). The houses make their own alleys."""
        streets = [s_ for s_ in self.streets if s_.kind != "wall"]
        cands = []
        for gz in np.arange(-57.0, 66.0, 2.6):
            for gx in np.arange(-88.0, 96.0, 2.6):
                x = gx + 2.2 * (h01(gx, gz, 1) - 0.5)
                z = gz + 2.2 * (h01(gx, gz, 2) - 0.5)
                if math.hypot(x, z) < 31.0 or not inside_wall(x, z, 5.0):
                    continue
                zone = 0.97 if z < -28 else (0.9 if x < -28 else (0.72 if x > 30 and z < 36 else 0.92))
                if h01(gx, gz, 3) > zone:
                    continue
                if any(math.hypot(x - hx, z - hz) < 9.0 for hx, hz in hubs) or any(math.hypot(x - bx, z - bz) < 12.5 for bx, bz in basins):
                    continue
                if any(math.hypot(x - px, z - pz) < pr + 1.5 for px, pz, pr, py in self.pads) or any(math.hypot(x - kx, z - kz) < kr for kx, kz, kr in self.keepout):
                    continue
                best = (1e9, None)
                for st in streets:
                    d_, ys, sp = st.dist(x, z)
                    if d_ < best[0]:
                        best = (d_, st)
                d0, st = best
                if d0 < st.hw + 2.6:
                    continue
                cands.append((d0, x, z, gx, gz, st))
        cands.sort(key=lambda c: c[0])
        for d0, x, z, gx, gz, st in cands:
            pc, tg, _ = st.at(st.dist(x, z)[2])
            fx, fz = x - pc[0], z - pc[1]                      # away from the way: from the front of the house to its back
            fl = math.hypot(fx, fz) + 1e-9
            fwd = (fx / fl, fz / fl)
            w = 4.2 + 3.0 * h01(gx, gz, 4)
            d = 5.6 + 2.6 * h01(gx, gz, 5)
            F = (x - fwd[0] * d / 2, z - fwd[1] * d / 2)
            r = math.hypot(w, d) / 2.0
            if any(o.dist(x, z)[0] < o.hw + 1.6 for o in streets):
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
            return 3 + (1 if u > 0.4 else 0)
        lo, hi = STYLE[self.district_at(*lot["c"])]["floors"]
        nf = lo + int(u * (hi - lo + 1)) % (hi - lo + 1) + (1 if h01(lot["seed"], 80) > 0.93 else 0)
        return max(1, min(nf, lot.get("maxfloors", 9)))

    # ---- the terraces: the ground inside the wall as flat cells with walls between them
    def terrace(self, x, z):
        """The height of the terrace that holds (x, z): the level of terrace_raw taken to steps of STEP (the field cuts the ground along the same levels)."""
        return round(self.terrace_raw(x, z) / STEP) * STEP

    def terrace_raw(self, x, z):
        """The ground of the plan before it is taken to steps, held within one step and a little of every stair beside it (3 m of distance for each further step),
        so that the wall between a stair and a terrace beside it is never much more than a step high."""
        g = self.ground.y(x, z)
        for st in self.stairs:
            d, ys, _ = st.dist(x, z)
            e = d - st.hw
            if e < 12.0:
                reach = STEP * (1.0 + max(0.0, e - 2.4) / 3.0)
                g = min(max(g, ys - 0.45 - reach), ys - 0.45 + reach)
        return g

    def terrace_raw_grid(self, X, Z):
        """terrace_raw for arrays of points."""
        G = self.ground
        P = np.stack([X.ravel(), Z.ravel()], axis=1)
        num = np.zeros(len(P))
        den = np.zeros(len(P))
        for c in G.ctrl:                                     # the hill: the weighted mean of the control points
            w = 1.0 / ((P[:, 0] - c[0]) ** 2 + (P[:, 1] - c[1]) ** 2 + 9.0) ** 1.25
            num += w * c[2]
            den += w
        y0 = (num / den).reshape(X.shape)
        bd = np.full(X.shape, np.inf)
        by = np.zeros(X.shape)
        for st in G.streets:
            d, ys = street_field(st, X, Z)
            take = d < bd
            bd, by = np.where(take, d, bd), np.where(take, ys, by)
        t = np.clip((bd - 2.2) / 9.0, 0.0, 1.0)
        t = t * t * (3.0 - 2.0 * t)
        y0 = np.where(bd < 30.0, by + (y0 - by) * t, y0)
        for (hx, hz, hy) in G.hubs:
            d = np.hypot(X - hx, Z - hz)
            t = np.clip((d - 7.0) / 6.0, 0.0, 1.0)
            y0 = np.where(d < 13.0, hy + (y0 - hy) * t * t * (3.0 - 2.0 * t), y0)
        y0 = scarp_grid(X, Z, y0)
        for st in self.stairs:
            d, ys = street_field(st, X, Z)
            e = d - st.hw
            reach = STEP * (1.0 + np.maximum(0.0, e - 2.4) / 3.0)
            y0 = np.where(e < 12.0, np.minimum(np.maximum(y0, ys - 0.45 - reach), ys - 0.45 + reach), y0)
        return y0

    def district_at(self, x, z):
        if not hasattr(self, "node_xy"):
            self.node_xy = np.array([(v[2], v[3]) for v in mg.NODES.values() if v[1] != "R"], float)
            self.node_d = [v[1] for v in mg.NODES.values() if v[1] != "R"]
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
            for sgn in (1.0, -1.0):
                px, pz = dz * sgn, -dx * sgn
                cx, cz = lx + px * 7.2, lz + pz * 7.2
                clear = inside_wall(cx, cz, 4.0)
                for a_ in np.linspace(-1.0, 1.0, 5):
                    for b_ in np.linspace(-1.0, 1.0, 5):
                        x = cx + dx * a_ * 5.6 + dz * b_ * 3.9
                        z = cz + dz * a_ * 5.6 - dx * b_ * 3.9
                        for st_ in self.streets:
                            if (st_.a, st_.b) not in ((i, j), (j, i)) and st_.dist(x, z)[0] < st_.hw + 1.2:
                                clear = False
                if clear:
                    out.append({"c": (cx, cz), "ax": (dx, dz), "hl": 5.6, "hw": 3.9, "y": ly})
                    break
        return out

    def compute_land(self):
        G = self.ground
        xs = np.arange(-120.0, 124.0 + CELL / 2, CELL)
        zs = np.arange(-62.5, 112.0 + CELL / 2, CELL)
        nx, nz = len(xs) - 1, len(zs) - 1
        H = np.full((nz, nx), np.nan)
        K = np.full((nz, nx), "", dtype=object)          # '' outside; void (the Rock and its gorge); hole (under a stair); else the kind of the top
        streets = G.streets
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
                for ch in self.chambers:
                    u = (cx - ch["c"][0]) * ch["ax"][0] + (cz - ch["c"][1]) * ch["ax"][1]
                    v = -(cx - ch["c"][0]) * ch["ax"][1] + (cz - ch["c"][1]) * ch["ax"][0]
                    if abs(u) < ch["hl"] + 0.6 and abs(v) < ch["hw"] + 0.6:
                        chamber = ch
                if chamber is not None and not (st_ is not None and dh < 1.0):
                    H[j, i], K[j, i] = chamber["y"] - 2.3, "basin"
                else:                                            # the base layer: the terraces; the ways, squares and stairs are written over it (land_field)
                    H[j, i] = self.terrace(cx, cz)
                    K[j, i] = "ground" if (hub is not None or (st_ is not None and dh < 2.4)) else "terr"
        for (px, pz, pr, py) in self.pads:                 # the flat places of the towers built in the world
            for j in range(max(0, int((pz - pr - zs[0]) // CELL)), min(nz, int((pz + pr - zs[0]) // CELL) + 2)):
                for i in range(max(0, int((px - pr - xs[0]) // CELL)), min(nx, int((px + pr - xs[0]) // CELL) + 2)):
                    if K[j, i] == "terr" and math.hypot(xs[i] + CELL / 2 - px, zs[j] + CELL / 2 - pz) < pr:
                        H[j, i] = py - 0.06
        claimed = set()
        for lot in self.lots:                                # the lots: flat under each house, on the height of its door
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
        self.land_field()
        for j in range(nz):                               # the cells keep the height of the field at their middle (the houses, the trees, the analysis)
            for i in range(nx):
                if K[j, i] not in ("", "void"):
                    H[j, i] = self.ground_y(xs[i] + CELL / 2, zs[j] + CELL / 2)

    # ---- the ground as one field (docs/ARCHITECTURE.md, The map tool): a grid of vertices VCELL apart over the town, each cell split in two triangles. Every
    # region of the ground is a signed distance on the vertices (negative inside) and a height: the Rock's gorge (nothing), its rim, the paved ground of the ways
    # and squares (one surface: each vertex takes the height of the nearest way or square), the basins of the locks, the pads of the towers and the lots of the
    # houses; what none of them holds is a terrace, the ground of the plan cut along the levels of STEP. Each triangle is cut along the zero lines of the
    # regions and the levels (linear in a triangle, so a cut is the same on both sides of an edge and the ground is closed), each piece is flat or follows its
    # way, and a cut between two heights is a vertical wall. The walls follow the contours and the edges of the ways, not the grid.
    def land_field(self):
        xs_w = [p[0] for p in WALL]
        zs_w = [p[1] for p in WALL]
        vx = np.arange(math.floor((min(xs_w) - 3.0) / VCELL) * VCELL, max(xs_w) + 3.0, VCELL)
        vz = np.arange(-61.0, max(zs_w) + 3.0, VCELL)
        X, Z = np.meshgrid(vx, vz)
        from matplotlib.path import Path
        inside = Path(np.asarray(WALL, float)).contains_points(np.stack([X.ravel(), Z.ravel()], axis=1)).reshape(X.shape)
        valid = inside.copy()
        for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):  # one vertex over the line of the wall (inside its body, hidden): the ground meets the wall
            valid |= np.roll(np.roll(inside, dj, 0), di, 1)
        regions = []                                          # (kind, signed distance, height array, material)
        r = np.hypot(X, Z)
        regions.append(("void", r - RIM_IN, None, None))
        regions.append(("rim", r - 27.3, np.full(X.shape, 14.0), "ground"))
        ws = np.full(X.shape, np.inf)                          # the paved ground: the ways (a stair: the ramp under its steps) and the squares
        wy = np.zeros(X.shape)
        for st in self.ground.streets:
            if st.kind == "wall":
                continue
            d, ys = street_field(st, X, Z)
            e = d - st.hw - (0.0 if st.kind == "stair" else 0.25)
            take = e < ws
            ws, wy = np.where(take, e, ws), np.where(take, ys - (0.02 if st.kind == "stair" else 0.0), wy)
        for (hx, hz, hy) in self.ground.hubs:
            e = np.hypot(X - hx, Z - hz) - 8.2
            take = (e < ws) & ~((ws < 0.0) & (e < 0.0))           # in a square the ways that run through it decide (they are level there)
            ws, wy = np.where(take, e, ws), np.where(take, hy - 0.05, wy)
        regions.append(("paved", ws, wy, "ground"))
        for ch in self.chambers:
            u = (X - ch["c"][0]) * ch["ax"][0] + (Z - ch["c"][1]) * ch["ax"][1]
            v = -(X - ch["c"][0]) * ch["ax"][1] + (Z - ch["c"][1]) * ch["ax"][0]
            regions.append(("basin", np.maximum(np.abs(u) - ch["hl"] - 0.6, np.abs(v) - ch["hw"] - 0.6), np.full(X.shape, ch["y"] - 2.3), "silt"))
        for (px, pz, pr, py) in self.pads:
            regions.append(("pad", np.hypot(X - px, Z - pz) - pr, np.full(X.shape, py - 0.06), None))
        for lot in self.lots:
            F_, fwd, w, d = lot["F"], lot["fwd"], lot["w"], lot["d"]
            rx, rz = fwd[1], -fwd[0]
            u = (X - F_[0]) * rx + (Z - F_[1]) * rz
            v = (X - F_[0]) * fwd[0] + (Z - F_[1]) * fwd[1]
            regions.append(("lot", np.maximum(np.abs(u) - (w / 2 + 1.0), np.maximum(-1.0 - v, v - d - 1.0)), np.full(X.shape, lot["y"] - 0.06), None))
        for k, (kind, sd, hgt, mat) in enumerate(regions):   # no vertex exactly on a cut: a cut through a vertex would be a piece of no area
            regions[k] = (kind, np.where(np.abs(sd) < 1e-4, 1e-4, sd), hgt, mat)
        G = self.terrace_raw_grid(X, Z)
        G = np.where(np.abs((G / STEP) % 1.0 - 0.5) < 1e-4, G + 2e-4, G)
        # the regions that touch each cell (a region with no vertex inside it in a cell has no part of it there)
        nzv, nxv = X.shape
        touch = [[] for _ in range((nzv - 1) * (nxv - 1))]
        for k, (_, sd, _, _) in enumerate(regions):
            m = np.minimum(np.minimum(sd[:-1, :-1], sd[:-1, 1:]), np.minimum(sd[1:, :-1], sd[1:, 1:])) < 0.0
            for c in np.flatnonzero(m):
                touch[c].append(k)
        self.vx, self.vz, self.Fvalid, self.regions, self.G, self.touch = vx, vz, valid, regions, G, touch

    def cell_triangles(self, j, i):
        """The two triangles of the cell (j, i) of the field as triples of vertex indices (j, i), split along its flatter diagonal of the ground."""
        G = self.G
        a, b, c, d = (j, i), (j, i + 1), (j + 1, i), (j + 1, i + 1)
        if abs(G[a] - G[d]) <= abs(G[b] - G[c]):
            return (a, c, d), (a, d, b)
        return (a, c, b), (b, c, d)

    def classify(self, tri, w, cands):
        """The piece of a point of a triangle (barycentric weights w) and the height of the ground there."""
        k = self.classify_piece(tri, w, cands)
        return k, self.piece_height(k, tri, w)

    def region_height(self, k, tri, w):
        h = self.regions[k][2]
        if h is None:
            return None
        return float(w[0] * h[tri[0]] + w[1] * h[tri[1]] + w[2] * h[tri[2]])

    def field_at(self, x, z):
        """The height of the ground at (x, z) as the mesh has it, or None where the field has nothing (outside the town, in the gorge)."""
        if not hasattr(self, "regions"):
            return None
        i = int(math.floor((x - self.vx[0]) / VCELL))
        j = int(math.floor((z - self.vz[0]) / VCELL))
        if not (0 <= i < len(self.vx) - 1 and 0 <= j < len(self.vz) - 1) or not self.Fvalid[j:j + 2, i:i + 2].all():
            return None
        for tri in self.cell_triangles(j, i):
            w = barycentric(x, z, [(self.vx[t[1]], self.vz[t[0]]) for t in tri])
            if min(w) >= -1e-9:
                k, h = self.classify(tri, w, self.touch[j * (len(self.vx) - 1) + i])
                return h
        return None

    def ground_y(self, x, z):
        if QUAY_X0 <= x <= QUAY_X1 and QUAY_Z0 <= z <= -61.0:
            return QUAY_Y                                         # the paving of the quay
        h = self.field_at(x, z)
        if h is not None:
            return h
        return self.ground.y(x, z) if inside_wall(x, z, 0.0) else self.terrain.y(x, z)

    def way_height(self, x, z, fallback):
        """The height a body walks at on the ground at (x, z), or `fallback` where the field has nothing."""
        h = self.field_at(x, z)
        return fallback if h is None else h

    def carved(self, x, z):
        """True where the ground has a floor: a way there is written into it and needs no slab of its own (not over the gorge, not outside the wall)."""
        return self.field_at(x, z) is not None

    def emit_land(self):
        """The ground: each triangle of the field cut along its regions and levels (land_field), each piece drawn at its height, a wall on each cut between two
        heights; where the field ends (under the wall) its edge goes 3 m down."""
        S = self.S
        H, K, xs, zs = self.H, self.K, self.xs, self.zs
        nz, nx = H.shape
        vx, vz, V = self.vx, self.vz, self.Fvalid
        wallmat = {"SF": "stone_b", "W": "stone_b", "E": "stone_dark", "N": "stone", "R": "stone_wall"}
        ncx = len(vx) - 1
        cells = V[:-1, :-1] & V[:-1, 1:] & V[1:, :-1] & V[1:, 1:]
        stats = [0, 0]
        for j, i in zip(*np.where(cells)):
            cands = self.touch[j * ncx + i]
            dist = self.district_at(vx[i] + VCELL / 2, vz[j] + VCELL / 2)
            for tri in self.cell_triangles(j, i):
                xz = [(vx[t[1]], vz[t[0]]) for t in tri]
                for poly, k, cuts in self.cut_triangle(tri, cands):
                    if not isinstance(k, tuple) and self.regions[k][0] == "void":
                        continue
                    pts = []
                    for w in poly:
                        x, z = w[0] * xz[0][0] + w[1] * xz[1][0] + w[2] * xz[2][0], w[0] * xz[0][1] + w[1] * xz[1][1] + w[2] * xz[2][1]
                        pts.append((x, self.piece_height(k, tri, w), z))
                    mat = self.piece_material(k, dist)
                    for q in range(1, len(pts) - 1):
                        S.tri(pts[0], pts[q], pts[q + 1], mat)
                    stats[0] += len(pts) - 2
                    for wa, wb in cuts:                      # the walls of the cuts of this piece: against what is on their other side
                        stats[1] += self.emit_cut_wall(tri, xz, cands, k, wa, wb, wallmat[dist])

        def drawn(j, i):
            return 0 <= j < len(vz) - 1 and 0 <= i < len(vx) - 1 and bool(cells[j, i])
        for j in range(len(vz)):                             # the edge of the field: down 3 m (under the wall, hidden from inside)
            for i in range(len(vx)):
                for jj, ii, sides in ((j, i + 1, ((j - 1, i), (j, i))), (j + 1, i, ((j, i - 1), (j, i)))):
                    if jj >= len(vz) or ii >= len(vx) or not (V[j, i] and V[jj, ii]) or drawn(*sides[0]) == drawn(*sides[1]):
                        continue
                    ya, yb = self.field_at(vx[i], vz[j]), self.field_at(vx[ii], vz[jj])
                    if ya is None or yb is None:
                        continue
                    pa, pb = (vx[i], ya, vz[j]), (vx[ii], yb, vz[jj])
                    S.quad(pa, pb, (pb[0], pb[1] - 3.0, pb[2]), (pa[0], pa[1] - 3.0, pa[2]), "stone_wall")
        self.stats["ground"] = stats
        for j in range(nz):                                  # trees in the gardens of the west and the cypresses of the terraces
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

    # ---- the cutting of a triangle of the ground (land_field)

    def cut_triangle(self, tri, cands):
        """The pieces of a triangle: [(polygon in barycentric weights, k, cuts)], k the index of a region or ("t", level) for a terrace, cuts the segments
        (wa, wb) along which the piece was cut from the rest of the triangle."""
        out = []
        rest = [(1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)]
        for k in cands:
            sd = self.regions[k][1]
            vals = (sd[tri[0]], sd[tri[1]], sd[tri[2]])
            inside, outside, cut = clip_by(rest, vals)
            if inside:
                out.append((inside, k, [cut] if cut else []))
            rest = outside
            if not rest:
                return out
        g = (self.G[tri[0]], self.G[tri[1]], self.G[tri[2]])
        lo = math.floor(min(g) / STEP + 0.5)
        hi = math.floor(max(g) / STEP + 0.5)
        for level in range(lo, hi):                          # the terraces, from the lowest: each cut from the rest at its upper level line
            t = (level + 0.5) * STEP
            vals = (g[0] - t, g[1] - t, g[2] - t)
            inside, outside, cut = clip_by(rest, vals)
            if inside:
                out.append((inside, ("t", level), [cut] if cut else []))
            rest = outside
            if not rest:
                return out
        out.append((rest, ("t", hi), []))
        return out

    def piece_height(self, k, tri, w):
        if isinstance(k, tuple):
            return k[1] * STEP
        return self.region_height(k, tri, w)

    def piece_material(self, k, dist):
        if isinstance(k, tuple):
            return STYLE[dist]["terr"]
        mat = self.regions[k][3]
        return mat if mat is not None else STYLE[dist]["terr"]

    def emit_cut_wall(self, tri, xz, cands, k, wa, wb, mat):
        """The wall along a cut (wa, wb) of the piece k: in parts of at most 0.4 m, each from the piece's height to the height of what is on the other side (a
        point a millimetre over the cut). Returns the triangles drawn."""
        pa = (wa[0] * xz[0][0] + wa[1] * xz[1][0] + wa[2] * xz[2][0], wa[0] * xz[0][1] + wa[1] * xz[1][1] + wa[2] * xz[2][1])
        pb = (wb[0] * xz[0][0] + wb[1] * xz[1][0] + wb[2] * xz[2][0], wb[0] * xz[0][1] + wb[1] * xz[1][1] + wb[2] * xz[2][1])
        L = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        if L < 1e-4:
            return 0
        drawn = 0
        n = max(1, int(math.ceil(L / 0.4)))
        nx_, nz_ = -(pb[1] - pa[1]) / L, (pb[0] - pa[0]) / L
        for s in range(n):
            a = [wa[q] + (wb[q] - wa[q]) * s / n for q in range(3)]
            b = [wa[q] + (wb[q] - wa[q]) * (s + 1) / n for q in range(3)]
            mx = (pa[0] + (pb[0] - pa[0]) * (s + 0.5) / n, pa[1] + (pb[1] - pa[1]) * (s + 0.5) / n)
            other = None
            for sg in (1.0, -1.0):                           # both sides of the cut: the one that is not this piece
                w = barycentric(mx[0] + sg * nx_ * 1e-3, mx[1] + sg * nz_ * 1e-3, xz)
                if min(w) < -1e-6:
                    continue
                kk = self.classify_piece(tri, w, cands)
                if kk != k:
                    other = kk
            if other is None or (not isinstance(other, tuple) and self.regions[other][0] == "void"):
                continue
            ya = (self.piece_height(k, tri, a), self.piece_height(other, tri, a))
            yb = (self.piece_height(k, tri, b), self.piece_height(other, tri, b))
            if max(abs(ya[0] - ya[1]), abs(yb[0] - yb[1])) < 0.01:
                continue
            xa = (a[0] * xz[0][0] + a[1] * xz[1][0] + a[2] * xz[2][0], a[0] * xz[0][1] + a[1] * xz[1][1] + a[2] * xz[2][1])
            xb = (b[0] * xz[0][0] + b[1] * xz[1][0] + b[2] * xz[2][0], b[0] * xz[0][1] + b[1] * xz[1][1] + b[2] * xz[2][1])
            self.S.quad((xa[0], ya[0], xa[1]), (xb[0], yb[0], xb[1]), (xb[0], yb[1], xb[1]), (xa[0], ya[1], xa[1]), mat)
            drawn += 2
        return drawn

    def classify_piece(self, tri, w, cands):
        """The piece of a triangle that holds a point (barycentric w), as cut_triangle names it."""
        for k in cands:
            sd = self.regions[k][1]
            if w[0] * sd[tri[0]] + w[1] * sd[tri[1]] + w[2] * sd[tri[2]] < 0.0:
                return k
        g = w[0] * self.G[tri[0]] + w[1] * self.G[tri[1]] + w[2] * self.G[tri[2]]
        return ("t", int(math.floor(g / STEP + 0.5)))

    def prune_lots(self):
        """Takes out the houses that would stand on a base of more than 2.2 m or be buried more than 2.6 m in the slope, and returns how many (the buildings of landmarks stay)."""
        keep = []
        for lot in self.lots:
            F, fwd, w, d = lot["F"], lot["fwd"], lot["w"], lot["d"]
            rx, rz = fwd[1], -fwd[0]
            hs_ = [self.ground_y(F[0] + a_ * w * rx + b_ * d * fwd[0], F[1] + a_ * w * rz + b_ * d * fwd[1]) for a_ in (-0.5, 0.0, 0.5) for b_ in (0.0, 0.5, 1.0)]
            if not lot.get("lm") and (lot["y"] - min(hs_) > 2.2 or max(hs_) - lot["y"] > (8.5 if lot.get("quay") else 2.6)):
                continue
            if not lot.get("lm") and self.reserve(lot) == 0:
                continue
            keep.append(lot)
        n = len(self.lots) - len(keep)
        self.lots = keep
        return n

    def reserve(self, lot):
        """The reserved lines of sight (docs/DESIGN.md 7.16): a house within 3 m of the line from a reveal to a landmark that it shows may not rise over that line less 1 m. Sets lot['maxfloors']
        (how many floors it may have) and returns it; 0 means that not even one floor and its roof fit, and the house is taken out."""
        cap = 9
        cx, cz = lot["c"]
        for where, shows, before, why in mg.VISTAS:
            ex, ey, ez = self.eye_at(where)
            for name in shows:
                tx, tz, tys, tr = self.target_of(name)
                ty = max(tys)
                vx, vz = tx - ex, tz - ez
                L2 = vx * vx + vz * vz
                t = ((cx - ex) * vx + (cz - ez) * vz) / L2
                if not (0.0 < t < 1.0):
                    continue
                px, pz = ex + vx * t, ez + vz * t
                if math.hypot(px - cx, pz - cz) > lot["w"] / 2.0 + 3.0 or math.hypot(px - ex, pz - ez) < 4.5 or math.hypot(px - tx, pz - tz) < tr + 2.0:
                    continue
                allowed = (ey + (ty - ey) * t) - 1.0 - lot["y"]
                nf = int((allowed - 2.4 - 3.5) // 3.2) + 1 if allowed >= 6.0 else 0
                cap = min(cap, nf)
        lot["maxfloors"] = cap
        return cap


    # ---- the analysis: where a body can go (the proof that no way leads out of the town) and what the eye sees (the reveals)
    GRID_CS = 1.5
    LM_TARGET = {"mast": (0.0, 8.5, (63.0, 58.0, 52.0), 3.0), "clock tower": (-52.0, 17.0, (35.0, 31.0, 25.0), 3.5), "water tower": (84.0, 26.0, (43.0, 39.0, 33.0), 4.5),
                 "tannery chimney": (40.0, 38.0, (42.0, 39.0, 34.0), 1.6), "theatre": (22.0, 35.3, (40.0, 37.0, 33.0), 12.0)}
    LM_HEIGHT = {"customs": 10.5, "warehouse": 7.0, "tavern": 12.0, "fish_hall": 6.0, "market_hall": 12.0, "chapel": 12.5, "mill": 9.0, "tannery": 8.0, "theatre_stage": 14.0}

    def analyse(self):
        """Builds the grids that the checks read: `surf` (the height at which a body stands in each cell of 1.5 m, nan where it cannot: a house, the water, a tower, the closed gate, the
        gorge) and `solid` (the height of what stands there: the ground, the houses, the wall, the towers). Cached."""
        if getattr(self, "_surf", None) is not None:
            return
        cs, wm = self.GRID_CS, self.wm
        xs = np.arange(-150.0, 150.0 + cs, cs)
        zs = np.arange(-150.0, 120.0 + cs, cs)
        nx, nz = len(xs), len(zs)
        surf = np.full((nz, nx), np.nan)
        solid = np.zeros((nz, nx))
        X, Z = np.meshgrid(xs, zs)
        # the distance of each cell from the wall line, the sample that is nearest and the side
        dw = np.zeros((nz, nx))
        kk = np.zeros((nz, nx), int)
        fx, fz = X.ravel(), Z.ravel()
        out_d, out_k = np.empty(len(fx)), np.empty(len(fx), int)
        for i0 in range(0, len(fx), 3000):
            d2 = (fx[i0:i0 + 3000, None] - wm.P[None, :, 0]) ** 2 + (fz[i0:i0 + 3000, None] - wm.P[None, :, 1]) ** 2
            out_k[i0:i0 + 3000] = np.argmin(d2, axis=1)
            out_d[i0:i0 + 3000] = np.sqrt(d2[np.arange(d2.shape[0]), out_k[i0:i0 + 3000]])
        dw, kk = out_d.reshape(nz, nx), out_k.reshape(nz, nx)
        inside = np.zeros((nz, nx), bool)
        for j in range(nz):
            for i in range(nx):
                inside[j, i] = inside_wall(xs[i], zs[j], 0.0)
        for j in range(nz):
            z = zs[j]
            for i in range(nx):
                x = xs[i]
                h = np.nan
                s_ = 0.0
                r = math.hypot(x, z)
                if z < -64.6 or (z < -61.0 and not inside[j, i] and abs(x) > 1.8):            # the quay, the water, the bank outside the sea wall
                    if QUAY_X0 <= x <= QUAY_X1 and z >= QUAY_Z0:
                        h = QUAY_Y
                    elif (QUAY_X0 - 3.2 <= x <= QUAY_X0 or QUAY_X1 <= x <= QUAY_X1 + 3.2) and z >= QUAY_Z0 - 0.5:
                        h = QUAY_Y + 8.0                                                        # the walls of the quay: 8 m over its paving
                    else:
                        yy = self.terrain.y(x, z)
                        h = yy if yy > SEA_Y + 0.25 else np.nan
                    for (px, z1) in ((-24.0, -106.0), (22.0, -97.0)):                          # the piers
                        if abs(x - px) <= 1.5 and z1 <= z <= QUAY_Z0 + 0.4:
                            h = QUAY_Y - 0.65
                    s_ = h if h == h else self.terrain.y(x, z)
                elif -65.6 <= z <= -61.0 and abs(x) <= 1.75:                                    # the passage of the sea gate: a stair from the quay up to the lane
                    h = QUAY_Y + (-4.4 - QUAY_Y) * (z + 65.6) / 4.6
                    s_ = h
                elif -64.6 <= z < -61.0 and -58.0 <= x <= 60.0:                                 # the sea wall: a rampart of 9 m with no walk on it (the walk of the east and the west wall ends at the corner towers)
                    h = np.nan
                    s_ = 1.5
                elif r < 14.6:                                                                  # the Rock
                    h = 14.0 if not (math.hypot(x, z - 1.0) < 5.6 or math.hypot(x, z - 8.5) < 3.7) else np.nan
                    s_ = 14.0 if h == h else 63.0 if math.hypot(x, z - 8.5) < 3.7 else 37.0
                elif r < 24.3:
                    if abs(z) <= 1.6 and 13.0 <= abs(x) <= 28.0:
                        h = 13.9                                                                # a bridge over the gorge
                        s_ = 13.9
                    else:
                        h = np.nan                                                              # the gorge
                        s_ = 2.0
                elif not inside[j, i] and dw[j, i] > 2.0:                                       # outside the wall: the ditch, the counterscarp, the valley
                    yy = self.terrain.y(x, z)
                    h = yy if yy > SEA_Y + 0.25 else np.nan
                    s_ = yy
                elif dw[j, i] <= 2.0 and (z > -62.0 or abs(x) > 60.0):                          # the wall: its walk
                    k = kk[j, i]
                    h = float(wm.TOP[k])
                    s_ = h + 1.2
                else:                                                                           # inside the wall
                    ii = int(math.floor((x - self.xs[0]) / CELL))
                    jj = int(math.floor((z - self.zs[0]) / CELL))
                    kind = self.K[jj, ii] if 0 <= ii < len(self.xs) - 1 and 0 <= jj < len(self.zs) - 1 else ""
                    if kind in ("basin", "void", ""):
                        h = np.nan
                        s_ = self.ground_y(x, z)
                    else:
                        h = self.ground_y(x, z)
                        s_ = h
                surf[j, i] = h
                solid[j, i] = s_
        # what stands on the ground: the houses and the buildings of consequence
        for lot in self.lots:
            F, fwd, w, d = lot["F"], lot["fwd"], lot["w"], lot["d"]
            if lot.get("lm"):
                hh = self.LM_HEIGHT.get(lot["lm"], 10.0)
            else:
                nf = self.floors_of(lot)
                hh = 3.5 + 3.2 * (nf - 1) + 2.2
            R = max(w, d) / 2.0 + 1.0
            i0, i1 = int((lot["c"][0] - R - xs[0]) // cs), int((lot["c"][0] + R - xs[0]) // cs) + 1
            j0, j1 = int((lot["c"][1] - R - zs[0]) // cs), int((lot["c"][1] + R - zs[0]) // cs) + 1
            for j in range(max(0, j0), min(nz, j1 + 1)):
                for i in range(max(0, i0), min(nx, i1 + 1)):
                    if self.rect_has(lot, xs[i], zs[j], 0.0):
                        surf[j, i] = np.nan
                        solid[j, i] = max(solid[j, i], lot["y"] + hh)

        def disc(cx, cz, r, top, walk=None):
            i0, i1 = int((cx - r - xs[0]) // cs), int((cx + r - xs[0]) // cs) + 1
            j0, j1 = int((cz - r - zs[0]) // cs), int((cz + r - zs[0]) // cs) + 1
            for j in range(max(0, j0), min(nz, j1 + 1)):
                for i in range(max(0, i0), min(nx, i1 + 1)):
                    if math.hypot(xs[i] - cx, zs[j] - cz) <= r:
                        if walk is None or dw[j, i] > 1.2:
                            surf[j, i] = np.nan
                        solid[j, i] = max(solid[j, i], top)

        for (x, z, r, hh) in getattr(self, "towers", []):
            k, _ = wm.nearest(x, z)
            disc(x, z, r, float(wm.TOP[k]) + hh + 3.0, walk=True)                                # a passage along the wall through each tower
        for (px, pz, pr, py) in self.pads:
            pass
        for (x, z, r, top) in ((-52.0, 17.0, 3.2, 31.0 + 9.0), (84.0, 26.0, 4.6, 43.0), (40.0, 38.0, 1.5, 42.0), (0.0, 1.0, 5.6, 37.0), (0.0, 8.5, 3.7, 63.0),
                               (86.0, -104.0, 4.0, self.terrain.y(86.0, -104.0) + 28.0), (14.0, 86.0, 2.6, self.ground_y(14.0, 86.0) + 23.0)):
            disc(x, z, r, top)
        for j in range(nz):                                                                    # the theatre: seats and stage house, the whole bowl as a solid of 26 m + 5
            for i in range(nx):
                if math.hypot(xs[i] - 22.0, zs[j] - 40.0) < 14.5 and zs[j] > 33.0:
                    solid[j, i] = max(solid[j, i], 31.0)
        # the walk of the wall is solid up to its breast and the wall towers have their tops (already above); the land gate is shut: its passage and its drums
        k, c, nrm, g = self.gate_frame()
        tx, tz = -nrm[1], nrm[0]
        for a_ in np.arange(-11.0, 11.01, 0.75):
            for b_ in np.arange(-0.5, 8.51, 0.75):
                gx_, gz_ = c[0] + tx * a_ - nrm[0] * (b_ - 2.0), c[1] + tz * a_ - nrm[1] * (b_ - 2.0)
                i, j = int((gx_ - xs[0]) // cs), int((gz_ - zs[0]) // cs)
                if 0 <= i < nx and 0 <= j < nz:
                    if abs(a_) < 3.0:
                        surf[j, i] = np.nan                                                    # the closed passage (the wall walk over it is the wall)
                    solid[j, i] = max(solid[j, i], float(wm.TOP[k]) + 8.0)
        self.xs_g, self.zs_g, self._surf, self._solid, self._inside, self._dw = xs, zs, surf, solid, inside, dw

    def reach(self):
        """The proof that no way leads out of the town: a flood from the quay over the grid with the body of the game (a step up of at most the full jump, any step down: a fall).
        Returns (the cells reached, the cells reached outside the wall that are not the ditch, the cells inside the wall that were not reached)."""
        self.analyse()
        xs, zs, surf = self.xs_g, self.zs_g, self._surf
        nz, nx = surf.shape
        i0, j0 = int((8.0 - xs[0]) // self.GRID_CS), int((-70.0 - zs[0]) // self.GRID_CS)
        seen = np.zeros((nz, nx), bool)
        stack = [(j0, i0)]
        seen[j0, i0] = True
        while stack:
            j, i = stack.pop()
            h = surf[j, i]
            for dj in (-1, 0, 1):
                for di in (-1, 0, 1):
                    if di == 0 and dj == 0:
                        continue
                    jj, ii = j + dj, i + di
                    if 0 <= jj < nz and 0 <= ii < nx and not seen[jj, ii]:
                        h2 = surf[jj, ii]
                        if h2 == h2 and h2 - h <= JUMP:
                            seen[jj, ii] = True
                            stack.append((jj, ii))
        inside, dw = self._inside, self._dw
        quay = np.zeros((nz, nx), bool)
        for j in range(nz):
            for i in range(nx):
                x, z = xs[i], zs[j]
                quay[j, i] = (QUAY_X0 - 0.1 <= x <= QUAY_X1 + 0.1 and QUAY_Z0 - 0.6 <= z <= -61.0) or (-26.0 <= x <= -22.0 and -106.5 <= z <= -80.0) or (20.0 <= x <= 24.0 and -98.0 <= z <= -80.0)
        outside = ~inside & ~quay & (dw > 2.0)
        leaked = seen & outside & (dw > DITCH_W + 1.2)
        in_ditch = seen & outside & (dw <= DITCH_W + 1.2)
        missed = inside & ~seen & ~np.isnan(surf)
        return seen, leaked, in_ditch, missed

    def target_of(self, name):
        """The landmark's place and the heights of the points that are tried (the top of it, and a little under): (x, z, heights, radius of its foot)."""
        if name == "lighthouse":
            y0 = self.terrain.y(86.0, -104.0)
            return (86.0, -104.0, (y0 + 28.0, y0 + 24.0, y0 + 20.0), 4.0)
        if name == "night bell tower":
            y0 = self.ground_y(14.0, 86.0)
            return (14.0, 86.0, (y0 + 23.0, y0 + 20.0, y0 + 16.0), 2.6)
        return self.LM_TARGET[name]

    def sees(self, eye, name, skip=4.5):
        """Whether the eye at (x, y, z) sees the landmark `name`: a ray to any of the points of its top clears everything that stands on the grid (the foot of the landmark excepted)."""
        self.analyse()
        tx, tz, tys, tr = self.target_of(name)
        ex, ey, ez = eye
        L = math.hypot(tx - ex, tz - ez)
        n = max(2, int(L))
        xs, zs, solid, cs = self.xs_g, self.zs_g, self._solid, self.GRID_CS
        for ty in tys:
            ok = True
            for k in range(1, n):
                t = k / float(n)
                x, z, y = ex + (tx - ex) * t, ez + (tz - ez) * t, ey + (ty - ey) * t
                if math.hypot(x - ex, z - ez) < skip or math.hypot(x - tx, z - tz) < tr + 2.0:
                    continue
                i, j = int((x - xs[0]) // cs), int((z - zs[0]) // cs)
                if 0 <= i < len(xs) and 0 <= j < len(zs) and solid[j, i] > y - 0.1:
                    ok = False
                    break
            if ok:
                return True
        return False

    def eye_at(self, node):
        """The eye of a person who stands at a place of the plan: 1.7 m over the ground there (on the walk, for a place of the wall)."""
        nm, d, x, z, y, kind = mg.NODES[node]
        if node == "wa":                                                # the first reveal is the balcony, a step out from the wall
            F, N, yy = self.balcony_wa()
            return (F[0] + N[0] * 1.4, yy + 1.7, F[1] + N[1] * 1.4)
        k, dd = self.wm.nearest(x, z)
        if dd < 3.0:
            return (x, float(self.wm.TOP[k]) + 1.7, z)
        return (x, self.ground_y(x, z) + 1.7, z)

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
            if skip_in:                                       # a skirt under the edge where the two meshes meet, so that no crack shows
                for (fixed, axis) in ((lo, "z"), (hi, "z"), (lo, "x"), (hi, "x")):
                    for t in np.arange(lo, hi, cell):
                        p0 = (t, fixed) if axis == "z" else (fixed, t)
                        p1 = (t + cell, fixed) if axis == "z" else (fixed, t + cell)
                        y0, y1 = vy(*p0), vy(*p1)
                        if max(y0, y1) < SEA_Y - 0.4:                 # a skirt under the water would show through it as a dark band (the band at the far edge of the sea in `harbour`)
                            continue
                        S.quad((p0[0], y0 - 8.0, p0[1]), (p1[0], y1 - 8.0, p1[1]), (p1[0], y1, p1[1]), (p0[0], y0, p0[1]), "grass")
        S.quad((-1500.0, SEA_Y, -1500.0), (-1500.0, SEA_Y, -40.0), (1500.0, SEA_Y, -40.0), (1500.0, SEA_Y, -1500.0), "sea")        # one sheet: no thin sides to show as a line
        n = 0
        for k in range(1400):                                 # the pines and the round trees of the slopes, where the ground is not steep
            x = -230.0 + 460.0 * h01(k, 71)
            z = -230.0 + 460.0 * h01(k, 72)
            if inside_wall(x, z, 0.0) or wall_dist(x, z) < 6.0:
                continue
            y = T.y(x, z)
            if y < SEA_Y + 2.0 or math.hypot(x, z) > 190.0:
                continue
            slope = abs(T.y(x + 2.0, z) - y) / 2.0 + abs(T.y(x, z + 2.0) - y) / 2.0
            if slope > 0.7 or value_noise(x, z, 30.0, 9) < 0.45:
                continue
            tree(S, x, y, z, "pine" if y > 12.0 else ("cypress" if h01(k, 73) < 0.3 else "round"), k)
            n += 1
            if n >= 260:
                break

    # ---- the harbour: a closed one. The quay is a platform between two walls with a bastion at the water's end of each; the banks are cliffs; the mouth has a mole on each side and a gap
    def put(self, fn, w, d, F, fwd, y, seed, style):
        S = self.S
        m = S.mark()
        fn(S, w, d, seed, style)
        frame_into(S, m, F, fwd, y, w)

    def build_harbour(self):
        S, T = self.S, self.terrain
        hs.S = S
        QX0, QX1, QZ0 = QUAY_X0, QUAY_X1, QUAY_Z0
        # the quay: a solid platform with a face of stone to the water and a kerb
        S.box(QX0, QX1, SEA_Y - 5.0, QUAY_Y, QZ0, -61.0, "stone_wall", skip=("top",))
        S.quad((QX0, QUAY_Y, QZ0), (QX0, QUAY_Y, -61.0), (QX1, QUAY_Y, -61.0), (QX1, QUAY_Y, QZ0), "ground")
        S.box(QX0, QX1, QUAY_Y, QUAY_Y + 0.22, QZ0, QZ0 + 0.5, "stone")
        # the walls of the quay: 14 m over the water with a walk and merlons, and a round bastion at the water's end of each, so that the quay is a closed place
        for sgn, xe in ((-1, QX0), (1, QX1)):
            x0, x1 = (xe - 3.2, xe) if sgn < 0 else (xe, xe + 3.2)
            S.box(x0, x1, SEA_Y - 6.0, QUAY_Y + 8.0, QZ0 - 0.5, -61.0, "stone_wall")
            S.box(x0 - 0.2, x1 + 0.2, QUAY_Y + 8.0, QUAY_Y + 8.4, QZ0 - 0.7, -61.0, "stone")
            for k in range(int((-61.0 - QZ0) / 1.6)):
                S.box(x0 - 0.2, x0 + 0.5, QUAY_Y + 8.4, QUAY_Y + 9.3, QZ0 - 0.5 + 1.6 * k, QZ0 - 0.5 + 1.6 * k + 0.9, "stone_wall") if sgn < 0 else \
                    S.box(x1 - 0.5, x1 + 0.2, QUAY_Y + 8.4, QUAY_Y + 9.3, QZ0 - 0.5 + 1.6 * k, QZ0 - 0.5 + 1.6 * k + 0.9, "stone_wall")
            bx = (x0 + x1) / 2.0
            S.cyl(bx, QZ0 - 1.0, 4.2, SEA_Y - 6.0, QUAY_Y + 11.0, 12, "stone_wall")
            S.cyl(bx, QZ0 - 1.0, 4.7, QUAY_Y + 11.0, QUAY_Y + 11.6, 12, "stone")
            S.cyl(bx, QZ0 - 1.0, 4.4, QUAY_Y + 11.6, QUAY_Y + 15.6, 12, "roof", r1=0.3)
            for k in range(3):
                S.box(bx - 0.18, bx + 0.18, QUAY_Y + 3.0 + 2.6 * k, QUAY_Y + 4.2 + 2.6 * k, QZ0 - 5.2, QZ0 - 4.9, "glass")
            S.box(bx - 0.2, bx + 0.2, QUAY_Y + 15.5, QUAY_Y + 18.2, QZ0 - 1.0, QZ0 - 0.6, "iron")
        for sx in (-31.0, 17.0):                                                                             # steps down to the water
            stair_solid(S, (sx, QZ0 + 0.5), (sx, QZ0 - 2.6), QUAY_Y, SEA_Y - 0.5, 1.6, mat="stone", cheeks=True)
        for k in range(-20, 20):                                                                               # bollards
            x = 2.0 * k + 1.0
            if abs(x + 31.0) < 2.8 or abs(x - 17.0) < 2.8 or k % 3:
                continue
            S.cyl(x, QZ0 + 0.9, 0.22, QUAY_Y, QUAY_Y + 0.62, 8, "iron", r1=0.17)
            S.cyl(x, QZ0 + 0.9, 0.27, QUAY_Y + 0.62, QUAY_Y + 0.72, 8, "iron", r1=0.2)
        for x in np.arange(-40.0, 40.0, 10.0):                                                                  # lamps along the kerb
            self.lamp(x, QUAY_Y, QZ0 + 1.6)
        # the sea wall along the south front, where no building of the quay stands: the corners, and the gate between the two runs. 9 m over the quay, with a breast and merlons.
        for (wx0, wx1) in ((-58.0, QUAY_X0), (-self.FORECOURT, self.FORECOURT), (QUAY_X1, 60.0)):
            for (bx0, bx1) in ((wx0, -1.9), (1.9, wx1)) if wx0 < 0.0 < wx1 else ((wx0, wx1),):     # the core of the wall, with the passage of the sea gate through it
                S.box(bx0, bx1, -8.0, 1.0, -64.6, -61.0, "stone_wall")
            S.box(wx0, wx1, 1.0, 1.5, -64.7, -60.8, "stone")
            for k in range(int(wx0 // 2), int(wx1 // 2) + 1):
                if wx0 + 0.6 < k * 2 < wx1 - 0.6 and abs(k * 2) > 12:
                    S.box(k * 2 - 0.55, k * 2 + 0.55, 1.5, 2.6, -64.5, -63.6, "stone_wall")
        # the sea gate: an arch in a block of wall between two great towers, with the banner of the sea front; the street arch behind it is the inner gate
        hs.wall(-6.0, 6.0, -6.4, 4.6, [{"cx": 0.0, "w": 3.8, "ops": [{"kind": "arch", "y0": -6.0, "spring": -2.6, "r": 1.9}]}], "stone_wall", zf=-65.2, t=3.9)
        hs.voussoirs(0.0, -2.6, 1.9, -65.2)
        S.prism_x([(-65.5, 4.6), (-65.5, 4.9), (-63.0, 4.9), (-63.0, 4.6)], -6.3, 6.3, "stone")
        for k in range(6):
            S.box(-5.6 + k * 2.1, -5.6 + k * 2.1 + 1.2, 4.9, 6.0, -65.4, -63.4, "stone_wall")
        for sx in (-1, 1):
            tx, tz, tr, ty = sx * 9.8, -62.8, 4.2, 17.0
            S.cyl(tx, tz, tr, -8.0, ty, 12, "stone_wall")
            S.cyl(tx, tz, tr + 0.5, ty, ty + 0.55, 12, "stone")
            S.cyl(tx, tz, tr + 0.2, ty + 0.55, ty + 1.3, 12, "stone_wall")
            for k in range(12):
                a_ = 2 * math.pi * k / 12.0
                S.box(tx + (tr + 0.1) * math.cos(a_) - 0.3, tx + (tr + 0.1) * math.cos(a_) + 0.3, ty + 1.3, ty + 2.3, tz + (tr + 0.1) * math.sin(a_) - 0.3, tz + (tr + 0.1) * math.sin(a_) + 0.3, "stone_wall")
            S.cyl(tx, tz, tr + 0.2, ty + 2.3, ty + 7.5, 12, "roof", "A", r1=0.25)
            S.cyl(tx, tz, tr * 0.6, ty + 2.3, ty + 3.2, 12, "roof_dark", "B", r1=tr * 0.25)
            for k in range(4):
                S.box(tx - 0.2, tx + 0.2, 2.0 + 3.2 * k, 3.6 + 3.2 * k, tz - tr - 0.03, tz - tr + 0.05, "glass")
            S.box(tx - 0.05, tx + 0.05, ty + 7.0, ty + 10.0, tz - 0.05, tz + 0.05, "iron", "A")
            S.quad((tx, ty + 9.8, tz), (tx + sx * 2.4, ty + 9.5, tz + 0.2), (tx + sx * 2.4, ty + 8.3, tz + 0.2), (tx, ty + 8.5, tz), "banner_sf", "A")
        S.box(-0.2, 0.2, 0.2, 3.9, -65.4, -65.2, "banner_sf", "A")
        self.build_heap()
        wx, wz = WINCH                                                    # the winch: two posts, a drum, a crank and a chain up to the slot of the portcullis
        for dx in (-0.55, 0.55):
            S.box(wx + dx - 0.09, wx + dx + 0.09, QUAY_Y, QUAY_Y + 1.15, wz - 0.09, wz + 0.09, "wood")
        S.cyl(wx, wz, 0.26, QUAY_Y + 0.75, QUAY_Y + 1.05, 8, "iron")
        S.box(wx + 0.62, wx + 0.66, QUAY_Y + 0.9, QUAY_Y + 1.35, wz - 0.02, wz + 0.02, "iron")
        S.box(wx - 0.03, wx + 0.03, QUAY_Y + 1.05, -0.4, wz + 0.2, wz + 0.26, "iron")
        top = self.ground_y(0.0, -60.6)                                   # the stair ends flush with the terrace behind the gate: a lip is a wall to the body (it has no step up)
        stair_solid(S, (0.0, -65.6), (0.0, -61.0), QUAY_Y, top, 1.75, mat="stone", cheeks=False)
        # the forecourt of the sea gate (rule 14): paving between the two runs of the quay, a fountain on the axis, two guard houses, banner poles and lamps; and what a harbour has about it
        S.cyl(0.0, -73.5, 2.6, QUAY_Y, QUAY_Y + 0.7, 14, "stone")
        S.cyl(0.0, -73.5, 2.2, QUAY_Y + 0.6, QUAY_Y + 0.72, 14, "water", "A")
        S.cyl(0.0, -73.5, 2.2, QUAY_Y + 0.6, QUAY_Y + 0.66, 14, "silt", "B")
        S.cyl(0.0, -73.5, 0.35, QUAY_Y + 0.7, QUAY_Y + 3.4, 8, "stone_b")
        S.cyl(0.0, -73.5, 0.7, QUAY_Y + 3.4, QUAY_Y + 3.8, 8, "stone")
        S.cyl(0.0, -73.5, 0.22, QUAY_Y + 3.8, QUAY_Y + 4.8, 8, "stone_b", r1=0.05)
        for sx in (-1, 1):
            m = S.mark()                                                                               # a guard house of the customs at each side of the gate's approach
            S.box(-1.7, 1.7, 0.0, 3.0, -1.6, 1.6, "plaster_pale")
            S.prism_x([(-1.9, 3.0), (0.0, 4.3), (1.9, 3.0)], -2.1, 2.1, "roof")
            S.box(-0.5, 0.5, 0.0, 2.1, -1.65, -1.55, "door")
            S.shift(m, (sx * 13.0, QUAY_Y, -69.5))
            for k in range(2):
                m = S.mark()
                S.cyl(0.0, 0.0, 0.07, 0.0, 6.0, 6, "wood")
                S.quad((0.0, 5.9, 0.0), (1.6 * sx, 5.7, 0.2), (1.6 * sx, 4.7, 0.2), (0.0, 4.9, 0.0), "banner_sf", "A")
                S.shift(m, (sx * (7.0 + 9.0 * k), QUAY_Y, -68.0))
        lm.use(S)
        for (fn, args) in ((lm.cargo_crane, (-26.0, -79.0, 180.0)), (lm.cargo_crane, (31.5, -79.0, 180.0)), (lm.slip_hull, (34.0, -70.0, 9.0)),
                           (lm.fish_stall, (-17.5, -74.0, 0.25, 1)), (lm.fish_stall, (-12.5, -75.5, -0.2, 2)), (lm.fish_stall, (13.0, -75.0, 0.1, 3)),
                           (lm.net_rack, (-35.5, -69.0, 0.0)), (lm.net_rack, (16.0, -70.5, 0.0)), (lm.cart, (9.5, -77.0, 0.5)), (lm.cart, (-9.0, -78.0, -0.6))):
            m = S.mark()
            fn(S, *args)
            S.shift(m, (0.0, QUAY_Y, 0.0))
        for k in range(26):                                                                                    # barrels and crates about the quay (A), a heap of wreck in B
            x = -42.0 + 82.0 * h01(k, 81)
            z = -79.0 + 14.0 * h01(k, 82)
            if abs(x) < 4.5 or (8.0 < x < 28.0 and z > -80.0 and z < -69.0) or (-43.0 < x < -27.0 and z > -79.0 and z < -70.0):
                continue
            m = S.mark()
            if k % 2:
                hs.crate(x, z, 0.55 + 0.25 * h01(k, 83), y=QUAY_Y)
            else:
                m2 = S.mark()
                hs.barrel(x, z, "A")
                S.shift(m2, (0.0, QUAY_Y, 0.0))
            S.retag(m, "A")
        for k in range(18):
            x = -22.0 + 9.0 * h01(k, 84)
            z = -79.0 + 14.0 * h01(k, 85)
            S.box(x, x + 0.8 + 2.0 * h01(k, 86), QUAY_Y, QUAY_Y + 0.5 + 1.8 * h01(k, 87), z, z + 0.7 + 1.5 * h01(k, 88), ("debris", "wood_old", "rope")[k % 3], "B")
        # two piers on piles, with boats on both sides
        for (px, z0, z1) in ((-24.0, QZ0, -106.0), (22.0, QZ0, -97.0)):
            gap = self.pier_gap if px < 0 else None
            if gap is None:
                S.box(px - 1.5, px + 1.5, QUAY_Y - 0.9, QUAY_Y - 0.65, z1, QZ0 + 0.4, "wood")
            else:                                                  # the west pier (T4, docs/DESIGN.md 8.0): the last stretch is whole in A and gone in B but for its piles; in the circle of the lantern it stands (B1)
                S.box(px - 1.5, px + 1.5, QUAY_Y - 0.9, QUAY_Y - 0.65, gap[0], QZ0 + 0.4, "wood")
                S.box(px - 1.5, px + 1.5, QUAY_Y - 0.9, QUAY_Y - 0.65, gap[1], gap[0], "wood", "A")
                S.box(px - 1.5, px + 1.5, QUAY_Y - 0.9, QUAY_Y - 0.65, gap[1], gap[0], "wood", "B1")
                S.box(px - 1.5, px + 1.5, QUAY_Y - 0.9, QUAY_Y - 0.65, z1, gap[1], "wood")
            for z in np.arange(z1 + 0.5, QZ0, 2.6):
                for sx in (-1.4, 1.4):
                    S.cyl(px + sx, z, 0.17, SEA_Y - 3.5, QUAY_Y - 0.4, 6, "wood_old")
            for z in np.arange(z1 + 1.0, QZ0 - 1.0, 4.0):
                S.box(px - 1.55, px - 1.45, QUAY_Y - 0.65, QUAY_Y + 0.4, z, z + 0.1, "wood", "A")
                S.box(px + 1.45, px + 1.55, QUAY_Y - 0.65, QUAY_Y + 0.4, z, z + 0.1, "wood", "A")
            S.cyl(px, z1, 0.3, QUAY_Y - 0.65, QUAY_Y + 2.6, 6, "iron")
            S.cyl(px, z1, 0.55, QUAY_Y + 2.6, QUAY_Y + 3.0, 6, "lantern", "A")
        hulls = ("boat_hull", "boat_blue", "boat_white", "boat_red")
        px = -24.0
        berths = [(px - 3.1, -90.0, 1.5708, 5.2), (px + 3.1, -95.5, 1.5708, 6.0), (px - 3.2, -99.0, 1.5708, 4.8), (px + 3.0, -86.0, 1.5708, 4.6), (-8.0, -92.0, 0.4, 5.4),
                  (6.0, -90.0, -0.3, 7.5), (22.0 - 3.6, -92.0, 1.5708, 5.0), (-40.0, -95.0, 0.9, 5.6), (-12.0, -108.0, 1.8, 6.4), (36.0, -92.0, 0.3, 5.8), (0.0, -118.0, 0.2, 7.2)]
        for k, (x, z, yaw, L) in enumerate(berths):
            m = S.mark()
            boat(S, x, z, yaw, L, hulls[k % 4], k, sunk=False)
            S.retag(m, "A")
            if k % 2 == 0 or k > 6:
                m = S.mark()
                boat(S, x + 0.6, z - 0.4, yaw + 0.25 * (1 if k % 2 else -1), L, hulls[(k + 1) % 4], k + 50, sunk=True)
                S.retag(m, "B")
        m = S.mark()                                                                                         # the merchant ship at the east pier
        boat(S, 25.5, -90.0, 0.0, 17.0, "boat_hull", 77, sunk=False)
        S.retag(m, "A")
        m = S.mark()
        boat(S, 25.5, -90.0, 0.0, 17.0, "boat_hull", 78, sunk=True)
        S.retag(m, "B")
        for k in range(14):                                                                                    # the piles of the old wharf in B
            x, z = -38.0 + 5.0 * k, -86.0 - 3.0 * (k % 3)
            S.cyl(x, z, 0.2, SEA_Y - 2.0, SEA_Y + 1.1 + 1.0 * h01(k, 89), 6, "wood_old", "B")
        # the moles: a breakwater on each bank, with a beacon on its end and a gap of 38 m between them
        for pts, beacon in (([(52.0, -100.0), (46.0, -114.0), (30.0, -124.0), (14.0, -130.0)], (14.0, -130.0)), ([(-48.0, -100.0), (-44.0, -114.0), (-34.0, -124.0), (-24.0, -130.0)], (-24.0, -130.0))):
            for a, b in zip(pts, pts[1:]):
                self.seg_box(a, b, SEA_Y - 4.0, SEA_Y + 3.4, 5.4, "stone_wall")
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                o = (-(b[1] - a[1]) / L, (b[0] - a[0]) / L)
                self.seg_box((a[0] + o[0] * 2.4, a[1] + o[1] * 2.4), (b[0] + o[0] * 2.4, b[1] + o[1] * 2.4), SEA_Y + 3.4, SEA_Y + 4.5, 0.6, "stone_wall")
            bx, bz = beacon
            S.cyl(bx, bz, 2.0, SEA_Y - 4.0, SEA_Y + 5.2, 10, "stone_wall")
            S.cyl(bx, bz, 2.4, SEA_Y + 5.2, SEA_Y + 5.7, 10, "stone")
            S.cyl(bx, bz, 1.0, SEA_Y + 5.7, SEA_Y + 7.0, 8, "lantern", "A")
            S.cyl(bx, bz, 1.0, SEA_Y + 5.7, SEA_Y + 7.0, 8, "iron", "B")
            S.cyl(bx, bz, 1.5, SEA_Y + 7.0, SEA_Y + 8.4, 8, "roof", r1=0.2)
        # the lighthouse on the headland of the east bank
        lx, lz = 86.0, -104.0
        ly = max(T.y(lx + a_, lz + b_) for a_ in (-4, 0, 4) for b_ in (-4, 0, 4)) - 0.3
        hx_, hz_ = lx - 11.0, lz + 4.0
        hy = max(T.y(hx_ + a_, hz_ + b_) for a_ in (-4.0, 0.0, 4.0) for b_ in (-3.0, 0.0, 3.0)) + 0.1
        lm.lighthouse(S, lx, lz, ly, house_y=hy)
        self.build_coast()

    # ---- the coast (docs/DESIGN.md 7.19): what the player sees of the shore from the quay, the mole and the walk. It is seen and never reached (no collision, nothing in the route).
    def stack(self, x, z, r, h, seed):
        """A sea stack: a column of rock in the water, three tiers that lean a little, light and dark, with a ring of foam at its foot."""
        S = self.S
        y = SEA_Y - 2.0
        S.cyl(x, z, r + 2.6, SEA_Y + 0.03, SEA_Y + 0.09, 14, "foam")
        fr = (0.34, 0.24, 0.18, 0.14, 0.10)
        for k in range(5):
            hh = h * fr[k]
            ox, oz = 0.22 * r * (h01(seed, 10 + k) - 0.3), 0.22 * r * (h01(seed, 20 + k) - 0.5)
            S.cyl(x + ox * k, z + oz * k, r * (1.0 - 0.17 * k) * (0.9 + 0.2 * h01(seed, 40 + k)), y, y + hh, 9, "rock" if k % 2 == 0 else "rock_dark", r1=r * (0.93 - 0.17 * k) * (0.9 + 0.2 * h01(seed, 50 + k)))
            y += hh
        S.cyl(x + 0.3 * r, z, r * 0.3, y - 0.2, y + 0.9 * r * 0.3, 6, "scrub", r1=0.1) if h01(seed, 30) > 0.4 else None

    def cottage(self, x, y, z, seed):
        """A fisherman's cottage on the slope: a box of lime plaster on a footing of stone, a tile roof, a door and a window that is lit in A."""
        S = self.S
        w, d = 4.6 + 1.6 * h01(seed, 41), 3.6 + 1.0 * h01(seed, 42)
        col = ("plaster_sand", "plaster_teal", "plaster_ochre", "plaster_pink", "plaster_pale")[seed % 5]
        S.box(x - w / 2 - 0.2, x + w / 2 + 0.2, y - 5.0, y, z - d / 2 - 0.2, z + d / 2 + 0.2, "stone_wall")
        S.box(x - w / 2, x + w / 2, y, y + 2.7, z - d / 2, z + d / 2, col)
        S.prism_x([(z - d / 2 - 0.5, y + 2.7), (z, y + 4.1), (z + d / 2 + 0.5, y + 2.7)], x - w / 2 - 0.4, x + w / 2 + 0.4, "roof")
        S.box(x - 0.4, x + 0.4, y, y + 1.9, z - d / 2 - 0.04, z - d / 2 + 0.03, "door")
        S.box(x + 1.0, x + 1.8, y + 1.1, y + 2.0, z - d / 2 - 0.04, z - d / 2 + 0.03, "glass_lit", "A")
        S.box(x + 1.0, x + 1.8, y + 1.1, y + 2.0, z - d / 2 - 0.04, z - d / 2 + 0.03, "glass", "B")
        S.box(x - w / 2 + 0.5, x - w / 2 + 1.0, y + 2.7, y + 4.4, z - 0.2, z + 0.2, "stone")

    def build_coast(self):
        """Stacks in the bay, foam along the moles, wet rock on the shore, a cove with a hamlet on the west shore, a path up the headland to the lighthouse and ships far out."""
        S, T = self.S, self.terrain
        for k, (x, z, r, h) in enumerate(((-64.0, -172.0, 5.5, 15.0), (-47.0, -192.0, 3.6, 9.0), (-88.0, -214.0, 4.2, 11.0), (66.0, -184.0, 6.4, 18.0), (51.0, -203.0, 3.2, 8.0), (30.0, -232.0, 4.4, 12.0))):
            self.stack(x, z, r, h, 200 + k)
        for pts in ([(52.0, -100.0), (46.0, -114.0), (30.0, -124.0), (14.0, -130.0)], [(-48.0, -100.0), (-44.0, -114.0), (-34.0, -124.0), (-24.0, -130.0)]):
            for a, b in zip(pts, pts[1:]):                                              # a skirt of foam along the sea side of each mole
                self.seg_box(a, b, SEA_Y + 0.03, SEA_Y + 0.09, 9.5, "foam")
        n = 0
        for k in range(900):                                                            # rocks at the waterline of both banks
            x = -150.0 + 300.0 * h01(k, 91)
            z = -250.0 + 190.0 * h01(k, 92)
            y = T.y(x, z)
            if not (SEA_Y - 0.2 < y < SEA_Y + 2.2) or abs(x - BAY_XC) < bay_half(z) - 3.0:
                continue
            if math.hypot(x - COVE[0], z - COVE[1]) < COVE[2] * 0.8:
                continue
            r = 0.9 + 1.5 * h01(k, 93)
            S.cyl(x, z, r + 1.3, SEA_Y + 0.03, SEA_Y + 0.09, 8, "foam")
            S.cyl(x, z, r, SEA_Y - 1.0, SEA_Y + 0.5 + 1.3 * r * h01(k, 94), 6, "rock_dark" if k % 2 else "rock", r1=r * 0.55)
            n += 1
            if n >= 34:
                break
        # the cove of the west shore: houses up the slope, a jetty and boats drawn up
        cx, cz, cr = COVE
        spots = []
        for j in range(60):
            for ang in np.linspace(0.0, 2 * math.pi, 36, endpoint=False):
                rr = 6.0 + j * 1.1
                x, z = cx + rr * math.cos(ang) * 1.5, cz + rr * math.sin(ang) * 1.0
                if z > -140.0:
                    continue
                y = T.y(x, z)
                sl = abs(T.y(x + 2.5, z) - y) + abs(T.y(x, z + 2.5) - y)
                if 2.6 < y < 11.0 and sl < 2.6 and all(math.hypot(x - u, z - v) > 10.5 for u, v, _ in spots):
                    spots.append((x, z, y))
        spots.sort(key=lambda s_: (s_[2], s_[0]))
        for i, (x, z, y) in enumerate(spots[:9]):
            self.cottage(x, max(T.y(x + a_, z + b_) for a_ in (-2.5, 2.5) for b_ in (-2.0, 2.0)) + 0.15, z, i)
        self.stats["cottages"] = min(9, len(spots))
        S.box(cx + 4.0, cx + 6.0, SEA_Y + 1.0, SEA_Y + 1.25, cz - 19.0, cz - 3.0, "wood")
        for z in np.arange(cz - 19.0, cz - 3.0, 2.6):
            for sx in (cx + 4.1, cx + 5.9):
                S.cyl(sx, z, 0.16, SEA_Y - 3.0, SEA_Y + 1.0, 6, "wood_old")
        for k, (dx, dz, yaw, L) in enumerate(((-6.0, -22.0, 1.2, 5.2), (-12.0, -27.0, 0.7, 4.6), (8.0, -26.0, 1.6, 5.8))):
            m = S.mark()
            boat(S, cx + dx, cz + dz, yaw, L, ("boat_blue", "boat_red", "boat_white")[k], 300 + k, sunk=False)
            S.retag(m, "A")
            m = S.mark()
            boat(S, cx + dx, cz + dz, yaw, L, ("boat_blue", "boat_red", "boat_white")[k], 310 + k, sunk=True)
            S.retag(m, "B")
        # the path up the headland of the lighthouse: a ribbon of paving that follows the ground from the root of the east mole, in three turns, with a small wall at the lighthouse
        pts = [(58.0, -104.0), (64.0, -96.0), (72.0, -100.0), (80.0, -94.0), (86.0, -100.0)]
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            L = math.hypot(x1 - x0, z1 - z0)
            nx, nz = -(z1 - z0) / L * 0.9, (x1 - x0) / L * 0.9
            nseg = max(1, int(L / 2.5))
            for q in range(nseg):
                ax, az = x0 + (x1 - x0) * q / nseg, z0 + (z1 - z0) * q / nseg
                bx, bz = x0 + (x1 - x0) * (q + 1) / nseg, z0 + (z1 - z0) * (q + 1) / nseg
                ya, yb = T.y(ax, az) + 0.14, T.y(bx, bz) + 0.14
                S.quad((ax - nx, ya, az - nz), (ax + nx, ya, az + nz), (bx + nx, yb, bz + nz), (bx - nx, yb, bz - nz), "stone")
        for k, (x, z, L) in enumerate(((20.0, -300.0, 13.0), (-120.0, -420.0, 17.0), (150.0, -360.0, 11.0))):      # ships far out: the bay is used
            m = S.mark()
            boat(S, x, z, 0.5 + k, L, "boat_hull", 400 + k, sunk=False, masts=2 if L > 12 else 1)
            S.retag(m, "A")

    def build_streets(self):
        S = self.S
        hs.S = S
        for si, st in enumerate(self.streets):
            world = "A" if st.moments == "A" else ("B" if st.moments == "B" else "both")
            xa, za = st.pts[0]
            xb, zb = st.pts[-1]
            if (za + zb) / 2.0 < -61.0:
                continue
            if st.kind == "stair":
                low = min(st.ya, st.yb) - 1.8
                for t in np.linspace(0.0, 1.0, 9):
                    pc_, tg_, _ = st.at(st.length * t)
                    for side in (-1.0, 0.0, 1.0):
                        gx, gz = pc_[0] - tg_[1] * side * (st.hw + 1.6), pc_[1] + tg_[0] * side * (st.hw + 1.6)
                        if inside_wall(gx, gz, 0.0):
                            low = min(low, self.ground_y(gx, gz) - 0.5)
                (p0s, _, y0s), (p1s, _, y1s) = st.at(st.fa), st.at(st.length - st.fb)      # the flight, between its landings
                stair_solid(S, p0s, p1s, y0s, y1s, st.hw, world, base=low)
                self.solids.append(("stair", (xa + xb) / 2, (za + zb) / 2, low, st))
            else:
                steps = max(2, int(st.length / 2.0))
                for k in range(steps):
                    p0, t0, y0 = st.at(st.length * k / steps)
                    p1, t1, y1 = st.at(st.length * (k + 1) / steps)
                    if max(p0[1], p1[1]) < -61.0:                # in the passage of the sea gate: its stair is the floor there
                        continue
                    if min(p0[1], p1[1]) < -61.0:                # the piece that crosses the inner face of the wall starts at it, flush with the head of the stair
                        f = (-61.0 - p0[1]) / (p1[1] - p0[1])
                        if p0[1] < -61.0:
                            p0, y0 = (p0[0] + (p1[0] - p0[0]) * f, -61.0), y0 + (y1 - y0) * f
                        else:
                            p1, y1 = (p0[0] + (p1[0] - p0[0]) * f, -61.0), y0 + (y1 - y0) * f
                    top = []
                    for (n_, (px, pz, y)) in (((-t0[1], t0[0]), (p0[0], p0[1], y0)), ((-t1[1], t1[0]), (p1[0], p1[1], y1))):
                        top.append(((px + n_[0] * st.hw, y + 0.06, pz + n_[1] * st.hw), (px - n_[0] * st.hw, y + 0.06, pz - n_[1] * st.hw)))
                    if st.kind == "wall" or not all(self.carved(p[0], p[2]) for pair in top for p in pair):
                        # the walk of the wall, and a way where the ground is not carved to it (a bridge over the gorge, a way over a stair's hole):
                        # a slab, solid, with its sides
                        drop = 0.9 if st.kind == "wall" else 0.6
                        S.quad(top[0][0], top[0][1], top[1][1], top[1][0], "ground", world)
                        for side in (0, 1):
                            a, b = top[0][side], top[1][side]
                            S.quad(a, b, (b[0], b[1] - drop, b[2]), (a[0], a[1] - drop, a[2]), "stone_dark", world)
                    # else: a way on the ground is written into the ground field (land_field): the ground is the way, paved where it runs
                    self.solids.append(("slab", p0[0], p0[1], y0 - 0.6, st))
            pc, tg, y = st.at(st.length / 2)
            da, db = mg.NODES[st.a][1], mg.NODES[st.b][1]
            if st.kind == "gate":
                self.arch(pc, tg, y, st.hw, STYLE[db if db != "R" else da]["banner"], 4.2)
            elif da != db and st.kind in ("walk", "stair") and "R" not in (da, db):
                self.arch(pc, tg, y, st.hw, STYLE[db if da == "SF" else da]["banner"], 4.8)
            for k in range(int(st.length / 13.0)):
                pc2, tg2, y2 = st.at(st.length * (k + 0.5) / max(1, int(st.length / 13.0)))
                n = (-tg2[1] * (1 if k % 2 else -1), tg2[0] * (1 if k % 2 else -1))
                self.lamp(pc2[0] + n[0] * (st.hw + 0.55), y2 + 0.06, pc2[1] + n[1] * (st.hw + 0.55))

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

    def build_heap(self):
        """The heap of wreck across the quay between the start and the sea gate, in B only (puzzle T1, docs/DESIGN.md 7.12): a ridge of stone and timber 2.6 m high from the sea wall to the
        edge of the quay, with faces steeper than a body stands on, so that in B the start is shut off from the gate and in A (the quay alive) it is not."""
        S = self.S
        x0, z0, z1 = HEAP_X, QUAY_Z0 - 0.6, -64.6
        m = S.mark()
        S.prism_x([(-2.0, QUAY_Y - 0.4), (-0.45, QUAY_Y + 2.6), (0.5, QUAY_Y + 2.7), (2.0, QUAY_Y - 0.4)], z0, z1, "debris", "B")
        S.rot(m, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0), -90.0)                  # the profile was in (z, y) along x: it is in (x, y) along z now
        S.shift(m, (x0, 0.0, 0.0))
        for k in range(7):                                                # timbers of the wreck lying on it, and a broken mast across
            z = z0 + 1.2 + (z1 - z0 - 2.4) * k / 6.0
            self.seg_box((x0 - 1.6, z - 0.4 + 0.8 * h01(k, 3)), (x0 + 1.5, z + 0.4 - 0.8 * h01(k, 4)), QUAY_Y + 1.6 + 0.8 * h01(k, 5), QUAY_Y + 1.9 + 0.8 * h01(k, 5), 0.3, "wood_old", "B")
        self.seg_box((x0 + 1.4, z0 + 2.0), (x0 - 0.8, z1 - 2.0), QUAY_Y + 2.4, QUAY_Y + 2.8, 0.35, "wood_old", "B")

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
        S.rot(m, (0, 0, 0), (0, 1, 0), -math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))
        S.shift(m, ((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2))

    def gate_frame(self):
        """The land gate: the sample of the wall that is nearest to GATE, its outward normal and the height of the ground inside it."""
        wm = self.wm
        k, _ = wm.nearest(*GATE)
        x, z = float(wm.P[k, 0]), float(wm.P[k, 1])
        nx, nz = float(wm.N[k, 0]), float(wm.N[k, 1])
        return k, (x, z), (nx, nz), float(wm.G[k])

    def build_wall(self):
        """The wall: 4 m thick from the floor of the ditch to its walk, a breast with merlons on the outer side and a low rail on the inner, a counterscarp of masonry across the ditch,
        round towers at the corners and between (20 to 34 m over the ditch), and the land gate and the sea front made apart."""
        S, wm = self.S, self.wm
        gk, gc, gn, gg = self.gate_frame()
        n = wm.ng
        for k in range(0, n - 1, 2):
            k2 = min(k + 2, n - 1)
            if wm.E[k] != wm.E[k2]:
                k2 = k + 1 if wm.E[k] == wm.E[k + 1] else k
                if k2 == k:
                    continue
            p0, p1 = (float(wm.P[k, 0]), float(wm.P[k, 1])), (float(wm.P[k2, 0]), float(wm.P[k2, 1]))
            mx, mz = (p0[0] + p1[0]) / 2.0, (p0[1] + p1[1]) / 2.0
            top = float(np.mean(wm.TOP[k:k2 + 1]))
            fl = float(np.min(wm.FLOOR[k:k2 + 1]))
            nx, nz = float(wm.N[k, 0]), float(wm.N[k, 1])
            at_gate = math.hypot(mx - gc[0], mz - gc[1]) < 8.2
            if not at_gate:
                self.seg_box(p0, p1, fl - 1.0, top, 4.0, "stone_wall")
            else:                                                       # the gatehouse is the wall here: only the footing
                self.seg_box(p0, p1, fl - 1.0, top - 2.0, 3.6, "stone_wall")
            if not at_gate:
                self.seg_box(p0, p1, fl - 1.0, fl + 3.4, 5.0, "stone_dark")                                  # a plinth that stands out of the foot of the wall
                self.seg_box(p0, p1, fl + (top - fl) * 0.5 - 0.2, fl + (top - fl) * 0.5 + 0.2, 4.6, "stone")  # a string course half way up
                self.seg_box(p0, p1, top - 1.3, top - 0.02, 4.8, "stone")                                   # a corbelled head under the walk
            o = 1.75
            for (sgn, hh, th) in ((1.0, 1.2, 0.5), (-1.0, 0.9, 0.4)):    # the breast on the outer side, the rail on the inner
                self.seg_box((p0[0] + nx * o * sgn, p0[1] + nz * o * sgn), (p1[0] + nx * o * sgn, p1[1] + nz * o * sgn), top, top + hh, th, "stone_wall") if not at_gate else None
            if not at_gate and (k // 2) % 2 == 0:                       # a merlon on the breast for every other piece
                q0 = (p0[0] + nx * o, p0[1] + nz * o)
                q1 = (p0[0] + (p1[0] - p0[0]) * 0.55 + nx * o, p0[1] + (p1[1] - p0[1]) * 0.55 + nz * o)
                self.seg_box(q0, q1, top + 1.2, top + 2.5, 0.6, "stone_wall")
            # the counterscarp: a wall of masonry on the far side of the ditch
            c0 = (p0[0] + nx * (DITCH_W + 0.45), p0[1] + nz * (DITCH_W + 0.45))
            c1 = (p1[0] + nx * (DITCH_W + 0.45), p1[1] + nz * (DITCH_W + 0.45))
            self.seg_box(c0, c1, fl - 1.0, self.terrain.scarp_abs((c0[0] + c1[0]) / 2.0, (c0[1] + c1[1]) / 2.0), 0.9, "stone_dark")
        # towers: at each corner of the wall, and one for every 34 m of straight wall between
        towers = [(x, z, 3.6, 9.0) for (x, z) in WALL]
        for i in range(len(WALL)):
            a, b = WALL[i], WALL[(i + 1) % len(WALL)]
            if a[1] == b[1] == -62.5:
                continue
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            m = int(L // 34.0)
            for j in range(1, m + 1):
                t = j / (m + 1.0)
                tx, tz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                if math.hypot(tx - gc[0], tz - gc[1]) > 14.0:
                    towers.append((tx, tz, 3.0, 6.5))
        for (x, z, r, hh) in towers:
            k, _ = wm.nearest(x, z)
            top, fl = float(wm.TOP[k]), float(wm.FLOOR[k])
            if z < -55.0:
                top = max(top, 3.0)
                hh = 11.0
            ty = top + hh
            S.cyl(x, z, r, fl - 1.0, ty, 10, "stone_wall")
            S.cyl(x, z, r + 0.4, ty, ty + 0.5, 10, "stone")
            S.cyl(x, z, r - 0.2, ty + 0.5, ty + 1.2, 10, "stone_wall", r1=r - 0.2)
            S.cyl(x, z, r + 0.2, ty + 1.2, ty + 3.4 + 0.6 * r, 10, "roof", "A", r1=0.3)
            S.cyl(x, z, r + 0.2, ty + 1.2, ty + 2.4, 10, "roof_dark", "B", r1=r * 0.5)
            for j in range(3):                                          # slits up the shaft
                ang = 2 * math.pi * (j + 0.2) / 3.0
                S.box(x + (r + 0.02) * math.cos(ang) - 0.16, x + (r + 0.02) * math.cos(ang) + 0.16, ty - 6.0 - 1.4 * j, ty - 4.6 - 1.4 * j,
                      z + (r + 0.02) * math.sin(ang) - 0.16, z + (r + 0.02) * math.sin(ang) + 0.16, "glass")
        self.towers = towers
        self.build_land_gate()
        self.build_reveals()

    def balcony(self, F, out, y, w=7.0, depth=2.6, lamps=True):
        """A balcony of stone that stands out from a wall or a terrace toward `out`: a slab on corbels, a balustrade of posts and a rail, a lamp at each end. It is the frame of a reveal
        (docs/DESIGN.md 7.16, rule 15): the player steps out on it and the view opens. Built in a frame of its own (front on z = 0, projecting toward -z) and placed."""
        S = self.S
        m = S.mark()
        S.box(0.0, w, -0.7, 0.0, -depth, 0.3, "stone")
        S.box(-0.1, w + 0.1, -0.78, -0.7, -depth - 0.1, 0.3, "stone_wall")
        for k in range(3):
            xk = (k + 0.5) * w / 3.0
            S.box(xk - 0.3, xk + 0.3, -2.4, -0.78, -depth * 0.8, 0.0, "stone_wall")
        n = max(2, int(w / 0.9))
        for k in range(n + 1):
            xk = k * w / n
            S.box(xk - 0.09, xk + 0.09, 0.0, 1.1, -depth, -depth + 0.18, "stone_b")
        for zk in np.linspace(-depth, 0.0, 4):
            for xk in (0.0, w):
                S.box(xk - 0.09, xk + 0.09, 0.0, 1.1, zk - 0.09, zk + 0.09, "stone_b")
        S.box(-0.12, w + 0.12, 1.1, 1.26, -depth - 0.06, -depth + 0.24, "stone")
        for xk in (-0.12, w - 0.12):
            S.box(xk, xk + 0.24, 1.1, 1.26, -depth, 0.1, "stone")
        if lamps:
            for xk in (0.0, w):
                S.cyl(xk, -depth, 0.07, 1.26, 3.6, 6, "iron")
                S.cyl(xk, -depth, 0.26, 3.6, 4.3, 6, "lantern", "A", r1=0.26)
                S.cyl(xk, -depth, 0.26, 3.6, 4.3, 6, "glass", "B", r1=0.26)
        frame_into(S, m, F, (-out[0], -out[1]), y, w)

    def build_reveals(self):
        """The frames of the reveals that are not already a gate or a tower top: a balcony on the east wall beside the first tower of the wall walk (the harbour and the headland under it) and
        a terrace in front of the watch post on the cliff (the whole town under it); the street arch behind the sea gate and the beacon of the mole frame the other two."""
        F, N, y = self.balcony_wa()
        self.balcony(F, N, y, w=7.0, depth=2.8)
        F2, N2, y2 = self.balcony_lg()
        self.balcony(F2, N2, y2, w=7.0, depth=2.8)
        wx, wz = mg.NODES["wpo"][2:4]
        wy = self.ground_y(wx + 5.0, wz - 3.6) + 1.0
        self.balcony((wx + 5.0, wz - 3.6), (0.0, -1.0), wy, w=10.0, depth=3.4)

    def balcony_lg(self):
        """The balcony of the fifth reveal: on the wall 12 m beside the gatehouse of the land gate, facing out over the ditch to the road: (the middle of its back, the outward normal, the height of the walk).
        The deck of the gatehouse is behind merlons and a player there sees the sky; from the balcony the road out of the valley is seen."""
        wm = self.wm
        k, _, _, _ = self.gate_frame()
        k2 = (k - 8) % wm.ng
        N = (float(wm.N[k2, 0]), float(wm.N[k2, 1]))
        return (float(wm.P[k2, 0]) + N[0] * 2.0, float(wm.P[k2, 1]) + N[1] * 2.0), N, float(wm.TOP[k2])

    def balcony_wa(self):
        """The balcony of the first reveal: on the south-east wall, 8 m before the first tower of the wall walk, facing the bay: (the middle of its back, the outward normal, the height of the walk)."""
        wm = self.wm
        k, _ = wm.nearest(*mg.NODES["wa"][2:4])
        k2 = max(0, k - 6)
        N = (float(wm.N[k2, 0]), float(wm.N[k2, 1]))
        return (float(wm.P[k2, 0]) + N[0] * 2.0, float(wm.P[k2, 1]) + N[1] * 2.0), N, float(wm.TOP[k2])

    def build_land_gate(self):
        """The land gate (docs/DESIGN.md 7.16, rule 14): a gatehouse of two drum towers on the north-west wall, an arched passage with a portcullis, and a bridge over the ditch.
        In A the gate is shut and the bridge is drawn up against it; in B the towers have lost their roofs and the bridge lies in the ditch. Nothing leads out of the town by it."""
        S = self.S
        k, c, nrm, g = self.gate_frame()
        top = float(self.wm.TOP[k])
        depth = g - float(self.wm.FLOOR[k])
        w, d = 22.0, 8.0
        F = (c[0] + nrm[0] * 2.12, c[1] + nrm[1] * 2.12)             # the middle of the outer face of the wall, a hand proud of it
        fwd = (-nrm[0], -nrm[1])
        m = S.mark()
        lm.land_gate(S, w, d, top - g, depth, DITCH_W - 2.0)
        frame_into(S, m, F, fwd, g, w)
        self.gate_rect = {"F": F, "fwd": fwd, "w": w, "d": d, "y": g}
        self.build_road()

    def build_road(self):
        """The road of the land gate (7.19): the embankment was bare ground and did not read as a road from the balcony. A ribbon of paving 4.4 m wide follows its crown from the abutment of the
        bridge to 78 m out, with a cypress every 8 m on each side from 14 m out (the same in A and in B)."""
        S, T = self.S, self.terrain
        cx, cz = T.road_c
        nx, nz = T.road_n
        tx, tz = -nz, nx
        a0, a1, step = DITCH_W + 0.6, 78.0, 2.5
        n = int((a1 - a0) / step)
        for q in range(n):
            pa, pb = a0 + q * step, a0 + (q + 1) * step
            xa, za, xb, zb = cx + nx * pa, cz + nz * pa, cx + nx * pb, cz + nz * pb
            ya, yb = T.y(xa, za) + 0.12, T.y(xb, zb) + 0.12
            S.quad((xa - tx * 2.2, ya, za - tz * 2.2), (xa + tx * 2.2, ya, za + tz * 2.2), (xb + tx * 2.2, yb, zb + tz * 2.2), (xb - tx * 2.2, yb, zb - tz * 2.2), "stone")
        for k, pa in enumerate(np.arange(14.0, a1, 8.0)):
            for sg in (-1.0, 1.0):
                x, z = cx + nx * pa + tx * 4.4 * sg, cz + nz * pa + tz * 4.4 * sg
                tree(S, x, T.y(x, z), z, "cypress", 500 + k * 2 + int(sg > 0))

    def build_crag(self):
        """The Rock as a crag of natural stone (docs/DESIGN.md 7.16: Mont-Saint-Michel seen from the square): 40 faces round it, each of three strata that step in as they
        rise, light and dark rock in turn, and a course of dressed stone at the top under the plaza. It stays inside the circle of the old drum (13.7 to 14.6 m) so that the
        gorge, the bridges and the lift are as they were."""
        S = self.S
        n = 40
        bands = ((1.0, 5.5), (5.5, 10.0), (10.0, 13.3))
        def rad(k, b):
            if b == 0:
                return 14.65                                      # the foot meets the bed and the water of the gorge (a ring of 28 from 14.6): its 40 sides stay outside that ring, so no sky between them
            return 14.6 - 0.25 * b - 0.35 * h01(k, 300 + b)       # UNITS: metres: from 14.6 at the bed to about 13.7 at the top
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            for b, (y0, y1) in enumerate(bands):
                r00, r01 = rad(k, b), rad((k + 1) % n, b)
                r10, r11 = rad(k, b + 1) if b < 2 else 13.75, rad((k + 1) % n, b + 1) if b < 2 else 13.75
                S.quad((r00 * math.cos(a0), y0, r00 * math.sin(a0)), (r01 * math.cos(a1), y0, r01 * math.sin(a1)),
                       (r11 * math.cos(a1), y1, r11 * math.sin(a1)), (r10 * math.cos(a0), y1, r10 * math.sin(a0)),
                       "rock" if (k + b) % 3 else "rock_dark")
        S.cyl(0, 0, 13.75, 12.9, 14.0, n, "stone_wall")                 # the dressed course under the plaza

    def build_scarp(self):
        """The face of the north scarp (docs/DESIGN.md 7.16): dressed masonry from under the low ground to the level of the high, a buttress every other bay, a coping and a
        parapet at the top. The face is left open where a way of the plan crosses its line (the drops and the links), so the plan is walked as it was."""
        crossing = [st for st in self.streets if st.kind != "wall"]
        for run in SCARPS:
            x = run[0][0]
            k = 0
            while x < run[-1][0] - 0.5:
                xa, xb = x, min(x + SCARP_STEP, run[-1][0])
                za, lo_a, hi_a = scarp_at(xa)
                zb, lo_b, hi_b = scarp_at(xb)
                xm, zm = (xa + xb) / 2.0, (za + zb) / 2.0
                x, k = xb, k + 1
                if not inside_wall(xm, zm, 2.5) or any(st.dist(xm, zm)[0] < st.hw + SCARP_GAP for st in crossing):
                    continue
                lo, hi = min(lo_a, lo_b), max(hi_a, hi_b)
                tx, tz = (xb - xa), (zb - za)
                L = math.hypot(tx, tz)
                nx, nz = tz / L, -tx / L                                       # the normal toward the low ground (south)
                def off(d):
                    return ((xa + nx * d, za + nz * d), (xb + nx * d, zb + nz * d))
                self.seg_box(*off(0.2), lo - 1.5, hi, 1.6, "stone_wall")        # the face, over the slope of the ground field (one VCELL) at the line
                self.seg_box(*off(1.05), hi - 0.35, hi - 0.05, 0.3, "stone")     # the coping, standing out of the face
                self.seg_box(*off(-0.45), hi, hi + 0.9, 0.35, "stone")           # the parapet: low, so the face and the town over it are one line from the sea
                if k % 2 == 0:
                    bx, bz = xm + nx * 1.6, zm + nz * 1.6
                    self.seg_box((bx - nx * 0.6, bz - nz * 0.6), (bx + nx * 0.6, bz + nz * 0.6), lo - 1.0, hi - 1.6, 1.0, "stone_dark")

    def build_rock(self):
        S = self.S
        self.build_crag()                                                # the Rock: a crag from the bed of the gorge to the plaza
        S.cyl(0, -4, 11.0, 13.8, 14.05, 20, "ground")
        for k in range(28):                                              # the gorge: water in A, a dry bed in B, a wall of stone round it
            a0, a1 = 2 * math.pi * k / 28, 2 * math.pi * (k + 1) / 28
            r0, r1 = 14.6, 24.3
            q = ((r0 * math.cos(a0), 5.0, r0 * math.sin(a0)), (r1 * math.cos(a0), 5.0, r1 * math.sin(a0)), (r1 * math.cos(a1), 5.0, r1 * math.sin(a1)), (r0 * math.cos(a1), 5.0, r0 * math.sin(a1)))
            S.quad(*q, "water", "A")
            S.quad(*tuple((x, 2.12, z) for x, _, z in q), "silt", "B")
            S.quad((r1 * math.cos(a0), 1.0, r1 * math.sin(a0)), (r1 * math.cos(a1), 1.0, r1 * math.sin(a1)), (r1 * math.cos(a1), 14.0, r1 * math.sin(a1)), (r1 * math.cos(a0), 14.0, r1 * math.sin(a0)), "stone_wall")
            S.quad((24.8 * math.cos(a0), 14.0, 24.8 * math.sin(a0)), (24.8 * math.cos(a1), 14.0, 24.8 * math.sin(a1)), (24.3 * math.cos(a1), 14.0, 24.3 * math.sin(a1)), (24.3 * math.cos(a0), 14.0, 24.3 * math.sin(a0)), "stone")
        for k in range(28):                                              # the face of the gorge toward the town is dressed (7.19): a pilaster in every bay, two string courses and a slit between
            am = 2 * math.pi * (k + 0.5) / 28
            tx, tz = -math.sin(am), math.cos(am)
            for (rr, wd, t_, y0_, y1_, mat_) in ((24.3 + 0.4, 1.1, 0.8, 1.0, 13.2, "stone"), (24.3 + 0.12, 5.2, 0.24, 7.2, 7.7, "stone"), (24.3 + 0.18, 5.4, 0.36, 12.6, 13.2, "stone")):
                px, pz = rr * math.cos(am), rr * math.sin(am)
                self.seg_box((px - tx * wd / 2, pz - tz * wd / 2), (px + tx * wd / 2, pz + tz * wd / 2), y0_, y1_, t_, mat_)
            if k % 2 == 0:
                for yy in (3.2, 9.6):
                    px, pz = 24.3 * math.cos(am), 24.3 * math.sin(am)
                    self.seg_box((px - tx * 0.2, pz - tz * 0.2), (px + tx * 0.2, pz + tz * 0.2), yy, yy + 1.8, 0.2, "glass")
        for k in range(14):
            a = 2 * math.pi * h01(k, 5)
            r = 15.5 + 8 * h01(k, 6)
            S.box(r * math.cos(a) - 0.6, r * math.cos(a) + 0.6, 2.0, 2.0 + 0.5 + 0.6 * h01(k, 7), r * math.sin(a) - 0.5, r * math.sin(a) + 0.5, "debris", "B")
        lm.church_rock(S, 0.0, 1.0, 14.0)                              # the church and the tower (docs/DESIGN.md 7.16: the first two of the hand-made buildings)
        lm.tower_rock(S, *TOWER)
        for sg in (1, -1):                                               # the bridges over the gorge: the east one whole, the west one broken in the middle in B
            for (x0, x1) in ((13.0, 21.0), (21.0, 28.0)):
                a, b = sg * x0, sg * x1
                lo, hi = min(a, b), max(a, b)
                if sg < 0 and x0 == 21.0:
                    S.box(lo, hi, 13.4, 13.9, -1.6, 1.6, "stone_wall", "A")
                    S.box(lo, hi, 3.0, 4.2, -1.6, 1.6, "debris", "B")
                else:
                    S.box(lo, hi, 13.4, 13.9, -1.6, 1.6, "stone_wall")
                S.box(lo, hi, 13.9, 14.7, -1.6, -1.35, "stone_wall")
                S.box(lo, hi, 13.9, 14.7, 1.35, 1.6, "stone_wall")
        for sx in (-1, 1):                                               # the lift: two posts on the south face, its house at the foot
            S.box(-5.5 + sx - 0.2, -5.5 + sx + 0.2, 2.0, 17.0, -17.4, -16.6, "stone_dark")
        S.box(-7.0, -4.0, 2.0, 4.6, -20.4, -18.4, "stone_dark")
        S.box(-6.0, -5.0, 14.2, 15.4, -16.4, -15.6, "iron", "A")
        for ch in self.chambers:                                         # the locks: a chamber beside the way up, water in A, silt in B, a wall of stone and a gate at each end
            ly, hl, hw = ch["y"], ch["hl"], ch["hw"]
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
            S.rot(m, (0, 0, 0), (0, 1, 0), -math.degrees(math.atan2(ch["ax"][0], ch["ax"][1])))
            S.shift(m, (ch["c"][0], 0, ch["c"][1]))

    def build_places(self):
        S = self.S
        # the clock tower of the west, with the way through its foot along the arcade to the garden lane (ct -> wg)
        cx, cz, _, cy = self.pads[0]
        wx, wz = mg.NODES["wg"][2] - cx, mg.NODES["wg"][3] - cz
        L = math.hypot(wx, wz)
        S.box(cx - 4.4, cx + 4.4, cy - 4.0, cy, cz - 4.4, cz + 4.4, "stone_dark")
        lm.clock_tower(S, cx, cz, cy, (wx / L, wz / L))
        # the water tower of the east
        px, pz, _, py = self.pads[1]
        S.box(px - 4.6, px + 4.6, py - 4.0, py, pz - 4.6, pz + 4.6, "stone_dark")
        lm.water_tower(S, px, pz, py)
        # the aqueduct: standing in A on tall arches over the valley, fallen into heaps in B
        ax0, az0, ax1, az1, yd = 90.0, 31.0, 122.0, 32.8, 36.6
        L_ = math.hypot(ax1 - ax0, az1 - az0)
        nb = 3
        bay = L_ / nb
        m = S.mark()
        for k in range(nb + 1):                                      # the piers
            gx = ax0 + (ax1 - ax0) * k / nb
            gz = az0 + (az1 - az0) * k / nb
            gy = min(self.terrain.y(gx, gz), yd - 8.0)
            S.box(k * bay - 1.1, k * bay + 1.1, gy - 1.0, yd, -1.1, 1.1, "stone_wall")
        for k in range(nb):                                          # the arches: stepped, from the springing to the crown, and the wall over them
            cx = (k + 0.5) * bay
            gy = min(self.terrain.y(ax0 + (ax1 - ax0) * (k + 0.5) / nb, az0 + (az1 - az0) * (k + 0.5) / nb), yd - 8.0)
            spring = gy + (yd - 1.5 - gy) * 0.55
            hgt = yd - 1.5 - spring
            nl = 9
            half = (bay - 2.0) / 2.0
            for l in range(nl):
                yy0 = spring + hgt * l / nl
                wl = half * math.sqrt(max(0.0, 1.0 - ((l + 0.5) / nl) ** 2))
                S.box(cx - half - 0.0, cx - wl, yy0, yy0 + hgt / nl, -1.0, 1.0, "stone_wall")
                S.box(cx + wl, cx + half + 0.0, yy0, yy0 + hgt / nl, -1.0, 1.0, "stone_wall")
            S.box(cx - half, cx + half, yd - 1.5, yd, -1.0, 1.0, "stone")
        S.box(-1.4, L_ + 1.4, yd, yd + 1.1, -1.6, 1.6, "stone")
        S.box(-1.4, L_ + 1.4, yd + 1.1, yd + 2.0, -1.6, -1.2, "stone_wall")
        S.box(-1.4, L_ + 1.4, yd + 1.1, yd + 2.0, 1.2, 1.6, "stone_wall")
        S.box(-1.4, L_ + 1.4, yd + 1.1, yd + 1.25, -1.2, 1.2, "water", "A")
        S.retag(m, "A")
        S.rot(m, (0, 0, 0), (0, 1, 0), -math.degrees(math.atan2(az1 - az0, ax1 - ax0)))
        S.shift(m, (ax0, 0.0, az0))
        for k in range(6):                                           # the heaps of the fallen arches in B, on the floor of the valley
            gx = ax0 + (ax1 - ax0) * (k + 0.5) / nb
            gz = az0 + (az1 - az0) * (k + 0.5) / nb
            gy = self.terrain.y(gx, gz)
            S.box(gx - 1.6, gx + 1.6, gy, gy + 0.8 + 1.4 * h01(k, 9), gz - 1.4, gz + 1.4, "debris", "B")
            S.box(gx + 0.6, gx + 2.4, gy, gy + 0.5 + 0.8 * h01(k, 19), gz + 0.4, gz + 2.0, "stone_wall", "B")
        # the tannery chimney of the north: a tall stack of brick with smoke in A only
        cx, cz, _, cy = self.pads[2]
        S.cyl(cx, cz, 1.4, cy - 1.0, cy + 4.0, 8, "brick")
        S.cyl(cx, cz, 1.2, cy + 4.0, cy + 14.0, 8, "brick", r1=0.8)
        S.cyl(cx, cz, 1.0, cy + 14.0, cy + 14.5, 8, "stone")
        for k in range(4):
            S.cyl(cx + 0.7 * k, cz + 0.5 * k, 1.0 + 0.3 * k, cy + 15.0 + 1.6 * k, cy + 16.4 + 1.6 * k, 8, "cloth_cream", "A", r1=0.9 + 0.3 * k)
        # the seats of the theatre: half rings facing south, in front of the stage house
        cx, cz, _, cy = self.pads[3]
        for ring in range(7):
            r = 7.0 + 1.9 * ring
            for k in range(16):
                a0, a1 = math.pi * k / 16, math.pi * (k + 1) / 16
                p0, p1 = (cx + r * math.cos(a0), cz + r * math.sin(a0)), (cx + r * math.cos(a1), cz + r * math.sin(a1))
                self.seg_box(p0, p1, cy - 0.5, cy + 0.2 + 0.5 * ring, 1.8, "stone")
        S.box(cx - 5.0, cx + 5.0, cy - 0.4, cy + 0.4, cz - 4.0, cz + 0.6, "wood")
        # the night bell tower and the watch post on the cliff
        bx, bz = 14.0, 86.0
        by = self.ground_y(bx, bz)
        S.cyl(bx, bz, 3.4, by - 4.0, by, 8, "stone_dark")
        lm.bell_tower(S, bx, bz, by)
        wx_, wz_ = 6.0, 79.0
        wy = self.ground_y(wx_, wz_)
        S.box(wx_ - 3.0, wx_ + 3.0, wy - 2.0, wy + 3.6, wz_ - 2.5, wz_ + 2.5, "plaster_w")
        S.prism_x([(wz_ - 3.0, wy + 3.6), (wz_, wy + 5.6), (wz_ + 3.0, wy + 3.6)], wx_ - 3.3, wx_ + 3.3, "roof")
        S.cyl(0, -37, 2.6, 0.0, 0.7, 12, "stone")                          # the fountain of the fish market and the great well
        S.cyl(0, -37, 2.2, 0.6, 0.72, 12, "water", "A")
        S.cyl(-47, 6, 1.4, 6.0, 7.0, 10, "stone")
        S.cyl(-47, 6, 1.1, 6.9, 7.02, 10, "water", "A")

    def build_houses(self):
        S = self.S
        hs.S = S
        for lot in self.lots:
            F, fwd, w, d = lot["F"], lot["fwd"], lot["w"], lot["d"]
            y = lot["y"]
            style = STYLE[self.district_at(*lot["c"])]
            m = S.mark()
            if lot.get("lm"):
                fn = lm.BUILDERS[lot["lm"]][0]
                fn(S, w, d, lot["seed"], style)
                self.stats["landmarks"] += 1
            else:
                dmg = self.damage_of(lot)
                nf = self.floors_of(lot)
                lit = 0.28 if lot["c"][1] < -20 else 0.18
                flat = h01(lot["seed"], 79) < style["flat"]
                dist = 1e9 if self.cam_eye is None else float(np.linalg.norm(np.array([lot["c"][0], y + 4.0, lot["c"][1]]) - self.cam_eye))
                if dist < self.near:
                    house_near(S, w, d, nf, lot["seed"], dmg, lit, flat, style)
                    self.stats["near"] += 1
                else:
                    far_house(S, w, d, nf, lot["seed"], dmg, lit, flat, style)
                    self.stats["far"] += 1
                self.stats["damage"][dmg] += 1
            rx, rz = fwd[1], -fwd[0]                                      # a skirt under the house down to the ground at its lowest corner
            low = y
            for a in (0.0, 1.0):
                for b in (0.0, 1.0):
                    low = min(low, self.ground_y(F[0] + (a - 0.5) * w * rx + b * d * fwd[0], F[1] + (a - 0.5) * w * rz + b * d * fwd[1]))
            if y - low > 0.1:
                S.box(0.0, w, low - y - 0.4, 0.0, 0.0, d, "stone_dark")
            frame_into(S, m, F, fwd, y, w)
            if lot.get("lm") == "market_hall":                            # the carpenters' scaffold against its end, in A
                m2 = S.mark()
                lm.scaffold(S, -0.5, -0.2, 4.0, 1.4, 8.0)
                frame_into(S, m2, F, fwd, y, w)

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
        self.build_scarp()
        self.build_places()
        self.build_houses()
        return time.time() - t


# ------------------------------------------------------------------------------------------------------------------------------------- the views
VIEWS = {
    "overview": dict(cam=Cam((70.0, 118.0, -235.0), (16.0, 4.0, -22.0), 42, 1400, 800), near=-1.0, box=((-110, -10, -90), (115, 60, 90)), fog=0.0028),
    "quay": dict(cam=Cam((6.0, -3.2, -96.0), (0.0, 5.0, -62.0), 78, 1400, 800), near=90.0, box=((-55, -9, -100), (55, 40, -40))),
    "harbour": dict(cam=Cam((-38.0, -2.4, -88.0), (34.0, 4.0, -112.0), 68, 1400, 800), near=40.0, box=((-60, -9, -135), (110, 40, -55))),
    "market": dict(cam=Cam((-40.0, 25.0, -20.0), (-58.0, 11.0, 14.0), 62, 1400, 800), near=70.0, box=((-95, -3, -25), (-15, 45, 45))),
    "walk": dict(cam=Cam((84.0, 33.0, -2.0), (24.0, 9.0, -22.0), 64, 1400, 800), near=62.0, box=((20, -3, -50), (100, 45, 40))),
    "rock": dict(cam=Cam((-34.0, 24.0, -34.0), (0.0, 22.0, 5.0), 58, 1400, 800), near=40.0, box=((-60, -3, -60), (60, 60, 40)), fog=0.004),
    "outside": dict(cam=Cam((150.0, 24.0, -6.0), (86.0, 22.0, 8.0), 62, 1400, 800), near=-1.0, box=((50, -20, -50), (160, 70, 70)), fog=0.004),
    "gate": dict(cam=Cam((-112.0, 46.0, 62.0), (-62.0, 18.0, 48.0), 58, 1400, 800), near=60.0, box=((-135, -10, 20), (-20, 60, 115)), fog=0.004),
    "reveal_wa": dict(cam=Cam((84.2, 19.0, -31.2), (58.0, 1.0, -122.0), 92, 1400, 800), near=-1.0, box=((-30, -12, -140), (150, 60, 20)), fog=0.003),
    "reveal_wpo": dict(cam=Cam((11.0, 43.5, 73.4), (2.0, 12.0, -30.0), 72, 1400, 800), near=-1.0, box=((-100, -10, -80), (110, 70, 100)), fog=0.003),
    "reveal_fm": dict(cam=Cam((5.0, 1.9, -41.0), (36.0, 20.0, -2.0), 90, 1400, 800), near=-1.0, box=((-90, -8, -75), (110, 60, 40)), fog=0.003),
    "reveal_mo": dict(cam=Cam((14.0, 3.2, -127.0), (-2.0, 12.0, 30.0), 72, 1400, 800), near=-1.0, box=((-100, -12, -140), (110, 60, 40)), fog=0.003),
    "reveal_lg": dict(cam=Cam((-55.4, 29.6, 59.4), (-90.0, 9.0, 80.0), 74, 1400, 800), near=-1.0, box=((-190, -12, 0), (-30, 60, 150)), fog=0.003),
    "cove": dict(cam=Cam((-30.0, 0.5, -108.0), (-92.0, 2.0, -176.0), 74, 1400, 800), near=-1.0, box=((-150, -12, -230), (-10, 40, -90)), fog=0.003),
}


def view_rays(cam, nu=13, nv=7):
    """The directions of a grid of rays through the picture of a camera (the corners and the edges included)."""
    out = []
    for a in np.linspace(-1.0, 1.0, nu):
        for b in np.linspace(-1.0, 1.0, nv):
            d = cam.f + a * cam.tan * cam.aspect * cam.r + b * cam.tan * cam.u
            out.append(d / np.linalg.norm(d))
    return out


def check_town(town, name="the town", cam=None):
    """The checks of a built town: what the player would see and must not (a way or a stair over nothing, a house on a slope, houses on one another, the edge of the ground, a camera in a
    wall), and what must be shut (the harbour has walls and cliffs on every side: the player can go to the quay and the town and nowhere else). Returns the list of what failed."""
    bad = []
    lots = town.lots
    if len(lots) < 65:
        bad.append("%s has %d houses and buildings (at least 65)" % (name, len(lots)))
    if town.stats["landmarks"] < 7:
        bad.append("only %d buildings of landmarks.py stand in the town (at least 7)" % town.stats["landmarks"])
    for lot in lots:
        if math.hypot(lot["c"][0], lot["c"][1]) < 27.0:
            bad.append("a house stands on the Rock or in the gorge at (%.0f, %.0f)" % lot["c"])
        if not inside_wall(lot["c"][0], lot["c"][1], 0.0):
            bad.append("a house stands outside the wall at (%.0f, %.0f)" % lot["c"])
        F, fwd, w, d = lot["F"], lot["fwd"], lot["w"], lot["d"]
        rx, rz = fwd[1], -fwd[0]
        hs_ = [town.ground_y(F[0] + a_ * w * rx + b_ * d * fwd[0], F[1] + a_ * w * rz + b_ * d * fwd[1]) for a_ in (-0.5, 0.0, 0.5) for b_ in (0.0, 0.5, 1.0)]
        if lot["y"] - min(hs_) > 2.2:
            bad.append("a house has a base of %.1f m (at most 2.2 m) at (%.0f, %.0f)" % (lot["y"] - min(hs_), lot["c"][0], lot["c"][1]))
        if max(hs_) - lot["y"] > (8.5 if lot.get("quay") else 2.6) and not lot.get("lm"):
            bad.append("a house is buried %.1f m in the slope (at most 2.6 m) at (%.0f, %.0f)" % (max(hs_) - lot["y"], lot["c"][0], lot["c"][1]))
    for i, a in enumerate(lots):
        for b in lots[i + 1:]:
            if math.hypot(a["c"][0] - b["c"][0], a["c"][1] - b["c"][1]) < 0.35 * (a["r"] + b["r"]):
                bad.append("two houses on one place at (%.0f, %.0f)" % a["c"])
    if min(town.stats["damage"]) == 0:
        bad.append("B has not all three states of a house: %s" % town.stats["damage"])
    if len(town.S.tris) > 900000:
        bad.append("%d triangles (at most 900,000)" % len(town.S.tris))
    floating = 0
    for kind, x, z, y0, st in town.solids:
        if kind == "slab" and st.kind != "wall" and not (QUAY_X0 <= x <= QUAY_X1 and z <= -61.0) and not any(o is not st and o.dist(x, z)[0] < o.hw + 2.5 for o in town.streets):
            g = town.ground_y(x, z)
            if (y0 + 0.6) - g > 1.2 and inside_wall(x, z, 0.0):
                floating += 1
                if floating <= 5:
                    bad.append("a paved way hangs %.1f m over the ground at (%.0f, %.0f)" % ((y0 + 0.6) - g, x, z))
        elif kind == "stair":
            for t in (0.0, 0.5, 1.0):
                (px, pz), _, _ = st.at(st.length * t)
                g = town.ground_y(px, pz)
                if y0 > g + 0.1 and inside_wall(px, pz, 0.0) and g > -50:
                    bad.append("a stair does not go under the ground at (%.0f, %.0f)" % (px, pz))
    if floating > 5:
        bad.append("%d paved ways hang over the ground in all" % floating)
    # the wall is a cliff of masonry seen from outside (docs/DESIGN.md 7.16, rule 15): every 6 m along it the ditch is at least 14 m under its walk (the flooded moat of the south-west
    # at least 11 m), the ground at the far side of the ditch at least 8 m under it, and the ground in a ring from 12 to 60 m outside never higher than 6 m under it
    wm = town.wm
    tall = 0
    for k in range(0, wm.ng, 4):
        px, pz = float(wm.P[k, 0]), float(wm.P[k, 1])
        nx, nz = float(wm.N[k, 0]), float(wm.N[k, 1])
        top = float(wm.TOP[k])
        need = 11.0 if wm.FLOOR[k] <= SEA_Y - 0.5 else 14.0
        if top - float(wm.FLOOR[k]) < need:
            tall += 1
            if tall <= 4:
                bad.append("the wall is only %.1f m over its ditch at (%.0f, %.0f) (at least %.0f m)" % (top - float(wm.FLOOR[k]), px, pz, need))
        for dist in (DITCH_W + 2.0, 12.0, 20.0, 30.0, 45.0, 60.0):
            yy = town.terrain.y(px + nx * dist, pz + nz * dist)
            near_gate = math.hypot(px - GATE[0], pz - GATE[1]) < 24.0
            need_ = 5.0 if near_gate and dist < 14.0 else (8.0 if dist < 14.0 else 6.0)           # at the land gate the road climbs to the sill over a causeway
            if pz > -35.0 and top - yy < need_:
                tall += 1
                if tall <= 4:
                    bad.append("the ground %.0f m outside the wall at (%.0f, %.0f) is only %.1f m under its walk (at least %.0f m)" % (dist, px, pz, top - yy, need_))
                break
    if tall > 4:
        bad.append("the wall is too low over its ground at %d places in all" % tall)
    # the front of the town on the quay (rule 14): the buildings of the working harbour on the line of the sea wall, west and east of the forecourt of the sea gate, none near the gate
    quay_lots = [l for l in lots if l.get("quay")]
    for l in quay_lots:
        if abs(l["F"][1] + 64.6) > 0.01 or l["F"][0] - l["w"] / 2 < QUAY_X0 - 0.1 or l["F"][0] + l["w"] / 2 > QUAY_X1 + 0.1 or l["fwd"] != (0.0, 1.0):
            bad.append("a building of the sea front does not face the quay at (%.0f, %.0f)" % l["c"])
        if l["F"][0] - l["w"] / 2 < Town.FORECOURT - 0.1 and l["F"][0] + l["w"] / 2 > -Town.FORECOURT + 0.1:
            bad.append("a building of the sea front stands in the forecourt of the sea gate at (%.0f, %.0f)" % l["c"])
        if not l.get("lm"):
            bad.append("a house stands on the line of the quay at (%.0f, %.0f): the line is for the buildings of a harbour" % l["c"])
    for (x0, x1) in Town.QUAY_RUNS:
        covered = sum(l["w"] for l in quay_lots if x0 - 0.1 <= l["F"][0] <= x1 + 0.1)
        if covered < 0.8 * (x1 - x0):
            bad.append("the front of the quay between x = %.0f and %.0f is built over only %.0f%% of its length" % (x0, x1, 100.0 * covered / (x1 - x0)))
    if sum(1 for l in quay_lots if l.get("lm") in ("warehouse", "customs", "tavern")) < 3:
        bad.append("the quay lacks its warehouse, its inn or its customs house")
    # the coast (docs/DESIGN.md 7.19): seen and never reached; the cove has its hamlet, and the bay has its stacks
    if town.stats.get("cottages", 0) < 5:
        bad.append("the cove of the west shore has %d cottages (at least 5)" % town.stats.get("cottages", 0))
    south = [p for p in WALL if p[1] == -62.5]
    if len(south) != 2 or min(p[0] for p in south) > -57.9 or max(p[0] for p in south) < 59.9:
        bad.append("the sea wall does not reach the two corner towers of the wall")
    # one highest thing (docs/DESIGN.md 7.16): nothing that stands in the town reaches the lamps of the mast of the Rock
    top = TOWER[2] + lm.MAST_LAMP_Y
    over = [(float(t[:, 1].max()), m) for t, m in zip(town.S.tris, town.S.mats) if m not in ("mast", "mast_glass") and t[:, 1].max() > top
            and inside_wall(float(t[:, 0].mean()), float(t[:, 2].mean()), 0.0)]
    if over:
        bad.append("%d faces in the town stand over the lamps of the mast (%.1f m), the highest at %.1f m (%s)" % (len(over), top, max(over)[0], max(over)[1]))
    # the north scarp is not climbed: along its line, the ground over it is more than a jump over the ground under it
    for x in [x for run in SCARPS for x in np.arange(run[0][0] + 3.0, run[-1][0] - 3.0, 3.0)]:
        zl, _, _ = scarp_at(x)
        lo_, hi_ = town.field_at(x, zl - 2.0), town.field_at(x, zl + 2.0)
        if lo_ is not None and hi_ is not None and inside_wall(x, zl + 2.0, 3.0) and hi_ - lo_ <= JUMP:
            bad.append("the north scarp at x = %.0f is %.1f m high: a jump climbs it" % (x, hi_ - lo_))
    # no way leads out of the town: a flood from the quay with the body of the game (up by a full jump at most, down by any fall) reaches no place outside the wall but the ditch
    _, leaked, in_ditch, missed = town.reach()
    if leaked.any():
        jj, ii = np.argwhere(leaked)[0]
        bad.append("a way leads out of the town: %d cells outside the ditch are reached, the first at (%.0f, %.0f)" % (int(leaked.sum()), town.xs_g[ii], town.zs_g[jj]))
    town.stats["ditch_cells"] = int(in_ditch.sum())
    town.stats["inside_missed"] = int(missed.sum())
    # the reveals (rule 15): what each shows is seen from it, and from the place before it not more than one of them
    for where, shows, before, _ in mg.VISTAS:
        eye = town.eye_at(where)
        for name in shows:
            if not town.sees(eye, name):
                bad.append("the reveal %s does not show the %s" % (where, name))
        e0 = town.eye_at(before)
        n0 = sum(1 for name in shows if town.sees(e0, name))
        if n0 > 1:
            bad.append("the place before the reveal %s (%s) already shows %d of its %d landmarks (at most one)" % (where, before, n0, len(shows)))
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
                p_ = cam.eye + d * t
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


def run_views(keys=None, out=None, ss=2, stats_only=False, run_check=False):
    """Builds the town for each view (the houses near its camera whole), optionally holds it to its checks, and draws it in A and in B (the entry of `dlmap view`). Returns 1 when a check fails."""
    out = out or os.path.join(HERE, "..", "..", "docs", "images", "map")
    keys = list(keys or VIEWS)
    for k in keys:
        if k not in VIEWS:
            raise SystemExit("no such view: %s (one of %s)" % (k, ", ".join(VIEWS)))
    os.makedirs(out, exist_ok=True)
    failed_all = []
    for k in keys:
        v = VIEWS[k]
        town = Town(cam_eye=v["cam"].eye, near=v["near"])
        dt = town.build()
        print("%s: %d lots (%d landmarks, %d near, %d far; B damage %s), %d triangles, built in %.1f s" % (k, len(town.lots), town.stats["landmarks"], town.stats["near"], town.stats["far"],
                                                                                                      town.stats["damage"], len(town.S.tris), dt), flush=True)
        if run_check:
            failed = check_town(town, k, v["cam"])
            failed_all += failed
            print("  %d checks of %s failed" % (len(failed), k), *failed, sep="\n    " if failed else "")
        if stats_only or run_check:
            continue
        for world in "AB":
            t = time.time()
            im = render(town.S, world, v["cam"], PAL, KINDS, hs.EMISSIVE, ss=ss, shadow_res=3072, shadow_box=v["box"], fog=v.get("fog", 0.012), ink_fade=(70.0, 360.0))
            save(im, os.path.join(out, "town_%s_%s.png" % (k, world)))
            print("  %s %s drawn in %.1f s" % (k, world, time.time() - t), flush=True)
    return 1 if failed_all else 0
