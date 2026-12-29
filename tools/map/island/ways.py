"""The net of ways as data (docs/DESIGN.md 7.3): every street, stair, ramp, path and shore of the island, drawn by hand.

A way is a dict: id, kind, width, its line (points of the plan), its name in the game, and how it meets the others:
    zs / ze   the height at its start / end: a number, or ('on', id) = the height of that way where it meets it
    js / je   ways it joins at its start / end (besides the one it is pinned on)
    jx        ways it crosses (a join where the lines cross)
    heights   the heights it passes, (x, y, z) from its start to its end, an even grade between two of them; the first and the last hold unless zs / ze do
    flat      a level way (a quay, a square, a roof); nocarve: it is not cut into the ground (a deck, a roof, a room); plaza: a square, not a corridor
    landing   a stair's level part (from s to s along it): its climb is spread over the rest
    turns     True: a stair has a landing at each of its sharp turns too, as long as its two flights overlap there (carve.turn_landings)
    aloft     a stair on a solid of its own, over ground that is not its own (a rock, another way): that ground is neither cut nor painted for it, and its treads are its solid's
    closed    a way that the island does not walk: a house or a net stands across it (edges.BLOCK); its ground is cut as a way's and it is no way of the
              net, of the town file's streets or of the map
    states    the prop states the way is open in (a mask of tools/map/dlt.py, `states(w)`): all four when it names none
The order of WAYS is the order of carving: a way is pinned only on ways before it.

The town of the plan (after real harbour towns, stylised: DESIGN 6.9): the harbour front of Corricella with the sea stair as its axis; the borgo above the market, its lane behind the
market hall; the north lanes of Manarola, houses on the seaward side and dry-stone walls and gardens on the hill side, so that the lighthouse stands over every
lane; the church headland of Terra Murata reached by the mule road; the summit and its road; the shore all round.
"""
import numpy as np
from shapely.geometry import LineString, Point, box

import dlt

from . import land as L, terrain as T, spec
from .solids import beacon
from .spec import QUAY_Z, SQUARE_Z, CHURCH_Z, SHEDROOF_Z

yf = T.quay_face

# The harbour slice keeps the heights it was built and tested on (DESIGN 7.13, 2026-12-12): its lanes and the market ruin's path are held by hints at every way that
# meets them and every 5 m between, solved so that the way passes within 0.12 m of its height on the ground before the relief and within 1 mm at the joins (the arches
# and stairs of the hand-made harbour are built to those heights); every other way follows the ground under its line.
SLICE_HINTS = dict(
    lowlane=[(-13.0, -10.9, 6.591), (-11.2, -10.4, 6.77), (-8.6, -10.1, 6.18), (-6.7, -9.9, 6.698), (-4.2, -10.0, 7.61), (-1.2, -9.8, 8.044), (1.2, -9.6, 8.169), (5.7, -9.5, 7.712),
             (10.7, -9.7, 7.456), (15.2, -9.9, 7.629), (20.2, -10.2, 6.895), (24.7, -10.4, 6.933), (29.6, -10.6, 7.072), (34.6, -10.5, 6.718), (38.6, -10.3, 6.156),
             (42.1, -10.0, 5.81)],
    m_ruin=[(0.6, -8.3, 8.117), (-0.1, -4.5, 10.438), (0.3, -0.6, 12.549)],
)

# places that are fixed before any way is cut
HALL = box(*spec.hall_bounds())
SQUARE = box(3.5, -9.2, 26.5, -3.4)
CHURCH_SQ = Point(*spec.CHURCH_SQUARE).buffer(spec.CHURCH_SQUARE_R)


def W(id_, kind, w, pts, zs=None, ze=None, name='', **kw):
    """One way as data."""
    d = dict(id=id_, kind=kind, w=w, pts=np.array(pts, float), zs=zs, ze=ze, name=name)
    d.update(kw)
    return d


def states(w):
    """The prop states way `w` is open in, as a mask of tools/map/dlt.py: its `states`, all four when it names none."""
    return w.get('states', dlt.ALL_STATES)


def quay_line(x0, x1, step):
    return [(x, yf(x) + 3.3) for x in np.arange(x0, x1 + 0.01, step)]


def on(wid):
    return ('on', wid)


def ways():
    """The ways of the island, in the order they are carved."""
    px = spec.PIER_X
    h0, h1 = spec.QUAY_MID['x0'], spec.QUAY_MID['x1']
    out = [
        # --- the harbour: the quay is one level street
        W('quay_w', 'street', 6.0, quay_line(-24, h0, 2.0), QUAY_Z, QUAY_Z, 'the west quay', flat=QUAY_Z, plaza=True, je=['quay_mid']),
        W('quay_mid', 'street', 6.0, quay_line(h0, h1, 2.5), QUAY_Z, QUAY_Z, 'the middle of the quay', flat=QUAY_Z, plaza=True, js=['quay_w'], je=['quay_e']),
        W('quay_e', 'street', 6.0, quay_line(h1, 45, 2.5), QUAY_Z, QUAY_Z, 'the quay', flat=QUAY_Z, plaza=True),
        W('pier', 'street', 2.4, [(px, yf(px) - 0.2), (px, yf(px) - spec.PIER_LEN)], QUAY_Z, QUAY_Z, 'the pier', flat=QUAY_Z, nocarve=True, js=['quay_e']),
        W('slip', 'ramp', 3.0, [(41.7, yf(41.7) - 0.5), (41.7, yf(41.7) - 2.5)], QUAY_Z, QUAY_Z, 'the slipway', flat=QUAY_Z, nocarve=True, js=['quay_e']),
        # --- the market terrace and the squares
        W('square', 'street', 5.0, [(5.0, -6.3), (25.0, -6.3)], SQUARE_Z, SQUARE_Z, 'the market square', flat=SQUARE_Z, nocarve=True, plaza=True),
        W('hallin', 'street', 2.6, [(15, -3.4), (15, 0.8)], SQUARE_Z, SQUARE_Z, 'into the market hall', flat=SQUARE_Z, nocarve=True, js=['square']),
        W('churchsq', 'street', 5.0, [(-37.5, 4.0), (-28.5, 4.0)], CHURCH_Z, CHURCH_Z, 'the church square', flat=CHURCH_Z, nocarve=True, plaza=True),
        W('churchsq_n', 'street', 3.0, [(-33.0, 4.0), (-33.0, 10.8)], CHURCH_Z, CHURCH_Z, 'the church square, north side', flat=CHURCH_Z, nocarve=True, plaza=True, js=['churchsq']),
        W('church_in', 'street', 3.0, [(-38.2, 4.0), (-45.0, 4.0)], CHURCH_Z, CHURCH_Z, 'the church inside', flat=CHURCH_Z, nocarve=True, js=['churchsq']),
        # --- the warehouse lane over the harbour, and the stairs to it
        W('lowlane', 'street', 3.0, [(x, yf(x) + 16.5 + (0 if x < 36 else (x - 36) * 0.6)) for x in np.arange(-14, 45, 4.0)], 6.8, 5.8, 'the warehouse lane',
          hints=SLICE_HINTS['lowlane'], swing=spec.LANE_SWING),
        W('seastair', 'stair', 5.0, [(15, yf(15) + 5.2), (15, -9.0)], QUAY_Z, SQUARE_Z, 'the sea stair', js=['quay_e'], je=['square'], jx=['lowlane']),
        W('passage_w', 'stair', spec.PASSAGE_W['w'], [spec.PASSAGE_W['foot'], spec.PASSAGE_W['top']], QUAY_Z, on('lowlane'), 'the net-loft passage', js=['quay_mid']),
        W('eaststair', 'stair', 2.6, [(42.0, -22.4), (42.0, -10.0)], QUAY_Z, on('lowlane'), 'the east stair', js=['quay_e'], landing=(6.0, 7.5)),
        W('shedroof', 'street', 4.0, [(34.4, -16.5), (37.5, -16.4)], SHEDROOF_Z, SHEDROOF_Z, 'the roofs of the boat sheds', flat=SHEDROOF_Z, nocarve=True),
        W('rooflink', 'stair', 1.8, [(35.5, -11.4), (35.5, -15.5)], on('lowlane'), SHEDROOF_Z, 'the little stair down to the shed roofs', je=['shedroof']),
        # --- the borgo: the hall lane behind the market hall, and the stairs up to it
        W('halllane', 'street', 2.6, [(-6.6, -4.1), (-3.3, -2.5), (0.2, 0.3), (3.5, 1.9), (7.5, 4.8), (12.0, 6.6), (20.0, 7.0), (27.0, 6.4)], L.COURTS['west']['z'], L.COURTS['east']['z'],
          'the hall lane, behind the market hall', heights=[(-4.2, -2.9, 11.5), (0.2, 0.3, 13.1), (6.1, 3.9, 15.0), (10.7, 5.8, 16.4), (15.7, 6.6, 17.39), (25.4, 6.7, 13.2)]),
        W('westcourt', 'street', 3.0, [(-9.8, -4.0), (-8.4, -4.2), (-6.6, -4.1)], L.COURTS['west']['z'], L.COURTS['west']['z'], 'the west court', flat=L.COURTS['west']['z'], plaza=True, je=['halllane']),
        W('eastcourt', 'street', 4.0, [(27.0, 6.4), (32.0, 6.6), (37.6, 7.0)], L.COURTS['east']['z'], L.COURTS['east']['z'], 'the east court', flat=L.COURTS['east']['z'], plaza=True, js=['halllane']),
        W('orchardsteps', 'stair', 1.6, [(37.9, 6.3), (41.4, 2.9)], L.COURTS['east']['z'], spec.ORCHARD[2]['top'], 'the steps to the orchard', js=['eastcourt']),
        W('st_west', 'stair', 2.0, spec.WEST_STEPS, on('lowlane'), L.COURTS['west']['z'], 'the west steps', je=['halllane']),
        W('st_east', 'stair', 2.2, [(34.5, -10.6), (35.0, 4.2)], on('lowlane'), L.COURTS['east']['z'], 'the steps of the sheds', je=['eastcourt'], landing=(11.4, 14.9)),
        W('stallstair', 'stair', 2.6, spec.STALLSTAIR, SQUARE_Z, L.COURTS['east']['z'], 'the stall stair', js=['square'], je=['eastcourt'],
          landing=spec.STALL['landing'], states=dlt.INTACT),       # down in the night (7.3)
        W('m_ruin', 'path', 2.2, [(1.0, -9.2), (0.5, -7.0), (-0.9, -5.2), (0.7, -3.3), (0.1, -1.4), (0.2, 0.4)], on('lowlane'), on('halllane'),
          'the house across the market path', hints=SLICE_HINTS['m_ruin'], closed=True),
        W('muleroad', 'ramp', 2.8, [(-14, -10.5), (-19, -11.0), (-24, -10.7), (-29.0, -11.4), (-33.0, -11.9), (-35.4, -10.2), (-34.0, -8.0), (-30.5, -7.0), (-26, -4.4), (-21.8, -0.8)],
          on('lowlane'), 18.6, 'the mule road', heights=[(-18.2, -10.6, 8.4), (-22.2, -11.1, 10), (-26.2, -11.4, 11.6), (-30.2, -11.5, 13.2), (-32.2, -11.2, 13.8), (-34, -10.4, 13.8), (-32.4, -7.7, 13.8), (-23.4, -2.3, 18.6)]),
        W('mulecourt', 'street', 3.0, [(-34.6, -10.2), (-36.0, -12.0), (-36.2, -14.0)], L.COURTS['mule']['z'], L.COURTS['mule']['z'], 'the mule court', flat=L.COURTS['mule']['z'], plaza=True, js=['muleroad']),
        W('churchroad', 'street', 3.0, [(-21.8, -0.8), (-18.9, 1.4), (-18.7, 5.4), (-22.4, 7.8), (-25.9, 4.6)], on('muleroad'), CHURCH_Z, 'the church road', je=['churchsq'],
          heights=[(-24.9, 6.0, 24.5)]),
        # --- the summit (DESIGN 7.13): the road one bend round the east of the raised summit, on the skeleton; the keeper's path leaves its east leg and runs down outside it to the cottage
        W('lighthouseroad', 'ramp', 2.6, [(6.0, 4.6), (-3, 6.5), (-11, 11), (-12, 18), (-6, 23), (2, 23.5), (8.5, 19.5), (7.0, 16.5), (spec.LIGHTHOUSE_DOOR[0] + 1.6, 14.2), spec.LIGHTHOUSE_DOOR], on('halllane'), spec.LIGHT['floor'], 'the lighthouse road',
          heights=[(8.0, 18.6, 38.7), (7.4, 17.1, 39.0), (3.8, 14.4, 39.0)]),
        W('beaconstair', 'stair', spec.BEACON['walk'][1], beacon.walk(), spec.LIGHT['floor'], spec.LIGHT['floor'] + spec.BEACON['stair']['low'], 'the stair of the oil store',
          js=['lighthouseroad'], landing=beacon.level_part(), nocarve=True, aloft=True),
        W('keeperpath', 'stair', 2.0, [(9.0, 18.0), (9.6, 14.5), (8.0, 12.2), (5.5, 11.6)], on('lighthouseroad'), spec.COTTAGE_PAD, "the keeper's path to the cottage"),
        # --- the olive terraces and the north lanes: houses on the seaward side, gardens and walls on the hill side
        W('olive', 'path', 1.8, [(37.6, 7.0), (43.5, 9.0), (47, 14), (43, 18), (37.6, 20.0)], L.COURTS['east']['z'], None, 'the olive terraces', js=['eastcourt']),
        W('masonwall', 'stair', 2.0, [(46.0, 12.0), (51.0, 12.5)], on('olive'), 7.9, "the mason's wall"),       # its end held: the ground there fell 1.5 m with the relief
        W('northlow', 'street', 2.6, [(37.6, 20.0), (34.5, 25.5), (29.5, 31.2), (25.0, 35.0), (18.0, 37.8), (12.5, 37.6), (7.0, 36.2), (2.0, 35.6), (-3.5, 36.3), (-8.0, 38.4), (-13.0, 39.9), (-17.0, 41.0)],
          on('olive'), L.COURTS['north_west']['z'], 'the lower north lane',
          heights=[(30, 30.6, L.COURTS['north_east']['z']), (3, 35.8, L.COURTS['north_east']['z']), (-3.5, 36.5, L.COURTS['north_west']['z'])]),
        W('northup', 'street', 2.6, [(-33.5, 30.0), (-30.5, 33.4), (-28.0, 34.9), (-24.5, 34.6), (-19.0, 33.0), (-9.2, 32.5), (-4.0, 30.8), (2.0, 28.8), (8.0, 28.4), (14.0, 29.0), (20.0, 29.6), (22.0, 28.7), (24.0, 22.6)],
          20.5, 19.6, 'the upper north lane', heights=[(-28.0, 34.9, 20.2), (2.0, 28.8, 20.2), (14.0, 29.0, 20.0)]),
        W('st_lanes_e', 'stair', 2.0, [(25.5, 34.8), (24.2, 33.0), (16.2, 32.4), (15.5, 29.1)], on('northlow'), on('northup'), 'the steps of the well', landing=(6.05, 7.35)),
        W('st_lanes_w', 'stair', 2.0, [(7.5, 36.2), (7.0, 33.2), (-2.5, 32.4), (-3.5, 30.7)], on('northlow'), on('northup'), 'the steps to the lighthouse', landing=(6.75, 8.05)),
        W('keeperstair', 'stair', 1.8, [(-9.2, 32.5), (-14, 27), (-12.4, 22.6), (-10.9, 20.6)], on('northup'), on('lighthouseroad'), "the keeper's timber stair"),
        W('cliffpath_n', 'stair', 2.0, [(8.8, 36.6), (10.0, 41.2), (0.4, 43.5), (8.2, 47.0), (8.2, 49.1), (4.2, 49.5)], on('northlow'), 2.0, 'the cliff path to the north landing', landing=(12.0, 17.45)),
        # --- the church headland
        W('cemetery', 'street', 2.2, [(-33.0, 10.8), (-33.4, 13.2), (-38.0, 14.4), (-47, 13.8), (-56, 11.5), (-57.5, 5.5), (-55, 1.5)], CHURCH_Z, None, 'the cemetery garden path', js=['churchsq_n']),
        W('bellstair', 'stair', spec.BELLSTAIR['w'], [(spec.BELLSTAIR['x'], spec.BELLSTAIR['y0']), (spec.BELLSTAIR['x'], spec.BELLSTAIR['landing'][1] - 0.4)], on('cemetery'), spec.BELLSTAIR['floor'],
          'the bell stair: down from the cemetery path to the cellar under the mound'),
        W('cliffstair_w', 'stair', 1.8, [(-55, 1.5), (-57, -7), (-63, -1), (-64.5, -10), (-59.5, -14.9)], on('cemetery'), 2.2, 'the cliff stair', landing=(0.0, 0.8), turns=True),
        W('upperarch_s', 'street', 2.4, [(-33.4, 13.2), (-33.5, 17), (-34, 22)], on('cemetery'), None, 'the arch lane, south half (behind its gate)', closed=True),
        W('upperarch_n', 'street', 2.4, [(-34, 22), (-34.5, 26), (-33.5, 30)], on('upperarch_s'), on('northup'), 'the arch lane, north half'),
    ]
    return out


KEEP_OUT_BUT = {'hall': ('hallin',), 'crag': ('lighthouseroad', 'beaconstair'), 'church': ('church_in',), 'cottage': ()}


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
    lines = {w['id']: LineString(w['p']) for w in ws}
    ids = list(lines)
    out = []
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if (a, b) not in declared and lines[a].crosses(lines[b]):
                out.append((a, b))
    return out
