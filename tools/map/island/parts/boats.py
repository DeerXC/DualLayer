"""Boats, shaped as a hull is: the moored boats of the basin.

A hull is lofted: `STATIONS` sections across its length, each a curve of four points on each side (the gunwale, the turn of the side, the turn of the bilge, the keel). The
half-beam narrows to nothing at the bow and to a transom, round from side to side, at the stern; the gunwale rises toward both ends (the sheer) (`hull_section`). The upper strake
is painted in the boat's colour, the bottom below it darker; an open boat shows its inside and its floor. Every face is wound counter-clockwise seen from outside, as
Mesh.box winds its faces.
"""
import math

import numpy as np

from .. import fleet, spec
from .blocks import tone

STATIONS = 10
HEMP = (0.50, 0.44, 0.34)          # the ropes
POSTS = (-0.9, 0.84)              # where the two posts for the ropes stand along the hull (-1 the stern, 1 the bow)
HULL_CLEAT = (0.42, 0.29, 0.19)     # the wood of a cleat inside a hull
POST = 0.045                       # their radius
STERN = 0.05                       # how far the middle of the stern bulges aft of its corners, a part of the length
FLOOR = 0.13                       # the floor over the waterline, a part of the depth: over the highest wave of the storm, since the sea is drawn through what lies under it
SECTION = [(1.0, 1.0), (0.96, 0.35), (0.6, -0.75), (0.0, -1.0)]       # (part of the half-beam, part of the height: 1 the gunwale, -1 the keel) from the gunwale down


def hull_section(t, beam, depth, bow=0.0):
    """The section of a hull at `t` (-1 the stern, 1 the bow): (the half-beam at the gunwale, the gunwale over the waterline, the keel under it). The keel rises
    little toward the ends (`bow`: how much higher the gunwale of a larger boat rises there, metres): at 0.35 m under the harbour's level it was 0.15 m under the game's sea, and a wave showed its straight edge."""
    half = beam / 2 * (1 - max(t, 0.0) ** 2) * (1 - 0.3 * max(-t, 0.0) ** 2)
    return half, depth * (0.4 + 0.12 * t * t + 0.06 * max(t, 0.0)) + bow * max(t, 0.0) ** 2, depth * (0.6 - 0.04 * t * t)


def raked(t, b):
    """Where the point of the section `t` at the part `b` of the height (SECTION) lies along the hull, -1 .. 1: the stem leans, its foot 0.12 of the half-length aft of its head,
    so that the foam at the bow runs out in a point."""
    return t * (1.0 - 0.06 * (1.0 - b)) if t > 0 else t


def lofted_hull(mesh, c, length, beam, depth, ang, col, bottom, inside, bow=0.0):
    """A hull whose waterline is centred at c (x, y, z), `length` along the direction `ang`, `beam` across, `depth` from the keel to the gunwale amidships, the bow toward
    +ang; `col` the upper strake, `bottom` the hull under it, `inside` its floor and inner sides; `bow` as hull_section has it."""
    ca, sa = math.cos(ang), math.sin(ang)

    def place(u, v, w):
        return (c[0] + u * ca - v * sa, c[1] + u * sa + v * ca, c[2] + w)

    rows = []                                                          # rows[i][j]: (u, half-beam, w) of point j of station i, from the stern
    for i in range(STATIONS + 1):
        t = -1.0 + 2.0 * i / STATIONS
        half, gunwale, keel = hull_section(t, beam, depth, bow)
        rows.append([(raked(t, b) * length / 2, half * a, b * gunwale if b > 0 else b * keel) for a, b in SECTION])
    # the outside: the strake (the first band) in the boat's colour, the bottom darker
    for i in range(STATIONS):
        for j in range(len(SECTION) - 1):
            colour = col if j == 0 else bottom
            for s in (1.0, -1.0):
                A = place(rows[i][j + 1][0], s * rows[i][j + 1][1], rows[i][j + 1][2])
                B = place(rows[i + 1][j + 1][0], s * rows[i + 1][j + 1][1], rows[i + 1][j + 1][2])
                C = place(rows[i + 1][j][0], s * rows[i + 1][j][1], rows[i + 1][j][2])
                D = place(rows[i][j][0], s * rows[i][j][1], rows[i][j][2])
                if s > 0:
                    mesh.quad(B, A, D, C, colour)
                else:
                    mesh.quad(A, B, C, D, colour)
    # the transom: the stern section, closed in a curve that bulges aft (STERN), so that it meets the water in a curve too; under the strake in the colour of the bottom
    columns = [[(u - STERN * length * (1.0 - q * q), q * h, w) for u, h, w in rows[0]] for q in np.linspace(1.0, -1.0, 7)]
    for left, right in zip(columns, columns[1:]):
        for j in range(len(SECTION) - 1):
            mesh.quad(place(*left[j]), place(*left[j + 1]), place(*right[j + 1]), place(*right[j]), col if j == 0 else bottom)
        mesh.quad(*(place(u, v * k, g) for (u, v, _w), k, g in ((left[0], 0.7, FLOOR * depth), (right[0], 0.7, FLOOR * depth), ((rows[0][0][0], right[0][1], 0), 0.7, FLOOR * depth),
                                                                ((rows[0][0][0], left[0][1], 0), 0.7, FLOOR * depth))), inside)      # and the floor behind it
        rim = [place(u + sign * 0.04 * beam, v * k, w) for (u, v, w), sign, k in ((left[0], 0, 1.0), (right[0], 0, 1.0), (right[0], 1, 0.92), (left[0], 1, 0.92))]
        mesh.quad(*rim, tone(col, 1.15))                               # the rail goes on round it
    # the inside: inner sides from the gunwale down to a floor, and the floor
    floor = FLOOR * depth
    low = [raked(-1.0 + 2.0 * i / STATIONS, 0.0) * length / 2 for i in range(STATIONS + 1)]      # along the hull: inside the stem, which leans in under the gunwale
    for i in range(STATIONS):
        for s in (1.0, -1.0):
            g0, g1 = rows[i][0], rows[i + 1][0]
            A = place(g0[0], s * g0[1] * 0.92, g0[2]); B = place(g1[0], s * g1[1] * 0.92, g1[2])
            C = place(low[i + 1], s * g1[1] * 0.7, floor); D = place(low[i], s * g0[1] * 0.7, floor)
            if s > 0:                                                  # facing in: wound the other way from the outside
                mesh.quad(B, A, D, C, inside)
            else:
                mesh.quad(A, B, C, D, inside)
        f0, f1 = rows[i][0], rows[i + 1][0]
        mesh.quad(place(low[i], -f0[1] * 0.7, floor), place(low[i + 1], -f1[1] * 0.7, floor), place(low[i + 1], f1[1] * 0.7, floor), place(low[i], f0[1] * 0.7, floor), inside)
    # the rail along the gunwale: a thin rim seen from inside and above
    for i in range(STATIONS):
        for s in (1.0, -1.0):
            g0, g1 = rows[i][0], rows[i + 1][0]
            A = place(g0[0], s * g0[1], g0[2]); B = place(g1[0], s * g1[1], g1[2])
            C = place(g1[0], s * g1[1] * 0.92, g1[2]); D = place(g0[0], s * g0[1] * 0.92, g0[2])
            if s > 0:
                mesh.quad(D, C, B, A, tone(col, 1.15))
            else:
                mesh.quad(A, B, C, D, tone(col, 1.15))
    return place


def rope(mesh, points, sag):
    """A mooring rope through `points`: over the stone it is taut and bends round the edge in a curve, the last span hangs free and sags by `sag`, a part of its length."""
    R = spec.ROPE
    points = [np.asarray(p, float) for p in points]
    a, end = points[-2:]
    long = float(np.linalg.norm(end - a))
    s = np.linspace(0.0, 1.0, max(6, int(long / 0.3)) + 1)[:, None]
    hung = a + (end - a) * s - np.array([0.0, 0.0, sag * long]) * 4 * s * (1 - s)
    if len(points) == 3:                                               # round the corner: a curve from a point before the edge to one of the hanging rope behind it
        back = points[0] - a
        before, t = a + back / np.linalg.norm(back) * R['bend'], np.linspace(0.0, 1.0, 5)[:, None]
        hung = np.concatenate([points[:1], (1 - t) ** 2 * before + 2 * t * (1 - t) * a + t * t * hung[1], hung[2:]])
    with mesh.part('cloth', False):
        for p, q in zip(hung, hung[1:]):
            mesh.tube(p, q, R['r'], R['r'], HEMP, n=5, cap=False)


def turns(mesh, c, radius):
    """Two turns of rope round a post: `c` the middle of the upper one, where the line leaves."""
    r = spec.ROPE['r']
    ring = [(c[0] + radius * math.cos(k * math.pi / 5), c[1] + radius * math.sin(k * math.pi / 5)) for k in range(11)]
    with mesh.part('cloth', False):
        for z in (c[2], c[2] - 2 * r):
            for p, q in zip(ring, ring[1:]):
                mesh.tube((*p, z), (*q, z), r, r, HEMP, n=5, cap=False)


def cleats(x, y, a):
    """The posts of a boat that its ropes go round (its stern's, its bow's): the middle, at the height of the turn."""
    b = spec.BOAT
    out = []
    for t in POSTS:
        u = t * b['length'] / 2
        out.append((x + u * math.cos(a), y + u * math.sin(a), spec.WATER_Z + hull_section(t, b['beam'], b['depth'], b['bow'])[1] + 0.15))
    return out


def tangent(middle, toward, radius):
    """Where a line from the point `toward` touches the circle of `radius` round `middle` (x, y), so that a rope leaves its turns along them."""
    d = np.subtract(toward[:2], middle[:2])
    way = math.atan2(d[1], d[0]) + math.acos(radius / math.hypot(*d))
    return middle[0] + radius * math.cos(way), middle[1] + radius * math.sin(way)


# ---------------------------------------------------------------------------------------------------- a fishing boat, plank by plank
def stern(q, long=spec.BOAT['length']):
    """How far the transom of a fishing boat bulges aft at the part q of its half width (-1 .. 1), metres: full to near its corners, so that the side turns into it."""
    return STERN * long * (1.0 - abs(q) ** 2.6)


class Hull:
    """The shape of a fishing boat (fleet.YARD) and the place of its points: t along it (-1 the stern, 1 the bow), q down its side (0 the gunwale, 1 the keel), u, v, w in
    its own frame (toward the bow, to port, over the waterline)."""

    def __init__(self, x, y, way, kind, size=None):
        self.o, self.way, self.kind, self.b = (x, y), way, kind, dict(spec.BOAT, **(size or {}))
        self.ca, self.sa = math.cos(way), math.sin(way)
        self.t = np.linspace(-1.0, 1.0, kind['stations'] + 1)

    def put(self, p):
        u, v, w = p
        return (self.o[0] + u * self.ca - v * self.sa, self.o[1] + u * self.sa + v * self.ca, spec.WATER_Z + w)

    def edge(self, t):
        """(half-beam, height of the gunwale) at t."""
        return hull_section(t, self.b['beam'], self.b['depth'], self.b['bow'])[:2]

    def side(self, t, k, s, off=0.0, down=0.0):
        """The point of the side `s` (1 port, -1 starboard) at t and the seam k (a part of the next counts), `off` outside the wood, `down` under it."""
        half, gunwale, keel = hull_section(t, self.b['beam'], self.b['depth'], self.b['bow'])
        seams = self.kind['seams']
        j = min(int(k), len(seams) - 2)
        (a0, b0), (a1, b1) = seams[j], seams[j + 1]
        a, b = a0 + (a1 - a0) * (k - j), b0 + (b1 - b0) * (k - j)
        a *= 1.0 - self.kind['flare'] * max(t, 0.0) ** 2 * (1.0 - b) / 2        # the bow is sharp at the water and full at the gunwale
        return (raked(t, b) * self.b['length'] / 2, s * (max(half * a, self.kind['stem'] / 2) + off), (b * gunwale if b > 0 else b * keel) - down)

    def within(self, t, w, s, clear):
        """The point of the inside at the height w over the waterline, `clear` in from the outer face."""
        half, gunwale, keel = hull_section(t, self.b['beam'], self.b['depth'], self.b['bow'])
        b = w / gunwale if w > 0 else w / keel
        seams = self.kind['seams']
        a = float(np.interp(-b, [-q for _p, q in seams], [p for p, _q in seams])) * (1.0 - self.kind['flare'] * max(t, 0.0) ** 2 * (1.0 - b) / 2)
        return (raked(t, b) * self.b['length'] / 2, s * max(half * a - clear, 0.0), w)


def row_faces(m, h, rows, col, turned=False):
    """Quads between the rows of points `rows` in the boat's frame; `col` a colour, or one of (row, column)."""
    for i in range(len(rows) - 1):
        for j in range(len(rows[i]) - 1):
            c = col(i, j) if callable(col) else col
            q = [h.put(p) for p in (rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1])]
            m.quad(*(q[::-1] if turned else q), c)


def timber(m, h, a, b, wide, high, col, top=None):
    """A timber from a to b in the boat's frame, `wide` level across it and `high` up from its lower face, its upper edges cut."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    across = np.array([-d[1], d[0], 0.0]) / max(math.hypot(d[0], d[1]), 1e-9) * wide / 2
    up = np.array([0.0, 0.0, high])
    cut = min(0.3 * wide, 0.35 * high, 0.02)
    ring = lambda p: [p - across, p - across + up * (1 - cut / high), p - across * (1 - 2 * cut / wide) + up, p + across * (1 - 2 * cut / wide) + up, p + across + up * (1 - cut / high), p + across]
    A, B = ring(a), ring(b)
    for i in range(5):
        m.quad(*(h.put(p) for p in (B[i], B[i + 1], A[i + 1], A[i])), tone(col, 0.8) if i in (0, 4) else (top or tone(col, 1.08)))
    for r, back in ((A, False), (B, True)):
        for i in range(1, 5):
            q = [h.put(p) for p in (r[0], r[i + 1], r[i])]
            m.tri(*(q if back else q[::-1]), tone(col, 0.7))


def round_pole(m, h, a, b, r0, r1, col, n=5, cap=True):
    m.tube(h.put(a), h.put(b), r0, r1, col, n=n, cap=cap)


def whole(h, look, s):
    """The stations of the side `s` that still have their planks, in runs: all of them, or what a hole leaves (look['gone']: the side, the stations it goes from and to, how many strakes are broken)."""
    gone, last = look.get('gone'), len(h.t)
    return [slice(0, gone[1] + 1), slice(gone[2], last)] if gone and gone[0] == s else [slice(0, last)]


def planks_outside(m, h, look):
    """The strakes, each lapped over the next lower one, the rail, the rub under the sheer strake, the stem and the transom. A boat afloat has no lower edges of the laps and no strake
    beside the keel: they face down, and every eye is over the sea. A wreck, which lies on its side, has them."""
    k, t = h.kind, h.t
    lies = 'gone' in look
    n = len(k['seams']) - (1 if lies else 2)
    broken = look['gone'][3] if lies else 0
    tones = np.random.default_rng(look['seed']).uniform(0.955, 1.035, (n, 2))
    colours = [look['sheer'] if j == 0 else look['hull'] if j < k['boot'] else look['boot'] for j in range(n)]
    for s in (1, -1):
        for j in range(n):
            low = k['lap'] if j < k['dry'] else 0.0
            col = tone(colours[j], tones[j, (s + 1) // 2])
            patch = look.get('patch')
            for i in range(len(t) - 1):
                if j < broken and any(gap[0] == s and gap[1] <= i < gap[2] for gap in (look['gone'],)):
                    continue
                ends = [0.0 if lies and e == len(t) - 1 else low for e in (i, i + 1)]      # seen from below, the laps run out flush into the stem
                own = tone(look['bare'], 0.95) if patch and patch[0] == s and patch[1] == j and patch[2] <= i < patch[3] else col
                shade = 0.16 if 0 < j < k['dry'] + 1 else 0.0               # the shadow of the strake above lies on its upper edge
                a, b = [[h.side(t[e], j + f, s, 0.002 + (end - 0.002) * f) for f in ((0.0, shade, 1.0) if shade else (0.0, 1.0))] for e, end in zip((i, i + 1), ends)]
                row_faces(m, h, (a, b), lambda _i, e: tone(own, 0.70) if shade and e == 0 else own, turned=s < 0)
                if low and lies:
                    row_faces(m, h, [[h.side(t[e], j + 1, s, end), h.side(t[e], j + 1, s, 0.0)] for e, end in zip((i, i + 1), ends)], tone(colours[j], 0.5), turned=s < 0)
    cap, thick, rub = k['rail'], k['rail_thick'], k['rub']
    for s in (1, -1):
        rows = []
        for q in t:
            u, v, w = h.side(q, 0, s)
            inner = s * max(abs(v) - cap * (1.0 - 0.4 * max(q, 0.0)), 0.004)
            out = v + s * 0.022 * (0.1 if lies and q == t[-1] else 1.0)     # flush at the stem where its end is seen
            rows.append([(u, out, w - 0.01), (u, out, w + thick - 0.012), (u, out - s * 0.012, w + thick), (u, inner + s * 0.012, w + thick), (u, inner, w + thick - 0.012), (u, inner, w - 0.01)] + [(u, out, w - 0.01)] * lies)
        for run in whole(h, look, s):
            row_faces(m, h, rows[run], lambda i, j: tone(look['rail'], (0.86, 1.12, 1.0, 1.12, 0.7, 0.6)[j] * (1.0, 1.09, 0.95)[(i + 1) // 5 % 3]), turned=s > 0)
        rows = []
        for q in t:
            u, v, w = h.side(q, 0.80, s, k['lap'])
            rows.append([(u, v - s * 0.01, w + rub), (u, v + s * rub, w + 0.4 * rub), (u, v + s * rub, w - 0.4 * rub), (u, v - s * 0.01, w - rub)])
        for run in whole(h, look, s):
            row_faces(m, h, rows[run], lambda i, j: tone(look['rail'], (1.12, 0.95, 0.62)[j]), turned=s < 0)
        for ring, back in ((rows[0], s < 0), (rows[-1], s > 0)) if lies else ():
            m.quad(*(h.put(p) for p in (ring[::-1] if back else ring)), tone(look['rail'], 0.8))
    # the stem: a timber from under the water to its head over the rail
    wide, out = k['stem'] + 0.006 * lies, k['stem_out']                # (over the ends of the planks, where it is seen from below)
    line = [h.side(1.0, q, 1)[::2] for q in (range(n, -1, -1) if lies else (6.0, 5.0, 3.0, 2.0, 1.0, 0.0))]
    line.append((line[-1][0] + k['head'] * 0.12, line[-1][1] + k['head']))
    ring = lambda u, w, g: [(u - 0.05, wide / 2, w), (u + out * g * 0.7, wide / 2, w), (u + out * g, 0.3 * wide, w), (u + out * g, -0.3 * wide, w), (u + out * g * 0.7, -wide / 2, w), (u - 0.05, -wide / 2, w)]
    rings = [ring(u, w, 1.0 if e < len(line) - 1 else 0.75) for e, (u, w) in enumerate(line)]
    row_faces(m, h, rings, lambda i, j: tone(look['stem'] if lies or i > 1 else look['boot'], (0.9, 1.0, 1.12, 1.0, 0.9)[j]))
    for e in range(1, 5):
        m.tri(*(h.put(p) for p in (rings[-1][0], rings[-1][e + 1], rings[-1][e])), tone(look['stem'], 1.15))
    back = [(r[0], r[-1]) for r in rings[-2:]]
    m.quad(*(h.put(p) for p in (back[0][1], back[1][1], back[1][0], back[0][0])), tone(look['stem'], 0.8))
    if lies:                                                              # the keel, between the lowest strakes from the stem to the stern
        low = [h.side(q, n, 1) for q in t]
        deep = [1.2 * wide * min(1.0, 0.15 + (1.0 - q) / 0.35) for q in t]     # it rises into the foot of the stem
        low[0], low[-1] = (low[0][0] - 0.06, *low[0][1:]), (low[-1][0] + out, *low[-1][1:])
        rows = [[(u, wide / 2 + 0.004, w + 0.03), (u, wide / 2, w - d), (u, -wide / 2, w - d), (u, -wide / 2 - 0.004, w + 0.03)] for (u, _v, w), d in zip(low, deep)]
        row_faces(m, h, rows, lambda i, j: tone(look['stem'], (0.9, 0.75, 0.9)[j]))
        for ring, back in ((rows[0], False), (rows[-1], True)):
            m.quad(*(h.put(p) for p in (ring[::-1] if back else ring)), tone(look['stem'], 0.85))
    # the transom: boards across, bulging aft, and the cap on it
    cols = np.sin(np.linspace(0.5, -0.5, 12) * math.pi)                   # closer together where it turns
    bulge = lambda q: -stern(q, h.b['length'])
    across = lambda j, off: [(h.side(-1.0, j, 1)[0] + bulge(q) - off, (h.side(-1.0, j, 1)[1] + off) * q, h.side(-1.0, j, 1)[2]) for q in cols]
    for j in range(n):
        low, shade = k['lap'] if j < k['dry'] else 0.0, 0.16 if 0 < j < k['dry'] + 1 else 0.0
        rows = [across(j + f, 0.002 + (low - 0.002) * f) for f in ((0.0, shade, 1.0) if shade else (0.0, 1.0))]
        row_faces(m, h, rows, lambda i, _q: tone(colours[j], 0.70 if shade and i == 0 else tones[j, 0]))
        if low and lies:
            row_faces(m, h, [across(j + 1, low), across(j + 1, 0.0)], tone(colours[j], 0.5))
    for s in (1, -1):                                                     # a timber down each corner, where the ends of the planks and of the rub are
        hose(m, h, [h.side(-1.0, j, s, 0.6 * k['lap']) for j in range(n)], 0.019, look['rail'], n=6)
    floor = FLOOR * h.b['depth']
    top = h.edge(-1.0)[1]
    rows = [[(-h.b['length'] / 2 + 0.9 * bulge(q) + 0.05, h.within(-1.0, float(z), 1, 0.03)[1] * q, float(z)) for q in cols] for z in np.linspace(top, floor, 4)]
    row_faces(m, h, rows, lambda i, j: tone(look['inside'], (1.0, 0.86, 0.68)[i]), turned=True)
    _u, v, w = h.side(-1.0, 0, 1)
    u = -h.b['length'] / 2
    rim = [[(u + bulge(q) + a, v * q * (1.03 if a < 0 else 1.0), w + z) for a, z in ((-0.02, -0.01), (-0.02, thick - 0.012), (-0.008, thick), (cap, thick), (cap, -0.01), (-0.02, -0.01))[:None if lies else 5]] for q in cols]
    row_faces(m, h, rim, lambda i, j: tone(look['rail'], (0.86, 1.12, 1.0, 0.7, 0.6)[j]))


def planks_inside(m, h, look):
    """What is seen from the quay, which looks down into her: the inner planks, the ribs, the bottom boards, the foredeck, the thwarts with their knees."""
    k, t = h.kind, h.t
    floor, wood = FLOOR * h.b['depth'], look['inside']
    last = k['deck_at']
    for s in (1, -1):
        rows = [[h.within(q, float(w), s, 0.03) for w in (h.edge(q)[1], floor + 0.62 * (h.edge(q)[1] - floor), floor + 0.28 * (h.edge(q)[1] - floor), floor)] for q in t]
        for run in whole(h, look, s):
            row_faces(m, h, rows[run], lambda i, j: tone(wood, (1.0, 0.84, 0.66)[j]), turned=s > 0)
    foot = [[(h.within(q, floor, 1, 0.03)[0], s * h.within(q, floor, 1, 0.03)[1], floor) for s in (1, -1)] for q in t]
    row_faces(m, h, foot, tone(wood, 0.42), turned=True)
    aft, half = foot[0][0][:2]
    row_faces(m, h, [[(aft, half * q, floor) for q in (1.0, 0.5, 0.0, -0.5, -1.0)], [(aft - 0.75 * stern(q, h.b['length']), half * q, floor) for q in (1.0, 0.5, 0.0, -0.5, -1.0)]], tone(wood, 0.42))
    for q in np.arange(k['ribs'][0], last, k['ribs'][1]):
        for s in (1, -1):
            if 'gone' in look and look['gone'][0] == s and t[look['gone'][1]] < q < t[look['gone'][2]]:
                continue
            w0, wide = h.edge(q)[1] - 0.01, 0.022
            line = [h.within(q, float(w), s, 0.03) for w in (w0, 0.5 * (w0 + floor), floor)]
            for (u0, v0, a), (u1, v1, b) in zip(line, line[1:]):
                d, c = 0.035, tone(wood, 1.1)
                A = [(u0 - wide, v0, a), (u0 - wide, v0 - s * d, a), (u0 + wide, v0 - s * d, a), (u0 + wide, v0, a)]
                B = [(u1 - wide, v1, b), (u1 - wide, v1 - s * d, b), (u1 + wide, v1 - s * d, b), (u1 + wide, v1, b)]
                row_faces(m, h, (A, B), lambda i, j: tone(c, (0.72, 1.0, 0.72)[j]), turned=s < 0)
    # the bottom boards, loose and a little uneven, over the dark of the bilge
    count, end = k['boards'], k['boards_to']
    rng = np.random.default_rng(look['seed'] + 5)
    for e in range(count):
        c0, c1 = (e + 0.09) / count * 2 - 1, (e + 0.91) / count * 2 - 1
        lift = 0.022 + rng.uniform(0.0, 0.008)
        for a, b in zip(end[:-1], end[1:]):
            A, B = [h.within(q, floor, 1, 0.09)[:2] for q in (a, b)]
            top = [(A[0], A[1] * c0, floor + lift), (B[0], B[1] * c0, floor + lift), (B[0], B[1] * c1, floor + lift), (A[0], A[1] * c1, floor + lift)]
            m.quad(*(h.put(p) for p in top), tone(look['boards'], (0.90, 1.02, 0.96)[e % 3]))
    # the foredeck: planks from side to side on a beam, a step under the rail
    ahead = [q for q in t if q > last + 1e-6]
    line = [last] + ahead
    drop = 0.035
    for s in (1, -1):
        rows = [[(h.within(q, h.edge(q)[1] - drop, 1, 0.02)[0], s * h.within(q, h.edge(q)[1] - drop, 1, 0.02)[1] * f, h.edge(q)[1] - drop + 0.03 * (1 - f * f)) for f in (0.0, 0.34, 0.67, 1.0)] for q in line]
        row_faces(m, h, rows, lambda i, j: tone(look['deck'], (1.0, 0.92, 1.02)[j]), turned=s < 0)
    u, v, w = h.within(last, h.edge(last)[1] - drop, 1, 0.02)
    timber(m, h, (u, -v, w - 0.05), (u, v, w - 0.05), 0.05, 0.10, look['rail'])
    m.quad(*(h.put(p) for p in ((u - 0.01, -v, w), (u - 0.01, v, w), (u - 0.01, 0.8 * v, floor), (u - 0.01, -0.8 * v, floor))), tone(wood, 0.3))       # the dark under it
    for q in k['thwarts']:
        thwart(m, h, look, q, h.edge(q)[1] - 0.10)


def thwart(m, h, look, t, w):
    """A seat across the boat at t, its lower face at the height w."""
    u, v, _w = h.within(t, w, 1, 0.03)
    for e in (-1, 1):
        timber(m, h, (u + e * 0.064, -v, w), (u + e * 0.064, v, w), 0.12, 0.035, look['bench'])
    for s in (1, -1):                                                     # a knee from the thwart to the rail
        timber(m, h, (u, s * (v - 0.16), w + 0.035), (u, s * (v - 0.005), w + 0.06), 0.035, 0.05, look['rail'])


def rig(m, h, look):
    """The mast through its thwart, the slanting yard with the sail rolled on it and lashed, the stays."""
    k = h.kind
    u, high = k['mast'], h.b['mast']
    floor = FLOOR * h.b['depth']
    round_pole(m, h, (u, 0, floor), (u, 0, 0.55 * high), 0.058, 0.05, look['spar'], n=8, cap=False)
    timber(m, h, (u - 0.20, 0, floor + 0.02), (u + 0.20, 0, floor + 0.02), 0.20, 0.09, look['rail'])                # its step on the keel, and the clamp that holds it to the thwart
    seat = h.edge(k['thwarts'][1])[1] - 0.065
    timber(m, h, (u + 0.085, -0.17, seat), (u + 0.085, 0.17, seat), 0.06, 0.055, look['rail'])
    timber(m, h, (u - 0.085, -0.17, seat), (u - 0.085, 0.17, seat), 0.06, 0.055, look['rail'])
    with m.part('iron', False):
        round_pole(m, h, (u, 0, seat + 0.02), (u, 0, seat + 0.075), 0.067, 0.067, (0.25, 0.24, 0.24), n=8)
    round_pole(m, h, (u, 0, 0.55 * high), (u, 0, high), 0.05, 0.032, tone(look['spar'], 1.05), n=8)
    round_pole(m, h, (u, 0, high), (u, 0, high + 0.05), 0.045, 0.02, look['rail'], n=6)
    a, b = (np.array(p) + (0.0, 0.0, up) for p, up in zip(k['yard'], look['yard']))
    head, thin = (u, 0.0, high - 0.06), 0.007
    lines = [(head, (h.b['length'] / 2 * 0.95, 0.0, h.edge(1.0)[1] + 0.05))] + [(head, h.side(0.16, 0, s, -0.03)) for s in (1, -1)]
    with m.part('cloth', False):
        for p, q in lines + ([(a + (b - a) * 0.4, head)] if look['rig'] == 'yard' else []):
            round_pole(m, h, p, q, thin, thin, tone(HEMP, 0.7), n=3, cap=False)
    for _p, q in lines:                                                    # the block each stay is set up on
        round_pole(m, h, np.subtract(q, (0, 0, 0.02)), np.add(q, (np.subtract(_p, q)) / np.linalg.norm(np.subtract(_p, q)) * 0.12), 0.02, 0.013, tone(look['rail'], 0.75), n=6)
    if look['rig'] == 'derrick':
        derrick(m, h, look)
    if look['rig'] != 'yard':
        return
    round_pole(m, h, a, b, 0.028, 0.02, look['spar'], n=6)
    rng = np.random.default_rng(look['seed'] + 9)
    cuts = np.linspace(0.06, 0.93, 12)
    fat = 0.095 * np.sin(np.pi * np.clip(cuts * 0.9 + 0.08, 0, 1)) ** 0.6 * rng.uniform(0.86, 1.12, len(cuts))
    fat[2::3] *= 0.62                                                     # drawn in by a lashing
    drop = np.array([0.0, 0.0, -1.0])
    points = [a + (b - a) * c + drop * f * 0.75 for c, f in zip(cuts, fat)]
    with m.part('cloth', False):
        for e in range(len(cuts) - 1):
            round_pole(m, h, points[e], points[e + 1], fat[e], fat[e + 1], tone(look['sail'], (1.0, 0.93)[e % 2]), n=8, cap=e in (0, len(cuts) - 2))
        for e in range(2, len(cuts), 3):
            step = (b - a) / np.linalg.norm(b - a) * 0.014
            round_pole(m, h, points[e] - step, points[e] + step, fat[e] + 0.012, fat[e] + 0.012, HEMP, n=8)


def derrick(m, h, look):
    """The boom that lifts the catch: from the foot of the mast up and aft, held by a line from the mast's head, its hook hanging."""
    u, high = h.kind['mast'], h.b['mast']
    foot, end = (u - 0.07, 0.0, 0.95), (-0.42, 0.10, 2.15)
    with m.part('iron', False):
        round_pole(m, h, (u - 0.10, 0.0, 0.93), (u + 0.02, 0.0, 0.93), 0.07, 0.07, (0.25, 0.24, 0.24), n=8)
        round_pole(m, h, (end[0], end[1], 1.20), (end[0], end[1], 1.32), 0.045, 0.045, (0.25, 0.24, 0.24), n=8)
        hose(m, h, [(end[0] + x, end[1], z) for x, z in ((0.0, 1.20), (0.0, 1.12), (0.03, 1.06), (0.07, 1.07), (0.08, 1.12))], 0.012, (0.25, 0.24, 0.24), n=5)
    round_pole(m, h, foot, end, 0.045, 0.032, look['spar'], n=8)
    with m.part('cloth', False):
        for a, b in ((end, (u, 0.0, high - 0.12)), (end, (end[0], end[1], 1.32)), ((end[0], end[1], 1.32), (0.52, 0.0, 0.42))):
            round_pole(m, h, a, b, 0.010, 0.010, tone(HEMP, 0.8), n=4, cap=False)


def painted_name(m, f, text, at, size, col, paper, way):
    """A name, stroke by stroke (fleet.STROKES), on `paper`, which gives the point over (along, up); `at` its first corner, `way` -1 where the reader's right is against `along`."""
    half, x = 0.055 * size, at[0]
    for letter in text:
        for stroke in fleet.STROKES[letter]:
            p = np.array(stroke) * size
            for a, b in zip(p, p[1:]):
                d = (b - a) / np.linalg.norm(b - a) * half
                n = np.array([-d[1], d[0]])
                m.quad(*(f.put(paper(x + way * g[0], at[1] + g[1])) for g in (a - d - n, b + d - n, b + d + n, a - d + n)), col)
        x += way * 1.12 * size


def cabin(m, h, look):
    """The little wheelhouse of a boat: upright boards, windows ahead and at the sides, the door aft, a roof that is domed a little, on it the lamp and the stack."""
    (u0, u1), half, top = h.kind['cabin']
    floor, wall_ = FLOOR * h.b['depth'], look['house']
    n = 6
    for s in (1, -1):
        for k in range(n):
            a, b = (u0 + (u1 - u0) * e / n for e in (k + 0.03, k + 0.97))
            q = [(a, s * half, floor), (b, s * half, floor), (b, s * half, top), (a, s * half, top)]
            m.quad(*(h.put(p) for p in (q if s < 0 else q[::-1])), tone(wall_, (1.0, 0.95, 1.03)[k % 3]))
        q = [(u0, s * (half - 0.006), floor), (u1, s * (half - 0.006), floor), (u1, s * (half - 0.006), top), (u0, s * (half - 0.006), top)]
        m.quad(*(h.put(p) for p in (q if s < 0 else q[::-1])), tone(wall_, 0.6))
        for u in (u0, u1):
            round_pole(m, h, (u, s * half, floor), (u, s * half, top), 0.028, 0.028, look['rail'], n=6, cap=False)
    for u, s in ((u1, 1), (u0, -1)):
        q = [(u, -half, floor), (u, half, floor), (u, half, top), (u, 0.5 * half, top + 0.055), (u, 0.0, top + 0.08), (u, -0.5 * half, top + 0.055), (u, -half, top)]
        for b, c in zip(q[1:], q[2:]):
            m.tri(*(h.put(p) for p in ((q[0], b, c) if s > 0 else (q[0], c, b))), tone(wall_, 0.98))

    def pane(c, along, wide, low, high):                                 # glass, a slant of the sky in it, a frame round it; `along` the reader's right
        c, d = np.array([*c, 0.0]), np.array([*along, 0.0])
        out = np.array([d[1], -d[0], 0.0])
        at = lambda x, z, o: h.put(tuple(c + d * x * wide / 2 + out * o + (0, 0, z)))
        z = lambda e: low + (high - low) * e
        m.quad(at(-1, low, 0.006), at(1, low, 0.006), at(1, high, 0.006), at(-1, high, 0.006), (0.20, 0.29, 0.34))
        m.quad(at(-0.55, low, 0.009), at(-0.15, low, 0.009), at(0.75, high, 0.009), at(0.35, high, 0.009), (0.44, 0.60, 0.66))
        for x0, z0, x1, z1 in ((-1, low, 1, low), (1, low, 1, high), (1, high, -1, high), (-1, high, -1, low)):
            round_pole(m, h, tuple(c + d * x0 * wide / 2 + (0, 0, z0) + out * 0.006), tuple(c + d * x1 * wide / 2 + (0, 0, z1) + out * 0.006), 0.021, 0.021, look['trim'], n=6)
    for v in (0.23, -0.23):
        pane((u1, v), (0.0, 1.0), 0.36, top - 0.60, top - 0.16)
    for s in (1, -1):
        pane((0.5 * (u0 + u1) + 0.06, s * half), (-s, 0.0), 0.52, top - 0.60, top - 0.16)
    q = [(u0 - 0.008, 0.20, floor), (u0 - 0.008, -0.24, floor), (u0 - 0.008, -0.24, top - 0.10), (u0 - 0.008, 0.20, top - 0.10)]
    m.quad(*(h.put(p) for p in q), (0.16, 0.13, 0.12))                   # the door stands open, on the wheel
    with m.part('wood', False):
        c, r = (u0 - 0.03, -0.02, floor + 0.92), 0.13
        q = np.linspace(0, 2 * math.pi, 11)[:-1]
        hose(m, h, [(c[0], c[1] + r * math.cos(e), c[2] + r * math.sin(e)) for e in q], 0.014, look['spar'], n=4, shut=True)
        for e in (0.0, math.pi / 3, 2 * math.pi / 3):
            d = np.array([0.0, 1.35 * r * math.cos(e), 1.35 * r * math.sin(e)])
            round_pole(m, h, np.subtract(c, d), np.add(c, d), 0.010, 0.010, look['spar'], n=4)
    a, b, v = u0 - 0.16, u1 + 0.20, half + 0.11
    cross = np.linspace(1.0, -1.0, 7)
    over = lambda q: top + 0.085 - 0.06 * q * q
    row_faces(m, h, [[(u, v * q, over(q) + 0.035) for q in cross] for u in (a, b)], look['roof'], turned=True)
    row_faces(m, h, [[(u, v * q, over(q) - 0.01) for q in cross] for u in (a, b)], tone(look['roof'], 0.6))
    for u, turned in ((a, False), (b, True)):
        row_faces(m, h, [[(u, v * q, over(q) - 0.01), (u, v * q, over(q) + 0.035)] for q in cross], tone(look['trim'], 0.95), turned=turned)
    for s in (1, -1):
        q = [(a, s * v, over(1) - 0.01), (b, s * v, over(1) - 0.01), (b, s * v, over(1) + 0.035), (a, s * v, over(1) + 0.035)]
        m.quad(*(h.put(p) for p in (q if s < 0 else q[::-1])), tone(look['trim'], 0.95))
        w = top - 0.02
        for x in (u0 + 0.02, u1 - 0.02):
            m.quad(*(h.put(p) for p in ((x - 0.02, s * half, w), (x + 0.02, s * half, w), (x + 0.02, s * half, over(half / v)), (x - 0.02, s * half, over(half / v)))[::-s]), tone(wall_, 0.6))
    with m.part('iron', False):
        round_pole(m, h, (u0 + 0.14, 0.27, over(0.5)), (u0 + 0.14, 0.27, over(0) + 0.42), 0.035, 0.035, (0.25, 0.24, 0.24), n=8)
        round_pole(m, h, (u0 + 0.14, 0.27, over(0) + 0.42), (u0 + 0.05, 0.27, over(0) + 0.48), 0.038, 0.038, (0.29, 0.27, 0.26), n=8)
        round_pole(m, h, (u1 - 0.12, 0.0, over(0)), (u1 - 0.12, 0.0, over(0) + 0.15), 0.02, 0.02, (0.25, 0.24, 0.24), n=6)
    turned_thing(m, h, (u1 - 0.12, 0.0, over(0) + 0.15), ((0.05, 0.0, 0.5), (0.07, 0.03, 1.0), (0.07, 0.13, 1.0), (0.04, 0.17, 0.4), (0.0, 0.18, 0.4)), (0.90, 0.88, 0.78))


def winch(m, h, at):
    """The winch that hauls the net: a drum between two cheeks."""
    (u, v), floor = at, FLOOR * h.b['depth'] + 0.02
    for s in (1, -1):
        timber(m, h, (u - 0.12, v + s * 0.17, floor), (u + 0.12, v + s * 0.17, floor), 0.05, 0.36, (0.40, 0.30, 0.22))
    with m.part('iron', False):
        round_pole(m, h, (u, v - 0.28, floor + 0.27), (u, v + 0.28, floor + 0.27), 0.03, 0.03, (0.30, 0.29, 0.29), n=6)
    with m.part('cloth', False):
        round_pole(m, h, (u, v - 0.13, floor + 0.27), (u, v + 0.13, floor + 0.27), 0.095, 0.095, tone(HEMP, 1.15), n=10)
    for s in (1, -1):
        round_pole(m, h, (u, v + s * 0.21, floor + 0.27), (u, v + s * 0.27, floor + 0.27), 0.05, 0.085, (0.62, 0.30, 0.22), n=10)


def fishing_lamps(m, h, look):
    """Two lamps on a frame over the stern, to call the squid."""
    u = -0.80 * h.b['length'] / 2
    w = h.edge(-0.80)[1] - 0.05
    for s in (1, -1):
        round_pole(m, h, (u, s * 0.42, w - 0.2), (u, s * 0.36, w + 1.15), 0.028, 0.024, look['spar'], n=6)
    round_pole(m, h, (u, -0.50, w + 1.12), (u, 0.50, w + 1.12), 0.024, 0.024, look['spar'], n=6)
    for v in (-0.17, 0.17):
        with m.part('iron', False):
            round_pole(m, h, (u, v, w + 1.12), (u, v, w + 1.03), 0.012, 0.012, (0.25, 0.24, 0.24), n=4, cap=False)
        turned_thing(m, h, (u, v, w + 0.80), ((0.0, 0.0, 0.8), (0.055, 0.02, 0.9), (0.085, 0.09, 1.0), (0.07, 0.17, 1.0), (0.045, 0.19, 0.35), (0.13, 0.20, 0.35), (0.05, 0.25, 0.4), (0.0, 0.26, 0.4)), (0.86, 0.90, 0.84), n=9)


def net_heap(m, h, look, at, size, seed):
    """A net thrown down: a soft mound with the meshes drawn over it as cords, and its cork line lying across."""
    rng = np.random.default_rng(seed)
    (u0, v0), (lu, lv, hi) = at, size
    floor = FLOOR * h.b['depth'] + 0.02
    lobes = rng.uniform(0, 2 * math.pi, 3)
    humps = [(0.40 * math.cos(q), 0.40 * math.sin(q), g) for q, g in zip(lobes[0] + np.array([0.0, 2.2, 4.3]), (0.9, 0.62, 0.75))]      # it fell in three armfuls

    def point(r, q, lift=0.0):                                            # r 0 the top .. 1 the foot, q round it
        out = r * (1.0 + 0.09 * math.sin(2 * q + lobes[0]) + 0.06 * math.sin(3 * q + lobes[1]))
        x, y = r * math.cos(q), r * math.sin(q)
        high = max(g * math.exp(-((x - a) ** 2 + (y - b) ** 2) / 0.13) for a, b, g in humps) + 0.34 * (1 - r ** 3)
        high = (0.8 * high + 0.07 * math.sin(7 * x + 9 * y + lobes[2])) * min(1.0, 5 * (1 - r))
        return (u0 + lu * out * math.cos(q), v0 + lv * out * math.sin(q), floor + hi * high + lift)
    rows = [[point(e, 2 * math.pi * a / 18) for a in range(19)] for e in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)]
    row_faces(m, h, rows, lambda i, j: tone(look['net'], 0.74))
    cord = tone(look['net'], 1.14)
    for turn in (1, -1):                                                  # two families of cords that wind down it and cross
        for e in range(16):
            line = [(r, 2 * math.pi * e / 16 + turn * 1.5 * r) for r in (0.2, 0.4, 0.6, 0.8, 1.0)]
            for (r0, q0), (r1, q1) in zip(line, line[1:]):
                w0, w1 = 0.007 / max(r0 * lu, 0.08), 0.007 / (r1 * lu)
                m.quad(*(h.put(p) for p in (point(r0, q0 - w0, 0.014), point(r1, q1 - w1, 0.014), point(r1, q1 + w1, 0.014), point(r0, q0 + w0, 0.014))), cord)
    with m.part('cloth', False):
        path = [(0.45 + 0.33 * math.sin(2.3 * q + seed), 1.7 * q + seed) for q in np.linspace(0, 3.0, 21)]
        path = [np.array(point(r, q, 0.022)) for r, q in path]
        hose(m, h, path, 0.009, HEMP, n=4)
        for e in range(1, 20, 2):
            d = path[e + 1] - path[e - 1]
            d = d / np.linalg.norm(d) * 0.036
            round_pole(m, h, path[e] - d, path[e] + d, 0.032, 0.032, tone(look['cork'], (1.0, 0.9)[e // 2 % 2]), n=6)


def turned_thing(m, h, at, profile, col, n=10):
    """A thing turned on a wheel or hooped: rings (radius, height, tone) from the foot up, at the place `at` in the boat."""
    q = np.linspace(0, 2 * math.pi, n + 1)
    rows = [[(at[0] + r * math.cos(e), at[1] + r * math.sin(e), at[2] + z) for e in q] for r, z, _c in profile]
    row_faces(m, h, rows, lambda i, j: tone(col, profile[i + 1][2]), turned=True)


def pots(m, h, at, count, seed):
    """Clay pots for octopus in two rows, tied by the neck to one line."""
    rng = np.random.default_rng(seed)
    necks = []
    for e in range(count):
        p = (at[0] + 0.23 * (e // 2) + rng.uniform(-0.015, 0.015), at[1] + 0.24 * (e % 2 - 0.5) + rng.uniform(-0.02, 0.02), at[2])
        c = tone((0.70, 0.40, 0.27), rng.uniform(0.86, 1.1))
        turned_thing(m, h, p, ((0.07, 0.0, 1.0), (0.105, 0.09, 0.92), (0.105, 0.17, 1.0), (0.068, 0.245, 0.9), (0.085, 0.28, 1.1), (0.066, 0.28, 1.1), (0.055, 0.20, 0.3), (0.0, 0.20, 0.2)), c, n=8)
        necks.append((p[0], p[1] + 0.07 * (1 - 2 * (e % 2)), p[2] + 0.25))
    with m.part('cloth', False):
        hose(m, h, [q for a, b in zip(necks, necks[1:]) for q in (a, tuple(0.5 * (np.array(a) + b) - (0, 0, 0.05)))] + necks[-1:], 0.010, HEMP, n=4)


def tub(m, h, at, r, look):
    """A hooped tub with a long line coiled in it."""
    turned_thing(m, h, at, ((0.86 * r, 0.0, 1.0), (0.95 * r, 0.09, 0.95), (0.96 * r, 0.09, 0.45), (0.98 * r, 0.12, 0.45), (r, 0.21, 1.0), (0.9 * r, 0.21, 1.15), (0.86 * r, 0.12, 0.6)), look['crate'], n=14)
    m.quad(*(h.put((at[0] + 0.62 * r * a, at[1] + 0.62 * r * b, at[2] + 0.115)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))), tone(look['crate'], 0.35))
    rope_mat(m, h, (at[0], at[1], at[2] + 0.13), 0.80 * r, 3, tone(HEMP, 1.35))


def glass_floats(m, h, at, count, seed):
    """Floats of green glass, heaped."""
    rng = np.random.default_rng(seed)
    for e in range(count):
        r, q = rng.uniform(0.075, 0.10), 2.4 * e
        p = (at[0] + 0.13 * math.sqrt(e) * math.cos(q), at[1] + 0.13 * math.sqrt(e) * math.sin(q), at[2])
        ring = [(r * math.sin(a), r - r * math.cos(a), 1.0 + 0.12 * a) for a in np.linspace(0, math.pi, 6)]
        turned_thing(m, h, p, ring, (0.30, 0.52, 0.46), n=8)


def engine_box(m, h, look, at):
    """The engine under its hatch: a coaming, boards across it, a grip, the stack beside it."""
    (u, v), floor = at, FLOOR * h.b['depth'] + 0.02
    L, B, H = 0.33, 0.23, 0.25
    for s in (1, -1):
        timber(m, h, (u - L, v + s * B, floor), (u + L, v + s * B, floor), 0.04, H, look['box'])
        timber(m, h, (u + s * L, v - B - 0.02, floor), (u + s * L, v + B + 0.02, floor), 0.04, H, tone(look['box'], 0.94))
    for e in range(5):
        x = u - L + (e + 0.5) * 2 * L / 5
        timber(m, h, (x, v - B - 0.05, floor + H), (x, v + B + 0.05, floor + H), 2 * L / 5 - 0.008, 0.035, tone(look['box'], (1.08, 1.0, 1.05, 0.96, 1.03)[e]))
    for s in (1, -1):
        timber(m, h, (u - L - 0.01, v + s * 0.15, floor + H + 0.035), (u + L + 0.01, v + s * 0.15, floor + H + 0.035), 0.045, 0.018, tone(look['box'], 0.82))
    with m.part('iron', False):
        round_pole(m, h, (u - L - 0.09, v + 0.14, floor), (u - L - 0.09, v + 0.14, floor + 0.52), 0.032, 0.032, (0.25, 0.24, 0.24), n=8)
        round_pole(m, h, (u - L - 0.09, v + 0.14, floor + 0.50), (u - L - 0.17, v + 0.14, floor + 0.56), 0.036, 0.036, (0.29, 0.27, 0.26), n=8)


def hose(m, h, line, r, col, n=6, shut=False):
    """A soft tube along the points `line` of the boat's frame, its rings shared, so that no bend opens; `shut`: its end is its beginning."""
    p = np.asarray(line, float)
    d = np.roll(p, -1, 0) - np.roll(p, 1, 0) if shut else np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    up = np.array([0.0, 0.0, 1.0]) if np.abs(d[:, 2]).max() < 0.9 else np.array([0.0, 1.0, 0.0])
    a = np.cross(d, up)
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    b = np.cross(d, a)
    q = np.linspace(0.0, 2 * math.pi, n + 1)
    rows = [[tuple(o + g * (math.cos(e) * x + math.sin(e) * y)) for e in q] for o, x, y, g in zip(p, a, b, np.broadcast_to(r, len(p)))]
    row_faces(m, h, rows + rows[:1] if shut else rows, col, turned=True)


def rope_mat(m, h, at, r, turns_, col, lie=None):
    """A rope laid down in a flat mat, turn against turn, its end led off; `lie`: the height of what it lies on at (u, v), for a deck that is not level."""
    q = np.linspace(0.0, 2 * math.pi * turns_, int(9 * turns_) + 1)
    thick = 0.016
    out = r - 1.9 * thick * q / (2 * math.pi)
    u, v = np.r_[at[0] - 0.12, at[0] + out * np.cos(q)], np.r_[at[1] - 1.1 * r, at[1] + out * np.sin(q)]
    u[0], v[0] = at[0] + 1.02 * r, at[1] - 0.9 * r
    z = np.array([at[2] if lie is None else lie(a, b) for a, b in zip(u, v)]) + 0.8 * thick
    with m.part('cloth', False):
        hose(m, h, np.stack([u, v, z], 1), thick, col, n=4)


def box_of_fish(m, h, at, turn, col, full=False):
    """An open crate of slats, empty or with the catch in it."""
    (u, v, w), ca, sa = at, math.cos(turn), math.sin(turn)
    p = lambda a, b, z: (u + a * ca - b * sa, v + a * sa + b * ca, w + z)
    L, B = 0.25, 0.16
    for z in (0.0, 0.085):
        for a, b in (((-L, -B), (L, -B)), ((L, B), (-L, B)), ((L, -B), (L, B)), ((-L, B), (-L, -B))):
            timber(m, h, p(*a, z), p(*b, z), 0.018, 0.07, col)
    m.quad(*(h.put(p(a, b, 0.012)) for a, b in ((-L, -B), (L, -B), (L, B), (-L, B))), tone(col, 0.55))
    if full:
        for e in range(7):                                                # sardines side by side, dark back and pale belly, each lying a little its own way
            a, lean, z = -L + 0.055 + 0.065 * e, 0.018 * math.sin(2.7 * e), 0.10 + 0.012 * (e * 3 % 4)
            way = 1 if e % 5 else -1
            body = [p(a + lean * t, way * 0.115 * t, z + 0.012 * math.cos(2 * t)) for t in (-1.0, -0.55, 0.1, 0.72)]
            hose(m, h, body, np.array([0.010, 0.025, 0.027, 0.009]), lambda _i, q: ((0.86, 0.89, 0.90), (0.34, 0.47, 0.58))[q in (3, 4)], n=6)
            tail = [p(a + lean, way * 0.075, z + 0.004), p(a + lean + 0.026, way * 0.125, z + 0.012), p(a + lean, way * 0.108, z + 0.012), p(a + lean - 0.026, way * 0.125, z + 0.012)]
            m.quad(*(h.put(q) for q in (tail if way > 0 else tail[::-1])), (0.42, 0.53, 0.62))


def oar(m, h, a, b, col, blade):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    round_pole(m, h, a, b - d * 0.55, 0.022, 0.02, col, n=6)
    e = b - d * 0.6
    timber(m, h, e, b, 0.10, 0.018, tone(col, 0.92))
    timber(m, h, b - d * 0.16, b, 0.103, 0.021, blade)                       # only the tip is painted


def hung_tyre(m, h, t, s):
    """An old tyre on a rope at the side."""
    u, v, w = h.side(t, 1.0, s, 0.075)
    r, thick = 0.17, 0.055
    q = np.linspace(0, 2 * math.pi, 15)[:-1]
    with m.part('iron', False):
        hose(m, h, np.stack([u + r * np.cos(q), np.full(14, v), w - 0.06 + r * np.sin(q)], 1), thick, (0.17, 0.17, 0.18), n=7, shut=True)
    top = h.side(t, 0, s, -0.02)
    with m.part('cloth', False):
        for e in (-1, 1):                                                 # two parts of a rope: round the tyre, up its outer side, over the rail and in
            g, x, clear = h.edge(t)[1], u + 0.02 * e, thick + 0.012
            round_ = [(x, v + s * clear * math.cos(q), w - 0.06 + r + clear * math.sin(q)) for q in np.radians((-140, -90, -45, 0, 45))]
            hose(m, h, round_ + [(x, top[1] + s * 0.057, g - 0.005), (x, top[1] + s * 0.045, g + 0.042), (x, top[1] - s * 0.03, g + 0.046), (x, top[1] - s * 0.082, g + 0.034), (x, top[1] - s * 0.085, g - 0.19)],
                 0.013, tone(HEMP, 1.1), n=4)
        timber(m, h, (u - 0.09, top[1] - s * 0.075, h.edge(t)[1] - 0.20), (u + 0.09, top[1] - s * 0.075, h.edge(t)[1] - 0.20), 0.03, 0.03, HULL_CLEAT)


def rudder(m, h, look):
    """The rudder hung on the transom by its irons, its blade wide under the water and narrow at the head, and the tiller over the rail."""
    aft = -h.b['length'] / 2 - stern(0.0, h.b['length']) - 0.022
    rise = max(h.edge(-1.0)[1] - 0.47, 0.0)                               # of a stern higher than a fishing boat's
    outline = ((0.0, -0.44), (-0.22, -0.42), (-0.25, -0.28), (-0.17, 0.02), (-0.13, 0.52 + rise), (0.0, 0.56 + rise))
    t = 0.022
    for s in (1, -1):
        p = [(aft + u, s * t, w) for u, w in outline]
        for a, b in zip(p[1:], p[2:]):
            q = [h.put(e) for e in (p[0], a, b)]
            m.tri(*(q if s > 0 else q[::-1]), look['boot'] if max(a[2], b[2]) < 0.1 else look['rail'])
    edge = [(aft + u, w) for u, w in outline]
    for (a, z0), (b, z1) in zip(edge, edge[1:] + edge[:1]):
        m.quad(*(h.put(e) for e in ((a, t, z0), (a, -t, z0), (b, -t, z1), (b, t, z1))), tone(look['boot'] if max(z0, z1) < 0.1 else look['rail'], 0.85))
    with m.part('iron', False):
        for w in (-0.12, 0.30):
            timber(m, h, (aft - 0.13, 0.0, w), (aft + 0.05, 0.0, w), 0.062, 0.045, (0.25, 0.24, 0.24))
    round_pole(m, h, (aft - 0.10, 0.0, 0.53 + rise), (aft + 0.55, 0.05, 0.62 + rise), 0.028, 0.022, look['spar'], n=8)
    round_pole(m, h, (aft + 0.55, 0.05, 0.62 + rise), (aft + 0.95, 0.09, 0.64 + rise), 0.022, 0.026, look['spar'], n=8)


def stow(m, h, look, thing, where):
    """One thing of a load (fleet.CARGO) in its place."""
    floor = FLOOR * h.b['depth'] + 0.03
    if thing == 'engine':
        engine_box(m, h, look, where)
    elif thing == 'net':
        net_heap(m, h, look, where[:2], where[2:], look['seed'])
    elif thing in ('crate', 'fish'):
        box_of_fish(m, h, (*where[:2], floor), where[2], look['crate'], full=thing == 'fish')
    elif thing == 'pots':
        pots(m, h, (*where[:2], floor), where[2], look['seed'])
    elif thing == 'tub':
        tub(m, h, (*where[:2], floor), where[2], look)
    elif thing == 'winch':
        winch(m, h, where)
    elif thing == 'floats':
        glass_floats(m, h, (*where[:2], floor), where[2], look['seed'])
    elif thing == 'coil':
        rope_mat(m, h, (*where[:2], floor), where[2], 3, tone(HEMP, 1.2))
    elif thing == 'oars':
        for v, end, e in ((0.52, 0.42, 0.0), (0.40, 0.21, 0.09)):
            oar(m, h, (-1.45 + e, where[0] * v, 0.40), (1.35 + e, where[0] * end, 0.44), look['spar'], look['sheer'])
    else:
        raise ValueError('a load of ' + thing)


def anchor_line(m, h):
    """The line that holds a boat of the basin, at the quay off the stone: a turn on the post of the foredeck, over the rail beside the stem, and down into the water ahead."""
    t = POSTS[-1]
    u, top = t * h.b['length'] / 2, h.edge(t)[1]
    bow, rail = h.edge(0.97)
    line = [(u, 0.0, top + 0.10), (bow, 0.07, rail + h.kind['rail_thick'] + 0.012), (bow + 0.16, 0.08, rail - 0.10), (bow + 0.50, 0.09, 0.16), (bow + 0.95, 0.10, -0.75)]
    with m.part('cloth', False):
        hose(m, h, line, spec.ROPE['r'], tone(HEMP, 1.0), n=5)


def rope_posts(m, h, look):
    """The posts for the ropes, one at each end (cleats)."""
    for t in POSTS:
        u, top = t * h.b['length'] / 2, h.edge(t)[1]
        round_pole(m, h, (u, 0, FLOOR * h.b['depth']), (u, 0, top + 0.22), POST, POST, look['rail'], n=8)
        round_pole(m, h, (u, 0, top + 0.22), (u, 0, top + 0.235), POST * 1.3, POST, tone(look['rail'], 1.15), n=8)


def deck_mat(m, h):
    """The mat of rope on the foredeck."""
    def deck(u, v):                                                       # the foredeck under a point of it, as planks_inside lays it
        t = min(2 * u / h.b['length'] + 0.02, 1.0)
        w = h.edge(t)[1] - 0.035
        return w + 0.03 * (1 - min(abs(v) / max(h.within(t, w, 1, 0.02)[1], 0.05), 1.0) ** 2)
    rope_mat(m, h, (0.672 * h.b['length'] / 2, 0.0, 0.0), 0.15 * h.b['beam'] / spec.BOAT['beam'], 4, HEMP, deck)


def moored(mesh, x, y, a, k):
    """A fishing boat of the basin (fleet.LOOKS): the hull and what is in it. Each face carries its own share of the light: a boat has no room for the shade of its corners (src/scene/TownBake.h)."""
    look = fleet.LOOKS[k]
    kind, size = fleet.KINDS[look['kind']]
    h = Hull(x, y, a, kind, size)
    with mesh.part('wood', False):
        planks_outside(mesh, h, look)
        planks_inside(mesh, h, look)
        if look['rig']:
            rig(mesh, h, look)
        if 'cabin' in kind:
            cabin(mesh, h, look)
        if kind.get('lamps'):
            fishing_lamps(mesh, h, look)
        rope_posts(mesh, h, look)
        rudder(mesh, h, look)
        for thing, *where in fleet.CARGO[look['cargo']]:
            stow(mesh, h, look, thing, where)
        if look['name']:
            N = fleet.NAME
            wide = 1.12 * N['size'] * len(look['name'])
            ink = look['ink']
            for s in (1, -1):
                paper = lambda u, w: h.within(2 * u / h.b['length'], w, s, -N['proud'])
                painted_name(mesh, h, look['name'], (N['u'] + s * wide / 2, h.edge(0.6)[1] * N['up']), N['size'], ink, paper, -s)

    deck_mat(mesh, h)
    for t, s in look['tyres']:
        hung_tyre(mesh, h, t, s)
    if look['anchor']:
        anchor_line(mesh, h)
