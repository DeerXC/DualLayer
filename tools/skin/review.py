"""The review of the character's motion: the scenes of data/motion/standard.toml are played in the game, every joint is
traced in every frame, and the motion as shown (every layer over the clips included) is measured against the standard.

Usage (from the repository root, after a Release build; docs/DESIGN.md 6.7 has the standard in words):
  python tools/skin/review.py [--only run,walk] [--skin FILE.dls]     plays, measures, prints; exit 1 outside the standard
  python tools/skin/review.py --film OUT.gif [--only run] [--beside FILE.dls]
                                                                     the same scenes as a film at the game's speed, a
                                                                     second character file beside the first
--skin and --beside take another character file with its motion beside it (NAME.dls, NAME.dla): a new cook against the
last one. The traces stay in build/review/NAME.tsv: a line a frame, 60 a second.

Input:  data/motion/standard.toml, build/x64/Release/DualLayer.exe, build/skin/player.dls
Output: build/review/*.tsv, the film

Why a trace of the game: the cooked clips alone passed every check while the game showed a snap at each change, because
the lean, the arms' lag, the foot lock and the fades all come after the clips. Why no pictures are measured: a still
says nothing of time, and the faults that read as unnatural are in time (a joint that turns too sharply, parts that
move at one moment, a part that never moves)."""
import argparse
import pathlib
import subprocess
import sys
import tomllib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from running import QUIET  # noqa: E402

EXE = ROOT / "build/x64/Release/DualLayer.exe"
OUT = ROOT / "build/review"
SCENES = ROOT / "data/motion/standard.toml"
FPS = 60.0


def read_trace(path):
    """{"frame", "yaw", "speed", "node", "cycle", "joints": {name: (frames, 3) metres in the world}} of a trace."""
    lines = [line.split("\t") for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines()]
    head, rows = lines[0], lines[1:]
    column = {name: i for i, name in enumerate(head)}
    at = lambda name: np.array([float(r[column[name]]) for r in rows])
    joints = {n[:-2]: np.stack([at(n[:-2] + "." + axis) for axis in "xyz"], 1) for n in head if n.endswith(".x")}
    return {"frame": at("frame").astype(int), "yaw": at("yaw"), "speed": at("speed"), "cycle": at("cycle"),
            "node": [r[column["node"]] for r in rows], "joints": joints}


def in_body(trace):
    """The joints in the figure's own axes from the point between her feet: x to her right, y up, z ahead."""
    s, c = np.sin(trace["yaw"]), np.cos(trace["yaw"])
    feet = trace["joints"]["feet"]
    out = {}
    for name, place in trace["joints"].items():
        d = place if name == "gaze" else place - feet
        out[name] = np.stack([c * d[:, 0] - s * d[:, 2], d[:, 1], s * d[:, 0] + c * d[:, 2]], 1)
    return out


def turn_of(left, right):
    """The turn of a line from one side to the other about the upright, in degrees (0: square ahead)."""
    d = left - right
    return np.degrees(np.arctan2(d[:, 2], -d[:, 0]))


def angle_between(u, v):
    return np.degrees(np.arccos(np.clip((u * v).sum(1) / np.linalg.norm(u, axis=1) / np.linalg.norm(v, axis=1), -1, 1)))


def first_wave(values):
    """(size, phase of the peak 0 .. 1) of the part of a cycle's curve that swings once a cycle."""
    f = np.fft.rfft(values)[1] / len(values) * 2.0
    return abs(f), float(-np.angle(f) / (2.0 * np.pi)) % 1.0


def later(a, b):
    """How much of a cycle b's peak comes after a's, -0.5 .. 0.5."""
    return (first_wave(b)[1] - first_wave(a)[1] + 0.5) % 1.0 - 0.5


def sharpest(path):
    """The largest change of a joint's velocity from one frame to the next, cm per frame per frame."""
    if len(path) < 3:
        return 0.0
    return float(np.linalg.norm(path[2:] - 2 * path[1:-1] + path[:-2], axis=1).max() * 100.0)


def gait_measures(trace, height):
    """A steady gait, over one cycle: sizes in % of the height or degrees, delays in frames."""
    body = in_body(trace)
    turns = np.unwrap(trace["cycle"] * 2 * np.pi) / (2 * np.pi)
    frames = int(round((len(turns) - 1) / (turns[-1] - turns[0])))
    if len(turns) < frames + 1:
        raise ValueError("the scene is shorter than one cycle")
    order = np.argsort(trace["cycle"][:frames])
    phase = trace["cycle"][:frames][order]
    grid = np.arange(64) / 64.0

    def curve(values):
        v = values[:frames][order]
        return np.interp(grid, np.r_[phase - 1, phase, phase + 1], np.tile(v, 3))

    percent = 100.0 / height
    size = lambda v: float(np.ptp(v))
    hips = curve(turn_of(body["leftUpperLeg"], body["rightUpperLeg"]))
    shoulders = curve(turn_of(body["leftUpperArm"], body["rightUpperArm"]))
    trunk = body["neck"] - body["hips"]
    m = {"cycle_seconds": frames / FPS,
         "head_bounce": size(curve(body["head"][:, 1])) * percent, "head_sway": size(curve(body["head"][:, 0])) * percent,
         "hips_sway": size(curve(body["hips"][:, 0])) * percent, "hips_turn": size(hips), "shoulders_turn": size(shoulders),
         "lean": float(np.degrees(np.arctan2(trunk[:, 2], trunk[:, 1]))[:frames].mean()),
         "trunk_gives": size(curve(np.degrees(np.arctan2(trunk[:, 2], trunk[:, 1])))),
         "shoulders_after_hips": abs(later(-hips, shoulders)) * frames}
    swings = []
    for side in ("left", "right"):
        upper = body[side + "LowerArm"] - body[side + "UpperArm"]
        fore = body[side + "Hand"] - body[side + "LowerArm"]
        hand = body[side + "MiddleProximal"] - body[side + "Hand"]
        arm = curve(np.degrees(np.arctan2(upper[:, 2], -upper[:, 1])))
        elbow = curve(angle_between(upper, fore))
        swings.append(size(arm))
        m[side + "_arm_swing"] = size(arm)
        m[side + "_elbow"] = float(elbow.mean())
        m[side + "_forearm_after_arm"] = later(arm, elbow) * frames
        m[side + "_wrist_moves"] = size(curve(angle_between(fore, hand)))
        # the share of the cycle the arm spends within a sixth of its swing from either end: an even pendulum has 0.54
        near = np.minimum(arm - arm.min(), arm.max() - arm) < size(arm) / 6
        m[side + "_arm_held"] = float(near.mean())
        foot = body[side + "Foot"][:frames]
        low = foot[:, 1] < foot[:, 1].min() + 0.012
        ball = (body[side + "Toes"] - body[side + "Foot"])[:frames][low]
        out = np.degrees(np.arctan2(ball[:, 0], ball[:, 2])) * (-1 if side == "left" else 1)
        m[side + "_toes_out"] = float(out.mean())
        m[side + "_foot_across"] = float(np.abs(foot[low][:, 0]).mean()) * percent
        world = trace["joints"][side + "Toes"][:frames]
        step = np.linalg.norm(np.diff(world[:, [0, 2]], axis=0), axis=1) * 100.0
        m[side + "_foot_slides"] = float(np.median(step[low[1:] & low[:-1]])) if (low[1:] & low[:-1]).any() else 0.0
    m["arms_differ"] = abs(swings[0] - swings[1])
    # the step: how far the feet are apart, how straight the leg stood on is as the other passes it, and when in a step
    # (0: the foot lands, 1: the other does) the hips are highest
    left, right = body["leftFoot"][:frames], body["rightFoot"][:frames]
    apart = left[:, 2] - right[:, 2]
    m["step_length"] = size(apart) * 0.5 * percent
    knees = [angle_between(body[s + "LowerLeg"] - body[s + "UpperLeg"], body[s + "Foot"] - body[s + "LowerLeg"])[:frames]
             for s in ("left", "right")]
    passing = np.abs(apart) < 0.12 * size(apart)
    m["standing_knee"] = float(np.where(left[:, 1] < right[:, 1], *knees)[passing].mean())
    twice = np.fft.rfft(curve(body["hips"][:, 1]))[2]
    m["highest_in_step"] = float(-np.angle(twice) / (2.0 * np.pi)) % 1.0
    return {**m, **sharp_measures(trace)}


def sharp_measures(trace):
    """The sharpest moment of the head, the hands and the feet, seen from the hips (what the body itself does), along the
    world's axes: her own turn with the heading, whose speed the game sets, and would show as a snap of every joint."""
    joints = trace["joints"]
    seen = lambda joint: sharpest(joints[joint] - joints["hips"])
    return {"head_sharp": seen("head"), "hands_sharp": max(seen("leftHand"), seen("rightHand")),
            "feet_sharp": max(seen("leftFoot"), seen("rightFoot"))}


def change_measures(trace, height):
    """A start, a stop or a turn: the sharpest moments, and how long the head takes to come to rest over the hips."""
    body = in_body(trace)
    head = (body["head"] - body["hips"])
    off = np.linalg.norm(head - head[-1], axis=1)
    moving = np.nonzero(off > 0.01)[0]
    settle = (moving[-1] + 1) / FPS if len(moving) else 0.0
    return {**sharp_measures(trace), "head_settles": settle,
            "move_frames": float(sum(node != "ground" for node in trace["node"])),
            "hips_dip": float(body["hips"][0, 1] - body["hips"][:, 1].min()) * 100.0 / height}


def feet_drag(trace):
    """cm: the longest way that a foot goes along the ground without leaving it. In a change the clip keeps a planted foot at one
    place before the body, so a foot that is down elsewhere as the change begins is pulled over the ground to it."""
    longest = 0.0
    for side in ("left", "right"):
        toes = trace["joints"][side + "Toes"]  # the ball: the ankle goes round it as she turns
        down = toes[:, 1] < np.percentile(toes[:, 1], 5) + 0.012
        way = 0.0
        for step, on in zip(np.linalg.norm(np.diff(toes[:, [0, 2]], axis=0), axis=1), down[1:] & down[:-1]):
            way = way + step if on else 0.0
            longest = max(longest, way)
    return longest * 100.0


def moved(keys, later):
    """The keys of a scene with every line after the first `later` frames later."""
    return keys[:1] + ["%d %s" % (int(k.split(" ", 1)[0]) + later, k.split(" ", 1)[1]) for k in keys[1:]]


def stand_measures(trace, height):
    """Standing: alive, but quiet."""
    body = in_body(trace)
    head, chest = body["head"], body["upperChest"]
    step = np.linalg.norm(np.diff(head, axis=0), axis=1) * 100.0
    feet = max(np.ptp(body[s + "Foot"][:, k]) for s in ("left", "right") for k in (0, 2))
    return {"head_drifts": float(np.linalg.norm(np.ptp(head, axis=0))) * 100.0 / height,
            "chest_breathes": float(np.ptp(chest[:, 1])) * 100.0, "head_speed": float(step.max()),
            "feet_move": float(feet) * 100.0, **sharp_measures(trace)}


MEASURE = {"gait": gait_measures, "change": change_measures, "stand": stand_measures}


def cut(trace, first, last):
    keep = (trace["frame"] >= first) & (trace["frame"] <= last)
    return {"frame": trace["frame"][keep], "yaw": trace["yaw"][keep], "speed": trace["speed"][keep],
            "cycle": trace["cycle"][keep], "node": [n for n, k in zip(trace["node"], keep) if k],
            "joints": {n: p[keep] for n, p in trace["joints"].items()}}


def judge(measures, limits):
    """[(name, value, low, high, inside)] for every measure the scene has limits for."""
    unknown = set(limits) - set(measures)
    if unknown:
        raise KeyError("no such measure: " + ", ".join(sorted(unknown)))
    return [(n, measures[n], low, high, low <= measures[n] <= high) for n, (low, high) in limits.items()]


def play(steps, last, start, skin=None):
    """Runs the game with the steps of a played run (src/app/Script.h) and closes it after the frame `last`."""
    OUT.mkdir(parents=True, exist_ok=True)
    script = OUT / "play.txt"
    script.write_text("\n".join(steps + ["%d close" % last]) + "\n", encoding="utf-8")
    command = [str(EXE), "--start", *start.split(), "--play", str(script), str(OUT / "play.out"), "--size", "640x640"]
    if skin:
        command += ["--player-skin", skin]
    code = subprocess.run(command, cwd=ROOT, timeout=300, **QUIET).returncode
    if code != 0:
        raise RuntimeError("the game ended with %d" % code)


def film(names, standard, skins, out):
    """The scenes one after the other, each version beside the last, as the player's own camera shows them."""
    from PIL import Image
    shown = []
    for name in names:
        scene = standard["scene"][name]
        first, last = scene["frames"]
        frames = range(max(first - 20, 1), last, 2)
        for k, skin in enumerate(skins):
            shots = ["%d picture %s" % (f, (OUT / ("film%d_%04d.png" % (k, f))).as_posix()) for f in frames]
            play(scene["keys"] + shots, last + 3, standard["start"], skin)
        for f in frames:
            row = [OUT / ("film%d_%04d.png" % (k, f)) for k in range(len(skins))]
            pictures = [Image.open(p).convert("RGB").crop((120, 60, 520, 620)) for p in row]
            both = Image.new("RGB", (400 * len(row), 560))
            for k, picture in enumerate(pictures):
                both.paste(picture, (400 * k, 0))
            shown.append(both.quantize(128))
            for p in row:
                p.unlink()
    shown[0].save(out, save_all=True, append_images=shown[1:], duration=33, loop=0)
    print("review: %s, %d pictures at 30 a second" % (out, len(shown)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", default="")
    parser.add_argument("--skin")
    parser.add_argument("--film")
    parser.add_argument("--beside")
    parser.add_argument("--all", action="store_true", help="prints every measure, not only those with limits")
    a = parser.parse_args()
    standard = tomllib.loads(SCENES.read_text(encoding="utf-8"))
    names = a.only.split(",") if a.only else list(standard["scene"])
    if a.film:
        film(names, standard, [a.skin] + ([a.beside] if a.beside else []), a.film)
        return 0
    failed = 0
    for name in names:
        scene = standard["scene"][name]
        first, last = scene["frames"]
        path = OUT / (name + ".tsv")
        play(["1 trace " + path.as_posix()] + scene["keys"], last + 2, standard["start"], a.skin)
        measures = MEASURE[scene["kind"]](cut(read_trace(path), first, last), standard["height"])
        if "later" in scene:
            drags = []
            for later in scene["later"]:
                play(["1 trace " + path.as_posix()] + moved(scene["keys"], later), last + later + 2, standard["start"], a.skin)
                turned = min(first + 45, last) if "back" in name else last  # after a turn she runs on
                drags.append(feet_drag(cut(read_trace(path), first + later, turned + later)))
            measures["feet_drag"] = max(drags)
            play(["1 trace " + path.as_posix()] + scene["keys"], last + 2, standard["start"], a.skin)
        limits = {**standard.get(scene["kind"], {}), **scene.get("limits", {})}
        rows = judge(measures, limits)
        bad = [r for r in rows if not r[4]]
        failed += len(bad)
        print("%s: %d of %d inside the standard" % (name, len(rows) - len(bad), len(rows)))
        for n, value, low, high, _ in bad:
            print("  OUTSIDE %-24s %7.2f   %g .. %g" % (n, value, low, high))
        if a.all:
            for n, value in measures.items():
                print("  %-24s %7.2f" % (n, value))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
