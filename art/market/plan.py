"""The plan's numbers the art of the market stands on, copied from the town as built: what the generator computes (lots.stall_houses, houses.house) rather
than reads from spec. tools/map/tests/test_art.py checks each copy against the plan, so a change to the plan that moves a house fails there before the
art drifts from it. Heights are metres over the sea; x and y are the island's axes.
"""

# the houses each side of the stall stair (lots.py, row 'stall'), in the frame of each: the middle of its front wall (x, y), the turn of the frame
# (the line along the front: the plan's `front` turned a quarter left, so that v goes into the house), its width along the front and depth into it;
# `foot` the wall's foot (houses.wall_foot: the lowest ground round it), `pad` its ground floor (the landing of its door), `eave` the plan's eave; the roof as the generator builds it, the collider's:
# `ridge` its top (eave + rise over half the depth and the overhang), `over` the overhang all round (spec.HOUSE roof over); the chimney the generator
# draws (it stays in the collider): the middle of its foot in the frame (u along the front, v in from it), its side and its top
HOUSES = dict(stall_w=dict(front=(27.468, -0.352), turn=1.37531, w=6.0, d=3.5, foot=8.0, pad=11.333, eave=17.631, ridge=18.69, over=0.28,
                           chimney=dict(u=0.21, v=1.86, side=0.55, top=19.89)),
              stall_e=dict(front=(30.607, -0.974), turn=-1.76628, w=6.0, d=2.4, foot=8.722, pad=11.333, eave=17.533, ridge=18.14, over=0.28, chimney=None))

# the treads of the stall stair as drawn (blocks.flight_treads): (metres up the line of spec.STALLSTAIR, half their width there) where the width changes, up to the last
# tread, which lies in the hall lane, whose paving runs over it
STALL_FLIGHT = ((0.0, 1.3), (3.92, 1.3), (6.72, 0.8), (12.68, 0.8), (13.01, 1.3))

# the fallen house of the market (edges.fallen_house, the way m_ruin): in A a house across the middle of the way, in the frame of its west side (its
# front); its gables on the way's line, the ridge along it; `pad` the way's height at its south end (its door), `eave` and `ridge` over the north end.
# In B the stumps of its side walls (spec.FALLEN_HOUSE) at the heights `stumps` of the way along it
FALLEN = dict(way="m_ruin", front=(-1.23, -4.407), turn=-1.65669, w=3.961, d=2.6, foot=8.697, pad=9.197, eave=15.945, ridge=17.545, over=0.3, chimney=None,
              way_w=2.2, stumps=(9.197, 9.947, 10.696, 11.445))

# the market hall (landmarks.market_hall): the height of the hall lane where its outside stair meets it (the stair runs from the upper floor up to it)
HALL_LANE_Z = 17.194

# the fair's stalls on the market square in A (fair.square_stalls): the middle of each counter (x, y); the counter is 2.2 m along x, 1.2 m deep and
# 1.1 m high on the square's floor, its front to the south (the generator's counter stays as the collider)
STALLS = ((5.5, -5.0), (19.1, -8.2), (19.1, -5.0), (22.5, -5.0))
