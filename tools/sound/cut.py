"""cut.py - cuts the recorded sounds of the game (docs/DESIGN.md 10.8) out of the recordings, by the numbers of recorded.toml.

    python tools/sound/cut.py FOLDER [name ...]    cut them (all without a name) into data/recorded/ and check them
    python tools/sound/cut.py --check              measure the files that are there, change nothing

FOLDER holds the recordings as they were downloaded, NUMBER_*.wav (third_party/recordings/SOURCE.txt lists them); they stay out of
git, and the small files cut from them are in it.
"""
import glob
import os
import sys
import tomllib

import numpy as np

import make
import recorded

OUT = os.path.join(make.ROOT, "data", "recorded")
APART = 4.0    # LU between the softest and the loudest step of a walk or a run
LATE = 0.04    # UNITS: seconds from the start of a slot to the blow of a run's step
HISS = -20.0   # dB of the end of a slot against the blow


def numbers():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "recorded.toml"), "rb") as f:
        return tomllib.load(f)


def loader(folder):
    def load(number):
        found = sorted(glob.glob(os.path.join(folder, "**", number + "_*"), recursive=True), key=lambda path: not path.endswith(".wav"))
        if not found:
            raise SystemExit("no recording %s in %s" % (number, folder))
        return recorded.read(found[0])
    return load


def feet(path, p):
    """What the slots of a file of footsteps are: the loudness of the walk and of the run, how far its steps lie apart in loudness,
    the latest blow after the start of a slot (seconds), and the level at the end of a slot against the blow (dB): the hiss that is left."""
    x, rate = make.read(path)
    y = make.at_48k(x, rate)[0].reshape(2 * p["steps"], -1)
    each = np.array([make.loudness(one, False) for one in y])
    blows = [recorded.blow(one) for one in y]
    hiss = [20.0 * np.log10((np.std(one[-7200:-3600]) + 1e-9) / np.std(one[max(at - 960, 0):at + 960])) for one, at in zip(y, blows)]
    walk, run = each[:p["steps"]], each[p["steps"]:]
    return np.mean(walk), np.mean(run), max(np.ptp(walk), np.ptp(run)), max(blows[p["steps"]:]) / 48000.0, np.median(hiss)


def check(name, p):
    good = make.measure(name, p, OUT)
    if "slot" in p:
        walk, run, apart, late, hiss = feet(os.path.join(OUT, name + ".wav"), p)
        good = good and apart <= APART and late <= LATE and hiss <= HISS
        print("    walk %.1f run %.1f LUFS, steps %.1f apart, a run's blow by %.0f ms, the end of a slot %.0f dB" % (walk, run, apart, 1000.0 * late, hiss))
    return good


def main():
    sounds = numbers()
    if sys.argv[1:] == ["--check"]:
        names = list(sounds)
    elif len(sys.argv) > 1 and os.path.isdir(sys.argv[1]):
        names = sys.argv[2:] or list(sounds)
        load = loader(sys.argv[1])
        os.makedirs(OUT, exist_ok=True)
        for name in names:
            p = sounds[name]
            x = recorded.RECIPES[p["recipe"]](p, load, lambda one: make.loudness(one, False))
            make.finish(os.path.join(OUT, name + ".wav"), np.atleast_2d(x), p)
    else:
        print(__doc__)
        return 1
    good = [check(name, sounds[name]) for name in names]
    print("%d of %d recorded sounds pass, %.1f MB" % (sum(good), len(good), sum(os.path.getsize(f) for f in glob.glob(OUT + "/*.wav")) / 1e6))
    return 0 if all(good) else 1


if __name__ == "__main__":
    sys.exit(main())
