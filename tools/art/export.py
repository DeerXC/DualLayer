"""export.py - writes the hand-made art for the cooker (docs/ARCHITECTURE.md, Hand-made art): the meshes of a look script, checked against the conventions,
given a second set of texture coordinates with their ambient occlusion baked into a map, and written as glTF with Blender's own exporter, one file and one
map for each piece of the look script (its PIECES; each object carries its "piece").

    blender -b --python tools/art/export.py -- art/harbour/look.py art/harbour_baked BLOCKOUT.glb [--only office,quay] [--preview]

The look script is imported and its build_art() run into an empty scene. Each drawn mesh is then taken as Blender shows it (its modifiers applied, its
transform baked into its vertices) into a collection named for its moments (A, B or AB, from the object's "moment"); the cutters of the booleans are left out.
The solids of the art are the plan's (spec.ART), so the art has no colliders. Each material carries its colour as "albedo" (sRGB), which the exporter
writes into the material's extras, and its sides: Blender's backface culling on (the default of the kit) is one side, off is both (glTF doubleSided).

Pieces: every piece is built, since each occludes the others, but only those of --only (default: all) are unwrapped, baked and written, as
OUT/PIECE.glb and OUT/PIECE_ao.png; a change to one building bakes that building. The cooker packs the maps of the pieces into the town's one map
(town/art.py atlas). --preview writes the meshes with no texture coordinates and no map, in seconds: the game draws them without occlusion (and the
blockout is not needed); a preview is for looking, never for committing.

Occlusion: the meshes of a piece whose material takes the map (its "occlusion", kit.MAPPED: walls, the undersides of the eaves, steps, doors) are
unwrapped into one space ("occlusion": smart projection, every island brought to one scale, all packed together), and Cycles bakes the ambient occlusion
of the scene into the piece's map, as many pixels a side as its surface needs at about its texel (spec.ART_MAP; a power of two; one grey channel, linear: a value, not a
colour; town/png.py). A mesh is baked with only what stands in its moments (PASSES): a ruin of B and the house of A it replaces fill the same space,
and each would black out the other. The meshes of both moments see only what is in both: their one map is right in either. The other meshes (leaves,
louvres, iron: finer than its pixels) have no texture coordinates, and the game gives them none of it. With BLOCKOUT (the .glb of `dlmap export-area`
for the same area) the town's ground and its other solids occlude too, so the foot of a wall on the quay darkens; the blockout's colliders (the plan's
shapes of the art itself), its overlay and its water are left out, and none of it is written into the .glb.
"""
import math
import os
import sys
import importlib.util

import time

import bpy
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "map", "town"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "map", "island"))
import png  # noqa: E402  (tools/map/town/png.py: the same writer and reader as the cooker's)
import spec as plan  # noqa: E402  (tools/map/island/spec.py ART_MAP: the texel of a piece and the sides of its map, the cooker's budget too)

MOMENTS = ("A", "B", "AB")
UV_FILL = 0.6             # the part of a map that packed islands cover, about: a map is made larger by this to keep the texel
AO_DISTANCE = 1.5         # UNITS: metres: how far a surface looks for what hides the sky (a window's reveal, the eave over a wall, the quay at a foot)
AO_SAMPLES = 128          # rays a pixel: fewer leave grain in the map
AO_MARGIN = 16            # UNITS: pixels: each island bleeds this far into the empty space round it, so the smaller mips do not mix in the empty space (bleed)
UV_GAP = 2                # UNITS: pixels between islands (a wider gap is paid for by every island)
UV_ANGLE = 66.0           # UNITS: degrees: smart projection cuts an island where faces turn more than this
PASSES = (("A", ("A", "AB")), ("B", ("B", "AB")), ("AB", ("AB",)))      # the maps of a moment, and the moments of what occludes them
EMPTY = (0.0, 1.0)        # (red, green) of a pixel no pass has written: a baked pixel is grey (red = green), so this is never one


def fail(message):
    print("export: " + message)
    sys.exit(1)


def load(script):
    """The look script as a module, its folder on the path for its own imports."""
    folder = os.path.dirname(os.path.abspath(script))
    sys.path.insert(0, folder)
    spec = importlib.util.spec_from_file_location("look", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def drawn_meshes():
    """The meshes to export: every mesh object that renders (the cutters lie in collections hidden from the render)."""
    hidden = {o for c in bpy.data.collections if c.hide_render for o in c.objects}
    return [o for o in bpy.context.scene.objects if o.type == "MESH" and o not in hidden]


def bake(objects):
    """New objects, one for each drawn mesh, with the modifiers applied and the transform in the vertices, in the collection of their moments."""
    deps = bpy.context.evaluated_depsgraph_get()
    out = {m: bpy.data.collections.new(m) for m in MOMENTS}
    for c in out.values():
        bpy.context.scene.collection.children.link(c)
    baked = []
    for ob in objects:
        moment = ob.get("moment")
        if moment not in MOMENTS:
            fail("%s has no moment (A, B or AB)" % ob.name)
        for mat in ob.data.materials:
            if mat is None or "albedo" not in mat:
                fail("%s has a material without an albedo" % ob.name)
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(deps))
        me.transform(ob.matrix_world)
        new = bpy.data.objects.new(ob.name + "_x", me)
        new["moment"] = moment                                 # written into the node's extras: glTF has no collections
        new["piece"] = ob.get("piece", "")
        out[moment].objects.link(new)
        baked.append(new)
    return baked


def plant_marks():
    """An empty for each plant that the art stands in a pot or on a wall (kit.Builder plant), its place in its extras (x, y, z on the island's axes, the turn about the vertical): the
    town file draws it as an instance (town/art.py marks)."""
    out = []
    for ob in [o for o in bpy.context.scene.objects if o.type == "EMPTY" and "plant" in o]:
        new = bpy.data.objects.new(ob.name + "_x", None)
        for key in ("plant", "size", "front", "moment"):
            new[key] = ob[key]
        new["piece"] = ob.get("piece", "")
        new["place"] = [*ob.matrix_world.translation, ob.matrix_world.to_euler().z]
        bpy.context.scene.collection.objects.link(new)
        out.append(new)
    return out


def occluders(path):
    """The blockout's solids and ground, imported to hide the sky from the art while it is baked; the objects, to be removed before the export."""
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    added = [o for o in bpy.context.scene.objects if o not in before]
    for ob in added:
        if ob.type != "MESH" or ob.name.startswith(("collider", "overlay", "water", "way_")):
            bpy.data.objects.remove(ob)
    return [o for o in bpy.context.scene.objects if o not in before]


def moment_of(ob):
    """A mesh's moments: the art's from its "moment", the blockout's from the end of its name (solid_AB, collider_B; town/area.py)."""
    return ob.get("moment") or ob.name.split(".")[0].rsplit("_", 1)[-1]


def mapped(ob):
    """True when the mesh's material takes the occlusion map."""
    return bool(ob.data.materials) and all(m is None or m.get("occlusion", False) for m in ob.data.materials)


def unwrap(baked, side):
    """One UV map "occlusion" over the meshes of `baked`: islands by smart projection, brought to one scale (a metre is as many pixels everywhere: the
    projection scales each mesh on its own), packed together into the unit square, UV_GAP pixels apart in a map `side` pixels square."""
    margin = UV_GAP / side
    for ob in baked:
        ob.data.uv_layers.new(name="occlusion")
    bpy.ops.object.select_all(action="DESELECT")
    for ob in baked:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = baked[0]
    bpy.ops.object.mode_set(mode="EDIT")                       # every selected mesh is edited at once, so the islands are packed into one space
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(UV_ANGLE), island_margin=margin, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=margin, rotate=True, scale=True)
    bpy.ops.object.mode_set(mode="OBJECT")


def side_for(meshes, texel):
    """The side of the map of a piece: the power of two nearest (as a ratio) to the side that gives `texel` metres a pixel over its surface (UV_FILL of
    the map covered), in spec.ART_MAP piece_sides. Nearest, not the next one up: rounding up gave one piece 4096 and the town's map 8192 a side, four
    times the memory."""
    area = sum(p.area for ob in meshes for p in ob.data.polygons)
    want = math.sqrt(area / UV_FILL) / texel
    side = 2 ** round(math.log2(max(want, 1.0)))
    low, high = plan.ART_MAP["piece_sides"]
    return min(max(side, low), high), area


def bake_device():
    """GPU when Cycles finds one (OptiX, else CUDA, else HIP), CPU otherwise: the bake is rays against the scene, which a GPU traces many times faster.
    Printed once, so a slow bake on a machine without one says why."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP"):
        try:
            prefs.compute_device_type = kind
        except TypeError:                                       # not built into this Blender
            continue
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == kind]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == kind
            if not getattr(bake_device, "said", False):
                print("export: baking on %s (%s)" % (kind, gpus[0].name))
                bake_device.said = True
            return "GPU"
    print("export: no GPU for Cycles; baking on the CPU")
    return "CPU"


def joined_copy(objects):
    """A copy of `objects` joined into one mesh in the scene, with their materials and their "occlusion" coordinates (the bake writes through them into
    the same map). Baking one object instead of thirty made a piece's bake several times faster: Cycles bakes the selected objects one after another,
    and each goes over every pixel of the map."""
    copies = []
    for ob in objects:
        c = ob.copy()
        c.data = ob.data.copy()
        bpy.context.scene.collection.objects.link(c)
        c.hide_render = False
        copies.append(c)
    bpy.ops.object.select_all(action="DESELECT")
    for c in copies:
        c.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.data.uv_layers.active = joined.data.uv_layers["occlusion"]
    return joined


def bake_occlusion(baked, path, side):
    """Bakes the ambient occlusion of the scene into one map `side` pixels square over the "occlusion" UV of `baked`, one pass for each moment
    (PASSES: the rest of the scene hidden from the render meanwhile), and writes it to `path` (PNG, 8 bits, linear). Blender's own margin would spill a
    pass over the islands another pass has baked, so the passes bake without one and the margin is grown afterwards (bleed)."""
    image = bpy.data.images.new("occlusion", side, side, alpha=False, is_data=True)
    image.colorspace_settings.name = "Non-Color"
    empty = np.tile(np.array([EMPTY[0], EMPTY[1], 0.0, 1.0], np.float32), side * side)
    image.pixels.foreach_set(empty)
    for mat in {m for ob in baked for m in ob.data.materials if m is not None}:     # (a boolean adds an empty slot for its cutters)
        old = mat.node_tree.nodes.get("occlusion_target")      # a material shared with a piece baked before: its node now writes into this map
        if old is not None:
            mat.node_tree.nodes.remove(old)
        node = mat.node_tree.nodes.new("ShaderNodeTexImage")   # the bake writes into the active image node of each material
        node.name = "occlusion_target"
        node.image = image
        mat.node_tree.nodes.active = node
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = bake_device()
    sc.cycles.samples = AO_SAMPLES
    sc.world = sc.world or bpy.data.worlds.new("world")
    sc.world.light_settings.distance = AO_DISTANCE
    sc.render.bake.margin = 0
    sc.render.bake.target = "IMAGE_TEXTURES"
    for ob in baked:
        ob.data.uv_layers.active = ob.data.uv_layers["occlusion"]
    everything = [ob for ob in sc.objects if ob.type == "MESH"]
    for moment, seen in PASSES:
        targets = [ob for ob in baked if moment_of(ob) == moment]
        if not targets:
            continue
        for ob in everything:
            ob.hide_render = moment_of(ob) not in seen
        joined = joined_copy(targets)                             # one object: Cycles bakes object by object, each over the whole map
        for ob in targets:
            ob.hide_render = True                                 # the copy stands in for them (two coincident surfaces would occlude each other)
        bpy.ops.object.select_all(action="DESELECT")
        joined.select_set(True)
        bpy.context.view_layer.objects.active = joined
        bpy.ops.object.bake(type="AO", use_clear=False, margin=0)
        bpy.data.meshes.remove(joined.data)
    for ob in everything:
        ob.hide_render = False
    pixels = np.empty(side * side * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    rgba = pixels.reshape(side, side, 4)[::-1]                    # Blender's rows run from the bottom, a PNG's from the top; the map is grey: one channel
    written = ~((rgba[..., 0] == EMPTY[0]) & (rgba[..., 1] == EMPTY[1]))
    grey = bleed(rgba[..., 0], written, AO_MARGIN)
    png.write_grey(path, np.clip(np.rint(grey * 255.0), 0, 255).astype(np.uint8))
    bpy.data.images.remove(image)


def shifted(a, dy, dx):
    """`a` moved by (dy, dx) pixels, zeros where nothing moves in (no wrap round the edges)."""
    out = np.zeros_like(a)
    h, w = a.shape
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = a[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


def bleed(grey, written, n):
    """Grows each island of the map `n` pixels into the empty space round it, a ring at a time, each new pixel the mean of its written neighbours, so
    that the smaller mips do not mix the empty space into an island's edge. What is still empty after that is white: no occlusion."""
    value = np.where(written, grey, 0.0).astype(np.float32)
    done = written.copy()
    for _ in range(n):
        total = np.zeros_like(value)
        count = np.zeros_like(value)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            total += shifted(value, dy, dx)
            count += shifted(done.astype(np.float32), dy, dx)
        ring = ~done & (count > 0)
        value[ring] = total[ring] / count[ring]
        done |= ring
    value[~done] = 1.0
    return value


def export_piece(objects, glb):
    """Writes `objects` (only) to `glb`."""
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_extras=True, export_yup=True, export_apply=False, export_texcoords=True,
                              export_normals=True, export_materials="EXPORT", export_cameras=False, export_lights=False, use_selection=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    only = None
    if "--only" in args:
        k = args.index("--only")
        only = set(args[k + 1].split(","))
        del args[k:k + 2]
    preview = "--preview" in args
    rest = [a for a in args if a != "--preview"]
    script, folder = os.path.abspath(rest[0]), os.path.abspath(rest[1])
    blockout = os.path.abspath(rest[2]) if len(rest) > 2 and not preview else None
    os.makedirs(folder, exist_ok=True)
    clock = time.time()

    def lap(what):
        nonlocal clock
        print("export: %-28s %6.1f s" % (what, time.time() - clock))
        clock = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    look = load(script)
    look.build_art()
    pieces = list(look.PIECES)
    if only is not None and not only <= set(pieces):
        fail("no such piece: %s (the pieces: %s)" % (", ".join(sorted(only - set(pieces))), ", ".join(pieces)))
    objects = drawn_meshes()
    bpy.context.view_layer.update()
    marks = plant_marks()
    baked = bake(objects)
    for ob in objects:                                          # the sources and the cutters do not go into the file
        bpy.data.objects.remove(ob)
    for ob in list(bpy.context.scene.objects):
        if ob not in baked and ob not in marks:
            bpy.data.objects.remove(ob)
    stray = sorted({ob.name for ob in baked + marks if ob["piece"] not in pieces})
    if stray:
        fail("meshes in no piece: %s" % ", ".join(stray[:5]))
    lap("built (%d meshes)" % len(baked))
    hide = occluders(blockout) if blockout else []
    if blockout:
        lap("blockout read")
    for name in pieces:
        if only is not None and name not in only:
            continue
        mine = [ob for ob in baked if ob["piece"] == name]
        maps = [ob for ob in mine if mapped(ob)]
        glb, ao_png = os.path.join(folder, name + ".glb"), os.path.join(folder, name + "_ao.png")
        if preview or not maps:
            if os.path.exists(ao_png):
                os.remove(ao_png)                               # a preview has no map: one left from a bake would be read with meshes it does not fit
        else:
            side, area = side_for(maps, plan.ART_MAP["texel_of"].get(name, plan.ART_MAP["texel"]))
            unwrap(maps, side)
            bake_occlusion(maps, ao_png, side)                  # every mesh of the scene occludes; only this piece's are written
            lap("%s: %d m2, %d px baked" % (name, area, side))
        export_piece(mine + [ob for ob in marks if ob["piece"] == name], glb)
        tris = {m: 0 for m in MOMENTS}
        for ob in mine:
            ob.data.calc_loop_triangles()
            tris[ob.users_collection[0].name] += len(ob.data.loop_triangles)
        print("export: %s: %d objects (%d in the occlusion map); triangles A %d, B %d, AB %d%s" % (glb, len(mine), len(maps), tris["A"], tris["B"], tris["AB"],
                                                                                           " (preview: no map)" if preview else "" if blockout else " (without the town)"))
    lap("written")


main()
