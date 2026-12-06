"""Boats, shaped as a hull is and not as a box: the moored boats of the basin (A), their wrecks (B), the boatman's skiff and the fair's boats on the raft.

A hull is lofted: `STATIONS` sections across its length, each a curve of four points on each side (the gunwale, the turn of the side, the turn of the bilge, the keel). The
half-beam narrows to nothing at the bow and to a transom at the stern; the gunwale rises toward both ends (the sheer) and the keel lifts toward them. The upper strake
is painted in the boat's colour, the bottom below it darker; an open boat shows its inside and its floor. Every face is wound counter-clockwise seen from outside, as
Mesh.box winds its faces.
"""
import math

from .. import spec
from ..mesh import P
from .blocks import tone

STATIONS = 10
SECTION = [(1.0, 1.0), (0.96, 0.35), (0.6, -0.75), (0.0, -1.0)]       # (part of the half-beam, part of the height: 1 the gunwale, -1 the keel) from the gunwale down


def lofted_hull(mesh, c, length, beam, depth, ang, col, bottom, inside, roll=0.0, pitch=0.0):
    """A hull whose waterline is centred at c (x, y, z), `length` along the direction `ang`, `beam` across, `depth` from the keel to the gunwale amidships, the bow toward
    +ang; `col` the upper strake, `bottom` the hull under it, `inside` its floor and inner sides. `roll` heels it about its length and `pitch` about its beam (radians: a wreck)."""
    ca, sa = math.cos(ang), math.sin(ang)
    cr, sr, cp, sp = math.cos(roll), math.sin(roll), math.cos(pitch), math.sin(pitch)

    def place(u, v, w):
        v, w = v * cr - w * sr, v * sr + w * cr
        u, w = u * cp - w * sp, u * sp + w * cp
        return (c[0] + u * ca - v * sa, c[1] + u * sa + v * ca, c[2] + w)

    rows = []                                                          # rows[i][j]: (u, half-beam, w) of point j of station i, from the stern
    for i in range(STATIONS + 1):
        t = -1.0 + 2.0 * i / STATIONS
        half = beam / 2 * (1 - max(t, 0.0) ** 2) * (1 - 0.3 * max(-t, 0.0) ** 2)
        gunwale = depth * (0.4 + 0.12 * t * t + 0.06 * max(t, 0.0))
        keel = depth * 0.6 * (1 - 0.35 * t * t)
        rows.append([(t * length / 2, half * a, b * gunwale if b > 0 else b * keel) for a, b in SECTION])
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
    # the transom: the stern section, closed
    st = rows[0]
    ring = [place(u, h, w) for (u, h, w) in st] + [place(u, -h, w) for (u, h, w) in reversed(st)]
    centre = place(st[0][0], 0.0, 0.0)
    for k in range(len(ring) - 1):
        mesh.tri(centre, ring[k], ring[k + 1], col)
    # the inside: inner sides from the gunwale down to a floor, and the floor
    floor = -0.15 * depth
    for i in range(STATIONS):
        for s in (1.0, -1.0):
            g0, g1 = rows[i][0], rows[i + 1][0]
            A = place(g0[0], s * g0[1] * 0.92, g0[2]); B = place(g1[0], s * g1[1] * 0.92, g1[2])
            C = place(g1[0], s * g1[1] * 0.7, floor); D = place(g0[0], s * g0[1] * 0.7, floor)
            if s > 0:                                                  # facing in: wound the other way from the outside
                mesh.quad(B, A, D, C, inside)
            else:
                mesh.quad(A, B, C, D, inside)
        f0, f1 = rows[i][0], rows[i + 1][0]
        mesh.quad(place(f0[0], -f0[1] * 0.7, floor), place(f1[0], -f1[1] * 0.7, floor), place(f1[0], f1[1] * 0.7, floor), place(f0[0], f0[1] * 0.7, floor), inside)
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


def moored(mesh, x, y, a, col, k):
    """A fishing boat of the basin (A): a hull 5 m long afloat, a thwart, a mast with its sail furled on the boom; every second one has a small wheelhouse aft."""
    b = spec.BOAT
    with mesh.part('wood', False):
        place = lofted_hull(mesh, (x, y, spec.WATER_Z), b['length'], b['beam'], b['depth'], a, col, tone(col, 0.45), tone(P['wood'], 0.9))
        mesh.box(place(0.4, 0.0, 0.1), (0.25, b['beam'] * 0.8, 0.06), a, tone(P['wood'], 1.1))          # a thwart
        if k % 2 == 0:
            cab = place(-1.4, 0.0, 0.0)
            mesh.box((cab[0], cab[1], 0.45), (1.1, 1.1, 0.9), a, (0.9, 0.88, 0.8), tone(col, 0.8))
            mesh.box((cab[0], cab[1], 0.94), (1.25, 1.25, 0.08), a, tone(col, 0.8))
    with mesh.part('wood', False):
        foot = place(0.9, 0.0, 0.0)
        top = (foot[0], foot[1], b['mast'])
        mesh.tube((foot[0], foot[1], -0.1), top, 0.06, 0.04, tone(P['wood'], 0.8), n=6)
        aft = place(-0.9, 0.0, 0.0)
        boom0, boom1 = (foot[0], foot[1], 1.3), (aft[0], aft[1], 1.2)
        mesh.tube(boom0, boom1, 0.04, 0.04, tone(P['wood'], 0.8), n=5)
    with mesh.part('cloth', False):
        mesh.tube((boom0[0], boom0[1], boom0[2] + 0.12), (boom1[0], boom1[1], boom1[2] + 0.1), 0.13, 0.09, (0.92, 0.86, 0.74), n=6)     # the sail, furled on the boom
        mesh.tube(top, (aft[0], aft[1], 1.25), 0.008, 0.008, (0.3, 0.27, 0.24), n=3, cap=False)             # a stay to the stern


def wreck(mesh, x, y, a, col):
    """A wreck of B: the hull sunk to the strake and heeled over, its mast broken and leaning."""
    b = spec.BOAT
    dark = tone(col, 0.4)
    with mesh.part('wood', False):
        place = lofted_hull(mesh, (x, y, spec.WATER_Z - 0.45), b['length'], b['beam'], b['depth'], a, dark, tone(dark, 0.6), tone(P['wood'], 0.5), roll=0.45, pitch=-0.08)
        foot = place(0.9, 0.0, 0.0)
        mesh.tube(foot, (foot[0] + 1.2 * math.cos(a + 1.2), foot[1] + 1.2 * math.sin(a + 1.2), foot[2] + 1.9), 0.06, 0.05, P['dark'], n=6)


def skiff_hull(mesh, x, y, z, ang):
    """The boatman's skiff: a small open hull, 3.4 m long, its floor at z, a thwart across it."""
    hullcol = tone(P['wood'], 0.55)
    with mesh.part('wood', False):
        place = lofted_hull(mesh, (x, y, z), 3.4, 1.25, 0.6, ang, tone(hullcol, 1.25), hullcol, tone(P['wood'], 0.8))
        mesh.box(place(-0.9, 0.0, 0.08), (0.22, 1.0, 0.06), ang, tone(hullcol, 1.4))


def rafted(mesh, x, y, z, col):
    """One of the fair's boats lashed into the raft, its bow to the sea (-y): the hull drawn on the raft's deck, sunk into it to the strake."""
    with mesh.part('wood', False):
        place = lofted_hull(mesh, (x, y, z), 2.4, 1.2, 0.5, -math.pi / 2, col, tone(col, 0.5), tone(P['wood'], 0.9))
        foot = place(0.4, 0.0, 0.0)
        mesh.tube((foot[0], foot[1], z), (foot[0], foot[1], z + 1.6), 0.04, 0.03, tone(P['wood'], 0.8), n=5)
