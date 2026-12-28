"""recorded.py - what makes a sound of the game out of a recording (docs/DESIGN.md 10.8): the rumble and the hiss of the place taken
off, single footfalls or drops found and laid in slots, a loop closed without a seam. make.py gives the result its loudness and checks it.

A recording is read from build/audio/in (never in git); what is cut from it is small.
"""
import subprocess

import numpy as np
from scipy import signal

import synth as s


def read(path):
    """A recording of any format as [channels, samples] at 48000 Hz. ffmpeg decodes it: WAV of whole numbers and of floats, FLAC, OGG and MP3 all come."""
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
