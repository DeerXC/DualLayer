"""clips.py - the maths of a cooked figure's pose, and the clip file the game reads (.dla, src/render/SkinClip.h).

Used by rig.py and keyed.py. Turns are 3 x 3 matrices for row vectors, as in the game; model space is the figure's own:
+X to its right, +Y up, +Z ahead. A joint's global turn is G = turn localBind G(parent)."""
import pathlib
import struct
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import cook  # noqa: E402

MAGIC, VERSION = b"DLCL", 3
NAME_BYTES = 32


class ClipError(Exception):
    """A clip file that cannot be read or written."""


def quaternion_of(rows):
    """The unit quaternion (x, y, z, w) of a rotation for row vectors, as DirectXMath: XMMatrixRotationQuaternion(q)
    gives `rows` back. That matrix is the transpose of the usual column-vector one, so q is read from rows^T."""
    m = rows.T
    t = np.trace(m)
    if t > 0:
        s = 2.0 * np.sqrt(t + 1.0)
        q = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, 0.25 * s]
    else:
        i = int(np.argmax(np.diag(m)))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = 2.0 * np.sqrt(1.0 + m[i, i] - m[j, j] - m[k, k])
        q = [0.0, 0.0, 0.0, (m[k, j] - m[j, k]) / s]
        q[i], q[j], q[k] = 0.25 * s, (m[j, i] + m[i, j]) / s, (m[k, i] + m[i, k]) / s
    q = np.array(q)
    return q / np.linalg.norm(q)


def turn_about(axis, degrees):
    """The rotation for row vectors round a unit axis by `degrees` (as XMMatrixRotationAxis: the first axis of the
    ordered pair turns toward the second, x toward y round z)."""
    half = np.radians(degrees) / 2.0
    return rows_of(np.append(np.array(axis, np.float64) * np.sin(half), np.cos(half)))


def rows_of(q):
    """The rotation for row vectors of a unit quaternion (x, y, z, w), as XMMatrixRotationQuaternion."""
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w)],
                     [2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)],
                     [2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)]])


def hips_place_turn(joints, hips, rise):
    """The place row of the hips' turn that lifts the hips by `rise` in model space: the turn is in the hips' own
    axes, so the model's up is said in them by the turning rows of the hips' inverse bind (as TurnInModelSpace)."""
    return np.array([0.0, rise, 0.0]) @ joints[hips]["inverse"][:3, :3]


def model_globals(joints, frame_turns, rise):
    """Every joint's 4 x 3 matrix in model space for one frame (row vectors: global = turn * localBind *
    global(parent))."""
    hips = next((i for i, jt in enumerate(joints) if jt["name"] == "hips"), -1)
    globals_ = []
    for j, jt in enumerate(joints):
        turn = np.vstack([frame_turns[j], np.zeros(3)])
        if j == hips:
            turn[3] = hips_place_turn(joints, hips, rise)
        g = cook.compose(turn, jt["local"])
        globals_.append(g if jt["parent"] < 0 else cook.compose(g, globals_[jt["parent"]]))
    return globals_


def model_places(joints, frame_turns, rise):
    """Every joint's place in model space for one frame."""
    return np.array([g[3] for g in model_globals(joints, frame_turns, rise)])


def turn_from_to(a, b):
    """The rotation for row vectors that takes direction a to direction b the short way (a @ R points along b):
    Rodrigues' turn round a x b by the angle between them, transposed for row vectors."""
    a = np.asarray(a, np.float64) / np.linalg.norm(a)
    b = np.asarray(b, np.float64) / np.linalg.norm(b)
    axis = np.cross(a, b)
    s, c = np.linalg.norm(axis), float(np.dot(a, b))
    if s < 1e-12:
        return np.eye(3)
    k = axis / s
    cross = np.array([[0.0, -k[2], k[1]], [k[2], 0.0, -k[0]], [-k[1], k[0], 0.0]])
    return (np.eye(3) + s * cross + (1.0 - c) * cross @ cross).T


def turn_of_frames(a, across_a, b, across_b):
    """The rotation for row vectors that takes direction a to b and the side of a that across_a is on to that of b. Unlike
    the short way it leaves no twist to chance: past half a turn the short way swaps the front of a limb with its back."""
    def frame(along, across):
        along = np.asarray(along, np.float64) / np.linalg.norm(along)
        across = across - np.dot(across, along) * along
        across = across / np.linalg.norm(across)
        return np.array([along, across, np.cross(along, across)])
    return frame(a, across_a).T @ frame(b, across_b)


def two_bone_knee(hip, knee, ankle, target, bend=None):
    """The knee of the chain hip - knee - ankle moved so the ankle reaches `target` (as near as the bones reach, on
    the line toward it): the law of cosines at the hip, the knee on the side of the line it was bent to, or toward
    `bend` where it is given."""
    thigh, shin = np.linalg.norm(knee - hip), np.linalg.norm(ankle - knee)
    line = target - hip
    reach = float(np.clip(np.linalg.norm(line), abs(thigh - shin) + 1e-6, thigh + shin - 1e-6))
    u = line / np.linalg.norm(line)
    toward = knee - hip if bend is None else np.asarray(bend, np.float64)
    side = toward - np.dot(toward, u) * u
    side = side / np.linalg.norm(side) if np.linalg.norm(side) > 1e-9 else np.array([0.0, 0.0, 1.0])
    cos_a = np.clip((thigh * thigh + reach * reach - shin * shin) / (2.0 * thigh * reach), -1.0, 1.0)
    return hip + thigh * (cos_a * u + np.sqrt(1.0 - cos_a * cos_a) * side)


def set_legs(joints, frame_turns, rise, targets, foot_turns=None, bends=None):
    """One frame's turns with each named leg solved (thigh and shin) so its ankle is at targets[side] (model space)
    under the hips at `rise`; the foot keeps its turn in the model, or takes foot_turns[side]; the knee bends to the
    side it was, or toward bends[side] (header, The crouch)."""
    index = {jt["name"]: i for i, jt in enumerate(joints)}
    g = model_globals(joints, frame_turns, rise)
    local = [jt["local"][:3, :3] for jt in joints]
    if bends:
        at_rest = model_globals(joints, [np.eye(3)] * len(joints), 0.0)
        rest, places = [m[:3, :3] for m in at_rest], [m[3] for m in at_rest]
    out = list(frame_turns)
    for side, target in targets.items():
        u, low, foot = index[side + "UpperLeg"], index[side + "LowerLeg"], index[side + "Foot"]
        hip, knee, ankle = g[u][3], g[low][3], g[foot][3]
        target = np.asarray(target, np.float64)
        new_knee = two_bone_knee(hip, knee, ankle, target, bends.get(side) if bends else None)
        if bends and side in bends:         # the knee's hinge is across the way it bends to: thigh and shin turn with it
            hinge = np.cross(bends[side], target - hip)
            level = np.array([1.0, 0.0, 0.0])
            upper = rest[u] @ turn_of_frames(places[low] - places[u], level, new_knee - hip, hinge)
            lower = rest[low] @ turn_of_frames(places[foot] - places[low], level, target - new_knee, hinge)
        else:
            upper = g[u][:3, :3] @ turn_from_to(knee - hip, new_knee - hip)
            lower = g[low][:3, :3] @ turn_from_to(ankle - knee, target - new_knee)
        sole = foot_turns[side] if foot_turns and side in foot_turns else g[foot][:3, :3]
        out[u] = upper @ g[joints[u]["parent"]][:3, :3].T @ local[u].T     # turn = G * G(parent)^T * localBind^T
        out[low] = lower @ upper.T @ local[low].T
        out[foot] = sole @ lower.T @ local[foot].T
    return out


# ---- the file

def write_dla(clips, out):
    data = bytearray(struct.pack("<4s2I", MAGIC, VERSION, len(clips)))
    for name, c in clips:
        data += cook.fixed(name, NAME_BYTES)
        data += struct.pack("<2I3f", c["frames"], len(c["tracks"]), c["fps"], c["loop"], c["sync"])
        for t in c["tracks"]:
            data += cook.fixed(t, NAME_BYTES)
        for rise, side, ahead, yaw, q in zip(c["rise"], c["side"], c["travel"], c["heading"], c["quats"]):
            data += struct.pack("<4f", rise, side, ahead, yaw) + np.array(q, "<f4").tobytes()
    pathlib.Path(out).write_bytes(bytes(data))


def read_dla(path):
    """The file read back (for the tests): [(name, {frames, fps, loop, sync, tracks, rise, side, travel, heading,
    quats})]."""
    data = pathlib.Path(path).read_bytes()
    magic, version, count = struct.unpack_from("<4s2I", data, 0)
    if magic != MAGIC or version != VERSION:
        raise ClipError("%s is not a clip file of version %d" % (path, VERSION))
    at, clips = 12, []
    for _ in range(count):
        name = data[at:at + NAME_BYTES].split(b"\0")[0].decode()
        frames, tracks, fps, loop, sync = struct.unpack_from("<2I3f", data, at + NAME_BYTES)
        at += NAME_BYTES + 20
        names = [data[at + k * NAME_BYTES:at + (k + 1) * NAME_BYTES].split(b"\0")[0].decode() for k in range(tracks)]
        at += tracks * NAME_BYTES
        rise, side, ahead, yaws, quats = [], [], [], [], []
        for _ in range(frames):
            values = np.frombuffer(data, "<f4", 4 + 4 * tracks, at).astype(np.float64)
            rise.append(values[0])
            side.append(values[1])
            ahead.append(values[2])
            yaws.append(values[3])
            quats.append(values[4:].reshape(tracks, 4))
            at += 4 * (4 + 4 * tracks)
        clips.append((name, {"frames": frames, "fps": fps, "loop": loop, "sync": sync, "tracks": names,
                             "rise": rise, "side": side, "travel": ahead, "heading": yaws, "quats": quats}))
    if at != len(data):
        raise ClipError("%s: %d bytes left over" % (path, len(data) - at))
    return clips
