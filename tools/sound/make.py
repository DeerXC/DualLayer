"""make.py - writes the game's sounds (docs/DESIGN.md 10.8) from their recipes (recipes.py) and numbers (sounds.toml),
and measures them. Needs numpy and scipy; the pages need matplotlib too.

    python tools/sound/make.py [name ...]        make them (all without a name) into data/sounds/ and check them
    python tools/sound/make.py --if-missing      make those whose file is not there or was made of other numbers or recipes (all: about four minutes)
    python tools/sound/make.py --check           measure the files that are there, change nothing
    python tools/sound/make.py --pages           pictures of the spectra, build/art/sound/page_N.png
    python tools/sound/make.py --listen          all of them in one file, build/art/sound/listen.wav, and listen.txt with the times

Checks: the WAV that the game reads (16-bit PCM), no sample at full scale, the loudness asked for, the middle of the
spectrum where such a sound has it, a loop whose seam is no larger a step than those inside it, a single sound that
starts at once and ends in silence. The exit code is 1 when one fails.
"""
import argparse
import os
import sys
import tomllib
import wave
import zlib

import numpy as np
from scipy import signal

import recipes
import synth

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOUNDS = os.path.join(ROOT, "data", "sounds")
STAMPS = os.path.join(SOUNDS, "made.txt")
PAGES = os.path.join(ROOT, "build", "art", "sound")
CEILING = 0.89          # -1 dB of full scale
LOUD_SLACK = 1.5        # LU that a file may miss its loudness by (the ceiling takes the top off sharp sounds)
QUIET = 0.02            # of its peak: what counts as begun, and as silence at the end


def numbers():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds.toml"), "rb") as f:
        return tomllib.load(f)


def weigh(x):
    """The K weighting of ITU-R BS.1770 at 48000 Hz: a shelf for the head, and a high pass."""
    x = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585], x)
    return signal.lfilter([1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621], x)


def loudness(x, loop):
    """LUFS of a signal at 48000 Hz: a loop over its length (played twice, the second time measured, so that the filters
    have settled), a single sound in its loudest 0.4 s."""
    x = np.atleast_2d(x)
    if loop:
        power = np.sum(np.mean(weigh(np.tile(x, 2))[:, x.shape[-1]:] ** 2, axis=-1))
    else:
        n = synth.count(0.4)
        x = np.pad(x, ((0, 0), (0, n)))
        sums = np.cumsum(np.pad(np.sum(weigh(x) ** 2, axis=0), (1, 0)))
        power = np.max(sums[n:] - sums[:-n]) / n
    return -0.691 + 10.0 * np.log10(max(power, 1e-12))


def make(name, p):
    # the seed also takes the name, so two sounds with the same number do not share their noise
    x = recipes.RECIPES[name](p, np.random.default_rng([p["seed"], zlib.crc32(name.encode())]))
    if p["channels"] == 1:
        x = synth.mono(x)
    x = synth.round_filter(x, 25.0, None)  # nothing below hearing: it would only take room from the rest
    if not p["loop"] and "slot" not in p and "hit" not in p:  # footsteps keep their slots, the surge the time of its blow
        level = np.max(np.abs(np.atleast_2d(x)), axis=0)
        first = int(np.argmax(level > QUIET * level.max()))
        x = x[..., max(first - 48, 0):]    # a sound starts when it is played
    finish(os.path.join(SOUNDS, name + ".wav"), x, p)


def finish(path, x, p):
    """`x` at 48000 Hz brought to the rate and the loudness of `p`, its peaks under the ceiling, and written."""
    x = synth.resample(x, p["rate"])
    if not p["loop"]:                      # after the resampling, which carries a little of the start over to the end
        n = x.shape[-1]
        x = x * np.minimum(np.arange(n) / (0.001 * p["rate"]), 1.0) * np.minimum(np.arange(n)[::-1] / (0.02 * p["rate"]), 1.0)
    for _ in range(3):                     # the ceiling takes a little off: made up for by the next round
        x = x * synth.db(p["loud"] - loudness(at_48k(x, p["rate"]), p["loop"]))
        x = np.where(np.abs(x) > 0.6, np.sign(x) * (0.6 + (CEILING - 0.6) * np.tanh((np.abs(x) - 0.6) / (CEILING - 0.6))), x)
    write(path, x, p["rate"])


def at_48k(x, rate):
    return signal.resample(x, int(round(x.shape[-1] * synth.RATE / rate)), axis=-1)


def write(path, x, rate):
    x = np.atleast_2d(x)
    with wave.open(path, "wb") as f:
        f.setnchannels(x.shape[0])
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(np.round(x.T * 32767.0).astype("<i2").tobytes())


def read(path):
    with wave.open(path, "rb") as f:
        if f.getsampwidth() != 2:
            raise ValueError("%s is not 16-bit" % path)
        x = np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, f.getnchannels()).T / 32767.0
        return x, f.getframerate()


def measure(name, p, folder=SOUNDS):
    """What the file is, and what is wrong with it."""
    x, rate = read(os.path.join(folder, name + ".wav"))
    y = at_48k(x, rate)
    wrong = []
    peak = np.max(np.abs(x))
    if peak > CEILING + 0.02:
        wrong.append("peak %.2f" % peak)
    loud = loudness(y, p["loop"])
    if abs(loud - p["loud"]) > LOUD_SLACK:
        wrong.append("loudness %.1f, asked %.1f" % (loud, p["loud"]))
    hz, power = signal.welch(x.mean(axis=0), rate, nperseg=min(4096, x.shape[1]))
    centre = float(np.exp(np.sum(np.log(hz[1:]) * power[1:]) / np.sum(power[1:])))    # over octaves, as the ear hears pitch
    if not p["centre"][0] <= centre <= p["centre"][1]:
        wrong.append("centre %.0f Hz, expected %s" % (centre, p["centre"]))
    steps = np.abs(np.diff(x, axis=1))
    if p["loop"]:
        seam = np.max(np.abs(x[:, 0] - x[:, -1]))
        if seam > np.percentile(steps, 99.9):
            wrong.append("a click at the seam (%.3f)" % seam)
        rms = np.sqrt(np.mean(x ** 2))
        ends = np.sqrt(np.mean(np.concatenate([x[:, :rate // 10], x[:, -rate // 10:]], axis=1) ** 2))
    else:
        first = int(np.argmax(np.max(np.abs(x), axis=0) > QUIET * peak)) / rate
        if first > 0.02 and p.get("rise", 0.0) == 0.0:
            wrong.append("starts %.2f s late" % first)
        if np.max(np.abs(x[:, -rate // 200:])) > QUIET * peak:
            wrong.append("does not end in silence")
    print("%-17s %5.2f s %5d Hz %d ch  peak %5.1f dB  %6.1f LUFS  centre %5.0f Hz  %s"
          % (name, x.shape[1] / rate, rate, x.shape[0], 20 * np.log10(peak), loud, centre, "; ".join(wrong) or "ok"))
    return not wrong


def pages(sounds):
    """The shape and the spectrum of each sound over time, ten to a page."""
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot
    os.makedirs(PAGES, exist_ok=True)
    names = list(sounds)
    for number, first in enumerate(range(0, len(names), 8)):
        some = names[first:first + 8]
        fig, axes = pyplot.subplots(len(some), 2, figsize=(15, 2.3 * len(some)), squeeze=False, width_ratios=[1, 2])
        for row, name in zip(axes, some):
            x, rate = read(os.path.join(SOUNDS, name + ".wav"))
            one = x.mean(axis=0)
            row[0].plot(np.arange(len(one)) / rate, one, linewidth=0.3)
            row[0].set_ylim(-1, 1)
            row[0].set_title(name, loc="left", fontsize=10)
            size = 512 if len(one) < 2 * rate else 2048
            row[1].specgram(one + 1e-9, NFFT=size, noverlap=size * 3 // 4, Fs=rate, vmin=-130, vmax=-40, cmap="magma")
            row[1].set_yscale("symlog", linthresh=500)
            row[1].set_yticks([100, 500, 1000, 2000, 5000, 10000], ["100", "500", "1k", "2k", "5k", "10k"])
            row[1].set_ylim(30, rate / 2)
        fig.tight_layout()
        fig.savefig(os.path.join(PAGES, "page_%d.png" % (number + 1)), dpi=75)
        pyplot.close(fig)


def listen(sounds):
    """All in one file with a second of silence between two; a loop is heard one and a half times, seam and all."""
    os.makedirs(PAGES, exist_ok=True)
    parts, lines, at = [], [], 0.0
    for name, p in sounds.items():
        x, rate = read(os.path.join(SOUNDS, name + ".wav"))
        x = at_48k(x, rate)
        if p["loop"]:
            half = min(x.shape[1] // 2, synth.count(6.0))
            x = np.concatenate([x, x[:, :half]], axis=1) * synth.ease(x.shape[1] + half, 0.3, 1.0)
        x = np.concatenate([np.broadcast_to(x, (2, x.shape[1])), np.zeros((2, synth.RATE))], axis=1)
        lines.append("%d:%04.1f  %s" % (at // 60, at % 60, name))
        at += x.shape[1] / synth.RATE
        parts.append(x)
    write(os.path.join(PAGES, "listen.wav"), np.concatenate(parts, axis=1), synth.RATE)
    with open(os.path.join(PAGES, "listen.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


def stamp(p):
    """What a file is made of: its numbers and the code of the recipes. WHY: a changed sound keeps its name, and a copy of the
    tree that has the old file would go on with it (a file of 8 footsteps read as one of 16 plays halves of them)."""
    code = b"".join(open(module.__file__, "rb").read().replace(b"\r", b"") for module in (recipes, synth))
    return "%08x" % zlib.crc32(repr(p).encode(), zlib.crc32(code))


def stamps():
    if not os.path.isfile(STAMPS):
        return {}
    with open(STAMPS, encoding="utf-8") as f:
        return dict(line.split() for line in f if line.strip())


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="*")
    parser.add_argument("--if-missing", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--pages", action="store_true")
    parser.add_argument("--listen", action="store_true")
    a = parser.parse_args()
    sounds = numbers()
    unknown = [n for n in a.names if n not in sounds]
    if unknown or set(sounds) != set(recipes.RECIPES):
        print("no such sound, or a recipe without numbers:", unknown or sorted(set(sounds) ^ set(recipes.RECIPES)))
        return 1
    some = {n: sounds[n] for n in a.names or sounds}
    if a.pages or a.listen:
        if a.pages:
            pages(some)
        if a.listen:
            listen(some)
        return 0
    made = stamps()
    if a.if_missing:
        some = {n: p for n, p in some.items() if not os.path.isfile(os.path.join(SOUNDS, n + ".wav")) or made.get(n) != stamp(p)}
    if not a.check:
        os.makedirs(SOUNDS, exist_ok=True)
        for name, p in some.items():
            make(name, p)
            made[name] = stamp(p)
            with open(STAMPS, "w", encoding="utf-8", newline="\n") as f:    # after each: a run broken off loses nothing
                f.writelines("%s %s\n" % row for row in sorted(made.items()))
    results = [measure(name, p) for name, p in some.items()]
    print("%d of %d sounds pass" % (sum(results), len(results)))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
