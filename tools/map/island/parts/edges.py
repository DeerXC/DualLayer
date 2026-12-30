"""The edges that make the net read: the treads and cheeks of the stairs, the walls that hold the lanes, the cemetery wall and graves, the benches of the overlooks, the north landing, and what closes a way the island does not walk.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, MultiLineString, MultiPoint, Point, Polygon, box as sbox
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely.strtree import STRtree

from .. import land, terrain as T, spec
from ..geo import seeded
from ..mesh import P
from . import flights, floors, goods as G
from .blocks import tone
from .boulders import stone as broken_stone
from .fair import crate_stack

def grave_wall_plan():
    """The outline in plan of the piece of wall that holds the grave candles (spec.GRAVE_WALL), a face for the props to hang on."""
    g = spec.GRAVE_WALL
    u = np.array([math.cos(g['ang']), math.sin(g['ang'])]) * g['size'][0] / 2
    n = np.array([-math.sin(g['ang']), math.cos(g['ang'])]) * g['size'][1] / 2
    c = np.array(g['c'])
    return Polygon([tuple(c + u + n), tuple(c + u - n), tuple(c - u - n), tuple(c - u + n)])


def grave(mesh, x, y, z, turn, kind):
    """A grave of spec.GRAVES on the ground at z: a stone with a round head, or a low cross, on a foot; before one that is visited (`+`) a jar of flowers. Its block stops a body."""
    wide, thick, high, sunk = spec.GRAVES['size']
    at, stone = G.At(mesh, (x, y, z), turn), tone(P['stone'], 1.05)
    with mesh.part('stone'), mesh.collider():
        mesh.box((x, y, z + 0.5 * high), (wide, 2 * thick, high), turn, stone)
    at.box('stone', -0.62 * wide, 0.62 * wide, -thick, thick, -sunk, 0.12, tone(stone, 0.9))
    if kind[0] == 'x':
        at.box('stone', -0.09, 0.09, -0.45 * thick, 0.45 * thick, 0.12, high, stone)
        at.box('stone', -0.42 * wide, 0.42 * wide, -0.45 * thick, 0.45 * thick, 0.60 * high, 0.60 * high + 0.18, stone)
    else:
        r, v = 0.5 * wide, 0.5 * thick
        spring = high - r
        at.box('stone', -r, r, -v, v, 0.12, spring, stone)
        head = [(r * math.cos(a), spring + r * math.sin(a)) for a in np.linspace(0.0, math.pi, 11)]
        for (u0, w0), (u1, w1) in zip(head, head[1:]):
            at.quad('stone', (0.0, -v, spring), (u0, -v, w0), (u1, -v, w1), (0.0, -v, spring), stone)
            at.quad('stone', (0.0, v, spring), (u1, v, w1), (u0, v, w0), (0.0, v, spring), stone)
            at.quad('stone', (u0, -v, w0), (u0, v, w0), (u1, v, w1), (u1, -v, w1), stone)
    if kind.endswith('+'):
        for s in (-1, 1):                                                                 # on the side of the path
            at.lathe('stone', 0.3 * wide * s, thick + 0.12, ((0.045, 0.0), (0.055, 0.14), (0.0, 0.14)), (0.72, 0.42, 0.30), n=10)
            for k in range(7):
                a = 2.4 * k
                at.ball('flower', 0.3 * wide * s + 0.055 * math.cos(a), thick + 0.12 + 0.055 * math.sin(a), 0.21 + 0.03 * (k % 3), (0.045, 0.045, 0.04), (0.93, 0.52, 0.60) if k % 2 else (0.96, 0.93, 0.86), n=6)


def cemetery(mesh, H, rng, t):
    """A low wall round the graves, in short pieces that follow the ground and stop at the cliff; the headstones (spec.GRAVES); the piece at the turn of the path that holds the
    grave candles, its top over the path (the path's height at its nearest point), its foot under the lower of the path and the ground."""
    wall = tuple(np.array(P['stone']) * 0.95)
    c = spec.CHURCH                                                                   # the line of the east side runs through the church: no piece stands in the nave
    nave = shapely.box(c['c'][0] - c['w'] / 2, c['c'][1] - c['d'] / 2, c['c'][0] + c['w'] / 2, c['c'][1] + c['d'] / 2)
    wz = unary_union([LineString(w['p']).buffer(w['w'] / 2 + 0.9) for w in t['ways']] + [nave.buffer(0.3)])
    shapely.prepare(wz)

    def on_land(x, y):
        if wz.contains(Point(x, y)):
            return False
        iy, ix = T.cell(x, y)
        return 0 <= ix < T.NX and 0 <= iy < T.NY and bool(t['land'][iy, ix]) and T.height_at(H, x, y) > 4.0
    with mesh.part('masonry'):
        for (x0, y0, x1, y1) in ((-62, 13, -50, 13), (-62, -1, -50, -1), (-50, -1, -50, 13)):
            n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 1.5))
            at = [((k + 0.5) / n * (x1 - x0) + x0, (k + 0.5) / n * (y1 - y0) + y0) for k in range(n)]
            free = [on_land(x, y) and float(t['rock'].height(np.array([x]), np.array([y]))[0]) < T.height_at(H, x, y) + 0.3 for x, y in at]
            for k, (x, y) in enumerate(at):                                       # none in the rock, and none alone: a single piece looked out of the cliff
                if free[k] and ((k and free[k - 1]) or (k + 1 < n and free[k + 1])):
                    mesh.box((x, y, T.height_at(H, x, y) + 0.5), (1.55, 0.5, 1.3), math.atan2(y1 - y0, x1 - x0), wall)
    with mesh.part('stone'):
        for x, y, turn, kind in spec.GRAVES['at']:
            grave(mesh, x, y, min(float(T.surface(H, x + s * spec.GRAVES['size'][0] / 2, y)) for s in (-1, 1)), math.radians(turn), kind)
        g = spec.GRAVE_WALL
        path = next(w for w in t['ways'] if w['id'] == 'cemetery')
        pz = float(path['z'][int(np.argmin(np.hypot(*(np.asarray(path['p']) - g['c']).T)))])
        z0 = min(pz, T.height_at(H, *g['c'])) - 0.2
        with mesh.part('masonry'):
            mesh.box((g['c'][0], g['c'][1], 0.5 * (z0 + pz + g['top'] - 0.1)), (g['size'][0], g['size'][1], pz + g['top'] - 0.1 - z0), g['ang'], wall)
        mesh.box((g['c'][0], g['c'][1], pz + g['top'] - 0.05), (g['size'][0] + 0.1, g['size'][1] + 0.1, 0.1), g['ang'], P['stone'])


def north_landing(mesh):
    with mesh.part('wood'):
        mesh.box((4.0, 52.0, 0.6), (4.0, 5.0, 0.4), 0, P['wood'])
    with mesh.part('wood', False):
        for sx in (-1.6, 1.6):
            for sy in (-2, 2):
                mesh.box((4.0 + sx, 52 + sy, -0.5), (0.25, 0.25, 2.2), 0, P['dark'])


def shed_extras(mesh):
    """A coil of rope and one of the fair's crates on the shed roof."""
    with mesh.part('wood', False):
        mesh.cyl((26.5, -17.2), 0.4, 0.4, spec.SHEDROOF_Z, spec.SHEDROOF_Z + 0.25, (0.55, 0.45, 0.30), n=10)
    c = spec.ROOF_CRATE
    crate_stack(mesh, c['at'], c['turn'], c['size'], spec.SHEDROOF_Z, spec.SHEDROOF_Z + c['high'], seeded('roof crate', *c['at']))


def benches(mesh, t):
    """A bench at an overlook, its back to the way it came: on the ground, at the first place behind the point (spec.BENCH `back`, `aside`) where the ground
    under its legs and its seat is level (`level`) and near the overlook's height (`near`), each leg down to its own ground; none where there is no such place. A lookout on
    a slope has a shelf made for its bench (land.LOOKOUT), and the bench stands there. One
    stood at every overlook at the overlook's height before: on the screed of the shed roofs, and with its legs in the air or in the ground on four slopes
    (the audit of sense)."""
    B = spec.BENCH
    with mesh.part('wood', False):
        for id_, o in t['overlooks'].items():
            xy, z = o['xy'], o['z']
            f = np.array(o['face'], float); f /= np.linalg.norm(f)
            ang = math.atan2(f[1], f[0]) + math.pi / 2
            side = np.array([math.cos(ang), math.sin(ang)])
            shelf = land.LOOKOUT['at'].get(id_)
            for c in [np.array(shelf)] if shelf else [xy - f * b + side * a for b in B['back'] for a in B['aside']]:
                foot = [float(T.surface(t['Hc'], *(c + side * s))) for s in (-0.7, 0.7)]
                under = foot + [float(T.surface(t['Hc'], *(c + side * s + f * d))) for s in (-0.9, 0.9) for d in (-0.25, 0.25)]   # its legs and the seat's corners
                if max(under) - min(under) <= B['level'] and (shelf or abs(max(foot) - z) <= B['near']):
                    break
            else:
                continue
            z = max(foot)
            long, deep, high = B['body']
            with mesh.part('wood'), mesh.collider():                           # one block from its lower foot: no body stands between its slats
                mesh.box((c[0], c[1], 0.5 * (min(foot) + z + high)), (long, deep, z + high - min(foot)), ang, P['wood'])
            seat = G.At(mesh, (c[0], c[1], z), ang)                           # its front toward -v when the view lies there
            way = -1.0 if np.dot(seat.pt(0.0, -1.0, 0.0)[:2] - c, f) > 0 else 1.0
            for k in range(3):                                                 # three slats to sit on, two to lean on, on cast sides
                a, b = way * (0.2 - 0.14 * k), way * (0.08 - 0.14 * k)
                seat.box('wood', -0.9, 0.9, *sorted((a, b)), 0.45 - 0.01 * (k == 1), 0.49 - 0.01 * (k == 1), tone(P['wood'], (1.3, 1.2, 1.38)[k]))
            for k in range(2):
                v = -way * (0.2 + 0.035 * k)
                seat.box('wood', -0.9, 0.9, v - 0.018, v + 0.018, 0.62 + 0.18 * k, 0.75 + 0.18 * k, tone(P['wood'], (1.2, 1.34)[k]))
            for s, g in zip((-0.7, 0.7), foot):
                iron, low = (0.24, 0.30, 0.28), g - 0.05 - z
                for v0, w0, v1, w1 in ((0.2, low, 0.14, 0.44), (-0.24, low, -0.17, 0.44), (0.19, 0.44, -0.18, 0.44), (-0.17, 0.44, -0.24, 0.96),      # the legs, the seat's bearer, the back's,
                                       (0.19, 0.44, 0.22, 0.66), (0.24, 0.67, -0.21, 0.70), (0.17, 0.22, -0.2, 0.22)):                          # the arm and its post, the stretcher
                    seat.bar('iron', (s, way * v0, w0), (s, way * v1, w1), 0.022, iron, n=6)


def seat_shelf():
    """The shelf of the bench beside the keeper's stair, in plan (land.STAIR_SEAT)."""
    k = land.STAIR_SEAT
    along, back = np.array([math.cos(k['facing']), math.sin(k['facing'])]), np.array([-math.sin(k['facing']), math.cos(k['facing'])])
    return Polygon([np.array(k['at']) + a * along * k['size'][0] / 2 + b * back * k['size'][1] / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


def seat_mouth():
    """The gap in the wall of the stair before the bench, in plan: from the middle of its shelf out over the treads."""
    k = land.STAIR_SEAT
    at, ahead = np.array(k['at']), np.array([math.sin(k['facing']), -math.cos(k['facing'])])
    return LineString([at, at + ahead * k['size'][1]]).buffer(k['mouth'] / 2, cap_style=2)


def plan_stairs_walls(t, blds):
    """Treads for every stair, cheek walls beside it, and the walls that hold the lanes: the edges that make a lane read as a lane.

    The same in both moments, so it is planned once: a list of (kind, centre, size, angle, tone).
    """
    H = t['Hc']
    x, ya, yb = spec.HALL_UPPER['stair']                                           # no wall stands across the mouth of the stair to the upper hall
    foot = unary_union([b['poly'].buffer(0.35) for b in blds] + [sbox(x - 2.1, ya, x + 2.1, yb + 0.5)]); shapely.prepare(foot)
    ways, seat = t['ways'], seat_mouth()
    lane_boxes = [LineString(w['p']).buffer(w['w'] / 2 + 0.2) for w in ways]
    lane_tree = STRtree(lane_boxes)
    walked = [i for i, w in enumerate(ways) if not w.get('closed')]                 # a way that nobody walks takes no wall from the lane beside it: the hall lane had an open drop to one
    alone = unary_union([LineString(pc['p']) for pc in t['cut_walls'] if pc.get('alone')]).buffer(0.9)      # where a wall of the cuts is the flight's too (land.CUT_WALL placed)
    out = []
    for w in ways:                 # stairs: one solid each (blocks.stair_solid), narrowed where a house is near; the cheek walls beside it
        if w['kind'] != 'stair' or w.get('aloft'):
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
        beside_ = LineString(p).buffer(half + 1.0)
        out.append(('flight', w['id'], p.copy(), z.copy(), w['w'], clip, [b['poly'].exterior for b in blds if b['poly'].intersects(beside_) and b['eave'] > z.min() + 0.3]))       # (not a house whose roof it comes down to)
        cheeks = {-1: [], 1: []}      # by side: (its item, the points of the way it runs between)
        def beside(i, j, sg, narrowed=True):
            """The wall beside the flight from its point i to its point j on the side sg, or None where one may not stand. `narrowed`: at the width the houses leave."""
            m = (p[i] + p[j]) / 2; tv = p[j] - p[i]
            L = np.hypot(*tv)
            if L < 0.2:
                return None
            nrm = np.array([-tv[1], tv[0]]) / L
            zt = max(z[i], z[j]) + 0.85
            reach = half if not narrowed else clip[i][0] if sg > 0 else clip[i][1]
            q = m + nrm * sg * (min(reach, half) + 0.18)
            far = np.abs(d - d[i]) > 3.0                                       # not in the way of the stair itself where it comes back close (a hairpin): its other leg is walked
            if far.any() and (np.hypot(*(p[far] - q).T) < half + 0.3).any():
                return None
            if min(np.hypot(*(p - (q + tv * f)).T).min() for f in (-0.5, 0.5)) < 0.6 * half:      # nor across the landing on the inside of its turn: one end lay in the other flight
                return None
            if any(ways[k] is not w and lane_boxes[k].contains(Point(*q)) for k in lane_tree.query(Point(*q))):
                return None                                                    # nor across another way: a lane that crosses the head of a stair is walked through
            if alone.contains(Point(*q)):
                return None
            if foot.contains(Point(*q)) or seat.intersects(LineString([q - tv / 2, q + tv / 2])):              # nor before the bench beside the stair
                return None
            under = [float(T.height_at(H, *(q + tv * f + nrm * o))) for f in (-0.5, 0.0, 0.5) for o in (-0.5, -0.15, 0.15, 0.5)]
            zbot = min(z[i] - 0.7, z[j] - 0.7, *under) - 0.2                    # its foot in the ground, where a bank falls away beside the flight too
            return (i, j, nrm * sg, min(reach, half) + 0.18,
                    ('cheek', (q[0], q[1], (zt + zbot) / 2), (L + 0.05, 0.3, zt - zbot), math.atan2(tv[1], tv[0]), 0.94 + 0.05 * (round(d[i] / 1.2) % 3),
                     (z[i] + 0.85, z[j] + 0.85)))   # the top at each end: a cheek follows the slope of its flight, as a wall beside a stair is built

        s_ = 1.5      # cheek walls: they stop 1.5 m short of each end, where the ways that join the stair meet it
        walled = w['w'] >= 1.8 and w['id'] not in land.HOUSED
        while s_ < d[-1] - 1.5 and walled:      # (a stair narrower than 1.8 m has none: two walls would leave a body no room beside the turns of a path)
            i = min(int(np.searchsorted(d, s_)), len(p) - 1); j = min(int(np.searchsorted(d, s_ + 1.2)), len(p) - 1)
            for sg in (-1, 1):
                cheeks[sg].append(beside(i, j, sg))
            s_ += 1.2
        for sg in (-1, 1) if walled else ():
            cheeks[sg] = [c for c in cheeks[sg] if c]
            cheeks[sg] = sorted(cheeks[sg] + [c for c in (beside(i, j, sg, False) for i, j in banks(H, p, z, d, half, sg, cheeks[sg])) if c], key=lambda c: c[0])
        for sg, row in cheeks.items():
            out += [c + (w['id'], sg) for c in mitred(p, row)]                 # whose they are and on which side: parts/flights.py draws them stone by stone
    for hw in land.HOLDING_WALLS:                                                       # the walls that hold the mule road at the ends of a fill
        (xa, ya), (xb, yb) = hw['a'], hw['b']
        w = land.HOLDING_WALL
        for low, high, thick, tone_ in ((hw['foot'], hw['top'], w['thick'], 0.97), (hw['top'], hw['top'] + w['coping'], w['thick'] + 2 * w['lip'], 1.08)):
            out.append(('wall', ((xa + xb) / 2, (ya + yb) / 2, (low + high) / 2), (math.hypot(xb - xa, yb - ya), thick, high - low), math.atan2(yb - ya, xb - xa), tone_))
    banked = MultiLineString([pc['p'] for pc in t['cut_walls']]).buffer(0.9)          # where a wall of the cuts holds the bank (cutwalls)
    shapely.prepare(banked)
    for w in ways:                 # a parapet beside a lane over a drop; beside a path of the hills, a kerb or loose stones (path_edges)
        if w['kind'] == 'stair' or w.get('flat') is not None or w.get('plaza') or w.get('nocarve'):
            continue
        if w['id'] in land.PATH_EDGE['ways']:
            low = road_walls(t, w, foot, ways, lane_boxes, lane_tree) if w['id'] in land.ROAD_WALL['ways'] else []
            held = MultiPoint([item[1][:2] for item in low]).buffer(1.2)
            out += low + (road_flags(t, w) if low else []) + [item for item in path_edges(t, w, foot, ways, lane_boxes, lane_tree) if not held.contains(Point(*item[1][:2]))]   # no kerb at the foot of a wall
            continue
        if not w.get('closed'):
            out += parapets(t, w, foot, banked, [lane_boxes[k] for k in walked if ways[k] is not w])
    out += floors.flags(t)
    return out


def parapets(t, w, foot, banked, others):
    """The boxes of the parapet beside the lane w, where the ground past it lies land.PARAPET `fall` m or more under the lane: [('wall', centre, size, angle, tone, its top at each end)]. `foot`: the houses,
    `banked`: the walls of the cuts, `others`: the corridors of the other ways, on none of which it stands. Where the ground rises no box stands: that bank is held by a wall of the cuts
    (cutwalls.py) or is rock, and a low box before it held nothing."""
    c, H, p, z = land.PARAPET, t['Hc'], w['p'], w['z']
    along = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    out = []
    for i in range(0, len(p) - c['step'], c['step']):
        j = i + c['step']
        tv = p[j] - p[i]
        long = float(np.hypot(*tv))
        if long < 0.3:
            continue
        nrm = np.array([-tv[1], tv[0]]) / long
        level = float((z[i] + z[j]) / 2)
        for sg in (-1, 1):
            q = (p[i] + p[j]) / 2 + nrm * sg * (w['w'] / 2 + c['off'])
            pt = Point(*q)
            if foot.contains(pt) or banked.contains(pt) or any(box.intersects(pt.buffer(0.9)) for box in others):       # (a piece is 1.6 m long)
                continue
            far = np.abs(along - along[i]) > 4.0                                      # nor on the inside of a hairpin, in the corridor of the other leg
            if far.any() and (np.hypot(*(p[far] - q).T) < w['w'] / 2 + 0.15).any():
                continue
            iy_, ix_ = T.cell(q[0], q[1])
            if not (0 <= ix_ < T.NX and 0 <= iy_ < T.NY) or not t['land'][iy_, ix_]:
                continue
            past = q + nrm * sg * c['past']
            if min(level - float(T.height_at(H, *at)) for at in (q, past)) < c['least'] or level - float(T.height_at(H, *past)) < c['fall']:
                continue
            top, low = level + c['high'], max(float(T.height_at(H, *q)) - 0.2, level - c['deep'])
            out.append(('wall', (q[0], q[1], (top + low) / 2), (long, c['thick'], top - low), math.atan2(tv[1], tv[0]), 1.0, (float(z[i]) + c['high'], float(z[j]) + c['high'])))
    return out


def banks(H, p, z, d, half, sg, row):
    """[(from point, to point)] near the two ends of a flight, on the side `sg`, where the ground beside it stands over its treads and no wall of `row` holds it: a court
    cut by the head of a stair fell to the treads as a wedge of earth. The wall goes on there; at the very end the bank has run out and the way is open."""
    t_ = np.gradient(p, axis=0); t_ /= np.maximum(np.hypot(*t_.T), 1e-9)[:, None]
    q = p + np.stack([-t_[:, 1], t_[:, 0]], 1) * sg * (half + land.FLIGHT_BANK['off'])
    held = np.zeros(len(p) - 1, bool)
    for c in row:
        held[c[0]:c[1]] = True
    over = T.surface(H, q[:, 0], q[:, 1]) - z >= land.FLIGHT_BANK['least']
    ends = (d < land.FLIGHT_BANK['near']) | (d > d[-1] - land.FLIGHT_BANK['near'])
    want = over[:-1] & over[1:] & ends[:-1] & ends[1:] & ~held
    return [(int(k), int(k) + 1) for k in np.flatnonzero(want)]                # one step of the line each: a piece beside a house is left out, the next one stands


def mitred(p, row):
    """The cheeks `row` of one side of a flight along the points `p`, each with its two ends added: (the middle of the end, the vector across it, one metre of the wall's
    thickness long). Two that follow each other meet in one plane, the half of the angle between them, as stones are cut for a corner: with square ends they
    parted by up to 0.8 m on the outer side of a turn. Where the houses leave the two a different room they meet at
    the wider, so no joint stands farther into the way than its two walls (at the narrower, the block at the portal of the stall stair could not be pushed). On the inner side of a sharp turn the cuts can
    pass each other: that cheek is left out, and the two beside it cross."""
    out = []
    for k, (i, j, n, off, item) in enumerate(row):
        ends = []
        for at, other in ((i, row[k - 1] if k and row[k - 1][1] == i else None), (j, row[k + 1] if k + 1 < len(row) and row[k + 1][0] == j else None)):
            across = n if other is None else (n + other[2]) / (1.0 + n @ other[2])
            ends.append((p[at] + across * (off if other is None else max(off, other[3])), across))
        if (ends[1][0] - ends[0][0]) @ (p[j] - p[i]) <= 0.0:
            return mitred(p, row[:k] + row[k + 1:])
        out.append(item + (ends,))
    return out


def aprons(mesh, t, blds):
    """The stone aprons along the back walls of the buildings of land.BEHIND, over the seam of the filled ground (carve.fill_behind) with the wall: a strip that starts
    inside the wall, its top following the highest ground under it, its outer edge going down into the ground. Only where the ground was filled. Solid, of the
    stone of the lanes' walls: in the bank's own brown it lay beside the mule road as a row of slabs of earth."""
    B = land.BEHIND
    H = t['Hc']
    stone = tone(P['stone'], 0.95)
    for b in blds:
        if b.get('tag', b['kind']) not in B['of']:
            continue
        u, out = np.array(b['t']), -np.array(b['front'])
        wall = np.array(b['c']) + out * b['d'] / 2
        n = int(round(b['w'] / B['step']))
        s = np.linspace(-b['w'] / 2, b['w'] / 2, n + 1)
        cells = [T.cell(*(wall + u * x + out * T.RES / 2)) for x in s]
        filled = [bool(t['filled'][j:j + 2, i:i + 2].any()) for j, i in cells]           # any corner of the cell
        half = b['w'] / n / 2
        top = [max(float(T.surface(H, *(wall + u * y + out * v))) for v in (0.5 * B['wide'], B['wide']) for y in (x - half, x, x + half)) + B['lip'] for x in s]

        def at(k, v, z):
            return (*(wall + u * s[k] + out * v), z)
        with mesh.part('masonry', True):
            for k in range(n):
                if not (filled[k] and filled[k + 1]):
                    continue
                za, zb = top[k], top[k + 1]
                mesh.quad(at(k + 1, -0.1, zb), at(k, -0.1, za), at(k, B['wide'], za), at(k + 1, B['wide'], zb), stone)
                mesh.quad(at(k + 1, B['wide'], zb), at(k, B['wide'], za), at(k, B['wide'], za - B['edge']), at(k + 1, B['wide'], zb - B['edge']), stone)
                for e, other in ((k, k - 1), (k + 1, k + 2)):                              # an end of the strip
                    if not (0 <= other <= n and filled[other]):
                        mesh.quad(at(e, -0.1, top[e]), at(e, B['wide'], top[e]), at(e, B['wide'], top[e] - B['edge']), at(e, -0.1, top[e] - B['edge']), stone)


def road_walls(t, w, foot, ways, lane_boxes, lane_tree):
    """The low walls of a road that leads somewhere (land.ROAD_WALL), so that its line is seen from below and from its own bends: on each side where the ground falls away,
    pieces that slope with the road and meet in one plane (mitred), as the cheeks of a flight. Off the houses, the other ways and the road's own other legs. Walls of level boxes
    stood there before as slabs (path_edges); a kerb of stones alone does not show where the road goes. A list of cheeks."""
    e = land.ROAD_WALL
    H = t['Hc']
    p, z = w['p'], w['z']
    along = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    off = w['w'] / 2 + e['off'] + e['thick'] / 2
    out = []
    ends = list(range(0, len(p) - e['step'], e['step']))
    for sg in (-1, 1):
        row = []
        for i in ends:
            j = i + e['step']
            tv = p[j] - p[i]
            L = float(np.hypot(*tv))
            n = np.array([-tv[1], tv[0]]) / max(L, 1e-9) * sg
            m = (p[i] + p[j]) / 2
            q = m + n * off
            body = LineString([p[i] + n * off, p[j] + n * off]).buffer(e['thick'] / 2 + 0.1)
            far = np.abs(along - (along[i] + along[j]) / 2) > 4.0
            iy_, ix_ = T.cell(q[0], q[1])
            free = L > 0.3 and not foot.intersects(body) and not any(ways[k] is not w and lane_boxes[k].intersects(body) for k in lane_tree.query(body)) \
                and not (far.any() and (np.hypot(*(p[far] - q).T) < w['w'] / 2 + 0.6).any()) \
                and 0 <= ix_ < T.NX and 0 <= iy_ < T.NY and bool(t['land'][iy_, ix_])
            falls = float(z[i] + z[j]) / 2 - float(T.height_at(H, *(m + n * (w['w'] / 2 + e['reach'])))) >= e['fall']
            row.append((free, falls, i, j, n, L, q))
        wall = [r[0] and r[1] for r in row]
        for k in range(len(row)):                                                      # short gaps closed where nothing stands
            if not wall[k] and row[k][0] and any(wall[max(k - e['bridge'], 0):k]) and any(wall[k + 1:k + 1 + e['bridge']]):
                wall[k] = True
        k = 0
        while k < len(row):
            end = k
            while end < len(row) and wall[end]:
                end += 1
            if end - k >= e['least']:
                run = []
                for free, falls, i, j, n, L, q in row[k:end]:
                    top = (float(z[i]) + e['high'], float(z[j]) + e['high'])
                    ground = min(float(T.height_at(H, *(p[i] + (p[j] - p[i]) * f + n * (off + s * e['thick'] / 2)))) for f in (0.0, 0.5, 1.0) for s in (-1, 0, 1))
                    base = max(ground - e['under'], min(top) - e['high'] - e['deep'])
                    run.append((i, j, n, off, ('cheek', (q[0], q[1], (max(top) + base) / 2), (L, e['thick'], max(top) - base), math.atan2(*(p[j] - p[i])[::-1]),
                                               1.0, top)))
                out += mitred(p, run)
                for x, n in ((run[0][0], run[0][2]), (run[-1][1], run[-1][2])):                       # a pier in the open
                    c = p[x] + n * off
                    room = Point(*c).buffer(e['pier'] / 2 + e['lip'])
                    if foot.intersects(room) or any(ways[o] is not w and lane_boxes[o].intersects(room) for o in lane_tree.query(room)) or float(T.height_at(H, *c)) > z[x] + 0.1:
                        continue
                    high = float(z[x]) + e['high'] + e['rise']
                    ground = min(float(T.surface(H, c[0] + a * e['pier'] / 2, c[1] + b * e['pier'] / 2)) for a in (-1, 1) for b in (-1, 1))
                    low, turn = max(ground - e['under'], float(z[x]) - e['deep']), math.atan2(n[1], n[0])
                    out.append(('wall', (c[0], c[1], (low + high) / 2), (e['pier'], e['pier'], high - low), turn, 1.0))
                    out.append(('wall', (c[0], c[1], high + e['cap'] / 2), (e['pier'] + 2 * e['lip'], e['pier'] + 2 * e['lip'], e['cap']), turn, 1.12))
            k = max(end, k + 1)
    return out


def road_flags(t, w):
    """What is left of the old paving down the middle of a road (land.ROAD_FLAGS), drawn only: stones and not a colour of the ground, which read as a brush stroke. Each bed is one floor
    broken into cells (a Voronoi diagram of scattered middles), large in the middle and small at the rim, so that every joint has the same width and no stone lies alone by a gap of its
    own shape: stones laid one by one read as tiles strewn on the earth. A list of ('flag', its corners on the ground against the clock, its tone, its colour, its triangles, the
    foot of the earth banked up to it). A court has its own floor (parts/floors.py)."""
    e = land.ROAD_FLAGS
    courts = unary_union([Polygon(land.COURTS[name]['at']) for name in land.COURT_FLOORS])
    H = t['Hc']
    p = w['p']
    along = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    rng = seeded('road flags', w['id'])

    def at(s, v):
        """The point `s` m along the road and `v` m to its left."""
        q = np.array([np.interp(s, along, p[:, 0]), np.interp(s, along, p[:, 1])])
        r = np.array([np.interp(s + 0.4, along, p[:, 0]), np.interp(s + 0.4, along, p[:, 1])]) - np.array([np.interp(s - 0.4, along, p[:, 0]), np.interp(s - 0.4, along, p[:, 1])])
        return q + np.array([-r[1], r[0]]) / max(np.hypot(*r), 1e-9) * v

    def seat(stone, start):
        """A stone of a bed that begins `start` m along the road, laid flat on the highest earth under it; None where the road bends too much for it. Laid point by point on the
        ground, the earth came through its middle and left a ring."""
        s = start + stone.centroid.x
        if s > along[-1]:
            return None
        pts = np.array([at(start + a, b) for a, b in orient(stone.simplify(0.012)).exterior.coords[:-1]])
        mid = pts.mean(axis=0)
        under = np.vstack([pts, (pts + np.roll(pts, 1, axis=0)) / 2, (pts + mid) / 2, mid])
        ground = T.surface(H, under[:, 0], under[:, 1])
        fit = np.linalg.lstsq(np.c_[under, np.ones(len(under))], ground, rcond=None)[0]
        top = np.c_[pts, np.ones(len(pts))] @ fit + (ground - np.c_[under, np.ones(len(under))] @ fit).max() + rng.uniform(*e['over'])
        colour = e['colours'][rng.integers(len(e['colours']))]
        if courts.intersects(MultiPoint(pts)) or np.abs(top - np.interp(s, along, w['z'])).max() > e['level'] or (top - T.surface(H, pts[:, 0], pts[:, 1])).max() > e['proud']:
            return None
        foot = pts + (pts - mid) / np.hypot(*(pts - mid).T)[:, None] * e['bank']
        foot = [(*q, float(h) - 0.02) for q, h in zip(foot, T.surface(H, foot[:, 0], foot[:, 1]))]
        pts = [(*q, float(h)) for q, h in zip(pts, top)]
        return 'flag', pts, 1.0, colour, [(pts[0], q, r) for q, r in zip(pts[1:], pts[2:])], foot

    out, start = [], rng.uniform(*e['bare']) / 2
    while start < along[-1]:
        long = rng.uniform(*e['bed'])
        out += [item for cell in broken_floor(long, rng, e) if (item := seat(cell, start))]
        start += long + rng.uniform(*e['bare'])
    return out


def broken_floor(long, rng, e):
    """The stones of one bed `long` m long, polygons in (along it, across it)."""
    wave = rng.uniform(0, 2 * math.pi, 2)

    def rim(s, v):
        """How far a point lies toward the rim: 0 on the middle line, 1 on the ragged edge, more outside."""
        end = abs(2 * s / long - 1)
        slow = 0.5 + 0.5 * math.sin(s * 2.1 + wave[0 if v > 0 else 1])
        return abs(v) / (e['half'] * (1 - e['ragged'] * slow)) + end ** 4

    middles = []
    for _ in range(int(400 * long)):                                               # darts: one that falls too near to another is thrown away
        q = np.array([rng.uniform(-0.6, long + 0.6), rng.uniform(-1.8, 1.8) * e['half']])
        near = float(np.interp(rim(*q), (0.2, 1.0), e['apart'])) * rng.uniform(*e['mixed'])
        if all(np.hypot(*(q - m)) > (near + other) / 2 for m, other in middles):
            middles.append((q, near))
    def cracked(cell):
        """The stone whole or, by chance, in two along a line near its middle."""
        if rng.random() > e['cracked'] or cell.area < e['apart'][0] ** 2 * 0.7:
            return [cell]
        turn, (x, y) = rng.uniform(0, math.pi), np.array(cell.centroid.coords[0]) + rng.uniform(-0.08, 0.08, 2)
        dx, dy = 3 * math.cos(turn), 3 * math.sin(turn)
        return list(shapely.ops.split(cell, LineString([(x - dx, y - dy), (x + dx, y + dy)])).geoms)

    field = sbox(-1.2, -2.4 * e['half'], long + 1.2, 2.4 * e['half'])
    points = MultiPoint([m for m, _ in middles])
    cells = [c.intersection(field) for c in shapely.voronoi_polygons(points, extend_to=field).geoms]
    for cell in [half for c in cells for half in cracked(c)]:
        at = rim(*cell.centroid.coords[0])
        gone, worn = rng.random() < np.interp(at, (0.3, 1.0), e['miss']), rng.uniform(*e['worn'])
        if at < 1.0 and not gone:
            stone = cell.buffer(-e['joint'] / 2 - worn).buffer(worn, quad_segs=1)
            if stone.geom_type == 'Polygon' and not stone.is_empty and stone.area > e['apart'][1] ** 2 / 3:
                yield stone


def path_edges(t, w, foot, ways, lane_boxes, lane_tree):
    """The edges of a path of the hills (DESIGN 7.13, the mountain paths; land.PATH_EDGE): no parapet. Its uphill side is the ground's own cut, with rocks set into it where it is steep (parts/beds.py): the box walls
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

    def lay(q, r, top, solid):
        """A stone on the lowest ground under it and not over `top`; none on ground too steep to hold one (land.STEEP). Its chance is drawn all the same, so the others keep theirs."""
        seed = int(rng.integers(1 << 30))
        low, steep = T.footing(lambda x, y: T.surface(H, x, y), q[0], q[1], r)
        if steep <= land.STEEP:
            out.append(('stone', (q[0], q[1], min(top, low)), r, seed, solid))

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
                    lay(q, r, zc, True)
            elif rng.random() < e['loose'][0]:
                r = rng.uniform(*e['loose'][1])
                q = edge + nrm * sg * (r + rng.uniform(*e['off'])) + u * rng.uniform(-0.4, 0.4) * e['step']
                if clear(q, r):
                    lay(q, r, math.inf, False)
        s += rng.uniform(*e['gap']) if kerb else e['step']
    return out


def flight_covers(plan, H):
    """[(outline, its sides, height)] of the treads of the flights and of the row of slabs at the head of each, which the ground is cut out from under. The upper edge of a tread that is
    wider than the one over it counts as a side: beyond that one the bank stands open there."""
    out = []
    for item in plan:
        if item[0] == 'flight':
            treads = flights.laid(plan, item, lambda x, y: T.surface(H, x, y))
            treads += [flights.head_of(item, treads, lambda x, y: T.surface(H, x, y))] if land.FLIGHTS[item[1]] != 'timber' else []
            walls = [LineString(run.c) for _side, run in flights.runs_of(plan, item[1])]
            by = lambda *ends: 0.12 if any(w.distance(LineString(ends)) < 0.4 for w in walls) else 0.0        # under the wall beside it too, whose stones leave joints at its foot
            treads = [tr.widened(by(tr.a0, tr.a1), by(tr.b0, tr.b1)) for tr in treads]
            for tr, over in zip(treads, [*treads[1:], None]):
                back = [(p, q) for p, q in ((tr.a1, over.a0), (over.b0, tr.b1)) if np.linalg.norm(q - p) > 0.01] if over is not None else [(tr.a1, tr.b1)]
                out.append((MultiPoint([tr.a0, tr.b0, tr.a1, tr.b1]).convex_hull, MultiLineString([(tr.a0, tr.a1), (tr.b0, tr.b1), *back]), tr.top))
    return out


def bank_rules(plan, H):
    """The rules of the drawn ground beside the walls of the flights (flights.bank_low), of all flights with a corner."""
    ground = lambda x, y: T.surface(H, x, y)
    rules = [flights.bank_low(plan, item, flights.laid(plan, item, ground), ground) for item in plan if item[0] == 'flight']
    return [rule for rule in rules if rule]


def emit_stairs_walls(mesh, plan, H):
    """The cheeks beside the flights and the walls (solid); the flights are drawn stone by stone and with them the faces of their cheeks (parts/flights.py)."""
    stone, tread = (tuple(np.array(P['stone']) * k) for k in (0.95, land.ROAD_WALL['cap_tone']))
    for item in plan:
        if item[0] == 'flight':
            continue
        if item[0] == 'stone':                                                     # a path of the hills: dry stones, the kerb solid, the loose ones drawn only
            _, at, r, seed, solid = item
            e = land.PATH_EDGE
            rng = np.random.default_rng(seed)
            with mesh.part('stone', solid):
                broken_stone(mesh, at, r, rng, e['rough'], e['flat'], e['sink'], tuple(np.array(P['rock']) * rng.uniform(*e['tone'])))
            continue
        if item[0] == 'flag':
            pts, shade, colour, tris = item[1:5]
            col = tuple(np.array(colour) * shade)
            with mesh.part('stone', False):
                for a, b, c in tris:
                    mesh.tri(a, b, c, col)
                low = item[5] if len(item) > 5 else [(q[0], q[1], q[2] - 0.08) for q in pts]
                for a, b, r, q in zip(low, low[1:] + low[:1], pts[1:] + pts[:1], pts):          # its sides, down into the earth, or the earth banked up to it
                    mesh.quad(a, b, r, q, land.ROAD_FLAGS['side'])
            continue
        kind, c, size, ang, tone = item[:5]
        if kind == 'cheek' and len(item) > 7 and item[7] in land.FLIGHTS:                # its body alone
            with mesh.collider():
                cheek(mesh, c[2] - size[2] / 2, size[1], item[6], item[5], stone, tread)
            continue
        if kind == 'cheek':
            cheek(mesh, c[2] - size[2] / 2, size[1], item[6], item[5], tuple(np.array(stone) * tone), tread)
            continue
        with mesh.part('masonry', True):
            if len(item) > 5:                                                      # a parapet: its top goes with the lane
                along, across = np.array([math.cos(ang), math.sin(ang)]) * size[0] / 2, np.array([-math.sin(ang), math.cos(ang)]) * size[1] / 2
                a, b = np.array(c[:2]) - along, np.array(c[:2]) + along
                mesh.ramp((a - across, a + across), (b - across, b + across), *item[5], c[2] - size[2] / 2, stone, tread)
            else:
                mesh.box(c, size, ang, stone, tread)


def cheek(mesh, base, thick, ends, tops, col, capcol):
    """A cheek wall beside a flight, `thick` m, between its two `ends` (mitred): a solid whose top slopes from tops[0] to tops[1] along its length, as the flight beside it does (a
    box each 1.2 m stepped up in square blocks, against the line of the stair), and a coping drawn over it, a little wider and lighter, sloped the same way."""
    (a, na), (b, nb) = ends
    if (b - a) @ (-na[1], na[0]) > 0.0:                                                        # `across` looks to the left of the way or to its right, by the side of the flight
        na, nb = -na, -nb
    w = thick / 2
    with mesh.part('masonry', True):
        mesh.ramp((a - na * w, a + na * w), (b - nb * w, b + nb * w), tops[0], tops[1], base, col, col)
    w = thick / 2 + 0.04
    za, zb, t = tops[0] + 0.08, tops[1] + 0.08, 0.1
    length = float(np.hypot(*(b - a)))
    slabs = max(1, round(length / 0.65))                                                      # cut in slabs with an open joint, of two or three tones
    for k in range(slabs):
        lo, hi = (k / slabs + 0.006 / length, (k + 1) / slabs - 0.006 / length)
        (p0, n0, z0), (p1, n1, z1) = [(a + (b - a) * f, na + (nb - na) * f, za + (zb - za) * f) for f in (lo, hi)]
        a0, a1, b0, b1 = p0 - n0 * w, p0 + n0 * w, p1 - n1 * w, p1 + n1 * w
        col_ = tuple(np.array(capcol) * (0.94, 1.0, 1.05)[int(abs(p0[0] * 7.3 + p0[1] * 3.1)) % 3])
        with mesh.part('stone', False):
            mesh.quad((*a0, z0), (*a1, z0), (*b1, z1), (*b0, z1), col_)                       # the top of the slab
            mesh.quad((*a0, z0 - t), (*b0, z1 - t), (*b0, z1), (*a0, z0), col_)               # its two sides
            mesh.quad((*b1, z1 - t), (*a1, z0 - t), (*a1, z0), (*b1, z1), col_)
            mesh.quad((*a1, z0 - t), (*a0, z0 - t), (*a0, z0), (*a1, z0), col_)               # and its two ends
            mesh.quad((*b0, z1 - t), (*b1, z1 - t), (*b1, z1), (*b0, z1), col_)


BLOCK = {'upperarch_s': 'gate', 'm_ruin': 'house'}   # the closed ways (ways.py) that a block stands across


def lane_gate(mesh, at, way, z, wide):
    """The gate that shuts a lane which goes along `way` (spec.LANE_GATE): laid stone from side to side, a door of planks in it, shut, on both its faces."""
    g = spec.LANE_GATE
    f = G.At(mesh, (*at, z), way + 0.5 * math.pi)
    half, t, (dw, dh) = 0.5 * wide, 0.5 * g['thick'], (0.5 * g['door'][0], g['door'][1])
    stone, wood = tone(P['stone'], 0.95), tone(G.PLANK, 0.85)
    with mesh.collider(), mesh.part('stone'):
        mesh.box((*at, z + 0.5 * g['stop'] - 0.3), (0.3, wide, g['stop'] + 0.6), way, P['stone'])
    for u0, u1, w0 in ((-half, -dw, -0.6), (dw, half, -0.6), (-dw, dw, dh)):
        f.box('masonry', u0, u1, -t, t, w0, g['high'], stone)
    f.box('stone', -half, half, -t - g['lip'], t + g['lip'], g['high'], g['high'] + g['cap'], P['stone'])
    long, low, thin = g['wing']
    for s in (-1, 1):                                                       # the garden wall it stands in
        u0, u1 = sorted((s * half, s * (half + long)))
        x, y, _z = f.pt(0.5 * (u0 + u1), 0.0, 0.0)
        with mesh.collider(), mesh.part('stone'):
            mesh.box((x, y, z + 0.5 * g['stop'] - 0.8), (thin, long, g['stop'] + 1.6), way, stone)
        f.box('masonry', u0, u1, -0.5 * thin, 0.5 * thin, -1.6, low, stone)
        f.box('stone', u0, u1, -0.5 * thin - g['lip'], 0.5 * thin + g['lip'], low, low + g['cap'], P['stone'])
    n = max(1, round(2 * dw / g['plank']))
    for s in (-1, 1):
        v = sorted((s * (t - 0.10), s * (t - 0.14)))
        for k in range(n):
            f.box('wood', -dw + 2 * dw * k / n + 0.005, -dw + 2 * dw * (k + 1) / n - 0.005, *v, 0.02, dh, tone(wood, (0.94, 1.04)[k % 2]))
        for w in (0.35, dh - 0.45):
            f.box('iron', -dw, dw - 0.12, *sorted((s * (t - 0.10), s * (t - 0.085))), w, w + 0.07, P['dark'])
        f.bar('iron', (dw - 0.2, s * (t - 0.07), 1.0), (dw - 0.2, s * (t - 0.07), 1.16), 0.018, P['dark'])


def emit(mesh, t, art=()):
    """What stands across a closed way: a wall with a shut gate, or a house. A house whose way is in `art` (spec.ART pieces) is drawn by its art: its solid stays,
    as the collider."""
    for w in t['ways']:
        kind = BLOCK.get(w['id'])
        if kind is None:
            continue
        if kind == 'house':
            if w['id'] in art:
                with mesh.collider():
                    fallen_house(mesh, w)
            else:
                fallen_house(mesh, w)
            continue
        i = len(w['p']) // 2
        p = w['p'][i]; d = w['p'][min(i + 2, len(w['p']) - 1)] - w['p'][max(i - 2, 0)]
        ang = math.atan2(d[1], d[0])
        z = float(w['z'][i])
        lane_gate(mesh, p, ang, z, w['w'] + 1.2)


def fallen_house(mesh, w):
    """A house of two storeys stands across the middle of the way, its door on the lower lane."""
    p, z = w['p'], w['z']
    i0, i1 = int(0.3 * len(p)), int(0.7 * len(p))
    a, b = p[i0], p[i1]; u = (b - a) / np.linalg.norm(b - a); n = np.array([-u[1], u[0]])
    F = spec.FALLEN_HOUSE
    c = 0.5 * (a + b); L = float(np.linalg.norm(b - a)); wd = w['w'] + F['over']          # over the middle of the way, clear of the lanes it joins
    ang = math.atan2(u[1], u[0])
    z0 = float(z[i0]) - 0.5; z1 = float(z[i1])
    col = (0.86, 0.70, 0.52)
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
        q = a - u * 0.6
        mesh.box((q[0], q[1], float(z[0]) + 1.1), (0.08, 1.1, 2.1), ang, P['wood'])

