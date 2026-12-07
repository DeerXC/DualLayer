"""The harbour office (DESIGN 8.1, T2; island/parts/q1.py office), the one civic building of the quay: a pale ochre block of two floors under a tiled roof
whose ridge runs along the quay, painted bands and quoins, its door on the quay and, 4.0 m up, the loading door of the upper room on a stone landing under a
tiled hood. The landing's edge is the island's grip (DESIGN 3.7): pale worn stone with two iron rings under it. In A the fair is on: the door stands open,
the upper door is barred with planks, the shutters are folded back, and a stone stair hangs on the front up to the landing, its foot shut by an iron gate
and screen. In B the office has been shut for twelve years: the stair has fallen (stubs of its upper treads in the wall, the scar of the rest, slabs on
the quay), the storm's line is on its walls inside and out, the door and a beam lie across its doorway, the upper door is open with one leaf swung back,
the shutters are closed or gone.

The plan's solids stay the colliders (world.objects keeps them under the art): the walls are the plan's walls, 0.4 m thick, so the rooms are hollow and
walked; the landing, its corbels, the treads, the doors, the floor of the upper room and the desk stand on the solids of island/solids/office.py, the
same blocks the generator emits as the colliders, and the numbers are spec.OFFICE itself. What is only drawn stands against a wall or out of reach.
"""
import math
import random

from mathutils import Matrix

from island import spec
from island.solids import office as OS

import kit

O = spec.OFFICE
PAD = spec.QUAY_Z
WASH = {"A": (0.93, 0.79, 0.54), "B": (0.76, 0.70, 0.60)}       # a warm ochre; in B faded and greyed by twelve winters
TIDE = 1.25                                                       # the storm's line over the quay (second.TIDE: the same night, the same sea)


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


def ring(b, mat, u, v, z, r=0.07):
    """An iron ring hanging flat against a face (in the u-z plane at v), its top at z."""
    pts = [(u + r * math.sin(2 * math.pi * k / 8), v, z - r + r * math.cos(2 * math.pi * k / 8)) for k in range(9)]
    for a, c in zip(pts, pts[1:]):
        b.tube(mat, a, c, 0.012, n=5)


def landing(b, Mm, grip, moment, xm, sill):
    """The stone landing (the plan's block, both moments), its pale lip, the rings under it, its stepped corbels, and the tiled hood over the door."""
    slab = OS.landing()[0]
    la, lb, v0, v1, z0, z1 = front(slab, xm)
    lo, lt = -v0, z1 - z0
    b.box(Mm["stone"], la, lb, -lo + 0.12, v1, z0, z1)
    b.box(grip, la, lb, -lo - 0.004, -lo + 0.12, sill - lt - 0.004, sill + 0.004)                        # the grip: worn pale by hands, its edge
    for u in (la + 0.5, lb - 0.5):
        ring(b, Mm["iron"], u, -lo - 0.02, sill - lt - 0.02)
    for xc in OS.corbels():                                                                              # the corbels, each step further out than the one under it
        u = xc - xm
        for k, out in enumerate((0.5, 0.35, 0.2)):
            b.box(Mm["stone"], u - 0.2 + 0.03 * k, u + 0.2 - 0.03 * k, -out, 0.0, sill - lt - 0.3 * (k + 1), sill - lt - 0.3 * k)
    ha, hb = O["hood"][0] - xm, O["hood"][1] - xm
    ho, hp = O["hood_out"], math.radians(O["hood_pitch"])
    top = sill + O["hood_z"]
    low = top - ho * math.tan(hp)
    under = 0.12 / math.cos(hp)
    b.quad(Mm["roof_under"], [(ha, 0.0, top - under), (ha, -ho, low - under), (hb, -ho, low - under), (hb, 0.0, top - under)])
    n = int((hb - ha) / 0.21)
    for k in range(n):                                                                                     # the tiles running down it, hollow and capped
        u = ha + (k + 0.5) * (hb - ha) / n
        if k % 2 == 0:
            b.tube(Mm["tile"], (u, 0.0, top + 0.02), (u, -ho - 0.03, low + 0.01), (hb - ha) / n * 0.62, n=6)
        else:
            b.tube(Mm["tile_b"], (u, 0.0, top + 0.06), (u, -ho - 0.05, low + 0.05), (hb - ha) / n * 0.55, n=6)
    for u in (ha + 0.15, hb - 0.15):                                                                       # on two timber struts
        b.tube(Mm["timber"], (u, 0.0, top - 1.1), (u, -ho + 0.3, low + 0.3 * math.tan(hp) - under - 0.03), 0.06, n=6)


def stair(b, Mm, rng, moment, xm):
    """A: the treads, the rail, the gate and its screen. B: the stubs of the upper treads, the scar of the stair on the wall, its slabs on the quay."""
    T = treads()
    out, tt = O["stair_out"], O["tread_t"]
    if moment == "A":
        for a, c, top in T:
            b.box(Mm["stone"], a + 0.005, c - 0.005, -out, 0.0, top - tt, top)
            b.box(Mm["step"], a + 0.005, c - 0.005, -out - 0.02, -out + 0.03, top - 0.05, top + 0.005)      # the worn nosing
        v, rh = -out + 0.025, O["rail_h"]
        posts = [(T[k][0] + 0.06, T[k][2]) for k in range(0, len(T), 3)]
        for u, z in posts:
            b.tube(Mm["iron"], (u, v, z), (u, v, z + rh), 0.015, n=5)
        b.tube(Mm["iron"], (T[0][0] + 0.06, v, T[0][2] + rh), (T[-1][1], v, T[-1][2] + rh), 0.022, n=6)      # the handrail
        la, lb = O["landing"][0] - xm, O["landing"][1] - xm
        lv, sill = -O["landing_out"] + 0.025, PAD + O["sill"]
        for k in range(5):
            u = la + (lb - la) * k / 4
            b.tube(Mm["iron"], (u, lv, sill), (u, lv, sill + rh), 0.015, n=5)
        b.tube(Mm["iron"], (la, lv, sill + rh), (lb, lv, sill + rh), 0.022, n=6)
        b.tube(Mm["iron"], (la + 0.025, lv, sill + rh), (la + 0.025, -out, sill + rh), 0.022, n=6)
        foot, gate = O["stair_foot"] - xm, PAD + O["gate_h"]
        end = T[O["screen"] - 1][1]
        for kind, (u0, v0, u1, v1) in (("gate", (foot - 0.025, -out, foot - 0.025, 0.0)), ("screen", (foot, v, end, v))):
            length = math.hypot(u1 - u0, v1 - v0)
            n = int(length / 0.11)
            for k in range(n + 1):                                                                         # bars with spear points, and three rails across them
                t = k / max(n, 1)
                u, vv = u0 + (u1 - u0) * t, v0 + (v1 - v0) * t
                b.tube(Mm["iron"], (u, vv, PAD), (u, vv, gate - 0.1), 0.012, n=5)
                b.tube(Mm["iron"], (u, vv, gate - 0.1), (u, vv, gate), 0.02, n=4, r2=0.001)
            for z in (PAD + 0.1, PAD + 1.2, gate - 0.25):
                b.tube(Mm["iron"], (u0, v0, z), (u1, v1, z), 0.015, n=5)
        b.box(Mm["paint"], foot - 0.05, foot - 0.04, -0.75, -0.3, PAD + 1.25, PAD + 1.6)                   # the board on the gate: shut for the fair
        b.tube(Mm["iron_grey"], (foot - 0.06, -0.05, PAD + 1.1), (foot - 0.06, -0.2, PAD + 1.0), 0.02, n=5)   # the chain and its lock
        b.box(Mm["iron"], foot - 0.09, foot - 0.03, -0.25, -0.17, PAD + 0.88, PAD + 0.98)
    else:
        for k, (a, c, top) in enumerate(T):
            b.box(Mm["base"], a - 0.01, c + 0.01, -0.006, 0.0, top - tt - 0.03, top + 0.02)                 # the scar of the tread on the wall
            if k >= O["stub_from"] and k % 4 != 1:
                reach = O["stub_out"] * rng.uniform(0.55, 1.0)
                stub = Matrix.Translation(((a + c) / 2, -reach / 2, top - tt / 2)) @ Matrix.Rotation(rng.uniform(-0.12, 0.05), 4, "X")
                b.cube(Mm["stone"], stub, (c - a - 0.02, reach, tt))
        for (u, v, yaw, tilt) in ((-1.6, -0.7, 0.3, 0.06), (-0.7, -1.5, -0.5, -0.1), (0.4, -0.9, 1.2, 0.18), (1.3, -1.9, 0.1, 0.0), (2.0, -0.6, -0.9, 0.08)):
            slab = Matrix.Translation((u, v, PAD + 0.06 + abs(tilt) * 0.4)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(tilt, 4, "Y")
            b.cube(Mm["stone"], slab, (out * rng.uniform(0.6, 0.95), 0.24, 0.12))
        b.tube(Mm["iron"], (-1.2, -2.0, PAD + 0.03), (0.9, -2.4, PAD + 0.05), 0.02, n=5)                 # a length of the rail, rusted, on the stones
        la, lb, lv, sill = O["landing"][0] - xm, O["landing"][1] - xm, -O["landing_out"] + 0.025, PAD + O["sill"]
        for u in (la + 0.04, lb - 0.04):                                                                   # the stumps of the landing's rail
            b.tube(Mm["iron"], (u, lv, sill), (u + 0.02, lv, sill + 0.14), 0.015, n=5)


def build(M, reveal, frame_w):
    """Both moments of the office."""
    F = frames()
    w, d, W = O["x1"] - O["x0"], O["depth"], O["wall"]
    hw, xm = w / 2, (O["x0"] + O["x1"]) / 2
    eave, z0 = PAD + O["height"], PAD - 0.3
    gd = (O["door"][0] - xm, O["door"][1] - xm)
    ud = (O["upper"][0] - xm, O["upper"][1] - xm)
    door_top, sill = PAD + O["door_h"], PAD + O["sill"]
    up_top = sill + O["upper_h"]
    front_windows = [(x - xm, z, h) for (x, z, h) in O["windows"]]
    la, lb = O["landing"][0] - xm, O["landing"][1] - xm
    grip = kit.flat("stone_grip", (0.90, 0.88, 0.82), 0.03)                                               # the one look of a grip on the island
    pitch, ov = math.radians(O["pitch"]), O["eave_out"]
    rise = (d / 2) * math.tan(pitch)

    def win_cut(u, z, h):
        return (Matrix.Translation((u, (reveal - 0.5) / 2, z + h / 2)) @ Matrix.Diagonal((1.0, reveal + 0.5, h, 1)), 0.0)

    for moment in ("A", "B"):
        rng = random.Random(83 if moment == "A" else 89)
        wash = kit.plaster("wash_office_" + moment, WASH[moment], seed=8.3 if moment == "A" else 8.9)
        Mm = dict(M, wash=wash, base=kit.plaster("base_office_" + moment, M["base_colour"], seed=4.1, streaks=False))
        # ---- the walls: the plan's, hollow, the two doors cut through the front and the windows cut into every wall
        cuts = [(Matrix.Translation(((gd[0] + gd[1]) / 2, W / 2, (z0 - 0.2 + door_top) / 2)) @ Matrix.Diagonal((gd[1] - gd[0], W + 1.0, door_top - z0 + 0.2, 1)), 0.0),
                (Matrix.Translation(((ud[0] + ud[1]) / 2, W / 2, (sill + up_top) / 2)) @ Matrix.Diagonal((ud[1] - ud[0], W + 1.0, up_top - sill, 1)), 0.0)]
        cuts += [win_cut(*wn) for wn in front_windows]
        kit.cut_block("office_south_" + moment, wash, F["south"], -hw, hw, 0.0, W, z0, eave, cuts, moment=moment)
        kit.cut_block("office_north_" + moment, wash, F["north"], -hw, hw, 0.0, W, z0, eave, [win_cut(*wn) for wn in side_windows("north")], moment=moment)
        for name in ("east", "west"):
            kit.cut_block("office_%s_%s" % (name, moment), wash, F[name], -d / 2 + W, d / 2 - W, 0.0, W, z0, eave,
                          [win_cut(*wn) for wn in side_windows(name)], moment=moment)
        # ---- each wall's face: windows, the base, a band at the upper floor, the cornice, quoins at the corners
        for name, frame in F.items():
            b = kit.Builder(frame)
            half = hw if name in ("south", "north") else d / 2
            wins = front_windows if name == "south" else side_windows(name)
            for k, (u, z, h) in enumerate(wins):
                if moment == "A":
                    state, box = "open", (name == "south" and z < PAD + 2.0)
                else:
                    state, box = (None if (k + len(name)) % 4 == 0 else "shut"), False
                kit.window(b, Mm, u, z, 1.0, h, reveal, frame_w, state, rng, box=box)
            spans = [(-half, gd[0]), (gd[1], half)] if name == "south" else [(-half, half)]
            for (a, c) in spans:
                b.box(Mm["base"], a, c, -0.03, 0.0, z0 + 0.3, PAD + 0.9)
                if moment == "B":                                                                        # the storm's line, darker under it
                    b.box(Mm["base_tide"], a, c, -0.034, -0.03, PAD + 0.9, PAD + TIDE)
            bands = [(-half, la)] if name == "south" else [(-half, half)]                                     # (on the front it stops at the landing)
            for (a, c) in bands:
                b.box(Mm["paint"], a, c, -0.02, 0.0, sill - 0.32, sill - 0.12)
            if name in ("south", "north"):
                kit.cornice(b, Mm, w + 0.02, eave, steps=((0.05, 0.08), (0.10, 0.06), (0.15, 0.05)))
            for s in (-1, 1):
                z, k = PAD + 0.9, 0
                while z < eave - 0.5:
                    reach = 0.42 if k % 2 == 0 else 0.26
                    b.box(Mm["paint"], min(s * half, s * (half - reach)), max(s * half, s * (half - reach)), -0.012, 0.0, z, z + 0.36)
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
        b.objects("office_gables_" + moment, moment=moment)
        if moment == "A":
            r = kit.Builder(F["south"])
            kit.roof(r, M, w + 2 * ov, d, eave, pitch, ov, 0.04, random.Random(97))
            r.objects("office_roof")
        # ---- the front: the doors, the landing and its hood, the stair (A) or what is left of it (B), the sign, the lamp
        b = kit.Builder(F["south"])
        b.box(Mm["stone"], ud[0] - 0.05, ud[1] + 0.05, -0.02, W, sill - 0.03, sill + 0.005)                  # the worn threshold of the upper door
        b.box(Mm["stone"], gd[0] - 0.05, gd[1] + 0.05, -0.12, W, PAD - 0.05, PAD + 0.02)                 # and the worn step of the door
        for (a, c, z_, top) in ((gd[0], gd[1], PAD, door_top), (ud[0], ud[1], sill, up_top)):            # painted surrounds
            for (u0, u1, zz0, zz1) in ((a - 0.16, a, z_, top), (c, c + 0.16, z_, top), (a - 0.16, c + 0.16, top, top + 0.16)):
                b.box(Mm["paint"], u0, u1, -0.008, 0.0, zz0, zz1)
        landing(b, Mm, grip, moment, xm, sill)
        stair(b, Mm, rng, moment, xm)
        g0, g1 = gd[0] - 0.25, gd[1] + 0.25                                                               # the sign over the door
        sign = Matrix.Translation(((g0 + g1) / 2, -0.04, door_top + 0.42))
        if moment == "B":
            sign = sign @ Matrix.Rotation(0.12, 4, "Y")                                                   # hanging on one nail
        b.cube(Mm["paint"] if moment == "A" else Mm["casing"], sign, (g1 - g0, 0.04, 0.36))
        b.cube(Mm["door"], sign @ Matrix.Translation((0.0, -0.022, 0.0)), (g1 - g0 - 0.16, 0.01, 0.2))
        kit.wall_lamp(b, Mm, gd[0] - 0.3, PAD + 3.0)
        if moment == "A":
            # the door open, its leaf swung in against the west jamb; the upper door barred with planks inside its hole
            kit.plank_doors(b, Mm, Mm["door"], ud[0] + 0.02, ud[1] - 0.02, 0.1, sill + 0.01, up_top - 0.02, rng)
            leaf = Matrix.Translation((gd[0] + 0.03, W + (gd[1] - gd[0]) / 2, PAD + O["door_h"] / 2 - 0.01))
            b.cube(Mm["door"], leaf, (0.05, gd[1] - gd[0] - 0.04, O["door_h"] - 0.04))
        else:
            # the door and a beam fallen across the doorway, inside the plan's block of them; the upper door open, one leaf hanging
            leaf = Matrix.Translation(((gd[0] + gd[1]) / 2, -0.1, PAD + O["door_h"] / 2 - 0.03)) @ Matrix.Rotation(-0.2, 4, "X")
            b.cube(Mm["door"], leaf, (gd[1] - gd[0] - 0.12, 0.05, O["door_h"] - 0.1))
            b.tube(Mm["timber"], (gd[0] + 0.12, -0.28, PAD + 0.14), (gd[1] - 0.12, 0.0, door_top - 0.25), 0.1, n=6)
            hang = Matrix.Translation((ud[0] - 0.35, -0.05, sill + O["upper_h"] / 2)) @ Matrix.Rotation(0.1, 4, "Y")   # swung back on the wall beside the hole
            b.cube(Mm["door"], hang, (0.6, 0.04, O["upper_h"] - 0.3))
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
            b.box(kit.flat("office_chart", (0.86, 0.82, 0.70), 0.05), -1.6, 0.6, back - 0.012, back, PAD + 1.5, PAD + 2.6)   # the chart of the harbour
            b.box(Mm["door"], -1.65, 0.65, back - 0.008, back, PAD + 1.45, PAD + 2.65)
        else:
            for (a, c, zz0, zz1) in ((x_in[0], x_in[1], y_in[0], y_in[0] + 0.01), (x_in[0], x_in[1], back - 0.01, back)):   # the line inside, on the long walls
                b.box(Mm["base_tide"], a, c, zz0, zz1, PAD + 0.02, PAD + TIDE)
            b.box(kit.flat("office_chart_b", (0.62, 0.58, 0.48), 0.12), -1.6, -0.3, back - 0.012, back, PAD + 1.6, PAD + 2.5)   # what is left of the chart
        b.objects("office_front_" + moment, smooth=("leaf", "geranium"), moment=moment)
