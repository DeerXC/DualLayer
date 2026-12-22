#!/usr/bin/env python3
"""clips.py - cooks animation clips for one cooked character: retargets them to its joints and writes the game's file.

Why:    the traveller moves by clips under layers of code (docs/DESIGN.md 6.7, Motion in layers). The clips come from
        Mixamo, on Mixamo's own skeleton; the game should only sample turns, so the retarget is done here once.
Use:    1. .\\tools\\blender.ps1 -Script tools/skin/clipdump.py -ScriptArgs build/skin/clips,D:\\tools\\mixamo
           (Blender reads the FBX files and writes their bones as numbers: tools/skin/clipdump.py)
        2. python tools/skin/clips.py build/skin/player.dls build/skin/clips build/skin/player.dla
        The clips and the cooked file stay out of the repository (Mixamo's terms; decided 2026-12-10).
Clips:  CLIPS below names the clips the game blends and the file each is read from: idle "Catwalk Idle" and walk
        "Catwalk Walk Forward" (Mixamo's Character Arm-Space 42), run "Running Arms Close" (Mixamo's "Running" at
        Arm-Space 38), and a sprint when "Fast Run.fbx" is there (Mixamo's "Fast Run" at Arm-Space 38, In Place,
        Without Skin, 30 fps; POSE_FIX stands it up toward the run and takes the forearms out of the middle of the
        chest, so the sprint is the same light run made faster). The Arm-Space slider brings the arms in to the
        figure's narrow body at download. The air's
        clips are optional too: Jump.fbx (Mixamo's "Jump", Jumping In Place) and "Falling Idle.fbx" (a loop); without
        them the game builds the air's poses in code (src/render/ClipStates.h). The jump is played once from its
        take-off, which the cooker finds and writes as the clip's sync frame (take_off below): the crouch before it
        belongs to the ground, where the body has not yet left it.
        The moves are optional: "Idle To Sprint.fbx" (the start), "Run To Stop.fbx" (the stop) and "Running To
        Turn.fbx" (the turn), Mixamo's clips of those names at Arm-Space 38 with their root motion kept (not In Place).
        CUTS keeps a part of a clip: the start from frame 6 (the crouch before it stands still), the turn's frames 22
        to 36 (the run before it and the stand after it are the gaits' and the idle's). The game plays them by the
        metres moved or by time (src/render/ClipStates.h).

The retarget (both skeletons rest in a T-pose; their joints' axes differ):
    A Mixamo bone and the VRM joint it drives (JOINT_MAP) have different axes at rest, so a local rotation cannot be
    copied. What both share is the turn in the WORLD from the rest pose to the pose of the frame:
        S(t) = S0 * D(t)      =>   D(t) = S0^T * S(t)          (row vectors; S0 the bone at rest, S(t) in the frame)
    and the VRM joint is given the same world turn on top of its own rest:
        G(t) = G0 * D(t)
    Its turn in its own axes (what the game's pose holds, render/SkinModel.h) follows from
        G(j) = turn(j) * localBind(j) * G(parent)   =>   turn(j) = G(j) * G(parent)^T * localBind(j)^T
    with G(parent) the parent's pose in the same frame (a joint no Mixamo bone drives keeps its rest under its
    parent). At rest D is the identity and every turn too. What is not the same in the two T-poses (the angle of a
    thumb, the length of a leg) is not corrected: the legs keep their angles, so the stride is the VRM figure's own.
    The hips also move: their height above the rest, scaled by the ratio of the two hips heights.

The correction (POSE_FIX below): Mixamo's poses are made on a figure of other proportions, and a faithful copy can leave
    a stance that looks wrong on the VRM figure (the idle's left foot wide and its knee bent). A few small turns, per
    clip and joint, are put on top of the copied turns before the clip is written:
        turn'(t) = F * turn(t),   F = G0 * R * G0^T
    R is a turn round one of the figure's own axes at rest (model space: "across" to its right, "up", "ahead", the way
    it faces) and G0 the joint's rest; G0 R G0^T says that turn in the joint's own axes. F comes first in the row-vector
    chain (turn * localBind * G(parent)), so the axis is the one the joint had at rest, carried along by the clip's pose
    of that frame; the joints under it follow. A positive angle round "ahead" turns "across" toward "up", round "across"
    "up" toward "ahead", round "up" "ahead" toward "across": a leg hanging down swings back round "across" and toward
    the figure's right round "ahead". The same offset on every frame keeps the clip's motion and only moves the stance.
    Editing the FBX in Blender would hide the change in a file outside the repository; IK on the feet would need a
    target per frame and changes the motion with the stance; a table of degrees is read, tested and undone in one place.

The heel: Mixamo's catwalk idle and walk are made for a figure in high heels. Its planted foot points 32 degrees
    further down than at rest (the line ankle to toes 71 degrees under the level, 39 at rest), and the copy put the
    VRM figure, whose loafers are flat, on tiptoe: the ankle 3 cm high and the toes in the ground. POSE_FIX turns both
    feet of those clips back by the measured difference round "across", so the planted foot is as level as at rest.

The arms: the catwalk idle and walk hold the hands at the sides of the legs, and on the VRM figure, whose thighs are
    fuller than Mixamo's, the hands and forearms sink 5 to 8 cm into the thighs (the capsules the skirt's cloth meets,
    render/Cloth.cpp: thigh 7.8 cm, forearm 3.4, hand 2.9). The cloth is then pushed both ways at once and folds into
    spikes. POSE_FIX turns each upper arm out round "ahead" (the left arm by a negative angle) until the closest frame
    keeps 1 to 3 cm between hand and thigh; the run's forearms likewise. The run's hands still pass the front of the
    thighs for a few frames of each stride, too short to fold the cloth.

The style (STYLE_SCALE, STYLE_FIX, STYLE_SWAY below): the correction fits a clip to the figure; the style then
    changes how the gaits move, toward a light figure's walk and run (docs/DESIGN.md 6.7). Mixamo's walk and run
    are an adult's long, even strides with the arms swinging free, which read stiff on the figure. Three changes:
        scale    a joint's motion round its mean over the loop, by a share s: each frame's turn q becomes
                 slerp(m, q, s), m the normalised mean of the loop's quaternions (all on one side of the sphere first).
                 s < 1 keeps the pose of the middle of the swing and makes the swing smaller: a shorter stride, a
                 smaller arm swing. The loop's metres are measured after it (The speed of a gait), so a shorter stride
                 at the same speed of the body is a quicker step, as a slight figure walks.
        fix      rows as POSE_FIX's, after the scale: the arms near the skirt without touching it, the run's fists out
                 of the middle of the belly. The legs are placed by The tracks.
        sway     the hips rolled round "ahead" by -A sin(2 pi (f - sync) / frames) degrees: from the left foot's strike
                 (the loop's sync) the left hip is up through the left foot's half of the loop, then the right. The
                 upper legs are turned back by the same angle, so the legs keep the clip's angles, and the spine by
                 0.6 of it: the chest keeps 0.4 of the roll, a small counter-sway. The roll is round the middle of the
                 pelvis, so one hip joint rises (0.09 m out, sin 4 degrees: 6 mm) and the other sinks; the hips come
                 down by what the higher foot rose, so the foot on the ground stays on it.
    A walk or run that the scale, the fix or the sway does not name is cooked as before; the idle, the air's clips
    and the moves have no style.

The tracks (TRACKS, LATERAL_KEEP, MIDLINE_MARGIN below): the clips are a model's walk and an athlete's sprint, whose
    feet land on one line or over it; on the figure the walk read as pigeon-toed and the sprint's feet nearly hooked.
    After the style each foot gets a line of its own beside the middle:
        x(f)   = side (half + LATERAL_KEEP side (x_clip(f) - mean of x_clip on the ground)), side -1 left, +1 right,
                 never nearer the middle than MIDLINE_MARGIN and what the toes reach in past the ankle;
        foot   turned round up by one angle for the whole loop, so its toes point `toe_out` degrees out on the ground;
        leg    solved as two bones (set_legs), the knee bent toward `toe_out` degrees out: over the toes.
    The height and the way ahead stay the clip's, so the stride and its speed do too. WHY the ankles and not turns of
    the thigh and shin (rows of STYLE_FIX did it before): a fixed turn moves the foot by an amount that changes with
    the leg's bend, so the feet were apart in one frame and crossed in another, and it left the knees inside them.
    WHY the knee by a fixed way: a foot lifted behind the body points down or back, and a knee that followed it
    flipped behind the leg.

The character (CHARACTERS below): the style is one figure's; each cooked character (by the name of its .dls) then
    gets its own share of the sway and rows of its own after STYLE_FIX, so the same clips carry two people's natures.
    Nagi (player.dls) is cool outside and says little (docs/DESIGN.md 1): half the sway, the head nearly level (1.5
    degrees aside, 2 down), her quickness left to the short step. A character the table does not name gets the style
    alone.

The ground: a clip lifts the hips by its own measure, so its feet need not end on the floor of the VRM figure (the
    heel above: the ankle 3 cm up; the run: the toes 1.4 cm into the ground). For the clips on the ground (GROUNDED),
    every frame's hips rise gets the same shift, the one that puts the lowest foot of the whole clip (ankle or toes,
    each over its own height at rest) at its height at rest: the feet touch the floor and never go into it. A jump
    and a fall are in the air and keep their rise. A move (below) then has its hips lowered in any frame where the
    lower foot is more than FLIGHT_MAX off the ground: the sprint start's stance foot hangs 3 to 7 cm over the floor
    in its first frames and both feet leave it for two frames (13 cm), which read as a hop on the traveller; her
    start keeps a foot on the ground in every frame.

The crouch: the moves come from athletic clips whose hips sink up to 0.25 m, deep for a slight figure; a move keeps
    MOVE_CROUCH of its hips' drop under their rest height. The hips go up by
        raise(f) = smooth(min((1 - MOVE_CROUCH) * drop(f), reach(f)))
    reach(f) the most both legs allow with the ankles held where the clip put them and each knee bent at least
    CROUCH_BEND_LEAST (or as the clip has it): for hip p and ankle a, h^2 + (p.y + r - a.y)^2 = d^2 with
    d = sqrt(t^2 + s^2 + 2 t s cos(bend)), thigh t, shin s, h the level distance. `smooth` is the least over
    CROUCH_SMOOTH_SECONDS each side, then the mean over the same window: never above what the legs reach, and without
    a corner. Each leg is then solved as two bones (the law of cosines at the hip, the knee on the side it was bent
    to), the foot keeping its turn in the model. WHY in the cooker: the game raised the hips per frame and let the
    foot IK straighten the legs; at the push-off the legs could not reach, the IK pulled the knee to its least bend
    (33 degrees straighter than the clip) and the hips dropped back in three frames, and the raise ended at once when
    the move gave way to the run (a knee 17 degrees in two frames): the twitch of the start, measured in a played
    run. A frame alone cannot see the push coming; the whole clip can.

The moves (kind "move"): a clip with root motion moves its hips over the ground and turns them. The game moves the
    body by its own rules, so the clip gives that motion as numbers per frame instead of in the pose:
        travel   the hips' metres ahead (the clip's +Z, the way its figure runs) from the first frame, scaled as the
                 rise (the VRM figure's legs), never going back (the most so far), so the game can find the frame
                 for a distance;
        heading  the body's turn round "up" from the first frame (radians, + turns ahead toward the figure's right):
                 the mean of the line across the thighs and the line across the upper arms, as a run twists the two
                 against each other and the mean keeps only the turn of the whole body.
    The heading is taken out of the pose (every bone's world turn followed by the opposite turn round up), so every
    frame faces ahead and the game turns the figure by the heading where it wants it (the turn only).

Space:  Blender's world (right-handed, +Z up; a Mixamo figure faces -Y with its left hand at +X) to the game's
        (left-handed, +Y up; the cooked figure faces +Z with its left hand at -X): x' = -x, y' = z, z' = -y. A mirror
        (determinant -1), as the game's space is left-handed; a rotation R becomes C R C^T, still a rotation.

The speed of a gait: the clips are "in place", so the foot on the ground slides back under the body at the speed the
body would move. That speed is measured on the retargeted VRM legs (the median backward speed of the lower foot over
the frames it is near the ground) and written as the metres of one loop; the game moves the cycle by the metres the
body moved, so a foot on the ground stays where it is. A loop starts where the left foot is furthest forward (it
strikes the ground), so walk and run are in step when they are blended.

File (.dla, little-endian, version 2; version 1 had no travel and heading):
    header  char magic[4] "DLCL", u32 version, u32 clips
    clip    char name[32], u32 frames, u32 tracks, f32 fps, f32 loopMetres (0: not a gait), f32 syncFrame
            (the frame where the cycle starts), char trackName[32] per track (VRM joint names),
            then per frame: f32 hipsRise (metres, model space, over the rest height), f32 travel (metres, 0 but
            in a move), f32 heading (radians, 0 but in a move), f32 turn[4] per track
            (the joint's turn in its own axes, a unit quaternion x y z w for row vectors, as DirectXMath)
The game's reader is src/render/SkinClip.cpp.

Plain Python 3 and NumPy.
"""
import argparse
import json
import pathlib
import struct
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import cook  # noqa: E402

MAGIC, VERSION = b"DLCL", 2
NAME_BYTES = 32
# name, file, kind (gait: a loop with a length; loop: a loop in place; once: played from its take-off; move: played
# once with its travel and heading, header The moves), may be missing
CLIPS = (("idle", "Catwalk Idle", "loop", False), ("walk", "Catwalk Walk Forward", "gait", False),
         ("run", "Running Arms Close", "gait", False), ("sprint", "Fast Run", "gait", True),
         ("jump", "Jump", "once", True), ("fall", "Falling Idle", "loop", True),
         ("start", "Idle To Sprint", "move", True), ("stop", "Run To Stop", "move", True),
         ("turn", "Running To Turn", "move", True))
# clip: (first frame kept, frame after the last kept) of the source
CUTS = {"start": (6, 25), "turn": (22, 37)}
# clip, joint, axis of the figure at rest (AXES), degrees: the correction after the copy (header, The correction)
POSE_FIX = (("idle", "leftUpperLeg", "ahead", 2.0),      # the left leg in: the feet a hip width apart
            ("idle", "leftUpperLeg", "across", 5.5),     # the thigh back, so the straighter leg keeps its foot in place
            ("idle", "leftLowerLeg", "across", -9.0),    # the knee straighter (13 to 4 degrees)
            ("idle", "leftFoot", "across", 3.5),         # the foot as it was: the opposite of the two above
            ("idle", "rightUpperLeg", "across", 1.0),
            ("idle", "rightLowerLeg", "across", -2.0),   # the right knee straighter (7 to 5 degrees)
            ("idle", "rightFoot", "across", 1.0),
            ("idle", "leftFoot", "across", -32.6),       # the heel down: the catwalk clips stand on high heels, the
            ("idle", "rightFoot", "across", -32.6),      # foot 32.6 degrees steeper than at rest (header, The heel)
            ("walk", "leftFoot", "across", -31.4),       # the walk's planted foot 31.4 degrees steeper
            ("walk", "rightFoot", "across", -31.4),
            ("idle", "leftUpperArm", "ahead", -10.0),    # the arms out from the thighs (header, The arms): the
            ("idle", "rightUpperArm", "ahead", 12.0),    # hands 1 to 3 cm clear of them, 5 to 8 cm inside before
            ("walk", "leftUpperArm", "ahead", -12.0),
            ("walk", "rightUpperArm", "ahead", 13.0),
            ("run", "leftUpperArm", "ahead", -8.0),
            ("run", "rightUpperArm", "ahead", 8.0),
            ("sprint", "spine", "across", -3.0),         # the sprint upright toward the run
            ("sprint", "chest", "across", -3.0),
            ("sprint", "upperChest", "across", -2.0),
            ("sprint", "leftUpperArm", "ahead", -8.0),
            ("sprint", "rightUpperArm", "ahead", 8.0),
            ("sprint", "leftLowerArm", "up", 20.0),     # the forearms out of the middle of the chest
            ("sprint", "rightLowerArm", "up", -20.0),
            ("start", "spine", "across", -10.0),         # the start upright toward the run: 27 to 34 degrees of
            ("start", "chest", "across", -9.0),          # lean (the run 9 to 17) to 10 to 18; the lean layer adds
            ("start", "upperChest", "across", -7.0),     # its own on the speeding up (src/render/Lean.h)
            ("stop", "spine", "across", -9.0),           # the stop's bow at the plant (39 degrees) to 24; the end
            ("stop", "chest", "across", -7.0),           # leans 5 back (9 before), faded into the idle
            ("stop", "upperChest", "across", -5.0))
# the clips whose lowest foot is set on the ground (header, The ground)
GROUNDED = ("idle", "walk", "run", "sprint", "start", "stop", "turn")
# clip, joint, share of its motion round the loop's mean that is kept (header, The style)
STYLE_SCALE = (("walk", "leftUpperLeg", 0.75), ("walk", "rightUpperLeg", 0.75),      # the stride a quarter shorter
               ("walk", "leftLowerLeg", 0.9), ("walk", "rightLowerLeg", 0.9),
               ("walk", "leftUpperArm", 0.6), ("walk", "rightUpperArm", 0.6),        # the arms swing less
               ("run", "leftUpperLeg", 0.78), ("run", "rightUpperLeg", 0.78),
               ("run", "leftLowerLeg", 0.85), ("run", "rightLowerLeg", 0.85),
               ("run", "leftUpperArm", 0.75), ("run", "rightUpperArm", 0.75),
               ("run", "leftLowerArm", 0.8), ("run", "rightLowerArm", 0.8))
# clip, joint, axis, degrees: rows as POSE_FIX's, after the scale (header, The style)
STYLE_FIX = (("walk", "leftUpperArm", "ahead", 1.0),     # the arms nearer the skirt
             ("walk", "rightUpperArm", "ahead", -1.0),
             ("walk", "leftLowerArm", "across", -10.0),  # the elbows a little bent
             ("walk", "rightLowerArm", "across", -10.0),
             ("run", "leftUpperArm", "ahead", -2.0),     # the arms a little out and round, the hands beside the skirt
             ("run", "rightUpperArm", "ahead", 2.0),
             ("run", "leftUpperArm", "up", -6.0),
             ("run", "rightUpperArm", "up", 6.0),
             ("run", "leftLowerArm", "up", -12.0),     # the fists out of the middle of the belly
             ("run", "rightLowerArm", "up", 12.0))
# clip: degrees of the hips' roll at its most, the hip over the foot on the ground up (header, The style)
STYLE_SWAY = {"walk": 4.0, "run": 2.5}
SWAY_SPINE = 0.6            # share of the hips' roll the spine turns back
# gait: (metres from the middle to each ankle on the ground, degrees its toes point out) (header, The tracks)
TRACKS = {"walk": (0.065, 8.0), "run": (0.06, 6.0), "sprint": (0.055, 5.0), "start": (0.06, 6.0)}
LATERAL_KEEP = 0.5          # share of the clip's motion of a foot across that is kept round its line
MIDLINE_MARGIN = 0.045      # metres: an ankle comes no nearer the middle (half a sole: the sole never crosses it)
# the .dls's name: share of STYLE_SWAY, rows (clip, joint, axis, degrees) after STYLE_FIX (header, The character)
CHARACTERS = {"player": {"sway": 0.5,                                    # Nagi: restrained and quiet
                         "fix": (("walk", "head", "ahead", 1.5),       # the head 1.5 degrees aside
                                 ("walk", "head", "across", 2.0),      # and 2 down: she looks at the way ahead
                                 ("run", "head", "ahead", 1.0),
                                 ("run", "head", "across", 2.0))}}
AXES = {"across": (1.0, 0.0, 0.0), "up": (0.0, 1.0, 0.0), "ahead": (0.0, 0.0, 1.0)}   # model space: right, up, front
GROUND_BAND = 0.03          # metres: a foot this close to its lowest is on the ground
TAKE_OFF = 0.02             # metres: the lower foot this far over its height in the first frame has left the ground
FLIGHT_MAX = 0.01           # metres: the most a move's lower foot leaves the ground (header, The ground)
MOVE_CROUCH = 0.5           # share of a move's hips drop under their rest height that is kept (header, The crouch)
CROUCH_BEND_LEAST = 15.0    # degrees a knee stays bent at least where the crouch is made shallower
CROUCH_SMOOTH_SECONDS = 0.1  # seconds each side of a frame over which the hips' raise is smoothed
BLENDER_TO_GAME = np.array([[-1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]])   # column vectors: p' = C p

# Mixamo bone (without "mixamorig:") -> VRM 1.0 humanoid joint
JOINT_MAP = {"Hips": "hips", "Spine": "spine", "Spine1": "chest", "Spine2": "upperChest", "Neck": "neck",
             "Head": "head"}
for side, Side in (("left", "Left"), ("right", "Right")):
    JOINT_MAP.update({Side + "Shoulder": side + "Shoulder", Side + "Arm": side + "UpperArm",
                      Side + "ForeArm": side + "LowerArm", Side + "Hand": side + "Hand",
                      Side + "UpLeg": side + "UpperLeg", Side + "Leg": side + "LowerLeg", Side + "Foot": side + "Foot",
                      Side + "ToeBase": side + "Toes", Side + "HandThumb1": side + "ThumbMetacarpal",
                      Side + "HandThumb2": side + "ThumbProximal", Side + "HandThumb3": side + "ThumbDistal"})
    for finger, vrm in (("Index", "Index"), ("Middle", "Middle"), ("Ring", "Ring"), ("Pinky", "Little")):
        for k, part in ((1, "Proximal"), (2, "Intermediate"), (3, "Distal")):
            JOINT_MAP["%sHand%s%d" % (Side, finger, k)] = side + vrm + part


class ClipError(Exception):
    pass


# ---- rotations

def rotation_rows(blender_matrix):
    """A Blender world matrix (column vectors, maybe scaled) as a rotation for row vectors in the game's space."""
    m = np.array(blender_matrix, np.float64)[:3, :3]
    m = m / np.linalg.norm(m, axis=0)                       # each column an axis: drop the importer's scale
    return (BLENDER_TO_GAME @ m @ BLENDER_TO_GAME.T).T      # turned into the game's space, then transposed to rows


def game_point(blender_matrix):
    return BLENDER_TO_GAME @ np.array(blender_matrix, np.float64)[:3, 3]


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


# ---- the retarget

def source_bones(dump):
    """{Mixamo name without prefix: (rest rows, [rows per frame], rest place, [place per frame])}, the last frame
    dropped when it repeats the first (Mixamo writes a loop's first frame again at its end)."""
    bones = {}
    for b in dump["bones"]:
        name = b["name"].split(":")[-1]
        bones[name] = (rotation_rows(b["rest"]), [rotation_rows(p) for p in b["poses"]], game_point(b["rest"]),
                       [game_point(p) for p in b["poses"]])
    frames = dump["frames"]
    if frames > 1 and all(np.abs(v[1][0] - v[1][-1]).max() < 1e-3 for v in bones.values()):
        frames -= 1
    return bones, frames


def retarget(joints, bones, frames):
    """The turns of every joint of the cooked character (cook.read_dls's joints) for every frame, as rotations for
    row vectors in the joint's own axes, and the hips' rise in metres. Returns (turns[frame][joint], rise[frame],
    driven joint indices)."""
    rest = [jt["inverse"][:3, :3].T for jt in joints]     # G0: the inverse of a rotation is its transpose
    local = [jt["local"][:3, :3] for jt in joints]
    index = {jt["name"]: i for i, jt in enumerate(joints)}
    driven = {index[vrm]: src for src, vrm in JOINT_MAP.items() if vrm in index and src in bones}
    if not driven:
        raise ClipError("no joint of the character is driven by a bone of the clip")
    hips = index.get("hips", -1)
    hips_rest_y = cook.bind_globals(joints)[hips][3, 1] if hips >= 0 else 0.0
    source_hips = bones.get("Hips")
    turns, rise = [], []
    for f in range(frames):
        pose = [None] * len(joints)
        frame_turns = []
        for j, jt in enumerate(joints):
            parent = pose[jt["parent"]] if jt["parent"] >= 0 else np.eye(3)
            if j in driven:
                s0, s, _, _ = bones[driven[j]]
                pose[j] = rest[j] @ (s0.T @ s[f])                      # G = G0 * D, D = S0^T S
                frame_turns.append(pose[j] @ parent.T @ local[j].T)     # turn = G * G(parent)^T * localBind^T
            else:
                pose[j] = local[j] @ parent                             # at rest under its parent
                frame_turns.append(np.eye(3))
        turns.append(frame_turns)
        if source_hips is not None and hips >= 0:
            height_rest, height = source_hips[2][1], source_hips[3][f][1]
            rise.append((height - height_rest) * hips_rest_y / height_rest)
        else:
            rise.append(0.0)
    return turns, rise, sorted(driven)


def cut(bones, frames, part):
    """The bones with only the frames first .. end - 1 of `part` (first, end) kept, and their number."""
    first, end = part
    if not 0 <= first < end <= frames:
        raise ClipError("the cut %d .. %d is outside the clip's %d frames" % (first, end - 1, frames))
    return {k: (v[0], v[1][first:end], v[2], v[3][first:end]) for k, v in bones.items()}, end - first


def line_yaw(left, right):
    """The turn round up (radians, + turns ahead toward +X) of the line from `left` to `right` (game space): 0 when it
    runs along +X, as across the figure at rest."""
    side = np.asarray(right) - np.asarray(left)
    return float(np.arctan2(-side[2], side[0]))


def heading(bones, frames):
    """The body's turn round up in every frame from the first (header, The moves): the mean of the lines across the
    thighs and across the upper arms (those the clip has), unwrapped so a turn past half a circle goes on counting."""
    lines = [(a, b) for a, b in (("LeftUpLeg", "RightUpLeg"), ("LeftArm", "RightArm")) if a in bones and b in bones]
    if not lines:
        raise ClipError("a move needs the thighs or the upper arms to find its heading")
    yaws = []
    for f in range(frames):
        x = sum(np.cos(line_yaw(bones[a][3][f], bones[b][3][f])) for a, b in lines)
        z = sum(np.sin(line_yaw(bones[a][3][f], bones[b][3][f])) for a, b in lines)
        yaws.append(np.arctan2(z, x))                # the mean of the angles as the mean of their unit vectors
    yaws = np.unwrap(yaws)
    return yaws - yaws[0]


def strip_heading(bones, yaws):
    """The bones with each frame's heading turned back out of their world turns: S'(f) = S(f) * turn(up, -heading),
    the opposite turn coming after (row vectors), so the whole figure faces ahead and keeps its own twist."""
    back = [turn_about(AXES["up"], -np.degrees(y)) for y in yaws]
    return {k: (v[0], [s @ b for s, b in zip(v[1], back)], v[2], v[3]) for k, v in bones.items()}


def travel(joints, bones, frames):
    """The hips' metres ahead (+Z) from the first frame, scaled from the source's hips height to the character's, never
    going back (header, The moves)."""
    hips = next(i for i, jt in enumerate(joints) if jt["name"] == "hips")
    _, _, rest, places = bones["Hips"]
    scale = cook.bind_globals(joints)[hips][3, 1] / rest[1]
    ahead = [(places[f][2] - places[0][2]) * scale for f in range(frames)]
    return list(np.maximum.accumulate(ahead))


def pose_fix(joints, turns, driven, fixes):
    """The turns with the correction put on (header, The correction): fixes = [(joint, axis name, degrees)], each
    F = G0 R G0^T applied before the joint's turn in every frame. A joint the clip does not drive is an error, as
    its turn is not written."""
    index = {jt["name"]: i for i, jt in enumerate(joints)}
    for joint, axis, degrees in fixes:
        j = index.get(joint, -1)
        if j not in driven:
            raise ClipError("the correction names %s, which the clip does not drive" % joint)
        rest = joints[j]["inverse"][:3, :3].T                   # G0, the joint's rest in model space
        fix = rest @ turn_about(AXES[axis], degrees) @ rest.T   # F = G0 R G0^T
        for frame_turns in turns:
            frame_turns[j] = fix @ frame_turns[j]
    return turns


def slerp(a, b, t):
    """The unit quaternion a share t of the way from a to b along the shorter arc (t past 0 .. 1 goes on along it)."""
    if np.dot(a, b) < 0.0:
        b = -b
    angle = np.arccos(min(1.0, float(np.dot(a, b))))
    if angle < 1e-9:
        return np.array(b, np.float64)
    return (np.sin((1.0 - t) * angle) * a + np.sin(t * angle) * b) / np.sin(angle)


def scale_motion(joints, turns, driven, scales):
    """The turns with each joint's motion round its mean over the loop scaled (header, The style): scales = [(joint,
    share)]; each frame's q becomes slerp(mean, q, share)."""
    index = {jt["name"]: i for i, jt in enumerate(joints)}
    for joint, share in scales:
        j = index.get(joint, -1)
        if j not in driven:
            raise ClipError("the style scales %s, which the clip does not drive" % joint)
        qs = [quaternion_of(frame_turns[j]) for frame_turns in turns]
        qs = [q if np.dot(q, qs[0]) >= 0.0 else -q for q in qs]     # one side of the sphere, so the mean is a turn
        mean = np.mean(qs, axis=0)
        mean /= np.linalg.norm(mean)
        for frame_turns, q in zip(turns, qs):
            frame_turns[j] = rows_of(slerp(mean, q, share))
    return turns


def sway(joints, turns, rise, driven, degrees, sync):
    """(turns, rise) with the hips rolled with the loop, the upper legs and part of the spine turned back, and the hips
    lowered by what the roll lifts the higher foot (header, The style)."""
    index = {jt["name"]: i for i, jt in enumerate(joints)}
    parts = (("hips", 1.0), ("spine", -SWAY_SPINE), ("leftUpperLeg", -1.0), ("rightUpperLeg", -1.0))
    for joint, _ in parts + (("leftFoot", 0.0), ("rightFoot", 0.0)):
        if index.get(joint, -1) not in driven:
            raise ClipError("the sway turns %s, which the clip does not drive" % joint)
    feet = [index["leftFoot"], index["rightFoot"]]
    frames = len(turns)
    lowered = []
    for f, (frame_turns, r) in enumerate(zip(turns, rise)):
        before = model_places(joints, frame_turns, r)[feet, 1]
        roll = -degrees * np.sin(2.0 * np.pi * (f - sync) / frames)
        for joint, share in parts:
            j = index[joint]
            rest = joints[j]["inverse"][:3, :3].T
            frame_turns[j] = rest @ turn_about(AXES["ahead"], share * roll) @ rest.T @ frame_turns[j]
        # the roll turns the pelvis round its middle, so one hip joint rises and the other sinks with the legs under
        # them; the hips come down by the rise, so the foot on the ground stays on it and the swinging one sinks
        lift = model_places(joints, frame_turns, r)[feet, 1] - before
        lowered.append(r - float(lift.max()))
    return turns, lowered


def stylise(joints, turns, rise, driven, fps, style):
    """(turns, rise) with the style put on a gait (header, The style): style = {"scale": [(joint, share)], "fix":
    [(joint, axis, degrees)], "sway": degrees}, each part optional."""
    turns = scale_motion(joints, turns, driven, style.get("scale", ()))
    turns = pose_fix(joints, turns, driven, style.get("fix", ()))
    if style.get("sway"):
        turns, rise = sway(joints, turns, rise, driven, style["sway"], gait(joints, turns, rise, fps)[1])
    return turns, rise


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
    out = list(frame_turns)
    for side, target in targets.items():
        u, low, foot = index[side + "UpperLeg"], index[side + "LowerLeg"], index[side + "Foot"]
        hip, knee, ankle = g[u][3], g[low][3], g[foot][3]
        target = np.asarray(target, np.float64)
        new_knee = two_bone_knee(hip, knee, ankle, target, bends.get(side) if bends else None)
        upper = g[u][:3, :3] @ turn_from_to(knee - hip, new_knee - hip)
        lower = g[low][:3, :3] @ turn_from_to(ankle - knee, target - new_knee)
        sole = foot_turns[side] if foot_turns and side in foot_turns else g[foot][:3, :3]
        out[u] = upper @ g[joints[u]["parent"]][:3, :3].T @ local[u].T     # turn = G * G(parent)^T * localBind^T
        out[low] = lower @ upper.T @ local[low].T
        out[foot] = sole @ lower.T @ local[foot].T
    return out


def leg_bend(hip, knee, ankle):
    """Degrees the knee is bent (0: straight)."""
    a, b = hip - knee, ankle - knee
    return 180.0 - np.degrees(np.arccos(np.clip(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)), -1.0, 1.0)))


def reachable_raise(joints, frame_turns, rise, bend_least):
    """Metres the hips of one frame can go up with both ankles held where they are and each knee kept bent at least
    `bend_least` degrees (or as the clip has it, where it is straighter): for a hip p and ankle a, the most reach is
    d = sqrt(t^2 + s^2 + 2 t s cos(bend)) (thigh t, shin s), and the hips rise r with h^2 + (p.y + r - a.y)^2 = d^2,
    h the level distance of p and a."""
    index = {jt["name"]: i for i, jt in enumerate(joints)}
    places = model_places(joints, frame_turns, rise)
    most = np.inf
    for side in (s for s in ("left", "right") if s + "Foot" in index):
        hip, knee, ankle = (places[index[side + n]] for n in ("UpperLeg", "LowerLeg", "Foot"))
        t, s = np.linalg.norm(knee - hip), np.linalg.norm(ankle - knee)
        reach = max(np.sqrt(t * t + s * s + 2 * t * s * np.cos(np.radians(bend_least))), np.linalg.norm(ankle - hip))
        h2 = (hip[0] - ankle[0]) ** 2 + (hip[2] - ankle[2]) ** 2
        most = min(most, max(0.0, np.sqrt(max(reach * reach - h2, 0.0)) - (hip[1] - ankle[1])))
    return most


def under_and_smooth(values, half):
    """A smooth curve never above `values`: the least within `half` frames each side (an erosion), then the mean over
    the same window. Every mean holds only minima over windows that reach the frame itself, so it is at most the
    frame's own value; the ends use the part of the window inside the clip."""
    v = np.asarray(values, np.float64)
    n = len(v)
    least = np.array([v[max(0, f - half):f + half + 1].min() for f in range(n)])
    return np.array([least[max(0, f - half):f + half + 1].mean() for f in range(n)])


def tracks(joints, turns, rise, half, toe_out):
    """(turns) of a gait with each foot on its own line (header, The tracks): the ankles moved across so that, on the
    ground, each is `half` metres from the middle, the clip's motion across kept LATERAL_KEEP and never nearer the
    middle than MIDLINE_MARGIN; each foot turned round up by one angle so its toes point `toe_out` degrees out on the
    ground; the legs solved for it, each knee bent the way its foot points on the ground."""
    index = {jt["name"]: i for i, jt in enumerate(joints)}
    places = np.array([model_places(joints, t, r) for t, r in zip(turns, rise)])
    plan = {}
    for side, sign in (("left", -1.0), ("right", 1.0)):
        ankle, toes = places[:, index[side + "Foot"]], places[:, index[side + "Toes"]]
        low = ankle[:, 1] < ankle[:, 1].min() + GROUND_BAND
        yaw = np.degrees(np.arctan2(toes[:, 0] - ankle[:, 0], toes[:, 2] - ankle[:, 2]))   # + toward the right
        across = sign * half + LATERAL_KEEP * (ankle[:, 0] - ankle[low, 0].mean())
        angle = np.radians(sign * toe_out - yaw[low].mean())     # one turn round up for every frame of the foot
        turn = turn_from_to((0.0, 0.0, 1.0), (np.sin(angle), 0.0, np.cos(angle)))
        toes_in = np.maximum(0.0, -sign * ((toes - ankle) @ turn)[:, 0])     # the toes nearer the middle than the ankle
        across = sign * np.maximum(sign * across, MIDLINE_MARGIN + toes_in)
        plan[side] = (sign, across, turn)
    out = []
    for f, (t, r) in enumerate(zip(turns, rise)):
        g = model_globals(joints, t, r)
        targets, soles, bends = {}, {}, {}
        for side, (sign, across, turn) in plan.items():
            ankle = places[f, index[side + "Foot"]]
            targets[side] = np.array([across[f], ankle[1], ankle[2]])
            soles[side] = g[index[side + "Foot"]][:3, :3] @ turn
            bends[side] = np.array([sign * np.sin(np.radians(toe_out)), 0.0, np.cos(np.radians(toe_out))])
        out.append(set_legs(joints, t, r, targets, soles, bends))
    return out


def shallow_crouch(joints, turns, rise, keep, bend_least, half):
    """(turns, rise) of a move with the hips' drop under their rest height kept to the share `keep`, the ankles held
    where the clip put them by the legs (header, The crouch)."""
    want = [(1.0 - keep) * max(0.0, -r) for r in rise]
    most = [reachable_raise(joints, t, r, bend_least) for t, r in zip(turns, rise)]
    raised = under_and_smooth(np.minimum(want, most), half)
    index = {jt["name"]: i for i, jt in enumerate(joints)}
    out_turns, out_rise = [], []
    for t, r, up in zip(turns, rise, raised):
        places = model_places(joints, t, r)
        ankles = {side: places[index[side + "Foot"]] for side in ("left", "right") if side + "Foot" in index}
        out_turns.append(set_legs(joints, t, r + up, ankles))
        out_rise.append(r + float(up))
    return out_turns, out_rise


def gait(joints, turns, rise, fps):
    """(metres of one loop, frame where the left foot is furthest forward) of an in-place gait, measured on the
    character's own legs."""
    index = {jt["name"]: i for i, jt in enumerate(joints)}
    feet = [index["leftFoot"], index["rightFoot"]]
    places = np.array([model_places(joints, t, r)[feet] for t, r in zip(turns, rise)])   # frame, foot, xyz
    return ground_speed(places, fps) * len(turns) / fps, int(np.argmax(places[:, 0, 2]))


def ground_speed(places, fps):
    """The speed (m/s) at which a foot on the ground slides back, places[frame][foot] = (x, y, z) in model space:
    the median over every step from a frame to the next (the last to the first) of a foot near its lowest."""
    frames = len(places)
    speeds = []
    for f in range(frames):
        nxt = (f + 1) % frames
        for k in range(2):
            low = places[:, k, 1].min()
            if places[f, k, 1] < low + GROUND_BAND and places[nxt, k, 1] < low + GROUND_BAND:
                speeds.append((places[f, k, 2] - places[nxt, k, 2]) * fps)   # backward along +Z, the front
    return float(np.median(speeds)) if speeds else 0.0


def take_off(rise, low_foot):
    """The frame a jump leaves the ground: after the deepest crouch of the hips (rise[f], before their highest point),
    the first frame where the lower foot (low_foot[f], model space) is TAKE_OFF over its height in the first frame.
    0 when there is none."""
    rise = np.asarray(rise)
    low_foot = np.asarray(low_foot)
    crouch = int(np.argmin(rise[:int(np.argmax(rise)) + 1]))
    for f in range(crouch, len(rise)):
        if low_foot[f] > low_foot[0] + TAKE_OFF:
            return f
    return 0


def lower_foot(joints, turns, rise):
    """The height of the lower ankle in every frame (model space)."""
    index = {jt["name"]: i for i, jt in enumerate(joints)}
    feet = [index["leftFoot"], index["rightFoot"]]
    return [model_places(joints, t, r)[feet][:, 1].min() for t, r in zip(turns, rise)]


def ground_shift(joints, turns, rise):
    """The metres to add to every frame's hips rise so that the lowest foot of the clip is on the ground (header,
    The ground): over all frames and both feet, the least height of the ankle and of the toes over their own heights
    at rest, negated."""
    index = {jt["name"]: i for i, jt in enumerate(joints)}
    feet = [index[n] for n in ("leftFoot", "rightFoot", "leftToes", "rightToes") if n in index]
    rest = model_places(joints, [np.eye(3)] * len(joints), 0.0)[feet, 1]
    lowest = min((model_places(joints, t, r)[feet, 1] - rest).min() for t, r in zip(turns, rise))
    return -float(lowest)


def cap_flight(joints, turns, rise, most):
    """The hips rise with every frame lowered where the lower foot (ankle or toes, over its height at rest) is more than
    `most` metres off the ground, by that excess: no frame leaves the ground with both feet (header, The ground)."""
    index = {jt["name"]: i for i, jt in enumerate(joints)}
    feet = [index[n] for n in ("leftFoot", "rightFoot", "leftToes", "rightToes") if n in index]
    rest = model_places(joints, [np.eye(3)] * len(joints), 0.0)[feet, 1]
    capped = []
    for t, r in zip(turns, rise):
        low = float((model_places(joints, t, r)[feet, 1] - rest).min())
        capped.append(r - max(0.0, low - most))
    return capped


def style_of(clip, character):
    """The style of a clip for the character of that name (headers The style and The character): STYLE_SCALE's and
    STYLE_FIX's rows of the clip, then the character's rows, and STYLE_SWAY times the character's share."""
    own = CHARACTERS.get(character, {})
    return {"scale": [(joint, share) for c, joint, share in STYLE_SCALE if c == clip],
            "fix": [(joint, axis, degrees) for c, joint, axis, degrees in STYLE_FIX + own.get("fix", ()) if c == clip],
            "sway": STYLE_SWAY.get(clip, 0.0) * own.get("sway", 1.0), "tracks": TRACKS.get(clip)}


def cook_clip(joints, dump, kind, fixes=(), grounded=False, part=None, style=None):
    bones, frames = source_bones(dump)
    if part is not None:
        bones, frames = cut(bones, frames, part)
    moved, yaws = [0.0] * frames, [0.0] * frames
    if kind == "move":
        moved = travel(joints, bones, frames)
        yaws = list(heading(bones, frames))
        bones = strip_heading(bones, yaws)
    turns, rise, driven = retarget(joints, bones, frames)
    turns = pose_fix(joints, turns, driven, fixes)
    if style:
        turns, rise = stylise(joints, turns, rise, driven, dump["fps"], style)
    if style and style.get("tracks"):
        turns = tracks(joints, turns, rise, *style["tracks"])
    if grounded:
        shift = ground_shift(joints, turns, rise)
        rise = [r + shift for r in rise]
    if kind == "move":
        rise = cap_flight(joints, turns, rise, FLIGHT_MAX)
        turns, rise = shallow_crouch(joints, turns, rise, MOVE_CROUCH, CROUCH_BEND_LEAST,
                                     int(round(CROUCH_SMOOTH_SECONDS * dump["fps"])))
    loop, sync = 0.0, 0
    if kind == "gait":
        loop, sync = gait(joints, turns, rise, dump["fps"])
    elif kind == "once":
        sync = take_off(rise, lower_foot(joints, turns, rise))
    quats = []
    for frame_turns in turns:
        q = [quaternion_of(frame_turns[j]) for j in driven]
        if quats:                                   # the same sign as the frame before: no flip between frames
            q = [qi if np.dot(qi, prev) >= 0 else -qi for qi, prev in zip(q, quats[-1])]
        quats.append(q)
    return {"frames": frames, "fps": dump["fps"], "loop": loop, "sync": sync,
            "tracks": [joints[j]["name"] for j in driven], "rise": rise, "travel": moved, "heading": yaws,
            "quats": quats}


# ---- the file

def write_dla(clips, out):
    data = bytearray(struct.pack("<4s2I", MAGIC, VERSION, len(clips)))
    for name, c in clips:
        data += cook.fixed(name, NAME_BYTES)
        data += struct.pack("<2I3f", c["frames"], len(c["tracks"]), c["fps"], c["loop"], c["sync"])
        for t in c["tracks"]:
            data += cook.fixed(t, NAME_BYTES)
        for rise, ahead, yaw, q in zip(c["rise"], c["travel"], c["heading"], c["quats"]):
            data += struct.pack("<3f", rise, ahead, yaw) + np.array(q, "<f4").tobytes()
    pathlib.Path(out).write_bytes(bytes(data))


def read_dla(path):
    """The file read back (for the tests): [(name, {frames, fps, loop, sync, tracks, rise, travel, heading,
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
        rise, ahead, yaws, quats = [], [], [], []
        for _ in range(frames):
            values = np.frombuffer(data, "<f4", 3 + 4 * tracks, at).astype(np.float64)
            rise.append(values[0])
            ahead.append(values[1])
            yaws.append(values[2])
            quats.append(values[3:].reshape(tracks, 4))
            at += 4 * (3 + 4 * tracks)
        clips.append((name, {"frames": frames, "fps": fps, "loop": loop, "sync": sync, "tracks": names,
                             "rise": rise, "travel": ahead, "heading": yaws, "quats": quats}))
    if at != len(data):
        raise ClipError("%s: %d bytes left over" % (path, len(data) - at))
    return clips


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("character", help="the cooked character (.dls) the clips drive")
    ap.add_argument("dumps", help="the folder of clipdump.py's .json files")
    ap.add_argument("out", help="the clip file to write (.dla)")
    args = ap.parse_args()
    joints = cook.read_dls(args.character)["joints"]
    character = pathlib.Path(args.character).stem
    print("clips: %s %s" % (character, "has its own style rows" if character in CHARACTERS else "gets the style alone"))
    clips = []
    for name, stem, kind, optional in CLIPS:
        path = pathlib.Path(args.dumps) / (stem + ".json")
        if not path.exists() and optional:
            print("clips: no %s (%s); %s" % (name, path.name, "the game runs faster in the run instead" if kind == "gait"
                                              else "the game builds that pose in code"))
            continue
        if not path.exists():
            raise ClipError("%s: missing (run tools/skin/clipdump.py first)" % path)
        fixes = [(joint, axis, degrees) for clip, joint, axis, degrees in POSE_FIX if clip == name]
        style = style_of(name, character)
        c = cook_clip(joints, json.loads(path.read_text()), kind, fixes, name in GROUNDED, CUTS.get(name), style)
        clips.append((name, c))
        if kind == "move":
            print("clips: %s from %s, %d frames, %d tracks, %.2f m ahead, turns %.0f degrees" % (
                name, path.name, c["frames"], len(c["tracks"]), c["travel"][-1], np.degrees(c["heading"][-1])))
            continue
        speed = c["loop"] * c["fps"] / c["frames"]
        print("clips: %s from %s, %d frames, %d tracks, %.2f m a loop (%.2f m/s), starts at frame %d"
              % (name, path.name, c["frames"], len(c["tracks"]), c["loop"], speed, c["sync"]))
    write_dla(clips, args.out)
    print("clips: wrote %s" % args.out)


if __name__ == "__main__":
    try:
        main()
    except (ClipError, cook.CookError) as e:
        sys.exit("clips: %s" % e)
