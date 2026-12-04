"""The church district as platforms (map v5, docs/DESIGN.md 7.12, 8.4): the third slice, made from the numbers and shapes of the game like the harbour and the market.

It reaches the harbour by the mule road and the church road (the ways of the island, read from the built world), and holds: the church square with the nave, the porch and its roof
(reached by the fair's timber steps of A, which are stubs in B), the bell tower with its stair of landings up to the belfry, the cemetery path, the cliff stair, and the way under the
headland (the cave, its stair and the crypt, B only). The questions' acts are in harbour.py (the list of acts of the plan).
"""
import numpy as np
from shapely.geometry import Point, box as sbox
from shapely.ops import unary_union

from island import lots, spec
from island.parts import tower, underground

from .model import Edge, Platform, strip


def way_platform(t, wid, district, moments, kind, name, width=None, exit_='', skip=0):
    """A platform from a carved way of the island: its line and its heights (every metre), as a strip."""
    w = next(x for x in t['ways'] if x['id'] == wid)
    p, z = w['p'][::2], w['z'][::2]
    return Platform(wid, strip(p, width or w['w']), (p.tolist(), z.tolist()), district, kind, moments, name, exit=exit_, grade=float(np.degrees(np.arctan(w['maxgrade']))))


def church_platforms(t):
    """(platforms, edges) of the district."""
    D = 'church'
    blds = lots.named_buildings()
    church = next(b for b in blds if b['kind'] == 'church')
    tw = next(b for b in blds if b['kind'] == 'tower')
    P, E = [], []
    # --- the ways in: the mule road from the warehouse lane, the church road to the square, the cemetery path and the cliff stair
    mule = way_platform(t, 'muleroad', D, 'AB', 'ramp', 'the mule road')
    road = way_platform(t, 'churchroad', D, 'AB', 'street', 'the church road')
    cem = way_platform(t, 'cemetery', D, 'AB', 'street', 'the cemetery garden path', exit_='the north lanes by the arch lane')
    cliff = way_platform(t, 'cliffstair_w', D, 'AB', 'path', 'the cliff stair to the sea caves')
    # --- the square: a disc of 7.5 m at 24.6 m, less the church, the tower and the porch roof's piers (the floor under the porch is the square's)
    c = spec.CHURCH_SQUARE
    foot = unary_union([church['poly'], tw['poly']])
    sq_poly = Point(*c).buffer(spec.CHURCH_SQUARE_R).difference(foot.buffer(0.05))
    square = Platform('church_sq', sq_poly, spec.CHURCH_Z, D, 'street', name='the church square')
    P += [mule, road, cem, cliff, square]
    # --- the nave: a room in the church, a door in its east wall on the square
    nave = Platform('nave', sbox(church['c'][0] - church['w'] / 2 + 0.5, church['c'][1] - church['d'] / 2 + 0.5, church['c'][0] + church['w'] / 2 - 0.5, church['c'][1] + church['d'] / 2 - 0.5),
                    spec.CHURCH_Z, D, 'room', name='the nave of the church', exit='')
    P.append(nave)
    # --- the porch roof and the fair's steps (A): timber steps of 1.4 m, 31 degrees; in B pale stubs
    p, s = spec.PORCH, spec.PORCH_STEPS
    porch_roof = Platform('porch_roof', sbox(p['x0'], p['y0'], p['x1'], p['y1']), p['roof_top'], D, 'roof', name="the porch roof, with the gold cleat of the bell's rope")
    steps = Platform('porch_steps', strip([(s['x'], s['y0']), (s['x'], s['y1'])], s['w']).difference(porch_roof.poly), ([(s['x'], s['y0']), (s['x'], s['y1'])], [s['z0'], p['roof_top']]),
                     D, 'stair', 'A', "the fair's timber steps up the side of the porch (pale stubs in B)")
    P += [porch_roof, steps]
    # --- the bell tower: the ground room, the stair of landings, the belfry
    x0, x1, y0, y1 = tower.interior(tw)
    L = spec.TOWER['landing']
    ground = Platform('tower_ground', sbox(x0, y0, x1, y1), spec.CHURCH_Z, D, 'room', name='the ground room of the bell tower, with the gold wheel')
    pts = [tower.landing_xy(tw, k) for k in range(spec.TOWER['flights'] + 1)]
    (xa, ya), (xb, yb) = pts[-2], pts[-1]
    u = np.array([xb - xa, yb - ya]); u /= np.linalg.norm(u)
    end = np.array([xb, yb]) - u * L / 2
    pts[-1] = (float(end[0]), float(end[1]))                                   # the last flight ends at the edge of the top landing, which is the belfry floor
    flights = []
    for k in range(spec.TOWER['flights']):                                     # one platform for each flight: the stair winds round the wall, so its flights lie over each other in plan
        seg = [pts[k], pts[k + 1]]
        flights.append(Platform('tower_f%d' % k, strip(seg, spec.TOWER['stair_w']), (seg, [tower.landing_z(k), tower.landing_z(k + 1)]), D, 'stair',
                                name='flight %d of the stair of the bell tower (1.3 m)' % (k + 1), contact=False))
    top = tower.landing_z(spec.TOWER['flights'])
    belfry = Platform('belfry', sbox(x0, y0, x1, y1), top, D, 'room', name='the belfry: the bell on its beam, the whole island in view')
    P += [ground] + flights + [belfry]
    # --- under the headland (B only): the cave in the cliff, its stair, the crypt
    lp, lz = underground.line(t)
    mid = int(np.searchsorted(np.cumsum(np.r_[0, np.hypot(*np.diff(lp, axis=0).T)]), 11.6))
    ramp = Platform('cave_ramp', strip(lp[:mid + 1], underground.WIDTH), (lp[:mid + 1].tolist(), lz[:mid + 1].tolist()), D, 'stair', 'B', 'the cave under the cliff (its mouth is under the high tide in A)')
    cstair = Platform('cave_stair', strip(lp[mid:], underground.WIDTH).difference(ramp.poly), (lp[mid:].tolist(), lz[mid:].tolist()), D, 'stair', 'B', 'the stair that climbs through the rock')
    h = underground.HALL
    crypt = Platform('crypt', sbox(h['x0'], h['y0'], h['x1'], h['y1']).union(strip([(-44.0, 7.0), (-44.0, 9.0)], 2.0)), spec.CRYPT_Z, D, 'room', 'B',
                     'the crypt: the island\'s names of that night on the wall', exit='')
    P += [ramp, cstair, crypt]
    # --- the joins that are not found where outlines touch (stacked floors, doors, the ends of the ways)
    cs = tower.landing_xy(tw, 0)
    door = sum(spec.TOWER['door']) / 2
    E += [Edge('tower_f%d' % k, 'tower_f%d' % (k + 1), 'step', pts[k + 1]) for k in range(spec.TOWER['flights'] - 1)]
    E += [Edge('lane', 'muleroad', 'step', (-14.0, -10.6), name='the mule road leaves the warehouse lane'),
          Edge('muleroad', 'churchroad', 'step', (-22.0, -2.0)),
          Edge('churchroad', 'church_sq', 'step', (-25.9, 4.6)),
          Edge('church_sq', 'nave', 'door', (-39.2, 4.0)),
          Edge('church_sq', 'porch_steps', 'step', (s['x'], s['y0'] + 0.1), 'A'),
          Edge('porch_steps', 'porch_roof', 'step', (-36.0, s['y1'] - 0.1), 'A'),
          Edge('church_sq', 'tower_ground', 'door', (door, tw['c'][1] - spec.TOWER['w'] / 2 + 0.1)),
          Edge('tower_ground', 'tower_f0', 'step', (cs[0], cs[1])),
          Edge('tower_f%d' % (spec.TOWER['flights'] - 1), 'belfry', 'step', pts[-1]),
          Edge('church_sq', 'cemetery', 'step', (-33.0, 10.8)),
          Edge('cemetery', 'cliffstair_w', 'step', (-55.1, 1.4)),
          Edge('cliffstair_w', 'cave_ramp', 'step', (-64.0, -9.9), 'B'),
          Edge('cave_ramp', 'cave_stair', 'step', tuple(lp[mid]), 'B'),
          Edge('cave_stair', 'crypt', 'step', (-44.0, 7.1), 'B')]
    return P, E


def church_acts():
    """The acts of Q3: the rope is taken from the cleat of the porch roof in A and given at the gold wheel of the tower (both in A)."""
    from .model import Act
    return [Act('bell rope', 'porch_roof', 'take the rope of the bell from its gold cleat on the porch roof (Q3)'),
            Act('bell roped', 'tower_ground', 'tie the rope to the gold wheel of the bell (Q3)', ('bell rope',), 'Q3')]
