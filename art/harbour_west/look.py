"""The look test of the slice (docs/SLICE.md, phase 1): one house of the harbour row by the prototype (DESIGN 6.9, 6.12), set in the blockout of the town and seen from the
first frame, rendered in Eevee under the sun of A.

    blender -b --python art/harbour_west/look.py -- BLOCKOUT.glb OUT.png [OUT.blend]

The house stands where the plan puts the west house of the quay row (lots.QUAY_ROW, its frame as lots.quay_frame gives it). Blender's axes are the island's (town/area.py).
Detail flatter than 8 cm is painted: here it is thin geometry in a flat colour (frames, bands, the ring of the arch), to be baked into the texture of the house later.
"""
import math
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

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
ARCH_W, ARCH_SPRING = 2.7, 1.9     # the arch of the ground floor: its width and the height of its springing over the quay

# ---------------------------------------------------------------------------------------------------- the palette (sRGB), DESIGN 6.9
WASH = (0.90, 0.64, 0.30)          # ochre
PAINT = (0.97, 0.93, 0.83)         # the painted frames and bands
BASE = (0.62, 0.50, 0.38)
SHUTTER = (0.16, 0.40, 0.27)
DOOR = (0.20, 0.25, 0.20)
GLASS = (0.10, 0.12, 0.16)
STONE = (0.78, 0.74, 0.68)
TILE = (0.70, 0.36, 0.22)
IRON = (0.08, 0.08, 0.09)
AWNING = ((0.16, 0.42, 0.30), (0.95, 0.92, 0.84))
GERANIUM = (0.86, 0.12, 0.16)
LEAF = (0.22, 0.42, 0.18)

SUN_ELEVATION = 14.0               # the sun of A (tools/map/dlt.py A_SUN_ELEVATION, A_SUN_FROM): south-west, low
SUN_FROM = (-0.770, -0.638)
SUN_COLOUR = (1.06, 0.86, 0.64)


def lin(c):
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


# ---------------------------------------------------------------------------------------------------- materials
def material(name, colour, rough=0.85, noise=0.0, foot=False, stripes=None, metal=0.0):
    """A material of a flat colour; `noise` varies it a little (lime wash), `foot` darkens it toward the ground, `stripes` (two colours, width) paints stripes along x."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if stripes:
        tex = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tex.outputs["Object"], sep.inputs[0])
        mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 1.0 / stripes[2]
        nt.links.new(sep.outputs[0], mul.inputs[0])
        fr = nt.nodes.new("ShaderNodeMath"); fr.operation = "PINGPONG"; fr.inputs[1].default_value = 1.0
        nt.links.new(mul.outputs[0], fr.inputs[0])
        st = nt.nodes.new("ShaderNodeMath"); st.operation = "GREATER_THAN"; st.inputs[1].default_value = 0.5
        nt.links.new(fr.outputs[0], st.inputs[0])
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs[6].default_value = (*lin(stripes[0]), 1); mix.inputs[7].default_value = (*lin(stripes[1]), 1)
        nt.links.new(st.outputs[0], mix.inputs[0])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        return m
    col_out = None
    if noise or foot:
        tex = nt.nodes.new("ShaderNodeTexCoord")
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
        a = tuple(v * (1 - noise) for v in lin(colour)); b = tuple(min(1.0, v * (1 + noise)) for v in lin(colour))
        mix.inputs[6].default_value = (*a, 1); mix.inputs[7].default_value = (*b, 1)
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.7; nz.inputs["Detail"].default_value = 4.0
        nt.links.new(tex.outputs["Object"], nz.inputs["Vector"])
        nt.links.new(nz.outputs["Fac"], mix.inputs[0])
        col_out = mix.outputs[2]
        if foot:                                                         # a wall a little darker at its foot (DESIGN 6.9)
            sep = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(tex.outputs["Object"], sep.inputs[0])
            rng = nt.nodes.new("ShaderNodeMapRange")
            rng.inputs["From Min"].default_value = 0.0; rng.inputs["From Max"].default_value = 4.0
            rng.inputs["To Min"].default_value = 0.78; rng.inputs["To Max"].default_value = 1.0
            nt.links.new(sep.outputs[2], rng.inputs["Value"])
            dark = nt.nodes.new("ShaderNodeMix"); dark.data_type = "RGBA"; dark.blend_type = "MULTIPLY"
            dark.inputs[0].default_value = 1.0
            nt.links.new(col_out, dark.inputs[6])
            cr = nt.nodes.new("ShaderNodeCombineColor")
            for k in range(3):
                nt.links.new(rng.outputs[0], cr.inputs[k])
            nt.links.new(cr.outputs[0], dark.inputs[7])
            col_out = dark.outputs[2]
        nt.links.new(col_out, bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*lin(colour), 1)
    return m


# ---------------------------------------------------------------------------------------------------- geometry
class Builder:
    """Boxes and quads into one bmesh per material, in the frame of the house: u along the front (its middle 0), v into the hill (the front 0), z over the quay."""

    def __init__(self):
        self.meshes = {}

    def bm(self, mat):
        if mat not in self.meshes:
            self.meshes[mat] = bmesh.new()
        return self.meshes[mat]

    def box(self, mat, u0, u1, v0, v1, z0, z1, rot=None):
        bm = self.bm(mat)
        m = Matrix.Translation(((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2))
        if rot is not None:
            m = m @ rot
        bmesh.ops.create_cube(bm, size=1.0, matrix=m @ Matrix.Diagonal((u1 - u0, v1 - v0, z1 - z0, 1.0)))

    def quad(self, mat, pts):
        bm = self.bm(mat)
        vs = [bm.verts.new(p) for p in pts]
        bm.faces.new(vs)

    def tube(self, mat, a, b, r, n=6):
        bm = self.bm(mat)
        a, b = Vector(a), Vector(b)
        d = b - a
        rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r, depth=d.length, matrix=Matrix.Translation((a + b) / 2) @ rot)

    def sphere(self, mat, c, r):
        bmesh.ops.create_icosphere(self.bm(mat), subdivisions=1, radius=r, matrix=Matrix.Translation(c))

    def objects(self, name, frame):
        out = []
        for mat, bm in self.meshes.items():
            me = bpy.data.meshes.new("%s_%s" % (name, mat.name))
            bm.to_mesh(me); bm.free()
            me.materials.append(mat)
            ob = bpy.data.objects.new(me.name, me)
            ob.matrix_world = frame
            bpy.context.scene.collection.objects.link(ob)
            out.append(ob)
        return out


def arch_points(cu, spring, r, n=16):
    return [(cu + r * math.cos(a), spring + r * math.sin(a)) for a in (math.pi * k / n for k in range(n + 1))]


def build_house(M):
    frame = Matrix.Translation((*FRONT_O, PAD)) @ Matrix.Rotation(ANGLE, 4, "Z")
    hb = Builder()
    h = EAVE - PAD
    # the body, the openings cut by a boolean: windows in a strict grid, the arch of the ground floor
    me = bpy.data.meshes.new("west_body")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, D / 2, h / 2 - 0.3)) @ Matrix.Diagonal((W, D, h + 0.6, 1)))
    bm.to_mesh(me); bm.free()
    me.materials.append(M["wash"])
    body = bpy.data.objects.new("west_body", me)
    body.matrix_world = frame
    bpy.context.scene.collection.objects.link(body)
    cuts = bpy.data.collections.new("west_cuts")                    # one closed cutter for each opening: a boolean wants each operand a closed volume of its own
    bpy.context.scene.collection.children.link(cuts)
    cuts.hide_render = True

    def cutter(name, build):
        bm2 = bmesh.new(); build(bm2)
        me2 = bpy.data.meshes.new(name); bm2.to_mesh(me2); bm2.free()
        ob2 = bpy.data.objects.new(name, me2); ob2.matrix_world = frame; ob2.display_type = "WIRE"
        cuts.objects.link(ob2)

    xs = [W * (k + 0.5) / BAYS - W / 2 for k in range(BAYS)]
    windows = []
    for f in range(UPPER):
        z = GROUND + f * STOREY + SILL
        for x in xs:
            windows.append((x, z, f))
            cutter("cut_w%d_%d" % (f, len(windows)), lambda b, x=x, z=z: bmesh.ops.create_cube(b, size=1.0, matrix=Matrix.Translation((x, (REVEAL - 0.5) / 2, z + WIN_H / 2)) @ Matrix.Diagonal((WIN_W, REVEAL + 0.5, WIN_H, 1))))
    r = ARCH_W / 2

    def arch_cut(b):
        bmesh.ops.create_cube(b, size=1.0, matrix=Matrix.Translation((0, 0.0, (ARCH_SPRING - 0.5) / 2)) @ Matrix.Diagonal((ARCH_W, 1.0, ARCH_SPRING + 0.5, 1)))
    cutter("cut_arch", arch_cut)
    cutter("cut_head", lambda b: bmesh.ops.create_cone(b, cap_ends=True, segments=32, radius1=r, radius2=r, depth=1.0,
                                                        matrix=Matrix.Translation((0, 0.0, ARCH_SPRING)) @ Matrix.Rotation(math.pi / 2, 4, "X")))
    mod = body.modifiers.new("openings", "BOOLEAN"); mod.operand_type = "COLLECTION"; mod.collection = cuts; mod.operation = "DIFFERENCE"; mod.solver = "EXACT"
    bev = body.modifiers.new("soft", "BEVEL"); bev.width = 0.035; bev.segments = 3; bev.limit_method = "ANGLE"
    body.modifiers.new("normals", "WEIGHTED_NORMAL")

    # the backs of the openings: glass and its white casing; the doors of the arch
    for x, z, f in windows:
        hb.box(M["glass"], x - WIN_W / 2, x + WIN_W / 2, REVEAL - 0.02, REVEAL + 0.02, z, z + WIN_H)
        hb.box(M["paint"], x - 0.03, x + 0.03, REVEAL - 0.05, REVEAL - 0.01, z, z + WIN_H)                  # the mullion
        hb.box(M["paint"], x - WIN_W / 2, x + WIN_W / 2, REVEAL - 0.05, REVEAL - 0.01, z + WIN_H * 0.62, z + WIN_H * 0.62 + 0.05)
        hb.box(M["stone"], x - WIN_W / 2 - 0.08, x + WIN_W / 2 + 0.08, -0.07, REVEAL, z - 0.06, z)           # the sill
        # the painted frame and its little cornice
        for (u0, u1, z0, z1) in ((x - WIN_W / 2 - FRAME, x - WIN_W / 2, z - FRAME, z + WIN_H + FRAME), (x + WIN_W / 2, x + WIN_W / 2 + FRAME, z - FRAME, z + WIN_H + FRAME),
                                 (x - WIN_W / 2, x + WIN_W / 2, z + WIN_H, z + WIN_H + FRAME), (x - WIN_W / 2, x + WIN_W / 2, z - FRAME, z)):
            hb.box(M["paint"], u0, u1, -0.006, 0.0, z0, z1)
        hb.box(M["paint"], x - WIN_W / 2 - FRAME - 0.06, x + WIN_W / 2 + FRAME + 0.06, -0.07, 0.0, z + WIN_H + FRAME, z + WIN_H + FRAME + 0.09)
        # green louvred shutters, folded back on the wall (one window in five shut)
        shut = (f * BAYS + xs.index(x)) % 5 == 3
        leaf_w = WIN_W / 2
        for side in (-1, 1):
            if shut:
                u0 = x + (0 if side > 0 else -leaf_w); v0 = REVEAL - 0.09
            else:
                u0 = x + side * (WIN_W / 2 + FRAME) + (0 if side > 0 else -leaf_w); v0 = -0.05
            u1 = u0 + leaf_w
            hb.box(M["shutter"], u0, u1, v0, v0 + 0.035, z, z + 0.05)
            hb.box(M["shutter"], u0, u1, v0, v0 + 0.035, z + WIN_H - 0.05, z + WIN_H)
            hb.box(M["shutter"], u0, u0 + 0.05, v0, v0 + 0.035, z, z + WIN_H)
            hb.box(M["shutter"], u1 - 0.05, u1, v0, v0 + 0.035, z, z + WIN_H)
            for k in range(13):                                                                           # the louvres
                zz = z + 0.09 + k * (WIN_H - 0.16) / 12
                hb.box(M["shutter"], u0 + 0.05, u1 - 0.05, v0 + 0.004, v0 + 0.031, zz, zz + 0.05, Matrix.Rotation(math.radians(-35), 4, "X"))
        if f == 0:                                                                                          # window boxes of geraniums on the first floor
            hb.box(M["tile"], x - 0.5, x + 0.5, -0.32, -0.07, z - 0.02, z + 0.18)
            for k in range(15):
                a = k * 2.399
                pu = x - 0.42 + (k / 14) * 0.84
                pv = -0.2 + 0.07 * math.sin(a)
                hb.sphere(M["leaf"], (pu, pv, z + 0.26 + 0.05 * math.cos(a * 1.3)), 0.1)
                if k % 2 == 0:
                    hb.sphere(M["geranium"], (pu + 0.02, pv - 0.06, z + 0.36 + 0.04 * math.sin(a)), 0.075)
    hb.box(M["door"], -r, r, 0.42, 0.48, 0.0, ARCH_SPRING + r)                                             # the doors at the back of the arch
    hb.box(M["paint"], -0.03, 0.03, 0.38, 0.42, 0.0, ARCH_SPRING)
    for zz in (0.6, 1.4):
        for s in (-1, 1):
            hb.box(M["door"], s * 0.15 if s > 0 else -r + 0.15, r - 0.15 if s > 0 else -0.15, 0.38, 0.42, zz, zz + 0.5)
    pts = arch_points(0.0, ARCH_SPRING, r + 0.0)
    out_pts = arch_points(0.0, ARCH_SPRING, r + 0.22)
    for (ua, za), (ub, zb), (oa, ya), (ob, yb) in zip(pts, pts[1:], out_pts, out_pts[1:]):                 # the painted ring of the arch
        hb.quad(M["paint"], [(ua, -0.006, za), (oa, -0.006, ya), (ob, -0.006, yb), (ub, -0.006, zb)])
    hb.box(M["paint"], -r - 0.22, -r, -0.006, 0.0, 0.9, ARCH_SPRING)
    hb.box(M["paint"], r, r + 0.22, -0.006, 0.0, 0.9, ARCH_SPRING)
    hb.box(M["paint"], -0.16, 0.16, -0.05, 0.0, ARCH_SPRING + r - 0.05, ARCH_SPRING + r + 0.3)              # the keystone

    # painted bands: the base, a band at each floor, the corners
    hb.box(M["base"], -W / 2, W / 2, -0.008, 0.0, -0.3, 0.9)
    for f in range(UPPER + 1):
        z = GROUND + f * STOREY - 0.12
        hb.box(M["paint"], -W / 2, W / 2, -0.008, 0.0, z, z + 0.22)
    for s in (-1, 1):
        hb.box(M["paint"], s * W / 2 - (0.34 if s > 0 else 0), s * W / 2 + (0.34 if s < 0 else 0), -0.008, 0.0, 0.9, h)
    hb.box(M["paint"], -W / 2, W / 2, -0.14, 0.0, h - 0.34, h)                                               # the cornice under the eave

    # the roof: low pitch, its ridge along the front and a little sagging, a deep eave front and back
    rise = (D / 2 + OVERHANG) * math.tan(PITCH)
    for v_edge, v_ridge in ((-OVERHANG, D / 2), (D + OVERHANG, D / 2)):
        n = 8
        for k in range(n):
            ua, ub = -W / 2 - 0.05 + (W + 0.1) * k / n, -W / 2 - 0.05 + (W + 0.1) * (k + 1) / n
            sag_a = 0.07 * math.sin(math.pi * k / n); sag_b = 0.07 * math.sin(math.pi * (k + 1) / n)
            hb.quad(M["roof"], [(ua, v_edge, h - sag_a * 0.4), (ub, v_edge, h - sag_b * 0.4), (ub, v_ridge, h + rise - sag_b), (ua, v_ridge, h + rise - sag_a)])
    hb.box(M["roof"], -W / 2 - 0.05, W / 2 + 0.05, -OVERHANG - 0.02, -OVERHANG + 0.03, h - 0.12, h + 0.02)   # the edge of the eave
    hb.box(M["paint"], W / 2 - 1.3, W / 2 - 0.7, D * 0.6, D * 0.6 + 0.5, h, h + rise + 0.9)                  # a chimney
    hb.box(M["tile"], W / 2 - 1.38, W / 2 - 0.62, D * 0.6 - 0.08, D * 0.6 + 0.58, h + rise + 0.9, h + rise + 1.0)

    # an awning over the arch, striped, and a lamp on a bracket
    aw0, aw1 = GROUND - 0.25, GROUND - 0.85
    hb.quad(M["awning"], [(-r - 0.3, 0.0, aw0), (r + 0.3, 0.0, aw0), (r + 0.3, -1.5, aw1), (-r - 0.3, -1.5, aw1)])
    hb.quad(M["awning"], [(-r - 0.3, -1.5, aw1), (r + 0.3, -1.5, aw1), (r + 0.3, -1.5, aw1 - 0.25), (-r - 0.3, -1.5, aw1 - 0.25)])
    hb.tube(M["iron"], (W / 2 - 0.6, -0.02, GROUND - 0.5), (W / 2 - 0.6, -0.6, GROUND - 0.4), 0.02)
    hb.box(M["iron"], W / 2 - 0.72, W / 2 - 0.48, -0.72, -0.48, GROUND - 0.85, GROUND - 0.45)
    hb.objects("west", frame)
    return frame


def clear_blockout_under(frame):
    """Takes out the blockout's faces of the house the new one replaces (inside its footprint and over the quay), so that the two do not show through each other."""
    inv = frame.inverted()
    for ob in list(bpy.context.scene.objects):
        if ob.type != "MESH" or not ob.name.split(".")[0] in ("solid_AB", "solid_A", "overlay_AB", "overlay_A"):
            continue
        me = ob.data
        bm = bmesh.new(); bm.from_mesh(me)
        kill = []
        for f in bm.faces:
            c = inv @ (ob.matrix_world @ f.calc_center_median())
            if -W / 2 - 0.3 < c.x < W / 2 + 0.3 and -0.6 < c.y < D + 0.6 and c.z > 0.15:
                kill.append(f)
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        bm.to_mesh(me); bm.free()


def blockout_material():
    """The blockout drawn in the colours the town file gave it (its vertex colours), dulled a little so that the new house is what is judged."""
    m = bpy.data.materials.new("blockout")
    m.use_nodes = True
    nt = m.node_tree
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Color"
    hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = 0.8
    nt.links.new(attr.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    return m


def light_and_render(out_png):
    sc = bpy.context.scene
    for name in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = name
            break
        except TypeError:
            continue
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.exposure = -0.6
    e = math.radians(SUN_ELEVATION)
    to_sun = Vector((SUN_FROM[0] * math.cos(e) / math.hypot(*SUN_FROM), SUN_FROM[1] * math.cos(e) / math.hypot(*SUN_FROM), math.sin(e)))
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 4.5; sun.data.color = SUN_COLOUR[:3] if max(SUN_COLOUR) <= 1 else tuple(c / max(SUN_COLOUR) for c in SUN_COLOUR)
    sun.data.angle = math.radians(1.5)
    sun.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(sun)
    world = bpy.data.worlds.new("sky"); sc.world = world; world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    sky = world.node_tree.nodes.new("ShaderNodeTexSky")
    try:
        sky.sky_type = "NISHITA"
        sky.sun_elevation = e; sky.sun_rotation = math.atan2(to_sun.x, to_sun.y)
    except (TypeError, AttributeError):
        pass
    world.node_tree.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.45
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
    blockout, out_png = args[0], args[1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=blockout)
    mb = blockout_material()
    for ob in list(bpy.context.scene.objects):
        if ob.type == "MESH" and ob.name.split(".")[0].endswith("_B"):         # the look test is of A
            bpy.data.objects.remove(ob)
        elif ob.type == "MESH":
            ob.data.materials.clear(); ob.data.materials.append(mb)
    M = dict(wash=material("wash", WASH, noise=0.09, foot=True), paint=material("paint", PAINT, noise=0.03), base=material("base", BASE, noise=0.06),
             shutter=material("shutter", SHUTTER, rough=0.6), door=material("door", DOOR, rough=0.6), glass=material("glass", GLASS, rough=0.15),
             stone=material("stone", STONE, noise=0.05), tile=material("tile", TILE, noise=0.08), roof=material("roof", TILE, noise=0.1),
             iron=material("iron", IRON, rough=0.4, metal=0.6), awning=material("awning", AWNING[0], stripes=(AWNING[0], AWNING[1], 0.25)),
             geranium=material("geranium", GERANIUM, rough=0.7), leaf=material("leaf", LEAF, rough=0.8))
    frame = build_house(M)
    clear_blockout_under(frame)
    light_and_render(out_png)
    if len(args) > 2:
        bpy.ops.wm.save_as_mainfile(filepath=args[2])


main()
