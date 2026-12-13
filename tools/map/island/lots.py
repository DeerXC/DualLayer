"""The buildings of the island: the ones the plan names, and houses in lots along the lanes and in the gaps between them.

Where houses stand is a choice of the plan (docs/DESIGN.md 7.1, 7.2): along the warehouse lane on the hill side, as at Corricella; along the north lanes on the sea side
only, so that the hill side of those lanes is gardens and walls and the lighthouse stands over them (Manarola); on both sides of the roads of
the headland. Every random draw is seeded by what it makes (geo.seeded, DESIGN 7.10), so the same plan gives the same houses and a change moves only what it touches; no house
stands on a way.
"""
import math
import zlib

import numpy as np
from scipy.spatial import cKDTree
from shapely import contains_xy
from shapely.geometry import Polygon, LineString, Point, box
from shapely.geometry import box as sbox
from shapely.strtree import STRtree

from . import land, terrain as T, spec
from .geo import cross2, frame, place, seeded
from .solids import hut as HS

yf = T.quay_face

# harbour frontage: (x0, x1, kind, storeys, roof, options). Options: eave (the roof is level with something: the lane, the roofs of the sheds), walk (the flat roof is walked and
# has no parapet on the lane side), tag (the builder of the second street finds the building by it, ruins.py and roofs.py)
C, SR = spec.CORNER, spec.SEA_ROOF
QUAY_ROW = [(-20.5, -15.0, 'house', 3, 'gable', dict(eave=15.47, tag='quay_west')), (-14.6, -9.6, 'warehouse', 3, 'gable', dict(eave=12.7, tag='quay_store')),
            (C['x0'], C['x1'], 'house', 3, 'flat', dict(eave=C['roof'], walk=True, tag='corner')),
            (6.5, 12.2, 'house', 3, 'gable', dict(tag='quay_pier')), (SR['x0'], SR['x1'], 'house', 3, 'flat', dict(eave=SR['roof'], walk=True, tag='sea_roof')),
            (spec.SHEDS[0][0], spec.SHEDS[0][1], 'shed', 1, 'flat', dict(tag='shed1')), (spec.SHEDS[1][0], spec.SHEDS[1][1], 'shed', 1, 'flat', dict(tag='shed2')),
            (spec.SHEDS[2][0], spec.SHEDS[2][1], 'shed', 1, 'flat', dict(tag='shed3')),
            (44.0, 49.5, 'house', 2, 'gable', dict(tag='quay_east'))]
# (the eaves of quay_west and quay_store are those their hand-made pieces were built to, spec.ART: clear_roofs had raised them over the ground behind them, which the relief moved;
# the others' eaves are spec.QUAY_HOUSE eave)
# the lanes with lots, the fill zones and the numbers of both are land.LOT_LANES, FILL_ZONES, LOT, FILL
NOT_LOT_WAYS = {'shedroof', 'rooflink'}                     # roofs are not lanes
NO_FILL_WAYS = {'lighthouseroad', 'shedroof', 'quay_w', 'quay_e', 'heap', 'square', 'hallin', 'churchsq', 'churchsq_n', 'church_in', 'pier', 'slip'}


def B(kind, c, w, d, t, front, pad, eave, **kw):
    """A building: c its centre, w its width along the unit vector t, d its depth; front the unit vector from it to its street (the face with the door)."""
    b = dict(kind=kind, c=tuple(map(float, c)), w=float(w), d=float(d), t=tuple(map(float, t)), front=tuple(map(float, front)), pad=float(pad), eave=float(eave),
             poly=Polygon(frame(c, w, d, t)), storeys=max(1, round((eave - pad) / spec.HOUSE['storey'])))
    b.update(kw)
    return b


def quay_frame(xm):
    """(tangent, normal, front-centre) of a building of the quay row centred on x = xm: it stands square to the curve of the quay, its front on the back edge of it."""
    q = land.QUAY_FACE
    th = math.atan(-2 * q['bow'] * (xm - q['at']))                  # the slope of the face (terrain.quay_face) at xm
    t = np.array([math.cos(th), math.sin(th)]); n = np.array([-t[1], t[0]])
    return t, n, np.array([xm, yf(xm) + land.QUAY_DEPTH])


def walk_top(t, poly, reach):
    """The highest walkable ground (the ground and the ways, not under ground) outside the outline `poly` and within `reach` metres of it; None when there is none."""
    from shapely.geometry import Point
    H = t['Hc']
    ring = poly.buffer(reach)
    minx, miny, maxx, maxy = ring.bounds
    top = None
    for x in np.arange(minx, maxx, T.RES):                        # at the step of the grid of heights
        for y in np.arange(miny, maxy, T.RES):
            pt = Point(x, y)
            if poly.contains(pt) or not ring.contains(pt):
                continue
            iy, ix = T.cell(x, y)
            if 0 <= ix < T.NX and 0 <= iy < T.NY and t['land'][iy, ix]:
                h = float(H[iy, ix])
                top = h if top is None else max(top, h)
    c = np.array(poly.centroid.coords[0])
    for w in t['ways']:
        if w.get('underground'):
            continue
        near = np.where(np.hypot(*(w['p'] - c).T) < poly.length / 2 + reach + 2)[0]
        for i in near:
            if ring.buffer(w['w'] / 2).contains(Point(*w['p'][i])):
                top = float(w['z'][i]) if top is None else max(top, float(w['z'][i]))
    return top


def clear_roofs(t, blds, margin=spec.ROOF_CLEAR['margin'], reach=spec.ROOF_CLEAR['reach']):
    """No roof that is a tiled roof can be reached from the ground (docs/DESIGN.md 2, principle 3, 7.1: what reads as not reachable is not): the eave of a house is at least `margin` metres over the
    highest walkable ground within `reach` metres of its outline (the ground and the ways), which is more than a body steps (1.35 m) and clambers (2.0 m). A house cut into a hill, whose
    uphill street meets its roof, is made higher on that side, as the houses of such a town are, instead of being a stair to its roof. A house of the grammar of the prototype
    (DESIGN 6.12) has terraces, which a body could land on from higher ground, not slide off: for it the reach is that of a running jump (spec.PROCIDA reach). The flat roofs that are
    meant to be walked (`walk`) and the buildings that are built by hand are not changed. Returns the names (the centres) of the houses that were raised.
    """
    raised = []
    for b in blds:
        if b.get('walk') or b['kind'] in ('tower', 'hall', 'church', 'office', 'hut', 'shed', 'lighthouse', 'cottage') or b.get('tag') in spec.ART['harbour']['houses']:
            continue
        top = walk_top(t, b['poly'], spec.PROCIDA['reach'] if b.get('grammar') == 'procida' else reach)
        if top is not None and b['eave'] < top + margin and b['eave'] > top - spec.ROOF_CLEAR['below']:
            b['eave'] = top + margin
            raised.append(tuple(round(v, 1) for v in b['c']))
    return raised


def terrace_fits(t, b):
    """Can this house of the grammar have terraces? Its eave is over the walkable ground within a running jump by the margin (a house whose street runs far over its roof keeps
    a pitched one)."""
    need = walk_top(t, b['poly'], spec.PROCIDA['reach'])
    return bool(b.get('walk')) or need is None or b['eave'] >= need + spec.ROOF_CLEAR['margin'] - 1e-6


def terraces(t, blds):
    """The roofs of the houses of the grammar (DESIGN 6.12), decided in the plan so that the drawing and the sight lines (sight.occluders, `rise`) have one fact: a terrace; the
    front cell a storey lower (`lowered`) where the reach allows it, else on some houses the back cell a storey higher (`back_rise`); on some a vaulted room on the back terrace."""
    G = spec.PROCIDA
    for b in blds:
        if b.get('grammar') != 'procida' or not terrace_fits(t, b):
            continue
        rng = seeded(G['seed'], place(b['c']))      # by the place of the house: a new house moves no other
        gh = (b['eave'] - b['pad']) / b['storeys']
        need = walk_top(t, b['poly'], G['reach'])
        walk = bool(b.get('walk'))
        b['roof'] = 'terrace'
        b['lowered'] = not walk and b['eave'] - gh >= (need if need is not None else -1e9) + spec.ROOF_CLEAR['margin']
        b['back_rise'] = gh if not walk and not b['lowered'] and rng.random() < G['back_up'] else 0.0
        b['room'] = not walk and not b['back_rise'] and rng.random() < G['room']['p']
        r = G['room']
        b['rise'] = max(G['parapet']['h'], b['back_rise'] + G['parapet']['h'], (r['wall'] + r['width'] / 2) if b['room'] else 0.0)


def front_corner(b, side):
    """The corner of the front of a building on its left (side -1) or right (+1), seen from its street, in the frame of parts/blocks.Frame (v = 0 is the front)."""
    t = np.asarray(b['t'], float); n = np.array([-t[1], t[0]])
    return np.asarray(b['c'], float) - n * b['d'] / 2 + t * side * b['w'] / 2


def arches(t, blds):
    """Where the quay row is one mass (DESIGN 6.12): over each lane that leaves the quay between two of its buildings a house bridges the gap on an arch, `depth` metres back from
    the front, its springing `clear` metres over the highest point of the lane under it and its top out of reach as a terrace's is (clear_roofs); `sides`: how far it goes past the
    gap on each side (west, east), into the house there, or as a pier over it where that house is lower than the crown; a narrow gap between two houses of the
    grammar with no lane in it is closed by a shared wall. In the frame of each: o the front-centre, t along the row, v into the hill. Returns a list of dicts for procida.lane_arch."""
    G = spec.PROCIDA['lane_arch']
    H = t['Hc']
    row = sorted((b for b in blds if b.get('row') == 'quay'), key=lambda b: b['c'][0])
    ways = {w['id']: w for w in t['ways'] if w['id'] in G['ways']}
    out = []
    for a, b in zip(row, row[1:]):
        p0, p1 = front_corner(a, +1), front_corner(b, -1)
        gap = float(np.linalg.norm(p1 - p0))
        u = (p1 - p0) / gap; n = np.array([-u[1], u[0]])
        o = 0.5 * (p0 + p1)
        lane = [w for w in ways.values() if LineString(w['p']).intersects(LineString([p0 + n, p1 + n]))]
        grammar = a.get('grammar') == 'procida' and b.get('grammar') == 'procida'
        if lane:
            depth = G['depth']
        elif gap <= G['join'] and grammar:
            depth = min(a['d'], b['d'])
        else:
            continue
        hw = gap / 2 + G['overlap']
        poly = Polygon([o - u * hw, o + u * hw, o + u * hw + n * depth, o - u * hw + n * depth])
        foot = T.ground_min(H, poly, reach=0.0, hole=t.get('hole'))
        item = dict(o=o, t=u, n=n, gap=gap, depth=depth, eaves=(a['eave'], b['eave']), sides=(G['overlap'], G['overlap']), b=not ({a.get('tag'), b.get('tag')} & set(spec.FALLEN_B)),
                    seed=zlib.crc32(('%.1f %.1f' % tuple(o)).encode()), zbot=(a['pad'] if foot is None else min(foot, a['pad'])) - spec.WALL_FOOT['under'])
        if not lane:
            item.update(kind='wall', top=min(a['eave'], b['eave']))
            out.append(item)
            continue
        under = [float(w['z'][i]) for w in lane for i in range(len(w['p'])) if poly.buffer(w['w'] / 2).contains(Point(*w['p'][i]))]
        spring = max(under) + G['clear']
        crown = spring + gap / 2
        need = [walk_top(t, poly, spec.PROCIDA['reach'])] + [c['eave'] for c in (a, b) if c.get('walk')]    # a roof that is walked beside it is walkable ground too
        need = max(z for z in need if z is not None) + spec.ROOF_CLEAR['margin']
        sides = tuple(G['pier'] if c['eave'] < crown else G['overlap'] for c in (a, b))       # a pier beside the ring where the house is lower than the crown
        item.update(kind='arch', way=lane[0]['id'], spring=spring, r=gap / 2, top=max(crown + G['over'], need), sides=sides)
        out.append(item)
    return out


def named_buildings():
    """The buildings the plan places by hand: the quay row, the office, the hut, the hall, the church and tower, the cottage."""
    blds = []
    for (x0, x1, kind, sto, roof, opt) in QUAY_ROW:
        xm = 0.5 * (x0 + x1)
        t, n, o = quay_frame(xm)
        d = spec.QUAY_HOUSE['depth'] if kind != 'shed' else spec.QUAY_HOUSE['shed']
        c = o + n * d / 2
        grammar = {'grammar': 'procida'} if kind in spec.PROCIDA['kinds'] else {}                  # the style frame (DESIGN 6.12): the houses of the quay row
        blds.append(B(kind, c, x1 - x0, d, t, -n, spec.QUAY_Z, opt.get('eave', spec.QUAY_Z + spec.QUAY_HOUSE['eave'][sto]), roof=roof, row='quay', **grammar,
                      **{k: v for k, v in opt.items() if k != 'eave'}))
    o = spec.OFFICE                      # the harbour office: square to the quay, its south wall on the back edge of it
    blds.append(B('office', (0.5 * (o['x0'] + o['x1']), o['y0'] + o['depth'] / 2), o['x1'] - o['x0'], o['depth'], (1, 0), (0, -1), spec.QUAY_Z, spec.QUAY_Z + o['height'],
                  roof='gable', ridge='along', row='quay'))
    h = spec.HUT
    blds.append(B('hut', h['c'], h['w'], h['d'], (1, 0), (0, -1), h['floor'], HS.top(), roof='hip', row='gate'))
    h = spec.HALL
    blds.append(B('hall', h['c'], h['w'], h['d'], (1, 0), (0, -1), spec.SQUARE_Z, spec.HALL_UPPER['floor'] + spec.HALL_UPPER['wall'], roof='gable', row='market', arch=True))
    c = spec.CHURCH
    blds.append(B('church', c['c'], c['w'], c['d'], (1, 0), (1, 0), spec.CHURCH_FLOOR, spec.CHURCH_FLOOR + spec.CHURCH_EAVE, roof='gable', row='church', ridge='along', tag='church'))
    blds.append(B('tower', spec.BELL_TOWER, spec.TOWER['w'], spec.TOWER['w'], (1, 0), (0, -1), spec.CHURCH_FLOOR, spec.CHURCH_FLOOR + spec.TOWER['top'], roof='spire', row='church', tag='tower'))
    c = spec.COTTAGE
    blds.append(B('cottage', c['c'], c['w'], c['d'], (1, 0), (0, 1), spec.COTTAGE_PAD, spec.COTTAGE_PAD + spec.COTTAGE['wall'], roof='shed', row='summit'))      # (its roof rises 1.5 m: the sight lines count it as a shed)
    return blds


def stall_houses(t):
    """The two houses along the stall stair (docs/DESIGN.md 8.3: a covered stair that climbs under the houses): they stand on each side of it, square to its line, from spec.STALL
    houses[0] to houses[1] metres up it, with a hand of space to its edge. Together they close the sides of the stair, so that a fill in its portal closes it and nothing walks round."""
    w = next(x for x in t['ways'] if x['id'] == 'stallstair')
    S = spec.STALL
    s0, s1 = S['houses']
    i0, i1 = int(s0 / land.WAY_STEP), int(s1 / land.WAY_STEP)
    u = w['p'][i1] - w['p'][i0]; u /= np.linalg.norm(u)
    n = np.array([-u[1], u[0]])
    mid = 0.5 * (w['p'][i0] + w['p'][i1])
    pad = float(w['z'][(i0 + i1) // 2])
    out = []
    for side, d in ((+1, S['west_d']), (-1, S['east_d'])):
        c = mid + n * side * (w['w'] / 2 + S['house_gap'] + d / 2)
        out.append(B('house', c, s1 - s0, d, u, -n * side, pad, pad + S['house_eave'], roof='gable', ridge='along', row='stall', tag='stall_w' if side > 0 else 'stall_e'))
    return out


def on_a_way(b, ways):
    """Does the footprint of a building touch the corridor (the way and land.LOT check m) of a way?"""
    return any(b['poly'].intersects(LineString(w['p']).buffer(w['w'] / 2 + land.LOT['check'])) for w in ways if not w.get('underground'))


class Obstacles:
    """What a new house may not touch: the buildings so far (an index rebuilt only after a house is added) and the corridors of the ways (a fixed index)."""

    def __init__(self, shapes, corridors):
        self.shapes = list(shapes); self._tree = None
        self.cids = list(corridors); self.corr = [corridors[k] for k in self.cids]; self.ctree = STRtree(self.corr)

    def add(self, shape):
        self.shapes.append(shape); self._tree = None

    def hits(self, geom, but=None):
        """Does geom touch a building, or the corridor of a way other than `but`?"""
        if self._tree is None:
            self._tree = STRtree(self.shapes)
        return any(geom.intersects(self.shapes[i]) for i in self._tree.query(geom)) or \
            any(self.cids[i] != but and geom.intersects(self.corr[i]) for i in self.ctree.query(geom))


def lane_lots(t, w, side, gap_p, obst, rng, blds):
    """Houses side by side along one side of a lane, facing it, each as deep as the ground allows (the numbers in land.LOT)."""
    R = lambda a, b: float(rng.uniform(a, b))
    G, step = land.LOT, land.WAY_STEP
    H = t['Hc']; p, z = w['p'], w['z']
    own = LineString(p).buffer(w['w'] / 2 + G['corridor'])        # its own way, which a bend may bring near
    lanes = [o for o in t['ways'] if o['id'] in land.LOT_LANES and o is not w]
    s, L = G['start'], len(p) * step
    while s < L - G['end']:
        i0 = int(s / step); i1 = min(len(p) - 1, int((s + R(*G['width'])) / step))
        tv = p[i1] - p[i0]; tl = float(np.linalg.norm(tv))
        if tl < G['least']:
            s += G['skip']; continue
        tv /= tl
        nl = np.array([-tv[1], tv[0]]); mid = 0.5 * (p[i0] + p[i1])
        up = nl if T.height_at(H, *(mid + nl * G['probe'])) > T.height_at(H, *(mid - nl * G['probe'])) else -nl
        up = up * side
        tangent = tv if cross2(tv, up) > 0 else -tv      # its left normal points away from the lane
        pad = float(np.mean(z[i0:i1 + 1]))
        D_free = G['free']                               # how deep the house can be before it meets a way or a house
        for fx in G['free_at']:
            base = mid + tv * (tl * fx) + up * (w['w'] / 2 + G['front'])
            for dd in np.arange(0.0, G['free'], G['free_step']):
                if obst.hits(Point(*(base + up * dd)), w['id']):
                    D_free = min(D_free, dd); break
        D = min(R(*G['depth']), D_free - G['clear'])
        placed = None
        while D >= G['least_depth'] and placed is None:
            c = mid + up * (w['w'] / 2 + G['front'] + D / 2)
            poly = Polygon(frame(c, tl, D, tangent))
            iy, ix = T.cell(*c)
            if (t['land'][iy, ix] and pad > G['low'] and not obst.hits(poly, w['id']) and not poly.intersects(own)
                    and abs(T.height_at(H, *(c + up * D / 2)) - pad) < G['back'] and not not_buildable(t, poly)):
                placed = (c, poly, D)
            else:
                D -= G['shrink']
        if placed is None:
            s += G['miss']; continue
        c, poly, D = placed
        above = [float(o['z'][k]) for o in lanes for k in [int(np.argmin(np.hypot(*(o['p'] - c).T)))]
                 if np.hypot(*(o['p'][k] - c)) < G['near'] and o['z'][k] > pad + G['over']]
        eave = float(np.clip(min(above) - G['under'], pad + G['eave'][0], pad + G['eave'][1])) if above else pad + float(rng.choice(G['eaves']))
        blds.append(B('house', c, tl, D, tangent, -up, pad, eave, roof=str(rng.choice(land.LOT_ROOFS)), row=w['id']))
        obst.add(poly.buffer(G['apart']))
        s += tl + (R(*G['gap']) if rng.random() < gap_p else R(*G['close']))


def over_a_tunnel(t, poly):
    """True when the footprint lies over a tunnel (the mask of the cells cut out of the ground, `t['hole']`, is not yet made when the houses are, so the tunnel is asked for by its line):
    a wall that goes down to the ground beside a tunnel would close it (a house on the cliff over the cave stair closed the way to the crypt)."""
    from .parts import underground
    lp, _lz = underground.line(t)
    within, past = land.LOT['tunnel']
    return bool(poly.buffer(within).intersects(LineString(lp).buffer(underground.WIDTH / 2 + underground.WALL + past)))


def not_buildable(t, poly):
    """True when the site is not built on: over a tunnel, or with no ground within the reach of the foot of its walls (spec.WALL_FOOT) of the footprint. However
    steep the ground is, a house stands: its walls go down to the ground (houses.wall_foot, the retaining walls of a hill town); a limit of 3 m of drop left only 8 of 29
    houses of the plan standing (2026-12-05)."""
    if over_a_tunnel(t, poly):
        return True
    reach = spec.WALL_FOOT['reach']
    if T.ground_min(t['Hc'], poly, reach=reach) is None:
        return True
    win = T.window(poly.buffer(reach + 0.2).bounds)                  # a window of the grid a little larger than the ring
    return not contains_xy(poly.buffer(reach), T.GX[win], T.GY[win]).any()


def fill(t, obst, blds):
    """Houses in the gaps of the fill zones, turned to the nearest street. The candidates are the cells of one grid of the island (land.FILL cell) inside a zone, and each cell
    draws from a random generator of its own, seeded by the cell (geo.seeded): its jitter, whether it is a candidate, its priority and the size and roof of its house.
    The candidates of all zones are tried in the order of their priority. With one generator for a zone, and its candidates shuffled, a street drawn again moved
    every fill house after it, and a zone drawn again every zone after it."""
    H = t['Hc']
    streets = [w for w in t['ways'] if w['kind'] in ('street', 'ramp') and w['id'] not in NO_FILL_WAYS and not w.get('underground')]
    kd = cKDTree(np.vstack([w['p'][::2] for w in streets]))
    owner = np.concatenate([[k] * len(w['p'][::2]) for k, w in enumerate(streets)])
    cell, jit = land.FILL['cell'], land.FILL['jitter']
    cands, seen = [], set()
    for pts, prob in land.FILL_ZONES:
        zone = Polygon(pts)
        minx, miny, maxx, maxy = zone.bounds
        for i in range(math.floor(minx / cell), math.ceil(maxx / cell)):
            for j in range(math.floor(miny / cell), math.ceil(maxy / cell)):
                if (i, j) in seen:                          # a cell of two zones is tried once
                    continue
                rng = seeded(spec.HOUSE_SEED, 'fill', '%d %d' % (i, j))
                q = Point((i + 0.5) * cell + rng.uniform(-jit, jit), (j + 0.5) * cell + rng.uniform(-jit, jit))
                if zone.contains(q) and rng.random() < prob:
                    cands.append((rng.random(), q.x, q.y, rng)); seen.add((i, j))
    for _, x, y, rng in sorted(cands, key=lambda c: c[0]):
        fill_house(t, H, x, y, streets, kd, owner, obst, rng, blds)


def fill_house(t, H, x, y, streets, kd, owner, obst, rng, blds):
    """The fill house of one candidate place, if one fits there: as deep as its street allows, turned to it."""
    R = lambda a, b: float(rng.uniform(a, b))
    F = land.FILL
    iy, ix = T.cell(x, y)
    if not t['land'][iy, ix]:
        return
    d, i = kd.query([x, y])
    if d < F['street'][0] or d > F['street'][1]:
        return
    w = streets[owner[i]]
    j = int(np.argmin(np.hypot(*(w['p'] - np.array([x, y])).T)))
    tv = w['p'][min(len(w['p']) - 1, j + 4)] - w['p'][max(0, j - 4)]; tv /= np.linalg.norm(tv)
    front = w['p'][j] - np.array([x, y]); front /= np.linalg.norm(front)
    tl = R(*F['width']); D = R(*F['depth'])
    poly = Polygon(frame((x, y), tl, D, tv))
    if obst.hits(poly):
        return
    pad = float(w['z'][j])
    if abs(T.height_at(H, x, y) - pad) > F['drop'] or pad < land.LOT['low'] or not_buildable(t, poly):
        return
    blds.append(B('house', (x, y), tl, D, tv, front, pad, pad + float(rng.choice(F['eaves'])), roof=str(rng.choice(land.LOT_ROOFS[1:])), row='fill'))
    obst.add(poly.buffer(F['apart']))


def build(t):
    """All buildings of the island, on the lanes of t['ways']. Each side of a lane draws from a random generator of its own, seeded by its name (a row is one thing:
    its lots are packed in order, each against the one before), and each cell of the fill its own (`fill`): with one generator for all, a lane drawn again moved
    every house placed after it on the island."""
    def rng(name):
        return seeded(spec.HOUSE_SEED, name)
    blds = named_buildings() + stall_houses(t)
    K = land.LOT_KEEP
    keep = [box(*K['square']), Point(*spec.LIGHTHOUSE).buffer(spec.LIGHTHOUSE_CRAG_R), Point(*spec.CHURCH_SQUARE).buffer(spec.CHURCH_SQUARE_R)]
    keep += [LineString([a, b]).buffer(r) for a, b, r in spec.VIEWS]
    bs = spec.BELLSTAIR                                                                                              # the bell stair and the cellar under its mound: no house over them
    west, south, east, north = K['bellstair']
    keep += [sbox(bs['room'][0] - west, bs['y0'] - south, bs['room'][1] + east, bs['room'][3] + north)]
    m = K['orchard']
    keep += [sbox(o['x0'] - m, o['y0'] - m, o['x1'] + m, o['y1'] + m) for o in spec.ORCHARD]          # the orchard terraces
    corridors = {w['id']: LineString(w['p']).buffer(w['w'] / 2 + land.LOT['corridor']) for w in t['ways'] if not w.get('underground') and w['id'] not in NOT_LOT_WAYS}
    obst = Obstacles([b['poly'].buffer(K['named']) for b in blds] + keep, corridors)
    by = {w['id']: w for w in t['ways']}
    for wid, (sides, gap_p) in land.LOT_LANES.items():
        for side in sides:
            lane_lots(t, by[wid], side, gap_p, obst, rng('%s %d' % (wid, side)), blds)
    fill(t, obst, blds)
    for row in PLAIN_ROWS:                                                     # the plain houses get a name, for the art that draws them (spec.ART houses)
        mine = sorted((b for b in blds if b['row'] == row and not b.get('tag')), key=lambda b: (round(b['c'][0], 1), round(b['c'][1], 1)))
        for k, b in enumerate(mine):
            b['tag'] = '%s%d' % (row, k + 1)
    return blds


PLAIN_ROWS = ('halllane', 'northlow', 'muleroad', 'fill')   # the rows of plain lot and fill houses: named west to east, 'halllane1' the first
