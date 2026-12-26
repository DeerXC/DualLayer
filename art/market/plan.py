"""The plan's numbers the art of the market stands on, copied from the town as built: what the generator computes rather
than reads from spec. tools/map/tests/test_art.py checks each copy against the plan, so a change to the plan that moves a house fails there before the
art drifts from it. Heights are metres over the sea; x and y are the island's axes.
"""

# the fallen house of the market (edges.fallen_house, the way m_ruin): a house across the middle of the way, in the frame of its west side (its
# front); its gables on the way's line, the ridge along it; `pad` the way's height at its south end (its door), `eave` and `ridge` over the north end;
# `way_w` the way's width and `stumps` its heights along the house (spec.FALLEN_HOUSE): the art reads neither, test_art checks them
FALLEN = dict(way="m_ruin", front=(-1.23, -4.407), turn=-1.65669, w=3.961, d=2.6, foot=8.602, pad=9.102, eave=15.883, ridge=17.483, over=0.3, chimney=None,
              way_w=2.2, stumps=(9.102, 9.862, 10.623, 11.383))

# the market hall (landmarks.market_hall): the height of the hall lane where its outside stair meets it (the stair runs from the upper floor up to it)
HALL_LANE_Z = 17.192

# where the paving of the square stops short: the first tread of the sea stair (x0, x1 of its width; its top edge y, ways.py seastair)
PAVED_CUT = (12.5, 17.5, -9.0)
