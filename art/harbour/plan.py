"""The plan's numbers the art of the harbour stands on, copied from the town as built (the look script runs in Blender, which has not the island's modules).
tools/map/tests/test_art.py checks each copy against the plan, so a change to the plan that moves a house fails there before the art drifts from it.
Heights are metres over the sea unless a name says otherwise; x and y are the island's axes.
"""
QUAY_Z = 1.0                       # spec.QUAY_Z: the quay, and the ground floor of every house of the row

# the houses of the quay row the art draws (lots.QUAY_ROW): x0, x1 along the row; the y of the front-centre (lots.quay_frame: the back edge of the quay);
# the eave over the quay as the plan builds it (lots.QUAY_ROW_EAVE, raised by lots.clear_roofs over the walkable slope behind)
HOUSES = dict(quay_west=dict(x0=-20.5, x1=-15.0, front_y=-22.19, eave=14.47),
              quay_store=dict(x0=-14.6, x1=-9.6, front_y=-21.17, eave=11.70),
              quay_pier=dict(x0=6.5, x1=12.2, front_y=-19.31, eave=10.0),
              quay_east=dict(x0=44.0, x1=49.5, front_y=-23.77, eave=6.8))

# the houses on arches over the lanes from the quay (lots.arches, DESIGN 6.12): o the front-centre, t along the row, the gap between the two houses, the
# springing of the arch and the top, the eaves of the houses west and east of it; `a_only` when it leans on a house that falls in B
ARCHES = dict(passage_w=dict(o=(-8.111, -20.571), t=(0.992, 0.129), gap=3.068, spring=6.891, top=9.5, eaves=(12.699, 7.3), a_only=True),
              seastair=dict(o=(15.102, -19.365), t=(1.0, -0.03), gap=5.808, spring=8.05, top=11.654, eaves=(11.0, 7.2), a_only=False),
              eaststair=dict(o=(41.323, -22.523), t=(0.978, -0.207), gap=5.641, spring=5.554, top=9.075, eaves=(5.3, 7.8), a_only=True))
ARCH_DEPTH, ARCH_OVERLAP, ARCH_ZBOT = 2.0, 0.2, 0.7          # spec.PROCIDA lane_arch: how far back from the front, into the houses each side; its foot

# the props of the quay (harbour.py: a bollard every 6.5 m from x -20 to 44, 0.7 m in from the face; spec.QUAY_LAMPS: every 11 m from x -18 to 44, 3 m in,
# the lantern 2.9 m up); the face is y = -26 - 0.0035 (x - 11)^2 (terrain.quay_face)
BOLLARDS = (-20.0, -13.5, -7.0, -0.5, 6.0, 12.5, 19.0, 25.5, 32.0, 38.5)
BOLLARD_IN = 0.7
LAMPS = (-18.0, -7.0, 4.0, 15.0, 26.0, 37.0)
LAMP_IN, LAMP_H = 3.0, 2.9

# passage_w, the stair under its arch to the lower lane: its line and heights (x -8.0 from y -22.06 at 1.00 m to y -10.80 at 7.37 m)
PASSAGE = dict(x=-8.0, y0=-22.06, z0=1.00, y1=-10.80, z1=7.37, width=2.8)


def quay_face(x):
    return -26.0 - 0.0035 * (x - 11.0) ** 2
