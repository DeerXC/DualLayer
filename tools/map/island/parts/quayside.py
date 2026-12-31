"""The harbour stone by stone (docs/DESIGN.md 7.13): flags along the face of the quay, a coping of worn slabs, the face in blocks with weed at the water, the iron on it, posts that boats rub
on, the steps down to the water, the mole with its parapet, the planks of the pier and the hand crane. Drawn as the stairs are (parts/stonework.py); what stops a body stays in parts/harbour.py, and the numbers are spec.QUAYSIDE.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon
from shapely.ops import split, unary_union

from .. import land as L, spec, terrain as T
from ..geo import seeded, spline
from ..mesh import LOAD, below
from .blocks import Frame
from .flights import unit
from .stonework import Heap, Relief, along_row, corner_shade


def across(x):
    """(the way along the face, the way inland) at x."""
    u = unit((2.0, T.quay_face(x + 1.0) - T.quay_face(x - 1.0)))
    return u, np.array([-u[1], u[0]])


def on_face(x, v):
    """The point `v` m inland of the quay's face at x."""
    return np.array([x, T.quay_face(x)]) + across(x)[1] * v


def stretches(gaps, x0, x1):
    """The parts of x0 .. x1 between the gaps, each (from, to)."""
    out = [(x0, x1)]
    for g0, g1 in gaps:
        out = [(a, b) for a0, b0 in out for a, b in ((a0, min(b0, g0)), (max(a0, g1), b0)) if b - a > 0.3]
    return out


# ---------------------------------------------------------------------------------------------------- the floor
def pave(heap, t, taken, q, rng):
    """The paving: rows along the face, no joint through two rows, each stone cut by what stands on the quay (`taken`) and none where the ground leaves its level."""
    x0, x1 = q['x']
    v, before = q['back'], None
    shapely.prepare(taken)
    while v < q['inland']:
        deep = rng.uniform(*q['deep'])
        long = q['long'] if deep > np.mean(q['deep']) else (0.8 * q['long'][0], 0.8 * q['long'][1])
        cuts = along_row(x1 - x0, long, rng, before, 0.18) + x0
        before = cuts - x0
        for a, b in zip(cuts, cuts[1:]):
            shape = Polygon([on_face(a, v), on_face(b, v), on_face(b, v + deep), on_face(a, v + deep)]).buffer(-q['joint'] / 2, join_style='mitre')
            if shape.intersects(taken):
                parts = [p for p in shapely.get_parts(shape.difference(taken)) if p.geom_type == 'Polygon']
                shape = max(parts, key=lambda p: p.area, default=Polygon())
                shape = shape.buffer(-0.04).buffer(0.04, join_style='mitre') if shape.area else shape
            for shape in laid_flags(shape, across(0.5 * (a + b))[0]):
                if shape.area < q['least'] or shape.geom_type != 'Polygon':
                    continue
                pts = np.asarray(shape.exterior.coords)[:-1]
                ground = np.asarray(T.surface(t['Hc'], pts[:, 0], pts[:, 1]), float)
                c = pts.mean(axis=0)
                if v < q['bridged'] and spec.QUAY_STONE['gaps'][0][0] - 2.0 < c[0] < spec.QUAY_STONE['gaps'][0][1] + 2.0:                       # at the pier the ground's cells fall off too early
                    plane = (0.0, 0.0, spec.QUAY_Z)
                elif np.ptp(ground) > q['fall'] or abs(ground.mean() - spec.QUAY_Z) > q['level']:
                    continue
                else:
                    plane = np.linalg.lstsq(np.c_[pts - c, np.ones(len(pts))], ground, rcond=None)[0]
                patch = any(abs(c[0] - x) < long_ / 2 and abs(v + deep / 2 - w) < wide_ / 2 for x, w, long_, wide_ in q['mended'])
                zone = float(np.interp(v + deep / 2, *q['zones']))                              # pale at the water, washed and walked, darker at the feet of the houses
                paver(heap, shape, c, plane, q, 'quay_b' if patch or rng.random() < q['other'] else 'quay', float(rng.choice(q['tones'])) * zone * (0.94 if patch else 1.0), rng)
        v += deep


def laid_flags(shape, u):
    """The stones that a mason lays in the outline `shape`: itself, or where something takes a corner out of it, two or more, cut along `u` or square to it at the corner that points in."""
    if shape.geom_type != 'Polygon' or shape.is_empty or shape.area > 0.86 * shape.convex_hull.area:
        return [shape] if shape.geom_type == 'Polygon' else []
    p = np.asarray(shapely.geometry.polygon.orient(shape.simplify(0.02)).exterior.coords)[:-1]
    e, f = p - np.roll(p, 1, axis=0), np.roll(p, -1, axis=0) - p
    turn = (e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]) / (np.linalg.norm(e, axis=1) * np.linalg.norm(f, axis=1))
    i = int(np.argmin(turn))
    if turn[i] > -0.3:
        return [shape]
    d = max((np.array(u), np.array([-u[1], u[0]])), key=lambda d: min(q.area for q in shapely.get_parts(split(shape, LineString([p[i] - d * 9, p[i] + d * 9])))))
    parts = shapely.get_parts(split(shape, LineString([p[i] - d * 9, p[i] + d * 9])))
    return [w for part in parts for w in (laid_flags(part.buffer(-0.012, join_style='mitre'), u) if len(parts) > 1 else [shape])]


def paver(heap, shape, c, plane, q, family, tone, rng):
    """One flag over the `plane` (its slopes and its height at c): its top `over` m over that, worn round at its edge."""
    gx, gy, g0 = plane
    pts = np.asarray(shapely.geometry.polygon.orient(shape.simplify(0.01)).exterior.coords)[:-1]
    tilt = rng.uniform(-q['uneven'], q['uneven'], 2)
    top = lambda p: g0 + (gx + tilt[0]) * (p[:, 0] - c[0]) + (gy + tilt[1]) * (p[:, 1] - c[1]) + q['over']
    n = unit((-gx - tilt[0], -gy - tilt[1], 1.0))
    for p in shapely.get_parts(shapely.constrained_delaunay_triangles(shape.buffer(q['joint'] / 2, join_style='mitre'))):      # a sole bridges a joint
        p = np.asarray(p.exterior.coords)[:3]
        heap.trod.append(np.c_[p, top(p)])
    inner = shape.simplify(0.01).buffer(-q['worn'], join_style='mitre')
    if inner.geom_type != 'Polygon' or inner.is_empty or len(inner.exterior.coords) != len(pts) + 1:
        inner = Polygon(c + (pts - c) * 0.95)
    ring = np.asarray(shapely.geometry.polygon.orient(inner).exterior.coords)[:-1]
    ring = np.roll(ring, -int(np.argmin(np.linalg.norm(ring - pts[0], axis=1))), axis=0)
    for p in shapely.get_parts(shapely.constrained_delaunay_triangles(Polygon(ring))):
        p = np.asarray(p.exterior.coords)[:3]
        heap.face(np.c_[p, top(p)], n, family, tone)
    m = len(pts)
    for i in range(m):
        j = (i + 1) % m
        e = pts[j] - pts[i]
        out = unit((e[1], -e[0], 0.0))
        a, b, a1, b1 = pts[i], pts[j], ring[i], ring[j]
        za, zb, ha, hb = *(top(np.array([a, b])) - q['worn'] * 0.8), *top(np.array([a1, b1]))
        heap.sheet([[(*a, za - q['over'] - 0.03), (*b, zb - q['over'] - 0.03)], [(*a, za), (*b, zb)], [(*a1, ha), (*b1, hb)]],
                   [[out] * 2, [unit(out + n)] * 2, [n] * 2], family, tone, [[0.55] * 2, [0.85] * 2, [1.0] * 2])


# ---------------------------------------------------------------------------------------------------- the edge and the face
def nose(k, r=0.075, steps=4):
    """The cut through a slab of the coping, from its back over the worn edge to its foot: (metres out, metres over the top, the normal out and up)."""
    turn = np.linspace(0.0, np.pi / 2, steps)
    f, b, d = spec.QUAY_STONE['proud'], (spec.QUAY_STONE['coping'] - spec.QUAY_STONE['proud']), k['thick']
    return [(-b, -0.03, -1.0, 0.0), (-b, 0.0, -0.4, 1.0), (-b + 0.02, 0.0, 0.0, 1.0), *((f - r + r * math.sin(a), -r + r * math.cos(a), math.sin(a), math.cos(a)) for a in turn), (f, -d, 1.0, 0.0), (f - 0.16, -d, 0.0, -1.0)]


def edge_slabs(heap, q, rng):
    """The slabs along the edge: each a little out of line, worn hollow where ropes and boots go over it, some with a broken corner, two in three held to the next by an iron cramp."""
    k = q['coping']
    prof = nose(k)
    for g0, g1 in stretches(spec.QUAY_STONE['gaps'], *q['edge']):
        cuts = along_row(g1 - g0, k['long'], rng) + g0
        for a, b in zip(cuts, cuts[1:]):
            tone, lift, push = float(rng.choice(q['tones'])), rng.uniform(-0.006, 0.006), rng.uniform(-0.012, 0.012)
            family = 'quay_b' if rng.random() < q['other'] else 'quay_edge'
            xs = np.r_[a + 0.005, a + 0.025, np.linspace(a, b, 7)[1:-1], b - 0.025, b - 0.005]
            hollow = rng.uniform(0.0, k['hollow']) * np.sin(np.linspace(0, np.pi, len(xs))) ** 2
            chip = np.zeros(len(xs))
            if rng.random() < k['chipped']:
                chip[[0, 1, 2] if rng.random() < 0.5 else [-1, -2, -3]] = np.array([1.0, 0.8, 0.25]) * rng.uniform(0.03, 0.075)
            p, n = [], []
            for o, dz, no, nz in prof:
                edge = max(0.0, (o - spec.QUAY_STONE['proud'] + 0.2) / 0.2)
                row, look = [], []
                for i, x in enumerate(xs):
                    u, inland = across(x)
                    low = (hollow[i] + chip[i] * 0.9) * edge + (0.012 if i in (0, len(xs) - 1) and dz > -0.2 else 0.0)
                    row.append((*on_face(x, -spec.QUAY_STONE['front'] - o - push + chip[i] * edge), spec.QUAY_Z + spec.QUAY_STONE['lip'] + lift + dz - low))
                    look.append(unit((*(-inland * no + u * (-0.6 if i == 0 else 0.6 if i == len(xs) - 1 else 0.0)), nz)))
                p.append(row); n.append(look)
            p, n = np.array(p), np.array(n)
            heap.sheet(p, n, family, tone)
            for i, sign in ((0, -1), (-1, 1)):
                heap.face(p[:, i], (*(across(xs[i])[0] * sign), 0.0), family, tone * 0.8, [0.6] * len(p))
            if b < g1 - 0.1 and rng.random() < k['cramped']:
                u, inland = across(b)
                heap.box(((*on_face(b, -spec.QUAY_STONE['front'] + 0.12), spec.QUAY_Z + spec.QUAY_STONE['lip'] + 0.004), np.array([(*u, 0.0), (*inland, 0.0), (0, 0, 1.0)])), (0.17, 0.03, 0.01), 'rust', 0.9)


def block_face(heap, line, s0, s1, levels, wet, tones, rng, long, relief, before=None):
    """Blocks in courses between the `levels` along `line` (s -> the point, the way out), dark and green under the height `wet`. Returns the joints of the last course."""
    k, q = spec.QUAY_STONE, spec.QUAYSIDE
    for z0, z1 in zip(levels, levels[1:]):
        cuts = along_row(s1 - s0, long, rng, before) + s0
        before = cuts - s0
        quads, outs = [], []
        for a, b in zip(cuts, cuts[1:]):
            (pa, oa), (pb, ob) = line(a + 0.008), line(b - 0.008)
            quads.append([(*pa, z0 + 0.008), (*pb, z0 + 0.008), (*pb, z1 - 0.008), (*pa, z1 - 0.008)])
            outs.append((*unit(oa + ob), 0.0))
        green = z1 <= wet + 0.12
        quads, outs, tone, pick = np.array(quads), np.array(outs), rng.choice(tones, len(quads)), rng.random(len(quads)) < q['other']
        for family, own in (('quay_wet' if green else 'quay_face', ~pick), ('quay_wet' if green else 'quay_face_b', pick)):
            heap.blocks(quads[own], outs[own], rng.uniform(*relief, own.sum()), k['chamfer'], family, tone[own], 0.008, rng)
    return before


def courses(z, top, course, rng):
    """The levels of the courses between z and top, each `course` = (least, most) high."""
    n = max(1, round((top - z) / np.mean(course)))
    levels = np.r_[0.0, np.cumsum(rng.uniform(*course, n))]
    return z + levels * (top - z) / levels[-1]


def front_wall(heap, q, rng):
    """The front of the quay in courses of blocks; under the line of the weed they are dark and green, and weed hangs from the joint over it."""
    k = q['face']
    spots = stretches(spec.QUAY_STONE['gaps'], *q['edge'])
    top = spec.QUAY_Z + spec.QUAY_STONE['lip'] - q['coping']['thick']
    levels = courses(spec.QUAY_STONE['foot'], top, k['course'], rng)
    for g0, g1 in spots:
        block_face(heap, lambda x: (on_face(x, -spec.QUAY_STONE['front']), -across(x)[1]), g0, g1, levels, spec.QUAY_STONE['weed'], q['tones'], rng, k['long'], k['relief'])
    for g0, g1 in spots:                                                                # the bed of the joints
        xs = np.linspace(g0, g1, max(2, int((g1 - g0) / 0.5) + 1))
        heap.sheet([[(*on_face(x, -spec.QUAY_STONE['front'] + 0.004), h) for x in xs] for h in (spec.QUAY_STONE['foot'], spec.QUAY_STONE['weed'], top)], [[(*-across(x)[1], 0.0) for x in xs]] * 3, 'quay_face_b', 0.75, 0.55)
        for a, b in ((g0, -1), (g1, 1)):                                                  # and the ends of the face at a gap
            u = across(a)[0] * b
            heap.face([(*on_face(a, -spec.QUAY_STONE['front']), spec.QUAY_STONE['foot']), (*on_face(a, 0.2), spec.QUAY_STONE['foot']), (*on_face(a, 0.2), top), (*on_face(a, -spec.QUAY_STONE['front']), top)], (*u, 0.0), 'quay_face_b', 0.9)
        weed_fringe(heap, lambda x: (on_face(x, -spec.QUAY_STONE['front'] - 0.045), *across(x) * np.array([[1.0], [-1.0]])), g0, g1, rng)


def weed_fringe(heap, line, s0, s1, rng):
    """A fringe of fronds along `line` (s -> the point, the way along, the way out) at the height of the weed, dense and sparse in turn."""
    s = s0 + 0.2
    while s < s1 - 0.2:
        for _ in range(rng.integers(2, 6)):
            here, h, w = s + rng.uniform(0, 0.5), rng.uniform(0.1, 0.34), rng.uniform(0.02, 0.05)
            if here > s1 - 0.1:
                continue
            p, u, out = line(here)
            z = spec.QUAY_STONE['weed'] + rng.uniform(-0.06, 0.05)
            lean = u * rng.uniform(-0.05, 0.05)
            heap.face([(*(p - u * w), z), (*(p + u * w), z), (*(p + u * w * 0.8 + lean * 0.5 + out * 0.02), z - h * 0.6), (*(p + lean + out * 0.012), z - h), (*(p - u * w * 0.8 + lean * 0.5 + out * 0.02), z - h * 0.6)],
                      (*out, 0.2), 'seaweed', float(rng.choice((0.85, 1.0, 1.15))))
        s += rng.uniform(0.35, 1.5)


# ---------------------------------------------------------------------------------------------------- iron and timber on the face
def bar(heap, a, b, r, family, tone=1.0, sides=6):
    """A round bar from a to b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = unit(b - a)
    e = unit(np.cross(d, (0, 0, 1.0) if abs(d[2]) < 0.9 else (1.0, 0, 0)))
    f = np.cross(d, e)
    w = np.linspace(0, 2 * np.pi, sides + 1)
    ring = [e * math.cos(v) + f * math.sin(v) for v in w]
    heap.sheet([[p + o * r for o in ring] for p in (a, b)], [ring, ring], family, tone)
    for p, s in ((a, -1), (b, 1)):
        heap.face([p + o * r for o in ring[:-1]], d * s, family, tone)


def torus(heap, c, look, down, r, thick, family, tone=1.0, n=14, sides=6):
    """A ring of iron or a tyre: its middle, the way its flat side looks."""
    look = unit(look)
    e = unit(np.asarray(down, float) - look * (np.asarray(down, float) @ look))
    f = np.cross(look, e)
    p, m = [], []
    for v in np.linspace(0, 2 * np.pi, n + 1):
        o = e * math.cos(v) + f * math.sin(v)
        turn = np.linspace(0, 2 * np.pi, sides + 1)
        p.append([np.asarray(c) + o * (r + thick * math.cos(w)) + look * thick * math.sin(w) for w in turn])
        m.append([o * math.cos(w) + look * math.sin(w) for w in turn])
    heap.sheet(p, m, family, tone)


def fittings(heap, q, rng):
    """What hangs on the face: mooring rings, ladders let into the coping, and posts of tarred oak with a tyre on a chain where the boats come in."""
    k, up = q['face'], np.array([0, 0, 1.0])
    for x in q['rings']:
        u, inland = across(x)
        p = np.r_[on_face(x, -spec.QUAY_STONE['front'] - 0.04), q['ring']['z']]
        heap.box((p, np.array([np.r_[u, 0], np.r_[inland, 0], up])), (0.16, 0.05, 0.16), 'iron', 1.0, 0.01)
        torus(heap, p - np.r_[inland, 0] * 0.06 - up * q['ring']['r'], np.r_[-inland, 0.25], -up, q['ring']['r'], 0.017, 'iron', 0.9)
        heap.face([p + np.r_[u * s - inland * 0.004, 0] - up * z for s, z in ((-0.05, 0.09), (0.05, 0.09), (0.03, 0.4), (-0.02, 0.5))], np.r_[-inland, 0], 'rust', 1.0)
    for x in q['ladders']:
        u, inland = across(x)
        o, w = q['ladder'], np.r_[u, 0]
        out = np.r_[on_face(x, -spec.QUAY_STONE['front'] - o['out']), 0.0]
        for s in (-1, 1):
            foot, head = out + w * s * o['wide'] / 2 + up * o['foot'], out + w * s * o['wide'] / 2 + up * o['head']
            back = np.r_[on_face(x, -spec.QUAY_STONE['front'] + o['over']), 0.0] + w * s * o['wide'] / 2
            bend = head + np.r_[inland, 0] * 0.14 + up * 0.1
            bar(heap, foot, head, 0.026, 'iron'); bar(heap, head, bend, 0.026, 'iron')
            bar(heap, bend, back + up * (o['head'] + 0.1), 0.026, 'iron'); bar(heap, back + up * (o['head'] + 0.1), back + up * spec.QUAY_Z, 0.026, 'iron')
        for z in np.arange(o['foot'] + 0.12, spec.QUAY_Z - 0.05, o['rung']):
            bar(heap, out - w * o['wide'] / 2 + up * z, out + w * o['wide'] / 2 + up * z, 0.017, 'iron', 0.9)
    for i, x in enumerate(q['posts']):
        u, inland = across(x)
        o, axes = q['post'], np.array([np.r_[u, 0], np.r_[inland, 0], up])
        c = np.r_[on_face(x, -spec.QUAY_STONE['front'] - 0.05 - o['thick'] / 2), (o['foot'] + o['head']) / 2]
        heap.box((c, axes), (o['thick'], o['thick'], o['head'] - o['foot']), 'tar', rng.uniform(0.92, 1.08), 0.025)
        for z in (0.25, 0.72):
            heap.box((np.r_[c[:2], z], axes), (o['thick'] + 0.03, o['thick'] + 0.03, 0.05), 'iron', 0.9)
        if i % 2 == 0:
            m = np.r_[c[:2] - inland * (o['thick'] / 2 + 0.09), 0.48]
            torus(heap, m, np.r_[-inland, 0], -up, 0.2, 0.085, 'rubber', 1.0, 16, 8)
            for s in (-1, 1):
                bar(heap, m + up * 0.2 + np.r_[u * s * 0.06, 0], np.r_[c[:2] - inland * o['thick'] / 2 + u * s * 0.06, 0.93], 0.011, 'iron', 1.0, 4)


# ---------------------------------------------------------------------------------------------------- the steps to the water
def water_steps(q):
    """The steps down along the face, as (outline, top) from the uppermost to the landing over the water. Read by what is drawn and by what stops a body (harbour.quay_steps)."""
    s, out = q['steps'], []
    x, z = s['x'], spec.QUAY_Z + spec.QUAY_STONE['lip']
    v0, v1 = -spec.QUAY_STONE['front'], -spec.QUAY_STONE['front'] - s['wide']
    n = s['count']
    for i in range(n):
        z -= s['rise']
        long = s['going'] if i < n - 1 else s['landing']
        out.append((np.array([on_face(x, v0), on_face(x, v1), on_face(x + long, v1), on_face(x + long, v0)]), z))
        x += long
    return out


def lay_steps(heap, q, rng):
    """Each step a slab on courses of the quay's own stone; the lower ones are under the sea at high water, and green."""
    s, foot = q['steps'], spec.QUAY_STONE['foot']
    down = water_steps(q)
    for i, (c, z) in enumerate(down):
        wet = z < spec.QUAY_STONE['weed'] + 0.02
        c = np.array(c)
        u = unit(c[2] - c[1])
        out = unit(c[1] - c[0])
        a, b = c[1] + out * 0.04 , c[2] + out * 0.04 + u * 0.03                            # the slab stands out over the face of the block and over the next riser
        r = 0.03
        family = 'quay_wet' if wet else 'quay_edge'
        tone = float(rng.choice(q['tones']))
        cs = [c[0] - u * 0.002, a - u * 0.002, b, c[3] + u * 0.03]
        inner = [cs[0], cs[1] - out * 1.2 * r, cs[2] - out * 1.2 * r - u * 1.2 * r, cs[3] - u * 1.2 * r]
        dish = rng.uniform(0.004, 0.016)
        mid = np.mean(inner, axis=0)
        for k in range(4):
            heap.add([[(*inner[k], z), (*inner[(k + 1) % 4], z), (*mid, z - dish)]], (0, 0, 1.0), family, tone)
        for p0, p1, i0, i1, look in ((cs[1], cs[2], inner[1], inner[2], out), (cs[2], cs[3], inner[2], inner[3], u)):
            heap.sheet([[(*p0, z - 0.13), (*p1, z - 0.13)], [(*p0, z - r), (*p1, z - r)], [(*i0, z), (*i1, z)]], [[(*look, 0.0)] * 2, [unit((*look, 0.4))] * 2, [(0, 0, 1.0)] * 2], family, tone * 0.95)
            heap.face([(*p0, z - 0.13), (*p1, z - 0.13), (*(p1 - look * 0.1), z - 0.13), (*(p0 - look * 0.1), z - 0.13)], (0, 0, -1.0), family, tone, [0.4] * 4)
        n = max(1, round((z - 0.13 - foot) / 0.34))                                          # what carries it: blocks to the front, and to the next step
        levels = np.linspace(foot, z - 0.13, n + 1)
        quads = np.array([[(*c[1], h0 + 0.006), (*c[2], h0 + 0.006), (*c[2], h1 - 0.006), (*c[1], h1 - 0.006)] for h0, h1 in zip(levels, levels[1:])])
        green = levels[1:] <= spec.QUAY_STONE['weed'] + 0.12
        for family, own in (('quay_wet', green), ('quay_face', ~green)):
            heap.blocks(quads[own], np.tile((*out, 0.0), (own.sum(), 1)), rng.uniform(0.008, 0.02, own.sum()), 0.02, family, rng.choice(q['tones'], own.sum()), 0.004, rng)
        heap.face([(*c[1], foot), (*c[2], foot), (*c[2], z - 0.1), (*c[1], z - 0.1)], (*out, 0.0), 'quay_face_b', 0.7, [0.5] * 4)
        low = down[i + 1][1] if i + 1 < len(down) else foot
        heap.face([(*c[2], low), (*c[3], low), (*c[3], z - 0.1), (*c[2], z - 0.1)], (*u, 0.0), 'quay_wet' if wet else 'quay_face', tone * 0.86)
        if i == 0:
            side = c[0] - u * 0.002, c[1] - u * 0.002
            heap.face([(*side[0], foot), (*side[1], foot), (*side[1], z - 0.02), (*side[0], z - 0.02)], (*-u, 0.0), 'quay_face_b', 0.75, [0.6] * 4)
            heap.face([(*cs[0], z - 0.13), (*cs[1], z - 0.13), (*cs[1], z - r), (*inner[1], z), (*inner[0], z)], (*-u, 0.0), 'quay_edge', tone * 0.95)
            quads = np.array([[(*(c[0] + (c[1] - c[0]) * f0 + out * 0.006), h0 + 0.006), (*(c[0] + (c[1] - c[0]) * f1 - out * 0.006), h0 + 0.006),
                               (*(c[0] + (c[1] - c[0]) * f1 - out * 0.006), h1 - 0.006), (*(c[0] + (c[1] - c[0]) * f0 + out * 0.006), h1 - 0.006)]
                              for j, (h0, h1) in enumerate(zip(levels, levels[1:])) for f0, f1 in ((0.0, 0.42 + 0.2 * (j % 2)), (0.42 + 0.2 * (j % 2), 1.0))])
            green = np.repeat(green, 2)
            for family, own in (('quay_wet', green), ('quay_face', ~green)):
                heap.blocks(quads[own], np.tile((*-u, 0.0), (own.sum(), 1)), rng.uniform(0.008, 0.02, own.sum()), 0.02, family, rng.choice(q['tones'], own.sum()), 0.004, rng)


def roof_stair_sides(heap, t, q):
    """The stones beside the stair to the shed roofs: the ramp of the ground under it is wider than the stair, so blocks lie on it that step down with the treads; and the buttress that closes
    the pit between the roof and the wall of the lane (its body: parts/harbour.py)."""
    k, rng = q['roof_stair'], seeded('stones beside the roof stair')
    stone = L.STAIR_WALL['all']['stone']

    def lay(x0, x1, y0, y1, low, top):
        n = max(1, int(round((top - low) / k['course'])))
        for i, (z0, z1) in enumerate(zip(np.linspace(low, top, n + 1), np.linspace(low, top, n + 1)[1:])):
            m = x0 + (x1 - x0) * rng.uniform(0.4, 0.6)
            for a, b in ((x0, m), (m, x1)):
                heap.box((((a + b) / 2, (y0 + y1) / 2, (z0 + z1) / 2), np.eye(3)), (b - a - 0.012, y1 - y0 - 0.012, z1 - z0 - 0.006), stone, float(rng.choice(q['tones'])), 0.015, (-1, 1) if i < n - 1 else (-1,))
        heap.box((((x0 + x1) / 2, (y0 + y1) / 2, (low + top) / 2 - 0.015), np.eye(3)), (x1 - x0 - 0.05, y1 - y0 - 0.05, top - low - 0.03), 'joint', 1.05, covered=(-1,))
    ys = np.linspace(*k['y'], k['blocks'] + 1)
    for side in (-1, 1):
        x0, x1 = sorted(k['x'] + side * v for v in k['off'])
        for ya, yb in zip(ys, ys[1:]):                                                       # from the head down
            lay(x0, x1, yb, ya, k['low'], float(T.surface(t['Hc'], np.array([k['x']]), np.array([ya]))[0]) + k['over'])
    lay(*k['pit'])


def shed_roofs(heap, blds, taken, q, rng):
    """The walked roofs of the boat sheds in slabs, one pavement over the three and the joints between them: a bare sheet showed neither its size nor where one shed ends."""
    k = q['roofs']
    sheds = [b for b in blds if b.get('tag') in k['of']]
    whole = unary_union([b['poly'] for b in sheds]).buffer(k['close'], join_style='mitre').buffer(-k['close'] - k['rim'], join_style='mitre')
    f = Frame(next(b for b in sheds if b['tag'] == 'shed1'))
    l = spec.LOFT
    loft = Polygon([f.pt(u, v) for u, v in ((l['u0'], l['v0']), (l['u1'], l['v0']), (l['u1'], l['v1']), (l['u0'], l['v1']))]).buffer(0.02)
    free = whole.difference(unary_union([loft, *taken]))
    f = Frame(next(b for b in sheds if b['tag'] == 'shed2'))
    for part in shapely.get_parts(shapely.constrained_delaunay_triangles(free)):             # one bed, so that the joints have one colour over the three roofs and what closes them
        heap.face(np.c_[np.asarray(part.exterior.coords)[:3], np.full(3, spec.SHEDROOF_Z + 0.014)], (0, 0, 1.0), 'quay', q['bed'])
    v, before = -1.0, None
    while v < 10.0:
        deep = rng.uniform(*k['deep'])
        cuts = along_row(24.0, k['long'], rng, before) - 12.0
        before = cuts + 12.0
        for a, b in zip(cuts, cuts[1:]):
            shape = Polygon([f.pt(a, v), f.pt(b, v), f.pt(b, v + deep), f.pt(a, v + deep)]).buffer(-q['joint'] / 2, join_style='mitre').intersection(free)
            for part in shapely.get_parts(shape):
                for part in laid_flags(part.buffer(-0.04).buffer(0.04, join_style='mitre') if part.geom_type == 'Polygon' else part, f.t):
                    if part.area < q['least'] or part.interiors:
                        continue
                    paver(heap, part, np.array(part.centroid.coords[0]), (0.0, 0.0, spec.SHEDROOF_Z + 0.01), q, 'quay_face' if rng.random() < q['other'] else 'quay_b', float(rng.choice(q['tones'])), rng)
        v += deep


# ---------------------------------------------------------------------------------------------------- the mole
def mole_line():
    """(s -> the point of the middle of the mole, the way to its left there), its length and the metres at the points of its line (harbour.pier_and_harbour)."""
    pts = spline(spec.MOLE, 60)
    along = np.r_[0.0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    slope = np.gradient(pts, along, axis=0)

    def line(s):
        p = np.array([np.interp(s, along, pts[:, k]) for k in (0, 1)])
        u = unit([np.interp(s, along, slope[:, k]) for k in (0, 1)])
        return p, np.array([-u[1], u[0]])
    return line, along[-1], along


def mole(heap, q, rng):
    """The mole as a built thing: slabs along both edges and flags between them, its faces in blocks, and on the sea side lengths of parapet with a post at each end."""
    line, total, along = mole_line()
    m, w, half, top = q['mole'], spec.MOLE_WALL, spec.MOLE_WIDTH / 2, spec.MOLE_TOP
    at = lambda s, v: line(s)[0] + line(s)[1] * v
    widths = np.r_[-half - m['proud'], -half + m['edge'], np.linspace(-half + m['edge'], half - m['edge'], m['rows'] + 1)[1:-1], half - m['edge'], half + m['proud']]
    before = None
    for i, (v0, v1) in enumerate(zip(widths, widths[1:])):
        rim = i in (0, len(widths) - 2)
        cuts = along_row(total, m['rim_long'] if rim else m['long'], rng, before)
        before = cuts
        for a, b in zip(cuts, cuts[1:]):
            corners = [at(a, v0), at(b, v0), at(b, v1), at(a, v1)]
            shape = Polygon(corners).buffer(-q['joint'] / 2, join_style='mitre')
            paver(heap, shape, np.mean(corners, axis=0), (0.0, 0.0, top + (0.006 if rim else 0.0)), q, 'quay_face_b' if rng.random() < q['other'] else 'quay_face' if rim else 'quay_b', float(rng.choice(q['tones'])), rng)
    ss = np.linspace(0.0, total, 80)                                                        # the bed under the joints
    heap.sheet([[(*at(s, v), top - 0.004) for s in ss] for v in (half, -half)], [[(0, 0, 1.0)] * len(ss)] * 2, 'quay', q['bed'])
    levels = courses(spec.QUAY_STONE['foot'], top - 0.02, m['course'], rng)
    for side in (-1, 1):
        block_face(heap, lambda s: (at(s, side * half), line(s)[1] * side), 0.0, total, levels, spec.QUAY_STONE['weed'], q['tones'], rng, m['block'], q['face']['relief'])
        ss = np.linspace(0.0, total, 80)
        heap.sheet([[(*at(s, side * (half - 0.004)), h) for s in ss] for h in (spec.MOLE_FOOT, spec.QUAY_STONE['weed'], top)], [[(*line(s)[1] * side, 0.0) for s in ss]] * 3, 'quay_face_b', 0.75, 0.55)
    for s, sign in ((0.0, -1.0), (total, 1.0)):                                              # its two ends
        out = line(s)[1][::-1] * (1.0, -1.0) * sign
        block_face(heap, lambda v: (at(s, v), out), -half, half, levels, spec.QUAY_STONE['weed'], q['tones'], rng, m['block'], q['face']['relief'])
        heap.sheet([[(*(at(s, v) - out * 0.004), h) for v in (-half, half)] for h in (spec.MOLE_FOOT, top)], [[(*out, 0.0)] * 2] * 2, 'quay_face_b', 0.75, 0.55)
    off = -half + w['thick'] / 2 + 0.05                                                      # the sea side is on the right hand of the line, which goes from the west to the east
    n, first = len(along) - 1, None
    for i in range(n + 1):
        stands = i < n and (i + w['phase']) % w['every'] < w['run']
        if stands and first is None:
            first = i
        if not stands and first is not None:
            parapet(heap, lambda s, v: at(s, off + v), lambda s: line(s)[1], along[first], along[i], top, w, q, rng)
            first = None


def parapet(heap, at, left, s0, s1, top, w, q, rng):
    """A length of the parapet: two faces in courses, a coping of slabs, a post at each end a little wider and higher than the wall."""
    high, half = w['height'] - w['cap'], w['thick'] / 2
    a0, a1 = s0 + w['pier'] / 2, s1 - w['pier'] / 2
    for side in (-1, 1):
        block_face(heap, lambda s: (at(s, side * half), left(s) * side), a0, a1, courses(top, top + high, (0.2, 0.3), rng), 0.0, q['tones'], rng, (0.35, 0.7), (0.01, 0.025))
        ss = np.linspace(a0, a1, 8)
        heap.sheet([[(*at(s, side * (half - 0.003)), h) for s in ss] for h in (top, top + high)], [[(*left(s) * side, 0.0) for s in ss]] * 2, 'quay_face_b', 0.75, 0.6)
    frame = lambda s, z: (np.r_[at(s, 0.0), z], np.array([np.r_[left(s)[1], -left(s)[0], 0.0], np.r_[left(s), 0.0], (0, 0, 1.0)]))
    cuts = along_row(a1 - a0, (0.7, 1.1), rng) + a0
    for a, b in zip(cuts, cuts[1:]):
        heap.box(frame((a + b) / 2, top + high + w['cap'] / 2 + rng.uniform(-0.004, 0.004)), (b - a - 0.008, w['thick'] + 0.14, w['cap']), 'quay_edge', float(rng.choice(q['tones'])) * 0.9, 0.025)
    for s in (a0, a1):
        for z0, z1 in zip(*[iter(np.repeat(np.linspace(top, top + high + 0.06, 4), 2)[1:-1])] * 2):
            heap.box(frame(s, (z0 + z1) / 2), (w['pier'], w['thick'] + 0.16, z1 - z0 - 0.008), 'quay_face', float(rng.choice(q['tones'])), 0.02)
        heap.box(frame(s, top + high + 0.06 + w['cap'] / 2), (w['pier'] + 0.12, w['thick'] + 0.28, w['cap']), 'quay_edge', float(rng.choice(q['tones'])) * 0.9, 0.03)


# ---------------------------------------------------------------------------------------------------- the pier
def timber_pier(heap, q, rng):
    """The pier in timber: planks with gaps, each a little longer or shorter than the next, two bolts at each end, a low beam along both sides that a foot feels before the edge, and a pair of
    posts with rope at its head."""
    k, x0, y0 = q['pier'], spec.PIER_X, T.quay_face(spec.PIER_X)
    up, axes = np.array([0, 0, 1.0]), np.eye(3)
    (g0, g1), proud = spec.QUAY_STONE['gaps'][0], spec.QUAY_STONE['front'] + spec.QUAY_STONE['proud']
    sill = [on_face(g0 - 0.6, 0.4), on_face(g0 - 0.6, -proud + 0.3), on_face(g1 + 0.6, -proud + 0.3), on_face(g1 + 0.6, 0.4)]                 # stone under its first planks, across the gap of the coping
    heap.face([(*p, spec.QUAY_Z - 0.075) for p in sill], up, 'quay_face_b', 0.8, [0.6] * 4)
    for a, b in ((g0 - 0.6, x0 - 1.24), (x0 + 1.24, g1 + 0.6)):                              # and up to the paving beside them
        heap.box(((*on_face((a + b) / 2, -0.12), spec.QUAY_Z - 0.03), np.eye(3)), (b - a, 0.5, 0.07), 'quay', q['bed'])
    y, far = y0, y0 - spec.PIER_LEN - 0.2
    west, east, z = x0 - 1.2, x0 + 1.2, spec.QUAY_Z + 0.012                                      # the planks as one floor for the feet: the middle of their tops
    heap.trod += [np.array([(west, y, z), (east, y, z), (east, far, z)]), np.array([(west, y, z), (east, far, z), (west, far, z)])]
    while y - k['plank'][0] > far:
        deep = min(rng.uniform(*k['plank']), y - far)
        left, right = (1.2 + rng.uniform(*k['ends']) for _ in range(2))
        c = np.array([x0 + (right - left) / 2, y - deep / 2, spec.QUAY_Z - k['thick'] / 2 + rng.uniform(0.008, 0.015)])
        turn = rng.uniform(-0.006, 0.006)
        ax = np.array([(math.cos(turn), math.sin(turn), 0), (-math.sin(turn), math.cos(turn), 0), up])
        heap.box((c, ax), (left + right, deep - k['gap'], k['thick']), 'deck', float(rng.choice(k['tones'])), 0.008)
        for s in (-1.1, 1.1):
            for d in (-0.25, 0.25):
                b = np.array([x0 + s, y - deep / 2 + d * deep, spec.QUAY_Z + 0.014])
                heap.face([b + (0.016 * math.cos(v), 0.016 * math.sin(v), 0.002) for v in np.arange(6) * np.pi / 3], up, 'iron', 1.0)
        y -= deep
    for s in (-1, 1):
        for a, b in k['kerbs']:
            heap.box(((x0 + s * 1.14, y0 - (a + b) / 2, spec.QUAY_Z + 0.055), axes), (0.11, b - a, 0.1), 'deck', float(rng.choice(k['tones'])) * 0.85, 0.018)
        p = np.array([x0 + s * k['post'][0], far + 0.35, 0.0])
        bar(heap, p + up * 0.3, p + up * (spec.QUAY_Z + k['post'][2]), k['post'][1], 'tar', 1.0, 12)
        torus(heap, p + up * (spec.QUAY_Z + k['post'][2] - 0.05), up, (1.0, 0, 0), k['post'][1], 0.02, 'iron', 1.0, 14, 6)
        for i in range(4):
            torus(heap, p + up * (spec.QUAY_Z + 0.24 + 0.045 * i), up + (0.03, 0.02, 0), (1.0, 0, 0), k['post'][1] + 0.02, 0.022, 'rope', 0.95 + 0.05 * (i % 2), 14, 6)


# ---------------------------------------------------------------------------------------------------- the crane
def wheel(heap, c, axis, r, teeth, rng):
    """A toothed wheel of iron on its `axis`."""
    axis = unit(axis)
    e = unit(np.cross(axis, (0, 0, 1.0)))
    f = np.cross(axis, e)
    torus(heap, c, axis, e, r, 0.025, 'iron', 1.1, 20, 6)
    for v in np.arange(6) * np.pi / 3:
        bar(heap, c, c + (e * math.cos(v) + f * math.sin(v)) * r, 0.016, 'iron', 1.0, 5)
    for v in np.arange(teeth) * 2 * np.pi / teeth:
        o = e * math.cos(v) + f * math.sin(v)
        heap.box((c + o * (r + 0.035), np.array([o, np.cross(axis, o), axis])), (0.04, 0.035, 0.05), 'iron', 1.1)


def crane(heap, q, rng):
    """The hand crane over the slipway: an oak post in a drum of stone, a jib of two timbers held by iron rods, a winch with two wheels and a crank; what hangs from it is crane_hook."""
    k, up = q['crane'], np.array([0, 0, 1.0])
    c = np.array([*k['at'], spec.QUAY_Z])
    ax = np.eye(3)
    n = 10
    for i, (r, z0, z1) in enumerate(((k['drum'], 0.0, 0.26), (k['drum'] - 0.07, 0.26, 0.5))):              # the drum: wedges of stone in two courses
        for a in np.arange(n) * 2 * np.pi / n + 0.3 * i:
            b = a + 2 * np.pi / n - 0.02
            o = np.array([math.cos((a + b) / 2), math.sin((a + b) / 2), 0.0])
            p, s = c + np.array([math.cos(a), math.sin(a), 0]) * r, c + np.array([math.cos(b), math.sin(b), 0]) * r
            tone = float(rng.choice(q['tones']))
            heap.blocks([[p + up * z0, s + up * z0, s + up * (z1 - 0.01), p + up * (z1 - 0.01)]], [o], 0.015, 0.02, 'quay_face', np.array([tone]))
            heap.face([p + up * (z1 - 0.012) - o * 0.012, s + up * (z1 - 0.012) - o * 0.012, c + up * (z1 - 0.012)], up, 'quay_face', tone * 0.92)
            q0, q1 = (c + (v - c) * (1 - 0.035 / r) for v in (p, p + (s - p) * 1.08))                    # what is seen in the joint between two wedges
            heap.face([q0 + up * z0, q1 + up * z0, q1 + up * (z1 - 0.005), q0 + up * (z1 - 0.005)], o, 'joint', 0.8)
    head = k['head'] - spec.QUAY_Z
    heap.box((c + up * (0.45 + head) / 2, ax), (0.3, 0.3, head - 0.45), 'tar', 1.05, 0.035)
    for z in (0.62, 1.55, 2.5, head - 0.18):
        heap.box((c + up * z, ax), (0.335, 0.335, 0.07), 'iron', 1.1, 0.01)
    heap.box((c + up * (head + 0.05), ax), (0.4, 0.4, 0.1), 'iron', 1.0, 0.03)
    tip, foot = c + np.array([k['reach'], 0, k['tip'] - spec.QUAY_Z]), c + np.array([0.12, 0, 1.0])
    for s in (-0.13, 0.13):                                                                  # the jib: two timbers with blocks between them, a strut under it, two rods over it
        d = np.array([0, s, 0])
        heap.beam(foot + d * 1.6, tip + d, (0.1, 0.17), 'tar', 1.1, 0.012)
        heap.beam(c + up * 2.55 + d * 1.35, foot + (tip - foot) * 0.5 + d, (0.08, 0.1), 'tar', 1.0, 0.012)
        bar(heap, c + up * (head - 0.18) + d, tip + d + up * 0.05, 0.02, 'iron')
        bar(heap, c + up * (head - 0.18) + d, foot + (tip - foot) * 0.6 + d + up * 0.05, 0.016, 'iron')
    for f in (0.25, 0.5, 0.78):
        heap.beam(foot + (tip - foot) * f - (0, 0.17, 0), foot + (tip - foot) * f + (0, 0.17, 0), (0.06, 0.06), 'iron', 1.0, 0.012)
    torus(heap, tip, (0, 1.0, 0), up, 0.13, 0.03, 'iron', 1.1, 18, 6)                          # the sheave
    bar(heap, tip - (0, 0.18, 0), tip + (0, 0.18, 0), 0.025, 'iron')
    w = c + np.array([-0.32, 0, 1.0])                                                        # the winch on the landward side
    for z in (0.7, 1.4):                                                                     # its frame: two straps round the post with ears, a stay from each ear to the bearing of the drum
        heap.box((c + up * z, ax), (0.36, 0.62, 0.1), 'iron', 1.1, 0.012)
        for s in (-1, 1):
            heap.beam(c + (-0.12, s * 0.27, z), w + (0, s * 0.27, 0), (0.045, 0.08), 'iron', 1.05, 0.012)
            bar(heap, c + (-0.12, s * 0.27, z), c + (-0.12, s * 0.325, z), 0.028, 'iron', 1.3, 6)
    for s in (-1, 1):
        heap.box((w + (0, s * 0.27, 0), ax), (0.16, 0.07, 0.16), 'iron', 1.15, 0.02)
        heap.beam(w + (0, s * 0.27, 0), w + (-0.3, s * 0.27, 0.27), (0.04, 0.06), 'iron', 1.05, 0.012)
        heap.box((w + (-0.3, s * 0.27, 0.27), ax), (0.1, 0.06, 0.1), 'iron', 1.15, 0.015)
    bar(heap, w - (0, 0.3, 0), w + (0, 0.39, 0), 0.03, 'iron', 1.1, 8)
    bar(heap, w - (0, 0.24, 0), w + (0, 0.24, 0), 0.11, 'rope', 0.95, 12)
    for y in np.linspace(-0.2, 0.2, 8):
        torus(heap, w + (0, y, 0), (0.02, 1.0, 0), up, 0.115, 0.024, 'rope', 0.9 + 0.1 * (y > 0), 12, 5)
    wheel(heap, w + (0, 0.37, 0), (0, 1.0, 0), 0.3, 26, rng)
    pin = w + np.array([-0.3, 0.37, 0.27])
    wheel(heap, pin, (0, 1.0, 0), 0.09, 9, rng)
    bar(heap, pin - (0, 0.75, 0), pin + (0, 0.14, 0), 0.022, 'iron')
    for y, s in ((0.14, 1), (-0.75, -1)):                                                    # a crank to each side
        arm = pin + (0, y, 0) + np.array([-0.12, 0, -0.26]) * s
        bar(heap, pin + (0, y, 0), arm, 0.018, 'iron')
        bar(heap, arm, arm + (0, 0.24 * s, 0), 0.022, 'deck')
    bar(heap, w + (0.05, 0, 0.12), tip + (-0.05, 0, 0.14), 0.013, 'rope')


def crane_hook(m):
    """What hangs from the crane's sheave: the rope, the block and the hook, polygons that swing slowly in the wind of the storm (Mesh.hung)."""
    k = spec.QUAYSIDE['crane']
    drop = np.array([k['at'][0] + k['reach'] + 0.13, k['at'][1], k['tip']])
    hook = np.array([*drop[:2], k['hook']])
    rope, tar, iron = (np.array(L.STONES[name][1]) * shade for name, shade in (('rope', 1.0), ('tar', 1.1), ('iron', 1.0)))
    with m.hung(LOAD, None, below(drop)):
        with m.part('cloth', False):
            m.tube(drop, hook + (0, 0, 0.3), 0.013, 0.013, tuple(rope), n=5, cap=False)
        with m.part('wood', False):
            for z0, z1, r0, r1 in ((0.06, 0.09, 0.045, 0.07), (0.09, 0.27, 0.07, 0.07), (0.27, 0.30, 0.07, 0.045)):      # the block, its edges taken off
                m.tube(hook + (0, 0, z0), hook + (0, 0, z1), r0, r1, tuple(tar), n=8)
        with m.part('iron', False):
            m.tube(hook + (0, -0.08, 0.2), hook + (0, 0.08, 0.2), 0.03, 0.03, tuple(iron), n=8)
            line = [(0.0, 0.08), (0.0, 0.02), *((0.075 * math.sin(v), -0.075 - 0.075 * math.cos(v)) for v in np.linspace(1.2 * np.pi, 2.4 * np.pi, 13))]
            line = np.array(line)               # from the shank round under the load to the open tip, over x and z; its corners cut, so the shank runs into the curve
            line = np.concatenate([line[:1], np.stack([0.75 * line[:-1] + 0.25 * line[1:], 0.25 * line[:-1] + 0.75 * line[1:]], 1).reshape(-1, 2), line[-1:]])
            way = np.gradient(line, axis=0)
            way /= np.linalg.norm(way, axis=1)[:, None]
            thick = np.interp(np.linspace(0.0, 1.0, len(line)), (0.0, 0.4, 0.75, 1.0), (0.015, 0.02, 0.018, 0.008))
            turn = np.arange(7) * np.pi / 3     # one skin over the whole line: tubes end to end left a notch at every joint
            rings = [[hook + (x + r * math.cos(a) * dz, r * math.sin(a), z - r * math.cos(a) * dx) for a in turn] for (x, z), (dx, dz), r in zip(line, way, thick)]
            for a, b in zip(rings, rings[1:]):
                for k in range(6):
                    m.quad(tuple(a[k]), tuple(a[k + 1]), tuple(b[k + 1]), tuple(b[k]), tuple(iron))
            for k in range(1, 5):               # the tip
                m.tri(tuple(rings[-1][0]), tuple(rings[-1][k]), tuple(rings[-1][k + 1]), tuple(iron))


def quayside_of(t, blds, taken):
    """The quay's edge and floor as stones: (triangles, normals, shades of the corners, family of each, tone of each), as flights.stairs_of, and the tops that a foot stands on; `taken`: what stands on the quay (Polygons)."""
    q = spec.QUAYSIDE
    heap, rng = Heap(), seeded('the edge of the quay')
    relief = Relief(t, (min(q['x'][0], spec.MOLE[0][0]) - 3.0, min(y for _x, y in spec.MOLE) - 3.0, max(x for x, _y in spec.MOLE) + 3.0, T.quay_face(11.0) + q['inland'] + 0.5), L.STONE_SHADE['cell'])
    taken = [(s, high) for s, high in taken if high > spec.QUAY_Z]
    for shape, high in taken:
        relief.put(shape, high)
    for g0, g1 in stretches(spec.QUAY_STONE['gaps'], *q['edge']):
        xs = np.linspace(g0, g1, 40)
        line = spec.QUAY_STONE['front'] + spec.QUAY_STONE['proud']
        relief.put(Polygon([*(on_face(x, -line) for x in xs), *(on_face(x, 0.0) for x in xs[::-1])]), spec.QUAY_Z + spec.QUAY_STONE['lip'] - 0.002)
    for c, z in water_steps(q):
        relief.put(Polygon(c), z - 0.002)
    line, total, _along = mole_line()
    relief.put(LineString([line(s)[0] for s in np.linspace(0.0, total, 60)]).buffer(spec.MOLE_WIDTH / 2, cap_style='flat'), spec.MOLE_TOP - 0.002)
    pave(heap, t, unary_union([s for s, _high in taken]), q, rng)
    edge_slabs(heap, q, rng)
    front_wall(heap, q, rng)
    fittings(heap, q, rng)
    lay_steps(heap, q, rng)
    timber_pier(heap, q, rng)
    mole(heap, q, rng)
    crane(heap, q, rng)
    shed_roofs(heap, blds, [s for s, high in taken if abs(high - spec.SHEDROOF_Z) < 0.5 and s.area < 6.0], q, rng)
    roof_stair_sides(heap, t, q)
    tris, normals, dims, family, tone = heap.arrays()
    return tris, normals, corner_shade(relief, tris, normals, dims), family, tone, np.array(heap.trod)
