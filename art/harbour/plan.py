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

# the houses whose flat roof is walked (lots.QUAY_ROW walk, the second street): x0, x1, the y of the front-centre, the roof over the sea, the floors; the
# arch of their ground floor (spec.PROCIDA arch: as wide as the house leaves, its head under the first floor, its doors at its back) and the parapet of a
# walked roof (spec.PROCIDA walk_parapet: on the line of the edge, none on the back, which is the lane)
ROOF_HOUSES = dict(corner=dict(x0=-6.6, x1=-3.3, front_y=-20.19, roof=7.3, storeys=2),
                   sea_roof=dict(x0=18.0, x1=22.6, front_y=-19.603, roof=7.2, storeys=2))
HOUSE_D = 8.5
DOOR_ARCH = dict(width=2.2, depth=1.0, head=0.3, margin=1.6)        # the arch is no wider than the house less `margin`
WALK_PARAPET = dict(h=0.7, thick=0.22, coping=0.12)

# the boat sheds (spec.SHEDS): x0, x1, the y of the front-centre; their depth and the roof every one of them has (spec.SHEDROOF_Z), the second street
SHEDS = dict(shed1=dict(x0=23.0, x1=28.0, front_y=-20.036), shed2=dict(x0=28.4, x1=33.4, front_y=-20.686), shed3=dict(x0=33.8, x1=38.6, front_y=-21.523))
SHED_D, SHEDROOF_Z = 7.0, 5.3

# B: what the storm left of the corner house and the second and third sheds (spec.CORNER, SHED2_FALL, EAST_SHED_RAMP, RUINS; parts/ruins.py), in the frame
# of each (u from its middle, v from its front, z over the sea)
CORNER = dict(floor1=4.3, ledge=1.7)
SHED2_FALL = 1.1
EAST_SHED_RAMP = dict(v0=-3.6, v1=5.0, u0=0.0, u1=2.4)
RUINS = dict(corner=dict(wall=0.4, foot=0.4, ramp=(-2.2, 5.2), side=2.9, stump=(3.8, 3.0), back=0.7),
             shed2=dict(wall=0.3, foot=0.4, back=2.4, west=2.0, front=1.3, heap=1.5),
             shed3=dict(wall=0.4, foot=0.4, west=(3.2, 2.2), inner=(0.8, 1.4)))

# the heap of B across the quay (T1, island/parts/q1.py heap_rows): each row of its solid as (x from, x to, y of its middle, depth, top)
HEAP_ROWS = ((-9.235, -5.166, -27.043, 0.893, 3.751),
             (-9.881, -5.410, -26.267, 0.893, 3.959),
             (-9.449, -5.673, -25.422, 0.893, 3.872),
             (-9.234, -5.660, -24.574, 0.893, 3.899),
             (-9.539, -5.603, -23.757, 0.893, 3.752),
             (-9.253, -5.116, -22.874, 0.893, 3.776),
             (-9.889, -5.725, -22.121, 0.893, 3.932),
             (-9.317, -5.245, -21.220, 0.893, 3.709),
             (-9.586, -5.258, -20.404, 0.893, 3.915))

# the harbour office (spec.OFFICE, island/parts/q1.py office): its walls x0 to x1 and from y0 (the back edge of the quay) `depth` into the hill, `wall` thick,
# the eave `height` over the quay; the ground door (x from, to; its height), the upper door (x from, to; its height) whose sill is the floor of the upper room,
# `sill` over the quay, that floor `slab` thick; the landing in front of it (x from, to; out from the wall; thick); the stair of A (x of its foot, treads, out
# from the wall, tread thickness), the first tread whose stub B keeps and the stub's length, the rail's height, the gate of A at the foot and the treads its
# screen runs along; the hood over the upper door (x from, to; out from the wall; its top at the wall over the sill; pitch); the desk (x from, to; from, to the south
# wall's outer face) and its height; the roof's pitch and overhang; the windows of the south wall (x of the middle, sill over the sea, height), 1.0 wide
OFFICE = dict(x0=-3.0, x1=6.2, y0=-19.6, depth=8.5, wall=0.4, height=8.6, door=(-2.4, -1.0), door_h=2.6, upper=(4.4, 5.6), upper_h=2.4, sill=4.0, slab=0.3,
              landing=(3.9, 6.1), landing_out=1.3, landing_t=0.25, stair_foot=-0.9, stair_n=20, stair_out=1.0, tread_t=0.22, stub_from=9, stub_out=0.25,
              rail_h=1.0, gate_h=2.8, screen=8, hood=(3.6, 6.2), hood_out=1.9, hood_z=2.7, hood_pitch=20.0, desk=(-0.4, 1.2, 1.8, 2.8), desk_h=0.9, pitch=25.0, eave_out=0.3,
              windows=((2.8, 1.9, 1.6), (4.6, 1.9, 1.6), (-1.0, 6.0, 1.4), (2.0, 6.0, 1.4)))

# the houses on arches over the lanes from the quay (lots.arches, DESIGN 6.12): o the front-centre, t along the row, the gap between the two houses, the
# springing of the arch and the top, the eaves of the houses west and east of it, how far the block goes past the gap west and east (a pier over a house lower
# than the crown); `a_only` when it leans on a house that falls in B
ARCHES = dict(passage_w=dict(o=(-8.111, -20.571), t=(0.992, 0.129), gap=3.068, spring=6.891, top=9.5, eaves=(12.699, 7.3), sides=(0.2, 0.4), a_only=True),
              seastair=dict(o=(15.102, -19.365), t=(1.0, -0.03), gap=5.808, spring=8.05, top=11.654, eaves=(11.0, 7.2), sides=(0.2, 0.4), a_only=False),
              eaststair=dict(o=(41.323, -22.523), t=(0.978, -0.207), gap=5.641, spring=5.554, top=9.075, eaves=(5.3, 7.8), sides=(0.4, 0.4), a_only=True))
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
