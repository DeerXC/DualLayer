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

    def test_a_move_goes_on_from_the_middle_of_another(self):
        sources = {"walk": keyed.Gait(WALK), "stand": keyed.still_pose({})}
        up = sources["up"] = keyed.Move({"enter": ["stand", 0.0], "leave": ["stand", 0.0], "seconds": 0.6,
                                         "keys": {"l_swing": [[0.3, 40.0]]}}, sources)
        down = keyed.Move({"enter": ["up", 0.2], "leave": ["stand", 0.0], "seconds": 0.4}, sources)
        h = 1e-4
        self.assertAlmostEqual(down.controls(0.0)["l_swing"], up.controls(0.2)["l_swing"], places=6)
        rate = (up.controls(0.2 + h)["l_swing"] - up.controls(0.2)["l_swing"]) / h
        self.assertGreater(rate, 50.0)                               # degrees a second: the arm is on its way ..
        self.assertAlmostEqual((down.controls(h)["l_swing"] - down.controls(0.0)["l_swing"]) / h, rate, delta=1.0)  # .. and stays so

    def test_paths(self):
        brake = keyed.body_path({"path": "brake", "speed": 4.0, "brake": 0.25})
        self.assertAlmostEqual(brake(1.0)[0], 0.5)
        self.assertEqual(brake(1.0)[1], 0.0)
        back = keyed.body_path({"path": "back", "speed": 4.0, "brake": 0.25})
        self.assertAlmostEqual(back(1.0)[1], -4.0)
        with self.assertRaises(keyed.KeyFileError):
            keyed.body_path({"path": "sideways"})

    def test_the_shipped_keys(self):
        cooked = {name: c for name, c, _ in keyed.cook_motion(self.rig, keyed.read_motion(ROOT / "data/motion/player.toml"))}
        graph = (ROOT / "data/motion/player.graph").read_text(encoding="utf-8")
        named = set(re.findall(r"^node .*clip=(\w+)", graph, re.M)) | {"idle_l", "idle_r", "walk", "run", "sprint", "fall"}
        self.assertEqual(named - set(cooked), set())
        self.assertGreater(cooked["sprint"]["loop"] / cooked["sprint"]["frames"], cooked["run"]["loop"] / cooked["run"]["frames"])
        thigh, shin = self.rig.index["leftUpperLeg"], self.rig.index["leftLowerLeg"]
        for name, c in cooked.items():
            for q, rise in zip(c["quats"][::3], c["rise"][::3]):
                turns = [np.eye(3)] * len(self.joints)
                for track, quat in zip(c["tracks"], q):
                    turns[self.rig.index[track]] = clips.rows_of(quat)
                g = clips.model_globals(self.joints, turns, rise)
                if name != "fall" and not name.startswith("jump"):
                    self.assertGreater(min(p[1] for s in ("left", "right") for p in self.sole(g, s)), -0.005, name)
                knee, ankle = (g[i][3] for i in (shin, self.rig.index["leftFoot"]))
                front = np.array([0, 0, 1.0]) @ self.rig.rest[thigh].T @ g[thigh][:3, :3]
                self.assertLess((ankle - knee) @ front, 0.02, name)      # the shin folds behind the thigh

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
