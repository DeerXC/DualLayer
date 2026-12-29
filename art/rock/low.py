"""Step 4, in Blender: the fine mesh made coarse, coarser far from the ways, and unfolded into one map, where far rock has fewer texels.

    .\\tools\\blender.ps1 -Script art/rock/low.py
"""
import math
from pathlib import Path

import bpy
import numpy as np

WORK = Path(__file__).resolve().parents[2] / 'build' / 'art' / 'rock'
# (name, up to how many metres from a way, triangles to a square metre, texels to a metre as a part of those of the nearest rock)
PARTS = (('beside', 3.0, 46, 1.0), ('near', 6.0, 46, 0.6), ('far', 1e9, 16, 0.3))


def mesh_of(name, v, f):
    m = bpy.data.meshes.new(name)
    m.vertices.add(len(v)); m.vertices.foreach_set('co', v.astype(np.float32).ravel())
    m.loops.add(3 * len(f)); m.loops.foreach_set('vertex_index', f.astype(np.int32).ravel())
    m.polygons.add(len(f)); m.polygons.foreach_set('loop_start', np.arange(0, 3 * len(f), 3, dtype=np.int32))
    m.update(calc_edges=True); m.validate()
    o = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(o)
    return o


def thinned(o, ratio, fixed):
    """The mesh with `ratio` of its triangles; the points `fixed` stay, since the other part has them too and a gap opened between the two."""
    g = o.vertex_groups.new(name='free')
    g.add(np.setdiff1d(np.arange(len(o.data.vertices)), fixed).tolist(), 1.0, 'REPLACE')
    bpy.context.view_layer.objects.active = o
    d = o.modifiers.new('thin', 'DECIMATE')
    d.vertex_group, d.vertex_group_factor, d.ratio, d.use_collapse_triangulate = 'free', 1.0, min(1.0, ratio), True
    bpy.ops.object.modifier_apply(modifier='thin')


def edit(run):
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    run()
    bpy.ops.object.mode_set(mode='OBJECT')


def unfold():
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.3, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.average_islands_scale()


def pack():
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(margin_method='ADD', margin=0.0006, rotate=True, shape_method='AABB')


def read(o):
    m = o.data
    v, f, uv = np.empty(3 * len(m.vertices), np.float32), np.empty(3 * len(m.polygons), np.int32), np.empty(6 * len(m.polygons), np.float32)
    m.vertices.foreach_get('co', v); m.loops.foreach_get('vertex_index', f); m.uv_layers.active.data.foreach_get('uv', uv)
    return v.reshape(-1, 3).astype(np.float64), f.reshape(-1, 3), uv.reshape(-1, 3, 2)


bpy.ops.wm.read_factory_settings(use_empty=True)
with np.load(WORK / 'fine.npz') as z:
    v, f, way = z['v'], z['f'], z['way']
area = 0.5 * np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
zone = np.searchsorted([p[1] for p in PARTS], way[f].mean(1), side='right')
corner = np.unique(np.stack([f.ravel(), np.repeat(zone, 3)], 1), axis=0)[:, 0]
shared = np.unique(corner[1:][corner[1:] == corner[:-1]])          # the points of two parts
objects = []
for k, (name, _to, per, scale) in enumerate(PARTS):
    on = zone == k
    keep, own = np.unique(f[on], return_inverse=True)
    o = mesh_of(name, v[keep], own.reshape(-1, 3))
    thinned(o, per * area[on].sum() / on.sum(), np.flatnonzero(np.isin(keep, shared)))
    objects.append((o, scale))
bpy.ops.object.select_all(action='DESELECT')
for o, _scale in objects:
    o.select_set(True)
bpy.context.view_layer.objects.active = objects[0][0]
edit(unfold)
for o, scale in objects:
    layer = o.data.uv_layers.active.data
    uv = np.empty(2 * len(layer), np.float32)
    layer.foreach_get('uv', uv)
    layer.foreach_set('uv', uv * scale)
edit(pack)
made, n = [], 0
for o, _scale in objects:
    a, b, c = read(o)
    made.append((a, b + n, c))
    n += len(a)
v, f, uv = (np.concatenate(p) for p in zip(*made))
np.savez(WORK / 'low.npz', v=v, f=f, uv=uv)
print('export: rock, %d triangles' % len(f))
