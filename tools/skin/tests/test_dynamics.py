"""test_dynamics.py - the weight of the keyed motion (tools/skin/dynamics.py), on the small figure of test_keyed.py.

    python -m unittest discover -s tools/skin/tests

A run keyed with its pelvis highest as the foot leaves is carried by nothing in the air; solved, the push is near 0 in the
flight and never a pull in the stand. The feet that stand and the frames that are held are
where they were keyed, a leg that pushes off is about as long, and no control is far from its keys.
"""
import pathlib
import sys
import unittest

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]

import dynamics  # noqa: E402
import keyed  # noqa: E402
import rig  # noqa: E402
from test_keyed import figure  # noqa: E402

RUN = {"seconds": 0.5, "speed": 3.6, "duty": 0.32, "contact": 0.26, "lift": 0.1, "land": -0.5,
       "swing": [[0.40, -0.42, 0.06], [0.55, -0.35, 0.28], [0.75, 0.10, 0.25], [0.90, 0.36, 0.09]],
       "body": {"hip_y": [[0.11, -0.10], [0.32, -0.05], [0.61, -0.10], [0.82, -0.05]], "hip_pitch": [[0.0, 10.0]]},
       "limb": {"x": [[0.0, 0.05]], "pitch": [[0.0, -8.0], [0.10, 0.0], [0.30, 45.0], [0.60, 60.0], [0.9, -8.0]],
                "swing": [[0.0, -30.0], [0.5, 25.0]], "elbow": [[0.0, 70.0]]}}


def push(body, fr, poses):
    """The acceleration of the centre of mass and gravity, every frame but the first and the last."""
    c = np.array([body.mass @ (body.weights(p) @ fr.turn[f].T + fr.place[f]) for f, p in enumerate(poses)])
    return (c[2:] - 2 * c[1:-1] + c[:-2]) * dynamics.FPS ** 2 + [0, dynamics.GRAVITY, 0]


class Weight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = dynamics.Body(rig.Rig(figure()))
        gait = keyed.Gait(RUN)
        n = int(round(1.5 * gait.seconds * dynamics.FPS))
        held = np.zeros(n, bool)
        held[:2] = held[-2:] = True
        cls.poses, cls.ahead, cls.held = [gait.controls(k / dynamics.FPS / gait.seconds) for k in range(n)], np.arange(n) * gait.speed / dynamics.FPS, held
        cls.frames = dynamics.Frames(cls.poses, np.stack([0.0 * cls.ahead, cls.ahead], -1), np.zeros(n), held)
        cls.solved = dynamics.solve(cls.body, cls.frames)

    def test_nothing_carries_it_in_the_air(self):
        inner = slice(3, -3)                                        # away from the held ends
        air = ~self.frames.down[1:-1][inner]
        before, after = (push(self.body, self.frames, q)[inner] for q in (self.frames.poses, self.solved))
        self.assertGreater(np.abs(before[air]).max(), 10.0)
        self.assertLess(np.abs(after[air]).mean(), 0.25 * np.abs(before[air]).mean())
        self.assertGreater(after[~air][:, 1].min(), -2.0)           # no foot that stands pulls it down
        self.assertGreater(after[~air][:, 1].max(), 1.8 * dynamics.GRAVITY)

    def test_the_way_in_the_world_changes_nothing(self):
        """The same run to the side of the world, the body turned with it, has the same weight."""
        aside = dynamics.Frames(self.poses, np.stack([self.ahead, 0.0 * self.ahead], -1), np.full(len(self.poses), np.pi / 2), self.held)
        for straight, turned in zip(self.solved, dynamics.solve(self.body, aside)):
            for k in dynamics.GIVE:
                self.assertAlmostEqual(straight.get(k, 0.0), turned.get(k, 0.0), delta=0.02)

    def test_the_keys_are_the_intention(self):
        for old, new in zip(self.frames.poses, self.solved):
            for p in ("l_", "r_"):
                if old[p + "y"] <= dynamics.DOWN_UNDER:
                    for k in ("x", "y", "z", "yaw"):
                        self.assertEqual(old.get(p + k, 0.0), new.get(p + k, 0.0))
            self.assertLess(abs(old["hip_y"] - new["hip_y"]), 0.07)
            self.assertLess(abs(old["hip_pitch"] - new["hip_pitch"]), 8.0)


if __name__ == "__main__":
    unittest.main()
