"""The net of ways as data (docs/DESIGN.md 7.3): every street, stair, ramp, path and shore of the island, drawn by hand.

A way is a dict: id, kind, width, its line (points of the plan), the moments it is open in, its name in the game, and how it meets the others:
    zs / ze   the height at its start / end: a number, or ('on', id) = the height of that way where it meets it
    js / je   ways it joins at its start / end (besides the one it is pinned on)
    jx        ways it crosses (a join where the lines cross)
    flat      a level way (a quay, a square, a roof); nocarve: it is not cut into the ground (a deck, a roof, a room); plaza: a square, not a corridor
    landing   a stair's level part (from s to s along it): its climb is spread over the rest
    underground: walked under the rock (the caves to the crypt)
The order of WAYS is the order of carving: a way is pinned only on ways before it.

The town of the plan (prototypes in DESIGN 7.1): the harbour front of Corricella with the sea stair as its axis; the borgo above the market, its lane behind the
market hall; the north lanes of Manarola, houses on the seaward side and dry-stone walls and gardens on the hill side, so that the lighthouse stands over every
lane; the church headland of Terra Murata reached by the mule road; the summit and its road; the shore all round.
"""
import numpy as np
from shapely.geometry import LineString, Point, box

from . import terrain as T, spec
from .spec import QUAY_Z, SQUARE_Z, CHURCH_Z, SHEDROOF_Z

yf = T.quay_face

# The harbour slice keeps the heights it was built and tested on (DESIGN 7.13, 2026-12-12): its lanes and the market ruin's path are held by hints at every way that
# meets them and every 5 m between, solved so that the way passes within 0.12 m of its height on the ground before the relief and within 1 mm at the joins (the arches
# and stairs of the hand-made harbour are built to those heights); every other way follows the ground under its line.
SLICE_HINTS = dict(
    lowlane=[(-13.0, -11.7, 6.406), (-9.6, -10.9, 6.364), (-6.7, -10.4, 6.863), (-4.2, -10.0, 7.61), (-1.2, -9.8, 8.044), (1.2, -9.6, 8.169), (5.7, -9.5, 7.712),
             (10.7, -9.7, 7.456), (15.2, -9.9, 7.629), (20.2, -10.2, 6.895), (24.7, -10.4, 6.933), (29.6, -10.6, 7.072), (34.6, -10.5, 6.718), (38.6, -10.3, 6.156),
             (42.1, -10.0, 5.81)],
    halllane=[(-7.7, -4.3, 11.665), (-3.8, -1.9, 12.784), (0.0, 0.5, 13.737), (3.0, 2.3, 14.083), (6.1, 3.9, 14.85), (10.7, 5.8, 16.301), (15.7, 6.6, 17.39),
              (20.2, 6.7, 16.926), (25.2, 6.2, 15.249), (30.1, 5.4, 13.855), (32.6, 4.9, 13.198), (35.1, 4.6, 12.431), (37.5, 4.2, 12.409)],
    m_ruin=[(0.6, -8.3, 8.117), (-0.1, -4.5, 10.438), (0.3, -0.6, 12.549)],
)

# The north lanes are drawn with their ground (DESIGN 14 The ground step 8, option A, 2026-12-12): each lane runs along a line of equal height of the bowl
# (land.GULLIES), found once on the ground before the ways are carved and kept here as fixed points; the west end of the upper lane stays on the arch lane, the east
# ends where they were. The stairs cross between them at a grade of about 0.5. Hints hold a lane at its level every third point.
NORTH_LEVEL = dict(up=20.3, low=13.8)
NORTH_UP = [(-33.5, 30.0), (-30.0, 34.1), (-28.0, 35.2), (-24.0, 35.6), (-12.0, 32.7), (-10.0, 32.7), (-6.0, 31.5), (-4.0, 31.7), (12.0, 28.2), (20.0, 29.6),
            (22.0, 28.7), (24.0, 22.6)]
NORTH_LOW = [(37.6, 20.0), (35.0, 25.0), (29.0, 35.2), (19.0, 36.7), (9.0, 35.1), (-1.0, 36.8), (-11.0, 37.2), (-21.0, 40.0)]


def lane_hints(pts, level, free=8.0):
    """Hints that hold a north lane at its level: every third point, none within `free` m of either end, where the lane meets another way and rises or falls
    to it (the arch lane comes down to the upper lane at its own grade: a hint 6.5 m from the join left the lane 0.4 m under the ground there)."""
    ends = [np.array(pts[0]), np.array(pts[-1])]
    return [(x, y, NORTH_LEVEL[level]) for x, y in pts[2:-2:3] if min(np.hypot(*(np.array((x, y)) - e)) for e in ends) > free]


# places that are fixed before any way is cut
HALL = box(*spec.hall_bounds())
SQUARE = box(3.5, -9.2, 26.5, -3.4)
CHURCH_SQ = Point(*spec.CHURCH_SQUARE).buffer(spec.CHURCH_SQUARE_R)


def W(id_, kind, w, pts, open_='AB', zs=None, ze=None, name='', **kw):
    """One way as data."""
    d = dict(id=id_, kind=kind, w=w, pts=np.array(pts, float), open=open_, zs=zs, ze=ze, name=name)
    d.update(kw)
    return d


def quay_line(x0, x1, step):
    return [(x, yf(x) + 3.3) for x in np.arange(x0, x1 + 0.01, step)]


def on(wid):
    return ('on', wid)


def ways():
    """The ways of the island, in the order they are carved."""
    px = spec.PIER_X
    h0, h1 = spec.HEAP['x0'], spec.HEAP['x1']
    out = [
        # --- the harbour (Q1): the quay is one level street that the heap cuts in B
        W('quay_w', 'street', 6.0, quay_line(-24, h0, 2.0), 'AB', QUAY_Z, QUAY_Z, 'the west quay', flat=QUAY_Z, plaza=True, je=['heap']),
        W('heap', 'street', 6.0, quay_line(h0, h1, 2.5), 'A', QUAY_Z, QUAY_Z, 'the quay under the heap', flat=QUAY_Z, plaza=True, js=['quay_w'], je=['quay_e']),
        W('quay_e', 'street', 6.0, quay_line(h1, 45, 2.5), 'AB', QUAY_Z, QUAY_Z, 'the quay', flat=QUAY_Z, plaza=True),
        W('pier', 'street', 2.4, [(px, yf(px) - 0.2), (px, yf(px) - spec.PIER_LEN)], 'AB', QUAY_Z, QUAY_Z, 'the pier', flat=QUAY_Z, nocarve=True, js=['quay_e']),
        W('slip', 'ramp', 3.0, [(41.7, yf(41.7) - 0.5), (41.7, yf(41.7) - 2.5)], 'AB', QUAY_Z, QUAY_Z, 'the slipway', flat=QUAY_Z, nocarve=True, js=['quay_e']),
        # --- the market terrace and the squares
        W('square', 'street', 5.0, [(5.0, -6.3), (25.0, -6.3)], 'AB', SQUARE_Z, SQUARE_Z, 'the market square', flat=SQUARE_Z, nocarve=True, plaza=True),
        W('hallin', 'street', 2.6, [(15, -3.4), (15, 0.8)], 'AB', SQUARE_Z, SQUARE_Z, 'into the market hall', flat=SQUARE_Z, nocarve=True, js=['square']),
        W('churchsq', 'street', 5.0, [(-37.5, 4.0), (-28.5, 4.0)], 'AB', CHURCH_Z, CHURCH_Z, 'the church square', flat=CHURCH_Z, nocarve=True, plaza=True),
        W('churchsq_n', 'street', 3.0, [(-33.0, 4.0), (-33.0, 10.8)], 'AB', CHURCH_Z, CHURCH_Z, 'the church square, north side', flat=CHURCH_Z, nocarve=True, plaza=True, js=['churchsq']),
        W('church_in', 'street', 3.0, [(-38.2, 4.0), (-45.0, 4.0)], 'AB', CHURCH_Z, CHURCH_Z, 'the church inside', flat=CHURCH_Z, nocarve=True, js=['churchsq']),
        # --- the warehouse lane over the harbour, and the stairs to it
        W('lowlane', 'street', 3.0, [(x, yf(x) + 16.5 + (0 if x < 36 else (x - 36) * 0.6)) for x in np.arange(-14, 45, 4.0)], 'AB', 6.8, 5.8, 'the warehouse lane',
          hints=SLICE_HINTS['lowlane']),
        W('seastair', 'stair', 5.0, [(15, yf(15) + 5.2), (15, -9.0)], 'AB', QUAY_Z, SQUARE_Z, 'the sea stair', js=['quay_e'], je=['square'], jx=['lowlane']),
        W('passage_w', 'stair', spec.PASSAGE_W['w'], [spec.PASSAGE_W['foot'], spec.PASSAGE_W['top']], 'A', QUAY_Z, on('lowlane'), 'the net-loft passage (its foot is under the heap in B)', js=['heap']),
        W('eaststair', 'stair', 2.6, [(42.0, -22.4), (42.0, -10.0)], 'AB', QUAY_Z, on('lowlane'), 'the east stair', js=['quay_e']),
        W('shedroof', 'street', 4.0, [(34.4, -16.5), (37.5, -16.4)], 'AB', SHEDROOF_Z, SHEDROOF_Z, 'the roofs of the boat sheds', flat=SHEDROOF_Z, nocarve=True),
        W('rooflink', 'stair', 1.8, [(35.5, -11.4), (35.5, -15.5)], 'AB', on('lowlane'), SHEDROOF_Z, 'the little stair down to the shed roofs', je=['shedroof']),
        # --- the borgo: the hall lane behind the market hall, and the stairs up to it
        W('halllane', 'street', 2.6, [(-9.5, -5.0), (-3.0, -1.6), (3.5, 1.2), (7.5, 5.2), (12.0, 7.0), (20.0, 7.2), (27.0, 5.6), (32.0, 3.8), (37.5, 5.0)],
          'AB', None, None, 'the hall lane, behind the market hall', hints=SLICE_HINTS['halllane']),
        W('st_west', 'stair', 2.0, [(-4.0, -10.0), (-7.9, -3.9)], 'AB', on('lowlane'), on('halllane'), 'the west steps'),
        W('st_east', 'stair', 2.2, [(34.5, -10.6), (35.0, 4.2)], 'AB', on('lowlane'), on('halllane'), 'the steps of the sheds'),
        W('stallstair', 'stair', 2.6, spec.STALLSTAIR, 'A', SQUARE_Z, on('halllane'), 'the stall stair (buried in B until Q2)', js=['square'],
          landing=spec.STALL['landing']),
        W('m_ruin', 'path', 2.2, [(1.0, -9.2), (0.5, -7.0), (-0.9, -5.2), (0.7, -3.3), (0.1, -1.4), (0.2, 0.4)], 'B', on('lowlane'), on('halllane'),
          'the fallen house of the market (it stands in A across its way)', hints=SLICE_HINTS['m_ruin']),
        W('muleroad', 'ramp', 2.8, [(-14, -10.5), (-22, -11.6), (-30, -12.0), (-36.5, -10.2), (-39.2, -6.6), (-35.8, -4.7), (-29.0, -4.9), (-22, -2.0)], 'AB', on('lowlane'), 20.8, 'the mule road'),
        W('churchroad', 'street', 3.0, [(-22, -2.0), (-19.5, 1.0), (-20.5, 4.5), (-23.5, 6.5), (-25.9, 4.6)], 'AB', on('muleroad'), CHURCH_Z, 'the church road', je=['churchsq']),
        # --- the summit (DESIGN 14 The ground step 8): the road one bend round the east of the raised summit, on the skeleton; the keeper's path leaves its east leg and runs down outside it to the cottage
        W('lighthouseroad', 'ramp', 2.6, [(6.0, 4.6), (-3, 6.5), (-11, 11), (-12, 18), (-6, 23), (2, 23.5), (8.5, 19.5), (7.0, 16.5), (spec.LIGHTHOUSE_DOOR[0] + 1.6, 14.2), spec.LIGHTHOUSE_DOOR], 'AB', on('halllane'), spec.LIGHT['floor'], 'the lighthouse road'),
        W('keeperpath', 'stair', 2.0, [(9.0, 18.0), (9.6, 14.5), (8.0, 12.2), (5.5, 11.6)], 'AB', on('lighthouseroad'), spec.COTTAGE_PAD, "the keeper's path to the cottage"),
        # --- the olive terraces and the north lanes: houses on the seaward side, gardens and walls on the hill side
        W('olive', 'path', 1.8, [(38.0, 5.0), (44, 8.5), (47, 14), (43, 18), (37.6, 20.0)], 'AB', on('halllane'), None, 'the olive terraces'),
        W('masonwall', 'stair', 2.0, [(46.0, 12.0), (51.0, 12.5)], 'AB', on('olive'), 6.7, "the mason's wall"),       # its end held: the ground there fell 1.5 m with the relief
        W('northlow', 'street', 2.6, NORTH_LOW, 'AB', on('olive'), None, 'the lower north lane', hints=lane_hints(NORTH_LOW, 'low')),
        W('northup', 'street', 2.6, NORTH_UP, 'AB', None, None, 'the upper north lane', hints=lane_hints(NORTH_UP, 'up')),
        W('st_lanes_e', 'stair', 2.0, [(27.0, 35.45), (17.0, 33.0), (16.0, 28.9)], 'AB', on('northlow'), on('northup'), 'the steps of the well'),
        W('st_lanes_w', 'stair', 2.0, [(1.4, 36.4), (11.9, 28.2)], 'AB', on('northlow'), on('northup'), 'the steps to the lighthouse'),
        W('fallenhouse', 'path', 2.2, [(-21.0, 40.0), (-25.5, 41.6), (-28.6, 38.8), (-27.5, 35.5)], 'B', on('northlow'), on('northup'), 'the fallen house (it stands in A)'),
        W('keeperstair', 'stair', 1.8, [(-9.2, 32.5), (-14, 27), (-12.4, 22.6), (-10.9, 20.6)], 'A', on('northup'), on('lighthouseroad'), "the keeper's timber stair (rotted in B)"),
        W('cliffpath_n', 'stair', 2.0, [(10.4, 35.3), (15.5, 41.5), (16.5, 45.5), (11.0, 48.5), (4.2, 49.5)], 'AB', on('northlow'), 2.0, 'the cliff path to the north landing'),
        # --- the church headland
        W('cemetery', 'street', 2.2, [(-33.0, 10.8), (-33.4, 13.2), (-38.0, 14.4), (-47, 13.8), (-56, 11.5), (-57.5, 5.5), (-55, 1.5)], 'AB', CHURCH_Z, None, 'the cemetery garden path', js=['churchsq_n']),
        W('bellstair', 'stair', spec.BELLSTAIR['w'], [(spec.BELLSTAIR['x'], spec.BELLSTAIR['y0']), (spec.BELLSTAIR['x'], spec.BELLSTAIR['landing'][1] - 0.4)], 'AB', on('cemetery'), spec.BELLSTAIR['floor'],
          'the bell stair: down from the cemetery path to the cellar under the mound'),
        W('cliffstair_w', 'stair', 2.4, [(-55, 1.5), (-61, 0.5), (-58, -3), (-63, -5.5), (-57.5, -8.5), (-62.5, -11.4), (-64.0, -9.7)], 'AB', on('cemetery'), 1.9, 'the cliff stair to the sea caves'),
        # the way under the headland (underground, parts/underground.py): a ramp from the cave mouth into the rock, a stair that climbs through it to the crypt, a dead end
        W('caveramp', 'stair', 2.4, [(-64.0, -9.7), (-64.0, -5.5), (-57.0, -3.0)], 'B', 1.9, 3.9, 'the cave under the cliff (the high tide of A covers its mouth)', underground=True, js=['cliffstair_w']),
        W('cavestair', 'stair', 2.4, [(-57.0, -3.0), (-44.0, -3.0), (-44.0, 6.5)], 'B', 3.9, spec.CRYPT_Z, 'the cave stair to the crypt', underground=True, js=['caveramp']),
        W('crypt', 'street', 2.6, [(-44.0, 7.0), (-44.0, 9.6)], 'B', spec.CRYPT_Z, spec.CRYPT_Z, 'the crypt', flat=spec.CRYPT_Z, nocarve=True, underground=True, js=['cavestair']),
        W('upperarch_s', 'street', 2.4, [(-33.4, 13.2), (-33.5, 17), (-34, 22)], 'B', on('cemetery'), None, 'the arch lane, south half (nets in A)'),
        W('upperarch_n', 'street', 2.4, [(-34, 22), (-34.5, 26), (-33.5, 30)], 'A', on('upperarch_s'), on('northup'), 'the arch lane, north half (a fallen house in B)'),
        # --- the shore
        W('eastshore', 'shore', 1.6, [(45.0, yf(45.0) + 3.3), (50, -26.5), (54, -22.0), (55, -17.0), (52.5, -11.5), (52.5, -5.5), (50.5, -0.5), (47, 4.0), (44, 8.5)], 'B', QUAY_Z, on('olive'),
          'the rocks of the east cove (under the tide in A)', js=['quay_e']),
    ]
    return out


KEEP_OUT_BUT = {'hall': ('hallin',), 'crag': ('lighthouseroad',), 'church': ('church_in', 'cavestair'), 'cottage': ()}


def keep_out():
    """What no way may run through but its own (KEEP_OUT_BUT): the market hall, the crag of the lighthouse, the church, the keeper's cottage."""
    def rect(h):
        return box(h['c'][0] - h['w'] / 2, h['c'][1] - h['d'] / 2, h['c'][0] + h['w'] / 2, h['c'][1] + h['d'] / 2)
    return {'hall': HALL.buffer(1.0), 'crag': Point(*spec.LIGHTHOUSE).buffer(spec.LIGHTHOUSE_CRAG_R), 'church': rect(spec.CHURCH), 'cottage': rect(spec.COTTAGE)}


def crossings(ws):
    """Pairs of ways whose lines cross without a declared join: a fault of the plan (two ways at different heights cross only as a bridge, and there are none)."""
    declared = set()
    for w in ws:
        for k in ('js', 'je', 'jx'):
            for o in w.get(k, []):
                declared |= {(w['id'], o), (o, w['id'])}
        for k in ('zs', 'ze'):
            if isinstance(w.get(k), tuple):
                declared |= {(w['id'], w[k][1]), (w[k][1], w['id'])}
    lines = {w['id']: LineString(w['p']) for w in ws if not w.get('underground')}
    ids = list(lines)
    out = []
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if (a, b) not in declared and lines[a].crosses(lines[b]):
                out.append((a, b))
    return out
