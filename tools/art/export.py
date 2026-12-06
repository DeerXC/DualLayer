"""export.py - writes a piece of hand-made art for the cooker (docs/SLICE.md, phase 2): the meshes of a look script, checked against the conventions and
written as glTF with Blender's own exporter.

    blender -b --python tools/art/export.py -- art/harbour_west/look.py art/harbour_west.glb

The look script is imported and its build_art() run into an empty scene. Each drawn mesh is then taken as Blender shows it (its modifiers applied, its
transform baked into its vertices) into a collection named for its moments (A, B or AB, from the object's "moment"); the cutters of the booleans are left out.
Objects named COL_* would be colliders; the slice has none (its solids are the plan's, spec.ART). Each material carries its colour as "albedo" (sRGB), which
the exporter writes into the material's extras. The cooker (tools/map/town/art.py) reads the result without Blender.
"""
import importlib.util
import os
import sys

import bpy

MOMENTS = ("A", "B", "AB")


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


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    script, glb = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    load(script).build_art()
    objects = drawn_meshes()
    baked = bake(objects)
    for ob in objects:                                          # the sources and the cutters do not go into the file
        bpy.data.objects.remove(ob)
    for ob in list(bpy.context.scene.objects):
        if ob not in baked:
            bpy.data.objects.remove(ob)
    tris = {m: 0 for m in MOMENTS}
    for ob in baked:
        ob.data.calc_loop_triangles()
        tris[ob.users_collection[0].name] += len(ob.data.loop_triangles)
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_extras=True, export_yup=True, export_apply=False, export_texcoords=False,
                              export_normals=True, export_materials="EXPORT", export_cameras=False, export_lights=False)
    print("export: %s: %d objects; triangles A %d, B %d, AB %d" % (glb, len(baked), tris["A"], tris["B"], tris["AB"]))


main()
