"""The kit of the slice (docs/ARCHITECTURE.md, Hand-made art): the parts a house of the harbour row is made of, by the stylised prototype (DESIGN 6.9, 6.12).

Every part is built in the frame of its house: u along the front (its middle 0), v into the hill (the face of the wall 0, out of it negative), z over the quay. A part
takes a Builder, the house's materials M and its own numbers; what varies from house to house comes from the house's own random generator, so that a house keeps
its look when another changes. Relief of 8 cm or more is geometry; painted things are thin plates in a flat colour, to be baked into the house's texture.
"""
import math
from contextlib import contextmanager

import bmesh
import bpy
from mathutils import Matrix, Vector

from island import spec          # (every look.py puts tools/map on the path before it imports the kit)


# ---------------------------------------------------------------------------------------------------- materials
# the materials whose faces take the occlusion map (tools/art/export.py): the large faces, where a darker foot, reveal or eave shows: walls, the undersides
# of the eaves, steps, doors, walls and floors of boards. The many small boxes (tiles, painted frames, sills, louvres, leaves, iron) would fill the map
# with the margins of their islands and are finer than its pixels; they do without it.
MAPPED = ("wash", "base", "roof_under", "step", "door", "store_door", "rubble", "terrace", "boards")


def sides(m, both):
    """One side (the back face culled, as the game draws a closed mesh) or both (a sheet); the exporter writes it as glTF doubleSided. Also marks whether the
    material's faces take the occlusion map ("occlusion", by MAPPED)."""
    m.use_backface_culling = not both
    m["occlusion"] = m.name.startswith(MAPPED)


def lin(c):
    """sRGB (3) to linear, for Blender's own view of a material."""
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def flat(name, colour, both=False):
    """A material of one colour: the game takes it as "albedo" (sRGB, written into the glTF extras by tools/art/export.py) and fits it to the palette of
    each moment (tools/map/town/materials.py); Blender's own shader shows the same colour, unlit by the game's light (DESIGN 6.9: a piece is judged in
    the game). `both`: a thin surface seen from both sides (cloth, the underside of an eave)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    shader = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*lin(colour), 1.0)
    m.diffuse_color = (*lin(colour), 1.0)                                      # the colour of the solid view
    sides(m, both)
    m["albedo"] = list(colour)
    return m


TONE_STEP = 0.35                   # how far the trim's tone lies from a wall toward white: a step lighter, so it reads near and melts in from afar (DESIGN 6.12)


def lighter(colour, step=TONE_STEP):
    """The tone of a wall's trim (quoins, bands, cornice, frames): the wall's colour `step` of the way to white, its hue kept."""
    return tuple(c + (1.0 - c) * step for c in colour)


# ---------------------------------------------------------------------------------------------------- the builder
class Builder:
    """Boxes, quads, tubes and spheres into one bmesh per material, then one object per material in the frame of the house. `soft`: metres that the edges of a box are worn off (less
    on a small one); `rims`: the material of the worn edge of a material, a step lighter, for those that have one."""

    def __init__(self, frame, soft=0.0, rims=None):
        self.frame = frame
        self.soft = soft
        self.rims = rims or {}
        self.meshes = {}
        self.plants = []
        self.wall = None

    def bm(self, mat):
        if mat not in self.meshes:
            self.meshes[mat] = bmesh.new()
        return self.meshes[mat]

    @contextmanager
    def hung(self, *wall):
        """The boxes made inside the block hang on a wall that lies toward `wall` (u, v, z) and have no face on that side: the follow camera cuts a wall away and looks into the room from
        behind it, where the back of a chart 2.5 m wide was a black screen before the player."""
        self.wall = Vector(wall)
        try:
            yield
        finally:
            self.wall = None

    @contextmanager
    def rounded(self):
        """As mesh.Mesh has it: a baked piece takes its normals from `smooth` of objects, and nothing is to be noted."""
        yield

    def cube(self, mat, matrix, size):
        """A box of `size` (u, v, z) whose middle and turn are `matrix`."""
        bm = self.bm(mat)
        before = set(bm.faces) if self.wall else ()
        made = bmesh.ops.create_cube(bm, size=1.0, matrix=matrix @ Matrix.Diagonal((*size, 1.0)))["verts"]
        worn = min(self.soft, 0.2 * min(abs(s) for s in size))
        if worn > 0.003:                                                       # (thinner than that it is finer than a pixel)
            bmesh.ops.bevel(bm, geom=list({e for v in made for e in v.link_edges}), offset=worn, segments=1, affect="EDGES", profile=0.5, clamp_overlap=True,
                            material=1 if mat in self.rims else -1)
        if self.wall:
            bm.normal_update()
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in before and f.normal.dot(self.wall) > 0.9], context="FACES_ONLY")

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

    def plant(self, kind, u, v, z, size=1.0, turn=0.0):
        """A plant of the game's (DESIGN 6.13; island/land.py FLOWERS or PLANTS kinds) with its foot at (u, v, z): no mesh, a mark that the town file makes an instance of. `turn`: about the vertical."""
        self.plants.append((kind, (u, v, z), size, turn))

    def objects(self, name, smooth=()):
        """One object for each material, in the frame, and an empty for each plant."""
        out = []
        for kind, at, size, turn in self.plants:
            ob = bpy.data.objects.new("plant_" + name, None)
            ob.matrix_world = self.frame @ Matrix.Translation(at) @ Matrix.Rotation(turn, 4, "Z")
            ob["plant"], ob["size"], ob["front"] = kind, size, name
            bpy.context.scene.collection.objects.link(ob)
        self.plants = []
        for mat, bm in self.meshes.items():
            me = bpy.data.meshes.new("%s_%s" % (name, mat.name))
            bm.to_mesh(me); bm.free()
            me.materials.append(mat)
            if mat in self.rims:
                me.materials.append(self.rims[mat])
            if mat.name in smooth:
                for p in me.polygons:
                    p.use_smooth = True
            ob = bpy.data.objects.new(me.name, me)
            ob.matrix_world = self.frame
            bpy.context.scene.collection.objects.link(ob)
            out.append(ob)
        self.meshes = {}
        return out


# ---------------------------------------------------------------------------------------------------- the palette (sRGB), DESIGN 6.9: shared by the areas of art
PAINT = (0.93, 0.89, 0.80)         # a warm lime white: the casing of a window, the glass of a lantern
BASE = (0.64, 0.54, 0.44)
BARE_LIME = (0.74, 0.71, 0.66)        # the grey a paint that nobody renews fades toward (studio.py worn)
DOOR = (0.22, 0.27, 0.22)
GLASS = (0.10, 0.12, 0.15)
STONE = (0.74, 0.70, 0.63)
ROPE = (0.78, 0.68, 0.50)
LAMP_GLASS = (0.98, 0.86, 0.55)    # lit
CRATE = (0.62, 0.48, 0.32)
BENCH = (0.30, 0.42, 0.34)
STEP = (0.66, 0.63, 0.58)          # the grey stone of the steps (the slipways of Portofino)
STEP_NOSE = (0.76, 0.73, 0.67)     # their noses, worn paler
TILE = (0.66, 0.36, 0.24)
TERRACOTTA = (0.68, 0.45, 0.35)                                    # the roof of a house of the plan with no roof of its own (planhouse), a middle value
TERRACOTTA_RIDGE = (0.74, 0.54, 0.44)                              # its ridge cap, a little lighter: the one line on the roof
ROOF_UNDER = (0.58, 0.42, 0.34)                                    # the underside of an eave, a little darker than the slopes, not the darkest thing
TILE_DARK = (0.52, 0.28, 0.20)
IRON = (0.08, 0.08, 0.09)
IRON_GREY = (0.34, 0.33, 0.31)
POT = (0.70, 0.42, 0.28)
CLOTHS = {"cloth_white": (0.92, 0.91, 0.88), "cloth_blue": (0.34, 0.48, 0.66), "cloth_rose": (0.86, 0.60, 0.58)}


# ---------------------------------------------------------------------------------------------------- walls and arches
def arch_points(cu, spring, r, n=16):
    return [(cu + r * math.cos(a), spring + r * math.sin(a)) for a in (math.pi * k / n for k in range(n + 1))]


def cut_block(name, mat, frame, u0, u1, v0, v1, z0, z1, cuts):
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


def free_end(b, M, u0, u1, end, rng):
    """What an end of a building that stands free over a lower neighbour shows (DESIGN 6.12, a row of spec.PLAIN["free_ends"]): its string courses round from the front, blind arches (a niche of the
    wall's shade in a ring of its tone, on a stone sill) and one large calm stain. `M`: wash_course ("course"), "shade" and "stain" of the wall, "tone", "sill". Its windows are cut by the caller."""
    C = spec.PLAIN["course"]
    u, top, half, down = end["stain"]
    n = 14                                                                   # a tongue from the course down, its sides uneven, its lower end round
    left, right = [], []
    for k in range(n + 1):
        f = k / n
        wide = half * math.sqrt(max(0.0, 1.0 - f ** 3)) * (0.9 + 0.1 * math.cos(5.0 * f))
        lean = 0.18 * half * math.sin(3.0 * f)
        left.append((u - wide + lean, -0.003, top - f * down))
        right.append((u + 0.9 * wide + lean, -0.003, top - f * down))
    for a, c, d, e in zip(left, right, right[1:], left[1:]):
        b.quad(M["stain"], [e, d, c, a] if d != e else [d, c, a])
    for z in end["course"]:
        b.box(M["course"], u0, u1, -C["out"], 0.0, z - C["h"] / 2, z + C["h"] / 2)
    for cu, foot, spring, w in end["arches"]:
        r = w / 2
        pts = [(cu + r, -0.005, foot)] + [(x, -0.005, z) for x, z in arch_points(cu, spring, r)] + [(cu - r, -0.005, foot)]
        b.quad(M["shade"], pts)
        arch_ring(b, dict(M, paint=M["tone"]), cu, w, spring, rng, keystone=False, foot=foot)
        S = spec.PLAIN["sill"]
        b.box(M["sill"], cu - r - 0.32, cu + r + 0.32, -S["out"], 0.0, foot - S["h"], foot)


def end_materials(key, wash):
    """The two flat tones of a free end on a wall of `wash`: the shade in a blind arch and the stain, a step under the wall."""
    return dict(shade=flat("wash_shade_" + key, tuple(c * 0.80 for c in wash)), stain=flat("wash_stain_" + key, tuple(c * s for c, s in zip(wash, (0.93, 0.92, 0.88)))))


def base_course(b, mat, u0, u1, out, foot, top, gaps=()):
    """The stone base course of a wall from u0 to u1, `out` proud of it, from `foot` up to `top`. It ends at each door and arch, `gaps` (from, to, the heights
    of its sill and its head), and goes on under the sill and over the head: one box along the whole wall stood across them."""
    at = u0
    for a, c, sill, head in sorted(gaps):
        a, c = max(a, at), min(c, u1)
        if sill >= top or c <= a:
            continue
        if a > at:
            b.box(mat, at, a, -out, 0.0, foot, top)
        if sill > foot:
            b.box(mat, a, c, -out, 0.0, foot, sill)
        if head < top:                                                       # a door to a lower street, under a house on a slope
            b.box(mat, a, c, -out, 0.0, head, top)
        at = c
    if u1 > at:
        b.box(mat, at, u1, -out, 0.0, foot, top)


# UNITS: metres over the sea: the height a wall lamp of the quay is given (the shade ends 0.85 under it): its shade hangs over the camera that follows a body along the front
LAMP_Z = spec.QUAY_Z + 3.55


def wall_lamp(b, M, u, g):
    """A lantern of the streets on an iron arm over a door, its hood's foot at g - 0.5 on the wall: the arm goes out and up in a bow from a plate, and the lantern stands on its end."""
    iron, out, low = M["iron_green"], 0.52, g - 0.86
    b.box(iron, u - 0.05, u + 0.05, -0.025, 0.0, low - 0.10, low + 0.20)
    bow = [Vector((u, -v, low + h)) for v, h in ((0.02, 0.12), (0.16, 0.02), (0.32, -0.07), (0.46, -0.07), (out, -0.02))]
    for p, q in zip(bow, bow[1:]):
        b.tube(iron, p, q, 0.016, n=6)
    curl = [Vector((u, -v, low + h)) for v, h in ((0.02, -0.06), (0.13, -0.10), (0.24, -0.09), (0.28, -0.05), (0.25, -0.02), (0.21, -0.04))]
    for p, q in zip(curl, curl[1:]):
        b.tube(iron, p, q, 0.010, n=5)
    lantern(b, M, u, -out, low, 0.72)


def _arc(r, a0, a1, n, middle=(0.0, 0.0)):
    return [(middle[0] + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), middle[1] + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


# what a hanging sign shows, by its shape alone: flat outlines (along the board, up) in metres from its middle
SIGNS = dict(cup=(((-0.13, 0.08), (-0.10, -0.08), (-0.06, -0.11), (0.06, -0.11), (0.10, -0.08), (0.13, 0.08)), ((-0.19, -0.13), (0.19, -0.13), (0.15, -0.16), (-0.15, -0.16)),
                  tuple(_arc(0.075, -80, 80, 6, (0.115, 0.0)) + _arc(0.045, 80, -80, 6, (0.115, 0.0)))),
             boat=(((-0.24, -0.05), (0.24, -0.05), (0.17, -0.15), (-0.16, -0.15)), ((-0.012, -0.05), (0.012, -0.05), (0.012, 0.17), (-0.012, 0.17)), ((0.03, -0.02), (0.18, -0.02), (0.03, 0.15)),
                   ((-0.03, -0.02), (-0.03, 0.12), (-0.13, -0.02))),
             anchor=(((-0.015, -0.13), (0.015, -0.13), (0.015, 0.13), (-0.015, 0.13)), ((-0.08, 0.07), (0.08, 0.07), (0.08, 0.095), (-0.08, 0.095)),
                     tuple(_arc(0.16, 200, 340, 10, (0.0, 0.0)) + _arc(0.125, 340, 200, 10, (0.0, 0.0))), tuple(_arc(0.035, 0, 360, 10, (0.0, 0.15))[:-1])),
             lantern=(((-0.06, 0.13), (0.06, 0.13), (0.06, 0.155), (-0.06, 0.155)), ((-0.06, 0.115), (-0.115, 0.05), (-0.115, -0.05), (-0.06, -0.115), (0.06, -0.115), (0.115, -0.05), (0.115, 0.05), (0.06, 0.115)),
                      ((-0.06, -0.15), (0.06, -0.15), (0.06, -0.13), (-0.06, -0.13)), ((-0.01, -0.19), (0.01, -0.19), (0.01, -0.15), (-0.01, -0.15))),
             chair=(((-0.10, 0.16), (-0.10, -0.16), (-0.075, -0.16), (-0.075, 0.16)), ((0.085, -0.02), (0.085, -0.16), (0.11, -0.16), (0.11, -0.02)), ((-0.10, -0.02), (0.12, -0.02), (0.12, 0.015), (-0.10, 0.015)),
                    ((-0.14, 0.09), (-0.14, 0.13), (-0.06, 0.13), (-0.06, 0.09))))


def hanging_sign(b, M, u, z, shape):
    """The sign of a trade on an iron arm, square to the front, so that who comes along the quay from either side sees it: a pale board in a frame of the house's trim, and on both faces the outline of SIGNS."""
    out, long, high, t = 0.62, 0.62, 0.44, 0.03
    top = z + 0.5 * high
    b.tube(M["iron"], (u, 0.0, top + 0.16), (u, -out - 0.5 * long, top + 0.16), 0.018, n=6)
    b.tube(M["iron"], (u, 0.0, top - 0.16), (u, -out + 0.5 * long, top + 0.16), 0.012, n=6)
    for s in (-0.2, 0.2):
        b.tube(M["iron"], (u, -out + s, top), (u, -out + s, top + 0.16), 0.009, n=5)
    b.box(M["trim"], u - t, u + t, -out - 0.5 * long, -out + 0.5 * long, z - 0.5 * high, top)
    b.box(M["sign_ground"], u - t - 0.006, u + t + 0.006, -out - 0.5 * long + 0.035, -out + 0.5 * long - 0.035, z - 0.5 * high + 0.035, top - 0.035)
    bm = b.bm(M["trim"])
    for points in SIGNS[shape]:
        ends = [[bm.verts.new((u + s * (t + 0.018), -out + v, z + w)) for v, w in points] for s in (-1, 1)]
        for e, ring in enumerate(ends):
            bm.faces.new(ring if e else ring[::-1])
        for k in range(len(points)):
            q = (k + 1) % len(points)
            bm.faces.new((ends[0][k], ends[0][q], ends[1][q], ends[1][k]))


# ---------------------------------------------------------------------------------------------------- parts
AJAR = (55.0, 95.0)   # degrees: how far a leaf of an open window is swung into its room, each leaf its own


def casement_ajar(b, Mm, u, z, w, h, reveal, rng):
    """The two glazed leaves of a window that stands open, swung into the room on their hinges at the back of the hole, each by its own angle (AJAR):
    a pane in a casing with one bar across."""
    for side in (-1, 1):
        leaf = Matrix.Translation((u + side * w / 2, reveal, z)) @ Matrix.Rotation(-side * math.radians(rng.uniform(*AJAR)), 4, "Z")
        for (a0, a1, z0, z1, mat, thick) in ((0.0, w / 2, 0.0, h, "glass", 0.012), (0.0, w / 2, 0.0, 0.045, "casing", 0.035), (0.0, w / 2, h - 0.045, h, "casing", 0.035),
                                             (0.0, 0.045, 0.0, h, "casing", 0.035), (w / 2 - 0.045, w / 2, 0.0, h, "casing", 0.035),
                                             (0.0, w / 2, h * 0.64, h * 0.64 + 0.04, "casing", 0.035)):
            b.cube(Mm[mat], leaf @ Matrix.Translation((-side * (a0 + a1) / 2, 0.0, (z0 + z1) / 2)), (a1 - a0, thick, z1 - z0))


def window(b, Mm, u, z, w, h, reveal, frame, state, rng, box=False, ajar=False):
    """A window (DESIGN 6.12): its glass at the back of the hole parted by a plain casing cross, a stone sill, a flat frame of the wall's tone (Mm["tone"], no
    cornice over it), and two louvred leaves of the house's one contrast of hue (Mm["trim"]; `state` 'open' folded back on the wall, 'shut' in the hole, or
    None); a box of geraniums under it when `box`. `ajar`: the window of a room that is entered stands open (the wall's hole must be cut through): its
    two glazed leaves are swung into the room on their hinges, each by its own angle, and the hole is air."""
    if ajar:
        casement_ajar(b, Mm, u, z, w, h, reveal, rng)
    else:
        b.box(Mm["glass"], u - w / 2, u + w / 2, reveal - 0.02, reveal + 0.02, z, z + h)
        b.box(Mm["casing"], u - 0.025, u + 0.025, reveal - 0.06, reveal - 0.02, z, z + h)
        b.box(Mm["casing"], u - w / 2, u + w / 2, reveal - 0.06, reveal - 0.02, z + h * 0.64, z + h * 0.64 + 0.045)
    b.box(Mm["stone"], u - w / 2 - 0.09, u + w / 2 + 0.09, -0.08, reveal, z - 0.07, z)
    for (u0, u1, z0, z1) in ((u - w / 2 - frame, u - w / 2, z, z + h + frame), (u + w / 2, u + w / 2 + frame, z, z + h + frame), (u - w / 2, u + w / 2, z + h, z + h + frame)):
        b.box(Mm["tone"], u0, u1, -0.006, 0.0, z0, z1)
    shutters(b, Mm, u, z, w, h, reveal, frame, state, rng)
    if box:
        flower_box(b, Mm, u, z)


def shutters(b, Mm, u, z, w, h, reveal, frame, state, rng):
    """The two louvred leaves of a window's hole (window): `state` 'open', 'shut' or None."""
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
        for k in range(10):                                                                    # the louvres, few and broad: they read at the eye, not from afar
            zz = 0.08 + k * (h - 0.16) / 9
            part(0.06, lw - 0.06, zz, zz + 0.08, math.radians(-38))


def flower_box(b, Mm, u, z):
    """A box of geraniums under a window's sill: the plants are the game's (land.FLOWERS)."""
    b.box(Mm["pot"], u - 0.52, u + 0.52, -0.34, -0.06, z - 0.03, z + 0.19)
    b.plant("geraniums", u, -0.2, z + 0.17)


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


def balcony(b, M, u0, u1, z, depth=0.75):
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
    for k in range(3):
        potted(b, M, u0 + 0.4 + k * (u1 - u0 - 0.8) / 2, -depth + 0.25, z, 0.14, "geranium" if k != 1 else "shrub")
    b.plant("ivyfall", u1 - 0.9, -depth, z)                                                          # over the edge of the slab, between two pots


def potted(b, M, u, v, z, r=0.22, plant="geranium"):
    """A terracotta pot of radius `r` with a plant of the game in it (land.FLOWERS: "geranium", or "ivyfall" that hangs over its rim), or a small shrub of land.PLANTS ("shrub")."""
    b.tube(M["pot"], (u, v, z), (u, v, z + r * 1.6), r * 0.75, n=10, r2=r)
    b.tube(M["pot"], (u, v, z + r * 1.5), (u, v, z + r * 1.75), r * 1.08, n=10)
    b.plant(plant, u, v, z + r * 1.7, r / 0.2 if plant != "shrub" else r * 1.5, u * 7.0)                    # (each turned its own way)


def drape(b, mat, a, c, out, length, rng, folds=2.5, cols=8, rows=6, depth=0.07):
    """A cloth hung from the line a-c (points u, v, z) and falling `length` metres: a grid of `cols` x `rows` quads, gathered at the line and parted
    into `folds` waves across it that deepen toward the foot (`depth` metres toward `out`, a unit (u, v) off the face it hangs on), the hem uneven.
    One sheet; give it a material drawn from both sides and smooth it (Builder.objects smooth)."""
    a, c = Vector(a), Vector(c)
    o = Vector((out[0], out[1], 0.0))
    phase = rng.uniform(0.0, math.pi)
    hem = [rng.uniform(0.85, 1.0) for _ in range(cols + 1)]
    grid = []
    for r in range(rows + 1):
        t = r / rows
        row = []
        for k in range(cols + 1):
            s = k / cols
            p = a.lerp(c, s)
            wave = math.sin(phase + s * folds * 2.0 * math.pi)
            p = p + o * (depth * wave * (0.25 + 0.75 * t) + 0.02 * t)
            p.z -= length * t * hem[k]
            row.append(p)
        grid.append(row)
    for r in range(rows):
        for k in range(cols):
            b.quad(mat, [grid[r][k], grid[r][k + 1], grid[r + 1][k + 1], grid[r + 1][k]])


def net(b, mat, at, wide, long, mesh=0.085, r=0.0055):
    """A fishing net over the surface `at`(s, t), s and t 0 .. 1 and `wide` and `long` metres of it: its cords cross in diamonds of `mesh` metres, a thicker one round its edge.
    The wall behind it is seen through it; as a sheet of one colour (drape) it was a towel."""
    n, m = max(int(round(wide / mesh)), 2), max(int(round(long / mesh)), 2)
    knot = lambda i, j: at(i / n, j / m)
    for i in range(n):
        for j in range(m):
            a, c = ((i, j), (i + 1, j + 1)) if (i + j) % 2 == 0 else ((i + 1, j), (i, j + 1))
            b.tube(mat, knot(*a), knot(*c), r, n=3)
    for j in (0, m):
        for i in range(n):
            b.tube(mat, knot(i, j), knot(i + 1, j), 2.5 * r, n=4)
    for i in (0, n):
        for j in range(m):
            b.tube(mat, knot(i, j), knot(i, j + 1), 1.6 * r, n=4)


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
def turned(b, mat, x, y, profile, n=24):
    """A turned body about the vertical at (x, y): bands between the (radius, height) of `profile`, from the foot up. A None in it is an edge: the bands on both sides of it share no points, so
    that a smoothed material (Builder.objects smooth) is round about the axis and keeps the edge."""
    bm = b.bm(mat)
    runs = [[]]
    for p in profile:
        if p is None:
            runs.append([runs[-1][-1]])
        else:
            runs[-1].append(p)
    for run in runs:
        rings = [[bm.verts.new((x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z)) for i in range(n)] for r, z in run]
        for low, high in zip(rings, rings[1:]):
            for i in range(n):
                bm.faces.new((low[i], low[(i + 1) % n], high[(i + 1) % n], high[i]))


def rope_ring(b, mat, x, y, z, r, thick, n=20, sides=6, gain=0.0):
    """One turn of a rope lying flat, `gain` higher at its end than at its start."""
    bm = b.bm(mat)
    rings = []
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        rings.append([bm.verts.new((x + (r + thick * math.cos(c)) * math.cos(a), y + (r + thick * math.cos(c)) * math.sin(a), z + gain * i / n + thick * math.sin(c)))
                      for c in (2 * math.pi * k / sides for k in range(sides))])
    for p, q in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new((p[k], q[k], q[(k + 1) % sides], p[(k + 1) % sides]))


def rope_along(b, mat, pts, thick, sides=6):
    """A rope through the points as one skin: a tube for each pair showed its ends as teeth where the line bends."""
    bm = b.bm(mat)
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = d.cross(Vector((0, 0, 1))).normalized()
        up = side.cross(d)
        rings.append([bm.verts.new(p + side * (thick * math.cos(c)) + up * (thick * math.sin(c))) for c in (2 * math.pi * k / sides for k in range(sides))])
    for p, q in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new((p[k], p[(k + 1) % sides], q[(k + 1) % sides], q[k]))
    bm.faces.new(rings[-1])


def bollard(b, M, x, y, z, rope=None, rng=None):
    """A cast-iron bollard: a plate let into the stone with four bolts, a body narrowing to a waist and a flared head with a worn, domed top; `rope` (an angle in radians) a mooring line
    leaving it toward the water, with a few turns round the waist."""
    turned(b, M["iron"], x, y, [(r, z + h) if r else None for r, h in
                                ((0.29, -0.02), (0.29, 0.035), (0, 0), (0.275, 0.05), (0, 0), (0.215, 0.05), (0.19, 0.09), (0.165, 0.18), (0.155, 0.28), (0.165, 0.35), (0.20, 0.41), (0.245, 0.45),
                                 (0, 0), (0.262, 0.465), (0.262, 0.52), (0, 0), (0.24, 0.548))])
    turned(b, M["iron_grey"], x, y, [(0.24, z + 0.548), (0.17, z + 0.572), (0.09, z + 0.583), (0.001, z + 0.587)])
    for k in range(4):
        a = math.pi / 4 + math.pi / 2 * k
        b.tube(M["iron"], (x + 0.25 * math.cos(a), y + 0.25 * math.sin(a), z + 0.03), (x + 0.25 * math.cos(a), y + 0.25 * math.sin(a), z + 0.065), 0.02, n=6)
    if rope is not None:
        for k in range(3):                                                                                  # turns round the waist
            rope_ring(b, M["rope"], x, y, z + 0.17 + 0.05 * k, 0.185, 0.026, gain=0.05)
        d = Vector((math.cos(rope), math.sin(rope), 0.0))
        pts = [Vector((x, y, z + 0.33)) + d * (0.2 + 1.4 * t) + Vector((0, 0, -0.9 * t * t)) for t in (k / 9 for k in range(10))]
        rope_along(b, M["rope"], pts, 0.028)


def lantern(b, M, x, y, top, size=1.0):
    """The lantern of a lamp of the streets (spec.STREET_LAMP) on its foot at `top`, `size` of the whole: six panes between iron bars, the cap and its chimney."""
    lamp = spec.STREET_LAMP
    n, high, (low, wide) = lamp["panes"], lamp["high"], lamp["glass"]
    def corner(k, grow, up):
        r, a = (low + (wide - low) * up / high + grow) * size, 2 * math.pi * k / n
        return Vector((x + r * math.cos(a), y + r * math.sin(a), top + up * size))
    turned(b, M["iron_green"], x, y, [(r * size, top + z * size) for r, z in lamp["cap"][:-1]] + [(0.001, top + lamp["cap"][-1][1] * size)], n=n)
    turned(b, M["iron_green"], x, y, [(0.001, top - 0.002), (0.138 * size, top), (0.138 * size, top + 0.03 * size)], n=n)
    for k in range(n):
        b.tube(M["iron_green"], corner(k, 0.006, 0.02), corner(k, 0.006, high), 0.011 * size, n=4)
        for i, (a, c, _bright) in enumerate(lamp["bands"]):
            b.quad(M["lamp_band_%d" % i], [corner(k, 0.0, a * high), corner(k + 1, 0.0, a * high), corner(k + 1, 0.0, c * high), corner(k, 0.0, c * high)])


def lamp_materials(glass):
    """The green iron and the three bands of the panes of those lamps, for glass of this colour."""
    lamp = spec.STREET_LAMP
    return dict({"lamp_band_%d" % i: flat("lamp_glass_%d" % i, tuple(c * bright for c in glass)) for i, (_a, _b, bright) in enumerate(lamp["bands"])}, iron_green=flat("iron_green", lamp["iron"]))


def quay_lamp(b, M, x, y, z, height):
    """A lamp of the quay by the table that the generator's are made from (blocks.street_lamp), turned finer, with four scrolls under its lantern."""
    lamp, top, iron = spec.STREET_LAMP, z + height, M["iron_green"]
    turned(b, iron, x, y, [(r, z + h) for r, h in lamp["foot"]] + [(r, top + h) for r, h in lamp["neck"]], n=12)
    down, half = lamp["bar"]
    b.tube(iron, (x - half, y, top - down), (x + half, y, top - down), 0.014, n=6)
    for s in (-1, 1):
        b.sphere(iron, (x + s * half, y, top - down), 0.026)
    for k in range(4):                                                                                     # the scrolls: out of the post, up and out, and rolled in under the lantern
        a = math.pi / 4 + math.pi / 2 * k
        pts = [Vector((x + r * math.cos(a), y + r * math.sin(a), top + h)) for r, h in ((0.034, -0.46), (0.075, -0.40), (0.120, -0.28), (0.150, -0.16), (0.148, -0.07), (0.112, -0.05), (0.098, -0.09), (0.116, -0.12))]
        for p, q in zip(pts, pts[1:]):
            b.tube(iron, p, q, 0.010, n=5)
    lantern(b, M, x, y, top)


def bench(b, M, x, y, z, ang, wide=1.6):
    """A bench of slats `wide` long on two cast-iron ends, against a wall."""
    rot = Matrix.Translation((x, y, z)) @ Matrix.Rotation(ang, 4, "Z")
    for k in range(3):
        b.cube(M["bench"], rot @ Matrix.Translation((0.0, -0.15 + k * 0.13, 0.45)), (wide, 0.1, 0.04))
    for k in range(2):
        b.cube(M["bench"], rot @ Matrix.Translation((0.0, 0.2, 0.62 + k * 0.14)) @ Matrix.Rotation(-0.25, 4, "X"), (wide, 0.03, 0.1))
    for s in (0.1 - 0.5 * wide, 0.5 * wide - 0.1):
        b.cube(M["iron"], rot @ Matrix.Translation((s, 0.0, 0.22)), (0.05, 0.45, 0.44))
        b.cube(M["iron"], rot @ Matrix.Translation((s, 0.22, 0.6)), (0.05, 0.04, 0.4))
