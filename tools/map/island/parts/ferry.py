"""The ferry (docs/DESIGN.md 5.1): a small island ferry, one ship in two places. The sea gate is shut and the mole closes the rest of the harbour, so she stays outside
and her passengers walk in over the mole. At noon she comes alongside its outer side (`day_ferry`); in the festival night she lies there behind the end of the pier, her
lamps lit, with a brow to the mole and a gangway from it to the pier, the way Nagi has just come (`last_ferry`). The triangles of each carry the mask of that
one prop state (town/__init__.py), so the game draws and collides with each in its state only.

Everything of the ship is placed in its own frame: u along it toward the bow, v to port, w over the water (`Berth.at`); its numbers are spec.DAY_FERRY's.
The hull is lofted as the boats of the basin are (boats.py): sections along its length, each a few points from the keel up to the top of the bulwark.
"""
import math

from .. import spec
from ..mesh import P, Mesh
from .blocks import bollard, tone
from .boats import HEMP
from .harbour import gangway

F, LAST = spec.DAY_FERRY, spec.LAST_FERRY
WHITE, ACCENT = F['white'], F['accent']
DARK = (0.16, 0.17, 0.20)
DECK = (0.66, 0.62, 0.54)
GLASS = tone(P['glass'], 0.6)
LIT = (1.0, 0.80, 0.48)                # the glass of a lit room
BENCH = tone(P['wood'], 1.4)
BED = (0.16, 0.40, 0.52)               # the sheets of the wash: the sea's own colour, so that its foam alone is seen
STATIONS = (-1.0, -0.9, -0.6, -0.2, 0.2, 0.4, 0.55, 0.68, 0.79, 0.88, 0.95, 1.0)      # along the half length, closer where the bow narrows


class Berth:
    """Where the ferry lies: the middle of its waterline, its heading (degrees from east toward north), and whether its rooms are lit."""

    def __init__(self, c, heading, lit=False):
        self.c, self.lit = c, lit
        self.ang = math.radians(heading)
        self.ca, self.sa = math.cos(self.ang), math.sin(self.ang)

    def at(self, u, v, w):
        x, y = self.c
        return (x + u * self.ca - v * self.sa, y + u * self.sa + v * self.ca, spec.WATER_Z + w)

    def box(self, mesh, u, v, w, col, top=None, e=0.0):
        """A box from u[0] to u[1], v[0] to v[1], w[0] to w[1]."""
        c = self.at(sum(u) / 2, sum(v) / 2, sum(w) / 2)
        mesh.box(c, (u[1] - u[0], v[1] - v[0], w[1] - w[0]), self.ang, col, top, e)

    def pane(self, mesh, u, v, w):
        """A window: dark glass, or the lamplight of the room behind it."""
        self.box(mesh, u, v, w, LIT if self.lit else GLASS, e=float(self.lit))

    def rod(self, mesh, a, b, r, col, n=4):
        mesh.tube(self.at(*a), self.at(*b), r, r, col, n=n, cap=False)


def half_beam(t):
    """Half the beam of the deck at t (-1 the stern, 1 the bow): full to a quarter of the way forward, then round to the stem; a little narrower at the stern."""
    return F['beam'] / 2 * (1.0 - max((t - 0.25) / 0.75, 0.0) ** 2.2) * (1.0 - 0.10 * max(-t, 0.0) ** 3)


def section(t):
    """The points (u, half width, w) of the hull at t from the keel up: the foot, the top of the boot, under the stripe, the deck's edge, the top of the bulwark.
    The stem is one straight line that leans forward, so a low point of the bow lies behind a high one."""
    half, bow = half_beam(t), max(t, 0.0) ** 4
    top = F['deck'] + F['bulwark'] + F['sheer'] * max(t, 0.0) ** 2
    levels = ((-F['draught'], 0.88 - 0.14 * bow), (F['boot'], 0.94 - 0.14 * bow), (F['deck'] - F['stripe'], 0.99 - 0.05 * bow), (F['deck'], 1.0), (top, 1.0))
    return [(t * F['length'] / 2 - F['rake'] * bow * (top - w) / (top + F['draught']), half * k, w) for w, k in levels]


def deck_outline(f):
    """The outline of the deck on the island's plane, counter-clockwise: what stops the body."""
    side = [(t * F['length'] / 2, half_beam(t)) for t in STATIONS]
    return [f.at(u, -v, 0.0)[:2] for u, v in side] + [f.at(u, v, 0.0)[:2] for u, v in reversed(side[:-1])]


def hull(mesh, f):
    """The outside, the deck inside the bulwark, the bulwark's inner face and its rail."""
    rows = [section(t) for t in STATIONS]
    colours = (tone(ACCENT, 0.75), WHITE, ACCENT, WHITE)                # the boot, the side, the stripe under the deck's edge, the bulwark
    inner = [[(u, v - min(0.12, 0.35 * v), w) for u, v, w in r[-2:]] for r in rows]     # the inner face of the bulwark, foot and top, a share of the width near the stem
    for i in range(len(rows) - 1):
        for s in (1.0, -1.0):
            def face(a, b, c, d, col):                                 # a, b the lower edge from aft to forward, c, d the upper one back
                pts = [f.at(p[0], s * p[1], p[2]) for p in ((b, a, d, c) if s > 0 else (a, b, c, d))]
                mesh.quad(*pts, col)
            for j, col in enumerate(colours):
                face(rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1], col)
            (foot0, top0), (foot1, top1) = inner[i], inner[i + 1]
            face(rows[i][-1], rows[i + 1][-1], top1, top0, WHITE)      # the rail
            face(foot0, top0, top1, foot1, tone(WHITE, 0.92))          # the bulwark from the deck, cut along the diagonal of the outside, so the two never cross
            f.rod(mesh, *((p[0], s * p[1], p[2]) for p in (rows[i][-1], rows[i + 1][-1])), 0.07, WHITE)
            face(foot0, foot1, (foot1[0], 0.0, foot1[2]), (foot0[0], 0.0, foot0[2]), DECK)
    stern = rows[0]
    for j, col in enumerate(colours):                                  # the transom
        (u0, v0, w0), (u1, v1, w1) = stern[j], stern[j + 1]
        mesh.quad(f.at(u0, v0, w0), f.at(u0, -v0, w0), f.at(u1, -v1, w1), f.at(u1, v1, w1), col)
    u, v, top = stern[-1]
    f.box(mesh, (u, u + 0.12), (0.12 - v, v - 0.12), (F['deck'], top), WHITE)


def window_row(mesh, f, u, half, w, n):
    """`n` windows in each side wall between u[0] and u[1], proud of the wall by a finger."""
    step = (u[1] - u[0]) / n
    for k in range(n):
        a = u[0] + (k + 0.14) * step
        for s in (1.0, -1.0):
            f.pane(mesh, (a, a + 0.72 * step), (s * half - 0.02, s * half + 0.02), w)


def deck_rail(mesh, f, points, foot, height=1.0):
    """A rail of two rods on posts along the points (u, v)."""
    for (u0, v0), (u1, v1) in zip(points, points[1:]):
        n = max(1, round(math.hypot(u1 - u0, v1 - v0) / 1.6))
        for k in range(n):
            a = (u0 + (u1 - u0) * k / n, v0 + (v1 - v0) * k / n)
            f.rod(mesh, (*a, foot), (*a, foot + height), 0.035, WHITE)
        for h in (0.5, 1.0):
            f.rod(mesh, (u0, v0, foot + h * height), (u1, v1, foot + h * height), 0.035, WHITE)


def upperworks(mesh, f):
    """The saloon on the deck, the open deck on its roof, and on that the wheelhouse, the funnel and the mast."""
    s, h = F['saloon'], F['wheelhouse']
    foot, roof = F['deck'], F['deck'] + s['h']
    top = roof + F['roof']
    with mesh.part('trim', False):
        f.box(mesh, s['u'], (-s['half'], s['half']), (foot, roof), WHITE)
        f.box(mesh, (s['aft'], s['u'][1] + 0.25), (-s['half'] - 0.45, s['half'] + 0.45), (roof, top), WHITE, DECK)     # the roof, out over the after deck
        for v in (-s['half'] - 0.3, s['half'] + 0.3):
            f.rod(mesh, (s['aft'] + 0.15, v, foot), (s['aft'] + 0.15, v, roof), 0.05, WHITE, 6)
        f.box(mesh, h['u'], (-h['half'], h['half']), (top, top + h['h']), WHITE)
        f.box(mesh, (h['u'][0] - 0.25, h['u'][1] + 0.35), (-h['half'] - 0.2, h['half'] + 0.2), (top + h['h'], top + h['h'] + F['roof']), WHITE, tone(WHITE, 0.92))
        f.box(mesh, (h['u'][0] - 0.03, h['u'][1] + 0.03), (-h['half'] - 0.03, h['half'] + 0.03), (top + h['h'] - 0.22, top + h['h']), ACCENT)      # a band under the roof
        f.box(mesh, (s['u'][0] - 0.03, s['u'][0]), (-0.45, 0.45), (foot, foot + 1.95), ACCENT)                                                 # the door to the after deck
        edge = s['half'] + 0.38
        deck_rail(mesh, f, [(h['u'][0], edge), (s['aft'] + 0.1, edge), (s['aft'] + 0.1, -edge), (h['u'][0], -edge)], top)
        u, r, high = F['funnel']
        at = f.at(u, 0.0, 0.0)
        mesh.cyl(at, r, 0.9 * r, at[2] + top, at[2] + top + high, ACCENT, n=18)
        mesh.cyl(at, 0.98 * r, 0.96 * r, at[2] + top + 0.78 * high, at[2] + top + high + 0.02, DARK, n=18)
        m = h['u'][0] + 0.5
        over = top + h['h'] + F['roof']
        f.rod(mesh, (m, 0.0, over), (m, 0.0, over + F['mast']), 0.06, WHITE, 6)
        f.rod(mesh, (m, -0.8, over + 0.65 * F['mast']), (m, 0.8, over + 0.65 * F['mast']), 0.04, WHITE)
    with mesh.part('glass', False):
        window_row(mesh, f, s['u'], s['half'], (foot + 0.95, foot + 1.85), s['windows'])
        window_row(mesh, f, h['u'], h['half'], (top + 0.95, top + 1.75), 2)
        for part, foot_of in ((s, foot), (h, top)):                    # three windows in the front of each house
            front, half = part['u'][1], part['half']
            for v in (-0.62 * half, 0.0, 0.62 * half):
                f.pane(mesh, (front - 0.02, front + 0.02), (v - 0.25 * half, v + 0.25 * half), (foot_of + 0.95, foot_of + 1.75))
    with mesh.part('wood', False):                                     # the benches of the open deck, across it
        for u in F['benches']:
            for v in (-1.0, 1.0):
                f.box(mesh, (u - 0.22, u + 0.22), (v - 0.8, v + 0.8), (top + 0.40, top + 0.46), BENCH)
                f.box(mesh, (u - 0.24, u - 0.18), (v - 0.8, v + 0.8), (top + 0.62, top + 0.88), BENCH)
                for leg in (v - 0.65, v + 0.59):
                    f.box(mesh, (u - 0.23, u - 0.17), (leg, leg + 0.06), (top, top + 0.62), DARK)
                    f.box(mesh, (u + 0.12, u + 0.18), (leg, leg + 0.06), (top, top + 0.40), DARK)


def gear(mesh, f):
    """What a deck needs to come alongside: the hatch and the bitts of the foredeck, the fenders hung out on the side toward the mole."""
    deck = F['deck']
    with mesh.part('trim', False):
        f.box(mesh, (5.6, 7.0), (-0.7, 0.7), (deck, deck + 0.35), WHITE)
    with mesh.part('iron', False):
        for u, v in ((8.2, 0.35), (8.2, -0.35), (-9.7, 1.6), (-9.7, -1.6)):
            f.rod(mesh, (u, v, deck), (u, v, deck + 0.5), 0.1, DARK, 6)
        for u in F['fenders']:
            v = half_beam(2 * u / F['length']) + 0.16
            f.rod(mesh, (u, v, 0.35), (u, v, 1.25), 0.17, DARK, 8)
            f.rod(mesh, (u, v, 1.2), (u, v - 0.09, section(2 * u / F['length'])[-1][2]), 0.03, BENCH)      # its rope, from the rail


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
    """The ferry at `f`: what is drawn, and as colliders the hull up to its deck's edge and the two houses."""
    with mesh.part('trim', False):
        hull(mesh, f)
    upperworks(mesh, f)
    gear(mesh, f)
    s, h = F['saloon'], F['wheelhouse']
    with mesh.collider():
        mesh.prism(deck_outline(f), spec.WATER_Z - F['draught'], spec.WATER_Z + F['deck'] + F['bulwark'], WHITE)
        top = F['deck'] + s['h'] + F['roof']
        f.box(mesh, (s['aft'], s['u'][1]), (-s['half'], s['half']), (F['deck'], top), WHITE)
        f.box(mesh, h['u'], (-h['half'], h['half']), (top, top + h['h'] + F['roof']), WHITE)


def day_ferry():
    """The ferry of noon, under way, as a Mesh of its own."""
    mesh, f = Mesh(), Berth(F['c'], F['heading'])
    ship(mesh, f)
    wash(mesh, f)
    return mesh


def mooring(mesh, f, bitt, post):
    """A mooring line of the ship: from the bitts at (u, v) on her deck over the rail to a bollard on the mole, which stops the body."""
    u, v = bitt
    end, over = f.at(u, v, F['deck'] + 0.42), f.at(u, half_beam(2 * u / F['length']), section(2 * u / F['length'])[-1][2] + 0.04)
    top = (*post, spec.MOLE_TOP + 0.34)
    way = [end, over] + [tuple(a + (b - a) * k / 8 - (0.9 * (k / 8) * (1 - k / 8) if i == 2 else 0.0) for i, (a, b) in enumerate(zip(over, top))) for k in range(1, 9)]
    with mesh.part('cloth', False):
        for a, b in zip(way, way[1:]):
            mesh.tube(a, b, 0.03, 0.03, HEMP, n=5, cap=False)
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
        for p, q in zip(points, points[1:]):
            mesh.tube(p, q, 0.025, 0.025, ACCENT, n=5, cap=False)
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
