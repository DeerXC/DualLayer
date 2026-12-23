#!/usr/bin/env python3
"""cook.py - cooks a skinned character (.vrm or .glb) into the game's own file (.dls) and its textures.

Why:    the game reads no glTF (decided 2026-12-09, engine step 3): everything a glTF reader would do at load time is
        done here once, in Python, where it is easy to test. The game then reads a few flat arrays.
Use:    python tools/skin/cook.py <character.vrm|.glb> <out.dls> [--scale S] [--tights MASK.png]
                [--look COLOURS.toml] [--tuck CLOTH] [--skirt] [--camera]
        writes out.dls and one texture per embedded image beside it (<stem>_<n>.png or .jpg); the file names the
        textures by their path from the project root, the folder the game runs in. --tights: the tights' mask
        (tools/skin/tights.py) goes on the body's material as one more texture (docs/DESIGN.md 6.7). --look: colours over the file's own;
        --tuck: the body drawn in under that cloth; --skirt: the pleated skirt and its cage in place of VRoid's (skirt.py); --camera: the camera on its strap (carry.py).
Reads:  every skinned mesh: POSITION, NORMAL, TEXCOORD_0, JOINTS_0, WEIGHTS_0, the indices, its material and its morph
        targets; every skin: its joints and inverse bind matrices; the nodes above the joints; the materials (base
        colour texture and factor, alpha mode and cutoff, two sides, normal map, emission) with their MToon part
        (VRM 1.0 VRMC_materials_mtoon: shade colour, shading shift and toony, GI equalization, matcap, rim, outline,
        render queue); the embedded images; and of VRM 1.0 the expressions (VRMC_vrm expressions), the look-at
        (VRMC_vrm lookAt) and the spring bones with their colliders (VRMC_springBone). VRM 0.x and 1.0 humanoid bone
        names, when present, name the joints. Not read, with a line saying so when a file has them: MToon's shading
        shift and rim multiply textures and its UV animation (VRoid writes none), the material colour and texture
        transform binds of an expression (VRoid writes none), the normals moved by a morph target (VRoid's move none;
        the face is lit by its sphere anyway), VRM 0.x's own blend shapes and springs (the game takes VRM 1.0).
Tangents: a normal map needs the direction of the texture's u and v on the surface at every vertex. glTF files from
        VRoid carry none, so they are computed here by Lengyel's method: for each triangle the edges e1, e2 and their
        changes of uv (du1, dv1), (du2, dv2) give dP/du = (e1 dv2 - e2 dv1) / (du1 dv2 - du2 dv1) and dP/dv = (e2 du1 -
        e1 du2) / (same); every vertex sums those of its triangles; the sum is made square to the normal (Gram-Schmidt:
        t - n (n.t), then unit length). The fourth number w (+1 or -1) says on which side the texture's up lies: the
        game finds the bitangent as cross(n, t) * w, which must point to the image's up (glTF's normal maps: +Y up,
        and v grows downward, so up is -dP/dv). A mirrored UV island gets the other sign, as long as it shares no vertex
        with the unmirrored half: a vertex on such a seam gets the sign of the sum of its triangles, so the bitangent
        of the other side is upside down there (MikkTSpace splits such a vertex in two; this cooker does not, since
        VRoid's normal-mapped textures are not mirrored: player.vrm has 20 such vertices, all on the mouth, whose
        normal map is flat). Worked out after the mirror below, in the game's own space, so the shader's cross product
        needs no correction.
Shading: a material with its MToon part is drawn with the character light of the game (PSCharacter, docs/ARCHITECTURE.md
        Skinned characters), any other as the town is; a material named as VRoid names the face and the eyes (a word of its name that starts with "Face"
        or "Eye": F00_000_00_FaceMouth_00_FACE, EyeIris, Face_00_SKIN) is the face, lit with the normals of a sphere.
        The sphere's centre is the middle of the box round the face's vertices at rest, and it moves with the joint
        that carries most of their weight (the head).
Hair:   VRoid gives a hair joint a hit radius of 0.1 to 1 cm, but the strand it carries lies 1 to 3 cm round its bone
        (the median distance of the strand's vertices from the line joint to tail), so a strand whose bone is kept out
        of the head and the body still sinks 2 to 3 cm into them. A joint of the springs named in WIDE_HIT gets the
        larger of its own radius and the strand's, but never more than the gap at rest between its tail and the nearest
        of its colliders, balls and capsules alike: the hair hangs at rest where VRoid put it and only keeps its
        thickness off the body when it swings (widen_hits). A joint whose own vertices are too few takes the radius of the joint before it.
        The ears stand out of the head's one ball, so a side strand that swings in passes the ball and shows the ear
        through it; ear_balls adds a ball in each ear to those springs, as wide as the ear is tall, its outer edge on
        the ear's outermost point. The room at rest above is measured with them, so the hair at rest stays put.

Space:  glTF is right-handed, +Y up, counter-clockwise front, metres; the game is left-handed, +Y up, clockwise front
        (docs/CONVENTIONS.md). One mirror turns one into the other: a VRM 1.0 or plain glTF figure faces +Z, as the
        game's forward, so x is mirrored; a VRM 0.x figure faces -Z, so z is mirrored (a mirror of x and a half turn
        round Y). A mirror turns the order of a triangle's corners round, so the second and third are swapped to keep
        clockwise in front. A point is mirrored as C p, a matrix as C A C (C is its own inverse); a point said in a
        joint's own space (a collider's offset, a spring's tail, the look-at's offset) is mirrored as C p too, since
        the joint's matrix becomes C A C. --scale multiplies every length: places, morph moves, radii, and the
        springs' stiffness and gravity, which are lengths per second.
Matrices in the file: row vectors, as DirectXMath (p' = p A), 4 rows of 3: the x, y and z axes and the place.

File (.dls, little-endian, version 5):
    header   char magic[4] "DLSK", u32 version, u32 joints, materials, parts, vertices, indices,
             i32 faceJoint (-1: no face material), f32 faceCentre[3] (model space at rest: the centre of the face's
             sphere, moved by the skinning matrix of faceJoint),
             u32 expressions, moves, springs, springJoints, colliders, springColliders,
             u32 cageFirst, cageRows, cageColumns, f32 cageOpen (the cloth's particles as a closed grid of vertices
             no triangle draws, tools/skin/skirt.py; 0 rows: none)                                     84 bytes
    look     u32 type (0 none, 1 bone: the eyes turn, 2 expression: lookUp .. lookRight), f32 offset[3] (from the
             head joint, in its space at rest), f32 map[4][2]: horizontal inner, horizontal outer, vertical down,
             vertical up, each (input max, output scale) in degrees                                   48 bytes
    joint    i32 parent (-1: a root; always before its children), char name[32], f32 localBind[12], f32 inverseBind[12]
             localBind: the joint in its parent at rest (the nodes between them folded in); inverseBind: model space
             to the joint's space at rest (glTF's inverse bind matrix)                                132 bytes
    material char texture[96] (from the project root; empty: white), f32 factor[4], u32 alpha (0 opaque, 1 cutout,
             2 blend, 3 blend and faintly seen through the hair), f32 cutoff, u32 doubleSided, u32 shading (1 character,
             2 face; 0, the town's light, is never written), then its MToon part:
             u32 mtoon (1: the material has VRMC_materials_mtoon; 0: a plain glTF one, the fields below at the
             schema's defaults),
             char shadeTexture[96], f32 shadeColour[3], f32 shadingShift, f32 shadingToony, f32 giEqualization,
             char normalTexture[96] (empty: flat), f32 normalScale,
             char emissiveTexture[96], f32 emissive[3],
             char matcapTexture[96], f32 matcap[3],
             f32 rimColour[3], f32 rimFresnelPower, f32 rimLift, f32 rimLightingMix,
             char outlineWidthTexture[96], u32 outlineWidthMode (0 none, 1 world, 2 screen), f32 outlineWidth,
             f32 outlineColour[3], f32 outlineLightingMix,
             i32 renderQueueOffset,
             char maskTexture[96] (the body: the tights' mask of tools/skin/tights.py, R where and G thinning; the
             face: its drawn shade, tools/skin/faceshade.py; empty: none)                                                                                     812 bytes
    part     u32 material, u32 firstIndex, u32 indexCount         one draw each, in the order of the materials
    vertex   f32 position[3], normal[3], tangent[4] (xyz unit, w = +1 or -1), uv[2], u8 joints[4],
             u8 weights[4] (sum exactly 255)                                                           56 bytes
    index    u32
    expression char name[32] (the VRM preset's name, as "blink", or the custom one's), u32 firstMove, u32 moveCount,
             u32 binary, u32 overrideBlink, overrideLookAt, overrideMouth (0 none, 1 block, 2 blend)    56 bytes
    move     u32 vertex, f32 delta[3] (model space at rest: where the expression at weight 1 moves the vertex; the
             morph targets it binds, each times its weight, summed)                                    16 bytes
    spring   char name[32], i32 centre (the joint whose space the spring swings in; -1: the world),
             u32 firstJoint, u32 jointCount, u32 firstCollider, u32 colliderCount                      52 bytes
    spring joint u32 joint, f32 tail[3] (the next joint of the chain in this joint's space at rest: the bone it
             swings), f32 hitRadius, f32 stiffness, f32 gravityPower, f32 gravityDir[3] (the world's axes), f32 drag
             (VRM's last joint of a chain is only the tail of the one before: it has no record)        44 bytes
    collider u32 joint, u32 shape (0 sphere, 1 capsule), f32 offset[3], f32 tail[3] (a capsule's other end), f32
             radius (offset and tail in the joint's space)                                             36 bytes
    spring collider u32 collider       the colliders of each spring, its collider groups flattened     4 bytes
The game's reader is src/render/SkinModel.cpp; its numbers of joints (256) and of name and path bytes are the same.

Python 3 with NumPy and Pillow.
"""
import argparse
import io
import pathlib
import re
import struct
import sys
import tomllib

import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import carry  # noqa: E402
import cast  # noqa: E402
import faceshade  # noqa: E402
import glb  # noqa: E402
import skirt  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
MAGIC, VERSION = b"DLSK", 5
MAX_JOINTS = 256                  # src/render/SkinModel.h kMaxJoints: the joint palette of the vertex shader
NAME_BYTES, TEXTURE_BYTES = 32, 96
HEIGHT_RANGE = (0.2, 3.0)         # metres; a figure outside it was exported in another unit (--scale)
OPAQUE, CUTOUT, BLEND, THROUGH_HAIR = 0, 1, 2, 3
TOWN, CHARACTER, FACE = 0, 1, 2   # src/render/Material.h Shading
HEADER = "<4s6Ii3f6I3If"          # 84 bytes
LOOK = "<I3f8f"                   # 48 bytes
LOOK_NONE, LOOK_BONE, LOOK_EXPRESSION = 0, 1, 2
OUTLINE_MODES = {"none": 0, "worldCoordinates": 1, "screenCoordinates": 2}
OVERRIDES = {"none": 0, "block": 1, "blend": 2}
SPHERE, CAPSULE = 0, 1
WIDE_HIT = ("Hair",)              # springs whose hit radius becomes the strand's thickness (header, Hair)
STRAND_VERTICES = 8               # fewer vertices led by a joint than this: the joint before it gives the radius
EAR_SIDE = 0.13                   # the ear: the head's skin in the outer 13% of its half width (header, Hair)
HEAD_WEIGHT = 0.95                # a vertex this much carried by the head is the head's
MOVE_THRESHOLD = 1e-6            # metres: a morph move smaller than this is no move (VRoid's targets hold zeros)
# The MToon schema's defaults (VRMC_materials_mtoon.schema.json), for a key a file leaves out and for a plain glTF
# material. The schema's shade colour is white; its README says black: the schema is what a reader follows.
TOON_DEFAULTS = {"shadeColorFactor": [1.0, 1.0, 1.0], "shadingShiftFactor": 0.0, "shadingToonyFactor": 0.9,
                 "giEqualizationFactor": 0.9, "matcapFactor": [1.0, 1.0, 1.0], "parametricRimColorFactor": [0.0] * 3,
                 "parametricRimFresnelPowerFactor": 5.0, "parametricRimLiftFactor": 0.0, "rimLightingMixFactor": 1.0,
                 "outlineWidthMode": "none", "outlineWidthFactor": 0.0, "outlineColorFactor": [0.0] * 3,
                 "outlineLightingMixFactor": 1.0, "renderQueueOffsetNumber": 0}
# the look-at's range maps in the file's order, and VRM's default when a map is left out
LOOK_MAPS = ("rangeMapHorizontalInner", "rangeMapHorizontalOuter", "rangeMapVerticalDown", "rangeMapVerticalUp")
LOOK_MAP_DEFAULT = {"inputMaxValue": 90.0, "outputScale": 10.0}


class CookError(Exception):
    pass


# ---- the nodes

def local_matrix(node):
    """The node in its parent, glTF's column-vector 4 x 4: T R S, or its matrix."""
    if "matrix" in node:
        return np.array(node["matrix"], np.float64).reshape(4, 4).T     # stored column by column
    t = np.array(node.get("translation", (0, 0, 0)), np.float64)
    x, y, z, w = node.get("rotation", (0, 0, 0, 1))
    s = np.array(node.get("scale", (1, 1, 1)), np.float64)
    r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    m = np.eye(4)
    m[:3, :3] = r * s          # scale first, then turn: each column of R times its scale
    m[:3, 3] = t
    return m


def node_parents(js):
    parents = [-1] * len(js["nodes"])
    for i, node in enumerate(js["nodes"]):
        for child in node.get("children", ()):
            parents[child] = i
    return parents


def global_matrices(js, parents):
    out = [None] * len(js["nodes"])

    def walk(i):
        if out[i] is None:
            local = local_matrix(js["nodes"][i])
            out[i] = local if parents[i] < 0 else walk(parents[i]) @ local
        return out[i]

    for i in range(len(out)):
        walk(i)
    return out


def depth(parents, i):
    d = 0
    while parents[i] >= 0:
        i, d = parents[i], d + 1
    return d


def humanoid_names(js):
    """node index -> VRM humanoid bone name (VRM 1.0 or 0.x), when the file has them."""
    ext = js.get("extensions", {})
    if "VRMC_vrm" in ext:
        bones = ext["VRMC_vrm"].get("humanoid", {}).get("humanBones", {})
        return {b["node"]: name for name, b in bones.items()}
    if "VRM" in ext:
        bones = ext["VRM"].get("humanoid", {}).get("humanBones", [])
        return {b["node"]: b["bone"] for b in bones}
    return {}


def mirror_of(js):
    """The mirror into the game's space (module docstring, Space)."""
    if "VRM" in js.get("extensions", {}):        # VRM 0.x: the figure faces -Z
        return np.diag([1.0, 1.0, -1.0, 1.0])
    return np.diag([-1.0, 1.0, 1.0, 1.0])        # VRM 1.0, plain glTF: faces +Z


def to_rows(m):
    """A column-vector 4 x 4 affine matrix as the file's row-vector 4 x 3."""
    return m.T[:, :3]


# ---- weights

def quantize_weights(weights):
    """Weights (n, 4) as bytes that sum to exactly 255 on every row: normalized first, then each floored, and the bytes
    still missing given to the largest remainders (so no row drifts away from 1 by rounding)."""
    w = np.clip(np.asarray(weights, np.float64), 0.0, None)
    total = w.sum(axis=1, keepdims=True)
    if np.any(total <= 0.0):
        raise CookError("%d vertices have no weight" % int(np.sum(total <= 0.0)))
    scaled = w / total * 255.0
    q = np.floor(scaled).astype(np.int64)
    missing = 255 - q.sum(axis=1)
    order = np.argsort(-(scaled - q), axis=1, kind="stable")
    for k in range(4):
        q[np.arange(len(q)), order[:, k]] += (missing > k).astype(np.int64)
    return q.astype(np.uint8)


# ---- tangents

def tangents(positions, normals, uvs, indices):
    """The tangent of every vertex (n, 4): xyz the unit direction of growing u, square to the normal; w +1 or -1 so that
    cross(normal, xyz) * w points to the texture's up (-v). Lengyel's method (module docstring, Tangents)."""
    tri = np.asarray(indices).reshape(-1, 3)
    e1 = positions[tri[:, 1]] - positions[tri[:, 0]]
    e2 = positions[tri[:, 2]] - positions[tri[:, 0]]
    d1 = uvs[tri[:, 1]] - uvs[tri[:, 0]]
    d2 = uvs[tri[:, 2]] - uvs[tri[:, 0]]
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    usable = np.abs(det) > 1e-12                          # a triangle whose uvs have no area says nothing
    r = np.where(usable, 1.0 / np.where(usable, det, 1.0), 0.0)[:, None]
    du = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) * r          # dP/du
    dv = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) * r          # dP/dv
    t = np.zeros_like(positions)
    b = np.zeros_like(positions)
    for corner in range(3):
        np.add.at(t, tri[:, corner], du)
        np.add.at(b, tri[:, corner], dv)
    t -= normals * np.sum(normals * t, axis=1, keepdims=True)         # Gram-Schmidt: square to the normal
    length = np.linalg.norm(t, axis=1, keepdims=True)
    # a vertex without usable uvs still needs a tangent: any direction square to its normal
    helper = np.where(np.abs(normals[:, 0:1]) < 0.9, [[1.0, 0.0, 0.0]], [[0.0, 1.0, 0.0]])
    fallback = np.cross(normals, helper)
    fallback /= np.maximum(np.linalg.norm(fallback, axis=1, keepdims=True), 1e-12)
    t = np.where(length > 1e-9, t / np.maximum(length, 1e-12), fallback)
    w = np.where(np.sum(np.cross(normals, t) * -b, axis=1) < 0.0, -1.0, 1.0)
    return np.hstack([t, w[:, None]])


# ---- the cook

def cook(path, scale=1.0):
    """The cooked character as a dict of arrays (written by write_dls), the images as [(bytes, extension)]."""
    js, binary = glb.read(path)
    nodes = js["nodes"]
    parents = node_parents(js)
    globals_ = global_matrices(js, parents)
    skins = js.get("skins", [])
    skinned = [i for i, n in enumerate(nodes) if "mesh" in n]
    for i in skinned:
        if "skin" not in nodes[i]:
            raise CookError("mesh node %s has no skin" % nodes[i].get("name", i))
    if not skinned:
        raise CookError("%s has no skinned mesh" % path)

    # the joints of every skin, one list, parents first
    used = []
    for i in skinned:
        for j in skins[nodes[i]["skin"]]["joints"]:
            if j not in used:
                used.append(j)
    used.sort(key=lambda j: depth(parents, j))    # stable: same depth keeps the file's order
    if len(used) > MAX_JOINTS:
        raise CookError("%d joints; the game takes at most %d" % (len(used), MAX_JOINTS))
    slot = {j: k for k, j in enumerate(used)}

    def parent_joint(j):
        p = parents[j]
        while p >= 0 and p not in slot:
            p = parents[p]
        return p

    # inverse bind matrices; a joint in two skins must have one
    inverse = {}
    for i in skinned:
        skin = skins[nodes[i]["skin"]]
        if "inverseBindMatrices" in skin:
            mats = glb.accessor(js, binary, skin["inverseBindMatrices"]).astype(np.float64)
            mats = mats.reshape(-1, 4, 4).transpose(0, 2, 1)
        else:
            mats = np.repeat(np.eye(4)[None], len(skin["joints"]), axis=0)
        for j, m in zip(skin["joints"], mats):
            if j in inverse and not np.allclose(inverse[j], m, atol=1e-4):
                raise CookError("joint %s has two inverse bind matrices" % nodes[j].get("name", j))
            inverse[j] = m

    c = mirror_of(js)
    names = humanoid_names(js)
    joints = []
    for j in used:
        p = parent_joint(j)
        local = np.linalg.inv(globals_[p]) @ globals_[j] if p >= 0 else globals_[j]
        joints.append({"parent": slot[p] if p >= 0 else -1,
                       "name": names.get(j, nodes[j].get("name", "joint%d" % j)),
                       "local": to_rows(c @ scaled(local, scale) @ c),
                       "inverse": to_rows(c @ scaled(inverse[j], scale) @ c)})

    # the meshes, grouped by material
    materials = js.get("materials", [])
    pieces = {}
    for i in skinned:
        skin_joints = skins[nodes[i]["skin"]]["joints"]
        remap = np.array([slot[j] for j in skin_joints], np.int64)
        for prim in js["meshes"][nodes[i]["mesh"]]["primitives"]:
            if prim.get("mode", 4) != 4:
                raise CookError("mesh %s: not triangles" % nodes[i].get("name", i))
            attrs = prim["attributes"]
            for key in ("POSITION", "NORMAL", "JOINTS_0", "WEIGHTS_0"):
                if key not in attrs:
                    raise CookError("mesh %s: no %s" % (nodes[i].get("name", i), key))
            if "JOINTS_1" in attrs:
                print("cook: mesh %s has more than four weights a vertex; only four are kept" % nodes[i].get("name", i))
            pos = glb.accessor(js, binary, attrs["POSITION"]).astype(np.float64)
            nrm = glb.accessor(js, binary, attrs["NORMAL"]).astype(np.float64)
            uv = (glb.accessor(js, binary, attrs["TEXCOORD_0"]).astype(np.float64) if "TEXCOORD_0" in attrs
                  else np.zeros((len(pos), 2)))
            jnt = glb.accessor(js, binary, attrs["JOINTS_0"]).astype(np.int64)
            if jnt.max() >= len(remap):
                raise CookError("mesh %s: a joint outside its skin" % nodes[i].get("name", i))
            wgt = glb.accessor(js, binary, attrs["WEIGHTS_0"]).astype(np.float64)
            idx = (glb.accessor(js, binary, prim["indices"]).astype(np.int64).reshape(-1, 3) if "indices" in prim
                   else np.arange(len(pos)).reshape(-1, 3))
            # VRoid primitives share one vertex array per mesh: keep only the vertices this primitive's
            # indices use, and number them again from 0 (searchsorted finds each index in the sorted list).
            kept = np.unique(idx)
            idx = np.searchsorted(kept, idx)
            pieces.setdefault(prim.get("material", -1), []).append(
                {"node": i, "prim": prim, "kept": kept, "arrays": (pos[kept], nrm[kept], uv[kept], remap[jnt[kept]],
                                                                   wgt[kept], idx)})

    out_mats, parts, placed = [], [], []
    positions, normals, uvs, joint_ids, weights, indices = [], [], [], [], [], []
    base = first = 0
    for material in sorted(pieces):
        start = first
        for piece in pieces[material]:
            pos, nrm, uv, jnt, wgt, idx = piece["arrays"]
            positions.append((pos * scale) @ c[:3, :3].T)
            n = nrm @ c[:3, :3].T
            normals.append(n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12))
            uvs.append(uv)
            joint_ids.append(jnt)
            weights.append(wgt)
            indices.append(idx[:, [0, 2, 1]] + base)     # the mirror turns the corners round
            placed.append({"node": piece["node"], "prim": piece["prim"], "kept": piece["kept"], "base": base})
            base += len(pos)
            first += idx.size
        parts.append({"material": len(out_mats), "first": start, "count": first - start})
        out_mats.append(read_material(materials[material] if material >= 0 else {}, js))

    w = quantize_weights(np.concatenate(weights))
    j = np.concatenate(joint_ids)
    j[w == 0] = 0                       # a joint without weight points at the first, which is always there
    cooked = {"joints": joints, "materials": out_mats, "parts": parts,
              "positions": np.concatenate(positions), "normals": np.concatenate(normals),
              "uvs": np.concatenate(uvs), "joint_ids": j.astype(np.uint8), "weights": w,
              "indices": np.concatenate(indices).reshape(-1).astype(np.uint32)}
    cooked["tangents"] = tangents(cooked["positions"], cooked["normals"], cooked["uvs"], cooked["indices"])
    height = np.ptp(cooked["positions"][:, 1])
    if not HEIGHT_RANGE[0] <= height <= HEIGHT_RANGE[1]:
        raise CookError("the figure is %.3f m tall; give --scale to make it %g .. %g m" % (height, *HEIGHT_RANGE))
    cooked["face_joint"], cooked["face_centre"] = face_sphere(cooked)
    vrm = js.get("extensions", {}).get("VRMC_vrm", {})
    cooked["expressions"] = read_expressions(js, binary, vrm, placed, c, scale)
    cooked["look"] = read_look(vrm, c, scale)
    cooked["springs"], cooked["colliders"] = read_springs(js, slot, globals_, c, scale)
    ears = ear_balls(cooked)
    if ears:
        print("cook: a ball in each ear for the hair, radius %.1f cm" % (100 * ears[0][1]))
    widened = [(name, old, new) for name, old, new in widen_hits(cooked) if new > old]
    if widened:
        print("cook: %d hair joints hit at %.1f .. %.1f cm (VRoid: %.1f .. %.1f)" % (
            len(widened), 100 * min(n for _, _, n in widened), 100 * max(n for _, _, n in widened),
            100 * min(o for _, o, _ in widened), 100 * max(o for _, o, _ in widened)))
    if "VRM" in js.get("extensions", {}):
        print("cook: a VRM 0.x file: its blend shapes, look-at and springs are not read (export VRM 1.0)")
    check_bind(cooked)
    return cooked, read_images(js, binary)


def is_body(name):
    """True for the material of VRoid's body skin, the one the tights are painted on: of the words of its name (as
    is_face splits them) one starts with "Body" and one is "SKIN" (VRoid's "N00_000_00_Body_00_SKIN", also with an
    " (Instance)" after it)."""
    words = re.split(r"[_\s.()]+", name or "")
    return any(w.startswith("Body") for w in words) and "SKIN" in words


def shows_through(name):
    """True for the brows, which the game shows faintly through the hair in front of them."""
    return any(w.startswith("FaceBrow") for w in re.split(r"[_\s.()]+", name or ""))


def is_face(name):
    """True for a material VRoid uses on the face or the eyes: a word of its name (split at _, spaces, dots and
    brackets) starts with "Face" or "Eye". Words, not letters: "Surface" or "Grey" is not a face."""
    return any(word.startswith(("Face", "Eye")) for word in re.split(r"[_\s.()]+", name or ""))


def face_sphere(cooked):
    """(joint, centre) of the sphere whose normals light the face: the joint that carries most of the weight of the
    face's vertices and the middle of the box round them at rest (model space); (-1, (0, 0, 0)) without a face."""
    face = np.zeros(len(cooked["positions"]), bool)
    for part in cooked["parts"]:
        if cooked["materials"][part["material"]]["shading"] == FACE:
            corners = cooked["indices"][part["first"]:part["first"] + part["count"]]
            face[corners] = True
    if not face.any():
        return -1, [0.0, 0.0, 0.0]
    load = np.zeros(MAX_JOINTS)
    np.add.at(load, cooked["joint_ids"][face].reshape(-1), cooked["weights"][face].reshape(-1).astype(np.float64))
    box = cooked["positions"][face]
    return int(np.argmax(load)), [float(v) for v in (box.min(axis=0) + box.max(axis=0)) / 2]


def scaled(m, scale):
    """A matrix of the figure scaled by `scale` (uniform): S m S^-1, which keeps the turn and scales the place."""
    out = m.copy()
    out[:3, 3] *= scale
    return out


# ---- the materials

def texture_image(js, ref, material, what):
    """The image a texture reference of `material` shows, or -1 without one. Only the first set of uvs, and no
    texture transform but the one that changes nothing (VRoid writes that one on every texture)."""
    if ref is None:
        return -1
    if ref.get("texCoord", 0) != 0:
        raise CookError("material %s: a %s texture on a second set of coordinates" % (material, what))
    move = ref.get("extensions", {}).get("KHR_texture_transform")
    if move is not None and (list(move.get("offset", [0, 0])) != [0, 0] or list(move.get("scale", [1, 1])) != [1, 1]
                             or move.get("rotation", 0) != 0):
        print("cook: material %s: the %s texture is moved on its uvs; the game draws it unmoved" % (material, what))
    return js["textures"][ref["index"]]["source"]


def read_material(mat, js):
    name = mat.get("name")
    pbr = mat.get("pbrMetallicRoughness", {})
    mode = mat.get("alphaMode", "OPAQUE")
    out = {"image": texture_image(js, pbr.get("baseColorTexture"), name, "base colour"),
           "factor": [float(v) for v in pbr.get("baseColorFactor", (1, 1, 1, 1))],
           "alpha": {"OPAQUE": OPAQUE, "MASK": CUTOUT, "BLEND": THROUGH_HAIR if shows_through(name) else BLEND}[mode],
           "cutoff": float(mat.get("alphaCutoff", 0.5)), "double": bool(mat.get("doubleSided", False)),
           "shading": FACE if is_face(name) else CHARACTER}
    out["toon"] = read_toon(mat, js)
    out["body"], out["name"] = is_body(name), name or ""
    return out


def read_toon(mat, js):
    """The MToon part of a material (module docstring, File): VRMC_materials_mtoon's fields, the schema's default for
    each one left out, and glTF's normal map and emission, which MToon uses as they are. The images as indices (-1:
    none)."""
    name = mat.get("name")
    ext = mat.get("extensions", {}).get("VRMC_materials_mtoon")
    t = dict(TOON_DEFAULTS)
    t.update(ext or {})
    for key, what in (("shadingShiftTexture", "shading shift"), ("rimMultiplyTexture", "rim multiply"),
                      ("uvAnimationMaskTexture", "UV animation mask")):
        if key in t:
            print("cook: material %s has a %s texture; the game does not read it" % (name, what))
    if any(t.get(k, 0) != 0 for k in ("uvAnimationScrollXSpeedFactor", "uvAnimationScrollYSpeedFactor",
                                      "uvAnimationRotationSpeedFactor")):
        print("cook: material %s scrolls its uvs; the game draws them still" % name)
    normal = mat.get("normalTexture")
    return {"mtoon": ext is not None,
            "shade_image": texture_image(js, t.get("shadeMultiplyTexture"), name, "shade"),
            "shade": [float(v) for v in t["shadeColorFactor"]],
            "shift": float(t["shadingShiftFactor"]), "toony": float(t["shadingToonyFactor"]),
            "gi": float(t["giEqualizationFactor"]),
            "normal_image": texture_image(js, normal, name, "normal"),
            "normal_scale": float(normal.get("scale", 1.0)) if normal else 1.0,
            "emissive_image": texture_image(js, mat.get("emissiveTexture"), name, "emissive"),
            "emissive": [float(v) for v in mat.get("emissiveFactor", (0, 0, 0))],
            "matcap_image": texture_image(js, t.get("matcapTexture"), name, "matcap"),
            "matcap": [float(v) for v in t["matcapFactor"]],
            "rim": [float(v) for v in t["parametricRimColorFactor"]],
            "rim_power": float(t["parametricRimFresnelPowerFactor"]), "rim_lift": float(t["parametricRimLiftFactor"]),
            "rim_mix": float(t["rimLightingMixFactor"]),
            "outline_image": texture_image(js, t.get("outlineWidthMultiplyTexture"), name, "outline width"),
            "outline_mode": OUTLINE_MODES[t["outlineWidthMode"]], "outline_width": float(t["outlineWidthFactor"]),
            "outline": [float(v) for v in t["outlineColorFactor"]], "outline_mix": float(t["outlineLightingMixFactor"]),
            "queue": int(t["renderQueueOffsetNumber"]), "mask_image": -1}


def read_images(js, binary):
    out = []
    for img in js.get("images", []):
        if "bufferView" not in img:
            raise CookError("an image outside the file (%s)" % img.get("uri"))
        mime = img.get("mimeType", "image/png")
        ext = {"image/png": "png", "image/jpeg": "jpg"}.get(mime)
        if ext is None:
            raise CookError("an image of type %s" % mime)
        out.append((glb.view_bytes(js, binary, img["bufferView"]), ext))
    return out


# ---- expressions, look-at, springs (VRM 1.0)

def read_expressions(js, binary, vrm, placed, c, scale):
    """Every expression of VRMC_vrm (presets first, then the custom ones) with its moves: for each cooked vertex, the
    sum of the morph targets the expression binds, each times its weight, mirrored and scaled; vertices that do not
    move are left out. `placed`: where each cooked piece came from (its mesh node, primitive and source vertices) and
    where its vertices start in the cooked arrays."""
    found = vrm.get("expressions", {})
    listed = list(found.get("preset", {}).items()) + list(found.get("custom", {}).items())
    out = []
    for name, e in listed:
        if e.get("materialColorBinds") or e.get("textureTransformBinds"):
            print("cook: expression %s changes materials; the game reads only its morph targets" % name)
        moves = {}
        for bind in e.get("morphTargetBinds", []):
            for piece in placed:
                if piece["node"] != bind["node"]:
                    continue
                target = piece["prim"].get("targets", [])[bind["index"]]
                if "POSITION" not in target:   # glTF allows a target of normals or tangents only: it moves nothing
                    continue
                delta = glb.accessor(js, binary, target["POSITION"]).astype(np.float64)[piece["kept"]]
                if "NORMAL" in target and np.abs(glb.accessor(js, binary, target["NORMAL"])).max() > MOVE_THRESHOLD:
                    print("cook: expression %s turns normals; the game keeps the normals at rest" % name)
                delta = (delta * scale * float(bind.get("weight", 1.0))) @ c[:3, :3].T
                for k in np.nonzero(np.abs(delta).max(axis=1) > 0.0)[0]:
                    vertex = piece["base"] + int(k)
                    moves[vertex] = moves.get(vertex, np.zeros(3)) + delta[k]
        moved = sorted(v for v, d in moves.items() if np.abs(d).max() > MOVE_THRESHOLD)
        out.append({"name": name, "binary": bool(e.get("isBinary", False)),
                    "overrides": [OVERRIDES[e.get(k, "none")] for k in ("overrideBlink", "overrideLookAt",
                                                                       "overrideMouth")],
                    "moves": [(v, [float(x) for x in moves[v]]) for v in moved]})
    # the game finds an expression by its name as the file keeps it (at most NAME_BYTES - 1 bytes): two names that
    # are the same once cut would be one expression to it
    seen = {}
    for e in out:
        short = fixed(e["name"], NAME_BYTES)
        if short in seen:
            raise CookError("expressions %s and %s have the same first %d bytes of their names; the game would not "
                            "tell them apart" % (seen[short], e["name"], NAME_BYTES - 1))
        seen[short] = e["name"]
    return out


def read_look(vrm, c, scale):
    """VRMC_vrm lookAt: its type, its offset from the head (mirrored and scaled) and its four range maps."""
    look = vrm.get("lookAt")
    if look is None:
        return {"type": LOOK_NONE, "offset": [0.0, 0.0, 0.0], "maps": [[90.0, 10.0]] * 4}
    kind = {"bone": LOOK_BONE, "expression": LOOK_EXPRESSION}[look.get("type", "bone")]
    offset = (np.array(look.get("offsetFromHeadBone", (0, 0, 0)), np.float64) * scale) @ c[:3, :3].T
    maps = []
    for key in LOOK_MAPS:
        m = dict(LOOK_MAP_DEFAULT)
        m.update(look.get(key, {}))
        maps.append([float(m["inputMaxValue"]), float(m["outputScale"])])
    return {"type": kind, "offset": [float(v) for v in offset], "maps": maps}


def read_springs(js, slot, globals_, c, scale):
    """VRMC_springBone: the springs (each a chain of joints, parent to child, whose last is only the tail of the one
    before it) and the colliders (in their joint's space), all mirrored and scaled. A spring or collider on a node that
    is not a joint of a skin is refused, except a chain's tail, which needs only its place."""
    ext = js.get("extensions", {}).get("VRMC_springBone")
    if ext is None:
        return [], []
    nodes = js["nodes"]
    parents = node_parents(js)

    def joint_of(node, what):
        if node not in slot:
            raise CookError("%s on node %s, which is not a joint of a skin" % (what, nodes[node].get("name", node)))
        return slot[node]

    if "VRMC_springBone_extended_collider" in js.get("extensionsUsed", []):
        print("cook: extended colliders are not read; their plain shapes are")
    colliders = []
    for k, col in enumerate(ext.get("colliders", [])):
        shape = col["shape"]
        kind, form = (SPHERE, shape["sphere"]) if "sphere" in shape else (CAPSULE, shape["capsule"])
        offset = c[:3, :3] @ np.array(form.get("offset", (0, 0, 0)), np.float64) * scale
        tail = c[:3, :3] @ np.array(form.get("tail", (0, 0, 0)), np.float64) * scale   # the schema's default
        colliders.append({"joint": joint_of(col["node"], "collider %d" % k), "shape": kind,
                          "offset": [float(v) for v in offset], "tail": [float(v) for v in tail],
                          "radius": float(form.get("radius", 0.0)) * scale})
    groups = ext.get("colliderGroups", [])
    springs = []
    for k, spring in enumerate(ext.get("springs", [])):
        name = spring.get("name", "spring%d" % k)
        chain = spring["joints"]
        if len(chain) < 2:
            print("cook: spring %s has fewer than two joints; it cannot swing and is left out" % name)
            continue
        for a, b in zip(chain, chain[1:]):
            if parents[b["node"]] != a["node"]:
                raise CookError("spring %s: its joints are not a chain of parent and child" % name)
        records = []
        for a, b in zip(chain, chain[1:]):      # the last joint is only the tail of the one before it
            tail = (np.linalg.inv(globals_[a["node"]]) @ globals_[b["node"]])[:3, 3] * scale
            gravity = c[:3, :3] @ np.array(a.get("gravityDir", (0, -1, 0)), np.float64)
            records.append({"joint": joint_of(a["node"], "spring %s" % name),
                            "tail": [float(v) for v in c[:3, :3] @ tail],
                            "hit_radius": float(a.get("hitRadius", 0.0)) * scale,
                            "stiffness": float(a.get("stiffness", 1.0)) * scale,
                            "gravity_power": float(a.get("gravityPower", 0.0)) * scale,
                            "gravity_dir": [float(v) for v in gravity], "drag": float(a.get("dragForce", 0.5))})
        touching = []
        for g in spring.get("colliderGroups", []):
            for col in groups[g]["colliders"]:
                if col not in touching:
                    touching.append(col)
        centre = spring.get("center")
        springs.append({"name": name, "centre": joint_of(centre, "spring %s's centre" % name) if centre is not None
                        else -1, "joints": records, "colliders": touching})
    return springs, colliders


def ear_balls(cooked):
    """Two balls on the head for the springs named in WIDE_HIT, one in each ear (header, Hair): the ear is the body
    skin carried by the head that lies in the outer EAR_SIDE of the head's half width on that side; the ball is as
    wide as the ear is tall and its outer edge touches the ear's outermost point. Adds them to cooked["colliders"] and
    to those springs; returns the balls as (centre in model space, radius)."""
    joints = cooked["joints"]
    names = [jt["name"] for jt in joints]
    if "head" not in names:
        return []
    head = names.index("head")
    g = bind_globals(joints)[head]
    body = np.zeros(len(cooked["positions"]), bool)
    for part in cooked["parts"]:
        if cooked["materials"][part["material"]].get("body"):
            body[cooked["indices"][part["first"]:part["first"] + part["count"]]] = True
    weight = np.where(cooked["joint_ids"] == head, cooked["weights"], 0).sum(axis=1) / 255.0
    skull = cooked["positions"][body & (weight >= HEAD_WEIGHT)]
    if len(skull) == 0:
        return []
    half_width = np.abs(skull[:, 0]).max()
    balls = []
    for side in (-1.0, 1.0):
        ear = skull[skull[:, 0] * side >= (1.0 - EAR_SIDE) * half_width]
        if len(ear) == 0:
            continue
        radius = float(np.ptp(ear[:, 1])) / 2.0
        centre = np.array([side * (half_width - radius), (ear[:, 1].min() + ear[:, 1].max()) / 2.0,
                           (ear[:, 2].min() + ear[:, 2].max()) / 2.0])
        offset = (centre - g[3]) @ g[:3, :3].T                # model space to the head's space at rest
        cooked["colliders"].append({"joint": head, "shape": SPHERE, "offset": [float(v) for v in offset],
                                    "tail": [0.0, 0.0, 0.0], "radius": radius})
        for spring in cooked["springs"]:
            if spring["name"] in WIDE_HIT:
                spring["colliders"].append(len(cooked["colliders"]) - 1)
        balls.append((centre, radius))
    return balls


def segment_distance(p, a, b):
    """The distance from point p to the segment a..b (a point when a == b), as the game measures a capsule."""
    along = b - a
    length2 = float(along @ along)
    t = 0.0 if length2 < 1e-12 else float(np.clip((p - a) @ along / length2, 0.0, 1.0))
    return float(np.linalg.norm(p - (a + t * along)))


def widen_hits(cooked):
    """The hit radius of every joint of the springs named in WIDE_HIT, from the strand it carries and the room at rest
    (header, Hair). Changes cooked["springs"] in place; returns [(joint name, old radius, new radius)]."""
    joints = cooked["joints"]
    globals_ = bind_globals(joints)
    positions = cooked["positions"]
    rows = np.arange(len(positions))
    leading = cooked["joint_ids"][rows, np.argmax(cooked["weights"], axis=1)]   # each vertex's joint of most weight
    changed = []

    def model(joint, point):                            # a point in the joint's space at rest, in model space
        return np.asarray(point, np.float64) @ globals_[joint][:3, :3] + globals_[joint][3]

    for spring in cooked["springs"]:
        if spring["name"] not in WIDE_HIT:
            continue
        # every collider as a segment from its offset to its tail (a ball's tail is its offset) and a radius
        # WHY the capsules too: the neck's and chest's are capsules, and a hair joint beside one was widened past it
        shapes = []
        for c in (cooked["colliders"][k] for k in spring["colliders"]):
            end = c["tail"] if c["shape"] == CAPSULE else c["offset"]
            shapes.append((model(c["joint"], c["offset"]), model(c["joint"], end), c["radius"]))
        strand = 0.0
        for sj in spring["joints"]:
            head, tail = globals_[sj["joint"]][3], model(sj["joint"], sj["tail"])
            mine = positions[leading == sj["joint"]]
            if len(mine) >= STRAND_VERTICES:
                along = tail - head
                t = np.clip((mine - head) @ along / (along @ along), 0.0, 1.0)
                strand = float(np.median(np.linalg.norm(mine - (head + t[:, None] * along), axis=1)))
            room = min((segment_distance(tail, a, b) - r for a, b, r in shapes), default=strand)
            radius = max(sj["hit_radius"], min(strand, room))
            changed.append((joints[sj["joint"]]["name"], sj["hit_radius"], radius))
            sj["hit_radius"] = radius
    return changed


# ---- the maths the game does, for the checks

def compose(a, b):
    """Row-vector 4 x 3 matrices: a then b (p a b)."""
    out = a[:, :] @ b[:3, :]
    out[3] += b[3]
    return out


def bind_globals(joints):
    """Every joint at rest in model space, from the local binds: global = local * global(parent)."""
    out = []
    for jt in joints:
        out.append(jt["local"] if jt["parent"] < 0 else compose(jt["local"], out[jt["parent"]]))
    return out


def check_bind(cooked, tolerance=1e-3):
    """At rest every skinning matrix (inverse bind * global) should be the identity; a file whose is not is warned
    about (glTF allows it: the mesh was then bound in another pose than the nodes')."""
    identity = np.vstack([np.eye(3), np.zeros(3)])
    worst = max(np.abs(compose(jt["inverse"], g) - identity).max()
                for jt, g in zip(cooked["joints"], bind_globals(cooked["joints"])))
    if worst > tolerance:
        print("cook: the nodes at rest are not the pose the mesh was bound in (off by %.4f)" % worst)
    return worst


# ---- the file

def fixed(text, size):
    """`text` as UTF-8 in `size` bytes, ended and padded with zeros. A longer text is cut before the first character
    that does not fit whole: a cut inside a character would leave bytes that are not UTF-8 (read_dls could not read
    them back)."""
    data = text.encode("utf-8")[:size - 1].decode("utf-8", errors="ignore").encode("utf-8")
    return data + b"\0" * (size - len(data))


VERTEX = np.dtype([("p", "<f4", 3), ("n", "<f4", 3), ("t", "<f4", 4), ("uv", "<f4", 2), ("j", "u1", 4),
                   ("w", "u1", 4)])


def write_toon(t, path_of):
    """The MToon part of a material as bytes; path_of(image) is the path written for an image (empty for -1)."""
    data = struct.pack("<I", int(t["mtoon"]))
    data += fixed(path_of(t["shade_image"]), TEXTURE_BYTES) + struct.pack("<6f", *t["shade"], t["shift"], t["toony"],
                                                                         t["gi"])
    data += fixed(path_of(t["normal_image"]), TEXTURE_BYTES) + struct.pack("<f", t["normal_scale"])
    data += fixed(path_of(t["emissive_image"]), TEXTURE_BYTES) + struct.pack("<3f", *t["emissive"])
    data += fixed(path_of(t["matcap_image"]), TEXTURE_BYTES) + struct.pack("<3f", *t["matcap"])
    data += struct.pack("<6f", *t["rim"], t["rim_power"], t["rim_lift"], t["rim_mix"])
    data += fixed(path_of(t["outline_image"]), TEXTURE_BYTES) + struct.pack(
        "<If3ffi", t["outline_mode"], t["outline_width"], *t["outline"], t["outline_mix"], t["queue"])
    data += fixed(path_of(t["mask_image"]), TEXTURE_BYTES)
    return data


TOON_BYTES = 6 * TEXTURE_BYTES + 27 * 4    # write_toon: six texture paths and 27 numbers of 4 bytes; 684
MATERIAL_BYTES = TEXTURE_BYTES + 32 + TOON_BYTES                    # 812


def write_dls(cooked, out, texture_paths):
    """texture_paths[i]: the path written for image i (from the project root)."""
    mats, parts, joints = cooked["materials"], cooked["parts"], cooked["joints"]
    expressions, springs, colliders = cooked["expressions"], cooked["springs"], cooked["colliders"]
    v = len(cooked["positions"])
    moves = sum(len(e["moves"]) for e in expressions)
    spring_joints = sum(len(s["joints"]) for s in springs)
    spring_colliders = sum(len(s["colliders"]) for s in springs)
    data = bytearray(struct.pack(HEADER, MAGIC, VERSION, len(joints), len(mats), len(parts), v,
                                 len(cooked["indices"]), cooked["face_joint"], *cooked["face_centre"],
                                 len(expressions), moves, len(springs), spring_joints, len(colliders),
                                 spring_colliders, *cooked.get("cage", (0, 0, 0, 1.0))))
    look = cooked["look"]
    data += struct.pack(LOOK, look["type"], *look["offset"], *[x for m in look["maps"] for x in m])
    for jt in joints:
        data += struct.pack("<i", jt["parent"]) + fixed(jt["name"], NAME_BYTES)
        data += jt["local"].astype("<f4").tobytes() + jt["inverse"].astype("<f4").tobytes()

    def path_of(image):
        return texture_paths[image] if image >= 0 else ""

    for m in mats:
        data += fixed(path_of(m["image"]), TEXTURE_BYTES) + struct.pack(
            "<4fIfII", *m["factor"], m["alpha"], m["cutoff"], int(m["double"]), m["shading"])
        data += write_toon(m["toon"], path_of)
    for p in parts:
        data += struct.pack("<3I", p["material"], p["first"], p["count"])
    vertex = np.zeros(v, VERTEX)
    vertex["p"], vertex["n"], vertex["t"], vertex["uv"] = (cooked["positions"], cooked["normals"], cooked["tangents"],
                                                           cooked["uvs"])
    vertex["j"], vertex["w"] = cooked["joint_ids"], cooked["weights"]
    data += vertex.tobytes() + cooked["indices"].astype("<u4").tobytes()
    first = 0
    for e in expressions:
        data += fixed(e["name"], NAME_BYTES) + struct.pack("<6I", first, len(e["moves"]), int(e["binary"]),
                                                           *e["overrides"])
        first += len(e["moves"])
    for e in expressions:
        for vertex_index, delta in e["moves"]:
            data += struct.pack("<I3f", vertex_index, *delta)
    first_joint = first_collider = 0
    for s in springs:
        data += fixed(s["name"], NAME_BYTES) + struct.pack("<i4I", s["centre"], first_joint, len(s["joints"]),
                                                           first_collider, len(s["colliders"]))
        first_joint += len(s["joints"])
        first_collider += len(s["colliders"])
    for s in springs:
        for r in s["joints"]:
            data += struct.pack("<I3ffff3ff", r["joint"], *r["tail"], r["hit_radius"], r["stiffness"],
                                r["gravity_power"], *r["gravity_dir"], r["drag"])
    for col in colliders:
        data += struct.pack("<II3f3ff", col["joint"], col["shape"], *col["offset"], *col["tail"], col["radius"])
    for s in springs:
        for k in s["colliders"]:
            data += struct.pack("<I", k)
    pathlib.Path(out).write_bytes(bytes(data))


def read_toon_bytes(data, at):
    """The MToon part written by write_toon, as a dict with the texture paths (for the tests)."""
    def text(k):
        return data[k:k + TEXTURE_BYTES].split(b"\0")[0].decode()

    t = {"mtoon": bool(struct.unpack_from("<I", data, at)[0])}
    at += 4
    t["shade_texture"] = text(at)
    *t["shade"], t["shift"], t["toony"], t["gi"] = struct.unpack_from("<6f", data, at + TEXTURE_BYTES)
    at += TEXTURE_BYTES + 24
    t["normal_texture"] = text(at)
    t["normal_scale"] = struct.unpack_from("<f", data, at + TEXTURE_BYTES)[0]
    at += TEXTURE_BYTES + 4
    t["emissive_texture"] = text(at)
    t["emissive"] = list(struct.unpack_from("<3f", data, at + TEXTURE_BYTES))
    at += TEXTURE_BYTES + 12
    t["matcap_texture"] = text(at)
    t["matcap"] = list(struct.unpack_from("<3f", data, at + TEXTURE_BYTES))
    at += TEXTURE_BYTES + 12
    *t["rim"], t["rim_power"], t["rim_lift"], t["rim_mix"] = struct.unpack_from("<6f", data, at)
    at += 24
    t["outline_texture"] = text(at)
    (t["outline_mode"], t["outline_width"], *t["outline"], t["outline_mix"],
     t["queue"]) = struct.unpack_from("<If3ffi", data, at + TEXTURE_BYTES)
    t["tights_texture"] = text(at + TEXTURE_BYTES + 28)
    return t


def read_dls(path):
    """The file read back, as cook() returns it (for the tests); texture paths in materials[i]["texture"] and in their
    toon parts."""
    data = pathlib.Path(path).read_bytes()
    (magic, version, nj, nm, np_, nv, ni, face_joint, *rest) = struct.unpack_from(HEADER, data, 0)
    if magic != MAGIC or version != VERSION:
        raise CookError("%s is not a skin file of version %d" % (path, VERSION))
    face_centre, (ne, nmoves, ns, nsj, nc, nsc), cage = list(rest[:3]), rest[3:9], tuple(rest[9:])
    at = struct.calcsize(HEADER)
    kind, *numbers = struct.unpack_from(LOOK, data, at)
    look = {"type": kind, "offset": numbers[:3], "maps": [numbers[3 + 2 * k:5 + 2 * k] for k in range(4)]}
    at += struct.calcsize(LOOK)
    joints = []
    for _ in range(nj):
        parent = struct.unpack_from("<i", data, at)[0]
        name = data[at + 4:at + 4 + NAME_BYTES].split(b"\0")[0].decode()
        mats = np.frombuffer(data, "<f4", 24, at + 4 + NAME_BYTES).astype(np.float64)
        joints.append({"parent": parent, "name": name, "local": mats[:12].reshape(4, 3),
                       "inverse": mats[12:].reshape(4, 3)})
        at += 4 + NAME_BYTES + 96
    materials = []
    for _ in range(nm):
        texture = data[at:at + TEXTURE_BYTES].split(b"\0")[0].decode()
        f0, f1, f2, f3, alpha, cutoff, double, shading = struct.unpack_from("<4fIfII", data, at + TEXTURE_BYTES)
        materials.append({"texture": texture, "factor": [f0, f1, f2, f3], "alpha": alpha, "cutoff": cutoff,
                          "double": bool(double), "shading": shading,
                          "toon": read_toon_bytes(data, at + TEXTURE_BYTES + 32)})
        at += MATERIAL_BYTES
    parts = []
    for _ in range(np_):
        m, f, c = struct.unpack_from("<3I", data, at)
        parts.append({"material": m, "first": f, "count": c})
        at += 12
    vertex = np.frombuffer(data, VERTEX, nv, at)
    at += nv * VERTEX.itemsize
    indices = np.frombuffer(data, "<u4", ni, at)
    at += ni * 4
    heads = []
    for _ in range(ne):
        name = data[at:at + NAME_BYTES].split(b"\0")[0].decode()
        first, count, binary, *overrides = struct.unpack_from("<6I", data, at + NAME_BYTES)
        heads.append((name, first, count, bool(binary), overrides))
        at += NAME_BYTES + 24
    all_moves = []
    for _ in range(nmoves):
        vertex_index, *delta = struct.unpack_from("<I3f", data, at)
        all_moves.append((vertex_index, delta))
        at += 16
    expressions = [{"name": n, "binary": b, "overrides": o, "moves": all_moves[f:f + c]} for n, f, c, b, o in heads]
    spring_heads = []
    for _ in range(ns):
        name = data[at:at + NAME_BYTES].split(b"\0")[0].decode()
        spring_heads.append((name, *struct.unpack_from("<i4I", data, at + NAME_BYTES)))
        at += NAME_BYTES + 20
    records = []
    for _ in range(nsj):
        joint, *f = struct.unpack_from("<I3ffff3ff", data, at)
        records.append({"joint": joint, "tail": f[0:3], "hit_radius": f[3], "stiffness": f[4], "gravity_power": f[5],
                        "gravity_dir": f[6:9], "drag": f[9]})
        at += 44
    colliders = []
    for _ in range(nc):
        joint, shape, *f = struct.unpack_from("<II3f3ff", data, at)
        colliders.append({"joint": joint, "shape": shape, "offset": f[0:3], "tail": f[3:6], "radius": f[6]})
        at += 36
    refs = list(struct.unpack_from("<%dI" % nsc, data, at))
    at += 4 * nsc
    springs = [{"name": n, "centre": centre, "joints": records[fj:fj + cj], "colliders": refs[fc:fc + cc]}
               for n, centre, fj, cj, fc, cc in spring_heads]
    if at != len(data):
        raise CookError("%s: %d bytes left over" % (path, len(data) - at))
    return {"joints": joints, "materials": materials, "parts": parts, "positions": vertex["p"].astype(np.float64),
            "normals": vertex["n"].astype(np.float64), "tangents": vertex["t"].astype(np.float64),
            "uvs": vertex["uv"].astype(np.float64), "joint_ids": vertex["j"].copy(), "weights": vertex["w"].copy(),
            "indices": indices.copy(), "face_joint": face_joint, "face_centre": face_centre, "look": look,
            "expressions": expressions, "springs": springs, "colliders": colliders, "cage": cage}


TUCK = 0.008        # metres the body is drawn in under a cloth that moves
TUCK_NEAR = 0.05    # metres: the body this near to the cloth is under it
TUCK_EASE = 0.06    # metres above the cloth's hem over which it comes to be drawn in, so the leg has no step


def tuck_under(cooked, cloth):
    """Draws the body in under the cloth whose material's name holds `cloth`: the skirt hangs a few millimetres off the
    hip, less than the cloth's own play, so in a pose with the weight on one leg the body showed through it. What is under
    a skirt is never seen, so it may as well be thinner. The number of vertices moved."""
    of = {k: np.unique(np.concatenate([cooked["indices"][p["first"]:p["first"] + p["count"]] for p in cooked["parts"]
                                       if test(cooked["materials"][p["material"]])] or [np.zeros(0, int)]).astype(int))
          for k, test in (("cloth", lambda m: cloth in m["name"]), ("body", lambda m: m["body"]))}
    if not len(of["cloth"]) or not len(of["body"]):
        raise CookError("no material named *%s*, or no body, to tuck in" % cloth)
    places = cooked["positions"][of["cloth"]]
    hem = places[:, 1].min()
    moved = 0
    for v in of["body"]:
        p = cooked["positions"][v]
        near = np.sqrt(((places - p) ** 2).sum(1).min())
        share = np.clip((p[1] - hem) / TUCK_EASE, 0, 1) * np.clip(2 - 2 * near / TUCK_NEAR, 0, 1)
        if share > 0 and p[1] < places[:, 1].max():
            cooked["positions"][v] = p - cooked["normals"][v] * TUCK * share
            moved += 1
    return moved


FRINGE_AHEAD = 0.045    # metres (z): a lock whose tip hangs further ahead is of the fringe (cut_hair)
FRINGE_TAPER = (0.70, 0.8)      # of a lock's length: from here a lock of the fringe runs to its point, and the power it does so by
HEM_TAPER = (0.92, 0.50)        # the same for the locks of the bob: full to near the end
NARROWEST = 0.0100      # metres: a lock narrower than this all the way is dropped
HAIR_PICTURE = (4096, 768)      # texels: the locks side by side, half a millimetre a texel across
HAIR_GROUP = 32.0       # degrees round the head: the locks within share a tone, so the bob reads as a few large groups
LOOK_KEYS = {"factor": 4, "shade": 3, "emissive": 3, "shift": 1, "toony": 1, "gi": 1}    # and how many numbers each takes


PAINTS = ("spots", "ramp", "iris", "lids", "fringe", "hair")     # no values of MToon: kept for the paint_* below


def apply_look(materials, path):
    """Replaces MToon values of the materials by those of the TOML file `path`: a table for each part of a material's
    name, the later table over the earlier one; returns what is no material's: [rest] (rest_face), [springs] (set_springs), [ears] (flatten_ears) and the [[cast]] (cast.py). A table that names no material or a key it does not know is an error.
    The PAINTS are kept beside the material's values."""
    try:
        with open(path, "rb") as f:
            tables = tomllib.load(f)
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise CookError("the look %s: %s" % (path, e))
    whole = {key: tables.pop(key, empty) for key, empty in (("rest", {}), ("cast", []), ("springs", {}), ("ears", {}))}
    for part, keys in tables.items():
        named = [m for m in materials if part in m["name"]]
        if not named:
            raise CookError("%s: no material is named *%s*" % (path, part))
        for key, value in keys.items():
            if key in PAINTS:
                for m in named:
                    m["toon"][key] = value
                continue
            count = LOOK_KEYS.get(key)
            numbers = value if isinstance(value, list) else [value]
            if count != len(numbers) or not all(isinstance(v, (int, float)) for v in numbers):
                raise CookError("%s: [%s] %s: one of %s" % (path, part, key, ", ".join(
                    "%s (%d)" % kv for kv in LOOK_KEYS.items())))
            for m in named:
                (m if key == "factor" else m["toon"])[key] = [float(v) for v in numbers] if count > 1 else float(value)
    return whole


def rest_face(cooked, rest):
    """Gives the figure a face of its own at rest: `rest` holds a weight for some expressions, whose moves are added to the
    vertices for good by it. An expression along the same moves (the lids' "blink" and each eye's own) keeps what is left of
    its way, so a blink still ends shut."""
    by = {e["name"]: e for e in cooked["expressions"]}
    for name, weight in rest.items():
        if name not in by or not 0.0 <= weight <= 1.0:
            raise CookError("the look's [rest] %s = %s: no such expression, or not 0 .. 1" % (name, weight))
        for vertex, move in by[name]["moves"]:
            cooked["positions"][vertex] += weight * np.asarray(move)
        for e in cooked["expressions"]:
            if e["name"].startswith(name):
                e["moves"] = [(vertex, [v * (1.0 - weight) for v in move]) for vertex, move in e["moves"]]


def paint_catchlight(cooked, images, material, spots):
    """Paints the picture of the catchlight anew: white ellipses on clear, at the same place in both eyes, as one light gives.
    VRoid's own is a dot of a twentieth of the iris high in its corner, under the lash and gone at the camera's distance.
    `spots`: x, y, radius each, in shares of the iris (its picture is that of the material before this one)."""
    def alpha(k):
        data = images[cooked["materials"][k]["image"]][0]
        return np.asarray(Image.open(io.BytesIO(data)).convert("RGBA"))[..., 3]
    iris = alpha(material - 1) > 127
    height, width = iris.shape
    row, column = np.mgrid[0:height, 0:width] + 0.5
    cover = np.zeros(iris.shape)
    for left in (0, width // 2):                                    # one iris in each half of the picture
        y, x = np.nonzero(iris[:, left:left + width // 2])
        if not len(x):
            continue
        for sx, sy, radius in spots:
            w, h = np.ptp(x) + 1, np.ptp(y) + 1
            far = np.hypot((column - left - x.min() - sx * w) / w, (row - y.min() - sy * h) / h) / radius
            cover = np.maximum(cover, np.clip((1.0 - far) * radius * w / 3 + 0.5, 0, 1))      # an edge three pixels soft
    out = np.full((height, width, 4), 255, np.uint8)
    out[..., 3] = np.round(255 * cover)
    data = io.BytesIO()
    Image.fromarray(out).save(data, "PNG")
    images[cooked["materials"][material]["image"]] = (data.getvalue(), "png")


def flatten_ears(cooked, side=0.0, behind=0.0, keep=1.0):
    """Lays the ears against the head: what of the face stands further than `side` metres from its middle, behind `behind`
    (z), keeps the share `keep` of how far it stands out. Under a bob they are not to be seen, and their tips came through
    the locks as specks of skin."""
    v = np.unique(np.concatenate([cooked["indices"][p["first"]:p["first"] + p["count"]] for p in cooked["parts"]
                                  if is_face(cooked["materials"][p["material"]]["name"])] or [np.zeros(0, int)]).astype(int))
    x, z = cooked["positions"][v, 0], cooked["positions"][v, 2]
    out = v[(np.abs(x) > side) & (z < behind)]
    x = cooked["positions"][out, 0]
    cooked["positions"][out, 0] = np.sign(x) * (side + (np.abs(x) - side) * keep)
    return len(out)


def set_springs(cooked, springs):
    """Puts `springs`, a table of stiffness and drag by the chains' name, over the file's."""
    for name, values in springs.items():
        chains = [s for s in cooked["springs"] if s["name"] == name]
        if not chains or not set(values) <= {"stiffness", "drag"}:
            raise CookError("the look's [springs.%s]: no such chain, or a value besides stiffness and drag" % name)
        for joint in (j for chain in chains for j in chain["joints"]):
            joint.update({key: float(v) for key, v in values.items()})


def paint_ramp(images, index, ramp):
    """Multiplies a picture by a colour that runs from ramp[0] at the top of what it shows to ramp[1] at its foot (linear):
    an iris is darkest under the lid and takes its colour from the light it lets in below."""
    data = np.asarray(Image.open(io.BytesIO(images[index][0])).convert("RGBA"))
    rows = np.nonzero((data[..., 3] > 127).any(1))[0]
    t = np.clip((np.arange(len(data)) - rows[0]) / max(rows[-1] - rows[0], 1), 0, 1)[:, None, None]
    linear = (data[..., :3] / 255.0) ** 2.2 * (np.asarray(ramp[0]) * (1 - t) + np.asarray(ramp[1]) * t)
    out = io.BytesIO()
    Image.fromarray(np.dstack((np.round(255 * np.clip(linear, 0, 1) ** (1 / 2.2)).astype(np.uint8), data[..., 3]))).save(out, "PNG")
    images[index] = (out.getvalue(), "png")


def png(rgba):
    data = io.BytesIO()
    Image.fromarray(np.round(255 * np.clip(rgba, 0, 1)).astype(np.uint8)).save(data, "PNG")
    return data.getvalue(), "png"


def paint_iris(images, index, look):
    """Paints both irises anew inside the shape VRoid's picture gives them. `look` (sRGB 0 .. 255): top, middle and foot of
    the colour, `edge` the ring round it, `pupil`, `glow` the light that gathers at the foot; and `size`, the pupil's radius in
    shares of the iris. Drawn eyes read by a few large shapes: dark under the lid, a clear pupil, a pale crescent below."""
    old = np.asarray(Image.open(io.BytesIO(images[index][0])).convert("RGBA")) / 255.0
    out = old.copy()
    colour = {k: np.asarray(v, float) / 255 for k, v in look.items() if k != "size"}
    width = old.shape[1] // 2
    for left in (0, width):
        inside = old[:, left:left + width, 3] > 0.5
        row, column = np.nonzero(inside)
        high, wide = np.ptp(row) + 1, np.ptp(column) + 1
        y, x = np.mgrid[0:old.shape[0], 0:width] + 0.5
        x, y = 2 * (x - column.min()) / wide - 1, 2 * (y - row.min()) / high - 1      # -1 .. 1 across and down the iris
        r = np.hypot(x, y)
        over = lambda base, top, share: base + (top - base) * np.clip(share, 0, 1)[..., None]
        c = over(colour["top"][None, None], colour["middle"], cast.smooth(-0.75, 0.05, y))
        c = over(c, colour["foot"], cast.smooth(0.0, 0.85, y))
        spokes = 0.5 + 0.5 * np.cos(np.arctan2(x, y) * 26 + 1.7 * np.cos(np.arctan2(x, y) * 7))
        c = over(c, colour["foot"], 0.22 * spokes * cast.smooth(0.42, 0.62, r) * (1 - cast.smooth(0.70, 0.88, r)))
        crescent = cast.smooth(0.50, 0.66, r) * (1 - cast.smooth(0.74, 0.86, r)) * cast.smooth(0.25, 0.75, y / np.maximum(r, 1e-3))
        c = over(c, colour["glow"], 0.75 * crescent)
        c = over(c, colour["edge"], cast.smooth(0.80, 0.94, r))
        size = look["size"]
        c = over(c, colour["pupil"], 1 - cast.smooth(size - 0.05, size + 0.05, np.hypot(x, y / 1.15)))
        c = over(c, colour["edge"], 0.85 * (1 - cast.smooth(-0.95, -0.30, y)))      # the lid's shadow
        out[:, left:left + width, :3] = c
    images[index] = png(out)


def stroke(points, steps=12):
    """The outline of a drawn line through `points` [x, y, width], smooth between them: a closed run of corners."""
    points = np.asarray(points, float)
    along = np.concatenate(([0], np.cumsum(np.hypot(*np.diff(points[:, :2], axis=0).T))))
    at = np.concatenate([np.linspace(a, b, steps, endpoint=False) for a, b in zip(along, along[1:])] + [along[-1:]])
    x, y, width = PchipInterpolator(along, points)(at).T
    side = np.stack((-np.gradient(y, at), np.gradient(x, at)), 1)
    side *= 0.5 * width[:, None] / np.maximum(np.hypot(*side.T), 1e-9)[:, None]
    middle = np.stack((x, y), 1)
    return np.concatenate((middle + side, (middle - side)[::-1]))


def paint_lids(cooked, images, material, lids):
    """Draws the lines of the lids anew on VRoid's strips for them, clear elsewhere. `lids`: strokes, the later over the
    earlier, each [[r, g, b] (sRGB 0 .. 255), then [x, y, width] in metres on her left eye seen from the front, the face at
    rest]; the other eye is its mirror. Each texel is taken to its place on the face and looked up in the drawing, so a line
    runs on round the outer corner, where the strip folds. VRoid's own was brown, open at that corner and frayed at its ends."""
    m = cooked["materials"][material]
    size = tuple(2 * k for k in Image.open(io.BytesIO(images[m["image"]][0])).size)     # twice as fine: a tip is a texel wide
    images[m["image"]] = png(np.zeros((size[1], size[0], 4)))
    row, column, place, _ = cast.on_surface(cooked, images, m["name"], cooked["positions"].astype(float))
    fine = 40000                                                    # pixels of the drawing to a metre
    left, foot, right, top = 0.0, 1.47, 0.11, 1.56                  # metres: what the drawing holds
    ink = np.zeros((int((top - foot) * fine), int((right - left) * fine), 4))
    for colour, *points in lids:
        shape = Image.new("L", (ink.shape[1], ink.shape[0]))
        corners = (stroke(points) - (left, top)) * (fine, -fine)
        ImageDraw.Draw(shape).polygon([tuple(corner) for corner in corners], fill=255)
        cover = gaussian_filter(np.asarray(shape) / 255.0, 2.0)[..., None]                   # an edge half a texel soft
        ink[..., :3] = ink[..., :3] * (1 - cover) + np.asarray(colour) / 255.0 * cover
        ink[..., 3:] = ink[..., 3:] * (1 - cover) + cover
    solid = ink[..., 3] > 0.02
    ink[..., :3] /= np.maximum(ink[..., 3:], 0.02)
    near = distance_transform_edt(~solid, return_distances=False, return_indices=True)
    ink[..., :3] = ink[..., :3][tuple(near)]                        # the clear parts in the colour of the line beside them
    at = ((top - place[:, 1]) * fine, (np.abs(place[:, 0]) - left) * fine)
    out, used = np.zeros((size[1], size[0], 4)), np.zeros((size[1], size[0]), bool)
    out[row, column] = np.stack([map_coordinates(ink[..., k], at, order=1, mode="nearest") for k in range(4)], 1)
    used[row, column] = True
    far, near = distance_transform_edt(~used, return_indices=True)
    out = out[tuple(near)]                                          # past the strip's edge the same, for the filter
    out[..., 3] *= far < 12
    images[m["image"]] = png(out)


def hair_locks(cooked, name):
    """The locks of VRoid's hair: for each its vertices, their share of the way from root to tip (0 .. 1), their place across
    (-1, 0, 1: the edges and the ridge) and the lock's middle line, a point a row. VRoid writes a lock as four pieces: two
    sheets of rows of three (two on a flat lock), then a cap at its root and one at its tip. `line`: which of the lines
    that run down the sheets a vertex is on, -1 on the cap of the root, -2 on that of the tip."""
    taken = cast.triangles(cooked, name)[0].astype(int)
    count = len(cooked["positions"])
    edges = np.concatenate((taken[:, :2], taken[:, 1:]))
    _, piece = connected_components(coo_matrix((np.ones(len(edges)), edges.T), (count, count)), directed=False)
    used = np.unique(taken)
    pieces, first = np.unique(piece[used], return_index=True)
    pieces = [used[piece[used] == k] for k in pieces[np.argsort(first)]]
    if len(pieces) % 4 or any(len(cap) not in (3, 4) for k in (2, 3) for cap in pieces[k::4]):
        raise CookError("*%s* is not made of VRoid's locks" % name)
    locks = []
    for k in range(0, len(pieces), 4):
        v = np.concatenate(pieces[k:k + 4])
        u, down = cooked["uvs"][v, 0], cooked["uvs"][v, 1]
        rows = np.unique(down.round(4))
        row = np.abs(down[:, None] - rows).argmin(1)
        middle = np.array([cooked["positions"][v[row == r]].mean(0) for r in range(len(rows))])
        way = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(middle, axis=0), axis=1))))
        across, line = np.zeros(len(v)), np.zeros(len(v), int)
        start = 0
        for n, one in enumerate(pieces[k:k + 4]):
            part = slice(start, start + len(one))
            low, high = u[part].min(), u[part].max()
            across[part] = (np.round(2 * (u[part] - low) / max(high - low, 1e-6)) - 1) * (-1 if n == 1 else 1)
            line[part] = 3 * n + across[part] + 1 if n < 2 else 1 - n
            start += len(one)
        locks.append({"vertices": v, "row": row, "share": way / max(way[-1], 1e-9), "across": across, "line": line, "middle": middle})
    return locks


def cut_hair(cooked, name, fringe):
    """Cuts the locks anew. Those before the face (their tips further ahead than FRINGE_AHEAD) by `fringe`: rows of the x
    where a tip hung, the height it ends at, how far it is drawn aside (metres) and how wide it is (1: as it was). A lock
    keeps its way and is drawn along the shorter part of it. Every lock runs to a point from FRINGE_TAPER or HEM_TAPER on:
    VRoid's ended square on the lashes, or in threads thinner than a pixel at the hem. A lock narrower than NARROWEST all
    the way was no more than a dotted line, and is drawn together at its root. The numbers of locks cut and dropped."""
    fringe = np.asarray(fringe, float)
    cut = dropped = 0
    for lock in hair_locks(cooked, name):
        middle, share, row, line = lock["middle"], lock["share"], lock["row"], lock["line"]
        off = cooked["positions"][lock["vertices"]] - middle[row]
        half = np.array([np.linalg.norm(off[row == r], axis=1).max() for r in range(len(share))])
        if 2 * half.max() < NARROWEST:
            v = lock["vertices"]                                    # and held as one point there: its joints swing apart
            cooked["positions"][v] = middle[0]
            for key in ("normals", "joint_ids", "weights"):
                cooked[key][v] = cooked[key][v[np.argmin(row)]]
            dropped += 1
            continue
        kept, aside, wide, (start, power) = 1.0, 0.0, 1.0, HEM_TAPER
        if middle[-1, 2] >= FRINGE_AHEAD:
            end, aside, wide = (np.interp(middle[-1, 0], fringe[:, 0], fringe[:, k]) for k in (1, 2, 3))
            kept = np.interp(-end, -middle[:, 1], share)            # the locks fall all the way, so a height is met once
            start, power = FRINGE_TAPER
            cut += 1
        along = lambda at, values: np.stack([np.interp(at, share, values[:, k]) for k in range(3)], 1)
        narrow = (1 - np.clip((share - start) / (1 - start), 0, 1)) ** power * (1 + (wide - 1) * share)
        new = along(share * kept, middle)
        new[:, 0] += aside * share ** 2
        moved = new[row]
        for one in np.unique(line[line >= 0]):
            on = np.nonzero(line == one)[0]
            on = on[np.argsort(row[on])]
            moved[on] += (along(np.minimum(share, start) * kept, off[on]) * narrow[:, None])[row[on]]
        moved[line == -1] += off[line == -1]                        # the crown stays; the cap of the tip is the point
        cooked["positions"][lock["vertices"]] = moved
    return cut, dropped


def light_band(look, about, turn):
    """How much of the band of light falls at `about` (degrees round the head, 0 ahead, + to her left) and `turn` (degrees from
    the crown, by the height alone: on the ridges of the locks an angle would stand higher, a row of peaks). `look`: `band` [its height, its breadth, the reach of its teeth] in degrees and `pieces` [from, to] round the
    head. A piece swells from a point to its breadth and back; its upper edge is one arc, its lower one has a few wide teeth.
    A second, fainter tone lies under it."""
    height, broad, reach = look["band"]
    dice, out = np.random.default_rng(5), np.zeros(np.broadcast(about, turn).shape)
    for first, last in look["pieces"]:
        q = ((about - first) % 360) / (last - first)
        swell = np.clip(1 - np.abs(2 * q - 1) ** 2.5, 0, 1) * (q < 1)
        teeth = max(2, round((last - first) / 18))                  # one to 18 degrees: some 30 mm of the bob
        knots = np.linspace(0, 1, teeth + 1)
        knots[1:-1] += dice.uniform(-0.25, 0.25, teeth - 1) / teeth
        down = np.zeros(out.shape)
        for a, b in zip(knots, knots[1:]):
            top = a + (b - a) * dice.uniform(0.3, 0.7)
            tooth = np.clip(np.where(q < top, (q - a) / (top - a), (b - q) / (b - top)), 0, 1)
            down = np.maximum(down, tooth ** 1.4 * dice.uniform(0.35, 1.0))
        level = height + 2.5 * (2 * q - 1) ** 2                     # degrees the ends hang lower: the skull's curve
        upper = level - 0.5 * broad * swell
        lower = level + (0.5 * broad + reach * down) * swell
        soft = 0.35                                                 # degrees: the edge, a texel or two
        above = cast.smooth(-soft, soft, turn - upper) * (swell > 0.02)
        out = np.maximum(out, above * np.maximum(cast.smooth(-soft, soft, lower - turn),
                                                 0.2 * cast.smooth(-soft, soft, lower + 0.5 * broad * swell - turn)))
    return out


def paint_hair(cooked, images, material, look):
    """Lays the locks out side by side on a picture of their own, each a strip as wide as the lock, root above tip, and paints
    it with the band of light (the emission). `look`: root, middle, tip the colours down a lock and `deep` the one between
    the locks (sRGB 0 .. 255), and the band (light_band). A lock is a few strands with hard edges, dark toward its own edges;
    neighbours within HAIR_GROUP share a tone, light or dark. The band is found from each texel's place on the head, so it
    goes round it as one shape across the locks. The strands are drawn by a fixed seed: the same picture at every cook."""
    m = cooked["materials"][material]
    locks = hair_locks(cooked, m["name"])
    every = np.concatenate([lock["vertices"] for lock in locks])
    low, high = cooked["positions"][every].min(0), cooked["positions"][every].max(0)
    centre, half = 0.5 * (low + high), 0.5 * (high - low)
    centre[1], half[1] = high[1] - half[0], half[0]                 # the crown is round, the bob below it hangs
    width, height = HAIR_PICTURE
    gutter = 3                                                      # texels beside a strip, for the filter
    size = np.array([np.ptp(cooked["positions"][lock["vertices"]] - lock["middle"][lock["row"]], axis=0).max() for lock in locks])
    size = 12 + np.floor(size / size.sum() * (width - len(locks) * (12 + 2 * gutter))).astype(int)
    root, middle, tip, deep = (np.asarray(look[k], float) / 255 for k in ("root", "middle", "tip", "deep"))
    mix = lambda a, b, share: a + (b - a) * np.clip(share, 0, 1)[..., None]
    y = (np.arange(height) + 0.5) / height
    colour, light = np.zeros((height, width, 3)) + deep, np.zeros((height, width))
    dice, left = np.random.default_rng(11), 0
    for lock, broad in zip(locks, size):
        v, share, row = lock["vertices"], lock["share"], lock["row"]
        cooked["uvs"][v, 0] = (left + gutter + broad * (0.5 + 0.5 * lock["across"])) / width
        cooked["uvs"][v, 1] = np.clip(share[row], 0.002, 0.998)
        # where the texels lie on the head: the edges and the middle of each row, and between them straight
        out = (cooked["positions"][v] - centre) / half
        ridge = max((k for k in (1, 4) if (lock["line"] == k).any()), key=lambda k: np.linalg.norm(out[lock["line"] == k], axis=1).mean())
        sheet = lock["line"] // 3 == ridge // 3                     # the outer one: it is the one seen
        sides = [np.stack([out[(row == r) & sheet & (lock["across"] == k)].mean(0) for r in range(len(share))]) for k in (-1, 0, 1)]
        x = (np.arange(broad + 2 * gutter) + 0.5 - gutter) / broad * 2 - 1
        at = [np.stack([np.interp(y, share, side[:, k]) for k in range(3)], 1)[:, None] for side in sides]
        on = np.clip(x, -1, 1)[None, :, None]
        place = np.where(on < 0, at[1] + (at[0] - at[1]) * -on, at[1] + (at[2] - at[1]) * on)
        turn = np.degrees(np.arctan2(np.hypot(place[..., 0], place[..., 2]), place[..., 1]))
        about = np.degrees(np.arctan2(place[..., 0], place[..., 2]))
        down = y[:, None]
        c = mix(root, middle, cast.smooth(8.0, 65.0, turn))
        c = mix(c, tip, cast.smooth(0.64, 1.0, down) * np.ones(len(x)))
        group = int(np.floor(np.degrees(np.arctan2(out[-1, 0], out[-1, 2])) / HAIR_GROUP + 100.3)) % 2
        c = c * (1.08, 0.80)[group] * (1 + 0.05 * dice.uniform(-1, 1))
        parity = 0
        for n, edge in enumerate((-0.35, 0.30)):                    # two edges across: three strands, the middle one darker
            edge, lean = edge + dice.uniform(-0.15, 0.15), dice.uniform(-0.10, 0.10)
            parity = parity + (1 - 2 * n) * cast.smooth(-0.04, 0.04, x - edge - lean * (down - 0.5))
        c = mix(c, deep, 0.30 * parity * cast.smooth(15.0, 50.0, turn))         # at the crown the strands have run together
        c = mix(c, deep, 0.55 * cast.smooth(0.84, 1.0, np.abs(x)) * (1 - 0.6 * cast.smooth(0.8, 1.0, down)))
        strip = slice(left, left + len(x))
        colour[:, strip] = c
        level = np.degrees(np.arccos(np.clip(place[..., 1], -1, 1)))
        light[:, strip] = light_band(look, about, level + dice.uniform(-0.4, 0.4))         # each lock a little off the next
        left += len(x)
    cooked["tangents"] = tangents(cooked["positions"], cooked["normals"], cooked["uvs"], cooked["indices"])
    images[m["image"]] = png(np.dstack((colour, np.ones((height, width)))))
    images[m["toon"]["emissive_image"]] = png(np.repeat(light[..., None], 3, 2))
    m["toon"]["normal_image"] = -1                                  # VRoid's strands, laid out for its own coordinates


def cook_file(source, out, scale=1.0, tights=None, camera=False, look=None, tuck=None,
              pleats=False):
    """Cooks `source` into `out` and its textures beside it; the cooked dict. `tights`: the tights' mask (a PNG of
    tools/skin/tights.py), put on the body's material (is_body) as one more texture. `camera`: the camera and its
    strap are added (carry.py). `look`: a table of colours over the file's (apply_look).
    `tuck`: the cloth the body is drawn in under (tuck_under). `pleats`: VRoid's skirt gives way to the pleated one
    (skirt.py)."""
    cooked, images = cook(source, scale)
    if pleats:
        skirt.replace(cooked, images)
    if tuck is not None:
        print("cook: %d vertices of the body drawn in under *%s*" % (tuck_under(cooked, tuck), tuck))
    if look is not None:
        whole = apply_look(cooked["materials"], look)
        rest_face(cooked, whole["rest"])
        set_springs(cooked, whole["springs"])
        flatten_ears(cooked, **whole["ears"])
        for k, m in enumerate(cooked["materials"]):
            if "spots" in m["toon"]:
                paint_catchlight(cooked, images, k, m["toon"]["spots"])
            if "iris" in m["toon"]:
                paint_iris(images, m["image"], m["toon"]["iris"])
            if "lids" in m["toon"]:
                paint_lids(cooked, images, k, m["toon"]["lids"])
            if "fringe" in m["toon"]:
                print("cook: %d locks of the fringe cut, %d threads dropped" % cut_hair(cooked, m["name"], m["toon"]["fringe"]))
            if "hair" in m["toon"]:
                paint_hair(cooked, images, k, m["toon"]["hair"])
            if "ramp" in m["toon"]:
                paint_ramp(images, m["image"], m["toon"]["ramp"])
    if tights is not None:
        try:
            data = pathlib.Path(tights).read_bytes()
        except OSError as e:
            raise CookError("the tights' mask %s cannot be read (%s)" % (tights, e.strerror or e))
        if not data.startswith(b"\x89PNG"):
            raise CookError("the tights' mask %s is not a PNG" % tights)
        bodies = [m for m in cooked["materials"] if m["body"]]
        if not bodies:
            raise CookError("no body material (VRoid's ..._Body_..._SKIN) to put the tights' mask on")
        mask = np.asarray(Image.open(io.BytesIO(data)).convert("RGB"))
        packed = io.BytesIO()                                       # the leg's seam drew a bare line down it
        Image.fromarray(cast.past_seams(cooked, bodies[0]["name"], mask, 40)).save(packed, "PNG")
        images.append((packed.getvalue(), "png"))
        for m in bodies:
            m["toon"]["mask_image"] = len(images) - 1
    if camera:
        carry.add(cooked, images)
        check_bind(cooked)
    if look is not None:
        faceshade.add(cooked, images)
        if tights is not None:
            faceshade.neck(cooked, images)
        cast.paint(cooked, images, whole["cast"])                    # after the camera: its strap throws a shadow too
    out = pathlib.Path(out).resolve()
    try:
        out.relative_to(ROOT)
    except ValueError:
        raise CookError("%s is outside the project: the game finds textures from the project root" % out)
    paths = []
    for n, (data, ext) in enumerate(images):
        texture = out.with_name("%s_%d.%s" % (out.stem, n, ext))
        texture.write_bytes(data)
        paths.append(texture.relative_to(ROOT).as_posix())
    write_dls(cooked, out, paths)
    return cooked


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("source")
    parser.add_argument("out")
    parser.add_argument("--scale", type=float, default=1.0, help="metres per unit of the file (default 1)")
    parser.add_argument("--tights", help="the tights' mask (tools/skin/tights.py) for the body's material")
    parser.add_argument("--look", help="colours over the file's own (data/character/nagi.toml)")
    parser.add_argument("--tuck", help="a part of a cloth's material name: the body is drawn in under it")
    parser.add_argument("--skirt", action="store_true", help="put the pleated skirt in place of VRoid's (skirt.py)")
    parser.add_argument("--camera", action="store_true", help="add the camera on its strap (tools/skin/carry.py)")
    args = parser.parse_args()
    try:
        cooked = cook_file(args.source, args.out, args.scale, args.tights, args.camera, args.look, args.tuck,
                           args.skirt)
    except (CookError, glb.GlbError) as e:
        sys.exit("cook: %s" % e)
    print("cook: %s: %d joints, %d vertices, %d triangles, %d materials, %d expressions, %d springs, %d colliders" % (
        args.out, len(cooked["joints"]), len(cooked["positions"]), len(cooked["indices"]) // 3,
        len(cooked["materials"]), len(cooked["expressions"]), len(cooked["springs"]), len(cooked["colliders"])))


if __name__ == "__main__":
    main()
