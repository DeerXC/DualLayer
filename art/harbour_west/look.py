"""The look test of the slice (docs/SLICE.md, phase 1): the houses of the west end of the quay row by the prototype (DESIGN 6.9, 6.12), set in the blockout of
the town, under the light of the game in A (gamelight.py), seen from the first frame and from the quay.

    blender -b --python art/harbour_west/look.py -- BLOCKOUT.glb OUT.png [OUT.blend]

Each house stands where the plan puts its building of the quay row (lots.QUAY_ROW, its frame as lots.quay_frame gives it). Blender's axes are the island's
(town/area.py). The parts are the kit's (kit.py); this file chooses them and their numbers, one House for each building.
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

PAD = 1.0                          # the quay
D = 8.5                            # the depth of a building of the row (lots.terraces)
PITCH = math.radians(20.0)
OVERHANG = 0.55                    # the eave, front and back
WIN_W, WIN_H, SILL = 0.92, 1.55, 0.85
REVEAL = 0.22                      # how far a window lies back in the wall
FRAME = 0.15                       # the painted frame round a window
JITTER = 0.025                     # how far a window may stand off its grid: hand-built, not printed


class House:
    """One building of the row: where it stands (x0, x1 of lots.QUAY_ROW; the front-centre and turn of lots.quay_frame), its floors, its colours and what
    is on it. `ground` is 'shop' (one arch in the middle under an awning) or 'store' (a wide arch of plank doors to one side and a small door)."""

    def __init__(self, name, x0, x1, front_y, ground_h, storey, upper, wash, ground, seed, balcony_floor=None, west_pad=0.0, chimney_u=1.0):
        self.name, self.x0, self.x1 = name, x0, x1
        xm = (x0 + x1) / 2
        self.front = (xm, front_y)
        self.angle = math.atan(-0.007 * (xm - 11.0))           # square to the curve of the quay (lots.quay_frame)
        self.w = x1 - x0
        self.ground_h, self.storey, self.upper = ground_h, storey, upper
        self.h = ground_h + upper * storey                     # the eave over the quay
        self.wash, self.ground, self.seed = wash, ground, seed
        self.balcony_floor = balcony_floor                     # the floor whose windows are doors onto one balcony across the front
        self.west_pad = west_pad                               # how far the wall runs on to the west, into the shared wall with the next house
        self.chimney_u = chimney_u
        self.u0, self.u1 = -self.w / 2 - west_pad, self.w / 2           # the wall from end to end, the shared wall with it
        self.joined = {-1: 0.0, 1: 0.0}                        # to what height each end is a wall shared with the next house (set by join); 0: free
        self.frame = Matrix.Translation((*self.front, PAD)) @ Matrix.Rotation(self.angle, 4, "Z")


HOUSES = [                                         # the eaves as the plan has them: the west house spec.QUAY_WEST (12.5), the store QUAY_ROW_EAVE[3] (10.0)
    House("west", -20.5, -15.0, -22.19, 3.7, 2.93, 3, (0.94, 0.83, 0.58), "shop", 17),
    House("store", -14.6, -9.6, -21.17, 4.2, 2.90, 2, (0.80, 0.47, 0.42), "store", 23, balcony_floor=0, west_pad=0.5, chimney_u=-1.2),
]


def join(west, east):
    """Two houses of the row wall to wall: the shared wall is shared as high as the lower of them; above it the taller one has a free corner."""
    west.joined[1] = east.joined[-1] = min(west.h, east.h)


join(HOUSES[0], HOUSES[1])

# ---------------------------------------------------------------------------------------------------- the palette (sRGB), DESIGN 6.9
PAINT = (0.93, 0.89, 0.80)         # the painted frames and bands, a warm lime white
BASE = (0.64, 0.54, 0.44)
SHUTTER = (0.26, 0.66, 0.38)
SHUTTER_FADED = (0.38, 0.68, 0.48)
DOOR = (0.22, 0.27, 0.22)
STORE_DOOR = (0.40, 0.50, 0.56)    # the boat store's planks, a sea-faded blue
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
    """The materials the houses share; each house adds its own wash and base (house_materials)."""
    M = dict(paint=kit.flat("paint", PAINT, 0.04), casing=kit.flat("casing", PAINT), shutter=kit.flat("shutter", SHUTTER, 0.07),
             shutter_b=kit.flat("shutter_b", SHUTTER_FADED, 0.07), door=kit.flat("door", DOOR, 0.10, 6.0), store_door=kit.flat("store_door", STORE_DOOR, 0.12, 5.0),
             glass=kit.flat("glass", GLASS), stone=kit.flat("stone", STONE, 0.10, 6.0), tile=kit.flat("tile", TILE, 0.16, 2.5),
             tile_b=kit.flat("tile_b", TILE_DARK, 0.16, 2.5), roof_under=kit.flat("roof_under", TILE_DARK), pot=kit.flat("pot", POT, 0.08),
             iron=kit.flat("iron", IRON), iron_grey=kit.flat("iron_grey", IRON_GREY), awning=kit.stripes("awning", AWNING[0], AWNING[1], 0.25),
             geranium=kit.flat("geranium", GERANIUM, 0.15, 9.0), bougainvillea=kit.flat("bougainvillea", BOUGAINVILLEA, 0.15, 5.0),
             leaf=kit.flat("leaf", LEAF, 0.2, 9.0), leaf_dark=kit.flat("leaf_dark", LEAF_DARK, 0.25, 4.0), trunk=kit.flat("trunk", TRUNK))
    for name, colour in CLOTHS.items():
        M[name] = kit.flat(name, colour, 0.05)
    return M


def house_materials(M, house):
    return dict(M, wash=kit.plaster("wash_" + house.name, house.wash, seed=house.seed * 0.37),
                base=kit.plaster("base_" + house.name, BASE, seed=house.seed * 0.53, streaks=False))


def arch_points(cu, spring, r, n=16):
    return [(cu + r * math.cos(a), spring + r * math.sin(a)) for a in (math.pi * k / n for k in range(n + 1))]


# ---------------------------------------------------------------------------------------------------- the openings of a front
def openings(house, rng):
    """Where the windows, the arch and the door of a front are: windows (x, z, w, h, floor), arches (centre, width, springing), doors (centre, width, height)."""
    bays = 2
    xs = [house.w * (k + 0.5) / bays - house.w / 2 for k in range(bays)]
    windows = []
    for f in range(house.upper):
        floor = house.ground_h + f * house.storey
        for x in xs:
            jx, jz = rng.uniform(-JITTER, JITTER), rng.uniform(-JITTER, JITTER)
            if f == house.balcony_floor:                                         # a door onto the balcony: from the floor up
                windows.append((x + jx, floor + 0.05, WIN_W, WIN_H + SILL - 0.1, f))
            else:
                windows.append((x + jx, floor + SILL + jz, WIN_W, WIN_H, f))
    if house.ground == "shop":
        return windows, [(0.0, 2.7, 1.9)], []
    return windows, [(-house.w / 2 + 1.75, 3.0, 2.15)], [(house.w / 2 - 0.85, 0.9, 2.3)]


def body(M, house, windows, arches, doors):
    """The walls as one box, the openings cut by a boolean (a collection of closed cutters: each operand of a boolean must be a closed volume of its own)."""
    me = bpy.data.meshes.new(house.name + "_body")
    bm = bmesh.new()
    u0, u1 = -house.w / 2 - house.west_pad, house.w / 2
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(((u0 + u1) / 2, D / 2, house.h / 2 - 0.3)) @ Matrix.Diagonal((u1 - u0, D, house.h + 0.6, 1)))
    bm.to_mesh(me); bm.free()
    me.materials.append(M["wash"])
    ob = bpy.data.objects.new(me.name, me)
    ob.matrix_world = house.frame
    bpy.context.scene.collection.objects.link(ob)
    cuts = bpy.data.collections.new(house.name + "_cuts")
    bpy.context.scene.collection.children.link(cuts)
    cuts.hide_render = True

    def cutter(name, matrix, cone=False, r=0.0):
        b = bmesh.new()
        if cone:
            bmesh.ops.create_cone(b, cap_ends=True, segments=32, radius1=r, radius2=r, depth=1.0, matrix=matrix)
        else:
            bmesh.ops.create_cube(b, size=1.0, matrix=matrix)
        m = bpy.data.meshes.new(name); b.to_mesh(m); b.free()
        c = bpy.data.objects.new(name, m); c.matrix_world = house.frame; c.display_type = "WIRE"
        cuts.objects.link(c)

    for k, (x, z, w, h, _f) in enumerate(windows):
        cutter("%s_w%d" % (house.name, k), Matrix.Translation((x, (REVEAL - 0.5) / 2, z + h / 2)) @ Matrix.Diagonal((w, REVEAL + 0.5, h, 1)))
    for k, (cu, w, spring) in enumerate(arches):
        cutter("%s_a%d" % (house.name, k), Matrix.Translation((cu, 0.0, (spring - 0.5) / 2)) @ Matrix.Diagonal((w, 1.0, spring + 0.5, 1)))
        cutter("%s_h%d" % (house.name, k), Matrix.Translation((cu, 0.0, spring)) @ Matrix.Rotation(math.pi / 2, 4, "X"), cone=True, r=w / 2)
    for k, (cu, w, h) in enumerate(doors):
        cutter("%s_d%d" % (house.name, k), Matrix.Translation((cu, 0.1, (h - 0.5) / 2)) @ Matrix.Diagonal((w, 0.6, h + 0.5, 1)))
    mod = ob.modifiers.new("openings", "BOOLEAN"); mod.operand_type = "COLLECTION"; mod.collection = cuts; mod.operation = "DIFFERENCE"; mod.solver = "EXACT"
    bev = ob.modifiers.new("soft", "BEVEL"); bev.width = 0.035; bev.segments = 3; bev.limit_method = "ANGLE"
    ob.modifiers.new("normals", "WEIGHTED_NORMAL")


def arch_ring(b, M, cu, w, spring, rng, keystone=True):
    """The painted ring of an arch, its jambs and its keystone."""
    r = w / 2
    pts, out = arch_points(cu, spring, r), arch_points(cu, spring, r + 0.22)
    for (ua, za), (ub, zb), (oa, ya), (ob, yb) in zip(pts, pts[1:], out, out[1:]):
        b.quad(M["paint"], [(ua, -0.006, za), (oa, -0.006, ya), (ob, -0.006, yb), (ub, -0.006, zb)])
    for s in (-1, 1):
        b.box(M["paint"], cu + min(s * r, s * (r + 0.22)), cu + max(s * r, s * (r + 0.22)), -0.006, 0.0, 0.9, spring)
    if keystone:
        b.box(M["paint"], cu - 0.16, cu + 0.16, -0.06, 0.0, spring + r - 0.05, spring + r + 0.3)


def shop_front(b, M, house, arches, rng):
    """The arch of a shop: its doors of panels at the back, an awning over it and a lamp beside it."""
    cu, w, spring = arches[0]
    r = w / 2
    g = house.ground_h
    b.box(M["door"], cu - r, cu + r, 0.42, 0.48, 0.0, spring + r)
    b.box(M["paint"], cu - 0.03, cu + 0.03, 0.38, 0.42, 0.0, spring)
    for s in (-1, 1):                                                                               # two leaves of three raised panels each
        u0, u1 = (cu + 0.12, cu + r - 0.12) if s > 0 else (cu - r + 0.12, cu - 0.12)
        for z0, z1 in ((0.15, 0.75), (0.9, 1.5), (1.65, spring - 0.1)):
            b.box(M["door"], u0, u1, 0.37, 0.42, z0, z1)
        b.sphere(M["iron"], (cu + s * 0.1, 0.36, 1.05), 0.035)
    arch_ring(b, M, cu, w, spring, rng)
    b.box(M["stone"], -house.w / 2 + 0.35, -house.w / 2 + 0.85, -0.03, 0.0, 1.55, 1.85)            # a plaque by the arch
    aw0, aw1 = g - 0.25, g - 0.85
    for k in range(10):                                                                             # the awning, a little bellied
        t0, t1 = k / 10, (k + 1) / 10
        sag0, sag1 = 0.06 * math.sin(math.pi * t0), 0.06 * math.sin(math.pi * t1)
        b.quad(M["awning"], [(cu - r - 0.3, -1.5 * t0, aw0 + (aw1 - aw0) * t0 - sag0), (cu + r + 0.3, -1.5 * t0, aw0 + (aw1 - aw0) * t0 - sag0),
                             (cu + r + 0.3, -1.5 * t1, aw0 + (aw1 - aw0) * t1 - sag1), (cu - r - 0.3, -1.5 * t1, aw0 + (aw1 - aw0) * t1 - sag1)])
    du = (w + 0.6) / 12
    for k in range(12):                                                                             # its valance, cut in scallops
        u = cu - r - 0.3 + du * k
        b.quad(M["awning"], [(u, -1.5, aw1), (u + du, -1.5, aw1), (u + du, -1.5, aw1 - 0.18), (u + du / 2, -1.5, aw1 - 0.26), (u, -1.5, aw1 - 0.18)])
    for s in (-1, 1):
        b.tube(M["iron"], (cu + s * (r + 0.3), -1.5, aw1), (cu + s * (r + 0.3), 0.0, aw0 + 0.1), 0.012, n=5)
    lamp(b, M, house.w / 2 - 0.6, g)


def store_front(b, M, house, arches, doors, rng):
    """The boat store: plank doors at the back of a wide arch, a stone sill for the slip of the boats, a small door with a stone frame and pots beside it."""
    cu, w, spring = arches[0]
    r = w / 2
    kit.plank_doors(b, M, M["store_door"], cu - r, cu + r, 0.40, 0.0, spring + r, rng)
    arch_ring(b, M, cu, w, spring, rng)
    b.box(M["stone"], cu - r - 0.1, cu + r + 0.1, -0.25, 0.4, -0.05, 0.04)
    du, dw, dh = doors[0]
    b.box(M["door"], du - dw / 2, du + dw / 2, 0.34, 0.40, 0.0, dh)
    for z0, z1 in ((0.2, 1.0), (1.15, dh - 0.15)):
        b.box(M["door"], du - dw / 2 + 0.1, du + dw / 2 - 0.1, 0.31, 0.34, z0, z1)
    for (u0, u1, z0, z1) in ((du - dw / 2 - 0.16, du - dw / 2, 0.0, dh + 0.16), (du + dw / 2, du + dw / 2 + 0.16, 0.0, dh + 0.16),
                             (du - dw / 2, du + dw / 2, dh, dh + 0.16)):
        b.box(M["stone"], u0, u1, -0.04, 0.0, z0, z1)
    b.box(M["stone"], du - dw / 2 - 0.1, du + dw / 2 + 0.1, -0.30, 0.1, -0.05, 0.12)               # a step
    kit.potted(b, M, du - dw / 2 - 0.45, -0.35, 0.0, rng, 0.24, None)
    kit.potted(b, M, du + dw / 2 + 0.35, -0.3, 0.0, rng, 0.18)
    b.box(M["paint"], cu - r - 0.2, cu + r + 0.2, -0.02, 0.0, spring + r + 0.45, spring + r + 0.85)   # a painted board over the arch, for the store's name
    lamp(b, M, cu + r + 0.5, house.ground_h)


def lamp(b, M, u, g):
    b.tube(M["iron"], (u, -0.02, g - 0.5), (u, -0.6, g - 0.4), 0.02)
    b.tube(M["iron"], (u, -0.6, g - 0.4), (u, -0.6, g - 0.48), 0.012)
    b.tube(M["iron"], (u, -0.6, g - 0.85), (u, -0.6, g - 0.5), 0.14, n=6, r2=0.08)
    b.sphere(M["paint"], (u, -0.6, g - 0.78), 0.08)


def bands(b, M, house):
    """Painted bands: the base, a band at each floor and the stepped cornice, from end to end of the wall (up to the next house's wall, so that the row reads
    as one mass); quoins only where a corner is free: on a shared wall none, or only above the lower neighbour's eave."""
    u0, u1, h = house.u0, house.u1, house.h
    b.box(M["base"], u0, u1, -0.03, 0.0, -0.3, 0.9)
    for f in range(house.upper + 1):
        z = house.ground_h + f * house.storey - 0.12
        b.box(M["paint"], u0, u1, -0.02, 0.0, z, z + 0.22)
    for s, edge in ((-1, u0), (1, u1)):
        z, k = max(0.9, house.joined[s] + 0.3 if house.joined[s] else 0.9), 0
        while z < h - 0.6:                                                                          # quoins, long and short in turn
            reach = 0.42 if k % 2 == 0 else 0.28
            b.box(M["paint"], min(edge, edge - s * reach), max(edge, edge - s * reach), -0.012, 0.0, z, z + 0.38)
            z += 0.42
            k += 1
    kit.cornice(b, M, u1 - u0 + 0.02, h, centre=(u0 + u1) / 2)


def build_house(M, house):
    rng = random.Random(house.seed)
    M = house_materials(M, house)
    b = kit.Builder(house.frame)
    windows, arches, doors = openings(house, rng)
    body(M, house, windows, arches, doors)
    for k, (x, z, w, h, f) in enumerate(windows):
        state = "shut" if (k + house.seed) % 5 == 3 else "open"
        kit.window(b, M, x, z, w, h, REVEAL, FRAME, state, rng, box=(f == 0 or k == 5) and f != house.balcony_floor)
    if house.balcony_floor is not None:
        kit.balcony(b, M, -house.w / 2 + 0.35, house.w / 2 - 0.35, house.ground_h + house.balcony_floor * house.storey, rng=rng)
    if house.ground == "shop":
        shop_front(b, M, house, arches, rng)
    else:
        store_front(b, M, house, arches, doors, rng)
    bands(b, M, house)
    h = house.h
    kit.roof(b, M, house.u1 - house.u0 + 0.12, D, h, PITCH, OVERHANG, 0.07, rng, centre=(house.u0 + house.u1) / 2)
    cu = house.chimney_u
    b.box(M["paint"], cu - 0.3, cu + 0.3, D * 0.6, D * 0.6 + 0.5, h, h + 2.5)                       # a chimney with a little roof of its own
    b.box(M["tile_b"], cu - 0.4, cu + 0.4, D * 0.6 - 0.1, D * 0.6 + 0.6, h + 2.5, h + 2.58)
    if house.name == "west":
        kit.downpipe(b, M, -house.w / 2 + 0.12, h)
        kit.bougainvillea(b, M, house.w / 2 - 0.25, 0.0, 0.0, house.ground_h + 1.9, rng, spread=1.0)
        kit.laundry(b, M, -house.w / 2 + 0.4, house.w / 2 - 0.4, house.ground_h + 2 * house.storey - 0.25, rng, list(CLOTHS))
    else:
        kit.downpipe(b, M, house.u0 + 0.06, h)                                                   # on the line of the shared wall: it hides the joint
    b.objects(house.name, smooth=("leaf", "leaf_dark", "geranium", "bougainvillea"))


def clear_blockout_under(house):
    """Takes out the blockout's faces of the building the house replaces (inside its footprint and over the quay, a balcony slab with them), so that the
    two do not show through each other."""
    inv = house.frame.inverted()
    for ob in list(bpy.context.scene.objects):
        if ob.type != "MESH" or ob.name.split(".")[0] not in ("solid_AB", "solid_A", "overlay_AB", "overlay_A"):
            continue
        me = ob.data
        bm = bmesh.new(); bm.from_mesh(me)
        kill = []
        for f in bm.faces:
            c = inv @ (ob.matrix_world @ f.calc_center_median())
            if house.u0 - 0.3 < c.x < house.u1 + 0.3 and -1.2 < c.y < D + 0.6 and c.z > 0.15:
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
    near = bpy.data.objects.new("near", bpy.data.cameras.new("near"))       # a closer look from the quay, three quarters to the two houses
    near.data.lens = 26
    sc.collection.objects.link(near)
    near.location = (-3.5, -43.0, 2.2)
    near.rotation_euler = (Vector((-14.5, -21.0, 8.0)) - near.location).to_track_quat("-Z", "Y").to_euler()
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
    M = materials()
    for house in HOUSES:
        build_house(M, house)
        clear_blockout_under(house)
    render(out_png)
    if len(args) > 2:
        bpy.ops.wm.save_as_mainfile(filepath=args[2])


main()
