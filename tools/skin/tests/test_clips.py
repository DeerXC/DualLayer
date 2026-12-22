"""Tests of the clip cooker (tools/skin/clips.py), from the project root:  python -m unittest discover -s tools/skin/tests

They build a small source skeleton (as clipdump.py writes it, in Blender's space, scaled as the FBX importer leaves
it) and a small target skeleton (as cook.read_dls returns it) whose joints have other axes than the source's: a clip
at rest gives no turn and no rise; a world turn of a source bone gives the target joint the same world turn whatever
its own axes; Blender's left (+X) is the game's left (-X) and its front (-Y) the game's front (+Z); a quaternion turns
back into the same rotation (as DirectXMath reads it); the speed of a sliding foot is measured; a repeated last frame
is dropped; a correction turns a joint round the figure's own axis and an empty one changes nothing; a move's crouch
made shallower keeps its ankle, a bend and no corner; the style's
scale keeps a share of a joint's swing round its mean and its sway rolls the hips with the loop while the foot on the
ground stays; a move's heading
follows the whole body, counts past half a circle and comes out of the pose, its travel is scaled and never goes back;
the file reads back as written.
"""
import pathlib
import sys
import tempfile
import unittest

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import clips  # noqa: E402

C = clips.BLENDER_TO_GAME


def turn_about(axis, degrees):
    """A rotation for row vectors round a unit axis (any handedness consistent with rows_of)."""
    a = np.radians(degrees) / 2.0
    q = np.append(np.array(axis, float) * np.sin(a), np.cos(a))
    return clips.rows_of(q / np.linalg.norm(q))


def blender_matrix(rows, place, scale=0.01):
    """The Blender world matrix (column vectors, scaled as the importer's centimetres) whose rotation_rows is `rows`
    and whose game_point is `place`."""
    m = np.eye(4)
    m[:3, :3] = C.T @ rows.T @ C * scale
    m[:3, 3] = C.T @ np.array(place, float)
    return m.tolist()


# the target: hips at 1 m, a left leg of two 0.45 m bones; each joint with turned axes of its own (as VRoid's)
TARGET = [("hips", -1, (0.0, 1.0, 0.0), turn_about((0, 1, 0), 30)),
          ("leftUpperLeg", 0, (-0.1, 1.0, 0.0), turn_about((1, 0, 0), 50)),
          ("leftLowerLeg", 1, (-0.1, 0.55, 0.0), turn_about((0, 0, 1), -70)),
          ("leftFoot", 2, (-0.1, 0.1, 0.0), np.eye(3))]

# the same with a right leg and toes, 0.12 m ahead of each ankle
TWO_LEGS = TARGET + [("leftToes", 3, (-0.1, 0.02, 0.12), np.eye(3)),
                     ("rightUpperLeg", 0, (0.1, 1.0, 0.0), turn_about((1, 0, 0), 50)),
                     ("rightLowerLeg", 5, (0.1, 0.55, 0.0), turn_about((0, 0, 1), 70)),
                     ("rightFoot", 6, (0.1, 0.1, 0.0), np.eye(3)),
                     ("rightToes", 7, (0.1, 0.02, 0.12), np.eye(3))]


def target_joints(table=TARGET):
    globals_, joints = [], []
    for name, parent, place, rows in table:
        g = np.vstack([rows, place])
        inverse = np.vstack([rows.T, -np.array(place) @ rows.T])
        if parent < 0:
            local = g
        else:
            pg = globals_[parent]
            local = np.vstack([rows @ pg[:3, :3].T, (np.array(place) - pg[3]) @ pg[:3, :3].T])
        globals_.append(g)
        joints.append({"parent": parent, "name": name, "local": local, "inverse": inverse})
    return joints


def source_dump(frames, leg_turn=None, hips_rise=0.0, repeat_last=False):
    """Mixamo's Hips, LeftUpLeg, LeftLeg in a T-pose with axes unlike the target's; the upper leg turned in the world
    by leg_turn(frame) (rows, game space), the hips lifted by hips_rise metres in every frame."""
    rest = {"Hips": (turn_about((0, 0, 1), 90), (0, 1.04, 0)), "LeftUpLeg": (turn_about((0, 1, 0), -40), (-0.09, 1.0, 0)),
            "LeftLeg": (turn_about((1, 1, 0), 120), (-0.09, 0.55, 0))}
    bones = []
    for name, parent in (("Hips", ""), ("LeftUpLeg", "Hips"), ("LeftLeg", "LeftUpLeg")):
        rows, place = rest[name]
        poses = []
        for f in range(frames):
            d = leg_turn(f) if leg_turn and name != "Hips" else np.eye(3)
            p = np.array(place, float)
            if name == "Hips":
                p = p + [0, hips_rise, 0]
            elif name == "LeftLeg":
                hip = np.array(rest["LeftUpLeg"][1])
                p = hip + (p - hip) @ d
            poses.append(blender_matrix(rows @ d, p))
        if repeat_last:
            poses.append(poses[0])
        bones.append({"name": "mixamorig:" + name, "parent": parent and "mixamorig:" + parent,
                      "rest": blender_matrix(rows, place), "poses": poses})
    return {"fps": 30.0, "frames": frames + (1 if repeat_last else 0), "bones": bones}


class Rotations(unittest.TestCase):
    def test_quaternion_round_trip(self):
        rng = np.random.default_rng(3)
        for _ in range(50):
            q = rng.normal(size=4)
            q /= np.linalg.norm(q)
            rows = clips.rows_of(q)
            back = clips.quaternion_of(rows)
            self.assertTrue(np.allclose(clips.rows_of(back), rows, atol=1e-9))
            self.assertAlmostEqual(abs(np.dot(back, q)), 1.0, places=9)

    def test_blender_left_and_front(self):
        m = np.eye(4)
        m[:3, 3] = (1.0, -2.0, 3.0)                    # Blender: left 1, front 2, up 3
        self.assertTrue(np.allclose(clips.game_point(m.tolist()), (-1.0, 3.0, 2.0)))

    def test_scale_is_dropped(self):
        rows = turn_about((0, 1, 0), 25)
        self.assertTrue(np.allclose(clips.rotation_rows(blender_matrix(rows, (0, 0, 0), 0.01)), rows))


class Retarget(unittest.TestCase):
    def test_rest_gives_no_turn(self):
        joints = target_joints()
        bones, frames = clips.source_bones(source_dump(3))
        turns, rise, driven = clips.retarget(joints, bones, frames)
        self.assertEqual(driven, [0, 1, 2])
        for frame in turns:
            for t in frame:
                self.assertTrue(np.allclose(t, np.eye(3), atol=1e-9))
        self.assertTrue(np.allclose(rise, 0.0))

    def test_world_turn_is_kept(self):
        # the source thigh swings forward by 60 degrees in the world: the target's knee must go forward and up by
        # the same angle round the hip, though neither skeleton's axes are the world's
        swing = turn_about((1, 0, 0), 60)
        joints = target_joints()
        bones, frames = clips.source_bones(source_dump(1, leg_turn=lambda f: swing))
        turns, rise, _ = clips.retarget(joints, bones, frames)
        places = clips.model_places(joints, turns[0], rise[0])
        expected = np.array([-0.1, 1.0, 0.0]) + np.array([0.0, -0.45, 0.0]) @ swing
        self.assertTrue(np.allclose(places[2], expected, atol=1e-6))
        self.assertGreater(abs(places[2][2]), 0.3)      # it really moved off the line of the leg at rest

    def test_hips_rise_is_scaled(self):
        joints = target_joints()
        bones, frames = clips.source_bones(source_dump(2, hips_rise=0.104))
        turns, rise, _ = clips.retarget(joints, bones, frames)
        self.assertAlmostEqual(rise[0], 0.104 * 1.0 / 1.04, places=6)     # source hips 1.04 m, target 1.0 m
        places = clips.model_places(joints, turns[0], rise[0])
        self.assertTrue(np.allclose(places[0], (0.0, 1.0 + rise[0], 0.0), atol=1e-6))

    def test_repeated_last_frame_is_dropped(self):
        _, frames = clips.source_bones(source_dump(4, leg_turn=lambda f: turn_about((1, 0, 0), 10 * f),
                                                   repeat_last=True))
        self.assertEqual(frames, 4)


class Ground(unittest.TestCase):
    def test_lifted_clip_comes_down(self):
        # the hips 5.2 cm up in every frame (4.99 cm on the target): the foot hangs that much over its rest
        joints = target_joints()
        bones, frames = clips.source_bones(source_dump(3, hips_rise=0.052))
        turns, rise, _ = clips.retarget(joints, bones, frames)
        self.assertAlmostEqual(clips.ground_shift(joints, turns, rise), -0.052 / 1.04, places=6)

    def test_lowest_frame_decides(self):
        # the leg swings forward in later frames (the foot rises); frame 0 stands straight and sets the shift
        joints = target_joints()
        bones, frames = clips.source_bones(source_dump(3, leg_turn=lambda f: turn_about((1, 0, 0), 20 * f)))
        turns, rise, _ = clips.retarget(joints, bones, frames)
        self.assertAlmostEqual(clips.ground_shift(joints, turns, rise), 0.0, places=6)

    def test_flight_is_capped(self):
        # the hips 10 cm up (9.6 on the target): the lower foot hangs that high, and comes down to the cap
        joints = target_joints()
        bones, frames = clips.source_bones(source_dump(3, hips_rise=0.1))
        turns, rise, _ = clips.retarget(joints, bones, frames)
        capped = clips.cap_flight(joints, turns, rise, 0.04)
        for r, c in zip(rise, capped):
            self.assertAlmostEqual(r - c, 0.1 / 1.04 - 0.04, places=6)
        # a clip already on the ground keeps its rise
        down = [r - 0.1 / 1.04 for r in rise]
        self.assertEqual(clips.cap_flight(joints, turns, down, 0.04), down)

    def test_air_clips_keep_their_rise(self):
        self.assertNotIn("jump", clips.GROUNDED)
        self.assertNotIn("fall", clips.GROUNDED)


class PoseFix(unittest.TestCase):
    def test_empty_table_changes_nothing(self):
        joints = target_joints()
        bones, frames = clips.source_bones(source_dump(3, leg_turn=lambda f: turn_about((1, 0, 0), 20 * f)))
        turns, _, driven = clips.retarget(joints, bones, frames)
        before = [[t.copy() for t in frame] for frame in turns]
        after = clips.pose_fix(joints, turns, driven, [])
        for frame_before, frame_after in zip(before, after):
            for t0, t1 in zip(frame_before, frame_after):
                self.assertTrue(np.allclose(t0, t1, atol=1e-12))

    def test_known_turn_on_a_known_joint(self):
        # the thigh at rest turned 90 degrees round the figure's "ahead": the knee goes out to the figure's right
        # (+X) level with the hip, and the foot follows it, though the thigh's own axes are not the model's
        joints = target_joints()
        bones, frames = clips.source_bones(source_dump(1))
        turns, rise, driven = clips.retarget(joints, bones, frames)
        turns = clips.pose_fix(joints, turns, driven, [("leftUpperLeg", "ahead", 90.0)])
        places = clips.model_places(joints, turns[0], rise[0])
        self.assertTrue(np.allclose(places[2], (0.35, 1.0, 0.0), atol=1e-6))
        self.assertTrue(np.allclose(places[3], (0.8, 1.0, 0.0), atol=1e-6))
        # round "across" a leg hanging down swings back (-Z)
        turns, rise, driven = clips.retarget(joints, bones, frames)
        turns = clips.pose_fix(joints, turns, driven, [("leftUpperLeg", "across", 90.0)])
        places = clips.model_places(joints, turns[0], rise[0])
        self.assertTrue(np.allclose(places[2], (-0.1, 1.0, -0.45), atol=1e-6))

    def test_turn_comes_before_the_clips(self):
        # the clip swings the thigh 90 degrees round the world's X (the leg points ahead); the correction is in the
        # thigh's axes at rest carried by that swing, so "ahead" by 90 still puts the knee out to the figure's right
        joints = target_joints()
        bones, frames = clips.source_bones(source_dump(1, leg_turn=lambda f: turn_about((1, 0, 0), 90)))
        turns, rise, driven = clips.retarget(joints, bones, frames)
        turns = clips.pose_fix(joints, turns, driven, [("leftUpperLeg", "ahead", 90.0)])
        places = clips.model_places(joints, turns[0], rise[0])
        self.assertTrue(np.allclose(places[2], (0.35, 1.0, 0.0), atol=1e-6))

    def test_undriven_joint_is_an_error(self):
        joints = target_joints()
        bones, frames = clips.source_bones(source_dump(1))
        turns, _, driven = clips.retarget(joints, bones, frames)
        with self.assertRaises(clips.ClipError):
            clips.pose_fix(joints, turns, driven, [("leftFoot", "ahead", 5.0)])


class Gait(unittest.TestCase):
    def test_sliding_foot_speed(self):
        # 20 frames at 10 fps; each foot is on the ground for half the loop and slides back 1 m, then lifts and
        # swings forward: the body would move at 1 m / 10 frames = 1 m/s
        frames, places = 20, np.zeros((20, 2, 3))
        for f in range(frames):
            for k, shift in ((0, 0), (1, 10)):
                g = (f + shift) % frames
                if g < 10:
                    places[f, k] = (0, 0.0, 0.5 - g * 0.1)
                else:
                    places[f, k] = (0, 0.2, -0.5 + (g - 10) * 0.1)
        self.assertAlmostEqual(clips.ground_speed(places, 10.0), 1.0, places=6)

    def test_take_off_after_the_crouch(self):
        # the hips sink (a crouch) and rise; the foot lifts a little in the crouch (under the band), then leaves
        rise = [0.0, -0.1, -0.2, -0.1, 0.1, 0.2, 0.1, 0.0]
        foot = [0.1, 0.11, 0.105, 0.11, 0.2, 0.4, 0.2, 0.1]
        self.assertEqual(clips.take_off(rise, foot), 4)
        self.assertEqual(clips.take_off([0.0, 0.0], [0.1, 0.1]), 0)   # never leaves: from the start


def moving_bones(frames, yaw_step, twist=0.0, ahead=0.1):
    """Bones as source_bones gives them (game space): hips, thighs and upper arms of a figure that turns round up by
    yaw_step degrees a frame, its thighs twisted by +twist and its arms by -twist against that, and moves ahead
    (+Z) by `ahead` metres a frame, its hips 1.04 m high."""
    lines = {"LeftUpLeg": (-0.1, 0.95, twist), "RightUpLeg": (0.1, 0.95, twist), "LeftArm": (-0.2, 1.4, -twist),
             "RightArm": (0.2, 1.4, -twist)}
    bones = {}
    for name, (x, y, extra) in list(lines.items()) + [("Hips", (0.0, 1.04, 0.0))]:
        rows, places = [], []
        for f in range(frames):
            turn = turn_about((0, 1, 0), yaw_step * f + extra)
            rows.append(turn)
            places.append(np.array([x, y, 0.0]) @ turn + [0.0, 0.0, ahead * f])
        bones[name] = (np.eye(3), rows, np.array([x, y, 0.0]), places)
    return bones


class Moves(unittest.TestCase):
    def test_heading_follows_the_body(self):
        # the figure turns 20 degrees a frame; the thighs and arms twisted 15 degrees against each other cancel
        bones = moving_bones(4, 20.0, twist=15.0)
        self.assertTrue(np.allclose(np.degrees(clips.heading(bones, 4)), [0.0, 20.0, 40.0, 60.0], atol=1e-6))

    def test_heading_counts_past_half_a_circle(self):
        bones = moving_bones(5, 50.0)
        self.assertAlmostEqual(np.degrees(clips.heading(bones, 5)[-1]), 200.0, places=4)

    def test_heading_sign_turns_ahead_toward_the_right(self):
        # a turn that brings ahead (+Z) toward +X, the figure's right, is positive (as the game's yaw)
        bones = moving_bones(2, 30.0)
        self.assertTrue(np.allclose(np.array([0.0, 0.0, 1.0]) @ bones["Hips"][1][1],
                                    [np.sin(np.radians(30.0)), 0.0, np.cos(np.radians(30.0))], atol=1e-9))
        self.assertGreater(clips.heading(bones, 2)[1], 0.0)

    def test_stripped_heading_faces_ahead(self):
        bones = moving_bones(3, 25.0)
        stripped = clips.strip_heading(bones, clips.heading(bones, 3))
        for rows in stripped["Hips"][1]:
            self.assertTrue(np.allclose(rows, np.eye(3), atol=1e-9))

    def test_travel_is_scaled_and_never_goes_back(self):
        joints = target_joints()                    # hips 1.0 m high; the source's 1.04
        bones = moving_bones(4, 0.0, ahead=0.104)
        places = bones["Hips"][3]
        places[3] = places[1].copy()                # the hips step back in the last frame
        self.assertTrue(np.allclose(clips.travel(joints, bones, 4), [0.0, 0.1, 0.2, 0.2], atol=1e-9))

    def test_cut_keeps_the_part(self):
        bones = moving_bones(6, 10.0)
        part, frames = clips.cut(bones, 6, (2, 5))
        self.assertEqual(frames, 3)
        self.assertTrue(np.allclose(part["Hips"][1][0], bones["Hips"][1][2]))
        with self.assertRaises(clips.ClipError):
            clips.cut(bones, 6, (4, 7))


# the sway's figure: the hips, the spine, the chest and both legs, each joint with turned axes of its own
SWAY_TARGET = [("hips", -1, (0.0, 1.0, 0.0), turn_about((0, 1, 0), 30)),
               ("spine", 0, (0.0, 1.1, 0.0), turn_about((0, 0, 1), 20)),
               ("chest", 1, (0.0, 1.3, 0.0), np.eye(3)),
               ("leftUpperLeg", 0, (-0.1, 1.0, 0.0), turn_about((1, 0, 0), 50)),
               ("leftLowerLeg", 3, (-0.1, 0.55, 0.0), turn_about((0, 0, 1), -70)),
               ("leftFoot", 4, (-0.1, 0.1, 0.0), np.eye(3)),
               ("rightUpperLeg", 0, (0.1, 1.0, 0.0), turn_about((1, 0, 0), -40)),
               ("rightLowerLeg", 6, (0.1, 0.55, 0.0), turn_about((0, 1, 0), 60)),
               ("rightFoot", 7, (0.1, 0.1, 0.0), np.eye(3))]


class Style(unittest.TestCase):
    def swinging_leg(self, frames=8):
        joints = target_joints()
        swing = lambda f: turn_about((1, 0, 0), 30 * np.sin(2 * np.pi * f / frames))   # noqa: E731
        bones, n = clips.source_bones(source_dump(frames, leg_turn=swing))
        turns, rise, driven = clips.retarget(joints, bones, n)
        return joints, turns, rise, driven

    def knee_z(self, joints, turns, rise):
        return np.array([clips.model_places(joints, t, r)[2][2] for t, r in zip(turns, rise)])

    def test_scale_one_changes_nothing(self):
        joints, turns, rise, driven = self.swinging_leg()
        before = self.knee_z(joints, turns, rise)
        turns = clips.scale_motion(joints, turns, driven, [("leftUpperLeg", 1.0)])
        self.assertTrue(np.allclose(self.knee_z(joints, turns, rise), before, atol=1e-9))

    def test_scale_keeps_a_share_of_the_swing(self):
        # the thigh swings 30 degrees either way round the mean (the leg hanging down): at a share of 0.5 it swings
        # 15, so the knee's furthest point ahead is 0.45 sin 15 instead of 0.45 sin 30
        joints, turns, rise, driven = self.swinging_leg()
        turns = clips.scale_motion(joints, turns, driven, [("leftUpperLeg", 0.5)])
        z = self.knee_z(joints, turns, rise)
        self.assertAlmostEqual(np.abs(z).max(), 0.45 * np.sin(np.radians(15.0)), places=6)

    def test_scale_of_an_undriven_joint_is_an_error(self):
        joints, turns, rise, driven = self.swinging_leg()
        with self.assertRaises(clips.ClipError):
            clips.scale_motion(joints, turns, driven, [("leftFoot", 0.5)])

    def test_sway_rolls_the_hips_and_keeps_the_feet(self):
        # 8 frames at rest, the loop's sync at frame 2: a quarter of the loop later (frame 4) the roll is at its most,
        # the left hip up: the line up through the hips leans 4 degrees toward the figure's right (+X), the line from
        # the spine to the chest 0.4 of that (the spine turns 0.6 back); the legs keep their angles, the hips come
        # down so the left foot (under the higher hip) stays, and the right foot sinks by both hips' change
        joints = target_joints(SWAY_TARGET)
        frames, sync = 8, 2
        turns = [[np.eye(3) for _ in joints] for _ in range(frames)]
        driven = list(range(len(joints)))
        rest = clips.model_places(joints, turns[0], 0.0)
        turns, rise = clips.sway(joints, turns, [0.0] * frames, driven, 4.0, sync)
        peak = clips.model_places(joints, turns[4], rise[4])

        def lean(a, b):
            d = peak[b] - peak[a]
            return np.degrees(np.arctan2(d[0], d[1]))

        self.assertGreater(peak[3][1], peak[6][1])                  # the left hip above the right
        self.assertAlmostEqual(lean(0, 1), 4.0, places=4)
        self.assertAlmostEqual(lean(1, 2), 0.4 * 4.0, places=4)
        self.assertLess(np.linalg.norm(peak[5] - rest[5]), 1e-3)
        self.assertAlmostEqual(peak[8][1] - rest[8][1], -2 * 0.1 * np.sin(np.radians(4.0)), places=3)
        # at the sync and half a loop later there is no roll
        for f in (2, 6):
            self.assertTrue(np.allclose(clips.model_places(joints, turns[f], rise[f]), rest, atol=1e-9))


class Crouch(unittest.TestCase):
    def crouching_leg(self, frames=12):
        """The target's left leg bent at the hip and the knee, deepest in the middle frames, the hips down with it."""
        joints = target_joints()
        index = {jt["name"]: i for i, jt in enumerate(joints)}
        turns, rise = [], []
        for f in range(frames):
            depth = np.sin(np.pi * f / (frames - 1))
            t = [np.eye(3) for _ in joints]
            rest = [jt["inverse"][:3, :3].T for jt in joints]
            for name, degrees in (("leftUpperLeg", -50.0 * depth - 10.0), ("leftLowerLeg", 100.0 * depth + 20.0)):
                j = index[name]
                t[j] = rest[j] @ turn_about((1, 0, 0), degrees) @ rest[j].T
            turns.append(t)
            rise.append(-0.25 * depth)
        return joints, turns, rise

    def test_the_raise_keeps_the_ankle_and_a_bend(self):
        # half the drop kept: the hips go up by at most half of it and no further than the leg reaches with 15
        # degrees of bend; the ankle stays where the clip put it; the raise has no corner (its second difference
        # stays under that of the drop itself)
        joints, turns, rise = self.crouching_leg()
        index = {jt["name"]: i for i, jt in enumerate(joints)}
        legs = [index[n] for n in ("leftUpperLeg", "leftLowerLeg", "leftFoot")]
        new_turns, new_rise = clips.shallow_crouch(joints, turns, rise, 0.5, 15.0, 1)
        raised = np.array(new_rise) - np.array(rise)
        for f in range(len(rise)):
            before = clips.model_places(joints, turns[f], rise[f])
            after = clips.model_places(joints, new_turns[f], new_rise[f])
            self.assertLess(np.linalg.norm(after[legs[2]] - before[legs[2]]), 1e-6)
            self.assertLessEqual(raised[f], 0.5 * max(0.0, -rise[f]) + 1e-9)
            bend_before = clips.leg_bend(*(before[j] for j in legs))
            self.assertGreaterEqual(clips.leg_bend(*(after[j] for j in legs)), min(15.0, bend_before) - 1e-3)
        self.assertGreater(raised.max(), 0.02)
        self.assertLess(np.abs(np.diff(raised, 2)).max(), np.abs(np.diff(rise, 2)).max())

    def test_smoothing_stays_under(self):
        values = [0.0, 0.1, 0.1, 0.02, 0.1, 0.1, 0.1, 0.0]
        smooth = clips.under_and_smooth(values, 1)
        self.assertTrue(np.all(smooth <= np.array(values) + 1e-12))
        self.assertGreater(smooth[5], smooth[3])           # it still follows the values up again


class Tracks(unittest.TestCase):
    def crossing_gait(self, frames=16):
        """Both legs swinging, the feet crossing the middle: each thigh turned in by 12 degrees, the toes in by 10; a
        foot lifted behind the body has its toes under or behind the ankle."""
        joints = target_joints(TWO_LEGS)
        index = {jt["name"]: i for i, jt in enumerate(joints)}
        rest = [jt["inverse"][:3, :3].T for jt in joints]
        turns = []
        for f in range(frames):
            t = [np.eye(3) for _ in joints]
            for side, sign, phase in (("left", -1.0, 0.0), ("right", 1.0, np.pi)):
                swing = np.sin(2.0 * np.pi * f / frames + phase)
                lift = max(0.0, np.cos(2.0 * np.pi * f / frames + phase))
                rows = {"UpperLeg": turn_about((0, 0, 1), -sign * 12.0) @ turn_about((1, 0, 0), -25.0 * swing),
                        "LowerLeg": turn_about((1, 0, 0), 10.0 + 100.0 * lift),
                        "Foot": turn_about((0, 1, 0), -sign * 10.0)}
                for name, turn in rows.items():
                    j = index[side + name]
                    t[j] = rest[j] @ turn @ rest[j].T
            turns.append(t)
        return joints, turns, [0.0] * frames

    def test_each_foot_keeps_its_line(self):
        joints, turns, rise = self.crossing_gait()
        index = {jt["name"]: i for i, jt in enumerate(joints)}
        out = clips.tracks(joints, turns, rise, 0.06, 6.0)
        before = np.array([clips.model_places(joints, t, r) for t, r in zip(turns, rise)])
        after = np.array([clips.model_places(joints, t, r) for t, r in zip(out, rise)])
        for side, sign in (("left", -1.0), ("right", 1.0)):
            hip, knee, ankle, toes = (after[:, index[side + n]] for n in ("UpperLeg", "LowerLeg", "Foot", "Toes"))
            # neither the ankle nor the toes over the middle, in any frame; the ankle's height and way ahead kept
            self.assertGreaterEqual((sign * ankle[:, 0]).min(), clips.MIDLINE_MARGIN - 1e-6)
            self.assertGreaterEqual((sign * toes[:, 0]).min(), clips.MIDLINE_MARGIN - 1e-6)
            self.assertLess(np.abs(ankle[:, 1:] - before[:, index[side + "Foot"], 1:]).max(), 1e-6)
            # on the ground the toes point out by the angle asked for
            low = before[:, index[side + "Foot"], 1]
            low = low < low.min() + clips.GROUND_BAND
            way = toes[low] - ankle[low]
            self.assertAlmostEqual(np.degrees(np.arctan2(sign * way[:, 0], way[:, 2])).mean(), 6.0, places=4)
            # the knee in front of the line from the hip to the ankle in every frame: it never flips behind
            u = (ankle - hip) / np.linalg.norm(ankle - hip, axis=1, keepdims=True)
            bend = (knee - hip) - ((knee - hip) * u).sum(axis=1, keepdims=True) * u
            self.assertGreater(bend[:, 2].min(), 0.0)


class Character(unittest.TestCase):
    def test_rows_come_after_the_style(self):
        style = clips.style_of("walk", "player")
        own = [(j, a, d) for c, j, a, d in clips.CHARACTERS["player"]["fix"] if c == "walk"]
        self.assertTrue(own)
        self.assertEqual(style["fix"][-len(own):], own)
        self.assertEqual(style["fix"][:-len(own)], [(j, a, d) for c, j, a, d in clips.STYLE_FIX if c == "walk"])
        self.assertAlmostEqual(style["sway"], clips.STYLE_SWAY["walk"] * clips.CHARACTERS["player"]["sway"])

    def test_unknown_character_gets_the_style_alone(self):
        style = clips.style_of("run", "nobody")
        self.assertEqual(style["fix"], [(j, a, d) for c, j, a, d in clips.STYLE_FIX if c == "run"])
        self.assertEqual(style["sway"], clips.STYLE_SWAY["run"])
        self.assertEqual(clips.style_of("idle", "player"), {"scale": [], "fix": [], "sway": 0.0, "tracks": None})

    def test_every_row_names_a_gait_and_an_axis(self):
        gaits = [name for name, _, kind, _ in clips.CLIPS if kind == "gait"]
        for character in clips.CHARACTERS.values():
            for clip, _, axis, _ in character.get("fix", ()):
                self.assertIn(clip, gaits)
                self.assertIn(axis, clips.AXES)
            self.assertGreaterEqual(character.get("sway", 1.0), 0.0)


class File(unittest.TestCase):
    def test_round_trip(self):
        rng = np.random.default_rng(5)
        quats = [[q / np.linalg.norm(q) for q in rng.normal(size=(2, 4))] for _ in range(3)]
        clip = {"frames": 3, "fps": 30.0, "loop": 1.5, "sync": 2, "tracks": ["hips", "leftUpperLeg"],
                "rise": [0.0, -0.02, 0.01], "travel": [0.0, 0.1, 0.25], "heading": [0.0, -0.5, -1.0], "quats": quats}
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "c.dla"
            clips.write_dla([("walk", clip)], path)
            (name, back), = clips.read_dla(path)
        self.assertEqual(name, "walk")
        self.assertEqual(back["tracks"], clip["tracks"])
        self.assertEqual((back["frames"], back["sync"]), (3, 2))
        self.assertAlmostEqual(back["loop"], 1.5, places=6)
        self.assertTrue(np.allclose(back["rise"], clip["rise"], atol=1e-7))
        self.assertTrue(np.allclose(back["travel"], clip["travel"], atol=1e-7))
        self.assertTrue(np.allclose(back["heading"], clip["heading"], atol=1e-7))
        self.assertTrue(np.allclose(np.array(back["quats"]), np.array(quats), atol=1e-6))


if __name__ == "__main__":
    unittest.main()
