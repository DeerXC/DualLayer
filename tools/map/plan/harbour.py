"""The harbour and the market as platforms (docs/DESIGN.md 7.12): the slice of the island that is built at the density of the design.

The plan reads the numbers of the game (tools/map/island: spec, lots, finds) and the shapes of its buildings, so that what is checked on paper is what is built; the game's own tests
(tests/test_slice.cpp, test_route.cpp) then stand a real body on it. What the plan adds is the design: which floors there are in which moment, what an act makes, how floors join.

Prototypes: Procida and Corricella (the quay of tall houses, the roofs over it, the steps between them), Manarola (the terraces), Kakariko and Hateno of Zelda (a small place in which
every corner gives something), Outer Wilds (every place has something to read).
"""
import numpy as np
from shapely.geometry import Point, Polygon

from island import finds as island_finds, lots, spec, world
from island.geo import spline
from island.parts import harbour, prepare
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
ROCKS = ([(45.1, -27.3), (50.5, -25.3), (53.5, -21.7), (54.5, -17.0), (54.0, -11.5), (52.4, -5.9), (49.9, -0.4), (47.1, 4.4), (44.2, 8.1)], [1.0, 1.5, 2.1, 2.6, 2.5, 4.2, 7.1, 9.3, 10.8])
M_RUIN = ([(1.0, -9.2), (0.5, -7.0), (-0.9, -5.2), (0.7, -3.3), (0.1, -1.4), (0.2, 0.4)], [7.9, 8.8, 9.8, 10.9, 12.0, 12.9])


def uv(b, u0, u1, v0, v1):
    """The outline of a piece of a building in its frame (u along it, v from its front)."""
    f = Frame(b)
    return Polygon([f.pt(u0, v0), f.pt(u1, v0), f.pt(u1, v1), f.pt(u0, v1)])


def uv_at(at, u0, u1, v0, v1):
    """The outline of a rectangle of a frame given as its point function at(u, v)."""
    return Polygon([at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)])


def ramp_z(b, u0, u1, v0, v1, z0, z1):
    """The height of a ramp across a building's frame: its axis (the middle of u, from v0 to v1) and the heights at its ends."""
    f = Frame(b)
    return ([tuple(f.pt(0.5 * (u0 + u1), v0)), tuple(f.pt(0.5 * (u0 + u1), v1))], [z0, z1])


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
    h = c['w'] / 2

    # --- the market terrace, the stairs and the lanes: the ground of the second street
    square = Platform('square', rect(3.5, -9.2, 26.5, -3.4), SQUARE, M, 'street', name='the market square')
    sea_stair = Platform('sea_stair', rect(12.5, -21.4, 17.5, -9.2), ([(15, -21.4), (15, -9.2)], [QUAY, SQUARE]), H, 'stair', name='the sea stair')
    pw = spec.PASSAGE_W
    passage = Platform('passage', strip([pw['foot'], pw['top']], pw['w']), ([pw['foot'], pw['top']], [QUAY, 6.9]), H, 'stair', 'A', 'the net-loft passage (its foot is under the heap in B)')
    east_stair = Platform('east_stair', rect(40.7, -24.8, 43.3, -10.0), ([(42.0, -24.8), (42.0, -10.0)], [QUAY, 5.9]), H, 'stair', name='the east stair')
    built = unary_all([b['poly'] for b in blds if b['kind'] != 'tower'])
    lane = Platform('lane', strip(LANE[0], 3.0).difference(square.poly).difference(sea_stair.poly).difference(built).difference(passage.poly).difference(east_stair.poly), LANE,
                    H, 'street', name='the warehouse lane', exit='the mule road')
    hall_lane = Platform('hall_lane', strip(HALL_LANE[0], 2.6), HALL_LANE, M, 'street', name='the hall lane', exit='the borgo and the olive slope')
    P += [square, sea_stair, passage, east_stair, lane, hall_lane]

    # --- the quay, the pier, the gangway and the mole
    cf = harbour.coping_front()                                                       # the quay is walked to the front of its coping
    quay_w = Platform('quay_w', band(yf, -24, -10, -cf, 6.7), QUAY, H, 'street', name='the west quay')
    heap = Platform('heap', band(yf, -10, -5, -cf, 6.7).difference(passage.poly), QUAY, H, 'street', 'A', 'the quay under the heap (a heap of wreck 3 m high in B)')
    px, root = spec.PIER_X, yf(spec.PIER_X) - 0.2
    pier_b, pier_a = root - (spec.PIER_LEN - spec.PIER_GAP), root - spec.PIER_LEN
    pier = Platform('pier', rect(px - 1.2, pier_b, px + 1.2, yf(px)), QUAY, H, 'deck', name='the pier')
    slip = Platform('slip', rect(40.2, yf(41.7) - 2.5, 43.2, yf(41.7) - 0.3), QUAY, H, 'ramp', name='the slipway')
    quay_e = Platform('quay_e', band(yf, -5, 45.5, -cf, 6.7).difference(sea_stair.poly).difference(east_stair.poly).difference(pier.poly).difference(slip.poly), QUAY, H, 'street',
                      name='the quay')
    pier_end = Platform('pier_end', rect(px - 1.2, pier_a, px + 1.2, pier_b), QUAY, H, 'deck', 'A', 'the end of the pier (gone in B; held by the lantern)', held='lantern at the pier end')
    g = spec.GANGWAY
    mole = Platform('mole', strip(spline(spec.MOLE, 200), spec.MOLE_WIDTH), spec.MOLE_TOP, H, 'street', name='the mole round the basin')
    gangway = Platform('gangway', strip([g['a'], g['b']], g['width']).difference(mole.poly).difference(quay_e.poly), ([g['a'], g['b']], [QUAY + spec.QUAY_STONE['lip'], spec.MOLE_TOP]), H, 'ramp', 'A',
                       "the fair's gangway from the quay to the mole (raw timber: gone in B)")
    rocks = Platform('rocks', strip(ROCKS[0], 1.6).difference(quay_e.poly), ROCKS, H, 'rock', 'B', 'the rocks of the east cove (under the high tide in A)')
    hb = kind['hut']
    hf = Frame(hb)
    hut = Platform('hut', Polygon([hf.pt(-hb['w'] / 2 + 0.4, 0.4), hf.pt(hb['w'] / 2 - 0.4, 0.4), hf.pt(hb['w'] / 2 - 0.4, hb['d'] - 0.4), hf.pt(-hb['w'] / 2 + 0.4, hb['d'] - 0.4)]),
                   hb['pad'], H, 'room', name="the lock keeper's hut")
    hut_step = Platform('hut_step', Polygon([hf.pt(hb['w'] / 2, 1.5), hf.pt(hb['w'] / 2 + 0.9, 1.5), hf.pt(hb['w'] / 2 + 0.9, 2.9), hf.pt(hb['w'] / 2, 2.9)]).difference(quay_w.poly),
                        hb['pad'] - 0.3, H, 'block', name='the step at the door of the hut')
    a = spec.ALBA
    alba = Platform('alba', band(yf, a['x0'], a['x1'], -(cf + 0.1 + a['width']), -(cf + 0.1)), 1.2, H, 'deck', 'B', "the Alba's deck at her berth", after='gate')
    P += [quay_w, heap, quay_e, pier, pier_end, gangway, mole, slip, rocks, hut, hut_step, alba]
    E += [Edge('heap', 'passage', 'step', (pw['foot'][0], pw['foot'][1] - 0.3), 'A')]

    # --- the harbour office (T2, Q1): the ground floor open in A (the desk); the upper room barred in A, and its landing shut off by the gate at the foot of the
    # stair hung on the front (else a switch on it would give B's); in B (the stair fallen) it is reached only by the grip of its edge from the stone pushed in front of it
    o = spec.OFFICE
    cr = spec.CRATE
    upper = spec.QUAY_Z + o['sill']
    office_g = Platform('office_g', rect(o['x0'] + 0.4, o['y0'] + 0.4, o['x1'] - 0.4, o['y0'] + o['depth'] - 0.4), QUAY, H, 'room', name='the harbour office, ground floor')
    office_u = Platform('office_u', rect(o['x0'] + 0.4, o['y0'] + 0.4, o['x1'] - 0.4, o['y0'] + o['depth'] - 0.4), upper, H, 'room', name='the harbour office, upper room')
    la, lb = o['landing']['x']
    landing = Platform('landing', rect(la, o['y0'] - o['landing']['out'], lb, o['y0']), upper, H, 'block', name='the landing of the upper door', contact=False)
    sy = o['y0'] - cr['out']
    stone = Platform('stone', rect(cr['stop_x'] - cr['half'], sy - cr['half'], cr['stop_x'] + cr['half'], sy + cr['half']), QUAY + 2 * cr['half'], H, 'block',
                     name='the crate of A, the stone of B, in front of the landing', after='crate', contact=False)
    P += [office_g, office_u, landing, stone]
    E += [Edge('quay_e', 'office_g', 'door', (-1.7, -19.4), 'A', name='the door (a fallen beam across it in B)'),
          Edge('quay_e', 'landing', 'wall', (o['stair']['foot'] - 0.1, o['y0'] - 0.5), 'A', name='wall of the office, front: the gate at the foot of its stair is shut in A'),
          Edge('landing', 'office_u', 'door', (0.5 * sum(o['upper']), o['y0'] + 0.2), 'B', name='the upper door (barred in A)'),
          Edge('landing', 'quay_e', 'drop', (0.5 * (la + lb), o['y0'] - o['landing']['out']), 'B', name='off the edge of the landing'),
          Edge('quay_e', 'stone', 'climb', (cr['stop_x'], sy - cr['half']), after='crate'),
          Edge('stone', 'landing', 'grip', (cr['stop_x'], o['y0'] - o['landing']['out']), 'B', after='crate', name='the marked edge of the landing, 2.8 m')]

    E += [Edge('lane', 'office_g', 'wall', (1.6, -11.2), name='wall of the office, back'), Edge('lane', 'office_u', 'wall', (1.6, -11.2), name='wall of the office, back')]

    # --- the corner house: a roof terrace level with the lane in A; in B its south half has fallen and the north half is a ruin that is walked
    cr = spec.CORNER
    corner_roof = Platform('corner_roof', c['poly'], cr['roof'], H, 'roof', 'A', 'the roof terrace of the corner house, level with the lane')
    c_ramp = Platform('c_ramp', uv(c, -h + 0.4, h - 0.4, -2.2, 5.2), ramp_z(c, -h + 0.4, h - 0.4, -2.2, 5.2, QUAY, cr['floor1']), H, 'rubble', 'B',
                      'the corner house in B: a ramp of rubble from the quay to its first floor')
    c_floor = Platform('c_floor', uv(c, -h, h, 5.2, 7.8), cr['floor1'], H, 'room', 'B', 'the first floor of the corner house, open to the sky')
    c_ledge = Platform('c_ledge', uv(c, -h, h, 7.8, 8.5), cr['floor1'] + cr['ledge'], H, 'block', 'B', 'its back wall, 1.7 m over the floor: the ledge to the lane')
    P += [corner_roof, c_ramp, c_floor, c_ledge]
    E += [Edge('c_ramp', 'c_floor', 'step', tuple(Frame(c).pt(0, 5.2)), 'B'), Edge('c_floor', 'c_ledge', 'climb', tuple(Frame(c).pt(0, 7.8)), 'B'),
          Edge('c_ledge', 'lane', 'climb', tuple(Frame(c).pt(0, 8.5)), 'B', name='from the wall onto the lane')]

    # --- the sea roof and the sheds: the roofs are the second street
    sea_roof = Platform('sea_roof', sr['poly'], spec.SEA_ROOF['roof'], H, 'roof', name='the roof terrace beside the sea stair')
    l = spec.LOFT
    loft_out = uv(s1, l['u0'], l['u1'], l['v0'], l['v1'])
    shed1 = Platform('shed1', s1['poly'].difference(loft_out), SHEDS, H, 'roof', name='the roof of the first boat shed')
    loft = Platform('loft', uv(s1, l['u0'] + 0.3, l['u1'] - 0.3, l['v0'] + 0.3, l['v1'] - 0.3), SHEDS, H, 'room', name='the net loft on the first shed')
    shed2 = Platform('shed2', s2['poly'], SHEDS, H, 'roof', 'A', 'the roof of the second boat shed (fallen in west of its east end in B)')
    hh2 = s2['w'] / 2
    shed2_b = Platform('shed2_b', uv(s2, spec.SHED2_FALL, hh2, 0.0, s2['d']), SHEDS, H, 'roof', 'B', 'what is left of the roof of the second shed in B')
    west, east = prepare.plank_ends()
    plank = Platform('plank', strip([tuple(west), tuple(east)], spec.PLANK['width']).difference(s1['poly'].buffer(0.05)).difference(shed2_b.poly.buffer(0.05)), SHEDS, H, 'deck', 'B',
                     'the tarred plank across the gap of the roofs (P1)', after='plank', contact=False)
    shed3 = Platform('shed3', s3['poly'], SHEDS, H, 'roof', 'A', 'the roof of the east shed (fallen in B)')
    ru = spec.EAST_SHED_RAMP
    hh = s3['w'] / 2
    u0, u1 = hh - (ru['u1'] - ru['u0']) - 0.4, hh - 0.4
    e_ramp = Platform('e_ramp', uv(s3, u0, u1, ru['v0'], ru['v1']), ramp_z(s3, u0, u1, ru['v0'], ru['v1'], QUAY, SHEDS), H, 'rubble', 'B', 'the east shed in B: a ramp from the quay to the roofs')
    e_top = Platform('e_top', uv(s3, -hh, hh, ru['v1'], s3['d']), SHEDS, H, 'roof', 'B', 'the level of the roofs where the back of the east shed was')
    roof_stair = Platform('roof_stair', rect(34.6, -15.5, 36.4, -11.4).difference(built).difference(lane.poly), ([(35.5, -11.4), (35.5, -15.5)], [6.5, SHEDS]), H, 'stair', name='the little stair down to the shed roofs')
    cr1, cr2 = spec.CRATES
    crate1 = Platform('crate1', uv(s2, cr1['u0'], cr1['u1'], cr1['v0'], cr1['v1']), cr1['top'], H, 'block', 'A', "the fair's crates, the first step of the ladder")
    crate2 = Platform('crate2', uv(s2, cr2['u0'], cr2['u1'], cr2['v0'], cr2['v1']), cr2['top'], H, 'block', 'A', 'the second crates, against the shed')
    # P2: in the sun the seed is an old olive in B: a limb beside its crown, each a ledge over the one below (the tree of Ledger.h, drawn by Carry.h)
    oat, oang = prepare.olive_frame()
    sun = spec.OLIVE['sun']
    foot = spec.QUAY_Z + spec.OLIVE['step'][2]
    limb = Platform('olive_limb', uv_at(oat, sun[0] + 1.0, sun[0] + 2.2, sun[1] - 0.6, sun[1] + 0.6), foot + spec.OLIVE['crown'] / 2, H, 'deck', 'B',
                    'the low limb of her olive', after='olive', contact=False)
    crown = Platform('olive_crown', uv_at(oat, sun[0] - 1.0, sun[0] + 1.0, sun[1] - 1.0, sun[1] + 1.0), foot + spec.OLIVE['crown'], H, 'deck', 'B',
                     'the crown of her olive', after='olive', contact=False)
    P += [sea_roof, shed1, loft, shed2, shed2_b, plank, shed3, e_ramp, e_top, roof_stair, crate1, crate2, limb, crown]
    E += [Edge('quay_e', 'olive_limb', 'climb', tuple(oat(sun[0] + 1.6, sun[1])), 'B', 'olive', 'onto the low limb'),
          Edge('olive_limb', 'olive_crown', 'climb', tuple(oat(sun[0] + 0.9, sun[1])), 'B', 'olive', 'onto the crown')]
    E += [Edge('shed1', 'loft', 'door', tuple(Frame(s1).pt(0, l['v0'])), name='the door of the net loft'),
          Edge('roof_stair', 'shed3', 'step', (35.5, -15.3), 'A', name='the foot of the little stair'),
          Edge('roof_stair', 'e_top', 'step', (35.5, -15.3), 'B', name='the foot of the little stair, on the back of the fallen east shed'),
          Edge('shed1', 'shed2', 'wall', tuple(Frame(s1).pt(0.5 * (spec.NET_RACK['u0'] + spec.NET_RACK['u1']), 2.0)), 'A', name="wall of nets: the fair's rack on the first roof (A)"),
          Edge('plank', 'shed1', 'step', tuple(west), 'B', 'plank', 'the west end of the plank'),
          Edge('plank', 'shed2_b', 'step', tuple(east), 'B', 'plank', 'the east end of the plank'),
          Edge('quay_e', 'c_ramp', 'step', tuple(Frame(c).pt(0, -2.2)), 'B', name='the rubble begins on the quay'),
          Edge('quay_e', 'e_ramp', 'step', tuple(Frame(s3).pt(0.5 * (u0 + u1), ru['v0'])), 'B', name='the rubble begins on the quay')]

    # --- the market: the hall and its upper hall, the stall stair, the fallen house of the market, the steps, the orchard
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
    cut = at_s(S['s'] - S['depth'] / 2)                                      # the foot of the stair up to the portal is walked in both moments; the stair behind it only where the lintel stands
    low = strip([ss[0], cut], 2.6).difference(square.poly)
    stall_low = Platform('stall_low', low, ([ss[0], at_s(lo), cut], [SQUARE, z_land, z_land]), M, 'stair', name='the foot of the stall stair and its landing, before its portal')
    stall = Platform('stall', strip([cut, ss[1]], 2.6).difference(hall_lane.poly).difference(low), ([cut, at_s(hi), ss[1]], [z_land, z_land, 14.2]), M, 'stair', 'A',
                     'the stall stair behind its portal (filled in B)')
    stall_b = Platform('stall_b', stall.poly, stall.z, M, 'stair', 'B', 'the stall stair in B, once the lintel stands', after='lintel')
    st_east = Platform('st_east', strip([(34.5, -10.6), (35.0, 4.2)], 2.2).difference(lane.poly).difference(hall_lane.poly), ([(34.5, -10.6), (35.0, 4.2)], [6.8, 13.3]), M, 'stair',
                       name='the orchard stair')
    st_west = Platform('st_west', strip([(-4.0, -10.0), (-7.9, -3.9)], 2.0).difference(lane.poly).difference(hall_lane.poly), ([(-4.0, -10.0), (-7.9, -3.9)], [7.6, 11.5]), M, 'stair',
                       name='the west steps')
    m_ruin = Platform('m_ruin', strip(M_RUIN[0], 2.2).difference(lane.poly).difference(hall_lane.poly), M_RUIN, M, 'rubble', 'B', 'the fallen house of the market: a way of rubble from the lane to the hall lane')
    terr = [Platform(f't{k + 1}', rect(o['x0'], o['y0'], o['x1'], o['y1']), o['top'], M, 'terrace', name=f"the orchard, terrace {k + 1}") for k, o in enumerate(spec.ORCHARD)]
    terr[2].exit = 'the olive slope'
    P += [hall_in, hall_u, hall_stair, stall_low, stall, stall_b, st_east, st_west, m_ruin] + terr
    E += [Edge('hall_stair', 'hall_u', 'step', (15.0, 2.9)), Edge('hall_stair', 'hall_lane', 'step', (15.0, 5.0))]

    acts = [Act('crate', 'quay_e', 'push the ballast crate along the old cradle to the foot of the upper door (T2)'),
            Act('plank', 'shed2', 'lay the tarred plank across the roofs of the first two sheds (P1)'),
            Act('olive', 'quay_e', "carry the woman's pot to the sunny step by her door (P2)"),
            Act('crew list', 'office_g', 'take the crew list of the Alba from the desk (Q1)'),
            Act('gate', 'quay_w', 'give the crew list to the lock keeper; he opens the gate himself (Q1)', ('crew list',), 'Q1'),
            Act('lintel', 'square', "push a block of the mason's pile under the lintel of the stall stair (Q2)", answers='Q2')]
    island, _blds = made or world.build_world()                               # the church district reads the ways and the tunnel of the built island
    cp, ce = church_platforms(island)
    P += cp; E += ce
    acts += church_acts()
    districts = {H: rect(-31, -47, 58, -8), M: rect(-11, -12, 46, 9), 'church': rect(-70, -14, -22, 16)}
    return Plan(P, E, acts, place_finds(P, island_finds.settle(island_finds.all_finds(), island, _blds)), ('pier', 'B'), districts)


def unary_all(polys):
    from shapely.ops import unary_union
    return unary_union(polys)


PLANNED = ('harbour', 'market', 'church')


def place_finds(P, fs):
    """Each find on the platform that holds its point at its height (the nearest in height among those that hold it, in a moment of the find). `fs`: the table of finds at the
    places of its rows, each at the height of what holds it (finds.settle)."""
    out = []
    for f in fs:
        if f.district not in PLANNED:                                       # the summit and the north lanes are not yet on the paper plan
            continue
        best = None
        for p in P:
            if not p.poly.buffer(0.3).contains(Point(*f.xy)) or not any(m in p.moments or (m == 'B' and p.held) for m in f.moments):
                continue
            dz = abs(p.z_at(*f.xy) - f.z)
            if best is None or dz < best[0]:
                best = (dz, p.id)
        out.append(Spot(f.id, best[1] if best and best[0] < 1.2 else '', f.xy, f.kind, f.desc, f.moments, f.question, f.after))
    return out
