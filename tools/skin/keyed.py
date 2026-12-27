"""keyed.py - the figure's motion from hand-set key poses: data/motion/<character>.toml to the clips the game plays.

    python tools/skin/keyed.py build/skin/player.dls data/motion/player.toml build/skin/player.dla

Nothing here is captured: the file holds the poses that tell a motion apart (a foot landing, the weight coming down, a
leg passing, the push) as controls of the rig (rig.py) at their times, and curves run between them, as a hand-drawn
motion is made of keys and in-betweens. The kinds:

[loop.NAME]  a standing loop: every control a closed curve through its keys (phase 0 .. 1, value). The feet stand.

[pose.NAME]  one pose, only for moves to enter from or leave to (it is not cooked): control = value.

[gait.NAME]  a walk or run of `speed` m/s with `seconds` a loop, phase 0 the left foot's strike.
        body     the pelvis, back and head over the whole loop.
        limb     one arm and one foot, by the phase of its OWN stride: the left side reads it at p, the right at
                 p + 1/2. `right` replaces keys of the right side, so the two sides need not be mirror images.
        the foot stands for the share `duty`: from `contact` metres ahead it goes back under the body at exactly
                 `speed`, so it is still on the ground by construction; then `swing` keys (phase, ahead, up) carry it
                 round, leaving and landing with the ground's speed.
        On a stair the gait is keyed on the ramp under the noses: `grade` metres up a metre ahead (below 0 going down). The
        feet's heights and hip_y are then over that ramp, and the game moves each foot by what its tread differs from it.

[move.NAME]  a change between two of them: a start, a stop, a turn, a landing. `enter` and `leave` name a loop or a gait
        and its phase: the pose AND its speed there are the first and last key of every control, so a move joins what
        comes before and after it without a corner, whatever is changed in either. Only the controls the move is about
        need keys of their own (seconds, value).
        body     how the game moves the body meanwhile (`path`): "brake" from `speed` to 0 in `brake` seconds,
                 "launch" to `share` of `speed` at `accel` and on to it at `drive` (Player::Steer), "back" the two in turn with
                 `hold` seconds between them, "step" over `metres` between the two seconds of `over`, "still". Cooked as the clip's travel, by which the game finds the frame.
        drop     m/s the body still comes down with at the start of a landing, as much of its fall as the knees are to take
        feet     keys in the WORLD of the move's start (seconds, across, ahead, up, pitch, yaw): two keys at one place
                 are a foot that stands there, however the body moves and turns over it (`turn`: keys of its heading).

`like = NAME` in a loop or a move takes over whatever it does not say itself (its keys control by control) from that one of
this file, or of the file named by `from`; so other clothes can hold the hands elsewhere in a motion that stays the same.

A loop and a gait are cooked as keyed; of a move are cooked the poses nearest its keys that a body with weight can go through (dynamics.py).

A leg on the ground is solved from its foot. One in the air is not left to that alone: with the foot close under the hip a
few centimetres of the foot's path are half a turn of the thigh, and the knee snaps. The turns of its joints are the
smoothest that stay near the solved ones (settled), and exactly those while the foot stands.

`from = FILE` at the top: moves may also enter from and leave to the loops of that file beside this one, which are not
cooked again.

A name ending in _l has a twin _r made by mirroring the poses (rig.mirrored): one stop is keyed, both feet have one."""
import argparse
import pathlib
import sys
import tomllib

import numpy as np

import clips
import cook
import dynamics
import rig as rig_module

FPS = 60
LEG = ("UpperLeg", "LowerLeg", "Foot", "Toes")
SETTLE = 40.0               # how much a leg in the air is smoothed: a swing of 2 pi SETTLE^(1/4) frames is halved
SETTLE_LOW = 0.10           # metres: under this a foot in the air is held to its keys more and more, down to the ground
SETTLE_LOW_HOLD = 200.0     # by this much at the ground
STANDS_HOLD = 1.0e6         # and this much where it stands
STANDS_UNDER = 0.05         # metres a second: a foot slower than this stands
HELD = 2                    # frames of them that a move is solved with (dynamics.py)
GHOSTS = 6                  # frames of the motion before and after a move that its legs are joined to
HIPS_SPAN = 3               # frames before and after one that the pull of a stretched leg on the hips is spread over
STEP = 1.0e-3               # the step of a numerical derivative (a phase, or seconds)


class KeyFileError(Exception):
    """A key file that cannot be cooked."""


def closed_curve(keys):
    """A closed curve with an even second derivative (the periodic cubic spline) through (phase, value) keys; one key
    is a constant, two are a cosine between them."""
    keys = sorted((k[0] % 1.0, k[1]) for k in keys)
    t = np.array([k[0] for k in keys], np.float64)
    v = np.array([k[1] for k in keys], np.float64)
    n = len(t)
    if n == 1:
        return lambda p: v[0]
    if np.any(np.diff(t) <= 0.0):
        raise KeyFileError("two keys of a closed curve at one phase: %s" % list(t))
    if n == 2:
        return lambda p: two_keys(t, v, p)
    h = np.diff(np.append(t, t[0] + 1.0))
    slope = np.diff(np.append(v, v[0])) / h
    a, b = np.zeros((n, n)), np.zeros(n)
    for i in range(n):
        a[i, i - 1] += h[i - 1]
        a[i, i] += 2.0 * (h[i - 1] + h[i])
        a[i, (i + 1) % n] += h[i]
        b[i] = 6.0 * (slope[i] - slope[i - 1])
    m = np.linalg.solve(a, b)                       # the second derivative at every key

    def at(p):
        p = (p - t[0]) % 1.0 + t[0]
        i = int(np.searchsorted(t, p, "right") - 1)
        j, u = (i + 1) % n, p - t[i]
        w = h[i] - u
        return ((m[i] * w ** 3 + m[j] * u ** 3) / (6.0 * h[i]) + (v[i] / h[i] - m[i] * h[i] / 6.0) * w +
                (v[j] / h[i] - m[j] * h[i] / 6.0) * u)
    return at


def two_keys(t, v, p):
    """There and back between two keys, each way half a cosine."""
    p = (p - t[0]) % 1.0
    there = t[1] - t[0]
    u = p / there if p < there else 1.0 - (p - there) / (1.0 - there)
    return v[0] + (v[1] - v[0]) * 0.5 * (1.0 - np.cos(np.pi * u))


def open_curve(t, v, first=None, last=None, still=()):
    """A curve through keys at rising times `t`, its slope at a key the slope between its neighbours (Catmull-Rom),
    `first` and `last` at the ends (None: toward the neighbour) and 0 at the keys `still`. Held outside."""
    t, v = np.asarray(t, np.float64), np.asarray(v, np.float64)
    if np.any(np.diff(t) <= 0.0):
        raise KeyFileError("the times of a move's keys must rise: %s" % list(t))
    d = np.zeros(len(t))
    d[1:-1] = (v[2:] - v[:-2]) / (t[2:] - t[:-2])
    d[0] = (v[1] - v[0]) / (t[1] - t[0]) if first is None else first
    d[-1] = (v[-1] - v[-2]) / (t[-1] - t[-2]) if last is None else last
    d[list(still)] = 0.0

    def at(x):
        x = float(np.clip(x, t[0], t[-1]))
        i = int(np.clip(np.searchsorted(t, x, "right") - 1, 0, len(t) - 2))
        h = t[i + 1] - t[i]
        u = (x - t[i]) / h
        return ((2 * u ** 3 - 3 * u ** 2 + 1) * v[i] + (u ** 3 - 2 * u ** 2 + u) * h * d[i] +
                (3 * u ** 2 - 2 * u ** 3) * v[i + 1] + (u ** 3 - u ** 2) * h * d[i + 1])
    return at


class Loop:
    """A standing loop: controls(phase)."""

    def __init__(self, data):
        self.seconds, self.speed = float(data["seconds"]), 0.0
        self.curves = {k: closed_curve(v) for k, v in data["keys"].items()}

    def controls(self, phase):
        return {k: float(c(phase)) for k, c in self.curves.items()}

    def stands(self, phase, foot):
        return True


def still_pose(values):
    """A loop that holds one pose."""
    return Loop({"seconds": 1.0, "keys": {k: [[0.0, v]] for k, v in values.items()}})


class Gait:
    """A walk or a run: controls(phase), phase 0 the left foot's strike."""

    def __init__(self, data):
        self.seconds, self.speed = round(float(data["seconds"]) * FPS) / FPS, float(data["speed"])   # whole frames
        self.metres = self.seconds * self.speed
        self.duty, self.contact = float(data["duty"]), float(data["contact"])
        self.grade = float(data.get("grade", 0.0))
        self.body = {k: closed_curve(v) for k, v in data["body"].items()}
        limb = data["limb"]
        self.limbs = {"l_": {k: closed_curve(v) for k, v in limb.items()},
                      "r_": {k: closed_curve(v) for k, v in {**limb, **data.get("right", {})}.items()}}
        swing = data["swing"]
        t = [self.duty] + [k[0] for k in swing] + [1.0]
        ground = -self.metres                        # the ground's speed under the body, metres a phase
        self.ahead = open_curve(t, [self.contact + ground * self.duty] + [k[1] for k in swing] + [self.contact],
                                ground, ground)
        self.up = open_curve(t, [0.0] + [k[2] for k in swing] + [0.0], data.get("lift", 0.5), data.get("land", -0.5))

    def controls(self, phase):
        out = {k: float(c(phase)) for k, c in self.body.items()}
        for prefix, p, sign in (("l_", phase % 1.0, -1.0), ("r_", (phase + 0.5) % 1.0, 1.0)):
            for k, c in self.limbs[prefix].items():
                out[prefix + k] = float(c(p))
            for k in ("x", "yaw"):                  # keyed as "out", so both sides read the same keys
                out[prefix + k] = sign * out.get(prefix + k, 0.0)
            stands = p <= self.duty
            out[prefix + "z"] = self.contact - self.metres * p if stands else float(self.ahead(p))
            out[prefix + "y"] = 0.0 if stands else max(0.0, float(self.up(p)))
            if self.grade:                          # so far over the ramp; y is over the body's feet
                out[prefix + "over"] = out[prefix + "y"]
                out[prefix + "y"] += self.grade * out[prefix + "z"]
        return out

    def stands(self, phase, foot):
        return (phase + (0.0 if foot == "l_" else 0.5)) % 1.0 <= self.duty


class Mirrored:
    """The twin of a loop or a pose, for a move to enter from or leave to."""

    def __init__(self, source):
        self.source, self.seconds = source, source.seconds

    def controls(self, phase):
        return rig_module.mirrored(self.source.controls(phase))


def body_path(move):
    """(ahead(t), speed(t)) of the body in a move."""
    kind, v = move.get("path", "still"), float(move.get("speed", 0.0))
    brake, accel = float(move.get("brake", 0.24)), float(move.get("accel", 36.0))
    share, drive, hold = float(move.get("share", 0.55)), float(move.get("drive", 7.0)), float(move.get("hold", 0.04))
    quick = share * v / accel
    up = quick + (1.0 - share) * v / drive

    def braking(t):
        t = min(t, brake)
        return v * t - v * t * t / (2.0 * brake), v * (1.0 - t / brake)

    def launching(t):
        z, s = 0.5 * accel * min(t, quick) ** 2, accel * min(t, quick)
        slow = min(max(t - quick, 0.0), up - quick)
        return z + s * slow + 0.5 * drive * slow * slow + v * max(t - up, 0.0), s + drive * slow
    if kind == "still":
        return lambda t: (0.0, 0.0)
    if kind == "steady":
        return lambda t: (v * t, v)
    if kind == "brake":
        return braking
    if kind == "launch":
        return launching
    if kind == "step":
        (start, end), metres = move["over"], float(move["metres"])

        def step(t):
            u = min(max((t - start) / (end - start), 0.0), 1.0)
            return metres * smooth(u), metres * 6.0 * u * (1.0 - u) / (end - start)
        return step
    if kind == "back":
        def back(t):
            if t <= brake:
                return braking(t)
            z, s = launching(max(t - brake - hold, 0.0))
            return braking(brake)[0] - z, -s
        return back
    raise KeyFileError("no path named %s" % kind)


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3.0 - 2.0 * x)


FOOT = ("x", "z", "y", "pitch", "yaw")


class Move:
    """A change between two loops or gaits: controls(t), t seconds from its start."""

    def __init__(self, data, sources):
        self.seconds = float(data["seconds"])
        self.twin = bool(data.get("twin", True))   # false: no mirrored twin (a hand to what is on one side of her)
        self.path = body_path(data)
        self.drop = float(data.get("drop", 0.0))
        way = np.radians(float(data.get("way", 0.0)))       # the way the body goes, to the figure's right of ahead
        self.way = np.array([np.sin(way), np.cos(way)])
        self.turn = open_curve(*zip(*data["turn"]), 0.0, 0.0) if "turn" in data else (lambda t: 0.0)
        ends = []
        for key, t in (("enter", 0.0), ("leave", self.seconds)):
            name, phase = data[key]
            if name not in sources:
                raise KeyFileError("no loop or gait named %s" % name)
            source = sources[name]
            now, later = source.controls(phase), source.controls(phase + STEP)
            rate = self.rate(source, t)
            ends.append((now, {k: (later[k] - now[k]) / STEP * rate for k in now}))
        self.ends = [(sources[data[key][0]], *data[key], self.rate(sources[data[key][0]], t))
                     for key, t in (("enter", 0.0), ("leave", self.seconds))]
        (a, da), (b, db) = ends
        keys = data.get("keys", {})
        feet = {p + f for p in ("l_", "r_") for f in FOOT}
        for p in ("l_", "r_"):                      # a hand put somewhere at one end only: gone there by its share `put`
            places = [{k for k in pose if k[:5] in (p + "at_", p + "on_")} for pose in (a, b)]
            if any(places):
                for pose, own, other, there in ((a, places[0], b, places[1]), (b, places[1], a, places[0])):
                    pose.setdefault(p + "put", 1.0 if own else 0.0)
                    pose.update({k: other[k] for k in there - own})
            elif any(k[:5] in (p + "at_", p + "on_") for k in keys):     # .. or within the move only: free at both ends
                for pose in (a, b):
                    pose[p + "put"] = 0.0
        for k in set(a) | set(b) | set(keys) | feet:     # a control an end does not have rests at its default there
            for pose, slope in ends:
                pose.setdefault(k, rig_module.DEFAULTS.get(k, 0.0))
                slope.setdefault(k, 0.0)
        self.curves = {}
        for k in set(a) - feet:
            own = keys.get(k, [])
            t = [0.0] + [q[0] for q in own] + [self.seconds]
            v = [a[k]] + [q[1] for q in own] + [b[k]]
            self.curves[k] = open_curve(t, v, da[k], db[k])
        self.feet = {p: self.foot(p, data.get("feet", {}).get(p[0], []), a, da, b, db) for p in ("l_", "r_")}

    def rate(self, source, t):
        """Phases a second of an end: by its own time standing, by the metres the body moves in a gait."""
        return abs(self.path(t)[1]) / source.metres if isinstance(source, Gait) else 1.0 / source.seconds

    def stands(self, t, foot):
        a, b = max(0.0, t - STEP), min(self.seconds, t + STEP)
        return np.linalg.norm([float(c(b)) - float(c(a)) for c in self.feet[foot][:3]]) < STANDS_UNDER * (b - a)

    def to_world(self, x, z, t):
        """A place in the figure's space at t, in the world of the move's start."""
        yaw = np.radians(self.turn(t))
        at = self.path(t)[0] * self.way
        return at[0] + x * np.cos(yaw) + z * np.sin(yaw), at[1] - x * np.sin(yaw) + z * np.cos(yaw)

    def foot(self, p, keys, a, da, b, db):
        """The foot's five curves in the world of the move's start."""
        rows = [(0.0, a, da)] + [None] * len(keys) + [(self.seconds, b, db)]
        table, slopes = [], []
        for row, key in zip(rows, [None] + list(keys) + [None]):
            if key is not None:
                table.append([float(q) for q in key])
                continue
            t, pose, slope = row
            x, z = self.to_world(pose[p + "x"], pose[p + "z"], t)
            table.append([t, x, z, pose[p + "y"], pose[p + "pitch"], pose[p + "yaw"] + self.turn(t)])
            x1, z1 = self.to_world(pose[p + "x"] + slope[p + "x"] * STEP, pose[p + "z"] + slope[p + "z"] * STEP, t)
            sx, sz = (x1 - x) / STEP + self.path(t)[1] * self.way[0], (z1 - z) / STEP + self.path(t)[1] * self.way[1]
            slopes.append([sx, sz] + [slope[p + f] for f in FOOT[2:]])
        table = np.array(table)
        still = [i for i in range(len(table)) for j in (i - 1, i + 1)
                 if 0 <= j < len(table) and np.allclose(table[i, 1:4], table[j, 1:4], atol=1e-3)]
        return [open_curve(table[:, 0], table[:, 1 + i], slopes[0][i], slopes[1][i], still if f != "pitch" else ())
                for i, f in enumerate(FOOT)]

    def controls(self, t):
        out = {k: float(c(t)) for k, c in self.curves.items()}
        yaw, at = np.radians(self.turn(t)), self.path(t)[0] * self.way
        for p, curves in self.feet.items():
            x, z, y, pitch, turn = (float(c(t)) for c in curves)
            x, z = x - at[0], z - at[1]
            out[p + "x"] = x * np.cos(yaw) - z * np.sin(yaw)
            out[p + "z"] = x * np.sin(yaw) + z * np.cos(yaw)
            out[p + "y"], out[p + "pitch"], out[p + "yaw"] = max(0.0, y), pitch, turn - np.degrees(yaw)
        return out


def move_frames(move, times):
    """The frames of a move with HELD more of what it joins before and after, which are not to be moved."""
    poses, places, heading = [], [], []
    for k in range(-HELD, len(times) + HELD):
        t = min(max(k, 0), len(times) - 1)
        off = k - t                             # frames before the start or after the end
        if off:
            source, _, phase, rate = move.ends[0 if off < 0 else 1]
            pose = source.controls(phase + rate * off / FPS)
            for name, value in move.controls(times[t]).items():
                pose.setdefault(name, value)
            if off < 0 and move.drop:           # still coming down
                for name in ("hip_y", "l_y", "r_y"):
                    pose[name] = pose.get(name, 0.0) - move.drop * off / FPS
        else:
            pose = move.controls(times[t])
        at, speed = move.path(times[t])
        poses.append(pose)
        places.append((at + speed * off / FPS) * move.way)
        heading.append(np.radians(move.turn(times[t])))
    held = [k < HELD or k >= HELD + len(times) for k in range(len(poses))]
    held[HELD] = held[-HELD - 1] = True
    return dynamics.Frames(poses, places, heading, held)


def settled(turns, hold, closed):
    """The turns (frames x 4) with the least change of speed that stay near `turns`: the x of the least
    sum hold |x - turns|^2 + SETTLE sum |x[k-1] - 2 x[k] + x[k+1]|^2, one linear system. `closed`: a loop."""
    turns = np.array(turns, np.float64)
    for k in range(1, len(turns)):
        if np.dot(turns[k], turns[k - 1]) < 0.0:
            turns[k] = -turns[k]
    n = len(turns)
    bend = -2.0 * np.eye(n) + np.roll(np.eye(n), 1, 1) + np.roll(np.eye(n), -1, 1)
    if not closed:
        bend = bend[1:-1]
    x = np.linalg.solve(np.diag(hold) + SETTLE * bend.T @ bend, np.asarray(hold)[:, None] * turns)
    return x / np.linalg.norm(x, axis=1)[:, None]


def settle_legs(clip, motion, times, poses, before=None, after=None):
    """The legs of a cooked clip settled in the air. `before` and `after`: the turns of the motions a move joins, GHOSTS
    frames of each, held as they are, so the move leaves and meets them at their speed."""
    if all(motion.stands(t, foot) for t in times for foot in ("l_", "r_")):
        return
    quats = np.array(clip["quats"], np.float64)
    for side, foot, _ in rig_module.SIDES:
        low = np.array([1.0 - smooth(c.get(foot + "over", c[foot + "y"]) / SETTLE_LOW) for c in poses])
        hold = 1.0 + SETTLE_LOW_HOLD * low ** 2
        hold[[motion.stands(t, foot) for t in times]] = STANDS_HOLD
        for bone in LEG:
            j = clip["tracks"].index(side + bone)
            if before is None:
                quats[:, j] = settled(quats[:, j], hold, True)
                continue
            ends = np.full(GHOSTS, STANDS_HOLD)
            whole = np.concatenate([before[:, j], quats[:, j], after[:, j]])
            quats[:, j] = settled(whole, np.concatenate([ends, hold, ends]), False)[GHOSTS:-GHOSTS]
    clip["quats"] = [list(q) for q in quats]


def ghosts(rig, end, cooked, frames, twin):
    """The turns of a move's end (its source, name, phase and phases a second) at `frames` from it: of a gait as cooked,
    half a loop on for the `twin`, whose legs have changed places."""
    source, name, phase, rate = end
    out = []
    for k in frames:
        p = phase + rate * k / FPS
        if isinstance(source, Gait):
            quats = cooked[name]["quats"]
            at = ((p + (0.5 if twin else 0.0)) % 1.0) * len(quats)
            a, b = np.array(quats[int(at) % len(quats)]), np.array(quats[(int(at) + 1) % len(quats)])
            b = np.where((a * b).sum(1)[:, None] < 0.0, -b, b)
            out.append(a + (b - a) * (at - int(at)))
        else:
            controls = source.controls(p)
            turns = rig.pose(rig_module.mirrored(controls) if twin else controls)[0]
            out.append(np.array([clips.quaternion_of(turns[j]) for j in rig.driven()]))
    return np.array(out)


class Twin:
    """Which foot of a mirrored motion stands."""

    def __init__(self, motion):
        self.motion = motion

    def stands(self, t, foot):
        return self.motion.stands(t, "r_" if foot == "l_" else "l_")


def steady_hips(rig, poses):
    """The poses of a closed cycle with hips that never jump. A leg at its full reach pulls the hips down (Rig.lowered)
    and lets go of them in the frame its foot leaves the ground: a dip and a hop at every push. How far they are pulled
    is taken as the most within HIPS_SPAN frames and then as the mean over the same span: a smooth curve that is nowhere
    less than the first one, so no foot is out of reach, and that leaves the rest of the cycle as keyed."""
    n = len(poses)
    down = np.array([float(c.get("hip_y", 0.0)) - rig.pose(c)[1] for c in poses])
    span = [(np.arange(n) + k) % n for k in range(-HIPS_SPAN, HIPS_SPAN + 1)]
    most = np.max([down[at] for at in span], axis=0)
    calm = np.mean([most[at] for at in span], axis=0)
    return [{**c, "hip_y": float(c.get("hip_y", 0.0)) - float(d)} for c, d in zip(poses, calm)]


def cook_frames(rig, poses, extra):
    """A clip of the poses (controls, one a frame) with the numbers `extra`; and the longest reach of a leg."""
    joints = rig.driven()
    rise, side, quats, reach = [], [], [], 0.0
    for controls in poses:
        turns, up, across, r = rig.pose(controls)
        q = [clips.quaternion_of(turns[j]) for j in joints]
        if quats:                                   # the same sign as the frame before: no flip between frames
            q = [a if np.dot(a, b) >= 0 else -a for a, b in zip(q, quats[-1])]
        quats.append(q)
        rise.append(up)
        side.append(across)
        reach = max(reach, r)
    n = len(poses)
    clip = {"frames": n, "fps": float(FPS), "loop": 0.0, "sync": 0, "tracks": [rig.joints[j]["name"] for j in joints],
            "rise": rise, "side": side, "travel": [0.0] * n, "heading": [0.0] * n, "quats": quats}
    clip.update(extra)
    return clip, reach


def key_tables(path):
    """The tables of a key file, every `like` filled in."""
    data = tomllib.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    beside = key_tables(pathlib.Path(path).parent / data["from"]) if "from" in data else {}
    for kind in ("loop", "move"):
        for name, d in data.get(kind, {}).items():
            if "like" in d:
                here = data[kind] if d["like"] in data[kind] and d["like"] != name else beside.get(kind, {})
                if d["like"] not in here:
                    raise KeyFileError("%s: %s: like %s, which there is not" % (path, name, d["like"]))
                base = here[d["like"]]
                data[kind][name] = {**base, **d, "keys": {**base.get("keys", {}), **d.get("keys", {})}}
    return data


def read_motion(path):
    """{name: Loop, Gait or Move} of a key file, in its order: loops, gaits, moves."""
    data = key_tables(path)
    out = {}
    others = read_motion(pathlib.Path(path).parent / data["from"]) if "from" in data else {}
    try:
        for name, d in data.get("loop", {}).items():
            out[name] = Loop(d)
        for name, d in data.get("gait", {}).items():
            out[name] = Gait(d)
        sources = {**{k: m for k, m in others.items() if isinstance(m, Loop)}, **out, **{name: still_pose(d) for name, d in data.get("pose", {}).items()}}
        for name in [n for n in sources if n.endswith("_l")]:
            sources[name[:-1] + "r"] = Mirrored(sources[name])
        for name, d in data.get("move", {}).items():
            out[name] = sources[name] = Move(d, sources)    # a later one may go on from the middle of it
    except (KeyError, KeyFileError) as e:
        raise KeyFileError("%s: %s: %s" % (path, name, e)) from e
    return out


def move_times(move):
    return [min(k / FPS, move.seconds) for k in range(int(round(move.seconds * FPS)) + 1)]


def cook_motion(rig, motion, body=None):
    """[(name, clip, reach)] of every motion and of the twins of the names in _l; with a `body` (dynamics.Body) the moves have
    their weight."""
    out, cooked = [], {}
    moves = {name: m for name, m in motion.items() if body is not None and isinstance(m, Move)}
    solved = dynamics.solve_all(body, [move_frames(m, move_times(m)) for m in moves.values()])
    weighed = {name: poses[HELD:-HELD] for name, poses in zip(moves, solved)}
    for name, m in motion.items():
        frames = int(round(m.seconds * FPS))
        move = isinstance(m, Move)
        if move:
            times = move_times(m)
            ahead = np.maximum.accumulate([m.path(t)[0] for t in times])
            extra = {"travel": list(ahead), "heading": [np.radians(m.turn(t)) for t in times]}
        else:
            times = [k / frames for k in range(frames)]
            extra = {"loop": m.speed * frames / FPS}
        poses = weighed[name] if name in weighed else [m.controls(t) for t in times]
        if isinstance(m, Gait):
            poses = steady_hips(rig, poses)
        for twin in (False, True) if name.endswith("_l") and getattr(m, "twin", True) else (False,):
            if twin:
                poses = [rig_module.mirrored(c) for c in poses]
                extra = {k: [-h for h in v] if k == "heading" else v for k, v in extra.items()}
            clip, reach = cook_frames(rig, poses, extra)
            joins = [ghosts(rig, end, cooked, span, twin) for end, span in
                     zip(m.ends, (range(-GHOSTS, 0), range(1, GHOSTS + 1)))] if move else ()
            settle_legs(clip, Twin(m) if twin else m, times, poses, *joins)
            own = name[:-1] + "r" if twin else name
            cooked[own] = clip
            out.append((own, clip, reach))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("character", help="the cooked character (.dls) the motion is for")
    ap.add_argument("keys", help="the key file (.toml)")
    ap.add_argument("out", help="the clip file to write (.dla)")
    ap.add_argument("--also", nargs=2, metavar=("FILE", "NAMES"), action="append", default=[],
                    help="motions of another key file cooked with them, as walk,idle_l: the townspeople key no walk of their own")
    args = ap.parse_args()
    motion = read_motion(args.keys)
    for path, names in args.also:
        others = read_motion(path)
        missing = [n for n in names.split(",") if n not in others]
        if missing:
            raise KeyFileError("%s has no %s" % (path, ", ".join(missing)))
        motion = {**{n: others[n] for n in names.split(",")}, **motion}
    rig = rig_module.Rig(cook.read_dls(args.character)["joints"])
    body = dynamics.Body(rig)
    cooked = cook_motion(rig, motion, body)
    for name, c, reach in cooked:
        print("keyed: %-14s %3d frames, %.2f m, feet keyed at most %.3f of a leg away" % (
            name, c["frames"], max(c["loop"], c["travel"][-1]), reach))
    clips.write_dla([(name, c) for name, c, _ in cooked], args.out)
    print("keyed: wrote %s" % args.out)


if __name__ == "__main__":
    try:
        main()
    except (KeyFileError, clips.ClipError, cook.CookError) as e:
        sys.exit("keyed: %s" % e)
