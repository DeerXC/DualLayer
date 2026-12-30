"""The floors of the courts (DESIGN 7.13): a flagged way from every way in to every door, a paved ring round the tree, a strip of grass at the foot of the houses, and calm
beaten earth between. The lines are drawn by hand (land.COURT_FLOORS), the stones are laid by one rule for all courts (land.FLAGGED).
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from .. import land as L, spec, terrain as T
from ..geo import seeded
from ..solids import beacon
from . import tubs

# the places in a triangle where the ground under it is read: shares of its three corners
WITHIN = np.array([(a, b, 10 - a - b) for a in range(11) for b in range(11 - a)]) / 10


def seats(t, court):
    """The stone seats round the trees of a court, as outlines (x, y)."""
    return [tubs.tub_square(tub) for tub in tubs.tubs(t) if tub[2] == 'seat' and court.buffer(0.5).contains(Point(tub[3], tub[4]))]


def way_stones(line, wide, rng):
    """The stones of a way along `line` before they are fitted: rows across it of two or three stones each, a row as long as chance gives it, so no joint goes far."""
    F = L.FLAGGED
    out, s = [], 0.0
    while s < line.length - 0.05:
        long = min(rng.uniform(*F['long']), line.length - s)
        if line.length - s - long < 0.5 * F['long'][0]:                        # the last row takes what would be too short for one of its own
            long = line.length - s
        n = 3 if rng.random() < F['three'] else 2
        cuts = np.r_[0.0, np.sort((np.arange(1, n) + rng.uniform(-0.12, 0.12, n - 1)) / n), 1.0] * wide - wide / 2

        def across(at):
            """The point `at` m along the line, and the way to its left there."""
            a, b = (np.array(line.interpolate(min(max(at + d, 0.0), line.length)).coords[0]) for d in (-0.3, 0.3))
            u = (b - a) / np.linalg.norm(b - a)
            return np.array(line.interpolate(at).coords[0]), np.array([-u[1], u[0]])
        (p, m), (q, n_) = across(s), across(s + long)
        out += [Polygon([p + m * a, q + n_ * a, q + n_ * b, p + m * b]) for a, b in zip(cuts, cuts[1:])]
        s += long
    return out


def ring_stones(centre, seat, rng):
    """The stones of the paved ring round a seat: two courses of wedges, `ring` m wide past the seat's side."""
    F = L.FLAGGED
    c = np.array(centre)
    inner = max(math.hypot(x - c[0], y - c[1]) for x, y in seat.exterior.coords) / math.sqrt(2)
    radii = [0.75 * inner, inner + 0.5 * F['ring'], inner + F['ring']]
    out = []
    for r0, r1 in zip(radii, radii[1:]):
        n = int(round(2 * math.pi * r1 / np.mean(F['long'])))
        a = (np.arange(n + 1) + rng.uniform(0, 1)) * 2 * math.pi / n
        at = lambda r, k: c + r * np.array([math.cos(a[k]), math.sin(a[k])])
        out += [Polygon([at(r0, k), at(r1, k), at(r1, k + 1), at(r0, k + 1)]) for k in range(n)]
    return out


def court_of_the_light():
    """(stones, grass) of the court before the lighthouse's door: flags in rings round the shaft (spec.BEACON `paved`), no joint of a ring over one of the ring within it but by chance, and at the
    foot of the wall a strip that is left to the grass."""
    F, S, Q = L.FLAGGED, spec.BEACON, spec.BEACON['paved']
    rng = seeded('court floor', 'lighthouse')
    (a, b), high = Q['turn'], spec.LIGHT['floor']
    ring = lambda r0, r1, d0, d1: Polygon([beacon.tower_at(r, d, 0.0)[:2] for r, turn in ((r0, np.linspace(d0, d1, 5)), (r1, np.linspace(d1, d0, 5))) for d in turn])
    edge = Polygon(beacon.court_plan()).buffer(-S['wall']['thick'], join_style='mitre')
    room = edge.buffer(-Q['strip'], join_style='mitre')
    mouth = ring(0.0, Q['mouth'][2], *Q['mouth'][:2])      # the ground falls with the road before the door: flags there lay like loose tiles. No flag is cut at its side: whole ones end the paving
    stones, r = [], Q['inner']
    while r < max(far for _deg, far in S['court']):
        d = a
        while d < b - 1.0:
            end = d + math.degrees(rng.uniform(*Q['long']) / (r + Q['rows'] / 2))
            end = b if b - end < math.degrees(0.5 * Q['long'][0] / r) else end
            q = ring(r, r + Q['rows'], d, end).buffer(-F['joint'] / 2).intersection(room)
            q = max(shapely.get_parts(q), key=lambda p: p.area, default=q)
            q = q.buffer(-F['worn'], join_style='mitre').buffer(F['worn'], quad_segs=1)
            colour = Q['colours'][rng.integers(len(Q['colours']))]
            if q.geom_type == 'Polygon' and q.area >= F['least'] and not mouth.contains(q.centroid):
                stones.append((q.simplify(0.01), colour, high, (F['tilt'], F['proud'])))
            d = end
        r += Q['rows']
    walled = unary_union([ring(0.0, 9.0, d0, d1) for d0, d1, _foot in S['walls']])
    return stones, [edge.difference(room).intersection(walled)]


def hall_flags():
    """The flags of the market hall (land.HALL_FLOOR): beaten earth between inside walls read as a yard with a roof."""
    F, (cx, cy) = L.HALL_FLOOR, spec.HALL['c']
    rng = seeded('court floor', 'hall')
    half_w, half_d = spec.HALL['w'] / 2 - F['wall'], spec.HALL['d'] / 2 - F['wall']
    room, j, out = shapely.box(cx - half_w, cy - half_d, cx + half_w, cy + half_d), F['joint'] / 2, []
    for row in range(math.ceil(2 * half_d / F['deep'])):
        y = cy - half_d + row * F['deep']
        for k in range(math.ceil(2 * half_w / F['long']) + 1):
            x = cx - half_w + (k - 0.5 * (row % 2)) * F['long']
            q = shapely.box(x + j, y + j, x + F['long'] - j, y + F['deep'] - j).intersection(room)
            colour = F['colours'][rng.integers(len(F['colours']))]
            if q.area >= L.FLAGGED['least']:
                out.append((q, colour, spec.SQUARE_Z, (L.FLAGGED['tilt'], L.FLAGGED['proud'])))
    return out


def lay_floors(t, blds):
    """(stones, grass): the stones of the floors, each a Polygon with its colour, the height of its court and how much it may tilt and stand proud, and the strips of grass as one shape. A stone laid later is cut by those laid before it, the
    ways first and the ring after them; what is left smaller than `least` m², or lies less than `inside` of itself in the court, is not laid."""
    F = L.FLAGGED
    houses = [b['poly'] for b in blds]
    flights = unary_union([LineString(w['p']).buffer(w['w'] / 2 + 0.36, cap_style='flat') for w in t['ways'] if w['kind'] == 'stair'])    # the flights with their cheeks
    stones, grass = court_of_the_light()
    for name, floor in L.COURT_FLOORS.items():
        court = Polygon(L.COURTS[name]['at'])
        rng = seeded('court floor', name)
        held = seats(t, court)
        room = court.buffer(F['past']).difference(unary_union(houses + held + [flights]))
        laid = [q for line in floor['ways'] for q in way_stones(LineString(line), floor.get('wide', F['wide']), rng)]
        for seat in held:
            laid += ring_stones(seat.centroid.coords[0], seat, rng)
        taken = Polygon()
        for q in laid:
            q = q.buffer(-F['joint'] / 2).intersection(room).difference(taken)
            q = max(shapely.get_parts(q), key=lambda p: p.area, default=q)
            q = q.buffer(-F['worn'], join_style='mitre').buffer(F['worn'], quad_segs=1)      # its corners are worn off
            colour = F['colours'][rng.integers(len(F['colours']))]
            if q.geom_type != 'Polygon' or q.area < F['least'] or q.intersection(court).area < F['inside'] * q.area:
                continue
            taken = taken.union(q.buffer(F['joint']))
            stones.append((q.simplify(0.01), colour, L.COURTS[name]['z'], (floor.get('tilt', F['tilt']), floor.get('proud', F['proud']))))
        kept = unary_union([LineString(line).buffer(floor.get('wide', F['wide']) / 2 + 0.1) for line in floor['ways']])
        beside = [h.buffer(F['grass'] + 0.12) for h in houses if h.distance(court) < 0.5]        # past the plinth, all round the house
        grass.append(unary_union(beside).difference(unary_union(houses + [kept, flights, taken])))
    return stones + hall_flags(), unary_union(grass)


def company(stones, F):
    """The stones (of `flags`) without those that lie by themselves: a group whose stones reach each other over the joints and has fewer than `group` of them is a stray."""
    near = unary_union([Polygon([p[:2] for p in s[1]]).buffer(1.5 * F['joint'] + F['worn']) for s in stones])
    groups = shapely.get_parts(near)
    of = [int(np.argmax(shapely.contains_xy(groups, *np.mean([p[:2] for p in s[1]], axis=0)))) for s in stones]
    return [s for s, k in zip(stones, of) if of.count(k) >= F['group']]


def flags(t):
    """The stones of the floors as things of the plan (edges.plan_stairs_walls): ('flag', its corners on the ground against the clock, its tone, its colour, its triangles). A
    stone lies on the ground at each corner and is lifted until no earth stands through it; a flat stone stood out like a plank where a court bends
    down to its lane. Laid are only the stones on the level of the court, and none that lies by itself (`company`)."""
    F, H = L.FLAGGED, t['Hc']
    out = []
    for q, colour, level, (tilt, proud) in t['floors'][0]:
        q = shapely.geometry.polygon.orient(q)
        pts = np.array(q.exterior.coords)[:-1]
        tris = np.array([np.array(p.exterior.coords)[:3] for p in shapely.get_parts(shapely.constrained_delaunay_triangles(q))])
        inner = np.einsum('sk,nkd->nsd', WITHIN, tris).reshape(-1, 2)
        ground = T.surface(H, inner[:, 0], inner[:, 1])
        corners = T.surface(H, *tris.reshape(-1, 2).T).reshape(-1, 3)
        stone = (corners @ WITHIN.T).ravel()
        lift = max(float((ground - stone).max()), 0.0) + F['over']
        if (stone + lift - ground).max() > proud:                           # a bump or a ledge under it: no stone
            continue
        if np.abs(corners - level).max() > F['level']:                           # where the ground leaves the level for a lane or a bank the floor ends
            continue
        fall = np.linalg.lstsq(np.c_[tris.reshape(-1, 2), np.ones(3 * len(tris))], corners.ravel(), rcond=None)[0][:2]
        if math.hypot(*fall) > tilt:                                        # and where it begins to fall: tilted stones there lay like shards
            continue
        high = lambda p: (*p, float(T.surface(H, p[:1], p[1:])[0]) + lift)
        out.append(('flag', [high(p) for p in pts], 1.0, colour, [[high(p) for p in tri] for tri in tris]))
    return company(out, F)
