"""The plan's numbers the plain houses stand on (the fill houses), copied from the
town as built: what the generator computes (lots.fill_house, houses.house) rather than reads from spec. tools/map/tests/test_art.py
checks each copy against the plan, so a change to the plan that moves a house fails there before the art drifts from it.

Each house in the frame of its front: the middle of its front wall (x, y), the turn of the frame (the plan's `front` turned a quarter left, so v goes
into the house), its width along the front and depth into it; `foot` the wall's foot (houses.wall_foot), `pad` its ground floor, `eave`; its roof as
the generator builds it (its collider): `roof` the kind (a gable, a hip or a mansard: DESIGN 6.12), `ridge` its top, `over` the overhang (spec.PLAIN roof over), `along` whether a
gable's or a hip's ridge runs along the front; `storeys` the plan's floors; `chimney` the
chimney's middle (u, v), its side and its top, or None. Heights in metres over the sea.
"""

HOUSES = dict(
            fill1=dict(front=(-59.031, 6.795), turn=1.52122, w=6.119, d=5.459, foot=-1.560, pad=17.622, eave=23.622, roof='gable', ridge=26.177, over=0.45, along=True, storeys=2, chimney=dict(u=-1.12, v=2.54, side=0.6, top=26.73)),
            fill2=dict(front=(45.835, -10.593), turn=-1.73647, w=6.132, d=5.836, foot=0.700, pad=5.810, eave=14.810, roof='mansard', ridge=18.834, over=0.45, along=True, storeys=3, chimney=dict(u=0.02, v=3.04, side=0.6, top=19.38)))
