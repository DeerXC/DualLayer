"""The ground of the island as data: its grid, its coast, the shelves of the districts, the texture of the rock, the terraces (docs/DESIGN.md 7.2) and its kinds (7.13).

terrain.py is the code that turns these numbers into a height field; nothing here is computed. Lengths are metres, x east, y north, z up.
"""
# --- the grid: one height every RES metres over this box
RES = 0.5
BOX = (-85.0, 80.0, -70.0, 70.0)          # x0, x1, y0, y1

# --- the coast: the quay is a smooth curve, the rest a line rounded by two passes of Chaikin
QUAY_X = (-22.0, 44.0)                    # the quay's front runs from x to x
QUAY_FACE = dict(y=-26.0, bow=0.0035, at=11.0)     # its y at x: y - bow * (x - at)^2
QUAY_POINTS = 23
# how far in front of the face the quay's ground is level (carve.run): under the coping, whose stone face stands 0.8 m out (spec.QUAY_STONE), so the half-metre cells that
# fall to the sea lie under the coping and behind its stone, not as a saw-tooth dip inland of it; `gap` where no coping is (the pier, the slipway: spec.QUAY_STONE gaps)
QUAY_LEVEL = dict(out=0.55, gap=0.25)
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

# --- the texture of the rock: fractal noise, stronger where the ground is steep, faded out near the sea; then one blur over all
ROCK = dict(seed=7, octaves=3, base=10, slope_blur=1.5, steep=1.2, amount=0.3, steep_amount=1.6, fade=3.0, blur=1.3)

# --- dry-stone terraces (the macere of the Cinque Terre): (polygon, the rise of one terrace); the steps follow the slope, their walls are the risers
TERRACES = [
    ([(34, -4), (46, -8), (54, 0), (55, 14), (48, 22), (38, 22), (36, 12)], 1.5),                                  # the olive terraces on the east slope
    ([(-20, 39), (-6, 40.5), (14, 40), (26, 37), (32, 33), (28, 43), (12, 47), (-6, 47), (-20, 45)], 1.4),          # the gardens of the north face
    ([(-62, 15), (-56, 15), (-44, 17), (-38, 24), (-30, 36), (-38, 40), (-50, 31), (-60, 21)], 1.5),               # the vineyard under the cemetery
    ([(-8, 20), (-2, 26), (14, 27), (22, 22), (16, 16), (6, 24), (-4, 22)], 1.2),                                  # the keeper's gardens over the upper lane
]
TERRACE = dict(above=3.0, blur=2.0, wall=0.35, lift=0.15, min_slope=0.05, fade=3.0)   # only over `above` m; the riser's width in plan; the tread's lift; fade in from the field's edge
# the hillside between gentle ground and cliff (too steep to walk or build on, too gentle to be a cliff) is stepped too, except beside a way
STEEP_TERRACE = dict(lo=28.0, hi=56.0, rise=1.7, above=3.0, blur=2.0, grow=2.0, road_reach=3.5)

# --- the sea bed: falls from the coast, level below FLOOR (the town file draws it as one plane)
SEA = dict(floor=-4.0, top=-1.0, fall=0.5, curve=0.04, land_min=0.05)

# --- the cut of a house: the ground is made level at its door inside the footprint and eased back to the slope over `margin` m round it (world.build_world)
HOUSE_CUT = dict(margin=1.4, reach=2.5)
# where a way passes a house closer than that margin, the cut dug a slot between the way's edge and the wall, metres under the way; ground within `way` m of the edge
# of a way and within the margin of a house is filled back up to `under` m under the way's height, and never higher than `eave` m under the eave of that house: a way
# that looks down on a roof keeps a drop to it; a drop deeper than `deep` m is kept too (carve.fill_beside)
BESIDE = dict(way=1.5, under=0.2, eave=1.5, deep=3.0)

# --- the kinds of ground (DESIGN 7.13): a map of TEXEL m over BOX, written into the town file and read by the terrain's shader, which draws each kind's colour
# (palette.GROUND) and cuts the edges between kinds like a brush. The order of KINDS is the number of a kind in the map.
GROUND = dict(
    texel=0.25,
    kinds=('grass', 'rock', 'wall', 'sand', 'earth', 'paving', 'stair', 'quay'),
    rock_slope=35.0,       # degrees: rock where the ground, smoothed over `slope_blur` m, is steeper
    slope_blur=1.5,        # metres, the sigma of that smoothing: rock and grass change over metres, not from cell to cell
    wall_slope=45.0,       # degrees: on a terrace, ground steeper than this (not smoothed) is the riser, a dry-stone wall
    sand_under=0.9,        # metres of height: sand and tide rock under it
    pave_wider=0.15,       # metres: paving and the stone of a stair reach this far past the edge of their way
    earth_narrower=0.2,    # metres: an earth path is this much narrower than its way on each side
    # the ways outside the town, of earth (the olive path, the shore, the mule and lighthouse roads and the paths to the cliffs); every other way is paved
    earth=('olive', 'fallenhouse', 'eastshore', 'muleroad', 'lighthouseroad', 'cliffpath_n', 'keeperpath', 'm_ruin'),
)
# how the shader draws the map (written into the town file with it, src/render/GroundMap.h)
BRUSH = dict(grass=0.3, rock=0.3, wall=0.1, sand=0.3, earth=0.3, paving=0.12, stair=0.04, quay=0.04)   # metres: how far a little noise moves the edge of a
#                                                                                                       kind; an edge takes the smaller of its two kinds (ground.brushes)
BRUSH_WAVE = 0.8           # metres: the size of the lumps of that noise
BLEND = 0.04               # metres: the width of the blend across an edge, a crisp line (a hard 0.5 m edge read as blocks, a 0.5 m blend as smeared)
GREYER = (8.0, 30.0)       # metres of height: the grass is warm under the first and greyer over the second (palette.GROUND grass, grass_high)
SCRUB = dict(size=10.0, share=0.7)    # patches of scrub on the grass: their size in metres, how much of the scrub colour at the middle of one
