"""Facts of the plan that more than one module needs: a number written here is written nowhere else.

The ways themselves are data in ways.py. Lengths are metres, x east, y north, z up (the exporter turns that into the game's x, y up, z north).
"""
# --- landmarks and fixed places
LIGHTHOUSE = (-4.0, 14.0)          # centre of the tower
LIGHTHOUSE_CRAG_R = 5.5            # ground kept clear round it
LIGHTHOUSE_DOOR = (1.4, 14.0)      # where the lighthouse road ends: the door in the east face of the tower
BELL_TOWER = (-37.0, 9.5)
HALL = dict(c=(15.0, -0.3), w=14.0, d=6.2,
            arch=(3.4, 4.0),                     # the arch of the arcade on the square: its width and the height of its springing over the square
            roof=dict(rise=2.6, over_x=0.4, over_y=0.5),   # the gable roof, its ridge along x: its rise over the top of the walls, its overhang at the gables and the eaves
            turret=dict(side=1.8, h=2.6, base=-0.2, spire=(1.5, 2.2), dial=(1.0, 0.9, 1.9)))   # the clock turret on the ridge (y off the middle), its spire
                                                 # (radius at its foot, height), the clock's dial (its width, its foot and its top over the ridge)
HALL_COUNTER = (13.9, 0.2)          # the middle of the counter in the passage of the hall (finds.py), under the shelf of measures (art/market/hall.py)
CHURCH_SQUARE = (-33.0, 4.0)
CHURCH_SQUARE_R = 7.5
PIER_X = 9.2
SEA_GATE_X = -27.0
FIRST_FRAME = (9.2, -32.6, 2.65)   # the eye on the pier, turned back to the town
FIRST_FRAME_YAW = -0.937          # radians from north (the game's +z) toward east: the sea gate in the middle of the picture, the lighthouse toward its right edge (docs/DESIGN.md 10.6)
FIRST_FRAME_PITCH = 0.37          # radians, looking up a little: the figure whole and the shaft of the lighthouse in the follow camera's 55 degrees at the start distance of 3 m (0.36 suited 4 m; 0.45 brought the whole tower in, but sank the camera behind the deck; docs/DESIGN.md 3.7)
START_QUAY = (14.0, -23.0)         # the quay near the start, where the route solver begins

COTTAGE_PAD = 34.8           # 3 m higher with the summit (DESIGN 7.13): 4 m hid the lighthouse from the hall lane
COTTAGE = dict(c=(5.5, 8.5), w=6.0, d=4.6, wall=3.0, ties=(1.55, 3.05),   # the keeper's cottage on the summit; its walls' height, and its two tie beams (v from the south wall)
               thick=0.4, footing=1.2, door=(-0.7, 0.7), door_h=2.3,   # (island/solids/cottage.py; u east from its middle, v north from its south face, heights over its floor)
               bed=(-2.55, -1.5, 0.5, 2.45, 0.5), shelf=(-2.6, -2.28, 2.75, 3.75, 1.0),   # what stops the body in the room, each u0, u1, v0, v1, top: the bed on the west wall, the low shelf past its foot,
               dresser=(2.12, 2.6, 2.05, 3.15, 0.9), stove=(2.04, 2.56, 3.42, 3.98, 0.8),   # the dresser and the stove on the east wall. The table is a find ('cottage table')
               over=0.4, rise=1.5, fallen=0.6,          # the roof: its overhang, the ridge's rise over the eave; in B the north slope's foot on the wall, over the eave
               windows=(-0.04, 0.94), win_w=0.88, sill=0.95, win_top=2.15,      # the window over the table: two lights in the south wall with a post between them
               dado=0.82, pegs=((-1.88, 1.62), (-1.52, 1.62), (-1.14, 1.12)))   # the painted foot of the walls; the pegs by the door (u, height over the floor), the last for a child
# What carries a building where the cliff ends behind its outer wall (parts/underpin.py, DESIGN 7.13), one row for each wall. `at`: the point of the wall that u is measured from; `turn`: degrees from east to the way u runs, with
# the wall on its right and the rock on its left; `top`: the underside of the footing. The `piers` (u0, u1, and how many metres they stand
# plain) go `deep` m back into the rock; under the plain part their underside goes back to the rock in one rake, `rake` (m in, m down), or None: they stand on what is there. Between two of them stands an arch, its crown `crown` m under the footing, with a ring of `ring` m. `course`: the height of the pale course under the footing and how far it stands out, over the length `along` (u0, u1)
UNDERPIN = dict(crown=0.42, ring=0.26, rows=(
    dict(at=(COTTAGE['c'][0], COTTAGE['c'][1] - COTTAGE['d'] / 2), turn=0.0, top=COTTAGE_PAD - COTTAGE['footing'], piers=((-3.0, -2.15, 1.9), (-0.42, 0.42, 1.9), (2.15, 3.0, 1.9)), deep=3.8, rake=(2.3, 3.1),
         along=(-3.0, 3.0), course=(0.14, 0.1)),      # the keeper's cottage, toward the sea
    dict(at=(-54.05, 5.0), turn=-90.0, top=23.82, piers=((-0.6, 0.2, 3.6), (2.6, 4.05, 7.3)), deep=2.2, rake=None, along=(-0.6, 4.1), course=(0.14, 0.08)),      # the corner of the church over the garden path: one on the ledge, one down to the ground
    dict(at=(-50.55, 0.70), turn=0.0, top=23.82, piers=((-0.29, 0.29, 1.8),), deep=0.5, rake=None, along=(-0.29, 0.29), course=(0.10, 0.03)),      # (no wider than the stone over it) the foot of the church's south-west buttress, where the ground falls to the cliff
    ))
# What tells of the family in that room (parts/home.py, DESIGN 8.11). `hooks`: the board of key hooks on the north wall beside the door: the first hook this far east of the door's middle, the `step` from hook to hook, their
# `count`, how `high` over the floor; the top of the board `over` them, the height of the `board` and what it stands out past the end hooks (`margin`); the hook that is `empty` in every state (from 0; its bunch is only a trace, without a tag); the `bunches` (keys, the colour of the tag, size) and
# how far before the wall the reader stands. `drawing`: Sora's over the bed: its lower left corner on the west wall (from the south wall, over the floor), the length of the `piece`s a line is drawn in, a factor on the lines'
# `thick`ness, the place of the handle (off the wall, from the south wall). `note`: Teru's, on the table of the finds ('cottage table'): the place, the height of the table's cloth, its size, its turn (degrees). `supper`: the middle of that table, and the two places at it from there
HOME = dict(hooks=dict(step=0.17, count=5, high=1.55, over=0.06, board=0.30, margin=0.10, empty=2, bunches=((2, 'green', 1.0), (1, '', 1.05), (3, '', 1.35), (2, 'ochre', 1.0), (1, '', 0.9)), stand=1.05, **{'from': 0.98}),
            drawing=dict(at=(0.36, 0.86), piece=0.045, thick=1.15, reader=(1.75, 1.0), seed=11),
            note=dict(at=(5.39, 7.45), high=0.772, size=(0.15, 0.21), turn=-14.0),
            supper=dict(at=(5.95, 7.75), father=(-0.36, -0.2), child=(0.0, 0.2)))
# The grammar of the prototype (DESIGN 6.9, 6.12; parts/procida.py). The houses of the quay row follow it as the style frame, before every house does. UNITS: metres.
PROCIDA = dict(kinds=('house', 'warehouse'),
               reach=4.0,                    # a terrace is lots.clear_roofs' margin over the walkable ground within this: what a body that runs off an edge crosses, and a little
               chamfer=0.18,                 # the outer edges of a mass are cut by this: lime wash rounds every edge
               base=0.9, base_tone=0.82,     # the band painted darker at the foot of the walls
               arch=dict(width=2.2, depth=1.0, ring=0.07, head=0.3, margin=1.6),     # the arch of the ground floor on the harbour: its head is this under the first floor; no wider than the house less `margin`
               window=dict(half_w=0.36, h=1.1, sill=0.95, every=2.4, skip=0.25, jitter=0.25, border=0.12, depth=0.22, margin=0.9),
               walk_parapet=dict(h=0.7, thick=0.22, coping=0.15),     # a roof that is walked (lots.QUAY_ROW walk): lower, on the edge's line, none on its back
               loggia=dict(p=0.5, width=0.95, gap=0.35, sill=0.9, head=0.35, depth=1.1),     # arched openings across the top storey of the front of some houses
               balcony=dict(p=0.6, out=0.6, width=1.5, rail=0.95),                     # a balcony before one door of the first floor of some houses
               colours=[(0.97, 0.94, 0.86), (0.95, 0.86, 0.68), (0.96, 0.85, 0.82), (0.82, 0.88, 0.92), (0.96, 0.95, 0.92), (0.97, 0.91, 0.72),
                        (0.86, 0.90, 0.82), (0.90, 0.86, 0.91)],                                  # lime wash, pale and a little cool (the sun of A warms it): cream, ochre, pink, blue, white, yellow, sage, lilac
               white=(0.97, 0.96, 0.93),
               lane_arch=dict(ways=('passage_w', 'seastair', 'eaststair'),   # the lanes from the quay that pass under a house: the row is one mass over them (lots.arches)
                              depth=2.0,       # how far back from the front the house goes over the lane
                              clear=3.4,       # the springing of the arch over the highest point of the lane under it: twice a head (1.72 m)
                              over=0.7,        # the wall over the crown of the arch, at the least
                              overlap=0.2,     # into the houses on each side, so that no slit shows where their walls are not parallel
                              pier=0.4,        # on a side whose house is lower than the crown, the house over the lane is this much wider than the gap: a pier over the
                                               # lower roof that takes the thrust of the arch, where 0.2 m of wall beside the ring could not. No wider: at 0.5 m its
                                               # top is a run-up from which the maximal body falls to the roofs east of the sea stair and into the net loft (route)
                              join=1.0,        # a gap of no more than this between two buildings of the row, with no lane in it, is closed by a shared wall
                              recess=1.2, shade=0.55),     # a shared wall between hand-made fronts stands this far behind them, this dark: the joint stays a line of shadow
               shutters=[(0.20, 0.45, 0.35), (0.20, 0.38, 0.60), (0.16, 0.50, 0.52), (0.55, 0.22, 0.18)])
FALLEN_HOUSE = dict(over=0.4, eave=4.5, rise=1.6, eave_over=0.3, stumps=(1.0, 1.5))   # the fallen house across a way (edges.fallen_house):
# the footprint wider than the way, its eave over the higher end, the roof's rise and overhang; after the storm the stumps of its walls (their two heights)
TIE = 0.2                 # UNITS: metres: the side of a tie beam (the hall's, the cottage's)
CHURCH = dict(c=(-46.5, 5.0), w=15.0, d=8.0, wall=0.5)     # UNITS: metres; `wall`: the thickness of its walls (houses.church_shell)
CHURCH_DOOR = (3.0, 5.0, 3.4)        # the door of the church in its east wall: from y to y, its height
CHURCH_LEAF = dict(thick=0.06, off=0.02, low=0.02, short=0.05)      # its two leaves, open into the nave: how thick, how far inside the reveal, over the floor and under the lintel
# The pews (parts/scenes.py pews): rows across the nave that face the altar, on both sides of an aisle on the door's line; `rows` the x of each row,
# `aisle` its y from, to, `clear` from a pew's end to the wall, `deep` a seat front to back, `seat` and `back` their tops over the floor (a
# nave of 14 m by 7 m with six short benches read as an empty hall; a back of 1.1 hid who sits up to the eyes)
PEWS = dict(rows=(-50.1, -48.7, -47.3, -45.9, -44.5, -43.1), aisle=(3.2, 4.8), clear=0.25, deep=0.5, seat=0.45, back=0.86)
# its windows (houses.church_walls; art/church/nave.py and parts/church.py nave_panes), heights over its floor: the rose over the door (the height of its middle, its radius, its segments); two lights in the front
# `off` m to each side of the door, from `z` to `z`; on the sides lights every `every` m at the least (but no fewer than `least`), their glass from `z` to `z`
CHURCH_WINDOWS = dict(rose=(6.2, 1.1, 12), front=dict(off=2.6, half=0.25, z=(2.2, 5.4)), side=dict(every=2.6, least=2, half=0.3, z=(2.3, 6.4)),
                      deep=0.16)     # UNITS: metres: the glass stands this far into the wall from the outside, a second pane in the middle of the wall; on the room's side of it the opening is a step wider
SPIRE = dict(r=0.78, foot=0.3, top=8.2)    # the stone spire of the bell tower (houses.tower): its radius as a share of the tower's side; its foot and its tip over the eave

# --- the seed of the houses in the lots (lots.py)
HOUSE_SEED = 1
# --- the houses (lots.py) and how a house of the plan is drawn (parts/houses.py). UNITS: metres, chances 0 to 1.
QUAY_HOUSE = dict(depth=8.5, shed=7.0,              # the depth of a house of the quay row and of a boat shed
                  eave={1: 4.3, 2: 6.8, 3: 10.0})   # the eave over the quay of a house of the row by its storeys, where lots.QUAY_ROW names none
# no tiled roof can be reached from the ground (DESIGN 2, principle 3, 7.1; lots.clear_roofs): its eave is at least `margin` over the highest walkable ground within
# `reach` of its outline, far more than a step; a house whose eave lies more than `below` under that ground is left as it is
ROOF_CLEAR = dict(margin=2.2, reach=1.2, below=3.0)
HOUSE = dict(storey=3.0,                                  # the height of a storey: a house has (eave - floor) / storey of them, at least one (lots.B)
             window=dict(bay=2.0, side_bay=2.4,           # one window in each bay of a wall, `bay` wide on the front, `side_bay` on a side wall
                         ends=0.8,                        # the length of wall at the ends left out of the bays
                         half_w=0.42, half_h=0.62,        # the half width and half height of a window
                         sill=0.9, lift=(0.4, 0.3),       # its sill: `sill` and `lift` over the floor (the ground floor, an upper floor)
                         lit=0.10,                        # the chance that a window of the front is lit
                         side=0.55, side_lit=0.5,         # the chance of a window in a bay of a side wall; a side window is lit at this share of the front's chance
                         shutters=0.8, shutter=0.8),      # the chance that a house has shutters, and that one of its windows has them
             door=dict(half=0.55, h=2.15),                # the half width and the height of a door
             roof=dict(over=0.28,                         # how far a roof reaches past the walls
                       pitch=(22.0, 30.0),                # degrees, drawn between the two
                       along=(0.9, 0.8),                  # a gable's ridge runs along the front by the chance (second) where the front is at least the share (first) of the depth,
                       across=(1.1, 0.1),                 # ... and by the chance where the depth is more than the share of the front
                       narrow=(5.0, 0.5)),                # a house with a front under this many metres turns its ridge across by the chance
             parapet=dict(h=0.7, thick=0.22),             # round a flat roof
             pergola=dict(p=0.35, wider=4.0, shift=1.0),  # a pergola or a water tank on some flat roofs wider than `wider`, up to `shift` from the middle each way
             chimney=dict(p=0.6, along=0.6, across=0.3, side=0.55, h=1.4, over=0.5),   # on some gable roofs: its place within `along` of the half length of the ridge and
                                                                                       # `across` of it; its side and height; its middle `over` over the ridge
             balcony=dict(p=0.28, wider=4.8, width=2.8, margin=1.5))   # on the front of some houses of two storeys or more wider than `wider`: `width` long, but
                                                                       # `margin` shorter than the front
# The plain houses of the plan (DESIGN 6.12; ART houses: the lot houses and the fill houses, drawn by art/houses with art/harbour/planhouse.py). `roof`: their
# roof as the generator builds it (houses.house, the collider the art copies); the other buildings of the plan keep HOUSE's roof until their art follows 6.12.
# The rest is their look in the art. UNITS: metres, degrees, chances 0 to 1; colours sRGB.
PLAIN = dict(roof=dict(over=0.45,                        # the overhang at the eaves, deep enough for the soft shadow under them
                       pitch=(38.0, 42.0),               # every slope of a gable and a hip, and the upper slopes of a mansard, drawn between the two (the
                                                         # ridge's way as HOUSE roof's)
                       mansard=dict(steep=72.0, low=1.8),     # the lower slopes of a mansard: their pitch and the height of their break over the eave
                       chimney=dict(p=0.75, along=0.5, across=0.25, side=0.6, h=1.4, over=-0.15)),   # low and square: its top 0.55 m over the ridge
             dormer=dict(w=0.85, h=0.85, sill=0.3, every=2,   # a dormer on a slope over the front and the back: its window's width and height, its sill over
                         cheek=0.12),                         # the eave, one over every `every` bays of windows; its cheeks
             walls=((0.94, 0.91, 0.81), (0.67, 0.79, 0.71), (0.64, 0.58, 0.69), (0.86, 0.84, 0.69), (0.61, 0.69, 0.77), (0.61, 0.52, 0.41)),   # cream, mint
                         # green, pale lilac, pale yellow, pale blue-grey, ochre (OKLab L 0.93, 0.81, 0.69, 0.87, 0.75, 0.63: 0.06 apart, so they stay apart in the
                         # evening and at night), in an order whose neighbours differ by 45 degrees of hue or 0.12 of lightness (6.2): the houses take them in turn
             roofs=((0.43, 0.48, 0.53), (0.65, 0.37, 0.29), (0.48, 0.27, 0.19)),   # slate blue-grey (OKLab chroma 0.025, hue 248), brick red, red-brown
                         # (chroma 0.06 to 0.10): the roofs' chroma of DESIGN 6.2
             trims=((0.20, 0.45, 0.35), (0.22, 0.40, 0.62), (0.16, 0.50, 0.52), (0.62, 0.22, 0.18), (0.80, 0.62, 0.20)),   # doors and shutters: clear colours
             shutters=3,                                      # one house in this many, in turn, has shutters
             frame=(0.95, 0.95, 0.93),                        # the white of the window frames and glazing bars
             panes=(2, 3),                                    # a window's panes across and up
             tilt=4.0,                                        # degrees: each row of panes leans out a little more than the one under it, so the rows mirror the
                                                              # sky from the horizon up (old glass is never quite flat)
             course=dict(h=0.16, out=0.05),                   # the string course at each floor
             cornice=((0.08, 0.12), (0.18, 0.10), (0.28, 0.08)),   # its steps under the eave, each (out, tall), the top one under the soffit
             quoin=dict(long=0.45, short=0.3, h=0.3, gap=0.04, out=0.012),
             sill=dict(out=0.10, h=0.08, past=0.10),
             base=dict(h=0.7, out=0.02, colour=(0.72, 0.64, 0.56)),      # the base course over the pad and its colour, a light warm stone (6.12); the plinths share it (land.PLINTH)
             eave=dict(h=0.6, value=0.78),                   # the soft shadow under an eave, painted: a band of the wash this much darker under the cornice
             # the blank ends of the buildings that stand free over a lower neighbour (kit.free_end), seen from a square or a stair. u along the end from its middle, as seen from
             # outside; heights over the building's foot (the quay, the square). `course`: string courses, `window`: (u, the upper floor) of a true window with the shutters of the
             # front, `arches`: blind round arches (u, sill, springing, width), `stain`: (u, top, half its width, how far down) of the one large calm stain under the eave
             free_ends=dict(quay_pier=dict(course=(3.7, 6.85, 10.05), window=((-1.35, 1),), arches=((0.0, 10.55, 11.35, 0.95),), stain=(-3.0, 10.0, 1.15, 2.6)),
                            hall=dict(course=(3.6, 7.7), window=(), arches=((-1.55, 4.55, 5.95, 1.05), (1.35, 4.55, 5.95, 1.05)), stain=(-0.2, 7.6, 0.9, 1.9))))
# The hand-made buildings of the quay (art/harbour, DESIGN 6.12) in the plain houses' colours, west to east along the quay, so that neighbours differ by
# hue or value (6.2) and the quay's values spread: (wall, roof, trim) as indices into PLAIN walls, roofs and trims, and whether its windows have shutters
# (6.12: on some buildings only). The red trim (3) is on none: the one red door of the quay is the studio's (7.14). Roof None: a roof that is walked (lots.QUAY_ROW walk, the sheds), which stays flat. Every other roof is pitched at
# PLAIN roof pitch: the row's gables along the front (houses.roof_numbers), the houses on the arches (procida.lane_arch), the office and the hut.
QUAY_LOOK = dict(hut=(0, 1, 1, True), quay_west=(4, 0, 0, True), quay_store=(1, 2, 1, False), passage_w=(4, 1, 0, False), corner=(3, None, 1, False),
                 office=(1, 0, 2, True), quay_pier=(0, 2, 0, True), seastair=(4, 1, 0, False), sea_roof=(1, None, 0, False), shed1=(2, None, 1, False),
                 shed2=(3, None, 0, False), shed3=(4, None, 2, False), eaststair=(2, 0, 2, False), quay_east=(0, 2, 1, True))

# --- the photo studio, the ground floor of quay_west (DESIGN 5.2, 7.14, 8.11; art/harbour/studio.py, parts/studio.py). u along the front from its middle (east +), v into the house
# from the face of the wall, z over the quay. `door`: its hole and the one leaf in it, `deep` behind the face, `t` thick, its lock at `lock`, hung at its west side so that who comes
# along the west quay looks past it into the dark; `open`: degrees it stands open once Sora has opened it, `forced`: as the sea of the storm left it, too narrow a gap for a body
# (the front is solid from wall to wall: the studio is looked into and not entered), and `askew`: how far it leans there, its upper hinge torn out. `hall`: what is seen behind it.
# `windows`: the holes of the show window and of the curtained one, `niche` deep. Their heads and the door's lie in one line, `head` + `casing`, under the `board` of the sign; its
# words are the author's, and it is blank until they are written. `sign`: the camera that hangs before the front: where, how far out, the middle of it, its size (out, across, high).
# `mud`: how high the water of the storm left its line, under the sills.
STUDIO = dict(tag='quay_west',
              door=dict(u=(-0.92, 0.08), h=2.2, lock=0.98, deep=0.16, t=0.05, open=88.0, forced=57.0, askew=5.0, colour=(0.56, 0.24, 0.19)),
              hall=dict(u=(-1.02, 0.46), v=(0.30, 2.90), z=(0.02, 2.5), counter=(2.1, 2.5, 1.0)),
              windows=((-2.18, -1.16), (0.62, 1.72)), sill=0.78, head=2.2, casing=0.10, niche=0.42,
              board=dict(u=(-2.30, 1.86), z=(2.34, 2.82)), sign=dict(u=-1.04, out=0.78, z=3.16, size=(0.60, 0.13, 0.38)),
              pot=(0.36, -0.30), mud=0.56)
# The darkroom of the studio (DESIGN 5.2), a closed room in the back of the same house: no way leads in, it is seen by the finale's fixed cameras alone. `origin`: its south-west
# corner in the front's (u, v, z); all else in the room's own metres from there, (east, north, up). `photo`: the middle and the size of the picture of the family on the north
# wall. `lamp`: the red lamp and its light: where, range (its pool on a surface is [lighting] lamp_pool of it, 3.6 m), strength, colour; it stands so far back in the house that no
# pool reaches the hall. `cameras`: eye and what it looks at, with the lens that the game has at rest, 51 degrees upright and 81 across; `wall`: the least from an eye to a wall. `people`: where the two stand and look.
DARKROOM = dict(origin=(-1.6, 4.6, 0.05), size=(3.2, 2.6, 2.4), wall=0.25, photo=(1.6, 1.5, 0.3), bench=(0.7, 2.5, 0.6, 0.86), line=(2.32, 1.92),
                lamp=dict(at=(2.8, 1.95, 1.9), range=8.0, strength=30.0, colour=(1.0, 0.30, 0.22)),
                cameras=(('both', (0.3, 0.3, 1.5), (1.7, 1.5, 1.1)), ('sora', (2.15, 1.75, 1.2), (1.3, 1.66, 1.05)), ('photo', (1.6, 2.04, 1.5), (1.6, 2.6, 1.5))),
                people=(('sora', (1.3, 1.6), (1.0, -1.0)), ('nagi', (1.9, 1.0), (-1.0, 1.0))))

# --- the trades of the quay (DESIGN 6.5, 6.12): five of its arches stand open at noon and in the evening and show who works behind them; in the storm their leaves are shut and barred. The
# art cuts the arch and the room behind it (art/harbour/trades.py), the generator hangs the leaves and puts the goods there (parts/trades.py), by moment. UNITS: metres in the frame of the
# house: u along the front from its middle, v into the house from its face, heights over the quay. `arch`: its middle, the radius, the springing, how deep its leaves hang; `room`: u0, u1,
# v0, v1, its ceiling; `lamp`: where it hangs and how far down, the reach and the strength of its light in the evening. The solid of the house stays closed from wall to wall: what stands in
# each arch is a counter, a boat or a bench, so that nobody takes it for a way in. The joiner's arch is the one that a body steps into (PROCIDA arch), up to his leaves.
TRADES = dict(
    quay_store=dict(what='boats', arch=(-0.75, 1.5, 2.15, 0.42), room=(-2.25, 2.2, 0.55, 4.2, 3.75), lamp=(0.55, 1.9, 1.15, 9.0, 11.0)),
    corner=dict(what='joiner', arch=(0.0, 0.85, 2.0, 1.02), room=(-1.4, 1.4, 1.1, 3.9, 2.95), lamp=(0.0, 2.2, 0.55, 6.0, 4.5)),
    quay_pier=dict(what='cafe', arch=(0.0, 1.35, 1.9, 0.60), room=(-2.35, 2.35, 0.75, 3.6, 3.45), lamp=(0.0, 1.5, 1.05, 7.0, 5.0)),
    shed1=dict(what='lanterns', arch=(0.0, 1.4, 1.9, 0.42), room=(-2.1, 2.1, 0.55, 3.7, 3.55), lamp=(0.0, 1.9, 0.9, 7.0, 5.0)),
    shed3=dict(what='chandler', arch=(0.0, 1.4, 1.9, 0.42), room=(-2.05, 2.05, 0.55, 3.7, 3.55), lamp=(0.0, 1.7, 1.0, 7.0, 5.0)))

# --- lines of sight kept clear of houses, so that what the plan promises is seen (DESIGN 7.6): (from, to, half width)
VIEWS = [((-31.0, 31.0), LIGHTHOUSE, 2.0),      # the north-west lookout (overlook 4) to the lighthouse, along the upper lane
         ((-31.0, 5.0), LIGHTHOUSE, 3.0),       # the church square to the lighthouse (DESIGN 7.13; a fill house stood in it)
         ((-4.5, 23.0), (-46.5, 5.0), 3.0)]     # the top of the lighthouse road (overlook 3) to the middle of the church (DESIGN 7.10; a fill house and a cypress of the re-roll stood in it)

# --- the second street (docs/DESIGN.md 7.5, 7.12): roofs that are walked, the fair's crates, the gangway to the mole
CORNER = dict(x0=-6.6, x1=-3.3, roof=7.3)    # the corner house: A a roof terrace level with the lane; B its south half has fallen
SEA_ROOF = dict(x0=18.0, x1=22.6, roof=7.2)                          # the house beside the sea stair: a roof terrace level with the lane
SHEDS = [(23.0, 28.0), (28.4, 33.4), (33.8, 38.6)]                  # the three boat sheds; the east one has fallen in B (a ramp from the quay to the roofs)
LOFT = dict(u0=-1.8, u1=1.8, v0=3.6, v1=6.8, wall=2.8, door=(-0.6, 0.6), door_h=2.2, thick=0.3, eave=0.3, pitch=40.0,
            bench=(-1.5, -1.12, 4.1, 5.8, 0.45), basket=(0.92, 1.48, 5.92, 6.48, 0.5))   # the net loft: a hut on the roof of the first shed (its
# frame), its door toward the roofs: walls `thick`, the door `door_h` high, the roof two slopes of `pitch` degrees to a ridge along the front, reaching `eave` over the walls (DESIGN 6.12); inside, the mending bench
# along the west wall and the basket of floats in the north-east corner (u0, u1, v0, v1, top over the roof), which stop the body (roofs.loft, art/harbour/loft.py)
LOFT_HOIST = dict(u=1.25, out=1.25, over=0.45, mast=1.5)            # the beam over the loft's front that lifts the nets (only drawn): its u, how far out, over the ridge; the pennant's mast on it
# the line of old storms on the front of the first shed (docs/DESIGN.md 3.14; parts/favours.py): its height, over the highest crest of the surge (shaders/surge.hlsli), how low over the quay
# the damp under it goes, and the runs of the wall that show it (from u to u, a seed)
TIDE_LINE = dict(line=3.9, foot=0.45, marks=((-2.5, -1.35, 1.0), (1.35, 2.5, 4.0)))
CRATES = [dict(u0=-2.5, u1=-1.3, v0=-5.6, v1=-4.2, top=2.1), dict(u0=-1.3, u1=0.0, v0=-5.6, v1=-4.2, top=1.55),
          dict(u0=-2.3, u1=-1.1, v0=-4.2, v1=-3.2, top=1.55)]           # in the frame of the third shed: the fair's crates by the crane that landed them, clear of the stall and of the sheds' doors (looked at, not climbed)
CRATE_STACK = dict(size=(0.8, 0.9, 0.55), slats=3, gap=0.06, board=0.022, batten=0.075, apart=0.035, turn=1.6, lid=5, kinds=(0.4, 0.35, 0.25), woods=(0.45, 0.40, 0.15), cloth=(0.7, 0.45))   # how a block of the fair's crates is drawn (fair.crate_stack):
# a crate at most about this long, deep and high (the block is cut into whole ones); the boards on a side, the gap between them and their thickness; the width of its `batten`s, the most a crate stands in from its place
# in the block and is turned in it (degrees); the parts of the kinds (slats, planks in a frame, a low fish crate); the boards of a lid; the parts of the two woods and of the faded blue; the cloth thrown over an edge (wide, hanging)
ROOF_CRATE = dict(at=(38.6, -16.4), size=(0.9, 0.9), high=0.66, turn=0.3)                 # one crate left on the shed roofs (one layer of CRATE_STACK)
SLIP_CRATES = dict(x=44.0, off=1.6, size=(1.2, 1.2), high=1.2, turn=0.3)   # A: a block of them beside the head of the slipway, `off` from the face of the quay: the slipway stays open to the water
# the stalls of the fair (parts/stalls.py, DESIGN 6.5), from the middle of the counter: `wide`; `stock` the low box of goods at its end (its middle along and across, its size, its height: under a
# step, 0.45, so it is walked over); `lip` how far the top stands out, `cloth` the scallops along it; the awning's `front` and `back` rail (across, high), its posts' half width, how far it
# reaches `over` them, the number of its `stripes`, how far it sags, the scallops at its end; `tray` the share of the counter's depth that the leaning trays take, `lean` their slope
# `slack`: how many metres the awning of a stall that the wave threw down hangs free at its middle, for the wind of the storm (stalls.py thrown)
FAIR_STALL = dict(wide=2.2, slack=0.42, stock=(1.46, 0.0, 0.6, 0.95, 0.4), lip=0.07, cloth=0.2, front=(-0.78, 2.84), back=(0.62, 3.05), post=0.038, over=0.1, stripes=11, sag=0.07, scallop=0.22, tray=0.46, lean=0.3)
QUAY_COUNTER, SQUARE_COUNTER = (1.0, 1.0), (1.2, 1.1)               # the counters' depth and height, on the quay and on the market square
SQUARE_STALLS = ((6.5, -5.0, 'bread', 'gold', -1), (19.1, -8.2, 'greens', 'green', -1), (19.1, -5.0, 'cloth', 'blue', -1), (22.5, -5.0, 'fruit', 'red', 1))   # the market's: the middle (x, y), the
# goods, the awning's colour, the end its stock stands at; none on the hall's axis (x 11.5 to 18.5) nor by the foot of the stall stair (x 27)
SQUARE_PACKED = ('bread', 'cloth')      # those whose goods were put away before the storm broke; the wind took the awnings of the others (stalls.blown)
# what stands on the bare walls of the lanes (parts/streetside.py): (kind, x, y, z, the way the wall looks in degrees from x by the eye, more). z: the sill of a window, the floor of a door, the foot of a
# lantern's bracket. `colour`: an index of PLAIN trims, the trim of the house; `shut`: the leaves are closed (a room that is entered has no window there); `flowers`: an index of goods.BLOOMS; `framed`: the doorway has its own frame and step.
# A wall has at most two windows, at the height of its floors, and a lantern burns only where a way turns or a stair begins
STREETSIDE = (('window', -10.75, -13.9, 9.7, 9.0, dict(colour=0, flowers=0)), ('window', -10.45, -15.8, 9.7, 9.0, dict(colour=0, shut=True)),      # the west side of the net-loft passage
              ('window', 12.2, -12.9, 9.9, 0.0, dict(colour=0, shut=True)), ('window', 12.2, -15.1, 9.9, 0.0, dict(colour=0, flowers=2)),           # the wall over the sea stair
              ('window', 8.0, -1.9, 17.3, 180.0, dict(colour=1, shut=True)), ('window', 8.0, 1.2, 17.3, 180.0, dict(colour=1, shut=True)),            # the west gable of the market hall
              ('window', -21.75, -16.4, 13.4, 191.0, dict(colour=0)), ('window', -21.3, -18.6, 13.4, 191.0, dict(colour=0, shut=True)),               # the gable of the west house, over the mule road
              ('window', 45.42, -17.8, 7.7, 166.0, dict(colour=2, flowers=1)), ('window', 44.85, -20.1, 7.7, 166.0, dict(colour=2, shut=True)),       # the warehouse beside the east stair
              ('door', -59.32, 5.3, 17.66, -8.0, dict(colour=0, wide=1.02, high=2.2, framed=True)), ('door', -0.08, -6.28, 9.14, -90.0, dict(colour=0, wide=0.96, high=2.2, framed=True)),                                 # two doorways that were walled up
              ('window', -10.35, -17.0, 6.2, 9.0, dict(colour=0, shut=True)), ('window', -7.2, -16.3, 6.2, 189.0, dict(colour=1, shut=True)),            # low in the passage, one to each side
              ('window', 8.0, -0.35, 13.9, 180.0, dict(colour=1, flowers=1)), ('window', 18.4, -14.0, 6.35, 180.0, dict(colour=0, shut=True)),        # the hall's lower floor; beside the sea stair
              ('lantern', -10.75, -12.9, 9.3, 9.0, {}), ('lantern', 12.2, -11.35, 9.9, 0.0, {}), ('window', 38.77, -20.96, 2.75, -12.0, dict(colour=0, shut=True)))     # the head of the passage, the head of the sea stair; in the arch at the foot of the east stair
STREET_LANTERN = dict(range=8.0, intensity=8.0)     # UNITS: metres; the light of each
# the walls round the roof of the first shed (parts/roofs.py roof_walls), in the frame of the shed: along its back, its west and the north of its east side (from v = side); only the south of the
# east side is open, toward the second roof. `top` over the roof: as high as the parapet of the lane behind; `thick`, under a coping `cap` high that stands `lip` out; what stops a body goes `stop` over it.
# Rejected: old poles hung with nets, 4.8 m high: from the lane they were a dark fence before the sea, held by nothing and closing nothing (the parapet of the lane does)
ROOF_WALLS = dict(back=7.2, west=-2.7, east=2.65, front=-0.4, side=3.0, top=2.75, stop=1.2, thick=0.3, cap=0.1, lip=0.04)
# the gate that shuts the arch lane (parts/edges.py lane_gate): a wall `high` and `thick` from side to side with a door of planks `door` wide and high in its middle, shut in every state; `wing`: the garden wall that goes on from
# it to each side, how long, how high and how thick.
# Rejected: nets hung across the lane, because a net is something one lifts and walks under
LANE_GATE = dict(wing=(3.2, 1.25, 0.32), high=2.7, thick=0.4, cap=0.1, lip=0.05, door=(1.3, 2.1), stop=3.2, plank=0.16)
GANGWAY = dict(a=(44.9, -30.7), b=(47.4, -33.9), width=1.6)          # A: the fair's timber gangway from the east end of the quay (on its coping) to the mole; gone in B,
                                                                    # where the mole is reached over the rocks of the east cove (harbour.gangway)
FAIR_BOATS = [(11.62, -30.2), (11.62, -36.3)]         # A: the fair's boats moored along the east side of the pier, bow to the sea (drawn, not stood on); the west side looks at the stage
FAIR_SWELL = 0.5            # the share of the swell that these two take: they lie close to the pier (the others: all of it)
ORCHARD = [dict(x0=35.6, x1=44.0, y0=-8.4, y1=-4.4, top=7.7), dict(x0=35.6, x1=44.0, y0=-4.4, y1=-0.4, top=9.4), dict(x0=35.6, x1=44.0, y0=-0.4, y1=2.6, top=11.1)]

HALL_UPPER = dict(floor=16.0, wall=3.2, door=(14.4, 15.6), stair=(15.0, 2.8, 5.2),     # the upper hall: a floor 7.7 m over the square, a loggia on the square, a door and an outside stair on the hall lane
                  cheek=dict(thick=0.3, high=1.0, past=(0.2, 0.42)),       # the walls beside that stair: over the lane, and how far they go on past its foot and its head, where they hold the stone at its head
                  # the bunting under its tie beams, u from the hall's middle, v in from its front, metres over the floor: the `inner` line, hung; the `front` one behind the loggia, still being hung
                  # (from its second point on its end comes down to the trestle). The flags of the front line stir in the wind that comes in over the parapet, `calm` of what they would in the open
                  bunting=dict(inner=((-6.4, 3.9, 2.95), (6.4, 3.9, 2.95)), front=((-6.4, 1.9, 2.85), (1.4, 1.9, 2.85), (2.0, 2.5, 1.9), (2.6, 3.2, 1.15)), step=0.5, long=0.4, calm=0.8,
                               colours=((0.78, 0.22, 0.20), (0.86, 0.66, 0.24), (0.30, 0.46, 0.68))),
                  # the fair committee's furniture (island/solids/hall.py committee_furniture): u0, u1 from the hall's middle along its front, v0, v1 in from its front,
                  # top over the floor; clear of the door (u within 1.2 of 0) and of the committee's table of the finds (u -4.4, v 2.6)
                  furniture=dict(cupboard=(1.6, 3.0, 5.25, 5.8, 2.1), trestle=(2.6, 4.6, 3.6, 4.4, 0.8), bench=(-3.4, -1.3, 5.35, 5.8, 0.45),
                                 # a hall of 13 m is furnished as a meeting room: a tall press on the west end wall behind the committee's
                                 # table, two forms in rows before it, the crates of its lanterns under the parapet; the way from the door to the
                                 # loggia (u within 1.2 of 0) stays free
                                 press=(-6.6, -6.05, 1.8, 3.4, 2.3), crates=(1.3, 2.9, 0.52, 1.02, 0.62), form1=(-3.3, -2.9, 1.4, 3.6, 0.45), form2=(-2.2, -1.8, 1.4, 3.6, 0.45)))

# --- the stall stair and its portal (Q2, docs/DESIGN.md 8.10): a stair of 2.6 m between the square and the hall lane, between two houses, with a stone portal at their front
STALLSTAIR = [(27.4, -8.93), (30.0, 4.2)]   # its foot on the east end of the square, so that with its landing no flight is over the stair grade (GRADE_DEG)
STALL = dict(prop_lantern=1.75, s=5.7, depth=1.2, jamb=0.72, foot=1.9, lintel_bottom=2.9, lintel_top=3.4,           # `prop_lantern`: the bracket of the mason's lantern over the floor
             landing=(3.3, 6.7), paved=0.11,            # `foot`: how far the jambs go down, past the square beside the stair; s: along the stair; b: across it (to the left of the way up); `landing`: the level part of the stair, from s to
             # s, round the portal (a heavy thing is pushed on the level only, src/scene/Things.h); `paved`: its paving is drawn this far over the ground that carries the body, from 1.5 m
             # in front of the portal's middle on: what stands there is drawn on the paving
             under=-0.35, back=0.71,                    # where the handcart and the crate of apples stand under the lintel, along the stair from its middle; how far in front of that
             # the mason has left his cart and the fair its crate, whole on the paving: each is pushed straight in
             cart_b=0.64, crate_b=-0.80, slats=-1.08,   # their middles across the stair, with a way for a body between them; where the slats of the crate lie in the night, in front of the fill
             # the crack: its corners down the face of the lintel, (b, height, the width of the gap there)
             crack=((-0.41, 3.39, 0.075), (-0.37, 3.27, 0.058), (-0.16, 3.19, 0.046), (-0.14, 3.09, 0.036), (0.06, 3.02, 0.028), (0.08, 2.91, 0.018)),
             skin=0.12, chip=0.06, band=0.07, block=0.42,      # the dressed skin that the crack goes through, its chipped edges, the bands along its top and foot; the height of a block of the jambs
             # the timber prop: its middle (along, across), its side; the plate on its head (across, thick), the two braces under the plate: how far out and how far down they go
             prop=(0.46, -0.75), prop_side=0.16, prop_head=(1.10, 0.10), prop_brace=(0.42, 0.55),
             houses=(5.7, 11.7), west_d=3.5, east_d=2.4,       # the two houses along the stair, from s to s (a stair that climbs under the houses), their depths,
             house_gap=0.3)                    # how far from the stair's edge they stand

# the mason's handcart with its stack of stone (parts/lintel.py; DESIGN 8.10): its half size (along, across, up); the bed's height and thickness, the wheels' width
# across and their place along, the height of the handle and how far it leans back, the height of the rope round the stones; the stones from the foot up: (along, across, high,
# turn in radians, tone); what the mason sets on them when the cart is home: his last stone (along, across, turn), to the foot of `cap` (long, across, thick), the plate driven in under the lintel, as
# deep as the lintel, so that its front edge is seen in the lintel's own face; `new`: the tone of these two, fresh cut, a step paler than the old stones. UNITS: metres over the paving
CART = dict(half=(0.40, 0.26, 0.99), bed=(0.36, 0.07), wheel=(0.46, 0.06, 0.08), handle=0.98, lean=0.12, rope=1.62, cap=(1.24, 0.66, 0.12),
            stones=((0.56, 0.50, 0.53, 0.03, 1.02), (0.52, 0.48, 0.47, -0.06, 0.84), (0.54, 0.46, 0.49, 0.05, 1.05)), last=(0.52, 0.48, 0.04), new=1.22, joint=0.012)
CART['last_high'] = STALL['lintel_bottom'] - STALL['paved'] - CART['cap'][2] - CART['bed'][0] - sum(stone[2] for stone in CART['stones'])   # up to the plate under the lintel
# the same cart in the storm night when nobody has pushed it: the fall of the portal threw it on its side, away from the way for a body. (along, across) are from the middle of the cart that stood there,
# across toward the house. `half`: the box round what lies there; `foot`: where the soles of its wheels are; `lie`: the two stones that lie by the bed, each (along, across, its middle over the tread,
# turn, roll); `loose`: the third stone, which rolled down toward the square, (along, across, turn), and `wheel`: the wheel that came off and leans on it, (along, across, turn, roll): these two lie on the
# tread at their own place, a step lower than the cart (lintel.tread_top). UNITS: metres, radians
THROWN = dict(half=(0.42, 0.36, 0.55), foot=-0.34, lie=((0.12, 0.33, 0.26, 0.25, 0.0), (0.20, 0.27, 0.752, -0.35, 0.0)),
              loose=(-0.84, -0.02, 0.60), wheel=(-1.03, 0.26, 0.60, 1.22))
# the heap of the fallen portal (art/close/slide.py), in the frame of the portal. `half`, `middle`: the box that closes the way, half its size along, across and up, and its middle over the ground; `floor`: the drawn paving over the ground; `wide` between the jambs; `wall`: how far across the walls beside the
# stair begin; `steps`: where the stair goes on behind, the depth and the rise of a step; `crown`: how high the heap is at its highest, `first`, `second`: how high it is when a half of the lintel falls, `top_at` where across the highest is, `fall` what it loses for a metre
# beside it; `front`, `back`: how far it reaches toward the square and the lane, at shares of its height; `lintel`: the length of a half of the lintel; `rubble`, `gravel`: their sizes, `counts` how many are let
# fall, `toe` how many run out before it; `bedded`: the stones that stick in the dirt,
# sizes and tries, the large ones first; `clear`: where the cart, the crate and the stub of the prop lie, each a from, to, b from, to; `shades`: the colours of the stones and of the wood of a side (a draw each); `rolled`: where the apples lie
# that rolled out of their crate, `dark`: how dark the deepest gap is, `thrown`: the break of each stone of the cart, toward and at, `fresh`: how much
# lighter a break is than the skin; `colours`: of the stone's kinds, those of the walls and the treads beside it; `crate`: the side and the height of the crate of apples; `earth` and `mound`: the dirt between the stones, its colour and how high it may lie along the stair; `missed`: how many stones may find no place before the heap is full, `upon`: those that lie on the lintel's halves
# `seat`: what the lintel broke off at the tops of the jambs, whose upper `courses` break with it; for the jamb to the right of the way up, then for the left one, the `corner` that
# went with it (how far out over the opening's edge, how far down, how much more of that toward the square) and the `stub` of the lintel that stayed (how far its break
# stands back from the opening's edge at its foot and at its top); `night`: what is left of a colour of the jamb in a look of the storm night, so that the courses go on without a step from the
# mesh below, whose colours the palette of the night darkens (set against the jamb in the picture); `fresh`: how much lighter the breaks are
SLIDE = dict(half=(0.72, 1.50, 1.90), middle=1.5, seed=51, floor=0.07, wide=2.6, wall=1.2, steps=(1.2, 0.42, 0.17), crown=2.5, first=0.9, second=1.45, top_at=0.3, fall=0.45, front=((0.0, 0.25, 0.6, 1.0), (0.90, 0.74, 0.50, 0.32)),
             back=((0.0, 0.3, 1.0), (1.35, 1.0, 0.45)), lintel=1.28, rubble=(0.10, 0.2), gravel=(0.035, 0.08), counts=(140, 420), toe=160, bedded=(((0.24, 0.36), 700), ((0.13, 0.22), 2600), ((0.07, 0.12), 5000)), missed=40, upon=5,
             clear=((-1.6, -0.64, 0.18, 1.1), (-1.4, -0.72, -1.12, -0.48), (-1.2, -0.80, -0.28, 0.28)), shades=(12, 3), rolled=((-1.2, -0.38), (-1.52, -0.62), (-0.92, -0.18), (-1.42, -0.05), (-1.75, -0.9)), crate=(0.54, 0.43), dark=0.34, fresh=(1.04, 1.12), earth=(0.125, 0.11, 0.095), mound=((-0.62, -0.35, 0.0, 0.4, 0.9), (0.0, 0.9, 2.2, 2.0, 0.0)),
             seat=dict(courses=2, corner=((0.30, 0.52, 0.12), (0.30, 0.74, -0.08)), stub=((0.34, 0.16), (0.32, 0.42)), night=(0.63, 0.635, 0.645), fresh=(1.10, 1.22)),
             thrown=(((-0.8, 0.7, 0.2), (-0.16, 0.16, 0.1)), ((-0.35, 0.3, 1.0), (0.0, 0.0, 0.0)), ((-0.5, -0.35, 1.0), (0.0, 0.0, 0.06))),
             colours=dict(block=((0.60, 0.56, 0.49), (0.54, 0.50, 0.43)), small=((0.60, 0.56, 0.49), (0.54, 0.50, 0.43)), tread=((0.57, 0.55, 0.51), (0.51, 0.51, 0.49)), lintel=((0.58, 0.55, 0.49),),
                          rubble=((0.56, 0.52, 0.45), (0.49, 0.46, 0.41)), gravel=((0.48, 0.45, 0.39),), beam=((0.44, 0.33, 0.24),)))
# the crate of apples in the night (DESIGN 8.10): its slats on the paving, half the box they lie in; each slat (along, across, long, turn), each apple (along, across). UNITS: metres
CRUSHED = dict(half=(0.40, 0.38, 0.06), slat=(0.09, 0.022), slats=((-0.12, -0.10, 0.50, 0.3), (0.05, 0.08, 0.52, -0.5), (0.14, -0.14, 0.44, 1.1), (-0.10, 0.16, 0.40, 0.0), (0.02, -0.02, 0.46, 1.9)),
               apples=((-0.22, 0.06), (0.20, 0.20), (0.24, -0.04), (-0.04, -0.24)), apple=0.08)

WALL_FOOT = dict(reach=1.2, under=0.3)    # the foot of the walls of a building is `under` m under the lowest ground within `reach` m of its outline (houses.wall_foot)

# --- the bell tower (docs/DESIGN.md 7.6, 7.8): hollow, with a stair of landings round the wall up to the belfry
TOWER = dict(w=5.0, top=18.0, wall=0.5, door=(-37.6, -36.4), door_h=2.4, landing=1.0, rise=1.3, flights=10, stair_w=1.0, belfry=(37.8, 41.2),
             rail=(0.95, 0.04))    # the rail on the well's side of a flight: its height, and half its thickness in from the flight's edge
PORCH = dict(x0=-39.0, x1=-36.0, y0=1.6, y1=5.6, pier=0.6, roof_top=28.2, roof_thick=0.5)    # in front of the door of the church, on the square: a flat roof 3.6 m up

# the notice board of the church (parts/church.py; docs/DESIGN.md 10.6), under the porch before its south-west pier: beside the door, its face through the
# porch's opening to the square, where the front piers hide the least of it. `c` its middle; `turn`: the way it runs, degrees from the east, its face to the right of that way; the panel `w` wide from `low` to `high` over the paving; the posts; its roof `roof` = (long, deep, how far over the panel). UNITS: metres
CHURCH_BOARD = dict(c=(-37.82, 2.28), turn=102.0, w=1.16, low=0.82, high=1.77, thick=0.05, post=0.09, roof=(1.26, 0.40, 0.14))
# --- the lighthouse (docs/DESIGN.md 5.4, 7.13): a ground room behind the door, the keeper's room under the lamp room, a gallery outside it. Nothing is built between the ground
# room and the keeper's: that climb is a fade. UNITS: metres, heights over the floor of the ground room, `floor`; `top` the floor of the lamp room, `ground` the ceiling of the ground
# room, `room` the floor and the ceiling of the keeper's room, `slab` the thickness of the three floors; `climb` how far before the rungs her feet stand at the ladder; `log` the place of the keeper's log in the lamp room: from the axis, degrees round it
LIGHT = dict(floor=40.0, r0=4.2, wall=0.5, top=18.4, ground=3.4, room=(14.8, 18.0), slab=0.4, climb=0.40, door_deg=0.0, gallery_r=3.65, foot=((-21.0, 4.70), (-12.0, 4.62), (-9.0, 4.58), (-4.0, 4.46)),
             shaft=((-1.0, 4.28), (0.0, 4.20), (1.5, 4.035), (3.0, 3.87), (5.0, 3.65), (7.5, 3.385), (11.0, 3.12), (18.4, 2.83)), log=(1.9, 215.0))
# The keeper's room and the way up from it. UNITS: metres from the tower's axis (east, north). A ladder stands upright, its rungs run north and south: `x` the plane of its rungs, whose
# climber looks east; `y` its middle, `stile` from there to the middle of each stile, `thick` a stile, `rung` from one rung to the next, `over` how far the stiles go on over the upper floor,
# `free` what stays empty round a stile for her hands. The hatch lies before the rungs (x0, x1, y0, y1), and the climber steps off between the stiles onto the floor behind them. `up`: the ladder of the ground room, before a trap that stays shut.
# `spare`: the old lens that the keeper cleans, on its stand in the middle of the ground room: `at` its axis, `r` what stops a body, `stand` its foot and `high` its head over the floor.
# `shaft`: the box under the ceiling that the clock's weight comes down into, on the axis: half a side, how far down; the bed and the table (x0, x1, y0, y1, height); `trap`: the shut trap in the
# room's floor under the way up from the ground, with a rail on three sides of it, open to the west; `rise`: where she stands before it, coming up (data/links.tsv); `view`: where a body stands at the south window
KEEPER = dict(spare=dict(at=(0.10, 0.25), r=0.46, stand=0.52, high=1.72), ladder=dict(x=0.40, y=-1.45, stile=0.21, thick=0.04, rung=0.24, over=0.95, free=0.06), hatch=(-0.40, 0.40, -1.85, -1.05), up=dict(x=-2.70, y=0.0), shaft=(0.25, 0.70),
              bed=(-0.95, 0.95, 1.42, 2.18, 0.50), table=(-2.15, -1.60, -0.05, 0.95, 0.76), trap=(1.40, 2.15, -0.38, 0.38), rise=(0.95, 0.35), view=(-0.35, -1.95))
# The great lamp of the lamp room and its clockwork. UNITS: metres from the axis (east, north) and over the floor of the lamp room. The lens (`rings`) stands on an open iron
# stand, `r` round and `high`, so that the weight on the axis is seen as it goes down through the hole in the floor (`hole` half its side). `crank`: the free end of the axle, which points west;
# a turn of `arm` round it, the handle `handle` long; `case`: the housing of the clockwork that bears the axle (x0, x1, y0, y1, foot, head), lower than the crank, which is looked at over it;
# `hold`: the iron plate on the housing where her left hand lies: north of the axle, over the floor. `weight`: its upper end, where the rope is tied, when it is wound up, how far it goes down from there, its
# radius and height. `drum`: the rope hangs from its side to the weight on the axis, so its axle lies `y` = `r` north of that (`r` to the middle of the rope), at
# `high`, along the axle of the crank; `half` its length. `rings`: the glass of the lens from
# its foot up, each (foot, head, radius at the foot, radius at the head): two rings of prisms, the three of the bull's eye belt, the widest, and five rings of prisms that lean in as a beehive.
# KEEP IN SYNC: src/scene/Lamps.h kLens, the light that burns in them (test_parts.py LanternTest).
LAMP = dict(r=0.50, high=1.20, hole=0.16, 
            rings=((1.24, 1.34, 0.39, 0.45), (1.34, 1.46, 0.48, 0.52), (1.46, 1.62, 0.55, 0.57), (1.62, 1.88, 0.58, 0.58), (1.88, 2.08, 0.57, 0.55),
                   (2.08, 2.24, 0.52, 0.49), (2.24, 2.41, 0.46, 0.43), (2.41, 2.57, 0.41, 0.36), (2.57, 2.72, 0.34, 0.29), (2.72, 2.87, 0.27, 0.21)),
            crank=dict(at=(-1.18, 0.20, 1.12), arm=0.16, handle=0.12), hold=(0.27, 1.18),
            case=(-1.12, -0.72, 0.00, 0.50, 0.50, 0.92),
            weight=dict(top=0.90, travel=0.85, r=0.11, high=0.42), drum=dict(y=0.074, high=1.04, r=0.074, half=0.075))
# the biscuit tin of the photos on the gallery (parts/lighthouse.py; docs/DESIGN.md 5.1, beat 8), against the low wall of the lamp room: `at` = (metres from the tower's
# axis, degrees round it from the east), between the place where the night's story starts and the spot of N1; long, deep, high
TIN_BOX = dict(at=(2.52, -68.0), size=(0.34, 0.25, 0.12))
LIGHT_TOP = LIGHT['floor'] + LIGHT['top']               # the floor of the lamp room, 18.4 m over the door
# The outside of the lighthouse (DESIGN 7.13; island/solids/beacon.py). Under the floor the white shaft goes on as LIGHT `foot`: (height over the floor, radius), never wider than the round
# terrace wall that stood there, since the lighthouse road passes 0.2 m from it and 16 to 20 m under the door. UNITS: metres from the axis and over the floor; degrees round the axis from
# the east, counter-clockwise.
# `court`: the level court before the door, (degrees, how far it goes), from the head of the stair round the east; `walls`: the parts of its edge with a wall and a parapet (from, to, its foot), open between, where
# the road comes in; `bench`: from, to (degrees), how deep, how high.
# `paved`: the flags of the court in rings round the shaft: from, to (degrees), where the first ring begins, how wide a ring is, how long its stones, the strip of earth and grass left at the
# foot of the wall; `mouth`: where the road comes in (from, to, how far out): its earth goes on to the door, no flag lies on the slope; `oil`, `rope`: the keeper's cans and his coil of rope at the foot of the shaft (degrees, metres from the axis).
# `stair`: down round the west side on arches, `r` its outer face, `inner` the inner side of its parapet, `bed` how far it goes into the shaft; the flight goes from `top` down to `foot` (degrees), the landing on to `end`; its floor
# goes on `over` degrees level into the court, over the edge of the ground's cells there, and its flags on to the azimuth `flags`, where the road comes in;
# `low` over the floor; `steps` risers; `parapet`: the head of its wall and of its coping, `end_wall`: how thick the wall at the end of the landing is; `sill` how much lower they are on the landing, where she looks at the sea; `wide`: how much farther out the end of the landing goes (degrees, metres). `walk`: the middle and the width of the way on it (ways.py `beaconstair`).
# `arches`: (degrees, half a width) under the landing and the flight; `crown`: how far the stones over an arch keep under the walk, and the depth of its ring.
# `feet`: (from, to, in degrees, the height its foot stands at) of each pier; a foot is `steps` of `high`, each `wider` than the one over it.
# `rock`: the base of laid stone that bears the piers: (degrees, its foot, the radius there, the height at which it has leaned out to its radius at the top, that radius and the height of the top).
# It leans out little by little, so that the high sun still reaches its face, and covers the ground under the cottage as far as the wall of the road goes (cutwalls.py). Behind it, on the east, the
# piers stand on the `ledge` of the ground (degrees, its radius, its height), before which the island's own rock stands
# (parts/clearance.py); the crag of the market's art is left out `crag` m round the axis there.
# `rock_faces`: how `rock` is drawn: `sides` even steps round; the lowest part `upright` of its height is upright, and the lean over it is of `rows` low rows.
# `windows`: those of the shaft (degrees, half a width, sill, spring), the two upper ones on the windows of the keeper's room.
# `skirt`: the highest ground against the shaft where the stair is not (degrees, height); `reach`: how far out the ground is held under it; `store`: the shut door of the oil store on the
# landing (degrees, half a width, how high its head springs)
# `portal`: the stone arch round the door: half its opening, the height it springs from, the depth of its ring, how far it stands out of the wall, the bars of the fanlight;
# `bands`: the string courses on the shaft (foot, how high, how far out); `seam`: the one that closes the bare stone under the stair against the lime over it (how high, how far out);
# `rubble`: the loose stones at the feet of the piers (degrees, metres from the axis, their size)
# `plinth`: the plain course at the foot of the shaft: its two parts beside the door (from, to), how far out, how high
BEACON = dict(court=((318.0, 6.2), (340.0, 6.2), (344.0, 5.0), (373.5, 5.0), (375.0, 7.2), (398.0, 7.4), (410.0, 7.3), (420.0, 6.9), (430.0, 6.45), (444.0, 6.0)), walls=((318.0, 340.0, -9.0), (375.0, 444.0, -5.5)),
              wall=dict(thick=0.36, high=0.75, cap=0.12), bench=(27.0, 54.0, 0.56, 0.47),
              paved=dict(turn=(338.0, 442.0), inner=4.30, mouth=(338.0, 382.0, 7.6), rows=0.62, long=(0.5, 0.85), strip=0.42, colours=((0.74, 0.69, 0.61), (0.70, 0.65, 0.58), (0.78, 0.73, 0.65))),
              oil=((57.5, 4.62), (61.5, 4.66)), rope=(68.0, 4.80),
              stair=dict(r=5.95, inner=5.72, bed=4.0, top=318.0, foot=226.0, end=174.0, end_wall=0.30, over=8.0, flags=338.0, low=-5.1, steps=30, parapet=(0.93, 1.07), sill=0.12, wide=((174.0, 0.35), (182.0, 0.35), (192.0, 0.0))), walk=(5.13, 1.1),
              arches=((211.0, 1.24), (241.33, 1.20), (272.0, 1.20), (302.67, 1.20)), crown=(0.12, 0.28),
              feet=((174.0, 199.06, -12.0), (222.94, 229.77, -12.0), (252.89, 260.44, -11.4), (283.56, 291.11, -15.9), (314.23, 318.0, -11.4)), foot=dict(steps=3, high=0.35, wider=0.08),
              rock=((166.0, -14.9, 5.6, -10.5, 6.0, -5.3), (176.0, -15.4, 6.0, -10.5, 6.55, -7.0), (185.0, -16.2, 5.6, -11.3, 6.45, -8.8), (191.0, -17.0, 5.20, -12.9, 6.20, -12.0),
                    (211.0, -18.1, 5.15, -12.2, 6.15, -11.8), (226.0, -19.1, 5.18, -12.2, 6.30, -12.0), (241.0, -20.0, 5.21, -12.2, 6.25, -11.4), (256.5, -21.1, 5.30, -12.1, 6.35, -11.4),
                    (268.0, -18.6, 5.45, -12.4, 6.25, -9.5), (276.0, -18.6, 6.00, -12.8, 6.35, -9.4), (284.0, -18.6, 6.70, -13.0, 6.75, -9.3), (293.0, -18.8, 7.50, -13.4, 7.20, -8.5),
                    (301.0, -19.2, 8.50, -13.5, 7.75, -7.7), (308.0, -19.6, 9.10, -13.5, 8.20, -7.5), (318.0, -20.0, 9.50, -13.2, 8.95, -6.6)),
              rock_faces=dict(sides=38, rows=8, upright=0.3),
              ledge=((276.0, 6.60, -9.4), (284.0, 6.80, -9.4), (292.0, 7.00, -8.4), (300.0, 7.50, -7.7), (309.0, 7.90, -7.7)), crag=10.6,
              skirt=((84.0, 0.0), (100.0, -1.4), (134.0, -4.4), (176.0, -5.8), (194.0, -10.0)), reach=9.0, plinth=((14.0, 84.0), (320.0, 346.0), 0.14, 0.70), store=(215.0, 0.50, 1.62),
              portal=dict(half=0.73, spring=2.4, ring=0.34, out=0.20, rays=5), windows=((260.0, 0.36, 15.75, 16.45), (160.0, 0.36, 15.75, 16.45), (260.0, 0.37, 6.6, 7.5), (215.0, 0.37, 5.0, 5.9), (22.0, 0.37, 6.6, 7.5)),
              bands=((4.10, 0.24, 0.09), (12.60, 0.24, 0.09)),
              seam=(0.22, 0.08),
              rubble=((203.0, 5.30, 0.62), (207.5, 5.62, 0.36), (219.0, 5.25, 0.50), (233.0, 5.60, 0.44), (236.5, 5.20, 0.70), (249.0, 5.55, 0.52), (263.5, 5.35, 0.66), (267.5, 5.70, 0.38), (280.0, 5.40, 0.48),
                      (294.5, 5.65, 0.60), (299.0, 5.95, 0.40), (311.0, 5.75, 0.55)))
# the lantern over the lamp room. UNITS: metres from the axis and over the floor of the lamp room; degrees round the axis. `r`: the circle of the panes, `sill` the head of the low wall that bears them,
# `door` the heads of its two doors and the lower ring across the posts, `ring` the upper one, `head` the head of the glass; `posts`: their azimuths (a door between the first and the last, one in the middle; none stands on the way of a look from the north or the south through the lens), `post`
# how deep and how wide; `eave`: the gutter from the head of the glass out to the rim of the roof, (radius, height); `dome`: the foot of the copper (radius, height) and its rise, `inner` the same
# of the vault under it, `eye` the radius where both end; `vent`: the drum on it (radius, height), `ball` the radius of the ball over that.
LANTERN = dict(r=2.20, sill=1.16, door=2.30, ring=3.28, head=4.25, posts=(20.0, 66.0, 114.0, 160.0, 200.0, 246.0, 294.0, 340.0), post=(0.12, 0.085),
               eave=((2.26, 4.23), (2.32, 4.36), (2.46, 4.40), (2.46, 4.47), (2.40, 4.49)), dome=(2.40, 4.48, 2.55), inner=(2.12, 4.33, 2.36), eye=0.36, vent=(0.36, 0.34), ball=0.34,
               # what bears the gallery, (radius, height) from the shaft up to its lip: a band of stone round the head of the shaft, over the windows of the keeper's room, and over it the moulded edge on slender brackets: how many, how wide, their outline
               cornice=((2.78, -1.34), (2.99, -1.32), (2.99, -1.02), (3.06, -1.00), (3.06, -0.91), (2.78, -0.90), (2.78, -0.40), (3.52, -0.40), (3.55, -0.31), (3.62, -0.25), (3.69, -0.21), (3.69, -0.02), (3.40, -0.02)),
               brackets=dict(n=10, wide=0.50, line=((2.74, -0.94), (3.00, -0.94), (3.07, -0.80), (3.23, -0.63), (3.44, -0.52), (3.54, -0.40), (2.74, -0.40))),
               # the rail of the gallery: the azimuth of its first post, how many, the heights of its thin bars and of its hand rail
               rail=dict(first=10.0, n=18, bars=(0.34, 0.67), high=1.0))

# --- the keeper's cottage (the child's room) and the bell stair with the cellar under it (8.11)
# a piece of the cemetery wall at the turn of its path, where the grave candles stand (a find): the bank wall of the path that held them went with the bank when the
# headland was drawn again (DESIGN 7.13). On the inner side of the turn, 1.3 m under the path of the cemetery view (finds.py) and 3 m from it: its top stays under the view
# to the sea, and it is off the camera's arm (4 m behind the head, the arm when it was placed; the wheel now takes it to 5 m, not looked at since) there: 2.4 m east of it it filled a quarter of the frame. Its centre, the angle of its
# length, its length and thickness in plan, its top over the path
# What looks into a room (town/indoors.py): a point `before` m before a face lies in it, up to `high` m over its floor; its plaster is moved `part` of the way to the pale `wash`
INDOORS = dict(before=0.05, high=9.0, part=0.7, wash="#FFE3C6")

# The lamps of the rooms (parts/scenes.py room_lamps): a room that is entered has a lamp hung from its ceiling. `rooms`: a name, the find whose floor
# it shares, and the lamp's place from that find (east, north); a room with no find names its floor of FLOORS, and the place is the island's. UNITS: metres: it hangs `hang` over the floor on a chain as long as the ceiling asks, never less than `drop` under it nor lower than `clear` (a head passes); a ceiling is looked for
# `reach` up; its light reaches `range` with `intensity`.
# (The ground room of the lighthouse has none: the shader has no place for one more lamp in the evening, and the lanterns of its door stand outside.)
ROOM_LAMPS = dict(hang=2.7, clear=2.15, drop=0.35, reach=12.0, range=7.5, intensity=8.0,
                  rooms=(('office upper', 'office_upper', (1.1, -12.4)), ('hall', 'ledgers', (1.2, 0.8)), ('nave', 'pews', (0.0, 0.0)),
                         ('sanctuary', 'altar', (1.4, 0.0)), ('keeper room', 'keeper_room', (LIGHTHOUSE[0] - 1.45, LIGHTHOUSE[1] + 0.45))))      # (the keeper's: before his table; at the trap it lit a bare wall)
# The lanterns of the key buildings' doors (parts/scenes.py room_lamps; DESIGN 6.2: a landmark is told by its light, not by a palette of its own): a pair on
# brackets, one to each side of the door, mounted on the wall that is drawn there. `doors`: a name, the find whose floor the door shares, the middle of the
# door (x, y) and the wall's outward normal. UNITS: metres: `aside` from the door's middle, `height` over the floor, the bracket
# `arm` out from the wall; the ray to the wall starts `out` before the place and goes `reach` in; the light reaches `range` with `intensity`.
DOOR_LAMPS = dict(aside=1.5, height=2.5, arm=0.35, out=2.0, reach=3.0, range=9.0, intensity=10.0,
                  doors=(('church door', 'pews', (-39.0, 4.0), (1.0, 0.0)), ('lighthouse door', 'oilskins', (0.6, 14.0), (1.0, 0.0))))
# The lamps that do not burn on a night (DESIGN 6.11, 10.2; the prop states of the town file). In the storm none does but those of the rooms of `storm_lit` (names of
# ROOM_LAMPS, and the prop whose candle stands under a roof of its own, 3.14): the church; the wayside shrines; the fire in the stove of the office is no lamp of the town and is a faint glow from the quay (OFFICE ground_room fire). On the festival night the quay's lamps at the x of `festival_dark` are out from the start, so the glowing sea at the quay's
# foot is seen beside darker stone; the one at x 4 burns: it is the middle of the first picture of that night. An empty tuple lights them all. In the evening the string at the x of `strings_dark` gives no light of its own: a street
# lamp stands 2.3 m from it. The stage's two lamps burn on the festival night alone (STAGE lamps).
LAMP_NIGHTS = dict(storm_lit=('nave', 'sanctuary', 'radio', 'shrine'), festival_dark=(-18.0, 16.4, 24.0), strings_dark=(14.0,))
# The shrines beside the ways that lead through the storm night (finds.wayside; docs/DESIGN.md 6.11): name, x, y, the way it looks (x, y), district. With the four of the table of finds they
# are the fewest found by which a light lies ahead at each meeting of two ways; none stands under 3 m, where the surge would have put its candle out (3.14, tide).
WAYSIDE = (('upper lane shrine', 21.78, 29.38, -0.479, -0.878, 'lanes'),
           ('east stair shrine', 43.35, -17.40, -1.000, 0.000, 'harbour'),
           ('west lane shrine', -27.89, 35.58, 0.260, -0.966, 'lanes'),
           ('cemetery shrine', -42.00, 16.05, 0.000, -1.000, 'church'),
           ('hill road shrine', -12.26, 11.98, 0.897, 0.441, 'summit'),
           ('headland shrine', -58.32, 9.12, 0.932, -0.362, 'church'),
           ('mule bend shrine', -29.10, -13.05, 0.010, 1.000, 'church'),
           ('olive shrine', 43.29, 7.27, -0.493, 0.870, 'lanes'),
           ('sea stair shrine', 17.65, -15.90, -1.000, 0.000, 'market'),
           ('shed steps shrine', 33.58, -2.17, 0.999, -0.034, 'market'))
# What counts as a light ahead (sight.unlit_junctions): no nearer than `near` m, which is the shrine one stands at (the two fronts are where the night leads to and count from any distance), no farther than `far`; a shrine is seen from its front and both sides,
# up to the cosine `aside` behind them. `merge`: ways that meet within this many metres are one junction; `look`: from how
# far round it a body looks out; `body`: the last stretch of a line of sight, which is the shrine itself. `own`: the
# meeting before the lighthouse door, whose light is the lantern that is hung there by day (10.6); the church comes in sight a few steps further (the first lead of the night).
LIGHT_AHEAD = dict(near=4.5, far=55.0, aside=-0.3, merge=5.0, look=4.5, body=0.6, own=['beaconstair', 'lighthouseroad'])
# The candles of the church (parts/church.py; docs/DESIGN.md 6.11, 10.6): they stand there in every state and burn in the storm night alone, when people shelter there; the evening's
# lamps are as many as the shader takes, and these are none of them. `rows`: (x, y, height over the floor) of each candle on a ledge: the altar's cloth, the sill of the
# painted niche, the sill of the niche by the door, where the person of the shelter stands. `stands`: the candlesticks on the floor before the altar, the same way. `brackets`: the x of the candles on the long walls, between the
# windows, `high` over the floor and `out` from the wall. `lights`: (x, y, height, range, intensity): one to a group of flames, among them, so that its glow is theirs (from an intensity of 5 up a
# light has a glow: src/scene/Lamps.h kHaloStrength); one before the painted niche and one before the altar; and one at the lantern over the pews, the light the walls throw back from end to end of the nave
CHURCH_CANDLES = dict(rows=((-52.35, 4.15, 1.06), (-52.2, 4.4, 1.06), (-52.2, 5.6, 1.06), (-52.35, 5.85, 1.06),
                            (-53.65, 3.75, 1.2), (-53.65, 4.25, 1.2), (-53.65, 5.75, 1.2), (-53.65, 6.25, 1.2),
                            (-39.4, 7.45, 2.2), (-39.4, 7.6, 2.2), (-39.4, 7.75, 2.2)),
                      stands=((-51.2, 3.55, 1.25), (-51.2, 6.45, 1.25)),
                      brackets=(-50.55, -47.85, -45.15, -42.45), high=2.5, out=0.16, flame=0.17,
                      lights=((-52.25, 4.3, 1.42, 12.0, 6.0), (-52.25, 5.7, 1.42, 12.0, 6.0), (-53.0, 5.0, 2.4, 9.0, 4.5), (-39.42, 7.6, 2.55, 12.0, 5.0),
                              (-50.5, 5.0, 1.3, 9.0, 4.8), (-46.5, 5.0, 3.4, 22.0, 4.2)), bracket_light=(9.0, 1.8, 0.45))
# what the people who shelter in the church have brought (parts/church.py nave_shelter), in the storm night: a crate with blankets in the corner by the door, a bedroll beside it, and a
# blanket over the back of the last pew: their middles (x, y)
SHELTER = dict(crate=(-39.95, 8.02), roll=(-40.72, 8.16), pew=(-43.1, 5.6))
# what stands before the houses of the quay row (parts/harbour.py quay_things): (kind, the house, the middle along its front from the front's middle, metres out of the front, how long). The art draws the
# benches (art/harbour/look.py quay_props), the generator the rest and what stops a body: `bench` and `crates` how deep and how high; a heap of `net` (half as long, half as wide, high) is walked over
QUAY_THINGS = (('bench', 'quay_west', 1.17, 0.35, 1.1), ('net', 'quay_store', 1.75, 0.8, 0.7),
               ('bench', 'quay_pier', 1.72, 0.35, 1.05), ('crates', 'quay_east', 2.92, 0.55, 1.3), ('net', 'quay_east', 0.9, 1.1, 0.7))
QUAY_BODY = dict(bench=(0.5, 0.96), crates=(0.5, 0.96), net=(0.45, 0.29))   # UNITS: metres
QUAY_COILS = dict(xs=(-20.0, 6.0, 38.5), aside=(0.75, 0.35), r=0.36, turns=5, thick=0.028)   # a coil of rope beside the bollards at these x, its rings side by side on the stone
STEP, BLOCK = 0.45, 1.0      # UNITS: metres: a body walks up STEP (src/scene/Player.h stepHeight); goods and furniture that are drawn no higher than that stop it with a body BLOCK high (blocks.stop)
BENCH = dict(body=(1.8, 0.5, 0.96), back=(0.7, 1.1, 1.5, 1.9), aside=(0.0, -0.6, 0.6, -1.2, 1.2, -1.8, 1.8), level=0.15, near=0.6)   # UNITS: metres: an overlook's bench: what of it stops a body (long, deep, high), the places tried behind its point and to a side, the most the ground under its legs and seat differs, and how near the overlook's height it lies
# the father's bench in the storm night (finds.py `keeper bench night`): blown down to the upper north lane, still upright, at the lane's upper edge and turned a little across it, its seat
# to who comes down from the lighthouse: its middle (x, y), its turn (radians), how far before the seat a body stands (the place of that name, town/places.py), and what stays free of the lane
NIGHT_BENCH = dict(at=(-18.23, 33.33), facing=2.48, stand=1.0, free=1.2)   # UNITS: metres
# the graves of the cemetery on the grass beside the cemetery path, seen by who walks it either way: (x, y, the turn in degrees, a round-headed stone `o` or a cross `x`, `+`: flowers
# before it); how wide, thick and high a stone is and how deep its foot stands in the ground
GRAVES = dict(size=(0.6, 0.16, 0.95, 0.25), at=((-44.2, 16.5, 176.0, 'o'), (-43.2, 16.6, 183.0, 'x+'), (-42.3, 16.9, 178.0, 'o+'), (-42.4, 18.0, 180.0, 'x')))      # UNITS: metres
GRAVE_WALL = dict(c=(-54.47, 10.01), ang=0.67, size=(1.8, 0.5), top=1.6)
BELLSTAIR = dict(x=-40.0, y0=14.8, y1=17.4, w=1.8, floor=22.9, landing=(17.4, 18.1), door=1.6, room=(-41.6, -38.4, 18.6, 22.2), crates=(21.3, 22.2), roof=25.0, wall=0.5)

# --- heights of the levels
QUAY_Z = 1.0
# passage_w, the stair from the quay up to the lower lane under the house on its arch: its foot on the line of the fronts (lots.quay_frame: the back edge of the
# quay at x -8.3, 0.5 m off the corner house's wall: the plan's touch) and its top in the lane, 10.45 m up the normal of the row there (7.7 degrees west of north), so that it runs square to the houses and through
# the middle of their arch (it ran due north, 7 degrees across the arch, its foot 1.5 m out on the quay); w its width
PASSAGE_W = dict(foot=(-8.3, -20.604), top=(-9.699, -10.248), w=2.4)
# the west steps, from the lane straight on over the head of the passage: who comes up from the quay sees the next flight before them; and the swing of the lane north over that head, a
# landing: `by` metres at x `at`, nothing `reach` m to each side of it (carve.profile), so that the lane's points east of it, and the houses along them, stay where they are
WEST_STEPS = [(-9.7, -8.8), (-9.7, -8.25), (-9.62, -7.75), (-9.36, -7.31), (-8.9, -7.05), (-8.4, -6.95), (-6.3, -6.95), (-5.9, -6.89), (-5.54, -6.7), (-5.25, -6.41), (-5.06, -6.05), (-5.0, -5.65), (-5.0, -4.2)]      # its turns round: at a sharp one the upper treads stood over the lower
LANE_SWING = dict(at=-10.6, reach=4.6, by=1.25)
# the quay row's views, shared by its three pieces (row, lanes, second): its west end with the corner house, the middle by the sea stair, the sheds and the east end
MARKET_VIEWS = (('arrival', (15.0, 8.6, -9.0, 0.0, 0.05)), ('hall', (9.2, 1.0, -38.0, 0.17, 0.18)), ('square', (6.0, 8.6, -7.5, 1.45, 0.0)), ('stall', (23.0, 8.6, -7.8, 1.0, 0.05)),
                ('west_steps', (-7.4, 11.2, -4.8, 1.45, -0.15)), ('east', (25.6, 8.6, -8.4, 1.4, 0.05)), ('fallen', (3.5, 8.6, -8.0, -0.6, 0.05)),
                ('orchard', (34.6, 7.5, -9.0, 0.6, 0.1)))
QUAY_VIEWS = (('west', (-10.0, 1.0, -26.0, -0.35, 0.25)), ('middle', (8.0, 1.0, -25.0, 0.45, 0.2)), ('east', (34.0, 1.0, -27.0, 0.5, 0.2)), ('first', ()))
# the ground of the whole island (DESIGN 7.13), looked at from its ways: each stands on a way, and the rock that no cliff covers, the cliffs and the earth ways
# lie 15 to 35 m ahead (a third-person camera shows a high thing from a distance, not by looking up). The olive path up its terraces; the mule road west to
# its hairpin; the lighthouse road at its first bend, the crag on the right; the keeper's path from the road's top, down over the town; the north cliff
# path from the landing, up the bowl; the north-east cape from the olive path's end; the church headland from the mule road; the west cape from the
# headland over the cliff stair; the market's slopes from the orchard (from the square or the head of the steps of the sheds a house or the hall fills
# the frame)
TERRAIN_VIEWS = (('olive', (39.0, 12.4, 5.6, 0.95, 0.0)), ('mule', (-22.0, 11.1, -11.6, -1.47, 0.05)), ('lightroad', (-3.0, 19.2, 6.5, -1.06, 0.1)),
                 ('keeper', (8.5, 38.6, 19.5, -2.94, -0.3)), ('cliffpath', (6.0, 3.1, 50.0, 2.7, 0.2)), ('cape_ne', (37.6, 13.5, 20.0, 1.1, -0.1)),
                 ('headland', (-30.0, 14.3, -12.0, -0.96, 0.15)), ('cape_w', (-54.0, 16.8, -3.0, -1.45, -0.1)),
                 ('market', (34.6, 7.7, -9.0, -0.3, 0.15)))
# views that belong to no piece of art (tools/shots.py NAME): a study of the whole map
STUDY_VIEWS = dict(terrain=TERRAIN_VIEWS)
# The pieces of hand-made art (docs/ARCHITECTURE.md, Hand-made art) and what of the plan each replaces: the plan keeps them (footprint, ground cut, sight lines, the reach rule, the
# solid, which the game is given as a collider), the generator no longer draws them, and the art's meshes are drawn instead (town/art.py). `houses`: tags of
# the buildings; `arches`: the ways their arches stand over (lots.arches); `pieces`: other solids of the plan it draws
# (the harbour office, parts/harbour.py office); `ground`: the ground of its area stays calm, without the detail of land.DETAIL (DESIGN 7.13); `bollards`, `lamps`: x of the props of
# the quay whose posts go (a lamp's light stays); `baked`: the folder of its pieces, each a .glb and its occlusion map (tools/art/export.py, art.baked);
# `views`: where a piece is looked at in the game (tools/shots.py, DESIGN 6.9), each a name and the game's --start: feet x, height, island y (the game's z), yaw
# (0 looks along +y, pi/2 along +x), an optional pitch; an empty start is the town's own first frame.
ART = dict(harbour=dict(baked='art/harbour_baked', area=(-31.0, -34.0, 52.0, -6.0), ground=False, houses=('quay_west', 'quay_store', 'quay_pier', 'quay_east', 'corner', 'sea_roof', 'shed1',
                                                                                    'shed2', 'shed3'),
                        arches=('passage_w', 'seastair', 'eaststair'), pieces=('office', 'hut', 'loft'),
                        bollards=(-20.0, -13.5, -7.0, -0.5, 6.0, 12.5, 19.0, 25.5, 32.0, 38.5), lamps=(-18.0, -7.0, 4.0, 16.4, 24.0, 33.0),
                        views=dict(hut=(('near', (-21.0, 2.6, -27.0, -0.98)), ('first', ())),
                                   office=(('near', (9.5, 1.0, -29.5, -0.55, 0.12)), ('first', ()), ('ground', (1.6, 1.0, -13.4, -2.85)), ('upper', (4.8, 5.0, -18.2, -0.15, 0.2))),
                                   loft=(('near', (24.29, 5.3, -19.11, 0.1, 0.1)), ('in', (25.15, 5.3, -15.58, 1.05, 0.0))),
                                   row=QUAY_VIEWS, lanes=QUAY_VIEWS, second=QUAY_VIEWS,
                                   studio=(('door', (-21.6, 1.0, -26.6, 0.681, 0.035)), ('front', (-17.0, 1.0, -27.6, -0.15, 0.08)))),
                        storm=1.25),     # B: the storm's line on the outer walls of the harbour's buildings, over the quay (the same night, the same sea)
           # the market (DESIGN 7.2), its area starts where the harbour's ends (the square's south strip is the harbour's)
           market=dict(baked='art/market_baked', area=(-8.0, -10.0, 46.0, 8.0), ground=True, houses=(), arches=(), pieces=('hall', 'm_ruin', 'orchard'), bollards=(), lamps=(),
                       views=dict(hall=MARKET_VIEWS + (('upper', (14.0, 16.0, -0.4, 1.42, 0.1)), ('upper_w', (19.5, 16.0, -0.9, -1.0, 0.1)), ('front', (15.0, 8.6, -8.8, 0.0, 0.3))))),
           # the summit (DESIGN 7.2, Q4): the keeper's cottage, then the lighthouse; the art does not draw its ground
           summit=dict(baked='art/summit_baked', area=(-12.0, 2.0, 14.0, 24.0), ground=False, houses=(), arches=(), pieces=('cottage', 'lighthouse'), bollards=(),
                       lamps=(), views=dict(cottage=(('road', (6.0, 39.0, 15.5, 3.0, -0.25)), ('in', (3.9, 34.8, 9.8, 2.6, 0.3)),
                                                     ('in_w', (7.3, 34.8, 8.0, -1.29, 0.15))),
                                      lighthouse=(('road', (9.0, 38.9, 18.0, -1.87, 0.3)), ('ground', (-2.2, 40.0, 12.0, -0.73, 0.45)),
                                                  ('lamp', (-4.55, 58.4, 15.5, -2.52, 0.1)),
                                                  ('gallery', (-1.0, 58.4, 14.0, -1.57, 0.15))))),
           # the plain houses of the plan (DESIGN 6.12): the fill houses (art/houses);
           # `plinth`: they stand on the plan's plinth over the ground as it lies (world.on_plinth), their walls down to the lowest ground round them
           houses=dict(baked='art/houses_baked', area=(-70.0, -30.0, 60.0, 50.0), ground=False, plinth=True, houses=('fill1', 'fill2'), arches=(), pieces=(),
                       bollards=(), lamps=(),
                       views=dict(fill1=(('street', (-51.45, 19.40, 13.37, -2.285, 0.01)),), fill2=(('street', (35.86, 6.49, -10.50, 1.580, 0.19)),))),
           # the church square (DESIGN 7.2, 7.8): the church (the plan's house tagged 'church') and its porch, then the tower; the art does not
           # draw its ground
           church=dict(baked='art/church_baked', area=(-60.0, -6.0, -28.0, 24.0), ground=False, houses=('church', 'tower'), arches=(),
                       pieces=('porch', 'belfry', 'cellar'), bollards=(), lamps=(),
                       views=dict(church=(('square', (-31.0, 24.6, 3.0, -1.57, 0.3)), ('nave', (-44.5, 24.4, 4.0, -1.57, 0.15)),
                                          ('back', (-48.0, 24.4, 6.6, 1.57, 0.25))),
                                  porch=(('square', (-33.2, 24.6, -3.5, -0.6, 0.25)),),
                                  tower=(('square', (-27.0, 24.6, 0.0, -0.81, 0.75)),),
                                  belfry=(('well', (-37.0, 24.6, 9.5, 0.0, 1.0)), ('top', (-38.5, 37.6, 8.0, 0.785, 0.15))),
                                  cellar=(('landing', (-40.0, 22.9, 17.2, 0.0, 0.5)),))),
           # the houses of the five courts (DESIGN 7.2; their numbers: directions.py): on the plinth as the plain houses are
           courts=dict(baked='art/courts_baked', area=(-48.0, -22.0, 44.0, 52.0), ground=False, plinth=True,
                       houses=('sayo', 'ana', 'stall_w', 'stall_e', 'aji', 'buri', 'iwa', 'masu', 'tobi', 'hamo', 'shira'), arches=(), pieces=(),
                       bollards=(), lamps=(),
                       views=dict(sayo=(('court', (31.0, 13.25, 6.0, -0.75, 0.0)),), ana=(('court', (32.2, 13.25, 7.6, 0.14, 0.0)),))))
# the pieces of the hand-made art whose loose cloth hangs in the wind (town/__init__.py art_cloth): the row of the quay with the washing on its upper front and the hem of its
# awning; the share of the open wind's way that they swing, in the lee of the wall
ART_CLOTH = dict(row=0.5)
# the occlusion maps of the hand-made art (docs/ARCHITECTURE.md, Hand-made art): tools/art/export.py bakes a piece's map at about `texel` m a pixel (a piece named in
# `texel_of` at its own: a house of the middle town seen from the street may take a coarser one), its side a power of two in `piece_sides`; town/art.py
# packs every piece's map into the town's one map, which is never more than `side` pixels a side (8192 is 32 MB compressed to BC4, 43 MB with its
# mips on the GPU; the next power of two, four times that, is refused: a coarser texel instead)
ART_MAP = dict(texel=0.03, texel_of=dict(hall=0.055, fallen=0.065, cottage=0.065, loft=0.06, lighthouse=0.05, church=0.036, porch=0.065, tower=0.065, belfry=0.065, cellar=0.065, sayo=0.05, ana=0.05, stall_w=0.065, stall_e=0.065,
                                         **{t: 0.10 for t in ('aji', 'buri', 'iwa', 'masu', 'tobi', 'hamo', 'shira')}, **{t: 0.08 for t in ART["houses"]["houses"]}), piece_sides=(256, 4096), side=8192,
               grain=dict(reach=5, tone=30))   # `grain`: what the grain of the bake is taken out with when the maps are packed (town/art.py ungrain): the texels round one it looks at, and how far apart (of 255) two values are still one surface. `texel_of`: the market's
# pieces (seen from the square), the net loft (its small room seen through its door) and the summit's cottage (from the road and its room), never at the harbour's arm's length: each at the coarsest texel
# that keeps its side (1024 the hall, 512 the rest), so the town's map stays 8192 x 4096 (town/art.py pack: the upper half of the square)
# the windows of the art (DESIGN 6.11, town/art.py window_meshes): the glass of a piece is cut into windows, one mesh each (the game lights a share of them, by their
# order in the town file: scene/SceneData.h WindowDraw); pieces of glass whose centres lie within `join` m are one window (the two leaves of an open window are about 1 m apart, the
# next window 1.5 m or more). `night`: the pieces whose glass glows at the storm night: the church and its tower (11.2). The glow of the radio's dial over the quay (10.6)
# is that of the lit room itself: the windows of the office have no glass
WINDOWS = dict(join=1.2, night=('church', 'tower'))
# The day in the rooms (town/__init__.py lamps; DESIGN 6.12): what comes in at a window or an open door, handed on by the floor and the walls about it: a light of noon alone, over the floor just
# inside, so that a room is bright at its windows and dark away from them. Each (x, y, z of the island, range, strength). UNITS: metres
DAYLIGHT = dict(colour=(1.0, 0.93, 0.82), lights=(
    (-0.8, -17.4, 2.3, 14.0, 4.0), (3.7, -17.9, 2.5, 14.0, 4.5),                       # the office: the open door, the two windows of the front
    (-1.0, -17.9, 6.5, 13.0, 3.5), (2.0, -17.9, 6.5, 13.0, 3.5), (4.5, -15.3, 6.5, 13.0, 3.5),      # its upper room: each window of the front, the three of the east wall
    (-27.0, -23.6, 2.9, 11.0, 5.0),                                                     # the lock keeper's hut: its two south windows
    (5.95, 7.5, 36.3, 13.0, 5.5),                                                      # the cottage: the window over the table
    (-1.2, 14.0, 41.6, 11.0, 8.0), (-5.4, 13.8, 56.2, 11.0, 5.0)))                      # the lighthouse: its open door; the keeper's west window
# The windows through which the sun of noon falls in on the floor (town/__init__.py sun_windows; DESIGN 6.12): those of the rooms that are entered which look to the sun, and how many metres into
# the room the light of each is its own. The game draws the patch from the frame of the window alone (shaders/lighting.hlsli WindowSun)
SUN_WINDOWS = dict(depth=4.6, table=(1.4, 0.8, 0.74), top=0.14)     # ... `table`: the size of the two that are finds (furniture.table: wide, deep, high), which throw a shadow there as the plan's furniture does; `top`: a table
                                                                    # is as thick as this for the sun: its board, its apron and the hem of its cloth, and the light comes under it
SLIPWAY = dict(x0=40.0, x1=43.4, at=41.5, top=1.0, run=9.2, foot=-1.6)   # the slipway: from x0 to x1, its head 0.2 m inside the quay's face at x `at`, sloping
                                                                    # from `top` down to `foot` over `run` m toward the sea (harbour.slipway_z)
# the lamps of the quay: at each x of `back`, so many metres in from its front, on the side of the water: the way before the houses stays free, and the one at x 16.4 lights the foot of the sea
# stair from beside it; the lantern `height` m over the quay (blocks.street_lamp); their light is harbour.town_lamps
# a lamp of the streets, cast in iron and painted green, for blocks.street_lamp and art/harbour/kit.py quay_lamp alike. Each profile is (radius, height) from its foot up: `foot` from the ground, `neck` from the
# foot of the lantern (under 0: down the post), `cap` from there too. The lantern has `panes` sides, from `glass` (radius below, above) over its height; its panes are three bands of one light, pale at the height
# of the flame (`bands`: up to this part of the height, how bright). `bar`: for the lamplighter's ladder, this far under the lantern, half as long
STREET_LAMP = dict(
    iron=(0.11, 0.21, 0.18), panes=6, glass=(0.118, 0.182), high=0.44, bands=((0.0, 0.26, 0.93), (0.26, 0.74, 1.0), (0.74, 1.0, 0.96)),
    foot=((0.175, 0.0), (0.175, 0.07), (0.150, 0.09), (0.140, 0.22), (0.108, 0.27), (0.120, 0.30), (0.120, 0.34), (0.078, 0.40), (0.064, 0.80), (0.084, 0.83), (0.084, 0.87), (0.052, 0.92)),
    neck=((0.040, -0.95), (0.056, -0.93), (0.056, -0.89), (0.036, -0.86), (0.032, -0.20), (0.052, -0.16), (0.040, -0.12), (0.070, -0.05), (0.138, 0.0), (0.138, 0.03)),
    cap=((0.205, 0.42), (0.232, 0.45), (0.232, 0.47), (0.165, 0.54), (0.110, 0.63), (0.078, 0.65), (0.066, 0.66), (0.066, 0.71), (0.092, 0.72), (0.070, 0.76), (0.020, 0.80), (0.030, 0.83), (0.0, 0.88)),
    bar=(0.62, 0.27))
QUAY_LAMPS = dict(back={-18.0: 2.2, -7.0: 2.2, 4.0: 3.0, 16.4: 2.2, 24.0: 2.2, 33.0: 2.2}, height=2.9)
# the harbour office's radio aerial on the quay (docs/DESIGN.md 8.8; island/parts/aerial.py), the tallest pole there. `foot` (x, y); `length` m along the mast, `radius` of its
# foot; `split`: the length a body meets, a box of its own; `knot`: how far up the mast the bunting line is tied; `hook`: the line's other end on the corner house (x, y, z);
# bent toward it: `root` degrees at the foot, `lean` from 1 m up to `stiff` m, where the iron topmast begins, rising to `tip` at the head; the yards (m along the mast, half as long); `lead`: where its wire
# meets the office's wall (x, y, z); `fill`: the share of the way it leans over that its upright box takes
AERIAL = dict(foot=(1.6, -21.55), length=9.0, radius=0.10, split=2.4, knot=1.4, hook=(-6.0, -20.4, 6.8), root=4.0, lean=14.0, stiff=4.6, tip=52.0, yards=((5.4, 1.15), (8.2, 0.85)),
              lead=(3.7, -19.75, 7.9), fill=0.35)
# the stone of the quay's edge (parts/harbour.py quay_stone for the body, parts/quayside.py for the eye): the face from `foot` under the water, `front` m in front of the line of the face (the ground's
# cells reach no further than that), blocks with a `chamfer`, a coping `lip` m over the quay and `coping` m deep that stands `proud` m out of the face; the weed `weed` m over the water; no stone across
# the pier and the slipway (`gaps`, x from .. to)
QUAY_STONE = dict(foot=-0.65, front=0.8, lip=0.05, coping=1.0, proud=0.25, chamfer=0.03, weed=0.35, gaps=((8.0, 10.4), (39.6, 43.8)))
# UNITS: metres: the edge and the floor of the quay stone by stone (parts/quayside.py). The flags from x to x, from `back` to `inland` behind the face: rows `deep`, stones `long`, a `joint` between, none
# smaller than `least` m2, their edge `worn`, their top `over` the ground, the `bed` between them so dark, `uneven` (slope), level at the pier for the first `bridged` m, none where the ground under one falls by more than `fall` or leaves the quay's level by `level`; `other` the share
# of the second stone. The `edge` from x to x: the slabs of the `coping` with their worn `hollow`, the shares with a broken corner and with an iron cramp; the `face` in courses. On it the `rings`, the
# `ladders`, the `posts` that boats rub on, each at its x; the `steps` down to the water from x eastward, `wide` out from the face, the last one the `landing`. The tone of the
# flags by the metres behind the face (`zones`), the `mended` patches (x, metres behind the face, long, wide). The `mole`: slabs along its `edge`, `proud` of its faces, `rows` of flags between. The `pier`:
# planks, how uneven their `ends`, the low `kerbs` along both sides (metres from the face), the `post`s at its head (from the middle, radius, over the deck). The `roofs` of the sheds: gaps
# up to twice `close` wide are paved over, `rim` in from the edge. The `crane`: its place, the radius of its
# stone drum, the heights of the post's `head`, of the jib's `tip` and of the `hook`, how far the jib reaches.
QUAYSIDE = dict(x=(-22.0, 48.5), back=-0.05, inland=7.6, bridged=1.0, deep=(0.55, 0.95), long=(0.85, 1.55), joint=0.025, least=0.10, worn=0.018, over=0.014, bed=0.86, uneven=0.003, fall=0.06, level=0.05, other=0.22,
                tones=(0.92, 0.97, 1.0, 1.04), edge=(-24.0, 45.5), coping=dict(thick=0.24, long=(0.9, 1.7), hollow=0.02, chipped=0.25, cramped=0.6),
                face=dict(course=(0.30, 0.42), long=(0.6, 1.25), relief=(0.012, 0.04)),
                rings=(-17.0, -10.0, 19.5, 22.0, 29.0, 35.5), ring=dict(z=0.62, r=0.13), ladders=(-14.5, 5.2, 24.0), ladder=dict(out=0.14, over=0.45, wide=0.42, foot=-0.6, head=1.75, rung=0.28),
                posts=(-19.0, -16.0, -8.5, 6.6, 20.8, 26.0, 28.0, 31.0, 34.0), post=dict(thick=0.2, foot=-0.65, head=0.98),
                steps=dict(x=13.4, wide=1.15, count=6, rise=0.155, going=0.34, landing=1.4),
                zones=((0.0, 1.0, 4.8, 6.4), (1.05, 1.0, 0.97, 0.84)), mended=((-9.0, 2.6, 4.2, 1.5), (4.0, 4.4, 3.4, 1.6), (22.5, 1.6, 5.0, 1.4), (33.0, 3.6, 3.6, 1.8)),
                mole=dict(proud=0.12, edge=0.62, rows=3, long=(0.9, 1.6), rim_long=(1.0, 1.9), course=(0.36, 0.5), block=(0.7, 1.4)),
                pier=dict(plank=(0.24, 0.34), gap=0.022, thick=0.06, ends=(-0.03, 0.06), tones=(0.86, 0.93, 1.0, 1.06), kerbs=((0.9, 4.6), (5.4, 8.6), (9.4, 12.1)), post=(1.34, 0.13, 0.78)),
                roofs=dict(of=('shed1', 'shed2', 'shed3'), close=0.6, rim=0.3, deep=(0.6, 0.85), long=(0.8, 1.4)),
                # the stones on the ramp beside the stair to these roofs: its middle `x`, how far `off` they lie, from the head to the foot (`y`), `over` the ramp; the `pit` one: x, y, z from and to
                roof_stair=dict(x=35.5, off=(1.2, 2.12), y=(-12.9, -15.0), blocks=4, course=0.3, low=4.9, over=0.035, pit=(33.3, 33.9, -14.35, -13.15, 3.9, 6.65)),
                crane=dict(at=(37.4, -27.2), drum=0.78, head=5.2, reach=3.7, tip=5.3, hook=2.9))
# the lines of old storms' water (parts/sea_watch.py, DESIGN 8.9), on the west pier of the corner house's front: from x to x; the rays that find the wall start at y `from`; `face`: the y of the wall there, `stand` that of the
# handle before it; `wall`: its colour, toward which old paint fades. Each line: metres over the quay, how far it has faded (0 .. 1), the strokes of its date (their heights)
WATER_LINES = dict(x=(-6.52, -5.96), face=-20.325, stand=-20.9, wall=(0.90, 0.84, 0.70), **{'from': -22.0},
                   lines=((0.81, 0.30, (0.05, 0.06, 0.02, 0.06, 0.04)), (1.08, 0.25, (0.06, 0.06, 0.03)), (1.42, 0.12, (0.03, 0.06, 0.05, 0.06, 0.02)), (1.93, 0.0, (0.06, 0.02, 0.06, 0.06))))
# Suzu's bag in the storm night (parts/sea_watch.py, DESIGN 8.9): the piece of the upper hall's furniture (HALL_UPPER) that it stands `on`, its middle this far from the `end` nearest the door; its `size` along the form,
# across it and up; the folded `clothes` this far along from it; it stands `back` from the form's middle line, and the `letter` that is read lies this far before that line
SUZU_BAG = dict(on='form2', end=0.35, size=(0.34, 0.17, 0.20), clothes=0.62, back=0.06, letter=0.11)
# the stage of the festival (parts/stage.py, DESIGN 8.9): two workboats side by side before the quay, the outer one's old lug sail behind a floor of planks on the inner one. `c` is the middle of the floor (x, y); the sail
# looks `turn` degrees north of east, between the pier and the quay. Everything of it is told from `c`: s along the boats, toward the quay; n toward the public; z over the water. UNITS: metres, degrees.
# `boats`: (s, n of the middle, length, beam, depth, rise of the bow, colour of the strake, of the bottom), the bows to the open side. Their `thwarts` and the old `tyres` on the public's side: where along each, a part of its half length from the middle. `floor`: from s to s, from n to n, its height (`deck`), its planks and their thickness.
# `gangway`: from the quay (s, n) to the floor (s), how wide. `mast`: (s, n, height, radius). `yard`: its throat and its peak (s, n, z); `foot`: the sail's tack and clew; `belly`: how far the cloth hangs toward the public. `half`: the heights of throat and peak while the stage is made ready, and how far the slack cloth folds; `down`: the same heights of the lowered yard, the radius of the
# bundle on it, the hang of its folds.
# `pool`: the lamp behind the cloth: the middle of the bright place (part along the yard, part down), its two widths, the light at the rim; `shade`: the mast's shadow on the cloth (part along the yard, its width).
# `rail`: the lanterns along the inner boat (from s to s, how many). `line`: the lanterns from the peak to the first of the `posts` on the quay (x, y, height), (how many, sag), and from post to post.
# `benches` on the quay (x, y of the middle, the way they look in degrees from east), `bench`: how long, how deep, the height of the seat, the thickness of its board (its under edge at the ends is the grip of two hands), how far
# its legs stand from the ends; `board`: who sings and when (x, y, the way it looks); `tools`: the box on the floor (s, n); `cable`: from the quay to the lamps behind the sail (s, n, z over the floor or the quay);
# `ladder`: at the first post: its foot (x, y), its height on the post.
# `singer`: her feet (s, n) and `listener`: 2.5 m from her on the floor; `players`: feet (s, n), the way they look (degrees from n toward s), the seat; `drum`: before the player of that seat while she sings: metres ahead of his feet, the height of its middle, its length, the radius of a head and of the belly, how far the head he strikes is turned up (degrees), the staves and the colours, `worn`: the part of the skin the sticks have darkened (of its radius) and its tone; `lamps`: (s, n, z, range, strength, the states it is dark in)
STAGE = dict(c=(-2.2, -32.5), turn=40.0, deck=1.42, plank=0.05, floor=(-2.9, 2.9, -1.7, 1.2, 13),
             boats=((0.0, -3.35, 9.4, 2.9, 2.3, 0.75, (0.18, 0.34, 0.28), (0.88, 0.82, 0.70)), (0.0, 0.0, 9.0, 2.9, 2.3, 0.85, (0.93, 0.88, 0.76), (0.70, 0.24, 0.18))), thwarts=((-0.30, 0.372), (-0.21, 0.21)), tyres=((), (-0.60, -0.04, 0.58)),
             gangway=((6.2, -0.25), 2.75, 0.95), mast=(-1.75, -3.35, 8.7, 0.12), yard=((-3.9, -2.95, 5.3), (3.9, -2.95, 9.3)), foot=((-3.55, -1.95, 1.86), (3.75, -2.0, 1.72)), belly=0.74, half=(3.0, 5.7, 0.12), down=(2.15, 2.45, 0.21, 0.35),
             pool=(0.51, 0.74, 0.46, 0.80, 0.40), shade=(0.24, 0.022), rail=(-4.0, 4.0, 10), line=(11, 0.7), posts=((-9.5, -26.9, 3.5), (-16.2, -27.3, 3.3)), between=(7, 0.32),
             benches=((-1.2, -26.0, 256.0), (2.4, -25.7, 240.0), (-4.2, -24.9, 262.0)), bench=(2.0, 0.34, 0.40, 0.04, 0.16), board=(-3.7, -26.75, 35.0), tools=(2.45, 0.75),
             cable=((8.0, -1.6), (5.7, -0.95), (2.9, -0.95), (2.2, -1.45), (0.1, -1.5)), ladder=((-8.75, -26.35), 2.9),
             drum=dict(ahead=0.56, high=0.62, long=0.46, head=0.205, belly=0.25, tilt=38.0, staves=16, wood=((0.50, 0.22, 0.13), (0.44, 0.19, 0.11)), skin=(0.92, 0.68, 0.36), worn=(0.58, 0.80), stand=(0.30, 0.19, 0.13)),
             singer=(-0.35, -0.55), listener=(2.15, -0.45), players=((-2.25, -0.45, 14.0, 'guitar'), (-1.55, -1.0, 10.0, 'drum'), (1.35, -1.15, -14.0, 'accordion')),
             lamps=((0.05, -1.35, 2.75, 15.0, 15.0, ('noon', 'evening', 'storm')), (-0.1, 1.6, 2.7, 7.0, 5.0, ('noon', 'evening', 'storm'))),
             practice=(-1.35, 0.95, 7.0, 6.0))
# `practice`: the lantern on the boards by which Suzu tries her songs in the evening (s, n, range, intensity), the one light of the dark stage until the festival
# the cloth of the sail: sewn of `cloths` widths, a `seam` (a share of the yard) between two; bands `reef` m wide at these parts of its height; the `patches` (u, w, half their size along both); what of the light
# comes through a seam, a band and a patch, and how far the widths differ (parts/stage.py weave); `free`: how it moves in the wind (parts/stage.py in_the_wind), as cloth that hangs so many metres free: the slack sail in the middle of its foot, the full one at
# its edge toward the clew and at its foot, the power of the way to that edge by which the rest is held
SAIL_CLOTH = dict(cloths=11, seam=0.006, reefs=(0.30, 0.55), reef=0.012, patches=((0.70, 0.27, 0.030, 0.045), (0.33, 0.62, 0.026, 0.035), (0.86, 0.74, 0.024, 0.030)), through=(0.55, 0.72, 0.80), differ=0.14,
                  free=dict(slack=1.5, leech=0.60, foot=0.80, within=4))
# the boats of the public before the stage: the head of the stem (x, y), the way from it to the stern (degrees from east), length, beam, depth, the bow's rise, the colours of strake and bottom.
# Each bow points to the singer within 25 degrees, each a little differently; none lies east of x 6, where the last ferry lands her people. The thwarts (along the hull from its middle, u) are `high` over flat bottom
# boards, two people on each, `apart` from middle to middle; their feet stand `feet` before their hips. Lanterns hang on both rails and one stands on the foredeck, their paper at `glow` of the stage's; one `lamp` before the faces stands for the light of them all (x, y, z, range, strength); behind the last thwart lies a load (`stern`: as fleet.CARGO has them).
STAGE_PUBLIC = dict(glow=0.87, lamp=(1.5, -31.0, 1.75, 6.5, 8.0), high=0.40, wide=0.27, apart=0.58, feet=0.45, thwarts=(-1.45, -0.50, 0.45), lanterns=(-0.62, -0.20, 0.22, 0.58),
                    stern=((('coil', -2.06, 0.26, 0.22), ('tub', -2.04, -0.30, 0.20)), (('net', -1.96, 0.0, 0.24, 0.38, 0.22),)),
                    boats=(((0.8, -32.3), 0.0, 5.0, 2.1, 1.85, 0.45, (0.86, 0.58, 0.24), (0.46, 0.26, 0.17)), ((0.7, -29.9), 22.5, 4.6, 2.0, 1.85, 0.40, (0.24, 0.42, 0.60), (0.90, 0.86, 0.76))))
# what the storm night has left of it, in the words of WRECK (axes of the island; `swell`: the share of the swell that moves what floats, less where it is full of water, caught on the mole or keel up; `size`: length, beam, depth, the bow's rise; `look`: strake, bottom, inside): the outer boat thrown with her bow against the mole, her mast up, the
# `yard` hanging by its peak into the water (its way, degrees from east; how long; what is left of the cloth: the `rags`, from, to along it, how long they fly, drawn the way of the storm's wind, `blown` degrees from east; the `wet` one that hangs into the water); the inner one full of water, her stern down; a boat of the public capsized
# east of the pier, one thrown on the quay behind the bollards, solid, lying on its bilge and keel, its middle over what touches the ground (a pose it would keep), open to who walks the quay; the `wrack`: weed and silt along the line where she touches the ground (the hull so far `under`, how wide and high, the tones); `washed_in`: what lies in her: the water, its top so far `under` the lowest place of her rim; the tub afloat (the part of her length, of the way from the low side over the water, its radius, how tall, its turn), the broken oar: where it lies on the low rail, how far its torn end stands out, where its blade is in the water; the `raft`: a piece of the floor, adrift (x, y, the height of the sea in the game, turn), the lengths of its planks; loose `boards` (x, y, height, long, turn); `crates` washed under the bow of the thrown one (x, y, turn, size, kind as parts/fair.py has them) and the `nets` that fell out of it, packed where its round side leaves the paving (x, y, turn, half length, half width and height, seed); fallen `lanterns` on the quay
# (x, y, turn, the share of their height they are pressed to). The line of the ending's view over the boats that came home, by x 0, y -30, stays free, and so do their berths.
STAGE_STORM = dict(sail=dict(at=(-1.0, -38.2, 0.05), heading=255.0, heel=-17.0, trim=12.0, swell=0.5, size=(9.4, 2.9, 2.3, 0.75), look=((0.18, 0.34, 0.28), (0.88, 0.82, 0.70), (0.52, 0.42, 0.31)), mast=(1.0, 8.4, 0.12)),
                   yard=dict(way=28.0, long=8.75, low=-0.85, rags=((0.03, 0.10, 1.5), (0.17, 0.22, 2.3), (0.31, 0.48, 2.5), (0.49, 0.53, 1.2), (0.56, 0.74, 2.0), (0.76, 0.80, 0.9)), blown=20.0, wet=(0.80, 0.93, 1.5)),
                   sunk=dict(at=(-10.0, -38.6, -0.55), heading=-28.0, heel=-19.0, trim=14.0, swell=0.5, size=(9.0, 2.9, 2.3, 0.85), look=((0.93, 0.88, 0.76), (0.70, 0.24, 0.18), (0.50, 0.40, 0.30))),
                   capsized=dict(at=(15.0, -33.4, 0.42), heading=76.0, heel=164.0, trim=3.0, swell=0.55, size=(5.0, 2.1, 1.85, 0.45), look=((0.86, 0.58, 0.24), (0.46, 0.26, 0.17), (0.52, 0.42, 0.31))),
                   thrown=dict(at=(-10.4, -24.6, 2.03), heading=-40.0, heel=48.0, trim=4.0, size=(4.6, 2.0, 1.85, 0.40), look=((0.24, 0.42, 0.60), (0.90, 0.86, 0.76), (0.52, 0.42, 0.31))),
                   raft=(4.6, -37.6, -0.2, 24.0, (2.6, 2.2, 2.9, 1.8, 2.4, 1.5)), boards=((2.6, -35.4, -0.17, 1.9, -12.0), (7.0, -36.6, -0.17, 1.2, 70.0), (-5.6, -36.6, -0.17, 2.3, 35.0), (3.0, -40.0, -0.17, 1.4, -48.0), (-6.4, -25.3, 1.03, 1.8, 14.0), (-13.9, -25.9, 1.03, 1.3, 62.0)),
                   crates=((-10.95, -25.95, -28.0, (0.62, 0.44, 0.37), 'plank'), (-9.73, -26.11, -40.0, (0.58, 0.42, 0.66), 'slat')),
                   nets=((-10.45, -25.1, -40.0, (0.85, 0.58, 0.24), 11), (-12.0, -24.65, -46.0, (0.95, 0.46, 0.20), 4), (-9.57, -24.53, -16.0, (0.70, 0.45, 0.22), 7)),
                   washed_in=dict(under=0.02, look=(0.12, 0.19, 0.21), tub=(-0.72, 0.52, 0.17, 0.36, 25.0), oar=(0.06, 0.45, (-0.31, 0.72))),
                   wrack=dict(under=0.12, wide=0.42, high=0.13, look=((0.15, 0.17, 0.11), (0.22, 0.20, 0.13), (0.12, 0.14, 0.10))),
                   lanterns=((-8.9, -26.0, 35.0, 0.75), (-5.4, -25.9, -50.0, 0.3), (-13.6, -24.9, 10.0, 0.6)))
BOAT = dict(length=5.0, beam=1.8, depth=0.9, bow=0.34, mast=3.6)   # the fishing boats of the basin (island/parts/boats.py)
# the berths of the storm night in which the harbour heard the warning (parts/harbour.py berthed): the boats of that number, called back, lie along the quay: where (x, metres from
# the line of the face to the middle of the boat) and the bollards that hold its stern and its bow (x). The other boats keep their places (harbour.BOAT_SPOTS)
BERTHS = {7: (-16.4, 4.4, -20.0, -13.5), 0: (-10.0, 4.4, -13.5, -7.0), 1: (-3.4, 4.8, -7.0, -0.5), 2: (3.0, 5.0, -0.5, 6.0)}
# a mooring rope: its radius, its sag at the quay and at the pier, where the boats lie close (parts of its length), the radius and the heights (a stern's, a bow's) of its turns on a bollard, how
# far over the coping it runs and how far from the edge its bend begins
ROPE = dict(r=0.014, sag=0.055, slack=0.07, round=0.185, high=(0.34, 0.27), over=0.05, bend=0.3)
# the wrecked boat of the night of a broken aerial (parts/wreck.py, DESIGN 8.8), sunk before the quay, the gunwale of the stern under the sea, which fills it: `scale` times spec.BOAT, its waterline's middle `at`, the bow's
# `heading`, the `heel` (toward the quay) and the `trim` of the bow (degrees); the share of the `swell` that stirs it where it lies on the ground; its `hole` (the side, the stations of fleet.YARD it goes from and to, how many strakes from the gunwale down are broken) and the `ends` of the planks in it, one pair to a strake (shares of the hole, from aft, from ahead), with the teeth of their `splinter`, and the tops of its `ribs`;
# the `mast` in the boat's own frame, the break and the fallen top, and the `fibres` at the break; the `sail` on the mast (`from` .. `to` a share of it), `wide` to the side, `sand` the height it lies at, under the sea (-0.2), the columns `torn` open (column, from this row down)
WRECK = dict(at=(-10.0, -32.6, -0.25), heading=200.0, heel=14.0, trim=15.0, swell=0.2, scale=1.35, look=dict(hull=(0.93, 0.90, 0.82), sheer=(0.24, 0.47, 0.50), inside=(0.62, 0.66, 0.60)),
             hole=(-1, 9, 12, 5), ends=((0.20, 0.08), (0.06, 0.22), (0.32, 0.14), (0.10, 0.30), (0.24, 0.12)), splinter=(0.02, 0.05, 0.0, 0.035, 0.01), ribs=(0.90, 0.72, 0.84),
             mast=((1.18, 0.0, 3.6), (-0.04, -1.64, 2.43)), fibres=((0.05, -0.03, 0.18), (-0.04, -0.05, 0.12), (0.02, 0.05, 0.09)),
             sail={'from': 0.05, 'to': 0.97, 'wide': 2.4, 'fall': 4.0, 'fold': 0.16, 'sand': -1.1, 'cells': (14, 4), 'torn': ((1, 3), (4, 2), (5, 1), (7, 3), (9, 2), (12, 2)), 'colour': (0.88, 0.85, 0.78)},
             seed=71)
WATER_Z = 0.0                      # the water of the harbour (town/__init__.py sea(); the game's sea plane lies 0.2 m under it)
SQUARE_Z = 8.3
CHURCH_Z = 24.6
# Sora's chalk drawings outside (docs/DESIGN.md 7.7; parts/chalk.py): the picture, the house whose wall it is on and a point near the place, the height of its foot over the ground (over the base course of the house) and whether the
# wall asks for pale chalks; how far the chalk lies before the wall, and the length of a piece of a line
CHALK = dict(at=(('cat', 'hut', -24.4, -21.65, 1.17, False), ('lighthouse', 'ana', 34.2, 11.1, 0.65, False), ('camera', 'church', -41.4, 0.9, 0.75, False), ('mum', 'tower', -36.6, 12.1, 0.62, True),
                 ('small', 'quay_west', -20.8, -22.15, 0.62, True)), out=0.012, piece=0.045,
             dry=dict(names=('lighthouse',), missed=0.16, lime=0.30, drift=0.006))                      # the stick skips on rough plaster: the share of pieces it misses, how much of the wall is left in its colour, how far a line wanders (m)
# the lantern at the lighthouse door, the first thing the player changes (docs/DESIGN.md 10.6; parts/favours.py): its own width and height up to the top of its ring, as the clips of her hands
# have it (data/motion/player.toml, take_lamp and hang); the stone it stands on in the open north of the door (x, y), its radius and height (over the 0.45 the body steps up);
# the hood over the arch of the door (BEACON portal): its half sizes along x and y, how far its middle is before the tower's axis and how high over the floor; the hook beside the door, under the hood's north end,
# and how high over the floor its ring hangs: 1.55 over her feet, as the ground before the door is 0.06 lower there; where she stands to hang it, facing the wall: 0.08 to the left of the hook and 0.43 before it, 0.03 more than the clip reaches,
# as her fingers come down along the lantern when they let go and went 0.02 into its lid. UNITS: metres
# arm: how far over the ring the iron arm goes to the wall, clear of her fist
# solid: the half width of what stops the body at the stone and at the lantern: her body (0.35) then stands as near as the clips reach (0.41 from the hook, 0.43 from the lantern on its stone)
DOOR_LANTERN = dict(wide=0.2, tall=0.4, at=(1.15, 15.75), r=0.17, high=0.46, hood=(0.55, 1.2, 0.06), hood_at=(4.5, 3.66), rise=0.42, hook=(0.40, 15.0, 1.49), arm=0.17, stand=(0.83, 14.92), solid=0.05)
# the candles before the porch of the church, one of the favours (parts/favours.py): where the two blocks with a dish stand under the open sky, their half width and height; and
# where the lamps under glass wait, in the porch beside its front piers
DOOR_CANDLES = dict(at=((-35.55, 2.0), (-35.55, 5.2)), half=0.2, high=0.42, lamps=((-36.85, 2.4), (-36.85, 5.2)))
CHURCH_FLOOR = 24.4                # the foot of the church and the bell tower, 0.2 m under the square (CHURCH_Z): their walls go into its paving
CHURCH_EAVE = 8.0                  # UNITS: metres over CHURCH_FLOOR: the church's eave; the bell tower's top is TOWER['top']
SHEDROOF_Z = 5.3

# --- the mole that closes the harbour (control points of a spline)
MOLE = [(-27.0, -39.0), (-20, -42.5), (-8, -44.5), (6, -45.0), (20, -44.5), (34, -42.0), (44, -38.0), (50, -33.5), (54, -29.0), (57.5, -26.5)]
MOLE_TOP = 1.6                     # its walk: low, so that the open sea is seen over it from the quay and the pier (it was 2.3 and hid the sea);
                                   # 0.6 m over the rocks of the east cove, clearly a wall (1.5 was 0.50 m, which read as a step)
MOLE_FOOT = -1.3                   # its foot in the water
# --- the fair's lines (parts/fair.py hung, DESIGN 7.10): each (end, end, sag); an end is where the line should end: it becomes a hook on the wall drawn within
# FAIR `reach` m past it along the line (the ray starts `back` m before it), else a fair pole from the floor `pole` (least, most) m under it. One is
# across the west passage, from house to house; none across the sea stair, which is the goal seen from the pier; none over the market square, whose goal is the house at its end; none over the church
# square, where their pole stood before the sea and their shadows lay over the paving like cracks.
FAIR_LINES = (((-15.4, -16, 12.5), (-11.0, -16, 12.5), 0.5),)
# `bulb`: the quay's small lights, one every `step` m from x[0] to x[1], `off` m behind the quay's face and `z` high (waving by `wave`), each on an arm `arm` m
# long from the facade drawn within `reach` m behind it; the wire runs between two that are no more than `span` m apart
FAIR = dict(back=0.6, reach=3.0, pole=(2.5, 7.5), wood=(0.52, 0.45, 0.38), bulb=dict(x=(-19.0, 42.0), step=3.1, off=6.0, z=5.2, wave=0.25, arm=0.25, reach=1.5, span=6.5))
# a thing that hangs is put on the face that is drawn (island/drawn.py): the ray starts `out` m before the plan's outline and goes `reach` m behind it, at the
# height `at` over the floor where the prop meets its wall (a shrine: its top); `low`: how far over the floor a low wall is looked for under a prop (and under the floor: the top of a wall, on which it then stands `in` m back from the face),
# a prop
# that stands on a pier of its own (scenes.PIER); `free`: how far behind the place of the table its back stands where nothing is behind it
HANG = dict(out=0.5, reach=1.0, low=0.3, free=0.45, **{'in': 0.15}, at=dict(shrine=1.75, sign=2.3, tally=1.6, candles=0.87))
FIND_REACH = 0.3                   # a prop is put on the drawn floor within this of the height of what holds it (finds.settle): over it, it finds no floor and the build stops
MOLE_WIDTH = 3.6
# the parapet on its sea side, in pieces with the sea open between them: `run` of every `every` of the 60 segments of the mole carry a
# piece, counted from `phase` (2 puts a piece at x -9, where the gulls of B nest in it); each piece under a coping `cap` thick (inside
# `height`) with a pier `pier` long at each end (harbour.parapet_piece, quayside.parapet)
MOLE_WALL = dict(height=0.9, thick=0.5, run=3, every=7, phase=2, cap=0.14, pier=0.6)
# the fair's paper lanterns along the mole (A): poles on its harbour side `span` m apart, `pole` m high, between x[0] and x[1]; the rope sags `sag` m
MOLE_LANTERNS = dict(x=(-25.0, 52.0), span=7.2, pole=2.4, sag=0.35)

# --- the day ferry (parts/ferry.py; DESIGN 5.1), at noon only: coming alongside the outer side of the mole, its bow turned a little toward it. `c` the middle of its
# waterline, `heading` in degrees from east toward north; between it and the mole stay more than the 4.4 m of the pier's end, so nobody boards it. UNITS: metres over
# the water, u from its middle toward the bow
DAY_FERRY = dict(c=(18.0, -54.3), heading=9.5, length=22.0, beam=5.6, draught=1.0, boot=0.12, deck=1.35, bulwark=0.75, sheer=0.6, stripe=0.42, rake=1.9,
                 roof=0.12,                                                            # (her colours and how she is fitted out: fleet.FERRY)
                 saloon=dict(u=(-6.4, 4.4), half=1.95, h=2.25, windows=9, aft=-9.0), wheelhouse=dict(u=(1.0, 3.9), half=1.45, h=2.1),
                 funnel=(-1.4, 0.62, 2.85), mast=2.7,                                   # the funnel: its u, its radius, its height
                 benches=(-3.6, -5.0, -6.4, -7.8), fenders=(-7.5, -3.5, 0.5, 4.0),
                 # the sheets under the water behind the stern that its foam breaks on, from forward aft, each row (u, how wide, the height at the middle); `edge` the height of the outer side, `deep` how far it falls from there, `fall` metres further out
                 wash=dict(edge=-0.8, deep=-4.0, fall=1.5,
                           stern=((-10.6, 2.6, -0.24), (-13.0, 3.2, -0.28), (-16.0, 3.4, -0.36), (-19.5, 2.4, -0.5), (-23.0, 0.0, -0.8))))
# the same ship at 19:30 (DESIGN 5.1): made fast at the outer side of the mole, her after deck behind the end of the pier; the `brow` over her rail to the mole, `u` its place along the ship, `run` how far it
# reaches from the hull, the `lines` from her bitts (u, v) to the bollards on the mole (x, y), and the `gangway` from the pier's end to the mole. The parapet of the mole is open there (MOLE_WALL)
LAST_FERRY = dict(c=(17.1, -49.95), heading=1.5, brow=dict(u=-7.9, run=1.35, width=1.0), lines=(((-9.7, 1.6), (6.7, -46.1)), ((8.2, 0.35), (31.3, -43.5))),
                  gangway=dict(a=(PIER_X, -38.4), b=(PIER_X, -43.5), width=1.4))

# --- the heights speak (DESIGN 7.4, 11): the steepest way of each kind, as tan(angle) and in degrees
GRADE = dict(street=0.445, ramp=0.50, stair=0.60, path=0.58)      # the profile is limited a little under the grade of the check (GRADE_DEG): a bend is shorter than its arc
GRADE_DEG = dict(street=24, ramp=27, stair=32, path=32)

# --- the harbour (DESIGN 8.8): the middle of the quay, the harbour office, the pier, the gate
QUAY_MID = dict(x0=-10.0, x1=-5.0)                   # the middle of the quay (the way `quay_mid`): where it starts and ends
OFFICE = dict(x0=-3.0, x1=6.2, y0=-19.6, depth=8.5, wall=0.4, height=8.6,
              door=(-2.4, -1.0), door_h=2.6,              # the door of the ground floor: open in A, a fallen beam across it in B
              upper=(4.4, 5.6), upper_h=2.4, sill=4.0, slab=0.3,   # the upper door, on the landing: its sill, the floor of the upper room, 4.0 m over the quay
              # the parts of the front (solids/parts.py; each part's numbers in one dict, `age` what sets it apart in B):
              # the stone landing in front of the upper door (x from, to; how far out from the wall; thick) on two corbels (their middles `inset` in from the
              # landing's ends; half wide, out from the wall, tall); its edge is 4.0 m over the quay, out of reach from it (DESIGN 3.7)
              landing=dict(x=(3.9, 6.1), out=1.3, t=0.25, corbel=dict(inset=0.35, half=0.2, out=0.5, tall=0.9)),
              # the stone stair hung on the wall up to the landing (x of its foot, treads, how far each tread comes out, its thickness), in every state
              stair=dict(foot=-0.9, n=20, out=1.0, t=0.22),
              rail=dict(h=1.0, thick=0.05),              # the rail over the stair and the landing (high; the thickness of its solid)
              # the stair is locked by day and blown open in the storm night (parts/radio_room.py): the gate at its foot, `h` high, with a fixed screen as high along
              # the first `screen` treads, its leaf folded back to `ajar` degrees from the screen; the upper door's two leaves `t` thick, `deep` m into the wall,
              # blown into the room by `blown` degrees each (west, east): both clear of the way in, or the eye that follows her passes through them; farther, the west one would go into its jamb
              gate=dict(h=2.8, screen=8, ajar=30.0),
              leaves=dict(t=0.06, deep=0.36, blown=(135.0, 101.0)),
              # the radio on the table of the upper room (x from, to; depth from the front, from, to; high), its face to the south; `light`, what its dial gives the
              # room (x, depth, over the floor, range, strength; too weak for a halo, src/scene/Lamps.h), `spill`, what of it falls out of the window onto the quay in the storm night: a point before the glass, so far out that the wall round it is not burnt, and west of the stair's landing: a lamp throws no shadow, so nearer to it the wall under the landing was lit through the stone (x, y, z, range, strength); the log paper beside it (x, depth)
              radio=dict(x=(2.4, 3.3), v=(2.75, 3.2), h=0.46, light=(3.0, 1.9, 1.6, 8.0, 4.9), spill=(0.9, -21.0, 6.1, 10.5, 19.0)), log=(3.95, 2.68),
              # the paper that closes the harbour, beside the door of the ground floor in the night of a mended aerial (parts/radio_room.py notice): the middle of the sheet
              # over the quay, wide, high
              notice=dict(x=-2.72, z=1.4, w=0.34, h=0.46),
              # the tiled hood over the upper door (x from, to; out from the wall; its top at the wall over the sill; degrees; thick): it reaches 0.6 m past the
              # landing, so a fall from the roof lands on it, never on the landing
              hood=dict(x=(3.6, 6.2), out=1.9, z=2.7, pitch=20.0, t=0.12),
              # what tells the office from a house (only drawn): the lookout over the front eave with its signal lamp (x and depth of its middle; half its side; its floor, its
              # eave and the point of its roof over the eave of the house): on the ridge it was hidden from the quay by the roof, and the round shield with the anchor on the front (x, its middle over the upper floor, radius)
              lookout=dict(x=4.5, v=1.05, half=0.85, floor=1.7, eave=3.1, point=4.3), shield=dict(x=0.5, z=1.7, r=0.47),
              # the north wall holds the bank under the lane (its ground is 7.2 m over the quay), so it has no window
              desk=(-0.4, 1.2, 1.8, 2.8), desk_h=0.9,     # x0, x1, depth from the south wall (y0, y1)
              # the two rooms (DESIGN 8.8; solids/office.py rooms(), art/harbour/office.py): blocks that stop the body as (x from, to; depth from the front's
              # face y0, from, to; top over the room's floor), and the lamp of each as (x, depth, height over the floor; harbour.town_lamps). The
              # ground floor: the desk under the lit lamp, the long table with the signal flags behind it, the stove, a tall shelf on the west wall. `fire`: what the stove gives the room in the storm night, when the power is
              # out (how far before its door, over the floor, range, strength; too weak for a halo). The lamp on the table of the upper
              # room is not lit: the radio's dial is the light there. The door of each to its reading place stays clear.
              ground_room=dict(stove=(3.85, 4.55, 6.3, 6.9, 0.9), shelf=(-2.6, -2.15, 5.5, 7.9, 2.1), flags=(-0.6, 1.4, 5.3, 6.1, 0.8), lamp=(0.4, 2.3, 2.0), fire=(0.45, 0.55, 8.0, 4.8),
                               # a bench for those who wait, on the east wall; a tall cupboard on a pier of the north wall: heavy, so both stay in B
                               bench=(5.3, 5.8, 4.5, 6.7, 0.45), cupboard=(2.2, 3.6, 7.6, 8.1, 2.3),
                               chest=(4.65, 5.75, 0.45, 1.05, 0.5)),       # the sea chest in the corner under the front window
              # The upper room: one focal piece, the table with the radio (2.4 m), with nothing behind it; the press and the rolled charts on the north wall, the ledgers and two chests on the west one,
              # the chart drawers on the east one, and the floor left as walks between them; the way in from the upper door (x 4.65 to 5.35) stays free.
              upper_room=dict(table=(2.2, 4.6, 2.4, 3.6, 0.8), press=(-0.85, 1.05, 7.6, 8.1, 2.4), chests=(-2.6, -1.8, 0.9, 2.9, 0.75),
                              ledgers=(-2.6, -2.1, 3.4, 7.4, 2.6), charts=(1.25, 3.05, 7.6, 8.1, 2.4), drawers=(5.15, 5.8, 4.9, 7.3, 0.95),
                              settle=(-1.7, 0.1, 0.43, 1.0, 0.45),       # a seat for the watch under the west window of the front: that half was bare floor
                              lamp=(4.4, 2.98, 1.02)),
              pitch=40.0, eave_out=0.3,                   # the roof: degrees (PLAIN's, DESIGN 6.12), and how far it overhangs every wall
              windows=((2.8, 1.9, 1.6), (4.6, 1.9, 1.6), (-1.0, 6.0, 1.4), (2.0, 6.0, 1.4)))   # on the south wall: x of the middle, sill over the sea, height; 1.0 wide
PIER_STUFF = dict(deck='raw timber', stringers='raw timber', bents='tarred timber')   # what each part of the pier is made of, which gives its look: the deck,
                                                        # the beams under its edges, and the bents (two piles and their braces every 3 m)
PIER_LEN = 12.5                                         # the pier is 12.5 m: its end in A is 4.4 m short of the mole, so that the basin
                                                        # reads as one water and the mole is not reached from the pier
# The lock keeper's hut (solids/hut.py; art/harbour/hut.py): a room that is walked, square to the axes, its south wall toward the gate, in its frame (u east
# from its middle, v north from the outer face of its south wall, heights over its floor). `floor` over the sea (0.6 m over the quay, two steps of `step`
# at the door; as on the flights the body walks a ramp that is not drawn, `ramp` m long, up to the sill), walls `wall` thick and `wall_h` tall, on a plinth of rubble up to `plinth` over the floor; the door in the east wall from v door[0] to door[1],
# `door_h` tall, the lamp over it at v `lamp`[0], `lamp`[1] out from the wall and `lamp`[2] over the floor;
# the hip roof rises `rise` over the eave to a ridge along u, `ridge` each side of the middle, and overhangs every wall by `eave`: every slope about 40
# degrees (DESIGN 6.12), (d / 2 + eave) tan 40 high, its ridge (w - d) / 2 each way. Windows (u or v of the
# middle, width; sill and top over the floor): two in the south wall, one in the east wall by the door, toward the pier (DESIGN 10.6). In the room, blocks
# that stop the body (u0, u1, v0, v1, top): his bed and his cupboard along the west wall, the stove on the north wall, clear of the door's leaf, his chest under a south window; the table is a prop (finds 'hut supper').
HUT = dict(c=(SEA_GATE_X, -23.0), w=5.0, d=4.4, floor=1.6, wall=0.4, wall_h=3.0, plinth=0.5, step=dict(out=0.9, rise=0.3, pad=0.1, ramp=0.5),
           door=(1.6, 2.8), door_h=2.2, lamp=(2.2, 0.6, 2.3), rise=2.2, ridge=0.3, eave=0.4,
           windows=dict(south=((-1.2, 0.8), (1.0, 0.8)), east=((0.9, 0.6),)), sill=1.0, win_top=2.1,
           bed=(-2.1, -1.3, 0.4, 2.3, 0.5), stove=(0.85, 1.45, 3.4, 4.0, 0.8),
           # one piece as tall as the door, so that the room is not all under a hip: his cupboard on the west wall past the bed's head;
           # his sea chest under the south-east window
           cupboard=(-2.1, -1.55, 2.45, 3.4, 2.0), chest=(0.5, 1.7, 0.4, 0.9, 0.5),
           table=(0.0, 2.2),                                    # the middle of his table (a prop of the finds), the rug under it and the lamp over it (art/harbour/hut.py)
           # the fish shop before the east wall (parts/fish_shop.py; v along the wall, `out` from its face, heights over the quay): the awning from v to v on one wooden pole
           # (its height at the wall and at its front), the bench of ice under the window (v, v, out from, to, high: it stops the body, and ends short of the steps, since a body
           # goes up them from the quay side), and the wooden fish that hangs over the
           # water side of the corner (its middle out from the south wall and over the quay, its length)
           # ... `post`: the old pile toward the water that the rope can go to as well (v, out, high, radius); `staff` on the end of the fish's bracket: how high, and its wind cloth (long, wide)
           shop=dict(awning=(-0.2, 3.2, 3.5, 2.9, 1.7), scallop=0.24, bench=(0.05, 0.70, 0.10, 0.56, 0.78), sign=(1.25, 2.9, 1.7),
                     post=(-1.3, 0.3, 1.15, 0.15), staff=(0.95, 1.0, 0.2)))
GATE_STAND = (-23.4, -27.2)                              # where a body stands to look at the sea gate, on the west quay
GATE_Y = (-39.6, -30.6)                                  # the two piers of the sea gate (centres)
# The sea gate (solids/gate.py): two square stone piers, the leaf between them, a counterweight on each pier's harbour face (+x). pier: half side, foot, top; cap: proud of the pier, thick; leaf: half
# thickness, its gap to each pier, its bottom and top while it is down; weight: half size (along y, across x, tall), its top then.
SEA_GATE = dict(pier=dict(half=1.2, base=-0.6, top=7.0), cap=dict(over=0.25, t=0.4), leaf=dict(half=0.15, gap=0.1, z=(-0.6, 2.3)), weight=dict(half=(0.35, 0.25, 0.6), top=6.6))
# UNITS: metres: how far the leaf is raised in each moment (the prop states of town/__init__.py MOMENT): open by day; let down by two metres from the evening on, when the wind has risen, since a boat still out
# has to come under it, her mast laid down; so it hangs in the night too when no warning came (`broken`), and it is down when one closed the harbour (`mended`). TUNE: the evening's, by the pictures from the quay: 2.9 laid its foot along the
# horizon.
GATE_RAISED = dict(noon=5.6, evening=3.5, festival=3.5, broken=3.5, mended=0.0)
# What is drawn on them (parts/seagate.py). The `stone`: courses, wider by `foot_out` below `foot`, a `string` course, corner stones long one way and then the other (`quoin`), how far the weed's line
# strays (`wet`), the tone by the height (`damp`). The `leaf`, heights over its foot: how thick and how high
# its `planks` are, the `beams` across them and how high each is, the `posts` (parts of its length), the height `held` by the chains, the seal under it, and the `tide` up to which it is dark. The axle of a pier lies at `wheel` z: the wheel that lifts the leaf turns beside its plane, at `x`,
# so the leaf can rise past it between the girders; the wheel of the `weight` is smaller, so the weight falls less and stops over the mole. `frames`: the x of the legs that carry the axle.
# The `winch` on the landward side of the quay's pier, the x of its `line`,
# the teeth of its two `gears`, the radius of the axle's drum over its own (`drums`) and the angle of its crank while the leaf is down (`rest`). The `light` on each cap, from the pier's middle (x, away from the opening). The `girder`: how high at its ends and in the
# middle, the planks of its `walk`. The `signal`: a post on the quay's pier (`at`, as the light's), three lamps one over the other from `low` over the cap, `step` apart, over the wheels, so no side of the harbour has
# them hidden; `red`: the glass lit, `dark`: unlit, each at its rims and in the band of the lens (`core`, a part of its height), so a lamp is no flat block of one red. The `wing`: the stones between this pier and the quay (x0, x1, y0, y1) and the lines of its rail.
GATE_WORK = dict(stone=dict(foot=1.55, foot_out=0.10, course=(0.36, 0.48), string=5.55, string_t=0.2, quoin=(0.62, 0.40), proud=0.035, long=(0.5, 0.85), relief=(0.008, 0.028), other=0.22,
                            wet=(-0.3, 0.35), damp=((0.3, 1.2, 2.6, 5.5), (0.80, 0.86, 1.0, 1.05))),
                 staff=dict(y=0.95, z=(-0.3, 3.2)), leaf=dict(planks=dict(t=0.15, high=0.36), beams=(0.42, 1.42, 2.62), beam=0.2, posts=(0.25, 0.5, 0.75), held=2.35, seal=0.07, tide=(0.75, 0.03)), chain=dict(pitch=0.15, wide=0.042, r=0.016),
                 wheel=dict(z=8.95, lift=dict(x=0.33, r=0.85), weight=0.55), frames=(0.60, 1.10), guide_top=7.95, weight_rail=(1.62, 6.95), rungs=dict(x=-0.72, z=2.3), winch=dict(x=0.72, out=0.34, z=1.95, line=0.85, gears=(30, 9), drums=1.08, rest=0.73),
                 light=dict(post=0.75, glass=0.3, at=(-0.95, 0.95)),
                 signal=dict(at=(0.05, 1.0), low=2.75, step=0.72, r=0.19, glass=0.36, core=0.36, red=((0.62, 0.05, 0.04), (0.98, 0.24, 0.15)), dark=((0.30, 0.09, 0.08), (0.38, 0.11, 0.10))),
                 girder=dict(x=0.80, panels=7, end=0.42, mid=0.86, walk=0.62),
                 wing=dict(rail=0.95, floor=((-25.78, -23.95, -31.2, -28.3), (-28.25, -25.78, -29.38, -28.3)), lines=(((-23.98, -31.1), (-23.98, -28.35)), ((-23.98, -28.35), (-28.2, -28.35)))),
                 shade=dict(cell=0.07, lattices=4, rays=40, steps=(0.0, 0.08, 0.18, 0.32, 0.5, 0.75, 1.1, 1.6), off=0.13, down=0.35, strength=0.85))

# --- overlooks (DESIGN 7.6): where to look for the place, what it must show, where it faces
# mode 'line': along y at the ground's height; 'quayline': along the quay face at a fixed z; 'way': along a way
OVERLOOKS = [
    dict(id='o1', mode='line', src=dict(x0=5.0, x1=25.1, y=-8.65), must=['harbour', 'lighthouse'], face=(0, -1), text='the harbour from the sea stair head'),
    dict(id='o2', mode='quayline', src=dict(x0=32.4, x1=37.1, dy=7.3, z=SHEDROOF_Z), must=['harbour', 'lighthouse'], face=(0, -1), text='the whole harbour from the shed roofs'),
    dict(id='o3', mode='way', src='lighthouseroad', must=['bell tower', 'lighthouse'], face=(-1, -0.2), frac=(0.6, 0.85),
         text='the west from the top of the lighthouse road: the bell tower over the saddle, the lanes below, the sea'),
    dict(id='o4', mode='way', src='northup', must=['bell tower', 'lighthouse'], face=(-0.6, -1), frac=(0.08, 0.16), text='the north-west lookout at the end of the upper lane'),
    dict(id='o5', mode='way', src='cemetery', must=[], face=(-1, 0), frac=(0.95, 1.0), text='the sunset side from the head of the cliff stair'),
    dict(id='o6', mode='way', src='cliffpath_n', must=[], face=(0, 1), frac=(0.85, 1.0), text='the north landing'),
]

# --- what waits at a dead end (DESIGN 7.3, 7.7, 7.10)
REWARD = {
    'quay_w': "the lock keeper's hut and the sea gate",
    'pier': "the fair's boats along the pier, a net half mended (a story)",
    'slip': 'the old cradle and the fair\'s crates at the slip head (a story)',
    'hallin': 'the market hall inside: ledgers on the counter (a story)',
    'cliffpath_n': "the north landing: the whole north cliff in one view (an overlook)",
    'northlow': "the west end of the lower lane: a step over the north cliff and the sea (a view)",
    'lighthouseroad': 'the lighthouse door (the finale)',
    'shedroof': 'the roofs of the boat sheds: the whole harbour from above (an overlook) and a coil of rope (a story)',
    'northup': 'the well court at the end of the upper lane: a well, a bench and the roofs below (a story)',
    'masonwall': "the mason's wall in the olive terraces, his mark on its cap (a reward of exploring)",
    'orchardsteps': 'the top terrace of the orchard: the east cove and the sea (a view)',
    'halllane': 'the end of the hall lane: a gate into the gardens and a view down the warehouse lane (a story)',
    'bellstair': "the foot of the bell stair: the crates of the fair in the cellar (a story)",
    'beaconstair': 'the landing under the lighthouse: the sea, the harbour far below and the shut door of the oil store (a view)',
    'keeperpath': "Nagi's home: the board of keys and Sora's drawing on the wall (clues of the family, 8.11)",
    'church_in': 'the nave: the pews and the altar (a story)',
}

# --- tolerances of the paper checks
JOIN_GAP_M = 4.5       # a declared join must be this close in plan
JOIN_STEP_M = 0.45     # and within a step in height (DESIGN 11)


def hall_bounds():
    """(minx, miny, maxx, maxy) of the market hall's footprint."""
    (cx, cy), w, d = HALL['c'], HALL['w'], HALL['d']
    return tuple(round(v, 6) for v in (cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2))


# the floors that a find of the table names with `on` (finds.settle, DESIGN 7.10): the ones that are not the floor of the plan under its place
FLOORS = dict(mole=MOLE_TOP, square=SQUARE_Z, office_upper=QUAY_Z + OFFICE['sill'], crate=CRATES[0]['top'],
              hall_upper=HALL_UPPER['floor'],
              belfry=TOWER['belfry'][0], lamp_room=LIGHT_TOP, keeper_room=LIGHT['floor'] + LIGHT['room'][0], beacon_landing=LIGHT['floor'] + BEACON['stair']['low'],
              **{f'orchard{k + 1}': o['top'] for k, o in enumerate(ORCHARD)})
# The ways that are no part of the night's net: down in that night, or indoors. The two fronts that burn in it: the church's door and the upper window of the office (x, y, height).
NO_NIGHT_WAY = ('stallstair', 'church_in', 'hallin', 'bellstair')
NIGHT_FRONTS = dict(church=(-38.2, 4.0, CHURCH_Z + 1.8), office=(0.9, -21.6, 4.5))
