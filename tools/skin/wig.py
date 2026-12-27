"""wig.py - the hair of another VRoid file on a cooked figure, with its joints, springs and colliders (docs/DESIGN.md 6.7).

The hair is laid on by the skull: the top, the width and the middle in depth of the part of the body's skin that the head joint moves.
Its joints keep their names and hang on the joint of the figure that has the name of the one they hung on.
shorten() cuts the locks before the ears.
"""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

import cook
import dress
import features
import kin

TEMPLE = (0.045, 0.085)             # metres from the middle: from here to here the end of a lock goes over from the brow to the ear
BEHIND = -0.045                     # metres: a lock whose way lies behind this is not cut
JUMP = 0.02                         # metres from one step of the way to the next: more, and the piece is several locks grown together, with no one way
SHORTEST = 0.35                     # of its way: no lock is cut shorter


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


def pieces(cooked, part):
    """The vertices of each lock of a part: what hangs together, two points at one place being one."""
    corners = cooked["indices"][part["first"]:part["first"] + part["count"]]
    points, at = np.unique(np.round(cooked["positions"][corners], 5), axis=0, return_inverse=True)
    tri = at.reshape(-1, 3)
    ends = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]]])
    _, of = connected_components(coo_matrix((np.ones(len(ends)), ends.T), shape=(len(points),) * 2), directed=False)
    return [np.unique(corners[of[at.ravel()] == k]) for k in range(of.max() + 1)]


def shorten(cooked, brow, ear):
    """Cuts the locks before the ears, to end `brow` metres over the middle of the eyes and beside them `ear`; how many were cut.

    A lock is a band about a way from the root to the tip, and v of its picture runs along the way. The cut lock goes the first part of
    the same way and is as wide as before at each share of it, so it still ends in a point. The joints, the shares and the normals are
    those of the place it now lies at."""
    places, uvs, count = cooked["positions"], cooked["uvs"], 0
    eyes = places[kin.points(cooked, "EyeWhite")][:, 1].mean()
    for part in cooked["parts"]:
        name = cooked["materials"][part["material"]]["name"]
        if not is_hair(name) or "HairBack" in name:
            continue
        for own in pieces(cooked, part):
            here, along = places[own].astype(float), uvs[own, 1].astype(float)
            steps, ring = np.unique(np.round(along, 3), return_inverse=True)
            way = np.stack([np.bincount(ring, here[:, i]) for i in range(3)], 1) / np.bincount(ring)[:, None]
            aside = np.clip((np.abs(way[:, 0]) - TEMPLE[0]) / (TEMPLE[1] - TEMPLE[0]), 0, 1)
            under = (way[:, 1] < eyes + brow + (ear - brow) * aside) & (way[:, 2] > BEHIND)
            if len(steps) < 3 or not under.any() or np.linalg.norm(np.diff(way, axis=0), axis=1).max() > JUMP:
                continue
            root, tip = steps[0], steps[-1]
            kept = max((steps[under.argmax()] - root) / (tip - root), SHORTEST)
            now = root + (steps[ring] - root) * kept
            places[own] = np.stack([np.interp(now, steps, way[:, i]) for i in range(3)], 1) + here - way[ring]
            _, like = cKDTree(np.stack([along, 0.1 * uvs[own, 0]], 1)).query(np.stack([now, 0.1 * uvs[own, 0]], 1))
            for key in ("normals", "joint_ids", "weights"):
                cooked[key][own] = cooked[key][own[like]]
            count += 1
    return count


def lower(cooked, middle, temple):
    """Brings the line of the hair over the brow down: the hair turns ahead about the middle of the skull by `middle` degrees over the nose and
    by `temple` over the temples, and not at all at the back and under the eyes. Each point keeps its height over the skin."""
    places = cooked["positions"]
    hair = np.unique(dress.of_material(cooked, "HAIR"))
    skin = np.concatenate([skull(cooked), places[kin.points(cooked, "Face_00_SKIN")]]).astype(float)
    eyes = places[kin.points(cooked, "EyeWhite")][:, 1].mean()
    centre = np.array([0, eyes, top_of(skin)[2]])
    far = np.linalg.norm(skin - centre, axis=1)
    rays = cKDTree((skin - centre) / far[:, None])

    def ground(ray):
        off, near = rays.query(ray, k=6)
        share = 1 / (off + 0.01)
        return (far[near] * share).sum(1) / share.sum(1)

    p = places[hair].astype(float) - centre
    aside = features.smooth(np.abs(p[:, 0]) / TEMPLE[1])
    turn = np.radians(middle + (temple - middle) * aside) * features.smooth((p[:, 2] + 0.02) / 0.08) * features.smooth(p[:, 1] / 0.05)
    cos, sin = np.cos(turn), np.sin(turn)
    done = np.stack([p[:, 0], p[:, 1] * cos - p[:, 2] * sin, p[:, 2] * cos + p[:, 1] * sin], 1)
    long, now = np.linalg.norm(p, axis=1), np.linalg.norm(done, axis=1)
    height = long - ground(p / long[:, None])
    ray = done / now[:, None]
    places[hair] = centre + ray * np.where(turn > 0, ground(ray) + height, now)[:, None]


def round_light(cooked, share):
    """Turns the normals of the hair by `share` toward those of one round head, so that the light runs over it as one band: each lock has
    normals of its own, and on short hair the band broke into a block on every lock. Under the eyes the head goes on as a pillar."""
    hair = np.unique(dress.of_material(cooked, "HAIR"))
    eyes = cooked["positions"][kin.points(cooked, "EyeWhite")][:, 1].mean()
    out = cooked["positions"][hair].astype(float) - (0, eyes, top_of(skull(cooked))[2])
    out[:, 1] = np.maximum(out[:, 1], 0)
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-6)
    turned = cooked["normals"][hair] * (1 - share) + out * share
    cooked["normals"][hair] = turned / np.maximum(np.linalg.norm(turned, axis=1, keepdims=True), 1e-6)
