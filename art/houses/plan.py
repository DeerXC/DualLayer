"""The plan's numbers the plain houses stand on (the lot houses of the hall lane and the north lanes, the mule road's, the fill houses), copied from the
town as built: what the generator computes (lots.lane_lots, lots.fill_house, houses.house) rather than reads from spec. tools/map/tests/test_art.py
checks each copy against the plan, so a change to the plan that moves a house fails there before the art drifts from it.

Each house in the frame of its front: the middle of its front wall (x, y), the turn of the frame (the plan's `front` turned a quarter left, so v goes
into the house), its width along the front and depth into it; `foot` the wall's foot (houses.wall_foot), `pad` its ground floor, `eave`; its roof as
the generator builds it (its collider): `roof` the kind (a gable, a hip or a mansard: DESIGN 6.12), `ridge` its top, `over` the overhang (spec.PLAIN roof over), `along` whether a
gable's or a hip's ridge runs along the front; `storeys` the plan's floors; `ruin_b` whether its roof has fallen in B (houses.house `ruined`); `chimney` the
chimney's middle (u, v), its side and its top, or None. Heights in metres over the sea.
"""

HOUSES = dict(
            fill1=dict(front=(-59.031, 6.795), turn=1.52122, w=6.119, d=5.459, foot=-1.560, pad=17.622, eave=23.622, roof='gable', ridge=26.177, over=0.45, along=True, storeys=2, ruin_b=False, chimney=dict(u=-1.11, v=2.47, side=0.6, top=26.73)),
            fill2=dict(front=(-41.707, -11.175), turn=2.20380, w=6.509, d=5.531, foot=6.602, pad=17.019, eave=23.019, roof='hip', ridge=25.832, over=0.45, along=True, storeys=2, ruin_b=False, chimney=dict(u=-0.06, v=2.77, side=0.6, top=26.38)),
            fill3=dict(front=(-11.229, -2.714), turn=0.61017, w=4.805, d=5.774, foot=10.933, pad=11.233, eave=24.662, roof='hip', ridge=27.081, over=0.45, along=False, storeys=3, ruin_b=True, chimney=dict(u=0.16, v=3.02, side=0.6, top=27.63)),
            fill4=dict(front=(45.835, -10.593), turn=-1.73647, w=6.132, d=5.836, foot=0.700, pad=5.810, eave=14.810, roof='mansard', ridge=18.834, over=0.45, along=False, storeys=3, ruin_b=False, chimney=dict(u=0.13, v=2.93, side=0.6, top=19.38)),
            halllane1=dict(front=(-5.584, -1.050), turn=0.56445, w=5.014, d=5.328, foot=11.196, pad=12.024, eave=25.981, roof='gable', ridge=28.535, over=0.45, along=True, storeys=3, ruin_b=False, chimney=dict(u=-1.19, v=2.78, side=0.6, top=29.09)),
            halllane2=dict(front=(17.388, 8.300), turn=0.02057, w=4.509, d=6.793, foot=16.611, pad=17.278, eave=27.939, roof='gable', ridge=30.072, over=0.45, along=False, storeys=3, ruin_b=False, chimney=None),
            halllane3=dict(front=(24.619, 7.830), turn=-0.12671, w=6.517, d=6.920, foot=13.471, pad=15.759, eave=26.155, roof='gable', ridge=29.309, over=0.45, along=True, storeys=3, ruin_b=True, chimney=dict(u=0.01, v=3.70, side=0.6, top=29.86)),
            halllane4=dict(front=(34.085, 6.390), turn=-0.15726, w=4.513, d=7.245, foot=9.884, pad=13.289, eave=22.289, roof='gable', ridge=24.408, over=0.45, along=False, storeys=3, ruin_b=False, chimney=None),
            muleroad1=dict(front=(-25.737, -10.481), turn=0.06168, w=4.483, d=4.932, foot=10.671, pad=12.657, eave=23.000, roof='mansard', ridge=26.694, over=0.45, along=False, storeys=3, ruin_b=False, chimney=dict(u=0.14, v=2.38, side=0.6, top=27.24)),
            muleroad2=dict(front=(-18.831, -9.473), turn=0.19735, w=4.987, d=4.850, foot=7.145, pad=9.048, eave=14.848, roof='gable', ridge=17.436, over=0.45, along=True, storeys=2, ruin_b=False, chimney=None),
            northlow1=dict(front=(-16.199, 40.262), turn=-0.29028, w=7.010, d=7.198, foot=2.405, pad=14.130, eave=19.930, roof='hip', ridge=23.179, over=0.45, along=False, storeys=2, ruin_b=False, chimney=dict(u=0.00, v=3.63, side=0.6, top=23.73)),
            northlow2=dict(front=(-7.420, 38.412), turn=-0.12569, w=6.512, d=4.492, foot=2.056, pad=13.471, eave=20.287, roof='hip', ridge=22.677, over=0.45, along=True, storeys=2, ruin_b=False, chimney=None),
            northlow3=dict(front=(7.326, 37.834), turn=0.02781, w=6.514, d=4.523, foot=1.027, pad=12.784, eave=18.921, roof='hip', ridge=21.214, over=0.45, along=True, storeys=2, ruin_b=False, chimney=dict(u=0.23, v=2.43, side=0.6, top=21.76)),
            northlow4=dict(front=(21.299, 37.826), turn=-0.10091, w=5.006, d=6.045, foot=3.235, pad=13.964, eave=21.488, roof='gable', ridge=23.801, over=0.45, along=False, storeys=3, ruin_b=False, chimney=None),
            northlow5=dict(front=(33.900, 25.036), turn=1.96039, w=6.989, d=6.861, foot=13.505, pad=15.912, eave=27.722, roof='mansard', ridge=32.485, over=0.45, along=True, storeys=3, ruin_b=False, chimney=None))
