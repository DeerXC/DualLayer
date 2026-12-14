"""The edges that make the net read: the treads and cheeks of the stairs, the walls that hold the lanes, the cemetery wall and graves, the benches of the overlooks, the north landing, the mouth of the caves, and what closes a way in the moment it is not open in.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

from .. import land, terrain as T, spec
from ..geo import seeded
from ..mesh import P
from .blocks import stair_dressing
from .boulders import stone as broken_stone

def grave_wall_plan():
    """The outline in plan of the piece of wall that holds the grave candles (spec.GRAVE_WALL), a face for the props to hang on."""
    g = spec.GRAVE_WALL
    u = np.array([math.cos(g['ang']), math.sin(g['ang'])]) * g['size'][0] / 2
    n = np.array([-math.sin(g['ang']), math.cos(g['ang'])]) * g['size'][1] / 2
    c = np.array(g['c'])
    return Polygon([tuple(c + u + n), tuple(c + u - n), tuple(c - u - n), tuple(c - u + n)])


def cemetery(mesh, H, rng, t):
    """A low wall round the graves, in short pieces that follow the ground and stop at the cliff; sixteen headstones; the piece at the turn of the path that holds the
    grave candles, its top over the path (the path's height at its nearest point), its foot under the lower of the path and the ground."""
    wall = tuple(np.array(P['stone']) * 0.95)
    wz = unary_union([LineString(w['p']).buffer(w['w'] / 2 + 0.9) for w in t['ways'] if not w.get('underground')])
    shapely.prepare(wz)

    def on_land(x, y):
        if wz.contains(Point(x, y)):
            return False
        iy, ix = T.cell(x, y)
        return 0 <= ix < T.NX and 0 <= iy < T.NY and bool(t['land'][iy, ix]) and T.height_at(H, x, y) > 4.0
    with mesh.part('stone'):
        for (x0, y0, x1, y1) in ((-62, 13, -50, 13), (-62, -1, -50, -1), (-50, -1, -50, 13)):
            n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 1.5))
            for k in range(n):
                s = (k + 0.5) / n; x = x0 + (x1 - x0) * s; y = y0 + (y1 - y0) * s
                if on_land(x, y):
                    mesh.box((x, y, T.height_at(H, x, y) + 0.5), (1.55, 0.5, 1.3), math.atan2(y1 - y0, x1 - x0), wall)
        for k in range(16):
            x = -61 + (k % 4) * 2.6 + rng.uniform(-0.3, 0.3); y = 1.5 + (k // 4) * 2.6 + rng.uniform(-0.3, 0.3)
            hs = spec.HEADSTONE                                                       # a headstone stands in the ground under both its ends: none where
            ends = [float(T.surface(H, x + sg * hs['size'][0] / 2, y)) for sg in (-1, 1)]   # the ground falls away under it (one hung over the cliff)
            if on_land(x, y) and abs(ends[0] - ends[1]) <= hs['steep']:
                mesh.box((x, y, min(ends) + hs['size'][2] / 2 - hs['sunk']), hs['size'], 0, tuple(np.array(P['stone']) * 1.05))
        g = spec.GRAVE_WALL
        path = next(w for w in t['ways'] if w['id'] == 'cemetery')
        pz = float(path['z'][int(np.argmin(np.hypot(*(np.asarray(path['p']) - g['c']).T)))])
        z0 = min(pz, T.height_at(H, *g['c'])) - 0.2
        mesh.box((g['c'][0], g['c'][1], 0.5 * (z0 + pz + g['top'])), (g['size'][0], g['size'][1], pz + g['top'] - z0), g['ang'], wall)


def north_landing(mesh):
    with mesh.part('wood'):
        mesh.box((4.0, 52.0, 0.6), (4.0, 5.0, 0.4), 0, P['wood'])
    with mesh.part('wood', False):
        for sx in (-1.6, 1.6):
            for sy in (-2, 2):
                mesh.box((4.0 + sx, 52 + sy, -0.5), (0.25, 0.25, 2.2), 0, P['dark'])


def caves(mesh):
    """The mouth of the sea caves: a dark plate."""
    x, y = -66.0, -8.0
    with mesh.part('iron', False):
        mesh.quad((x, y - 1.4, 0.4), (x, y + 1.4, 0.4), (x, y + 1.0, 3.0), (x, y - 1.0, 3.0), P['dark'], 0, 0.0)


def shed_extras(mesh):
    """A coil of rope and a crate on the shed roof."""
    with mesh.part('wood', False):
        mesh.cyl((26.5, -17.2), 0.4, 0.4, spec.SHEDROOF_Z, spec.SHEDROOF_Z + 0.25, (0.55, 0.45, 0.30), n=10)
        mesh.box((36.0, -14.8, spec.SHEDROOF_Z + 0.35), (0.9, 0.9, 0.7), 0.3, (0.7, 0.58, 0.38))


def benches(mesh, t):
    """A bench at an overlook, its back to the way it came: on the ground, at the first place behind the point (spec.BENCH `back`, `aside`) where the ground
    under its legs and its seat is level (`level`) and near the overlook's height (`near`), each leg down to its own ground; none where there is no such place. One
    stood at every overlook at the overlook's height before: on the screed of the shed roofs, and with its legs in the air or in the ground on four slopes
    (the audit of sense)."""
    B = spec.BENCH
    with mesh.part('wood', False):
        for o in t['overlooks'].values():
            xy, z = o['xy'], o['z']
            f = np.array(o['face'], float); f /= np.linalg.norm(f)
            ang = math.atan2(f[1], f[0]) + math.pi / 2
            side = np.array([math.cos(ang), math.sin(ang)])
            for back, aside in ((b, a) for b in B['back'] for a in B['aside']):
                c = xy - f * back + side * aside
                foot = [float(T.surface(t['Hc'], *(c + side * s))) for s in (-0.7, 0.7)]
                under = foot + [float(T.surface(t['Hc'], *(c + side * s + f * d))) for s in (-0.9, 0.9) for d in (-0.25, 0.25)]   # its legs and the seat's corners
                if max(under) - min(under) <= B['level'] and abs(max(foot) - z) <= B['near']:
                    break
            else:
                continue
            z = max(foot)
            mesh.box((c[0], c[1], z + 0.45), (1.8, 0.45, 0.10), ang, P['wood'])
            mesh.box((c[0] - f[0] * 0.18, c[1] - f[1] * 0.18, z + 0.80), (1.8, 0.07, 0.45), ang, P['wood'])
            for s, g in zip((-0.7, 0.7), foot):
                q = c + side * s
                mesh.box((q[0], q[1], (g - 0.05 + z + 0.44) / 2), (0.1, 0.35, z + 0.44 - g + 0.05), ang, P['dark'])


def plan_stairs_walls(t, blds):
    """Treads for every stair, cheek walls beside it, and the walls that hold the lanes: the edges that make a lane read as a lane.

    The same in both moments, so it is planned once: a list of (kind, centre, size, angle, tone).
    """
    H = t['Hc']
    foot = unary_union([b['poly'].buffer(0.35) for b in blds]); shapely.prepare(foot)
    ways = t['ways']
    lane_boxes = [LineString(w['p']).buffer(w['w'] / 2 + 0.2) for w in ways]
    lane_tree = STRtree(lane_boxes)
    shrines = [f.xy for f in t.get('finds', ()) if f.prop == 'shrine']
    out = []
    for w in ways:                 # stairs: one solid each (blocks.stair_solid), narrowed where a house is near; the cheek walls beside it
        if w['kind'] != 'stair' or w.get('underground'):
            continue
        p, z = w['p'], w['z']
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        half = w['w'] / 2
        clip = []
        for i in range(len(p)):
            j = min(i + 1, len(p) - 1); tv = p[j] - p[max(i - 1, 0)]
            u = tv / max(np.linalg.norm(tv), 1e-9); nrm = np.array([-u[1], u[0]])
            reach = []
            for sg in (+1, -1):
                r = half
                for k in np.arange(0.2, half + 0.01, 0.2):                       # how far to this side before a building is met (0.3 m kept clear of it)
                    if foot.contains(Point(*(p[i] + nrm * sg * (k + 0.3))))or False:
                        r = max(k - 0.2, 0.0); break
                reach.append(r)
            if sum(reach) < 1.4:                                                   # a stair that the houses would leave less than 1.4 m wide is not narrowed: a body is 0.7 m across, and the cheeks stand outside the clear way
                reach = [half, half]
            clip.append(tuple(reach))
        out.append(('flight', w['id'], p.copy(), z.copy(), w['w'], clip))
        s_ = 1.5      # cheek walls: they stop 1.5 m short of each end, where the ways that join the stair meet it
        while s_ < d[-1] - 1.5 and w['w'] >= 1.8:      # (a stair narrower than 1.8 m has none: two walls would leave a body no room beside the turns of a path)
            i = min(int(np.searchsorted(d, s_)), len(p) - 1); j = min(int(np.searchsorted(d, s_ + 1.2)), len(p) - 1)
            m = (p[i] + p[j]) / 2; tv = p[j] - p[i]
            L = np.hypot(*tv)
            if L < 0.2:
                s_ += 1.2; continue
            nrm = np.array([-tv[1], tv[0]]) / L
            zt = max(z[i], z[j]) + 0.85
            zbot = min(z[i], z[j]) - 0.9
            for sg in (-1, 1):
                reach = clip[i][0] if sg > 0 else clip[i][1]
                q = m + nrm * sg * (min(reach, half) + 0.18)
                far = np.abs(d - d[i]) > 3.0                                       # nor in the way of the stair itself where it comes back close (a hairpin): its other leg is walked
                if far.any() and (np.hypot(*(p[far] - q).T) < half + 0.3).any():
                    continue
                if not foot.contains(Point(*q)):
                    out.append(('cheek', (q[0], q[1], (zt + zbot) / 2), (L + 0.05, 0.3, zt - zbot), math.atan2(tv[1], tv[0]), 0.94 + 0.05 * (round(s_ / 1.2) % 3),
                                (z[i] + 0.85, z[j] + 0.85)))   # the top at each end: a cheek follows the slope of its flight, as a wall beside a stair is built
            s_ += 1.2
    for w in ways:                 # walls beside the lanes; beside a path of the hills, a kerb or loose stones (path_edges)
        if w['kind'] == 'stair' or w.get('flat') is not None or w.get('plaza') or w.get('underground') or w.get('nocarve'):
            continue
        hill = w['id'] in land.PATH_EDGE['ways']
        if hill:
            out += path_edges(t, w, foot, ways, lane_boxes, lane_tree)
        p, z = w['p'], w['z']
        step = 3
        along = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        for i in range(0, len(p) - step, step):
            j = i + step
            m = (p[i] + p[j]) / 2; tv = p[j] - p[i]; L = np.hypot(*tv)
            if L < 0.3:
                continue
            nrm = np.array([-tv[1], tv[0]]) / L
            zc = float((z[i] + z[j]) / 2)
            for sg in (-1, 1):
                q = m + nrm * sg * (w['w'] / 2 + 0.28)
                pt = Point(*q)
                reach = pt.buffer(0.9)       # a wall piece is 1.6 m long: it may not touch the corridor of another way either
                if foot.contains(pt) or any(ways[k] is not w and lane_boxes[k].intersects(reach) for k in lane_tree.query(reach)):
                    continue
                far = np.abs(along - along[i]) > 4.0                                      # nor on the inside of a hairpin, where the piece would stand in the corridor of the road's other leg
                if far.any() and (np.hypot(*(p[far] - q).T) < w['w'] / 2 + 0.15).any():
                    continue
                iy_, ix_ = T.cell(q[0], q[1])
                if not (0 <= ix_ < T.NX and 0 <= iy_ < T.NY) or not t['land'][iy_, ix_]:
                    continue
                terr = T.height_at(H, q[0], q[1])
                if hill and not any(np.hypot(q[0] - x, q[1] - y) < land.PATH_EDGE['shrine'] for x, y in shrines):
                    continue                                                       # a path of the hills keeps a wall only where a shrine is set in it
                if terr > zc + 0.35:
                    top = min(terr + 0.1, zc + 1.7); bot = zc - 0.3
                elif terr < zc - 0.5:
                    top = zc + 0.9; bot = max(terr - 0.2, zc - 1.3)
                else:
                    continue
                out.append(('wall', (q[0], q[1], (top + bot) / 2), (L + 0.1, 0.32, top - bot), math.atan2(tv[1], tv[0]), 1.0))
    return out


def path_edges(t, w, foot, ways, lane_boxes, lane_tree):
    """The edges of a path of the hills (DESIGN 7.13, the mountain paths; land.PATH_EDGE): no wall, but where a shrine is set in one (`shrine` m, the turn of
    the mule road: plan_stairs_walls keeps that piece). Its uphill side is the ground's own cut, with rocks set into it where it is steep (parts/beds.py): the box walls
    of the lanes, up to 1.7 m high every 1.5 m, stood there as slabs. Where the ground falls `fall` m or more within `reach` m of its edge, a kerb of dry
    stones of uneven size and spacing along the edge (`gap`, `miss`), on the way's level (radius `kerb`); elsewhere a loose stone (radius loose[1]) by chance
    loose[0] for each `step` m and side, on the ground clear of the tread (`off`). Each is a broken stone (boulders.stone: `rough`, `flat`, `sink`), the kerb's solid. Stones of boxes read as crates and posts, and a
    kerb that went down to the fallen ground stood a metre high from below; a kerb of even stones read as a chain of beads (game shots). A list of ('stone', (x, y, z), radius, seed, solid)."""
    e = land.PATH_EDGE
    H = t['Hc']
    p, z = w['p'], w['z']
    along = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    rng = seeded('path edge', w['id'])
    out = []

    def clear(q, r):
        """Whether a stone at q (reaching r m) keeps off the houses, the other ways, the way's own other legs (a hairpin) and the sea."""
        pt = Point(*q)
        if foot.contains(pt) or any(ways[k] is not w and lane_boxes[k].intersects(pt.buffer(r)) for k in lane_tree.query(pt.buffer(r))):
            return False
        far = np.abs(along - along[i]) > 3.0
        if far.any() and (np.hypot(*(p[far] - q).T) < w['w'] / 2 + r).any():
            return False
        iy_, ix_ = T.cell(q[0], q[1])
        return 0 <= ix_ < T.NX and 0 <= iy_ < T.NY and bool(t['land'][iy_, ix_])

    s = 0.0
    while s < along[-1]:
        i = min(int(np.searchsorted(along, s)), len(p) - 1)
        j = min(i + 1, len(p) - 1)
        tv = p[j] - p[max(j - 1, 0)]
        u = tv / max(np.linalg.norm(tv), 1e-9)
        nrm = np.array([-u[1], u[0]])
        zc = float(z[i])
        kerb = False
        for sg in (-1, 1):
            edge = p[i] + nrm * sg * w['w'] / 2
            if zc - float(T.height_at(H, *(edge + nrm * sg * e['reach']))) >= e['fall']:
                kerb = True
                r = rng.uniform(*e['kerb'])
                q = edge + nrm * sg * (r * 0.8 + e['out'])
                under = float(T.surface(H, q[0], q[1]))                                           # a kerb stone lies on the ground at the way's edge: where
                if rng.random() >= e['miss'] and clear(q, r) and zc - under <= e['drop']:        # that has already fallen away, there is none (it hung over the drop)
                    out.append(('stone', (q[0], q[1], min(zc, under)), r, int(rng.integers(1 << 30)), True))
            elif rng.random() < e['loose'][0]:
                r = rng.uniform(*e['loose'][1])
                q = edge + nrm * sg * (r + rng.uniform(*e['off'])) + u * rng.uniform(-0.4, 0.4) * e['step']
                if clear(q, r):
                    out.append(('stone', (q[0], q[1], float(T.surface(H, q[0], q[1]))), r, int(rng.integers(1 << 30)), False))
        s += rng.uniform(*e['gap']) if kerb else e['step']
    return out


def emit_stairs_walls(mesh, plan, H, skip=()):
    """The flights (a drawn sawtooth laid on the ramp that the body walks: blocks.stair_dressing), the cheeks and the walls (solid). `skip`: the ways whose
    flights are drawn by art (spec.ART)."""
    stone = tuple(np.array(P['stone']) * 0.95)
    tread = tuple(np.array(P['stone']) * 1.12)
    for item in plan:
        if item[0] == 'flight':
            _, wid, p, z, width, clip = item
            if wid in skip:
                continue
            with mesh.part('stone', False):
                stair_dressing(mesh, p, z, width, lambda x, y: T.surface(H, x, y), col=stone, topcol=tread, clip=clip)
            continue
        if item[0] == 'stone':                                                     # a path of the hills: dry stones, the kerb solid, the loose ones drawn only
            _, at, r, seed, solid = item
            e = land.PATH_EDGE
            rng = np.random.default_rng(seed)
            with mesh.part('stone', solid):
                broken_stone(mesh, at, r, rng, e['rough'], e['flat'], e['sink'], tuple(np.array(P['rock']) * rng.uniform(*e['tone'])))
            continue
        kind, c, size, ang, tone = item[:5]
        if kind == 'cheek':
            cheek(mesh, c, size, ang, item[5], tuple(np.array(stone) * tone), tread)
            continue
        with mesh.part('stone', True):
            mesh.box(c, size, ang, stone, tread)


def cheek(mesh, c, size, ang, tops, col, capcol):
    """A cheek wall beside a flight: a solid whose top slopes from tops[0] to tops[1] along its length, as the flight beside it does (a box each 1.2 m stepped up
    in square blocks, against the line of the stair), and a coping drawn over it, a little wider and lighter, sloped the same way."""
    L, wd, h = size
    u = np.array([math.cos(ang), math.sin(ang)])
    a, b = np.array(c[:2]) - u * L / 2, np.array(c[:2]) + u * L / 2
    base = c[2] - h / 2
    with mesh.part('stone', True):
        mesh.wedge(a, b, wd, tops[0], tops[1], base, col, col)
    n = np.array([-u[1], u[0]]) * (wd / 2 + 0.04)
    za, zb, t = tops[0] + 0.08, tops[1] + 0.08, 0.1
    a0, a1, b0, b1 = a - n, a + n, b - n, b + n
    with mesh.part('stone', False):
        mesh.quad((*a0, za), (*a1, za), (*b1, zb), (*b0, zb), capcol)                          # the top of the coping
        mesh.quad((*a0, za - t), (*b0, zb - t), (*b0, zb), (*a0, za), capcol)                  # its two sides
        mesh.quad((*b1, zb - t), (*a1, za - t), (*a1, za), (*b1, zb), capcol)


BLOCK = {'keeperstair': 'rubble', 'upperarch_n': 'rubble', 'upperarch_s': 'net', 'fallenhouse': 'house', 'm_ruin': 'house'}   # the ways that a block closes


TIDE = 'eastshore'                                                                                           # the way that the tide closes in A


HEIGHT = 3.2
TIDE_FROM, TIDE_TO = 6, 26          # the stretch of the shore (point indices) under the water in A


LENGTH = 1.6


def closed_in(w, moment):
    """Is the way closed in this moment?"""
    return moment not in w['open']


def emit(mesh, t, moment, art=()):
    """What closes each way in the moment it is not open in: rubble, a net from wall to wall, or (the fallen house) the house itself, standing in A over the way that its
    rubble makes in B; and in B the stumps of its walls beside that way. A fallen house whose way is in `art` (spec.ART pieces) is drawn by its art: its solid stays,
    as the collider."""
    for w in t['ways']:
        kind = BLOCK.get(w['id'])
        if kind is None:
            continue
        i = len(w['p']) // 2
        p = w['p'][i]; d = w['p'][min(i + 2, len(w['p']) - 1)] - w['p'][max(i - 2, 0)]
        ang = math.atan2(d[1], d[0])
        z = float(w['z'][i])
        if kind == 'house':
            if w['id'] in art:
                with mesh.collider():
                    fallen_house(mesh, w, moment)
            else:
                fallen_house(mesh, w, moment)
            continue
        if not closed_in(w, moment):
            continue
        role, col = ('debris', (0.55, 0.52, 0.48)) if kind == 'rubble' else ('cloth', (0.62, 0.56, 0.42))
        with mesh.part(role):
            mesh.box((p[0], p[1], z + 0.5 * (HEIGHT - 0.6)), (LENGTH, w['w'] + 1.2, HEIGHT + 0.6), ang, col)
        if kind == 'rubble':
            with mesh.part('wood', False):
                rng = seeded('rubble', w['id'])                           # by its way (a key of the length of the id was shared by other ways)
                along, across = np.array([math.cos(ang), math.sin(ang)]), np.array([-math.sin(ang), math.cos(ang)])
                for _ in range(12):                                         # timbers over the heap, each through its top (none in the air past its edge)
                    q = p + along * rng.uniform(-0.6, 0.6) * LENGTH / 2 + across * rng.uniform(-1, 1) * (w['w'] / 2 + 0.3)
                    mesh.box((q[0], q[1], z + HEIGHT + rng.uniform(-0.3, 0.0)), (rng.uniform(1.2, 3.0), 0.2, 0.2), rng.uniform(0, math.pi), P['wood'], tilt=(rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4)))


def fallen_house(mesh, w, moment):
    """A: a house of two storeys stands across the middle of the way, its door on the lower lane. B: it has slid down the slope; the stumps of its side walls line the
    way and its rubble is the way itself."""
    p, z = w['p'], w['z']
    i0, i1 = int(0.3 * len(p)), int(0.7 * len(p))
    a, b = p[i0], p[i1]; u = (b - a) / np.linalg.norm(b - a); n = np.array([-u[1], u[0]])
    F = spec.FALLEN_HOUSE
    c = 0.5 * (a + b); L = float(np.linalg.norm(b - a)); wd = w['w'] + F['over']          # over the middle of the way, clear of the lanes it joins
    ang = math.atan2(u[1], u[0])
    z0 = float(z[i0]) - 0.5; z1 = float(z[i1])
    col = (0.86, 0.70, 0.52)
    if moment == 'A':
        eave = z1 + F['eave']
        with mesh.part('plaster'):
            mesh.box((c[0], c[1], 0.5 * (z0 + eave)), (L, wd, eave - z0), ang, col)
        with mesh.part('roof'):
            hh = F['rise']
            for sg in (-1, 1):
                o = F['eave_over']
                e0 = c - u * (L / 2 + o) + n * sg * (wd / 2 + o); e1 = c + u * (L / 2 + o) + n * sg * (wd / 2 + o)
                r0 = c - u * (L / 2 + o); r1 = c + u * (L / 2 + o)
                mesh.quad((*e0, eave), (*e1, eave), (*r1, eave + hh), (*r0, eave + hh), P['roof'][2])
        with mesh.part('plaster', False):                                  # the two gables, from the walls' head up to the ridge: the roof lies on them
            for sg in (-1, 1):                                             # (its two sheets alone hung over the box, past its walls on every side)
                g = c + u * sg * L / 2
                mesh.tri((*(g - n * wd / 2), eave), (*(g + n * wd / 2), eave), (*g, eave + hh), col)
        with mesh.part('wood', False):
            q = a - u * 0.6 + n * 0.0
            mesh.box((q[0], q[1], float(z[0]) + 1.1), (0.08, 1.1, 2.1), ang, P['wood'])
        return
    with mesh.part('stone'):
        for sg in (-1, 1):
            for k in range(4):
                s0 = -L / 2 + (k + 0.5) * L / 4
                q = c + u * s0 + n * sg * (w['w'] / 2 + F['stump'])
                h = F['stumps'][(k + (sg > 0)) % 2]
                zz = float(np.interp(k / 3.0, (0, 1), (z[i0], z[i1])))
                mesh.box((q[0], q[1], zz + h / 2 - 0.3), (L / 4 - 0.2, F['stump'], h + 0.6), ang, tuple(np.array(col) * 0.8))


def tide(t):
    """The water of the high tide in A: over the first stretch of the rocks of the east cove, and over the mouth of the sea caves (the foot of the cliff stair and the first stretch of the cave, under 1.4 m of water: the way in is B's)."""
    w = next(w for w in t['ways'] if w['id'] == TIDE)
    p = w['p'][TIDE_FROM:TIDE_TO]
    z = float(w['z'][TIDE_FROM]) + 0.9
    x0, y0 = p.min(0) - 2.5; x1, y1 = p.max(0) + 2.5
    quads = [[(x0, y0, z), (x1, y0, z), (x1, y1, z)], [(x0, y0, z), (x1, y1, z), (x0, y1, z)]]
    from . import underground
    lp, lz = underground.line(t)
    zc = float(lz[0]) + 1.4                                                      # the high tide stands 1.4 m over the landing of the cliff stair: over the first stretch of the cave
    q = lp[lz < zc - 0.3]
    cx0, cy0 = q.min(0) - 1.5; cx1, cy1 = q.max(0) + 1.5
    quads += [[(cx0, cy0, zc), (cx1, cy0, zc), (cx1, cy1, zc)], [(cx0, cy0, zc), (cx1, cy1, zc), (cx0, cy1, zc)]]
    return np.array(quads, np.float32)
