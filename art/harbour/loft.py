"""The net loft (DESIGN 7.12; spec.LOFT, parts/roofs.py loft): a small timber hut on the roof of the first boat shed, where the fishermen hang
their nets to dry and mend them, its door toward the roofs of the sheds.

It stands in the shed's frame (second.SHEDS, square to the quay's curve, 5.8 degrees off the island's axes), so it is not a block of island/solids: the
generator keeps its walls, door, roof, the bench and the basket as the collider (roofs.loft) and this script draws it on the same numbers, copied in
plan.LOFT and checked by tools/map/tests/test_art.py. u runs along the shed's front from its middle, v in from it, z over the sea.

A plain volume (DESIGN 6.12): walls of tarred boards and battens, one dark middle value (black tarred timber, never black: 6.2, 6.9), a pitched roof of
boards, the detail at the door (its frame, the leaf, the pole of the fair's nets). Inside, picture-book (the hut's room is the model): the nets on hooks
along the back wall, the mending bench along the west wall, a basket of cork floats in the corner, a coil of rope, a lamp from the tie beam.

A, the fair's evening: the door stands open, the fair's nets hang to dry on a pole across it, the nets inside hang full from their hooks, the lamp is
unlit (nobody works up here tonight). B, twelve years on, the loft cut off since the second shed fell: tar keeps the boards, grey and
sound, a batten or two gone; under its own roof the nets are kept, but the hooks have rusted through and most of the nets lie fallen in a heap on
the floor; the pole is gone, two stubs of its brackets left; the door hangs half open. No lamp: nobody lights a loft nobody reaches.
"""
import math
import random

import kit
import plan
import second

L = plan.LOFT
Z0 = plan.SHEDROOF_Z
Z1 = Z0 + L["wall"]
T = L["thick"]
U0, U1, V0, V1 = L["u0"], L["u1"], L["v0"], L["v1"]
IU0, IU1, IV0, IV1 = U0 + T, U1 - T, V0 + T, V1 - T              # the room inside the walls

TAR = {"A": (0.30, 0.26, 0.23), "B": (0.42, 0.41, 0.38)}         # tarred boards: a dark middle value; B greyed by twelve years of sun, still sound
BATTEN = {"A": (0.24, 0.21, 0.19), "B": (0.36, 0.35, 0.33)}
FLOORBOARD = {"A": (0.60, 0.50, 0.38), "B": (0.48, 0.46, 0.42)}  # raw boards indoors: kept, greyer
ROOF = {"A": (0.46, 0.40, 0.35), "B": (0.44, 0.42, 0.40)}        # the roof's boards and felt: a middle value, never the darkest thing (6.12)
NETS = {"A": (0.34, 0.40, 0.36), "B": (0.30, 0.32, 0.30)}        # the dark green-grey of a tanned cotton net, a step under the boards' value; in B greyer
FLOATS = {"A": (0.82, 0.52, 0.30), "B": (0.64, 0.55, 0.46)}      # cork floats, painted; in B faded
RUST = (0.36, 0.20, 0.12)
LAMP_FRAME = (0.20, 0.19, 0.18)


def materials(M, moment):
    """The loft's own materials of one moment (each name's prefix is its role in the town, tools/map/town/art.py ROLE_OF: boards and
    timber wood, roof, net and float cloth, iron; boards take the occlusion map, kit.MAPPED)."""
    s = moment
    return dict(M, tar=kit.flat("boards_loft_tar_" + s, TAR[s]), batten=kit.flat("timber_loft_batten_" + s, BATTEN[s]),
                floor=kit.flat("boards_loft_floor_" + s, FLOORBOARD[s]), roof=kit.flat("roof_loft_" + s, ROOF[s]),
                net=kit.flat("net_loft_" + s, NETS[s], both=True), float=kit.flat("float_loft_" + s, FLOATS[s]),
                rust=kit.flat("iron_loft_rust", RUST), lamp=kit.flat("iron_loft_lamp", LAMP_FRAME))


def walls(b, Mm, moment, rng):
    """The four walls on their collider, a sill beam under them and posts at the corners, battens over the joints of the boards outside."""
    d0, d1 = L["door"]
    top = Z0 + L["door_h"]
    for u0, u1, v0, v1, z0, z1 in ((U0, U0 + T, V0, V1, Z0, Z1), (U1 - T, U1, V0, V1, Z0, Z1), (U0, U1, V1 - T, V1, Z0, Z1),
                                   (U0, d0, V0, V0 + T, Z0, Z1), (d1, U1, V0, V0 + T, Z0, Z1), (d0, d1, V0, V0 + T, top, Z1)):
        b.box(Mm["tar"], u0, u1, v0, v1, z0, z1)
    b.box(Mm["batten"], U0 - 0.04, U1 + 0.04, V0 - 0.04, V1 + 0.04, Z0, Z0 + 0.14)                     # the sill beam
    for u, v in ((U0, V0), (U1, V0), (U0, V1), (U1, V1)):                                               # the corner posts
        b.box(Mm["batten"], u - 0.07, u + 0.07, v - 0.07, v + 0.07, Z0, Z1 + 0.04)
    gone = {rng.randrange(40) for _ in range(3)} if moment == "B" else set()
    k = 0

    def battens(along, fixed, out, lo, hi, skip=()):
        nonlocal k
        x = lo + 0.24
        while x < hi - 0.12:
            if not any(a - 0.05 < x < c + 0.05 for a, c in skip) and k not in gone:
                if along == "u":
                    b.box(Mm["batten"], x - 0.03, x + 0.03, fixed - out - 0.025, fixed - out, Z0 + 0.14, Z1)
                else:
                    b.box(Mm["batten"], fixed + out, fixed + out + 0.025, x - 0.03, x + 0.03, Z0 + 0.14, Z1)
            k += 1
            x += 0.24
    battens("u", V0, 0.0, U0, U1, skip=((d0 - 0.1, d1 + 0.1),))                                       # south, the door left free
    battens("u", V1, -0.025, U0, U1)                                                                    # north (out is toward +v there)
    battens("v", U1, 0.0, V0, V1)                                                                       # east
    battens("v", U0, -0.025, V0, V1)                                                                    # west


def door(b, Mm, moment):
    """The frame of the door, and its leaf of boards on two straps: standing wide open in A, hanging half open on its straps in B."""
    d0, d1 = L["door"]
    top = Z0 + L["door_h"]
    for u in (d0 - 0.08, d1):
        b.box(Mm["batten"], u, u + 0.08, V0 - 0.05, V0 + T, Z0, top + 0.08)
    b.box(Mm["batten"], d0 - 0.08, d1 + 0.08, V0 - 0.05, V0 + T, top, top + 0.1)
    w = d1 - d0
    turn = math.radians(90 if moment == "A" else 70)                                                    # from shut, about the hinge at d0, outward
    hu, hv = d0, V0 - 0.03
    du, dv = math.cos(turn), -math.sin(turn)
    nu, nv = -dv, du
    for k in range(4):                                                                                  # four boards across the leaf
        a, c = k * w / 4, (k + 1) * w / 4                                                               # boards edge to edge: no light between
        pts = [(hu + du * a, hv + dv * a), (hu + du * c, hv + dv * c)]
        z0, z1 = Z0 + 0.04, top - 0.03
        if moment == "B" and k == 3:
            z1 = Z0 + 1.1                                                                               # its last board broken off short
        p, q = pts
        o = 0.025
        quad = [(p[0], p[1], z0), (q[0], q[1], z0), (q[0], q[1], z1), (p[0], p[1], z1)]
        b.quad(Mm["tar"], quad)
        b.quad(Mm["tar"], [(x + nu * o, y + nv * o, z) for (x, y, z) in reversed(quad)])
    for z in (Z0 + 0.4, top - 0.4):                                                                     # the straps
        p, q = (hu, hv), (hu + du * w * 0.8, hv + dv * w * 0.8)
        b.tube(Mm["iron"] if moment == "A" else Mm["rust"], (p[0], p[1], z), (q[0], q[1], z), 0.018, n=4)


def roof(b, Mm, moment, rng):
    """A pitched roof of felt on boards on its collider (roofs.loft): two slopes of L["pitch"] degrees from eaves over the front and the back to a
    ridge along the front, gables of tarred boards over the two side walls, a board along the ridge; in B a corner of its felt torn up."""
    e = L["eave"]
    u0, u1, v0, v1 = U0 - e, U1 + e, V0 - e, V1 + e
    vm = 0.5 * (V0 + V1)
    slope = math.tan(math.radians(L["pitch"]))
    ridge = Z1 + (vm - v0) * slope
    b.quad(Mm["roof"], [(u0, v0, Z1), (u1, v0, Z1), (u1, vm, ridge), (u0, vm, ridge)])                  # the front slope, facing up and out
    b.quad(Mm["roof"], [(u1, v1, Z1), (u0, v1, Z1), (u0, vm, ridge), (u1, vm, ridge)])                  # the back slope
    b.quad(Mm["batten"], [(u0, vm, ridge - 0.08), (u1, vm, ridge - 0.08), (u1, v0, Z1 - 0.08), (u0, v0, Z1 - 0.08)])     # the boards under
    b.quad(Mm["batten"], [(u1, vm, ridge - 0.08), (u0, vm, ridge - 0.08), (u0, v1, Z1 - 0.08), (u1, v1, Z1 - 0.08)])     # them, seen from inside
    top = Z1 + (vm - V0) * slope
    for u in (U0, U1):                                                                                  # the gables over the side walls, both faces
        pts = [(u, V0, Z1), (u, V1, Z1), (u, vm, top)]
        b.quad(Mm["tar"], pts)
        b.quad(Mm["tar"], list(reversed(pts)))
    b.tube(Mm["batten"], (u0, vm, ridge + 0.03), (u1, vm, ridge + 0.03), 0.06, n=4)                    # the ridge board
    for k in range(1, 6):                                                                               # the rolls where the strips of felt meet
        u = u0 + k * (u1 - u0) / 6
        if moment == "B" and k == 5:
            continue
        b.tube(Mm["roof"], (u, v0, Z1 + 0.015), (u, vm, ridge + 0.015), 0.025, n=5)
        b.tube(Mm["roof"], (u, v1, Z1 + 0.015), (u, vm, ridge + 0.015), 0.025, n=5)
    if moment == "B":                                                                                   # a corner of felt lifted by the wind
        lift = Z1 + 0.9 * slope
        flap = [(u1 - 0.9, v1, Z1 + 0.01), (u1, v1, Z1 + 0.01), (u1 + 0.05, v1 - 0.7, lift + 0.25), (u1 - 0.8, v1 - 0.9, lift + 0.2)]
        b.quad(Mm["roof"], flap)
        b.quad(Mm["roof"], list(reversed(flap)))                                                    # seen from both sides


def hanging_net(b, Mm, u, v, top, length, rng, width=0.42):
    """A net hung from a hook to dry: a cloth gathered at the hook, falling in folds that deepen toward its uneven hem (kit.drape), a few cork floats
    along its head rope."""
    kit.drape(b, Mm["net"], (u - width / 2, v, top), (u + width / 2, v, top), (0.0, -1.0), length * rng.uniform(0.85, 1.0), rng, folds=1.5,
              depth=0.06, fan=0.2)
    for k in range(3):
        b.sphere(Mm["float"], (u - width / 3 + width / 3 * k, v - 0.06, top - 0.05), 0.035)


def room(b, Mm, moment, rng):
    """The floor, the tie beam and the lamp, the nets of the back wall, the bench and the basket on their colliders, a coil of rope; in B the nets
    fallen to the floor."""
    u = IU0
    while u < IU1 - 1e-3:                                                                               # the floor, boards along v
        b.box(Mm["floor"], u + 0.004, min(u + 0.22, IU1) - 0.004, IV0, IV1, Z0, Z0 + 0.025)
        u += 0.22
    vb = 0.5 * (IV0 + IV1)
    b.box(Mm["batten"], IU0, IU1, vb - 0.06, vb + 0.06, Z1 - 0.32, Z1 - 0.2)                            # the tie beam
    if moment == "A":                                                                                   # the lamp on its hook, unlit
        lu, lv, lz = 0.35, vb, Z1 - 0.75
        b.tube(Mm["lamp"], (lu, lv, Z1 - 0.32), (lu, lv, lz + 0.22), 0.008, n=4)
        b.box(Mm["lamp"], lu - 0.08, lu + 0.08, lv - 0.08, lv + 0.08, lz + 0.18, lz + 0.22)
        b.box(Mm["glass"], lu - 0.065, lu + 0.065, lv - 0.065, lv + 0.065, lz, lz + 0.18)
        b.box(Mm["lamp"], lu - 0.08, lu + 0.08, lv - 0.08, lv + 0.08, lz - 0.03, lz)
    hooks = [IU0 + 0.3 + k * 0.62 for k in range(5)]
    hv, hz = IV1 - 0.02, Z0 + 1.9
    for k, hu in enumerate(hooks):                                                                      # the hooks of the back wall
        b.box(Mm["iron"] if moment == "A" else Mm["rust"], hu - 0.02, hu + 0.02, hv - 0.14, hv, hz - 0.02, hz + 0.02)
        b.box(Mm["iron"] if moment == "A" else Mm["rust"], hu - 0.02, hu + 0.02, hv - 0.14, hv - 0.1, hz, hz + 0.07)
        if moment == "A":
            hanging_net(b, Mm, hu, hv - 0.12, hz + 0.02, rng.uniform(1.1, 1.5), rng)
        elif k in (0, 4):                                                                               # two still hold what is left of theirs
            hanging_net(b, Mm, hu, hv - 0.12, hz + 0.02, rng.uniform(0.5, 0.8), rng)
    if moment == "B":
        kit.pile(b, Mm["net"], -0.2, IV1 - 0.45, Z0 + 0.02, 1.05, 0.4, 0.6, rng)                     # fallen along the back wall, under their hooks
        kit.pile(b, Mm["net"], -0.75, 5.3, Z0 + 0.02, 0.32, 0.28, 0.2, rng, n=5)                        # one fold slid toward the door
        for fu, fv in ((-1.3, IV1 - 0.75), (0.75, IV1 - 0.9), (0.2, IV1 - 0.92)):                     # floats rolled off them onto the floor
            b.sphere(Mm["float"], (fu, fv, Z0 + 0.06), 0.04)
    u0, u1, v0, v1, top = L["bench"]                                                                    # the mending bench on its collider
    b.box(Mm["floor"], u0, u1, v0, v1, Z0 + top - 0.05, Z0 + top)
    for pu, pv in ((u0 + 0.03, v0 + 0.05), (u1 - 0.08, v0 + 0.05), (u0 + 0.03, v1 - 0.1), (u1 - 0.08, v1 - 0.1)):
        b.box(Mm["batten"], pu, pu + 0.05, pv, pv + 0.05, Z0, Z0 + top - 0.05)
    if moment == "A":                                                                                   # a net in the mending, the needles on it
        b.box(Mm["net"], u0 + 0.04, u1 - 0.02, v0 + 0.3, v0 + 1.1, Z0 + top, Z0 + top + 0.04)
        for k in range(2):
            b.box(Mm["floor"], u0 + 0.1 + 0.1 * k, u0 + 0.13 + 0.1 * k, v0 + 1.2, v0 + 1.42, Z0 + top, Z0 + top + 0.012)
    u0, u1, v0, v1, top = L["basket"]                                                                   # the basket of floats on its collider
    cu, cv, r = 0.5 * (u0 + u1), 0.5 * (v0 + v1), 0.5 * (u1 - u0)
    for k in range(10):                                                                                 # its staves
        a = 2 * math.pi * k / 10
        p = (cu + r * 0.92 * math.cos(a), cv + r * 0.92 * math.sin(a))
        b.box(Mm["batten"], p[0] - 0.04, p[0] + 0.04, p[1] - 0.04, p[1] + 0.04, Z0, Z0 + top)
    for z in (Z0 + 0.08, Z0 + top - 0.06):
        pts = [(cu + r * math.cos(2 * math.pi * k / 12), cv + r * math.sin(2 * math.pi * k / 12), z) for k in range(13)]
        for a, c in zip(pts, pts[1:]):
            b.tube(Mm["iron"] if moment == "A" else Mm["rust"], a, c, 0.012, n=4)
    for k in range(7 if moment == "A" else 4):                                                         # the floats in it
        a = 2 * math.pi * k / 7
        b.sphere(Mm["float"], (cu + 0.13 * math.cos(a), cv + 0.13 * math.sin(a), Z0 + top - 0.02 + 0.03 * (k % 2)), 0.06)
    cu, cv, cz = IU1 - 0.02, IV0 + 0.6, Z0 + 1.5                                                        # a coil of rope on a peg of the east wall
    b.box(Mm["batten"], cu - 0.1, cu, cv - 0.02, cv + 0.02, cz + 0.2, cz + 0.24)
    pts = [(cu - 0.06, cv + 0.22 * math.cos(2 * math.pi * k / 12), cz + 0.26 * math.sin(2 * math.pi * k / 12)) for k in range(13)]
    for ring in range(3 if moment == "A" else 2):
        for a, c in zip(pts, pts[1:]):
            b.tube(Mm["rope"], (a[0] - 0.035 * ring, a[1], a[2]), (c[0] - 0.035 * ring, c[1], c[2]), 0.028, n=5)


def fair_nets(b, Mm, moment):
    """A: the fair's nets hung to dry on a pole across the door, on two brackets out from the wall. B: the pole gone, the brackets' stubs."""
    pv, pz = V0 - 0.45, Z0 + 2.33
    for u in (-1.0, 1.0):
        if moment == "A":
            b.tube(Mm["batten"], (u, V0, Z0 + 1.9), (u, pv, pz), 0.03, n=5)
        else:
            b.tube(Mm["batten"], (u, V0, Z0 + 1.9), (u, V0 - 0.12, Z0 + 2.0), 0.03, n=5)
    if moment == "A":
        b.tube(Mm["batten"], (-1.1, pv, pz), (1.1, pv, pz), 0.04, n=6)
        rng = random.Random(83)
        for k in range(3):
            hanging_net(b, Mm, -0.25 + 0.55 * k, pv, pz - 0.03, rng.uniform(1.45, 1.6), rng)     # clear of the open leaf at d0


def build(M):
    """Both moments of the loft, in the frame of the first shed."""
    frame = second.SHEDS[0].frame
    for moment in ("A", "B"):
        rng = random.Random(89)
        Mm = materials(M, moment)
        b = kit.Builder(frame)
        walls(b, Mm, moment, rng)
        door(b, Mm, moment)
        roof(b, Mm, moment, rng)
        room(b, Mm, moment, rng)
        fair_nets(b, Mm, moment)
        b.objects("loft_" + moment, smooth=(Mm["net"].name,), moment=moment)
