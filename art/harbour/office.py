"""The harbour office (DESIGN 8.1, T2; island/parts/q1.py office), the one civic building of the quay: a pale ochre block of two floors under a tiled roof
whose ridge runs along the quay, painted bands and quoins, its door on the quay and over it the loading door of the upper room, 2.8 m up, with a hoist
beam. In A the fair is on: the door stands open, the upper door is barred with planks, the shutters are folded back. In B the office has been shut for
twelve years: the storm's line on its walls inside and out, the door and a beam fallen across its doorway, the upper door open with one leaf on a hinge,
the shutters closed or gone.

The plan's solids stay the colliders (world.objects keeps them under the art): the walls are the plan's walls, 0.4 m thick, so the rooms are hollow and
walked; the doors, the floor of the upper room and the desk are cut and placed by the plan's numbers (plan.OFFICE). What is only drawn stands against a
wall or out of reach.
"""
import math
import random

from mathutils import Matrix

import kit
import plan

O = plan.OFFICE
PAD = plan.QUAY_Z
WASH = {"A": (0.93, 0.79, 0.54), "B": (0.76, 0.70, 0.60)}       # a warm ochre; in B faded and greyed by twelve winters
NOTICE = (0.95, 0.93, 0.86)                                       # the papers on the board by the door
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
    """The windows of the walls the plan only paints (q1.office windows: two floors, about 2.4 m apart): (u, sill) in the wall's frame. None on the west,
    which stands 0.3 m from the corner house."""
    lo, hi = PAD + 0.9, PAD + 3.9
    rows = dict(east=(-2.4, 0.0, 2.4), north=(-3.0, 0.0, 3.0), west=())[name]
    return [(u, z) for z in (lo, hi) for u in rows]


def build(M, reveal, frame_w):
    """Both moments of the office."""
    F = frames()
    w, d, W = O["x1"] - O["x0"], O["depth"], O["wall"]
    hw, xm = w / 2, (O["x0"] + O["x1"]) / 2
    eave, z0 = PAD + O["height"], PAD - 0.3
    gd = (O["door"][0] - xm, O["door"][1] - xm)
    ud = (O["upper"][0] - xm, O["upper"][1] - xm)
    door_top, sill = PAD + O["door_h"], PAD + O["sill"]
    up_top = sill + O["door_h"]
    front_windows = [(x - xm, z) for (x, z) in O["windows"]]
    pitch, ov = math.radians(O["pitch"]), O["eave_out"]
    rise = (d / 2) * math.tan(pitch)

    def win_cut(u, z):
        return (Matrix.Translation((u, (reveal - 0.5) / 2, z + 0.65)) @ Matrix.Diagonal((1.0, reveal + 0.5, 1.3, 1)), 0.0)

    for moment in ("A", "B"):
        rng = random.Random(83 if moment == "A" else 89)
        wash = kit.plaster("wash_office_" + moment, WASH[moment], seed=8.3 if moment == "A" else 8.9)
        Mm = dict(M, wash=wash, base=kit.plaster("base_office_" + moment, M["base_colour"], seed=4.1, streaks=False))
        # ---- the walls: the plan's, hollow, the two doors cut through the front and the windows cut into every wall
        cuts = [(Matrix.Translation(((gd[0] + gd[1]) / 2, W / 2, (z0 - 0.2 + door_top) / 2)) @ Matrix.Diagonal((gd[1] - gd[0], W + 1.0, door_top - z0 + 0.2, 1)), 0.0),
                (Matrix.Translation(((ud[0] + ud[1]) / 2, W / 2, (sill + up_top) / 2)) @ Matrix.Diagonal((ud[1] - ud[0], W + 1.0, up_top - sill, 1)), 0.0)]
        cuts += [win_cut(u, z) for (u, z) in front_windows]
        kit.cut_block("office_south_" + moment, wash, F["south"], -hw, hw, 0.0, W, z0, eave, cuts, moment=moment)
        kit.cut_block("office_north_" + moment, wash, F["north"], -hw, hw, 0.0, W, z0, eave, [win_cut(u, z) for (u, z) in side_windows("north")], moment=moment)
        for name in ("east", "west"):
            kit.cut_block("office_%s_%s" % (name, moment), wash, F[name], -d / 2 + W, d / 2 - W, 0.0, W, z0, eave,
                          [win_cut(u, z) for (u, z) in side_windows(name)], moment=moment)
        # ---- each wall's face: windows, the base, a band at the upper floor, the cornice, quoins at the corners
        for name, frame in F.items():
            b = kit.Builder(frame)
            half = hw if name in ("south", "north") else d / 2
            wins = front_windows if name == "south" else side_windows(name)
            for k, (u, z) in enumerate(wins):
                if moment == "A":
                    state, box = "open", (name == "south" and z < PAD + 2.0)
                else:
                    state, box = (None if (k + len(name)) % 4 == 0 else "shut"), False
                kit.window(b, Mm, u, z, 1.0, 1.3, reveal, frame_w, state, rng, box=box)
            spans = [(-half, gd[0]), (gd[1], half)] if name == "south" else [(-half, half)]
            for (a, c) in spans:
                b.box(Mm["base"], a, c, -0.03, 0.0, z0 + 0.3, PAD + 0.9)
                if moment == "B":                                                                        # the storm's line, darker under it
                    b.box(Mm["base_tide"], a, c, -0.034, -0.03, PAD + 0.9, PAD + TIDE)
            bands = [(-half, ud[0] - 0.12), (ud[1] + 0.12, half)] if name == "south" else [(-half, half)]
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
        # ---- the front: the doors, the sill of the upper door and its hoist, the sign, the lamp
        b = kit.Builder(F["south"])
        um = (ud[0] + ud[1]) / 2
        b.box(Mm["stone"], ud[0] - 0.08, ud[1] + 0.08, -0.05, W, sill - 0.08, sill)                     # the stone sill of the upper door, level with its floor
        b.box(Mm["stone"], gd[0] - 0.05, gd[1] + 0.05, -0.12, W, PAD - 0.05, PAD + 0.02)                 # and the worn step of the door
        for (a, c, top) in ((gd[0], gd[1], door_top), (ud[0], ud[1], up_top)):                          # painted surrounds
            for (u0, u1, zz0, zz1) in ((a - 0.16, a, PAD if top == door_top else sill, top), (c, c + 0.16, PAD if top == door_top else sill, top), (a - 0.16, c + 0.16, top, top + 0.16)):
                b.box(Mm["paint"], u0, u1, -0.008, 0.0, zz0, zz1)
        b.box(Mm["stone"], um - 0.12, um + 0.12, -0.25, 0.0, up_top + 0.25, up_top + 0.45)               # the corbel of the hoist beam
        b.box(Mm["timber"], um - 0.08, um + 0.08, -1.0, 0.1, up_top + 0.45, up_top + 0.62)
        b.tube(Mm["iron"], (um - 0.07, -0.85, up_top + 0.38), (um + 0.07, -0.85, up_top + 0.38), 0.12, n=10)   # its pulley
        if moment == "A":
            b.tube(Mm["rope"], (um, -0.97, up_top + 0.38), (um, -0.97, sill + 0.4), 0.018, n=5)          # a rope to a hook, down to the sill's height
            b.tube(Mm["iron"], (um, -0.97, sill + 0.4), (um, -0.97, sill + 0.25), 0.03, n=5)
        else:
            b.tube(Mm["rope"], (um, -0.97, up_top + 0.38), (um + 0.05, -0.95, up_top - 0.3), 0.018, n=5)  # frayed short
        g0, g1 = gd[0] - 0.25, gd[1] + 0.25                                                               # the sign over the door
        sign = Matrix.Translation(((g0 + g1) / 2, -0.04, door_top + 0.42))
        if moment == "B":
            sign = sign @ Matrix.Rotation(0.12, 4, "Y")                                                   # hanging on one nail
        b.cube(Mm["paint"] if moment == "A" else Mm["casing"], sign, (g1 - g0, 0.04, 0.36))
        b.cube(Mm["door"], sign @ Matrix.Translation((0.0, -0.022, 0.0)), (g1 - g0 - 0.16, 0.01, 0.2))
        kit.wall_lamp(b, Mm, gd[1] + 0.45, PAD + 3.0)
        if moment == "A":
            # the door open, its leaf swung in against the west jamb; the upper door barred with planks inside its hole
            kit.plank_doors(b, Mm, Mm["door"], ud[0] + 0.02, ud[1] - 0.02, 0.1, sill + 0.01, up_top - 0.02, rng)
            leaf = Matrix.Translation((gd[0] + 0.03, W + (gd[1] - gd[0]) / 2, PAD + O["door_h"] / 2 - 0.01))
            b.cube(Mm["door"], leaf, (0.05, gd[1] - gd[0] - 0.04, O["door_h"] - 0.04))
            b.box(Mm["paint"], gd[1] + 0.35, gd[1] + 1.15, -0.04, 0.0, PAD + 1.2, PAD + 2.0)              # the notice board, its papers
            notice = kit.flat("office_notice", NOTICE, 0.05)
            for k in range(5):
                pu, pz = gd[1] + 0.42 + (k % 3) * 0.24, PAD + 1.3 + (k // 3) * 0.34 + rng.uniform(-0.03, 0.03)
                b.box(notice, pu, pu + 0.2, -0.046, -0.04, pz, pz + 0.26)
        else:
            # the door and a beam fallen across the doorway, inside the plan's block of them; the upper door open, one leaf hanging
            leaf = Matrix.Translation(((gd[0] + gd[1]) / 2, -0.1, PAD + O["door_h"] / 2 - 0.03)) @ Matrix.Rotation(-0.2, 4, "X")
            b.cube(Mm["door"], leaf, (gd[1] - gd[0] - 0.12, 0.05, O["door_h"] - 0.1))
            b.tube(Mm["timber"], (gd[0] + 0.12, -0.28, PAD + 0.14), (gd[1] - 0.12, 0.0, door_top - 0.25), 0.1, n=6)
            hang = Matrix.Translation((ud[1] + 0.5, -0.05, sill + 0.98)) @ Matrix.Rotation(0.1, 4, "Y")          # swung back on the wall beside the hole
            b.cube(Mm["door"], hang, (0.6, 0.04, 1.9))
        # ---- inside: the floor of planks, the desk, the floor of the upper room on its beams, what hangs on the walls
        x_in, y_in = (-hw + W, hw - W), (W, d - W)
        u = x_in[0]
        while u < x_in[1] - 1e-3:
            b.box(Mm["timber"] if int(u / 0.18) % 3 else Mm["crate_b"], u + 0.004, min(u + 0.18, x_in[1]) - 0.004, y_in[0], y_in[1], PAD - 0.01, PAD + 0.018)
            u += 0.18
        k0, k1, v0, v1 = O["desk"][0] - xm, O["desk"][1] - xm, O["desk"][2], O["desk"][3]
        dz = PAD + O["desk_h"]
        b.box(Mm["door"], k0, k1, v0, v1, dz - 0.05, dz)                                                  # the desk: its top, a drawer front, its legs
        b.box(Mm["door"], k0 + 0.05, k1 - 0.05, v0 + 0.02, v1 - 0.02, dz - 0.25, dz - 0.05)
        for (a, c) in ((k0 + 0.04, v0 + 0.04), (k1 - 0.1, v0 + 0.04), (k0 + 0.04, v1 - 0.1), (k1 - 0.1, v1 - 0.1)):
            b.box(Mm["door"], a, a + 0.06, c, c + 0.06, PAD, dz - 0.25)
        b.box(Mm["timber"], x_in[0], x_in[1], y_in[0], y_in[1], sill - O["slab"], sill)                   # the floor of the upper room, as the plan's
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
