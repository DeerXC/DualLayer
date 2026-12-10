"""clipdump.py - a Blender script: reads animation clips (.fbx) and writes each one's bones as plain numbers (.json).

Why:    FBX is a closed and large format; Blender's importer reads it well. This script only takes the numbers out:
        the retarget is plain Python in tools/skin/clips.py, where it is tested without Blender.
Use:    .\\tools\\blender.ps1 -Script tools/skin/clipdump.py -ScriptArgs <out folder>,<folder of .fbx clips>
        writes <out folder>/<stem of the fbx>.json for every .fbx of the folder (a folder, as the Mixamo names have
        spaces, which the argument list of blender.ps1 would split).
Writes: {"fps", "frames", "bones": [{"name", "parent", "rest": 4x4, "poses": [4x4 per frame]}]}
        Every matrix is in Blender's world space (right-handed, +Z up, metres), column vectors, row by row: the
        armature object's matrix times the bone's (matrix_local at rest, the pose bone's matrix per frame), so the
        importer's unit scale (FBX centimetres) is already applied.
"""
import json
import pathlib
import sys

import bpy


def rows(m):
    return [[round(m[r][c], 6) for c in range(4)] for r in range(4)]


def dump(fbx, out_dir):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(fbx))
    arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
    action = arm.animation_data.action
    first, last = (int(round(f)) for f in action.frame_range)
    scene = bpy.context.scene
    fps = scene.render.fps / scene.render.fps_base
    bones = [{"name": b.name, "parent": b.parent.name if b.parent else "",
              "rest": rows(arm.matrix_world @ b.matrix_local), "poses": []} for b in arm.data.bones]
    for frame in range(first, last + 1):
        scene.frame_set(frame)
        for entry in bones:
            entry["poses"].append(rows(arm.matrix_world @ arm.pose.bones[entry["name"]].matrix))
    out = out_dir / (fbx.stem + ".json")
    out.write_text(json.dumps({"fps": fps, "frames": last - first + 1, "bones": bones}))
    print("clipdump: %s, %d frames at %g fps, %d bones -> %s" % (fbx.name, last - first + 1, fps, len(bones), out))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    out_dir = pathlib.Path(args[0])
    out_dir.mkdir(parents=True, exist_ok=True)
    for path in sorted(pathlib.Path(args[1]).glob("*.fbx")):
        dump(path, out_dir)


main()
