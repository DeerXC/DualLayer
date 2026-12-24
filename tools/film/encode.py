"""encode.py - the pictures of a folder as an H.264 film, by Blender's own encoder: blender -b --python encode.py -- FOLDER OUT.mp4 RATE (tools/film.py)."""
import sys
from pathlib import Path

import bpy

folder, out, rate = sys.argv[sys.argv.index("--") + 1:]
pictures = sorted(p.name for p in Path(folder).glob("*.jpg"))
scene = bpy.context.scene
editor = scene.sequence_editor_create()
strips = editor.strips if hasattr(editor, "strips") else editor.sequences
strip = strips.new_image(name="reel", filepath=str(Path(folder) / pictures[0]), channel=1, frame_start=1)
for name in pictures[1:]:
    strip.elements.append(name)
strip.frame_final_duration = len(pictures)
size = strip.elements[0]
render = scene.render
render.resolution_x, render.resolution_y, render.resolution_percentage = size.orig_width or 1920, size.orig_height or 1080, 100
render.fps = int(rate)
render.use_sequencer = True
scene.frame_start, scene.frame_end = 1, len(pictures)
scene.view_settings.view_transform = "Standard"  # WHY: the pictures are finished; the default would grade them a second time
if hasattr(render.image_settings, "media_type"):
    render.image_settings.media_type = "VIDEO"
render.image_settings.file_format = "FFMPEG"
render.ffmpeg.format = "MPEG4"
render.ffmpeg.codec = "H264"
render.ffmpeg.constant_rate_factor = "HIGH"
render.ffmpeg.gopsize = int(rate)
render.filepath = out
bpy.ops.render.render(animation=True)
