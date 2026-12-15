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
CHURCH_SQUARE = (-33.0, 4.0)
CHURCH_SQUARE_R = 7.5
PIER_X = 9.2
SEA_GATE_X = -27.0
WRECK_XY = (-42.0, -34.0)
FIRST_FRAME = (9.2, -32.6, 2.65)   # the eye on the pier, 1.5 m from its broken end in B, turned back to the town
FIRST_FRAME_PITCH = 0.36          # radians, looking up a little: the figure whole and the shaft of the lighthouse in the follow camera's 55 degrees (0.45 brought the whole tower in, but sank the camera behind the deck; docs/DESIGN.md 3.7)
START_QUAY = (14.0, -23.0)         # the quay near the start, where the route solver begins

COTTAGE = dict(c=(5.5, 8.5), w=6.0, d=4.6, wall=3.0, ties=(1.2, 3.2),   # the keeper's cottage on the summit; its walls' height, and its two tie beams (v from the south wall)
               thick=0.4, footing=1.2, door=(-0.7, 0.7), door_h=2.3,   # (island/solids/cottage.py; u east from its middle, v north from its south face, heights over its floor)
               bed=(-2.5, -1.1, 0.6, 2.0, 0.45), desk=(1.5, 2.5, 0.6, 1.5, 0.75),   # the child's bed and desk: u0, u1, v0, v1, top
               wardrobe=(2.05, 2.6, 2.6, 3.8, 2.0), shelf=(-2.6, -2.2, 2.5, 3.8, 1.5),   # A: a wardrobe as tall as the door, a shelf of books and toys (raw wood: gone in B)
               over=0.4, rise=1.5, fallen=0.6,          # the roof: its overhang, the ridge's rise over the eave; in B the north slope's foot on the wall, over the eave
               windows=(-1.5, 1.5), win_w=0.8, sill=1.0, win_top=2.1, slate=(-0.8, 0.8, 1.0, 2.0))   # the south windows; the chalk map's slate between them
# The grammar of the prototype (DESIGN 6.9, 6.12; parts/procida.py). The houses of the quay row follow it as the style frame, before every house does. UNITS: metres.
PROCIDA = dict(kinds=('house', 'warehouse'),
               reach=4.0,                    # a terrace is lots.clear_roofs' margin over the walkable ground within this: a running jump (3.6 m) and a little
               front=0.45,                   # the front cell takes this share of the depth, and is a storey lower than the back one where the reach allows
               chamfer=0.18,                 # the outer edges of a mass are cut by this: lime wash rounds every edge
               base=0.9, base_tone=0.82,     # the band painted darker at the foot of the walls
               arch=dict(width=2.2, depth=1.0, ring=0.07, head=0.3, margin=1.6),     # the arch of the ground floor on the harbour: its head is this under the first floor; no wider than the house less `margin`
               window=dict(half_w=0.36, h=1.1, sill=0.95, every=2.4, skip=0.25, jitter=0.25, border=0.12, depth=0.22, margin=0.9),
               parapet=dict(h=0.85, thick=0.25, coping=0.14),
               walk_parapet=dict(h=0.7, thick=0.22, coping=0.12),     # a roof that is walked (lots.QUAY_ROW walk): lower, on the edge's line, none on its back
               room=dict(p=0.5, width=3.2, wall=1.9),        # a vaulted room on the back terrace of some houses: chance, width, height of its walls
               seed=7300, back_up=0.5,            # the plan's own generator for the roofs (lots.terraces); the chance of a back cell a storey higher
               loggia=dict(p=0.5, width=0.95, gap=0.35, sill=0.9, head=0.35, depth=1.1),     # arched openings across the top storey of the front of some houses
               balcony=dict(p=0.6, out=0.6, width=1.5, rail=0.95),                     # a balcony before one door of the first floor of some houses
               colours=[(0.97, 0.94, 0.86), (0.95, 0.86, 0.68), (0.96, 0.85, 0.82), (0.82, 0.88, 0.92), (0.96, 0.95, 0.92), (0.97, 0.91, 0.72),
                        (0.86, 0.90, 0.82), (0.90, 0.86, 0.91)],                                  # lime wash, pale and a little cool (the sun of A warms it): cream, ochre, pink, blue, white, yellow, sage, lilac
               white=(0.97, 0.96, 0.93),
               lane_arch=dict(ways=('passage_w', 'seastair', 'eaststair'),   # the lanes from the quay that pass under a house: the row is one mass over them (lots.arches)
                              depth=2.0,       # how far back from the front the house goes over the lane
                              clear=3.4,       # the springing of the arch over the highest point of the lane under it: a head (1.72 m) over a jump (1.5 m) and a hand
                              over=0.7,        # the wall over the crown of the arch, at the least
                              overlap=0.2,     # into the houses on each side, so that no slit shows where their walls are not parallel
                              pier=0.4,        # on a side whose house is lower than the crown, the house over the lane is this much wider than the gap: a pier over the
                                               # lower roof that takes the thrust of the arch, where 0.2 m of wall beside the ring could not. No wider: at 0.5 m its
                                               # top is a run-up from which the maximal body jumps to the roofs east of the sea stair and into the net loft (route)
                              join=1.0),       # a gap of no more than this between two houses of the grammar, with no lane in it, is closed by a shared wall
               shutters=[(0.20, 0.45, 0.35), (0.20, 0.38, 0.60), (0.16, 0.50, 0.52), (0.55, 0.22, 0.18)])
FALLEN_HOUSE = dict(over=0.4, eave=4.5, rise=1.6, eave_over=0.3, stump=0.45, stumps=(1.0, 1.5))   # the fallen house across a way (edges.fallen_house):
# the footprint wider than the way, its eave over the higher end, the roof's rise and overhang; in B the stumps of its walls (their thickness, their two heights)
TIE = 0.2                 # UNITS: metres: the side of a tie beam (the hall's, the cottage's): what a nest under a roof sits on
CHURCH = dict(c=(-46.5, 5.0), w=15.0, d=8.0, wall=0.5)     # UNITS: metres; `wall`: the thickness of its walls (houses.church_shell)
CHURCH_DOOR = (3.0, 5.0, 3.4)        # the door of the church in its east wall: from y to y, its height
# The pews (parts/scenes.py pews): rows across the nave that face the altar, on both sides of an aisle on the door's line; `rows` the x of each row,
# `aisle` its y from, to, `clear` from a pew's end to the wall, `deep` a seat front to back, `seat` and `back` their tops over the floor (DESIGN 8.4:
# a nave of 14 m by 7 m with six short benches read as an empty hall)
PEWS = dict(rows=(-50.1, -48.7, -47.3, -45.9, -44.5, -43.1), aisle=(3.2, 4.8), clear=0.25, deep=0.5, seat=0.45, back=1.1)
# its windows (houses.church_walls), heights over its floor: the rose over the door (the height of its middle, its radius, its segments); two lights in the front
# `off` m to each side of the door, from `z` to `z`; on the sides lights every `every` m at the least (but no fewer than `least`), their glass from `z` to `z`
CHURCH_WINDOWS = dict(rose=(6.2, 1.1, 12), front=dict(off=2.6, half=0.25, z=(2.2, 5.4)), side=dict(every=2.6, least=2, half=0.3, z=(2.3, 6.4)))
SPIRE = dict(r=0.78, foot=0.3, top=8.2)    # the stone spire of the bell tower (houses.tower): its radius as a share of the tower's side; its foot and its tip over the eave

# --- the seed of the houses in the lots (lots.py)
HOUSE_SEED = 1
# --- the houses (lots.py) and how a house of the plan is drawn (parts/houses.py). UNITS: metres, chances 0 to 1.
QUAY_HOUSE = dict(depth=8.5, shed=7.0,              # the depth of a house of the quay row and of a boat shed
                  eave={1: 4.3, 2: 6.8, 3: 10.0})   # the eave over the quay of a house of the row by its storeys, where lots.QUAY_ROW names none
# no tiled roof can be reached from the ground (DESIGN 2, principle 3, 7.1; lots.clear_roofs): its eave is at least `margin` over the highest walkable ground within
# `reach` of its outline, more than a body steps (1.35 m) and clambers (2.0 m); a house whose eave lies more than `below` under that ground is left as it is
ROOF_CLEAR = dict(margin=2.2, reach=1.2, below=3.0)
HOUSE = dict(storey=3.0,                                  # the height of a storey: a house has (eave - floor) / storey of them, at least one (lots.B)
             window=dict(bay=2.0, side_bay=2.4,           # one window in each bay of a wall, `bay` wide on the front, `side_bay` on a side wall
                         ends=0.8,                        # the length of wall at the ends left out of the bays
                         half_w=0.42, half_h=0.62,        # the half width and half height of a window
                         sill=0.9, lift=(0.4, 0.3),       # its sill: `sill` and `lift` over the floor (the ground floor, an upper floor)
                         side=0.55, side_lit=0.5,         # the chance of a window in a bay of a side wall; a side window is lit at this share of the front's chance
                         shutters=0.8, shutter=0.8),      # the chance that a house has shutters, and that one of its windows has them
             door=dict(half=0.55, h=2.15),                # the half width and the height of a door
             roof=dict(over=0.28,                         # how far a roof reaches past the walls
                       pitch=(22.0, 30.0),                # degrees, drawn between the two
                       hip=0.9,                           # a hipped roof is this share of a gable's height
                       shed=0.35,                         # a shed roof rises this share of the depth of the house, to its back
                       along=(0.9, 0.8),                  # a gable's ridge runs along the front by the chance (second) where the front is at least the share (first) of the depth,
                       across=(1.1, 0.1),                 # ... and by the chance where the depth is more than the share of the front
                       narrow=(5.0, 0.5),                 # a house with a front under this many metres turns its ridge across by the chance
                       ruined=0.22,                       # B: the share of the houses that have lost one side of a gable roof
                       rafters=5),                        # ... and the rafters left black against the sky
             parapet=dict(h=0.7, thick=0.22),             # round a flat roof
             pergola=dict(p=0.35, wider=4.0, shift=1.0),  # a pergola or a water tank on some flat roofs wider than `wider`, up to `shift` from the middle each way
             chimney=dict(p=0.6, along=0.6, across=0.3, side=0.55, h=1.4, over=0.5),   # on some gable roofs: its place within `along` of the half length of the ridge and
                                                                                       # `across` of it; its side and height; its middle `over` over the ridge
             balcony=dict(p=0.28, wider=4.8, width=2.8, margin=1.5))   # on the front of some houses of two storeys or more wider than `wider`: `width` long, but
                                                                       # `margin` shorter than the front

# --- lines of sight kept clear of houses, so that what the plan promises is seen (DESIGN 7.6): (from, to, half width)
VIEWS = [((-31.0, 31.0), LIGHTHOUSE, 2.0),      # the north-west lookout (overlook 4) to the lighthouse, along the upper lane
         ((-31.0, 5.0), LIGHTHOUSE, 3.0),       # the church square to the lighthouse (DESIGN 7.13; a fill house stood in it)
         ((-4.5, 23.0), (-46.5, 5.0), 3.0)]     # the top of the lighthouse road (overlook 3) to the middle of the church (DESIGN 7.10; a fill house and a cypress of the re-roll stood in it)

# --- the second street (docs/DESIGN.md 7.5, 7.12): roofs that are walked, the ruins of B, the crate ladder of A, the gangway to the mole
CORNER = dict(x0=-6.6, x1=-3.3, roof=7.3, floor1=4.3, ledge=1.7)    # the corner house: A a roof terrace level with the lane; B its south half has fallen
SEA_ROOF = dict(x0=18.0, x1=22.6, roof=7.2)                          # the house beside the sea stair: a roof terrace level with the lane
FALLEN_B = ('corner', 'shed2', 'shed3')            # the buildings of the quay row the storm brought down in B, by tag (parts/ruins.py): what leans on them is gone too
SHEDS = [(23.0, 28.0), (28.4, 33.4), (33.8, 38.6)]                  # the three boat sheds; the east one has fallen in B (a ramp from the quay to the roofs)
EAST_SHED_RAMP = dict(v0=-3.6, v1=5.0, u0=0.0, u1=2.4)               # the ramp: from the quay (v is the depth into the shed from its front), the side of the shed it takes
LOFT = dict(u0=-1.8, u1=1.8, v0=3.6, v1=6.8, wall=2.8, door=(-0.6, 0.6), door_h=2.2, thick=0.3, eave=0.3, roof=0.3,
            bench=(-1.5, -1.12, 4.1, 5.8, 0.45), basket=(0.92, 1.48, 5.92, 6.48, 0.5))   # the net loft: a hut on the roof of the first shed (its
# frame), its door toward the roofs: walls `thick`, the door `door_h` high, the roof `roof` thick reaching `eave` over the walls; inside, the mending bench
# along the west wall and the basket of floats in the north-east corner (u0, u1, v0, v1, top over the roof), which stop the body (roofs.loft, art/harbour/loft.py)
CRATES = [dict(u0=-2.4, u1=-0.8, v0=-1.9, v1=0.0, top=2.5), dict(u0=-0.8, u1=0.8, v0=-1.8, v1=0.0, top=4.0)]      # the ladder of A, in the frame of the second shed: the fair's crates stacked to its roof
NET_RACK = dict(u0=2.0, u1=2.5, v0=-0.4, v1=7.2, gap=0.15, top=4.6)  # A only, in the frame of the first shed: the fair's nets on a rack of raw timber along the east edge of the first
                                                                     # roof, from the loft to the edge; it shuts that roof off from the second in A (4.6 m: not climbed, not reached from the
                                                                     # lane) and is gone in B (P1, DESIGN 8.1). The plank of P1 slides under it (gap); a body does not. Thinner than
                                                                     # the body (0.7 m), so no point inside it is deep enough to hold a ball (KI-49)
NET_POLES = dict(back=7.2, west=-2.7, east=2.65, front=-0.4, side=3.0, top=4.8)  # both moments, in the frame of the first shed: tarred poles hung with nets round the back, the west and the
                                                                     # north of the east side (from v = side) of the first roof (they last in B: tarred); they shut the roof and the loft off
                                                                     # from the lane and the sea roof; only the south of the east side is open, where the plank lands (P1)
NETS = dict(pole_every=1.5, pole_over=0.35, strip=0.32, sag=0.12, float_every=0.45, ragged=0.25)   # how the nets of the poles and the rack are drawn (only drawn: the
                                                                     # solids are NET_POLES and NET_RACK): a pole each pole_every metres standing pole_over above
                                                                     # the net, strips `strip` metres wide hung from a rope that sags `sag` between poles, a
                                                                     # cork each float_every metres on it; in B a strip is missing or torn short at `ragged`
SHED2_FALL = 1.1                                                     # B: the roof of the second shed has fallen in west of this u of its frame: a gap of 4 m to the first shed,
                                                                     # more than a running jump (3.6 m); what is left joins the back of the fallen east shed
# the solids of the ruins of B (parts/ruins.py), in the frame of each building (u from its middle, v from its front, z over the sea); the art draws over them
# (art/harbour/plan.py copies them). `wall` the thickness of a standing wall, `foot` the height its boxes start at (under the quay, in the ground).
RUINS = dict(corner=dict(wall=0.4, foot=0.4, ramp=(-2.2, 5.2), side=2.9, stump=(3.8, 3.0), back=0.7),      # the rubble from the quay (v) to the first floor;
             # the side walls `side` over the floor; the east wall a stump to v .. of height ..; the back wall this thick, CORNER['ledge'] over the floor
             shed2=dict(wall=0.3, foot=0.4, back=2.4, west=2.0, front=1.3, heap=1.5),          # the stumps of its back, west and front walls, the heap of its roof
             shed3=dict(wall=0.4, foot=0.4, west=(3.2, 2.2), inner=(0.8, 1.4)))                 # the west stump to v .. of height ..; the stump beside the ramp,
             # stopping this short of the top of the ramp, of height ..
PLANK = dict(west=(2.15, 1.6), east=(1.45, 1.6), thick=0.1, width=0.8,   # P1: the slot across that gap, from (u, v) on the first shed to (u, v) on the second; the planks are as long
             homes=[(0.0, -2.4), (0.0, -3.8)])                       # the two planks lie on the quay in front of the second shed (u, v in its frame): the raw one, the tarred one,
                                                                    # 0.6 m of quay between them, so that they read as two (side by side they read as one slab)
GANGWAY = dict(a=(44.9, -30.7), b=(47.4, -33.9), width=1.6)          # A: the fair's timber gangway from the east end of the quay (on its coping) to the mole; gone in B,
                                                                    # where the mole is reached over the rocks of the east cove (harbour.gangway)
FAIR_BOATS = [(11.4, -30.5), (11.4, -35.3), (6.9, -35.0)]           # A: the fair's boats moored along the pier, bow to the sea (drawn, not stood on)
ORCHARD = [dict(x0=35.6, x1=44.0, y0=-8.4, y1=-4.4, top=7.7), dict(x0=35.6, x1=44.0, y0=-4.4, y1=-0.4, top=9.4), dict(x0=35.6, x1=44.0, y0=-0.4, y1=2.6, top=11.1)]

HALL_UPPER = dict(floor=16.0, wall=3.2, door=(14.4, 15.6), stair=(15.0, 2.8, 5.0),     # the upper hall: a floor 7.7 m over the square, a loggia on the square, a door and an outside stair on the hall lane
                  # the fair committee's furniture (island/solids/hall.py committee_furniture): u0, u1 from the hall's middle along its front, v0, v1 in from its front,
                  # top over the floor; clear of the door (u within 1.2 of 0) and of the committee's table of the finds (u -5, v 4)
                  furniture=dict(cupboard=(1.6, 3.0, 5.25, 5.8, 2.1), trestle=(3.6, 5.6, 4.3, 5.1, 0.8), bench=(-3.4, -1.3, 5.35, 5.8, 0.45),
                                 # a hall of 13 m is furnished as a meeting room (DESIGN 8.1): a tall press on the west end wall behind the committee's
                                 # table, two forms in rows before it, the spare forms stacked on the east end wall; the way from the door to the
                                 # loggia (u within 1.2 of 0) stays free
                                 press=(-6.6, -6.05, 1.8, 3.4, 2.3), form1=(-3.3, -2.9, 1.4, 3.6, 0.45), form2=(-2.2, -1.8, 1.4, 3.6, 0.45),
                                 stack=(6.0, 6.6, 1.4, 3.6, 1.1)))

# --- the stall stair and its portal (Q2, docs/DESIGN.md 8.3): a stair of 2.6 m between the square and the hall lane, between two houses, with a stone portal at their front
STALLSTAIR = [(27.4, -8.93), (30.0, 4.2)]   # its foot on the east end of the square, so that with its landing no flight is over the stair grade (GRADE_DEG)
STALL = dict(s=5.7, depth=1.2, jamb=0.6, height=3.4, lintel_bottom=2.9, lintel_top=3.4, prop_b=0.55, block_b=0.75,
             landing=(3.3, 6.5), under=-0.45, back=1.0,  # s: along the stair; b: across it (to the left of the way up); `landing`: the level part of the stair, from s to
             # s, round the portal (a heavy thing is pushed on the level only, src/scene/Things.h); `under`: where the block and the crate of apples stand under the lintel,
             # along the stair from its middle (its front half: behind it the stair narrows between the houses, edges.plan_stairs_walls); `back`: how far in front of
             # that the mason has set down his block and the fair its crate, on the landing: each is pushed straight in
             houses=(5.7, 11.7), west_d=3.5, east_d=2.4,       # the two houses along the stair, from s to s (a stair that climbs under the houses), their depths,
             house_gap=0.3, house_eave=6.2)                    # how far from the stair's edge they stand, their eave over the stair

# --- P2 (DESIGN 8.1): the woman's pot with an olive seed, at the roof house by the sea stair; (u, v) in the frame of that house (lots.quay_frame). The pot stands on one of two
# stone steps by her house (step: its size along u and v, its height): one in the shade at its west end, one in the sun by her door. Only the sun makes it a tree (Ledger.h)
OLIVE = dict(x=20.3, shade=(-1.9, -0.7), sun=(0.9, -1.8), woman=(2.0, -1.2), step=(1.2, 1.0, 0.4),
             crown=2.4)       # the crown of the olive over its foot: the last place to stand of its tree in Ledger.h (tests/test_island.py holds them equal)

CRYPT_Z = 15.0           # the floor of the crypt, 9.4 m under the floor of the nave: a hall at the end of the cave stair, under the headland
CRYPT_HALL = dict(x0=-47.0, x1=-41.0, y0=7.0, y1=10.4, door=(-45.0, -43.0), height=2.6)   # the crypt: a level hall 6 m by 3.4 m at the end of the cave stair, its floor at CRYPT_Z; the stair's doorway (x) in its south wall; its ceiling

WALL_DEPTH_MAX = 5.5     # the walls of a building go down at most this far under its floor
WALL_FOOT = dict(reach=1.2, under=0.3)    # the foot of the walls of a building is `under` m under the lowest ground within `reach` m of its outline (houses.wall_foot)

# --- the bell tower (Q3, docs/DESIGN.md 8.4): hollow, with a stair of landings round the wall up to the belfry
TOWER = dict(w=5.0, top=18.0, wall=0.5, door=(-37.6, -36.4), door_h=2.4, landing=1.0, rise=1.3, flights=10, stair_w=1.0, belfry=(37.8, 41.2))
PORCH = dict(x0=-39.0, x1=-36.0, y0=1.6, y1=5.6, pier=0.6, roof_top=28.2, roof_thick=0.5)    # in front of the door of the church, on the square: a flat roof 3.6 m up
PORCH_STEPS = dict(x=-35.3, y0=-2.6, y1=3.3, w=1.4, z0=24.6)                                   # the fair's timber steps up the east side of the porch to its roof (A)

# --- the lighthouse (Q4, docs/DESIGN.md 8.5, 5.2): hollow, a stair that winds round a central column up to the lamp room, a gallery outside it
LIGHT = dict(floor=40.0, r0=4.2, wall=0.6, core=0.9, stair_r=1.65, stair_w=1.4, revs=4, rise_rev=4.6, door_deg=0.0, start_deg=70.0, gallery_r=3.7, pad_r=5.0, base=(5.15, 21.0))
LIGHT_TOP = LIGHT['floor'] + LIGHT['revs'] * LIGHT['rise_rev']               # the floor of the lamp room, 18.4 m over the door
# the tower stands on a walled round terrace, `pad_r` m across at the floor, its wall battered out to base[0] m at base[1] m under the floor (DESIGN 7.13):
# the road passes 1 m from the tower's foot and 18 m under it, and a pad cut level in the crag stood there as a bare drum of rock

# --- the keeper's cottage (the child's room, 8.5) and the bell stair with the crawl space under it (8.5, 5.2)
COTTAGE_PAD = 34.8           # 3 m higher with the summit (DESIGN 7.13): 4 m hid the lighthouse from the hall lane
# a piece of the cemetery wall at the turn of its path, where the grave candles stand (a find): the bank wall of the path that held them went with the bank when the
# headland was drawn again (DESIGN 7.13). On the inner side of the turn, 1.3 m under overlook o5 and 3 m from it: its top stays under the view
# to the sea, and it is off the camera's arm (4 m behind the head) at o5: 2.4 m east of o5 it filled a quarter of the frame there. Its centre, the angle of its
# length, its length and thickness in plan, its top over the path (over the chalk mark drawn on it at a child's hand, 1.1 m)
# The lamps of the rooms (parts/scenes.py room_lamps): a room that is entered has a lamp hung from its ceiling. `rooms`: a name, the find whose floor
# it shares, the lamp's place from that find (east, north), and the moments it burns in (it hangs unlit in the other while a ceiling is drawn there: DESIGN 3.9,
# what is kept under a roof is there). UNITS: metres: it hangs `hang` over the floor on a chain as long as the ceiling asks, never less than `drop` under it nor lower than `clear` (a head passes); a ceiling is looked for
# `reach` up; its light reaches `range` with `intensity`.
ROOM_LAMPS = dict(hang=2.7, clear=2.15, drop=0.35, reach=12.0, range=7.5, intensity=8.0,
                  rooms=(('office upper', 'order book', (0.9, 0.6), 'A'), ('hall', 'ledgers', (1.2, 0.8), 'A'), ('nave', 'pews', (0.0, 0.0), 'A'),
                         ('sanctuary', 'altar', (1.4, 0.0), 'AB'), ('lighthouse foot', 'oilskins', (0.9, 0.0), 'A')))
# The lanterns of the key buildings' doors (parts/scenes.py door_lamps; DESIGN 6.2: a landmark is told by its light, not by a palette of its own): a pair on
# brackets, one to each side of the door, mounted on the wall that is drawn there. `doors`: a name, the find whose floor the door shares, the middle of the
# door (x, y), the wall's outward normal, and the moments they burn in. UNITS: metres: `aside` from the door's middle, `height` over the floor, the bracket
# `arm` out from the wall; the ray to the wall starts `out` before the place and goes `reach` in; the light reaches `range` with `intensity`.
DOOR_LAMPS = dict(aside=1.5, height=2.5, arm=0.35, out=2.0, reach=3.0, range=9.0, intensity=10.0,
                  doors=(('church door', 'pews', (-39.0, 4.0), (1.0, 0.0), 'A'), ('lighthouse door', 'oilskins', (0.6, 14.0), (1.0, 0.0), 'A')))
BENCH = dict(back=(0.6, 1.0, 1.4, 1.8), aside=(0.0, -0.6, 0.6, -1.2, 1.2, -1.8, 1.8), level=0.15, near=0.6)   # UNITS: metres: an overlook's bench: the places tried behind its point and to a side, the most the ground under its legs and seat differs, and how near the overlook's height it lies
HEADSTONE = dict(size=(0.6, 0.15, 1.0), sunk=0.1, steep=0.3)      # UNITS: metres: a headstone of the cemetery (long, thick, high), how deep it stands in the ground, and the fall under it that it does not stand on
GRAVE_WALL = dict(c=(-54.16, 10.26), ang=0.67, size=(1.8, 0.5), top=1.6)
BELLSTAIR = dict(x=-40.0, y0=14.8, y1=17.4, w=1.8, floor=22.9, landing=(17.4, 18.1), door=1.6, room=(-41.6, -38.4, 18.6, 22.2), crates=(21.3, 22.2), roof=25.0, wall=0.5)

# --- heights of the levels
QUAY_Z = 1.0
# passage_w, the stair from the quay up to the lower lane under the house on its arch: its foot on the line of the fronts (lots.quay_frame: the back edge of the
# quay at x -8.3, 0.5 m off the corner house's wall: the plan's touch) and its top in the lane, 10.9 m up the normal of the row there (7.7 degrees west of north), so that it runs square to the houses and through
# the middle of their arch (it ran due north, 7 degrees across the arch, its foot 1.5 m out on the quay); w its width
PASSAGE_W = dict(foot=(-8.3, -20.604), top=(-9.759, -9.802), w=2.4)
# the quay row's views, shared by its three pieces (row, lanes, second): its west end with the corner house, the middle by the sea stair, the sheds and the east end
MARKET_VIEWS = (('arrival', (15.0, 8.6, -9.0, 0.0, 0.05)), ('hall', (17.0, 2.0, -40.0, -0.05, 0.18)), ('square', (6.0, 8.6, -7.5, 1.45, 0.0)), ('stall', (23.0, 8.6, -7.8, 1.0, 0.05)),
                ('west_steps', (-7.4, 11.2, -4.8, 1.45, -0.15)), ('east', (25.0, 8.6, -8.4, 1.4, 0.05)), ('fallen', (3.5, 8.6, -8.0, -0.6, 0.05)),
                ('orchard', (34.6, 7.5, -9.0, 0.6, 0.1)))
QUAY_VIEWS = (('west', (-10.0, 1.0, -26.0, -0.35, 0.25)), ('middle', (8.0, 1.0, -25.0, 0.45, 0.2)), ('east', (34.0, 1.0, -27.0, 0.5, 0.2)), ('first', ()))
# the ground of the whole island (DESIGN 7.13), looked at from its ways: each stands on a way, and the rock that no cliff covers, the cliffs and the earth ways
# lie 15 to 35 m ahead (a third-person camera shows a high thing from a distance, not by looking up). The olive path up its terraces; the mule road west to
# its hairpin; the lighthouse road at its first bend, the crag on the right; the keeper's path from the road's top, down over the town; the north cliff
# path from the landing, up the bowl; the north-east cape from the olive path's end; the church headland from the mule road; the west cape from the
# cave stair; the hill from the east shore (from the pier's end the quay row hides it); the market's slopes from the orchard (from the square or the
# head of the steps of the sheds a house or the hall fills the frame)
TERRAIN_VIEWS = (('olive', (39.0, 12.4, 5.6, 0.95, 0.0)), ('mule', (-22.0, 11.1, -11.6, -1.47, 0.05)), ('lightroad', (-3.0, 19.2, 6.5, -1.06, 0.1)),
                 ('keeper', (8.5, 38.6, 19.5, -2.94, -0.3)), ('cliffpath', (6.0, 3.1, 50.0, 2.7, 0.2)), ('cape_ne', (37.6, 13.5, 20.0, 1.1, -0.1)),
                 ('headland', (-30.0, 14.3, -12.0, -0.96, 0.15)), ('cape_w', (-54.0, 16.8, -3.0, -1.45, -0.1)), ('shore_e', (52.5, 4.2, -5.5, -0.9, 0.2)),
                 ('market', (34.6, 7.7, -9.0, -0.3, 0.15)))
# views that belong to no piece of art (tools/shots.py NAME): a study of the whole map
STUDY_VIEWS = dict(terrain=TERRAIN_VIEWS)
# The pieces of hand-made art (docs/ARCHITECTURE.md, Hand-made art) and what of the plan each replaces: the plan keeps them (footprint, ground cut, sight lines, the reach rule, the
# solid, which the game is given as a collider), the generator no longer draws them, and the art's meshes are drawn instead (town/art.py). `houses`: tags of
# the buildings; `arches`: the ways their arches stand over (lots.arches); `flights`: the ways whose drawn treads go; `pieces`: other solids of the plan it draws
# (the heap of B, q1.heap; the harbour office, q1.office); `ground`: the art draws the ground of its area too (DESIGN 7.13: the ground's triangles and
# the rock faces whose middle lies in it become colliders, and the art's ground is drawn by the terrain's shader); `bollards`, `lamps`: x of the props of
# the quay whose posts go (a lamp's light stays); `baked`: the folder of its pieces, each a .glb and its occlusion map (tools/art/export.py, art.baked);
# `views`: where a piece is looked at in the game (tools/shots.py, DESIGN 6.9), each a name and the game's --start: feet x, height, island y (the game's z), yaw
# (0 looks along +y, pi/2 along +x), an optional pitch; an empty start is the town's own first frame.
ART = dict(harbour=dict(baked='art/harbour_baked', area=(-31.0, -34.0, 52.0, -6.0), ground=False, houses=('quay_west', 'quay_store', 'quay_pier', 'quay_east', 'corner', 'sea_roof', 'shed1',
                                                                                    'shed2', 'shed3'),
                        arches=('passage_w', 'seastair', 'eaststair'), flights=('passage_w',), pieces=('heap', 'office', 'gate', 'hut', 'loft'),
                        bollards=(-20.0, -13.5, -7.0, -0.5, 6.0, 12.5, 19.0, 25.5, 32.0, 38.5), lamps=(-18.0, -7.0, 4.0, 15.0, 26.0, 37.0),
                        views=dict(hut=(('near', (-21.0, 2.6, -27.0, -0.98)), ('first', ())),
                                   office=(('near', (9.5, 1.0, -29.5, -0.55, 0.12)), ('first', ()), ('ground', (1.6, 1.0, -13.4, -2.85)), ('upper', (4.8, 5.0, -18.2, -0.15, 0.2))),
                                   loft=(('near', (24.29, 5.3, -19.11, 0.1, 0.1)), ('in', (25.15, 5.3, -15.58, 1.05, 0.0))),
                                   row=QUAY_VIEWS, lanes=QUAY_VIEWS, second=QUAY_VIEWS),
                        storm=1.25),     # B: the storm's line on the outer walls of the harbour's buildings, over the quay (the same night, the same sea)
           # the market (DESIGN 7.2), the trial of the look made in Blender: its area starts where the harbour's ends (the square's south strip is the harbour's)
           market=dict(baked='art/market_baked', area=(-8.0, -10.0, 46.0, 8.0), ground=True, houses=('stall_w', 'stall_e'), arches=(), flights=(), pieces=('hall', 'm_ruin', 'orchard', 'stalls'), bollards=(), lamps=(),
                       views=dict(stall_w=(('near', (21.5, 8.6, -5.5, 1.2, 0.15)),) + MARKET_VIEWS,
                                  hall=(('upper', (14.0, 16.0, -0.4, 1.42, 0.1)), ('upper_w', (19.5, 16.0, -0.9, -1.0, 0.1)), ('front', (15.0, 8.6, -8.8, 0.0, 0.3))))),
           # the summit (DESIGN 7.2, Q4): the keeper's cottage, then the lighthouse; the art does not draw its ground
           summit=dict(baked='art/summit_baked', area=(-12.0, 2.0, 14.0, 24.0), ground=False, houses=(), arches=(), flights=(), pieces=('cottage', 'lighthouse'), bollards=(),
                       lamps=(), views=dict(cottage=(('road', (6.0, 39.0, 15.5, 3.0, -0.25)), ('in', (3.9, 34.8, 9.8, 2.6, 0.3)),
                                                     ('in_w', (7.3, 34.8, 8.0, -1.29, 0.15))),
                                      lighthouse=(('road', (9.0, 38.9, 18.0, -1.87, 0.3)), ('ground', (-2.2, 40.0, 12.0, -0.73, 0.45)),
                                                  ('lamp', (-4.55, 58.4, 15.5, -2.52, 0.1)),
                                                  ('gallery', (-1.0, 58.4, 14.0, -1.57, 0.15))))),
           # the plain houses of the plan (DESIGN 6.12): the lot houses of the hall lane and the north lanes, the mule road's, the fill houses (art/houses);
           # `plinth`: they stand on the plan's plinth over the ground as it lies (world.on_plinth), their walls down to the lowest ground round them
           houses=dict(baked='art/houses_baked', area=(-70.0, -30.0, 60.0, 50.0), ground=False, plinth=True, houses=('fill1', 'fill2', 'fill3', 'fill4', 'halllane1', 'halllane2', 'halllane3', 'halllane4', 'muleroad1', 'muleroad2', 'northlow1', 'northlow2', 'northlow3', 'northlow4', 'northlow5'), arches=(), flights=(), pieces=(),
                       bollards=(), lamps=(),
                       views=dict(fill1=(('street', (-51.45, 19.40, 13.37, -2.285, 0.01)),), fill2=(('street', (-33.86, 20.07, -4.98, -2.239, -0.09)),), fill3=(('street', (-9.39, 5.57, -12.50, -0.185, 0.64)),), fill4=(('street', (35.86, 6.49, -10.50, 1.580, 0.19)),), halllane1=(('street', (0.72, 8.24, -8.56, -0.698, 0.56)),), halllane2=(('street', (8.02, 15.54, 4.81, 1.214, 0.38)),), halllane3=(('street', (34.96, 12.45, 2.97, -1.131, 0.44)),), halllane4=(('street', (34.74, 9.67, -3.57, -0.065, 0.46)),), muleroad1=(('street', (-22.32, 1.00, -26.59, -0.209, 0.67)),), muleroad2=(('street', (-8.90, 7.21, -10.75, -1.442, 0.26)),), northlow1=(('street', (-25.05, 21.32, 35.65, 1.090, -0.38)),), northlow2=(('street', (-11.83, 22.57, 29.49, 0.459, -0.47)),), northlow3=(('street', (11.32, 19.89, 28.66, -0.410, -0.36)),), northlow4=(('street', (30.17, 14.78, 33.23, -1.092, 0.13)),), northlow5=(('street', (41.95, 10.75, 19.13, -0.938, 0.60)),))),
           # the church square (DESIGN 7.2, 8.4, Q3): the church (the plan's house tagged 'church') and its porch, then the tower; the art does not
           # draw its ground
           church=dict(baked='art/church_baked', area=(-60.0, -6.0, -28.0, 24.0), ground=False, houses=('church', 'tower'), arches=(), flights=(),
                       pieces=('porch', 'belfry', 'crypt', 'cellar'), bollards=(), lamps=(),
                       views=dict(church=(('square', (-31.0, 24.6, 3.0, -1.57, 0.3)), ('nave', (-44.5, 24.4, 4.0, -1.57, 0.15)),
                                          ('back', (-48.0, 24.4, 6.6, 1.57, 0.25))),
                                  porch=(('steps', (-33.2, 24.6, -3.5, -0.6, 0.25)),),
                                  tower=(('square', (-27.0, 24.6, 0.0, -0.81, 0.75)),),
                                  belfry=(('well', (-37.0, 24.6, 9.5, 0.0, 1.0)), ('top', (-38.5, 37.6, 8.0, 0.785, 0.15))),
                                  crypt=(('names', (-45.6, 15.0, 8.2, 0.56, 0.15)), ('hall', (-41.8, 15.0, 8.7, -1.57, 0.1))),
                                  cellar=(('landing', (-40.0, 22.9, 17.2, 0.0, 0.5)),))))
# the occlusion maps of the hand-made art (docs/ARCHITECTURE.md, Hand-made art): tools/art/export.py bakes a piece's map at about `texel` m a pixel (a piece named in
# `texel_of` at its own: a house of the middle town seen from the street may take a coarser one), its side a power of two in `piece_sides`; town/art.py
# packs every piece's map into the town's one map, which is never more than `side` pixels a side (8192 is 32 MB compressed to BC4, 43 MB with its
# mips on the GPU; the next power of two, four times that, is refused: a coarser texel instead)
ART_MAP = dict(texel=0.03, texel_of=dict(stall_w=0.065, stall_e=0.065, hall=0.055, fallen=0.065, cottage=0.065, loft=0.06, lighthouse=0.16, church=0.065, porch=0.065, tower=0.065, belfry=0.065, crypt=0.065, cellar=0.065, **{t: 0.08 for t in ART["houses"]["houses"]}), piece_sides=(256, 4096), side=8192)   # the market's
# pieces (seen from the square), the net loft (its small room seen through its door) and the summit's cottage (from the road and its room), never at the harbour's arm's length: each at the coarsest texel
# that keeps its side (1024 the hall, 512 the rest), so the town's map stays 4096 a side (the cottage at the harbour's texel took it to 8192, 85 MB)
SLIPWAY = dict(x0=40.0, x1=43.4, at=41.5, top=1.0, run=9.2, foot=-1.6)   # the slipway: from x0 to x1, its head 0.2 m inside the quay's face at x `at`, sloping
                                                                    # from `top` down to `foot` over `run` m toward the sea (harbour.slipway_z)
QUAY_LAMPS = dict(x0=-18.0, x1=44.0, every=11.0, back=3.0, height=2.9, dark_b=(15.0,))  # the lamps of the quay (both moments; the one at the sea stair is broken
# and dark in B, so that the lit ones lead west from the start, toward the heap): from x0 to x1 each `every` m, `back` m in from its
                                                                    # front, the lantern `height` m over the quay (blocks.street_lamp); their light is q1.town_lamps
# the dressed stone of the quay's face (island/parts/harbour.py quay_stone): blocks `block` m long in courses of `course` m, from `foot` under the water to the quay, set
# `front` m in front of the line of the face (the ground's cells reach no further than that), a solid coping `lip` m over the quay and `coping` m deep; the weed `weed` m over
# the water; no stone across the pier and the slipway (`gaps`, x from .. to)
QUAY_STONE = dict(block=1.3, course=0.55, foot=-0.65, front=0.8, lip=0.05, coping=1.0, weed=0.35, gaps=((8.0, 10.4), (39.6, 43.8)))
BOAT = dict(length=5.0, beam=1.8, depth=0.9, mast=3.6)   # the fishing boats of the basin (island/parts/boats.py)
WATER_Z = 0.0                      # the water of the harbour (town/__init__.py sea(); the game's sea plane lies 0.2 m under it)
SQUARE_Z = 8.3
CHURCH_Z = 24.6
CHURCH_FLOOR = 24.4                # the foot of the church and the bell tower, 0.2 m under the square (CHURCH_Z): their walls go into its paving
CHURCH_EAVE = 8.0                  # UNITS: metres over CHURCH_FLOOR: the church's eave; the bell tower's top is TOWER['top']
SHEDROOF_Z = 5.3

# --- the mole that closes the harbour (control points of a spline)
MOLE = [(-27.0, -39.0), (-20, -42.5), (-8, -44.5), (6, -45.0), (20, -44.5), (34, -42.0), (44, -38.0), (50, -33.5), (54, -29.0), (57.5, -26.5)]
MOLE_TOP = 1.6                     # its walk: low, so that the open sea is seen over it from the quay and the pier (it was 2.3 and hid the sea);
                                   # 0.6 m over the rocks of the east cove, a clear clamber (1.5 was 0.50 m: neither a step nor a clamber)
MOLE_FOOT = -1.3                   # its foot in the water
# --- the fair's lines (parts/fair.py hung, DESIGN 7.10): each (end, end, sag); an end is where the line should end: it becomes a hook on the wall drawn within
# FAIR `reach` m past it along the line (the ray starts `back` m before it), else a fair pole from the floor `pole` (least, most) m under it. Over the church square
# three lines; across the sea stair two and across the west passage one, from house to house; over the market square five from the hooks in the hall's front (the
# 'bunting hooks' of B, finds.py) down to poles along the square's south edge (until 2026-12-14 one line of 23 m from nothing to nothing).
CHURCH_BUNTING_Z = 30.8
FAIR_LINES = (((-40, 8.5, CHURCH_BUNTING_Z + 1.0), (-27, 0, CHURCH_BUNTING_Z), 0.8), ((-40, 0.5, CHURCH_BUNTING_Z + 0.5), (-27, 7, CHURCH_BUNTING_Z + 0.6), 0.7),
              ((-36, 12, CHURCH_BUNTING_Z + 0.6), (-30, -2, CHURCH_BUNTING_Z), 0.6),
              ((12.4, -19.5, 9.5), (17.6, -19.5, 9.3), 0.5), ((12.4, -14, 9.8), (17.6, -14, 9.6), 0.5), ((-15.4, -16, 12.5), (-11.0, -16, 12.5), 0.5)) + tuple(
                  ((13.8 + 0.6 * k, -3.3, 12.6), (5.0 + 5.0 * k, -9.0, 12.2), 0.7) for k in range(5))
# `bulb`: the quay's small lights, one every `step` m from x[0] to x[1], `off` m behind the quay's face and `z` high (waving by `wave`), each on an arm `arm` m
# long from the facade drawn within `reach` m behind it; the wire runs between two that are no more than `span` m apart
FAIR = dict(back=0.6, reach=3.0, pole=(2.5, 7.5), bulb=dict(x=(-19.0, 42.0), step=3.1, off=6.0, z=5.2, wave=0.25, arm=0.25, reach=1.5, span=6.5))
# a thing that hangs is put on the face that is drawn (island/drawn.py): the ray starts `out` m before the plan's outline and goes `reach` m behind it, at the
# height `at` over the floor where the prop meets its wall (hooks_row: its own `up`; a shrine: its top); `low`: how far over the floor a low wall is looked for under a prop (and under the floor: the top of a wall, on which it then stands `in` m back from the face),
# a prop
# that stands on a pier of its own (scenes.PIER); `span`: how long a hung line is when the table does not say
HANG = dict(out=0.5, reach=1.0, low=0.3, span=2.8, **{'in': 0.15}, at=dict(shrine=1.75, sign=2.3, tally=1.6, candles=0.87, washing_line=2.3, nets_hung=2.5))
FIND_REACH = 0.3                   # a prop is put on the drawn floor within this of the height of what holds it (finds.settle): over it, it finds no floor and the build stops
SCENE_FLOOR = dict(below=1.6, above=1.0)   # the floor under another point of a scene on a slope (scenes.dress floor_at): within this under and over the floor of the scene
MOLE_WIDTH = 3.6
# the parapet on its sea side, in pieces with the sea open between them: `run` of every `every` of the 60 segments of the mole carry a
# piece, counted from `phase` (2 puts a piece at x -9, where the gulls of B nest in it); each piece under a coping `cap` thick (inside
# `height`) with a pier `pier` long at each end (harbour.parapet_piece)
MOLE_WALL = dict(height=0.9, thick=0.5, run=3, every=7, phase=2, cap=0.14, pier=0.6)
# the fair's paper lanterns along the mole (A): poles on its harbour side `span` m apart, `pole` m high, between x[0] and x[1]; the rope sags `sag` m
MOLE_LANTERNS = dict(x=(-25.0, 52.0), span=7.2, pole=2.4, sag=0.35)

# --- the heights speak (DESIGN 7.4, 11): the steepest way of each kind, as tan(angle) and in degrees
GRADE = dict(street=0.445, ramp=0.50, stair=0.60, path=0.58, shore=0.58)      # the profile is limited a little under the grade of the check (GRADE_DEG): a bend is shorter than its arc
GRADE_DEG = dict(street=24, ramp=27, stair=32, path=32, shore=32)

# --- Q1, the first question (DESIGN 8.1, 8.2): the heap, the harbour office, the crate, the pier, the gate, the Alba
HEAP = dict(x0=-10.0, x1=-5.0, height=3.0)           # the heap of wreck across the quay, B only (T1)
OFFICE = dict(x0=-3.0, x1=6.2, y0=-19.6, depth=8.5, wall=0.4, height=8.6,
              door=(-2.4, -1.0), door_h=2.6,              # the door of the ground floor: open in A, a fallen beam across it in B
              upper=(4.4, 5.6), upper_h=2.4, sill=4.0, slab=0.3,   # the upper door, on the landing: its sill, the floor of the upper room, 4.0 m over the quay
              # the parts of the front (solids/parts.py; each part's numbers in one dict, `age` what twelve years did to it in B):
              # the stone landing in front of the upper door (x from, to; how far out from the wall; thick) on two corbels (their middles `inset` in from the
              # landing's ends; half wide, out from the wall, tall); its edge is the grip (q1.grips): 2.8 m over the stone, out of reach from the quay (DESIGN 3.7, 8.1)
              landing=dict(x=(3.9, 6.1), out=1.3, t=0.25, corbel=dict(inset=0.35, half=0.2, out=0.5, tall=0.9)),
              # A: the stone stair hung on the wall up to the landing (x of its foot, treads, how far each tread comes out, its thickness); in B it has fallen,
              # and only the stubs of the treads over a head stay (from tread `keep_from`, `stub_out` out of the wall)
              stair=dict(foot=-0.9, n=20, out=1.0, t=0.22, age=dict(b="fallen", keep_from=9, stub_out=0.25)),
              rail=dict(h=1.0, thick=0.05, age=dict(b="fallen")),    # the rail of A over the stair and the landing (high; the thickness of its solid)
              # A: the office is shut for the fair: an iron gate at the foot of the stair, and a screen as high along its first `screen` treads, so that the
              # landing (and a switch there to B's) is not reached in A
              gate=dict(h=2.8, screen=8, age=dict(b="fallen")),
              # the tiled hood over the upper door (x from, to; out from the wall; its top at the wall over the sill; degrees; thick): it reaches 0.6 m past the
              # landing, so a fall from the roof lands on it, never on the landing
              hood=dict(x=(3.6, 6.2), out=1.9, z=2.7, pitch=20.0, t=0.12),
              desk=(-0.4, 1.2, 1.8, 2.8), desk_h=0.9,     # x0, x1, depth from the south wall (y0, y1)
              # the two rooms (DESIGN 8.1; solids/office.py rooms(), art/harbour/office.py): blocks that stop the body as (x from, to; depth from the front's
              # face y0, from, to; top over the room's floor), and the one warm lamp of each as (x, depth, height over the floor; q1.town_lamps). The ground
              # floor of A: the stove, a tall shelf on the west wall, the lamp lit over the desk of the crew list. The upper room (T2, the focus in B): the
              # harbourmaster's table under the office copy (q1: the copy lies on its top), a press on the north wall behind the order book, two chests of
              # records on the west wall, and a lamp lit on the table in B (someone still comes up here). The door of each to its reading place stays clear.
              ground_room=dict(stove=(3.85, 4.55, 6.3, 6.9, 0.9), shelf=(-2.6, -2.15, 3.4, 7.6, 2.2), lamp=(0.4, 2.3, 2.0),
                               # a bench for those who wait, under the east windows; a tall cupboard on a pier of the north wall: heavy, so both stay in B
                               bench=(5.3, 5.8, 3.4, 5.6, 0.45), cupboard=(2.2, 3.6, 7.6, 8.1, 2.3)),
              # The upper room is furnished as a room of its size is in a stylised game (DESIGN 8.1): large pieces that hold a wall and reach over a head
              # (the press, the rack of ledgers on the west wall, the rack of rolled charts on the north wall), one focal piece (the chart table, 2.4 m),
              # a chest of chart drawers on the east wall, and the floor left as walks between them; the way in from the upper door (x 4.65 to 5.35) stays free.
              # The tall pieces of the north wall stand on the piers between its windows (x -1.9..-0.9, 1.1..2.1, 4.1..5.1), the drawers under the east ones.
              upper_room=dict(table=(2.2, 4.6, 2.4, 3.6, 0.8), press=(-0.85, 1.05, 7.6, 8.1, 2.4), chests=(-2.6, -1.8, 0.9, 2.9, 0.75),
                              ledgers=(-2.6, -2.1, 3.4, 7.4, 2.6), charts=(2.15, 4.05, 7.55, 8.1, 2.4), drawers=(5.15, 5.8, 4.9, 7.3, 0.95),
                              lamp=(4.25, 3.3, 1.02)),
              pitch=25.0, eave_out=0.3,                   # the roof: degrees, and how far it overhangs every wall
              windows=((2.8, 1.9, 1.6), (4.6, 1.9, 1.6), (-1.0, 6.0, 1.4), (2.0, 6.0, 1.4)))   # on the south wall: x of the middle, sill over the sea, height; 1.0 wide
CRATE = dict(head_x=10.3, stop_x=5.0, half=0.6, out=1.95)   # T2: the crate of A (the stone of B, 1.2 m) rides the old cradle from its head (in front of the
                                                        # cafe) to the stop in front of the landing; `out`: its middle from the wall, its face just past the landing
HUT_LIT_PANE = 0.18                                     # Q1's ending: the panes of light in the hut's south windows, this far back from the wall's outer face
                                                        # (in front of the glass, 0.22 m back in its reveal)
SHOTS = {'the gate opened': dict(eye=(-4.0, -42.0, 9.0), at=(-26.5, -31.0, 2.5))}   # the framed shots (DESIGN 3.7; scene/FramedShot.h): the eye and the point it
                                                        # looks at, island (x, y, z). Q1's ending: the gate, the Alba at her berth and the hut's lit windows
PIER_GAP = 4.6                                           # T3: the last metres of the pier that B has lost (more than any jump)
PIER_STUFF = dict(deck='raw timber', stringers='raw timber', bents='tarred timber')   # T3: what each part of the pier is made of (a name of src/scene/Ledger.h
                                                        # Name(Stuff)): the deck, the beams under its edges, and the bents (two piles and their braces every 3 m)
PIER_LOST_KEEPS = ('bents',)                            # the parts of the lost end that B still has: what the ledger keeps of their stuff in the open under the
                                                        # storm's sea (tarred timber stands, raw timber is gone; tests/test_island.py holds this to the rows of Ledger.h)
PIER_LEN = 12.5                                         # the pier is 12.5 m: its end in A is 4.4 m short of the mole, more than any jump, so that the basin
                                                        # reads as one water and the mole is not reached from the pier
# The lock keeper's hut (solids/hut.py; art/harbour/hut.py): a room that is walked, square to the axes, its south wall toward the gate, in its frame (u east
# from its middle, v north from the outer face of its south wall, heights over its floor). `floor` over the sea (0.6 m over the quay, two steps of `step`
# at the door), walls `wall` thick and `wall_h` tall, on a plinth of rubble up to `plinth` over the floor; the door in the east wall from v door[0] to door[1],
# `door_h` tall, the lamp over it at v `lamp`[0], `lamp`[1] out from the wall and `lamp`[2] over the floor (lit in B: q1.town_lamps);
# the hip roof rises `rise` over the eave to a ridge along u, `ridge` each side of the middle, and overhangs every wall by `eave`. Windows (u or v of the
# middle, width; sill and top over the floor): two in the south wall, one in the east wall by the door, toward the pier (DESIGN 10.6). In the room, blocks
# that stop the body (u0, u1, v0, v1, top): his bed and his cupboard along the west wall, the stove in the north-east corner, his chest under a south window; the table is a prop (finds 'hut supper').
# B: outside, the storm's line is the harbour's (ART harbour storm); inside it is HUT_BOX tide.
HUT = dict(c=(SEA_GATE_X, -23.0), w=5.0, d=4.4, floor=1.6, wall=0.4, wall_h=3.0, plinth=0.5, step=dict(out=0.9, rise=0.3, pad=0.1),
           door=(1.6, 2.8), door_h=2.2, lamp=(2.2, 0.6, 2.3), rise=1.4, ridge=1.0, eave=0.4,
           windows=dict(south=((-1.2, 0.8), (1.0, 0.8)), east=((0.9, 0.6),)), sill=1.0, win_top=2.1,
           bed=(-2.1, -1.3, 0.4, 2.3, 0.5), stove=(1.5, 2.1, 3.4, 4.0, 0.8),
           # one piece as tall as the door, so that the room is not all under a hip (DESIGN 8.1): his cupboard on the west wall past the bed's head,
           # short of the high shelf; his sea chest under the south-east window
           cupboard=(-2.1, -1.55, 2.45, 3.4, 2.0), chest=(0.5, 1.7, 0.4, 0.9, 0.5))
# P3: his box of papers, in the frame of the hut (u east, v north from its south wall; heights over its floor). The storm's sea stood `tide` over the floor: his table
# (and the box on it) below that line, the high shelf on the north wall above it; the shelf is as high as the body can still put a box on (Carry.h kBigReachUp 1.5)
HUT_BOX = dict(table=(0.4, 2.2), table_h=0.74, shelf=(-1.0, 3.75), shelf_h=1.4, shelf_size=(1.6, 0.5), tide=1.0, drowned=(1.0, 3.85), half=(0.25, 0.15, 0.18))
WINCH_XY = (-22.6, -27.2)                                # the winch of the gate and the lock keeper at it
GATE_Y = (-39.6, -30.6)                                  # the two piers of the sea gate (centres)
# The sea gate (solids/gate.py): two square stone piers, an iron truss between their caps carrying the pulleys, the portcullis hung on two chains with a
# counterweight on each pier's harbour face (+x), so that what lifts the gate is seen. pier: half side, top; cap: proud of the pier, thick; truss: its two
# chords' z and their offset across the opening (x); portcullis: half thickness, its gap to each pier, its bottom and top down, the lift when opened;
# weight: half size (along y, across x, tall), its top when the gate is down (it drops by the lift when the gate goes up).
SEA_GATE = dict(pier=dict(half=1.2, base=-0.6, top=7.0, batter=1.2), cap=dict(over=0.25, t=0.4),
                truss=dict(z=(8.2, 9.6), x=0.6, chord=0.14), pulley=dict(y=2.0, z=10.1, r=0.5),   # the truss over the line from the first frame's
                # eye to the top of the Alba's mast in B (7.5 m where it crosses the gate: tests/test_firstminute.cpp)
                portcullis=dict(half=0.15, gap=0.1, z=(-0.6, 5.0), lift=4.4),
                weight=dict(half=(0.35, 0.25, 0.6), top=6.6), age=dict(b="rusted"))
ALBA = dict(x0=-23.5, x1=-13.5, width=3.6, deck=0.2)               # her berth along the west quay once the gate is open (B), her deck 0.2 m over the quay

# --- overlooks (DESIGN 7.6): where to look for the place, what it must show, where it faces
# mode 'line': along y at the ground's height; 'quayline': along the quay face at a fixed z; 'way': along a way
OVERLOOKS = [
    dict(id='o1', mode='line', src=dict(x0=5.0, x1=25.1, y=-8.65), must=['harbour', 'lighthouse'], face=(0, -1), text='the harbour from the sea stair head'),
    dict(id='o2', mode='quayline', src=dict(x0=32.4, x1=37.1, dy=7.3, z=SHEDROOF_Z), must=['harbour', 'lighthouse'], face=(0, -1), text='the whole harbour from the shed roofs'),
    dict(id='o3', mode='way', src='lighthouseroad', must=['bell tower', 'lighthouse'], face=(-1, -0.2), frac=(0.6, 0.85),
         text='the west from the top of the lighthouse road: the bell tower over the saddle, the lanes below, the sea'),
    dict(id='o4', mode='way', src='northup', must=['bell tower', 'lighthouse'], face=(-0.6, -1), frac=(0.0, 0.2), text='the north-west lookout at the end of the upper lane'),
    dict(id='o5', mode='way', src='cemetery', must=['bell tower'], face=(-1, 0), frac=(0.6, 1.0), text='the sunset side from the cemetery wall'),
    dict(id='o6', mode='way', src='cliffpath_n', must=[], face=(0, 1), frac=(0.85, 1.0), text='the north landing'),
]

# --- what waits at a dead end, and what of the two moments a way holds (DESIGN 7.3, 7.7, 7.10)
REWARD = {
    'quay_w': "the lock keeper's hut and winch (Q1), the sea gate and the Alba's berth",
    'pier': 'the carved bollard at the pier end (Q1 clue)',
    'slip': 'the old cradle and the fair\'s crates at the slip head (a story)',
    'hallin': 'the market hall inside: ledgers on the counter (Q2 clue, a story)',
    'cliffpath_n': "the north landing: the whole north cliff in one view, and the keeper's boat (a story)",
    'northlow': "the west end of the lower lane: a step over the north cliff and the sea, the child's chalk mark on the last wall (a story)",
    'lighthouseroad': 'the lighthouse door (the finale)',
    'shedroof': 'the roofs of the boat sheds: the whole harbour from above (an overlook) and a coil of rope (a story)',
    'northup': 'the well court at the end of the upper lane: a well, a bench and the roofs below (a story)',
    'masonwall': "the mason's wall in the olive terraces, his mark on its cap (Q2, a reward of exploring)",
    'halllane': 'the end of the hall lane: a gate into the gardens and a view down the warehouse lane (a story)',
    'bellstair': "the foot of the bell stair: the crates of the fair across the doorway of the cellar (A); in B the rotted slats and a floor that only the lantern holds (the crawl space, Q4)",
    'keeperpath': "the keeper's cottage: the child's room, the chalk map marked 銇层伩銇ゃ亶銇?(a clue of Q4)",
    'crypt': "the crypt: the island's names of that night written on the wall by those who sheltered there, the ringer's among them (a reward of Q3)",
    'church_in': 'the nave: the pews, the altar, the candles of B once the bell has rung (a story)',
}
LAYER_CONTENT = {
    'lowlane': "nets hung across the net-loft lane in A; in B the rusted hooks and the tide line on the wall",
    'northlow': "washing lines across the lane in A; in B the posts only, and the child's chalk marks",
    'northup': 'the well court: a bucket and a person at the well in A; dry in B (a story, a clue of Q4)',
    'fallenhouse': 'a house of A that in B has fallen down the slope: its rubble is the way',
    'cavestair': 'a dark place: walked only by the light of the lantern; in B the names of that night on the crypt wall',
}

# --- tolerances of the paper checks
JOIN_GAP_M = 4.5       # a declared join must be this close in plan
JOIN_STEP_M = 0.45     # and within a step in height (DESIGN 11)


def hall_bounds():
    """(minx, miny, maxx, maxy) of the market hall's footprint."""
    (cx, cy), w, d = HALL['c'], HALL['w'], HALL['d']
    return tuple(round(v, 6) for v in (cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2))


# the floors that a find of the table names with `on` (finds.settle, DESIGN 7.10): the ones that are not the floor of the plan under its place
FLOORS = dict(mole=MOLE_TOP, square=SQUARE_Z, alba_deck=QUAY_Z + ALBA['deck'], office_upper=QUAY_Z + OFFICE['sill'], corner_upper=CORNER['floor1'], crate=CRATES[0]['top'],
              olive_step=QUAY_Z + OLIVE['step'][2], olive_crown=QUAY_Z + OLIVE['step'][2] + OLIVE['crown'], hall_upper=HALL_UPPER['floor'], crypt=CRYPT_Z,
              porch_roof=PORCH['roof_top'], belfry=TOWER['belfry'][0], bell_cellar=BELLSTAIR['floor'], lamp_room=LIGHT_TOP,
              **{f'orchard{k + 1}': o['top'] for k, o in enumerate(ORCHARD)})
