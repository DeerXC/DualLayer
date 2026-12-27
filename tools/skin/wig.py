"""wig.py - the hair of another VRoid file on a cooked figure, with its joints, springs and colliders (docs/DESIGN.md 6.7).

The hair is laid on by the skull: the top, the width and the middle in depth of the part of the body's skin that the head joint moves.
Its joints keep their names and hang on the joint of the figure that has the name of the one they hung on.
"""
import numpy as np

import cook
import dress


def is_hair(name):
    return "HAIR" in name


def skull(cooked):
    """The points of the body's skin that go with the head alone."""
    body = np.unique(dress.of_material(cooked, "Body_00_SKIN"))
    head = dress.number(cooked)["head"]
    share = np.where(cooked["joint_ids"][body] == head, cooked["weights"][body], 0).sum(1)
    return cooked["positions"][body[share > 250]]


def shave(cooked):
    """Takes the hair off, and the joints and springs that were only the hair's."""
    kept = np.ones(len(cooked["indices"]) // 3, bool)
    for p in cooked["parts"]:
        if is_hair(cooked["materials"][p["material"]]["name"]):
            kept[p["first"] // 3:(p["first"] + p["count"]) // 3] = False
    dress.keep_only(cooked, kept)
    cooked["springs"] = [s for s in cooked["springs"] if s["name"] != "Hair"]
    new, joints = {}, []
    for k, joint in enumerate(cooked["joints"]):
        if "Hair" not in joint["name"]:
            new[k] = len(joints)
            joints.append(joint)
    for joint in joints:
        joint["parent"] = new.get(joint["parent"], -1)
    cooked["joints"] = joints
    table = np.array([new.get(k, 0) for k in range(max(new) + 1)])
    cooked["joint_ids"] = table[np.minimum(cooked["joint_ids"], len(table) - 1)].astype(np.uint8)
    for s in cooked["springs"]:
        s["centre"] = new.get(s["centre"], -1)
        for link in s["joints"]:
            link["joint"] = new[link["joint"]]
    for ball in cooked["colliders"]:
        ball["joint"] = new[ball["joint"]]
    cooked["face_joint"] = new[cooked["face_joint"]]


def top_of(points):
    return np.array([0, points[:, 1].max(), (points[:, 2].max() + points[:, 2].min()) / 2])


def wear(cooked, images, other, pictures):
    """Puts the hair of `other` in place of the figure's own."""
    shave(cooked)
    mine, theirs = skull(cooked), skull(other)
    size = np.ptp(mine[:, 0]) / np.ptp(theirs[:, 0])
    here, there = top_of(mine), top_of(theirs)

    def placed(p):
        return (p - there) * size + here

    slot = add_joints(cooked, other, placed)
    add_locks(cooked, images, other, pictures, placed, slot)
    add_springs(cooked, other, size, slot)


def add_joints(cooked, other, placed):
    """The joints of the hair; the number each joint of `other` has on the figure."""
    theirs, mine, named, slot = cook.bind_globals(other["joints"]), cook.bind_globals(cooked["joints"]), dress.number(cooked), {}
    for n, joint in enumerate(other["joints"]):
        if "Hair" not in joint["name"]:
            while joint["name"] not in named:                       # one the figure has not: its nearest parent
                joint = other["joints"][joint["parent"]]
            slot[n] = named[joint["name"]]
            continue
        parent = slot[joint["parent"]]
        at = np.vstack([np.eye(3), placed(theirs[n][3])])
        back = np.vstack([np.eye(3), -at[3]])
        slot[n] = len(cooked["joints"])
        mine.append(at)
        cooked["joints"].append({"parent": parent, "name": joint["name"], "inverse": back,
                                 "local": cook.compose(at, np.vstack([np.eye(3), -mine[parent][3]]))})
    return slot


def add_locks(cooked, images, other, pictures, placed, slot):
    taken = {}

    def picture(n):
        if n >= 0 and n not in taken:
            images.append(pictures[n])
            taken[n] = len(images) - 1
        return taken.get(n, -1)

    table = np.array([slot[n] for n in range(len(other["joints"]))])
    for p in other["parts"]:
        material = other["materials"][p["material"]]
        if not is_hair(material["name"]):
            continue
        own, tri = np.unique(other["indices"][p["first"]:p["first"] + p["count"]], return_inverse=True)
        weights = np.zeros((len(own), len(cooked["joints"])))
        for q in range(4):
            np.add.at(weights, (np.arange(len(own)), table[other["joint_ids"][own, q]]), other["weights"][own, q] / 255)
        toon = {key: picture(v) if key.endswith("_image") else v for key, v in material["toon"].items()}
        cooked["materials"].append({**material, "image": picture(material["image"]), "toon": toon})
        dress.append(cooked, len(cooked["materials"]) - 1, placed(other["positions"][own]), other["normals"][own], other["uvs"][own],
                     weights, tri.reshape(-1, 3))


def add_springs(cooked, other, size, slot):
    balls = {}
    for s in other["springs"]:
        if s["name"] != "Hair":
            continue
        for q in s["colliders"]:
            if q in balls:
                continue
            ball = other["colliders"][q]
            by = size if other["joints"][ball["joint"]]["name"] == "head" else 1
            balls[q] = len(cooked["colliders"])
            cooked["colliders"].append({**ball, "joint": slot[ball["joint"]], "radius": ball["radius"] * by,
                                        "offset": [v * by for v in ball["offset"]], "tail": [v * by for v in ball["tail"]]})
        links = [{**r, "joint": slot[r["joint"]], "tail": [v * size for v in r["tail"]],
                  **{key: r[key] * size for key in ("hit_radius", "stiffness", "gravity_power")}} for r in s["joints"]]
        cooked["springs"].append({**s, "centre": slot.get(s["centre"], -1), "colliders": [balls[q] for q in s["colliders"]], "joints": links})
