"""The plan's numbers the art of the market stands on, copied from the town as built: what the generator computes (lots.stall_houses, houses.house) rather
than reads from spec. tools/map/tests/test_art.py checks each copy against the plan, so a change to the plan that moves a house fails there before the
art drifts from it. Heights are metres over the sea; x and y are the island's axes.
"""

# the houses each side of the stall stair (lots.py, row 'stall'), in the frame of each: the middle of its front wall (x, y), the turn of its front
# (atan2 of the plan's `t`, the line along the front), its width along the front and depth into it; `foot` the wall's foot (houses.wall_foot: the lowest
# ground round it), `pad` its ground floor (the landing of its door), `eave` the plan's eave; the roof as the generator builds it, the collider's:
# `ridge` its top (eave + rise over half the depth and the overhang), `over` the overhang all round (spec.HOUSE roof over); the chimney the generator
# draws (it stays in the collider): the middle of its foot in the frame (u along the front, v in from it), its side and its top
HOUSES = dict(stall_w=dict(front=(27.468, -0.352), turn=1.37531, w=6.0, d=3.5, foot=8.0, pad=11.333, eave=17.631, ridge=18.69, over=0.28,
                           chimney=dict(u=0.21, v=1.86, side=0.55, top=19.89)))
