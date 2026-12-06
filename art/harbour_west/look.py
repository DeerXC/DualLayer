"""The look test of the slice (docs/SLICE.md, phase 1): one house of the harbour row by the prototype (DESIGN 6.9, 6.12), set in the blockout of the town, under
the light of the game in A (gamelight.py), seen from the first frame and from the quay.

    blender -b --python art/harbour_west/look.py -- BLOCKOUT.glb OUT.png [OUT.blend]

The house stands where the plan puts the west house of the quay row (lots.QUAY_ROW, its frame as lots.quay_frame gives it). Blender's axes are the island's (town/area.py).
Its parts are the kit's (kit.py); this file chooses them and their numbers.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamelight as GL      # noqa: E402  (the folder of this script is only on the path from here)
import kit                  # noqa: E402

# ---------------------------------------------------------------------------------------------------- the house (metres)
FRONT_O = (-17.75, -22.19)        # the front-centre of the west house on the quay (lots.quay_frame(-17.75))
ANGLE = math.atan(-0.007 * (-17.75 - 11.0))      # its turn: square to the curve of the quay
PAD = 1.0                          # the quay
W, D = 5.5, 8.5                    # front, depth
GROUND = 3.7                       # the ground floor (the arch)
STOREY = 2.95
UPPER = 4                          # floors over the ground floor
EAVE = PAD + GROUND + UPPER * STOREY
PITCH = math.radians(20.0)
OVERHANG = 0.55                    # the eave, front and back
BAYS = 2
WIN_W, WIN_H, SILL = 0.92, 1.55, 0.85
REVEAL = 0.22                      # how far a window lies back in the wall
FRAME = 0.15                       # the painted frame round a window
JITTER = 0.025                     # how far a window may stand off its grid: hand-built, not printed
ARCH_W, ARCH_SPRING = 2.7, 1.9     # the arch of the ground floor: its width and the height of its springing over the quay
SEED = 17

# ---------------------------------------------------------------------------------------------------- the palette (sRGB), DESIGN 6.9
WASH = (0.90, 0.73, 0.55)          # a pale ochre: the grade of A pushes saturation and the low sun warms it, so the wash is mixed paler than it shows
PAINT = (0.93, 0.89, 0.80)         # the painted frames and bands, a warm lime white
BASE = (0.64, 0.54, 0.44)
SHUTTER = (0.22, 0.58, 0.34)
SHUTTER_FADED = (0.34, 0.62, 0.44)
DOOR = (0.22, 0.27, 0.22)
GLASS = (0.10, 0.12, 0.15)
STONE = (0.74, 0.70, 0.63)
TILE = (0.66, 0.36, 0.24)
TILE_DARK = (0.52, 0.28, 0.20)
IRON = (0.08, 0.08, 0.09)
IRON_GREY = (0.34, 0.33, 0.31)
AWNING = ((0.20, 0.40, 0.30), (0.92, 0.89, 0.80))
GERANIUM = (0.80, 0.14, 0.17)
BOUGAINVILLEA = (0.74, 0.16, 0.48)
LEAF = (0.24, 0.40, 0.18)
LEAF_DARK = (0.16, 0.30, 0.14)
TRUNK = (0.32, 0.24, 0.17)
POT = (0.70, 0.42, 0.28)
CLOTHS = {"cloth_white": (0.92, 0.91, 0.88), "cloth_blue": (0.34, 0.48, 0.66), "cloth_rose": (0.86, 0.60, 0.58)}


def materials():
    M = dict(wash=kit.plaster("wash", WASH, seed=1.0), base=kit.plaster("base", BASE, seed=2.0, streaks=False),
             paint=kit.flat("paint", PAINT, 0.04), casing=kit.flat("casing", PAINT), shutter=kit.flat("shutter", SHUTTER, 0.07),
             shutter_b=kit.flat("shutter_b", SHUTTER_FADED, 0.07), door=kit.flat("door", DOOR, 0.10, 6.0), glass=kit.flat("glass", GLASS),
             stone=kit.flat("stone", STONE, 0.10, 6.0), tile=kit.flat("tile", TILE, 0.16, 2.5), tile_b=kit.flat("tile_b", TILE_DARK, 0.16, 2.5),
             roof_under=kit.flat("roof_under", TILE_DARK), pot=kit.flat("pot", POT, 0.08), iron=kit.flat("iron", IRON), iron_grey=kit.flat("iron_grey", IRON_GREY),
             awning=kit.stripes("awning", AWNING[0], AWNING[1], 0.25), geranium=kit.flat("geranium", GERANIUM, 0.15, 9.0),
             bougainvillea=kit.flat("bougainvillea", BOUGAINVILLEA, 0.15, 5.0), leaf=kit.flat("leaf", LEAF, 0.2, 9.0),
             leaf_dark=kit.flat("leaf_dark", LEAF_DARK, 0.25, 4.0), trunk=kit.flat("trunk", TRUNK))
    for name, colour in CLOTHS.items():
        M[name] = kit.flat(name, colour, 0.05)
    return M


def arch_points(cu, spring, r, n=16):
    return [(cu + r * math.cos(a), spring + r * math.sin(a)) for a in (math.pi * k / n for k in range(n + 1))]


def body(M, frame, windows):
    """The walls as one box, the openings cut by a boolean (a collection of closed cutters: each operand of a boolean must be a closed volume of its own)."""
    h = EAVE - PAD
    me = bpy.data.meshes.new("west_body")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, D / 2, h / 2 - 0.3)) @ Matrix.Diagonal((W, D, h + 0.6, 1)))
    bm.to_mesh(me); bm.free()
    me.materials.append(M["wash"])
    ob = bpy.data.objects.new("west_body", me)
    ob.matrix_world = frame
    bpy.context.scene.collection.objects.link(ob)
    cuts = bpy.data.collections.new("west_cuts")
    bpy.context.scene.collection.children.link(cuts)
    cuts.hide_render = True

    def cutter(name, build):
        b = bmesh.new(); build(b)
        m = bpy.data.meshes.new(name); b.to_mesh(m); b.free()
        c = bpy.data.objects.new(name, m); c.matrix_world = frame; c.display_type = "WIRE"
        cuts.objects.link(c)

    for k, (x, z, _f) in enumerate(windows):
        cutter("cut_w%d" % k, lambda b, x=x, z=z: bmesh.ops.create_cube(
            b, size=1.0, matrix=Matrix.Translation((x, (REVEAL - 0.5) / 2, z + WIN_H / 2)) @ Matrix.Diagonal((WIN_W, REVEAL + 0.5, WIN_H, 1))))
    r = ARCH_W / 2
    cutter("cut_arch", lambda b: bmesh.ops.create_cube(
        b, size=1.0, matrix=Matrix.Translation((0, 0.0, (ARCH_SPRING - 0.5) / 2)) @ Matrix.Diagonal((ARCH_W, 1.0, ARCH_SPRING + 0.5, 1))))
    cutter("cut_head", lambda b: bmesh.ops.create_cone(b, cap_ends=True, segments=32, radius1=r, radius2=r, depth=1.0,
                                                        matrix=Matrix.Translation((0, 0.0, ARCH_SPRING)) @ Matrix.Rotation(math.pi / 2, 4, "X")))
    mod = ob.modifiers.new("openings", "BOOLEAN"); mod.operand_type = "COLLECTION"; mod.collection = cuts; mod.operation = "DIFFERENCE"; mod.solver = "EXACT"
    bev = ob.modifiers.new("soft", "BEVEL"); bev.width = 0.035; bev.segments = 3; bev.limit_method = "ANGLE"
    ob.modifiers.new("normals", "WEIGHTED_NORMAL")


def ground_floor(b, M):
    """The arch: its doors of panels at the back, a painted ring with a keystone, a plaque, an awning over it and a lamp beside it."""
    r = ARCH_W / 2
    b.box(M["door"], -r, r, 0.42, 0.48, 0.0, ARCH_SPRING + r)
    b.box(M["paint"], -0.03, 0.03, 0.38, 0.42, 0.0, ARCH_SPRING)
    for s in (-1, 1):                                                                               # two leaves of three raised panels each
        u0, u1 = (0.12, r - 0.12) if s > 0 else (-r + 0.12, -0.12)
        for z0, z1 in ((0.15, 0.75), (0.9, 1.5), (1.65, ARCH_SPRING - 0.1)):
            b.box(M["door"], u0, u1, 0.37, 0.42, z0, z1)
        b.sphere(M["iron"], (s * 0.1, 0.36, 1.05), 0.035)
    pts, out = arch_points(0.0, ARCH_SPRING, r), arch_points(0.0, ARCH_SPRING, r + 0.22)
    for (ua, za), (ub, zb), (oa, ya), (ob, yb) in zip(pts, pts[1:], out, out[1:]):
        b.quad(M["paint"], [(ua, -0.006, za), (oa, -0.006, ya), (ob, -0.006, yb), (ub, -0.006, zb)])
    for s in (-1, 1):
        b.box(M["paint"], min(s * r, s * (r + 0.22)), max(s * r, s * (r + 0.22)), -0.006, 0.0, 0.9, ARCH_SPRING)
    b.box(M["paint"], -0.16, 0.16, -0.06, 0.0, ARCH_SPRING + r - 0.05, ARCH_SPRING + r + 0.3)
    b.box(M["stone"], -W / 2 + 0.35, -W / 2 + 0.85, -0.03, 0.0, 1.55, 1.85)                          # a plaque by the arch
    aw0, aw1 = GROUND - 0.25, GROUND - 0.85
    for k in range(10):                                                                             # the awning, a little bellied
        t0, t1 = k / 10, (k + 1) / 10
        sag0, sag1 = 0.06 * math.sin(math.pi * t0), 0.06 * math.sin(math.pi * t1)
        v0, v1 = -1.5 * t0, -1.5 * t1
        b.quad(M["awning"], [(-r - 0.3, v0, aw0 + (aw1 - aw0) * t0 - sag0), (r + 0.3, v0, aw0 + (aw1 - aw0) * t0 - sag0),
                             (r + 0.3, v1, aw0 + (aw1 - aw0) * t1 - sag1), (-r - 0.3, v1, aw0 + (aw1 - aw0) * t1 - sag1)])
    for k in range(12):                                                                             # its valance, cut in scallops
        u = -r - 0.3 + (ARCH_W + 0.6) * k / 12
        du = (ARCH_W + 0.6) / 12
        b.quad(M["awning"], [(u, -1.5, aw1), (u + du, -1.5, aw1), (u + du, -1.5, aw1 - 0.18), (u + du / 2, -1.5, aw1 - 0.26), (u, -1.5, aw1 - 0.18)])
    for s in (-1, 1):
        b.tube(M["iron"], (s * (r + 0.3), -1.5, aw1), (s * (r + 0.3), 0.0, aw0 + 0.1), 0.012, n=5)
    lamp_u = W / 2 - 0.6
    b.tube(M["iron"], (lamp_u, -0.02, GROUND - 0.5), (lamp_u, -0.6, GROUND - 0.4), 0.02)
    b.tube(M["iron"], (lamp_u, -0.6, GROUND - 0.4), (lamp_u, -0.6, GROUND - 0.48), 0.012)
    b.tube(M["iron"], (lamp_u, -0.6, GROUND - 0.85), (lamp_u, -0.6, GROUND - 0.5), 0.14, n=6, r2=0.08)
    b.sphere(M["paint"], (lamp_u, -0.6, GROUND - 0.78), 0.08)


def bands(b, M):
    """Painted bands: the base, a band at each floor, quoins at the corners; the stepped cornice under the eave."""
    h = EAVE - PAD
    b.box(M["base"], -W / 2, W / 2, -0.03, 0.0, -0.3, 0.9)
    for f in range(UPPER + 1):
        z = GROUND + f * STOREY - 0.12
        b.box(M["paint"], -W / 2, W / 2, -0.02, 0.0, z, z + 0.22)
    z = 0.9
    k = 0
    while z < h - 0.6:                                                                              # quoins, long and short in turn
        tall = 0.42
        for s in (-1, 1):
            reach = 0.42 if k % 2 == 0 else 0.28
            b.box(M["paint"], s * W / 2 - (reach if s > 0 else 0), s * W / 2 + (reach if s < 0 else 0), -0.012, 0.0, z, z + tall - 0.04)
        z += tall
        k += 1
    kit.cornice(b, M, W + 0.02, h)


def build_house(M, rng):
    frame = Matrix.Translation((*FRONT_O, PAD)) @ Matrix.Rotation(ANGLE, 4, "Z")
    b = kit.Builder(frame)
    xs = [W * (k + 0.5) / BAYS - W / 2 for k in range(BAYS)]
    windows = []
    for f in range(UPPER):
        for x in xs:
            windows.append((x + rng.uniform(-JITTER, JITTER), GROUND + f * STOREY + SILL + rng.uniform(-JITTER, JITTER), f))
    body(M, frame, windows)
    for k, (x, z, f) in enumerate(windows):
        state = "shut" if k % 5 == 3 else "open"
        kit.window(b, M, x, z, WIN_W, WIN_H, REVEAL, FRAME, state, rng, box=(f == 0 or k == 5))
    ground_floor(b, M)
    bands(b, M)
    h = EAVE - PAD
    kit.roof(b, M, W + 0.12, D, h, PITCH, OVERHANG, 0.07, rng)
    b.box(M["paint"], W / 2 - 1.3, W / 2 - 0.7, D * 0.6, D * 0.6 + 0.5, h, h + 2.5)                       # a chimney with a little roof of its own
    b.box(M["tile_b"], W / 2 - 1.4, W / 2 - 0.6, D * 0.6 - 0.1, D * 0.6 + 0.6, h + 2.5, h + 2.58)
    kit.downpipe(b, M, -W / 2 + 0.12, h)
    kit.bougainvillea(b, M, W / 2 - 0.25, 0.0, 0.0, GROUND + 1.9, rng, spread=1.0)
    kit.laundry(b, M, -W / 2 + 0.4, W / 2 - 0.4, GROUND + 2 * STOREY - 0.25, rng, list(CLOTHS))
    b.objects("west", smooth=("leaf", "leaf_dark", "geranium", "bougainvillea"))
    return frame


def clear_blockout_under(frame):
    """Takes out the blockout's faces of the house the new one replaces (inside its footprint and over the quay, its balcony slab with them), so that the two do
    not show through each other."""
    inv = frame.inverted()
    for ob in list(bpy.context.scene.objects):
        if ob.type != "MESH" or ob.name.split(".")[0] not in ("solid_AB", "solid_A", "overlay_AB", "overlay_A"):
            continue
        me = ob.data
        bm = bmesh.new(); bm.from_mesh(me)
        kill = []
        for f in bm.faces:
            c = inv @ (ob.matrix_world @ f.calc_center_median())
            if -W / 2 - 0.3 < c.x < W / 2 + 0.3 and -1.2 < c.y < D + 0.6 and c.z > 0.15:
                kill.append(f)
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        bm.to_mesh(me); bm.free()


def blockout_material():
    """The blockout in the colours the town file gave it (its vertex colours, linear), under the same light."""
    m = bpy.data.materials.new("blockout")
    m.use_nodes = True
    attr = m.node_tree.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Color"
    GL.finish(m, attr.outputs["Color"])
    return m


def render(out_png):
    sc = bpy.context.scene
    GL.scene(sc)
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    first = next(o for o in sc.objects if o.type == "CAMERA")
    near = bpy.data.objects.new("near", bpy.data.cameras.new("near"))       # a closer look from the quay, three quarters to the house
    near.data.lens = 28
    sc.collection.objects.link(near)
    near.location = (-5.0, -43.0, 2.2)
    near.rotation_euler = (Vector((-15.5, -21.0, 8.5)) - near.location).to_track_quat("-Z", "Y").to_euler()
    for cam, suffix in ((first, ""), (near, "_near")):
        sc.camera = cam
        sc.render.filepath = out_png.replace(".png", suffix + ".png")
        bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    blockout, out_png = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=blockout)
    mb = blockout_material()
    for ob in list(bpy.context.scene.objects):
        if ob.type == "MESH" and ob.name.split(".")[0].endswith("_B"):         # the look test is of A
            bpy.data.objects.remove(ob)
        elif ob.type == "MESH":
            ob.data.materials.clear(); ob.data.materials.append(mb)
    frame = build_house(materials(), random.Random(SEED))
    clear_blockout_under(frame)
    render(out_png)
    if len(args) > 2:
        bpy.ops.wm.save_as_mainfile(filepath=args[2])


main()
