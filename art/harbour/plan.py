"""The plan's numbers the art of the harbour stands on, copied from the town as built: what the generator computes rather than reads from spec (a building whose solids are in island/solids, the office, needs no copy).
tools/map/tests/test_art.py checks each copy against the plan, so a change to the plan that moves a house fails there before the art drifts from it.
Heights are metres over the sea unless a name says otherwise; x and y are the island's axes.
"""
QUAY_Z = 1.0                       # spec.QUAY_Z: the quay, and the ground floor of every house of the row

# the houses of the quay row the art draws (lots.QUAY_ROW): x0, x1 along the row; the y of the front-centre (lots.quay_frame: the back edge of the quay);
# the eave over the quay as the plan builds it (lots.QUAY_ROW_EAVE, raised by lots.clear_roofs over the walkable slope behind); the ridge of its gable along
# the front over the quay (houses.house, spec.PLAIN roof) and its chimney: the middle (u along the front, v in from it), its side and its top over the quay, or None
HOUSES = dict(quay_west=dict(x0=-20.5, x1=-15.0, front_y=-22.19, eave=14.47, ridge=18.649, chimney=dict(u=1.1, v=4.196, side=0.6, top=19.199)),
              quay_store=dict(x0=-14.6, x1=-9.6, front_y=-21.17, eave=11.70, ridge=15.59, chimney=dict(u=1.249, v=4.151, side=0.6, top=16.14)),
              quay_pier=dict(x0=6.5, x1=12.2, front_y=-19.31, eave=10.0, ridge=13.754, chimney=None),
              quay_east=dict(x0=44.0, x1=49.5, front_y=-23.77, eave=6.8, ridge=10.986, chimney=dict(u=0.054, v=4.278, side=0.6, top=11.536)))

# the houses whose flat roof is walked (lots.QUAY_ROW walk, the second street): x0, x1, the y of the front-centre, the roof over the sea, the floors; the
# arch of their ground floor (spec.PROCIDA arch: as wide as the house leaves, its head under the first floor, its doors at its back) and the parapet of a
# walked roof (spec.PROCIDA walk_parapet: on the line of the edge, none on the back, which is the lane)
ROOF_HOUSES = dict(corner=dict(x0=-6.6, x1=-3.3, front_y=-20.19, roof=7.3, storeys=2),
                   sea_roof=dict(x0=18.0, x1=22.6, front_y=-19.603, roof=7.2, storeys=2))
HOUSE_D = 8.5
DOOR_ARCH = dict(width=2.2, depth=1.0, head=0.3, margin=1.6)        # the arch is no wider than the house less `margin`
WALK_PARAPET = dict(h=0.7, thick=0.22, coping=0.15)

# the boat sheds (spec.SHEDS): x0, x1, the y of the front-centre; their depth and the roof every one of them has (spec.SHEDROOF_Z), the second street
SHEDS = dict(shed1=dict(x0=23.0, x1=28.0, front_y=-20.036), shed2=dict(x0=28.4, x1=33.4, front_y=-20.686), shed3=dict(x0=33.8, x1=38.6, front_y=-21.523))
SHED_D, SHEDROOF_Z = 7.0, 5.3
# the net loft on the roof of the first shed (spec.LOFT, roofs.loft: the collider), in the shed's frame: u along its front, v in from it
LOFT = dict(u0=-1.8, u1=1.8, v0=3.6, v1=6.8, wall=2.8, door=(-0.6, 0.6), door_h=2.2, thick=0.3, eave=0.3, pitch=40.0,
            bench=(-1.5, -1.12, 4.1, 5.8, 0.45), basket=(0.92, 1.48, 5.92, 6.48, 0.5))

# the houses on arches over the lanes from the quay (lots.arches, DESIGN 6.12): o the front-centre, t along the row, the gap between the two houses, the
# springing of the arch and the top, the eaves of the houses west and east of it, how far the block goes past the gap west and east (a pier over a house lower
# than the crown)
ARCHES = dict(passage_w=dict(o=(-8.111, -20.571), t=(0.992, 0.129), gap=3.068, spring=6.110, top=9.5, eaves=(12.699, 7.3), sides=(0.2, 0.4)),
              seastair=dict(o=(15.102, -19.365), t=(1.0, -0.03), gap=5.808, spring=8.05, top=11.654, eaves=(11.0, 7.2), sides=(0.2, 0.4)),
              eaststair=dict(o=(41.323, -22.523), t=(0.978, -0.207), gap=5.641, spring=5.713, top=9.234, eaves=(5.3, 7.8), sides=(0.4, 0.4)))
ARCH_DEPTH, ARCH_OVERLAP, ARCH_ZBOT = 2.0, 0.2, 0.7          # spec.PROCIDA lane_arch: how far back from the front, into the houses each side; its foot

# the props of the quay (harbour.py: a bollard every 6.5 m from x -20 to 44, 0.7 m in from the face; spec.QUAY_LAMPS: at these x, so far in,
# the lantern 2.9 m up); the face is y = -26 - 0.0035 (x - 11)^2 (terrain.quay_face)
BOLLARDS = (-20.0, -13.5, -7.0, -0.5, 6.0, 12.5, 19.0, 25.5, 32.0, 38.5)
BOLLARD_IN = 0.7
LAMPS = {-18.0: 2.2, -7.0: 2.2, 4.0: 3.0, 16.4: 2.2, 24.0: 2.2, 33.0: 2.2}
LAMP_H = 2.9

# the rail of passage_w, the stair under its arch to the lower lane: the stair's heights at the foot and the top (its line is spec.PASSAGE_W), the width between the houses, the posts' distance; `rail`: the share of the run it goes up, into the end of the wall that holds the lane
PASSAGE = dict(z0=1.00, z1=6.985, width=2.8, post=0.62, rail=0.78)


def quay_face(x):
    return -26.0 - 0.0035 * (x - 11.0) ** 2
