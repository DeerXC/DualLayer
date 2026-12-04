"""The harbour and the market as platforms (the proposal of map v5, docs/DESIGN.md 14): the first slice of the island, drawn on paper.

The numbers of the first question are those of the game (tools/map/island/spec.py): the quay at 1 m on its curve, the pier at x 9.2, the heap from x -10 to -5, the
office from x -3 to 6.2 with its upper sill 2.8 m over the quay, the stone of 1.2 m, the shed roofs at 5.3 m, the square at 8.3 m. What is new is the second street over the
first: roofs that are walked, a room of each house that is a way, a mole round the basin, terraces that are climbed, and a way of one moment in every corner.

Prototypes: Procida and Corricella (the quay of tall houses, the roofs over it, the steps between them), Manarola (the terraces), Kakariko and Hateno of Zelda (a small
place in which every corner gives something), Outer Wilds (every place has something to read).
"""
import numpy as np

from shapely.geometry import Point

from .model import Act, Edge, Find, Plan, Platform, band, rect, strip


def yf(x):
    """y of the front edge of the quay at x (tools/map/island/terrain.py quay_face)."""
    return -26.0 - 0.0035 * (x - 11.0) ** 2


def lane_z(x):
    """Height of the warehouse lane at x (the lane climbs to the sea stair and falls to the east stair)."""
    return float(np.interp(x, [-14, 15, 36, 44], [6.8, 7.5, 6.2, 5.8]))


QUAY = 1.0
SQUARE = 8.3
SHEDS = 5.3
LANE_W = 3.0

HALL_LANE = ([(-9.5, -5.0), (-3, -1.6), (3.5, 1.2), (7.5, 5.2), (12, 7), (20, 7.2), (27, 5.6), (32, 3.8), (37.5, 5.0)],
             [11.3, 11.6, 12.1, 13.6, 15.2, 16.0, 14.9, 13.6, 12.6])
MOLE = [(-27.0, -39.0), (-20, -42.5), (-8, -44.5), (6, -45.0), (20, -44.5), (34, -42.0), (44, -38.0), (50, -33.5), (52.5, -29.0)]
ROCKS = ([(45.6, -27.6), (50, -26.8), (53.5, -22.5), (54.5, -17), (52.5, -11.5), (52.0, -5.5), (48.5, -2.5), (45.0, -1.0)],
         [1.0, 1.3, 2.0, 3.5, 5.5, 8.0, 10.0, 11.1])


def lane_axis(x0, x1, d, step=2.0):
    xs = np.append(np.arange(x0, x1, step), x1)
    return [(float(x), yf(x) + d) for x in xs], [lane_z(x) for x in xs]


def stair_between(pid, district, p0, p1, w, low, high, name, moments='AB', after='', kind='stair'):
    """A stair from platform `low` to platform `high`: its band is cut by both, so it starts and ends at their edges, at their heights there."""
    s = strip([p0, p1], w + 0.0).difference(low.poly).difference(high.poly)
    s = max(getattr(s, 'geoms', [s]), key=lambda g: g.area)
    axis = np.array([p0, p1], float); u = (axis[1] - axis[0]) / np.linalg.norm(axis[1] - axis[0])
    ts = [float(np.dot(np.array(c) - axis[0], u)) for c in s.exterior.coords]
    a = axis[0] + u * min(ts); b = axis[0] + u * max(ts)
    za = low.z_at(*a); zb = high.z_at(*b)
    return Platform(pid, s, ([tuple(a), tuple(b)], [za, zb]), district, kind, moments, name, after=after)


def garden_gate(st, t):
    """A step from a stair into a terrace beside it, where the stair is at the height of the terrace (elsewhere the two are parted by a wall)."""
    (p0, p1), zs = st.z
    best = None
    for f in np.linspace(0.0, 1.0, 201):
        x, y = p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f
        z = zs[0] + (zs[1] - zs[0]) * f
        if t.poly.distance(st.poly) < 0.5 and abs(z - t.z) < (best[0] if best else 9):
            q = t.poly.boundary.interpolate(t.poly.boundary.project(Point(x, y)))
            if q.distance(Point(x, y)) < 3.0:
                best = (abs(z - t.z), (round(q.x, 2), round(q.y, 2)))
    return Edge(st.id, t.id, 'step', best[1], name='a gate into the ' + t.name.split(', ')[-1])


def build():
    """The plan of the slice."""
    P, E = [], []
    H, M = 'harbour', 'market'

    # --- the market terrace first: the lanes are cut by it
    square = Platform('square', rect(3.5, -9.2, 26.5, -3.4), SQUARE, M, 'street', name='the market square')
    hall_lane = Platform('hall_lane', strip(HALL_LANE[0], 2.6), (HALL_LANE[0], HALL_LANE[1]), M, 'street', name='the hall lane', exit='the borgo and the olive slope')
    sea_stair = Platform('sea_stair', rect(12.5, -21.4, 17.5, -9.2), ([(15, -21.4), (15, -9.2)], [QUAY, SQUARE]), H, 'stair', name='the sea stair')
    passage = Platform('passage', rect(-9.5, -22.0, -7.1, yf(-8.3) + 15.0), ([(-8.3, -22.0), (-8.3, yf(-8.3) + 15.0)], [QUAY, lane_z(-8.3)]), H, 'stair', 'A',
                       'the net-loft passage (its foot is under the heap in B)')
    ax, az = lane_axis(-14, 44, 16.5)
    lane = Platform('lane', strip(ax, LANE_W).difference(square.poly).difference(sea_stair.poly), (ax, az), H, 'street',
                    name='the warehouse lane', exit='the mule road')
    passage.poly = passage.poly.difference(lane.poly)          # its head stops at the edge of the lane
    P += [square, hall_lane, sea_stair, passage, lane]

    # --- the quay, cut by the heap, the stairs that start on it
    quay_w = Platform('quay_w', band(yf, -24, -10, 0, 6.7), QUAY, H, 'street', name='the west quay')
    heap = Platform('heap', band(yf, -10, -5, 0, 6.7).difference(passage.poly), QUAY, H, 'street', 'A', 'the quay under the heap (a heap of wreck 3 m high in B)')
    quay_e = Platform('quay_e', band(yf, -5, 45.5, 0, 6.7).difference(sea_stair.poly), QUAY, H, 'street', name='the quay')
    pier = Platform('pier', rect(8.0, -36.4, 10.4, yf(9.2)), QUAY, H, 'deck', name='the pier')
    pier_end = Platform('pier_end', rect(8.0, -41.0, 10.4, -36.4), QUAY, H, 'deck', 'A', 'the end of the pier (gone in B; held by the lantern)',
                        held='lantern at the pier end')
    raft = Platform('raft', rect(7.7, -43.3, 10.7, -41.0), 1.2, H, 'deck', 'A', "the fair's boats rafted up at the pier end")
    mole = Platform('mole', strip(MOLE, 3.0), 2.3, H, 'street', name='the mole round the basin')
    slip = Platform('slip', band(yf, 40.0, 43.4, -3.0, 0.0), ([(41.7, yf(41.7)), (41.7, yf(41.7) - 3.0)], [QUAY, 0.0]), H, 'ramp', name='the slipway')
    rocks = Platform('rocks', strip(ROCKS[0], 1.6), ROCKS, H, 'rock', 'B', 'the rocks of the east cove (under the high tide in A)')
    hut = Platform('hut', rect(-29.5, -25.2, -24.5, -20.8), 1.6, H, 'room', name="the lock keeper's hut")
    alba = Platform('alba', band(yf, -23.5, -13.5, -3.7, -0.1), 1.2, H, 'deck', 'B', "the Alba's deck at her berth", after='gate')
    P += [quay_w, heap, quay_e, pier, pier_end, raft, mole, slip, rocks, hut, alba]
    E += [Edge('quay_w', 'hut', 'stair', (-24.3, -23.0), name='two steps into the hut'),
          Edge('heap', 'passage', 'step', (-8.3, -21.6), 'A')]

    # --- the harbour office (T2, Q1): the ground floor is open in A (the desk) and blocked by a fallen beam in B; the upper room is shuttered in A, so in B it is
    # reached only from the stone (a way into it in A would let a switch inside it skip T2: tests/test_plan.py)
    office_g = Platform('office_g', rect(-2.6, -19.2, 5.8, -11.5), QUAY, H, 'room', name='the harbour office, ground floor')
    office_u = Platform('office_u', rect(-2.6, -19.2, 5.8, -11.5), 3.8, H, 'room', name='the harbour office, upper room')
    stone = Platform('stone', rect(1.9, -20.85, 3.1, -19.65), 2.2, H, 'block', name='the crate of A, the stone of B, under the upper door', after='crate')
    P += [office_g, office_u, stone]
    E += [Edge('quay_e', 'office_g', 'door', (-1.7, -19.4), 'A', name='the door (a fallen beam across it in B)'),
          Edge('office_u', 'quay_e', 'drop', (2.8, -19.4), 'B', name='out of the upper door (shuttered in A)'),
          Edge('quay_e', 'stone', 'climb', (2.5, -20.25), after='crate'),
          Edge('stone', 'office_u', 'climb', (2.5, -19.55), after='crate', name='over the sill, 1.6 m')]

    # --- the roofs over the quay: the second street
    roof_n = Platform('roof_n', band(yf, -6.6, -3.3, 12.0, 15.0), 7.3, H, 'roof', name='the roof terrace of the corner house')
    roof_s = Platform('roof_s', band(yf, -6.6, -3.3, 6.7, 12.0), 7.3, H, 'roof', 'A', 'its seaward half (fallen into the house in B)')
    ruin = Platform('ruin', band(yf, -6.4, -3.5, 6.7, 12.0), ([(-3.8, yf(-3.8) + 6.8), (-6.1, yf(-6.1) + 11.9)], [QUAY, 4.3]), H, 'rubble', 'B',
                    'the corner house in B: its roof fell in, the rubble a ramp to the first floor')
    floor1 = Platform('floor1', band(yf, -6.4, -3.5, 12.0, 14.8), 4.3, H, 'room', 'B', 'the first floor of the corner house, open to the sky')
    roof_18 = Platform('roof_18', band(yf, 18.2, 22.6, 6.7, 15.0), 7.25, H, 'roof', name='the roof terrace beside the sea stair')
    sheds = Platform('sheds', band(yf, 23.0, 36.2, 6.7, 13.7).difference(band(yf, 23.3, 27.7, 10.2, 13.4)), SHEDS, H, 'roof', name='the roofs of the boat sheds')
    loft = Platform('loft', band(yf, 23.3, 27.7, 10.2, 13.4), SHEDS, H, 'room', name='the net loft on the first shed')
    shed_e = Platform('shed_e', band(yf, 36.2, 38.6, 6.7, 13.7), SHEDS, H, 'roof', 'A', 'the roof of the east shed (fallen in B)')
    shed_ruin = Platform('shed_ruin', band(yf, 36.2, 38.6, 6.7, 13.7), ([(37.4, yf(37.4) + 6.7), (37.4, yf(37.4) + 13.7)], [QUAY, SHEDS]), H, 'rubble', 'B',
                         'the east shed in B: its roof is a ramp from the quay')
    east_stair = stair_between('east_stair', H, (41.0, -25.0), (41.0, -11.0), 2.6, quay_e, lane, 'the east stair')
    P += [roof_n, roof_s, ruin, floor1, roof_18, sheds, loft, shed_e, shed_ruin, east_stair]
    E += [Edge('floor1', 'roof_n', 'stair', (-4.0, yf(-4.0) + 13.9), 'B', name='the stone stair of the house, which stood'),
          Edge('quay_e', 'sheds', 'ladder', (25.5, yf(25.5) + 6.7), 'A', name="the fisherman's ladder (pale timber: rotted in B)"),
          Edge('lane', 'sheds', 'stair', (30.0, yf(30.0) + 14.3), name='the little stair down to the shed roofs'),
          Edge('sheds', 'shed_ruin', 'step', (36.2, yf(36.2) + 13.4), 'B', name='where the fallen roof meets the roof that stands (a parapet elsewhere)')]

    # --- the market: the hall and its loggia, the stall stair (Q2), the steps, the fallen house of B, the orchard terraces that are climbed
    hall_in = Platform('hall_in', rect(13.3, -3.4, 16.7, 0.8), SQUARE, M, 'room', name='into the market hall')
    hall_u = Platform('hall_u', rect(8.4, -3.0, 21.6, 2.4), 14.8, M, 'room', name='the upper hall and its loggia over the square')
    stall = stair_between('stall', M, (27.9, -6.5), (29.6, 4.6), 2.6, square, hall_lane, 'the stall stair (buried in B)', 'A')
    stall_b = Platform('stall_b', stall.poly, stall.z, M, 'stair', 'B', 'the stall stair in B, once its lintel stands', after='lintel')
    st_east = stair_between('st_east', M, (34.0, -11.5), (34.6, 4.5), 2.0, lane, hall_lane, 'the orchard stair')
    st_west = stair_between('st_west', M, (-12.2, -10.6), (-4.9, -3.4), 2.0, lane, hall_lane, 'the west steps')
    m_ruin = rect(-1.5, -9.0, 1.5, -0.8).difference(lane.poly).difference(hall_lane.poly)
    m_ruin = Platform('m_ruin', m_ruin, ([(0.0, -8.4), (0.0, -2.2)], [lane_z(0.0), 10.4]), M, 'rubble', 'B', 'the fallen house of the market: its rubble climbs to the hall lane')
    t1 = Platform('t1', band(yf, 35.6, 44.0, 18.0, 22.0), 7.7, M, 'terrace', name='the orchard, lowest terrace')
    t2 = Platform('t2', band(yf, 35.6, 44.0, 22.0, 26.5), 9.4, M, 'terrace', name='the orchard, middle terrace')
    t3 = Platform('t3', band(yf, 35.6, 44.0, 26.5, 32.0), 11.1, M, 'terrace', name='the orchard, top terrace', exit='the olive slope')
    P += [hall_in, hall_u, stall, stall_b, st_east, st_west, m_ruin, t1, t2, t3]
    E += [Edge('hall_lane', 'hall_u', 'stair', (15.0, 4.2), name='the outside stair to the upper door')]
    E += [garden_gate(st_east, t) for t in (t1, t2, t3)]          # the orchard stair meets each terrace at a gate; elsewhere a wall

    acts = [Act('crate', 'quay_e', 'push the ballast crate along the old cradle to the foot of the upper door (T2)'),
            Act('crew list', 'office_g', 'take the crew list of the Alba from the desk (Q1)'),
            Act('gate', 'quay_w', 'give the crew list to the lock keeper; he opens the gate himself (Q1)', ('crew list',), 'Q1'),
            Act('lintel', 'square', "push a block of the mason's pile under the lintel of the stall stair (Q2)", answers='Q2'),
            Act('seed', 'quay_e', 'give the olive seed a pot of earth in the sun (a favour)')]
    finds = harbour_finds() + market_finds()
    districts = {H: rect(-31, -47, 56, -8), M: rect(-11, -12, 46, 9)}
    return Plan(P, E, acts, finds, ('pier', 'B'), districts)


def harbour_finds():
    F = []

    def f(*a, **k):
        F.append(Find(*a, **k))
    f('first frame', 'pier', (9.2, -34.5), 'view', 'the first frame: the town, the heap, the sea stair, the dark lighthouse and the bell tower')
    f('the heap', 'quay_e', (-4.0, -23.0), 'way', 'the heap of wreck across the quay in B: Tab (T1)', 'B')
    f('the fair on the quay', 'quay_e', (0.0, -23.0), 'story', 'the last hour of the fair: stalls packed, children, the first fair lights', 'A')
    f('carving', 'pier_end', (9.2, -40.6), 'clue', 'carved on the last bollard: 父さんには内緒 ミラ (in B, read inside the circle)', question='Q1')
    f('the raft', 'raft', (9.2, -42.2), 'story', "the fair's boats rafted to the mole; a fisherman mending a net", 'A')
    f('the town from the mole', 'mole', (20.0, -44.5), 'view', 'the whole town from the mole: harbour, market, lanes, bell tower, lighthouse')
    f('name board', 'mole', (-22.0, -41.6), 'clue', "the Alba's name board, thrown onto the mole by the sea", 'B', 'Q1')
    f('the mast', 'mole', (-25.5, -40.2), 'landmark', 'the mast of the Alba, close, outside the gate', 'B')
    f('mole lanterns', 'mole', (-9.0, -44.3), 'story', "A: the fair's paper lanterns along the mole; B: gulls nesting in the parapet")
    f('mole lamp', 'mole', (33.0, -42.2), 'story', 'the harbour lamp half way along the mole: lit in A, its glass broken in B')
    f('mole east', 'mole', (46.5, -36.5), 'story', 'A: a boy fishing off the mole; B: his line still tied to a ring')
    f('lock keeper', 'quay_w', (-22.0, -26.8), 'person', 'the lock keeper at his winch: 上からの命令だ', 'A', 'Q1')
    f('gate', 'quay_w', (-23.0, -28.5), 'landmark', 'the sea gate: shut in A, rusted in B')
    f('waiting boats', 'quay_w', (-16.0, -27.5), 'story', "A: the fair's boats waiting inside the shut gate; B: their rings, empty")
    f('diary', 'hut', (-25.5, -23.0), 'clue', "the lock keeper's diary, last page", 'B', 'Q1')
    f('supper', 'hut', (-28.0, -22.0), 'story', "the lock keeper's supper on the table, Mira's chair", 'A')
    f('crate', 'quay_e', (7.4, -20.3), 'act', 'the ballast crate at the head of the old cradle (T2)', 'A')
    f('the stone', 'stone', (2.5, -20.25), 'way', 'the stone of the crate under the upper door', 'B', after='crate')
    f('crew list', 'office_g', (0.4, -17.0), 'clue', 'the crew list of the Alba on the desk (take it)', 'A', 'Q1')
    f('office copy', 'office_u', (3.8, -16.6), 'clue', 'the office copy of the crew list, kept dry under the roof', 'B', 'Q1')
    f('order book', 'office_u', (0.0, -15.0), 'story', "the harbourmaster's order book: 日没後閘門閉鎖")
    f('roof garden', 'roof_n', (-5.0, -13.4), 'story', 'A: pots of basil and a washing line; B: a garden dug in the roof by the people who stayed')
    f('supper under the tide line', 'floor1', (-5.0, -13.5), 'story', 'a table set for supper under the tide line', 'B')
    f('the corner house', 'ruin', (-4.8, -18.0), 'way', 'the corner house fell in: its rubble climbs to the first floor', 'B')
    f('roof by the stair', 'roof_18', (20.4, -13.0), 'view', 'the sea stair from above, the market terrace and the hall clock')
    f('empty hook', 'loft', (25.5, -15.0), 'reward', "Mira's empty hook beside her father's; her boots and bag gone", 'A', 'Q1')
    f('rusted hooks', 'loft', (26.5, -14.2), 'story', 'the rusted hooks of the net loft, the nets long gone', 'B')
    f('shed roofs', 'sheds', (32.0, -19.5), 'view', 'the whole harbour from the shed roofs (overlook 2)')
    f('what lasts', 'sheds', (34.0, -17.0), 'story', 'a coil of tarred rope (it lasts) beside a pale stub (rotted)')
    f('ladder stubs', 'quay_e', (25.5, -21.5), 'mark', "the pale stubs of the fisherman's ladder", 'B')
    f('seed', 'quay_e', (30.5, -24.5), 'favour', 'the woman with an olive seed and a pot of earth', 'A')
    f('olive by her door', 'quay_e', (30.5, -22.0), 'story', 'an old olive by her lit door', 'B', after='seed')
    f('slipway', 'slip', (41.7, -30.5), 'story', "the old cradle; A: the fair's crates; B: the rails into the water")
    f('crane', 'quay_e', (38.4, -27.5), 'landmark', 'the crane of the slipway')
    f('east shed', 'shed_ruin', (37.4, -25.0), 'way', 'the east shed fell in: its roof is a ramp', 'B')
    f('tide pools', 'rocks', (53.5, -22.5), 'story', 'tide pools, driftwood and the ribs of a boat', 'B')
    f('the east side', 'rocks', (52.0, -7.0), 'view', "the east side of the island and the mainland's lighthouse", 'B')
    f('nets', 'lane', (-10.0, -10.9), 'story', "nets hung across the lane (A); the rusted hooks and the tide line (B)")
    f('chalk 1', 'lane', (5.0, -10.2), 'mark', "the child's chalk mark (faded in B)", question='Q4')
    f('the passage', 'heap', (-8.3, -24.0), 'way', 'the net-loft passage up to the lane', 'A')
    f('lit window', 'lane', (24.0, -10.1), 'story', 'a lit window: the net mender still lives here', 'B')
    f('warehouse doors', 'lane', (40.0, -12.4), 'story', 'A: barrels of the fair; B: the doors burst by the sea, salt on the stone')
    f('mule trough', 'lane', (-13.0, -11.0), 'story', 'a trough and a ring for the mules: the mule road begins')
    f('piles', 'pier', (9.2, -30.0), 'mark', 'black piles stand, pale ones are stubs (what lasts)', 'B')
    f("the Alba's log", 'alba', (-18.5, -31.0), 'reward', "the Alba's log: no light on the island", 'B', 'Q4', after='gate')
    f('east stair', 'quay_e', (41.0, -24.0), 'story', 'the lamps of the quay at the foot of the east stair; a cat')
    return F


def market_finds():
    F = []

    def f(*a, **k):
        F.append(Find(*a, **k))
    f('stair head', 'square', (15.0, -8.6), 'view', 'the harbour and the sea through the gap of the stair, the lighthouse above (overlook 1)')
    f('stalls', 'square', (7.0, -6.0), 'story', 'stalls being packed; music from the square fading', 'A')
    f('keeper searching', 'square', (11.0, -5.0), 'person', 'the lighthouse keeper: うちの子を見なかったか', 'A', 'Q4')
    f('mason', 'square', (25.5, -6.0), 'person', 'the mason at the stall stair: ひびが入っててな', 'A', 'Q2')
    f('stone pile', 'square', (24.5, -8.3), 'act', "the mason's stone pile", 'A', 'Q2')
    f('apples', 'square', (21.0, -8.5), 'act', "a crate of the fair's apples (the first plan of Q2)", 'A', 'Q2')
    f('prop stub', 'square', (26.0, -4.2), 'clue', 'the rotted stub of the timber prop under the fallen lintel', 'B', 'Q2')
    f('buried stair', 'square', (26.2, -5.5), 'landmark', 'the stall stair filled to its vault (the picture of Q2)', 'B')
    f('bunting', 'square', (15.0, -6.8), 'story', 'A: bunting across the square; B: its hooks in the walls')
    f('hall arch', 'hall_in', (15.0, -3.0), 'clue', 'the arch of the market hall: its lintel on a stone pier, standing', 'B', 'Q2')
    f('ledgers', 'hall_in', (15.0, 0.0), 'story', 'the market ledgers on the counter')
    f('loggia', 'hall_u', (15.0, -2.6), 'view', 'the loggia: the square, the harbour and the buried stair across it (the reveal of Q2)')
    f("the fair's accounts", 'hall_u', (10.0, 1.0), 'story', "the fair committee's table and its accounts", 'A')
    f('hall clock', 'hall_u', (19.0, 1.5), 'landmark', 'the clock of the hall')
    f('into the borgo', 'hall_lane', (-8.5, -4.6), 'story', 'the hall lane runs on into the borgo; a shrine in the wall')
    f('over the hall roof', 'hall_lane', (16.0, 7.1), 'view', 'over the hall roof: the harbour; behind, the lighthouse on its crag')
    f('lemon tree', 'hall_lane', (30.0, 4.6), 'story', 'A: music from the square below; B: a lemon tree grown through a roof')
    f('chalk 2', 'hall_lane', (24.0, 6.4), 'mark', "the child's chalk mark", question='Q4')
    f("pickers' ladders", 't1', (40.0, -9.0), 'story', "olive pickers' ladders and baskets (A); wild grass (B)")
    f("mason's wall", 't2', (40.0, -4.8), 'reward', "the mason's stone garden wall, standing, his mark on its cap", 'B', 'Q2')
    f('orchard top', 't3', (40.0, 0.0), 'view', 'the orchard top: the east cove and the sea')
    f('shop sign', 'm_ruin', (0.0, -5.0), 'story', "a shop sign in the rubble of the market's fallen house", 'B')
    f('niche', 'st_west', (-8.5, -6.9), 'story', 'a niche with a candle half way up the west steps')
    f('orchard gate', 'st_east', (34.0, -3.0), 'story', 'a gate into the orchard; A: open, B: off its hinges')
    f('stall stair', 'stall', (28.6, -1.0), 'way', 'the covered stall stair, its prop under the lintel', 'A', 'Q2')
    return F
