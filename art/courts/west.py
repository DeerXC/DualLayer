"""The houses of the west court (look.py): aji and buri, two fishermen. White and ochre: a white house with bands of ochre, an ochre house with bands of white.

    aji     the low one: a broad gable to the court whose south slope runs on down over a lower room. A hole as wide as a boat for the nets, one of them hung from its beam
            half mended, the store's blue doors behind it; the door of the house beside it
    buri    the high one, its narrow gable to the sun: under the gable an open loft where the fish hang to dry, a hoist over it, a basin with lemons and a seat at the ground,
            a low smokehouse toward the lane

Numbers of a house stand in its own function. Heights in metres over the floor of the court.
"""
import math

import bpy
from mathutils import Matrix, Vector

import kit
from parts import RUBBLE, House, Opening, beam, bench, chimney, door, flags, foot, frame, gabled, lamp, leaf, lit_panes, plate, slope, walls, window

TILE = (0.70, 0.41, 0.30)
WHITE, OCHRE = (0.965, 0.925, 0.847), (0.91, 0.79, 0.53)                # the two walls; the white is warm, for its front lies in blue shade from noon on
BAND = (0.91, 0.66, 0.29)                                               # the ochre of a band on the white wall, a step stronger than a whole wall of it
BLUE, UMBER = (0.21, 0.42, 0.56), (0.50, 0.34, 0.23)
LEAF = dict(aji=(0.43, 0.68, 0.80), buri=(0.74, 0.52, 0.34))             # the leaves of the doors, much lighter than the joinery: they lie deep and stay blue and brown in the evening
LOOK = dict(aji=(WHITE, BLUE, BAND), buri=(OCHRE, UMBER, WHITE))        # wall, joinery, bands


# ---------------------------------------------------------------------------------------------------- roofs
def low_room(h, side, wall, end, v0, v1, high, low, openings, foot_z, over=0.30, verge=0.22):
    """A lower room beside a house, its roof of one slope of whole round tiles: from `high` at the u `wall` (over the house's own `side`, or under its eave) down to the eave `low`, `over` past its outer wall at the u `end`; its walls
    go down to `foot_z`."""
    s = 1 if end > wall else -1
    edge = end + s * over
    tilt = math.atan2(high - low, abs(edge - wall))
    cut = Matrix.Translation((edge, 0, low + 0.03)) @ Matrix.Rotation(s * tilt, 4, "Y") @ Matrix.Translation((0, 0, 5)) @ Matrix.Diagonal((20, 40, 10, 1))
    walls(h, openings, (min(side, end), max(side, end), v0, v1, foot_z, high + 0.3), more=[(cut, 0.0)])
    a, c = (v0 - verge, v1 + verge)[::s]
    b, line = h.on("house"), [(edge, a, low), (edge, c, low), (wall, c, high), (wall, a, high)]
    slope(b, h.M, *line, full=True)


# ---------------------------------------------------------------------------------------------------- the nets and the fish
def net(b, mat, at, cell, r=0.009, part=(0.0, 1.0, 0.0, 1.0), wide=2.2, high=2.0, steps=12):
    """A net of diamonds on the sheet at(s, t), s across and t down (0 .. 1): cords along both diagonals, `cell` metres apart on a sheet `wide` by `high`; `part`: (s0, s1, t0, t1) of it."""
    s0, s1, t0, t1 = part
    w, tall = (s1 - s0) * wide, (t1 - t0) * high
    for lean in (1, -1):
        for k in range(1, int((w + tall) / cell) + 1):
            x = k * cell                                                # where the cord crosses the top, or the side past it
            y0, y1 = max(0.0, x - w), min(tall, x)
            if y1 - y0 < 0.02:
                continue
            m = max(2, round(steps * (y1 - y0) / tall))
            pts = []
            for i in range(m + 1):
                y = y0 + (y1 - y0) * i / m
                s = (x - y) / w
                pts.append(Vector(at(s0 + (s1 - s0) * (s if lean > 0 else 1.0 - s), t0 + (t1 - t0) * y / tall)))
            for p, q in zip(pts, pts[1:]):
                b.tube(mat, p, q, r, n=3)


def cord(b, mat, at, start, end, r, steps=16):
    """A cord on the sheet at(s, t) from `start` to `end`, each (s, t)."""
    pts = [Vector(at(start[0] + (end[0] - start[0]) * k / steps, start[1] + (end[1] - start[1]) * k / steps)) for k in range(steps + 1)]
    for p, q in zip(pts, pts[1:]):
        b.tube(mat, p, q, r, n=5)


def fish(b, mats, u, v, top, long, turn=0.0, lean=0.0):
    """A yellowtail hung by its tail, its side to the front (-v). `mats`: back, belly, stripe and fins, eye; `turn` about its string, `lean` sideways."""
    back, belly, stripe, eye = mats
    m = Matrix.Translation((u, v, top)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(lean, 4, "Y")
    side = [(0.13, 0.030), (0.22, 0.075), (0.38, 0.125), (0.58, 0.150), (0.76, 0.130), (0.90, 0.080), (1.0, 0.012)]          # (down from the tail, half the height), parts of its length

    def sheet(mat, pts, thick):
        """A flat piece over the points (across, down), as parts of the length."""
        ring = [(x * long, -d * long) for x, d in pts]
        if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(ring, ring[1:] + ring[:1])) < 0:
            ring = ring[::-1]
        b.quad(mat, [m @ Vector((x, -thick, z)) for x, z in ring])
        b.quad(mat, [m @ Vector((x, thick, z)) for x, z in ring[::-1]])
        for p, q in zip(ring, ring[1:] + ring[:1]):
            b.quad(mat, [m @ Vector((q[0], -thick, q[1])), m @ Vector((p[0], -thick, p[1])), m @ Vector((p[0], thick, p[1])), m @ Vector((q[0], thick, q[1]))])
    sheet(belly, [(-w, d) for d, w in side] + [(w, d) for d, w in side[::-1]], 0.030)
    sheet(back, [(w * 0.10, d) for d, w in side] + [(w * 1.01, d) for d, w in side[::-1]], 0.036)
    sheet(stripe, [(w * 0.02, d) for d, w in side[:-1]] + [(w * 0.24 + 0.004, d) for d, w in side[-2::-1]], 0.040)
    sheet(stripe, [(-0.03, 0.15), (-0.14, 0.0), (-0.11, -0.03), (0.0, 0.07), (0.11, -0.03), (0.14, 0.0), (0.03, 0.15)], 0.014)
    sheet(back, [(0.14, 0.50), (0.20, 0.44), (0.10, 0.26)], 0.012)
    sheet(belly, [(-0.13, 0.48), (-0.18, 0.42), (-0.10, 0.28)], 0.012)
    for s in (-1, 1):
        b.sphere(eye, m @ Vector((0.028 * long, s * 0.040, -0.90 * long)), 0.022)


def split_fish(b, skin, meat, bone, u, v, top, long):
    """A fish cut open and spread flat to dry, hung by its tail, with the stick that spreads it."""
    side = [(0.10, 0.03), (0.22, 0.13), (0.45, 0.22), (0.70, 0.23), (0.88, 0.16), (1.0, 0.05)]
    for mat, k, v0, v1 in ((skin, 1.0, 0.0, 0.03), (meat, 0.84, -0.012, 0.0)):
        plate(b, mat, [(u - w * k * long, top - d * long) for d, w in side] + [(u + w * k * long, top - d * long) for d, w in side[::-1]], v + v0, v + v1)
    plate(b, skin, [(u - 0.03, top - 0.13 * long), (u - 0.09, top), (u + 0.09, top), (u + 0.03, top - 0.13 * long)], v, v + 0.03)
    b.box(bone, u - 0.012, u + 0.012, v - 0.022, v - 0.01, top - 0.92 * long, top - 0.14 * long)
    b.box(bone, u - 0.17 * long, u + 0.17 * long, v - 0.03, v - 0.012, top - 0.56 * long, top - 0.53 * long)


# ---------------------------------------------------------------------------------------------------- what both houses have
def clear(h):
    """What is thin or hung (bands, shutters, rails, nets, fish, iron) hides no sky in the bake of the shade: the wall round it was drawn with a dark halo. The bake sees the shader,
    the game only the colour kept beside it (kit.flat)."""
    thin = ("stone_light", "trim", "casing", "paint", "geranium", "iron", "pot_band", "net", "rope", "lamp_glass", "crate", "bench")
    for m in {*h.M.values(), *(m for m in bpy.data.materials if m.name.split(".")[0].endswith("_" + h.tag))}:
        if m.name.startswith(thin):
            nodes = m.node_tree.nodes
            out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
            m.node_tree.links.new(nodes.new("ShaderNodeBsdfTransparent").outputs[0], out.inputs["Surface"])


def boat_door(h, o):
    """The door of buri in its round arch: two leaves of broad boards on iron straps as a boat shed has them, a ring for a handle, one broad step."""
    door(h, o, style="plank", surround="tone")
    b, v = h.on(o.face, o.out), o.depth - 0.10
    b.box(h.M["door"], o.u - 0.035, o.u + 0.035, v - 0.045, v, o.z, o.spring)                 # the bead over the joint of the two leaves
    b.box(h.M["step"], o.u - o.w / 2 - 0.4, o.u + o.w / 2 + 0.4, -0.40, 0.03, -0.2, o.z + 0.01)
    ring = [(o.u + 0.12 + 0.05 * math.sin(t), v - 0.05, o.z + 1.0 - 0.05 * math.cos(t)) for t in (2 * math.pi * k / 10 for k in range(11))]
    for p, q in zip(ring, ring[1:]):
        b.tube(h.M["brass"], p, q, 0.011, n=5)


def lantern(h, b, u, v, z, top):
    """A lantern hung in a room from the ceiling at `top`, its glass from z up."""
    M = h.M
    b.tube(M["lamp"], (u, v, z), (u, v, z + 0.20), 0.08, n=8, r2=0.10)
    b.tube(M["iron"], (u, v, z + 0.20), (u, v, z + 0.30), 0.15, n=8, r2=0.03)
    b.tube(M["iron"], (u, v, z + 0.30), (u, v, top), 0.012, n=4)


def boat_lamp(h, face, u, z):
    """A round lamp off a boat on a straight arm: a ball of glass between two iron hoops, under a flat cap."""
    b, M, v = h.on(face), h.M, -0.24
    b.tube(M["iron"], (u, 0.0, z + 0.22), (u, v - 0.03, z + 0.22), 0.018, n=6)
    b.tube(M["iron"], (u, -0.02, z + 0.22), (u, 0.0, z + 0.22), 0.07, n=10)
    b.tube(M["iron"], (u, v, z + 0.12), (u, v, z + 0.17), 0.14, n=12, r2=0.06)
    b.sphere(M["lamp"], (u, v, z), 0.115, subdiv=2)
    b.tube(M["iron"], (u, v, z - 0.012), (u, v, z + 0.012), 0.124, n=14)
    b.tube(M["iron"], (u, v, z - 0.13), (u, v, z - 0.09), 0.07, n=10)


# ---------------------------------------------------------------------------------------------------- the two houses
def aji(h):
    M, over = h.M, h.over
    boat = Opening("front", "boat", -0.92, 0.0, 2.44, 2.46, depth=1.25)
    entrance = Opening("front", "door", 1.60, 0.14, 1.0, 2.25, depth=0.30)
    attic = Opening("front", "window", 0.12, 3.62, 0.72, 0.98, depth=0.28)
    north = Opening("end1", "window", 0.3, 1.1, 0.8, 1.2, depth=0.28)
    back = Opening("back", "window", 0.0, 3.5, 0.7, 0.9, depth=0.28)
    rect, verge = (h.u0, h.u1, 0.0, h.d), 0.42
    gabled(h, rect, h.eave, h.pitch, over, False, [boat, entrance, attic, north, back], verge=verge)
    # the lower room: the south slope runs on over it
    long, v0, v1, start = 1.75, 0.95, 4.35, h.u0 - over + 0.12
    end, high = h.u0 - long, h.eave - 0.02
    small = Opening("front", "window", h.u0 - 0.88, 1.15, 0.55, 0.7, depth=0.26, out=-v0)
    sea = Opening("end0", "window", -0.15, 0.95, 0.85, 1.15, depth=0.28, out=long)
    low_room(h, h.u0 + 0.05, start, end, v0, v1, high, high - (start - end + 0.30) * math.tan(math.radians(h.pitch - 4.0)), [small, sea], -6.0)
    h.on("house").box(h.material("rubble_low", RUBBLE), end - 0.10, h.u0, v0 - 0.10, v1 + 0.10, -6.0, -0.05)       # the stone it stands on, down the bank
    window(h, small, panes=(2, 2))
    window(h, sea, shutters="open")
    # the hole for the nets: ochre inside, a beam over it, the blue doors of the store at its back
    b, a, c, z1, deep, inside = h.on("front"), boat.u - boat.w / 2, boat.u + boat.w / 2, boat.h, boat.depth, M["tone"]
    b.box(inside, a, a + 0.012, 0.0, deep, 0.0, z1)
    b.box(inside, c - 0.012, c, 0.0, deep, 0.0, z1)
    b.box(inside, a, c, deep - 0.015, deep, 0.0, z1)
    b.box(M["timber"], a, c, 0.05, deep, z1 - 0.03, z1)
    b.box(M["step"], a, c, -0.06, deep, -0.2, 0.05)
    kit.plank_doors(b, M, h.material("door_store", (0.36, 0.60, 0.73)), a + 0.32, c - 0.32, deep - 0.11, 0.05, 2.2, h.rng, width=0.2)
    M["lit"] = h.material("lamp_glass_store", (0.93, 0.84, 0.62))
    for u in (boat.u - 0.46, boat.u + 0.46):                              # the light of the store through the panes of its doors, behind the net
        b.box(M["frame"], u - 0.35, u + 0.35, deep - 0.150, deep - 0.115, 1.40, 2.14)
        lit_panes(b, M, u, 1.44, 0.62, 0.66, deep - 0.185, (2, 2))
    for u in (a - 0.17, c):
        b.box(M["tone"], u, u + 0.17, -0.02, 0.0, 0.0, z1)
    b.box(M["timber"], a - 0.24, c + 0.24, -0.07, 0.2, z1 - 0.02, z1 + 0.28)
    for k in range(4):
        u = a + 0.3 + k * (boat.w - 0.6) / 3
        b.box(M["timber"], u - 0.06, u + 0.06, 0.2, deep, z1 - 0.15, z1 - 0.03)
    # the sign: a net hung from the beam, drawn to one side; what is mended has a new cord
    twine, new = h.material("net_twine", (0.93, 0.83, 0.62)), h.material("geranium_cord", (0.90, 0.36, 0.26))

    def sheet(s, t):
        across = s * (1.0 - 0.42 * t ** 1.4)
        return (a + 0.08 + across * (boat.w - 0.16), 0.24 + 0.07 * math.sin(s * 15.0) * (0.35 + 0.65 * t) + 0.10 * t * s,
                2.32 - 0.07 * math.sin(math.pi * ((s * 4.0) % 1.0)) * (1.0 - t) - t * (2.02 - 0.55 * s * s))
    net(b, twine, sheet, 0.125)
    net(b, new, sheet, 0.125, r=0.013, part=(0.60, 0.90, 0.50, 0.80))
    cord(b, M["rope"], sheet, (0, 0), (0.999, 0), 0.018)
    cord(b, M["rope"], sheet, (1, 0), (1, 1), 0.014)
    cord(b, M["rope"], sheet, (0, 0), (0, 1), 0.014)
    cord(b, M["rope"], sheet, (0, 1), (1, 1), 0.022)
    for k in range(9):                                                    # the corks along its top
        u, v, z = sheet((k + 0.5) / 9, 0.0)
        b.tube(M["float"], (u - 0.055, v, z), (u + 0.055, v, z), 0.052, n=8)
    # the trace: a stool, the ball of new cord on it, its end going to the net
    su, sv = 0.02, 0.42
    b.tube(M["bench"], (su, sv, 0.44), (su, sv, 0.49), 0.19, n=12)
    for k in range(3):
        t = 0.5 + k * 2.0 * math.pi / 3
        b.tube(M["bench"], (su + 0.17 * math.cos(t), sv + 0.17 * math.sin(t), 0.05), (su + 0.09 * math.cos(t), sv + 0.09 * math.sin(t), 0.45), 0.022, n=5)
    b.sphere(new, (su + 0.04, sv - 0.02, 0.57), 0.085, subdiv=2)
    p, q = Vector((su, sv - 0.05, 0.55)), Vector(sheet(0.88, 0.79))
    slack = [p.lerp(q, k / 8) - Vector((0, 0, 0.13 * math.sin(math.pi * k / 8))) for k in range(9)]
    for p, q in zip(slack, slack[1:]):
        b.tube(new, p, q, 0.010, n=4)
    lantern(h, b, 0.0, 0.62, 1.88, z1 - 0.03)
    # the door: a slab of stone on two corbels over it
    leaf(h, entrance, light=0.30)
    frame(h, entrance, "tone", 0.17, 0.045)                               # its band of ochre, over the stone
    slab = 2.66
    b.box(M["stone"], entrance.u - 0.82, entrance.u + 0.82, -0.55, 0.0, slab, slab + 0.09)
    for u in (entrance.u - 0.60, entrance.u + 0.60):
        for out, drop in ((0.36, 0.10), (0.22, 0.21)):
            b.box(M["stone"], u - 0.07, u + 0.07, -out, 0.0, slab - drop, slab)
    lamp(h, "front", 0.70, 1.98)
    for o in (attic, north):
        window(h, o, shutters="open")
    window(h, back)
    chimney(h, h.chimney["u"], h.chimney["v"], h.chimney["side"], h.chimney["top"], cap="house")
    foot(h, "front", h.u0, h.u1, [(a - 0.17, c + 0.17), (entrance.u - 0.70, entrance.u + 0.70)])
    foot(h, "end1", -h.d / 2, h.d / 2)
    foot(h, "front", end, h.u0, base=-v0)
    flags(h, h.u0, h.u1, 0.95)


def buri(h):
    M, over = h.M, h.over
    entrance = Opening("front", "door", -1.42, 0.14, 1.05, 2.42, arch=True, depth=0.42)
    low = Opening("front", "window", 1.56, 1.12, 0.72, 1.25, depth=0.30)
    loft = Opening("front", "loft", 0.10, 4.42, 3.35, 2.25, depth=1.35)
    sides = [Opening("end0", "window", 0.1, 3.7, 0.8, 1.25, depth=0.28), Opening("end1", "window", 0.35, 4.1, 0.8, 1.25, depth=0.28), Opening("back", "window", 0.2, 4.6, 0.8, 1.2, depth=0.28)]
    rect, verge = (h.u0, h.u1, 0.0, h.d), 0.44
    top = gabled(h, rect, h.eave, h.pitch, over, False, [entrance, low, loft] + sides, verge=verge)
    b, a, c, z0, z1, deep = h.on("front"), loft.u - loft.w / 2, loft.u + loft.w / 2, loft.z, loft.z + loft.h, loft.depth
    # the loft: a floor and posts of dark timber, a low rail, dark boards inside
    W, inside = M["trim"], h.material("boards_loft", (0.36, 0.25, 0.18))
    b.box(inside, a, a + 0.012, 0.0, deep, z0, z1)
    b.box(inside, c - 0.012, c, 0.0, deep, z0, z1)
    b.box(inside, a, c, deep - 0.015, deep, z0, z1)
    M["lit"] = h.material("lamp_glass_loft", (0.93, 0.84, 0.62))
    b.box(W, loft.u - 0.72, loft.u + 0.72, deep - 0.05, deep, z0, z1 - 0.32)      # a glazed door at its back: its light stands behind the fish in the evening
    lit_panes(b, M, loft.u, z0 + 0.62, 1.24, z1 - z0 - 1.02, deep - 0.09, (4, 2))
    b.box(W, a - 0.16, c + 0.16, -0.12, deep, z0 - 0.14, z0)
    b.box(W, a - 0.20, c + 0.20, -0.08, 0.14, z1, z1 + 0.22)
    for k in range(7):                                                    # the ends of the joists under it
        u = a + 0.05 + k * (loft.w - 0.1) / 6
        b.box(W, u - 0.05, u + 0.05, -0.26, 0.0, z0 - 0.26, z0 - 0.14)
    for u in (a + 0.07, loft.u + 0.62, c - 0.07):
        b.box(W, u - 0.07, u + 0.07, -0.02, 0.12, z0, z1)
    b.box(W, a, c, 0.02, 0.09, z0 + 0.46, z0 + 0.55)
    for k in range(1, 18):
        x = a + k * loft.w / 18
        b.box(W, x - 0.018, x + 0.018, 0.035, 0.07, z0, z0 + 0.47)
    line = z1 - 0.24
    for v in (0.24, 0.80):
        b.tube(W, (a, v, line), (c, v, line), 0.035, n=7)
    # the sign: yellowtails at their stages, two split and spread; a place in the row is empty
    fresh = (h.material("geranium_back", (0.27, 0.42, 0.52)), h.material("geranium_belly", (0.93, 0.92, 0.88)), h.material("geranium_stripe", (0.95, 0.72, 0.16)), M["iron"])
    dry, skin, meat = h.material("geranium_dry", (0.78, 0.52, 0.28)), h.material("geranium_skin", (0.55, 0.42, 0.33)), h.material("geranium_meat", (0.90, 0.63, 0.42))
    for u, long, turn, lean in ((-1.30, 1.08, 0.10, 0.02), (-0.84, 0.94, -0.16, -0.03), (-0.38, 1.12, 0.06, 0.02)):
        fish(b, fresh, u + loft.u, 0.20, line - 0.03, long, turn, lean)
    for u, long in ((0.20, 0.98), (1.24, 0.86)):
        split_fish(b, skin, meat, W, u + loft.u, 0.20, line - 0.03, long)
    for u, long in ((-1.1, 0.8), (-0.6, 0.8), (0.1, 0.75), (1.35, 0.75)):
        fish(b, (dry, meat, dry, M["iron"]), u + loft.u, 0.80, line - 0.03, long, 0.3 * u)
    lantern(h, b, 0.92, 0.55, line - 0.40, z1)
    # the hoist: a beam out of the top of the gable, its wheel, a basket on the way up
    hz, out = top - 0.72, 1.12
    b.box(W, -0.09, 0.09, -out, 0.3, hz, hz + 0.18)
    beam(b, W, (0, -0.05, hz - 0.62), (0, -out + 0.34, hz + 0.02), 0.10, 0.11)
    b.box(W, -0.08, 0.08, -0.09, 0.0, hz - 0.75, hz)
    b.tube(M["iron"], (-0.03, -out + 0.12, hz - 0.13), (0.03, -out + 0.12, hz - 0.13), 0.14, n=14)
    b.tube(M["iron"], (0, -out + 0.12, hz - 0.13), (0, -out + 0.12, hz + 0.02), 0.02, n=5)
    basket(h, b, 0.0, -out + 0.12, 3.12, hz - 0.13, fresh)
    boat_door(h, entrance)
    boat_lamp(h, "front", -0.42, 2.10)
    # the basin where hands are washed of the smell: a trough, a spout, half a lemon; then the seat
    u, r = 0.18, 0.42
    trough, dark = h.material("rubble_trough", (0.74, 0.68, 0.58)), h.material("stone_joint", (0.52, 0.47, 0.41))
    b.box(dark, u - r + 0.05, u + r - 0.05, -0.48, 0.0, -0.2, 0.63)
    for z0, z1, cuts in ((-0.2, 0.30, (-1.0, -0.28, 0.42, 1.0)), (0.32, 0.63, (-1.0, 0.10, 1.0))):         # two courses of stones
        for k, (c0, c1) in enumerate(zip(cuts, cuts[1:])):
            b.box(trough, u + c0 * (r - 0.03) + 0.008, u + c1 * (r - 0.03) - 0.008, -0.50 - 0.012 * (k % 2), 0.0, z0, z1)
    for q in ((u - r, u + r, -0.54, -0.44), (u - r, u + r, -0.06, 0.0), (u - r, u - r + 0.1, -0.44, -0.06), (u + r - 0.1, u + r, -0.44, -0.06)):
        b.box(M["stone"], *q, 0.62, 0.80)
    b.box(M["glass"], u - r + 0.1, u + r - 0.1, -0.44, -0.06, 0.70, 0.73)
    plate(b, M["tone"], [(u - r, 0.80), (u + r, 0.80)] + [(u + r * math.cos(math.pi * k / 12), 1.22 + 0.36 * math.sin(math.pi * k / 12)) for k in range(13)], -0.05, 0.0)
    b.tube(M["iron"], (u, -0.04, 1.14), (u, -0.22, 1.12), 0.022, n=6)
    b.tube(M["iron"], (u, -0.22, 1.13), (u, -0.23, 1.06), 0.020, n=6)
    lemon, pale = h.material("geranium_lemon", (0.97, 0.80, 0.16)), h.material("geranium_lemon_cut", (0.98, 0.93, 0.68))
    b.tube(lemon, (u + 0.37, -0.30, 0.80), (u + 0.37, -0.30, 0.845), 0.028, n=9, r2=0.046)
    b.tube(pale, (u + 0.37, -0.30, 0.845), (u + 0.37, -0.30, 0.850), 0.040, n=9)
    bench(h, "front", 1.62, 1.50, kind="wash")
    lemon_tree(h, b, -2.98, 0.05, lemon)
    for o in [low] + sides:
        window(h, o, shutters="open")
    b.box(M["lit"], low.u - low.w / 2 + 0.02, low.u + low.w / 2 - 0.02, low.depth - 0.052, low.depth - 0.050, low.z + 0.02, low.z + low.h - 0.02)      # the kitchen is lit: the one warm window at the ground
    # the smokehouse toward the lane
    back = 1.35
    vent = Opening("front", "vent", h.u1 + 0.78, 1.25, 0.55, 0.45, depth=0.2, out=-back)
    low_room(h, h.u1 - 0.05, h.u1 - 0.05, h.u1 + 1.55, back, h.d, 3.55, 2.32, [vent], h.foot - 0.6)
    s = h.on("front", -back)
    for k in range(5):
        s.cube(W, Matrix.Translation((vent.u, 0.10, vent.z + 0.05 + k * 0.09)) @ Matrix.Rotation(math.radians(-35), 4, "X"), (vent.w, 0.09, 0.02))
    foot(h, "front", h.u0, h.u1, [(entrance.u - 0.75, entrance.u + 0.75), (u - r, u + r), (0.87, 2.37)])
    foot(h, "end0", -h.d / 2, h.d / 2)
    foot(h, "front", h.u1, h.u1 + 1.55, base=-back)
    flags(h, h.u0, h.u1, 1.0)


def basket(h, b, u, v, z, top, mats):
    """A basket with two fish in it, its foot at z, on the rope of the hoist."""
    cane = h.material("crate_cane", (0.80, 0.62, 0.36))
    b.tube(cane, (u, v, z), (u, v, z + 0.34), 0.17, n=14, r2=0.25)
    for up, r in ((0.12, 0.210), (0.33, 0.268)):
        b.tube(cane, (u, v, z + up), (u, v, z + up + 0.045), r, n=14)
    for s in (-1, 1):
        b.tube(h.M["rope"], (u + s * 0.23, v, z + 0.36), (u, v, z + 0.86), 0.013, n=4)
        fish(b, mats, u + s * 0.09, v - 0.02 * s, z + 0.66, 0.50, 0.5 * s, 0.24 * s)
    b.tube(h.M["rope"], (u, v, z + 0.86), (u, v, top), 0.015, n=5)


def lemon_tree(h, b, u, v, lemon):
    """A small lemon tree in a big pot."""
    M = h.M
    b.tube(M["pot"], (u, v, 0.0), (u, v, 0.46), 0.21, n=12, r2=0.28)
    b.tube(M["pot"], (u, v, 0.42), (u, v, 0.50), 0.31, n=12)
    b.tube(M["timber"], (u, v, 0.4), (u + 0.04, v, 1.25), 0.035, n=6)
    b.plant("shrub", u + 0.04, v, 1.18, 0.62, 0.7)
    for t, e, r in ((-2.2, 0.35, 0.50), (-1.5, 0.05, 0.53), (-0.7, 0.45, 0.50), (-1.1, 0.75, 0.50), (-2.7, 0.0, 0.52), (-0.2, 0.12, 0.52), (-1.9, 0.9, 0.46)):
        way = (math.cos(t) * math.cos(e), math.sin(t) * math.cos(e))
        at, into = ((u + 0.04 + q * way[0], v + q * way[1], 1.40 + (q - r + 0.45) * math.sin(e)) for q in (r, 0.5 * r))
        b.tube(M["timber"], at, into, 0.008, n=4)                          # its twig, from the middle of the bush
        b.sphere(lemon, at, 0.055)


def build_house(tag, row):
    wash, trim, band = LOOK[tag]
    h = House(tag, row, wash, trim, tile=TILE, seed=len(tag))
    M = h.M
    M["cornice"] = h.material("trim_cornice", band)
    M["tone"] = h.material("pot_band" if tag == "aji" else "trim_band", band)      # WHY pot: clay keeps the strongest ochre of all roles that paint a wall
    M["door"] = h.material("door_leaf", LEAF[tag])
    M["lamp"] = h.material("lamp_glass", kit.LAMP_GLASS)
    M["rope"], M["float"] = h.material("rope", kit.ROPE), h.material("geranium_float", (0.90, 0.52, 0.22))
    h.dark_panes()
    dict(aji=aji, buri=buri)[tag](h)
    h.finish()
    clear(h)
