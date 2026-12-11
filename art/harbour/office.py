"""The harbour office (DESIGN 8.1, T2; island/parts/q1.py office), the one civic building of the quay: a warm ochre block of two floors under a roof whose
ridge runs along the quay, its door on the quay and, 4.0 m up, the loading door of the upper room on a stone landing under a tiled hood. The landing's edge
is the island's grip (DESIGN 3.7): pale worn stone with two iron rings under it. In A the fair is on: the door stands open, the upper door is barred with
planks, the shutters are folded back, and a stone stair hangs on the front up to the landing, its foot shut by an iron gate and screen. In B the office
has been shut for twelve years: the stair has fallen (stubs of its upper treads in the wall, the scar of the rest, slabs on the quay), the storm's line is
on its walls inside and out, the door and a beam lie across its doorway, the upper door is open with one leaf swung back, the shutters are closed or gone.

Its look follows DESIGN 6.12: the trim is kept but painted a step lighter than the wall (the quoins, a band at the upper floor, a cornice of two steps, the
frames of the doors and windows), so it reads near and melts into the block from afar; the one contrast of hue is the grey teal of the doors, the shutters
and the sign, at the eye's height; the roof is two smooth slopes of a middle value with an edge and a lighter ridge cap. The tiled hood, the landing and
the stair keep their detail: the player stands on and under them.

The plan's solids stay the colliders (world.objects keeps them under the art): the walls are the plan's walls, 0.4 m thick, so the rooms are hollow and
walked; the landing, its corbels, the treads, the doors, the floor of the upper room and the desk stand on the solids of island/solids/office.py, the
same blocks the generator emits as the colliders, and the numbers are spec.OFFICE itself. What is only drawn stands against a wall or out of reach.
"""
import math
import random

from mathutils import Matrix, Vector

from island import spec
from island.solids import office as OS
from island.solids import parts as SP

import kit
import parts as P

O = spec.OFFICE
PAD = spec.QUAY_Z
TIDE = spec.ART["harbour"]["storm"]                               # the storm's line over the quay, the harbour's (the hut's, the row's)
WASH = {"A": (0.84, 0.70, 0.50), "B": (0.70, 0.66, 0.58)}       # a warm ochre of a middle value (the light gives the hue, 6.10); in B greyed by twelve winters
TONE = {"A": (0.90, 0.80, 0.64), "B": (0.76, 0.73, 0.66)}       # the trim: the wall a step lighter, painted the same way (6.12)
TRIM = {"A": (0.34, 0.56, 0.52), "B": (0.40, 0.47, 0.47)}       # the one contrast of hue: a grey teal across from the ochre, at the doors and shutters (palette chroma_of trim)
ROOF = {"A": (0.68, 0.45, 0.35), "B": (0.58, 0.45, 0.39)}       # terracotta of a middle value, one mass (6.12), as the hut's; in B weathered
ROOF_UNDER = (0.58, 0.42, 0.34)                                  # the underside of the eave, a little darker than the slopes, not the darkest thing
RIDGE = (0.74, 0.54, 0.44)                                       # the ridge's cap, a little lighter: the one line on the roof


def frames():
    """The frame of each wall, u along its outer face, v into the wall, z over the sea (the kit's frame of a front): south (the front), east, north, west."""
    x0, x1, y0, d = O["x0"], O["x1"], O["y0"], O["depth"]
    xm, ym = (x0 + x1) / 2, y0 + d / 2
    return dict(south=Matrix.Translation((xm, y0, 0.0)),
                east=Matrix.Translation((x1, ym, 0.0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"),
                north=Matrix.Translation((xm, y0 + d, 0.0)) @ Matrix.Rotation(math.pi, 4, "Z"),
                west=Matrix.Translation((x0, ym, 0.0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z"))


def side_windows(name):
    """The windows of the walls the plan only paints (q1.office windows: two floors): (u, sill, height) in the wall's frame, as tall as the front's. None on
    the west, which stands 0.3 m from the corner house."""
    rows = dict(east=(-2.4, 0.0, 2.4), north=(-3.0, 0.0, 3.0), west=())[name]
    return [(u, z, h) for (z, h) in ((PAD + 0.9, 1.6), (PAD + O["sill"] + 1.0, 1.4)) for u in rows]


def treads():
    """The treads of the stair of A (OS.stair_treads): (u from, u to, top z) in the front's frame, from the foot to the landing."""
    xm = (O["x0"] + O["x1"]) / 2
    return [(a - xm, b - xm, top) for a, b, top in OS.stair_treads()]


def front(blk, xm):
    """A block of the solids in the front's frame: (u0, u1, v0, v1, z0, z1), v out of the wall negative."""
    return (blk.x0 - xm, blk.x1 - xm, blk.y0 - O["y0"], blk.y1 - O["y0"], blk.z0, blk.z1)


# where the stair's slabs lie on the quay in B (u, v, turn, tilt in the front's frame), and the length of its rail among them: placed for this front
DEBRIS = ((-1.6, -0.7, 0.3, 0.06), (-0.7, -1.5, -0.5, -0.1), (0.4, -0.9, 1.2, 0.18), (1.3, -1.9, 0.1, 0.0), (2.0, -0.6, -0.9, 0.08))
RAIL_DOWN = ((-1.2, -2.0, 0.03), (0.9, -2.4, 0.05))          # its ends, z over the quay


def landing(b, Mm, grip, xm, sill):
    """The stone landing on its corbels (the plan's blocks, both moments), its edge the grip, and the tiled hood over the door: parts of the library."""
    P.landing(b, Mm, grip, front(OS.landing()[0], xm), [xc - xm for xc in SP.corbel_us(O["landing"])], sill)
    H = O["hood"]
    P.hood(b, Mm, H["x"][0] - xm, H["x"][1] - xm, sill + H["z"], H["out"], math.radians(H["pitch"]), H["t"])


def stair(b, Mm, rng, moment, xm):
    """The stair, its rail and its gate (A, shut for the fair), or what is left of them (B: the stair's scar, stubs and slabs, a length of the rail on the
    stones, the stumps of the landing's rail): parts of the library, each standing or fallen by its age in spec."""
    T = treads()
    st, rh = O["stair"], O["rail"]["h"]
    out = st["out"]
    la, lb = O["landing"]["x"][0] - xm, O["landing"]["x"][1] - xm
    lv, sill = -O["landing"]["out"] + 0.025, PAD + O["sill"]
    P.stair(b, Mm, st, T, moment, rng, PAD, debris=DEBRIS)
    if P.standing(O["rail"], moment):
        v = -out + 0.025
        P.railing(b, Mm, [(T[k][0] + 0.06, v, T[k][2]) for k in range(0, len(T), 3)],                     # the stair's: a post on every third tread
                  [((T[0][0] + 0.06, v, T[0][2]), (T[-1][1], v, T[-1][2]))], rh)
        P.railing(b, Mm, [(la + (lb - la) * k / 4, lv, sill) for k in range(5)],                          # the landing's, and its end over the stair
                  [((la, lv, sill), (lb, lv, sill)), ((la + 0.025, lv, sill), (la + 0.025, -out, sill))], rh)
    else:
        (ua, va, za), (uc, vc, zc) = RAIL_DOWN
        b.tube(Mm["iron"], (ua, va, PAD + za), (uc, vc, PAD + zc), 0.02, n=5)              # a length of the rail, rusted, on the stones
        P.stumps(b, Mm, [(la + 0.04, lv, sill), (lb - 0.04, lv, sill)])
    if P.standing(O["gate"], moment):
        foot, top = st["foot"] - xm, PAD + O["gate"]["h"]
        end = T[O["gate"]["screen"] - 1][1]
        P.gate(b, Mm, ((foot - 0.025, -out), (foot - 0.025, 0.0)), PAD, top)
        P.gate(b, Mm, ((foot, -out + 0.025), (end, -out + 0.025)), PAD, top)                               # the screen along the first treads
        P.lock(b, Mm, foot, PAD)


def materials(M, moment):
    """The office's own: its wash, the trim a step lighter (painted as the wall: wash_), the teal of the doors and shutters, the plinth, the roof."""
    s = moment
    return dict(M, wash=kit.flat("wash_office_" + s, WASH[s]), tone=kit.flat("wash_office_tone_" + s, TONE[s]), trim=kit.flat("trim_office_" + s, TRIM[s]),
                base=kit.flat("base_office_" + s, M["base_colour"]), roof=kit.flat("tile_office_" + s, ROOF[s]),
                roof_under=kit.flat("roof_under_office", ROOF_UNDER, both=True), ridge=kit.flat("tile_office_ridge", RIDGE))


def window(b, Mm, u, z, w, h, reveal, frame, state, rng, box=False):
    """A window: its glass at the back of the hole parted by a plain casing cross, a stone sill, a flat frame of the trim's tone (no cornice over it, 6.12),
    and two louvred leaves of the teal (`state` 'open' folded back on the wall, 'shut' in the hole, or None); a box of geraniums under it when `box`."""
    b.box(Mm["glass"], u - w / 2, u + w / 2, reveal - 0.02, reveal + 0.02, z, z + h)
    b.box(Mm["casing"], u - 0.025, u + 0.025, reveal - 0.06, reveal - 0.02, z, z + h)
    b.box(Mm["casing"], u - w / 2, u + w / 2, reveal - 0.06, reveal - 0.02, z + h * 0.64, z + h * 0.64 + 0.045)
    b.box(Mm["stone"], u - w / 2 - 0.09, u + w / 2 + 0.09, -0.08, reveal, z - 0.07, z)
    for (u0, u1, z0, z1) in ((u - w / 2 - frame, u - w / 2, z, z + h + frame), (u + w / 2, u + w / 2 + frame, z, z + h + frame), (u - w / 2, u + w / 2, z + h, z + h + frame)):
        b.box(Mm["tone"], u0, u1, -0.006, 0.0, z0, z1)
    lw = w / 2
    for side in (-1, 1):
        if state == "shut":                                                                    # in the hole, closing on the middle
            hinge, out, turn = Vector((u + side * lw, reveal - 0.10, z)), -side, 0.0
        elif state == "open":                                                                  # folded back on the wall, not quite flat on it
            hinge, out, turn = Vector((u + side * (lw + frame), -0.015, z)), side, math.radians(rng.uniform(4.0, 16.0))
        else:
            continue
        leaf = Matrix.Translation(hinge) @ Matrix.Rotation(-out * turn, 4, "Z")

        def part(a0, a1, z0, z1, tilt=None):
            """A piece of the leaf from a0 to a1 metres out from the hinge."""
            m = leaf @ Matrix.Translation((out * (a0 + a1) / 2, -0.02, (z0 + z1) / 2))
            if tilt is not None:
                m = m @ Matrix.Rotation(tilt, 4, "X")
            b.cube(Mm["trim"], m, (a1 - a0, 0.035, z1 - z0))
        part(0.0, lw, 0.0, 0.06); part(0.0, lw, h - 0.06, h); part(0.0, 0.06, 0.0, h); part(lw - 0.06, lw, 0.0, h)
        for k in range(10):                                                                    # the louvres, fewer and broader than the row's
            zz = 0.08 + k * (h - 0.16) / 9
            part(0.06, lw - 0.06, zz, zz + 0.08, math.radians(-38))
    if box:
        b.box(Mm["pot"], u - 0.52, u + 0.52, -0.34, -0.06, z - 0.03, z + 0.19)
        for k in range(20):
            a = k * 2.399
            pu = u - 0.44 + (k / 19) * 0.88 + rng.uniform(-0.03, 0.03)
            pv = -0.21 + 0.09 * math.sin(a)
            b.sphere(Mm["leaf"], (pu, pv, z + 0.24 + 0.06 * math.cos(a * 1.3)), rng.uniform(0.07, 0.11))
            if k % 2 == 0:
                b.sphere(Mm["geranium"], (pu, pv - 0.05, z + 0.34 + 0.05 * math.sin(a)), rng.uniform(0.055, 0.08))


def roof(b, Mm):
    """The roof on the plan's slopes (OS.roof) as one soft mass (6.12): each slope a slab a little over the plan's, its underside and its edges all round,
    a lighter cap along the ridge. No tiles: the eye sees this roof only from the quay, edge on, or from far."""
    t = 0.10                                                       # how far the slopes stand over the plan's faces
    lift, drop = Vector((0, 0, t)), Vector((0, 0, 0.01))
    slopes, _gables = OS.roof()
    for f in slopes:
        f = [Vector(p) for p in f]
        b.quad(Mm["roof"], [p + lift for p in f])
        b.quad(Mm["roof_under"], [p - drop for p in reversed(f)])
        for p, q in zip(f, f[1:] + f[:1]):                         # counter-clockwise from above: each edge's face looks out
            b.quad(Mm["roof"], [p - drop, q - drop, q + lift, p + lift])
    x0, x1, ov = O["x0"], O["x1"], O["eave_out"]
    ym = O["y0"] + O["depth"] / 2
    top = slopes[0][2][2] + t
    b.box(Mm["ridge"], x0 - ov - 0.05, x1 + ov + 0.05, ym - 0.12, ym + 0.12, top - 0.06, top + 0.08)


def build(M, reveal, frame_w):
    """Both moments of the office (`frame_w`, the row's painted window frame, is not used: the office's frames are its own, of the wall's tone)."""
    F = frames()
    w, d, W = O["x1"] - O["x0"], O["depth"], O["wall"]
    hw, xm = w / 2, (O["x0"] + O["x1"]) / 2
    eave, z0 = PAD + O["height"], PAD - 0.3
    gd = (O["door"][0] - xm, O["door"][1] - xm)
    ud = (O["upper"][0] - xm, O["upper"][1] - xm)
    door_top, sill = PAD + O["door_h"], PAD + O["sill"]
    up_top = sill + O["upper_h"]
    front_windows = [(x - xm, z, h) for (x, z, h) in O["windows"]]
    la, lb = O["landing"]["x"][0] - xm, O["landing"]["x"][1] - xm
    grip = kit.flat("stone_grip", (0.90, 0.88, 0.82))                                               # the one look of a grip on the island
    rise = (d / 2) * math.tan(math.radians(O["pitch"]))

    def win_cut(u, z, h):
        return (Matrix.Translation((u, (reveal - 0.5) / 2, z + h / 2)) @ Matrix.Diagonal((1.0, reveal + 0.5, h, 1)), 0.0)

    for moment in ("A", "B"):
        rng = random.Random(83 if moment == "A" else 89)
        Mm = materials(M, moment)
        wash = Mm["wash"]
        # ---- the walls: the plan's, hollow, the two doors cut through the front and the windows cut into every wall
        cuts = [(Matrix.Translation(((gd[0] + gd[1]) / 2, W / 2, (z0 - 0.2 + door_top) / 2)) @ Matrix.Diagonal((gd[1] - gd[0], W + 1.0, door_top - z0 + 0.2, 1)), 0.0),
                (Matrix.Translation(((ud[0] + ud[1]) / 2, W / 2, (sill + up_top) / 2)) @ Matrix.Diagonal((ud[1] - ud[0], W + 1.0, up_top - sill, 1)), 0.0)]
        cuts += [win_cut(*wn) for wn in front_windows]
        kit.cut_block("office_south_" + moment, wash, F["south"], -hw, hw, 0.0, W, z0, eave, cuts, moment=moment)
        kit.cut_block("office_north_" + moment, wash, F["north"], -hw, hw, 0.0, W, z0, eave, [win_cut(*wn) for wn in side_windows("north")], moment=moment)
        for name in ("east", "west"):
            kit.cut_block("office_%s_%s" % (name, moment), wash, F[name], -d / 2 + W, d / 2 - W, 0.0, W, z0, eave,
                          [win_cut(*wn) for wn in side_windows(name)], moment=moment)
        # ---- each wall's face: windows, the base, and the trim of the wall's tone: a band at the upper floor, the cornice, quoins at the corners
        for name, frame in F.items():
            b = kit.Builder(frame)
            half = hw if name in ("south", "north") else d / 2
            wins = front_windows if name == "south" else side_windows(name)
            for k, (u, z, h) in enumerate(wins):
                if moment == "A":
                    state, box = "open", (name == "south" and z < PAD + 2.0)
                else:
                    state, box = (None if (k + len(name)) % 4 == 0 else "shut"), False
                window(b, Mm, u, z, 1.0, h, reveal, 0.08, state, rng, box=box)
            spans = [(-half, gd[0]), (gd[1], half)] if name == "south" else [(-half, half)]
            for (a, c) in spans:
                b.box(Mm["base"], a, c, -0.03, 0.0, z0 + 0.3, PAD + 0.9)
                if moment == "B":                                                                        # the storm's line, darker under it
                    b.box(Mm["base_tide"], a, c, -0.034, -0.03, PAD + 0.9, PAD + TIDE)
            bands = [(-half, la)] if name == "south" else [(-half, half)]                                     # (on the front it stops at the landing)
            for (a, c) in bands:
                b.box(Mm["tone"], a, c, -0.02, 0.0, sill - 0.32, sill - 0.12)
            if name in ("south", "north"):
                kit.cornice(b, dict(Mm, paint=Mm["tone"]), w + 0.02, eave, steps=((0.06, 0.10), (0.14, 0.08)))
            for s in (-1, 1):
                z, k = PAD + 0.9, 0
                while z < eave - 0.5:
                    reach = 0.42 if k % 2 == 0 else 0.26
                    b.box(Mm["tone"], min(s * half, s * (half - reach)), max(s * half, s * (half - reach)), -0.012, 0.0, z, z + 0.36)
                    z += 0.4
                    k += 1
            b.objects("office_%s_face_%s" % (name, moment), smooth=("leaf", "geranium"), moment=moment)
        # ---- the gables over the east and west walls, and the roof
        b = kit.Builder(F["south"])
        for s in (-1, 1):
            for inner in (False, True):                                                                  # the outer face looks out (+u east, -u west), the inner in
                u = s * (hw - W) if inner else s * hw
                pts = [(u, 0.0, eave), (u, d, eave), (u, d / 2, eave + rise), (u, d / 2, eave + rise)]   # in this order a face looks to +u
                b.quad(wash, pts if (s > 0) != inner else pts[::-1])
        r = kit.Builder(Matrix.Identity(4))
        roof(r, Mm)
        r.objects("office_roof_" + moment, moment=moment)
        b.objects("office_gables_" + moment, moment=moment)
        # ---- the front: the doors, the landing and its hood, the stair (A) or what is left of it (B), the sign, the lamp
        b = kit.Builder(F["south"])
        b.box(Mm["stone"], ud[0] - 0.05, ud[1] + 0.05, -0.02, W, sill - 0.03, sill + 0.005)                  # the worn threshold of the upper door
        b.box(Mm["stone"], gd[0] - 0.05, gd[1] + 0.05, -0.12, W, PAD - 0.05, PAD + 0.02)                 # and the worn step of the door
        for (a, c, z_, top) in ((gd[0], gd[1], PAD, door_top), (ud[0], ud[1], sill, up_top)):            # surrounds of the wall's tone
            for (u0, u1, zz0, zz1) in ((a - 0.16, a, z_, top), (c, c + 0.16, z_, top), (a - 0.16, c + 0.16, top, top + 0.16)):
                b.box(Mm["tone"], u0, u1, -0.008, 0.0, zz0, zz1)
        landing(b, Mm, grip, xm, sill)
        stair(b, Mm, rng, moment, xm)
        g0, g1 = gd[0] - 0.25, gd[1] + 0.25                                                               # the sign over the door
        sign = Matrix.Translation(((g0 + g1) / 2, -0.04, door_top + 0.42))
        if moment == "B":
            sign = sign @ Matrix.Rotation(0.12, 4, "Y")                                                   # hanging on one nail
        b.cube(Mm["trim"], sign, (g1 - g0, 0.04, 0.36))                                                  # the teal board, its lettered panel in the wall's tone
        b.cube(Mm["tone"], sign @ Matrix.Translation((0.0, -0.022, 0.0)), (g1 - g0 - 0.16, 0.01, 0.2))
        kit.wall_lamp(b, Mm, gd[0] - 0.3, PAD + 3.0)
        if moment == "A":
            # the door open, its leaf swung in against the west jamb; the upper door barred with planks inside its hole
            kit.plank_doors(b, Mm, Mm["trim"], ud[0] + 0.02, ud[1] - 0.02, 0.1, sill + 0.01, up_top - 0.02, rng)
            leaf = Matrix.Translation((gd[0] + 0.03, W + (gd[1] - gd[0]) / 2, PAD + O["door_h"] / 2 - 0.01))
            b.cube(Mm["trim"], leaf, (0.05, gd[1] - gd[0] - 0.04, O["door_h"] - 0.04))
        else:
            # the door and a beam fallen across the doorway, inside the plan's block of them; the upper door open, one leaf hanging
            leaf = Matrix.Translation(((gd[0] + gd[1]) / 2, -0.1, PAD + O["door_h"] / 2 - 0.03)) @ Matrix.Rotation(-0.2, 4, "X")
            b.cube(Mm["trim"], leaf, (gd[1] - gd[0] - 0.12, 0.05, O["door_h"] - 0.1))
            b.tube(Mm["timber"], (gd[0] + 0.12, -0.28, PAD + 0.14), (gd[1] - 0.12, 0.0, door_top - 0.25), 0.1, n=6)
            hang = Matrix.Translation((ud[0] - 0.35, -0.05, sill + O["upper_h"] / 2)) @ Matrix.Rotation(0.1, 4, "Y")   # swung back on the wall beside the hole
            b.cube(Mm["trim"], hang, (0.6, 0.04, O["upper_h"] - 0.3))
        # ---- inside: the floor of planks, the desk, the floor of the upper room on its beams, what hangs on the walls
        x_in, y_in = (-hw + W, hw - W), (W, d - W)
        u = x_in[0]
        while u < x_in[1] - 1e-3:
            b.box(Mm["timber"] if int(u / 0.18) % 3 else Mm["crate_b"], u + 0.004, min(u + 0.18, x_in[1]) - 0.004, y_in[0], y_in[1], PAD - 0.01, PAD + 0.018)
            u += 0.18
        upper, _ground, desk = OS.floors()
        k0, k1, v0, v1, _, dz = front(desk, xm)
        b.box(Mm["door"], k0, k1, v0, v1, dz - 0.05, dz)                                                  # the desk: its top, a drawer front, its legs
        b.box(Mm["door"], k0 + 0.05, k1 - 0.05, v0 + 0.02, v1 - 0.02, dz - 0.25, dz - 0.05)
        for (a, c) in ((k0 + 0.04, v0 + 0.04), (k1 - 0.1, v0 + 0.04), (k0 + 0.04, v1 - 0.1), (k1 - 0.1, v1 - 0.1)):
            b.box(Mm["door"], a, a + 0.06, c, c + 0.06, PAD, dz - 0.25)
        b.box(Mm["timber"], *front(upper, xm))                                                            # the floor of the upper room, the solid's
        b.box(Mm["crate_b"], x_in[0], x_in[1], y_in[0], y_in[1], sill - 0.004, sill + 0.004)
        back = d - W
        if moment == "A":
            b.box(kit.flat("office_chart", (0.86, 0.82, 0.70)), -1.6, 0.6, back - 0.012, back, PAD + 1.5, PAD + 2.6)   # the chart of the harbour
            b.box(Mm["door"], -1.65, 0.65, back - 0.008, back, PAD + 1.45, PAD + 2.65)
        else:
            for (a, c, zz0, zz1) in ((x_in[0], x_in[1], y_in[0], y_in[0] + 0.01), (x_in[0], x_in[1], back - 0.01, back)):   # the line inside, on the long walls
                b.box(Mm["base_tide"], a, c, zz0, zz1, PAD + 0.02, PAD + TIDE)
            b.box(kit.flat("office_chart_b", (0.62, 0.58, 0.48)), -1.6, -0.3, back - 0.012, back, PAD + 1.6, PAD + 2.5)   # what is left of the chart
        b.objects("office_front_" + moment, smooth=("leaf", "geranium"), moment=moment)
