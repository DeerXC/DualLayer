"""The kit of the slice (docs/ARCHITECTURE.md, Hand-made art): the parts a house of the harbour row is made of, by the stylised prototype (DESIGN 6.9, 6.12).

Every part is built in the frame of its house: u along the front (its middle 0), v into the hill (the face of the wall 0, out of it negative), z over the quay. A part
takes a Builder, the house's materials M and its own numbers; what varies from house to house comes from the house's own random generator, so that a house keeps
its look when another changes. Relief of 8 cm or more is geometry; painted things are thin plates in a flat colour, to be baked into the house's texture.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import gamelight as GL


# ---------------------------------------------------------------------------------------------------- materials
# the materials whose faces take the occlusion map (tools/art/export.py): the large faces, where a darker foot, reveal or eave shows: walls, the undersides
# of the eaves, steps, doors. The many small boxes (tiles, painted frames, sills, louvres, leaves, iron) would fill the map with the margins of their islands
# and are finer than its pixels; they do without it.
MAPPED = ("wash", "base", "roof_under", "step", "door", "store_door", "rubble", "terrace")


def sides(m, both):
    """One side (the back face culled, as the game draws a closed mesh) or both (a sheet); the exporter writes it as glTF doubleSided. Also marks whether the
    material's faces take the occlusion map ("occlusion", by MAPPED)."""
    m.use_backface_culling = not both
    m["occlusion"] = m.name.startswith(MAPPED)


def plaster(name, colour, seed=0.0, foot=True, streaks=True):
    """Lime wash, all in the colour (what a texture can carry): a large and a small mottle, rain streaks under the sills, darker at the foot, lighter at the top."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N = GL.Nodes(m.node_tree)
    co = N.new("ShaderNodeTexCoord").outputs["Object"]
    co = N.vmath("ADD", co, (seed * 13.1, seed * 7.7, 0.0))
    big = N.new("ShaderNodeTexNoise", Vector=co, Scale=0.45, Detail=3.0).outputs["Fac"]
    small = N.new("ShaderNodeTexNoise", Vector=co, Scale=5.0, Detail=2.0).outputs["Fac"]
    base = GL.lin(colour)
    c = N.mix(big, tuple(v * 0.90 for v in base), tuple(min(1.0, v * 1.07) for v in base))
    c = N.vmath("MULTIPLY", c, N.mix(small, (0.965, 0.965, 0.965), (1.03, 1.03, 1.03)))
    sep = N.new("ShaderNodeSeparateXYZ", Vector=N.new("ShaderNodeTexCoord").outputs["Object"])
    z = sep.outputs["Z"]
    if streaks:                                                                   # long thin stains, running down
        st = N.new("ShaderNodeTexNoise", Vector=N.vmath("MULTIPLY", co, (7.0, 7.0, 0.35)), Scale=1.0, Detail=1.0).outputs["Fac"]
        dark = N.math("MULTIPLY", N.smooth(st, 0.55, 0.75), 0.08)
        c = N.scale(c, N.math("SUBTRACT", 1.0, dark))
    if foot:
        c = N.scale(c, N.new("ShaderNodeMapRange", Value=z, **{"From Min": -0.3, "From Max": 3.0, "To Min": 0.74, "To Max": 1.0}).outputs["Result"])
        c = N.scale(c, N.new("ShaderNodeMapRange", Value=z, **{"From Min": 6.0, "From Max": 16.0, "To Min": 1.0, "To Max": 1.05}).outputs["Result"])
    GL.finish(m, c)
    sides(m, False)
    m["albedo"] = list(colour)                     # the colour the game is given (sRGB) until the textures carry the variation (docs/ARCHITECTURE.md, Hand-made art)
    return m


def flat(name, colour, vary=0.0, scale=3.0, both=False):
    """A colour, varied a little by a noise (paint, wood, stone, tiles); `both`: a thin surface seen from both sides (cloth, the underside of an eave)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N = GL.Nodes(m.node_tree)
    base = GL.lin(colour)
    if vary:
        n = N.new("ShaderNodeTexNoise", Vector=N.new("ShaderNodeTexCoord").outputs["Object"], Scale=scale, Detail=2.0).outputs["Fac"]
        c = N.mix(n, tuple(v * (1 - vary) for v in base), tuple(min(1.0, v * (1 + vary)) for v in base))
    else:
        rgb = N.new("ShaderNodeRGB"); rgb.outputs[0].default_value = (*base, 1.0)
        c = rgb.outputs[0]
    GL.finish(m, c)
    sides(m, both)
    m["albedo"] = list(colour)
    return m


def stripes(name, a, b, width, both=True):
    """Stripes across x of the object, `width` metres each (an awning: a sheet, seen from both sides)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N = GL.Nodes(m.node_tree)
    x = N.new("ShaderNodeSeparateXYZ", Vector=N.new("ShaderNodeTexCoord").outputs["Object"]).outputs["X"]
    band = N.math("GREATER_THAN", N.math("PINGPONG", N.math("DIVIDE", x, width), 1.0), 0.5)
    GL.finish(m, N.mix(band, GL.lin(a), GL.lin(b)))
    sides(m, both)
    m["albedo"] = [(x + y) / 2 for x, y in zip(a, b)]
    return m


# ---------------------------------------------------------------------------------------------------- the builder
class Builder:
    """Boxes, quads, tubes and spheres into one bmesh per material, then one object per material in the frame of the house."""

    def __init__(self, frame):
        self.frame = frame
        self.meshes = {}

    def bm(self, mat):
        if mat not in self.meshes:
            self.meshes[mat] = bmesh.new()
        return self.meshes[mat]

    def cube(self, mat, matrix, size):
        """A box of `size` (u, v, z) whose middle and turn are `matrix`."""
        bmesh.ops.create_cube(self.bm(mat), size=1.0, matrix=matrix @ Matrix.Diagonal((*size, 1.0)))

    def box(self, mat, u0, u1, v0, v1, z0, z1):
        self.cube(mat, Matrix.Translation(((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)), (u1 - u0, v1 - v0, z1 - z0))

    def quad(self, mat, pts):
        bm = self.bm(mat)
        bm.faces.new([bm.verts.new(p) for p in pts])

    def tube(self, mat, a, b, r, n=8, r2=None):
        a, b = Vector(a), Vector(b)
        d = b - a
        rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(self.bm(mat), cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=d.length,
                              matrix=Matrix.Translation((a + b) / 2) @ rot)

    def sphere(self, mat, c, r, subdiv=1):
        bmesh.ops.create_icosphere(self.bm(mat), subdivisions=subdiv, radius=r, matrix=Matrix.Translation(c))

    def objects(self, name, smooth=(), moment="AB"):
        """One object for each material, in the frame; `moment` ('A', 'B' or 'AB') is the moments it is in (tools/art/export.py)."""
        out = []
        for mat, bm in self.meshes.items():
            me = bpy.data.meshes.new("%s_%s" % (name, mat.name))
            bm.to_mesh(me); bm.free()
            me.materials.append(mat)
            if mat.name in smooth:
                for p in me.polygons:
                    p.use_smooth = True
            ob = bpy.data.objects.new(me.name, me)
            ob.matrix_world = self.frame
            ob["moment"] = moment
            bpy.context.scene.collection.objects.link(ob)
            out.append(ob)
        self.meshes = {}
        return out


# ---------------------------------------------------------------------------------------------------- walls and arches
def arch_points(cu, spring, r, n=16):
    return [(cu + r * math.cos(a), spring + r * math.sin(a)) for a in (math.pi * k / n for k in range(n + 1))]


def cut_block(name, mat, frame, u0, u1, v0, v1, z0, z1, cuts, moment="AB"):
    """A block of wall from (u0, v0, z0) to (u1, v1, z1) in `frame`, its openings cut by a boolean, softened by a bevel. `cuts`: (matrix, r) of each
    opening, a unit cube (r 0) or a cylinder of radius r along z, both turned and sized by the matrix. The cutters are a collection of closed objects: each
    operand of a boolean must be a closed volume of its own (one mesh of overlapping cutters makes the solver drop the wall)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((u1 - u0, v1 - v0, z1 - z0, 1)))
    bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.matrix_world = frame
    ob["moment"] = moment
    bpy.context.scene.collection.objects.link(ob)
    coll = bpy.data.collections.new(name + "_cuts")
    bpy.context.scene.collection.children.link(coll)
    coll.hide_render = True
    for k, (matrix, r) in enumerate(cuts):
        c = bmesh.new()
        if r:
            bmesh.ops.create_cone(c, cap_ends=True, segments=32, radius1=r, radius2=r, depth=1.0, matrix=matrix)
        else:
            bmesh.ops.create_cube(c, size=1.0, matrix=matrix)
        m = bpy.data.meshes.new("%s_cut%d" % (name, k)); c.to_mesh(m); c.free()
        o = bpy.data.objects.new(m.name, m); o.matrix_world = frame; o.display_type = "WIRE"
        coll.objects.link(o)
    mod = ob.modifiers.new("openings", "BOOLEAN"); mod.operand_type = "COLLECTION"; mod.collection = coll; mod.operation = "DIFFERENCE"; mod.solver = "EXACT"
    bev = ob.modifiers.new("soft", "BEVEL"); bev.width = 0.035; bev.segments = 3; bev.limit_method = "ANGLE"
    ob.modifiers.new("normals", "WEIGHTED_NORMAL")
    return ob


def arch_cuts(cu, w, spring, foot, v0, v1):
    """The cutters of a round arch from `foot` up, through the wall from v0 to v1: a box to the springing and a cylinder over it."""
    vm, dv = (v0 + v1) / 2, v1 - v0
    return [(Matrix.Translation((cu, vm, (spring + foot) / 2)) @ Matrix.Diagonal((w, dv, spring - foot, 1)), 0.0),
            (Matrix.Translation((cu, vm, spring)) @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Diagonal((1, 1, dv, 1)), w / 2)]


def arch_ring(b, M, cu, w, spring, rng, keystone=True, foot=0.9):
    """The painted ring of an arch, its jambs from `foot` and its keystone."""
    r = w / 2
    pts, out = arch_points(cu, spring, r), arch_points(cu, spring, r + 0.22)
    for (ua, za), (ub, zb), (oa, ya), (ob, yb) in zip(pts, pts[1:], out, out[1:]):
        b.quad(M["paint"], [(ua, -0.006, za), (oa, -0.006, ya), (ob, -0.006, yb), (ub, -0.006, zb)])
    for s in (-1, 1):
        b.box(M["paint"], cu + min(s * r, s * (r + 0.22)), cu + max(s * r, s * (r + 0.22)), -0.006, 0.0, foot, spring)
    if keystone:
        b.box(M["paint"], cu - 0.16, cu + 0.16, -0.06, 0.0, spring + r - 0.05, spring + r + 0.3)


def wall_lamp(b, M, u, g):
    """A lantern on an iron arm over a door, its foot at g - 0.5 on the wall."""
    b.tube(M["iron"], (u, -0.02, g - 0.5), (u, -0.6, g - 0.4), 0.02)
    b.tube(M["iron"], (u, -0.6, g - 0.4), (u, -0.6, g - 0.48), 0.012)
    b.tube(M["iron"], (u, -0.6, g - 0.85), (u, -0.6, g - 0.5), 0.14, n=6, r2=0.08)
    b.sphere(M["paint"], (u, -0.6, g - 0.78), 0.08)


# ---------------------------------------------------------------------------------------------------- parts
def window(b, M, x, z, w, h, reveal, frame, shutters, rng, box=False):
    """A window: its glass and casing at the back of the hole, a stone sill, a painted frame with a little cornice over it, two louvred shutters (`shutters`:
    'open' folded back on the wall, a little off it, 'shut', or None), and a box of geraniums."""
    b.box(M["glass"], x - w / 2, x + w / 2, reveal - 0.02, reveal + 0.02, z, z + h)
    b.box(M["casing"], x - 0.025, x + 0.025, reveal - 0.06, reveal - 0.02, z, z + h)
    b.box(M["casing"], x - w / 2, x + w / 2, reveal - 0.06, reveal - 0.02, z + h * 0.64, z + h * 0.64 + 0.045)
    for (u0, u1, z0, z1) in ((x - w / 2, x - w / 2 + 0.05, z, z + h), (x + w / 2 - 0.05, x + w / 2, z, z + h), (x - w / 2, x + w / 2, z + h - 0.05, z + h)):
        b.box(M["casing"], u0, u1, reveal - 0.06, reveal - 0.02, z0, z1)
    b.box(M["stone"], x - w / 2 - 0.09, x + w / 2 + 0.09, -0.08, reveal, z - 0.07, z)
    for (u0, u1, z0, z1) in ((x - w / 2 - frame, x - w / 2, z - frame, z + h + frame), (x + w / 2, x + w / 2 + frame, z - frame, z + h + frame),
                             (x - w / 2, x + w / 2, z + h, z + h + frame), (x - w / 2, x + w / 2, z - frame, z)):
        b.box(M["paint"], u0, u1, -0.006, 0.0, z0, z1)
    top = z + h + frame
    b.box(M["paint"], x - w / 2 - frame - 0.07, x + w / 2 + frame + 0.07, -0.08, 0.0, top, top + 0.06)          # a cornice of two steps
    b.box(M["paint"], x - w / 2 - frame - 0.03, x + w / 2 + frame + 0.03, -0.05, 0.0, top + 0.06, top + 0.11)
    if shutters:
        for side in (-1, 1):
            if shutters == "shut":                                                                             # in the hole, closing on the middle
                hinge, out, turn = Vector((x + side * w / 2, reveal - 0.10, z)), -side, 0.0
            else:                                                                                              # folded back on the wall, not quite flat on it
                hinge, out, turn = Vector((x + side * (w / 2 + frame), -0.015, z)), side, math.radians(rng.uniform(4.0, 22.0))
            leaf = Matrix.Translation(hinge) @ Matrix.Rotation(-out * turn, 4, "Z")
            mat = M["shutter_b"] if rng.random() < 0.3 else M["shutter"]

            def part(a0, a1, z0, z1, tilt=None):
                """A piece of the leaf from a0 to a1 metres out from the hinge."""
                m = leaf @ Matrix.Translation((out * (a0 + a1) / 2, -0.02, (z0 + z1) / 2))
                if tilt is not None:
                    m = m @ Matrix.Rotation(tilt, 4, "X")
                b.cube(mat, m, (a1 - a0, 0.035, z1 - z0))
            lw = w / 2
            part(0.0, lw, 0.0, 0.06); part(0.0, lw, h - 0.06, h); part(0.0, 0.06, 0.0, h); part(lw - 0.06, lw, 0.0, h)
            part(0.0, lw, h * 0.5 - 0.03, h * 0.5 + 0.03)
            for k in range(16):                                                                                # the louvres
                zz = 0.08 + k * (h - 0.16) / 15
                if abs(zz + 0.027 - h * 0.5) > 0.06:
                    part(0.06, lw - 0.06, zz, zz + 0.055, math.radians(-38))
    if box:
        b.box(M["pot"], x - 0.52, x + 0.52, -0.34, -0.06, z - 0.03, z + 0.19)
        for k in range(24):
            a = k * 2.399
            pu = x - 0.44 + (k / 23) * 0.88 + rng.uniform(-0.03, 0.03)
            pv = -0.21 + 0.09 * math.sin(a)
            b.sphere(M["leaf"], (pu, pv, z + 0.24 + 0.06 * math.cos(a * 1.3)), rng.uniform(0.07, 0.11))
            if k % 2 == 0:
                b.sphere(M["geranium"], (pu, pv - 0.05, z + 0.34 + 0.05 * math.sin(a)), rng.uniform(0.055, 0.08))
        for k in range(6):                                                                                     # a few trailing down the front of the box
            pu = x - 0.4 + k * 0.16
            b.sphere(M["leaf"], (pu, -0.36, z - 0.05 - 0.06 * (k % 3)), 0.06)


def roof(b, M, w, d, h, pitch, overhang, sag, rng, tile=0.21, centre=0.0):
    """A low-pitched roof of half-round tiles, its ridge along the front: a board under each slope, rows of tiles running down it with their ends showing at the
    eave, a row of ridge tiles; the ridge and the eaves sag a little in the middle."""
    rise = (d / 2 + overhang) * math.tan(pitch)
    n = int(w / tile)
    for v_edge in (-overhang, d + overhang):
        dirv = 1.0 if v_edge < 0 else -1.0
        for k in range(n):
            u = centre - w / 2 + (k + 0.5) * w / n
            s = sag * math.sin(math.pi * (k + 0.5) / n)
            a = Vector((u, v_edge, h - s * 0.4))
            r_ = Vector((u, d / 2, h + rise - s))
            b.quad(M["roof_under"], [(u - w / n / 2, v_edge, h - s * 0.4 - 0.01), (u + w / n / 2, v_edge, h - s * 0.4 - 0.01),
                                    (u + w / n / 2, d / 2, h + rise - s - 0.01), (u - w / n / 2, d / 2, h + rise - s - 0.01)])
            if k % 2 == 0:                                                                                     # the tiles that lie hollow side up, then the caps over the joints
                b.tube(M["tile"], a + Vector((0, -0.02 * dirv, 0.03)), r_ + Vector((0, 0, 0.03)), w / n * 0.62, n=6)
            else:
                b.tube(M["tile_b"], a + Vector((0, -0.04 * dirv, 0.07)), r_ + Vector((0, 0, 0.08)), w / n * 0.55, n=6)
    for k in range(n):
        u0 = centre - w / 2 + k * w / n
        s = sag * math.sin(math.pi * (k + 0.5) / n)
        b.tube(M["tile_b"], (u0 - 0.02, d / 2, h + rise - s + 0.1), (u0 + w / n + 0.02, d / 2, h + rise - s + 0.1), 0.13, n=7)


def cornice(b, M, w, h, steps=((0.10, 0.10), (0.18, 0.08), (0.26, 0.08), (0.34, 0.06)), centre=0.0):
    """The cornice under the eave: a run of steps each further out than the one below, painted."""
    z = h
    for out, tall in steps[::-1]:
        b.box(M["paint"], centre - w / 2, centre + w / 2, -out, 0.0, z - tall, z)
        z -= tall


def downpipe(b, M, u, h, foot=0.0, out=0.12):
    """A gutter along the eave and a pipe down the wall, held by brackets."""
    b.tube(M["iron_grey"], (u, -out, foot + 0.3), (u, -out, h - 0.3), 0.045, n=8)
    b.tube(M["iron_grey"], (u, -out, h - 0.3), (u, -0.5, h - 0.05), 0.045, n=8)
    b.tube(M["iron_grey"], (u, -out, foot + 0.3), (u, -out - 0.15, foot + 0.05), 0.045, n=8)
    for z in range(int(foot) + 2, int(h) - 1, 2):
        b.box(M["iron"], u - 0.02, u + 0.02, -out, 0.0, z, z + 0.04)


def bougainvillea(b, M, u0, v, z0, z1, rng, spread=0.8):
    """A bougainvillea climbing a corner: a twisted trunk and clouds of leaves and magenta flowers, thicker as it climbs and falling over at the top."""
    pts = [Vector((u0 + 0.1 * math.sin(k * 1.7), v - 0.08, z0 + (z1 - z0) * k / 6)) for k in range(7)]
    for a, c in zip(pts, pts[1:]):
        b.tube(M["trunk"], a, c, 0.05, n=6, r2=0.04)
    for k in range(22):                                                                                        # clumps, each a cloud of leaves with flowers on its sunny side
        t = rng.random() ** 0.5
        cz = z0 + 0.9 + (z1 - z0 - 0.9) * t
        cu = u0 + rng.uniform(-spread, spread) * (0.25 + 0.75 * t)
        cv = v - rng.uniform(0.1, 0.35) * (0.5 + t)
        size = rng.uniform(0.25, 0.42) * (0.6 + 0.6 * t)
        for _ in range(9):
            o = Vector((rng.gauss(0, 1), rng.gauss(0, 0.6), rng.gauss(0, 0.8))).normalized() * size * rng.random() ** 0.5
            b.sphere(M["leaf_dark"], (cu + o.x, min(cv + o.y, -0.06), cz + o.z), rng.uniform(0.10, 0.17), subdiv=1)
        for _ in range(8):
            o = Vector((rng.gauss(0, 1), -abs(rng.gauss(0, 0.6)), rng.gauss(0, 0.8) + 0.3)).normalized() * size
            b.sphere(M["bougainvillea"], (cu + o.x, min(cv + o.y - 0.05, -0.08), cz + o.z), rng.uniform(0.07, 0.12), subdiv=1)


def laundry(b, M, u0, u1, z, rng, colours):
    """A line across a front between two hooks, sagging, with cloths pegged on it."""
    n = 12
    pts = [Vector((u0 + (u1 - u0) * k / n, -0.25, z - 0.12 * math.sin(math.pi * k / n))) for k in range(n + 1)]
    for a, c in zip(pts, pts[1:]):
        b.tube(M["iron"], a, c, 0.006, n=4)
    u = u0 + 0.25
    while u < u1 - 0.5:
        cw = rng.uniform(0.35, 0.7)
        k = (u - u0) / (u1 - u0)
        top = z - 0.12 * math.sin(math.pi * k) - 0.01
        cl = rng.uniform(0.5, 0.9)
        mat = M[rng.choice(colours)]
        b.quad(mat, [(u, -0.25, top), (u + cw, -0.25, top), (u + cw, -0.25 - 0.04, top - cl), (u, -0.25 - 0.02, top - cl * 0.95)])
        u += cw + rng.uniform(0.1, 0.3)


def balcony(b, M, u0, u1, z, depth=0.75, rng=None):
    """A balcony on a floor: a stone slab on two iron brackets and a railing of round bars between a rail and a foot rail, with pots on its slab."""
    b.box(M["stone"], u0, u1, -depth, 0.0, z - 0.12, z)
    b.box(M["stone"], u0 + 0.03, u1 - 0.03, -depth + 0.03, 0.0, z - 0.17, z - 0.12)
    for u in (u0 + 0.25, u1 - 0.25):                                                                       # the brackets, a quarter circle of flat iron
        pts = [Vector((u, -depth * 0.8 * math.sin(a), z - 0.17 - 0.45 * (1 - math.cos(a)))) for a in (math.pi / 2 * k / 5 for k in range(6))]
        for a, c in zip(pts, pts[1:]):
            b.tube(M["iron"], a, c, 0.018, n=4)
        b.tube(M["iron"], (u, 0.0, z - 0.62), (u, -depth * 0.8, z - 0.17), 0.015, n=4)
    top = z + 0.95
    front, side0, side1 = -depth + 0.05, u0 + 0.05, u1 - 0.05
    edges = [((side0, -0.02), (side0, front)), ((side0, front), (side1, front)), ((side1, front), (side1, -0.02))]
    for (a, c) in edges:
        for zz, r in ((top, 0.025), (z + 0.08, 0.015)):
            b.tube(M["iron"], (a[0], a[1], zz), (c[0], c[1], zz), r, n=6)
        n = max(1, int(math.hypot(c[0] - a[0], c[1] - a[1]) / 0.12))
        for k in range(n + 1):
            p = (a[0] + (c[0] - a[0]) * k / n, a[1] + (c[1] - a[1]) * k / n)
            b.tube(M["iron"], (p[0], p[1], z + 0.08), (p[0], p[1], top), 0.009, n=4)
    if rng is not None:
        for k in range(3):
            u = u0 + 0.35 + k * (u1 - u0 - 0.7) / 2 + rng.uniform(-0.1, 0.1)
            potted(b, M, u, -depth + 0.25, z, rng, 0.14, "geranium" if k != 1 else None)


def potted(b, M, u, v, z, rng, r=0.22, flower="geranium"):
    """A terracotta pot of radius `r` with a cloud of leaves over it, flowering or not."""
    b.tube(M["pot"], (u, v, z), (u, v, z + r * 1.6), r * 0.75, n=10, r2=r)
    b.tube(M["pot"], (u, v, z + r * 1.5), (u, v, z + r * 1.75), r * 1.08, n=10)
    for _ in range(10):
        o = Vector((rng.gauss(0, 1), rng.gauss(0, 1), abs(rng.gauss(0, 1)))).normalized() * r * rng.uniform(0.4, 1.3)
        b.sphere(M["leaf"], (u + o.x, v + o.y, z + r * 2.0 + o.z), r * rng.uniform(0.35, 0.55), subdiv=1)
        if flower and rng.random() < 0.5:
            b.sphere(M[flower], (u + o.x * 1.2, v + o.y * 1.2, z + r * 2.1 + o.z * 1.2), r * 0.25, subdiv=1)


def plank_doors(b, M, mat, u0, u1, v, z0, z1, rng, width=0.16):
    """Two leaves of vertical planks, each a little off the next in depth and colour, with a rail across each leaf and iron straps."""
    u = u0
    while u < u1 - 1e-3:
        w = min(width, u1 - u)
        d = rng.uniform(-0.008, 0.008)
        b.box(mat, u + 0.004, u + w - 0.004, v + d, v + 0.05 + d, z0, z1)
        u += w
    for zz in (z0 + 0.35, z0 + (z1 - z0) * 0.55):
        b.box(mat, u0 + 0.05, u1 - 0.05, v - 0.03, v, zz, zz + 0.14)
        b.box(M["iron"], u0 + 0.05, u0 + 0.6, v - 0.04, v - 0.03, zz + 0.04, zz + 0.10)
        b.box(M["iron"], u1 - 0.6, u1 - 0.05, v - 0.04, v - 0.03, zz + 0.04, zz + 0.10)


# ---------------------------------------------------------------------------------------------------- the quay
def bollard(b, M, x, y, z, rope=None, rng=None):
    """A cast-iron bollard: a plate let into the stone, a body narrowing to a waist and a flared head with a rim; `rope` (an angle in radians) a mooring line
    leaving it toward the water, with a few turns round the waist."""
    b.tube(M["iron"], (x, y, z - 0.02), (x, y, z + 0.04), 0.27, n=12)
    b.tube(M["iron"], (x, y, z + 0.04), (x, y, z + 0.36), 0.20, n=14, r2=0.15)
    b.tube(M["iron"], (x, y, z + 0.36), (x, y, z + 0.47), 0.15, n=14, r2=0.25)
    b.tube(M["iron"], (x, y, z + 0.47), (x, y, z + 0.55), 0.26, n=14)
    b.tube(M["iron_grey"], (x, y, z + 0.55), (x, y, z + 0.57), 0.2, n=14)
    if rope is not None:
        for k in range(3):                                                                                  # turns round the waist
            b.tube(M["rope"], (x - 0.17, y, z + 0.30 + 0.05 * k), (x + 0.17, y, z + 0.32 + 0.05 * k), 0.025, n=5)
            b.tube(M["rope"], (x, y - 0.17, z + 0.31 + 0.05 * k), (x, y + 0.17, z + 0.33 + 0.05 * k), 0.025, n=5)
        d = Vector((math.cos(rope), math.sin(rope), 0.0))
        pts = [Vector((x, y, z + 0.33)) + d * (0.2 + 1.4 * t) + Vector((0, 0, -0.9 * t * t)) for t in (k / 6 for k in range(7))]
        for a, c in zip(pts, pts[1:]):
            b.tube(M["rope"], a, c, 0.028, n=5)


def coil(b, M, x, y, z, r=0.32, turns=4):
    """A coil of rope lying on the stone: rings a little smaller and higher each turn."""
    for k in range(turns):
        rr = r - k * 0.045
        n = 14
        pts = [Vector((x + rr * math.cos(2 * math.pi * i / n), y + rr * math.sin(2 * math.pi * i / n), z + 0.03 + 0.04 * k)) for i in range(n + 1)]
        for a, c in zip(pts, pts[1:]):
            b.tube(M["rope"], a, c, 0.03, n=5)


def quay_lamp(b, M, x, y, z, height, broken=False):
    """A lamp of the quay as the harbour's are cast (blocks.street_lamp of the generator): a plinth, a round post narrowing upward, a collar, a lantern of four
    panes wider at its top, a pointed cap and a knob; here with a scroll under the collar and a ladder bar for the lamplighter. `broken` (B): its panes gone
    but for a shard, the lantern an empty iron cage, the cap knocked askew."""
    top = z + height
    b.tube(M["iron"], (x, y, z), (x, y, z + 0.35), 0.16, n=8, r2=0.12)
    b.tube(M["iron"], (x, y, z + 0.35), (x, y, top), 0.06, n=10, r2=0.042)
    b.tube(M["iron"], (x, y, top - 0.08), (x, y, top), 0.085, n=10)
    for s in (-1, 1):                                                                                      # the scrolls
        pts = [Vector((x + s * (0.05 + 0.12 * math.sin(a)), y, top - 0.5 + 0.4 * (1 - math.cos(a)))) for a in (math.pi / 2 * k / 5 for k in range(6))]
        for a, c in zip(pts, pts[1:]):
            b.tube(M["iron"], a, c, 0.012, n=4)
    b.tube(M["iron"], (x - 0.3, y, top - 0.75), (x + 0.3, y, top - 0.75), 0.015, n=4)                        # the ladder bar
    if not broken:
        b.tube(M["lamp_glass"], (x, y, top), (x, y, top + 0.42), 0.12, n=4, r2=0.17)
        b.tube(M["iron"], (x, y, top + 0.42), (x, y, top + 0.47), 0.2, n=4)
        b.tube(M["iron"], (x, y, top + 0.47), (x, y, top + 0.7), 0.25, n=4, r2=0.01)
        b.tube(M["iron"], (x, y, top + 0.68), (x, y, top + 0.8), 0.025, n=5, r2=0.012)
        return
    for k in range(4):                                                                                     # the cage: four corner bars, wider at the top
        a = math.pi / 4 + k * math.pi / 2
        b.tube(M["iron"], (x + 0.085 * math.cos(a), y + 0.085 * math.sin(a), top), (x + 0.12 * math.cos(a), y + 0.12 * math.sin(a), top + 0.42), 0.01, n=4)
    b.box(M["glass"], x - 0.1, x - 0.02, y - 0.1, y - 0.095, top + 0.02, top + 0.12)                            # a shard left in the frame
    tilt = Matrix.Translation((x + 0.03, y, top + 0.47)) @ Matrix.Rotation(0.35, 4, "Y")                   # the cap, knocked askew
    b.cube(M["iron"], tilt, (0.36, 0.36, 0.06))
    b.cube(M["iron"], tilt @ Matrix.Translation((0.0, 0.0, 0.12)), (0.2, 0.2, 0.18))


def crates(b, M, x, y, z, ang, rng, n=4):
    """Fish crates of slatted wood stacked two or three high, each a little turned on the one under it."""
    rot = Matrix.Rotation(ang, 4, "Z")
    for k in range(n):
        col, row = divmod(k, 2) if n > 2 else (k, 0)
        lift = row * 0.27
        c = Matrix.Translation((x, y, z)) @ rot @ Matrix.Translation((col * 0.62, 0.0, lift)) @ Matrix.Rotation(rng.uniform(-0.12, 0.12), 4, "Z")
        mat = M["crate"] if rng.random() < 0.6 else M["crate_b"]
        for (cx, cy, sx, sy) in ((0.0, -0.19, 0.58, 0.02), (0.0, 0.19, 0.58, 0.02), (-0.28, 0.0, 0.02, 0.38), (0.28, 0.0, 0.02, 0.38)):
            for zz in (0.04, 0.13, 0.21):
                b.cube(mat, c @ Matrix.Translation((cx, cy, zz)), (sx, sy, 0.06))
        b.cube(mat, c @ Matrix.Translation((0.0, 0.0, 0.012)), (0.56, 0.36, 0.024))


def net_heap(b, M, x, y, z, rng, r=0.7):
    """A heap of drying net with its cork floats: soft lumps, flattened, and a row of floats along its edge."""
    for _ in range(14):
        o = Vector((rng.gauss(0, 0.45), rng.gauss(0, 0.3), 0.0)) * r
        s = rng.uniform(0.18, 0.32) * r / 0.7
        b.sphere(M["net"], (x + o.x, y + o.y, z + s * 0.4), s, subdiv=2)
    for k in range(9):
        a = k / 9 * 2 * math.pi
        b.sphere(M["float"], (x + math.cos(a) * r * 0.9, y + math.sin(a) * r * 0.6, z + 0.1), 0.07, subdiv=1)


def bench(b, M, x, y, z, ang):
    """A bench of slats on two cast-iron ends, against a wall."""
    rot = Matrix.Translation((x, y, z)) @ Matrix.Rotation(ang, 4, "Z")
    for k in range(3):
        b.cube(M["bench"], rot @ Matrix.Translation((0.0, -0.15 + k * 0.13, 0.45)), (1.6, 0.1, 0.04))
    for k in range(2):
        b.cube(M["bench"], rot @ Matrix.Translation((0.0, 0.2, 0.62 + k * 0.14)) @ Matrix.Rotation(-0.25, 4, "X"), (1.6, 0.03, 0.1))
    for s in (-0.7, 0.7):
        b.cube(M["iron"], rot @ Matrix.Translation((s, 0.0, 0.22)), (0.05, 0.45, 0.44))
        b.cube(M["iron"], rot @ Matrix.Translation((s, 0.22, 0.6)), (0.05, 0.04, 0.4))
