#!/usr/bin/env python3
"""figure.py - writes the test figure of the skinning (`DualLayer.exe --skin-test`) as a .glb and cooks it.

Why:    a figure whose every number is known proves the cooker and the skinning before a real VRoid character exists,
        and it is free of any licence. It uses what a VRoid file uses: a node above the joints that is not a joint
        (folded into the root), joints listed children first (sorted by the cooker), a joint turned at rest (the arms),
        two meshes with two skins over one skeleton, VRM 1.0 humanoid names, an opaque and a cut-out two-sided
        material with embedded PNGs, weights blended across the joints, and a face material named as VRoid names it
        (Face_00_SKIN) on a head of flat facets and a nose, which the game lights with the normals of a sphere; and
        what VRoid adds in VRM 1.0: MToon on two materials (the flag stays plain glTF), a morph target on the face
        bound by two expressions, a spring of two joints whose tail is a node outside every skin (as VRoid's chains
        end), colliders of both shapes in two groups, and a look-at.
The figure (glTF space: right-handed, +Y up, faces +Z, metres): a column 1.6 m tall of radius 0.12 on the joints
        hips (0.05 m), spine (0.55), chest (1.05) and head (1.5); two arms 0.5 m long from the chest at 1.40 m, out to
        each side along their joints' +Y; a head of flat facets (radius 0.15 m at 1.75 m) with two eyes, a mouth and a
        nose facing +Z; a round cut-out flag above the head; a tail 0.4 m long hanging from the back of the head on
        the joints tail1 and tail2 (a spring centred on the hips), with the node tail_end 0.2 m below tail2 as the
        spring's tail; the morph target "nose_long" moves the tip of the nose 4 cm forward, bound by the expressions
        "surprised" (weight 0.5) and "nose" (weight 1, binary, blocks the blink).
Output: build/skin/figure.glb, then data/test/figure.dls and data/test/figure_0.png .. figure_2.png (cook.py).
Use:    python tools/skin/figure.py
Plain Python 3 and NumPy.
"""
import math
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import cook  # noqa: E402
import glb  # noqa: E402
from test_textures import png_bytes  # noqa: E402

ROOT = HERE.parent.parent
GLB = ROOT / "build" / "skin" / "figure.glb"
OUT = ROOT / "data" / "test" / "figure.dls"

RADIUS, ARM_RADIUS, ARM_LENGTH, TOP = 0.12, 0.045, 0.5, 1.6
SEGMENTS = 12
HEAD_CENTRE, HEAD_RADIUS = (0.0, 1.75, 0.0), 0.15
HEAD_SEGMENTS, HEAD_RINGS = 8, 5     # few, so that its facets show unless the game lights it as a sphere
TAIL_LENGTH, TAIL_RADIUS = 0.4, 0.025
NOSE_MOVE = (0.0, 0.0, 0.04)        # metres: where the morph target takes the tip of the nose
BLEND = 0.12            # metres on each side of a joint of the column where two joints share the weight
S45 = math.sqrt(0.5)
# name, parent node, translation, rotation (x, y, z, w); node 0 is not a joint
NODES = [("figure", -1, (0, 0.05, 0), (0, 0, 0, 1)),
         ("hips", 0, (0, 0, 0), (0, 0, 0, 1)),
         ("spine", 1, (0, 0.5, 0), (0, 0, 0, 1)),
         ("chest", 2, (0, 0.5, 0), (0, 0, 0, 1)),
         ("head", 3, (0, 0.45, 0), (0, 0, 0, 1)),
         ("arm.L", 3, (0.12, 0.35, 0), (0, 0, -S45, S45)),    # -90 degrees round Z: its +Y points along +X
         ("arm.R", 3, (-0.12, 0.35, 0), (0, 0, S45, S45)),
         ("tail1", 4, (0, 0.05, -0.16), (1, 0, 0, 0)),         # half a turn round X: its +Y points down
         ("tail2", 7, (0, 0.2, 0), (0, 0, 0, 1)),
         ("tail_end", 8, (0, 0.2, 0), (0, 0, 0, 1))]         # the spring's tail: in no skin
HUMAN = {"hips": 1, "spine": 2, "chest": 3, "head": 4, "leftUpperArm": 5, "rightUpperArm": 6}
BODY_JOINTS = [5, 6, 1, 2, 3, 4]      # children first on purpose: the cooker puts parents first
TAIL_JOINTS = [7, 8]
# MToon as VRoid writes it for clothes and for skin (player.vrm's numbers, rounded); the flag has none
CLOTH_TOON = {"specVersion": "1.0", "shadeColorFactor": [0.62, 0.67, 0.93], "shadingShiftFactor": -0.05,
              "shadingToonyFactor": 0.95, "giEqualizationFactor": 0.9, "parametricRimColorFactor": [0.2, 0.2, 0.2],
              "parametricRimFresnelPowerFactor": 4.0, "parametricRimLiftFactor": 0.1, "rimLightingMixFactor": 1.0,
              "outlineWidthMode": "worldCoordinates", "outlineWidthFactor": 0.002,
              "outlineColorFactor": [0.06, 0.01, 0.01], "outlineLightingMixFactor": 1.0, "renderQueueOffsetNumber": 0}
FACE_TOON = {"specVersion": "1.0", "shadeColorFactor": [0.93, 0.62, 0.71], "shadingShiftFactor": 0.62,
             "shadingToonyFactor": 0.82, "renderQueueOffsetNumber": -1}
# the spring of the tail: two joints and the tail node; a sphere on the head and a capsule down the back
SPRINGS = {"specVersion": "1.0",
           "colliders": [{"node": 4, "shape": {"sphere": {"offset": [0, 0, 0], "radius": 0.15}}},
                         {"node": 3, "shape": {"capsule": {"offset": [0.01, 0.1, -0.1], "radius": 0.08,
                                                           "tail": [0.01, 0.4, -0.1]}}}],
           "colliderGroups": [{"name": "head", "colliders": [0]}, {"name": "back", "colliders": [1, 0]}],
           "springs": [{"name": "tail", "center": 1, "colliderGroups": [0, 1],
                        "joints": [{"node": 7, "hitRadius": 0.02, "stiffness": 1.0, "gravityPower": 0.5,
                                    "gravityDir": [0.6, -0.8, 0], "dragForce": 0.4},
                                   {"node": 8, "hitRadius": 0.02, "stiffness": 0.8, "gravityPower": 0.5,
                                    "gravityDir": [0, -1, 0], "dragForce": 0.4},
                                   {"node": 9}]}]}
LOOK_AT = {"type": "bone", "offsetFromHeadBone": [0.01, 0.06, 0.02],
           "rangeMapHorizontalInner": {"inputMaxValue": 90, "outputScale": 8},
           "rangeMapHorizontalOuter": {"inputMaxValue": 90, "outputScale": 12},
           "rangeMapVerticalDown": {"inputMaxValue": 90, "outputScale": 10},
           "rangeMapVerticalUp": {"inputMaxValue": 60, "outputScale": 10}}
COLUMN = [(1, 0.05), (2, 0.55), (3, 1.05), (4, 1.5)]     # node, height of the joint


def node_json():
    out = []
    for i, (name, parent, t, r) in enumerate(NODES):
        node = {"name": name, "translation": list(t), "rotation": list(r)}
        children = [k for k, n in enumerate(NODES) if n[1] == i]
        if children:
            node["children"] = children
        out.append(node)
    return out


def globals_of(nodes):
    parents = cook.node_parents({"nodes": nodes})
    return cook.global_matrices({"nodes": nodes}, parents)


def column_weights(y):
    """(nodes, weights) of a point of the column at height y: one joint, or two near the joint between them."""
    for (lower, _), (upper, h) in zip(COLUMN, COLUMN[1:]):
        if abs(y - h) < BLEND:
            t = 0.5 + (y - h) / (2 * BLEND)
            return (lower, upper), (1 - t, t)
    owner = [n for n, h in COLUMN if h <= y + 1e-9][-1] if y >= COLUMN[0][1] else COLUMN[0][0]
    return (owner,), (1.0,)


def orient(tris, pos, nrm):
    """Turns every triangle so that it is counter-clockwise seen from where its normals point (glTF's front)."""
    out = []
    for a, b, c in tris:
        face = np.cross(pos[b] - pos[a], pos[c] - pos[a])
        out.append((a, b, c) if face @ (nrm[a] + nrm[b] + nrm[c]) > 0 else (a, c, b))
    return out


class Mesh:
    def __init__(self):
        self.pos, self.nrm, self.uv, self.joints, self.weights, self.tris = [], [], [], [], [], []
        self.moved = []     # the vertices the morph target moves (the face's nose tip)

    def vertex(self, p, n, uv, nodes, weights):
        j = list(nodes) + [nodes[0]] * (4 - len(nodes))
        w = list(weights) + [0.0] * (4 - len(weights))
        self.pos.append(p), self.nrm.append(n), self.uv.append(uv), self.joints.append(j), self.weights.append(w)
        return len(self.pos) - 1

    def tube(self, frame, length, radius, step, weights_at, v_scale):
        """A tube along +Y of `frame` (column-vector 4 x 4), closed at its far end; weights_at(y along it)."""
        rings = int(round(length / step))
        first = len(self.pos)
        for i in range(rings + 1):
            y = length * i / rings
            nodes, w = weights_at(y)
            for s in range(SEGMENTS + 1):        # one more: the seam has two uvs
                a = 2 * math.pi * s / SEGMENTS
                local = np.array([radius * math.sin(a), y, radius * math.cos(a), 1.0])
                normal = frame[:3, :3] @ np.array([math.sin(a), 0.0, math.cos(a)])
                self.vertex((frame @ local)[:3], normal, (2.0 * s / SEGMENTS, y * v_scale), nodes, w)
        row = SEGMENTS + 1
        for i in range(rings):
            for s in range(SEGMENTS):
                a, b = first + i * row + s, first + i * row + s + 1
                c, d = b + row, a + row
                self.tris += [(a, b, c), (a, c, d)]
        # the far cap: a ring with the normal of the end and a centre
        nodes, w = weights_at(length)
        end = frame[:3, :3] @ np.array([0.0, 1.0, 0.0])
        centre = self.vertex((frame @ np.array([0, length, 0, 1.0]))[:3], end, (0.5, 0.5), nodes, w)
        ring = [self.vertex(self.pos[first + rings * row + s], end, (0.5, 0.5), nodes, w) for s in range(SEGMENTS)]
        self.tris += [(centre, ring[s], ring[(s + 1) % SEGMENTS]) for s in range(SEGMENTS)]

    def arrays(self):
        pos, nrm = np.array(self.pos), np.array(self.nrm)
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
        return pos, nrm, np.array(self.uv), np.array(self.joints), np.array(self.weights), np.array(
            orient(self.tris, pos, nrm))


def body(globals_):
    mesh = Mesh()
    base = np.eye(4)
    base[1, 3] = 0.05
    mesh.tube(base, TOP - 0.05, RADIUS, 0.05, lambda y: column_weights(y + 0.05), 2.0)
    for arm in (5, 6):
        shoulder = lambda y, arm=arm: ((3, arm), (0.5, 0.5)) if y < 1e-6 else ((arm,), (1.0,))
        mesh.tube(globals_[arm], ARM_LENGTH, ARM_RADIUS, 0.1, shoulder, 1.0)
    return mesh


def tail(globals_):
    """The tail: a thin tube along tail1's +Y (down), on tail1 near the head and on tail2 below, blended between."""
    mesh = Mesh()

    def weights_at(y):
        t = min(max((y - 0.15) / 0.1, 0.0), 1.0)
        if t <= 0.0:
            return (7,), (1.0,)
        if t >= 1.0:
            return (8,), (1.0,)
        return (7, 8), (1.0 - t, t)

    mesh.tube(globals_[7], TAIL_LENGTH, TAIL_RADIUS, 0.05, weights_at, 1.0)
    return mesh


def flag():
    """A square above the head, in the XY plane; the texture cuts the disc out of it. Weight: the head."""
    mesh = Mesh()
    corners = [(-0.15, 1.95), (0.15, 1.95), (0.15, 2.25), (-0.15, 2.25)]
    uvs = [(0, 1), (1, 1), (1, 0), (0, 0)]
    for (x, y), uv in zip(corners, uvs):
        mesh.vertex((x, y, 0.0), (0.0, 0.0, 1.0), uv, (4,), (1.0,))
    mesh.tris = [(0, 1, 2), (0, 2, 3)]
    return mesh


def head_point(u, v, radius=HEAD_RADIUS):
    """A point of the head's sphere: u round it (0.5 is the front, +Z), v from the top (0) to the bottom (1)."""
    a, t = 2 * math.pi * u - math.pi, math.pi * v
    return np.array(HEAD_CENTRE) + radius * np.array([math.sin(t) * math.sin(a), math.cos(t), math.sin(t) * math.cos(a)])


def head():
    """The face: a sphere of few flat facets and a pyramid of a nose, every triangle with the normal of its own plane
    (as a modelled face has its creases); uvs on the sphere, so the eyes of the texture sit at the front. Weight: the
    head."""
    mesh = Mesh()

    def facet(corners):
        a, b, c = (p for p, _ in corners)
        n = np.cross(b - a, c - a)
        centre = (a + b + c) / 3 - np.array(HEAD_CENTRE)
        n = n if n @ centre > 0 else -n            # outward; orient() then turns the corners to match
        for p, uv in corners:
            mesh.vertex(p, n / np.linalg.norm(n), uv, (4,), (1.0,))
        k = len(mesh.pos)
        mesh.tris.append((k - 3, k - 2, k - 1))

    for r in range(HEAD_RINGS):
        for s in range(HEAD_SEGMENTS):
            u0, u1 = s / HEAD_SEGMENTS, (s + 1) / HEAD_SEGMENTS
            v0, v1 = r / HEAD_RINGS, (r + 1) / HEAD_RINGS
            q = [(head_point(u, v), (u, v)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
            if r > 0:                                  # the top ring is a fan: its upper corners are one point
                facet([q[0], q[1], q[2]])
            if r < HEAD_RINGS - 1:
                facet([q[0], q[2], q[3]])
    # the nose: four corners on the sphere round the front, a tip 4 cm out
    base = [(head_point(u, v), (u, v)) for u, v in ((0.47, 0.5), (0.53, 0.5), (0.53, 0.6), (0.47, 0.6))]
    tip = (head_point(0.5, 0.56, HEAD_RADIUS + 0.04), (0.5, 0.56))
    for k in range(4):
        facet([base[k], base[(k + 1) % 4], tip])
        mesh.moved.append(len(mesh.pos) - 1)     # the third corner of each nose facet is the tip
    return mesh


def face_texture():
    """Skin with two dark eyes and a mouth, at the front of the sphere's uvs (u 0.5)."""
    size, rows = 64, []
    for y in range(size):
        row = []
        for x in range(size):
            u, v = (x + 0.5) / size, (y + 0.5) / size
            eye = min(math.hypot(u - 0.43, (v - 0.47) * 0.5), math.hypot(u - 0.57, (v - 0.47) * 0.5)) < 0.022
            mouth = abs(v - 0.66) < 0.012 and abs(u - 0.5) < 0.04
            row.append((40, 30, 36, 255) if eye else (150, 60, 60, 255) if mouth else (236, 196, 168, 255))
        rows.append(row)
    return png_bytes(size, size, rows)


def cloth_texture():
    """Indigo with lighter rows and a red band (the lighthouse's), and a light column that shows the turn."""
    size, rows = 64, []
    for y in range(size):
        row = []
        for x in range(size):
            if 24 <= y < 32:
                row.append((190, 40, 36, 255))
            elif x < 4:
                row.append((236, 226, 200, 255))
            else:
                row.append((44, 62, 112, 255) if (y // 8) % 2 == 0 else (72, 96, 150, 255))
        rows.append(row)
    return png_bytes(size, size, rows)


def flag_texture():
    size, rows = 64, []
    for y in range(size):
        row = []
        for x in range(size):
            r = math.hypot(x - 31.5, y - 31.5) / 30.0
            row.append((0, 0, 0, 0) if r > 1.0 else ((250, 200, 90, 255) if r > 0.6 else (230, 120, 50, 255)))
        rows.append(row)
    return png_bytes(size, size, rows)


def write_figure(path):
    nodes = node_json()
    globals_ = globals_of(nodes)
    w = glb.Writer()
    js = w.js
    js["nodes"] = nodes
    meshes, skins = [], []
    face_node = None
    for name, mesh, joints, material in (("body", body(globals_), BODY_JOINTS, 0), ("flag", flag(), [4], 1),
                                         ("face", head(), [4], 2), ("tail", tail(globals_), TAIL_JOINTS, 0)):
        pos, nrm, uv, jnt, wgt, tris = mesh.arrays()
        local = {node: k for k, node in enumerate(joints)}
        prim = {"attributes": {"POSITION": w.array(pos, "VEC3", glb.FLOAT, minmax=True),
                               "NORMAL": w.array(nrm, "VEC3", glb.FLOAT),
                               "TEXCOORD_0": w.array(uv, "VEC2", glb.FLOAT),
                               "JOINTS_0": w.array(np.vectorize(local.get)(jnt), "VEC4", glb.UBYTE),
                               "WEIGHTS_0": w.array(wgt, "VEC4", glb.FLOAT)},
                "indices": w.array(tris.reshape(-1, 1), "SCALAR", glb.UINT), "material": material}
        entry = {"name": name, "primitives": [prim]}
        if mesh.moved:          # the face: one morph target, the tip of the nose moved forward
            delta = np.zeros_like(pos)
            delta[mesh.moved] = NOSE_MOVE
            prim["targets"] = [{"POSITION": w.array(delta, "VEC3", glb.FLOAT, minmax=True)}]
            entry["extras"] = {"targetNames": ["nose_long"]}
        meshes.append(entry)
        inverse = np.stack([np.linalg.inv(globals_[j]).T.reshape(16) for j in joints])   # column by column
        skins.append({"joints": joints, "inverseBindMatrices": w.array(inverse, "MAT4", glb.FLOAT)})
        js["nodes"].append({"name": name, "mesh": len(meshes) - 1, "skin": len(skins) - 1})
        if mesh.moved:
            face_node = len(js["nodes"]) - 1
    js["meshes"], js["skins"] = meshes, skins
    images = [w.image(cloth_texture()), w.image(flag_texture()), w.image(face_texture())]
    js["textures"] = [{"source": i} for i in images]
    js["materials"] = [
        {"name": "cloth", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}},
         "extensions": {"VRMC_materials_mtoon": CLOTH_TOON}},
        {"name": "flag", "pbrMetallicRoughness": {"baseColorTexture": {"index": 1}}, "alphaMode": "MASK",
         "alphaCutoff": 0.5, "doubleSided": True},
        {"name": "Face_00_SKIN", "pbrMetallicRoughness": {"baseColorTexture": {"index": 2}},
         "extensions": {"VRMC_materials_mtoon": dict(FACE_TOON, shadeMultiplyTexture={"index": 2})}}]
    js["scenes"] = [{"nodes": [0] + list(range(len(NODES), len(js["nodes"])))}]
    js["scene"] = 0
    js["extensionsUsed"] = ["VRMC_vrm", "VRMC_springBone", "VRMC_materials_mtoon"]
    bind = {"node": face_node, "index": 0}
    js["extensions"] = {
        "VRMC_vrm": {"specVersion": "1.0",
                     "humanoid": {"humanBones": {name: {"node": node} for name, node in HUMAN.items()}},
                     "expressions": {"preset": {"surprised": {"morphTargetBinds": [dict(bind, weight=0.5)]}},
                                     "custom": {"nose": {"morphTargetBinds": [dict(bind, weight=1.0)],
                                                         "isBinary": True, "overrideBlink": "block"}}},
                     "lookAt": LOOK_AT},
        "VRMC_springBone": SPRINGS}
    path.parent.mkdir(parents=True, exist_ok=True)
    w.save(path)


def main():
    write_figure(GLB)
    cooked = cook.cook_file(GLB, OUT)
    print("figure: wrote %s and %s: %d joints, %d vertices, %d triangles" % (
        GLB.relative_to(ROOT), OUT.relative_to(ROOT), len(cooked["joints"]), len(cooked["positions"]),
        len(cooked["indices"]) // 3))


if __name__ == "__main__":
    main()
