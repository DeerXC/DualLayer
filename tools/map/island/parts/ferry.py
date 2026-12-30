"""The ferry (docs/DESIGN.md 5.1): a small island ferry, one ship in two places. She is too long for the basin, so she stays outside the mole
and her passengers walk in over the mole. At noon she comes alongside its outer side (`day_ferry`); in the festival night she lies there behind the end of the pier, her
lamps lit, with a brow to the mole and a gangway from it to the pier, the way Nagi has just come (`last_ferry`). Each is in the town in that one prop state only (town/__init__.py ferries).

Everything of the ship is placed in its own frame: u along it toward the bow, v to port, w over the water (`Berth.put`); its berths and main measures are spec.DAY_FERRY's, how she is fitted out fleet.FERRY's.
The hull is one surface: `side` gives the point of it at a place along the ship and a height, and `along` runs round it from the bow over the stern and back, so the planks, the rubbing strake, the rail,
the name and the portholes all lie on the same shape and none has a case of its own for the stern.
"""
import math

import numpy as np

from .. import fleet, spec
from ..mesh import BACKED, PENNANT, P, Mesh, sewn
from .blocks import bollard, tone
from .boats import HEMP, row_faces, hose, painted_name, rope_mat, round_pole, timber
from .harbour import gangway

F, LAST, FIT = spec.DAY_FERRY, spec.LAST_FERRY, fleet.FERRY
WHITE, ACCENT, TEAK, RAIL = FIT['white'], FIT['accent'], FIT['teak'], FIT['rail']
DARK = (0.16, 0.17, 0.20)
BRASS = (0.78, 0.60, 0.30)
GLASS = tone(P['glass'], 0.6)
LIT = (1.0, 0.80, 0.48)                # the glass of a lit room
SEATS = (0.34, 0.20, 0.13)             # the backs of the seats against it
BENCH = tone(P['wood'], 1.4)
BED = (0.16, 0.40, 0.52)               # the sheets of the wash: the sea's own colour, so that its foam alone is seen
STATIONS = np.r_[np.linspace(-1.0, -0.6, 7), np.linspace(-0.4, 0.2, 4), np.linspace(0.3, 0.7, 6), np.linspace(0.76, 1.0, 7)]      # along the half length, closer where the hull turns
ACROSS = np.sin(np.linspace(0.5, -0.5, 13) * math.pi)      # over the stern, from port to starboard


class Berth:
    """Where the ferry lies: the middle of its waterline, its heading (degrees from east toward north), and whether its rooms are lit."""

    def __init__(self, c, heading, lit=False):
        self.c, self.lit = c, lit
        self.ang = math.radians(heading)
        self.ca, self.sa = math.cos(self.ang), math.sin(self.ang)

    def at(self, u, v, w):
        x, y = self.c
        return (x + u * self.ca - v * self.sa, y + u * self.sa + v * self.ca, spec.WATER_Z + w)

    def put(self, p):
        return self.at(*p)

    def box(self, mesh, u, v, w, col, top=None, e=0.0):
        """A box from u[0] to u[1], v[0] to v[1], w[0] to w[1]."""
        c = self.at(sum(u) / 2, sum(v) / 2, sum(w) / 2)
        mesh.box(c, (u[1] - u[0], v[1] - v[0], w[1] - w[0]), self.ang, col, top, e)


# ---------------------------------------------------------------------------------------------------- the hull
def half_beam(t):
    """Half the beam of the deck at t (-1 the stern, 1 the bow): full to a quarter of the way forward, then round to the stem; drawn in to a round stern."""
    return F['beam'] / 2 * (1.0 - max((t - 0.25) / 0.75, 0.0) ** 2.2) * (1.0 - FIT['tuck'] * max((-t - 0.72) / 0.28, 0.0) ** 2.4)


def top_at(t):
    """The top of the bulwark over the water."""
    return F['deck'] + F['bulwark'] + F['sheer'] * max(t, 0.0) ** 2


def side(t, w, s, off=0.0):
    """The point of the hull's side `s` (1 port, -1 starboard) at t and the height w, `off` outside of it. The stem is one straight line that leans forward, the bow is sharp at the water and full at the
    deck, and the stern overhangs the water."""
    top, bow, stern = top_at(t), max(t, 0.0), max((-t - 0.6) / 0.4, 0.0) ** 2
    under = min(max((F['deck'] - w) / (F['deck'] + F['draught']), 0.0), 1.0)          # 0 at the deck, 1 at the keel
    full = 1.0 - under * (0.06 + FIT['flare'] * bow ** 2) - 0.22 * under ** 3 - 0.35 * stern * under ** 1.5
    u = t * F['length'] / 2 - F['rake'] * bow ** 4 * (top - w) / (top + F['draught']) + stern * (FIT['round'] + FIT['counter'] * under)
    return u, s * max(half_beam(t) * full + off, 0.0), w


ROUND = [(float(t), 1) for t in STATIONS[::-1]] + [(float(q), 0) for q in ACROSS[1:-1]] + [(float(t), -1) for t in STATIONS]      # the way round the hull: bow, port, stern, starboard, bow


def along(e, w, off=0.0):
    """The point of the hull at the place `e` of ROUND and the height w (or the part of the bulwark, a text of it)."""
    q, s = e
    t = q if s else -1.0
    w = F['deck'] + (top_at(t) - F['deck']) * float(w) if isinstance(w, str) else w
    if s:
        return side(q, w, s, off)
    u, v, _w = side(-1.0, w, 1, off)
    return u - FIT['round'] * (1.0 - abs(q) ** 2.4) - off, v * q, w


def lift(p, up):
    return p[0], p[1], p[2] + up


def deck_outline(f):
    """The outline of the deck on the island's plane, counter-clockwise: what stops the body."""
    return [f.at(*along(e, F['deck']))[:2] for e in ROUND[:-1]]


def hull(m, f):
    """The planks from the keel to the rail, the deck inside the bulwark, the bulwark's inner face, the timbers that go round her and the stem."""
    boot, stripe, deck = F['boot'], F['deck'] - F['stripe'], F['deck']
    edges = [(-F['draught'], None), (-0.45, FIT['boot']), (boot, FIT['boot']), (boot + 0.05, ACCENT)]
    edges += [(boot + 0.05 + (stripe - boot - 0.05) * k / 4, WHITE) for k in (1, 2, 3, 4)] + [(deck - F['stripe'] / 2, ACCENT), (deck, ACCENT), ('0.34', WHITE), ('0.67', WHITE), ('1.0', WHITE)]
    tones = np.random.default_rng(3).uniform(0.965, 1.02, len(edges))
    with m.part('trim', False):
        for k, ((a, _c), (b, col)) in enumerate(zip(edges, edges[1:])):
            c = tone(col, tones[k])
            groove = 0.014 if k > 1 else 0.0                              # the seam over each plank
            rows = []
            for e in ROUND:
                lo, hi = along(e, a), along(e, b)
                cut = 1.0 - groove / max(hi[2] - lo[2], 1e-6)
                rows.append([lo, tuple(p + (q - p) * cut for p, q in zip(lo, hi)), hi] if groove else [lo, hi])
            row_faces(m, f, rows, lambda _i, j: tone(c, 0.72) if j else c)
        rows = [[along(e, w, -0.10) for w in ('1.0', '0.5', deck)] for e in ROUND]
        row_faces(m, f, rows, lambda _i, j: tone(WHITE, (0.97, 0.90)[j]), turned=False)
        for t in np.arange(-0.92, 0.95, 0.09):                            # the stanchions inside the bulwark
            if not F['saloon']['u'][0] < t * F['length'] / 2 < F['saloon']['u'][1]:
                for s in (1, -1):
                    a, b = side(t, deck, s, -0.13), side(t, top_at(t), s, -0.13)
                    if abs(a[1]) > 0.25:
                        timber(m, f, (a[0], a[1], deck), (a[0], a[1] + s * 0.04, deck), 0.07, b[2] - deck, tone(WHITE, 0.95))
    with m.part('wood', False):
        cuts = np.linspace(-1.0, 1.0, FIT['planks'] + 1)
        plank = lambda _i, j: tone(FIT['deck'], (1.0, 0.93, 1.04, 0.97)[j % 4])
        row_faces(m, f, [[(side(t, deck, 1, -0.10)[0], side(t, deck, 1, -0.10)[1] * q, deck) for q in cuts] for t in STATIONS], plank)
        row_faces(m, f, [[(u - FIT['round'] * (1.0 - abs(q) ** 2.4) * k, v * q, deck) for q in cuts] for u, v, _w in (side(-1.0, deck, 1, -0.10),) for k in (0.9, 0.0)], plank)
        rub, high = FIT['rub'], FIT['rub_high']                           # the rubbing strake at the deck, the rail on the bulwark
        shape = ((0.0, -high / 2), (rub * 0.75, -high / 2), (rub, -high / 4), (rub, high / 4), (rub * 0.75, high / 2), (0.0, high / 2))
        row_faces(m, f, [[lift(along(e, deck, o), up) for o, up in shape] for e in ROUND], lambda _i, j: tone(RAIL, (0.6, 0.8, 1.0, 1.15, 1.2)[j]))
        shape = ((-0.15, -0.01), (0.05, -0.01), (0.065, 0.015), (0.065, 0.045), (0.045, 0.065), (-0.13, 0.065), (-0.15, 0.045), (-0.15, -0.01))
        row_faces(m, f, [[lift(along(e, '1.0', o), up) for o, up in shape] for e in ROUND], lambda _i, j: tone(TEAK, (0.6, 0.8, 1.0, 1.1, 1.06, 1.1, 0.9)[j]))
        line = [side(1.0, w, 1)[::2] for w in (-F['draught'], -0.2, F['boot'], 1.0, 1.6, top_at(1.0))]      # the stem, its head over the rail
        line.append((line[-1][0] + 0.06, line[-1][1] + 0.22))
        rows = [[(u - 0.12, 0.07, w), (u + 0.05, 0.07, w), (u + 0.08, 0.035, w), (u + 0.08, -0.035, w), (u + 0.05, -0.07, w), (u - 0.12, -0.07, w)] for u, w in line]
        row_faces(m, f, rows, lambda i, j: tone(RAIL if i > 1 else FIT['boot'], (0.9, 1.05, 1.15, 1.05, 0.9)[j]))
        m.quad(*(f.put(p) for p in (rows[-1][0], rows[-1][5], rows[-1][3], rows[-1][2])), tone(RAIL, 1.2))
        m.quad(*(f.put(p) for p in (rows[-2][0], rows[-2][5], rows[-1][5], rows[-1][0])), tone(RAIL, 0.9))


def on_side(s, off):
    """A place on the hull's side as a sheet of paper: (u, w) to a point `off` over the planks."""
    return lambda u, w: side(2.0 * u / F['length'], w, s, off)


def bow_marks(m, f):
    """What is on the planks: the name on both bows and the stern, the portholes, the ports that let the sea off the deck, the anchor."""
    N = FIT['name']
    wide = 1.12 * N['size'] * len(N['text'])
    with m.part('trim', False):
        for s in (1, -1):
            painted_name(m, f, N['text'], (N['u'] + (wide / 2) * s, N['w']), N['size'], ACCENT, on_side(s, 0.012), -s)
        base = side(-1.0, F['deck'] + 0.3, 1)
        aft = lambda v, w: (base[0] - FIT['round'] * (1.0 - abs(v / base[1]) ** 2.4) - 0.014, v, w)
        painted_name(m, f, N['text'], (0.5 * 1.12 * N['stern'] * len(N['text']), F['deck'] + 0.20), N['stern'], ACCENT, aft, -1)
        for u in FIT['scuppers']:
            for s in (1, -1):
                on = on_side(s, 0.008)
                q = [on(u + a, F['deck'] + w) for a, w in ((-0.26, 0.10), (0.26, 0.10), (0.26, 0.21), (-0.26, 0.21))]
                m.quad(*(f.put(p) for p in (q if s < 0 else q[::-1])), DARK)
    for u in FIT['ports']:
        for s in (1, -1):
            q = np.linspace(0.0, 2 * math.pi, 13)
            rows = [[on_side(s, o)(u + r * math.cos(e), FIT['ports_at'] + r * math.sin(e)) for e in q] for r, o in ((0.0, 0.015), (0.10, 0.015), (0.11, 0.035), (0.145, 0.035), (0.155, 0.0))]
            with m.part('trim', False):
                row_faces(m, f, rows, lambda i, _j: tone(GLASS, 0.7) if i == 0 else BRASS, turned=s > 0)
    u, w = FIT['anchor']
    with m.part('iron', False):
        for s in (1, -1):                                                 # drawn up into its pipe over the rubbing strake, flat against the planks
            on = on_side(s, 0.06)
            q = np.linspace(0.0, 2 * math.pi, 13)
            row_faces(m, f, [[on_side(s, o)(u + r * math.cos(e), w + r * math.sin(e)) for e in q] for r, o in ((0.0, 0.01), (0.09, 0.02), (0.10, 0.06), (0.15, 0.06), (0.17, 0.0))], lambda i, _j: tone(DARK, 0.5) if i == 0 else BRASS, turned=s > 0)
            hose(m, f, [on(u, w + 0.02), on(u, w - 0.2), on(u, w - 0.46)], 0.036, DARK, n=6)
            hose(m, f, [on(u + dx, w - 0.46 + dz) for dx, dz in ((-0.25, 0.22), (-0.17, 0.05), (0.0, -0.03), (0.17, 0.05), (0.25, 0.22))], np.array([0.02, 0.05, 0.055, 0.05, 0.02]), DARK, n=6)


# ---------------------------------------------------------------------------------------------------- the houses
def plan_of_house(u, half, front, bow, back=0.10):
    """The outline of a house, counter-clockwise from its after port corner over starboard: corners rounded by `front` and `back`, the front bowed out by `bow`."""
    arc = lambda cu, cv, r, a, n: [(cu + r * math.cos(e), cv + r * math.sin(e)) for e in np.radians(np.linspace(a, a + 90, n))]
    line = arc(u[0] + back, -half + back, back, 180, 4) + arc(u[1] - front, -half + front, front, -90, 6)
    line += [(u[1], v) for v in np.linspace(-half + front, half - front, 9)[1:-1]] + arc(u[1] - front, half - front, front, 0, 6) + arc(u[0] + back, half - back, back, 90, 4)
    return [(a + bow * max(0.0, (a - u[1] + front) / front) * (1.0 - (v / half) ** 2), v) for a, v in line] + [line[0]]


def spread(line, by):
    """The outline `by` further out."""
    p = np.array(line[:-1])
    d = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    p = p + np.stack([d[:, 1], -d[:, 0]], 1) / np.linalg.norm(d, axis=1, keepdims=True) * by
    return [tuple(q) for q in np.r_[p, p[:1]]]


def even(line, step):
    """The outline cut into even lengths of about `step`."""
    p = np.array(line)
    far = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    at = np.linspace(0.0, far[-1], round(far[-1] / step) + 1)
    return np.stack([np.interp(at, far, p[:, 0]), np.interp(at, far, p[:, 1])], 1)


def house_wall(m, f, line, bands):
    """The wall over an outline in `bands`: (from, to, how far it stands out, its colour); a band that stands out has its upper and lower edge."""
    for a, b, out, col in bands:
        g = spread(line, out) if out else line
        row_faces(m, f, [[(*p, a), (*p, b)] for p in g], col)
        if out:
            row_faces(m, f, [[(*p, b), (*q, b)] for p, q in zip(g, line)], tone(col, 1.1))
            row_faces(m, f, [[(*q, a), (*p, a)] for p, q in zip(g, line)], tone(col, 0.6))


def house_roof(m, f, line, w, thick, col, edge, under, camber=0.05):
    """A roof over an outline: its edge, its upper face a little domed, its lower face."""
    c = np.mean(np.array(line[:-1]), axis=0)
    ring = lambda k, z: [(*(c + (np.array(p) - c) * k), z) for p in line]
    row_faces(m, f, [[(*p, w), (*p, w + thick)] for p in line], edge)
    rows = [ring(1.0, w + thick)] + [ring(k, w + thick + camber * (1 - k * k)) for k in (0.9, 0.6, 0.0)]
    row_faces(m, f, rows, col, turned=True)
    row_faces(m, f, [ring(1.0, w), ring(0.0, w)], under)


def cabin_window(m, f, at, right, wide, w, frame, bars=(), seat=False, proud=0.012):
    """A window on a wall: its pane, a rounded frame over the pane's edge, `bars` across it (parts of its width). `at` (u, v) the middle on the wall, `right` its direction as seen from outside."""
    r, half = np.array([*right, 0.0]), wide / 2
    out = np.array([-r[1], r[0], 0.0]) * -1.0
    c = np.array([*at, 0.0])
    spot = lambda x, z, o: tuple(c + r * x + out * o + (0.0, 0.0, z))
    with m.part('glass', False):
        m.quad(*(f.put(spot(x, z, proud)) for x, z in ((-half, w[0]), (half, w[0]), (half, w[1]), (-half, w[1]))), LIT if f.lit else GLASS, e=float(f.lit))
    if f.lit and seat:                                                    # the backs of two seats against the light
        with m.part('cloth', False):
            for x in (-0.5 * half, 0.45 * half):
                q = ((x - 0.17, w[0]), (x + 0.17, w[0]), (x + 0.17, w[0] + 0.24), (x + 0.11, w[0] + 0.31), (x - 0.11, w[0] + 0.31), (x - 0.17, w[0] + 0.24))
                for a, b in zip(q[1:], q[2:]):
                    m.tri(*(f.put(spot(*p, 0.017)) for p in (q[0], a, b)), SEATS)
    g, line = 0.07, []
    for cx, cz, a in ((half - g, w[0] + g, -90), (half - g, w[1] - g, 0), (-half + g, w[1] - g, 90), (-half + g, w[0] + g, 180)):
        line += [(cx + g * math.cos(e), cz + g * math.sin(e)) for e in np.radians((a, a + 45, a + 90))]
    rows = []
    for k, (x, z) in enumerate(line + line[:1]):                           # flat bar with cut edges
        mx, mz = x, z - (w[0] + w[1]) / 2
        away = np.array([(mx > 0) * 2 - 1 if abs(abs(mx) - half) < 0.03 else 0, (mz > 0) * 2 - 1 if abs(abs(mz) - (w[1] - w[0]) / 2) < 0.03 else 0], float)
        away /= max(np.linalg.norm(away), 1.0)
        rows.append([spot(*(np.array((x, z)) + away * a), o) for a, o in ((-0.035, 0.0), (-0.03, 0.035), (0.025, 0.035), (0.032, 0.0))])
    row_faces(m, f, rows, lambda _i, j: tone(frame, (0.75, 1.08, 0.9)[j]), turned=True)
    for x in bars:
        q = [spot(x * wide + a, z, 0.02) for a, z in ((-0.018, w[0]), (0.018, w[0]), (0.018, w[1]), (-0.018, w[1]))]
        m.quad(*(f.put(p) for p in q), frame)


def door(m, f, at, right, wide, w, col, frame):
    """A door in a wall, a window in its upper half, two sunk panels under it, its handle."""
    r = np.array([*right, 0.0])
    out = np.array([r[1], -r[0], 0.0])
    c = np.array([*at, 0.0])
    spot = lambda x, z, o: f.put(tuple(c + r * x + out * o + (0.0, 0.0, z)))
    flat = lambda x0, x1, z0, z1, o, tint: m.quad(spot(x0, z0, o), spot(x1, z0, o), spot(x1, z1, o), spot(x0, z1, o), tint)
    h, mid = wide / 2, w[0] + 0.52 * (w[1] - w[0])
    flat(-h, h, *w, 0.012, col)
    for a, b in ((-h, -h), (h, h)):
        timber(m, f, tuple(c + r * a + out * 0.02 + (0, 0, w[0])), tuple(c + r * a + out * 0.021 + (0, 0, w[0])), 0.08, w[1] - w[0], frame)
    timber(m, f, tuple(c - r * (h + 0.04) + out * 0.03 + (0, 0, w[1])), tuple(c + r * (h + 0.04) + out * 0.03 + (0, 0, w[1])), 0.07, 0.08, frame)
    flat(-0.68 * h, 0.68 * h, w[0] + 0.15, mid - 0.12, 0.016, tone(col, 0.82))
    cabin_window(m, f, at, right, 1.25 * h, (mid, w[1] - 0.18), frame, proud=0.022)
    with m.part('iron', False):
        round_pole(m, f, tuple(c + r * 0.74 * h + out * 0.05 + (0, 0, mid - 0.16)), tuple(c + r * 0.74 * h + out * 0.05 + (0, 0, mid - 0.02)), 0.018, 0.018, BRASS)


def hoop(m, f, c, a, b, r, thick, col, n=16, k=6):
    """A ring round `c` in the plane of the directions a, b."""
    c, a, b = (np.asarray(x, float) for x in (c, a, b))
    out = np.cross(a, b)
    rows = []
    for e in np.linspace(0.0, 2 * math.pi, n + 1):
        d = a * math.cos(e) + b * math.sin(e)
        rows.append([tuple(c + d * (r + thick * math.cos(g)) + out * thick * math.sin(g)) for g in np.linspace(0.0, 2 * math.pi, k + 1)])
    row_faces(m, f, rows, col)


def buoy(m, f, c, a):
    """A life ring, its plane upright along the direction `a`."""
    with m.part('cloth', False):
        hoop(m, f, c, (*a, 0.0), (0.0, 0.0, 1.0), 0.27, 0.06, lambda i, _j: FIT['buoy'] if i % 4 > 0 else (0.96, 0.95, 0.90))


def hand_rail(m, f, line, foot, cap=True):
    """A rail along the points (u, v): posts, two rods, and a handrail of wood on them."""
    high = FIT['rail_high']
    for a, b in zip(line, line[1:]):
        n = max(1, round(math.dist(a, b) / 1.25))
        with m.part('trim', False):
            for k in range(n + (b is line[-1])):
                p = tuple(np.array(a) + (np.array(b) - a) * k / n)
                round_pole(m, f, (*p, foot), (*p, foot + high), 0.028, 0.024, WHITE, n=6, cap=False)
            for h in (0.34, 0.68):
                round_pole(m, f, (*a, foot + h * high), (*b, foot + h * high), 0.016, 0.016, WHITE, n=5, cap=False)
    with m.part('wood', False):
        hose(m, f, [(*p, foot + high) for p in line], 0.036, TEAK, n=8)


def houses(m, f):
    """The saloon on the deck, its roof that is the open deck, the wheelhouse of varnished boards on it."""
    s, h, deck = F['saloon'], F['wheelhouse'], F['deck']
    roof = deck + s['h']
    top = roof + F['roof']
    line = plan_of_house(s['u'], s['half'], 0.45, FIT['bow_front'])
    with m.part('trim', False):
        house_wall(m, f, line, ((deck, deck + 0.82, 0.0, FIT['cream']), (deck + 0.82, roof, 0.0, WHITE)))
        for u in np.arange(s['u'][0] + 0.3, s['u'][1] - 0.5, 0.27):        # the joints of the boards under the windows
            for v in (1, -1):
                q = [(u + a, v * (s['half'] + 0.004), w) for a, w in ((-0.008, deck + 0.1), (0.008, deck + 0.1), (0.008, deck + 0.80), (-0.008, deck + 0.80))]
                m.quad(*(f.put(p) for p in (q if v < 0 else q[::-1])), tone(FIT['cream'], 0.7))
        over = plan_of_house((s['aft'], s['u'][1] + 0.30), s['half'] + 0.45, 0.6, FIT['bow_front'], 0.35)
        house_roof(m, f, over, roof, F['roof'], tone(WHITE, 0.95), WHITE, tone(WHITE, 0.86), camber=0.0)
        house_wall(m, f, over, ((roof, roof + 0.07, 0.03, ACCENT),))
        for v in (1, -1):                                                 # the posts under the after end of the open deck
            round_pole(m, f, (s['aft'] + 0.2, v * (s['half'] + 0.25), deck), (s['aft'] + 0.2, v * (s['half'] + 0.25), roof), 0.055, 0.045, WHITE, n=8, cap=False)
    with m.part('wood', False):
        house_wall(m, f, line, ((deck, deck + 0.09, 0.03, RAIL), (deck + 0.80, deck + 0.87, 0.035, TEAK), (deck + 1.93, deck + 1.99, 0.03, TEAK)))
        n = 18
        for k in range(n):                                                # the open deck
            a, b = ((k + e) / n * 2 - 1 for e in (0.03, 0.97))
            v = s['half'] + 0.30
            q = ((s['aft'] + 0.15, a * v), (s['u'][1] - 0.1, a * v), (s['u'][1] - 0.1, b * v), (s['aft'] + 0.15, b * v))
            m.quad(*(f.put((*p, top + 0.012)) for p in q), tone(FIT['deck'], (1.0, 0.93, 1.04, 0.97)[k % 4]))
    step = (s['u'][1] - 0.45 - s['u'][0] - 0.15) / s['windows']
    for k in range(s['windows']):
        u = s['u'][0] + 0.15 + (k + 0.5) * step
        for v in (1, -1):
            cabin_window(m, f, (u, v * s['half']), (-v, 0.0), 0.80 * step, (deck + 0.96, deck + 1.84), TEAK, (0.0,), seat=True)
    facing(m, f, s, (-1.0, 0.0, 1.0), 0.78, (deck + 0.96, deck + 1.80), TEAK)
    with m.part('trim', False):
        door(m, f, (s['u'][0], FIT['door']), (0.0, -1.0), 0.8, (deck + 0.06, deck + 1.98), ACCENT, TEAK)
        cabin_window(m, f, (s['u'][0], -FIT['door']), (0.0, -1.0), 0.8, (deck + 0.96, deck + 1.84), TEAK)
    # the wheelhouse
    line, end = plan_of_house(h['u'], h['half'], 0.4, FIT['bow_front'] * 0.8), top + h['h']
    with m.part('wood', False):
        boards = even(line, 0.16)                                         # upright boards, each its own piece with its own tone
        for k, (p, q) in enumerate(zip(boards, boards[1:])):
            col = tone(FIT['varnish'], (1.0, 0.94, 1.05, 0.97, 1.02)[k % 5])
            d = np.subtract(q, p) * 0.05
            row_faces(m, f, [[(*p, top), (*p, end)], [(*(q - d), top), (*(q - d), end)]], col)
            row_faces(m, f, [[(*(q - d), top), (*(q - d), end)], [(*q, top), (*q, end)]], tone(FIT['varnish'], 0.6))
        house_wall(m, f, line, ((top, top + 0.10, 0.03, RAIL), (top + 0.84, top + 0.90, 0.035, RAIL)))
    with m.part('trim', False):
        over = plan_of_house((h['u'][0] - 0.3, h['u'][1] + 0.40), h['half'] + 0.25, 0.6, FIT['bow_front'], 0.3)
        house_roof(m, f, over, end, F['roof'], WHITE, WHITE, tone(WHITE, 0.84), camber=0.10)
        house_wall(m, f, over, ((end, end + 0.07, 0.03, ACCENT),))
        for v in (1, -1):
            door(m, f, (h['u'][0] + 0.62, v * h['half']), (-v, 0.0), 0.66, (top + 0.06, top + 1.92), tone(FIT['varnish'], 1.12), WHITE)
            cabin_window(m, f, (h['u'][0] + 1.85, v * h['half']), (-v, 0.0), 1.15, (top + 0.98, top + 1.80), WHITE, (0.0,))
        cabin_window(m, f, (h['u'][0], 0.0), (0.0, -1.0), 0.9, (top + 1.0, top + 1.75), WHITE)
    with m.part('trim', False):
        facing(m, f, h, (-0.72, 0.0, 0.72), 0.62, (top + 0.98, top + 1.80), WHITE)


def facing(m, f, house, places, wide, w, frame):
    """Windows in the bowed front of a house, each square to the wall where it stands."""
    bow = FIT['bow_front'] * (1.0 if house is F['saloon'] else 0.8)
    for v in places:
        lean = -2.0 * bow * v / house['half'] ** 2
        d = np.array([lean, 1.0]) / math.hypot(lean, 1.0)
        cabin_window(m, f, (house['u'][1] + bow * (1.0 - (v / house['half']) ** 2), v), tuple(d), wide, w, frame)


# ---------------------------------------------------------------------------------------------------- what stands on her
def oval_drum(m, f, rows, col, n=20):
    """A thing of ovals one over the other: (u, v, w, half length, half width, tone)."""
    q = np.linspace(0.0, 2 * math.pi, n + 1)
    row_faces(m, f, [[(u + a * math.cos(e), v + b * math.sin(e), w) for e in q] for u, v, w, a, b, _t in rows], lambda i, _j: rows[i + 1][5] if isinstance(rows[i + 1][5], tuple) else tone(col, rows[i + 1][5]), turned=True)


def funnel(m, f, foot):
    """The funnel, leaning aft, with its band, its rim, the steam pipe and the wires that hold it; the ventilators beside it."""
    u, r, high = F['funnel']
    a, b, lean = 1.15 * r, 0.82 * r, FIT['lean']
    at = lambda k, g=1.0, c=1.0: (u - lean * k, 0.0, foot + high * k, a * g * (1 - 0.06 * k), b * g * (1 - 0.06 * k), c)
    cream = tone(WHITE, 0.98)
    with m.part('trim', False):
        oval_drum(m, f, [at(0.0, 1.25), at(0.10, 1.25, 0.9), at(0.10, 1.0, 1.15), at(0.50), at(0.50, 1.02, cream), at(0.68, 1.02, cream), at(0.68, 1.0), at(0.80), at(0.80, 1.0, DARK), at(1.0, 1.0, DARK), at(1.0, 1.07, DARK), at(1.04, 1.07, DARK),
                     at(1.04, 0.86, tone(DARK, 1.3)), at(0.9, 0.84, (0.05, 0.05, 0.06)), at(0.9, 0.0, (0.05, 0.05, 0.06))], ACCENT)
    with m.part('iron', False):
        pipe = u + a + 0.06
        hose(m, f, [(pipe, 0.0, foot), (pipe - 0.5 * lean, 0.0, foot + 0.5 * high), (pipe - 1.08 * lean, 0.0, foot + 1.08 * high)], 0.04, BRASS, n=8)
        for e in (45, 135, 225, 315):
            c, s = math.cos(math.radians(e)), math.sin(math.radians(e))
            round_pole(m, f, (u - 0.8 * lean + a * c, b * s, foot + 0.8 * high), (u + 1.5 * c, 1.7 * s, foot), 0.009, 0.009, DARK, n=3, cap=False)
    for cu, cv in FIT['vents']:
        with m.part('trim', False):
            hose(m, f, [(cu, cv, foot), (cu, cv, foot + 0.62), (cu + 0.03, cv, foot + 0.80), (cu + 0.12, cv, foot + 0.92), (cu + 0.27, cv, foot + 0.96)], np.array([0.11, 0.11, 0.13, 0.18, 0.23]), WHITE, n=12)
            q = np.linspace(0.0, 2 * math.pi, 13)
            row_faces(m, f, [[(cu + x, cv + r_ * math.cos(e), foot + 0.96 + r_ * math.sin(e)) for e in q] for x, r_ in ((0.272, 0.205), (0.272, 0.18), (0.16, 0.13), (0.14, 0.0))], lambda i, _j: WHITE if i == 0 else (0.72, 0.28, 0.18), turned=True)


def ship_mast(m, f, over):
    """The mast behind the wheelhouse roof's middle, its yard, its lamp, the stays; the staff at the stern with the line's flag; the lamp and the horn before it."""
    u, high = F['wheelhouse']['u'][0] + 0.5, F['mast']
    head = (u - 0.18, 0.0, over + high)
    with m.part('wood', False):
        round_pole(m, f, (u, 0.0, over), head, 0.065, 0.035, TEAK, n=8)
        round_pole(m, f, (u - 0.12, -0.85, over + 0.66 * high), (u - 0.12, 0.85, over + 0.66 * high), 0.03, 0.03, TEAK, n=6)
        round_pole(m, f, (-10.75, 0.0, F['deck'] + 0.75), (-11.35, 0.0, F['deck'] + 2.6), 0.032, 0.022, TEAK, n=6)
    with m.part('cloth', False):
        bow = (F['length'] / 2 - 0.25, 0.0, top_at(1.0) + 0.05)
        for a, b in ((head, bow), (head, (F['funnel'][0] - FIT['lean'], 0.0, over - F['wheelhouse']['h'] - F['roof'] + 1.03 * F['funnel'][2])), *(((u - 0.12, v * 0.85, over + 0.66 * high), (u, v * 1.4, over + 0.05)) for v in (1, -1)), *((head, (u - 0.12, v * 0.85, over + 0.66 * high)) for v in (1, -1))):
            round_pole(m, f, a, b, 0.010, 0.010, tone(HEMP, 0.6), n=3, cap=False)
        staff = lambda k, x, lap: (-10.75 - 0.6 * k - x, lap * math.sin(7.0 * x + 1.5 * k) * min(x * 2, 1.0), F['deck'] + 0.75 + 1.85 * k - 0.28 * x * x - 0.05 * math.sin(7.0 * x))
        first = len(m.V)
        xs, ks = np.linspace(0.03, 1.0, 15), (0.62, 0.70, 0.79, 0.88, 0.96)
        free = {f.at(*staff(k, x, 0.17)): float(x) for k in ks for x in xs}       # how far each point is from the staff
        aft = np.subtract(f.at(-1.0, 0.0, 0.0), f.at(0.0, 0.0, 0.0))
        with m.hung(PENNANT, aft, free.__getitem__, own=f.at(-10.75, 0.0, 0.0)):
            row_faces(m, f, [[staff(k, x, 0.17) for x in xs] for k in ks], lambda i, _j: (ACCENT, WHITE)[i // 2])      # the flag: two stripes
            for (a, b, c), col in list(zip(m.V[first:], m.C[first:])):    # and its other side, on the same triangles: two sheets a little apart cut through each other in the folds
                m.tri(a, c, b, col)
    front = F['wheelhouse']['u'][1]
    with m.part('iron', False):
        round_pole(m, f, (front - 0.1, 0.0, over), (front - 0.1, 0.0, over + 0.28), 0.03, 0.03, DARK, n=6)
        round_pole(m, f, (front - 0.22, 0.0, over + 0.40), (front + 0.06, 0.0, over + 0.42), 0.13, 0.17, tone(WHITE, 0.8), n=12)
        round_pole(m, f, (front - 0.5, -0.6, over + 0.16), (front + 0.1, -0.6, over + 0.18), 0.03, 0.09, BRASS, n=10)
    lamp = LIT if f.lit else (0.92, 0.90, 0.80)
    with m.part('trim', False):
        f.box(m, (head[0] + 0.03, head[0] + 0.17), (-0.07, 0.07), (head[2] - 0.38, head[2] - 0.20), lamp, e=float(f.lit))
        for v, col in ((1, (0.80, 0.16, 0.14)), (-1, (0.12, 0.55, 0.32))):  # the side lights in their boxes: red to port, green to starboard
            y = F['wheelhouse']['half'] + 0.27
            f.box(m, (2.6, 3.4), (v * y - 0.02, v * y + 0.02), (over - 0.12, over + 0.16), tone(col, 0.55))
            f.box(m, (3.0, 3.16), (min(v * (y + 0.03), v * (y + 0.17)), max(v * (y + 0.03), v * (y + 0.17))), (over - 0.06, over + 0.12), col, e=float(f.lit))


def open_deck(m, f, top):
    """The deck on the saloon's roof: its rails, the benches under an awning, the chests of the life jackets, the ladder down to the after deck."""
    s, A = F['saloon'], FIT['awning']
    edge, aft = s['half'] + 0.32, s['aft'] + 0.12
    gap = 0.36
    for v in (1, -1):
        hand_rail(m, f, [(F['wheelhouse']['u'][0] + 0.2, v * edge), (aft + 0.3, v * edge), (aft + 0.09, v * (edge - 0.09)), (aft, v * (edge - 0.3)), (aft, v * gap)], top)
        for u in FIT['buoys']:
            buoy(m, f, (u, v * (edge + 0.09), top + 0.52), (1.0, 0.0))
        with m.part('trim', False):                                       # a chest
            u = FIT['chest']
            f.box(m, (u - 0.55, u + 0.55), (min(v * 1.45, v * 2.0), max(v * 1.45, v * 2.0)), (top, top + 0.42), WHITE)
        with m.part('wood', False):
            f.box(m, (u - 0.59, u + 0.59), (min(v * 1.41, v * 2.04), max(v * 1.41, v * 2.04)), (top + 0.42, top + 0.47), TEAK)
    for u in F['benches']:
        for v in (-1.0, 1.0):
            with m.part('wood', False):
                for k, (x, z) in enumerate(((0.20, 0.42), (0.07, 0.42), (-0.06, 0.42))):
                    f.box(m, (u + x - 0.055, u + x + 0.055), (v - 0.8, v + 0.8), (top + z, top + z + 0.035), tone(BENCH, (1.0, 0.94, 1.05)[k]))
                for k, z in enumerate((0.60, 0.74, 0.88)):
                    x = -0.17 - 0.06 * k
                    f.box(m, (u + x - 0.02, u + x + 0.02), (v - 0.8, v + 0.8), (top + z, top + z + 0.105), tone(BENCH, (1.0, 0.94, 1.05)[k]))
            with m.part('iron', False):
                for y in (v - 0.62, v + 0.62):
                    round_pole(m, f, (u + 0.2, y, top), (u + 0.16, y, top + 0.42), 0.02, 0.02, DARK, cap=False)
                    hose(m, f, [(u - 0.12, y, top), (u - 0.12, y, top + 0.42), (u - 0.31, y, top + 0.97)], 0.02, DARK, n=5)
    u0, u1 = A['u']
    n, v = A['stripes'], A['half']
    cross = np.linspace(-1.0, 1.0, 9)
    roof = lambda q: top + A['w'] + A['rise'] * (1.0 - q * q)
    colour = lambda i, _j: (ACCENT, tone(WHITE, 0.99))[i % 2]
    with m.part('cloth', False):
        us = np.linspace(u0, u1, n + 1)
        row_faces(m, f, [[(u, v * q, roof(q)) for q in cross] for u in us], colour)
        row_faces(m, f, [[(u, v * q, roof(q) - 0.015) for q in cross] for u in us], lambda i, j: tone(colour(i, j), 0.75), turned=True)
        for y in (v, -v):                                                 # its hem in tongues, a stripe each
            ends, out = (f.at(u0, y, roof(1.0)), f.at(u1, y, roof(1.0))), np.subtract(f.at(0.0, np.sign(y), 0.0), f.at(0.0, 0.0, 0.0))
            with m.hung(BACKED, out, sewn(*ends), own=ends[0]):           # (its posts stand behind it)
                for i, (a, b) in enumerate(zip(us, us[1:])):
                    for back in (False, True):
                        o = 0.006 if back else 0.0
                        q = np.linspace(0.0, 1.0, 6)
                        hem = [[(a + (b - a) * k, y - o * np.sign(y), roof(1.0)) for k in q], [(a + (b - a) * k, y - o * np.sign(y), roof(1.0) - 0.10 - 0.11 * math.sin(math.pi * k) ** 0.6) for k in q]]
                        row_faces(m, f, hem, colour(i, 0) if not back else tone(colour(i, 0), 0.75), turned=(y > 0) != back)
    with m.part('trim', False):
        for y in (v - 0.03, -v + 0.03):
            round_pole(m, f, (u0, y, roof(1.0) - 0.03), (u1, y, roof(1.0) - 0.03), 0.022, 0.022, WHITE, cap=False)
            for u in np.linspace(u0 + 0.05, u1 - 0.05, A['posts']):
                round_pole(m, f, (u, y, top), (u, y, roof(1.0)), 0.028, 0.024, WHITE, n=6, cap=False)
    with m.part('wood', False):                                           # the ladder
        foot, head = np.array([s['aft'] - 0.85, 0.0, F['deck']]), np.array([s['aft'] + 0.02, 0.0, top])
        for y in (0.34, -0.34):
            timber(m, f, tuple(foot + (0, y, 0)), tuple(head + (0, y, -0.1)), 0.05, 0.14, TEAK)
        for k in range(1, 9):
            p = foot + (head - foot) * k / 9
            f.box(m, (p[0] - 0.11, p[0] + 0.11), (-0.34, 0.34), (p[2] + 0.02, p[2] + 0.055), tone(TEAK, 1.1))
    with m.part('trim', False):
        for y in (0.36, -0.36):                                           # its handrails, on posts from the strings and as steep as they are, up to the rail of the deck
            low, high, up = foot + (head - foot) * 0.14 + (0, y, 0), foot + (head - foot) * 0.9 + (0, y, 0), np.array([0.0, 0.0, 0.72])
            for p in (low, high):
                round_pole(m, f, tuple(p), tuple(p + up), 0.02, 0.02, WHITE, n=6, cap=False)
            hose(m, f, [tuple(low + up - (0.10, 0, 0.03)), tuple(low + up), tuple(high + up), (aft, y, top + FIT['rail_high'])], 0.026, WHITE, n=6)


def bitts(m, f, u, v, turn=True):
    """Two posts of iron with a rope laid round them."""
    deck = F['deck']
    with m.part('iron', False):
        f.box(m, (u - 0.32, u + 0.32), (v - 0.16, v + 0.16), (deck, deck + 0.05), DARK)
        for x in (-0.17, 0.17):
            oval_drum(m, f, [(u + x, v, deck + w, r, r, 1.0) for w, r in ((0.04, 0.09), (0.36, 0.09), (0.40, 0.12), (0.46, 0.12), (0.48, 0.10), (0.48, 0.0))], tone(DARK, 1.2), n=10)
    if turn:
        with m.part('cloth', False):
            q = np.linspace(0.0, 2 * math.pi, 17)[:-1]
            for w in (0.14, 0.20, 0.26):
                hose(m, f, [(u + 0.30 * math.cos(e), v + 0.125 * math.sin(e), deck + w) for e in q], 0.03, tone(HEMP, 1.15), n=4, shut=True)


def fender(m, f, u):
    """An old tyre on a rope from the rail, on the side toward the mole."""
    t = 2 * u / F['length']
    r, thick, w = 0.27, 0.085, 0.72
    face = side(t, w, 1)[1] + thick + 0.03
    with m.part('iron', False):
        hoop(m, f, (u, face, w), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), r, thick, (0.17, 0.17, 0.18), n=14, k=7)
    clear, rail_ = thick + 0.015, side(t, top_at(t), 1)[1]
    with m.part('cloth', False):
        for x in (-0.03, 0.03):
            hose(m, f, [(u + x, face + clear * math.cos(q), w + r + clear * math.sin(q)) for q in np.radians((-120, -80, -40, 0, 35, 70))] +
                 [(u + x, rail_ + 0.10, F['deck'] + 0.12), (u + x, rail_ + 0.09, top_at(t) + 0.04), (u + x, rail_ + 0.04, top_at(t) + 0.085), (u + x, rail_ - 0.14, top_at(t) + 0.085), (u + x, rail_ - 0.175, top_at(t) - 0.15)], 0.018, HEMP, n=5)


def gear(m, f):
    """What a deck needs to come alongside: the windlass, the hatch and the bitts of the foredeck, the coils, the bitts, a bench and the freight of the after deck, the fenders."""
    deck = F['deck']
    u, v = FIT['hatch']
    with m.part('trim', False):
        f.box(m, (u - 0.75, u + 0.75), (v - 0.7, v + 0.7), (deck, deck + 0.30), tone(WHITE, 0.96))
    with m.part('wood', False):
        for k in range(6):
            y = v - 0.78 + 0.26 * k
            f.box(m, (u - 0.82, u + 0.82), (y + 0.008, y + 0.252), (deck + 0.30, deck + 0.36), tone(TEAK, (1.1, 1.0, 1.15)[k % 3]))
        u = FIT['windlass']
        for y in (-0.42, 0.42):
            f.box(m, (u - 0.13, u + 0.13), (y - 0.05, y + 0.05), (deck, deck + 0.62), RAIL)
    with m.part('iron', False):
        for a, b, r0, r1 in ((-0.70, -0.47, 0.15, 0.10), (-0.36, 0.0, 0.17, 0.10), (0.0, 0.36, 0.10, 0.17), (0.47, 0.70, 0.10, 0.15)):
            round_pole(m, f, (u, a, deck + 0.42), (u, b, deck + 0.42), r0, r1, tone(DARK, 1.15), n=12)
        hose(m, f, [(u + 0.10, 0.0, deck + 0.56), (u + 0.5, 0.0, deck + 0.30), (u + 0.9, 0.06, deck + 0.05), (u + 1.3, 0.08, deck + 0.04)], 0.035, DARK, n=5)
    for (bu, bv), _post in LAST['lines']:
        for y in (bv, -bv) if bv > 1.0 else (0.0,):
            bitts(m, f, bu, y)
    for cu, cv, r in FIT['coils']:
        rope_mat(m, f, (cu, cv, deck + 0.004), r, 5, tone(HEMP, 1.2))
        rope_mat(m, f, (cu + 0.02, cv + 0.01, deck + 0.034), 0.86 * r, 4, tone(HEMP, 1.1))
    with m.part('wood', False):
        for k, (cu, cv, lu, lv, h, turn) in enumerate(FIT['freight']):    # chests and crates for the island
            ca, sa = math.cos(turn), math.sin(turn)
            p = lambda x, y, z: (cu + x * ca - y * sa, cv + x * sa + y * ca, deck + z)
            rows = max(2, round(h / 0.17))
            for e in range(rows):
                z, high = h * e / rows, h / rows - 0.012
                for a, b in (((-lu, -lv), (lu, -lv)), ((lu, -lv), (lu, lv)), ((lu, lv), (-lu, lv)), ((-lu, lv), (-lu, -lv))):
                    timber(m, f, p(*a, z), p(*b, z), 0.03, high, tone(FIT['crate'], (1.0, 0.92, 1.06)[(e + k) % 3]))
            for e in range(4):
                y = -lv + (e + 0.5) * lv / 2
                timber(m, f, p(-lu - 0.02, y, h - 0.02), p(lu + 0.02, y, h - 0.02), lv / 2 - 0.012, 0.03, tone(FIT['crate'], (1.12, 1.0, 1.06, 0.98)[e]))
        s = F['saloon']
        f.box(m, (s['aft'] + 0.5, s['u'][0] - 0.35), (-2.27, -1.83), (deck + 0.42, deck + 0.46), tone(BENCH, 0.95))      # a bench on the after deck, under the deck above
    with m.part('trim', False):
        for u in (s['aft'] + 0.7, s['u'][0] - 0.6):
            f.box(m, (u - 0.04, u + 0.04), (-2.22, -1.88), (deck, deck + 0.42), WHITE)
    buoy(m, f, (s['u'][0] - 0.07, 0.0, deck + 1.45), (0.0, 1.0))
    if f.lit:
        with m.part('trim', False):                                       # the lamp over the after deck
            f.box(m, (s['u'][0] - 0.9, s['u'][0] - 0.72), (-0.09, 0.09), (deck + s['h'] - 0.14, deck + s['h'] - 0.01), LIT, e=1.0)
    for u in F['fenders']:
        fender(m, f, u)


def wash(mesh, f):
    """The wash behind the stern. The sea draws its foam where the water is shallow (docs/DESIGN.md 6.6), so this is a sheet just under the
    water that the sea itself breaks over; nothing lies on it. It slopes down to `edge`, where the foam ends, and from there falls to `deep`, out of sight, over `fall` metres.
    Along the hull the sea draws its line of foam by itself; a sheet there for a bow wave lay on it in folds like cloth."""
    W = F['wash']
    with mesh.part('trim', False):
        for s in (1.0, -1.0):
            lines = [[f.at(u, 0.0, w), f.at(u, s * out, W['edge']), f.at(u, s * (out + W['fall']), W['deep'])] for u, out, w in W['stern']]
            for a, b in zip(lines, lines[1:]):
                for k in (0, 1):
                    pts = [a[k], a[k + 1], b[k + 1], b[k]]
                    mesh.quad(*(pts if s > 0 else pts[::-1]), BED)


def ship(mesh, f):
    """The ferry at `f`: what is drawn, and as colliders the hull up to its rail and the two houses."""
    top = F['deck'] + F['saloon']['h'] + F['roof']
    hull(mesh, f)
    bow_marks(mesh, f)
    houses(mesh, f)
    funnel(mesh, f, top)
    ship_mast(mesh, f, top + F['wheelhouse']['h'] + F['roof'])
    open_deck(mesh, f, top)
    gear(mesh, f)
    s, h = F['saloon'], F['wheelhouse']
    with mesh.collider():
        mesh.prism(deck_outline(f), spec.WATER_Z - F['draught'], spec.WATER_Z + F['deck'] + F['bulwark'], WHITE)
        top = F['deck'] + s['h'] + F['roof']
        f.box(mesh, (s['aft'], s['u'][1]), (-s['half'], s['half']), (F['deck'], top), WHITE)
        f.box(mesh, h['u'], (-h['half'], h['half']), (top, top + h['h'] + F['roof']), WHITE)


def day_ferry():
    """The ferry of noon, under way, as a Mesh of its own."""
    mesh = Mesh()
    ship(mesh, Berth(F['c'], F['heading']))
    return mesh


def day_wash():
    mesh = Mesh()
    wash(mesh, Berth(F['c'], F['heading']))
    return mesh


def mooring(mesh, f, bitt, post):
    """A mooring line of the ship: from the bitts at (u, v) on her deck over the rail to a bollard on the mole, which stops the body."""
    u, v = bitt
    end, over = f.at(u, v, F['deck'] + 0.42), f.at(u, half_beam(2 * u / F['length']), top_at(2 * u / F['length']) + 0.09)
    top = (*post, spec.MOLE_TOP + 0.34)
    way = [end, over] + [tuple(a + (b - a) * k / 8 - (0.9 * (k / 8) * (1 - k / 8) if i == 2 else 0.0) for i, (a, b) in enumerate(zip(over, top))) for k in range(1, 9)]
    with mesh.part('cloth', False):
        mesh.line(way, 0.03, HEMP)
        mesh.cyl(post, 0.21, 0.21, spec.MOLE_TOP + 0.27, spec.MOLE_TOP + 0.38, HEMP, n=12)            # its turns
    with mesh.part('iron', False):
        bollard(mesh, *post, spec.MOLE_TOP, DARK)
    with mesh.collider():
        mesh.box((*post, spec.MOLE_TOP + 0.28), (0.4, 0.4, 0.56), 0.0, DARK)


def rope_across(mesh, c, ang, width, z):
    """A rope between two posts across a way that is shut, and the wall in it that stops the body: she has come ashore, and nobody goes back aboard."""
    d = (0.5 * width * math.cos(ang), 0.5 * width * math.sin(ang))
    a, b = ((c[0] - d[0], c[1] - d[1]), (c[0] + d[0], c[1] + d[1]))
    with mesh.part('wood', False):
        for p in (a, b):
            mesh.tube((*p, z), (*p, z + 1.0), 0.05, 0.045, BENCH, n=6)
    with mesh.part('trim', False):
        points = [(a[0] + (b[0] - a[0]) * k / 6, a[1] + (b[1] - a[1]) * k / 6, z + 0.9 - 0.16 * math.sin(math.pi * k / 6)) for k in range(7)]
        mesh.line(points, 0.025, ACCENT)
    with mesh.collider():
        mesh.box((*c, z + 0.6), (width + 0.1, 0.12, 1.2), ang, WHITE)


def last_ferry():
    """The ferry of the festival night: made fast at the mole with her rooms lit, and the way her passengers took to the pier, roped off at its two ends."""
    mesh, f = Mesh(), Berth(LAST['c'], LAST['heading'], lit=True)
    ship(mesh, f)
    deck, rail = F['deck'], F['deck'] + F['bulwark']
    b = LAST['brow']
    half = half_beam(2 * b['u'] / F['length'])
    with mesh.part('wood', False):                                     # the step on the after deck, up to the rail
        f.box(mesh, (b['u'] - 0.5, b['u'] + 0.5), (half - 0.85, half - 0.2), (deck, deck + 0.5 * F['bulwark']), BENCH)
        for u in (b['u'] - 0.62, b['u'] + 0.62):                       # the two posts of the way aboard, on the rail
            f.box(mesh, (u - 0.05, u + 0.05), (half - 0.11, half - 0.01), (deck, rail + 1.05), TEAK)
    foot, head = f.at(b['u'], half + b['run'], 0.0)[:2], f.at(b['u'], half - 0.15, 0.0)[:2]
    gangway(mesh, dict(a=head, b=foot, width=b['width']), spec.WATER_Z + rail + 0.14, spec.MOLE_TOP + 0.05, piles=False)
    for bitt, post in LAST['lines']:
        mooring(mesh, f, bitt, post)
    w = LAST['gangway']
    gangway(mesh, w, spec.QUAY_Z + 0.05, spec.MOLE_TOP + 0.05, piles=False)
    for c, z in ((w['a'], spec.QUAY_Z), (w['b'], spec.MOLE_TOP)):
        rope_across(mesh, c, 0.0, w['width'], z)
    with mesh.collider():                                              # nobody walks on the brow: it leads to a deck without a floor
        f.box(mesh, (b['u'] - 0.5 * b['width'], b['u'] + 0.5 * b['width']), (half, half + b['run']), (0.0, rail + 1.0), WHITE)
    return mesh
