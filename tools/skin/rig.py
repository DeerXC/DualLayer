"""rig.py - the control rig of the figure: a few named controls make a pose, as an animator's rig does.

A key pose is written with controls (degrees and metres in the figure's own space: across to its right, up, ahead) and
not with the turns of fifty joints, whose axes differ from joint to joint. A control left out is 0 (or its default
below), so a pose names only what it is about.

    hip_x hip_y            metres: the pelvis across (toward the figure's right) and up from its height at rest
    hip_yaw hip_pitch hip_roll     degrees: the pelvis turned to its right, tipped ahead, its right side up
    sp_yaw sp_pitch sp_roll        the back over the pelvis, shared by spine, chest and upper chest (SPINE)
    hd_yaw hd_pitch hd_roll        the neck and head over the chest (HEAD)
    per arm, l_ or r_:     swing (the upper arm ahead), out (away from the body), twist (the forearm turned in),
                           elbow (its bend), roll (the palm turned down, minus: up; half of it in the
                           forearm), wr_in, wr_down (the hand), sh_up, sh_fwd (the shoulder), curl (fingers)
    a hand put somewhere:  at_x at_y at_z (metres: the wrist from the upper chest) or on_x on_y on_z (from the hips), with
                           lift, back (degrees: the elbow out from hanging down, and behind) in place of swing, out,
                           twist and elbow; put (its share, 1 when left out) takes the arm there from where those have it
    per foot, l_ or r_:    x z (metres: the ball of the foot, across and ahead), y (the sole over the ground),
                           over (y less the height of a slope there, where it stands on one),
                           pitch (toes down), yaw (toes to the figure's right), knee (the knee out from the foot's way)

Arms are turned joint by joint (FK): they swing free, and an arc is what a turn draws. An arm whose hand rests on
something (a hip, the other arm, another person) is solved from the wrist's place instead: a place stays right on a
figure of other proportions, a turn of the shoulder does not. Legs are placed by the foot and
solved (IK: clips.set_legs, the law of cosines): a foot has to stay on the ground, which is a place. The foot is a
"reverse foot": pitch down rolls it over the ball, pitch up over the heel, with the lowest of the two and the toes kept
at `y`; so one number gives the heel strike, the flat foot and the push-off. The toes stay flat while the ball is near the ground.
A foot further from its hip than the leg is long brings the pelvis down (Rig.lowered), as a body does that steps far
out: a foot keyed on the ground stays on it.

Yaw is turned first, then pitch and roll, so a lean goes the way the body moves however far the pelvis or the chest is
twisted; with the lean first, every twist of a run swung the head to the side.

A joint's turn L is written as if every joint's axes at rest were the figure's. For the joint's rest turn G0 and the
turn D of its parent (both in the figure's space, row vectors) the joint's global turn is G = G0 L D, and its own turn
follows from G = turn localBind G(parent), as in clips.py."""
import numpy as np

import clips

ACROSS, UP, AHEAD = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
SPINE = (("spine", 0.3), ("chest", 0.35), ("upperChest", 0.35))
HEAD = (("neck", 0.45), ("head", 0.55))
FINGERS = (("Index", 0.75), ("Middle", 0.95), ("Ring", 1.05), ("Little", 1.15))
FINGER_BONES = (("Proximal", 0.8), ("Intermediate", 1.2), ("Distal", 0.7))
THUMB_BONES = (("Metacarpal", 0.35), ("Proximal", 0.7), ("Distal", 0.7))
SIDES = (("left", "l_", -1.0), ("right", "r_", 1.0))     # name, the controls' prefix, its side of the figure
HEEL_BACK = 0.055           # metres: the heel behind the ankle
TOES_FLAT_UNDER = 0.08      # metres: the toes let go of the ground's level as the sole comes up to this
TOES_BEND_MOST = 60.0       # degrees
TOE_LENGTH = 0.075          # metres: the sole ahead of the ball
REACH_MOST = 0.998          # share of the straight leg a foot may be from its hip: past it the pelvis comes down
REACH_SOFT = 0.012          # metres over which it begins to, so the way down has no corner
DEFAULTS = {"l_x": -0.06, "r_x": 0.06, "l_curl": 30.0, "r_curl": 30.0, "l_knee": 2.0, "r_knee": 2.0,
            "l_out": 10.0, "r_out": 10.0, "l_put": 1.0, "r_put": 1.0}


def turned(*steps):
    """The turns `steps`, (axis, degrees) each, one after the other (row vectors)."""
    m = np.eye(3)
    for axis, degrees in steps:
        m = m @ clips.turn_about(axis, degrees)
    return m


def mirrored(controls):
    """The same pose of the other side: left and right change places, and what points across changes its sign."""
    out = {}
    for name, value in controls.items():
        side, rest = (name[:2], name[2:]) if name[:2] in ("l_", "r_") else ("", name)
        other = {"l_": "r_", "r_": "l_", "": ""}[side]
        across = rest in ("x", "yaw", "at_x", "on_x") if side else rest.endswith(("_x", "_yaw", "_roll"))
        out[other + rest] = -value if across else value
    return out


class Rig:
    """The rig on one figure's joints (cook.read_dls)."""

    def __init__(self, joints):
        self.joints = joints
        self.index = {}
        for i, jt in enumerate(joints):
            self.index.setdefault(jt["name"], i)
        rest = clips.model_globals(joints, [np.eye(3)] * len(joints), 0.0)
        self.rest = [g[:3, :3] for g in rest]
        self.places = np.array([g[3] for g in rest])
        ankle, toes = self.places[self.index["leftFoot"]], self.places[self.index["leftToes"]]
        self.ball = np.array([0.0, -ankle[1], toes[2] - ankle[2]])      # from the ankle, on the ground at rest
        self.heel = np.array([0.0, -ankle[1], -HEEL_BACK])
        hip, knee = self.places[self.index["leftUpperLeg"]], self.places[self.index["leftLowerLeg"]]
        self.leg = np.linalg.norm(hip - knee) + np.linalg.norm(knee - ankle)

    def pose(self, controls):
        """(turns, rise, side, reach): every joint's turn, the hips' metres up and across, and the longer leg's
        hip-to-ankle as a share of the straight leg (over 1: the foot is out of reach and the leg falls short)."""
        def value(name):
            if name.endswith("_over") and name not in controls:     # level ground: the sole's height is over it
                name = name[:2] + "y"
            return float(controls.get(name, DEFAULTS.get(name, 0.0)))

        own = {"hips": turned((UP, value("hip_yaw")), (ACROSS, value("hip_pitch")), (AHEAD, value("hip_roll")))}
        for group, prefix in ((SPINE, "sp_"), (HEAD, "hd_")):
            for name, share in group:
                own[name] = turned((UP, share * value(prefix + "yaw")), (ACROSS, share * value(prefix + "pitch")),
                                   (AHEAD, share * value(prefix + "roll")))
        for side, p, sign in SIDES:
            own.update(self.arm(side, p, -sign, value))
        turns = self.turns_of(own)
        rise, across = value("hip_y"), value("hip_x")
        places = clips.model_places(self.joints, turns, rise)
        targets, soles, hinges, reach = {}, {}, {}, 0.0
        for side, p, sign in SIDES:
            sole = turned((ACROSS, value(p + "pitch")), (UP, value(p + "yaw")))
            ankle = np.array([value(p + "x") - across, 0.0, value(p + "z")]) - self.ball @ sole
            ankle[0] = value(p + "x") - across      # the ankle over the ball's line: a yawed foot turns under the leg
            down = np.radians(value(p + "pitch") - self.toes(p, value))     # the toes under the level
            tip = (self.ball @ sole)[1] - TOE_LENGTH * np.sin(max(0.0, down))
            ankle[1] = value(p + "y") - min((self.ball @ sole)[1], (self.heel @ sole)[1], tip)
            targets[side], soles[side] = ankle, self.rest[self.index[side + "Foot"]] @ sole
            way = np.radians(value(p + "yaw") + sign * value(p + "knee"))
            hinges[side] = np.array([np.cos(way), 0.0, -np.sin(way)])       # level, across the way the knee faces
            reach = max(reach, np.linalg.norm(ankle - places[self.index[side + "UpperLeg"]]) / self.leg)
        rise -= self.lowered([places[self.index[side + "UpperLeg"]] for side, _, _ in SIDES],
                             [targets[side] for side, _, _ in SIDES])
        # the knee bends square to the line from hip to ankle: ahead for a leg hanging down, down for a heel drawn up
        # behind, up for a foot on a wall. One fixed direction would lie along that line for one of them and flip.
        hips = clips.model_places(self.joints, turns, rise)
        bends = {side: np.cross(targets[side] - hips[self.index[side + "UpperLeg"]], hinges[side]) for side, _, _ in SIDES}
        turns = clips.set_legs(self.joints, turns, rise, targets, soles, bends)
        for side, p, _ in SIDES:
            i = self.index[side + "Toes"]
            turns[i] = self.rest[i] @ turned((ACROSS, -self.toes(p, value))) @ self.rest[i].T
        for side, p, sign in SIDES:
            for controls_of, anchor in (("at_", "upperChest"), ("on_", "hips")):
                if any(p + controls_of + axis in controls for axis in "xyz"):
                    place = np.array([value(p + controls_of + axis) for axis in "xyz"])
                    self.put_hand(turns, rise, side, p, sign, anchor, place, value)
        return turns, rise, across, reach

    def put_hand(self, turns, rise, side, p, sign, anchor, place, value):
        """Turns the arm so that the wrist is at `place` from the joint `anchor`, in the figure's axes as that joint turns
        them; a wrist out of reach points there."""
        g = clips.model_globals(self.joints, turns, rise)
        at = self.index[anchor]
        frame = self.rest[at].T @ g[at][:3, :3]
        upper, lower, hand = (self.index[side + name] for name in ("UpperArm", "LowerArm", "Hand"))
        share = value(p + "put")
        shoulder, free = g[upper][3], g[hand][3]
        target = free + share * (g[at][3] + place @ frame - free)
        lift, back = np.radians(value(p + "lift")), np.radians(value(p + "back"))
        bend = np.array([sign * np.sin(lift), -np.cos(lift), 0.0]) * np.cos(back) + np.array([0.0, 0.0, -np.sin(back)])
        line = free - shoulder
        swung = g[lower][3] - shoulder - np.dot(g[lower][3] - shoulder, line) / np.dot(line, line) * line   # the way the elbow is out
        bend = share * bend @ frame + (1.0 - share) * swung / max(np.linalg.norm(swung), 1e-9)
        elbow = clips.two_bone_knee(shoulder, g[lower][3], g[hand][3], target, bend)
        fore = target - elbow
        hinge = np.cross(elbow - shoulder, fore)                    # the elbow's axis: up at rest on the left, down on the right
        level = np.array([0.0, -sign, 0.0])
        new = {upper: self.rest[upper] @ clips.turn_of_frames(self.places[lower] - self.places[upper], level,
                                                              elbow - shoulder, hinge),
               lower: self.rest[lower] @ turned((ACROSS, 0.5 * value(p + "roll"))) @
                      clips.turn_of_frames(self.places[hand] - self.places[lower], level, fore, hinge)}
        own = turned((ACROSS, 0.5 * value(p + "roll")), (AHEAD, -sign * value(p + "wr_down")), (UP, -sign * value(p + "wr_in")))
        new[hand] = self.rest[hand] @ own @ self.rest[lower].T @ new[lower]
        above = g[self.joints[upper]["parent"]][:3, :3]
        for i in (upper, lower, hand):
            turns[i] = new[i] @ above.T @ self.joints[i]["local"][:3, :3].T
            above = new[i]

    @staticmethod
    def toes(p, value):
        """Degrees the toes are bent up from the sole: as far as the foot is pitched, near the ground."""
        near = np.clip(1.0 - value(p + "over") / TOES_FLAT_UNDER, 0.0, 1.0)
        return near * np.clip(value(p + "pitch"), 0.0, TOES_BEND_MOST) + value(p + "toes")

    def lowered(self, hips, ankles):
        """Metres the pelvis comes down so both ankles are within REACH_MOST of a straight leg."""
        down = 0.0
        for hip, ankle in zip(hips, ankles):
            across = min(np.hypot(hip[0] - ankle[0], hip[2] - ankle[2]), REACH_MOST * self.leg)
            over = hip[1] - ankle[1] - np.sqrt((REACH_MOST * self.leg) ** 2 - across ** 2)
            # 0 up to -REACH_SOFT, the whole of it past +REACH_SOFT, a parabola between that meets both without a corner
            soft = 0.0 if over < -REACH_SOFT else over if over > REACH_SOFT else (over + REACH_SOFT) ** 2 / (4 * REACH_SOFT)
            down = max(down, soft)
        return down

    @staticmethod
    def arm(side, p, inward, value):
        """An arm's turns from the T-pose: down to the side, then ahead; `inward` +1 for the left (its middle is to its
        right)."""
        own = {
            side + "Shoulder": turned((AHEAD, -inward * value(p + "sh_up")), (UP, inward * value(p + "sh_fwd"))),
            side + "UpperArm": turned((ACROSS, value(p + "twist")), (AHEAD, inward * (90.0 - value(p + "out"))),
                                      (ACROSS, -value(p + "swing"))),
            side + "LowerArm": turned((ACROSS, 0.5 * value(p + "roll")), (UP, inward * value(p + "elbow"))),
            side + "Hand": turned((ACROSS, 0.5 * value(p + "roll")), (AHEAD, inward * value(p + "wr_down")), (UP, inward * value(p + "wr_in")))}
        curl = value(p + "curl")
        for finger, share in FINGERS:
            for bone, w in FINGER_BONES:
                own[side + finger + bone] = turned((AHEAD, inward * curl * share * w))
        for bone, w in THUMB_BONES:
            own[side + "Thumb" + bone] = turned((ACROSS, 0.8 * curl * w), (UP, -inward * curl * w))
        return own

    def turns_of(self, own):
        """Every joint's turn for the turns `own` (by name, in the figure's axes); the others keep their rest."""
        turns, globals_ = [], []
        for i, jt in enumerate(self.joints):
            parent = globals_[jt["parent"]] if jt["parent"] >= 0 else np.eye(3)
            local = jt["local"][:3, :3]
            turn = np.eye(3)
            if jt["name"] in own and self.index[jt["name"]] == i:
                carried = self.rest[jt["parent"]].T @ parent if jt["parent"] >= 0 else np.eye(3)
                turn = self.rest[i] @ own[jt["name"]] @ carried @ parent.T @ local.T
            turns.append(turn)
            globals_.append(turn @ local @ parent)
        return turns

    def driven(self):
        """The joints a pose writes: the body's, without the springs' (J_Sec), the eyes and the root."""
        return [i for i, jt in enumerate(self.joints) if self.index[jt["name"]] == i and jt["name"] != "Root" and
                jt["name"] and "J_Sec" not in jt["name"] and "Eye" not in jt["name"]]
