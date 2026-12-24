"""synth.py - the building blocks of the sounds (tools/sound/make.py; docs/DESIGN.md 10.8): noise with a drawn spectrum,
slow curves, struck bodies, grains and a room. numpy and scipy only.

A signal is a float array at RATE, mono (n,) or stereo (2, n). A loop is made of parts that repeat by themselves: noise
comes from the inverse FFT, whose sines all fit the length a whole number of times, and an event laid past the end goes on
at the start. So the end of a loop meets its start, and no crossfade is needed.
"""
import numpy as np
from scipy import signal

RATE = 48000


def count(seconds):
    return int(round(seconds * RATE))


def db(decibels):
    """The amplitude of a level in decibels."""
    return 10.0 ** (np.asarray(decibels, float) / 20.0)


def unit(x):
    """`x` at a mean square of 1."""
    return x / max(np.sqrt(np.mean(x * x)), 1e-12)


def noise(n, curve, rng):
    """Noise that repeats after n samples. `curve`: [hz, dB] points of its spectrum, straight between them over the
    logarithm of the frequency; every sine has a random phase. Mean square 1."""
    hz = np.fft.rfftfreq(n, 1.0 / RATE)
    points = np.asarray(curve, float)
    level = np.interp(np.log(np.maximum(hz, 1.0)), np.log(points[:, 0]), points[:, 1])
    spectrum = db(level) * np.exp(2j * np.pi * rng.random(len(hz))) * rng.rayleigh(0.8, len(hz))
    spectrum[0] = 0.0
    return unit(np.fft.irfft(spectrum, n))


def slow(n, seconds, low, high, rng):
    """A curve that wanders between `low` and `high`, one swing in about `seconds`, and repeats after n samples."""
    top = max(int(n / RATE / seconds * 2), 2)
    t = np.arange(n) / n
    x = np.zeros(n)
    for k in range(1, top + 1):
        x += rng.normal() * np.cos(2 * np.pi * (k * t + rng.random()))
    x = (x - x.min()) / max(np.ptp(x), 1e-9)
    return low + (high - low) * x


def band(n, centre, width, rng):
    """Noise in one band: a bell of `width` octaves (half of it) round `centre` Hz, repeating. Mean square 1."""
    hz = np.maximum(np.fft.rfftfreq(n, 1.0 / RATE), 1.0)
    shape = np.exp(-0.5 * (np.log2(hz / centre) / width) ** 2)
    return unit(np.fft.irfft(shape * np.exp(2j * np.pi * rng.random(len(hz))), n))


def sweep(n, centre, width, rng, step=0.25, low=60.0, high=14000.0):
    """Noise whose band moves: `centre` is a curve of n frequencies. Fixed bands `step` octaves apart are mixed, each by
    how near the curve is to it, which is a moving filter that also works in a circle."""
    out = np.zeros(n)
    at = np.log2(centre)
    for octave in np.arange(np.log2(low), np.log2(high), step):
        near = np.exp(-0.5 * ((octave - at) / width) ** 2)
        if near.max() > 1e-3:
            out += near * band(n, 2.0 ** octave, step * 0.6, rng)
    return out


def struck(seconds, modes):
    """A body that was struck: [hz, seconds to fall by 60 dB, gain] for each of its tones."""
    t = np.arange(count(seconds)) / RATE
    out = np.zeros(len(t))
    for hz, fall, gain in modes:
        out += gain * np.exp(-6.91 * t / fall) * np.sin(2 * np.pi * hz * t)
    return out


def burst(seconds, curve, attack, fall, rng):
    """Noise that rises in `attack` seconds and falls by 60 dB in `fall`."""
    n = count(seconds)
    t = np.arange(n) / RATE
    return noise(n, curve, rng) * np.minimum(t / max(attack, 1e-4), 1.0) * np.exp(-6.91 * np.maximum(t - attack, 0) / fall)


def ease(n, rise, fall):
    """A gain that rises in `rise` seconds and falls in the last `fall`, as half cosines."""
    g = np.ones(n)
    a, b = min(count(rise), n), min(count(fall), n)
    if a:
        g[:a] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a)
    if b:
        g[n - b:] *= 0.5 + 0.5 * np.cos(np.pi * (np.arange(b) + 1) / b)
    return g


def lay(out, x, at, gain=1.0, pan=0.0, loop=False):
    """Adds `x` to `out` from `at` seconds on; `loop`: what runs past the end goes on at the start, else it is cut.
    `pan` -1 (left) .. 1 (right), at an even power, for a stereo `out`."""
    n = out.shape[-1]
    start = count(at)
    index = np.arange(start, start + x.shape[-1])
    keep = np.ones(len(index), bool) if loop else (index >= 0) & (index < n)
    index = index[keep] % n
    if out.ndim == 1:
        np.add.at(out, index, gain * x[keep])
        return
    angle = (pan + 1.0) * np.pi / 4.0
    np.add.at(out[0], index, gain * np.cos(angle) * x[keep])
    np.add.at(out[1], index, gain * np.sin(angle) * x[keep])


def round_filter(x, low=None, high=None, order=2):
    """A band pass (`low`, `high` in Hz, either may be left out) with a Butterworth's slopes, done in a circle."""
    hz = np.maximum(np.fft.rfftfreq(x.shape[-1], 1.0 / RATE), 1e-3)
    gain = np.ones(len(hz))
    if low:
        gain /= np.sqrt(1.0 + (low / hz) ** (2 * order))
    if high:
        gain /= np.sqrt(1.0 + (hz / high) ** (2 * order))
    return np.fft.irfft(np.fft.rfft(x) * gain, x.shape[-1])


def grains(n, rate, kernels, rng, spread=1.0, envelope=None):
    """Many small sounds at random times, `rate` a second in all: each kernel gets a train of random impulses (their
    strengths log-normal, `spread` wide) and is folded with it in a circle. `envelope`: how many of them, over time."""
    out = np.zeros(n)
    for kernel in kernels:
        train = np.zeros(n)
        hits = rng.poisson(rate * n / RATE / len(kernels))
        weight = None if envelope is None else envelope / envelope.sum()
        at = rng.integers(0, n, hits) if weight is None else rng.choice(n, hits, p=weight)
        np.add.at(train, at, np.exp(rng.normal(0, spread, hits)) * rng.choice([-1.0, 1.0], hits))
        out += np.fft.irfft(np.fft.rfft(train) * np.fft.rfft(kernel, n), n)
    return out


def room(x, seconds, wet, high, rng, loop=False, before=0.012):
    """`x` with the answer of a place: noise that falls by 60 dB in `seconds`, its highs above `high` Hz gone, `before`
    seconds late, `wet` loud against `x`. Stereo out: each ear has a noise of its own. A single sound grows by the tail."""
    n = count(seconds)
    t = np.arange(n) / RATE
    if x.ndim == 1:
        x = np.stack([x, x]) * np.sqrt(0.5)
    length = x.shape[-1] if loop else x.shape[-1] + n + count(before)
    out = []
    for side in x:
        tail = straight_filter(rng.normal(size=n) * np.exp(-6.91 * t / seconds), 120.0, high) * ease(n, 0.0, 0.05)
        tail = np.concatenate([np.zeros(count(before)), tail / np.sqrt(np.sum(tail ** 2))])
        folded = np.fft.irfft(np.fft.rfft(side, length) * np.fft.rfft(tail, length), length)
        out.append(np.pad(side, (0, length - len(side))) + wet * folded)
    return np.stack(out)


def straight_filter(x, low, high):
    """A band pass that runs forward in time, for what must not wrap: a tail, a single sound."""
    x = signal.sosfilt(signal.butter(1, low, "highpass", fs=RATE, output="sos"), x)
    return signal.sosfilt(signal.butter(1, high, "lowpass", fs=RATE, output="sos"), x)


def mono(x):
    return x if x.ndim == 1 else (x[0] + x[1]) * np.sqrt(0.5)


def resample(x, rate):
    """`x` at another rate, by its spectrum, so a loop stays a loop."""
    return signal.resample(x, int(round(x.shape[-1] * rate / RATE)), axis=-1)
