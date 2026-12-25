"""Boats, shaped as a hull is: the moored boats of the basin.

A hull is lofted: `STATIONS` sections across its length, each a curve of four points on each side (the gunwale, the turn of the side, the turn of the bilge, the keel). The
half-beam narrows to nothing at the bow and to a transom, round from side to side, at the stern; the gunwale rises toward both ends (the sheer) (`hull_section`). The upper strake
is painted in the boat's colour, the bottom below it darker; an open boat shows its inside and its floor. Every face is wound counter-clockwise seen from outside, as
Mesh.box winds its faces.
"""
import math

import numpy as np

from .. import spec
from ..mesh import P
from .blocks import tone

STATIONS = 10
HEMP = (0.50, 0.44, 0.34)          # the ropes
POSTS = (-0.9, 0.84)              # where the two posts for the ropes stand along the hull (-1 the stern, 1 the bow)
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


def lofted_hull(mesh, c, length, beam, depth, ang, col, bottom, inside, gone=(), bow=0.0):
    """A hull whose waterline is centred at c (x, y, z), `length` along the direction `ang`, `beam` across, `depth` from the keel to the gunwale amidships, the bow toward
    +ang; `col` the upper strake, `bottom` the hull under it, `inside` its floor and inner sides; `gone` the panels that are
    missing, each (station from the stern, side: 1 port, -1 starboard); `bow` as hull_section has it."""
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
                if (i, s) in gone:
                    continue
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
            if (i, s) in gone:
                continue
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
            if (i, s) in gone:
                continue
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
        out.append((x + u * math.cos(a), y + u * math.sin(a), spec.WATER_Z + hull_section(t, b['beam'], b['depth'])[1] + 0.15))
    return out


def tangent(middle, toward, radius):
    """Where a line from the point `toward` touches the circle of `radius` round `middle` (x, y), so that a rope leaves its turns along them."""
    d = np.subtract(toward[:2], middle[:2])
    way = math.atan2(d[1], d[0]) + math.acos(radius / math.hypot(*d))
    return middle[0] + radius * math.cos(way), middle[1] + radius * math.sin(way)


def moored(mesh, x, y, a, col, k):
    """A fishing boat of the basin: a hull 5 m long afloat, a thwart, a mast with its sail furled on the boom; every second one has a small wheelhouse aft."""
    b = spec.BOAT
    with mesh.part('wood', False):
        place = lofted_hull(mesh, (x, y, spec.WATER_Z), b['length'], b['beam'], b['depth'], a, col, tone(col, 0.45), tone(P['wood'], 0.9))
        mesh.box(place(0.4, 0.0, 0.26), (0.25, b['beam'] * 0.86, 0.06), a, tone(P['wood'], 1.1))          # a thwart
        for px, py, turn in cleats(x, y, a):                                                             # the posts for the ropes, from the floor to over the gunwale
            mesh.tube((px, py, spec.WATER_Z + FLOOR * b['depth']), (px, py, turn + 0.07), POST, POST, tone(P['wood'], 0.7), n=6)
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
