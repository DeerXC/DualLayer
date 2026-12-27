"""build.py - another build for a cooked figure: taller, thicker, a child's (docs/DESIGN.md 6.7).

Every joint has a size of its own along its length and another across it. A vertex goes with its joints by its weights, as it does in a
motion, so the clothes follow the body; the way from joint to joint is stretched by the size of the parent. A figure made smaller as a
whole is a small adult: a child has a large head, short legs and a narrow chest, and each of these is a number here.
"""
import dataclasses

import numpy as np

import cook

FINGERS = ("Hand", "Thumb", "Index", "Middle", "Ring", "Little")
CHEST = 0.70                        # `flat` ends at this share of the way from the chest to the neck: the collar stays as it was cut


@dataclasses.dataclass
class Build:
    """[build] of a look. Sizes are factors of the file's own."""
    height: float                   # metres, with the hair
    head: float = 1.0
    hips: float = None              # the height of the hip joint as a share of the whole
    shoulder: float = None          # from the middle to the shoulder joint, as a share of the height
    torso: tuple = (1.0, 1.0)       # width and depth
    arm: float = 1.0                # lengths, and how thick
    arm_thick: float = 1.0
    leg_thick: float = 1.0
    hand: float = 1.0
    foot: float = 1.0
    neck: float = 1.0
    belly: float = 0.0
    flat: bool = False              # a straight front from the sash to the collar


def limb_of(joints, i):
    """The limb a joint belongs to; a joint of a spring goes with what it hangs on."""
    while i >= 0 and joints[i]["name"].startswith("J_Sec"):
        i = joints[i]["parent"]
    name = joints[i]["name"] if i >= 0 else ""
    if any(f in name for f in FINGERS):
        return "hand"
    if name in ("head", "leftEye", "rightEye", "jaw"):
        return "head"
    if name == "neck":
        return "neck"
    for limb, parts in (("arm", ("LowerArm", "UpperArm")), ("shoulder", ("Shoulder",)), ("foot", ("Foot", "Toes")), ("leg", ("Leg",))):
        if any(p in name for p in parts):
            return limb
    return "torso"


def sizes(b, at, named, top):
    """The size of each limb along x, y, z in the pose of the file (arms out to the sides), and the height of the hips."""
    height_of = {name: at[k][1] for name, k in named.items()}
    hips = (b.hips or height_of["hips"] / top) * b.height
    ankle, thigh = height_of["leftFoot"], height_of["leftUpperLeg"]
    leg = (hips - ankle * b.foot - (height_of["hips"] - thigh)) / (thigh - ankle)
    over, neck = (top - height_of["head"]) * b.head, (height_of["head"] - height_of["neck"]) * b.neck
    spine = (b.height - over - neck - hips) / (height_of["neck"] - height_of["hips"])
    out = abs(at[named["leftUpperArm"]][0])
    shoulder = (b.shoulder * b.height if b.shoulder else out) / out
    wide, deep = b.torso
    return {"head": (b.head,) * 3, "neck": ((b.head + wide) / 2, b.neck, (b.head + deep) / 2), "torso": (wide, spine, deep),
            "shoulder": (shoulder, spine, deep), "arm": (b.arm, b.arm_thick, b.arm_thick), "hand": (b.hand,) * 3,
            "leg": (b.leg_thick, leg, b.leg_thick), "foot": (b.foot,) * 3}, hips


def new_places(joints, at, size, limbs, table, hips):
    """Where the joints lie in the new build."""
    new = np.zeros_like(at)
    for i, joint in enumerate(joints):
        parent, name, own = joint["parent"], joint["name"], not joint["name"].startswith("J_Sec")
        if parent < 0:
            new[i] = at[i]
        elif name == "hips":
            new[i] = [at[i][0], hips, at[i][2] * table["torso"][2]]
        else:
            by = size[parent]
            if own and "UpperLeg" in name:
                by = np.array([table["torso"][0], 1, table["torso"][2]])
            if "Shoulder" in name:
                by = np.array(table["shoulder"])
            new[i] = new[parent] + (at[i] - at[parent]) * by
    return new


def reform(cooked, b):
    """Gives `cooked` the build `b` (a Build)."""
    joints = cooked["joints"]
    whole = np.array(cook.bind_globals(joints))
    at, turn = whole[:, 3], whole[:, :3]
    named = {j["name"]: i for i, j in enumerate(joints)}
    limbs = np.array([limb_of(joints, i) for i in range(len(joints))])
    table, hips = sizes(b, at, named, cooked["positions"][:, 1].max())
    size = np.array([table[limb] for limb in limbs], float)
    new = new_places(joints, at, size, limbs, table, hips)

    ids, weights, old = cooked["joint_ids"], cooked["weights"] / 255.0, cooked["positions"].astype(float)
    place, normal = np.zeros_like(old), np.zeros_like(old)
    for k in range(4):
        j = ids[:, k]
        place += weights[:, k, None] * ((old - at[j]) * size[j] + new[j])
        normal += weights[:, k, None] * cooked["normals"] / size[j]
    mainly = limbs[ids[np.arange(len(old)), cooked["weights"].argmax(1)]]
    if b.belly:
        add_belly(place, mainly, new[named["hips"]][1], new[named["upperChest"]][1], b.belly)
    if b.flat:
        flatten(place, mainly, new[named["chest"]][1], new[named["neck"]][1], abs(new[named["leftUpperArm"]][0]))
        cooked["springs"] = [s for s in cooked["springs"] if s["name"] != "Bust"]
    cooked["positions"][:] = place
    cooked["normals"][:] = normal / np.linalg.norm(normal, axis=1, keepdims=True)
    cooked["tangents"] = cook.tangents(cooked["positions"], cooked["normals"], cooked["uvs"], cooked["indices"])
    bind_again(cooked, turn, new)
    resize_springs(cooked, turn, size)
    for e in cooked["expressions"]:
        e["moves"] = [(v, [float(x * b.head) for x in d]) for v, d in e["moves"]]
    cooked["face_joint"], cooked["face_centre"] = cook.face_sphere(cooked)


def add_belly(place, mainly, low, high, much):
    level = np.exp(-((place[:, 1] - low - 0.45 * (high - low)) / (0.55 * (high - low))) ** 2) * np.isin(mainly, ["torso", "leg"])
    z = place[:, 2]
    place[:, 2] += much * level * np.where(z > 0, z * 4, z * 0.6)
    place[:, 0] += place[:, 0] * much * 0.55 * level


def flatten(place, mainly, chest, neck, shoulder):
    """Every layer goes back by the same share at one height, so none comes through another."""
    top = chest + CHEST * (neck - chest)
    x, y, z = place.T
    mine = np.isin(mainly, ["torso", "shoulder", "neck"]) & (np.abs(x) < 1.15 * shoulder) & (z > 0)

    def front(on, level):
        return z[on & (np.abs(y - level) < 0.012)].max(initial=1e-3)

    first, last = front(mine, chest), front(mine, top)
    limit = first + (last - first) * np.clip((y - chest) / (top - chest), 0, 1) ** 1.3
    on = mine & (y > chest) & (y < top)
    levels = np.linspace(chest, top, 24)
    reach = np.interp(y, levels, [front(on, level) for level in levels])
    place[on, 2] *= np.minimum(1, limit[on] / reach[on])


def matrix(turn, at):
    m = np.eye(4)
    m[:3, :3], m[3, :3] = turn, at
    return m


def bind_again(cooked, turn, new):
    for i, joint in enumerate(cooked["joints"]):
        parent = joint["parent"]
        up = np.linalg.inv(matrix(turn[parent], new[parent])) if parent >= 0 else np.eye(4)
        joint["local"] = (matrix(turn[i], new[i]) @ up)[:, :3]
        joint["inverse"] = np.linalg.inv(matrix(turn[i], new[i]))[:, :3]


def resize_springs(cooked, turn, size):
    def sized(v, i):                                                # the sizes are along the axes of the figure, v along the joint's
        return [float(x) for x in (np.asarray(v) @ turn[i] * size[i]) @ np.linalg.inv(turn[i])]
    for s in cooked["springs"]:
        for link in s["joints"]:
            i = link["joint"]
            link["tail"] = sized(link["tail"], i)
            for key in ("hit_radius", "stiffness", "gravity_power"):
                link[key] *= float(size[i].mean())
    for ball in cooked["colliders"]:
        i = ball["joint"]
        ball["offset"], ball["tail"] = sized(ball["offset"], i), sized(ball["tail"], i)
        ball["radius"] *= float((size[i][0] + size[i][2]) / 2)
