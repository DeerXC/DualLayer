"""The day ferry of noon (docs/DESIGN.md 5.1): a small island ferry coming alongside the outer side of the mole. The sea gate is shut and the mole closes the rest of
the harbour, so it stays outside and its passengers would walk in over the mole. In no other prop state: its triangles carry the mask of noon alone
(town/__init__.py), so the game draws and collides with it at noon only.

Everything is placed in the ferry's own frame: u along it toward the bow, v to port, w over the water (`Berth.at`); its numbers are spec.DAY_FERRY's.
The hull is lofted as the boats of the basin are (boats.py): sections along its length, each a few points from the keel up to the top of the bulwark.
"""
import math

from .. import spec
from ..mesh import P, Mesh
from .blocks import tone

F = spec.DAY_FERRY
WHITE, ACCENT = F['white'], F['accent']
DARK = (0.16, 0.17, 0.20)
DECK = (0.66, 0.62, 0.54)
GLASS = tone(P['glass'], 0.6)
BENCH = tone(P['wood'], 1.4)
BED = (0.16, 0.40, 0.52)               # the sheets of the wash: the sea's own colour, so that its foam alone is seen
STATIONS = (-1.0, -0.9, -0.6, -0.2, 0.2, 0.4, 0.55, 0.68, 0.79, 0.88, 0.95, 1.0)      # along the half length, closer where the bow narrows


class Berth:
    """The place and the heading of the ferry."""

    def __init__(self):
        self.ang = math.radians(F['heading'])
        self.ca, self.sa = math.cos(self.ang), math.sin(self.ang)

    def at(self, u, v, w):
        x, y = F['c']
        return (x + u * self.ca - v * self.sa, y + u * self.sa + v * self.ca, spec.WATER_Z + w)

    def box(self, mesh, u, v, w, col, top=None):
        """A box from u[0] to u[1], v[0] to v[1], w[0] to w[1]."""
        c = self.at(sum(u) / 2, sum(v) / 2, sum(w) / 2)
        mesh.box(c, (u[1] - u[0], v[1] - v[0], w[1] - w[0]), self.ang, col, top)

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
    levels = ((-F['draught'], 0.55), (F['boot'], 0.94 - 0.14 * bow), (F['deck'] - F['stripe'], 0.99 - 0.05 * bow), (F['deck'], 1.0), (top, 1.0))
    return [(t * F['length'] / 2 - F['rake'] * bow * (top - w) / (top + F['draught']), half * k, w) for w, k in levels]


def deck_outline():
    """The outline of the deck on the island's plane, counter-clockwise: what stops the body."""
    f = Berth()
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
            f.box(mesh, (a, a + 0.72 * step), (s * half - 0.02, s * half + 0.02), w, GLASS)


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
                f.box(mesh, (front - 0.02, front + 0.02), (v - 0.25 * half, v + 0.25 * half), (foot_of + 0.95, foot_of + 1.75), GLASS)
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
            f.rod(mesh, (u, v - 0.1, 1.2), (u, v - 0.1, section(2 * u / F['length'])[-1][2]), 0.03, BENCH)      # its rope, from the rail


def waterline(t, w):
    """(u, half width) of the hull at t and the height w, between its foot and the top of its boot."""
    (u0, v0, w0), (u1, v1, w1) = section(t)[:2]
    k = (w - w0) / (w1 - w0)
    return u0 + (u1 - u0) * k, v0 + (v1 - v0) * k


def wash(mesh, f):
    """The bow wave and the wash behind the stern. The sea draws its foam where the water is shallow (docs/DESIGN.md 6.6), so these are sheets just under the
    water that the sea itself breaks over; nothing lies on it. A sheet slopes down to `edge`, where the foam ends, and from there falls to `deep`, out of sight."""
    W = F['wash']
    bow = [(*waterline(t, w), out, w) for t, out, w in W['bow']]
    stern = [(u, 0.0, out, w) for u, out, w in W['stern']]
    with mesh.part('trim', False):
        for s in (1.0, -1.0):
            for rows in (bow, stern):
                lines = [[f.at(u, s * v, w), f.at(u, s * (v + out), W['edge']), f.at(u, s * (v + out + 0.3), W['deep'])] for u, v, out, w in rows]
                for a, b in zip(lines, lines[1:]):
                    for k in (0, 1):
                        pts = [a[k], a[k + 1], b[k + 1], b[k]]
                        mesh.quad(*(pts if s > 0 else pts[::-1]), BED)


def day_ferry():
    """The ferry as a Mesh of its own: what is drawn, and as colliders the hull up to its deck's edge and the two houses."""
    mesh, f = Mesh(), Berth()
    with mesh.part('trim', False):
        hull(mesh, f)
    upperworks(mesh, f)
    gear(mesh, f)
    wash(mesh, f)
    s, h = F['saloon'], F['wheelhouse']
    with mesh.collider():
        mesh.prism(deck_outline(), spec.WATER_Z - F['draught'], spec.WATER_Z + F['deck'] + F['bulwark'], WHITE)
        top = F['deck'] + s['h'] + F['roof']
        f.box(mesh, (s['aft'], s['u'][1]), (-s['half'], s['half']), (F['deck'], top), WHITE)
        f.box(mesh, h['u'], (-h['half'], h['half']), (top, top + h['h'] + F['roof']), WHITE)
    return mesh
