"""The ground of the island as data: its grid, its coast, the shelves of the districts, the relief, the terraces (docs/DESIGN.md 7.2) and its kinds (7.13).

terrain.py is the code that turns these numbers into a height field; nothing here is computed. Lengths are metres, x east, y north, z up.
"""
# --- the grid: one height every RES metres over this box
RES = 0.5
BOX = (-85.0, 80.0, -70.0, 70.0)          # x0, x1, y0, y1

# --- the coast: the quay is a smooth curve, the rest a line rounded by two passes of Chaikin
QUAY_X = (-22.0, 44.0)                    # the quay's front runs from x to x
QUAY_FACE = dict(y=-26.0, bow=0.0035, at=11.0)     # its y at x: y - bow * (x - at)^2
QUAY_POINTS = 23
QUAY_DEPTH = 6.7                          # metres from the face back to the quay's back edge: the line of the quay row's fronts (lots.quay_frame)
# how far in front of the face the quay's ground is level (carve.run): under the coping, whose stone face stands 0.8 m out (spec.QUAY_STONE), so the half-metre cells that
# fall to the sea lie under the coping and behind its stone, not as a saw-tooth dip inland of it; `gap` where no coping is (the pier, the slipway: spec.QUAY_STONE gaps)
QUAY_LEVEL = dict(out=0.55, gap=0.25, x=(-24.0, 45.5), inland=7.0)    # ... and level from x to x (past the front's ends) and `inland` m back from the face
# the wall beside a flight goes on within `near` m of its ends wherever the ground `off` m past its edge stands `least` m or more over the treads (edges.banks)
FLIGHT_BANK = dict(near=2.8, off=0.5, least=0.15)
# UNITS: metres: a flight as it is drawn (parts/blocks.py flight_treads): the riser it aims at (the rise is divided into whole risers nearest to it), the tread's top
# over the ramp, the step the ground is read at along the line, the length the line's direction is taken over at a tread's edge, the going a tread keeps
# at its narrow side on a curve, and how often the turn is spread to its neighbours at most to keep it
STAIR = dict(riser=0.17, lift=0.02, sample=0.05, smooth=1.2, hold=0.21, passes=400, land=0.8, even=1.0, round=2.0, least=1.2, narrow=0.1, taper=1.5, under=0.28, side_under=0.2)   # (`under`: how far under the ramp the drawn ground lies below the treads, more than a riser, or it shows at the foot of an uneven one, ground.under_flights; `side_under`: how far a drawn side of a flight goes into the ground; `land`: a tread deeper than this is a landing, which takes the turn of the way; `even`: the length the ground's pitch is evened over; `round`: the length a corner of the way's line is rounded over for the treads; `least`: the width a flight keeps on its sharpest turn, tried in steps of `narrow` a side; `taper`: a flight is as narrow as its narrowest place within this far)
# the stairs drawn stone by stone (parts/flights.py): the kind of each
FLIGHTS = dict(seastair='public', st_east='public', stallstair='public', st_west='public', passage_w='quay', rooflink='plain', eaststair='cobble', st_lanes_e='cobble', st_lanes_w='cobble',
               keeperpath='rock', cliffpath_n='rock', cliffstair_w='rock', keeperstair='timber', orchardsteps='garden', bellstair='garden', masonwall='garden')
HOUSED = ('passage_w',)          # the stairs between two rows of houses, which are their walls: the treads go from house to house
# what the stones are made of: role and colour (sRGB); a stone has one of a few tones of it
STONES = dict(slab=('stone', (0.70, 0.67, 0.61)), slab_b=('stone', (0.62, 0.61, 0.59)), nose=('stone', (0.77, 0.74, 0.67)), block=('stone', (0.76, 0.71, 0.62)), block_b=('stone', (0.72, 0.65, 0.55)), cap=('stone', (0.80, 0.77, 0.70)),
              joint=('stone', (0.50, 0.45, 0.38)), moss=('stone', (0.42, 0.46, 0.27)), earth=('stone', (0.46, 0.39, 0.31)), weed=('foliage', (0.40, 0.47, 0.24)),
              cobble=('stone', (0.60, 0.59, 0.56)), brick=('stone', (0.62, 0.53, 0.46)), kerb=('stone', (0.66, 0.65, 0.62)), kerb_b=('stone', (0.58, 0.58, 0.57)),
              rough=('stone', (0.80, 0.71, 0.57)), rough_b=('stone', (0.74, 0.65, 0.51)), plank=('wood', (0.58, 0.47, 0.36)), timber=('wood', (0.44, 0.34, 0.26)),
              quay=('stone', (0.80, 0.73, 0.60)), quay_b=('stone', (0.72, 0.66, 0.56)), quay_edge=('stone', (0.74, 0.68, 0.58)), deck=('wood', (0.56, 0.44, 0.33)), rope=('wood', (0.66, 0.56, 0.40)), quay_face=('stone', (0.70, 0.63, 0.53)), quay_face_b=('stone', (0.62, 0.55, 0.48)),
              quay_wet=('stone', (0.36, 0.38, 0.29)), seaweed=('foliage', (0.24, 0.33, 0.16)), iron=('iron', (0.20, 0.20, 0.21)), rust=('stone', (0.55, 0.38, 0.27)), tar=('wood', (0.25, 0.20, 0.17)),
              rubber=('iron', (0.14, 0.14, 0.15)), baulk=('wood', (0.96, 0.84, 0.62)), baulk_wet=('wood', (0.62, 0.57, 0.42)), enamel=('trim', (0.90, 0.87, 0.80)), painted=('iron', (0.33, 0.46, 0.43)))
# UNITS: metres: the open side of a step that stands `least` or more over the ground, as laid stones (parts/flights.py laid_up): `course` high, split in two where longer than `long` or by the chance `split`, none
# thinner than `sliver`. Bare, these sides stood beside the coursed walls as a row of blank boards
STEP_SIDE = dict(least=0.42, course=0.24, long=0.75, split=0.4, sliver=0.1, joint=0.014, relief=(0.010, 0.026), chamfer=0.016, rough=0.006, tones=(0.82, 0.9, 0.96, 1.02))
# UNITS: metres: a kind of stair, over what `all` says. `long`: a slab along the edge; `joint` between two; `chamfer` at its ends; `cell`: the points along its edge; `rough`: how uneven its front line is, `uneven`: how
# much higher or lower a slab lies; `nose`: how far out over the riser and how high, `round` its radius, `back`: how far the riser stands in; `worn`: how deep the feet have dished it, over `path` to each side of the middle;
# `chipped`, `new`, `other`: the shares of slabs with a broken corner, of later ones and of another stone (the family's `_b`); `border`: the depth of the first row of a landing, `flag` its other flags; `apron`: flags before the foot (deep, wider by), none where the ground under one falls by more than `apron_fall`; `spread`: how far the steps before the walls go on at each side, how much more each lower one, at most; `into`: how
# far a tread goes on under a wall, `reach`: from how far its corners are moved out to it, `winder`: how narrow its inner end may become by that; `drain`: the gutter at the left side of a stair wider than `least`; `dirt`: the share of corners with earth in them, `weeds`: of those the share with a tuft; `setts`: the size of the cobbles behind a `kerb` so deep, with a `band` of bricks down the middle; `lip`: the shade right under the nose
STAIR_KIND = dict(
    all=dict(long=(0.6, 1.15), joint=0.010, chamfer=0.014, cell=0.3, rough=0.006, uneven=0.005, nose=(0.03, 0.07), round=0.03, back=0.0, worn=0.016, path=0.5, chipped=0.10, new=0.07, other=0.22, weeds=0.35, setts=None, kerb=0.15, band=0.5, border=0.42,
             flag=(0.5, 0.8), apron=(0.5, 0.1), apron_fall=0.06, spread=(0.47, 0.06, 0.6), into=0.12, reach=0.9, winder=0.25, dirt=0.6, lip=0.5, riser_tone=0.86, tones=(0.88, 0.95, 1.0, 1.05), tread='slab', edge='nose', riser='slab'),
    public=dict(drain=dict(wide=0.24, deep=0.09, least=4.0)),
    plain=dict(),
    quay=dict(long=(0.9, 1.4), nose=(0.0, 0.17), round=0.04, worn=0.03, path=0.45, rough=0.01, chipped=0.25, new=0.1, tread='kerb', edge='kerb', riser='kerb', dirt=0.8),
    cobble=dict(long=(0.7, 1.2), nose=(0.0, 0.17), round=0.025, worn=0.012, setts=(0.15, 0.21), tread='kerb', edge='kerb', riser='kerb', dirt=0.8, weeds=0.6),
    rock=dict(reach=1.6, long=(0.65, 1.5), nose=(0.0, 0.17), round=0.05, rough=0.028, cell=0.16, uneven=0.012, worn=0.035, chipped=0.3, new=0.0, joint=0.006, chamfer=0.03, tread='rough', edge='rough', riser='rough', dirt=0.8, weeds=0.7,
              apron=(0.0, 0.0), spread=(0.2, 0.05, 0.35)),
    garden=dict(long=(0.5, 1.0), nose=(0.01, 0.09), round=0.04, rough=0.022, cell=0.14, uneven=0.012, worn=0.02, chipped=0.25, new=0.0, joint=0.02, chamfer=0.03, tread='rough', edge='rough', riser='rough', dirt=0.9, weeds=0.8,
                spread=(0.2, 0.05, 0.35)),
    beacon=dict(tread='quay', edge='quay', riser='quay', worn=0.022, flag=(0.5, 0.75)),        # round the lighthouse, in the warm stone of its parapet
    timber=dict(tones=(0.86, 0.95, 1.0, 1.08), spread=(0.0, 0.0, 0.0), reach=0.0, rail_from=2),
    keeperstair=dict(tones=(1.55, 1.65, 1.75, 1.85)),       # over its kind: timber bleached by sun and salt, the light way up between dark walls
    seastair=dict(tread='quay', edge='quay', riser='quay', riser_tone=1.0, tones=(1.02, 1.08, 1.12, 1.16)))       # over its kind: the pale stone of the quay, one bright way up from it        # (`rail_from`: the tread, from the foot, beside which its rails begin)
# UNITS: metres: the walls beside a kind of stair: `thick` as the solid (edges.plan_stairs_walls), courses, which go with the coping, no stone at an open end thinner than `sliver`, the blocks' length, joint, the tone and the shade of the `mortar` in it, chamfer and how far they stand out, the share of `stone_b`; the coping: its slabs' length,
# thickness, how far it stands out (`lip`) and lies over the wall's top (`seat`); the post at each end, `over` the wall's top, with `tufts` of grass at its foot, and `base`: how much wider, from and to, the stone at the foot of a post in the steps is, and how far it stands over the highest of them;
# two walls of a side whose ends are nearer than `corner` meet in one post, and a wall shorter than `stub` beside another is that post (flights.jointed); a post stands too where a wall comes to a stretch no steeper than `level` and at least `landing` m long (flights.at_landings)
STAIR_WALL = dict(
    all=dict(thick=0.30, sliver=0.07, tufts=4, course=(0.17, 0.27), long=(0.32, 0.62), joint=0.008, mortar=(0.95, 0.88), chamfer=0.008, relief=(0.004, 0.009), rough=0.003, cool=0.3, stone='block', stone_b='block_b', tones=(0.88, 0.95, 1.0, 1.06),
             cap=0.10, cap_long=(0.75, 1.15), cap_stone='cap', cap_tone=1.0, lip=0.05, seat=-0.01, corner=0.6, stub=0.7, landing=2.0, level=0.12, pier=0.44, pier_course=0.3, pier_cap=0.09, pier_over=0.24, base=(0.08, 0.2, 0.05)),
    beacon=dict(thick=0.23, lip=0.06, cap=0.13, seat=0.0, cap_long=(0.7, 1.0), cap_stone='quay', cap_tone=1.06),
    rock=dict(course=(0.18, 0.34), long=(0.3, 0.9), joint=0.012, chamfer=0.012, relief=(0.005, 0.012), rough=0.004, stone='rough', stone_b='rough_b', cap=0.13, cap_long=(0.4, 0.8), cap_stone='rough', cap_tone=1.08, lip=0.03),
    garden=dict(course=(0.16, 0.3), long=(0.3, 0.7), joint=0.012, chamfer=0.012, relief=(0.005, 0.012), rough=0.004, stone='rough', stone_b='rough_b', cap=0.12, cap_long=(0.4, 0.8), cap_stone='rough', cap_tone=1.08, lip=0.03),
    seastair=dict(tones=(0.60, 0.66, 0.70, 0.75)))           # over its kind: the walls in a darker stone, so that the sunlit treads stand out between them from the pier
# UNITS: metres: where the drawn ground lies lower beside a wall near a corner (flights.bank_low): how far from the face, how far from the corner that is whole, where it ends, the longest edge of a triangle there
BANK_STRIP = dict(wide=0.5, full=1.6, long=3.2, cell=0.2)
# the shade of the corners of these stones (parts/stonework.py seen): rays over a relief of `cell` m, the metres out along each, what is lost by a ray that goes down, how much all of it counts
STONE_SHADE = dict(cell=0.04, rays=28, off=0.012, steps=(0.04, 0.08, 0.15, 0.27, 0.45, 0.75, 1.2), down=0.35, strength=1.0)
# the foot of a stair that rises from the quay (`ways`): the quay is raised under it `side` m to each side of the stair and from `back` m before its first point
QUAY_STAIR_FOOT = dict(ways=('seastair', 'passage_w'), side=0.6, back=0.1)
COAST = [(48, -31), (54, -29), (58, -25), (60, -18), (55, -12), (56, -6), (62, -2), (65, 6), (63, 16), (57, 26), (48, 34), (38, 41), (26, 47), (12, 52),
         (0, 54), (-12, 53), (-24, 49), (-38, 42), (-50, 32), (-60, 20), (-67, 8), (-70, -2), (-66, -12), (-58, -18), (-48, -22), (-38, -26), (-30, -29)]

# --- shelves and hills: (x, y, z), the districts of DESIGN 7.2 given as ground; a thin plate spline through them is the top the rock may reach
SHELVES = [
    (-4, 14, 38), (-10, 12, 36), (3, 12, 36), (-4, 20, 35), (-4, 12, 33), (6, 18, 33), (16, 12, 24), (-12, 16, 33), (-10, 12, 30), (4, 12, 30),     # the summit crag
    (0, -29, 1), (11, -27, 1), (25, -28, 1), (-10, -28, 1),                                                                                          # the harbour
    (0, -17, 3), (14, -16, 3.5), (28, -17, 3.5), (0, -9, 7.5), (14, -9, 7.8), (26, -10, 7.5),                                                        # the warehouses, the market
    (0, -2, 11.5), (14, -2, 11.5), (28, -4, 10), (-2, 4, 16), (12, 4, 15.5), (26, 2, 12.5), (-2, 0, 14), (12, 0, 13.5), (-12, 0, 17), (-14, -6, 12),
    (-4, 9, 21), (8, 9, 21), (-14, 9, 22),
    (42, -6, 8), (50, -14, 4), (46, 6, 10), (52, 14, 6), (40, 18, 12),                                                                               # the olive slope
    (8, 26, 26), (20, 24, 22), (32, 22, 18), (14, 34, 20), (28, 32, 15), (0, 30, 27), (-12, 28, 28),                                                 # the north lanes
    (6, 42, 10), (-8, 40, 10), (20, 42, 8),
    (-18, 8, 30), (-26, 6, 27), (-38, 6, 24.5), (-44, 12, 24), (-44, -2, 24), (-52, 6, 23),                                                          # the saddle, the church headland
    (-30, 20, 26), (-40, 22, 24), (-52, 18, 20), (-58, 8, 14), (-60, -4, 10), (-52, -10, 12),
    (-40, -10, 18), (-30, -12, 16), (-20, -12, 12), (-30, -20, 6), (-20, -20, 4), (-45, -18, 6),
    (-80, 0, -1), (0, 65, -1), (70, 0, -1), (0, -65, -1),                                                                                            # far points keep the field sane
]
SHELF_FIT = dict(smoothing=2.0, low=0.5, high=40)        # the spline's smoothing; the top is clipped to low .. high

# --- the rise from the coast: metres of height per metre inland, by the bearing of the nearest coast from a centre (cliffs north and west, gentle south and east)
SLOPE = dict(centre=(-4.0, 6.0), blur=8, power=0.9,
             angle=(-3.141592653589793, -2.4, -1.8, -1.2, -0.5, 0.0, 0.7, 1.4, 2.2, 3.0, 3.141592653589793),
             rise=(2.4, 1.2, 0.9, 0.9, 1.0, 1.0, 1.3, 2.6, 2.6, 2.4, 2.4))

# --- the large form (DESIGN 7.13, island/form.py): lines with a height at each point, (x, y, z) in metres; the ground is the smoothest surface through them. One ridge from the west cape
# over the church and the saddle to the lighthouse and down to the olive cape; three valleys between its spurs: from the saddle to the west quay, from the
# east court to the east quay, and to the north landing. `step`: a line is read every so many metres; `brow`: how round the edge between hill and shore is
FORM = dict(step=2.5, smoothing=0.6, brow=2.5, lines=dict(
    ridge_west=[(-68, -4, 7), (-60, 2, 13.5), (-55.5, 3.5, 17), (-52, 5, 22), (-46, 5, 24.6), (-33, 4, 24.6), (-26, 5, 24), (-21, 5, 22.2), (-16, 8, 26), (-10, 12, 34), (-4, 14, 40)],
    ridge_east=[(-4, 14, 40), (2, 14, 39.5), (7, 13, 35.5), (12, 15.5, 28.5), (19, 18, 22.8), (27, 19, 18.8), (35, 17.5, 16.2), (43, 14, 12.8), (51, 9, 9.0), (60, 3, 5)],
    summit_south=[(1, 9.5, 34.8), (9, 9.5, 34.8), (5.5, 7, 33.5)],
    valley_west=[(-21, 5, 22.2), (-22, -1, 18.5), (-23.5, -6, 13.8), (-24.5, -11, 10.8), (-25, -14.5, 10.6)],           # it ends on the wall over the west quay (HOLDING_WALLS)
    valley_east=[(29, 14.5, 15), (32, 7, 13.2), (36, 2, 11.4), (40, -4, 8.4), (43, -10, 5.8), (45, -17, 3), (46, -25, 1)],
    valley_north=[(1, 22, 32), (2, 27, 23.4), (3, 28.8, 20.1), (3, 35.8, 13.1), (3.6, 39, 8.8), (4.3, 42, 6), (4.6, 45, 3.2), (6, 50.5, 1.6)],
    spur_mule=[(-33, 4, 24.6), (-35, -2, 19.4), (-36.5, -6, 15.4), (-37.5, -13, 14), (-39.5, -17.5, 10.6), (-43, -21.5, 5)],
    spur_market=[(-7, 7, 20), (-8, 4.6, 14.8), (-9.4, 2, 12.2), (-13.6, -0.6, 12.6), (-15.6, -3.6, 12), (-10, -4.5, 11.5), (-7.5, -6.5, 10.8), (-3, -9, 8)],
    spur_hall=[(12, 8.5, 22), (15.5, 6.6, 17.4), (15, 3.5, 15.9)],
    spur_olive=[(43, 14, 12.8), (47, 6, 9.8), (51, -3, 8.2), (54, -12, 5.5), (54, -20, 3)],
    spur_north_west=[(-16, 8, 26), (-20, 16, 27), (-24, 25, 25), (-29, 33, 21), (-34, 40, 15)],
    spur_north_east=[(19, 18, 22.8), (23, 24, 20.4), (27, 30, 16.8), (31, 35, 13.2), (34, 40, 8)],
    foot=[(-33, -14.8, 12.8), (-28, -14.5, 11.8), (-19, -12.5, 9.0), (-13, -11.7, 6.6), (-6.7, -10.4, 6.9), (0, -9.7, 8), (10, -9.6, 7.6), (20, -10.2, 7), (30, -10.6, 7), (38, -10.3, 6.2)],
    quay=[(-20, -20, 2.2), (0, -18, 2.6), (14, -17.5, 2.8), (28, -18, 2.6), (40, -19, 2.4)],
    market=[(1, -5, 9.2), (6, -3, 9.2), (24, -3.5, 9)],
    lane_north=[(-26, 40.5, 12.4), (-18, 43.5, 13), (-9, 45, 12.8), (-4, 38, 13), (3, 35.8, 13.1), (10, 38, 12.8), (15, 42, 12.8), (22, 38, 13), (29, 30.5, 13.3), (34.3, 25, 13.6), (37.5, 20, 14.8)],
    lane_north_up=[(-24, 34.6, 20.2), (-17, 33, 20.3), (-9.2, 32.5, 20.3), (-4, 31, 20.2), (3, 28.8, 20.1), (14, 29, 19.9)],
    cemetery=[(-38, 14.4, 23.6), (-47, 14, 21), (-55, 11.5, 17)],
))
# the part of the island that has the form: its outline, and over how many metres inside it the form grows in. Outside it lie the church headland, the harbour and the
# market, whose ground is held by what is built there
FORM_AT = dict(region=[(-48.0, -10.0), (-50.0, -30.0), (-28.0, -30.0), (-27.0, -14.5), (-20.0, -12.5), (-12.0, -9.8), (-4.8, -8.8), (-4.0, -3.0), (2.5, 2.6), (9.0, 4.0), (22.0, 4.0),
                       (24.0, 0.5), (33.0, 0.5), (34.5, 3.2), (44.5, 3.2), (52.0, 1.0), (75.0, 1.0), (75.0, 45.0), (40.0, 60.0), (-20.0, 60.0), (-40.0, 46.0), (-38.0, 30.0),
                       (-38.0, 14.0), (-41.0, 10.0), (-41.0, -3.0), (-46.0, -8.0)], fade=3.0)
# the courts (DESIGN 7.2): level places where the land makes a shoulder or a hollow, each with its houses round it; `at` its outline, `z` its height, `ease` metres of slope round it,
# `hold`: the same round the court once the ways are cut,
# `houses`: the middle, width, depth, turn (degrees; 0: the door looks south) and the name; its eave and its roof are in directions.py; every door is on the court, at its height
COURTS = dict(
    east=dict(at=[(24.4, 5.2), (24.3, 3.5), (28.2, 2.5), (30.8, 1.6), (34.3, 0.4), (36.3, 0.4), (36.3, 2.8), (37.3, 4.2), (38.2, 5.2), (39.6, 6.6), (38.2, 9.6), (36.3, 11.2), (32.7, 11.5), (29.4, 12.1), (28.2, 12.6), (23.5, 8.9)], z=13.2, ease=2.0, hold=0.6,
              houses=[(24.4, 12.6, 5.4, 5.0, 38.0, 'sayo'), (33.0, 13.9, 6.0, 5.2, -8.0, 'ana')]),
    west=dict(at=[(-12.6, -7), (-11.2, -7.6), (-11.3, -5.5), (-8.6, -5.3), (-6.8, -5.2), (-6.7, -4.7), (-4.6, -4.5), (-3.3, -3.8), (-3.6, -2.1), (-5.4, -1.4), (-10.7, 0), (-11, 1.7), (-12.5, 1.7), (-12.7, -0.4), (-12.1, -1.5)], z=11.5, ease=2.5, hold=0.6,
         houses=[(-14.3, -4.0, 5.2, 5.0, 86.0, 'aji'), (-7.8, 0.9, 5.0, 3.8, -14.0, 'buri')]),
    mule=dict(at=[(-29.8, -12.8), (-31.4, -14.65), (-34.6, -15.2), (-37, -15), (-38.4, -15.1), (-39.2, -9.8), (-38.7, -8.5), (-34.7, -4.9), (-33.4, -5.9), (-31, -6.2), (-31.4, -8.6), (-29.8, -10.2)], z=13.8, ease=2.5, hold=0.6,
         houses=[(-38.0, -6.6, 5.0, 3.8, 36.0, 'iwa'), (-41.2, -13.6, 5.0, 4.8, 98.0, 'masu')]),
    north_west=dict(at=[(-20.4, 37.7), (-17.7, 37.25), (-14, 37.2), (-8, 36.4), (-6.8, 38.6), (-7.4, 42.4), (-14.6, 42.8), (-20.4, 44.4)], z=13.6, ease=2.5, hold=0.6,
         houses=[(-22.4, 41.4, 4.8, 4.6, 90.0, 'tobi'), (-10.9, 44.6, 6.4, 4.8, 3.0, 'hamo')]),
    north_east=dict(at=[(11.2, 34.4), (17, 33.7), (24.2, 34), (25, 36), (21.4, 38.2), (18.2, 38.6), (12.2, 39.8), (11.2, 37.4)], z=13.2, ease=2.5, hold=0.6,
         houses=[(15.6, 41.4, 6.0, 4.8, -10.0, 'shira')]),
    loft=dict(at=[(-13.2, -10.2), (-8.4, -10.2), (-8.2, -8.9), (-8.4, -8.6), (-10.9, -8.6), (-11.0, -8.4), (-13.2, -8.4)], z=6.96, ease=2.0, hold=0.3, houses=[]),      # the landing of the net-loft passage in the lower lane
    well=dict(at=[(5.4, 30.0), (5.4, 26.3), (11.4, 26.3), (11.4, 30.0)], z=20.1, ease=2.5, hold=0.6, houses=[]),      # the well of the upper lane
)

# the floors of the courts (parts/floors.py): `ways`: the middle lines of the flagged ways, from every way in to every door; `wide`, `tilt`, `proud`: a floor's own in place of FLAGGED's (the landing of the passage lies in a lane that rises)
COURT_FLOORS = dict(
    east=dict(ways=[[(23.4, 7.25), (27.1, 6.3), (30.0, 6.3), (35.0, 6.6), (37.6, 6.95), (39.6, 7.15)],      # the hall lane to the olive path
                    [(30.0, 4.2), (30.0, 6.3)], [(35.0, 4.2), (34.95, 6.6)], [(38.8, 6.2), (37.6, 6.95)],      # the stall stair, the great stair, the orchard
                    [(25.94, 10.63), (27.6, 8.6), (28.4, 6.3)], [(32.64, 11.33), (32.3, 9.0), (32.2, 6.4)],    # sayo, ana
                    [(26.33, 2.93), (26.8, 4.4), (27.6, 6.3)], [(32.37, 1.74), (32.7, 3.6), (32.8, 6.4)]]),    # the two stall houses
    west=dict(ways=[[(-3.3, -2.15), (-6.5, -4.1), (-9.0, -4.35), (-11.81, -4.17)],                             # the hall lane to aji
                    [(-5.0, -4.2), (-5.2, -3.4)], [(-8.26, -0.94), (-8.5, -2.6), (-8.6, -4.3)]]),              # the stair, buri
    mule=dict(ways=[[(-29.6, -11.45), (-32.4, -11.2), (-34.6, -11.2), (-36.6, -12.2), (-38.82, -13.27)],       # the mule road to masu
                    [(-30.9, -7.0), (-33.0, -8.5), (-34.1, -9.8), (-34.6, -11.2)], [(-36.88, -8.14), (-36.0, -9.7), (-35.2, -11.3)]]),     # its climb, iwa
    north_west=dict(ways=[[(-7.2, 37.3), (-10.3, 38.9), (-14.0, 40.6), (-17.0, 41.4), (-20.1, 41.4)], [(-10.77, 42.2), (-11.0, 40.6), (-11.6, 39.5)]]),     # the lane to tobi; hamo
    north_east=dict(ways=[[(24.7, 34.9), (21.4, 35.7), (18.0, 36.5), (14.6, 37.2), (11.0, 36.95)], [(15.18, 39.04), (14.9, 37.2)]]),        # the lane; shira
)
# how they are laid: `wide` m, stones `long` m along the way, two to a row or by the share `three` three, `joint` m apart, their corners worn by `worn` m, their tops `over` m over the
# earth and at most `proud`, none smaller than `least` m²; `inside`: the least share of a stone in the court; `level`: metres its ground may lie off the court's height; `tilt`: the most it falls by the metre; `group`: fewer stones together
# than that are strays; `past`: how far a way goes over the court's edge; `ring`: metres of paving round the seat of a tree; `grass`: the strip at
# the foot of a house, metres. The stone is a plain grey: the light of the noon makes a pale warm grey of it. The `colours` lie on the steps of mesh.COLOUR_STEP, one hue at three tones: a grey
# between two steps was rounded to pink or to green by chance
FLAGGED = dict(wide=1.6, long=(0.5, 0.9), three=0.35, joint=0.045, worn=0.09, over=0.012, proud=0.04, least=0.14, past=0.3, ring=1.2, grass=0.4, inside=0.6, level=0.2, tilt=0.05, group=4,
               colours=((0.60, 0.60, 0.60), (0.56, 0.56, 0.56), (0.64, 0.64, 0.64)))

# UNITS: metres: the floor of the market hall, whose ground is the floor itself: squared flags `long` along the hall and `deep` across it, in rows whose joints stand over the stones of the row
# before, `joint` apart, up to `wall` from the outside of its walls; warm, for beside the walls of the room the greys of FLAGGED were blue
HALL_FLOOR = dict(long=1.0, deep=0.72, joint=0.02, wall=0.15, colours=((0.68, 0.60, 0.48), (0.64, 0.56, 0.44), (0.72, 0.64, 0.52)))

# --- the relief (DESIGN 7.13): the rise and the shelves are blurred into a few large forms, then shaped by a hand-placed skeleton of lines, exaggerated
# a ridge is raised along its line and a gully cut along its own: (the line's points, metres of lift or cut on the line, `reach` metres from the line where it ends)
# the ridges stop where the town begins (a lift of 8 to 15 m laid beside ways drawn for the old ground stood as a blank wall, judged on game shots 2026-12-12); over the town
# the summit is the crag on the old rise. A district drawn again with its ground (DESIGN 7.13) has its own lower lines: the middle is FORM;
# the church headland is a citadel rock with a cove
# cut 14 m on three sides (all chosen on paper 2026-12-12)
RIDGES = [
    ([(-70, -2), (-63, 2)], 15.3, 12.0),                                             # the main ridge, west: on the west cape only (run on to the headland, its end lifted the cemetery path 5 m)
    ([(-43, -9), (-46, -14), (-48, -18)], 9.2, 9.0),                                 # spur south-west: west of the harbour, from below the mule road's hairpin, not under the church
    ([(40, 18), (54, 6), (63, 2)], 9.2, 11.2),                                       # spur east: the olive cape
    ([(-22, 22), (-28, 34), (-32, 46)], 7.0, 9.0),                                   # the north lanes, west: past the lookout at the end of the upper lane to the north-west point
]
# the coves round the church headland, the citadel rock (DESIGN 7.13): plain V's with no tiers
COVES = [
    ([(-52, 40), (-51, 31), (-50, 24)], 14.0, 9.0),              # north: from the north sea up toward the cemetery's north wall, clear of the cellar's mound
    ([(-56, -20), (-52, -11), (-49, -4)], 14.0, 9.0),            # south-west: from the south sea up under the church's west end, west of the spur
    ([(-58, -3), (-63, -7), (-69, -9)], 14.0, 8.0),              # west: under the cliff stair, off the church
]
GULLIES = [
    ([(-24, -2), (-30, -16), (-36, -26)], 10.8, 7.8),            # between the town and the west headland
    ([(34, 10), (44, -6), (52, -16)], 8.1, 6.5),                 # between the town and the olive slope
] + COVES
# the profile across a line is (1 - distance / reach) ^ power: a ridge's power over 1 gives a narrow crest with long flanks, a gully's under 1 a V with a sharp floor
SKELETON = dict(blur=2.5, ridge_power=1.6, gully_power=0.8, coast=4.0)     # blur of the base (cells); the skeleton grows in over `coast` m from the shore
CRAG = dict(centre=(-4.0, 14.0), radius=14.0, lift=18.0, power=0.7)        # the summit crag, the island's landmark: it alone raises the summit 6 m (DESIGN 7.13)
# the skeleton and the tiers fade out near a planned way (ways.py): none within `near` m of one, all past `far` m (near, far); a way's own heights follow the ground under its
# line (carve.profile), so a way stays where the skeleton is faded out; the tiers stand further off (a riser is a wall of earth)
KEEP_WAYS = dict(skeleton=(2.5, 8.0), tiers=(4.0, 10.0))
# lines that hold the ground as a planned way does (terrain.way_distance) where no way runs: the church headland and the east cove were shaped with a way along
# each, and without them a cove cut 12 m into the headland under the church's west end; from the foot of the cliff stair into the headland and up under the
# church, the end under the church, and the rocks of the east cove from the quay's end to the olive terraces
HOLDS = [[(-64.0, -9.7), (-64.0, -5.5), (-57.0, -3.0)], [(-57.0, -3.0), (-44.0, -3.0), (-44.0, 6.5)], [(-44.0, 7.0), (-44.0, 9.6)],
         [(45.0, -26.746), (50, -26.5), (54, -22.0), (55, -17.0), (52.5, -11.5), (52.5, -5.5), (50.5, -0.5), (47, 4.0), (44, 8.5)]]
# the ways drawn again with the skeleton (DESIGN 7.13): the lanes along its lines of equal height, the stairs down its fall line, so the skeleton
# is not faded out under them (the tiers still are); on the church headland not the church road nor the bell stair (the cellar's mound)
WITH_SKELETON = ('northlow', 'northup', 'st_lanes_e', 'st_lanes_w', 'keeperstair', 'cliffpath_n', 'lighthouseroad', 'keeperpath',
                 'cemetery', 'cliffstair_w', 'upperarch_s')
# tiers: the hillside as a few big level tops with steep risers `rise` m apart, the riser `wall` m wide in plan; not in the terrace fields (grown by `fields` m), only above `low`..`high` m
TIERS = dict(rise=5.0, wall=1.6, blur=4.0, min_slope=0.05, fields=2.0, low=3.0, high=6.0)
# lines with no tiers within their reach, faded in over `TIER_FADE` m past it: the coves are plain V's of rock (5 m tiers
# read as boxes and blades on game shots, 2026-12-12)
TIER_FREE = [(line, reach) for line, cut, reach in COVES]
TIER_FADE = 3.0

# --- the cliffs (DESIGN 7.13, parts/cliffs.py): faces of rock of their own, not cells of the drawn ground. A cliff is a group of cells
# steeper than `limit` degrees (the slope where the body cannot stand and the map draws a cliff, town/plan.py), grown over the ground steeper than `edge` degrees
# when smoothed by `blur` cells (where the ground's map draws rock, GROUND rock_slope); it falls at least `drop` m and holds at least `cells` cells over the limit;
# it stays `above` m over the sea, `way` m from a way and `house` m from a house (DESIGN 7.13). The beds (BEDS below) dip `dip` m per metre to the east;
# the lines of the beds on a face are simplified within `simplify`; a level triangle larger than `flat` m^2 (across a bend of a line) is split at its middle.
# The rock that the market's art draws (art/market/terrain.py) lies in even beds `bed` m deep, each with a seam `seam` m high at its foot.
CLIFF = dict(limit=53.0, edge=35.0, blur=1.0, drop=2.0, cells=8, above=0.2, way=0.5, house=1.4,
             bed=1.1, dip=0.04, seam=0.18, simplify=0.05, flat=0.05)

# --- the beds of the rock (DESIGN 7.13, parts/beds.py): beds `thin` or `thick` m (`thin_share` of them thin; each its own, from `seed`) between the levels
# `span`; the planes of the beds bend by a wave of `wave` m (one standard deviation) over about `wave_size` m. `normal_blur`: metres the ground's slope is smoothed
# over where the shade of a rock asks for it.
BEDS = dict(seed=31, span=(-12.0, 75.0), thin=(0.45, 0.75), thick=(1.1, 1.8), thin_share=0.45, wave=0.5, wave_size=10.0, normal_blur=0.75)

# --- the loose rocks (DESIGN 7.13, parts/beds.py). KIT: `count` shapes, each a box cut by planes: one across each edge leaving `edge` (from,
# to) of the box's reach along its normal, one across each corner (`corner`), and `cuts` large cuts anywhere (`cut`), every plane out of true by `untrue`
# (the standard deviation of what is added to its unit normal); an edge is cut with the chance `edges`, a corner with `corners`.
# ROCKS: `tones` of the rock colour (mesh.P), one for each rock by chance, times `under` for a face that looks straight down to `top` for one that looks straight up, in `steps` steps.
KIT = dict(seed=41, count=12, edges=0.5, edge=(0.76, 0.92), corners=0.3, corner=(0.62, 0.82), cuts=1, cut=(0.55, 0.75), untrue=0.06)
ROCKS = dict(tones=(0.9, 1.0, 1.08), under=0.84, top=1.12, steps=5)
# the slots (x0, y0, x1, y1) between a wall and a bank that a body slides out of: no rock stands there (parts/clearance.py), since one rock dams a slot
OPEN_SLOTS = [(21.9, -2.6, 23.7, 3.2)]                  # east of the market hall

# --- the shade where rocks meet (parts/beds.py occlusion): the distances out from a face that are asked, in metres, and what each weighs; `least`: the shade where nothing
# of the sky is left, so that only a gap between rocks takes the deep tone and a face that merely looks down keeps its facets; a point more than
# `buried` m inside a neighbour is not drawn; the drawn rocks are cut into triangles of at most `side` m where the shade changes by more
# than `step` over them (twice as large elsewhere, and where all of it sees less than `deep` of the sky), whose corners hold the shade
CONTACT = dict(steps=(0.15, 0.4, 0.9, 1.8), weights=(0.3, 0.3, 0.25, 0.15), least=0.35, buried=0.03, side=0.7, step=0.25, deep=0.5)

# --- the rock of the cliffs (DESIGN 7.13; shaped by art/rock, stood on the island by parts/sculpted.py). `beds`: their thickness in metres from the level `from_` up to `to`, over and over; they rise
# `dip` m a metre east and north. Ground steeper than `steep` degrees and at least `drop` m high is rock, on the terraces only farther than `terrace` m from the line of a wall. A line of a bed is cut at squares of `square` m, and the blocks of a square draw
# their chances from its place. `cell`: metres between the points where the height of the rock is known. `colour` the stone's own colour; `crag` and `tones` that of the crag under the
# beacon and of its courses; `joints`: degrees from east to the first of the eight directions that a fallen boulder is turned to.
# `clear` (parts/clearance.py): `way`, `house`, `find`, `seat`, `plant`, `wall`: metres kept clear of each (a wall of a cut, from its line), but only by rock that rises to `below` m under its
# ground, counted in storeys of `storey` m (`root` m more under a plant, a bench or a find); `higher`: (metres over a way, metres kept clear of it from there up); `past`: how far beyond the
# ends of a wall of a cut no rock stands before the plane of its face
ROCK = dict(seed=9, beds=(1.3, 2.3, 1.1, 2.7, 1.6, 1.0, 2.4, 1.4), from_=-3.0, to=60.0, dip=(0.05, 0.03), steep=38.0, drop=1.8, terrace=1.0, square=12.0, cell=0.3, colour="#A89B87",
            crag="#A89B87", tones=(0.94, 1.0, 1.06), joints=12.0,
            clear=dict(storey=0.5, below=0.1, root=1.0, way=0.3, higher=((2.5, 0.7), (4.5, 1.1)), house=0.8, find=1.1, seat=1.8, plant=1.2, wall=0.6, past=1.2))

# --- the detail of the slopes (DESIGN 7.13, terrain.detail): smooth noise of `waves` ((size m, height m at one standard deviation), ...), faded in (from,
# to) metres off the ways, the houses, the terraces and the areas of art, over (from, to) metres of height at the shore, and out over
# (from, to) degrees of the ground's slope
DETAIL = dict(seed=53, waves=((2.5, 0.15), (5.0, 0.35)), gentle=(20.0, 32.0),
              way=(0.5, 2.5), house=(1.0, 2.0), terrace=(0.0, 1.0), art=(0.0, 2.0), shore=(0.3, 1.5))

# --- a tree and a loose stone stand on the lowest ground under their foot, and on none steeper than this many degrees across it (terrain.footing)
STEEP = 45.0

# --- the edges of the paths of the hills (DESIGN 7.13, parts/edges.py path_edges): the earth ways outside the town, `ways`, have no parapet; where the ground falls `fall` m or more within `reach` m of the edge, a kerb of dry stones of radius `kerb`, the next one
# `gap` m on and by chance `miss` none, `out` m past the edge; elsewhere a loose stone of radius loose[1] by chance loose[0] for each `step` m and side,
# `off` m (plus its radius) past the edge; a kerb stone lies on the ground, and where that is already `drop` m under the way there is none; each stone `rough`, `flat`, `sink` (as the boulders) in a tone of the rock's colour in `tone`
PATH_EDGE = dict(ways=('olive', 'muleroad', 'lighthouseroad', 'cliffpath_n', 'keeperpath'), fall=1.0, reach=2.0,
                 gap=(0.3, 1.2), miss=0.45, kerb=(0.08, 0.26), out=0.0, step=1.5, loose=(0.5, (0.06, 0.12)), off=(0.25, 0.8), rough=0.25, flat=0.5,
                 sink=0.35, tone=(0.95, 1.15), drop=0.2)

# --- the parapet of a lane over a drop (DESIGN 7.13, parts/edges.py parapets): a box for each `step` points of the way, its middle `off` m past the edge, where the ground there lies `least` m under
# the lane and `past` m further out `fall` m or more; `high` m over the lane, down to the ground but no more than `deep` m under it, `thick` m
PARAPET = dict(step=3, off=0.28, past=0.6, least=0.5, fall=1.0, high=0.9, deep=1.3, thick=0.32)

# --- the roads that lead somewhere (DESIGN 7.13, parts/edges.py road_walls): on the side where the ground falls `fall` m or more within `reach` m of the edge, a low
# wall `high` m over the road and `thick` m, `off` m past the edge, under a pale coping that slopes with the road; a piece from each `step`-th point of the way's line to
# the next. A gap of up to `bridge` pieces is closed, a run of fewer than `least` is left to the kerb. It goes `under` m into the lowest ground under it, at most `deep` m
# under the road. A run that ends in the open ends in a pier `pier` m square, `rise` m over the wall,
# under a cap `cap` m thick that stands `lip` m out; at a house, another way or a bank as high as the road it has none.
ROAD_WALL = dict(cap_tone=0.92, ways=('lighthouseroad', 'muleroad'), fall=0.5, reach=2.0, high=0.5, thick=0.34, off=0.04, step=3, bridge=4, least=2, under=0.25, deep=5.0, pier=0.46, rise=0.14, cap=0.07, lip=0.04)
# ... and down the middle of these roads what is left of an old paving (edges.road_flags): beds `bed` m long with `bare` m of bare earth between them, `half` m wide to each side of
# the middle, less by up to `ragged` of it by a slow curve and toward the two ends. A bed is one floor cut into stones that fit each other: a stone's middle stands `apart` m from the
# next (in the middle of the bed, at its rim) times a chance of its own (`mixed`: one spacing for all made a honeycomb); a share `cracked` of the larger ones is broken in two;
# `joint` m between two, the corners worn off by `worn` m (from, to). By chance `miss` a stone is gone (in the
# middle, at the rim). Its top is `over` m over the highest earth under it (from, to; the drawn ground lies up to 2 cm off the plan's: MESH), of one of the `colours`, which lie on
# the steps of mesh.COLOUR_STEP, one hue (a free tone is rounded in each channel by itself and comes out pink or yellow); the earth banks up to it, `bank` m wide, in the colour `side`,
# a little darker than the earth (nearly black, it read as the edge of a card). None where the ground is over `level` m off the road's height,
# nor where a stone would stand more than `proud` m out of the earth at a corner (the road bends or its fall changes there)
ROAD_FLAGS = dict(bed=(2.6, 5.2), bare=(1.6, 4.0), half=0.85, ragged=0.45, apart=(0.46, 0.20), mixed=(0.45, 1.5), cracked=0.4, joint=0.04, worn=(0.015, 0.05), miss=(0.08, 0.55), over=(0.012, 0.016), colours=((0.76, 0.72, 0.64), (0.72, 0.68, 0.60), (0.72, 0.68, 0.60), (0.68, 0.64, 0.56), (0.64, 0.60, 0.52)), bank=0.06, side=(0.60, 0.52, 0.40), level=0.15, proud=0.024)

# --- boulders at the foot of the rock (parts/boulders.py): one chance in each square of `spacing` m, `share` of them taken at the rock's edge and none
# `reach` m from it; on grass at least `below` m under the rock nearest, its radius and `way` m off what the rock keeps clear of (clearance.Clearance); a radius of `size` m (half at
# `reach`), `wide` and `flat` (from, to) of its length across and high, its length along a joint of the rock but for `turn` degrees, tipped by up to `tip` degrees, `sink` of its height under the ground
BOULDERS = dict(seed=61, spacing=0.7, share=0.8, reach=1.4, below=0.15, way=0.35, size=(0.25, 0.65), wide=(0.65, 0.95), flat=(0.5, 0.8), sink=0.3,
                turn=9.0, tip=10.0)
# the small stones between and before them (boulders.scree), where somebody walks past: within `way` m of a way, one chance in each square of `spacing` m, `share` of them taken in the middle of a
# heap and fewer round it (heaps of some `heap` m), none `reach` m from the rock; on bare ground, where people walk, none `bare` m from it. In the colour of the rock (ROCKSKIN)
SCREE = dict(seed=67, spacing=0.26, share=0.85, heap=0.9, reach=0.95, size=(0.06, 0.20), bare=0.6, way=6.0,
             rough=0.3, flat=0.75, sink=0.3, tone=(0.9, 1.12))

# --- the plants (DESIGN 6.13; parts/planting.py places them, art/plants/look.py models them, tools/map/town/plants.py writes them for the game)
# kinds: `shapes` how many prototypes; `crown` its radius and the heights of its base and top over the ground at size 1; `size` the smallest and the largest plant of
# the kind as a part of that; `trunk` radius, height of the fork, how far it bends, limbs into every mass or into the middle one only (None: no trunk), its colour;
# `tints` the greens of the leaves (sRGB, fitted by palette.ALBEDO); `slope` the steepest ground (degrees); `house`, `way`: metres from the trunk to a wall, to a way's edge
PLANTS = dict(
    seed=14, root=0.35,      # metres from the middle of a trunk that its foot takes
    kinds=dict(
        pine=dict(shapes=3, crown=dict(r=2.0, base=3.0, top=5.6), size=(0.85, 1.25), trunk=dict(r=0.17, fork=2.9, bend=0.35, limbs=True, colour=(0.48, 0.40, 0.33)),
                  tints=((0.31, 0.45, 0.25), (0.36, 0.49, 0.27)), slope=34.0, house=1.7, way=0.6),
        olive=dict(shapes=3, crown=dict(r=1.5, base=1.15, top=3.3), size=(0.85, 1.15), trunk=dict(r=0.15, fork=1.1, bend=0.25, limbs=True, colour=(0.52, 0.47, 0.40)),
                   tints=((0.50, 0.55, 0.44), (0.45, 0.51, 0.40)), pale=1.0, slope=20.0, house=1.5, way=1.2),
        cypress=dict(shapes=2, crown=dict(r=0.8, base=0.35, top=7.2), size=(0.8, 1.2), trunk=dict(r=0.14, fork=1.0, bend=0.0, limbs=False, colour=(0.46, 0.39, 0.33)),
                     tints=((0.26, 0.39, 0.24), (0.29, 0.42, 0.25)), slope=48.0, house=1.6, way=0.8),
        shrub=dict(shapes=3, crown=dict(r=0.85, base=-0.12, top=0.95), size=(0.7, 1.35), trunk=None,
                   tints=((0.38, 0.47, 0.27), (0.42, 0.50, 0.30), (0.33, 0.44, 0.24)), slope=62.0, house=0.55, way=0.55)),
    # groves: one tree at most in each square of `cell` m, kept with the chance `keep`: at the first of `tries` places that fits, inside `area` (None: anywhere), over `above` m
    groves=(
        dict(name='church', kind='cypress', area=[(-60, -5), (-24, -5), (-22, 1), (-40, 1), (-42, 0), (-48, 13), (-56, 10), (-62, 14)], above=5.0, cell=2.8, keep=0.8),
        dict(name='terrace', kind='olive', area=[(35, -8), (47, -10), (58, 0), (64, 10), (60, 18), (48, 22), (36, 22)], above=3.0, cell=3.8, keep=0.9),
        dict(name='vineyard', kind='olive', area=[(-62, 15), (-56, 15), (-44, 17), (-38, 24), (-30, 36), (-38, 40), (-50, 31), (-60, 21)], above=3.0, cell=3.6, keep=0.9),
        dict(name='shoulder', kind='pine', area=None, above=17.0, cell=4.2, keep=0.85),
        # shrubs where the walker looks and the rule of the shrubs below finds little: the keeper's path, the north of the church square, the west slope, the quay's end
        dict(name='keeper', kind='shrub', area=[(-1, 12), (4, 11), (9, 10), (15, 10), (15, 21), (9, 22), (1, 21)], above=17.0, cell=2.1, keep=0.6),
        dict(name='churchside', kind='shrub', area=[(-32, 8.5), (-28, 8.5), (-26, -1), (-22, -1), (-22, 14), (-32, 14)], above=17.0, cell=1.7, keep=0.9),
        dict(name='westslope', kind='shrub', area=[(-46, -9), (-37, -9), (-37, -1), (-46, 0)], above=5.0, cell=2.6, keep=0.6),
        dict(name='quayend', kind='shrub', area=[(48.8, -28), (56, -28), (56, -14), (48.8, -14)], above=0.8, cell=2.8, keep=0.6)),
    # trees put by hand where a street or the quay wants one: (kind, x, y, size)
    placed=(('pine', 48.0, -30.0, 1.05), ('pine', 55.0, -20.0, 1.0),       # one to each side of the slipway's crane as the quay sees it
            ('pine', 16.6, 17.2, 0.95),
            # low shrubs on the narrow verges of the keeper's path
            ('shrub', 4.1, 16.7, 0.65), ('shrub', 13.9, 15.8, 0.65),
            ('shrub', 41.2, 9.1, 0.7), ('shrub', 43.0, 10.6, 0.8),      # the slope beside the top of the olive path, where `bare` keeps the trees off
            ('shrub', -18.4, 29.6, 0.8),      # over the wall under the father's bench
            ('shrub', 40.15, 18.2, 0.75),      # the bank beside the foot of the olive path, past the end of the terrace's wall
            # olives where the banks of the courts (DESIGN 7.2) and the north valley are gentle enough
            ('olive', -40.7, -0.7, 0.93), ('olive', -42.7, -1.2, 0.87), ('olive', -1.6, 41.7, 0.93), ('olive', -6.3, 40.45, 0.9), ('olive', -1.8, 46.1, 1.0),
            ('olive', -5.6, 46.9, 1.07), ('olive', 11.7, 46.8, 1.0),
            ('olive', 54.4, 13.6, 1.0)),        # in place of the one taken from `bare`
    # low green that fills a bed between two walls (CUT_WALL `placed`) or a filled bank (HOLLOWS), by hand, for it stands nearer to walls and to its like than the rule lets any other: (kind, x, y, size)
    beds=(('shrub', -14.3, 30.35, 0.85), ('shrub', -15.5, 30.6, 1.25), ('shrub', -16.75, 30.85, 0.85), ('shrub', -18.3, 31.33, 0.85), ('shrub', -19.35, 31.42, 1.0),      # under the father's bench
          ('shrub', 3.4, -2.82, 0.9), ('shrub', 4.5, -2.42, 1.15), ('shrub', 5.65, -2.4, 1.35), ('shrub', 6.7, -2.42, 1.05),      # the hill at the west end of the market square
          ('shrub', 5.4, -1.15, 0.8), ('shrub', 6.65, -1.1, 0.95),      # and over it
          ('shrub', 1.7, 20.9, 1.0), ('shrub', 2.1, 19.95, 1.1), ('shrub', 3.7, 20.7, 1.35), ('shrub', 5.0, 20.5, 0.9)),      # the filled hollow
    # places the groves leave bare, so a view from a way keeps what it shows: (x, y, metres round it)
    bare=((39.4, 8.6, 2.8),        # the house of the upper lane seen from the top of the olive path
          (42.3, 16.0, 1.2),       # a block of rock beside the olive path, which a trunk would grow through
          (37.4, 1.1, 2.4)),       # the harbour seen from the head of the orchard's stair, over the upper terrace
    # plants on the paving, each in a holder (parts/tubs.py): (kind, x, y, size, holder, the way its long side runs in degrees from x). By walls, corners and the edges of a
    # square, clear of a door's axis, of the ways and of the views
    tubs=(('cypress', 12.2, -3.95, 0.32, 'pot', 0), ('cypress', 17.8, -3.95, 0.32, 'pot', 0),       # the market hall, to each side of its arch
          ('shrub', 10.0, -3.8, 0.42, 'planter', 0), ('shrub', 8.0, -8.75, 0.42, 'planter', 0),       # its blank wall; the edge over the quay
          ('shrub', 20.8, -3.9, 0.5, 'pot', 0), ('pine', 4.8, -8.3, 0.72, 'pit', 0),                   # between two stalls; the empty west end of the square
          ('cypress', -38.45, 6.45, 0.36, 'pot', 0), ('cypress', -35.4, 6.45, 0.36, 'pot', 0),         # the bell tower, to each side of its door
          ('shrub', -34.1, 7.95, 0.42, 'planter', 90), ('shrub', -35.9, 1.4, 0.5, 'pot', 0),           # the tower's east foot; the corner of the porch
          ('pine', -28.9, 0.6, 1.0, 'pit', 0),
          # one large tree in each court (DESIGN 7.2)
          ('pine', 37.0, 8.6, 1.2, 'seat', 0), ('pine', -9.9, -2.3, 1.0, 'seat', 0), ('pine', -31.85, -13.8, 1.25, 'seat', 0), ('pine', -18.3, 38.2, 1.12, 'seat', 0),
          ('pine', 13.0, 35.2, 1.12, 'seat', 0),
          ('shrub', -2.75, 18.75, 0.42, 'pot', 0)),      # the lighthouse's court, past the bench
    # metres. A pot: its radius at the rim and its height; a planter: long, wide and high, with plants at `at` along it; a pit: the side of its kerb and its height; a seat: a pit whose kerb is wide and high enough to sit on
    holders=dict(pot=dict(r=0.33, h=0.5, at=(0.0,)), planter=dict(long=1.5, wide=0.5, h=0.42, at=(-0.48, 0.0, 0.48)), pit=dict(side=1.3, kerb=0.14, h=0.12, at=(0.0,)), seat=dict(side=1.3, kerb=0.32, h=0.45, at=(0.0,)),
                 soil=0.06),       # the earth lies this far under the rim
    aisle=0.8,                     # metres a holder leaves free from the middle of a way at its height
    herbs=0.28,                    # the size of a shrub in a pot of a scene (parts/scenes.py planters)
    tries=8,
    apart=0.75,                    # two crowns stand at least this part of the sum of their radii apart
    head=2.0, beside=0.35,         # the crown of a tree hangs this high over a way, or stays this far off its edge, where the wall of a stair is
    find=1.4,                      # metres from a find to a trunk, so nothing to be looked at is grown over
    square=8.5, lighthouse=6.5, bench=3.8,     # metres kept open round the church square, the lighthouse and a bench
    sight=0.4,                     # metres a crown stays under or beside a line of sight that an overlook promises (sight.promised)
    # shrubs: one clump at most in each square of `cell` m, at the foot of rock and walls and along the ways: the best places of `habitat` over `least`, kept with the
    # chance `often` times the habitat there. `foot`: how fast the habitat falls with the distance (m) from rock, from a wall and from a way's edge, and its weight
    shrubs=dict(cell=4.0, least=0.25, often=0.38, above=1.6, gentle=(24.0, 40.0), foot=dict(rock=(0.9, 1.0), wall=(0.9, 1.0), way=(1.2, 0.75)), patch=9.0, bare=0.35))

# --- the flowers and the climbers (DESIGN 6.13, parts/planting.py flowers): plants of a pot, a box or a wall. Most stand where the art has made the pot or the wall for them
# (art/harbour/kit.py Builder.plant); `placed` are the others. The prototypes are art/plants/look.py's too: a wall is their plane y = 0 and they grow toward -y, `wide` along it, from `base`
# to `top` over their foot and `deep` out of it (metres at size 1)
FLOWERS = dict(
    seed=18,
    kinds=dict(
        bougainvillea=dict(shapes=2, wide=3.0, base=0.0, top=5.0, deep=0.62, tied=True, trunk=(0.40, 0.32, 0.25), tints=((0.32, 0.45, 0.26), (0.36, 0.49, 0.29)),
                           petals=((0.62, 0.36, 0.49),)),              # magenta, a step calmer than what 6.2 allows
        crest=dict(shapes=2, wide=2.0, base=-0.95, top=0.40, deep=0.70, tied=True, trunk=(0.40, 0.32, 0.25), tints=((0.32, 0.45, 0.26), (0.36, 0.49, 0.29)),
                   petals=((0.62, 0.36, 0.49),)),                      # a bougainvillea that falls over the edge of a wall or an arch; its foot is on the edge
        geraniums=dict(shapes=3, wide=1.15, base=-0.28, top=0.42, deep=0.36, tied=False, trunk=None, tints=((0.34, 0.48, 0.27), (0.38, 0.52, 0.30)),
                       petals=((0.85, 0.50, 0.60), (0.80, 0.38, 0.47), (0.84, 0.46, 0.41))),       # a box of 1 m; one colour for a house front
        geranium=dict(shapes=2, wide=0.62, base=-0.06, top=0.50, deep=0.31, tied=False, trunk=None, tints=((0.34, 0.48, 0.27), (0.38, 0.52, 0.30)),
                      petals=((0.85, 0.50, 0.60), (0.80, 0.38, 0.47), (0.84, 0.46, 0.41))),        # a pot with a rim of 0.2 m
        ivy=dict(shapes=2, wide=2.1, base=0.0, top=2.7, deep=0.34, tied=True, trunk=(0.38, 0.31, 0.24), tints=((0.25, 0.39, 0.24), (0.28, 0.42, 0.25)), petals=()),
        ivyfall=dict(shapes=2, wide=0.8, base=-0.95, top=0.25, deep=0.42, tied=True, trunk=None, tints=((0.28, 0.42, 0.25), (0.32, 0.46, 0.28)), petals=()),      # from a pot, over its rim
        curtain=dict(shapes=3, wide=2.3, base=-1.35, top=0.30, deep=0.55, tied=True, trunk=None, tints=((0.35, 0.45, 0.23), (0.40, 0.48, 0.27)),
                     petals=((0.80, 0.50, 0.58), (0.62, 0.50, 0.70))),    # what falls over the top of a terrace wall, its strands of unequal length; its foot is on the edge
        spires=dict(shapes=3, wide=0.95, base=-0.04, top=0.95, deep=0.42, tied=False, trunk=None, tints=((0.38, 0.45, 0.28), (0.34, 0.42, 0.24)),
                    petals=((0.52, 0.45, 0.66), (0.72, 0.49, 0.61))),     # upright spikes of flowers over a low tuft: the border at the foot of a wall or a rock
        carpet=dict(shapes=2, wide=1.7, base=-0.06, top=0.34, deep=0.62, tied=False, trunk=None, tints=((0.36, 0.44, 0.23), (0.32, 0.41, 0.22)),
                    petals=((0.84, 0.56, 0.62), (0.85, 0.67, 0.26)))),    # a low mat that spreads from the foot of a rock over the ground
    # by hand, on bare walls: (kind, x, y, z of the foot, the way the wall faces in degrees from x, size, the colour of the flowers)
    placed=(('ivy', 1.42, -3.9, 10.2, -4.9, 0.8, 0),        # the gable at the west end of the market square, over the steps
            ('ivy', 18.02, -19.0, 2.0, 178.3, 0.75, 0),       # the wall beside the quay's stair
            ('ivy', 12.18, -12.6, 6.0, 0.7, 1.0, 0),          # the bare end over the sea stair
            ('ivy', -40.9, 9.08, 24.3, 90.0, 1.0, 0)),       # the foot of the church's north wall
    # borders of low plants along the foot of a rock or a wall: `line` where it runs, `kinds` drawn from in turn with their colour of flowers; one plant in
    # each `every` m, moved up to `wander` m, one in `gap` left out, so the row is no hedge. None stands in a way (its stem `way` m from the edge), within `find` m of a find, in a
    # house or in the foot of rock under one, or on ground steeper than `steep` degrees. `size` of a line in place of the common one: the foot of the lighthouse is seen from the road under it, the bank from the market
    borders=dict(every=0.55, wander=0.22, gap=0.15, size=(0.85, 1.35), way=0.12, find=1.0, house=0.12, steep=52.0,
                 lines=(dict(name='churchrock', line=((-32.4, 12.3), (-30.6, 11.2), (-29.2, 9.9), (-27.7, 8.6), (-26.6, 7.6)), kinds=(('spires', 0), ('carpet', 0), ('spires', 1), ('carpet', 1))),
                        dict(name='churchroad', line=((-26.5, 0.4), (-26.2, 1.8), (-25.7, 2.7), (-24.6, 2.9)), kinds=(('carpet', 0), ('spires', 0), ('carpet', 1))),
                        dict(name='lighthouse', size=(0.6, 0.95), line=((1.8, 16.4), (1.45, 17.2), (1.2, 18.2), (0.55, 19.05), (-0.4, 19.6)), kinds=(('spires', 0), ('carpet', 1), ('spires', 1), ('carpet', 0))),
                        dict(name='stallbank', size=(0.7, 1.25), line=((29.6, -8.8), (30.2, -7.0), (30.7, -5.6), (31.0, -4.6)), kinds=(('carpet', 0), ('spires', 0), ('carpet', 1), ('carpet', 0))),
                        dict(name='stallmid', size=(0.9, 1.4), line=((31.4, -8.9), (31.7, -7.4), (32.0, -5.6)), kinds=(('carpet', 1), ('carpet', 0), ('carpet', 0))),
                        dict(name='stallwall', size=(0.75, 1.35), line=((33.0, -9.0), (32.9, -6.6), (32.9, -4.6)), kinds=(('spires', 1), ('carpet', 1), ('spires', 0), ('carpet', 0))))),
    # what falls over the top of the walls of the terraces (parts/terraces.py) and of the orchard, only where a way passes within `way` m, which is where it is seen: a place every
    # `every` m along a wall of at least `least` m, taken with the chance `often`; it hangs down `reach` of the wall at most, and keeps `clear` m from a way
    falls=dict(way=5.0, every=2.0, often=0.5, least=0.9, reach=0.85, size=(0.55, 1.15), clear=0.5, find=1.2, kinds=(('curtain', 0), ('curtain', 1), ('ivyfall', 0), ('curtain', 0))),
    # what grows on the ledges of the rock (parts/sculpted.py): one place in each square of `cell` m, `flat`: how much the rock may rise or fall round it, taken with the chance `often`.
    # It keeps `clear` m from a way in plan and is at most `near` m from one, where it is seen, `above` m over the sea; the shrubs are `shrub` of their size and stand `sunk` m deep
    ledges=dict(cell=1.5, often=0.60, flat=0.30, clear=0.6, near=10.0, above=2.5, size=(0.7, 1.2), shrub=(0.5, 0.9), sunk=0.2,
                stands=(('shrub', 0), ('carpet', 0), ('shrub', 0), ('spires', 0), ('carpet', 1))),
)

# --- the grass (DESIGN 6.13, parts/grass.py): tufts of blades on the ground of the kind grass, metres and radians
GRASS = dict(
    seed=16,
    square=8.0, per=40,        # the tufts are drawn by squares of this side; at most `per` x `per` tufts in one, one in each cell of 0.2 m
    into_earth=0.30,           # a tuft may stand this far inside the edge of a stair of the hills: it hides the edge
    edge=-0.20,                # the middle of a tuft lies at most this far outside the grass of the map, whose edge the shader moves; it folds the blades that then stand on another kind
    house=0.08,                # from the plinth of a house
    door=dict(wide=1.7, deep=1.5),      # the ground left bare before a door
    doors=((-40.0, 18.1, 0.0, -1.0),),  # the doors that are no part of a house's plan, (x, y, the way out): the cellar's
    front=1.7,                 # before the whole front of a house made by hand, whose door stands where its art puts it
    find=0.8,                  # round a find
    off=0.10,                  # a tuft stands on the ground as drawn; where the mesh lies further than this from the height field it stands on something else, and none grows
    above=1.6,                 # over the sea, as the shrubs
    slope=40.0,                # degrees
    # what is drawn on the ground (rocks, kerbs, walls, props, paving laid as art) keeps the tufts off: its triangles between `under` and `over` m of the ground, in cells of `cell` m
    cover=dict(cell=0.1, under=-0.05, over=0.5), thing=0.06,
    bed=0.15,                  # from the rim of a terrace of the orchard or of the cellar's mound, solids with grass on their tops
    # a clump: every tuft within its radius of one middle in a grid of `per` x `per` in a square. `radius`: in a thin and in a thick patch, more at a `foot` and along an `edge` of
    # the grass; `spread`: the part of it that is drawn; one in `bare` is missing in a thin patch, fewer in a thick one. It is high in the middle and lower by `dome` at its rim, its blades lean
    # out (`lean`) and all one way (`comb`): soft masses with calm ground between them
    clump=dict(per=8, radius=(0.22, 0.48), foot=0.22, edge=0.50, spread=(0.7, 1.3), bare=0.45, lean=0.55, comb=0.20, dome=0.45, height=(0.75, 1.25)),
    full=0.92,                 # the chance of a tuft in a clump
    alone=(0.50, 4),           # a tuft with fewer than this many others within this many metres is left out: a lone one reads as a chip on the ground
    patch=2.5,                 # the size of the patches of thick and high grass
    foot=0.45,                 # the grass is higher and thicker at the foot of rock, walls and things, less by e over this
    rim=dict(fall=0.25, lean=0.35),     # along an edge of the grass the blades lean out over it (radians), less by e over `fall`: they break its line
    height=dict(low=0.19, high=0.40, foot=0.08, trodden=0.20, limits=(0.07, 0.60)),   # of a blade: in a thin and in a thick patch, more at a foot, the part lost beside a way
    trodden=0.7,               # from the edge of a way: the grass is lower
    ears=0.035,                # the part of the tufts of a thick patch that carry ears of seed
    radius=0.17, least_radius=0.04, edge_reach=0.16,     # of the foot of a tuft, less where the grass is narrow: thin tufts on the verges
    sink=0.02,                 # the foot lies this far in the ground
    # the rim of the church square, in every state: clumps of tufts where the paving ends (`centre` and `radius` of PAVED church, `at` m inside it, moved up to `wander`), a clump every
    # `every` m of the rim, one in `gap` left out, on ground within `level` m of the square
    rim_of=dict(at=0.18, wander=0.24, every=0.75, gap=0.25, tufts=(4, 9), spread=0.22, height=(0.15, 0.36), radius=0.12, level=0.03),
)

# --- dry-stone terraces (the macere of the Cinque Terre): (polygon, the rise of one terrace); the steps follow the slope; a step is a built dry-stone wall where its tread is wide enough (TERRACE_WALL below)
TERRACES = [
    ([(34, -4), (46, -8), (54, 0), (55, 14), (48, 22), (38, 22), (36, 12)], 1.5),                                  # the olive terraces on the east slope
    ([(-20, 39), (-6, 40.5), (14, 40), (26, 37), (32, 33), (28, 43), (12, 47), (-6, 47), (-20, 45)], 1.4),          # the gardens of the north face
    ([(-62, 15), (-56, 15), (-44, 17), (-38, 24), (-30, 36), (-38, 40), (-50, 31), (-60, 21)], 1.5),               # the vineyard under the cemetery
    ([(-8, 20), (-2, 26), (14, 27), (22, 22), (16, 16), (6, 24), (-4, 22)], 1.2),                                  # the keeper's gardens over the upper lane
]
TERRACE = dict(above=3.0, blur=2.0, lift=0.15, fade=3.0)   # only over `above` m; the blur (cells) of the ground whose lines of equal height the steps follow; the tread's lift; fade in from the field's edge
# ground that a square, a way or a house has cut or filled by more than this many metres is no terrace any more: what is steep there is a cliff (terrain.cut_terraces)
TERRACE_CUT = 0.5
# the step from one tread to the next is a built dry-stone wall (DESIGN 7.13, parts/terraces.py), not a riser of the height field: its line is the step's
# line of equal height. Metres. `front`, `back`: the face at its top and the back of the wall from that line (the ground's step lies between them: `slide`); `batter`: how far the face
# leans back for a metre of height; `foot`: how far the face goes under the lower tread; `shade`: the shaded band at its foot; the cap is `cap` over the upper tread, `cap_thick` thick,
# `overhang` past the face. A wall stands where the step, read at the point of the grid nearest to `tread` m to each side of its line (half a cell's diagonal and a little: a point
# on that side), is at least `low` high (a wall, DESIGN 7.4) and is still as the terraces left
# it (within `uncut`: a way's cut or a house's eases the step into a slope, where a wall would stand on nothing), `way` from the edge of a way and `house` from a house; its line
# is simplified within `simplify`, sampled every `every` m and kept in pieces of at least `length`.
TERRACE_WALL = dict(front=0.3, back=0.3, batter=0.1, foot=0.3, shade=0.3, cap=0.1, cap_thick=0.14, overhang=0.05, low=0.45, way=1.0, house=0.5,
                    tread=0.36, uncut=0.05, simplify=0.05, every=1.0, length=1.5,
                    # the ground's vertices within `slide` m of a wall are pulled in plan to its face or its back, so the step of the ground lies inside the wall: the
                    # grid of 0.5 m puts the step anywhere within 0.71 m of the line (a cell's diagonal); on a level tread the pull changes no height that is seen
                    slide=0.75,
                    # a step without a wall is a slope (terraces.ease): smoothed over `ease` m within `ease_reach` m of its line, where the ground falls no more than `ease_most` m
                    ease=0.9, ease_reach=2.0, ease_most=2.2,
                    # the cap is of slabs about `slab` m long, laid up to `uneven` m out of line, their edges broken `chamfer` m wide, each in a tone between the two of `slab_tone`
                    slab=0.85, uneven=0.012, chamfer=0.022, slab_tone=(0.94, 1.05),
                    plant=0.8,                    # a plant stands at least this far from the line of a wall (parts/planting.py): clear of its face and its cap
                    tone=dict(face=0.9, cap=1.0, shade=0.7))     # of the stone colour (mesh.P): the face, the pale cap, the shaded foot
# where a way is cut into a bank a wall of the same make holds it (parts/cutwalls.py), its line `off` m past the edge of the way, rounded over `round` m and then straight within `simplify`, a point at least
# every `every` m, in pieces of at least `length`: where the ground rises `rise` m or more within `reach` m, and at most `most` m high; behind it a ledge `ledge` m deep; `house`, `flight`, `plant`: metres kept
# off each, `ground`: off a house, whose floor is laid on the ground round it, the ground keeps its height; `placed`: the walls the rule does not find, from a over the corners `by` to b with the bank on the left, the ground level `front` m
# before them, `low` and `top` one height, that at each end or that at each corner, `house` where the ground behind it goes on to a house (under 0: and under its floor), `ledge` where there is no room for the common one, `alone` where it is the wall of a flight too, which gets none of its own before it, `onto` where the built wall goes on from b into a post that is no part of the ground's plan, `dressed` the flight in whose stone it is built (flights.stairs_of) where it meets the walls of that, `flush` where its cap is level with the way it holds, whose edge it is; `bare` where nothing hangs over its top (FLOWERS falls); `batter`: less than a terrace's, for its face is higher and its foot must stay off the way
# a free end, with no other wall and no side of a flight within `near` m, goes round a corner into the bank (cutwalls.winged) where the bank past it lies more than `turn_high` m under its top: in
# steps of `turn_step` m, `turn` m at most, its foot `turn_foot` m deeper than the lowest ground beside it, `turn_off` m off the houses, the ways and the other walls
CUT_WALL = dict(off=0.75, sag=1.5, round=0.8, simplify=0.3, every=1.6, length=2.2, rise=1.2, reach=1.6, most=4.2, ledge=1.0, house=0.3, ground=1.3, flight=0.45, plant=1.8, batter=0.06,
                turn=2.4, turn_step=0.4, turn_off=0.45, turn_high=0.4, turn_foot=0.3, near=0.5,
                placed=(dict(a=(29.0, -12.45), b=(33.8, -12.45), low=5.1, top=7.1, front=1.3),        # the lane over the roofs of the sheds, left of the little stair
                        dict(a=(-3.42, -6.15), b=(-2.0, -4.9), low=(8.6, 9.6), top=11.6, front=1.2),          # the court over the west steps
                        dict(a=(-2.0, -4.95), b=(-1.96, -3.25), low=(9.6, 10.9), top=(11.6, 11.95), front=0.3, ledge=0.3),      # the hall lane, up to its own wall: a gutter is left before the house across the market path
                        dict(a=(-14.2, -7.95), b=(-11.15, -7.85), low=7.0, top=11.2, front=0.6),       # the house over the landing of the net-loft passage
                        dict(a=(-11.15, -7.85), b=(-11.1, -5.4), low=(7.0, 7.9), top=11.6, front=0.7, alone=True),      # the court over the first of the west steps
                        dict(a=(-11.1, -5.45), b=(-6.05, -5.45), low=(7.9, 9.9), top=11.6, front=0.7, alone=True),
                        dict(a=(-6.3, -5.9), b=(-6.3, -4.8), low=(9.8, 11.0), top=11.6, front=0.3, alone=True, flush=True),      # and beside the last of them, where the flight turns north
                        dict(a=(-8.18, -8.0), b=(-3.9, -7.9), low=(7.05, 8.15), top=(9.7, 10.65), front=0.95, ledge=0.3, alone=True),
                        dict(a=(-3.9, -8.35), b=(-3.42, -6.15), low=(8.15, 8.6), top=(10.65, 11.2), front=1.5, ledge=0.3, alone=True),      # the turn of the west steps over the lane
                        dict(a=(-7.95, -10.4), b=(-7.6, -12.9), low=(6.7, 5.4), top=(7.25, 7.35), front=0.6, flush=True),      # the lane beside the last treads of the passage, right and left
                        dict(a=(-11.15, -12.3), b=(-11.2, -10.35), low=(5.8, 6.6), top=7.03, front=0.6, flush=True),
                        dict(a=(19.0, 33.94), b=(13.0, 33.56), low=13.2, top=17.5, front=0.3),        # the flight over the path to the north landing
                        dict(a=(5.8, 34.45), by=((5.8, 34.95), (4.9, 34.95), (0.0, 34.95)), b=(-4.95, 34.9), low=(13.9, 13.2, 13.2, 13.4, 13.6), top=(15.8, 15.8, 16.3, 17.6, 17.8), front=0.5, ledge=0.6),      # the flight to the lighthouse over the lower north lane, its top rising with the flight
                        dict(a=(20.4, 30.95), by=((17.15, 30.95),), b=(17.15, 30.15), low=(16.5, 18.6, 19.3), top=19.95, front=0.3, flush=True),      # the upper north lane over the steps of the well, round to their head
                        dict(a=(-30.7, -4.05), b=(-25.4, -0.65), low=(15.7, 18.3), top=24.6, front=0.6),     # the church square over the mule road
                        dict(a=(-4.3, 2.2), b=(0.8, 2.6), low=13.2, top=17.2, front=1.2),        # the lane over the court of the west steps
                        dict(a=(37.1, -13.75), b=(39.6, -13.75), low=4.4, top=5.9, front=0.6),        # the lane right of the little stair
                        dict(a=(29.6, -8.7), b=(29.6, -6.4), low=(7.1, 8.8), top=(9.0, 9.8), front=0.8),      # the stair to the stalls, over the bank beside it
                        dict(a=(10.5, 34.4), b=(8.45, 33.1), low=(13.2, 14.4), top=16.8, front=0.5),      # on from the path to the north landing, round to its stair
                        dict(a=(8.45, 33.1), b=(8.45, 31.6), low=14.6, top=(16.8, 17.8), front=0.4),
                        dict(a=(-13.2, 30.6), by=((-13.5, 30.9), (-16.3, 31.12)), b=(-20.95, 32.4), low=(20.4, 20.4, 20.2, 20.2), top=(21.4, 21.4, 21.3, 21.3), front=0.6, ledge=1.0, bare=True),      # the upper north way under the look-out, in two steps: the lower one as high as a chest, round the corner to the keeper's stair, a bed behind it
                        dict(a=(-13.79, 29.61), by=((-14.0, 30.0), (-16.0, 30.0), (-19.6, 30.95)), b=(-21.6, 32.52), low=(22.6, 21.4, 21.3, 21.3, 21.0), top=(24.0, 24.0, 24.0, 22.8, 22.2), front=0.9, ledge=0.6, bare=True),      # and the upper one behind the bed, under the shelf of the bench; on to the wall west of it
                        dict(a=(-10.91, 32.13), by=((-12.36, 30.48), (-12.6, 30.62), (-13.3, 30.62)), b=(-13.84, 29.66), low=(20.2, 20.2, 20.2, 20.3, 21.3), top=(20.93, 22.22, 22.3, 22.58, 23.05), front=0.45, ledge=0.3, alone=True, flush=True, bare=True),      # the keeper's timber stair stands on a wall: under its string the cut ground showed as smeared rock
                        dict(a=(-2.7, 27.5), by=((-2.98, 27.5),), b=(-4.3, 26.2), low=20.2, top=24.4, front=0.3),      # the west end of the wall on the same way, on into the rock
                        dict(a=(17.35, -9.25), by=((26.6, -9.25), (26.6, -9.95), (28.6, -9.95)), b=(28.6, -9.2), low=(7.2, 7.08, 7.08, 7.1, 7.1), top=8.2, front=0.4, ledge=0.3, flush=True),      # the market square over the warehouse lane, round the foot of the stair of the stalls
                        dict(a=(12.6, 39.1), b=(10.8, 39.1), low=11.7, top=13.2, front=2.2, ledge=1.0, house=-1.0, flush=True),      # the lower north lane before the house over the cliff path, whose stair goes down beside it
                        dict(a=(-0.75, 30.72), b=(-1.3, 31.15), onto=(-1.58, 31.37), dressed='st_lanes_w', low=18.3, top=20.2, front=0.5, ledge=0.3, flush=True),      # the upper north lane, on to the lower pier of the steps to the lighthouse
                        dict(a=(8.5, 37.5), b=(8.5, 38.75), low=(12.7, 12.2), top=13.2, front=0.3, ledge=0.6, flush=True),      # the lower north lane beside the first steps of the cliff path, bare earth cut to the treads
                        dict(a=(8.15, 16.1), b=(8.1, 17.25), low=(38.0, 38.5), top=39.0, front=0.2, ledge=0.5, flush=True),      # the court of the lighthouse over the last steps of the keeper's path, on from the pier of their wall
                        dict(a=(-38.5, 18.0), b=(-38.5, 15.7), low=(22.9, 23.9), top=(24.05, 24.5), front=0.5, flush=True),      # the bank over the bell stair, which stood 1.4 m high beside the treads as bare ground; its top falls with the ground behind it, or its ledge stood over that as a ridge
                        dict(a=(-24.4, -20.7), b=(-22.2, -20.7), low=1.0, top=3.4, front=0.6, ledge=0.8, house=-1.0),      # the garden between two houses of the quay, which came down to the paving as a ramp of grass
                        dict(a=(19.24, 40.76), by=((19.89, 44.4), (12.6, 45.69)), b=(11.8, 41.16), low=(11.1, 6.6, 7.0, 11.2), top=11.7, front=0.6, ledge=1.8, house=-1.0),      # under shira, whose sea side stood 4.6 m over the slope: a shelf that takes 3 m of it
                        dict(a=(2.75, -4.35), by=((3.6, -3.3),), b=(7.75, -2.95), low=(8.9, 8.4, 8.3), top=(9.7, 9.5, 9.5), front=0.5, ledge=1.1, bare=True),      # the hill at the west end of the market square in two steps, a bed between them: the lower wall
                        dict(a=(2.6, -2.35), by=((3.7, -1.95),), b=(7.75, -1.55), low=(10.6, 9.5, 9.5), top=(11.6, 11.5, 11.3), front=0.8, ledge=1.0, bare=True)))      # and the upper one
# where the ground itself is the face of a bank beside a way (parts/banks.py): steeper than `steep` degrees, within `reach` m of the way in plan and `up` m in height, the ground rising less
# than `most` m within `window` m, in pieces of `area` m2 and `high` m or more,
# the share `sheer` of them steeper than `upright` degrees, bent no more than `bend` (0 a plane, 1 a ring). One within `held` m of a house or a wall of a cut is laid stone, another bare rock. The coping of a laid one, on a brim that falls less than `fall` m to a metre, `clear` m off a way that is not `high` m under it: slabs `thick` m, `over` m over the brim, `proud` m before it and `deep` m behind, on brims of `length` m or more, straight within `simplify` m
BANKS = dict(steep=52.0, reach=2.5, up=6.0, most=6.0, window=1.0, area=4.0, high=1.2, upright=70.0, sheer=0.70, bend=0.25, held=1.5, clear=0.3, fall=0.7, thick=0.14, over=0.07, proud=0.06, deep=0.28, length=1.5, simplify=0.12,
             leave=((-30.0, -45.0, 60.0, -5.0), (-14.0, -5.0, -3.0, -1.0), (3.0, 11.0, 7.6, 15.6), (-16.6, 27.0, -11.0, 31.6)))      # boxes (x0, y0, x1, y1) left as they are: under the look-out beside the keeper's stair, which is sculpted rock (SCULPTED); the harbour and the head of the west steps, whose walls are placed by hand (CUT_WALL `placed`); the slope at the tower, no bank
# room for the rock beside a way (DESIGN 7.13, parts/setback.py): a cliff higher than a bank may be (BANKS most) that rises `rise` m or more over the ground within `back` m of it, not `close` m past
# the edge of a way, is cut to the lowest ground within `back` m, with the points round it that stand `rest` m over theirs, out to `reach` m from the way; under a house only where the cliff goes on
# `under` m or more below it; `wall`: metres kept off the line of a wall of a cut. The boxes of BANKS `leave` are left as they are here too
SETBACK = dict(back=1.5, rise=1.5, rest=0.3, close=0.6, reach=2.3, under=5.0, wall=1.3)
# the hillside between gentle ground and cliff (too steep to walk or build on, too gentle to be a cliff) is stepped too, except beside a way
STEEP_TERRACE = dict(lo=28.0, hi=56.0, rise=1.7, above=3.0, blur=2.0, grow=2.0, road_reach=3.5)

# --- the sea bed: falls from the coast, level below FLOOR (the town file draws it as one plane)
SEA = dict(floor=-4.0, top=-1.0, fall=0.5, curve=0.04, land_min=0.05)

# --- the cut of a house: the ground is made level at its door inside the footprint and eased back to the slope over `margin` m round it (world.build_world);
# only the buildings with a room or an art of their own are cut so (world.on_plinth): a house of the plan stands on a plinth and leaves the ground as it is
HOUSE_CUT = dict(margin=1.4, reach=2.5)
# no ground lies over the floor inside a house on a plinth (world.clear_fronts), but within `rim` m of its side and back walls, and there too within `front` m of the front wall:
# the door stands back in the wall, and the hill under the house lay in it. Up to `sill` m before the front wall a hump of less than `hump` m over the floor is levelled too
UNDER_HOUSE = dict(front=1.2, rim=0.75, sill=0.6, hump=0.3)
# --- the stone plinth of a house of the plan (DESIGN 7.13, houses.plinth_line): its face `out` m outside the walls, from the foot of the
# walls up to `height` m over the floor, and where the ground is higher in level courses of `rise` m over that; cut every `step` m along a wall; ground up to `slack` m over the floor asks for no course. At the door it stops at the floor, a
# step of `door` m to each side of the door's middle. Where the ground lies more than `deep` m under the floor the house stands over a drop, on a foot of the same stone
# up to `deep` m under the floor, `rock_out` m out at its top and leaning out `rock_batter` m for a metre down, at most `rock_max` m out (under 1.2 m, the reach of houses.wall_foot, so its foot is
# under the ground) (houses.plinth). Its colour is the base course's (spec.PLAIN base), its ledge `ledge` times as bright, its foot `foot` times; no foot within `way` m of the edge of a way, where its wall stands.
# A house that was cut into the hill has a foot of stone where the ground beside a wall lies over its floor (houses.hill_feet): asked of the drawn wall by a ray from `before` m off the stone,
# the wall not deeper than `flat` m behind the stone's back; `run` segments together or none, and none where the ground stays under `least` m over the floor; its top at least `over` m over the ground, its foot `sunk` m under the ground.
PLINTH = dict(height=0.6, rise=0.6, slack=0.15, out=0.12, step=0.5, door=0.7, deep=2.5, rock_out=0.35, rock_batter=0.08, rock_max=1.0,
              ledge=1.12, foot=0.92, way=0.32,
              before=0.05, flat=0.07, sunk=0.3, run=5, over=0.5, least=1.5, gap=0.6, none=('shed3',))
# and none in a gap between two houses narrower than `gap` m, nor at the houses `none`, by their tag: beside the east stair it stood as a square of masonry on the plaster, over the wall of the stair
# where a lane crosses a flight that climbs on through it: beside the flight the lane falls to the treads over `ease` m (carve.ease_crossings)
CROSSING = [dict(flight='seastair', lane='lowlane', ease=1.5)]
# where a way passes a house closer than that margin, the cut dug a slot between the way's edge and the wall, metres under the way; ground within `way` m of the edge
# of a way and within the margin of a house is filled back up to `under` m under the way's height, and never higher than `eave` m under the eave of that house: a way
# that looks down on a roof keeps a drop to it; a drop deeper than `deep` m is kept too (carve.fill_beside)
BESIDE = dict(way=1.5, under=0.2, eave=1.5, deep=3.0)
# the buildings with a bank behind them so near that a body falling in between was wedged: the ground within `deep` m of the back wall and up to `past` m past its
# ends is filled to `under` m under the bank where it lies more than `held` m (a wall, DESIGN 7.4) under it (carve.fill_behind). The ground's cells do
# not end on the wall's line: an apron of stone `wide` m out from the wall, its top `lip` m over the filled ground and its edge `edge` m deep, covers the seam, a piece every `step` m
# (parts/edges.py aprons)
BEHIND = dict(of=('quay_west', 'shed1', 'shed2', 'hall'), deep=1.4, past=0.3, under=0.2, held=1.35,
              wide=0.65, lip=0.04, edge=0.9, step=0.5)
# the fill behind the west houses of the quay (BEHIND) ends at their corners, and there the mule road stood over a bare step of 6 to 7 m: a wall of dry stone
# from its foot under the lowest ground up to a parapet holds the road at each: from a to b (the middle line of the wall, xy), its `foot` and `top`; all are `thick` m
# with a `coping` that stands `lip` out on both sides
HOLDING_WALL = dict(thick=0.5, coping=0.1, lip=0.06)
HOLDING_WALLS = [dict(a=(-21.95, -14.0), b=(-24.2, -14.25), foot=3.2, top=11.5),       # west of the west house, over the west quay
                 dict(a=(-17.4, -13.05), b=(-15.1, -12.93), foot=0.8, top=9.1)]         # the gap between the west house and the store
# --- the cut of a way (carve.cut, carve.profile): a shoulder `street` m wide beside a street or a ramp, `other` m beside the rest, eased back to the ground; a
# corridor `corridor` m past its edge that a later way's shoulder does not change; a stair level `flight` m past its edges (the diagonal of a cell). Its heights: the ground under its line blurred over `blur` m, each pinned end
# pulling it over `pull` m (at most half the way), each hint over `hint` m
WAY_CUT = dict(street=2.6, other=1.7, corridor=0.2, flight=0.7, blur=3.0, pull=12.0, hint=7.0)
# the step of the ground at the edge of a way on the drawn form (carve.way_slide): where it changes by `least` m or more across the line `edge` m past the way's edge (its paving ends there: GROUND pave_wider),
# the points of the grid within `reach` m of that line are pulled in plan, those of the way to the line and those beside it to `wide` m past it
WAY_SLIDE = dict(edge=0.15, wide=0.2, least=0.35, reach=0.5)
WAY_STEP = 0.5             # metres: a way's line is sampled at this step (carve.profile), so its point i lies i * WAY_STEP along it (lots.stall_houses)
# the squares made level before the ways, each eased back to the ground over its margin in metres (carve.run)
SQUARE_EASE = dict(square=1.8, hall=1.6, church=2.5)
# --- paving in the map of the kinds (ground.py) besides the ways and the quay: the market square as a box (x0, y0, x1, y1), the church square as a circle
PAVED = dict(square=(3.5, -9.2, 26.5, -3.2), church=((-33.0, 4.0), 7.5))
# --- places made level after the houses (world.build_world), each eased back to the ground over `ease` m: the tower's pad; the court before the upper hall's
# door (`side` m each side of its stair, to `short` m before the stair's top); the orchard's terraces cut `under` m under their tops; the square carried on to the end wall of the
# west house of the stall stair (x0, y0, x1, y1), whose store stands on it: the rock between them buried its door and its lantern; the quay carried on before the
# door of the lock keeper's hut (x0, y0, x1, y1), where the foot of the hill lay on its step and against the wall. `court_wall` (x0, y0, x1, y1): under the wall of the lighthouse's court
# beside its road the court's ground ends, or the slope down to the road came out through the face of the wall
LEVEL = dict(lighthouse_ease=2.0, court_wall=(2.4, 15.9, 2.6, 17.1), court_side=1.6, court_short=0.3, court_ease=0.8, orchard_under=1.2, orchard_ease=0.5, stall_front=(22.4, -4.1, 26.6, -2.4), stall_ease=0.3,
             hut_front=(-24.6, -25.4, -21.8, -21.4), hut_ease=1.8)
# the lookouts whose bench has no level ground of its own: the middle of the bench (x, y) of each overlook, off its way; a shelf of `size` m (along the bench, across it) is made
# level there at the height of the way beside it, eased back over `ease` m (world.lookout_shelves)
LOOKOUT = dict(at=dict(o3=(-5.8, 25.5), o4=(-28.7, 37.25), o5=(-57.8, 1.9), o6=(3.4, 50.3)), size=(3.2, 2.0), ease=1.0)
# the father's bench half way up the keeper's stair (finds.py `keeper bench`): its shelf outside the turn, level with the tread beside it, reached through a gap in the wall beside the flight:
# the way, the shelf's middle (x, y), its size (along the flight, across it), the way the seat looks (radians, 0 the south), how far behind the shelf's middle the bench stands, the ease,
# how wide the gap is at the least
STAIR_SEAT = dict(way='keeperstair', at=(-15.03, 28.69), size=(2.8, 2.3), facing=0.853, back=0.35, ease=1.2, mouth=1.0)
# hollows between a road and what stands over it, filled so that the bank goes on from the road's edge without a drop and so without a parapet: their outline (x, y); the fill starts `under` m under the road
# beside it and rises `rise` m to a metre away from it, smoothed over `blur` m, and takes only what lies under it (carve.fill_hollows)
HOLLOWS = dict(under=0.05, rise=0.16, blur=0.6,
               of=(((-0.5, 22.6), (5.0, 22.6), (7.4, 19.6), (6.2, 16.3), (2.3, 15.9), (-0.5, 19.6)),))      # under the court of the lighthouse, inside the bend of its road: 2 m deep, bare rock
SEA_RING = 5.5             # metres: the ground is drawn this far out from the coast: there the sea bed is level (terrain.SEA_FLOOR)
SHORE = dict(step=0.1)     # metres: one step of the distance from the coast that the town file holds for the glowing sea (DESIGN 6.6): a byte a point of the grid, 0 on land, at most 255 steps

# --- the lots (lots.py; DESIGN 7.1, 7.2): where the houses that the plan does not name stand. Metres.
# a house of the lots has no floor under `low` m (the quay row stands on the quay); it does not touch a way and `corridor` m past its edge (lots.build), and the check
# that no house stands on a way counts `check` m, a little less (lots.on_a_way)
LOT = dict(low=1.5, corridor=0.25, check=0.2)
# the roofs of the houses of the lots, drawn from this list: its repeats are the odds (the fill houses draw from it less its first gable); all pitched, mostly
# hipped and gabled, a few mansards (DESIGN 6.12)
LOT_ROOFS = ('gable', 'gable', 'gable', 'mansard', 'hip', 'gable', 'hip')
# zones in which houses fill the gaps between the lanes: (polygon, chance); none on the north face, which is the lanes' gardens
FILL_ZONES = [([(-34, -12), (-34, 3), (-22, 7.8), (-14, 6), (-8, -1), (-12, -8), (-20, -14)], 1.0),
              ([(-62, -4), (-62, 16), (-46, 24), (-31, 24), (-28, 12), (-27, -2), (-46, -8)], 1.0),     # the saddle
              ([(-50, -20), (-24, -20), (-22, -8), (-32, -4), (-48, -6)], 0.7),
              ([(30, -12), (52, -12), (50, -2), (38, 2), (30, 0)], 0.6),
              ([(8, 6), (36, 4), (40, 12), (30, 19), (14, 17), (8, 12)], 1.0)]           # the borgo over the hall lane
# a fill house (lots.fill): its place is the middle of a cell of a grid of `cell` m, moved up to `jitter` m each way; it stands only `street` m (from, to) from the nearest
# street, `width` by `depth` m (drawn), with the ground at its middle within `drop` m of its floor (the street's height); its eave one of `eaves` over the floor;
# later houses keep `apart` m from it
FILL = dict(cell=1.7, jitter=0.8, street=(4.0, 11.0), width=(4.6, 6.6), depth=(4.6, 6.2), drop=4.5, eaves=(6.0, 6.0, 9.0), apart=0.4)
# what the lots keep clear (lots.build): the market square (x0, y0, x1, y1); the bell stair's cellar and `bellstair` m round its room (west, south of the stair's foot,
# east, north); `orchard` m round the orchard's terraces; `named` m round the buildings the plan names; the edges of two coves (x0, y0, x1, y1), the cliff
# over the head of the south-west cove under the church's west end and the rocks of the east cove under the olive terraces
LOT_KEEP = dict(square=(3.5, -9.0, 26.5, -3.5), bellstair=(1.5, 1.0, 1.5, 1.5), orchard=0.5, named=0.5,
                coves=((-54.0, -8.0, -42.0, -2.0), (50.5, -7.5, 56.0, 4.0)))

# --- the kinds of ground (DESIGN 7.13): a map of TEXEL m over BOX, written into the town file and read by the terrain's shader, which draws each kind's colour
# (palette.GROUND) and cuts the edges between kinds like a brush. The order of KINDS is the number of a kind in the map.
GROUND = dict(
    texel=0.25,
    kinds=('grass', 'rock', 'wall', 'sand', 'earth', 'paving', 'stair', 'quay', 'lane'),
    rock_slope=42.0,       # degrees: rock where the ground, smoothed over `slope_blur` m, is steeper
    slope_blur=1.5,        # metres, the sigma of that smoothing: rock and grass change over metres, not from cell to cell
    verge=1.5,             # metres from a way: there rock is only what is steeper than `rock_slope` itself, not smoothed: the slope at the foot of a cliff was drawn as teeth of rock on the path
    wall_slope=45.0,       # degrees: on a terrace, ground steeper than this (not smoothed) is the riser, a dry-stone wall
    wall_reach=0.8,        # metres from the line of a wall that stands there (terraces.plan); a riser farther from any is a bank of grass
    sand_under=0.9,        # metres of height: sand and tide rock under it
    # banks (x0, y0, x1, y1) that stay earth and grass where a cell is steeper than a cliff's edge: beside the stall stair single steep cells were drawn as beds of rock
    # over a dark slope, plates with spikes between the stair and the wall of the mule road
    banks=((28.8, -9.6, 33.4, -3.6), (26.2, -5.4, 27.2, -2.9), (-16.6, 27.6, -10.0, 32.0)),      # (the last: the brim of the look-out over the keeper's stair); a filled hollow (HOLLOWS) is one too
    # and where the paving of a way wider than its steps lay bare beside them, in points: grey sand like the quay's stone; grass stood there as two green wedges (the foot of the little stair to the shed roofs)
    beside_steps=((33.2, -15.45, 34.45, -13.8), (36.45, -15.45, 38.4, -13.8)),
    before_doors=(((44.3, -24.8), (44.1, -23.0), (49.6, -24.3), (49.2, -26.0)),),      # paving before a house where the paving of the quay ends short of its door: grass came up to the sill of the east store
    bank_under=0.1,        # metres: the grass of a bank goes this far under the ends of the steps
    pave_wider=0.15,       # metres: paving and the stone of a stair reach this far past the edge of their way
    stair_ends=0.6,        # metres: ... and the stone of a stair ends this far before the ends of its way
    earth_narrower=0.2,    # metres: an earth path is this much narrower than its way on each side
    # the ways outside the town, of earth (the olive path, the mule, church and lighthouse roads, the paths to the cliffs, the upper north way and the ways at the graves); the `lanes` that run through the courts are of grey sand like
    # them, every other way is paved
    earth=('olive', 'muleroad', 'churchroad', 'lighthouseroad', 'cliffpath_n', 'keeperpath', 'm_ruin', 'northup', 'cemetery', 'upperarch_s', 'upperarch_n'),
    lanes=('halllane', 'northlow'),
    # where earth or sand runs up to the foot of rock the grass comes back: a strip `wide` m from the rock, more or less by `wander` m over some `size` m, `most` m at most, none where it is under `least` or the rock stands less than `above` m over it.
    # Before, the face stood on the bare ground along one clean line, beside stairs whose every stone is drawn
    # the worn middle of a way that is no stair: `share` of its half width, more or less by `wander` over some `size` m, so it narrows and breaks off here and there
    worn=dict(seed=72, share=0.42, wander=0.22, size=1.6, flag=128),       # `flag`: added to the brush of a texel, whose own is under it
    foot=dict(seed=71, wide=0.55, wander=0.2, most=0.85, size=1.1, least=0.2, above=0.3),
)
# how the shader draws the map (written into the town file with it, src/render/GroundMap.h)
BRUSH = dict(grass=0.3, rock=0.3, wall=0.1, sand=0.3, earth=0.3, paving=0.12, stair=0.04, quay=0.04, lane=0.12)   # metres: how far a little noise moves the edge of a
#                                                                                                       kind; an edge takes the smaller of its two kinds (ground.brushes)
BRUSH_STEEP = (45.0, 0.03)  # degrees, metres: on ground steeper than this an edge is moved this far at most (moved in plan it runs metres up a face)
BRUSH_WAVE = 0.8           # metres: the size of the lumps of that noise
BLEND = 0.04               # metres: the width of the blend across an edge, a crisp line (a hard 0.5 m edge read as blocks, a 0.5 m blend as smeared)
GREYER = (8.0, 30.0)       # metres of height: the grass is warm under the first and greyer over the second (palette.GROUND grass, grass_high)
SCRUB = dict(size=10.0, share=0.7)    # patches of scrub on the grass: their size in metres, how much of the scrub colour at the middle of one

# --- the mesh of the ground (DESIGN 7.13, island/ground.py triangles): squares of the grid of heights merged where the ground is plain, in a
# restricted quadtree (no square beside one less than half its size) whose edges are stitched at their midpoints, so no crack opens between squares of two sizes
MESH = dict(
    error=0.02,            # metres: how far the mesh may lie above or below the height field on land; the finds and props stand on the height field
    sea_error=0.3,         # metres: the same under the water, where the whole square lies deeper than `sea_under`; the bed is seen only through the sea
    sea_under=-1.0,        # metres of height
    top=32,                # cells: the side of the largest square (16 m), a power of two
)
