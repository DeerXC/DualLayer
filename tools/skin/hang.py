"""hang.py - the lower part of a garment, or of a bob, swings free of the body (cook.py, [[hang]] of the look; docs/DESIGN.md 6.7).

A garment follows the joints of the trunk, so its hem is as still as they are. Here a ring of joints is laid round it at the
height `top`, each with a spring of one bone down to the hem. A point of the cloth goes over to the two bones nearest to it round
the figure: not at all at `top`, wholly `over` metres below it, so there is no line where the swing begins.

The body under it. Each bone has a ball inside the figure that reaches out to what is worn below the garment at the hem: the cloth
may swing in as far as there is room, and out as far as the game lets it (config [motion] hem_swing).
The hair. VRoid's locks behind the head turn only in their last 4 to 7 cm, so their ends went 1.5 cm at the most, 5 pixels in play. The
same ring at the height of the ears takes the locks behind `behind` degrees in place of those joints; the fringe and the locks before the
ears keep VRoid's. A chain that bears nothing any more is taken out.

The strap of the camera lies on the cloth and holds it: near the strap the cloth stays with the body.

Rejected: a cloth simulation of the mesh. A short jacket of stiff cloth swings as one bell with a late edge, which a ring of bones
gives for a hundredth of the time, and the shape that was cut stays."""
import dataclasses

import numpy as np

import cast
from loose import dense, quantized


@dataclasses.dataclass
class Hang:
    name: str                       # of the springs (render/SpringBones.h) and, numbered, of the joints
    cloth: str                      # part of the material's name
    under: tuple                    # parts of the names of what it may not enter
    top: float                      # metres over the ground
    count: int = 12                 # bones round the figure
    over: float = 0.06              # metres
    behind: float = 0.0             # degrees from ahead: nothing before it swings by the ring
    fade: float = 20.0              # degrees over which it begins
    held_by: str = "Camera"         # the material that holds the cloth down; "": none
    held: tuple = (0.02, 0.08)      # metres from it: held, free
    stiffness: float = 0.37
    drag: float = 0.13
    ball: float = 0.30              # metres, far more than the body: it stops its own bone only, and an end slides off a small one into the neck
    inward: float = 1.0             # metres it may swing in at the most, where the body leaves more room
    hit: float = 0.006


def round_figure(p, axis):
    """The angle of each point round the figure's upright, 0 ahead, and its way out."""
    x, z = p[:, 0] - axis[0], p[:, 2] - axis[1]
    return np.arctan2(x, z), np.hypot(x, z)


def apart(a, b):
    return np.abs((a - b + np.pi) % (2 * np.pi) - np.pi)


def rows_of(cooked, name):
    return np.unique(cast.triangles(cooked, name)[0])


def hold(cooked, cut, places):
    """0 .. 1: how free each point is of what lies on the cloth."""
    if not cut.held_by or not any(cut.held_by in m["name"] for m in cooked["materials"]):
        return np.ones(len(places))
    from scipy.spatial import cKDTree
    on = rows_of(cooked, cut.held_by)
    own = [k for k, j in enumerate(cooked["joints"]) if j["name"] == "camera"]
    lies = on[~(np.isin(cooked["joint_ids"][on, 0], own) & (cooked["weights"][on, 0] == 255))]                    # the strap, not the body that hangs from it
    away = cKDTree(cooked["positions"][lies]).query(places)[0]
    return cast.smooth(cut.held[0], cut.held[1], away)


def add(cooked, cuts):
    """Hangs the garments of the tables `cuts`; returns the lines to print."""
    return [ring(cooked, cut) for cut in cuts]


def idle(cooked):
    """Takes out the springs none of whose joints moves a point."""
    bears = np.zeros(len(cooked["joints"]), bool)
    bears[np.unique(cooked["joint_ids"][cooked["weights"] > 0])] = True
    cooked["springs"] = [s for s in cooked["springs"] if any(bears[j["joint"]] for j in s["joints"])]


def ring(cooked, cut):
    import cook
    rows = rows_of(cooked, cut.cloth)
    rows = rows[cooked["positions"][rows, 1] < cut.top]
    places = cooked["positions"][rows].astype(float)
    if len(rows) == 0:
        raise ValueError("[[hang]] %s: no cloth under %.2f m" % (cut.name, cut.top))
    axis = (places[:, [0, 2]].max(0) + places[:, [0, 2]].min(0)) / 2
    angle, out = round_figure(places, axis)
    under = np.concatenate([rows_of(cooked, name) for name in cut.under])
    worn = cooked["positions"][under].astype(float)
    worn_angle, worn_out = round_figure(worn, axis)
    rest = cook.bind_globals(cooked["joints"])
    stands = 2 * np.pi * np.arange(cut.count) / cut.count
    old = len(cooked["joints"])
    gaps = []
    for k, at in enumerate(stands):
        near = apart(angle, at) < np.pi / cut.count
        if near.sum() < 8:
            near = np.isin(np.arange(len(rows)), np.argsort(apart(angle, at))[:40])       # the open front: the nearest edge
        low = places[near, 1].min()
        hem = near & (places[:, 1] < low + 0.012)
        begin = near & (places[:, 1] > cut.top - 0.012)
        way = np.array((np.sin(at), 0.0, np.cos(at)))
        point = lambda mine, y: np.array((axis[0], y, axis[1])) + way * np.quantile(out[mine if mine.any() else near], 0.8)
        head, tail = point(begin, cut.top), point(hem, low)
        below = (apart(worn_angle, at) < 0.30) & (np.abs(worn[:, 1] - low) < 0.03)
        inner = min(worn_out[below].max() if below.any() else 0.0, np.hypot(*(tail - (axis[0], 0, axis[1]))[[0, 2]]) - cut.hit)
        inner = max(inner, np.hypot(*(tail - (axis[0], 0, axis[1]))[[0, 2]]) - cut.hit - cut.inward)
        gaps.append(np.hypot(*(tail - (axis[0], 0, axis[1]))[[0, 2]]) - inner - cut.hit)
        bearer = int(dense(cooked, rows[near][:, None].repeat(3, 1), np.full((near.sum(), 3), 1 / 3)).sum(0).argmax())
        world = np.eye(4)
        world[3, :3] = head
        parent = np.eye(4)
        parent[:, :3] = rest[bearer][:, :3]
        cooked["joints"].append({"parent": bearer, "name": "%s%d" % (cut.name, k),
                                 "local": (world @ np.linalg.inv(parent))[:, :3], "inverse": np.linalg.inv(world)[:, :3]})
        middle = np.array((axis[0], tail[1], axis[1])) + way * (inner - cut.ball)
        offset = (middle - rest[bearer][3, :3]) @ np.linalg.inv(rest[bearer][:3, :3])
        cooked["colliders"].append({"joint": bearer, "shape": cook.SPHERE, "offset": [float(x) for x in offset],
                                    "tail": [0.0, 0.0, 0.0], "radius": float(cut.ball)})
        cooked["springs"].append({"name": cut.name, "centre": 0, "colliders": [len(cooked["colliders"]) - 1], "joints": [
            {"joint": old + k, "tail": [float(x) for x in tail - head], "hit_radius": cut.hit, "stiffness": cut.stiffness,
             "gravity_power": 0.0, "gravity_dir": [0.0, -1.0, 0.0], "drag": cut.drag}]})
    share = cast.smooth(0.0, cut.over, cut.top - places[:, 1]) * hold(cooked, cut, places)
    if cut.behind > 0:
        share *= cast.smooth(cut.behind, cut.behind + cut.fade, np.degrees(np.abs(angle)))
    base = dense(cooked, rows[:, None].repeat(3, 1), np.full((len(rows), 3), 1 / 3))
    turn = (angle % (2 * np.pi)) / (2 * np.pi) * cut.count
    first = np.floor(turn).astype(int)
    part = cast.smooth(0.0, 1.0, turn - first)
    weights = base * (1 - share[:, None])
    count = np.arange(len(rows))
    np.add.at(weights, (count, old + first % cut.count), share * (1 - part))
    np.add.at(weights, (count, old + (first + 1) % cut.count), share * part)
    ids, taken = quantized(weights)
    cooked["joint_ids"][rows], cooked["weights"][rows] = ids, taken
    idle(cooked)
    return "hang: %s, %d bones, %d points, room to the body %.1f to %.1f cm" % (
        cut.name, cut.count, len(rows), 100 * min(gaps), 100 * max(gaps))
