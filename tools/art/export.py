"""export.py - writes a piece of hand-made art for the cooker (docs/SLICE.md, phases 2 and 3): the meshes of a look script, checked against the conventions,
given a second set of texture coordinates with their ambient occlusion baked into a map, and written as glTF with Blender's own exporter.

    blender -b --python tools/art/export.py -- art/harbour/look.py art/harbour.glb [BLOCKOUT.glb]

The look script is imported and its build_art() run into an empty scene. Each drawn mesh is then taken as Blender shows it (its modifiers applied, its
transform baked into its vertices) into a collection named for its moments (A, B or AB, from the object's "moment"); the cutters of the booleans are left out.
The solids of the art are the plan's (spec.ART), so the art has no colliders. Each material carries its colour as "albedo" (sRGB), which the exporter
writes into the material's extras, and its sides: Blender's backface culling on (the default of the kit) is one side, off is both (glTF doubleSided).

Occlusion: the meshes whose material takes the map (its "occlusion", kit.MAPPED: walls, the undersides of the eaves, steps, doors) are unwrapped into one shared space
("occlusion": smart projection, every island brought to one scale, all packed together) and Cycles bakes the ambient occlusion of the scene into one map, written beside the .glb as NAME_ao.png (one grey channel, linear: a value, not a colour; write_grey_png).
A mesh is baked with only what stands in its moments (PASSES): a ruin of B and the house of A it replaces fill the same space, and each would black out
the other. The meshes of both moments see only what is in both: their one map is right in either. The other meshes (leaves, louvres, iron: finer than its pixels)
have no texture coordinates, and the game gives them none of it. With BLOCKOUT (the .glb of
`dlmap export-area` for the same area) the town's ground and its other solids occlude too, so the foot of a wall on the quay darkens; the blockout's
colliders (the plan's shapes of the art itself), its overlay and its water are left out, and none of it is written into the .glb.
"""
import math
import os
import struct
import sys
import zlib
import importlib.util

import bpy
import numpy as np

MOMENTS = ("A", "B", "AB")
AO_SIZE = 4096            # UNITS: pixels: the side of the map; about 3 cm a pixel over the surfaces of the quay row
AO_DISTANCE = 1.5         # UNITS: metres: how far a surface looks for what hides the sky (a window's reveal, the eave over a wall, the quay at a foot)
AO_SAMPLES = 128          # rays a pixel: fewer leave grain in the map
AO_MARGIN = 16            # UNITS: pixels: each island bleeds this far into the empty space round it, so the smaller mips do not mix in the empty space (bleed)
UV_MARGIN = 0.0005        # the gap between islands, as a part of the map's side (2 pixels of 4096: a wider gap is paid for by every island)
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
        out[moment].objects.link(new)
        baked.append(new)
    return baked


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


def unwrap(baked):
    """One UV map "occlusion" over the meshes of `baked`: islands by smart projection, brought to one scale (a metre is as many pixels everywhere: the
    projection scales each mesh on its own), packed together into the unit square."""
    for ob in baked:
        ob.data.uv_layers.new(name="occlusion")
    bpy.ops.object.select_all(action="DESELECT")
    for ob in baked:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = baked[0]
    bpy.ops.object.mode_set(mode="EDIT")                       # every selected mesh is edited at once, so the islands are packed into one space
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(UV_ANGLE), island_margin=UV_MARGIN, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=UV_MARGIN, rotate=True, scale=True)
    bpy.ops.object.mode_set(mode="OBJECT")


def bake_occlusion(baked, path):
    """Bakes the ambient occlusion of the scene into one map over the "occlusion" UV of `baked`, one pass for each moment (PASSES: the rest of the
    scene hidden from the render meanwhile), and writes it to `path` (PNG, 8 bits, linear). Blender's own margin would spill a pass over the islands
    another pass has baked, so the passes bake without one and the margin is grown afterwards (bleed)."""
    image = bpy.data.images.new("occlusion", AO_SIZE, AO_SIZE, alpha=False, is_data=True)
    image.colorspace_settings.name = "Non-Color"
    empty = np.tile(np.array([EMPTY[0], EMPTY[1], 0.0, 1.0], np.float32), AO_SIZE * AO_SIZE)
    image.pixels.foreach_set(empty)
    for mat in {m for ob in baked for m in ob.data.materials if m is not None}:     # (a boolean adds an empty slot for its cutters)
        node = mat.node_tree.nodes.new("ShaderNodeTexImage")   # the bake writes into the active image node of each material
        node.image = image
        mat.node_tree.nodes.active = node
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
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
        bpy.ops.object.select_all(action="DESELECT")
        for ob in targets:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = targets[0]
        bpy.ops.object.bake(type="AO", use_clear=False, margin=0)
    for ob in everything:
        ob.hide_render = False
    pixels = np.empty(AO_SIZE * AO_SIZE * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    rgba = pixels.reshape(AO_SIZE, AO_SIZE, 4)[::-1]              # Blender's rows run from the bottom, a PNG's from the top; the map is grey: one channel
    written = ~((rgba[..., 0] == EMPTY[0]) & (rgba[..., 1] == EMPTY[1]))
    grey = bleed(rgba[..., 0], written, AO_MARGIN)
    write_grey_png(path, np.clip(np.rint(grey * 255.0), 0, 255).astype(np.uint8))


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


def write_grey_png(path, rows):
    """Writes 8-bit rows (height, width) as a greyscale PNG. Blender saves RGB, three times the bytes of the same map; each row is filtered as its
    difference from the row above (PNG filter 2, "Up"), which leaves the smooth shading of the map near zero, so it deflates small."""
    up = np.diff(rows, axis=0, prepend=np.zeros((1, rows.shape[1]), np.uint8))           # wraps modulo 256, as the filter does
    raw = np.hstack([np.full((len(rows), 1), 2, np.uint8), up]).tobytes()

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", rows.shape[1], rows.shape[0], 8, 0, 0, 0, 0)        # width, height, 8 bits, greyscale, deflate, no interlace
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    script, glb = os.path.abspath(args[0]), os.path.abspath(args[1])
    blockout = os.path.abspath(args[2]) if len(args) > 2 else None
    ao_png = os.path.splitext(glb)[0] + "_ao.png"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    load(script).build_art()
    objects = drawn_meshes()
    baked = bake(objects)
    for ob in objects:                                          # the sources and the cutters do not go into the file
        bpy.data.objects.remove(ob)
    for ob in list(bpy.context.scene.objects):
        if ob not in baked:
            bpy.data.objects.remove(ob)
    maps = [ob for ob in baked if mapped(ob)]
    unwrap(maps)
    hide = occluders(blockout) if blockout else []
    bake_occlusion(maps, ao_png)                                # every mesh of the scene occludes; only `maps` are written
    for ob in hide:
        bpy.data.objects.remove(ob)
    tris = {m: 0 for m in MOMENTS}
    for ob in baked:
        ob.data.calc_loop_triangles()
        tris[ob.users_collection[0].name] += len(ob.data.loop_triangles)
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_extras=True, export_yup=True, export_apply=False, export_texcoords=True,
                              export_normals=True, export_materials="EXPORT", export_cameras=False, export_lights=False)
    print("export: %s: %d objects (%d in the occlusion map); triangles A %d, B %d, AB %d; occlusion %s%s" % (glb, len(baked), len(maps), tris["A"], tris["B"], tris["AB"], ao_png,
                                                                                   "" if blockout else " (without the town)"))


main()
