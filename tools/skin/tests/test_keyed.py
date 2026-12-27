"""Tests of the rig and the keyed motion (tools/skin/rig.py, keyed.py, clips.py), from the project root:
    python -m unittest discover -s tools/skin/tests

On a small figure whose joints have turned axes of their own: no controls but the arms' give the pose at rest; a foot is
where its controls put it, with its lowest point at the keyed height whatever its pitch; a foot out of reach brings the
pelvis down; a mirrored pose is the pose in a mirror; a turn of the pelvis carries the back along. The curves go through
their keys, a closed one without a corner at its seam. A gait's standing foot goes back at its speed. A move starts and
ends in the pose and at the speed of what it names, and a foot with two equal keys stands still in the world while the
body moves and turns over it. The shipped keys (data/motion/player.toml) cook for the figure, every clip of the shipped
graph among them, no foot under the ground and no knee turned back; a wrong key file is refused with the motion's name.
The clip file reads back as written.
"""
import pathlib
import re
import sys
import tempfile
import tomllib
import unittest

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))

import clips  # noqa: E402
import keyed  # noqa: E402
import rig  # noqa: E402

ACROSS, UP, AHEAD = rig.ACROSS, rig.UP, rig.AHEAD


def figure():
    """The joints of a small humanoid in a T-pose, 1.5 m tall, each with axes of its own at rest."""
    places = {"hips": (None, (0, 0.86, 0)), "spine": ("hips", (0, 0.92, 0)), "chest": ("spine", (0, 1.02, 0)),
              "upperChest": ("chest", (0, 1.12, 0)), "neck": ("upperChest", (0, 1.24, 0)), "head": ("neck", (0, 1.31, 0))}
    for side, s in (("left", -1), ("right", 1)):
        places.update({side + "UpperLeg": ("hips", (0.07 * s, 0.82, 0)), side + "LowerLeg": (side + "UpperLeg", (0.07 * s, 0.46, 0.005)),
                       side + "Foot": (side + "LowerLeg", (0.07 * s, 0.08, -0.01)), side + "Toes": (side + "Foot", (0.07 * s, 0.02, 0.10)),
                       side + "Shoulder": ("upperChest", (0.02 * s, 1.20, 0)), side + "UpperArm": (side + "Shoulder", (0.09 * s, 1.20, 0)),
                       side + "LowerArm": (side + "UpperArm", (0.30 * s, 1.20, 0)), side + "Hand": (side + "LowerArm", (0.50 * s, 1.20, 0))})
    names, joints, globals_ = list(places), [], []
    for i, (name, (parent, place)) in enumerate(places.items()):
        rows = clips.turn_about(UP, 17.0 * i) @ clips.turn_about(ACROSS, 31.0 * i)
        g = np.vstack([rows, np.array(place, float)])
        up = names.index(parent) if parent else -1
        local = g if up < 0 else np.vstack([rows @ globals_[up][:3, :3].T, (g[3] - globals_[up][3]) @ globals_[up][:3, :3].T])
        globals_.append(g)
        joints.append({"parent": up, "name": name, "local": local, "inverse": np.vstack([rows.T, -g[3] @ rows.T])})
    return joints


class OnTheFigure(unittest.TestCase):
    def setUp(self):
        self.joints = figure()
        self.rig = rig.Rig(self.joints)

    def globals_of(self, controls):
        turns, rise, side, _ = self.rig.pose(controls)
        g = clips.model_globals(self.joints, turns, rise)
        return [np.vstack([m[:3, :3], m[3] + [side, 0, 0]]) for m in g]

    def place(self, g, name):
        return g[self.rig.index[name]][3]

    def sole(self, g, side):
        """The heel, the ball and the tip of the toes of a posed foot."""
        i, t = self.rig.index[side + "Foot"], self.rig.index[side + "Toes"]
        turn = self.rig.rest[i].T @ g[i][:3, :3]
        ball = g[i][3] + self.rig.ball @ turn
        return [g[i][3] + self.rig.heel @ turn, ball, ball + np.array([0, 0, rig.TOE_LENGTH]) @ self.rig.rest[t].T @ g[t][:3, :3]]


class Rig(OnTheFigure):
    def test_a_foot_is_where_it_is_put(self):
        for pitch in (-25.0, 0.0, 20.0, 55.0):
            with self.subTest(pitch=pitch):
                g = self.globals_of({"hip_y": -0.10, "l_x": -0.05, "l_z": 0.12, "l_y": 0.0, "l_pitch": pitch})
                heel, ball, tip = self.sole(g, "left")
                self.assertAlmostEqual(min(heel[1], ball[1], tip[1]), 0.0, places=3)
                self.assertAlmostEqual(ball[0], -0.05, places=6)
                self.assertAlmostEqual(ball[2], 0.12, places=6)

    def test_out_of_reach_brings_the_pelvis_down(self):
        g = self.globals_of({"l_z": 0.40, "r_z": 0.10})
        self.assertLess(self.place(g, "hips")[1], 0.86 - 0.02)
        self.assertAlmostEqual(self.sole(g, "left")[1][2], 0.40, places=3)
        near = [self.rig.pose({"l_z": z, "r_z": 0.10})[1] for z in np.arange(0.0, 0.5, 0.005)]
        self.assertLess(np.abs(np.diff(near, 2)).max(), 1.0e-3)     # and no corner on the way

    def test_mirror(self):
        c = {"hip_x": 0.02, "hip_y": -0.05, "hip_yaw": 12, "hip_roll": 5, "sp_yaw": -9, "l_x": -0.08, "l_z": 0.2, "l_yaw": -8,
             "l_pitch": 10, "r_z": -0.1, "l_swing": 30, "r_out": 25, "l_elbow": 60}
        a, b = self.globals_of(c), self.globals_of(rig.mirrored(c))
        for name in ("hips", "head", "leftFoot", "leftLowerLeg", "rightHand", "leftHand"):
            twin = name.replace("left", "~").replace("right", "left").replace("~", "right")
            self.assertTrue(np.allclose(self.place(a, name) * [-1, 1, 1], self.place(b, twin), atol=1e-6), name)

    def test_the_arms_hang_and_swing_ahead(self):
        g = self.globals_of({"l_out": 5, "r_out": 5, "r_swing": 40})
        self.assertLess(self.place(g, "leftHand")[1], 0.85)
        self.assertGreater(self.place(g, "rightHand")[2], 0.2)

    def test_a_hand_is_where_it_is_put(self):
        """The wrist from the hips or the chest, on both sides, however the body is turned; the roll of the palm moves nothing."""
        body = {"hip_yaw": 20.0, "hip_y": -0.03, "sp_pitch": 25.0, "sp_yaw": -30.0, "sp_roll": 8.0}
        for side, p, sign in rig.SIDES:
            for name, anchor, place in (("on_", "hips", (0.12 * sign, 0.1, 0.12)), ("at_", "upperChest", (0.06 * sign, -0.12, 0.2))):
                put = {p + name + axis: v for axis, v in zip("xyz", place)}
                for roll in (0.0, 80.0):
                    g = self.globals_of({**body, **put, p + "lift": 30.0, p + "back": 10.0, p + "roll": roll})
                    at = self.rig.index[anchor]
                    frame = self.rig.rest[at].T @ g[at][:3, :3]
                    np.testing.assert_allclose(g[self.rig.index[side + "Hand"]][3], g[at][3] + np.array(place) @ frame, atol=1e-6)

    def test_a_put_hand_has_a_twin(self):
        pose = {"r_on_x": 0.2, "r_on_y": 0.08, "r_on_z": 0.03, "r_lift": 60.0, "r_back": 25.0, "r_roll": -50.0, "r_wr_in": 20.0,
                "r_wr_down": 10.0}
        g, m = self.globals_of(pose), self.globals_of(rig.mirrored(pose))
        for joint in ("LowerArm", "Hand"):
            np.testing.assert_allclose(m[self.rig.index["left" + joint]][3],
                                       g[self.rig.index["right" + joint]][3] * [-1, 1, 1], atol=1e-6)

    def test_a_lean_goes_ahead_whatever_the_twist(self):
        for yaw in (-30.0, 0.0, 30.0):
            head = self.place(self.globals_of({"hip_yaw": yaw, "hip_pitch": 20}), "head")
            self.assertAlmostEqual(head[0], 0.0, places=6)
            self.assertGreater(head[2], 0.1)


class Curves(unittest.TestCase):
    def test_closed(self):
        for keys in ([[0.1, 2.0], [0.4, -1.0], [0.7, 3.0]], [[0.9, 1.0], [0.3, 4.0]], [[0.5, 7.0]]):
            c = keyed.closed_curve(keys)
            for t, v in keys:
                self.assertAlmostEqual(float(c(t)), v)
            x = np.array([c(t) for t in np.arange(-0.02, 1.02, 0.001)])
            self.assertLess(np.abs(np.diff(x, 2)).max(), 1e-3)      # the seam and the keys have no corner

    def test_open(self):
        c = keyed.open_curve([0.0, 0.2, 0.5], [1.0, 3.0, 2.0], 4.0, 0.0)
        self.assertAlmostEqual(float(c(0.2)), 3.0)
        self.assertAlmostEqual((c(1e-5) - c(0.0)) / 1e-5, 4.0, places=2)
        self.assertEqual(float(c(9.0)), 2.0)
        with self.assertRaises(keyed.KeyFileError):
            keyed.open_curve([0.0, 0.0], [1.0, 2.0])


WALK = {"seconds": 1.0, "speed": 1.2, "duty": 0.6, "contact": 0.3, "swing": [[0.8, 0.0, 0.05]],
        "body": {"hip_y": [[0.1, -0.05], [0.35, -0.02], [0.6, -0.05], [0.85, -0.02]]},
        "limb": {"x": [[0.0, 0.05]], "swing": [[0.0, -20], [0.5, 20]]}}


class Motion(OnTheFigure):
    def test_the_standing_foot_goes_with_the_ground(self):
        g = keyed.Gait(WALK)
        a, b = g.controls(0.2), g.controls(0.3)
        self.assertAlmostEqual(a["l_z"] - b["l_z"], 0.1 * g.metres)
        self.assertEqual(a["l_y"], 0.0)
        self.assertAlmostEqual(g.controls(0.7)["r_z"], a["l_z"])     # the right side half a loop later
        self.assertAlmostEqual(g.controls(0.7)["r_x"], -a["l_x"])

    def test_a_gait_on_a_ramp(self):
        level, ramp = keyed.Gait(WALK), keyed.Gait(dict(WALK, grade=0.5))
        for p in np.linspace(0.0, 0.95, 20):
            a, b = level.controls(p), ramp.controls(p)
            for foot in ("l_", "r_"):
                self.assertAlmostEqual(b[foot + "y"], a[foot + "y"] + 0.5 * a[foot + "z"])    # over the body's feet
                self.assertAlmostEqual(b[foot + "over"], a[foot + "y"])                       # over the ramp there

    def test_the_way_of_a_move(self):
        stand = {"stand": keyed.still_pose({"hip_y": -0.01})}
        data = {"enter": ["stand", 0.0], "leave": ["stand", 0.0], "seconds": 0.6, "path": "brake", "speed": 1.2, "brake": 0.3,
                "way": 90.0, "keys": {}, "feet": {"r": [[0.2, 0.3, 0.1, 0.0, 0.0, 0.0], [0.4, 0.3, 0.1, 0.0, 0.0, 0.0]]}}
        m = keyed.Move(data, stand)
        for t in (0.2, 0.3, 0.4):                                    # the body goes to its right, the foot stays
            c = m.controls(t)
            self.assertAlmostEqual(c["r_x"] + m.path(t)[0], 0.3)
            self.assertAlmostEqual(c["r_z"], 0.1)
        self.assertTrue(m.twin)
        self.assertFalse(keyed.Move(dict(data, twin=False), stand).twin)

    def test_a_hand_put_within_a_move_is_free_at_its_ends(self):
        stand = {"stand": keyed.still_pose({"hip_y": -0.01})}
        m = keyed.Move({"enter": ["stand", 0.0], "leave": ["stand", 0.0], "seconds": 1.0, "keys": {
            "l_put": [[0.3, 1.0], [0.6, 1.0]], "l_at_x": [[0.3, -0.1]], "l_at_y": [[0.3, 0.0]], "l_at_z": [[0.3, 0.15]]}}, stand)
        for t in (0.0, 1.0):
            self.assertAlmostEqual(m.controls(t)["l_put"], 0.0)
        self.assertAlmostEqual(m.controls(0.3)["l_put"], 1.0)

    def test_a_move_joins_its_ends(self):
        sources = {"walk": keyed.Gait(WALK), "stand": keyed.still_pose({"hip_y": -0.01, "l_z": 0.1, "r_z": 0.12})}
        m = keyed.Move({"enter": ["walk", 0.0], "leave": ["stand", 0.0], "seconds": 0.6, "path": "brake", "speed": 1.2,
                        "brake": 0.3, "turn": [[0.0, 0.0], [0.6, 90.0]], "keys": {"hip_y": [[0.2, -0.08]]},
                        "feet": {"r": [[0.2, 0.05, 0.4, 0.0, 0.0, 0.0], [0.4, 0.05, 0.4, 0.0, 0.0, 0.0]]}}, sources)
        walk, stand = sources["walk"].controls(0.0), sources["stand"].controls(0.0)
        first, last = m.controls(0.0), m.controls(0.6)
        for k in walk:
            self.assertAlmostEqual(first[k], walk[k], places=6, msg=k)
        for k in stand:
            self.assertAlmostEqual(last[k], stand[k], places=6, msg=k)
        h = 1e-4                                                     # .. and leaves the walk at its speed
        rate = (m.controls(h)["hip_y"] - first["hip_y"]) / h
        self.assertAlmostEqual(rate, (sources["walk"].controls(h)["hip_y"] - walk["hip_y"]) / h, places=2)
        spots = []
        for t in (0.2, 0.27, 0.33, 0.4):                             # the planted foot in the world
            c, yaw = m.controls(t), np.radians(m.turn(t))
            spots.append((c["r_x"] * np.cos(yaw) + c["r_z"] * np.sin(yaw),
                          m.path(t)[0] - c["r_x"] * np.sin(yaw) + c["r_z"] * np.cos(yaw)))
        self.assertTrue(np.allclose(spots, (0.05, 0.4), atol=1e-6))

    def test_paths(self):
        brake = keyed.body_path({"path": "brake", "speed": 4.0, "brake": 0.25})
        self.assertAlmostEqual(brake(1.0)[0], 0.5)
        self.assertEqual(brake(1.0)[1], 0.0)
        back = keyed.body_path({"path": "back", "speed": 4.0, "brake": 0.25})
        self.assertAlmostEqual(back(1.0)[1], -4.0)
        with self.assertRaises(keyed.KeyFileError):
            keyed.body_path({"path": "sideways"})

    def test_the_shipped_keys(self):
        motion = keyed.read_motion(ROOT / "data/motion/player.toml")
        cooked = {name: c for name, c, _ in keyed.cook_motion(self.rig, motion)}
        graph = (ROOT / "data/motion/player.graph").read_text(encoding="utf-8")
        named = set(re.findall(r"^node .*clip=(\w+)", graph, re.M)) | {"idle_l", "idle_r", "walk", "run", "sprint"}
        self.assertEqual(named - set(cooked), set())
        self.assertGreater(cooked["sprint"]["loop"] / cooked["sprint"]["frames"], cooked["run"]["loop"] / cooked["run"]["frames"])
        thigh, shin = self.rig.index["leftUpperLeg"], self.rig.index["leftLowerLeg"]
        for name, c in cooked.items():
            for q, rise in zip(c["quats"][::3], c["rise"][::3]):
                turns = [np.eye(3)] * len(self.joints)
                for track, quat in zip(c["tracks"], q):
                    turns[self.rig.index[track]] = clips.rows_of(quat)
                g = clips.model_globals(self.joints, turns, rise)
                if not name.startswith("fall") and name != "climb":  # on a ladder the feet hold rungs, which pass under her as she rises
                    # over the ground; on a stair over its ramp under the ball of the foot (the sole is level there, and the
                    # game puts it on the tread)
                    grade = getattr(motion.get(name), "grade", 0.0)
                    for s in ("left", "right"):
                        sole = self.sole(g, s)
                        self.assertGreater(min(p[1] for p in sole), grade * sole[1][2] - (0.012 if grade else 0.005), name)
                knee, ankle = (g[i][3] for i in (shin, self.rig.index["leftFoot"]))
                front = np.array([0, 0, 1.0]) @ self.rig.rest[thigh].T @ g[thigh][:3, :3]
                self.assertLess((ankle - knee) @ front, 0.02, name)      # the shin folds behind the thigh

    def test_the_keys_of_the_people(self):
        """Whoever stands in data/stands.tsv and has keys: a loop of the name of every idle there and one to talk in, and beside them
        only the acts that leave one of these (stand_1, stand_ask), the scenes of data/ending.tsv and what a beat asks of the singer
        (stage=NAME); the feet still and no sole under the floor."""
        rows = [line.split("\t") for line in (ROOT / "data/stands.tsv").read_text(encoding="utf-8").splitlines()
                if line and not line.startswith("#")]
        idles = {}
        for row in rows:
            idles.setdefault(row[0], set()).add(row[4].strip())
        scenes = {line.split("\t")[4].split(":")[0] for line in (ROOT / "data/ending.tsv").read_text(encoding="utf-8").splitlines()
                  if line.startswith("figure\t")}
        scenes |= set(re.findall(r"\bstage=(\w+)", (ROOT / "data/beats.tsv").read_text(encoding="utf-8")))
        for person in ("teru", "suzu", "kochi", "gou"):
            file = ROOT / "data/motion" / (person + ".toml")
            motion, keys = keyed.read_motion(file), tomllib.loads(file.read_text(encoding="utf-8"))
            wanted = {n for idle in idles[person] for n in (*idle.split(":"), {"stand": "talk", "sit": "sit_talk"}[idle.split(":")[0]])}
            acts = {n for n in motion if re.fullmatch("(%s)_([0-9]|ask|answer)" % "|".join(sorted(wanted)), n)}
            self.assertEqual(set(motion) - acts - scenes, wanted, person)
            for name, clip, _ in keyed.cook_motion(self.rig, motion):
                feet = []
                for f in range(0, clip["frames"], 20):
                    turns = [np.eye(3)] * len(self.joints)
                    for track, quat in zip(clip["tracks"], clip["quats"][f]):
                        turns[self.rig.index[track]] = clips.rows_of(quat)
                    g = clips.model_globals(self.joints, turns, clip["rise"][f])
                    self.assertGreater(min(p[1] for s in ("left", "right") for p in self.sole(g, s)), -0.005, name)
                    feet.append([self.place(g, s + "Toes") + [clip["side"][f], 0, 0] for s in ("left", "right")])
                rolls = "feet" in keys.get("move", {}).get(name, {})          # up on the ball, which the joint of the toes goes round
                self.assertLess(np.ptp(feet, axis=0).max(), 0.012 if rolls else 0.002, person + " " + name)

    def test_a_loop_of_their_own(self):
        """A stand with `:NAME` in data/stands.tsv: the keys of the model that data/cast.tsv gives them have that loop."""
        rows = lambda name: [line.split("\t") for line in (ROOT / "data" / name).read_text(encoding="utf-8").splitlines()
                             if line and not line.startswith("#")]
        models = {row[0]: pathlib.PurePosixPath(row[1]).stem for row in rows("cast.tsv")}
        own = [(row[0], row[4].split(":")[1]) for row in rows("stands.tsv") if ":" in row[4]]
        self.assertGreater(len(own), 0)
        for person, loop in own:
            self.assertIn(loop, self.motions_of(models[person]), person)

    def motions_of(self, model):
        """The names of a model's motions: in its look, when tools/skin/person.py put it together out of the motions of others."""
        look = ROOT / "data/character" / (model + ".toml")
        own = tomllib.loads(look.read_text(encoding="utf-8")).get("motion") if look.is_file() else None
        if own:
            return {name for _, names in own["clips"] for name in names.split(",")}
        return set(keyed.read_motion(ROOT / "data/motion" / (model + ".toml")))

    def test_a_leg_in_the_air_is_settled(self):
        t = np.linspace(0.0, 1.0, 40)
        snap = np.radians(np.where(t < 0.5, 0.0, 80.0))              # a thigh that is up within one frame
        turns = np.stack([np.sin(snap / 2), 0 * t, 0 * t, np.cos(snap / 2)], 1)
        hold = np.ones(40)
        hold[:8] = hold[-8:] = keyed.STANDS_HOLD
        out = keyed.settled(turns, hold, False)
        angle = np.degrees(2.0 * np.arctan2(out[:, 0], out[:, 3]))
        self.assertLess(np.abs(np.diff(angle)).max(), 16.0)
        self.assertLess(np.abs(angle[:8]).max(), 0.01)               # while the foot stands, as it was
        self.assertLess(np.abs(angle[-8:] - 80.0).max(), 0.01)

    def test_no_thigh_snaps(self):
        """Degrees a second of a thigh over the hips; a sprinter's is about 800."""
        for name, c, _ in keyed.cook_motion(self.rig, keyed.read_motion(ROOT / "data/motion/player.toml")):
            quats = np.array(c["quats"])
            for side in ("left", "right"):
                q = quats[:, c["tracks"].index(side + "UpperLeg")]
                turn = 2.0 * np.degrees(np.arccos(np.clip(np.abs((q[1:] * q[:-1]).sum(1)), 0.0, 1.0)))
                self.assertLess(turn.max() * keyed.FPS, 1100.0, name)

    def test_a_hand_goes_to_its_place(self):
        """From an arm that hangs to a hand put somewhere: the ends are those poses, and the wrist goes there without a jump."""
        loops = {"free": keyed.still_pose({"l_swing": 10.0, "l_elbow": 25.0}),
                 "held": keyed.still_pose({"l_at_x": 0.0, "l_at_y": -0.1, "l_at_z": 0.28, "l_lift": 40.0})}
        move = keyed.Move({"enter": ["free", 0.0], "leave": ["held", 0.0], "seconds": 1.0}, loops)
        hand = [self.place(self.globals_of(move.controls(t)), "leftHand") for t in np.arange(0.0, 1.001, 1.0 / 60.0)]
        for at, name in ((0, "free"), (-1, "held")):
            np.testing.assert_allclose(hand[at], self.place(self.globals_of(loops[name].controls(0.0)), "leftHand"), atol=1e-6)
        self.assertLess(np.linalg.norm(np.diff(hand, axis=0), axis=1).max(), 0.03)

    def test_the_embrace(self):
        """Both parts last as long and leave for loops of one length; Nagi comes the metres of her step nearer."""
        parts = [keyed.read_motion(ROOT / "data/motion" / ("embrace_%s.toml" % who)) for who in ("nagi", "sora")]
        for name in ("embrace_in", "embrace"):
            self.assertEqual(parts[0][name].seconds, parts[1][name].seconds)
        step = parts[0]["embrace_in"].path
        self.assertEqual(step(0.0), (0.0, 0.0))
        self.assertAlmostEqual(step(3.6)[0], 0.47)
        self.assertNotIn("idle_l", parts[0])                    # of the file it goes on from: not cooked again

    def test_a_loop_like_that_of_another_file(self):
        base = '[loop.stand]\nseconds = 2.0\n[loop.stand.keys]\nhip_y = [[0, 0.01]]\nl_on_z = [[0, -0.1]]\n'
        with tempfile.TemporaryDirectory() as folder:
            (pathlib.Path(folder) / "a.toml").write_text(base, encoding="utf-8")
            path = pathlib.Path(folder) / "b.toml"
            path.write_text('from = "a.toml"\n[loop.stand]\nlike = "stand"\n[loop.stand.keys]\nl_on_z = [[0, 0.2]]\n', encoding="utf-8")
            controls = keyed.read_motion(path)["stand"].controls(0.3)
            self.assertAlmostEqual(controls["hip_y"], 0.01)
            self.assertAlmostEqual(controls["l_on_z"], 0.2)
            path.write_text('from = "a.toml"\n[loop.stand]\nlike = "stood"\n', encoding="utf-8")
            with self.assertRaisesRegex(keyed.KeyFileError, "stand.*stood"):
                keyed.read_motion(path)

    def test_the_hands_in_wide_sleeves_are_seen(self):
        """A sleeve hangs past a hand behind the back, and is empty from the front (data/motion/suzu_stage.toml)."""
        dress = keyed.read_motion(ROOT / "data/motion/suzu_stage.toml")
        for name in ("stand", "talk"):
            for phase in np.linspace(0.0, 1.0, 40, endpoint=False):
                controls = dress[name].controls(phase)
                for side in "lr":
                    ahead = controls.get(side + "_on_z", controls.get(side + "_at_z"))
                    self.assertGreater(ahead, 0.12, (name, side, phase))

    def test_a_wrong_file_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "m.toml"
            path.write_text('[move.hop]\nenter = ["nowhere", 0.0]\nleave = ["nowhere", 0.0]\nseconds = 1.0\n', encoding="utf-8")
            with self.assertRaisesRegex(keyed.KeyFileError, "hop.*nowhere"):
                keyed.read_motion(path)


class File(unittest.TestCase):
    def test_round_trip(self):
        rng = np.random.default_rng(5)
        quats = [[q / np.linalg.norm(q) for q in rng.normal(size=(2, 4))] for _ in range(3)]
        clip = {"frames": 3, "fps": 60.0, "loop": 1.5, "sync": 2, "tracks": ["hips", "leftUpperLeg"], "rise": [0.0, -0.02, 0.01],
                "side": [0.01, 0.0, -0.03], "travel": [0.0, 0.1, 0.25], "heading": [0.0, -0.5, -1.0], "quats": quats}
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "c.dla"
            clips.write_dla([("walk", clip)], path)
            (name, back), = clips.read_dla(path)
        self.assertEqual((name, back["tracks"], back["frames"], back["sync"]), ("walk", clip["tracks"], 3, 2))
        for k in ("loop", "rise", "side", "travel", "heading", "quats"):
            self.assertTrue(np.allclose(back[k], clip[k], atol=1e-6), k)

    def test_quaternion_there_and_back(self):
        for degrees in (0.0, 40.0, 179.0, -120.0):
            rows = clips.turn_about(ACROSS, degrees) @ clips.turn_about(AHEAD, 25.0)
            self.assertTrue(np.allclose(clips.rows_of(clips.quaternion_of(rows)), rows, atol=1e-9))


if __name__ == "__main__":
    unittest.main()
