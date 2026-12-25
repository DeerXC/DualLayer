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
# the foot of a stair that rises from the quay (`ways`): the quay is raised under it `side` m to each side of the stair and from `back` m before its first point
# UNITS: metres: a flight as it is drawn (parts/blocks.py flight_treads): the riser it aims at (the rise is divided into whole risers nearest to it), the tread's top
# over the ramp, the step the ground is read at along the line, the length the line's direction is taken over at a tread's edge, the going a tread keeps
# at its narrow side on a curve, and how often the turn is spread to its neighbours at most to keep it
STAIR = dict(riser=0.17, lift=0.02, sample=0.05, smooth=1.2, hold=0.2, passes=400, even=1.0, round=2.0, least=1.2, narrow=0.1, taper=1.5, under=0.15, side_under=0.2, nose=(0.03, 0.05))   # (`under`: how far under the ramp the drawn ground lies below the treads, ground.under_flights; `side_under`: how far a drawn side of a flight goes into the ground; `nose`: how far the edge of a tread stands out over its riser, and how high it is; `even`: the length the ground's pitch is evened over; `round`: the length a corner of the way's line is rounded over for the treads; `least`: the width a flight keeps on its sharpest turn, tried in steps of `narrow` a side; `taper`: a flight is as narrow as its narrowest place within this far)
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

# --- the relief (DESIGN 7.13): the rise and the shelves are blurred into a few large forms, then shaped by a hand-placed skeleton of lines, exaggerated as in A Short Hike
# a ridge is raised along its line and a gully cut along its own: (the line's points, metres of lift or cut on the line, `reach` metres from the line where it ends)
# the ridges stop where the town begins (a lift of 8 to 15 m laid beside ways drawn for the old ground stood as a blank wall, judged on game shots 2026-12-12); over the town
# the summit is the crag on the old rise. A district drawn again with its ground (DESIGN 7.13) has its own lower lines: the north lanes lie in one bowl
# to the north landing between a ridge at each end; the summit stands over a notch at the saddle, raised by the crag; the church headland is a citadel rock with a cove
# cut 14 m on three sides (all chosen on paper 2026-12-12)
RIDGES = [
    ([(-70, -2), (-63, 2)], 15.3, 12.0),                                             # the main ridge, west: on the west cape only (run on to the headland, its end lifted the cemetery path 5 m)
    ([(38, 28), (48, 30), (58, 24)], 15.3, 15.4),                                    # the main ridge, east: past the north lanes to the north-east cape
    ([(-43, -9), (-46, -14), (-48, -18)], 9.2, 9.0),                                 # spur south-west: west of the harbour, from below the mule road's hairpin, not under the church
    ([(40, 18), (54, 6), (63, 2)], 9.2, 11.2),                                       # spur east: the olive cape
    ([(-22, 22), (-28, 34), (-32, 46)], 7.0, 9.0),                                   # the north lanes, west: past the lookout at the end of the upper lane to the north-west point
    ([(20, 20), (29, 30), (38, 28)], 6.0, 10.0),                                     # the north lanes, east: the summit's shoulder to the main ridge, the lower lane over its col
]
NOTCH = ([(-22, 22), (-21, 15), (-21.5, 9)], 16.0, 13.0)       # the notch at the saddle (DESIGN 7.13): west of the lighthouse road, its east flank down to the road
                                                                # (10 m of reach left a fin of rock between them)
# the coves round the church headland, the citadel rock (DESIGN 7.13): plain V's with no tiers
COVES = [
    ([(-52, 40), (-51, 31), (-50, 24)], 14.0, 9.0),              # north: from the north sea up toward the cemetery's north wall, clear of the cellar's mound
    ([(-56, -20), (-52, -11), (-49, -4)], 14.0, 9.0),            # south-west: from the south sea up under the church's west end, west of the spur
    ([(-58, -3), (-63, -7), (-69, -9)], 14.0, 8.0),              # west: under the cliff stair, off the church
]
GULLIES = [
    ([(-24, -2), (-30, -16), (-36, -26)], 10.8, 7.8),            # between the town and the west headland
    ([(34, 10), (44, -6), (52, -16)], 8.1, 6.5),                 # between the town and the olive slope
    ([(3, 22), (3, 36), (5, 52)], 7.5, 17.0),                    # the north lanes' bowl: its floor the cliff path to the north landing
    NOTCH,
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
# is not faded out under them (the tiers still are); on the church headland not the church road (the notch's flank is beside it) nor the bell stair (the cellar's mound)
WITH_SKELETON = ('northlow', 'northup', 'st_lanes_e', 'st_lanes_w', 'keeperstair', 'cliffpath_n', 'lighthouseroad', 'keeperpath',
                 'cemetery', 'cliffstair_w', 'upperarch_s')
# tiers: the hillside as a few big level tops with steep risers `rise` m apart, the riser `wall` m wide in plan; not in the terrace fields (grown by `fields` m), only above `low`..`high` m
TIERS = dict(rise=5.0, wall=1.6, blur=4.0, min_slope=0.05, fields=2.0, low=3.0, high=6.0)
# lines with no tiers within their reach, faded in over `TIER_FADE` m past it: the notch and the coves are plain V's of rock (the notch's 5 m tiers read as boxes and blades
# on game shots, 2026-12-12)
TIER_FREE = [(NOTCH[0], NOTCH[2])] + [(line, reach) for line, cut, reach in COVES]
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
# `span`; the planes of the beds bend by a wave of `wave` m (one standard deviation) over about `wave_size` m. The face a block is turned to is the ground's
# normal blurred over `normal_blur` m; rocks stand on rock from none at `gentle`[0] degrees to all at `gentle`[1] (gentle rock is plain).
BEDS = dict(seed=31, span=(-12.0, 75.0), thin=(0.45, 0.75), thick=(1.1, 1.8), thin_share=0.45, wave=0.5, wave_size=10.0,
            normal_blur=0.75, gentle=(35.0, 50.0))

# --- the rocks on the steep rock (DESIGN 7.13, parts/beds.py). KIT: `count` shapes, each a box cut by planes: one across each edge leaving `edge` (from,
# to) of the box's reach along its normal, one across each corner (`corner`), and `cuts` large cuts anywhere (`cut`), every plane out of true by `untrue`
# (the standard deviation of what is added to its unit normal); an edge is cut with the chance `edges`, a corner with `corners`.
# ROCKS: one point of chance for each `per` m^2 of rock steeper than BEDS gentle shows by `least`; `sizes`: (share, from, to) m, a rock's length, the long
# ones first, at most `room`[1] times the metres to the nearest way or house less `room`[0]; its height is `high` (from, to) of its length, or with the chance `pillars`[0] a pillar of `pillars`[1:] of it, and its depth
# `deep` of the smaller of the two; `sunk` of its depth is in the face; two rocks keep `apart` of the sum of their lengths; turned out of true by up to `turn` degrees
# (about the face's normal, its upright, its length); `tones` of the rock colour (mesh.P), one for each rock by chance, times `under` for a face that looks straight down to `top` for one
# that looks straight up, in `steps` steps.
KIT = dict(seed=41, count=12, edges=0.4, edge=(0.6, 0.86), corners=0.45, corner=(0.55, 0.8), cuts=5, cut=(0.55, 0.85), untrue=0.2)
ROCKS = dict(seed=37, per=0.42, least=0.35, sizes=((0.14, 3.2, 5.0), (0.42, 1.5, 3.0), (0.44, 0.4, 0.9)), room=(1.0, 1.4), high=(0.55, 1.0), pillars=(0.22, 1.3, 1.9),
             deep=(0.7, 1.0), sunk=0.62, apart=0.36, turn=(8.0, 12.0, 8.0), tones=(0.9, 1.0, 1.08), under=0.84, top=1.12, steps=5)

# the rocks on the feet of rock under the houses (parts/houses.py rock_feet): what differs from ROCKS. The large ones are smaller, since a foot is as wide as its
# house; none is a pillar, which would hang on the wall; and more of them is in the face and they stand closer, so the foot reads as one outcrop and not as a wall with stones on it
FOOT_ROCKS = dict(seed=43, per=0.9, sizes=((0.3, 1.6, 2.6), (0.45, 0.8, 1.5), (0.25, 0.4, 0.7)), room=(0.6, 1.2), pillars=(0.0, 1.3, 1.9), sunk=0.66, apart=0.24)
# the rocks on the rock within `reach` m of a way in plan: what differs from ROCKS. A cliff that stands at the edge of a road is no distance from it in plan, so there the height over the way
# counts too, less `head` m: the lower part of the wall stays plain, and small stones begin over it; from a house they keep `house` m more than from a way. They are small and close, since a large one was a blank slab again
ROAD_ROCKS = dict(seed=48, reach=4.0, head=1.2, per=0.3, sizes=((0.35, 1.1, 1.8), (0.45, 0.7, 1.1), (0.2, 0.4, 0.7)), room=(0.3, 1.4), house=0.7, pillars=(0.1, 1.3, 1.6), sunk=0.6, apart=0.26)
# --- the shade where rocks meet (parts/beds.py occlusion): the distances out from a face that are asked, in metres, and what each weighs; `least`: the shade where nothing
# of the sky is left, so that only a gap between rocks takes the deep tone and a face that merely looks down keeps its facets; a point more than
# `buried` m inside a neighbour is not drawn; the drawn rocks are cut into triangles of at most `side` m where the shade changes by more
# than `step` over them (twice as large elsewhere, and where all of it sees less than `deep` of the sky), whose corners hold the shade
CONTACT = dict(steps=(0.15, 0.4, 0.9, 1.8), weights=(0.3, 0.3, 0.25, 0.15), least=0.35, buried=0.03, side=0.7, step=0.25, deep=0.5)

# --- the detail of the slopes (DESIGN 7.13, terrain.detail): smooth noise of `waves` ((size m, height m at one standard deviation), ...), faded in (from,
# to) metres off the ways, the houses, the terraces and the areas of art, over (from, to) metres of height at the shore, and out over
# (from, to) degrees of the ground's slope
DETAIL = dict(seed=53, waves=((2.5, 0.15), (5.0, 0.35)), gentle=(20.0, 32.0),
              way=(0.5, 2.5), house=(1.0, 2.0), terrace=(0.0, 1.0), art=(0.0, 2.0), shore=(0.3, 1.5))

# --- a tree and a loose stone stand on the lowest ground under their foot, and on none steeper than this many degrees across it (terrain.footing)
STEEP = 45.0

# --- the edges of the paths of the hills (DESIGN 7.13, parts/edges.py path_edges): the earth ways outside the town, `ways`, have no walls but within
# `shrine` m of a shrine set in one; where the ground falls `fall` m or more within `reach` m of the edge, a kerb of dry stones of radius `kerb`, the next one
# `gap` m on and by chance `miss` none, `out` m past the edge; elsewhere a loose stone of radius loose[1] by chance loose[0] for each `step` m and side,
# `off` m (plus its radius) past the edge; a kerb stone lies on the ground, and where that is already `drop` m under the way there is none; each stone `rough`, `flat`, `sink` (as the boulders) in a tone of the rock's colour in `tone`
PATH_EDGE = dict(ways=('olive', 'muleroad', 'lighthouseroad', 'cliffpath_n', 'keeperpath'), fall=1.0, reach=2.0,
                 gap=(0.3, 1.2), miss=0.45, kerb=(0.08, 0.26), out=0.0, step=1.5, loose=(0.5, (0.06, 0.12)), off=(0.25, 0.8), rough=0.25, flat=0.5,
                 sink=0.35, tone=(0.95, 1.15), shrine=2.5, drop=0.2)

# --- the roads that lead somewhere (DESIGN 7.13, parts/edges.py road_walls): on the side where the ground falls `fall` m or more within `reach` m of the edge, a low
# wall `high` m over the road and `thick` m, `off` m past the edge, under a pale coping that slopes with the road; a piece from each `step`-th point of the way's line to
# the next. A gap of up to `bridge` pieces is closed, a run of fewer than `least` is left to the kerb. It goes `under` m into the lowest ground under it, at most `deep` m
# under the road. A run that ends in the open ends in a pier `pier` m square, `rise` m over the wall,
# under a cap `cap` m thick that stands `lip` m out; at a house, another way or a bank as high as the road it has none.
ROAD_WALL = dict(ways=('lighthouseroad', 'muleroad'), fall=0.5, reach=2.0, high=0.5, thick=0.34, off=0.04, step=3, bridge=4, least=2, under=0.25, deep=5.0, pier=0.46, rise=0.14, cap=0.07, lip=0.04)
# ... and down the middle of these roads two rows of worn flags in the earth (edges.road_flags): a flag `wide` m and `long` m (from, to), `joint` m from the next, turned by up to
# `turn` rad and moved by up to `off` m across; its corners worn off by `worn` of its half sizes (from, to); its top `over` m over the highest earth under it (from, to; the
# drawn ground lies up to 2 cm off the plan's: MESH), in a tone of the stone's colour in `tone`; by chance `miss` none, nor where the ground is over `level` m off the road's height
ROAD_FLAGS = dict(wide=(0.36, 0.58), long=(0.4, 0.8), joint=0.05, turn=0.12, off=0.05, worn=(0.25, 0.6), over=(0.02, 0.032), tone=(0.9, 1.02), miss=0.12, level=0.15)

# --- boulders at the foot of the rock (parts/boulders.py): one chance in each square of `spacing` m, `share` of them taken at the rock's edge and none
# `reach` m from it; on grass at least `below` m under the rock nearest, its radius and `way` m off a way's cells and `house` m off a house; a radius of `size` m (half at
# `reach`), `wide` and `flat` (from, to) of its length across and high, tipped by up to `tip` degrees, `sink` of its height under the ground
BOULDERS = dict(seed=61, spacing=0.9, share=0.8, reach=3.0, below=0.15, way=1.5, house=0.8, size=(0.25, 0.65), wide=(0.65, 0.95), flat=(0.5, 0.8), sink=0.3,
                tip=14.0)

# --- the plants (DESIGN 6.13; parts/planting.py places them, art/plants/look.py models them, tools/map/town/plants.py writes them for the game)
# kinds: `shapes` how many prototypes; `crown` its radius and the heights of its base and top over the ground at size 1; `size` the smallest and the largest plant of
# the kind as a part of that; `trunk` radius, height of the fork, how far it bends, limbs into every mass or into the middle one only (None: no trunk), its colour;
# `tints` the greens of the leaves (sRGB, fitted by palette.ALBEDO); `slope` the steepest ground (degrees); `house`, `way`: metres from the trunk to a wall, to a way's edge
PLANTS = dict(
    seed=14, root=0.35,      # metres from the middle of a trunk that its foot takes
    kinds=dict(
        pine=dict(shapes=3, crown=dict(r=2.0, base=3.0, top=5.6), size=(0.85, 1.25), trunk=dict(r=0.17, fork=2.9, bend=0.35, limbs=True, colour=(0.36, 0.26, 0.20)),
                  tints=((0.31, 0.45, 0.25), (0.36, 0.49, 0.27)), slope=34.0, house=1.7, way=0.6),
        olive=dict(shapes=3, crown=dict(r=1.5, base=1.15, top=3.3), size=(0.85, 1.15), trunk=dict(r=0.15, fork=1.1, bend=0.25, limbs=True, colour=(0.42, 0.36, 0.29)),
                   tints=((0.50, 0.55, 0.44), (0.45, 0.51, 0.40)), pale=1.0, slope=20.0, house=1.5, way=1.2),
        cypress=dict(shapes=2, crown=dict(r=0.8, base=0.35, top=7.2), size=(0.8, 1.2), trunk=dict(r=0.14, fork=1.0, bend=0.0, limbs=False, colour=(0.36, 0.28, 0.22)),
                     tints=((0.26, 0.39, 0.24), (0.29, 0.42, 0.25)), slope=48.0, house=1.6, way=0.8),
        shrub=dict(shapes=3, crown=dict(r=0.85, base=-0.12, top=0.95), size=(0.7, 1.35), trunk=None,
                   tints=((0.38, 0.47, 0.27), (0.42, 0.50, 0.30), (0.33, 0.44, 0.24)), slope=62.0, house=0.55, way=0.55)),
    # groves: one tree at most in each square of `cell` m, kept with the chance `keep`: at the first of `tries` places that fits, inside `area` (None: anywhere), over `above` m
    groves=(
        dict(name='church', kind='cypress', area=[(-60, -5), (-24, -5), (-22, 1), (-40, 1), (-42, 0), (-48, 13), (-56, 10), (-62, 14)], above=5.0, cell=2.8, keep=0.8),
        dict(name='terrace', kind='olive', area=[(35, -8), (47, -10), (58, 0), (64, 10), (60, 18), (48, 22), (36, 22)], above=3.0, cell=3.8, keep=0.9),
        dict(name='vineyard', kind='olive', area=[(-62, 15), (-56, 15), (-44, 17), (-38, 24), (-30, 36), (-38, 40), (-50, 31), (-60, 21)], above=3.0, cell=3.6, keep=0.9),
        dict(name='shoulder', kind='pine', area=None, above=17.0, cell=5.0, keep=0.7),
        # shrubs where the walker looks and the rule of the shrubs below finds little: the keeper's path, the north of the church square, the west slope, the quay's end
        dict(name='keeper', kind='shrub', area=[(-1, 12), (4, 11), (9, 10), (15, 10), (15, 21), (9, 22), (1, 21)], above=17.0, cell=2.1, keep=0.6),
        dict(name='churchside', kind='shrub', area=[(-32, 8.5), (-28, 8.5), (-26, -1), (-22, -1), (-22, 14), (-32, 14)], above=17.0, cell=1.7, keep=0.9),
        dict(name='westslope', kind='shrub', area=[(-46, -9), (-37, -9), (-37, -1), (-46, 0)], above=5.0, cell=2.6, keep=0.6),
        dict(name='quayend', kind='shrub', area=[(48.8, -28), (56, -28), (56, -14), (48.8, -14)], above=0.8, cell=2.8, keep=0.6)),
    # trees put by hand where a street or the quay wants one: (kind, x, y, size)
    placed=(('pine', 48.0, -30.0, 1.05), ('pine', 55.0, -20.0, 1.0),       # one to each side of the slipway's crane as the quay sees it
            ('pine', 13.4, 17.2, 0.95),
            # low shrubs on the narrow verges of the keeper's path
            ('shrub', 4.4, 17.0, 0.65), ('shrub', 4.5, 19.0, 0.6), ('shrub', 0.6, 15.8, 0.7), ('shrub', -1.2, 17.2, 0.8), ('shrub', 1.0, 11.2, 0.7), ('shrub', 12.4, 13.4, 0.65),
            ('shrub', 41.4, 8.7, 0.7), ('shrub', 43.0, 10.6, 0.8),      # the slope beside the top of the olive path, where `bare` keeps the trees off
            ('olive', 58.0, 13.0, 1.0)),        # in place of the one taken from `bare`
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
          ('pine', -28.9, 0.6, 0.72, 'pit', 0)),                                                      # shade in the empty corner of the church square
    # metres. A pot: its radius at the rim and its height; a planter: long, wide and high, with plants at `at` along it; a pit: the side of its kerb and its height
    holders=dict(pot=dict(r=0.33, h=0.5, at=(0.0,)), planter=dict(long=1.5, wide=0.5, h=0.42, at=(-0.48, 0.0, 0.48)), pit=dict(side=1.3, kerb=0.14, h=0.12, at=(0.0,)),
                 soil=0.06),       # the earth lies this far under the rim
    aisle=0.8,                     # metres a holder leaves free from the middle of a way at its height
    herbs=0.28,                    # the size of a shrub in a pot of a scene (parts/scenes.py planters)
    tries=8,
    apart=0.75,                    # two crowns stand at least this part of the sum of their radii apart
    find=1.4,                      # metres from a find to a trunk, so nothing to be looked at is grown over
    square=8.5, lighthouse=6.5, bench=3.8,     # metres kept open round the church square, the lighthouse and a bench
    sight=0.4,                     # metres a crown stays under or beside a line of sight that an overlook promises (sight.promised)
    # shrubs: one clump at most in each square of `cell` m, at the foot of rock and walls and along the ways: the best places of `habitat` over `least`, kept with the
    # chance `often` times the habitat there. `foot`: how fast the habitat falls with the distance (m) from rock, from a wall and from a way's edge, and its weight
    shrubs=dict(cell=4.0, least=0.25, often=0.15, above=1.6, gentle=(24.0, 40.0), foot=dict(rock=(0.9, 1.0), wall=(0.9, 1.0), way=(1.2, 0.75)), patch=9.0, bare=0.35))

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
            ('ivy', -40.9, 9.08, 24.3, 90.0, 1.0, 0)),       # the foot of the church's north wall
    # borders of low plants along the foot of a rock or a wall: `line` where it runs, `kinds` drawn from in turn with their colour of flowers; one plant in
    # each `every` m, moved up to `wander` m, one in `gap` left out, so the row is no hedge. None stands in a way (its stem `way` m from the edge), within `find` m of a find, in a
    # house, or on ground steeper than `steep` degrees. `size` of a line in place of the common one: the foot of the lighthouse is seen from the road under it, the bank from the market
    borders=dict(every=0.55, wander=0.22, gap=0.15, size=(0.85, 1.35), way=0.12, find=1.0, house=0.12, steep=52.0,
                 lines=(dict(name='churchrock', line=((-32.4, 12.3), (-30.6, 11.2), (-29.2, 9.9), (-27.7, 8.6), (-26.6, 7.6)), kinds=(('spires', 0), ('carpet', 0), ('spires', 1), ('carpet', 1))),
                        dict(name='churchroad', line=((-26.5, 0.4), (-26.2, 1.8), (-25.7, 2.7), (-24.6, 2.9)), kinds=(('carpet', 0), ('spires', 0), ('carpet', 1))),
                        dict(name='lighthouse', size=(1.0, 1.55), line=((1.5, 15.3), (2.4, 15.25), (3.6, 15.9), (4.8, 16.9), (5.8, 18.1), (6.0, 19.6)), kinds=(('spires', 0), ('carpet', 1), ('spires', 1), ('carpet', 0))),
                        dict(name='stallbank', size=(0.7, 1.25), line=((29.6, -8.8), (30.2, -7.0), (30.7, -5.6), (31.0, -4.6)), kinds=(('carpet', 0), ('spires', 0), ('carpet', 1), ('carpet', 0))),
                        dict(name='stallmid', size=(0.9, 1.4), line=((31.4, -8.9), (31.7, -7.4), (32.0, -5.6)), kinds=(('carpet', 1), ('carpet', 0), ('carpet', 0))),
                        dict(name='stallwall', size=(0.75, 1.35), line=((33.0, -9.0), (32.9, -6.6), (32.9, -4.6)), kinds=(('spires', 1), ('carpet', 1), ('spires', 0), ('carpet', 0))),
                        dict(name='stallfoot', line=((23.6, -3.0), (24.75, -3.25)), kinds=(('spires', 0), ('spires', 1))))),
    # what falls over the top of the walls of the terraces (parts/terraces.py) and of the orchard, only where a way passes within `way` m, which is where it is seen: a place every
    # `every` m along a wall of at least `least` m, taken with the chance `often`; it hangs down `reach` of the wall at most, and keeps `clear` m from a way
    falls=dict(way=5.0, every=2.0, often=0.5, least=0.9, reach=0.85, size=(0.55, 1.15), clear=0.5, find=1.2, kinds=(('curtain', 0), ('curtain', 1), ('ivyfall', 0), ('curtain', 0))),
)

# --- the grass (DESIGN 6.13, parts/grass.py): tufts of blades on the ground of the kind grass, metres and radians
GRASS = dict(
    seed=16,
    square=8.0, per=40,        # the tufts are drawn by squares of this side; at most `per` x `per` tufts in one, one in each cell of 0.2 m
    into_earth=0.30,           # a tuft may stand this far inside the edge of a way of earth, whose path is drawn 0.2 m narrower (GROUND earth_narrower): it hides the edge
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
    # the market square in B, when no one sweeps it: patches of tufts on the joints between the courses of its slabs (every `course` m), none within `axis` m of the hall's middle,
    # where the steps of the few still go
    # the rim of the church square, in every state: clumps of tufts where the paving ends (`centre` and `radius` of PAVED church, `at` m inside it, moved up to `wander`), a clump every
    # `every` m of the rim, one in `gap` left out, on ground within `level` m of the square
    rim_of=dict(at=0.18, wander=0.24, every=0.75, gap=0.25, tufts=(4, 9), spread=0.22, height=(0.15, 0.36), radius=0.12, level=0.03),
    joints=dict(patches=22, tufts=(4, 10), spread=(0.55, 0.45), course=0.6, axis=1.2, inset=0.5, up=0.015, height=(0.14, 0.30), radius=0.10),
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
                    plant=0.8,                    # a plant stands at least this far from the line of a wall (parts/planting.py): clear of its face and its cap
                    tone=dict(face=0.9, cap=1.15, shade=0.7))     # of the stone colour (mesh.P): the face, the pale cap, the shaded foot
# the hillside between gentle ground and cliff (too steep to walk or build on, too gentle to be a cliff) is stepped too, except beside a way
STEEP_TERRACE = dict(lo=28.0, hi=56.0, rise=1.7, above=3.0, blur=2.0, grow=2.0, road_reach=3.5)

# --- the sea bed: falls from the coast, level below FLOOR (the town file draws it as one plane)
SEA = dict(floor=-4.0, top=-1.0, fall=0.5, curve=0.04, land_min=0.05)

# --- the cut of a house: the ground is made level at its door inside the footprint and eased back to the slope over `margin` m round it (world.build_world);
# only the buildings with a room or an art of their own are cut so (world.on_plinth): a house of the plan stands on a plinth and leaves the ground as it is
HOUSE_CUT = dict(margin=1.4, reach=2.5)
# --- the stone plinth of a house of the plan (DESIGN 7.13, houses.plinth_line): its face `out` m outside the walls, from the foot of the
# walls up to `height` m over the floor, or over the ground where the ground is higher; cut every `step` m along a wall. At the door it stops at the floor, a
# step of `door` m to each side of the door's middle. Where the ground lies more than `deep` m under the floor the house stands over a drop, on a foot of rock
# up to `deep` m under the floor, `rock_out` m out at its top and leaning out `rock_batter` m for a metre down, at most `rock_max` m out (under 1.2 m, the reach of houses.wall_foot, so its foot is
# under the ground) (houses.plinth). Its colour is the base course's (spec.PLAIN base), its ledge `ledge` times as bright.
PLINTH = dict(height=0.6, out=0.12, step=0.5, door=0.7, deep=2.5, rock_out=0.35, rock_batter=0.08, rock_max=1.0,
              ledge=1.12)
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
HOLDING_WALLS = [dict(a=(-21.95, -14.0), b=(-24.2, -14.25), foot=3.2, top=12.2),       # west of the west house, over the west quay
                 dict(a=(-17.4, -13.05), b=(-15.1, -12.93), foot=0.8, top=9.1)]         # the gap between the west house and the store
# --- the cut of a way (carve.cut, carve.profile): a shoulder `street` m wide beside a street or a ramp, `other` m beside the rest, eased back to the ground; a
# corridor `corridor` m past its edge that a later way's shoulder does not change; a stair level `flight` m past its edges (the diagonal of a cell). Its heights: the ground under its line blurred over `blur` m, each pinned end
# pulling it over `pull` m (at most half the way), each hint over `hint` m
WAY_CUT = dict(street=2.6, other=1.7, corridor=0.2, flight=0.7, blur=3.0, pull=12.0, hint=7.0)
WAY_STEP = 0.5             # metres: a way's line is sampled at this step (carve.profile), so its point i lies i * WAY_STEP along it (lots.lane_lots, lots.stall_houses)
# the squares made level before the ways, each eased back to the ground over its margin in metres (carve.run)
SQUARE_EASE = dict(square=1.8, hall=1.6, church=2.5)
# --- paving in the map of the kinds (ground.py) besides the ways and the quay: the market square as a box (x0, y0, x1, y1), the church square as a circle
PAVED = dict(square=(3.5, -9.2, 26.5, -3.2), church=((-33.0, 4.0), 7.5))
# --- places made level after the houses (world.build_world), each eased back to the ground over `ease` m: the tower's pad; the court before the upper hall's
# door (`side` m each side of its stair, to `short` m before the stair's top); the orchard's terraces cut `under` m under their tops; the square carried on to the end wall of the
# west house of the stall stair (x0, y0, x1, y1), whose store stands on it: the rock between them buried its door and its lantern; the quay carried on before the
# door of the lock keeper's hut (x0, y0, x1, y1), where the foot of the hill lay on its step and against the wall
LEVEL = dict(lighthouse_ease=2.0, court_side=1.6, court_short=0.3, court_ease=0.8, orchard_under=1.2, orchard_ease=0.5, stall_front=(22.4, -4.1, 26.6, -2.4), stall_ease=0.3,
             hut_front=(-24.6, -25.4, -21.8, -21.4), hut_ease=1.8)
# the lookouts whose bench has no level ground of its own: the middle of the bench (x, y) of each overlook, off its way; a shelf of `size` m (along the bench, across it) is made
# level there at the height of the way beside it, eased back over `ease` m (world.lookout_shelves)
LOOKOUT = dict(at=dict(o3=(-5.8, 25.5), o4=(-28.7, 37.25), o5=(-57.8, 1.9), o6=(3.4, 50.3)), size=(3.2, 2.0), ease=1.0)
SEA_RING = 5.5             # metres: the ground is drawn this far out from the coast: there the sea bed is level (terrain.SEA_FLOOR)
SHORE = dict(step=0.1)     # metres: one step of the distance from the coast that the town file holds for the glowing sea (DESIGN 6.6): a byte a point of the grid, 0 on land, at most 255 steps

# --- the lots (lots.py; DESIGN 7.1, 7.2): where the houses that the plan does not name stand. Metres.
# the lanes that have lots, and on which side: +1 the hill side, -1 the sea side; the chance of a gap after a house (a window onto the sea)
LOT_LANES = {'lowlane': ((+1,), 0.15), 'halllane': ((+1, -1), 0.2), 'northlow': ((-1,), 0.3), 'northup': ((-1,), 0.3),
             'muleroad': ((+1, -1), 0.2), 'churchroad': ((+1, -1), 0.2)}
# houses side by side along one side of a lane (lots.lane_lots), from `start` m along it to `end` m before its end. A lot is `width` m along the lane
# (drawn between the two); a lot shorter than `least` across a bend is passed by `skip` m. The hill side is the higher of the ground `probe` m to each side of the lot's
# middle. A house stands `front` m back from the lane's edge and is `depth` m deep (drawn), but `clear` short of the first way or house within `free` m behind it
# (looked for every `free_step` m, at these shares of the lot's length from its middle: `free_at`); where it does not fit it is made `shrink` m shallower, down to
# `least_depth`; where none fits, the next lot is tried `miss` m on. No house has its floor under `low` m (the quay row stands on the quay), nor ground more than `back` m over
# or under its floor at its back. Its eave: under an upper lane within `near` m and more than `over` m over its floor, `under` m under that lane, kept between `eave`
# over the floor; else one of `eaves` over the floor. Later houses keep `apart` m from it; after it comes a gap of `gap` m (with the lane's chance) or else `close` m.
LOT = dict(start=2.0, end=6.0, width=(4.4, 7.4), least=3.0, skip=1.0, probe=5.0, front=0.35, depth=(6.0, 7.3), clear=0.15, free=9.0, free_step=0.25,
           free_at=(-0.4, 0.0, 0.4), shrink=0.5, least_depth=4.3, miss=1.2, low=1.5, back=9.5, near=14.0, over=2.0, under=0.1, eave=(5.8, 9.6),
           eaves=(5.8, 6.4, 7.0, 9.0), apart=0.35, gap=(2.2, 3.4), close=(0.0, 0.5),
           corridor=0.25,          # what a house may not touch of a way: the way and this much past its edge (lots.build)
           check=0.2)              # ... and what the check that no house stands on a way counts (lots.on_a_way), a little less
# the roofs of the houses of the lots, drawn from this list: its repeats are the odds (the fill houses draw from it less its first gable); all pitched, mostly
# hipped and gabled, a few mansards (DESIGN 6.12)
LOT_ROOFS = ('gable', 'gable', 'gable', 'mansard', 'hip', 'gable', 'hip')
# zones in which houses fill the gaps between the lanes: (polygon, chance); none on the north face, which is the lanes' gardens
FILL_ZONES = [([(-34, -12), (-34, 3), (-22, 7.8), (-14, 6), (-8, -1), (-12, -8), (-20, -14)], 1.0),
              ([(-62, -4), (-62, 16), (-46, 24), (-31, 24), (-28, 12), (-27, -2), (-46, -8)], 1.0),     # the saddle, off the notch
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
    kinds=('grass', 'rock', 'wall', 'sand', 'earth', 'paving', 'stair', 'quay'),
    rock_slope=35.0,       # degrees: rock where the ground, smoothed over `slope_blur` m, is steeper
    slope_blur=1.5,        # metres, the sigma of that smoothing: rock and grass change over metres, not from cell to cell
    verge=1.5,             # metres from a way: there rock is only what is steeper than `rock_slope` itself, not smoothed: the slope at the foot of a cliff was drawn as teeth of rock on the path
    wall_slope=45.0,       # degrees: on a terrace, ground steeper than this (not smoothed) is the riser, a dry-stone wall
    wall_reach=0.8,        # metres from the line of a wall that stands there (terraces.plan); a riser farther from any is a bank of grass
    sand_under=0.9,        # metres of height: sand and tide rock under it
    # banks (x0, y0, x1, y1) that stay earth and grass where a cell is steeper than a cliff's edge: beside the stall stair single steep cells were drawn as beds of rock
    # over a dark slope, plates with spikes between the stair and the wall of the mule road
    banks=((28.8, -9.6, 33.4, -3.6), (26.2, -5.4, 27.2, -2.9)),
    bank_under=0.1,        # metres: the grass of a bank goes this far under the ends of the steps
    pave_wider=0.15,       # metres: paving and the stone of a stair reach this far past the edge of their way
    earth_narrower=0.2,    # metres: an earth path is this much narrower than its way on each side
    # the ways outside the town, of earth (the olive path, the mule and lighthouse roads and the paths to the cliffs); every other way is paved
    earth=('olive', 'muleroad', 'lighthouseroad', 'cliffpath_n', 'keeperpath', 'm_ruin'),
)
# how the shader draws the map (written into the town file with it, src/render/GroundMap.h)
BRUSH = dict(grass=0.3, rock=0.3, wall=0.1, sand=0.3, earth=0.3, paving=0.12, stair=0.04, quay=0.04)   # metres: how far a little noise moves the edge of a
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
