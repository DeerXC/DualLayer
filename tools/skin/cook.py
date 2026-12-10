#!/usr/bin/env python3
"""cook.py - cooks a skinned character (.vrm or .glb) into the game's own file (.dls) and its colour textures.

Why:    the game reads no glTF (decided 2026-12-09, engine step 3): everything a glTF reader would do at load time is
        done here once, in Python, where it is easy to test. The game then reads a few flat arrays.
Use:    python tools/skin/cook.py <character.vrm|.glb> <out.dls> [--scale S]
        writes out.dls and one texture per embedded image beside it (<stem>_<n>.png or .jpg); the file names the
        textures by their path from the project root, the folder the game runs in.
Reads:  every skinned mesh: POSITION, NORMAL, TEXCOORD_0, JOINTS_0, WEIGHTS_0, the indices, its material; every skin:
        its joints and inverse bind matrices; the nodes above the joints; the materials (base colour texture and
        factor, alpha mode and cutoff, two sides); the embedded images. Morph targets, MToon and spring bones are not
        read (later steps). VRM 0.x and 1.0 humanoid bone names, when present, name the joints.
Shading: every material is drawn with the character light of the game (PSCharacter, docs/ARCHITECTURE.md Skinned
        characters); a material named as VRoid names the face and the eyes (a word of its name that starts with "Face"
        or "Eye": F00_000_00_FaceMouth_00_FACE, EyeIris, Face_00_SKIN) is the face, lit with the normals of a sphere.
        The sphere's centre is the middle of the box round the face's vertices at rest, and it moves with the joint
        that carries most of their weight (the head).

Space:  glTF is right-handed, +Y up, counter-clockwise front, metres; the game is left-handed, +Y up, clockwise front
        (docs/CONVENTIONS.md). One mirror turns one into the other: a VRM 1.0 or plain glTF figure faces +Z, as the
        game's forward, so x is mirrored; a VRM 0.x figure faces -Z, so z is mirrored (a mirror of x and a half turn
        round Y). A mirror turns the order of a triangle's corners round, so the second and third are swapped to keep
        clockwise in front. A point is mirrored as C p, a matrix as C A C (C is its own inverse).
Matrices in the file: row vectors, as DirectXMath (p' = p A), 4 rows of 3: the x, y and z axes and the place.

File (.dls, little-endian, version 2):
    header   char magic[4] "DLSK", u32 version, u32 joints, materials, parts, vertices, indices,
             i32 faceJoint (-1: no face material), f32 faceCentre[3] (model space at rest: the centre of the face's
             sphere, moved by the skinning matrix of faceJoint)
    joint    i32 parent (-1: a root; always before its children), char name[32], f32 localBind[12], f32 inverseBind[12]
             localBind: the joint in its parent at rest (the nodes between them folded in); inverseBind: model space
             to the joint's space at rest (glTF's inverse bind matrix)
    material char texture[96] (from the project root; empty: white), f32 factor[4], u32 alpha (0 opaque, 1 cutout),
             f32 cutoff, u32 doubleSided, u32 shading (1 character, 2 face; 0, the town's light, is never written)
    part     u32 material, u32 firstIndex, u32 indexCount         one draw each, in the order of the materials
    vertex   f32 position[3], normal[3], uv[2], u8 joints[4], u8 weights[4] (sum exactly 255)    40 bytes
    index    u32
The game's reader is src/render/SkinModel.cpp; its numbers of joints (256) and of name and path bytes are the same.

Plain Python 3 and NumPy.
"""
import argparse
import pathlib
import re
import struct
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import glb  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
MAGIC, VERSION = b"DLSK", 2
MAX_JOINTS = 256                  # src/render/SkinModel.h kMaxJoints: the joint palette of the vertex shader
NAME_BYTES, TEXTURE_BYTES = 32, 96
HEIGHT_RANGE = (0.2, 3.0)         # metres; a figure outside it was exported in another unit (--scale)
OPAQUE, CUTOUT = 0, 1
TOWN, CHARACTER, FACE = 0, 1, 2   # src/render/Material.h Shading
HEADER = "<4s6Ii3f"              # 44 bytes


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
            used = np.unique(idx)
            idx = np.searchsorted(used, idx)
            pieces.setdefault(prim.get("material", -1), []).append(
                (pos[used], nrm[used], uv[used], remap[jnt[used]], wgt[used], idx))

    out_mats, parts = [], []
    positions, normals, uvs, joint_ids, weights, indices = [], [], [], [], [], []
    base = first = 0
    for material in sorted(pieces):
        start = first
        for pos, nrm, uv, jnt, wgt, idx in pieces[material]:
            positions.append((pos * scale) @ c[:3, :3].T)
            n = nrm @ c[:3, :3].T
            normals.append(n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12))
            uvs.append(uv)
            joint_ids.append(jnt)
            weights.append(wgt)
            indices.append(idx[:, [0, 2, 1]] + base)     # the mirror turns the corners round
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
    height = np.ptp(cooked["positions"][:, 1])
    if not HEIGHT_RANGE[0] <= height <= HEIGHT_RANGE[1]:
        raise CookError("the figure is %.3f m tall; give --scale to make it %g .. %g m" % (height, *HEIGHT_RANGE))
    cooked["face_joint"], cooked["face_centre"] = face_sphere(cooked)
    check_bind(cooked)
    return cooked, read_images(js, binary)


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


def read_material(mat, js):
    pbr = mat.get("pbrMetallicRoughness", {})
    tex = pbr.get("baseColorTexture")
    image = -1
    if tex is not None:
        if tex.get("texCoord", 0) != 0:
            raise CookError("material %s: a texture on a second set of coordinates" % mat.get("name"))
        image = js["textures"][tex["index"]]["source"]
    mode = mat.get("alphaMode", "OPAQUE")
    if mode == "BLEND":
        print("cook: material %s blends; the game cuts it out at 0.5 instead" % mat.get("name"))
    return {"image": image, "factor": [float(v) for v in pbr.get("baseColorFactor", (1, 1, 1, 1))],
            "alpha": OPAQUE if mode == "OPAQUE" else CUTOUT,
            "cutoff": float(mat.get("alphaCutoff", 0.5)), "double": bool(mat.get("doubleSided", False)),
            "shading": FACE if is_face(mat.get("name")) else CHARACTER}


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
    data = text.encode("utf-8")[:size - 1]
    return data + b"\0" * (size - len(data))


def write_dls(cooked, out, texture_paths):
    """texture_paths[i]: the path written for image i (from the project root)."""
    mats, parts, joints = cooked["materials"], cooked["parts"], cooked["joints"]
    v = len(cooked["positions"])
    data = bytearray(struct.pack(HEADER, MAGIC, VERSION, len(joints), len(mats), len(parts), v,
                                 len(cooked["indices"]), cooked["face_joint"], *cooked["face_centre"]))
    for jt in joints:
        data += struct.pack("<i", jt["parent"]) + fixed(jt["name"], NAME_BYTES)
        data += jt["local"].astype("<f4").tobytes() + jt["inverse"].astype("<f4").tobytes()
    for m in mats:
        texture = texture_paths[m["image"]] if m["image"] >= 0 else ""
        data += fixed(texture, TEXTURE_BYTES) + struct.pack("<4fIfII", *m["factor"], m["alpha"], m["cutoff"],
                                                             int(m["double"]), m["shading"])
    for p in parts:
        data += struct.pack("<3I", p["material"], p["first"], p["count"])
    vertex = np.zeros(v, np.dtype([("p", "<f4", 3), ("n", "<f4", 3), ("uv", "<f4", 2), ("j", "u1", 4),
                                   ("w", "u1", 4)]))
    vertex["p"], vertex["n"], vertex["uv"] = cooked["positions"], cooked["normals"], cooked["uvs"]
    vertex["j"], vertex["w"] = cooked["joint_ids"], cooked["weights"]
    data += vertex.tobytes() + cooked["indices"].astype("<u4").tobytes()
    pathlib.Path(out).write_bytes(bytes(data))


def read_dls(path):
    """The file read back, as cook() returns it (for the tests); texture paths in materials[i]["texture"]."""
    data = pathlib.Path(path).read_bytes()
    magic, version, nj, nm, np_, nv, ni, face_joint, *face_centre = struct.unpack_from(HEADER, data, 0)
    if magic != MAGIC or version != VERSION:
        raise CookError("%s is not a skin file of version %d" % (path, VERSION))
    at = struct.calcsize(HEADER)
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
                          "double": bool(double), "shading": shading})
        at += TEXTURE_BYTES + 32
    parts = []
    for _ in range(np_):
        m, f, c = struct.unpack_from("<3I", data, at)
        parts.append({"material": m, "first": f, "count": c})
        at += 12
    vertex = np.frombuffer(data, np.dtype([("p", "<f4", 3), ("n", "<f4", 3), ("uv", "<f4", 2), ("j", "u1", 4),
                                           ("w", "u1", 4)]), nv, at)
    at += nv * 40
    indices = np.frombuffer(data, "<u4", ni, at)
    if at + ni * 4 != len(data):
        raise CookError("%s: %d bytes left over" % (path, len(data) - at - ni * 4))
    return {"joints": joints, "materials": materials, "parts": parts, "positions": vertex["p"].astype(np.float64),
            "normals": vertex["n"].astype(np.float64), "uvs": vertex["uv"].astype(np.float64),
            "joint_ids": vertex["j"].copy(), "weights": vertex["w"].copy(), "indices": indices.copy(),
            "face_joint": face_joint, "face_centre": list(face_centre)}


def cook_file(source, out, scale=1.0):
    """Cooks `source` into `out` and its textures beside it; the cooked dict."""
    cooked, images = cook(source, scale)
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
    args = parser.parse_args()
    try:
        cooked = cook_file(args.source, args.out, args.scale)
    except (CookError, glb.GlbError) as e:
        sys.exit("cook: %s" % e)
    print("cook: %s: %d joints, %d vertices, %d triangles, %d materials" % (
        args.out, len(cooked["joints"]), len(cooked["positions"]), len(cooked["indices"]) // 3,
        len(cooked["materials"])))


if __name__ == "__main__":
    main()
