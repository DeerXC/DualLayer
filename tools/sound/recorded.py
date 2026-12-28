"""recorded.py - what makes a sound of the game out of a recording (docs/DESIGN.md 10.8): the rumble and the hiss of the place taken
off, single footfalls or drops found and laid in slots, a loop closed without a seam. The recipes at the end build a sound of these;
cut.py runs them.
"""
import subprocess
import warnings

import numpy as np
from scipy import signal
from scipy.io import wavfile
from scipy.ndimage import maximum_filter1d, uniform_filter1d

import recipes
import synth as s


def read(path):
    """A recording as [channels, samples] at 48000 Hz. Any format but WAV needs ffmpeg."""
    if path.lower().endswith(".wav"):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", wavfile.WavFileWarning)      # chunks of text beside the samples
            rate, x = wavfile.read(path)
        x = np.atleast_2d(x.T).astype(np.float64) / (1.0 if x.dtype.kind == "f" else np.iinfo(x.dtype).max + 1.0)
        return x if rate == s.RATE else signal.resample_poly(x, s.RATE, rate, axis=-1)

    def run(program, *more):
        return subprocess.run([program, "-v", "error", *more], check=True, capture_output=True).stdout
    channels = int(run("ffprobe", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "csv=p=0", path).split()[0].strip(b","))
    raw = run("ffmpeg", "-i", path, "-map", "a:0", "-ar", str(s.RATE), "-f", "f32le", "-")
    return np.frombuffer(raw, "<f4").reshape(-1, channels).T.astype(np.float64)


def clean(x, low_hz, take_db):
    """`x` without what lies under `low_hz` and with its steady hiss lowered by up to `take_db`. The hiss of each band is what the
    band has in its quietest tenth of the time; a band is lowered only while it is near that. WHY not all of it: a hiss taken off
    whole leaves single tones that ring like water."""
    x = signal.sosfiltfilt(signal.butter(2, low_hz, "high", fs=s.RATE, output="sos"), x, axis=-1)
    _, _, z = signal.stft(x, s.RATE, nperseg=1024, noverlap=768)
    size = np.abs(z)
    over = size / (np.percentile(size, 10, axis=-1, keepdims=True) * 2.5 + 1e-12)
    keep = np.clip(over ** 2 - 0.5, 0.0, 1.0)
    keep = signal.convolve(keep, np.ones((1,) * (keep.ndim - 2) + (3, 3)) / 9.0, mode="same")
    gain = s.db(-take_db * (1.0 - np.clip(keep, 0.0, 1.0)))
    return signal.istft(z * gain, s.RATE, nperseg=1024, noverlap=768)[1][..., :x.shape[-1]]


def onsets(x, apart, over_db):
    """The samples at which something is struck in mono `x`: the level of 5 ms jumps `over_db` over what it was in the 60 ms
    before, and nothing was struck for `apart` seconds. The ball of a foot falls within `apart` of its heel."""
    hop = s.count(0.005)
    y = signal.sosfilt(signal.butter(2, [200.0, 9000.0], "band", fs=s.RATE, output="sos"), x)
    level = 10.0 * np.log10(np.mean(y[:len(y) // hop * hop].reshape(-1, hop) ** 2, axis=1) + 1e-12)
    floor = np.percentile(level, 20)
    found, loud, last = [], [], -10 ** 9
    for i in range(1, len(level)):
        before = np.max(level[max(i - 12, 0):i])
        if level[i] > max(before + over_db, floor + over_db) and (i - last) * hop > apart * s.RATE:
            at = i * hop
            near = np.abs(y[max(at - hop, 0):at + hop])
            found.append(max(at - hop, 0) + int(np.argmax(near > 0.25 * near.max())))
            loud.append(np.max(level[i:i + 6]))
            last = i
    return [at for at, l in zip(found, loud) if l > np.median(loud) - 14.0]    # an echo or a rustle between two steps is none


def struck(x, seconds, apart, over_db, before=0.003):
    """Every single sound of mono `x`, cut from `before` seconds ahead of its start, `seconds` long at the most or to the next one."""
    at = onsets(x, apart, over_db)
    ends = at[1:] + [len(x)]
    out = []
    for i, end in zip(at, ends):
        first = max(i - s.count(before), 0)
        n = min(s.count(seconds), end - first - s.count(0.010))
        if n > s.count(0.06):
            out.append(x[first:first + n] * s.ease(n, 0.001, min(0.05, 0.3 * n / s.RATE)))
    return out


def footfalls(x, apart, seconds):
    """Every footfall of mono `x`, up to `seconds` long. WHY not by the first sound, as `struck` finds a drop: grass rustles and a sole
    creaks before the weight comes, and the step would be heard late. The weight is the loudest 40 ms within `apart` seconds to
    either side; the step begins where the sound has risen to 12 dB under it."""
    hop, wide = s.count(0.005), 8
    power = np.mean(x[:len(x) // hop * hop].reshape(-1, hop) ** 2, axis=1)
    level = 10.0 * np.log10(np.convolve(power, np.ones(wide) / wide, "same") + 1e-12)
    fine = 10.0 * np.log10(power + 1e-12)
    reach = int(apart * s.RATE / hop)
    tops = [i for i in range(reach, len(level) - reach) if level[i] == level[i - reach:i + reach + 1].max()]
    usual = np.median(level[tops])
    tops = [i for i in tops if abs(level[i] - usual) < 9.0]
    starts = []
    for i in tops:
        first = i
        while first > i - 24 and np.max(fine[max(first - 3, 0):first]) > fine[max(i - 4, 0):i + 5].max() - 12.0:
            first -= 1
        starts.append(max(first * hop - s.count(0.003), 0))
    out = []
    for k, i in enumerate(starts):
        end = min(i + s.count(seconds), len(x))
        if k + 1 < len(starts):
            end = min(end, starts[k + 1] - s.count(0.03))
        if end - i > s.count(0.15):
            out.append(x[i:end] * s.ease(end - i, 0.002, 0.06))
    return out


def alike(sounds, count, spread_db=3.0):
    """`count` of the sounds that have the most usual loudness, colour and peak, in the order of the recording, brought within `spread_db`
    of each other. WHY: one stumble or one bump of the microphone is heard again each time its slot comes round."""
    if len(sounds) < count:
        raise ValueError("%d single sounds found, %d needed" % (len(sounds), count))
    power = np.array([10.0 * np.log10(np.sum(x ** 2) + 1e-12) for x in sounds])
    centre = np.array([np.log2(np.sum(np.abs(np.diff(x))) / np.sum(np.abs(x)) + 1e-9) for x in sounds])
    crest = np.array([20.0 * np.log10(np.max(np.abs(x)) + 1e-9) for x in sounds]) - power
    odd = np.abs(power - np.median(power)) / 6.0 + np.abs(centre - np.median(centre)) / 0.5 + np.maximum(crest - np.median(crest), 0.0) / 4.0
    best = np.sort(np.argsort(odd)[:count])
    middle = np.median(power[best])
    return [sounds[i] * s.db(np.clip(power[i], middle - spread_db / 2, middle + spread_db / 2) - power[i]) for i in best]


def slots(sounds, seconds):
    """The sounds one after another, each at the start of a slot (sound/Steps.h reads them so)."""
    n = s.count(seconds)
    out = np.zeros(n * len(sounds))
    for i, x in enumerate(sounds):
        m = min(n, len(x))
        out[i * n:i * n + m] = x[:m] * s.ease(m, 0.0, 0.02)
    return out


def evenest(x, seconds):
    """The stretch of `x` whose level moves the least: no door, no car, no voice in the bed that is heard for minutes."""
    hop = s.count(0.1)
    y = np.atleast_2d(x)
    level = 10.0 * np.log10(np.mean(np.mean(y[:, :y.shape[1] // hop * hop].reshape(y.shape[0], -1, hop) ** 2, axis=2), axis=0) + 1e-12)
    n = int(seconds / 0.1)
    if len(level) <= n:
        return x
    worst = [np.percentile(level[i:i + n], 99) - np.percentile(level[i:i + n], 5) for i in range(0, len(level) - n)]
    first = int(np.argmin(worst)) * hop
    return x[..., first:first + n * hop]


def loop(x, seconds, over):
    """A loop of `seconds` from `x`, whose end runs into its start over `over` seconds at the same power."""
    n, m = s.count(seconds), s.count(over)
    x = evenest(x, seconds + over)
    if x.shape[-1] < n + m:
        raise ValueError("%.1f s are too short for a loop of %.1f s" % (x.shape[-1] / s.RATE, seconds))
    t = np.linspace(0.0, 0.5 * np.pi, m)
    out = x[..., :n].copy()
    out[..., :m] = x[..., :m] * np.sin(t) + x[..., n:n + m] * np.cos(t)
    return out


# ---- the recipes: `p` is a section of recorded.toml, `load` gives the recording of a number, `loud` weighs one step (LUFS)

def band(x, low, high):
    return signal.sosfiltfilt(signal.butter(2, [low, high], "band", fs=s.RATE, output="sos"), x, axis=-1)


def blow(x):
    """The sample in the middle of the loudest 40 ms: where the weight comes down."""
    return int(np.argmax(np.convolve(x ** 2, np.ones(s.count(0.04)), "same")))


def layered(step, other, p):
    """`step` with the `band` of another footfall over it, their blows `late` seconds apart."""
    out = step.copy()
    shift = blow(step) - blow(other) + s.count(p.get("late", 0.0))
    to, first = max(shift, 0), max(-shift, 0)
    n = min(len(step) - to, len(other) - first)
    if n > 0:
        out[to:to + n] += s.db(p["db"]) * band(other[first:first + n], *p["band"]) * s.ease(n, 0.004, 0.05)
    return out


def ran(step):
    """A run's step made out of a walk's: the blow alone, with more weight in it and a short tail. WHY not recorded: most of the
    recordings only walk."""
    first = max(blow(step) - s.count(0.02), 0)
    x = step[first:first + s.count(0.26)]
    t = np.arange(len(x)) / s.RATE
    x = x * np.exp(-np.maximum(t - 0.10, 0.0) / 0.05) * s.ease(len(x), 0.003, 0.05)
    return x + 0.6 * signal.sosfilt(signal.butter(2, 260.0, "low", fs=s.RATE, output="sos"), x)


def steps(p, load, loud):
    """Eight steps of a walk and eight of a run, each at the start of a slot."""
    def level(some):
        """All by one gain, and a step that stands out brought to 1.5 LU from the middle. WHY not all alike: that sounds like a machine."""
        each = np.array([loud(x) for x in some]) - np.median([loud(x) for x in some])
        return [x * s.db(-20.0 - loud(x) + np.clip(d, -1.5, 1.5)) for x, d in zip(some, each)]

    def falls(source):
        x = load(source["from"])[..., :s.count(p.get("first", 70.0))]
        x = x[int(np.argmax(np.mean(x ** 2, axis=-1)))]          # the better microphone: two of them summed comb the highs
        found = alike(footfalls(clean(x, 90.0, p.get("hiss_db", 12.0)), 0.35, p["slot"]), p["steps"])
        return level(found)
    walked = falls(p)
    for over in p.get("over", []):
        walked = [layered(a, b, over) for a, b in zip(walked, falls(over))]
    if "high_db" in p:                                           # the top octaves lowered: a wet ground made drier
        walked = [x + (s.db(p["high_db"]) - 1.0) * band(x, 3500.0, 16000.0) for x in walked]
    return slots(level(walked) + level([ran(x) for x in walked]), p["slot"])


def under(x, times):
    """No drop higher than `times` the level of the whole: one sharp drop is heard again in each round of a loop."""
    size = maximum_filter1d(np.abs(x).max(axis=0), s.count(0.005), mode="wrap")
    gain = np.minimum(1.0, times * np.sqrt(np.mean(x ** 2)) / np.maximum(size, 1e-9))
    return x * uniform_filter1d(gain, s.count(0.005), mode="wrap")


def bed(p, load, loud):
    """A loop of several recordings over each other, each at its own level."""
    out = 0.0
    for layer in p["layers"]:
        x = load(layer["from"])
        x = x[:1] if p["channels"] == 1 else np.broadcast_to(x, (2, x.shape[-1]))
        x = under(loop(band(x, *layer["band"]), p["seconds"], p["over"]), layer["peak"])
        out = out + s.db(layer["db"]) * x / np.sqrt(np.mean(x ** 2))
    return out


def blocks(p, rng):
    """Stone that gives way: a crack, blocks that fall one on another, the small stones after them, and dust."""
    n = s.count(p["seconds"])
    out = np.zeros((2, n))
    s.lay(out, recipes.crack(0.4, dict(hz=[300, 420], ring=0.12, snap=0.09, noise=1.6), rng), 0.0, 0.8)
    for _ in range(p["blocks"]):
        at = rng.gamma(2.2, 0.33) + 0.12
        size = rng.uniform(0.3, 1.0)
        hz = 58.0 / size ** 0.5
        thud = s.struck(0.5, [[hz, 0.35, 1.0], [hz * 2.3, 0.18, 0.6], [hz * 4.1, 0.08, 0.4]])
        thud += 0.9 * s.burst(0.5, [[80, -4], [350, 0], [1500, -6], [6000, -18]], 0.001, 0.22 * size + 0.05, rng)
        s.lay(out, thud, at, size, rng.uniform(-0.6, 0.6))
    pebbles = [s.struck(0.02, [[hz, 0.005, 1.0], [hz * 1.9, 0.003, 0.6]]) for hz in np.exp(rng.uniform(6.6, 8.2, 14))]
    t = np.arange(n) / s.RATE
    fall = np.where(t < 0.5, t / 0.5, np.exp(-(t - 0.5) / p["pebbles_fall"]))
    for side in range(2):
        small = s.grains(n, p["pebbles"], pebbles, rng, 0.9, fall + 1e-6)
        dust = s.noise(n, [[60, -4], [250, 0], [2000, -14], [9000, -30]], rng) * fall
        out[side] += 0.35 * small[:n] + p["dust"] * dust
    return s.room(out, 1.1, p["wet"], 2500.0, rng) * s.ease(n + s.count(1.1) + s.count(0.012), 0.0, 0.8)


def side(x, kind, hz):
    return signal.sosfiltfilt(signal.butter(2, hz, kind, fs=s.RATE, output="sos"), x, axis=-1)


def once(p, load, loud):
    """A sound played once, out of `pieces` of recordings, each at its own second."""
    parts = []
    for piece in p["pieces"]:
        if "blocks" in piece:
            x = blocks(piece["blocks"], np.random.default_rng(piece["blocks"]["seed"]))
        else:
            x = load(piece["from"])
            x = np.broadcast_to(x, (2, x.shape[1]))
        n = s.count(piece["seconds"])
        if piece.get("loudest"):
            power = np.convolve(np.mean(x ** 2, axis=0)[::480], np.ones(n // 480), "valid")     # to 10 ms
            first = int(np.argmax(power)) * 480
        else:
            first = s.count(piece["first"])
        x = x[:, first:first + n]
        if "pitch" in piece:
            x = signal.resample_poly(x, 1000, int(1000 * piece["pitch"]), axis=-1)
        if "high" in piece:
            x = side(x, "low", piece["high"])
        x = x * s.ease(x.shape[1], piece.get("rise", 0.001), piece.get("fall", 0.05))
        if p.get("even"):
            x = x / np.sqrt(max(np.mean(x[:, i:i + 4800] ** 2) for i in range(0, max(x.shape[1] - 4800, 1), 1200)))
        parts.append((s.count(piece["at"]), x * s.db(piece.get("db", 0.0))))
    out = np.zeros((2, max(at + x.shape[1] for at, x in parts)))
    for at, x in parts:
        out[:, at:at + x.shape[1]] += x
    if "hiss_db" in p:
        out = clean(out, p["low"], p["hiss_db"])
    out = side(out, "high", p["low"])
    if "high" in p:
        out = side(out, "low", p["high"])
    if "room" in p:
        out = s.room(out, p["room"][0], p["room"][1], 2500.0, np.random.default_rng(1))
    return s.mono(out) if p["channels"] == 1 else out


RECIPES = {"steps": steps, "bed": bed, "once": once}
