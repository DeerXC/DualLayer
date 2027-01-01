"""The net loft (DESIGN 7.12; spec.LOFT, parts/roofs.py loft): a small timber hut on the roof of the first boat shed, where the fishermen hang
their nets to dry and mend them, its door toward the roofs of the sheds.

It stands in the shed's frame (second.SHEDS, square to the quay's curve, 5.8 degrees off the island's axes), so it is not a block of island/solids: the
generator keeps its walls, door, roof, the bench and the basket as the collider (roofs.loft) and this script draws it on the same numbers, copied in
plan.LOFT and checked by tools/map/tests/test_art.py. u runs along the shed's front from its middle, v in from it, z over the sea.

A plain volume (DESIGN 6.12): walls of tarred boards and battens, one dark middle value (black tarred timber, never black: 6.2, 6.9), a pitched roof of
boards, the detail at the door (its frame, the leaf, the pole of the fair's nets). Inside, picture-book (the hut's room is the model): the nets on hooks
along the back wall, the mending bench along the west wall, a basket of cork floats in the corner, a coil of rope, a lamp from the tie beam.

The fair's evening: the door stands open, the fair's nets hang to dry on a pole across it, the nets inside hang full from hook to hook, the lamp is
unlit (nobody works up here tonight).
"""
import math

import kit
import plan
import second

L = plan.LOFT
Z0 = plan.SHEDROOF_Z
Z1 = Z0 + L["wall"]
T = L["thick"]
U0, U1, V0, V1 = L["u0"], L["u1"], L["v0"], L["v1"]
IU0, IU1, IV0, IV1 = U0 + T, U1 - T, V0 + T, V1 - T              # the room inside the walls

TAR = (0.47, 0.41, 0.35)                                         # weathered boards: darker, its gable in the shade read as an open hole in the roof
BATTEN = (0.38, 0.33, 0.29)
FLOORBOARD = (0.60, 0.50, 0.38)                                  # raw boards indoors
ROOF = (0.46, 0.40, 0.35)                                        # the roof's boards and felt: a middle value, never the darkest thing (6.12)
NETS = (0.46, 0.56, 0.50)                                        # a tanned cotton net, a step over the boards behind it: thin cords darker than they were not seen
FLOATS = (0.82, 0.52, 0.30)                                      # cork floats, painted
LAMP_FRAME = (0.20, 0.19, 0.18)


def materials(M):
    """The loft's own materials (each name's prefix is its role in the town, tools/map/town/art.py ROLE_OF: boards and
    timber wood, roof, net and float cloth, iron; boards take the occlusion map, kit.MAPPED)."""
    return dict(M, tar=kit.flat("boards_loft_tar_A", TAR), batten=kit.flat("timber_loft_batten_A", BATTEN),
                floor=kit.flat("boards_loft_floor_A", FLOORBOARD), roof=kit.flat("roof_loft_A", ROOF),
                net=kit.flat("net_loft_A", NETS, both=True), float=kit.flat("float_loft_A", FLOATS),
                lamp=kit.flat("iron_loft_lamp", LAMP_FRAME))


def walls(b, Mm):
    """The four walls on their collider, a sill beam under them and posts at the corners, battens over the joints of the boards outside."""
    d0, d1 = L["door"]
    top = Z0 + L["door_h"]
    for u0, u1, v0, v1, z0, z1 in ((U0, U0 + T, V0, V1, Z0, Z1), (U1 - T, U1, V0, V1, Z0, Z1), (U0, U1, V1 - T, V1, Z0, Z1),
                                   (U0, d0, V0, V0 + T, Z0, Z1), (d1, U1, V0, V0 + T, Z0, Z1), (d0, d1, V0, V0 + T, top, Z1)):
        b.box(Mm["tar"], u0, u1, v0, v1, z0, z1)
    b.box(Mm["batten"], U0 - 0.04, U1 + 0.04, V0 - 0.04, V1 + 0.04, Z0, Z0 + 0.14)                     # the sill beam
    for u, v in ((U0, V0), (U1, V0), (U0, V1), (U1, V1)):                                               # the corner posts
        b.box(Mm["batten"], u - 0.07, u + 0.07, v - 0.07, v + 0.07, Z0, Z1 + 0.04)

    def battens(along, fixed, out, lo, hi, skip=()):
        x = lo + 0.24
        while x < hi - 0.12:
            if not any(a - 0.05 < x < c + 0.05 for a, c in skip):
                if along == "u":
                    b.box(Mm["batten"], x - 0.03, x + 0.03, fixed - out - 0.025, fixed - out, Z0 + 0.14, Z1)
                else:
                    b.box(Mm["batten"], fixed + out, fixed + out + 0.025, x - 0.03, x + 0.03, Z0 + 0.14, Z1)
            x += 0.24
    battens("u", V0, 0.0, U0, U1, skip=((d0 - 0.1, d1 + 0.1),))                                       # south, the door left free
    battens("u", V1, -0.025, U0, U1)                                                                    # north (out is toward +v there)
    battens("v", U1, 0.0, V0, V1)                                                                       # east
    battens("v", U0, -0.025, V0, V1)                                                                    # west


def door(b, Mm):
    """The frame of the door, and its leaf of boards on two straps, folded back on the wall: square to it the leaf stood
    before the camera of whoever stands at the edge of the roof."""
    d0, d1 = L["door"]
    top = Z0 + L["door_h"]
    for u in (d0 - 0.08, d1):
        b.box(Mm["batten"], u, u + 0.08, V0 - 0.05, V0 + T, Z0, top + 0.08)
    b.box(Mm["batten"], d0 - 0.08, d1 + 0.08, V0 - 0.05, V0 + T, top, top + 0.1)
    w = d1 - d0
    turn = math.radians(176)                                                                             # from shut, about the hinge at d0, outward
    hu, hv = d0, V0 - 0.03
    du, dv = math.cos(turn), -math.sin(turn)
    nu, nv = -dv, du
    for k in range(4):                                                                                  # four boards across the leaf
        a, c = k * w / 4, (k + 1) * w / 4                                                               # boards edge to edge: no light between
        pts = [(hu + du * a, hv + dv * a), (hu + du * c, hv + dv * c)]
        z0, z1 = Z0 + 0.04, top - 0.03
        p, q = pts
        o = 0.025
        quad = [(p[0], p[1], z0), (q[0], q[1], z0), (q[0], q[1], z1), (p[0], p[1], z1)]
        b.quad(Mm["tar"], quad)
        b.quad(Mm["tar"], [(x + nu * o, y + nv * o, z) for (x, y, z) in reversed(quad)])
    for z in (Z0 + 0.4, top - 0.4):                                                                     # the straps
        p, q = (hu, hv), (hu + du * w * 0.8, hv + dv * w * 0.8)
        b.tube(Mm["iron"], (p[0], p[1], z), (q[0], q[1], z), 0.018, n=4)


def roof(b, Mm):
    """A pitched roof of felt on boards on its collider (roofs.loft): two slopes of L["pitch"] degrees from eaves over the front and the back to a
    ridge along the front, gables of tarred boards over the two side walls, a board along the ridge."""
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
    for u, out in ((U0, -1), (U1, 1)):                                                                  # the gables over the side walls: two faces a board apart,
        for w, way in ((u, out), (u - 0.05 * out, -out)):                                               # as two in one place took the light of the inner one
            pts = [(w, V0, Z1), (w, V1, Z1), (w, vm, top)]
            b.quad(Mm["tar"], pts if way > 0 else pts[::-1])
        for k in range(1, 6):                                                                           # the battens over the joints of the boards
            v = V0 + k * (V1 - V0) / 6
            b.box(Mm["batten"], min(u, u + 0.03 * out), max(u, u + 0.03 * out), v - 0.03, v + 0.03, Z1, Z1 + (vm - V0 - abs(v - vm)) * slope - 0.02)
    b.tube(Mm["batten"], (u0, vm, ridge + 0.03), (u1, vm, ridge + 0.03), 0.06, n=4)                    # the ridge board
    for k in range(1, 6):                                                                               # the rolls where the strips of felt meet
        u = u0 + k * (u1 - u0) / 6
        b.tube(Mm["roof"], (u, v0, Z1 + 0.015), (u, vm, ridge + 0.015), 0.025, n=5)
        b.tube(Mm["roof"], (u, v1, Z1 + 0.015), (u, vm, ridge + 0.015), 0.025, n=5)


def hung_net(b, Mm, hooks, v, top, long, sag, folds, deep):
    """A net hung to dry from hook to hook (`hooks`: their u, the head `top` high): it sags between them, its head gathered to a roll with cork floats on it, and falls `long` metres in folds."""
    u0, u1 = hooks[0], hooks[-1]

    def head(s):
        u = u0 + (u1 - u0) * s
        k = max(i for i, h in enumerate(hooks) if h <= u + 1e-9)
        f = 0.0 if k + 1 == len(hooks) else (u - hooks[k]) / (hooks[k + 1] - hooks[k])
        return u, top - sag * 4.0 * f * (1.0 - f)

    def at(s, t):
        u, z = head(s)
        fall = long * (0.86 + 0.14 * math.sin(7.3 * s + 1.0) * math.sin(17.0 * s))
        return (u, v - 0.02 - deep * (0.3 + 0.7 * t) * (1.0 + math.sin(2.0 * math.pi * folds * s + 1.5 * t)), z - fall * t)
    kit.net(b, Mm["net"], at, u1 - u0 + 0.3 * folds * deep, long)
    n = max(4, int((u1 - u0) / 0.09))
    roll = [(head(k / n)[0], v - 0.035, head(k / n)[1]) for k in range(n + 1)]
    for k, (a, c) in enumerate(zip(roll, roll[1:])):
        b.tube(Mm["net"], a, c, 0.030 + 0.008 * (k % 2), n=6, r2=0.038 - 0.008 * (k % 2))
        if k % 3 == 1:
            b.sphere(Mm["float"], (a[0], a[1] - 0.045, a[2] - 0.02), 0.032, subdiv=2)


def room(b, Mm):
    """The floor, the tie beam and the lamp, the nets of the back wall, the bench and the basket on their colliders, a coil of rope."""
    u = IU0
    while u < IU1 - 1e-3:                                                                               # the floor, boards along v
        b.box(Mm["floor"], u + 0.004, min(u + 0.22, IU1) - 0.004, IV0, IV1, Z0, Z0 + 0.025)
        u += 0.22
    vb = 0.5 * (IV0 + IV1)
    b.box(Mm["batten"], IU0, IU1, vb - 0.06, vb + 0.06, Z1 - 0.32, Z1 - 0.2)                            # the tie beam
    lu, lv, lz = 0.35, vb, Z1 - 0.75                                                                    # the lamp on its hook, unlit
    b.tube(Mm["lamp"], (lu, lv, Z1 - 0.32), (lu, lv, lz + 0.22), 0.008, n=4)
    b.box(Mm["lamp"], lu - 0.08, lu + 0.08, lv - 0.08, lv + 0.08, lz + 0.18, lz + 0.22)
    b.box(Mm["glass"], lu - 0.065, lu + 0.065, lv - 0.065, lv + 0.065, lz, lz + 0.18)
    b.box(Mm["lamp"], lu - 0.08, lu + 0.08, lv - 0.08, lv + 0.08, lz - 0.03, lz)
    hooks = [IU0 + 0.3 + k * 0.62 for k in range(5)]
    hv, hz = IV1 - 0.02, Z0 + 1.9
    for k, hu in enumerate(hooks):                                                                      # the hooks of the back wall
        b.box(Mm["iron"], hu - 0.02, hu + 0.02, hv - 0.14, hv, hz - 0.02, hz + 0.02)
        b.box(Mm["iron"], hu - 0.02, hu + 0.02, hv - 0.14, hv - 0.1, hz, hz + 0.07)
    hung_net(b, Mm, hooks, hv - 0.12, hz + 0.02, 1.35, 0.20, 4.5, 0.05)                                 # one long net over all of them
    u0, u1, v0, v1, top = L["bench"]                                                                    # the mending bench on its collider
    b.box(Mm["floor"], u0, u1, v0, v1, Z0 + top - 0.05, Z0 + top)
    for pu, pv in ((u0 + 0.03, v0 + 0.05), (u1 - 0.08, v0 + 0.05), (u0 + 0.03, v1 - 0.1), (u1 - 0.08, v1 - 0.1)):
        b.box(Mm["batten"], pu, pu + 0.05, pv, pv + 0.05, Z0, Z0 + top - 0.05)
    wide, over = u1 - u0 - 0.06, 0.34                                                                   # a net in the mending: over the bench and down its front, the needles beside it

    def lies(s, t):
        go, bulge = t * (wide + over), 0.03 * abs(math.sin(9.0 * s + 5.0 * t))
        return (u0 + 0.06 + go, v0 + 0.25 + 0.9 * s, Z0 + top + 0.015 + bulge) if go < wide else (u1 + 0.02 + bulge, v0 + 0.25 + 0.9 * s, Z0 + top + 0.015 - (go - wide))
    kit.net(b, Mm["net"], lies, 0.9, wide + over, mesh=0.06)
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
            b.tube(Mm["iron"], a, c, 0.012, n=4)
    for k in range(7):                                                                                  # the floats in it
        a = 2 * math.pi * k / 7
        b.sphere(Mm["float"], (cu + 0.13 * math.cos(a), cv + 0.13 * math.sin(a), Z0 + top - 0.02 + 0.03 * (k % 2)), 0.06)
    cu, cv, cz = IU1 - 0.02, IV0 + 0.6, Z0 + 1.5                                                        # a coil of rope on a peg of the east wall
    b.box(Mm["batten"], cu - 0.1, cu, cv - 0.02, cv + 0.02, cz + 0.2, cz + 0.24)
    pts = [(cu - 0.06, cv + 0.22 * math.cos(2 * math.pi * k / 12), cz + 0.26 * math.sin(2 * math.pi * k / 12)) for k in range(13)]
    for ring in range(3):
        for a, c in zip(pts, pts[1:]):
            b.tube(Mm["rope"], (a[0] - 0.035 * ring, a[1], a[2]), (c[0] - 0.035 * ring, c[1], c[2]), 0.028, n=5)


def fair_nets(b, Mm):
    """The fair's nets on a pole across the door, on two brackets out from the wall, pushed together at its east end: over the whole door they hung before the
    camera of whoever stands at the edge of the roof."""
    pv, pz = V0 - 0.45, Z0 + 2.33
    for u in (-0.64, 1.0):                                                                             # clear of the leaf on the wall
        b.tube(Mm["batten"], (u, V0, Z0 + 1.9), (u, pv, pz), 0.03, n=5)
    b.tube(Mm["batten"], (-0.74, pv, pz), (1.1, pv, pz), 0.04, n=6)
    hung_net(b, Mm, (0.66, 1.06), pv + 0.02, pz - 0.03, 1.5, 0.03, 1.0, 0.04)


def build(M):
    """The loft, in the frame of the first shed."""
    frame = second.SHEDS[0].frame
    Mm = materials(M)
    b = kit.Builder(frame)
    walls(b, Mm)
    door(b, Mm)
    roof(b, Mm)
    room(b, Mm)
    fair_nets(b, Mm)
    b.objects("loft_A", smooth=(Mm["net"].name,))
