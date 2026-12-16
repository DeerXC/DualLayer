"""The harbour and the market as platforms (docs/DESIGN.md 7.12): the slice of the island that is built at the density of the design.

The plan reads the numbers of the game (tools/map/island: spec, lots, finds) and the shapes of its buildings, so that what is checked on paper is what is built; the game's own tests
(tests/test_slice.cpp, test_route.cpp) then stand a real body on it. What the plan adds is the design: which floors there are, what an act makes, how floors join.

Prototypes: Procida and Corricella (the quay of tall houses, the roofs over it, the steps between them), Manarola (the terraces). The aim: a small place in which
every corner gives something and every place has something to read.
"""
import numpy as np
from shapely.geometry import Point, Polygon

from island import finds as island_finds, lots, spec, world
from island.geo import spline
from island.parts import harbour
from island.parts.blocks import Frame

from .church import church_acts, church_platforms
from .model import Act, Edge, Plan, Platform, Spot, band, rect, strip


def yf(x):
    """y of the front edge of the quay at x (tools/map/island/terrain.py quay_face)."""
    return -26.0 - 0.0035 * (x - 11.0) ** 2


QUAY, SQUARE, SHEDS = 1.0, spec.SQUARE_Z, spec.SHEDROOF_Z
_LX = list(range(-14, 45, 4))
LANE = ([(x, yf(x) + 16.5 + (0 if x < 36 else (x - 36) * 0.6)) for x in _LX], [float(np.interp(x, [-14, -7, 0, 7.1, 14.2, 21.2, 28.3, 35.2, 42.1], [6.8, 7.3, 7.6, 7.3, 7.5, 6.9, 7.0, 6.5, 5.8])) for x in _LX])
HALL_LANE = ([(-9.4, -5.3), (-4.1, -2.1), (1.5, 1.4), (6.7, 4.3), (12.6, 6.2), (18.8, 6.7), (24.7, 6.2), (31.1, 5.2), (37.5, 4.2)], [11.3, 12.2, 13.1, 15.0, 16.8, 17.2, 15.6, 13.8, 12.4])


def uv(b, u0, u1, v0, v1):
    """The outline of a piece of a building in its frame (u along it, v from its front)."""
    f = Frame(b)
    return Polygon([f.pt(u0, v0), f.pt(u1, v0), f.pt(u1, v1), f.pt(u0, v1)])


def slice_plan(made=None):
    """The plan of the slice, made from the numbers and shapes of the game. `made`: the island and its buildings of world.build_world, when the caller
    has them already (dlmap check), so the island is not built twice."""
    blds = lots.named_buildings()
    tag = {b['tag']: b for b in blds if b.get('tag')}
    kind = {}
    for b in blds:
        kind.setdefault(b['kind'], b)
    P, E = [], []
    H, M = 'harbour', 'market'
    c, s1, s2, s3, sr = tag['corner'], tag['shed1'], tag['shed2'], tag['shed3'], tag['sea_roof']

    # --- the market terrace, the stairs and the lanes: the ground of the second street
    square = Platform('square', rect(3.5, -9.2, 26.5, -3.4), SQUARE, M, 'street', name='the market square')
    sea_stair = Platform('sea_stair', rect(12.5, -21.4, 17.5, -9.2), ([(15, -21.4), (15, -9.2)], [QUAY, SQUARE]), H, 'stair', name='the sea stair')
    pw = spec.PASSAGE_W
    passage = Platform('passage', strip([pw['foot'], pw['top']], pw['w']), ([pw['foot'], pw['top']], [QUAY, 6.9]), H, 'stair', 'the net-loft passage')
    east_stair = Platform('east_stair', rect(40.7, -24.8, 43.3, -10.0), ([(42.0, -24.8), (42.0, -10.0)], [QUAY, 5.9]), H, 'stair', name='the east stair')
    built = unary_all([b['poly'] for b in blds if b['kind'] != 'tower'])
    lane = Platform('lane', strip(LANE[0], 3.0).difference(square.poly).difference(sea_stair.poly).difference(built).difference(passage.poly).difference(east_stair.poly), LANE,
                    H, 'street', name='the warehouse lane', exit='the mule road')
    hall_lane = Platform('hall_lane', strip(HALL_LANE[0], 2.6), HALL_LANE, M, 'street', name='the hall lane', exit='the borgo and the olive slope')
    P += [square, sea_stair, passage, east_stair, lane, hall_lane]

    # --- the quay, the pier, the gangway and the mole
    cf = harbour.coping_front()                                                       # the quay is walked to the front of its coping
    quay_w = Platform('quay_w', band(yf, -24, -10, -cf, 6.7), QUAY, H, 'street', name='the west quay')
    heap = Platform('heap', band(yf, -10, -5, -cf, 6.7).difference(passage.poly), QUAY, H, 'street', 'the middle of the quay')
    px = spec.PIER_X
    pier = Platform('pier', rect(px - 1.2, yf(px) - 0.2 - spec.PIER_LEN, px + 1.2, yf(px)), QUAY, H, 'deck', name='the pier')
    slip = Platform('slip', rect(40.2, yf(41.7) - 2.5, 43.2, yf(41.7) - 0.3), QUAY, H, 'ramp', name='the slipway')
    quay_e = Platform('quay_e', band(yf, -5, 45.5, -cf, 6.7).difference(sea_stair.poly).difference(east_stair.poly).difference(pier.poly).difference(slip.poly), QUAY, H, 'street',
                      name='the quay')
    g = spec.GANGWAY
    mole = Platform('mole', strip(spline(spec.MOLE, 200), spec.MOLE_WIDTH), spec.MOLE_TOP, H, 'street', name='the mole round the basin')
    gangway = Platform('gangway', strip([g['a'], g['b']], g['width']).difference(mole.poly).difference(quay_e.poly), ([g['a'], g['b']], [QUAY + spec.QUAY_STONE['lip'], spec.MOLE_TOP]), H, 'ramp',
                       "the fair's gangway from the quay to the mole")
    hb = kind['hut']
    hf = Frame(hb)
    hut = Platform('hut', Polygon([hf.pt(-hb['w'] / 2 + 0.4, 0.4), hf.pt(hb['w'] / 2 - 0.4, 0.4), hf.pt(hb['w'] / 2 - 0.4, hb['d'] - 0.4), hf.pt(-hb['w'] / 2 + 0.4, hb['d'] - 0.4)]),
                   hb['pad'], H, 'room', name="the lock keeper's hut")
    hut_step = Platform('hut_step', Polygon([hf.pt(hb['w'] / 2, 1.5), hf.pt(hb['w'] / 2 + 0.9, 1.5), hf.pt(hb['w'] / 2 + 0.9, 2.9), hf.pt(hb['w'] / 2, 2.9)]).difference(quay_w.poly),
                        hb['pad'] - 0.3, H, 'block', name='the step at the door of the hut')
    P += [quay_w, heap, quay_e, pier, gangway, mole, slip, hut, hut_step]
    E += [Edge('heap', 'passage', 'step', (pw['foot'][0], pw['foot'][1] - 0.3))]

    # --- the harbour office (T2, Q1): the ground floor is open (the desk); the upper room is barred and its landing shut off by the gate at the foot of the stair
    # hung on the front, so neither is a floor of the plan; the ballast crate, once pushed along the old cradle, stands in front of the landing
    o = spec.OFFICE
    cr = spec.CRATE
    office_g = Platform('office_g', rect(o['x0'] + 0.4, o['y0'] + 0.4, o['x1'] - 0.4, o['y0'] + o['depth'] - 0.4), QUAY, H, 'room', name='the harbour office, ground floor')
    sy = o['y0'] - cr['out']
    stone = Platform('stone', rect(cr['stop_x'] - cr['half'], sy - cr['half'], cr['stop_x'] + cr['half'], sy + cr['half']), QUAY + 2 * cr['half'], H, 'block',
                     name='the ballast crate in front of the landing', after='crate', contact=False)
    P += [office_g, stone]
    E += [Edge('quay_e', 'office_g', 'door', (-1.7, -19.4), name='the door'),
          Edge('quay_e', 'stone', 'climb', (cr['stop_x'], sy - cr['half']), after='crate')]

    E += [Edge('lane', 'office_g', 'wall', (1.6, -11.2), name='wall of the office, back')]

    # --- the corner house: a roof terrace level with the lane
    corner_roof = Platform('corner_roof', c['poly'], spec.CORNER['roof'], H, 'roof', 'the roof terrace of the corner house, level with the lane')
    P += [corner_roof]

    # --- the sea roof and the sheds: the roofs are the second street
    sea_roof = Platform('sea_roof', sr['poly'], spec.SEA_ROOF['roof'], H, 'roof', name='the roof terrace beside the sea stair')
    l = spec.LOFT
    loft_out = uv(s1, l['u0'], l['u1'], l['v0'], l['v1'])
    shed1 = Platform('shed1', s1['poly'].difference(loft_out), SHEDS, H, 'roof', name='the roof of the first boat shed')
    loft = Platform('loft', uv(s1, l['u0'] + 0.3, l['u1'] - 0.3, l['v0'] + 0.3, l['v1'] - 0.3), SHEDS, H, 'room', name='the net loft on the first shed')
    shed2 = Platform('shed2', s2['poly'], SHEDS, H, 'roof', 'the roof of the second boat shed')
    shed3 = Platform('shed3', s3['poly'], SHEDS, H, 'roof', 'the roof of the east shed')
    roof_stair = Platform('roof_stair', rect(34.6, -15.5, 36.4, -11.4).difference(built).difference(lane.poly), ([(35.5, -11.4), (35.5, -15.5)], [6.5, SHEDS]), H, 'stair', name='the little stair down to the shed roofs')
    cr1, cr2 = spec.CRATES
    crate1 = Platform('crate1', uv(s2, cr1['u0'], cr1['u1'], cr1['v0'], cr1['v1']), cr1['top'], H, 'block', "the fair's crates, the first step of the ladder")
    crate2 = Platform('crate2', uv(s2, cr2['u0'], cr2['u1'], cr2['v0'], cr2['v1']), cr2['top'], H, 'block', 'the second crates, against the shed')
    P += [sea_roof, shed1, loft, shed2, shed3, roof_stair, crate1, crate2]
    E += [Edge('shed1', 'loft', 'door', tuple(Frame(s1).pt(0, l['v0'])), name='the door of the net loft'),
          Edge('roof_stair', 'shed3', 'step', (35.5, -15.3), name='the foot of the little stair'),
          Edge('shed1', 'shed2', 'wall', tuple(Frame(s1).pt(0.5 * (spec.NET_RACK['u0'] + spec.NET_RACK['u1']), 2.0)), name="wall of nets: the fair's rack on the first roof")]

    # --- the market: the hall and its upper hall, the stall stair, the steps, the orchard
    u = spec.HALL_UPPER
    hall_in = Platform('hall_in', rect(13.3, -3.4, 16.7, 0.8), SQUARE, M, 'room', name='into the market hall')
    hall_u = Platform('hall_u', rect(8.4, -3.1, 21.6, 2.4), u['floor'], M, 'room', name='the upper hall and its loggia over the square')
    hall_stair = Platform('hall_stair', rect(u['stair'][0] - 1.0, u['stair'][1], u['stair'][0] + 1.0, u['stair'][2]), ([(u['stair'][0], u['stair'][1]), (u['stair'][0], u['stair'][2])],
                          [u['floor'], 17.0]), M, 'stair', name='the outside stair to the upper hall')
    ss = spec.STALLSTAIR
    su = (np.array(ss[1]) - np.array(ss[0])); su = su / np.linalg.norm(su)
    S = spec.STALL
    lo, hi = S['landing']
    run = float(np.linalg.norm(np.array(ss[1]) - np.array(ss[0])))
    z_land = SQUARE + (14.2 - SQUARE) * lo / (run - (hi - lo))              # the landing round the portal (the climb is spread over the rest, as island/carve.py does)
    at_s = lambda d: tuple(np.array(ss[0]) + su * d)
    cut = at_s(S['s'] - S['depth'] / 2)                                      # the foot of the stair up to the portal, and the stair behind it
    low = strip([ss[0], cut], 2.6).difference(square.poly)
    stall_low = Platform('stall_low', low, ([ss[0], at_s(lo), cut], [SQUARE, z_land, z_land]), M, 'stair', name='the foot of the stall stair and its landing, before its portal')
    stall = Platform('stall', strip([cut, ss[1]], 2.6).difference(hall_lane.poly).difference(low), ([cut, at_s(hi), ss[1]], [z_land, z_land, 14.2]), M, 'stair',
                     'the stall stair behind its portal')
    st_east = Platform('st_east', strip([(34.5, -10.6), (35.0, 4.2)], 2.2).difference(lane.poly).difference(hall_lane.poly), ([(34.5, -10.6), (35.0, 4.2)], [6.8, 13.3]), M, 'stair',
                       name='the orchard stair')
    st_west = Platform('st_west', strip([(-4.0, -10.0), (-7.9, -3.9)], 2.0).difference(lane.poly).difference(hall_lane.poly), ([(-4.0, -10.0), (-7.9, -3.9)], [7.6, 11.5]), M, 'stair',
                       name='the west steps')
    terr = [Platform(f't{k + 1}', rect(o['x0'], o['y0'], o['x1'], o['y1']), o['top'], M, 'terrace', name=f"the orchard, terrace {k + 1}") for k, o in enumerate(spec.ORCHARD)]
    terr[2].exit = 'the olive slope'
    P += [hall_in, hall_u, hall_stair, stall_low, stall, st_east, st_west] + terr
    E += [Edge('hall_stair', 'hall_u', 'step', (15.0, 2.9)), Edge('hall_stair', 'hall_lane', 'step', (15.0, 5.0))]

    acts = [Act('crate', 'quay_e', 'push the ballast crate along the old cradle to the foot of the upper door (T2)'),
            Act('plank', 'shed2', 'lay the tarred plank across the roofs of the first two sheds (P1)'),
            Act('olive', 'quay_e', "carry the woman's pot to the sunny step by her door (P2)"),
            Act('crew list', 'office_g', 'take the crew list of the Alba from the desk (Q1)'),
            Act('gate', 'quay_w', 'give the crew list to the lock keeper; he opens the gate himself (Q1)', ('crew list',), 'Q1'),
            Act('lintel', 'square', "push a block of the mason's pile under the lintel of the stall stair (Q2)", answers='Q2')]
    island, _blds = made or world.build_world()                               # the church district reads the ways of the built island
    cp, ce = church_platforms(island)
    P += cp; E += ce
    acts += church_acts()
    districts = {H: rect(-31, -47, 58, -8), M: rect(-11, -12, 46, 9), 'church': rect(-70, -14, -22, 16)}
    return Plan(P, E, acts, place_finds(P, island_finds.settle(island_finds.all_finds(), island, _blds)), 'pier', districts)


def unary_all(polys):
    from shapely.ops import unary_union
    return unary_union(polys)


PLANNED = ('harbour', 'market', 'church')


def place_finds(P, fs):
    """Each find of the island (those in A) on the platform that holds its point at its height (the nearest in height among those that hold it). `fs`: the table of finds at the
    places of its rows, each at the height of what holds it (finds.settle)."""
    out = []
    for f in fs:
        if f.district not in PLANNED or 'A' not in f.moments:               # the summit and the north lanes are not yet on the paper plan
            continue
        best = None
        for p in P:
            if not p.poly.buffer(0.3).contains(Point(*f.xy)):
                continue
            dz = abs(p.z_at(*f.xy) - f.z)
            if best is None or dz < best[0]:
                best = (dz, p.id)
        out.append(Spot(f.id, best[1] if best and best[0] < 1.2 else '', f.xy, f.kind, f.desc, f.question, f.after))
    return out
