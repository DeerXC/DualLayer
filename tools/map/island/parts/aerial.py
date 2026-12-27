"""The harbour office's radio aerial (docs/DESIGN.md 8.8; spec.AERIAL), the tallest pole of the quay: a wooden mast in bands of cream and red with an iron topmast, two yards
and the wires between them.

It stands straight, or bent toward the hook that the bunting line pulls from, and at the storm night a bent one is wound with torn bunting, unless the line was taken off it in the
evening. The shape is a condition of the day (scene/Ties.h AerialBent), so the pole is two things of the town file, each with a shut state (bent, as long as nothing is mended) and an open one (straight): one for the
evening and one for the storm night, as a mast bent in the night can still stand straight in the evening. The torn bunting is a third (Ties.h FlagsLeft), which has nothing in
its open state. No hand uses them (a thing with no line of text, scene/Things.h).

The mast is a curve: at s metres along it from the foot it leans by lean(s) from the upright: a little at its root, `lean` degrees up to `stiff` and then more and more, up to `tip` at its head.
Every part of it is placed by that curve, so the straight pole is the same pole with no lean.
"""
import math

import numpy as np

from .. import spec
from .blocks import tone
from .looks import CUBE, CYLINDER, SPHERE

A = spec.AERIAL
STEP = 0.05                              # UNITS: metres: the step along the mast in which its curve is summed
CREAM, RED = (0.93, 0.89, 0.79), (0.68, 0.33, 0.27)
IRON, STONE, ROPE = (0.20, 0.19, 0.19), (0.66, 0.61, 0.53), (0.62, 0.54, 0.42)
FLAGS = ((0.78, 0.22, 0.20), (0.86, 0.66, 0.24), (0.30, 0.46, 0.68))      # the bunting's (scene/TownEffects.h AddBunting)


def lean(s, bent):
    """How far the mast leans from the upright at s metres from its foot (radians)."""
    if not bent:
        return 0.0
    return math.radians(float(np.interp(s, (0.0, 1.0, A["stiff"], A["length"]), (A["root"], A["lean"], A["lean"], A["tip"]))))


def point(s, bent):
    """The middle of the mast s metres along it from its foot, on the island's axes."""
    n = max(1, round(s / STEP))
    angles = [lean((k + 0.5) * s / n, bent) for k in range(n)]
    out, up = (s / n * sum(map(f, angles)) for f in (math.sin, math.cos))
    ux, uy = toward()
    x, y = A["foot"]
    return np.array([x + ux * out, y + uy * out, spec.QUAY_Z + up])


def toward():
    """The way the bunting pulled it: the unit vector on the ground from its foot to the line's hook."""
    dx, dy = A["hook"][0] - A["foot"][0], A["hook"][1] - A["foot"][1]
    d = math.hypot(dx, dy)
    return dx / d, dy / d


def rod(p, q, r, colour):
    """A round bar from p to q, `r` thick from its middle, as a part of a look: a cylinder turned over by its tilt and then round the upright (looks.py)."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    d = q - p
    long = float(np.linalg.norm(d))
    return (CYLINDER, tuple(0.5 * (p + q)), (2 * r, 2 * r, long), math.atan2(-d[0], d[1]), math.acos(max(-1.0, min(1.0, d[2] / long))), colour, 0.0)


def ball(p, across, colour):
    return (SPHERE, tuple(p), (across,) * 3, 0.0, 0.0, colour, 0.0)


def across_mast(s, bent):
    """The unit vector square to the mast at s, in the plane it leans in: the way its yards point."""
    ux, uy = toward()
    a = lean(s, bent)
    return np.array([ux * math.cos(a), uy * math.cos(a), -math.sin(a)])


def mast(s0, s1, bands, r0, r1, bent, pieces=1):
    """The mast from s0 to s1 in bands of cream and red in turn, from r0 to r1 thick, each band of `pieces` straight pieces (more where it bends)."""
    n = bands * pieces
    at = np.linspace(s0, s1, n + 1)
    return [rod(point(a, bent), point(b + 0.01, bent), r0 + (r1 - r0) * k / max(n - 1, 1), (CREAM, RED)[k // pieces % 2]) for k, (a, b) in enumerate(zip(at, at[1:]))]


def foot_parts(bent):
    """The two steps of stone it stands in, the iron shoe, and the mast as far as a body meets it."""
    x, y = A["foot"]
    z = spec.QUAY_Z
    a, r = A["split"], A["radius"]
    return [(CUBE, (x, y, z + 0.07), (0.62, 0.62, 0.14), 0.0, 0.0, STONE, 0.0), (CUBE, (x, y, z + 0.18), (0.46, 0.46, 0.10), 0.0, 0.0, tone(STONE, 1.05), 0.0),
            rod(point(0.14, bent), point(0.6, bent), r + 0.045, IRON), *mast(0.5, a, 2, r, r * 0.95, bent, 2 if bent else 1)]


def head_parts(bent):
    """The rest of the mast, the iron topmast, the two yards with their white insulators, the wires between them and the lead to the office. Bent, the lead has torn off and
    hangs from the yard."""
    a, s, end, r = A["split"], A["stiff"], A["length"], A["radius"]
    out = mast(a, s, 2, r * 0.9, r * 0.85, bent) + mast(s, end, 5, 0.065, 0.045, bent, 2 if bent else 1)
    out += [rod(point(s - 0.25, bent), point(s + 0.12, bent), r + 0.03, IRON), ball(point(end, bent), 0.15, CREAM)]
    tips = []
    for at, half in A["yards"]:
        u, c = across_mast(at, bent), point(at, bent)
        out.append(rod(c - u * half, c + u * half, 0.04, IRON))
        tips.append([c - u * half, c + u * half])
        out += [ball(t, 0.19, CREAM) for t in tips[-1]]
    out += [rod(p, q, 0.014, IRON) for p, q in zip(*tips)]
    low = tips[0][0]                                                      # the end of the lower yard on the side away from the pull
    wall = np.array(A["lead"])
    if bent:                                                              # torn off at the wall
        line = [low + d for d in ((0, 0, 0), (0.10, -0.04, -0.7), (0.05, 0.02, -1.5), (0.09, 0.03, -1.75), (0.14, 0.04, -1.87), (0.21, 0.04, -1.96))]
    else:                                                                 # it sags a little on its way to the wall
        line = [low + (wall - low) * f - (0, 0, 0.6 * f * (1 - f)) for f in (0.0, 0.25, 0.5, 0.75, 1.0)]
    return out + [rod(p, q, 0.014, IRON) for p, q in zip(line, line[1:])]


SLANT = ((0.20, 0.60, 0.8), (0.35, 0.30, 0.8))                 # a torn end that narrows to one edge: two pieces one after the other (how far off the middle, across, long)
FORK = ((0.25, 0.50, 0.6), (-0.25, 0.50, 1.4))                 # one torn into two tails side by side (the same three; all in widths of the flag)


def rag(p, way, fall, long, wide, colour, wave=1.0, fork=False):
    """A torn flag that the wind holds out from p toward `way` (radians round the upright), hanging `fall` under the level: strips edge to edge that ripple a little to one side
    and the other, `long` in all and `wide`, and its torn end (SLANT or FORK)."""
    n = max(2, round(long / 0.09))
    pieces = [(0.0, 1.0, long / n)] * n + [(off, across, reach * wide) for off, across, reach in (FORK if fork else SLANT)]
    out = []
    for k, (off, across, reach) in enumerate(pieces):
        turn = way + wave * (0.10 if min(k, n) % 2 else -0.07)
        level = np.array([math.cos(turn), math.sin(turn), 0.0])
        d, up = (level * math.cos(f) + np.array([0.0, 0.0, -math.sin(f)]) for f in (fall, fall - 0.5 * math.pi))
        q = p + off * wide * up
        _s, at, _size, yaw, tilt, _c, _g = rod(q, q + reach * d, 0.01, colour)
        out.append((CUBE, at, (0.010, across * wide, reach + 0.006), yaw, tilt, tone(colour, 1.0 if k % 2 else 0.98), 0.0))
        if k < n or not fork:                                              # (the two tails begin at one edge)
            p = p + reach * d
    return out


ROPE_TURN = 13                           # the straight pieces of one turn of the rope
TURNS = 4.43
# the loose end's way from the foot (x, y) and over the quay: clear of the shoe, over the edge of the stone and along the quay
LOOSE = ((-0.24, -0.30, 0.62), (-0.27, -0.42, 0.20), (-0.40, -0.53, 0.0), (-0.62, -0.50, 0.0), (-0.80, -0.37, 0.0), (-1.04, -0.36, 0.0))


def wound(first, last, turns, start):
    """The points of the rope round the bent mast, from `first` to `last` metres along it in `turns` turns, a little uneven but always downward, from the angle `start`."""
    out = []
    n = round(turns * ROPE_TURN)
    r = A["radius"] + 0.012
    for k in range(n + 1):
        f = k / n
        s = first + (last - first) * (f + 0.05 * math.sin(2 * math.pi * f))
        t = start + 2 * math.pi * turns * f
        across, along = across_mast(s, True), np.array([-toward()[1], toward()[0], 0.0])
        out.append(point(s, True) + r * (math.cos(t) * across + math.sin(t) * along))
    return out


def curve_through(before, points, n):
    """A curve through the points that comes from `before`, `n` straight pieces between each two (Catmull and Rom's: at each point it runs along the line between its two neighbours)."""
    p = [before, *points, 2 * points[-1] - points[-2]]
    out = [points[0]]
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for k in range(1, n + 1):
            t = k / n
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out


def torn_parts():
    """What the storm has left of the bunting on the bent mast, as the looks of four boxes: the rope wound round it, in two; its loose end, which runs on from the last turn
    down to the stones, with what lies there; and the rags of flags, all held out by the one wind."""
    pull = math.atan2(toward()[1], toward()[0])
    turns = wound(A["knot"] + 0.30, A["knot"] - 0.50, TURNS, 1.2 - 2 * math.pi * TURNS)      # its last turn ends on the side of the sea
    tuck = point(A["knot"] + 0.31, True)                                  # its upper end begins inside the mast, on the side of the houses
    x, y = A["foot"]
    floor = spec.QUAY_Z + 0.016
    on = turns[-1] - turns[-2]
    on = on / np.linalg.norm(on)                                           # the way it goes on in, off the mast
    loose = curve_through(turns[-1] - 0.12 * on, [turns[-1], turns[-1] + 0.10 * on - (0.0, 0.0, 0.05)] + [np.array([x + dx, y + dy, floor + up]) for dx, dy, up in LOOSE], 3)
    for p in loose:
        p[2] = max(p[2], floor)
    rope = [rod(p, q + 0.008 * (q - p) / np.linalg.norm(q - p), 0.017, ROPE) for p, q in zip([tuck] + turns, turns)]
    end = [rod(p, q + 0.006 * (q - p) / np.linalg.norm(q - p), 0.017, ROPE) for p, q in zip(loose, loose[1:])]
    for at, turn, colour in ((loose[15], 2.0, FLAGS[0]), (loose[-2], 3.4, FLAGS[1])):       # two that lie on the stones under the rope, crumpled
        for d, rise, slope, long in ((0.02, 0.003, 0.0, 0.11), (0.11, 0.010, 0.16, 0.10), (0.19, 0.010, -0.16, 0.09)):
            place = (at[0] + d * math.cos(turn), at[1] + d * math.sin(turn), floor - 0.016 + rise)
            end.append((CUBE, place, (0.13, long, 0.006), turn - math.pi / 2, slope, tone(colour, 0.8), 0.0))
    rags = []
    for k, (s, away, fall, long, wide, wave) in enumerate(((1.88, -0.12, 0.30, 0.36, 0.14, 1.0), (1.70, 0.25, 0.62, 0.18, 0.12, -1.0), (1.54, -0.25, 0.45, 0.36, 0.15, -1.0),
                                                           (1.36, 0.10, 0.75, 0.27, 0.12, 1.0), (1.20, -0.10, 0.55, 0.36, 0.13, 1.0))):
        out = 0.8 * A["radius"] * np.array([math.cos(pull + away), math.sin(pull + away), 0.0])
        rags += rag(point(s, True) + out, pull + away, fall, long, wide, FLAGS[k % 3], wave, fork=k in (1, 2))
    half = len(rope) // 2
    return rope[:half], rope[half:], end, rags


def irons(mesh):
    """What the lines end on: the ring on the corner house that the bunting is tied to, and the bracket on the office that the lead goes in by."""
    hx, hy, hz = A["hook"]
    lx, ly, lz = A["lead"]
    with mesh.part("iron", False):
        mesh.box((hx, hy + 0.08, hz), (0.09, 0.03, 0.13), 0.0, tone(IRON, 1.2))
        mesh.tube((hx, hy + 0.14, hz), (hx, hy, hz), 0.018, 0.018, IRON, n=5)
        ring = [(hx + 0.06 * math.cos(t), hy, hz - 0.05 + 0.06 * math.sin(t)) for t in np.linspace(0.0, 2.0 * math.pi, 9)]
        for p, q in zip(ring, ring[1:]):
            mesh.tube(p, q, 0.012, 0.012, IRON, n=4, cap=False)
        mesh.tube((lx, spec.OFFICE["y0"] + 0.04, lz - 0.12), (lx, ly, lz), 0.022, 0.022, IRON, n=5)
        mesh.box((lx, spec.OFFICE["y0"] - 0.02, lz - 0.1), (0.14, 0.06, 0.22), 0.0, tone(IRON, 1.2))


def mast_box(state, moment, s0, s1, bent, parts):
    """A box of the thing round the mast from s0 to s1 (solid, upright, as wide as the mast has moved over that height), its look the parts given on the island's axes."""
    p, q = point(s0, bent), point(s1, bent)
    c = 0.5 * (p + q)
    half = (0.5 * math.hypot(q[0] - p[0], q[1] - p[1]) * A["fill"] + A["radius"], A["radius"], 0.5 * (q[2] - p[2]))
    yaw = math.atan2(toward()[1], toward()[0])
    ca, sa = math.cos(yaw), math.sin(yaw)
    look = []
    for shape, at, size, turn, tilt, colour, glow in parts:
        d = np.asarray(at) - c
        look.append((shape, (d[0] * ca + d[1] * sa, -d[0] * sa + d[1] * ca, d[2]), size, turn - yaw, tilt, colour, glow))
    return (state, moment, "aerial", tuple(c), half, yaw, look)


def pole(state, moment, bent):
    """The boxes of one pole: what a body meets, and the rest over its head."""
    a = A["split"]
    return boxes_of(state, moment, bent, [(0.0, a, foot_parts(bent)), (a, A["length"], head_parts(bent))])


def boxes_of(state, moment, bent, looks):
    """A box for each look (from where to where along the mast, its parts). The storm night's is painted darker, as every colour of that night is (docs/DESIGN.md 6.2)."""
    shade = 0.72 if moment == "B" else 1.0
    return [mast_box(state, moment, s0, s1, bent, [(*p[:5], tone(p[5], shade), p[6]) for p in parts]) for s0, s1, parts in looks]


def aerial_things():
    """The aerial as two things of the town file, and what is left of the bunting as a third. Noon is before the wind and the festival night after it, whatever is mended: both stand in either state of the evening's."""
    x, y = A["foot"]
    base = dict(verb="open", handle=(x, y, spec.QUAY_Z + 1.0), item="", after="", text="")
    return [dict(base, name="aerial evening", boxes=pole(0, "evening+festival", True) + pole(0, "noon", False) + pole(1, "festival", True) + pole(1, "evening+noon", False)),
            dict(base, name="aerial night", boxes=pole(0, "B", True) + pole(1, "B", False)),
            dict(base, name="aerial flags", boxes=boxes_of(0, "B", True, [(1.0, 2.1, parts) for parts in torn_parts()]))]
