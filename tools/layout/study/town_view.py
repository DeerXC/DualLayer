"""town_view.py - the plan of the whole map built as a town in volumes and drawn in flat colour and ink (docs/DESIGN.md 6.12 and 7.14): the streets of tools/layout/study/map_graph.py, the
terrain between them, the houses along them (built with the parts of house_study.py: reveals, sills, voussoirs, shutters, balconies, tiles laid in rows, pergolas), the wall, the
Rock and the landmarks, in A and in B, drawn by render3d.py. It is a study: not the game and not the model of the town (tools/layout/city_model.py), with the coordinates of the plan
(x east, z north, y up; metres), so that what is judged here is the shape of the map and the look of its places before anything is modelled.

A house near the camera has the whole front of a house of house_study.py (about 3,000 to 5,000 triangles); the others are a box, a roof and rows of windows (about 100). What a house
is in B is one of three: whole (shutters hanging, a vine), its roof fallen in at one place, or its top storey gone (the storey is a part of A only, and B has its stumps and its heap).

    python tools/layout/study/town_view.py [--out DIR] [--ss 1|2] [VIEW ...]      the views (quay, walk, market, overview) in A and in B (1 to 4 minutes each at --ss 2)
    python tools/layout/study/town_view.py --stats                               only the numbers of the scene
    python tools/layout/study/town_view.py --check                               builds the scene of each view and holds it to its checks (about 40 s)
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
PLASTERS = ("plaster_m", "plaster_l", "plaster_r", "plaster_g", "plaster_w", "plaster_b", "plaster_p")
SHUTTERS = ("shutter_blue", "shutter_green", "shutter_red")
WALL = [(0, -62), (30, -63), (60, -50), (88, -22), (96, 12), (88, 38), (62, 58), (30, 64), (-20, 65), (-52, 58), (-74, 38), (-88, 10), (-88, -30), (-58, -56)]
LOCKS = ["l1", "l2", "l3", "l4"]
CELL = 2.5
SEA_Y = -6.45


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

    def at(self, s):
        """Point, tangent and height at the distance s along the way."""
        s = max(0.0, min(self.length, s))
        for i in range(2):
            if s <= self.cum[i + 1] + 1e-9:
                p, q = self.pts[i], self.pts[i + 1]
                seg = self.cum[i + 1] - self.cum[i]
                t = (s - self.cum[i]) / (seg + 1e-9)
                tx, tz = (q[0] - p[0]) / (seg + 1e-9), (q[1] - p[1]) / (seg + 1e-9)
                y = self.ya + (self.yb - self.ya) * (s / (self.length + 1e-9))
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
                best = (d, self.ya + (self.yb - self.ya) * (s / (self.length + 1e-9)), s)
        return best


def make_streets():
    out = []
    for a, b, kind, moments, one in mg.EDGES:
        if kind in ("roof", "drop"):
            continue
        if kind == "lift":
            continue
        xa, za, _ = mg.place(a)
        xb, zb, _ = mg.place(b)
        if math.hypot(xb - xa, zb - za) < 1.0:
            continue                      # a stair inside a tower: it has no place on the ground
        out.append(Street(a, b, kind, moments))
    return out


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
        r = math.hypot(x, z)
        if r < 13.5:
            return 14.0
        if r < 16.5:
            t = (r - 13.5) / 3.0
            return 14.0 - 12.0 * t * t * (3.0 - 2.0 * t)
        if r < 24.0:
            return 2.0
        if r < 27.5:
            t = (r - 24.0) / 3.5
            return 2.0 + (max(2.5, min(14.0, self.hill(x, z))) - 2.0) * t * t * (3.0 - 2.0 * t)
        if z < -64.0:
            return -6.0 if (z > -77.0 and -42.0 < x < 38.0) else -8.5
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
        for (lx, lz, half, base) in self.lots:
            if abs(x - lx) < half + 0.5 and abs(z - lz) < half + 0.5:
                y0 = min(y0, base - 0.06)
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


def house_near(S, w, d, nf, seed, damage, lit_chance, flat):
    """A house in the language of house_study.py, in its own frame (front wall on z = 0, x 0..w, y 0 at the door sill). damage: 0 whole, 1 roof fallen in at one place, 2 top storey gone in B."""
    hs.S = S
    rnd = lambda *k: h01(seed, *k)
    mat = PLASTERS[int(rnd(1) * len(PLASTERS)) % len(PLASTERS)]
    shut = SHUTTERS[int(rnd(2) * 3) % 3]
    shut2 = SHUTTERS[(int(rnd(3) * 3) + 1) % 3]
    fh = [3.5] + [3.2] * (nf - 1)
    ys = np.cumsum([0.0] + fh)
    H = float(ys[-1])
    ncol = max(1, int(round(w / 2.7)))
    cw = w / ncol
    door = int(rnd(4) * ncol) % ncol
    shop = rnd(5) < 0.22 and ncol >= 2 and (door + 1) % ncol != door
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
    if nf >= 2 and rnd(7) < 0.28 and ncol >= 2:                             # a balcony on the first floor, over the door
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
        if rnd(13) < 0.7:
            px0, px1, pz0, pz1 = 0.5, w - 0.5, 0.6, min(d - 0.6, 3.6)
            for xx in np.linspace(px0, px1, max(2, int(w / 2.2) + 1)):
                for zz in (pz0, pz1):
                    S.box(xx - 0.07, xx + 0.07, H + 0.32, H + 2.6, zz - 0.07, zz + 0.07, "wood")
            for zz in np.linspace(pz0, pz1, 5):
                S.box(px0 - 0.1, px1 + 0.1, H + 2.58, H + 2.66, zz - 0.05, zz + 0.05, "wood")
            for xx in np.arange(px0, px1, 0.45):
                S.box(xx - 0.03, xx + 0.03, H + 2.66, H + 2.72, pz0 - 0.1, pz1 + 0.1, "wood")
    else:
        pitch = 0.45 + 0.2 * rnd(14)
        zr = d / 2.0
        yE = H + 0.05
        yR = yE + (zr + 0.45) * pitch
        S.prism_x([(0.0, H), (zr, yR - 0.14), (d, H)], 0.0, w, mat)                                                    # the gable ends
        hs.roof_gable(-0.25, w + 0.25, -0.45, yE, zr, yR, "roof", rows=True)
        S.prism_x([(zr, yR), (d + 0.45, yE), (d + 0.45, yE - 0.13), (zr, yR - 0.13)], -0.25, w + 0.25, "roof2")
        if rnd(15) < 0.6:
            hs.chimney(0.5 + (w - 1.0) * rnd(16), zr + 0.9, yR - 1.2, yR + 0.9)
        if damage == 1:
            # in B the front slope has fallen in at one place: take the front roof out of B and put it back with a gap
            set_world(S, roof_first, "A")
            gx = 0.3 + (w - 1.6) * rnd(17)
            hs.roof_gable(-0.25, w + 0.25, -0.45, yE, zr, yR, "roof", rows=True, gap=(gx, gx + 1.3 + 0.8 * rnd(18)), world="B")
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
    if damage != 2 or nf < 2:
        # a vine on the front in B and a weedy step
        hx = 0.4 + (w - 0.8) * rnd(19)
        hs.vine([(hx, 0.2), (hx + 0.1, 1.6), (hx - 0.1, 3.2), (hx + 0.1, min(H - 0.4, 4.6))], 0.0, int(seed * 7) % 97, 0.05, 1.0)
    return H


def far_house(S, w, d, nf, seed, damage, lit_chance, flat):
    """A house at a distance: the box, the roof and rows of windows."""
    rnd = lambda *k: h01(seed, *k)
    mats = ("far_a", "far_b", "far_c", "far_d")
    mat = mats[int(rnd(1) * 4) % 4]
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
        S.prism_x([(-0.4, H), (zr, yR), (d + 0.4, H)], -0.25, w + 0.25, "roof_far")
        if damage == 2 and nf >= 2:
            set_world(S, rm, "A")
        elif damage == 1:
            set_world(S, rm, "A")
            gx = 0.2 + (w - 1.4) * h01(seed, 3)
            S.prism_x([(-0.4, H), (zr, yR), (d + 0.4, H)], -0.25, gx, "roof_far", "B")
            S.prism_x([(-0.4, H), (zr, yR), (d + 0.4, H)], gx + 1.4, w + 0.25, "roof_far", "B")
    return H


# ------------------------------------------------------------------------------------------------------------------------------------- the town
class Town:
    def __init__(self, cam_eye=None, near=45.0, seed=3):
        self.S = Scene()
        self.cam_eye = np.asarray(cam_eye, float) if cam_eye is not None else None
        self.near = near
        self.streets = make_streets()
        self.ground = Ground(self.streets)
        self.lots = []
        self.stats = {"near": 0, "far": 0, "damage": [0, 0, 0]}

    def lot_ok(self, corners, si, hubs, basins, nodes):
        for (x, z) in corners:
            if math.hypot(x, z) < 30.0 or not inside_wall(x, z, 4.0) or z < -58.0:
                return False
            if any(math.hypot(x - hx, z - hz) < 7.0 for hx, hz in hubs) or any(math.hypot(x - bx, z - bz) < 8.0 for bx, bz in basins):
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
        basins = [(mg.NODES[i][2], mg.NODES[i][3]) for i in LOCKS]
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
                    for dd in (d, 6.4, 5.4):
                        d = dd
                        corners = [(F[0] + a * rx * w / 2 + b * fwd[0] * d, F[1] + a * rz * w / 2 + b * fwd[1] * d) for a in (-1, 0, 1) for b in (0.0, 0.5, 1.0)]
                        ok = self.lot_ok(corners, si, hubs, basins, nodes)
                        if ok:
                            break
                    if ok:
                        cx, cz = F[0] + fwd[0] * d / 2, F[1] + fwd[1] * d / 2
                        r = math.hypot(w, d) / 2.0
                        if any(math.hypot(cx - ox, cz - oz) < (r + orr) * 0.78 for ox, oz, orr in taken):
                            ok = False
                    if ok:
                        taken.append((cx, cz, r))
                        self.lots.append({"F": F, "fwd": fwd, "w": w, "d": d, "y": ys + 0.14, "seed": 1000 * si + round(s * 3) + (0 if side > 0 else 500), "c": (cx, cz), "r": r})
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
            if inside_wall(cx, cz, 2.0) and not any(math.hypot(cx - ox, cz - oz) < 3.0 for ox, oz, orr in taken):
                r = math.hypot(w, d) / 2.0
                taken.append((cx, cz, r))
                self.lots.append({"F": (cx, -57.4), "fwd": (0.0, 1.0), "w": w, "d": d, "y": -2.6, "seed": 7000 + k, "c": (cx, cz), "r": r, "quay": True})
            x += w + (0.0 if h01(k, 43) < 0.7 else 0.4)
            k += 1

    def infill(self, taken, hubs, nodes, basins):
        """Houses in the ground between the ways: on a jittered grid, each facing the nearest way, where nothing else stands."""
        streets = [s for s in self.streets if s.kind != "wall"]
        for gz in np.arange(-56.0, 64.0, 5.8):
            for gx in np.arange(-86.0, 94.0, 5.8):
                x = gx + 3.0 * (h01(gx, gz, 1) - 0.5)
                z = gz + 3.0 * (h01(gx, gz, 2) - 0.5)
                if math.hypot(x, z) < 31.0 or not inside_wall(x, z, 5.0):
                    continue
                zone = 0.85 if z < -28 else (0.75 if x < -28 else (0.5 if x > 30 and z < 36 else 0.7))
                if h01(gx, gz, 3) > zone:
                    continue
                if any(math.hypot(x - hx, z - hz) < 9.0 for hx, hz in hubs) or any(math.hypot(x - bx, z - bz) < 11.0 for bx, bz in basins):
                    continue
                if math.hypot(x - 22.0, z - 40.0) < 17.0 or math.hypot(x - 40.0, z - 38.0) < 6.0 or math.hypot(x + 52.0, z - 17.0) < 6.0 or math.hypot(x - 84.0, z - 26.0) < 8.0:
                    continue
                best = (1e9, None, 0.0)
                for st in streets:
                    d, ys, sp = st.dist(x, z)
                    if d < best[0]:
                        best = (d, st, ys)
                d0, st, ys = best
                if d0 < st.hw + 4.0:
                    continue
                pc, tg, _ = st.at(st.dist(x, z)[2])
                fx, fz = x - pc[0], z - pc[1]                      # away from the way: from the front of the house to its back
                fl = math.hypot(fx, fz) + 1e-9
                fwd = (fx / fl, fz / fl)
                w = 4.6 + 2.8 * h01(gx, gz, 4)
                d = 6.0 + 2.2 * h01(gx, gz, 5)
                F = (x - fwd[0] * d / 2, z - fwd[1] * d / 2)
                r = math.hypot(w, d) / 2.0
                if any(math.hypot(x - ox, z - oz) < (r + orr) * 0.56 for ox, oz, orr in taken):
                    continue
                if any(o.dist(x, z)[0] < o.hw + 2.0 for o in streets):
                    continue
                hy = self.ground.hill(x, z)
                taken.append((x, z, r))
                self.lots.append({"F": F, "fwd": fwd, "w": w, "d": d, "y": round(min(hy, ys + 0.6 * (d0 - st.hw)) * 2) / 2.0, "seed": 5000 + int(gx * 3 + gz * 7), "c": (x, z), "r": r, "infill": True})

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
        z, y = lot["c"][1], lot["y"]
        u = h01(lot["seed"], 78)
        if lot.get("quay"):
            return 3 + (1 if u > 0.55 else 0)
        base = 3 if (-48 < z < -30) else (2 if (y < 6 or lot["c"][0] > 40) else 3)
        return max(2, min(4, base + (1 if u > 0.8 else 0) - (1 if u < 0.2 else 0)))

    # ---- the ground, the ways, the wall and the places
    def build_ground(self):
        S, G = self.S, self.ground
        xs = np.arange(-120.0, 124.0, CELL)
        zs = np.arange(-112.0, 104.0, CELL)
        Y = np.zeros((len(zs), len(xs)))
        for j, z in enumerate(zs):
            for i, x in enumerate(xs):
                Y[j, i] = G.y(x, z)
        K = np.pad(Y, 1, mode="edge")
        blur = (K[:-2, 1:-1] + K[2:, 1:-1] + K[1:-1, :-2] + K[1:-1, 2:] + 4.0 * K[1:-1, 1:-1]) / 8.0
        near = np.zeros_like(Y, bool)
        for j, z in enumerate(zs):
            for i, x in enumerate(xs):
                near[j, i] = math.hypot(x, z) < 29.0 or z < -60.0 or any(st.dist(x, z)[0] < st.hw + 1.6 for st in G.streets) or any(math.hypot(x - hx, z - hz) < 14.0 for hx, hz, hy in G.hubs)
        Y = np.where(near, Y, blur)
        self.Y, self.xs, self.zs = Y, xs, zs
        for j in range(len(zs) - 1):
            for i in range(len(xs) - 1):
                x0, x1, z0, z1 = xs[i], xs[i + 1], zs[j], zs[j + 1]
                q = ((x0, Y[j, i], z0), (x0, Y[j + 1, i], z1), (x1, Y[j + 1, i + 1], z1), (x1, Y[j, i + 1], z0))
                if max(Y[j, i], Y[j + 1, i], Y[j, i + 1], Y[j + 1, i + 1]) < SEA_Y - 0.2:
                    continue
                mat = "ground" if (math.hypot(x0, z0) < 12.0 or (-80 < z0 < -64 and -44 < x0 < 40)) else ("hill" if inside_wall(x0, z0, 0.0) else "grass")
                S.quad(*q, mat)
        S.box(-300, 300, SEA_Y - 0.05, SEA_Y, -300, -62.0, "sea")
        S.box(-42.0, 38.0, -8.6, -5.9, -78.0, -77.2, "stone_dark")
        for k in range(-20, 19):
            S.box(2.0 * k, 2.0 * k + 0.3, -6.4, -5.9, -77.5, -77.0, "iron")

    def ground_y(self, x, z):
        i = int(np.clip((x - self.xs[0]) / CELL, 0, len(self.xs) - 2))
        j = int(np.clip((z - self.zs[0]) / CELL, 0, len(self.zs) - 2))
        fx, fz = (x - self.xs[i]) / CELL, (z - self.zs[j]) / CELL
        Y = self.Y
        return float((Y[j, i] * (1 - fx) + Y[j, i + 1] * fx) * (1 - fz) + (Y[j + 1, i] * (1 - fx) + Y[j + 1, i + 1] * fx) * fz)

    def build_streets(self):
        S = self.S
        for st in self.streets:
            world = "A" if st.moments == "A" else ("B" if st.moments == "B" else "both")
            if st.kind == "stair":
                rise = abs(st.yb - st.ya)
                n = max(2, int(rise / 0.2) + 1)
                run = st.length / n
                for k in range(n):
                    s0 = k * run
                    pc, tg, _ = st.at(s0 + run / 2)
                    y = st.ya + (st.yb - st.ya) * (k + 1) / n
                    m = S.mark()
                    S.box(-st.hw, st.hw, y - 0.2, y, -run / 2 - 0.01, run / 2 + 0.01, "stone", world)
                    ang = math.degrees(math.atan2(tg[0], tg[1]))
                    S.rot(m, (0, 0, 0), (0, 1, 0), -ang)
                    S.shift(m, (pc[0], 0, pc[1]))
            else:
                steps = max(2, int(st.length / 2.0))
                for k in range(steps):
                    p0, t0, y0 = st.at(st.length * k / steps)
                    p1, t1, y1 = st.at(st.length * (k + 1) / steps)
                    q = []
                    for (p, t, y) in ((p0, t0, y0), (p1, t1, y1)):
                        n = (-t[1], t[0])
                        q.append(((p[0] + n[0] * st.hw, y + 0.06, p[1] + n[1] * st.hw), (p[0] - n[0] * st.hw, y + 0.06, p[1] - n[1] * st.hw)))
                    S.quad(q[0][0], q[0][1], q[1][1], q[1][0], "ground", world)
            if st.kind == "gate":
                pc, tg, y = st.at(st.length / 2)
                m = S.mark()
                for sx in (-1, 1):
                    S.box(sx * (st.hw + 0.35) - 0.35, sx * (st.hw + 0.35) + 0.35, y, y + 3.6, -0.4, 0.4, "stone_wall")
                S.box(-st.hw - 0.8, st.hw + 0.8, y + 3.6, y + 4.1, -0.5, 0.5, "stone_wall")
                hs.S = S
                for k in range(8):
                    a0 = 180.0 - 22.5 * k
                S.rot(m, (0, 0, 0), (0, 1, 0), -math.degrees(math.atan2(tg[0], tg[1])))
                S.shift(m, (pc[0], 0, pc[1]))
            # lamps
            nlamp = int(st.length / 13.0)
            for k in range(nlamp):
                pc, tg, y = st.at(st.length * (k + 0.5) / max(1, nlamp))
                n = (-tg[1] * (1 if k % 2 else -1), tg[0] * (1 if k % 2 else -1))
                self.lamp(pc[0] + n[0] * (st.hw + 0.15), y + 0.06, pc[1] + n[1] * (st.hw + 0.15))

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
        # paving of the plaza, a stone ring round the gorge
        S.cyl(0, -4, 11.0, 13.8, 14.05, 20, "ground")
        # the gorge: water in A, a dry bed in B
        for k in range(24):
            a0, a1 = 2 * math.pi * k / 24, 2 * math.pi * (k + 1) / 24
            r0, r1 = 15.0, 25.0
            q = ((r0 * math.cos(a0), 5.0, r0 * math.sin(a0)), (r1 * math.cos(a0), 5.0, r1 * math.sin(a0)), (r1 * math.cos(a1), 5.0, r1 * math.sin(a1)), (r0 * math.cos(a1), 5.0, r0 * math.sin(a1)))
            S.quad(*q, "water", "A")
            qb = tuple((x, 2.12, z) for x, _, z in q)
            S.quad(*qb, "silt", "B")
        for k in range(14):
            a = 2 * math.pi * h01(k, 5)
            r = 15 + 9 * h01(k, 6)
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
        for (hx, hz, hy) in self.ground.hubs:
            S.cyl(hx, hz, 7.4, hy - 0.5, hy + 0.05, 16, "ground")
            S.cyl(hx, hz, 7.7, hy - 0.5, hy - 0.05, 16, "stone_dark")
        # the fish market fountain, the great well, the garden
        S.cyl(0, -37, 2.6, 0.0, 0.7, 12, "stone"); S.cyl(0, -37, 2.2, 0.6, 0.72, 12, "water", "A")
        S.cyl(-47, 6, 1.4, 6.0, 7.0, 10, "stone"); S.cyl(-47, 6, 1.1, 6.9, 7.02, 10, "water", "A")
        # the locks: a chamber for each, water in A, silt in B; the wall of the chamber
        for i in LOCKS:
            lx, lz, ly = mg.place(i)
            S.box(lx - 3.5, lx + 3.5, ly - 1.8, ly - 0.4, lz - 5.0, lz + 5.0, "water", "A")
            S.box(lx - 3.5, lx + 3.5, ly - 1.8, ly - 1.0, lz - 5.0, lz + 5.0, "silt", "B")
            for sx in (-1, 1):
                S.box(lx + sx * 3.6 - 0.3, lx + sx * 3.6 + 0.3, ly - 2.0, ly + 0.5, lz - 5.0, lz + 5.0, "stone_wall")

    def build_houses(self):
        S = self.S
        hs.S = S
        for lot in self.lots:
            F, fwd, w, d = lot["F"], lot["fwd"], lot["w"], lot["d"]
            dmg = self.damage_of(lot)
            nf = self.floors_of(lot)
            y = lot["y"]
            lit = 0.28 if lot["c"][1] < -20 else 0.18
            flat = h01(lot["seed"], 79) < 0.2
            dist = 1e9 if self.cam_eye is None else float(np.linalg.norm(np.array([lot["c"][0], y + 4.0, lot["c"][1]]) - self.cam_eye))
            near = dist < self.near
            m = S.mark()
            if near:
                H = house_near(S, w, d, nf, lot["seed"], dmg, lit, flat)
                self.stats["near"] += 1
            else:
                H = far_house(S, w, d, nf, lot["seed"], dmg, lit, flat)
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
        self.build_ground()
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
    "overview": dict(cam=Cam((-60.0, 130.0, -200.0), (8.0, 8.0, 0.0), 38, 1400, 800), near=-1.0, box=((-110, -10, -90), (115, 60, 90)), fog=0.0022),
}


def check(town, name="the town"):
    """The checks of a built town (about a second after the build): returns the list of what failed."""
    bad = []
    lots = town.lots
    if len(lots) < 80:
        bad.append("%s has %d houses (at least 80)" % (name, len(lots)))
    for lot in lots:
        if math.hypot(lot["c"][0], lot["c"][1]) < 27.0:
            bad.append("a house stands on the Rock or in the gorge at (%.0f, %.0f)" % lot["c"])
        if not inside_wall(lot["c"][0], lot["c"][1], 0.0):
            bad.append("a house stands outside the wall at (%.0f, %.0f)" % lot["c"])
    for i, a in enumerate(lots):
        for b in lots[i + 1:]:
            if math.hypot(a["c"][0] - b["c"][0], a["c"][1] - b["c"][1]) < 0.35 * (a["r"] + b["r"]):
                bad.append("two houses on one place at (%.0f, %.0f)" % a["c"])
    if min(town.stats["damage"]) == 0:
        bad.append("B has not all three states of a house: %s" % town.stats["damage"])
    if len(town.S.tris) > 400000:
        bad.append("%d triangles (at most 400,000)" % len(town.S.tris))
    for st in town.streets:
        if st.length < 1.0:
            bad.append("a way of no length")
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
        eye = v["cam"].eye
        gy = town.ground_y(eye[0], eye[2])
        if eye[1] < gy + 1.0 and not (eye[2] < -64.0):
            print("  WARNING: the eye of %s is %.1f m under the ground" % (k, gy + 1.0 - eye[1]))
        for lot in town.lots:
            if math.hypot(eye[0] - lot["c"][0], eye[2] - lot["c"][1]) < lot["r"] * 0.7 and eye[1] < lot["y"] + 12.0 and eye[1] > lot["y"] - 1.0:
                print("  WARNING: the eye of %s is inside a house at (%.0f, %.0f)" % (k, lot["c"][0], lot["c"][1]))
        if run_check:
            failed = check(town, k)
            failed_all += failed
            print("  %d checks of %s failed" % (len(failed), k), *failed, sep="\n    " if failed else "")
        if stats_only:
            continue
        for world in "AB":
            t = time.time()
            im = render(town.S, world, v["cam"], PAL, KINDS, hs.EMISSIVE, ss=ss, shadow_res=3072, shadow_box=v["box"], fog=v.get("fog", 0.012))
            v["cam"].W, v["cam"].H = 1400, 800
            save(im, os.path.join(out, "town_%s_%s.png" % (k, world)))
            print("  %s %s drawn in %.1f s" % (k, world, time.time() - t), flush=True)
    return 1 if failed_all else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
