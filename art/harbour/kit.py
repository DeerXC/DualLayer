"""The kit of the slice (docs/ARCHITECTURE.md, Hand-made art): the parts a house of the harbour row is made of, by the stylised prototype (DESIGN 6.9, 6.12).

Every part is built in the frame of its house: u along the front (its middle 0), v into the hill (the face of the wall 0, out of it negative), z over the quay. A part
takes a Builder, the house's materials M and its own numbers; what varies from house to house comes from the house's own random generator, so that a house keeps
its look when another changes. Relief of 8 cm or more is geometry; painted things are thin plates in a flat colour, to be baked into the house's texture.
"""
import math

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
    """Boxes, quads, tubes and spheres into one bmesh per material, then one object per material in the frame of the house."""

    def __init__(self, frame):
        self.frame = frame
        self.meshes = {}
        self.plants = []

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

    def plant(self, kind, u, v, z, size=1.0, turn=0.0):
        """A plant of the game's (DESIGN 6.13; island/land.py FLOWERS or PLANTS kinds) with its foot at (u, v, z): no mesh, a mark that the town file makes an instance of. `turn`: about the vertical."""
        self.plants.append((kind, (u, v, z), size, turn))

    def objects(self, name, smooth=(), moment="AB"):
        """One object for each material, in the frame, and an empty for each plant; `moment` ('A', 'B' or 'AB') is the moments they are in (tools/art/export.py)."""
        out = []
        for kind, at, size, turn in self.plants:
            ob = bpy.data.objects.new("plant_" + name, None)
            ob.matrix_world = self.frame @ Matrix.Translation(at) @ Matrix.Rotation(turn, 4, "Z")
            ob["plant"], ob["size"], ob["front"], ob["moment"] = kind, size, name, moment
            bpy.context.scene.collection.objects.link(ob)
        self.plants = []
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


# ---------------------------------------------------------------------------------------------------- the palette (sRGB), DESIGN 6.9: shared by the areas of art
PAINT = (0.93, 0.89, 0.80)         # a warm lime white: the casing of a window, the glass of a lantern
BASE = (0.64, 0.54, 0.44)
BARE_LIME = (0.74, 0.71, 0.66)        # B: the grey a wash fades toward
DOOR = (0.22, 0.27, 0.22)
GLASS = (0.10, 0.12, 0.15)
STONE = (0.74, 0.70, 0.63)
ROPE = (0.78, 0.68, 0.50)
LAMP_GLASS = (0.98, 0.86, 0.55)    # lit in A
CRATE, CRATE_B = (0.62, 0.48, 0.32), (0.44, 0.56, 0.62)
NET, FLOAT = (0.46, 0.50, 0.44), (0.82, 0.52, 0.30)
BENCH = (0.30, 0.42, 0.34)
STEP = (0.66, 0.63, 0.58)          # the grey stone of the steps (the slipways of Portofino)
STEP_NOSE = (0.76, 0.73, 0.67)     # their noses, worn paler
TILE = (0.66, 0.36, 0.24)
TERRACOTTA = {"A": (0.68, 0.45, 0.35), "B": (0.58, 0.45, 0.39)}   # the roof of a house of the plan with no roof of its own (planhouse), a middle value; in B weathered
TERRACOTTA_RIDGE = (0.74, 0.54, 0.44)                              # its ridge cap, a little lighter: the one line on the roof
ROOF_UNDER = (0.58, 0.42, 0.34)                                    # the underside of an eave, a little darker than the slopes, not the darkest thing
TILE_DARK = (0.52, 0.28, 0.20)
IRON = (0.08, 0.08, 0.09)
IRON_GREY = (0.34, 0.33, 0.31)
VOID = (0.07, 0.07, 0.09)             # B: a window's hole without its glass, the dark of the room behind
POT = (0.70, 0.42, 0.28)
CLOTHS = {"cloth_white": (0.92, 0.91, 0.88), "cloth_blue": (0.34, 0.48, 0.66), "cloth_rose": (0.86, 0.60, 0.58)}


def faded(colour):
    """A wash after twelve winters (B): half way to the grey of bare lime, a little darker."""
    return tuple(0.92 * (0.5 * c + 0.5 * g) for c, g in zip(colour, BARE_LIME))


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
    """A lantern on an iron arm over a door, its foot at g - 0.5 on the wall."""
    b.tube(M["iron"], (u, -0.02, g - 0.5), (u, -0.6, g - 0.4), 0.02)
    b.tube(M["iron"], (u, -0.6, g - 0.4), (u, -0.6, g - 0.48), 0.012)
    b.tube(M["iron"], (u, -0.6, g - 0.85), (u, -0.6, g - 0.5), 0.14, n=6, r2=0.08)
    b.sphere(M["paint"], (u, -0.6, g - 0.78), 0.08)


# ---------------------------------------------------------------------------------------------------- parts
HANG = (9.0, 17.0)    # degrees: how far a leaf that hangs by its upper hinge has dropped askew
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


def window(b, Mm, u, z, w, h, reveal, frame, state, rng, box=False, ajar=False, void=False):
    """A window (DESIGN 6.12): its glass at the back of the hole parted by a plain casing cross, a stone sill, a flat frame of the wall's tone (Mm["tone"], no
    cornice over it), and two louvred leaves of the house's one contrast of hue (Mm["trim"]; `state` 'open' folded back on the wall, 'shut' in the hole, or
    'hang' one leaf left, hanging askew from its upper hinge (B: timber in the open), or None); `void`: the glass is gone and the hole is dark
    (Mm["void"]); a box of geraniums under it when `box`. `ajar`: the window of a room that is entered stands open (the wall's hole must be cut through): its
    two glazed leaves are swung into the room on their hinges, each by its own angle, and the hole is air."""
    if ajar:
        casement_ajar(b, Mm, u, z, w, h, reveal, rng)
    else:
        b.box(Mm["void" if void else "glass"], u - w / 2, u + w / 2, reveal - 0.02, reveal + 0.02, z, z + h)
        if not void:                                                                           # (the casing's cross went with the glass)
            b.box(Mm["casing"], u - 0.025, u + 0.025, reveal - 0.06, reveal - 0.02, z, z + h)
            b.box(Mm["casing"], u - w / 2, u + w / 2, reveal - 0.06, reveal - 0.02, z + h * 0.64, z + h * 0.64 + 0.045)
    b.box(Mm["stone"], u - w / 2 - 0.09, u + w / 2 + 0.09, -0.08, reveal, z - 0.07, z)
    for (u0, u1, z0, z1) in ((u - w / 2 - frame, u - w / 2, z, z + h + frame), (u + w / 2, u + w / 2 + frame, z, z + h + frame), (u - w / 2, u + w / 2, z + h, z + h + frame)):
        b.box(Mm["tone"], u0, u1, -0.006, 0.0, z0, z1)
    shutters(b, Mm, u, z, w, h, reveal, frame, state, rng)
    if box:
        flower_box(b, Mm, u, z)


def shutters(b, Mm, u, z, w, h, reveal, frame, state, rng):
    """The two louvred leaves of a window's hole (window): `state` 'open', 'shut', 'hang' or None."""
    lw = w / 2
    for side in (-1, 1):
        if state == "shut":                                                                    # in the hole, closing on the middle
            hinge, out, turn = Vector((u + side * lw, reveal - 0.10, z)), -side, 0.0
        elif state == "open":                                                                  # folded back on the wall, not quite flat on it
            hinge, out, turn = Vector((u + side * (lw + frame), -0.015, z)), side, math.radians(rng.uniform(4.0, 16.0))
        elif state == "hang" and side == -1:                                                   # one leaf, on the wall, fallen askew on its upper hinge
            hinge, out, turn = Vector((u + side * (lw + frame), -0.015, z)), side, math.radians(6.0)
        else:
            continue
        leaf = Matrix.Translation(hinge) @ Matrix.Rotation(-out * turn, 4, "Z")
        if state == "hang":
            leaf = Matrix.Translation((hinge.x, hinge.y, z + h)) @ Matrix.Rotation(math.radians(rng.uniform(*HANG)), 4, "Y") @ Matrix.Translation((-hinge.x, -hinge.y, -z - h)) @ leaf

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


# What twelve winters leave on a wall that nobody paints (B: rot and growth): placed where each has its cause, never spread over the
# wall. B's palette keeps almost no chroma (island/palette.py ALBEDO B), so each is told by its value against the wall and by its shape, never by a
# hue. UNITS: metres; values are shares of the wall's own colour. `render`: the bare render where plaster fell; `bare` such patches a face
# (least, most), `size` their half width and half height (least, most), `corner` the share of them at a corner, `lumps` of the fallen plaster
# under each. `fallen`: what lies broken on the ground and looks up at the sky (the sky lights it more than a wall: it is set darker). `weed`: the tufts at the foot by a patch (the value of their dark blades), `blades` a tuft, `tall` (least, most).
WEATHER = dict(render=0.66, bare=(3, 5), size=((0.4, 0.9), (0.35, 0.8)), corner=0.5, lumps=(5, 9),
               fallen=0.45, weed=0.38, blades=7, tall=(0.3, 0.7))


def weather_materials(key, wash):
    """The materials of kit.weather for a house, from its wash of the moment: flat shapes, seen from both sides."""
    def of(share, name):
        return flat("%s_%s" % (name, key), tuple(c * share for c in wash), both=True)
    return dict(render=of(WEATHER["render"], "stone_render"), fallen=of(WEATHER["fallen"], "stone_fallen"), weed=of(WEATHER["weed"], "leaf_weed"))


def weather(b, Mm, windows, keep, u0, u1, foot, base_top, rng):
    """A face in B (Mm: weather_materials): at the wall's foot, ragged patches of bare render where the plaster fell, under each the lumps of what fell and a
    tuft of weed in the crack. The face is from u0 to u1, the ground at `foot`, the base band's top at `base_top` (a patch starts over it);
    a patch leaves the `windows` and the other openings `keep` (u, z, w, h) clear."""
    Wt = WEATHER
    for k in range(rng.randint(*Wt["bare"])):
        ru, rz = rng.uniform(*Wt["size"][0]), rng.uniform(*Wt["size"][1])
        if rng.random() < Wt["corner"]:
            cu = (u0 + ru * 0.8) if k % 2 == 0 else (u1 - ru * 0.8)
        else:
            cu = rng.uniform(u0 + ru, u1 - ru)
        cz = base_top + rz * 0.45                                                # its lower part is cut by the base: the damp rises from there
        if any(abs(cu - u) < w / 2 + ru + 0.2 and z - 0.3 < cz + rz and cz - rz < z + h + 0.3 for (u, z, w, h) in (*windows, *keep)):
            continue                                                             # not across an opening
        phase = rng.uniform(0.0, 1.0)
        b.quad(Mm["render"], [(cu + ru * rng.uniform(0.55, 1.0) * math.cos(2 * math.pi * (i + phase) / 11), -0.016,
                               max(cz + rz * rng.uniform(0.55, 1.0) * math.sin(2 * math.pi * (i + phase) / 11), base_top)) for i in range(11)])
        for _ in range(rng.randint(*Wt["lumps"])):                                # what fell lies under where it was
            s = rng.uniform(0.07, 0.18)
            lu, lv = cu + rng.uniform(-ru, ru), -rng.uniform(0.08, 0.5)
            b.cube(Mm["render"], Matrix.Translation((lu, lv, foot + s * 0.3)) @ Matrix.Rotation(rng.uniform(0.0, 3.1), 4, "Z"), (s * 1.4, s, s * 0.7))
        wu = cu + rng.uniform(-ru, ru)                                            # a weed in the crack at the foot: blades in a fan, each a point
        for i in range(Wt["blades"]):
            a = math.radians(-60.0 + 120.0 * i / (Wt["blades"] - 1) + rng.uniform(-8.0, 8.0))
            tall, v = rng.uniform(*Wt["tall"]), -0.05 - 0.02 * (i % 3)
            b.quad(Mm["weed"], [(wu - 0.035, v, foot), (wu + 0.035, v, foot), (wu + tall * math.sin(a), v, foot + tall * math.cos(a))])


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


def balcony(b, M, u0, u1, z, depth=0.75, pots=False):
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
    if pots:
        for k in range(3):
            potted(b, M, u0 + 0.4 + k * (u1 - u0 - 0.8) / 2, -depth + 0.25, z, 0.14, "geranium" if k != 1 else "shrub")
        b.plant("ivyfall", u1 - 0.9, -depth, z)                                                          # over the edge of the slab, between two pots


def balcony_fallen(b, M, worn, u0, u1, z, lie, foot, rng, depth=0.75):
    """The same balcony twelve winters on (B, rust: its iron brackets went, and what they held fell): on the wall the brackets' stubs,
    the scar of the slab's seat (`worn`: weather_materials, its render; what fell is its fallen) and a short end of the slab still in the wall; on the ground under it, between `lie` (u from, to) and against the wall, the slab in three broken pieces leaning on each other and the railing lying bent over them."""
    b.box(worn["render"], u0, u1, -0.02, 0.0, z - 0.3, z + 0.04)                                                    # the scar where the slab sat
    b.box(worn["render"], u1 - 0.7, u1, -depth * 0.6, 0.0, z - 0.14, z)                                       # the end that the wall still holds
    for u in (u0 + 0.25, u1 - 0.25):                                                                       # a stub of each bracket, bent down
        b.tube(M["iron"], (u, 0.0, z - 0.62), (u, -0.22, z - 0.5), 0.03, n=5)
        b.tube(M["iron"], (u, 0.0, z - 0.2), (u, -0.3, z - 0.34), 0.035, n=5)
    a, c = lie
    piece = (c - a) / 3
    for k in range(3):                                                                                     # the slab, broken, leaning on the wall and on itself
        cu = a + piece * (k + 0.5)
        tilt = (math.radians(rng.uniform(48.0, 62.0)), math.radians(rng.uniform(8.0, 20.0)), math.radians(rng.uniform(-6.0, 6.0)))[k]
        m = Matrix.Translation((cu, -0.42 - 0.12 * k, foot + (0.45, 0.16, 0.09)[k])) @ Matrix.Rotation(rng.uniform(-0.2, 0.2), 4, "Z") @ Matrix.Rotation(tilt, 4, "X")
        b.cube(worn["fallen"], m, (piece * rng.uniform(0.85, 1.0), depth * rng.uniform(0.8, 1.0), 0.14))
    for _ in range(9):                                                                                     # what broke off them
        s = rng.uniform(0.1, 0.26)
        b.cube(worn["fallen"], Matrix.Translation((rng.uniform(a - 0.3, c + 0.3), -rng.uniform(0.1, 1.0), foot + s * 0.3)) @ Matrix.Rotation(rng.uniform(0.0, 3.1), 4, "Z"),
               (s * 1.4, s, s * 0.6))
    r0, r1 = Vector((a - 0.1, -0.45, foot + 0.1)), Vector((c + 0.1, -0.3, foot + 0.3))                    # the railing, on its side across the heap
    side = Vector((0.0, -0.75, 0.5))
    for off in (Vector((0.0, 0.0, 0.0)), side):
        b.tube(M["iron"], r0 + off, r1 + off, 0.022, n=6)
    for k in range(9):
        p = r0 + (r1 - r0) * (k / 8)
        b.tube(M["iron"], p, p + side, 0.009, n=4)


def potted(b, M, u, v, z, r=0.22, plant="geranium"):
    """A terracotta pot of radius `r` with a plant of the game in it (land.FLOWERS: "geranium", or "ivyfall" that hangs over its rim), or a small shrub of land.PLANTS ("shrub")."""
    b.tube(M["pot"], (u, v, z), (u, v, z + r * 1.6), r * 0.75, n=10, r2=r)
    b.tube(M["pot"], (u, v, z + r * 1.5), (u, v, z + r * 1.75), r * 1.08, n=10)
    b.plant(plant, u, v, z + r * 1.7, r / 0.2 if plant != "shrub" else r * 1.5, u * 7.0)                    # (each turned its own way)


def drape(b, mat, a, c, out, length, rng, folds=2.5, cols=8, rows=6, depth=0.07, fan=0.0):
    """A cloth hung from the line a-c (points u, v, z) and falling `length` metres: a grid of `cols` x `rows` quads, gathered at the line and parted
    into `folds` waves across it that deepen toward the foot (`depth` metres toward `out`, a unit (u, v) off the face it hangs on), the hem uneven, the
    sides spread `fan` metres at the foot. One sheet; give it a material drawn from both sides and smooth it (Builder.objects smooth)."""
    a, c = Vector(a), Vector(c)
    o = Vector((out[0], out[1], 0.0))
    side = (c - a).normalized()
    phase = rng.uniform(0.0, math.pi)
    hem = [rng.uniform(0.85, 1.0) for _ in range(cols + 1)]
    grid = []
    for r in range(rows + 1):
        t = r / rows
        row = []
        for k in range(cols + 1):
            s = k / cols
            p = a.lerp(c, s) + side * fan * (s - 0.5) * t
            wave = math.sin(phase + s * folds * 2.0 * math.pi)
            p = p + o * (depth * wave * (0.25 + 0.75 * t) + 0.02 * t)
            p.z -= length * t * hem[k]
            row.append(p)
        grid.append(row)
    for r in range(rows):
        for k in range(cols):
            b.quad(mat, [grid[r][k], grid[r][k + 1], grid[r + 1][k + 1], grid[r + 1][k]])


def pile(b, mat, cu, cv, z, ru, rv, h, rng, n=8, ridges=3.0):
    """Cloth fallen in a heap on a floor at z: one surface over an ellipse `ru` x `rv` round (cu, cv), rising to `h` in its middle, folded in `ridges`
    waves and lumped by chance, its rim on the floor. `n` rings of 12 points."""
    lumps = [(rng.uniform(-ru, ru) * 0.6, rng.uniform(-rv, rv) * 0.6, rng.uniform(0.6, 1.0)) for _ in range(3)]
    phase = rng.uniform(0.0, math.pi)

    def height(x, y, t):
        bump = max(l * math.exp(-((x - lx) ** 2 / (ru * ru) + (y - ly) ** 2 / (rv * rv)) * 4.0) for lx, ly, l in lumps)
        fold = 0.18 * math.sin(phase + ridges * math.atan2(y, x) * 2.0) * t
        return z + h * (1.0 - t * t) * (0.55 + 0.45 * bump + fold)
    rings = []
    for i in range(n + 1):
        t = i / n
        ring = []
        for k in range(12):
            ang = 2.0 * math.pi * k / 12
            x, y = math.cos(ang) * ru * t, math.sin(ang) * rv * t
            ring.append(Vector((cu + x, cv + y, height(x, y, t) if i < n else z)))
        rings.append(ring)
    top = Vector((cu, cv, height(0.0, 0.0, 0.0)))
    for k in range(12):
        bm = b.bm(mat)
        bm.faces.new([bm.verts.new(top), bm.verts.new(rings[1][k]), bm.verts.new(rings[1][(k + 1) % 12])])
    for i in range(1, n):
        for k in range(12):
            k1 = (k + 1) % 12
            b.quad(mat, [rings[i][k], rings[i + 1][k], rings[i + 1][k1], rings[i][k1]])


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
