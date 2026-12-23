"""dynamics.py - weight for the keyed motion: the poses nearest the keys that a body under gravity can go through.

A key says how a pose looks. Between the keys nothing says how a body gets from one to the next, and curves drawn through
them break Newton's laws at every step: a run whose pelvis was highest as the foot left the ground, and not in the middle of
its flight, was carried by twice its weight with no foot on the ground, and pulled down by a foot that stood. That is
what looks light and stiff. So the keys are taken as the intention, and every control may leave its curve a little (GIVE)
to make the sum below least (spacetime constraints: Witkin and Kass 1988; Liu and Popovic 2002):

    near the keys       the way off, in shares of GIVE, and its bend from frame to frame
    the push            f = a + g, the acceleration of the centre of mass and gravity, in m/s2 for a mass of 1: with no foot
                        down 0, so the body flies in a parabola; with one, never a pull and never more aside than friction
                        holds; and even, with no corner from frame to frame
    the long leg        a leg that pushes off is as long as it is keyed: that line is what the eye reads as the push. Without
                        this the pelvis came down to where it could rise from, and the run sat
    the spin            the change of the angular momentum about the centre of mass is what the push makes about it from its
                        place under the feet: with no foot down it stays, so arms and back answer the legs

The feet that stand are not moved. The figure is 15 weights at the middles of its limbs (SEGMENTS). The sum is one of
squares of what is nearly linear in the controls, so it is solved in a few rounds of linear systems (Gauss-Newton), the
turns of the weights with the controls measured by small steps.

What the game does to the body counts too: a clip's `path` and `turn` are in the places; in the air the game itself lets
the body fall, so there `gravity = 0` and the clip's own centre of mass goes on evenly."""
import concurrent.futures
import os

import numpy as np
from scipy import sparse
from scipy.sparse import linalg as sparse_linalg

import clips
import rig as rig_module

FPS = 60.0
GRAVITY = 9.81
ROUNDS = 7
WORKERS = 6                 # processes: one for every core filled the memory of the machine beside other work
FRICTION = 0.9
DOWN_UNDER = 0.004          # metres: a sole this low bears weight
HEEL_BACK, TOE_AHEAD = 0.15, 0.05               # metres from the ball of the foot: what a flat foot stands on
FLAT_UNDER = 12.0                               # degrees of pitch: past it only ball and toes bear

# from joint, to joint, share of the way to its middle, share of the weight (de Leva 1996, a woman's)
SEGMENTS = [("hips", "chest", 0.45, 0.225), ("chest", "neck", 0.5, 0.20), ("neck", "head", 1.4, 0.067)]
for _side in ("left", "right"):
    SEGMENTS += [(_side + "UpperArm", _side + "LowerArm", 0.57, 0.0255), (_side + "LowerArm", _side + "Hand", 0.46, 0.0138),
                 (_side + "Hand", _side + "Hand", 0.0, 0.0056), (_side + "UpperLeg", _side + "LowerLeg", 0.36, 0.1478),
                 (_side + "LowerLeg", _side + "Foot", 0.44, 0.0481), (_side + "Foot", _side + "Toes", 0.6, 0.0129)]

# watched as well, without weight: the hip and the ankle of each leg
LEGS = [("leftUpperLeg", "leftFoot"), ("rightUpperLeg", "rightFoot")]

# how far a control goes from its keys at the cost of 1 (metres, degrees)
GIVE = {"hip_y": 0.040, "hip_x": 0.012, "hip_pitch": 1.6, "hip_roll": 2.5, "hip_yaw": 4.0,
        "sp_pitch": 1.6, "sp_roll": 3.0, "sp_yaw": 5.0}
GIVE_LIMB = {"swing": 12.0, "out": 5.0, "elbow": 12.0}
GIVE_FOOT = {"z": 0.030, "y": 0.030}            # only of a foot in the air, less and less toward the ground
GIVE_HEEL = {"pitch": 10.0}                     # only of one that stands with its heel up already: the ankle pushes
STEP = {True: 0.25, False: 0.002}               # the small step: degrees, metres

NEAR = 4.0                  # what a round charges for the way off the keys ..
BEND = 15.0                 # .. for its bend, a frame's second difference in shares of GIVE ..
FLIGHT = 1.0 / 0.6          # .. for a push with no foot down, each m/s2
PULL = 1.0 / 1.0            # .. for a pull, or a push aside past friction
EVEN = 1.0 / 2.5            # .. for a corner in the push
LONG = 1.0 / 0.006          # .. for a leg that pushes shorter or longer than it is keyed, metres ..
SPIN_AIR, SPIN = 1.0 / 0.35, 1.0 / 1.2          # .. for a change of spin nothing makes, m2/s2


def small_rig(rig):
    """The rig on the joints that bear weight alone: a tenth of the figure's."""
    want = {n for s in SEGMENTS for n in s[:2]} | {n for n, _ in rig_module.SPINE + rig_module.HEAD} | {
        "leftShoulder", "rightShoulder"}
    keep = {i for i, jt in enumerate(rig.joints) if jt["name"] in want and rig.index[jt["name"]] == i}
    for i in list(keep):
        while rig.joints[i]["parent"] >= 0:
            i = rig.joints[i]["parent"]
            keep.add(i)
    order = sorted(keep)
    new = {old: k for k, old in enumerate(order)}
    return rig_module.Rig([{**rig.joints[i], "parent": new.get(rig.joints[i]["parent"], -1)} for i in order])


class Body:
    """The weights of a pose."""

    def __init__(self, rig):
        self.rig = small_rig(rig)
        at = self.rig.index
        self.a = np.array([at[s[0]] for s in SEGMENTS])
        self.b = np.array([at[s[1]] for s in SEGMENTS])
        self.t = np.array([s[2] for s in SEGMENTS])[:, None]
        self.mass = np.array([s[3] for s in SEGMENTS])
        self.mass = self.mass / self.mass.sum()
        ends = [at[name] for leg in LEGS for name in leg]
        self.a, self.b = np.append(self.a, ends), np.append(self.b, ends)
        self.t, self.mass = np.vstack([self.t, np.zeros((4, 1))]), np.append(self.mass, np.zeros(4))

    def weights(self, controls):
        """(19, 3): their places in the figure's space, and the ends of LEGS."""
        turns, rise, side, _ = self.rig.pose(controls)
        p = clips.model_places(self.rig.joints, turns, rise)
        q = p[self.a] + (p[self.b] - p[self.a]) * self.t
        q[:, 0] += side
        return q


def cross_matrix(r):
    """[r]x for rows r (.., 3): cross_matrix(r) @ v = r x v."""
    z = np.zeros(r.shape[:-1])
    return np.stack([np.stack([z, -r[..., 2], r[..., 1]], -1), np.stack([r[..., 2], z, -r[..., 0]], -1),
                     np.stack([-r[..., 1], r[..., 0], z], -1)], -2)


def soles(controls):
    """[(back, front)] of each foot that bears weight, (x, z) in the figure's space."""
    out = []
    for p in ("l_", "r_"):
        if controls[p + "y"] > DOWN_UNDER:
            continue
        ball = np.array([controls[p + "x"], controls[p + "z"]])
        yaw = np.radians(controls.get(p + "yaw", 0.0))
        way = np.array([np.sin(yaw), np.cos(yaw)])
        out.append((ball - way * (HEEL_BACK if controls.get(p + "pitch", 0.0) < FLAT_UNDER else 0.0), ball + way * TOE_AHEAD))
    return out


class Frames:
    """What a solve knows of each frame: its controls, where the game has the body, what bears it."""

    def __init__(self, poses, travel, heading, held, closed, gravity, metres=0.0, loose=()):
        self.poses, self.closed, self.gravity, self.metres = [dict(p) for p in poses], closed, gravity, metres
        self.travel, self.heading = np.asarray(travel, np.float64), np.asarray(heading, np.float64)
        self.held = np.asarray(held, bool)      # not to be moved: the frames before and after a move
        c, s = np.cos(self.heading), np.sin(self.heading)
        z = np.zeros_like(c)
        self.turn = np.stack([np.stack([c, z, s], -1), np.stack([z, z + 1, z], -1), np.stack([-s, z, c], -1)], -2)
        self.feet = []
        for k, pose in enumerate(self.poses):
            ends = [np.array([e[0], 0.0, e[1]]) for pair in (soles(pose) if gravity > 0.0 else ()) for e in pair]
            self.feet.append(np.array([self.turn[k] @ e + [0, 0, self.travel[k]] for e in ends]))
        self.down = np.array([len(f) > 0 for f in self.feet])
        self.loose = set(loose)                 # frames in which the push is not asked for


def names_of(poses):
    out = [(k, g) for k, g in GIVE.items()]
    for p in ("l_", "r_"):
        out += [(p + k, g) for k, g in {**GIVE_LIMB, **GIVE_FOOT, **GIVE_HEEL}.items()]
    return out


def under(feet, at):
    """The place on the ground that bears the push: the nearest to `at` of what is between the soles' ends (3 or more
    points: on the lines between them all)."""
    best, way = None, np.inf
    for i in range(len(feet)):
        for j in range(i + 1, len(feet)):
            d = feet[j] - feet[i]
            t = np.clip(np.dot(at - feet[i], d) / max(np.dot(d, d), 1e-9), 0.0, 1.0)
            q = feet[i] + t * d
            if np.linalg.norm(q - at) < way:
                best, way = q, np.linalg.norm(q - at)
    return best


def solve(body, fr, rounds=ROUNDS, report=None):
    """The poses of `fr` with their weight. The held frames come back as they were."""
    names = names_of(fr.poses)
    n, m = len(fr.poses), len(names)
    give = np.array([g for _, g in names])
    defaults = rig_module.DEFAULTS
    keyed = np.array([[p.get(k, defaults.get(k, 0.0)) for k, _ in names] for p in fr.poses])
    # a foot that stands is not moved, one near the ground little
    free = np.ones((n, m))
    for j, (k, _) in enumerate(names):
        if k[2:] in GIVE_FOOT and k[:2] in ("l_", "r_"):
            for f in range(n):
                near = min(fr.poses[(f + d) % n if fr.closed else min(max(f + d, 0), n - 1)][k[:2] + "y"] for d in (-1, 0, 1))
                free[f, j] = np.clip(near / 0.12, 0.0, 1.0)
        if k[2:] in GIVE_HEEL and k[:2] in ("l_", "r_"):
            for f in range(n):
                up = min(1.0, max(0.0, fr.poses[f].get(k, 0.0) - FLAT_UNDER) / 20.0)
                free[f, j] = up * max(0.0, 1.0 - fr.poses[f][k[:2] + "y"] / 0.05)
    free[fr.held] = 0.0
    u = np.zeros((n, m))
    step = np.array([STEP[k[2:] in GIVE_LIMB or k[2:] in GIVE_HEEL or (k in GIVE and k not in ("hip_x", "hip_y"))] for k, _ in names])
    g = np.array([0.0, fr.gravity, 0.0])
    w = body.mass
    live = np.flatnonzero((free > 0).ravel())
    column = -np.ones(n * m, int)
    column[live] = np.arange(len(live))

    def posed(f, values):
        c = dict(fr.poses[f])
        c.update({k: v for (k, _), v in zip(names, values)})
        for p in ("l_", "r_"):
            c[p + "y"] = max(c[p + "y"], 0.0)
        return c

    def world(f, values):
        return body.weights(posed(f, values)) @ fr.turn[f].T + [0.0, 0.0, fr.travel[f]]

    def index(k):
        """The frame and the metres it is on for a frame past the ends of a loop."""
        return (k % n, (k // n) * fr.metres) if fr.closed else (k, 0.0)

    def long_legs(x):
        """(n, 2, 3) from ankle to hip, (n, 2) their lengths."""
        way = x[:, -4::2] - x[:, -3::2]
        return way, np.linalg.norm(way, axis=-1)

    lengths = long_legs(np.array([world(f, keyed[f]) for f in range(n)]))[1]
    pushes = np.array([[np.clip((q.get(p + "pitch", 0.0) - FLAT_UNDER) / 20.0, 0.0, 1.0) * (q[p + "y"] <= DOWN_UNDER)
                        for p in ("l_", "r_")] for q in fr.poses]) * (fr.gravity > 0.0)
    span = [k for k in (range(n) if fr.closed else range(1, n - 1)) if k not in fr.loose]
    for turn in range(rounds):
        now = keyed + u
        x = np.array([world(f, now[f]) for f in range(n)])
        jac = np.zeros((n, len(w), 3, m))
        for f in range(n):
            for j in range(m):
                if free[f, j] > 0.0:
                    v = now[f].copy()
                    v[j] += step[j]
                    jac[f, :, :, j] = (world(f, v) - x[f]) / step[j]
        jc = np.einsum("b,fbij->fij", w, jac)
        com = np.einsum("b,fbi->fi", w, x)

        def place(k):
            f, on = index(k)
            return f, x[f] + [0, 0, on], com[f] + [0, 0, on]

        def spin(k):
            """The angular momentum half way from frame k to the next, and its slopes by their controls."""
            (fa, xa, ca), (fb, xb, cb) = place(k), place(k + 1)
            r, v = 0.5 * (xa + xb) - 0.5 * (ca + cb), ((xb - xa) - (cb - ca)) * FPS
            h = np.einsum("b,bi->i", w, np.cross(r, v))
            vx, rx = -cross_matrix(v), cross_matrix(r)
            da = np.einsum("b,bij,bjk->ik", w, 0.5 * vx - FPS * rx, jac[fa])
            db = np.einsum("b,bij,bjk->ik", w, 0.5 * vx + FPS * rx, jac[fb])
            return h, (fa, da), (fb, db)

        entries, right = [], []

        def add(parts, value, weight):
            """One line: the sum of parts (frame, slopes over the controls) + value -> 0."""
            for f, slopes in parts:
                at = column[f * m:(f + 1) * m]
                on = (at >= 0) & (slopes != 0.0)
                entries.append((np.full(on.sum(), len(right)), at[on], slopes[on] * weight))
            right.append(-value * weight)

        push, slopes = {}, {}
        for k in span:
            (fa, _, a), (fb, _, b), (fc, _, c) = place(k - 1), place(k), place(k + 1)
            push[k] = (a - 2 * b + c) * FPS ** 2 + g
            slopes[k] = [(fa, jc[fa] * FPS ** 2), (fb, -2 * jc[fb] * FPS ** 2), (fc, jc[fc] * FPS ** 2)]
        spins = {k: spin(k) for k in (range(-1, n) if fr.closed else range(0, n - 1))}
        for k in span:
            f, line = push[k], slopes[k]
            part = lambda i: [(q, s[i]) for q, s in line]
            if not fr.down[k]:
                for i in range(3):
                    add(part(i), f[i], FLIGHT)
            else:
                if f[1] < 0.0:
                    add(part(1), f[1], PULL)
                for i in (0, 2):
                    over = abs(f[i]) - FRICTION * max(f[1], 0.0)
                    if over > 0.0:
                        add(part(i), np.sign(f[i]) * over, PULL)
            # no corner
            a, c = (index(k - 1)[0], index(k + 1)[0])
            if a in push and c in push:
                for i in range(3):
                    add([(q, s[i]) for q, s in slopes[a] + slopes[c]] + [(q, -2 * s[i]) for q, s in line],
                        push[a][i] - 2 * f[i] + push[c][i], EVEN)
            # the spin
            before, after = spins[k - 1], spins[k]
            made = (after[0] - before[0]) * FPS
            parts = [(q, s * FPS) for q, s in after[1:]] + [(q, -s * FPS) for q, s in before[1:]]
            weight = SPIN_AIR
            if fr.down[k]:
                weight = SPIN
                centre = com[index(k)[0]]
                # where the push comes from the ground to pass the centre of mass, held to what stands there
                along = f / max(f[1], 2.0)
                at = under(fr.feet[k], centre - along * centre[1])
                arm = at - centre
                made = made - np.cross(arm, f)
                parts += [(q, -cross_matrix(arm) @ s) for q, s in line] + [(index(k)[0], -cross_matrix(f) @ jc[index(k)[0]])]
            for i in range(3):
                add([(q, s[i]) for q, s in parts], made[i], weight * (0.3 if i == 1 and fr.down[k] else 1.0))
        way, length = long_legs(x)
        for f, leg in zip(*np.nonzero(pushes * ~fr.held[:, None])):
            slope = way[f, leg] / length[f, leg] @ (jac[f, 2 * leg - 4] - jac[f, 2 * leg - 3])
            add([(f, slope)], length[f, leg] - lengths[f, leg], LONG * pushes[f, leg])
        # near the keys, without a bend
        for f in range(n):
            for j in range(m):
                if free[f, j] > 0.0:
                    line = np.zeros(m)
                    line[j] = 1.0
                    add([(f, line)], u[f, j], NEAR / (give[j] * free[f, j]))
                a, c = (f - 1, f + 1)
                if not fr.closed and (a < 0 or c >= n):
                    continue
                a, c = a % n, c % n
                if free[a, j] + free[f, j] + free[c, j] > 0.0:
                    line = np.zeros(m)
                    line[j] = 1.0
                    add([(a, line), (f, -2 * line), (c, line)], u[a, j] - 2 * u[f, j] + u[c, j], BEND / give[j])
        right = np.array(right)
        row, col, value = (np.concatenate(q) for q in zip(*entries))
        rows = sparse.csc_matrix((value, (row, col)), (len(right), len(live)))      # (what is named twice is added)
        if report is not None:
            report.append(float(np.sum(right ** 2)))
        d = sparse_linalg.spsolve((rows.T @ rows + 1e-9 * sparse.identity(len(live))).tocsc(), rows.T @ right)
        delta = np.zeros(n * m)
        delta[live] = d
        most = np.abs(delta.reshape(n, m) / give).max()
        u += delta.reshape(n, m) * min(1.0, 3.0 / max(most, 1e-9))
        if most < 0.02:
            break
    return [posed(f, keyed[f] + u[f]) if not fr.held[f] else dict(fr.poses[f]) for f in range(n)]


def solve_all(body, frames):
    """solve() of each of `frames`, in several processes."""
    if len(frames) < 2:
        return [solve(body, fr) for fr in frames]
    before = os.environ.get("OPENBLAS_NUM_THREADS")
    os.environ["OPENBLAS_NUM_THREADS"] = "1"        # the cores are taken by the processes: one thread each
    try:
        with concurrent.futures.ProcessPoolExecutor(min(len(frames), WORKERS, os.cpu_count() or 1)) as pool:
            return list(pool.map(solve, [body] * len(frames), frames))
    finally:
        os.environ.pop("OPENBLAS_NUM_THREADS")
        if before is not None:
            os.environ["OPENBLAS_NUM_THREADS"] = before
