"""kin.py - a face of its own out of faces that exist (the look's [kin]; docs/DESIGN.md 6.7).

Every face of VRoid is one mesh with its points moved, so two faces are mixed point by point: a point goes a share of its way
from its own place toward the same point of another face. A share under 0 goes away from the other, which makes the difference
stronger. The faces are laid over each other first, the middle of the eyes on the middle of the eyes and as large. Toward the
seam with the body, which runs down the neck and up behind the jaw, the way fades to nothing, so no hole opens there.
The irises, the lids and the brows have other points in every file: they go with the points of the skin round them, and so
does the hair.
"""
import numpy as np

SAME = ("FaceMouth", "Face_00_SKIN", "EyeWhite")    # parts of the names of the materials whose points are VRoid's own in every file
FADE = 0.035                        # metres from the seam in which the way fades in
SEAM = 0.0005                       # metres: a point of the body this near to the face is on the seam
ROUND = 0.012                       # metres: how far the skin's way is averaged for what lies on it


def points(cooked, name):
    """The vertices of the material *name*, in the order of the file."""
    for p in cooked["parts"]:
        if name in cooked["materials"][p["material"]]["name"]:
            taken = cooked["indices"][p["first"]:p["first"] + p["count"]]
            return np.arange(taken.min(), taken.max() + 1)
    raise ValueError("kin: no material is named *%s*" % name)


def laid(cooked, other):
    """The points SAME of `cooked` (their numbers) and where those of `other` lie when its face is laid over this one."""
    mine = np.concatenate([points(cooked, name) for name in SAME])
    theirs = np.concatenate([points(other, name) for name in SAME])
    if len(mine) != len(theirs):
        raise ValueError("kin: the two faces are not of one mesh (%d and %d points)" % (len(mine), len(theirs)))
    eyes, at = (c["positions"][points(c, "EyeWhite")].astype(float) for c in (cooked, other))
    middle, there = eyes.mean(0), at.mean(0)
    skins = [np.ptp(c["positions"][points(c, "Face_00_SKIN")][:, 1]) for c in (cooked, other)]
    return mine, (other["positions"][theirs].astype(float) - there) * skins[0] / skins[1] + middle


def ways(cooked, others):
    """How far each vertex SAME goes, for `others`: [(cooked, share), ...]. Their numbers, and the ways."""
    total = 0.0
    for other, share in others:
        mine, there = laid(cooked, other)
        total = total + share * (there - cooked["positions"][mine])
    here = cooked["positions"][mine].astype(float)
    body = cooked["positions"][points(cooked, "Body_00_SKIN")].astype(float)
    body = body[body[:, 1] > here[:, 1].min() - SEAM]               # no more than the neck is near
    off = np.sqrt(((here[:, None] - body[None]) ** 2).sum(2))
    seam = here[off.min(1) < SEAM]
    if not len(seam):
        raise ValueError("kin: the face does not meet the body")
    t = np.clip(np.sqrt(((here[:, None] - seam[None]) ** 2).sum(2)).min(1) / FADE, 0, 1)
    return mine, total * (t * t * (3 - 2 * t))[:, None]


def mix(cooked, others):
    """Moves the face of `cooked` toward those of `others`, and with it all that hangs on the head."""
    mine, way = ways(cooked, others)
    head = [k for k, j in enumerate(cooked["joints"]) if j["name"] == "head"]
    on_head = np.zeros(len(cooked["positions"]), bool)
    for p in cooked["parts"]:
        name = cooked["materials"][p["material"]]["name"]
        if "Hair" in name or "HAIR" in name or "_EYE" in name or "_FACE" in name or "Glasses" in name:
            on_head[cooked["indices"][p["first"]:p["first"] + p["count"]]] = True
    if not head:
        raise ValueError("kin: the figure has no head joint")
    on_head[mine] = False
    rest = np.nonzero(on_head)[0]
    here = cooked["positions"][mine].astype(float)
    moved = np.zeros((len(rest), 3))
    for k in range(0, len(rest), 512):
        off = ((cooked["positions"][rest[k:k + 512], None].astype(float) - here[None]) ** 2).sum(2)
        near = np.exp(-(off - off.min(1, keepdims=True)) / (2 * ROUND ** 2))
        moved[k:k + 512] = near @ way / near.sum(1, keepdims=True)
    cooked["positions"][mine] += way.astype(cooked["positions"].dtype)
    cooked["positions"][rest] += moved.astype(cooked["positions"].dtype)
    print("kin: the face moved by %.1f mm at most, %.1f mm on average" % (
        1000 * np.linalg.norm(way, axis=1).max(), 1000 * np.linalg.norm(way, axis=1).mean()))
