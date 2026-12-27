"""jacket_fit.py - binds the pieces of the student's jacket to her bones and checks them in ten poses (docs/DESIGN.md 6.7).

    blender -b --python tools/skin/jacket_fit.py -- FIGURE.glb PIECES.blend OUT.npz [--pictures DIR]

PIECES.blend is made by jacket_cut.py. Each piece knows what it is: the trunk goes with the trunk, a sleeve with its arm, and
round the armhole both take the same share, so the seam stays closed. The pieces lie in the A pose and are taken back to the
rest pose with their own weights. The plain top under the jacket is made from the figure's own shirt.
In every pose the place of the left hand first proves that the pose is the one meant; then the skin of the arms that the jacket
covers is looked for outside the cloth. A wrong pose or any skin outside ends the run with an error, and nothing is written.
OUT.npz is a garment for wear.py, with the parts `jacket` and `top`.
"""
import dataclasses
import math
import pathlib
import sys
import typing

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import jacket_shape as shape  # noqa: E402
from jacket_cut import arguments, picture, studio  # noqa: E402

KINDS = ["cloth", "trim", "lining", "zip", "top"]      # the numbers of the kinds in OUT.npz, as the look's `colours`
NO_ARM = ("lapel", "collar", "placket", "zip", "zippull", "hemband")       # pieces that never go with an arm
COLOURS = {"hair": (0.12, 0.13, 0.20), "dark": (0.10, 0.11, 0.15), "skin": (0.80, 0.72, 0.68)}
CLOSE_UPS = {"c1": (-40, (0, 0, 1.24), 1.45, 0.10), "c2": (40, (0.02, 0, 1.24), 1.45, 0.10),
             "c3": (180, (0, 0, 1.24), 1.45, 0.10), "c4": (85, (0.05, 0, 1.24), 1.45, 0.10), "c5": (0, (0, 0, 1.24), 1.45, 0.10),
             "d1": (62, (0.15, 0, 1.24), 0.8, 0.05), "d2": (125, (0.15, 0.03, 1.24), 0.8, 0.05)}     # yaw, middle, far, rise


# --- the figure and its poses

@dataclasses.dataclass(frozen=True)
class Pose:
    """Turns of single bones from the rest pose, in turn: (bone, degrees, axis of the world)."""
    turns: list                     # a bone without L_, R_ or C_ is turned on both sides, mirrored
    proof: typing.Callable          # what must hold for the left hand, seen from the shoulder: x out, y back, z up
    weight: float = 0.0             # how much the pose counts when the sleeve's underside is solved


DOWN = [("UpperArm", 72, "Y")]
POSES = {
    "a": Pose([("Shoulder", 5, "Y"), ("UpperArm", 48, "Y"), ("LowerArm", 4, "Y")], lambda hand: hand[2] < -0.2),
    "down": Pose(DOWN, lambda hand: hand[2] < -0.38 and abs(hand[1]) < 0.12, 1.0),
    "elbow": Pose(DOWN + [("LowerArm", -90, "X")], lambda hand: hand[1] < -0.17),
    "side": Pose([], lambda hand: hand[0] > 0.38 and abs(hand[2]) < 0.12, 1.5),
    "raised": Pose([("Shoulder", -14, "Y"), ("UpperArm", -46, "Y")], lambda hand: hand[2] > 0.25, 0.5),
    "reach": Pose([("UpperArm", -80, "Z")], lambda hand: hand[1] < -0.35, 1.2),
    "fold": Pose([("UpperArm", 60, "Y"), ("UpperArm", -25, "X"), ("LowerArm", -80, "X"), ("LowerArm", -35, "Z")],
                 lambda hand: hand[1] < -0.12, 1.0),
    "twist": Pose(DOWN + [("C_Spine", 12, "Z"), ("C_Chest", 14, "Z")], lambda hand: hand[2] < -0.3),
    "run": Pose(DOWN + [("L_UpperArm", -40, "X"), ("L_LowerArm", -80, "X"), ("R_UpperArm", 45, "X"), ("R_LowerArm", -70, "X"),
                        ("C_Chest", 8, "X")], lambda hand: hand[1] < -0.2, 1.0),
    "behind": Pose(DOWN + [("UpperArm", 42, "X"), ("UpperArm", -14, "Y"), ("LowerArm", -62, "X"), ("LowerArm", 45, "Z")],
                   lambda hand: hand[1] > 0.02, 1.2),
}


class Skeleton:
    """The figure's armature, posed about the axes of the world."""

    def __init__(self, armature):
        self.armature = armature
        self.bones = armature.pose.bones

    def turn(self, name, degrees, axis):
        """Turns one bone about its own head."""
        bone = self.bones["J_Bip_" + name]
        head = bone.matrix.translation.copy()
        turned = Matrix.Rotation(math.radians(degrees), 4, axis)
        bone.matrix = Matrix.Translation(head) @ turned @ Matrix.Translation(-head) @ bone.matrix
        bpy.context.view_layer.update()

    def rest(self):
        for bone in self.bones:
            bone.matrix_basis = Matrix()
        bpy.context.view_layer.update()

    def take(self, name):
        """Takes a pose of POSES."""
        self.rest()
        for bone, degrees, axis in POSES[name].turns:
            if bone[:2] in ("L_", "R_", "C_"):
                self.turn(bone, degrees, axis)
            else:
                self.turn("L_" + bone, degrees, axis)
                self.turn("R_" + bone, degrees if axis == "X" else -degrees, axis)

    def place(self, name):
        """The head of a bone in the present pose."""
        return np.array(self.bones["J_Bip_" + name].matrix.translation)

    def moves(self, names):
        """The matrices (n, 4, 4) that carry a point from the rest pose to the present one, a bone each."""
        return np.array([np.array(self.bones[n].matrix @ self.bones[n].bone.matrix_local.inverted()) for n in names])


@dataclasses.dataclass
class Body:
    """The figure's body mesh as it was read, before the top is made of its shirt."""
    object: bpy.types.Object
    points: np.ndarray              # (n, 3) in the A pose
    weights: np.ndarray             # (n, m) of the bones `names`
    names: list
    joints: dict                    # the places of the arms' joints in the A pose, "L_UpperArm" and so on

    def __post_init__(self):
        self.column = {name: k for k, name in enumerate(self.names)}
        self.is_arm = np.array([any(part in n for part in ("UpperArm", "LowerArm", "Hand")) for n in self.names])
        self.arm_share = self.weights[:, self.is_arm].sum(1)        # how much of a point goes with an arm


def vertex_weights(made):
    """The weights of an object's points on the bones of the body, (n, m), sums of 1, and the bones' names."""
    weights = np.zeros((len(made.data.vertices), len(made.vertex_groups)))
    for v in made.data.vertices:
        for g in v.groups:
            weights[v.index, g.group] = g.weight
    names = [g.name for g in made.vertex_groups]
    kept = [k for k, name in enumerate(names) if "J_Bip" in name]
    weights = weights[:, kept]
    return weights / np.maximum(weights.sum(1, keepdims=True), 1e-9), [names[k] for k in kept]


def in_pose(made):
    """The mesh of an object as the present pose moves it."""
    return made.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()


def places(mesh):
    """The points of a mesh, (n, 3)."""
    return np.array([v.co for v in mesh.vertices])


def load_figure(path):
    """The skeleton, the figure's meshes, and its body read in the A pose."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path, bone_heuristic="TEMPERANCE")
    skeleton = Skeleton(next(o for o in bpy.data.objects if o.type == "ARMATURE"))
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)]
    made = next(o for o in meshes if any("Bottoms" in m.name for m in o.data.materials))
    skeleton.take("a")
    weights, names = vertex_weights(made)
    joints = {side + bone: skeleton.place(side + bone) for side in ("L_", "R_") for bone in ("UpperArm", "LowerArm", "Hand")}
    return skeleton, meshes, Body(made, places(in_pose(made)), weights, names, joints)


# --- weights of the cloth

class TrunkWeights:
    """The weights cloth takes from the trunk under it, the arms left out."""

    def __init__(self, body):
        z = body.points[:, 2]
        near = np.where((body.arm_share <= 0.5) & (z > 0.95) & (z < 1.47))[0]
        self.tree = KDTree(len(near))
        for i in near:
            self.tree.insert(body.points[i], int(i))
        self.tree.balance()
        self.weights = body.weights.copy()
        self.weights[:, body.is_arm] = 0
        self.weights /= np.maximum(self.weights.sum(1, keepdims=True), 1e-9)

    def at(self, points, wide=0.055):
        """The mean of the 40 nearest points of the body, the near ones counted more; `wide` is about the cloth's distance."""
        out = np.zeros((len(points), self.weights.shape[1]))
        for i, point in enumerate(points):
            for _, k, distance in self.tree.find_n(point, 40):
                out[i] += self.weights[k] * math.exp(-(distance / wide) ** 2)
        return out / np.maximum(out.sum(1, keepdims=True), 1e-9)


def with_arms(body, weights, points, share, lower):
    """Gives each point's arm the `share` of it, and the lower arm the part `lower` of that share."""
    for sign, side in ((1, "L"), (-1, "R")):
        on = points[:, 0] * sign > 0
        weights[on] *= (1 - share[on])[:, None]
        weights[on, body.column["J_Bip_%s_UpperArm" % side]] += share[on] * (1 - lower[on])
        weights[on, body.column["J_Bip_%s_LowerArm" % side]] += share[on] * lower[on]
    return weights


def lower_share(body, points, side, bend):
    """How much of a sleeve's point goes with the lower arm: from none to all across the plane that halves the elbow.
    `bend`: where it begins and ends, in metres before and behind that plane; a wide one rounds the elbow off."""
    shoulder, elbow, hand = (body.joints[side + bone] for bone in ("UpperArm", "LowerArm", "Hand"))
    upper = (elbow - shoulder) / np.linalg.norm(elbow - shoulder)
    lower = (hand - elbow) / np.linalg.norm(hand - elbow)
    across = (upper + lower) / np.linalg.norm(upper + lower)
    return shape.smooth((points - elbow) @ across, *bend)


def under_the_arm(around, a, b):
    """1 for the columns of a sleeve on the underside of the arm, 0 for those on top; a and b as for smooth."""
    return shape.smooth(-np.cos(np.linspace(0, 2 * np.pi, around, endpoint=False)), a, b)


def solved_share(body, trunk_weights, grid, seam, lower, side, from_a):
    """The share of the arm on the underside of a sleeve (rows, around), solved from the poses.

    In each pose the cloth from the armhole to the cuff should lie in a straight line, `want`. A point goes from p0 (wholly with
    the trunk) to p1 (wholly with the arm) as its share w goes from 0 to 1, so w = sum (want - p0).(p1 - p0) / sum |p1 - p0|^2
    is the share that comes nearest to the line in all poses together (least squares).
    """
    rows, around = grid.shape[:2]
    points = np.c_[grid.reshape(-1, 3), np.ones(rows * around)]
    with_trunk = trunk_weights.at(grid.reshape(-1, 3))
    with_arm = np.zeros_like(with_trunk)
    with_arm[:, body.column["J_Bip_%sUpperArm" % side]] = 1 - lower
    with_arm[:, body.column["J_Bip_%sLowerArm" % side]] = lower
    length = shape.down_the_rows(grid)
    t = length / length[-1:]
    end = int(0.84 * rows)                                          # the row the straight line ends at, above the cuff
    above, below = np.zeros((rows, around)), np.full((rows, around), 1e-12)
    for weight, moves in from_a:
        p0, p1 = (np.einsum("ij,jkl,il->ik", weights, moves[:, :3], points).reshape(rows, around, 3)
                  for weights in (with_trunk, with_arm))
        start = p0[0] + seam[:, None] * (p1[0] - p0[0])
        q = np.clip(t / t[end:end + 1], 0, 1)[..., None]
        want = start[None] * (1 - q) + p1[end][None] * q
        way = p1 - p0
        above += weight * ((want - p0) * way).sum(2)
        below += weight * (way * way).sum(2)
    share = np.clip(above / below, 0, 1)
    near_cuff = shape.smooth(t, 0.45, 0.86)
    share = share * (1 - near_cuff) + near_cuff
    share[0] = seam
    share[t > 0.86] = 1
    share = shape.ease(share, 12)
    share[t > 0.88] = 1
    return np.maximum.accumulate(share, 0)                          # never less further down


def sleeve_weights(p, body, trunk_weights, points, side, from_a):
    """A sleeve's weights. Its points are two grids, the outer side of the cloth and then the inner; both take the same."""
    rows, around = p["sleeve"]["rows"], p["sleeve"]["around"]
    n = rows * around
    grid = points[:n].reshape(rows, around, 3)
    lower = lower_share(body, points, side, p["sleeve"]["bend"])
    seam = shape.seam_share(grid[0][:, 2], p["armhole"])
    reach = 0.062 - 0.010 * shape.smooth(seam, 0.1, 0.5)            # metres below the seam where the cloth is all the arm's
    on_top = seam[None] + (1 - seam[None]) * shape.smooth(shape.down_the_rows(grid), 0, reach[None])
    beneath = solved_share(body, trunk_weights, grid, seam, lower[:n], side, from_a)
    under = under_the_arm(around, -0.35, 0.55)[None]
    share = (on_top * (1 - under) + beneath * under).ravel()
    return with_arms(body, trunk_weights.at(points), points, np.r_[share, share], lower)


def piece_weights(p, body, trunk_weights, name, points, from_a):
    """The weights (points, bones) of a piece by what it is, at most four bones a point."""
    side = "L_" if points[:, 0].mean() > 0 else "R_"
    if name.startswith("sleeve"):
        weights = sleeve_weights(p, body, trunk_weights, points, side, from_a)
    elif name.startswith("cuff"):
        lower = lower_share(body, points, side, p["sleeve"]["bend"])
        weights = with_arms(body, trunk_weights.at(points), points, np.ones(len(points)), lower)
    elif name in NO_ARM:
        weights = trunk_weights.at(points)
    else:
        share = shape.trunk_share(points, p["armhole"])
        weights = with_arms(body, trunk_weights.at(points), points, share, np.zeros(len(points)))
    np.put_along_axis(weights, np.argsort(-weights, axis=1)[:, 4:], 0, 1)
    return weights / weights.sum(1, keepdims=True)


def moved(points, weights, moves, back=False):
    """The points carried by their bones out of the rest pose, or with `back` from the pose to rest."""
    blend = np.einsum("ij,jkl->ikl", weights, moves)
    columns = np.c_[points, np.ones(len(points))][..., None]
    out = np.linalg.solve(blend, columns) if back else blend @ columns
    return out[:, :3, 0]


def hung(p, points, weights, down):
    """A sleeve at rest made fair in the pose seen most, the arms `down`: its underside eased between armhole and cuff there,
    then taken back to rest."""
    rows, around = p["sleeve"]["rows"], p["sleeve"]["around"]
    n = rows * around
    posed = moved(points, weights, down)
    inner = posed[n:] - posed[:n]                                   # from the outer side of the cloth to the inner
    grid = posed[:n].reshape(rows, around, 3)
    before = grid
    row = np.arange(rows)
    free = shape.smooth(row, 0, 5) * (1 - shape.smooth(row, 20, 37))             # the armhole and the cuff stay
    free = free[:, None] * (0.06 + 0.94 * under_the_arm(around, -0.75, 0.1)[None])
    for _ in range(60):
        fair = grid.copy()
        fair[1:-1] = 0.25 * shape.neighbours(grid)
        grid = grid + (fair - grid) * 0.6 * free[..., None]
    print("jacket_fit: a sleeve hung, moved at most %.1f mm" % (np.linalg.norm(grid - before, axis=2).max() * 1000))
    outer = grid.reshape(-1, 3)
    return moved(np.vstack([outer, outer + inner]), weights, down, back=True)


# --- the jacket

def load_pieces(path):
    """The objects of jacket_cut.py by name."""
    with bpy.data.libraries.load(path) as (source, wanted):
        wanted.objects = source.objects
    pieces = {o.name: o for o in wanted.objects if o.type == "MESH"}
    for made in pieces.values():
        bpy.context.scene.collection.objects.link(made)
    return pieces


def bind(p, skeleton, body, pieces):
    """Gives every piece its weights and takes it from the A pose to the rest pose."""
    skeleton.take("a")
    a_pose = skeleton.moves(body.names)
    from_a = []                                                     # the poses the sleeves are solved for: weight, matrices
    for name, pose in POSES.items():
        if pose.weight:
            skeleton.take(name)
            from_a.append((pose.weight, skeleton.moves(body.names) @ np.linalg.inv(a_pose)))
    skeleton.take("down")
    down = skeleton.moves(body.names)
    skeleton.rest()
    trunk_weights = TrunkWeights(body)
    for name in ["trunk", *(n for n in pieces if n != "trunk")]:    # the joined jacket lists the bones as the trunk does
        made = pieces[name]
        points = places(made.data)
        weights = piece_weights(p, body, trunk_weights, name, points, from_a)
        points = moved(points, weights, a_pose, back=True)
        if name.startswith("sleeve"):
            points = hung(p, points, weights, down)
        for v, place in zip(made.data.vertices, points):
            v.co = place
        made.vertex_groups.clear()
        for k, bone in enumerate(body.names):
            bears = np.where(weights[:, k] > 0)[0]
            if len(bears):
                group = made.vertex_groups.new(name=bone)
                for i in bears:
                    group.add([int(i)], float(weights[i, k]), "REPLACE")


def lay_out(p, pieces):
    """One picture for the whole jacket: every piece a rectangle in it at one scale, in rows, the highest first."""
    side, gap = p["cloth"]["atlas"], p["cloth"]["atlas_gap"]
    uvs = {name: np.array([corner.uv for corner in made.data.uv_layers["uv"].data]) for name, made in pieces.items()}
    x = y = gap
    row_height = 0
    for name in sorted(uvs, key=lambda n: -np.ptp(uvs[n][:, 1])):
        uv = uvs[name]
        if np.ptp(uv[:, 0]) < np.ptp(uv[:, 1]) * 0.2 or name == "zippull":       # a tall narrow piece lies on its side
            uv = uv[:, ::-1]
        width, height = np.ptp(uv, 0)
        if x + width > side:
            x, y, row_height = gap, y + row_height + gap, 0
        placed = (uv - uv.min(0) + (x, y)) / side
        x += width + gap
        row_height = max(row_height, height)
        pieces[name].data.uv_layers.new(name="atlas").data.foreach_set("uv", placed.ravel())
    print("jacket_fit: the picture is filled to %d %%" % round(100 * (y + row_height) / side))
    if y + row_height > side:
        sys.exit("jacket_fit: the pieces do not fit into the picture; make [cloth] atlas larger")


def join(pieces, armature):
    """The pieces as one object that the armature moves."""
    bpy.ops.object.select_all(action="DESELECT")
    for made in pieces.values():
        made.select_set(True)
    jacket = pieces["trunk"]
    bpy.context.view_layer.objects.active = jacket
    bpy.ops.object.join()
    jacket.name = "jacket"
    jacket.parent = armature
    jacket.modifiers.new("Armature", "ARMATURE").object = armature
    return jacket


# --- the plain top, made of the figure's shirt

def material_slots(made, word):
    """The numbers of an object's materials whose name holds the word."""
    return {k for k, m in enumerate(made.data.materials) if word in m.name}


def under_the_sleeves(p, body):
    """Two masks over the body's points: the skin that is taken away, as the sleeves always cover it, and the wider part of the
    arm that has to stay covered."""
    x = body.points[:, 0]
    sleeve = p["sleeve"]
    end = sleeve["long"] * np.linalg.norm(np.subtract(sleeve["wrist"], sleeve["shoulder"]))
    away, covered = np.zeros(len(x), bool), np.zeros(len(x), bool)
    for sign, side in ((1, "L_"), (-1, "R_")):
        shoulder, elbow = body.joints[side + "UpperArm"], body.joints[side + "LowerArm"]
        down = (body.points - shoulder) @ (elbow - shoulder) / np.linalg.norm(elbow - shoulder)
        on = x * sign > 0
        covered |= on & (body.arm_share > 0.5) & (down < end - 0.009)
        away |= on & (down < end - 0.018) & ((body.arm_share > 0.05) | (abs(x) > 0.20))
    return away, covered


def delete_faces(mesh, unwanted):
    """Deletes the faces of a mesh for which `unwanted` is true, and the points only they had."""
    work = bmesh.new()
    work.from_mesh(mesh)
    bmesh.ops.delete(work, geom=[face for face in work.faces if unwanted(face)], context="FACES")
    work.to_mesh(mesh)
    work.free()


def cut_top(top, body, skin_slot, shirt_slots):
    """Makes the skin round the waist part of the shirt, and cuts the shirt to a plain top with straps."""
    low, high = top["from_to"]
    mesh = body.object.data
    for face in mesh.polygons:
        middle = body.points[list(face.vertices)].mean(0)
        if face.material_index == skin_slot and abs(middle[0]) < top["half_width"] and low < middle[2] < high:
            face.material_index = min(shirt_slots)

    def past_the_cut(face):
        if face.material_index not in shirt_slots:
            return False
        middle = face.calc_center_median()
        beside_strap = max(abs(v.co.x) for v in face.verts) > top["strap"][0] and middle.z > top["strap"][1]
        return abs(middle.x) > top["cut_x"] or middle.z < low or beside_strap

    delete_faces(mesh, past_the_cut)


def skin_distance(whole, low, high):
    """How far the skin lies from the spine, (65 heights, 72 directions). Where the figure has none, as the shirt hides it, the
    gap is filled as smoothly as its surroundings allow."""
    points, faces = [], []
    skin = material_slots(whole, "_Body_")
    for face in whole.data.polygons:
        corners = [whole.data.vertices[v].co for v in face.vertices]
        if face.material_index in skin and all(abs(corner.x) < 0.13 for corner in corners):
            faces.append(range(len(points), len(points) + len(corners)))
            points += corners
    tree = BVHTree.FromPolygons(points, faces)
    distance = np.full((65, 72), np.nan)
    for i, z in enumerate(np.linspace(low, high, 65)):
        for k in range(72):
            angle = 2 * math.pi * k / 72
            hit = tree.ray_cast(Vector((0, -0.015, z)), Vector((math.sin(angle), -math.cos(angle), 0)), 0.2)
            if hit[0] is not None:
                distance[i, k] = hit[3]
    return shape.blur(shape.fill(distance, ~np.isnan(distance), 4000), 6, slope=False)


def draw_in_top(top, body, whole, shirt_slots):
    """Draws the top in to the skin: it was cut as a wide shirt."""
    low, high = 1.03, 1.35
    distance = skin_distance(whole, low, high)
    mesh = body.object.data
    for v in {v for face in mesh.polygons if face.material_index in shirt_slots for v in face.vertices}:
        place = mesh.vertices[v].co
        if abs(place.x) < 0.16:
            place.x *= top["narrower"][0]
            place.y = 0.005 + (place.y - 0.005) * top["narrower"][1]
        x, y = place.x, place.y + 0.015                             # from the spine, where the distances are measured from
        radius = np.linalg.norm([x, y])
        row = np.clip((place.z - low) / (high - low) * 64, 0, 63.999)
        column = (math.atan2(x, -y) % (2 * math.pi)) / (2 * math.pi) * 72
        close = min(radius, shape.sample(distance, row, column) + top["close"])
        held = 1 - shape.smooth(place.z, *top["loose"])
        wanted = close * held + radius * (1 - held)
        place.x = x / radius * wanted
        place.y = y / radius * wanted - 0.015


def make_top(top, body, whole, away):
    """Turns the shirt of the body into the plain top and takes away the skin `away`; the numbers of the top's materials."""
    skin_slot = min(material_slots(body.object, "_Body_"))
    shirt_slots = material_slots(body.object, "Tops")
    cut_top(top, body, skin_slot, shirt_slots)
    draw_in_top(top, body, whole, shirt_slots)
    gone = {v.co.to_tuple(4) for v in whole.data.vertices if away[v.index]}

    def covered_by_sleeve(face):
        return face.material_index == skin_slot and any(v.co.to_tuple(4) in gone for v in face.verts)

    delete_faces(body.object.data, covered_by_sleeve)
    return shirt_slots


# --- the check

def outer_skin(tree, points, normals, among):
    """Of the points `among`, those that stand outside the cloth: none before them within 20 cm, but some within 5 cm behind."""
    out = []
    for i in among:
        place, normal = Vector(points[i]), Vector(normals[i])
        before = tree.ray_cast(place + normal * 0.0005, normal, 0.20)
        behind = tree.ray_cast(place - normal * 0.0005, -normal, 0.05)
        if before[0] is None and behind[0] is not None:
            out.append(i)
    return out


def covered_skin(body, whole, tree, points, normals, away, covered):
    """The points of the arms' skin that the jacket covers in the A pose, or that must lie in the cuff in any case.
    A sleeve is within 3 cm of the skin; cloth further out is the trunk, which a bare forearm faces and is not covered by."""
    skin = material_slots(whole, "_Body_")
    on_skin = sorted({v for face in whole.data.polygons if face.material_index in skin for v in face.vertices})
    out = []
    for i in on_skin:
        if body.arm_share[i] > 0.5 and not away[i]:
            normal = Vector(normals[i])
            if covered[i] or tree.ray_cast(Vector(points[i]) + normal * 0.0005, normal, 0.03)[0] is not None:
                out.append(i)
    return out


def check(skeleton, body, whole, jacket, away, covered, pictures):
    """Takes every pose; ends the run if one is wrong or skin comes through the cloth."""
    faces = [tuple(face.vertices) for face in jacket.data.polygons]
    edges = np.array([edge.vertices for edge in jacket.data.edges])
    under, at_first = None, None
    failed = []
    for name, pose in POSES.items():
        skeleton.take(name)
        hand = skeleton.place("L_Hand") - skeleton.place("L_UpperArm")
        if not pose.proof(hand):
            sys.exit("jacket_fit: the pose %s is wrong: the left hand is at %s from the shoulder" % (name, hand.round(2)))
        cloth = places(in_pose(jacket))
        tree = BVHTree.FromPolygons([Vector(q) for q in cloth], faces)
        posed = in_pose(whole)
        points, normals = places(posed), np.array([v.normal for v in posed.vertices])
        length = np.linalg.norm(cloth[edges[:, 0]] - cloth[edges[:, 1]], axis=1)
        if under is None:                                           # the first pose is the A pose the jacket was cut in
            under = covered_skin(body, whole, tree, points, normals, away, covered)
            at_first = np.maximum(length, 1e-5)
        out = outer_skin(tree, points, normals, under)
        least, most = np.quantile(length / at_first, (0.01, 0.99))
        print("jacket_fit: %-6s hand %s, skin outside %d of %d, edges %.2f to %.2f of their length"
              % (name, hand.round(2), len(out), len(under), least, most))
        if out:
            failed.append("%s (%d points, one at %s)" % (name, len(out), points[out[0]].round(2)))
        if pictures:
            picture(pictures / (name + "_f.png"), -28, (0, 0, 1.26), 3.1)
            picture(pictures / (name + "_b.png"), 150, (0, 0, 1.26), 3.1)
    if failed:
        sys.exit("jacket_fit: skin comes through the cloth: " + ", ".join(failed))


def paint(meshes):
    """Plain colours on the figure for the pictures."""
    paints = {}
    for name, colour in COLOURS.items():
        paints[name] = bpy.data.materials.new("figure " + name)
        paints[name].diffuse_color = (*colour, 1)
    for made in meshes:
        for k, material in enumerate(made.data.materials):
            name = material.name.lower()
            if "hair" in name and "body" not in name:
                made.data.materials[k] = paints["hair"]
            elif "bottoms" in name or "tops" in name:
                made.data.materials[k] = paints["dark"]
            else:
                made.data.materials[k] = paints["skin"]


def close_ups(skeleton, folder):
    """Larger pictures: the arms down from all sides, and the back in a run."""
    render = bpy.context.scene.render
    render.resolution_x, render.resolution_y = 1000, 900
    skeleton.take("down")
    for name, view in CLOSE_UPS.items():
        picture(folder / (name + ".png"), *view)
    skeleton.take("run")
    picture(folder / "d3.png", 160, (0, 0, 1.24), 1.7)


# --- the garment for wear.py

def game(points):
    """Blender's axes to the game's."""
    points = np.asarray(points, float)
    return np.stack([-points[..., 0], points[..., 2], -points[..., 1]], -1)


def joint_name(bone):
    """A bone's name in the cooked figure: J_Bip_L_UpperArm is leftUpperArm, J_Bip_C_Chest is chest."""
    side, word = bone.replace("J_Bip_", "").split("_", 1)
    word = word.replace("ToeBase", "Toes")
    if side == "C":
        return word[0].lower() + word[1:]
    return {"L": "left", "R": "right"}[side] + word


def corner_normals(mesh):
    """The normal of every corner of a mesh's faces, (corners, 3)."""
    return np.array([normal.vector for normal in mesh.corner_normals])


def packed(made, uv, kind, keep):
    """The arrays of a part for wear.py. `uv` is given by corner, `kind` and `keep` (whether it belongs to the part) by face.
    Corners of one point become one vertex if their normal, uv and kind are the same."""
    mesh = made.data
    mesh.calc_loop_triangles()
    normals = corner_normals(mesh)
    number, corners, points, kinds, triangles = {}, [], [], [], []
    for triangle in mesh.loop_triangles:
        face = triangle.polygon_index
        if not keep[face]:
            continue
        row = []
        for corner, point in zip(triangle.loops, triangle.vertices):
            key = (point, *np.round(normals[corner], 3), *np.round(uv[corner], 5), kind[face])
            if key not in number:
                number[key] = len(corners)
                corners.append(corner)
                points.append(point)
                kinds.append(kind[face])
            row.append(number[key])
        triangles.append((row[0], row[2], row[1]))                  # clockwise in front
    weights, names = vertex_weights(made)
    return {"positions": game(places(mesh)[points]), "normals": game(normals[corners]), "uvs": uv[corners],
            "kind": np.array(kinds), "weights": weights[points],
            "joints": np.array([joint_name(n) for n in names]), "triangles": np.array(triangles)}


def packed_jacket(jacket):
    """The jacket's arrays; the lapel's front gets one tone of light, as a drawn lapel has."""
    mesh = jacket.data
    kinds = [KINDS.index(m.name.split(".")[0]) for m in mesh.materials]
    uv = np.array([corner.uv for corner in mesh.uv_layers["atlas"].data])
    part = packed(jacket, uv, [kinds[face.material_index] for face in mesh.polygons], [True] * len(mesh.polygons))
    normals = part["normals"]
    lapel = (part["kind"] == KINDS.index("lining")) & (part["positions"][:, 2] > 0.02) & (normals[:, 2] > 0.15)
    mean = normals[lapel].mean(0)
    mean /= np.linalg.norm(mean)
    normals[lapel] = 0.04 * normals[lapel] + 0.96 * mean
    part["normals"] = normals / np.linalg.norm(normals, axis=1, keepdims=True)
    return part


def packed_top(made, slots):
    """The top's arrays; its uv is the view from the front on the left half of the picture, from behind on the right."""
    mesh = made.data
    place = places(mesh)[[corner.vertex_index for corner in mesh.loops]]
    across, up = place[:, 0] + 0.125, place[:, 2] - 0.98
    across[corner_normals(mesh)[:, 1] > 0] += 0.25                  # the back
    uv = np.stack([across, up], 1) / 0.5
    keep = [face.material_index in slots for face in mesh.polygons]
    return packed(made, uv, [KINDS.index("top")] * len(mesh.polygons), keep)


def middles(mesh, faces):
    """The middle of each of the faces."""
    return [np.mean([mesh.vertices[v].co for v in face.vertices], 0) for face in faces]


def skin_gone(made, whole, top_slots):
    """The middles of the skin's faces the garment hides in every pose: those taken away here, and the waist under the top."""
    still_skin = [face for face in made.data.polygons if face.material_index not in top_slots]
    left = {tuple(np.round(middle, 5)) for middle in middles(made.data, still_skin)}
    skin = material_slots(whole, "_Body_")
    out = []
    for middle in middles(whole.data, [face for face in whole.data.polygons if face.material_index in skin]):
        waist = 1.050 < middle[2] < 1.26 and abs(middle[0]) < 0.135
        if waist or tuple(np.round(middle, 5)) not in left:
            out.append(middle)
    return np.array(out)


def main():
    args = arguments("Binds the student's jacket to her bones and checks it.", ("figure", "pieces", "out"))
    p = shape.pattern()
    skeleton, meshes, body = load_figure(args.figure)
    pieces = load_pieces(args.pieces)
    bind(p, skeleton, body, pieces)
    lay_out(p, pieces)
    jacket = join(pieces, skeleton.armature)

    whole = body.object.copy()                                      # the body before anything is taken from it
    whole.data = body.object.data.copy()
    whole.hide_render = True
    bpy.context.scene.collection.objects.link(whole)
    away, covered = under_the_sleeves(p, body)
    top_slots = make_top(p["top"], body, whole, away)

    if args.pictures:
        args.pictures.mkdir(parents=True, exist_ok=True)
        studio(800, 760)
        paint(meshes)
    check(skeleton, body, whole, jacket, away, covered, args.pictures)
    if args.pictures:
        close_ups(skeleton, args.pictures)

    skeleton.rest()
    arrays = {"gone": game(skin_gone(body.object, whole, top_slots))}
    for name, part in (("jacket", packed_jacket(jacket)), ("top", packed_top(body.object, top_slots))):
        arrays.update({name + "_" + key: value for key, value in part.items()})
        print("jacket_fit: %s, %d points, %d triangles" % (name, len(part["positions"]), len(part["triangles"])))
    pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    np.savez(args.out, **arrays)
    print("jacket_fit: wrote %s, %d faces of skin taken away" % (args.out, len(arrays["gone"])))


if __name__ == "__main__":
    main()
