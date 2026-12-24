"""Unit tests of the motion review (tools/skin/review.py). Run: python -m unittest discover -s tools/skin/tests"""
import pathlib
import sys
import tomllib
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import review

HEIGHT = 2.0
NAMES = ["feet", "hips", "neck", "head", "upperChest", "gaze"] + [
    side + part for side in ("left", "right")
    for part in ("UpperLeg", "LowerLeg", "Foot", "Toes", "UpperArm", "LowerArm", "Hand", "MiddleProximal")]


def runner(frames=120, cycle=40, bounce=0.0, sway=0.0, yaw=0.0):
    """A figure of sticks that runs along its heading `yaw`; the head goes up and down by `bounce`, across by `sway`."""
    f = np.arange(frames)
    turn = 2 * np.pi * f / cycle
    zero = np.zeros(frames)
    at = {"feet": (zero, zero, zero), "hips": (zero, zero + 1.0, zero), "neck": (zero, zero + 1.5, zero + 0.1),
          "head": (0.5 * sway * np.sin(turn), 1.6 + 0.5 * bounce * np.cos(2 * turn), zero), "upperChest": (zero, zero + 1.4, zero)}
    for side, sign, late in (("left", -1, 0.0), ("right", 1, np.pi)):
        swing = np.sin(turn + late)
        at[side + "UpperLeg"] = (zero + sign * 0.1, zero + 1.0, 0.02 * swing)
        at[side + "LowerLeg"] = (zero + sign * 0.1, zero + 0.5, 0.2 * swing)
        at[side + "Foot"] = (zero + sign * 0.03, 0.1 + np.maximum(0.0, 0.2 * np.cos(turn + late)), 0.3 * swing)
        at[side + "Toes"] = (zero + sign * 0.03, 0.02 + zero, 0.12 + 0.3 * swing)
        at[side + "UpperArm"] = (zero + sign * 0.2, zero + 1.4, -0.03 * swing)
        at[side + "LowerArm"] = (zero + sign * 0.25, zero + 1.1, -0.1 * swing)
        at[side + "Hand"] = (zero + sign * 0.2, zero + 1.1, 0.25 - 0.1 * swing)
        at[side + "MiddleProximal"] = (zero + sign * 0.2, 1.1 + 0.01 * swing, 0.33 - 0.1 * swing)
    s, c = np.sin(yaw), np.cos(yaw)
    ahead = 0.07 * f
    joints = {}
    for name, (x, y, z) in at.items():
        z = z + ahead
        joints[name] = np.stack([c * x + s * z, y, -s * x + c * z], 1)
    joints["gaze"] = np.stack([zero + s, zero, zero + c], 1)
    return {"frame": f, "yaw": zero + yaw, "speed": zero + 4.2, "cycle": (f / cycle) % 1.0, "node": ["ground"] * frames,
            "joints": joints}


class Review(unittest.TestCase):
    def test_the_heading_does_not_matter(self):
        a = review.gait_measures(runner(bounce=0.08, sway=0.02), HEIGHT)
        b = review.gait_measures(runner(bounce=0.08, sway=0.02, yaw=1.1), HEIGHT)
        for name in a:
            self.assertAlmostEqual(a[name], b[name], places=4, msg=name)

    def test_the_head_is_measured_in_parts_of_the_height(self):
        m = review.gait_measures(runner(bounce=0.08, sway=0.02), HEIGHT)
        self.assertAlmostEqual(m["head_bounce"], 4.0, delta=0.1)
        self.assertAlmostEqual(m["head_sway"], 1.0, delta=0.05)
        self.assertAlmostEqual(m["cycle_seconds"], 40 / 60)

    def test_a_snap_is_found(self):
        trace = runner()
        calm = review.sharp_measures(trace)["head_sharp"]
        trace["joints"]["head"][60:] += [0.05, 0.0, 0.0]
        self.assertLess(calm, 0.1)
        self.assertGreater(review.sharp_measures(trace)["head_sharp"], 4.9)

    def test_later_goes_round_the_cycle(self):
        p = np.arange(64) / 64
        wave = lambda peak: np.cos(2 * np.pi * (p - peak))
        self.assertAlmostEqual(review.later(wave(0.95), wave(0.05)), 0.1, places=6)
        self.assertAlmostEqual(review.later(wave(0.05), wave(0.95)), -0.1, places=6)

    def test_a_trace_is_read_as_the_game_writes_it(self):
        path = pathlib.Path(self.id() + ".tsv")
        path.write_text("frame\tfeet.x\tfeet.y\tfeet.z\tyaw\tspeed\tnode\tcycle\thips.x\thips.y\thips.z\n"
                        "7\t1\t2\t3\t0.5\t4.4\tstop_l\t0.25\t1\t3\t3\n", encoding="utf-8")
        try:
            t = review.read_trace(path)
        finally:
            path.unlink()
        self.assertEqual((t["frame"][0], t["node"][0], t["cycle"][0]), (7, "stop_l", 0.25))
        self.assertEqual(list(review.in_body(t)["hips"][0]), [0.0, 1.0, 0.0])

    def test_a_foot_pulled_over_the_ground_is_measured(self):
        trace = runner()
        for side in ("left", "right"):
            trace["joints"][side + "Toes"] = np.tile([0.0, 0.04, 0.0], (len(trace["frame"]), 1))
        self.assertAlmostEqual(review.feet_drag(trace), 0.0, places=6)
        trace["joints"]["leftToes"][20:, 2] += np.minimum(np.arange(len(trace["frame"]) - 20) * 0.03, 0.30)
        self.assertAlmostEqual(review.feet_drag(trace), 30.0, places=6)
        trace["joints"]["leftToes"][20:32, 1] += 0.05  # the same way in the air is a step
        self.assertLess(review.feet_drag(trace), 4.0)

    def test_the_keys_of_a_scene_moved(self):
        self.assertEqual(review.moved(["60 down W", "150 up W"], 5), ["60 down W", "155 up W"])

    def test_every_limit_of_the_standard_is_a_measure(self):
        standard = tomllib.loads(review.SCENES.read_text(encoding="utf-8"))
        known = {kind: measure(runner(), HEIGHT) for kind, measure in review.MEASURE.items()}
        known["change"]["feet_drag"] = review.feet_drag(runner())  # from more than one trace (main)
        for name, scene in standard["scene"].items():
            for limit, (low, high) in {**standard.get(scene["kind"], {}), **scene.get("limits", {})}.items():
                self.assertIn(limit, known[scene["kind"]], name)
                self.assertLess(low, high, name + " " + limit)


if __name__ == "__main__":
    unittest.main()
