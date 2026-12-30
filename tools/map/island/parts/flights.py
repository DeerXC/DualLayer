"""The stairs of the island as they are drawn (DESIGN 7.13, Flights): each of a kind that belongs to its place (land.FLIGHTS), laid stone by stone on the treads of
blocks.flight_treads, which the feet, the cut of the ground and the audit of sense read too, between walls whose bodies are the cheeks of the plan (edges.plan_stairs_walls).
Drawn, not solid.
"""
import copy
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon

from .. import land as L, spec, terrain as T
from ..geo import seeded
from . import cutwalls
from .blocks import flight_treads
from .stonework import Heap, Relief, along_row, corner_shade, footprint
from .terraces import miter_offsets


def lerp(a, b, f):
    return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * f


def unit(v):
    return np.asarray(v, float) / max(float(np.linalg.norm(v)), 1e-9)


class Tread:
    """One tread: its lower edge from a0 to b0, its upper from a1 to b1 (left, right), its top and the top under it. `at(f, d)`: the point the share f of the way from left to
    right and d metres in from the lower edge."""

    def __init__(self, a0, b0, a1, b1, top, below):
        self.a0, self.b0, self.a1, self.b1 = (np.asarray(v, float) for v in (a0, b0, a1, b1))
        self.top, self.below = float(top), float(below)
        self.wide = float(np.linalg.norm(self.b0 - self.a0))
        self.deep = float(np.linalg.norm((self.a1 + self.b1 - self.a0 - self.b0) / 2))
        self.up = unit(self.a1 + self.b1 - self.a0 - self.b0)
        self.right = unit(self.b0 - self.a0)

    def at(self, f, d):
        s = d / max(self.deep, 1e-6)
        p, q = lerp(self.a0, self.b0, f), lerp(self.a1, self.b1, f)
        return p + (q - p) * s if s > 0 else p + self.up * d

    def widened(self, left, right):
        """The tread with its two ends moved out by so many metres."""
        r0, r1 = self.right, unit(self.b1 - self.a1)
        return Tread(self.a0 - r0 * left, self.b0 + r0 * right, self.a1 - r1 * left, self.b1 + r1 * right, self.top, self.below)


def spaced(s, least):
    """The numbers `s`, which should rise, moved as little as that takes so that each is `least` or more over the one before (the mean of each run that is too tight)."""
    blocks = []
    for v in np.asarray(s, float) - least * np.arange(len(s)):
        blocks.append([v, 1])
        while len(blocks) > 1 and blocks[-2][0] > blocks[-1][0]:
            v2, n2 = blocks.pop()
            v1, n1 = blocks.pop()
            blocks.append([(v1 * n1 + v2 * n2) / (n1 + n2), n1 + n2])
    return np.concatenate([np.full(n, v) for v, n in blocks]) + least * np.arange(len(s))


def in_order(left, right, least, rounds=400):
    """The edges of a flight (their ends `left` and `right`, from the foot up) moved as little as that takes so that no edge crosses the next: square to an edge both ends of the next lie `least` m or more
    ahead. Round the end of a wall in a sharp turn an end went back while the other went on, and a tread lay over the one before it. What is too near is pushed apart by halves, again and again."""
    left, right = np.array(left, float), np.array(right, float)
    for _ in range(rounds):
        moved = False
        for j in range(len(left) - 1):
            along = unit(right[j] - left[j])
            ahead = np.array([-along[1], along[0]])
            ahead *= 1.0 if ahead @ (left[j + 1] + right[j + 1] - left[j] - right[j]) >= 0.0 else -1.0
            for end in (left, right):
                short = least - (end[j + 1] - end[j]) @ ahead
                if short > 1e-4:
                    end[j], end[j + 1] = end[j] - ahead * short / 2, end[j + 1] + ahead * short / 2
                    moved = True
        if not moved:
            break
    return left, right


def to_the_walls(treads, runs, houses, reach, least):
    """The treads with their edges drawn out to the faces of the walls and the houses that stand within `reach` m of them: on a bend the treads are narrower than the stair (blocks.flight_treads) and a strip of earth
    was left at the wall. At the inner side of a bend they become winders: the edges share the face of the wall between them, no two nearer there than `least` m."""
    edges = [[tr.a0, tr.b0] for tr in treads] + [[treads[-1].a1, treads[-1].b1]]
    faces = [LineString([q + n * o for q, n in zip(run.c, run.n)]) for _side, run in runs for o in (-0.15, 0.15)]      # (of the two faces of a wall the nearer counts)
    out = []
    for k, sign in ((0, -1), (1, 1)):
        across = [unit(b - a) * sign for a, b in edges]
        more, hits = np.full(len(edges), np.nan), {}
        for j, (edge, d) in enumerate(zip(edges, across)):
            middle = (edge[0] + edge[1]) / 2                                       # (from the middle: at the inner side of a sharp bend a wall may stand before the end of the tread)
            ray, half = LineString([middle, edge[k] + d * reach]), float(np.linalg.norm(edge[k] - middle))
            met = [(Point(*middle).distance(hit), f) for f, face in enumerate([*faces, *houses]) for hit in [ray.intersection(face)] if not hit.is_empty]
            if met:
                far, f = min(met)
                more[j] = far - half
                if f < len(faces):
                    hits.setdefault(f, {})[j] = faces[f].project(Point(*(middle + d * far)))
        met = np.flatnonzero(np.isfinite(more))                                    # where a wall pauses the edge goes on in its line
        more = np.interp(np.arange(len(more)), met, more[met]) if len(met) else np.zeros(len(edges))
        ends = [edges[j][k] + across[j] * more[j] for j in range(len(edges))]
        for f, own in hits.items():
            js = np.arange(min(own), max(own) + 1)
            s = np.interp(js, sorted(own), [own[j] for j in sorted(own)])
            way = 1.0 if s[-1] >= s[0] else -1.0
            even = 0.75 * float(np.median(np.abs(np.diff(s)))) if len(js) > 1 else 0.0   # no tread is much narrower at a wall than the others there (a landing counts as one of them)
            for j, v in zip(js, spaced(s * way, max(least, even)) * way):
                on = float(np.clip(v, 0.0, faces[f].length))                       # (past an end of the wall straight on)
                p, q = (np.array(faces[f].interpolate(float(np.clip(on + e, 0.0, faces[f].length))).coords[0]) for e in (-0.05, 0.05))
                ends[j] = np.array(faces[f].interpolate(on).coords[0]) + unit(q - p) * (v - on)
        out.append(ends)
    left, right = out
    held = [[next((f for f in faces if f.distance(Point(*end)) < 0.01), None) for end in ends] for ends in out]
    for _ in range(4):                                                              # an end that the order took off its wall goes back to the nearest place of it
        left, right = in_order(left, right, 0.7 * least)
        for ends, walls in zip((left, right), held):
            for end, wall in zip(ends, walls):
                on = wall.project(Point(*end)) if wall is not None else 0.0
                if wall is not None and 0.0 < on < wall.length:
                    end[:] = wall.interpolate(on).coords[0]
    left, right = in_order(left, right, 0.7 * least)                                  # (the order last: an end some centimetres off a wall is hidden, a step without a width is seen)
    return [Tread(left[j], right[j], left[j + 1], right[j + 1], tr.top, tr.below) for j, tr in enumerate(treads)]


def laid(plan, item, ground):
    """The treads of the flight `item` of the plan as they are drawn, from the foot up. Of a stair of stones (land.FLIGHTS) the lowest, which stand in the way that the stair rises from, before its
    walls begin, go on round the posts of the walls, each wider than the one over it (STAIR_KIND `spread`): cut off at the stair's width they lay on the lane as a loose pile."""
    _kind, wid, p, z, width, clip, houses = item
    treads = [Tread(*q) for q in flight_treads(p, z, width, ground, clip)]
    k = {**L.STAIR_KIND['all'], **L.STAIR_KIND[L.FLIGHTS[wid]], **L.STAIR_KIND.get(wid, {})}
    runs = runs_of(plan, wid)
    lines = [LineString(run.c) for _side, run in runs]
    treads = to_the_walls(treads, runs, houses, k['reach'], k['winder']) if k['reach'] else treads
    if not lines or not k['spread'][1]:
        return treads
    free = 0
    while free < len(treads) and min(ln.distance(Point(*(treads[free].at(0.5, treads[free].deep)))) for ln in lines) > width / 2 + 0.24:
        free += 1
    for i in range(min(free, len(treads))):
        more = min(k['spread'][0] + k['spread'][1] * (free - 1 - i), k['spread'][2])
        if treads[i].wide < width + 0.1:                                               # (not where they reach to a house already)
            treads[i] = treads[i].widened(more, more)
    return treads


# ---------------------------------------------------------------------------------------------------- treads of stone
def tread_slab(heap, tr, s0, s1, z, worn, k, tone, rng, foot=None, ends=(False, False), deep=None, first=False):
    """One slab of a tread from s0 to s1 m along its edge, its top at z: a rounded nose that stands out over the riser, dished by the feet (`worn`, a function of the metres along
    the edge, metres down). `foot`: how far down its open `ends` go. `deep`: how far in it lies, else the whole tread. `first`: the lowest step, whose riser goes
    into the ground too."""
    W, g = tr.wide, k['joint'] / 2
    deep = tr.deep + 0.02 if deep is None else deep
    inner = np.linspace(s0 + g + k['chamfer'], s1 - g - k['chamfer'], max(2, int(round((s1 - s0) / k['cell'])) + 1))
    col = np.r_[s0 + g, inner, s1 - g]
    lean = np.r_[-0.6, np.zeros(len(inner)), 0.6]
    drop = np.r_[k['chamfer'] * 0.6, np.zeros(len(inner)), k['chamfer'] * 0.6]
    w = np.array([worn(s) for s in col])
    rag = rng.uniform(-k['rough'], k['rough'], len(col))
    chip = np.zeros(len(col))
    if rng.random() < k['chipped']:
        chip[0 if rng.random() < 0.5 else -1] = rng.uniform(0.02, 0.05)
    out, high = k['nose']
    r = k['round']
    under = z - foot if first else z - tr.below + 0.02 + 1.3 * k['worn'] + k['uneven']      # past the deepest wear of the tread before
    # rows from the back of the top over the nose down to the tread before: (metres in, metres down, share of the wear, normal in and up)
    rows = [(deep, 0.0, 0.15, 0.0, 1.0), (min(0.45 * deep, 0.2), 0.0, 0.6, 0.0, 1.0), (r * 1.1 - out, 0.0, 1.0, -0.12, 1.0), (r * 0.35 - out, 0.3 * r, 1.0, -0.6, 0.8), (-out, r, 0.9, -1.0, 0.25),
            (-out, high, 0.3, -1.0, 0.0)]
    p, n = [], []
    for d, down, share, nd, nz in rows:
        front = d < 0.1
        p.append([(*tr.at(s / W, d + (rag[i] + chip[i] if front else 0.0)), z - down - share * w[i] - (drop[i] if down < high else 0.0)) for i, s in enumerate(col)])
        n.append([unit([*(tr.up * nd + tr.right * lean[i] * (0.5 if nz > 0.5 else 0.8)), nz]) for i in range(len(col))])
    p, n = np.array(p), np.array(n)
    heap.sheet(p[:3], n[:3], k['tread'], tone)
    heap.sheet(p[2:], n[2:], k['edge'], tone)
    back = k['back']                                                                        # the riser under the nose, in the shade of it
    a, b = np.array([tr.at(s / W, back) for s in (s0 + g, s1 - g)])
    look = -np.r_[tr.up, 0.0]
    if out + back > 0.005:
        lip = np.array([[(*tr.at(s / W, -out), z - high) for s in (s0 + g, s1 - g)], [(*tr.at(s / W, back), z - high) for s in (s0 + g, s1 - g)]])
        heap.face([lip[0, 0], lip[0, 1], lip[1, 1], lip[1, 0]], (0, 0, -1), k['riser'], tone * 0.8, [0.4] * 4)
    zs = (z - high, z - high - 0.35 * (under - high), z - under)
    if out + back > 0.005:
        riser = np.array([[(*a, v), (*lerp(a, b, 0.5), v), (*b, v)] for v in zs])
    else:                                                                                  # a block in one piece: its face goes on down from the uneven edge
        riser = np.array([[(*q[:2], q[2] if v == zs[0] else v) for q in p[5]] for v in zs])
    heap.sheet(riser, np.broadcast_to(look, riser.shape), k['riser'], tone * k['riser_tone'], np.array([[k['lip']], [0.94], [1.0]]))
    for e, s, sign in ((ends[0], s0 + g, -1), (ends[1], s1 - g, 1)):
        if e and foot is not None:
            i = 0 if sign < 0 else -1
            low = min(foot, z - under)
            side = [p[0, i], p[2, i], p[4, i], p[5, i], (*tr.at(s / W, back), low), (*tr.at(s / W, deep), low)]
            c = np.array(side)
            heap.face(c, np.r_[tr.right * sign, 0.0], k['riser'], tone * 0.95)
            laid_up(heap, tr.at(s / W, back), tr.at(s / W, deep), low, z - high, tr.right * sign, k, rng)


def laid_up(heap, a, b, foot, top, out, k, rng):
    """The upright side of a step from `a` to `b` (x, y) and from `foot` to `top` as the stones that carry it, in courses, before the plain face that is drawn there already and shows in
    their joints (land.STEP_SIDE). The courses lie at the same heights on every step, so they run through from one to the next; a side lower than `least` stays one stone."""
    w = L.STEP_SIDE
    a, b, long = np.asarray(a, float), np.asarray(b, float), float(np.linalg.norm(np.subtract(b, a)))
    if top - foot < w['least'] or long < 0.12:
        return
    g, quads, z0 = w['joint'] / 2, [], foot
    z1 = (math.floor(foot / w['course']) + 1) * w['course']
    while z0 < top - 0.02:
        z1 = top if top - z1 < w['sliver'] else z1
        cut = rng.uniform(0.3, 0.7) if long > w['long'] or rng.random() < w['split'] * (long > 0.3) else 1.0
        for f0, f1 in ((0.0, cut), (cut, 1.0)) if cut < 1.0 else ((0.0, 1.0),):
            p, q = lerp(a, b, f0 + g / long), lerp(a, b, f1 - g / long)
            quads.append([(*p, z0 + g), (*q, z0 + g), (*q, z1 - g), (*p, z1 - g)])
        z0, z1 = z1, z1 + w['course']
    q, n = np.array(quads), len(quads)
    heap.blocks(q, np.tile(np.r_[out, 0.0], (n, 1)), rng.uniform(*w['relief'], n), w['chamfer'], k['riser'], rng.choice(w['tones'], n), w['rough'], rng)


def flag(heap, corners, z, k, tone, rng, sunk=0.0, side=0.0):
    """A flag of a landing: `corners` (n, 2), going round, and its height (one, or one a corner), a chamfer all round and under it its sides, `side` m high."""
    c = np.asarray(corners, float)
    n, mid = len(c), c.mean(axis=0)
    inner = c + (mid - c) / np.maximum(np.linalg.norm(mid - c, axis=1, keepdims=True), 1e-9) * k['chamfer'] * 1.6
    tilt = rng.uniform(-0.004, 0.004, n)
    low, high = np.c_[c, np.full(n, z - sunk - k['chamfer'] * 0.7) + tilt], np.c_[inner, np.full(n, z - sunk) + tilt]
    heap.face(high, (0, 0, 1), k['tread'], tone)
    for i in range(n):
        j = (i + 1) % n
        o = np.r_[(c[i] + c[j]) / 2 - mid, 0.0]
        heap.face([low[i], low[j], high[j], high[i]], unit(o) + (0, 0, 1.0), k['tread'], tone * 0.97)
        if side:
            down = np.array([0.0, 0.0, side])
            heap.face([low[i] - down, low[j] - down, low[j], low[i]], unit(o), k['tread'], tone * 0.85)


def bed(heap, tr, left, deep, front, tone=1.0):
    """What the joints of a tread show: a dark core `deep` m under its top and `front` m behind its edge, `left` m short of its left end (the gutter)."""
    z, f0 = tr.top - deep, left / tr.wide
    q = [(*tr.at(f0, front), z), (*tr.at(1, front), z), (*tr.at(1, tr.deep), z), (*tr.at(f0, tr.deep), z)]
    heap.face(q, (0, 0, 1), 'joint', tone, [0.7] * 4)
    f = [(*tr.at(f0, front), tr.below - 0.05), (*tr.at(1, front), tr.below - 0.05), (*tr.at(1, front), z), (*tr.at(f0, front), z)]
    heap.face(f, -np.r_[tr.up, 0.0], 'joint', tone, [0.7] * 4)


def tones(rng, k, n=None):
    return rng.choice(k['tones'], n)


def stone_flight(heap, t, treads, held, k, rng):
    """A flight of slabs: `held` says of each tread whether a wall stands at its left and its right."""
    H = t['Hc']
    before = None
    other = {**k, 'tread': k['tread'] + '_b', 'riser': k['riser'] + '_b'}
    for i, tr0 in enumerate(treads):
        gut = k.get('drain')
        tr = tr0.widened(*(k['into'] if h else 0.0 for h in held[i]))
        ground = min(float(T.height_at(H, *p)) for p in (tr.a0, tr.b0, tr.a1, tr.b1))
        foot = min(ground, tr.below) - L.STAIR['side_under']
        left = gut['wide'] if gut and all(held[i]) and tr.wide > gut['least'] else 0.0
        if left:
            drain(heap, tr, treads[i - 1].top if i else tr.below, left, k, rng)
        bed(heap, tr, left, 0.02 + 1.3 * k['worn'] + k['uneven'], 0.03 + k['rough'])                             # (under the deepest wear)
        mid, width = left + (tr.wide - left) / 2, k['path']
        heavy = rng.uniform(0.6, 1.25)
        worn = lambda s: k['worn'] * heavy * math.exp(-((s - mid) / width) ** 2)
        cuts = left + along_row(tr.wide - left, k['long'], rng, before - left if before is not None else None)
        before = cuts
        landing = tr.deep > 0.8
        tuck = 0.07 + k['rough'] if i + 1 < len(treads) else 0.02                         # under the step over it, whose edge is uneven and chipped
        deep = k['border'] if landing else tr.deep + tuck
        if k['setts']:
            deep = k['kerb']
            setts(heap, tr, left, k, rng)
        for j in range(len(cuts) - 1):
            new = rng.random() < k['new']
            z = tr.top + rng.uniform(-1, 1) * k['uneven']
            tread_slab(heap, tr, cuts[j], cuts[j + 1], z, (lambda s: 0.0) if new else worn, other if rng.random() < k['other'] else k, float(tones(rng, k)) * (1.05 if new else 1.0), rng, foot,
                 (j == 0 and (bool(left) or not held[i][0]), j == len(cuts) - 2 and not held[i][1]), deep, i == 0)
        behind = k['kerb'] if k['setts'] else k['border'] if landing else None
        for f, sign, free in ((0.0, -1, not held[i][0]), (1.0, 1, not held[i][1])) if behind else ():      # the open side of a tread behind its slabs, whose ends close the front of it alone
            if free:
                heap.face([(*tr.at(f, behind), foot), (*tr.at(f, tr.deep), foot), (*tr.at(f, tr.deep), tr.top - 0.012), (*tr.at(f, behind), tr.top - 0.012)], np.r_[tr.right * sign, 0.0], k['riser'], 0.95)
                laid_up(heap, tr.at(f, behind), tr.at(f, tr.deep), foot, tr.top - k['nose'][1], tr.right * sign, k, rng)
        if i + 1 < len(treads) and not any(held[i]):                                       # a step that goes on beyond the one over it: the bank behind its ends is held by a stone
            over = treads[i + 1]
            for p, q in ((tr.a1, over.a0), (over.b0, tr.b1)):
                if np.linalg.norm(q - p) > 0.01:
                    bank = [min(max(float(T.height_at(H, *v)), tr.top - 0.01), over.top - 0.01) for v in (q, p)]
                    heap.face([(*p, foot), (*q, foot), (*q, bank[0]), (*p, bank[1])], -np.r_[tr.up, 0.0], k['riser'], 0.9)
                    laid_up(heap, p, q, foot, min(bank), -tr.up, k, rng)
        if landing and not k['setts']:
            landing_flags(heap, tr, left, k['border'], tuck, k, rng)
        corner_dirt(heap, tr, held[i], left, k, rng)


def bay(heap, tr, runs, k, rng):
    """The corner that the walls make beside a landing, past the straight line between the ends of its two edges: flags in rows along that line, cut off
    under the walls. One stone of up to 12 m2 read as bare ground between the laid steps."""
    for a, b, sign in ((tr.a0, tr.a1, -1), (tr.b0, tr.b1, 1)):
        along = unit(b - a)
        out = np.array([along[1], -along[0]]) * (1 if np.array([along[1], -along[0]]) @ tr.right * sign > 0 else -1)
        for _side, run in runs:
            far = []
            for c, n in zip(run.c, run.n):
                q = min((c + n * 0.15, c - n * 0.15), key=lambda v: (v - a) @ out)                # the face that looks to the stair
                if 0.04 < (q - a) @ out < 3.5 and 0.05 < (q - a) @ along < np.linalg.norm(b - a) - 0.05:
                    far.append(q)
            if far:
                far = sorted(far, key=lambda q: (q - a) @ along)
                back = [b + out * 0.1, *(q + out * 0.1 for q in reversed(far)), a + out * 0.1]
                floor = shapely.make_valid(Polygon([a - out * 0.05, b - out * 0.05, *back]))
                heap.face([(*v, tr.top - 0.03) for v in (a - out * 0.05, b - out * 0.05, *back)], (0, 0, 1), 'joint', 1.0, [0.7] * (len(back) + 2))
                s, d = (np.asarray(shapely.get_coordinates(floor) - a) @ v for v in (along, out))
                rows, g = along_row(d.max() - d.min(), k['flag'], rng), k['joint'] / 2
                for d0, d1 in zip(d.min() + rows, d.min() + rows[1:]):
                    cuts = s.min() + along_row(s.max() - s.min(), k['long'], rng)
                    for s0, s1 in zip(cuts, cuts[1:]):
                        stone = footprint(*(a + along * u + out * v for u, v in ((s0 + g, d0 + g), (s1 - g, d0 + g), (s1 - g, d1 - g), (s0 + g, d1 - g))))
                        for part in shapely.get_parts(floor.intersection(stone)):
                            if part.geom_type == 'Polygon' and part.area > 0.01:
                                flag(heap, shapely.get_coordinates(part.exterior)[:-1], tr.top + rng.uniform(-1, 1) * k['uneven'] * 0.7, k, float(tones(rng, k)), rng)


def landing_flags(heap, tr, left, start, tuck, k, rng):
    """The flags of a landing behind its first row of slabs, the last row `tuck` m under the next step."""
    n = max(1, int(round((tr.deep - start) / np.mean(k['flag']))))
    rows = np.linspace(start, tr.deep, n + 1)
    rows[1:-1] += rng.uniform(-0.05, 0.05, max(n - 1, 0))
    rows[-1] += tuck
    before, g = None, k['joint'] / 2
    for d0, d1 in zip(rows, rows[1:]):
        cuts = left + along_row(tr.wide - left, k['flag'], rng, before - left if before is not None else None)
        before = cuts
        for s0, s1 in zip(cuts, cuts[1:]):
            c = [tr.at((s0 + g) / tr.wide, d0 + g), tr.at((s1 - g) / tr.wide, d0 + g), tr.at((s1 - g) / tr.wide, d1 - g), tr.at((s0 + g) / tr.wide, d1 - g)]
            flag(heap, c, tr.top + rng.uniform(-1, 1) * k['uneven'] * 0.7, k, float(tones(rng, k)), rng)


def setts(heap, tr, left, k, rng):
    """The floor of a tread behind its kerb: round cobbles set in rows, and a band of bricks on edge down its middle, where people walk."""
    start, end = k['kerb'] + 0.004, tr.deep - 0.004
    band = k['band'] / 2
    mid = tr.wide / 2
    for name, s0, s1, size, along in (('cobble', left, mid - band, k['setts'], None), ('cobble', mid + band, tr.wide, k['setts'], None), ('brick', mid - band, mid + band, (0.065, 0.065), 0.22)):
        if s1 - s0 < 0.05 or end - start < 0.03:
            continue
        rows = max(1, int(round((end - start) / (np.mean(size) if along is None else 0.075))))
        d = np.linspace(start, end, rows + 1)
        quads, tone = [], []
        for i, (d0, d1) in enumerate(zip(d, d[1:])):
            n = max(1, int(round((s1 - s0) / (np.mean(size) if along is None else along))))
            c = np.linspace(s0, s1, n + 1)
            if along is None:
                c[1:-1] += rng.uniform(-0.02, 0.02, n - 1) + (0.5 if i % 2 else 0.0) * (s1 - s0) / n * 0.5
            elif i % 2:
                c = np.r_[s0, c[:-1] + along / 2, s1]
            for a, b in zip(c, c[1:]):
                z = tr.top - 0.012 + rng.uniform(-0.004, 0.004)
                quads.append([(*tr.at((a + 0.003) / tr.wide, d0 + 0.003), z), (*tr.at((b - 0.003) / tr.wide, d0 + 0.003), z), (*tr.at((b - 0.003) / tr.wide, d1 - 0.003), z), (*tr.at((a + 0.003) / tr.wide, d1 - 0.003), z)])
                tone.append(float(tones(rng, k)))
        heap.blocks(quads, np.tile([0.0, 0.0, 1.0], (len(quads), 1)), 0.016 if along is None else 0.008, 0.03 if along is None else 0.008, name, np.array(tone), 0.003, rng)


def drain(heap, tr, low, wide, k, rng):
    """The gutter down the left side of a flight, one dished stone a tread, falling with the stair."""
    g = k['joint'] / 2
    deep = k['drain']['deep']
    n = max(1, int(round(tr.deep / 0.5)))
    for a in range(n):
        d0, d1 = tr.deep * a / n + g, tr.deep * (a + 1) / n - g
        rise = lambda d: (low + (tr.top - low) * min(d / min(tr.deep, 0.6), 1.0)) - deep
        cols = np.array([0.0, 0.3, 0.7, 1.0]) * (wide - 2 * g) + g
        dish = np.array([0.0, 0.03, 0.03, 0.0])
        p = np.array([[(*tr.at(s / tr.wide, d), rise(d) - e) for s, e in zip(cols, dish)] for d in (d0, d1)])
        lean = np.array([0.35, 0.15, -0.15, -0.35])
        slope = unit(np.r_[-tr.up * (tr.top - low) / max(tr.deep, 0.3), 1.0])
        n_ = np.array([[unit(slope + np.r_[tr.right * v, 0.0]) for v in lean]] * 2)
        heap.sheet(p, n_, k['tread'], float(tones(rng, k)) * 0.9, 0.8)


def corner_dirt(heap, tr, held, left, k, rng):
    """Earth and moss in the corner between a tread, the riser behind it and a wall, none of it past the end of the tread."""
    for side, s, sign in ((0, left, 1), (1, tr.wide, -1)):
        if not held[side] or rng.random() > k['dirt'] or (side == 0 and left):
            continue
        a, b = rng.uniform(0.2, 0.45), min(rng.uniform(0.12, 0.22), 0.6 * tr.deep)
        at = lambda u, d, z: (*tr.at((s + sign * u) / tr.wide, tr.deep - d), tr.top + z)
        family, turn = 'moss' if rng.random() < 0.6 else 'earth', np.arange(7) * np.pi / 3.5
        for f in np.linspace(0.0, 1.0, rng.integers(4, 7)):                          # cushions that touch, the largest in the corner, smaller along the riser and the wall
            for u, d in ((a * f, 0.01), (0.02, b * f)) if f else ((0.0, 0.0),):
                r = 0.085 * (1.0 - 0.75 * f) * rng.uniform(0.7, 1.25)
                rim = [at(max(u + r * 1.3 * math.cos(v), -0.02), d + r * math.sin(v), -0.004) for v in turn + rng.uniform(0, 1)]
                peak = np.array(at(u, d, 0.35 * r))
                look = [unit(q - peak + (0, 0, 1.6 * r)) for q in np.array(rim)]
                heap.sheet([[peak] * 8, rim + rim[:1]], [[(0, 0, 1.0)] * 8, look + look[:1]], family, float(rng.choice((0.92, 1.0, 1.08))))
        if rng.random() < k['weeds']:
            for _ in range(rng.integers(1, 4)):
                u = rng.uniform(0.1, 0.8) * a
                weed(heap, at(u, rng.uniform(0.1, 0.5) * b, 0.0), rng.uniform(0.08, 0.22), rng, sign * np.asarray(tr.right)[:2], u - 0.03)


def weed(heap, at, high, rng, off=None, room=0.0):
    """A tuft of a few blades, each bent once; `off` the way away from the stone beside it and `room` how far that is: no blade goes into it."""
    at = np.asarray(at, float)
    for a in rng.uniform(0, 2 * np.pi) + np.arange(rng.integers(5, 9)) * 2.4:
        u, h, w = np.array([math.cos(a), math.sin(a), 0.0]), high * rng.uniform(0.6, 1.0), 0.012
        v = np.array([-u[1], u[0], 0.0]) * w
        bend = rng.uniform(0.5, 0.8)
        if off is not None and -(u[:2] @ off) * bend * h > room:
            bend = max(room, 0.0) / (-(u[:2] @ off) * h)
        m, tip = at + u * 0.4 * bend * h + (0, 0, 0.65 * h), at + u * bend * h + (0, 0, 0.9 * h)
        tone = float(rng.choice((0.85, 1.0, 1.15)))
        for blade in ((at - v, at + v, m + v * 0.8), (at - v, m + v * 0.8, m - v * 0.8), (m - v * 0.8, m + v * 0.8, tip)):
            front = unit(np.cross(blade[1] - blade[0], blade[2] - blade[0]))
            for tri, face in ((blade, front), (blade[::-1], -front)):                     # both sides look to the sky, each no further than its own front allows
                heap.add([tri], unit((0, 0, 1.0) + face * (0.2 + max(0.0, -face[2]))), 'weed', tone)


# ---------------------------------------------------------------------------------------------------- the walls beside a flight
class Run:
    """The cheeks of one side of a flight that follow each other: the points of their middle line, what lies across it at each (the cut of a joint), and the heights of their tops."""

    def __init__(self, items):
        self.c, self.n, self.top, self.base = [], [], [], []
        for it in items:
            (a, na), (b, nb) = it[6]
            if (b - a) @ (-na[1], na[0]) > 0.0:                                       # as edges.cheek: across looks to one side all along
                na, nb = -na, -nb
            if not self.c:
                self.c.append(a); self.n.append(na); self.top.append(it[5][0])
            self.c.append(b); self.n.append(nb); self.top.append(it[5][1])
            self.base.append(it[1][2] - it[2][2] / 2)
        self.low = min(self.base)
        self.measure()

    @classmethod
    def along_line(cls, c, n, top):
        """A run that is no cheek of the plan: its points, what lies across it at each, the heights of its top."""
        out = cls.__new__(cls)
        out.c, out.n, out.top = c, n, top
        out.measure()
        return out

    def measure(self):
        self.c, self.n, self.top = np.array(self.c), np.array(self.n), np.array(self.top)
        self.s = np.r_[0.0, np.cumsum(np.hypot(*np.diff(self.c, axis=0).T))]
        d = np.diff(self.c, axis=0)
        h = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
        self.bends = [self.s[i + 1] for i in range(len(h) - 1) if abs(h[i + 1] - h[i]) > math.radians(5)]
        grade = np.diff(self.top) / np.diff(self.s)
        self.kinks = sorted({*self.bends, *(self.s[i + 1] for i in range(len(grade) - 1) if abs(grade[i + 1] - grade[i]) > 0.1)})

    def at(self, s, off=0.0):
        """The point of the plan s m along and `off` m across, straight on past the ends."""
        i = int(np.clip(np.searchsorted(self.s, s, side='right') - 1, 0, len(self.s) - 2))
        f = (s - self.s[i]) / max(self.s[i + 1] - self.s[i], 1e-9)
        return lerp(self.c[i], self.c[i + 1], f) + lerp(self.n[i], self.n[i + 1], min(max(f, 0.0), 1.0)) * off

    def height(self, s):
        return float(np.interp(s, self.s, self.top))

    def part(self, s0, s1):
        """The run from s0 to s1 m along it."""
        out = copy.copy(self)
        s = np.r_[s0, [v for v in self.s if s0 + 0.02 < v < s1 - 0.02], s1]
        out.c, out.n, out.top = np.array([self.at(v) for v in s]), np.array([self.at(v, 1.0) - self.at(v) for v in s]), np.array([self.height(v) for v in s])
        out.s = s - s0
        out.bends, out.kinks = ([v - s0 for v in vs if s0 + 0.02 < v < s1 - 0.02] for vs in (self.bends, self.kinks))
        return out

    def along(self, s):
        e = 0.05
        return unit(self.at(min(s + e, self.s[-1])) - self.at(max(s - e, 0.0)))


def runs_of(plan, wid):
    """[(side, Run)] of the cheeks of the way `wid`."""
    out, row = [], []
    for it in (i for i in plan if i[0] == 'cheek' and len(i) > 7 and i[7] == wid):
        if row and (row[-1][8] != it[8] or np.linalg.norm(np.asarray(row[-1][6][1][0]) - it[6][0][0]) > 0.02):
            out.append((row[-1][8], Run(row))); row = []
        row.append(it)
    if row:
        out.append((row[-1][8], Run(row)))
    return out


def jointed(runs, w):
    """The walls of a flight with their corners made: ([(side, Run, (whether its start, its end is joined))], [(the middle of a post, the way of a wall there, its top, its lowest)]). Where two
    walls of a side meet, in a sharp turn or at a step in their height, each went on through the other. One post stands there and both end in it; a stub shorter than `stub` m is that post."""
    walls = [[side, run, [False, False]] for side, run in runs]
    posts = []
    for side in (-1, 1):
        mine = [e for e in walls if e[0] == side]
        for one, two in zip(mine, mine[1:]):
            a, b = one[1], two[1]
            if a is None or b is None:
                continue
            ends = [(i, j, float(np.linalg.norm(a.c[i] - b.c[j]))) for i in (0, -1) for j in (0, -1)]
            i, j, far = min(ends, key=lambda e: e[2])
            if far > w['corner']:
                continue
            stub = next((r for r in (a, b) if r.s[-1] < w['stub']), None)
            c = (a.c[i] + b.c[j]) / 2 if stub is None else stub.at(stub.s[-1] / 2)
            longer = max((a, b), key=lambda r: r.s[-1])
            posts.append((c, longer.along(0.0 if (i if longer is a else j) == 0 else longer.s[-1]), max(a.top[i], b.top[j]), min(a.low, b.low)))
            for entry, end in ((one, i), (two, j)):
                run = entry[1]
                if run is stub:
                    entry[1] = None
                    continue
                s = np.linspace(0.0, run.s[-1], int(run.s[-1] / 0.01) + 2)
                clear = np.array([np.abs(run.at(v) - c).max() for v in s]) >= w['pier'] / 2 - 0.08     # it goes a little into the post
                off = np.array([np.linalg.norm(run.at(v) - c) for v in s])
                off[(s if end == 0 else run.s[-1] - s) > w['corner'] + w['pier']] = np.inf             # from where the wall goes past the middle of the post: one that began on its far
                by = int(np.argmin(off))                                                              # side ran out beyond it, an open end with a coping in the air
                entry[1] = run.part(s[by + int(np.argmax(clear[by:]))], run.s[-1]) if end == 0 else run.part(0.0, s[by - int(np.argmax(clear[by::-1]))])
                entry[2][0 if end == 0 else 1] = True
    return [(side, run, tuple(joined)) for side, run, joined in walls if run is not None], posts


def at_landings(walls, w):
    """(walls, posts) as jointed gives them, with a post where a wall goes from a slope to a level stretch of `landing` m or more: the courses go with the coping, and there they turned in the middle of a face."""
    out, posts = [], []
    for side, run, joined in walls:
        flat = np.abs(np.diff(run.top) / np.diff(run.s)) <= w['level']
        ends, i = [], 0
        while i < len(flat):
            j = i
            while j < len(flat) and flat[j]:
                j += 1
            if j > i and run.s[j] - run.s[i] >= w['landing']:
                ends += [run.s[k] for k in (i, j) if min(run.s[k], run.s[-1] - run.s[k]) > w['stub']]
            i = max(j, i + 1)
        room, cuts = w['pier'] / 2 - 0.08, [0.0, *ends, run.s[-1]]                       # a wall goes a little into its post
        for k, (s0, s1) in enumerate(zip(cuts, cuts[1:])):
            first, last = k == 0, k == len(cuts) - 2
            out.append((side, run.part(s0 if first else s0 + room, s1 if last else s1 - room) if ends else run, (joined[0] if first else True, joined[1] if last else True)))
        posts += [(run.at(s), run.along(s), run.height(s), float(run.low)) for s in ends]
    return out, posts


def bank_low(plan, item, treads, ground):
    """The rule of the drawn ground beside the walls of a flight near a corner (jointed), as a function (x, y, z) -> z, or None without a corner. The bank between the two legs of a sharp turn, as steep as a wall,
    crossed the face at a slant and left splinters of stone. Within `wide` m of the face the ground lies no higher than straight out from the wall at that distance: at the edge that is
    its own height, so nothing parts. The distance is whole up to `full` m from the corner and none at `long` m. Under the treads nothing changes, and on the stair's side the ground straight out is as high."""
    wid = item[1]
    if L.FLIGHTS[wid] == 'timber':
        return None
    w, b = {**L.STAIR_WALL['all'], **L.STAIR_WALL.get(L.FLIGHTS[wid], {}), **L.STAIR_WALL.get(wid, {})}, L.BANK_STRIP
    legs = [(LineString(run.c), end) for _side, run, joined in jointed(runs_of(plan, wid), w)[0] for end in (0, 1) if joined[end]]
    if not legs:
        return None
    steps = shapely.union_all([footprint(tr.a0, tr.b0, tr.a1, tr.b1) for tr in treads])
    shapely.prepare(steps)

    def low(x, y, z):
        x, y, z = np.asarray(x, float).ravel(), np.asarray(y, float).ravel(), np.array(z, float).ravel()
        p = shapely.points(x, y)
        for line, end in legs:
            s = shapely.line_locate_point(line, p)
            q = shapely.get_coordinates(shapely.line_interpolate_point(line, s))
            reach = w['thick'] / 2 + b['wide'] * np.interp(line.length - s if end else s, (b['full'], b['long']), (1.0, 0.0))
            out = np.column_stack([x, y]) - q
            far = np.hypot(*out.T)
            k = np.flatnonzero((far < reach) & (far > 1e-6))
            edge = q[k] + out[k] * (reach[k] / far[k])[:, None]
            free = ~shapely.contains_xy(steps, x[k], y[k])
            k, edge = k[free], edge[free]
            if len(k):
                z[k] = np.minimum(z[k], ground(*edge.T))
        return z
    low.near = shapely.union_all([shapely.ops.substring(line, *((line.length - b['long'], line.length) if end else (0.0, b['long']))).buffer(w['thick'] / 2 + b['wide'] + 0.05) for line, end in legs])
    return low


def cut_at(cuts, bends, near=0.12):
    """The cuts of a course with one at every bend: a stone does not go round a corner."""
    cuts = [c for c in cuts if all(abs(c - b) > near for b in bends)] + list(bends)
    return np.sort(np.array(cuts))


def stair_wall(heap, run, relief, w, rng, bare=()):
    """The two faces of a wall beside a flight in courses that go with the coping and are counted down from it, over a core of pale mortar (land.STAIR_WALL); at its `bare` ends (0 the start, 1 the end), which no post closes, the courses go round."""
    half, mortar = w['thick'] / 2, (w['mortar'][0], [w['mortar'][1]] * 4)
    total = run.s[-1]
    courses, z, most = [], 0.0, run.top.max() - run.low + 0.3
    while z < most:
        h = rng.uniform(*w['course'])
        courses.append((z, z + h)); z += h
    for side in (-1, 1):
        quads, outs, tone = [], [], []

        def add(s0, s1, low, high):
            g = w['joint'] / 2
            p0, p1 = run.at(s0 + g, side * half), run.at(s1 - g, side * half)
            quads.append([(*p0, low[0] + g), (*p1, low[1] + g), (*p1, max(high[1] - g, low[1] + g)), (*p0, max(high[0] - g, low[0] + g))])
            u = unit(p1 - p0)
            o = np.array([-u[1], u[0]])
            outs.append((*(o if o @ (run.at(s0, side) - run.at(s0)) > 0 else -o), 0.0))
            tone.append(tones(rng, w))
        before = None
        for z0, z1 in courses:
            cuts = along_row(total, w['long'], rng, before)
            before = cuts
            cuts = cut_at(cuts, run.kinks)
            for s0, s1 in zip(cuts, cuts[1:]):
                m = [run.at(s, side * (half + 0.12)) for s in (s0, (s0 + s1) / 2, s1)]
                t0, t1 = run.height(s0), run.height(s1)
                if max(t0, t1) - z0 < min(float(relief.at(*q)) for q in m) - 0.25 or max(t0, t1) - z0 < run.low:
                    continue
                add(s0, s1, (t0 - z1, t1 - z1), (t0 - z0, t1 - z0))
        n = len(quads)
        cool = rng.random(n) < w['cool']
        relief_ = rng.uniform(*w['relief'], n)
        q, o, tn = np.array(quads), np.array(outs), np.array(tone)
        for fam, pick in ((w['stone'], ~cool), (w['stone_b'], cool)):
            heap.blocks(q[pick], o[pick], relief_[pick], w['chamfer'], fam, tn[pick], w['rough'], rng)
        for i in range(len(run.c) - 1):                                                # the core that the joints show
            a, b = run.c[i] + run.n[i] * side * (half - 0.002), run.c[i + 1] + run.n[i + 1] * side * (half - 0.002)
            heap.face([(*a, run.low), (*b, run.low), (*b, run.top[i + 1]), (*a, run.top[i])], (*(run.n[i] * side), 0.0), w['stone_b'], *mortar)
    for end in bare:
        s, sign = (0.0, -1) if end == 0 else (total, 1)
        out, top, g = np.r_[run.along(s) * sign, 0.0], run.height(s), w['joint'] / 2
        a, b = run.at(s, -half), run.at(s, half)
        heights = [(max(top - z1, run.low), top - z0) for z0, z1 in courses]
        heights = [(z0, z1) for z0, z1 in heights if z1 - z0 > w['sliver']]
        q = np.array([[(*a, z0 + g), (*b, z0 + g), (*b, z1 - g), (*a, z1 - g)] for z0, z1 in heights])
        heap.blocks(q, np.tile(out, (len(q), 1)), rng.uniform(*w['relief'], len(q)), w['chamfer'], w['stone'], np.array([tones(rng, w) for _ in q]), w['rough'], rng)
        heap.face([(*a, run.low), (*b, run.low), (*b, top), (*a, top)], out, w['stone_b'], *mortar)


def coping(heap, run, w, rng, ends=(0.0, 0.0)):
    """The slabs on a wall, going with its slope, rounded over at both edges; `ends`: how far they go on past the wall's ends."""
    half, thick = w['thick'] / 2 + w['lip'], w['cap']
    cuts = cut_at(np.clip(along_row(run.s[-1] + sum(ends), w['cap_long'], rng) - ends[0], -ends[0], run.s[-1] + ends[1]), run.bends)
    r = 0.028
    prof = [(-half, -thick, -1.0, 0.0), (-half, -r, -1.0, 0.25), (-half + 0.35 * r, -0.3 * r, -0.6, 0.8), (-half + 1.2 * r, 0.0, -0.1, 1.0), (0.0, 0.006, 0.0, 1.0),
            (half - 1.2 * r, 0.0, 0.1, 1.0), (half - 0.35 * r, -0.3 * r, 0.6, 0.8), (half, -r, 1.0, 0.25), (half, -thick, 1.0, 0.0)]
    top = lambda s: float(np.interp(s, run.s, run.top)) if 0 <= s <= run.s[-1] else run.height(np.clip(s, 0, run.s[-1])) + (s - np.clip(s, 0, run.s[-1])) * (
        (run.top[1] - run.top[0]) / (run.s[1] - run.s[0]) if s < 0 else (run.top[-1] - run.top[-2]) / (run.s[-1] - run.s[-2]))
    for s0, s1 in zip(cuts, cuts[1:]):
        if s1 - s0 < 0.05:
            continue
        tone, lift, g = float(tones(rng, w)) * w['cap_tone'], rng.uniform(-0.006, 0.006), 0.004
        cols = np.r_[s0 + g, s0 + g + 0.015, [b for b in run.s if s0 + 0.05 < b < s1 - 0.05], s1 - g - 0.015, s1 - g]
        drop = np.r_[0.01, np.zeros(len(cols) - 2), 0.01]
        u = run.along((s0 + s1) / 2)
        grade = (top(s1) - top(s0)) / (s1 - s0)
        up = unit([*(-u * grade), 1.0])
        p, n = [], []
        for o, dz, no, nz in prof:
            p.append([(*run.at(s, o), top(s) + w['seat'] + thick + dz + (lift - e) * (dz > -thick)) for s, e in zip(cols, drop)])
            n.append([unit(np.r_[(run.at(s, 1.0) - run.at(s)), 0.0] * no + up * nz + np.r_[u * t_, 0.0]) for s, t_ in zip(cols, np.r_[-0.6, np.zeros(len(cols) - 2), 0.6])])
        p, n = np.array(p), np.array(n)
        heap.sheet(p, n, w['cap_stone'], tone)
        for i, sign in ((0, -1), (-1, 1)):
            heap.face(p[:, i], (*(u * sign), 0.0), w['cap_stone'], tone * 0.9)
    # the underside, seen from below where a wall stands over a drop
    for i in range(len(run.c) - 1):
        for side in (-1, 1):
            q = [run.c[i] + run.n[i] * side * w['thick'] / 2, run.c[i + 1] + run.n[i + 1] * side * w['thick'] / 2, run.c[i + 1] + run.n[i + 1] * side * half, run.c[i] + run.n[i] * side * half]
            z = [run.top[i], run.top[i + 1], run.top[i + 1], run.top[i]]
            heap.face([(*a, b + w['seat']) for a, b in zip(q, z)], (0, 0, -1), 'joint', 1.0, [0.5] * 4)


def base_of(c, along, treads, w):
    """(width, top) of the wider stone round the foot of a post that stands in the steps, or None. The nose of a step that lies nearly in the plane of the post's face came through it here and
    there; of the widths of land.STAIR_WALL `base` the one is taken whose sides lie furthest from every nose, and it is as high as the highest of these steps."""
    t_ = np.array([-along[1], along[0]])
    best = None
    for wide in np.arange(w['pier'] + w['base'][0], w['pier'] + w['base'][1] + 1e-6, 0.02):
        square = Polygon([c + (along * a + t_ * b) * wide / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        met = [tr for tr in treads if footprint(tr.a0, tr.b0, tr.a1, tr.b1).buffer(0.03).intersects(square)]
        if not met:
            return None
        room = 1.0
        for tr in met:
            nose = LineString([tr.a0, tr.b0]).intersection(square.buffer(0.15))
            if nose.length > 0.05:
                room = min(room, *(max(abs((np.array(q) - c) @ ax * sign - wide / 2) for q in nose.coords) for ax in (along, t_) for sign in (-1, 1)))      # how far the nose is off that face, where it is furthest
        if best is None or room > best[0] + 1e-6:
            best = (room, wide, max(tr.top for tr in met) + w['base'][2])
    return best[1:]


def pier(heap, c, along, low, top, w, rng, cap=True, base=None, edge=0.02):
    """The stone post that a wall ends in: courses of dressed blocks, their edges cut by `edge`, a cap, a low point on it; `base`: the wider stone at its foot (base_of)."""
    s, t_ = w['pier'], np.array([-along[1], along[0]])
    ax = [np.r_[along, 0.0], np.r_[t_, 0.0], np.array([0.0, 0.0, 1.0])]
    n = max(1, int(round((top - low) / w['pier_course'])))
    hs = np.linspace(low, top, n + 1)
    for z0, z1 in zip(hs, hs[1:]):
        heap.box(((*c, (z0 + z1) / 2), ax), (s + rng.uniform(-0.008, 0.012), s + rng.uniform(-0.008, 0.012), z1 - z0 - 0.008), w['stone'], float(tones(rng, w)), edge, (-1, 1) if cap or z1 < top else (-1,))
    if base:                                                                               # in courses of its own, the highest whole, over a core for their joints
        tone, m = float(tones(rng, w)) * 0.96, max(1, int(round((base[1] - low) / (1.15 * w['pier_course']))))
        zs = np.linspace(base[1], low, m + 1)
        for i, (z1, z0) in enumerate(zip(zs, zs[1:])):
            wide = base[0] - 0.006 * (i % 2)
            heap.box(((*c, (z0 + z1) / 2), ax), (wide, wide, z1 - z0 - 0.008), w['stone'], tone * (1.0, 0.93, 1.05)[i % 3], 0.025, (-1, 1) if i else (-1,))
        heap.box(((*c, (low + base[1]) / 2), ax), (base[0] - 0.05, base[0] - 0.05, base[1] - low - 0.03), 'joint', 1.05, covered=(-1, 1))
    heap.box(((*c, (low + top) / 2), ax), (s - 0.03, s - 0.03, top - low), 'joint', 1.05, covered=(-1, 1))
    if not cap:
        return
    cap, lip = w['pier_cap'], s + 2 * w['lip']
    tone = float(tones(rng, w)) * w['cap_tone']
    heap.box(((*c, top + cap / 2), ax), (lip, lip, cap), w['cap_stone'], tone, 0.022)
    base = [np.r_[c + along * a * (lip / 2 - 0.05) + t_ * b * (lip / 2 - 0.05), top + cap] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    tip = np.r_[c, top + cap + 0.09]
    for a, b in zip(base, base[1:] + base[:1]):
        heap.face([a, b, tip], unit((a + b) / 2 - tip + (0, 0, 0.2)), w['cap_stone'], tone)


def foot_post(run, treads, start):
    """Where the rail over the wall `run` goes on down to, as (point, height): beside the tread `start` of the flight. The walls of a flight begin where the way at its foot is passed, and a rail
    that did so too ended in the air half a storey up. None for a wall that does not begin a side."""
    f = int(np.linalg.norm(treads[start].at(1.0, 0.0) - run.c[0]) < np.linalg.norm(treads[start].at(0.0, 0.0) - run.c[0]))
    edge = lambda tr: np.asarray(tr.at(f, tr.deep / 2))
    beside = min(range(len(treads)), key=lambda i: np.linalg.norm(edge(treads[i]) - run.c[0]))
    if beside <= start or LineString([edge(tr) for tr in treads[start:beside + 1]]).length > 4.0:
        return None
    return run.c[0] + edge(treads[start]) - edge(treads[beside]), run.top[0] + treads[start].top - treads[beside].top


def timber_flight(heap, t, treads, runs, k, rng):
    """A stair of planks on two beams, a rail on posts at each side where a wall would be."""
    H = t['Hc']
    up3 = np.array([0.0, 0.0, 1.0])

    for i, tr in enumerate(treads):
        n = max(2, int(round((tr.deep + 0.03) / 0.17)))
        d = np.linspace(-0.03, tr.deep, n + 1)
        for d0, d1 in zip(d, d[1:]):                                                       # the boards of a tread, each across the whole stair, its ends uneven
            e0, e1 = -rng.uniform(0.0, 0.03) / tr.wide, 1 + rng.uniform(0.0, 0.03) / tr.wide
            c = [tr.at(e0, d0 + 0.004), tr.at(e1, d0 + 0.004), tr.at(e1, d1 - 0.004), tr.at(e0, d1 - 0.004)]
            z, th = tr.top + rng.uniform(-0.003, 0.003), 0.05
            tone = float(tones(rng, k))
            top = [(*q, z) for q in c]
            heap.face(top, up3, 'plank', tone)
            for a, b in zip(range(4), (1, 2, 3, 0)):
                m = np.r_[(c[a] + c[b]) / 2 - np.mean(c, axis=0), 0.0]
                heap.face([(*c[a], z - th), (*c[b], z - th), top[b], top[a]], m, 'plank', tone * 0.9)
        r_ = [tr.at(0.01, 0.02), tr.at(0.99, 0.02)]
        heap.face([(*r_[0], tr.below - 0.06), (*r_[1], tr.below - 0.06), (*r_[1], tr.top - 0.05), (*r_[0], tr.top - 0.05)], -np.r_[tr.up, 0.0], 'timber', 0.8, [0.75, 0.75, 0.4, 0.4])
    for f in (0.0, 1.0):                                                                    # the two beams, along the ends of the treads
        line = [np.r_[tr.at(f, 0.0) + tr.right * (0.05 if f else -0.05), tr.below + 0.05] for tr in treads] + [np.r_[treads[-1].at(f, treads[-1].deep) + treads[-1].right * (0.05 if f else -0.05), treads[-1].top]]
        i = 0
        while i < len(line) - 1:
            j = i + 1
            while j < len(line) - 1 and j - i < 9 and abs(unit(line[j + 1] - line[i])[:2] @ unit(line[i + 1] - line[i])[:2] / max(np.linalg.norm(unit(line[j + 1] - line[i])[:2]) * np.linalg.norm(unit(line[i + 1] - line[i])[:2]), 1e-9)) > 0.996:
                j += 1
            heap.beam(line[i] - (0, 0, 0.08), line[j] - (0, 0, 0.08), (0.08, 0.30), 'timber', float(tones(rng, k)), 0.008)
            i = j
    for _side, run in runs:
        n = max(1, int(round(run.s[-1] / 1.5)))
        posts = [run.at(s) for s in np.linspace(0.0, run.s[-1], n + 1)]
        tops = [run.height(s) + 0.06 for s in np.linspace(0.0, run.s[-1], n + 1)]
        foot = foot_post(run, treads, k['rail_from'])
        if foot is not None:
            posts, tops = [foot[0], *posts], [foot[1] + 0.06, *tops]
        for q, h in zip(posts, tops):
            low = min(float(T.height_at(H, *q)), h - 0.95) - 0.3
            heap.beam((*q, low), (*q, h + 0.10), (0.10, 0.10), 'timber', float(tones(rng, k)), 0.008)
        for a, b, h0, h1 in zip(posts, posts[1:], tops, tops[1:]):
            heap.beam((*a, h0), (*b, h1), (0.12, 0.05), 'plank', float(tones(rng, k)), 0.008)
            heap.beam((*a, h0 - 0.42), (*b, h1 - 0.42), (0.035, 0.10), 'plank', float(tones(rng, k)), 0.008)


def foot_on_quay(tr):
    """Whether the lowest tread stands on the paving of the quay (parts/quayside.py pave), whose flags come up to it: a row of the stair's own would lie through them."""
    q, (x, y) = spec.QUAYSIDE, (tr.a0 + tr.b0) / 2
    return q['x'][0] < x < q['x'][1] and y < T.quay_face(x) + q['inland'] + 0.6 and tr.top < spec.QUAY_Z + 0.4


def apron(heap, t, tr, k, rng):
    """A row of flags on the ground before the lowest step, so a flight stands on a floor and not on a slope of earth."""
    H = t['Hc']
    deep, more = k['apron']
    if not deep:
        return
    cuts, row = along_row(tr.wide + 2 * more, k['flag'], rng), []
    for s0, s1 in zip(cuts, cuts[1:]):
        a, b = (tr.a0 + tr.right * (s - more) for s in (s0 + 0.006, s1 - 0.006))
        d = deep * rng.uniform(0.85, 1.1)
        c = np.array([a - tr.up * d, b - tr.up * d, b + tr.up * 0.03, a + tr.up * 0.03])
        row.append((c, np.array([float(T.surface(H, *p)) for p in c])))            # each lies as the ground does: level, its lower corner hung in the air where the ground falls
    if max(np.ptp(z) for _c, z in row) > k['apron_fall']:                          # where the ground turns there is no row: its flags would stand out as loose boards
        return
    for c, z in row:
        z = z + max(float(T.surface(H, *c.mean(axis=0))) - z.mean(), 0.0) + 0.016
        flag(heap, c, np.minimum(z, tr.top - 0.05), k, float(tones(rng, k)), rng, side=0.08)


def head_of(item, treads, ground):
    """The row of slabs at the head of a flight as a tread, level with the way it reaches: the last riser is a half one, since the treads lie level with the ramp at their middles. Where the ground
    behind it is higher the row is too, up to a whole riser: it lay in a pit."""
    k, z, tr = {**L.STAIR_KIND['all'], **L.STAIR_KIND[L.FLIGHTS[item[1]]], **L.STAIR_KIND.get(item[1], {})}, item[3], treads[-1]
    a, b = tr.a1, tr.b1
    z = float(max(z[0], z[-1]))
    behind = np.mean([ground(*(a + (b - a) * f + tr.up * k['border'])) for f in (0.2, 0.5, 0.8)])
    return Tread(a, b, a + tr.up * k['border'], b + tr.up * k['border'], float(np.clip(behind, z, max(z, tr.top + 0.17))) + 0.012, tr.top)


def head_row(heap, head, held, k, rng):
    """The stones of the row at the head (head_of), let into the walls where these hold it."""
    z = head.top - 0.012
    top = head.widened(*(k['into'] if h else 0.0 for h in held))
    cuts = along_row(top.wide, k['long'], rng)
    for s0, s1 in zip(cuts, cuts[1:]):
        tread_slab(heap, top, s0, s1, top.top, lambda s: 0.0, {**k, 'nose': (k['nose'][0], 0.05)}, float(tones(rng, k)), rng, z - 0.2, (not held[0] and s0 == 0.0, not held[1] and s1 == cuts[-1]))


def flights_of(t, plan):
    """{way: its item of the plan} of the flights."""
    return {it[1]: it for it in plan if it[0] == 'flight'}


def stairs_of(t, blds, plan):
    """The stairs of land.FLIGHTS: (triangles, normals, shades of the corners, family of each, tone of each)."""
    H = t['Hc']
    ground = lambda x, y: T.surface(H, x, y)
    parts = []
    dressed = [pc for pc in cutwalls.winged(t, blds, [LineString(run.c) for way in flights_of(t, plan) for _side, run in runs_of(plan, way)]) if pc.get('dressed')]
    for wid, item in flights_of(t, plan).items():
        _kind, _wid, p, z, width, _clip, _houses = item
        k = {**L.STAIR_KIND['all'], **L.STAIR_KIND[L.FLIGHTS[wid]], **L.STAIR_KIND.get(wid, {})}
        w = {**L.STAIR_WALL['all'], **L.STAIR_WALL.get(L.FLIGHTS[wid], {}), **L.STAIR_WALL.get(wid, {})}
        treads = laid(plan, item, ground)
        rng = seeded('stones of a stair', wid)
        runs = runs_of(plan, wid)
        x0, y0, x1, y1 = LineString(p).buffer(width / 2 + 3.0).bounds
        relief = Relief(t, (x0, y0, x1, y1), L.STONE_SHADE['cell'])
        lower = bank_low(plan, item, treads, ground)
        if lower:
            relief.put(lower.near, lambda x, y: np.maximum(lower(x, y, ground(x, y)).reshape(np.shape(x)), t['rock'].height(x, y)), over=False)
        for tr in treads:
            relief.put(footprint(tr.a0, tr.b0, tr.a1, tr.b1), tr.top - 0.002, over=False)
        for b in blds:
            if b['poly'].intersects(shapely.box(x0, y0, x1, y1)):
                relief.put(b['poly'], b['eave'])
        for _side, run in runs:
            for i in range(len(run.c) - 1):
                a, b = run.c[i], run.c[i + 1]
                o = w['thick'] / 2
                u, long = unit(b - a), float(np.linalg.norm(b - a))
                relief.put(footprint(a + run.n[i] * o, a - run.n[i] * o, b + run.n[i + 1] * o, b - run.n[i + 1] * o),
                           lambda x, y, a=a, u=u, g=(run.top[i + 1] - run.top[i]) / max(long, 1e-9), h=run.top[i]: h + g * ((x - a[0]) * u[0] + (y - a[1]) * u[1]) + 0.05)
        walls, posts = jointed(runs, w)
        walls, more = at_landings(walls, w)
        posts = posts + more
        lines = {s: [LineString(r.c) for s_, r, _joined in walls if s_ == s] + [Point(*c).buffer(w['pier'] / 2 - w['thick'] / 2) for c, *_ in posts] for s in (-1, 1)}
        near = lambda pt, side: any(ln.distance(Point(*pt)) < 0.32 for ln in lines[side])
        wide_ = width + 2 * L.STAIR_KIND['all']['spread'][0]                             # (a step that goes on round the posts ends in the open)
        up = z[-1] >= z[0]                                                             # the treads go from the foot up, the sides of the plan by the line of the way
        held = [tuple(tr.wide < wide_ and near((q0 + q1) / 2, side if up else -side) and near(q1, side if up else -side)
                      and all(np.linalg.norm(q1 - c) > w['pier'] / 2 + 0.15 for c, *_ in posts) for q0, q1, side in ((tr.a0, tr.a1, 1), (tr.b0, tr.b1, -1))) for tr in treads]
        steps = shapely.union_all([footprint(tr.a0, tr.b0, tr.a1, tr.b1) for tr in treads if tr.wide < wide_])
        heap = Heap()
        stone_flight(heap, t, treads, held, k, rng)
        for tr in treads:
            if tr.deep > 0.8:
                bay(heap, tr, runs, k, rng)
        if not foot_on_quay(treads[0]):
            apron(heap, t, treads[0], k, rng)
        head_row(heap, head_of(item, treads, ground), held[-1], k, rng)
        if L.FLIGHTS[wid] == 'timber':
            heap = Heap()
            timber_flight(heap, t, treads, runs, k, rng)
            walls, posts = [], []
        for c, along, top, low in posts:
            low = min(low, min(float(ground(*q)) for q in Point(*c).buffer(0.5).exterior.coords) - 0.25)
            pier(heap, c, along, low, top + w['pier_over'], w, rng, base=base_of(c, along, treads, w), edge=0.01)        # (a fine edge: beside a wall the sun on a wide one was a row of splinters)
            relief.put(Point(*c).buffer(w['pier'] / 2, cap_style='square'), top + w['pier_over'])
        for _side, run, joined in walls:
            bare = []
            coping(heap, run, w, rng)
            for i, (s, sign) in enumerate(((0.0, -1), (run.s[-1], 1))):
                if joined[i]:
                    continue
                u = run.along(s) * sign
                c = run.at(s) + u * (w['pier'] / 2 - 0.12)
                if any(b['poly'].distance(Point(*c)) < 0.3 for b in blds) or steps.distance(Point(*c)) < 0.1:                    # no room for a post, before a house or at the inner side of a bend: the wall is closed by its own last stones
                    bare.append(i)
                    continue
                square = Point(*c).buffer(w['pier'] / 2, cap_style='square')
                low = min(float(ground(*q)) for q in square.buffer(0.35).exterior.coords) - 0.25        # the ground falls away beside a flight: past that
                top = run.height(s) + w['pier_over']
                pier(heap, c, u, low, top, w, rng)
                relief.put(square, top)
                out = w['pier'] / 2 + 0.05
                for v in rng.choice(8, w['tufts'], replace=False) * np.pi / 4 + 0.4 if w['tufts'] else ():           # grass at its foot, where nobody walks
                    q = c + np.array([math.cos(v), math.sin(v)]) * out * 1.15
                    if steps.distance(Point(*q)) > 0.08:
                        weed(heap, (*q, float(ground(*q)) - 0.01), rng.uniform(0.16, 0.36), rng, unit(q - c), 0.02)
            stair_wall(heap, run, relief, w, rng, bare)
        for pc in dressed:                                                             # a wall of a cut that meets the walls of the stair, in their stone
            if pc['dressed'] == wid:
                c = L.TERRACE_WALL
                run = Run.along_line(pc['p'], miter_offsets(pc['p']), pc['top'])
                run.low = float(pc['low'].min()) - c['foot']
                w_ = {**w, 'thick': c['front'] + c['back']}
                coping(heap, run, w_, rng)
                stair_wall(heap, run, relief, w_, rng, [0])
        tris, normals, dims, family, tone = heap.arrays()
        parts.append((tris, normals, corner_shade(relief, tris, normals, dims), family, tone))
        print('stair %s (%s): %d treads, %d triangles' % (wid, L.FLIGHTS[wid], len(treads), len(tris)))
    return tuple(np.concatenate(x) for x in zip(*parts))
