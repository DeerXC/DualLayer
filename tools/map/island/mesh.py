"""Triangle soup of the island: one list of triangles each with a colour, an emission, a role (what it is made of) and whether the body can stand on it; the palette.

Colours are those before the storm; the exporter derives those after it from them (docs/ARCHITECTURE.md).
"""
import math
from contextlib import contextmanager

import numpy as np

# what a triangle is made of: the exporter makes a material of each role and colour (the names that start like the game's painted materials are painted by the game)
ROLES = ['plaster', 'roof', 'stone', 'paving', 'rock', 'grass', 'sand', 'debris', 'wood', 'iron', 'glass', 'shutter', 'cloth', 'foliage', 'lit', 'trim', 'flower', 'masonry', 'limewash', 'wood_in', 'sculpted']
ROLE_ID = {r: i for i, r in enumerate(ROLES)}
COLLIDER = 2               # the solid flag of a triangle that is solid and never drawn (Mesh.collider)
# what hangs in the open and moves in the wind (Mesh.hung; shaders/hanging.hlsli has the same numbers): a cloth free on both sides, one with something behind it, a thing on a cord,
# a board under a bar, a pennant held by an upright
CLOTH, BACKED, LANTERN, BOARD, PENNANT, SAIL, WASHING, LOAD = 1, 2, 3, 4, 5, 6, 7, 8
COLOUR_STEP = 0.04          # colours are rounded to this when they become materials (a few hundred in the town)


class Mesh:
    """Triangles with a colour, an emission, a roughness k, a specular term, a role and a solid flag each: 0 drawn only, 1 solid and drawn, COLLIDER solid and
    never drawn (what a piece of hand-made art replaces: its solid stays the plan's, collider)."""

    def __init__(self):
        self.V = []; self.C = []; self.E = []; self.K = []; self.S = []; self.R = []; self.X = []
        self.role = 'plaster'; self.solid = True; self.hidden = False
        self.marks = []             # (kind, key, x, y, z) of the things that have a name of their own (a tree, a prop): what tools/map/moved.py compares between two builds
        self.doors = []             # (x, y, nx, ny): the middle of the foot of each door of a house and the way out of it
        self.hangs = []             # (triangle, kind, way, metres (3)): the triangles that hang in the wind, in rising order (hung)
        self.rounds = []            # the triangles of what is round, in rising order (rounded)

    def mark(self, kind, key, x, y, z):
        """Notes that the thing `key` of `kind` was made at (x, y, z). It draws nothing."""
        self.marks.append((kind, str(key), float(x), float(y), float(z)))

    def floor_index(self, cell=1.0):
        """An index of the floors made so far, for `floor_under`: the solid triangles that face up (a normal within 60 degrees of straight up), by the cells of `cell` metres that their
        bounding boxes touch. Made once for the pieces that exist when it is called; a piece made after it is not in it."""
        V = np.asarray(self.V, float).reshape(-1, 3, 3)
        solid = np.asarray(self.X, bool) if len(self.X) == len(V) else np.ones(len(V), bool)
        n = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
        ln = np.linalg.norm(n, axis=1)
        up = (n[:, 2] / np.maximum(ln, 1e-12)) > 0.5
        keep = np.where(solid & up & (ln > 1e-9))[0]
        grid = {}
        for k in keep:
            lo = V[k].min(0); hi = V[k].max(0)
            for ix in range(int(np.floor(lo[0] / cell)), int(np.floor(hi[0] / cell)) + 1):
                for iy in range(int(np.floor(lo[1] / cell)), int(np.floor(hi[1] / cell)) + 1):
                    grid.setdefault((ix, iy), []).append(k)
        return dict(V=V, grid=grid, cell=cell)

    @staticmethod
    def floor_under(index, x, y, z_hint, below=1.6, above=0.4):
        """The height of the highest floor under (x, y) in the index, within `below` metres under z_hint and `above` over it; None when there is none."""
        V = index['V']; best = None
        for k in index['grid'].get((int(np.floor(x / index['cell'])), int(np.floor(y / index['cell']))), ()):
            a, b, c = V[k]
            d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(d) < 1e-12:
                continue
            u = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d
            v = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d
            if u < -1e-6 or v < -1e-6 or u + v > 1 + 1e-6:
                continue
            h = u * a[2] + v * b[2] + (1 - u - v) * c[2]
            if z_hint - below <= h <= z_hint + above and (best is None or h > best):
                best = h
        return best

    @contextmanager
    def part(self, role, solid=True):
        """What is emitted inside the block is made of `role` and is solid or only drawn."""
        old = (self.role, self.solid)
        self.role, self.solid = role, solid
        try:
            yield self
        finally:
            self.role, self.solid = old

    @contextmanager
    def collider(self):
        """What is emitted inside the block is not drawn: its solid triangles are kept as the collider (spec.ART), the rest is left out."""
        old = self.hidden
        self.hidden = True
        try:
            yield self
        finally:
            self.hidden = old

    @contextmanager
    def hung(self, kind, face, free, own=None):
        """What is emitted inside the block hangs in the wind as `kind` (CLOTH ..). `face`: (x, y), the way a cloth looks, for a BACKED one away from what is behind it, for a PENNANT the way it is drawn;
        a LANTERN has none (None). `free`: how many metres a point is from what holds it, a function of the point: 0 on the line or the cord's end, which never moves.
        `own`: a point of the thing; what is made in several blocks and is one thing gives the same, and swings as one."""
        first = len(self.V)
        yield self
        way = 0.0 if face is None else math.atan2(face[0], face[1])
        for x, y, *_z in (own or self.V[first][0],) if len(self.V) > first else ():
            way += 2.0 * math.pi * (int(math.floor(3.7 * x) * 5 + math.floor(3.7 * y) * 11) % 16)       # whole turns: a number of its own, by which neighbours do not swing together
        for i in range(first, len(self.V)):
            self.hangs.append((i, kind, way, tuple(max(float(free(p)), 0.0) for p in self.V[i])))

    @contextmanager
    def rounded(self):
        """What is emitted inside the block is a turned thing or a ball: the town draws it with normals that go round (town/__init__.py round_art), for a polygon of the town has one normal and
        an apple of them was a cut stone."""
        first = len(self.V)
        yield self
        self.rounds.extend(range(first, len(self.V)))

    def tri(self, a, b, c, col, e=0.0, k=0.5, spec=0.0):
        solid = self.solid and e <= 0.05
        if self.hidden and not solid:
            return
        self.V.append((a, b, c)); self.C.append(col); self.E.append(e); self.K.append(k); self.S.append(spec)
        self.R.append(ROLE_ID['lit' if e > 0.05 else self.role]); self.X.append(COLLIDER if self.hidden else int(solid))

    def quad(self, a, b, c, d, col, e=0.0, k=0.5, spec=0.0):
        self.tri(a, b, c, col, e, k, spec); self.tri(a, c, d, col, e, k, spec)

    def box(self, c, size, ang, col, topcol=None, e=0.0, k=0.5, bottom=True, tilt=None):
        """Box centred at c (x,y,z), size (sx along local x, sy local y, sz up), turned by ang about z; tilt=(about y, about x) optional."""
        sx, sy, sz = size
        ca, sa = math.cos(ang), math.sin(ang)
        pts = []
        for dz in (-0.5, 0.5):
            for (dx, dy) in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
                lx, ly, lz = dx * sx, dy * sy, dz * sz
                if tilt is not None:
                    tx_, ty_ = tilt
                    lx, lz = lx * math.cos(tx_) + lz * math.sin(tx_), -lx * math.sin(tx_) + lz * math.cos(tx_)
                    ly, lz = ly * math.cos(ty_) - lz * math.sin(ty_), ly * math.sin(ty_) + lz * math.cos(ty_)
                pts.append((c[0] + lx * ca - ly * sa, c[1] + lx * sa + ly * ca, c[2] + lz))
        b0, b1, b2, b3, t0, t1, t2, t3 = pts
        self.quad(t0, t1, t2, t3, topcol or col, e, k)
        for (p, q, r, s) in ((b0, b1, t1, t0), (b1, b2, t2, t1), (b2, b3, t3, t2), (b3, b0, t0, t3)):
            self.quad(p, q, r, s, col, e, k)
        if bottom:
            self.quad(b0, b3, b2, b1, col, e, k)

    def wedge(self, p0, p1, width, z0, z1, base, col, topcol=None, k=0.8, ends=True):
        """A ramp: a slab from point p0 (top at z0) to p1 (top at z1), `width` across, down to z = `base`: a sloped top, two vertical sides, a vertical end at each end."""
        a = np.asarray(p0, float); b = np.asarray(p1, float)
        u = (b - a) / np.linalg.norm(b - a); n = np.array([-u[1], u[0]]) * width / 2
        self.ramp((a - n, a + n), (b - n, b + n), z0, z1, base, col, topcol, k, ends)

    def ramp(self, a, b, z0, z1, base, col, topcol=None, k=0.8, ends=True):
        """The slab of `wedge` from its corners in plan: `a` the two at the end whose top is at z0, `b` the two at the other, each its right corner first."""
        (a0, a1), (b0, b1) = a, b
        t = topcol or col
        self.quad((*a0, z0), (*a1, z0), (*b1, z1), (*b0, z1), t, 0, k)
        self.quad((*a0, base), (*b0, base), (*b0, z1), (*a0, z0), col, 0, k)
        self.quad((*b1, base), (*a1, base), (*a1, z0), (*b1, z1), col, 0, k)
        if ends:
            self.quad((*a1, base), (*a0, base), (*a0, z0), (*a1, z0), col, 0, k)
            self.quad((*b0, base), (*b1, base), (*b1, z1), (*b0, z1), col, 0, k)

    def prism(self, poly, z0, z1, col, topcol=None, k=0.5, top=True):
        pts = list(poly); n = len(pts)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            self.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1), col, 0.0, k)
        if top:
            c = np.mean(pts, axis=0)
            for i in range(n):
                a, b = pts[i], pts[(i + 1) % n]
                self.tri((c[0], c[1], z1), (a[0], a[1], z1), (b[0], b[1], z1), topcol or col, 0.0, k)

    def tube(self, p0, p1, r0, r1, col, n=6, k=0.5, cap=True, e=0.0):
        """A cylinder between two points of any direction (an arm, a rod, a beam, a rope): the ring at each end is in the plane across the line, so that it is round whatever its tilt."""
        a = np.asarray(p0, float); b = np.asarray(p1, float)
        d = b - a; L = np.linalg.norm(d)
        if L < 1e-9:
            return
        d = d / L
        up = np.array([0.0, 0.0, 1.0]) if abs(d[2]) < 0.95 else np.array([1.0, 0.0, 0.0])
        u = np.cross(d, up); u = u / np.linalg.norm(u); v = np.cross(d, u)
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            q00 = a + r0 * (math.cos(a0) * u + math.sin(a0) * v); q01 = a + r0 * (math.cos(a1) * u + math.sin(a1) * v)
            q10 = b + r1 * (math.cos(a0) * u + math.sin(a0) * v); q11 = b + r1 * (math.cos(a1) * u + math.sin(a1) * v)
            self.quad(tuple(q00), tuple(q01), tuple(q11), tuple(q10), col, e, k)
            if cap:
                self.tri(tuple(a), tuple(q01), tuple(q00), col, e, k); self.tri(tuple(b), tuple(q10), tuple(q11), col, e, k)

    def line(self, points, r, col, n=5, cap=False):
        """A round line of one thickness through `points` (a rope, a wire, a bent rod, a ring whose last point is its first): a tube for each stretch."""
        for p, q in zip(points, points[1:]):
            self.tube(p, q, r, r, col, n=n, cap=cap)

    def cyl(self, c, r0, r1, z0, z1, col, n=14, k=0.4, cap=True, capcol=None, e=0.0, skip=()):
        for i in (i for i in range(n) if i not in skip):                          # skip: the sides left open, counted from the east
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            p0 = (c[0] + r0 * math.cos(a0), c[1] + r0 * math.sin(a0), z0); p1 = (c[0] + r0 * math.cos(a1), c[1] + r0 * math.sin(a1), z0)
            q0 = (c[0] + r1 * math.cos(a0), c[1] + r1 * math.sin(a0), z1); q1 = (c[0] + r1 * math.cos(a1), c[1] + r1 * math.sin(a1), z1)
            self.quad(p0, p1, q1, q0, col, e, k)
            if cap:
                self.tri((c[0], c[1], z1), q0, q1, capcol or col, e, k)

    def cone(self, c, r, z0, z1, col, n=12, k=0.5):
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            self.tri((c[0] + r * math.cos(a0), c[1] + r * math.sin(a0), z0), (c[0] + r * math.cos(a1), c[1] + r * math.sin(a1), z0), (c[0], c[1], z1), col, 0, k)

    _ICO_V = None

    @classmethod
    def _ico(cls):
        if cls._ICO_V is None:
            t = (1 + 5 ** 0.5) / 2
            v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
            cls._ICO_V = [np.array(p) / np.linalg.norm(p) for p in v]
        return cls._ICO_V

    _ICO_F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
              (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]

    def blob(self, c, r, sq, col, rng, k=0.9, colvar=0.06):
        """A low-poly leafy ball (flattened icosphere) with a little colour variation per face."""
        v = self._ico()
        jit = [1 + rng.uniform(-0.12, 0.12) for _ in v]
        for (a, b, cc) in self._ICO_F:
            P = [tuple(c + np.array([v[i][0] * r * jit[i], v[i][1] * r * jit[i], v[i][2] * r * sq * jit[i]])) for i in (a, b, cc)]
            m = 1 + rng.uniform(-colvar, colvar)
            self.tri(P[0], P[1], P[2], tuple(np.clip(np.array(col) * m, 0, 1)), 0, k)

    def arrays(self):
        """(V, C, E, K, S, role ids, solid flag) as arrays."""
        return (np.array(self.V, np.float32), np.array(self.C, np.float32), np.array(self.E, np.float32), np.array(self.K, np.float32),
                np.array(self.S, np.float32), np.array(self.R, np.uint8), np.array(self.X, np.uint8))


# ---------------------------------------------------------------------------------------------------- the colours of A

P = dict(roof=[(0.74, 0.34, 0.20), (0.70, 0.30, 0.18), (0.78, 0.40, 0.24), (0.66, 0.30, 0.20)], flat=(0.80, 0.70, 0.55),
         stone=(0.80, 0.74, 0.64), wood=(0.48, 0.36, 0.28), dark=(0.10, 0.09, 0.12), glass=(0.16, 0.18, 0.24), slate=(0.42, 0.40, 0.44),
         pave=(0.76, 0.66, 0.52), quay=(0.80, 0.72, 0.60), rock=(0.62, 0.52, 0.44), grass=(0.56, 0.58, 0.30), scrub=(0.40, 0.52, 0.26),
         olive=(0.50, 0.58, 0.40), pine=(0.28, 0.40, 0.26), cypress=(0.20, 0.32, 0.22), tide=(0.55, 0.50, 0.46))


def below(a, b=None):
    """For `Mesh.hung`: how far a point lies under the line from `a` to `b`, or under `a` alone."""
    a = np.asarray(a, float)
    d = np.zeros(3) if b is None else np.asarray(b, float) - a
    run = max(float(d[:2] @ d[:2]), 1e-9)
    return lambda p: a[2] + d[2] * min(max(((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]) / run, 0.0), 1.0) - p[2]


def sewn(a, b, reach=0.35):
    """As `below` a line from a to b, for a cloth whose ends are sewn to the next one: held at them, whole from `reach` metres on."""
    under, a, b = below(a, b), np.asarray(a, float), np.asarray(b, float)
    return lambda p: under(p) * min(1.0, math.dist(p[:2], a[:2]) / reach, math.dist(p[:2], b[:2]) / reach)


def plaster(col, rng):
    """A plaster colour with a little variation; one draw from rng."""
    return tuple(np.clip(np.array(col) * (1 + rng.uniform(-0.05, 0.05)), 0, 1))
