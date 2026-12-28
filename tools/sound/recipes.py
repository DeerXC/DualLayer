"""recipes.py - how each sound is made of the blocks of synth.py. A recipe takes `p`, its own part of sounds.toml, and
`rng`, the random numbers of its seed, and returns a signal; make.py sets the loudness and writes the WAV. Every number
that is tuned by ear is in sounds.toml; what is written here is the order of the parts.
"""
import numpy as np

import synth as s

RECIPES = {}


def recipe(f):
    RECIPES[f.__name__] = f
    return f


# ---- parts that several sounds share ----------------------------------------------------------------------------------

def wind(n, p, rng):
    """Two bands of noise that wander with the gusts: the higher the gust, the higher and the louder the band."""
    out = np.zeros((2, n))
    gust = s.slow(n, p["gust_seconds"], 0.0, 1.0, rng)
    for side in range(2):
        own = np.clip(gust + 0.15 * s.slow(n, p["gust_seconds"] / 3, -1.0, 1.0, rng), 0.0, 1.0)
        centre = p["low_hz"] * (p["high_hz"] / p["low_hz"]) ** own
        body = s.sweep(n, centre, p["width"], rng) * s.db(-p["range_db"] * (1.0 - own))
        whistle = s.sweep(n, centre * 3.1, 0.12, rng) * s.db(-p["range_db"] * 1.6 * (1.0 - own))
        out[side] = body + s.db(p["whistle_db"]) * whistle
    return out / np.sqrt(np.mean(out ** 2))


def sea(n, p, rng):
    """Breaking waves: each has a low body that rises, a break, and a hiss of foam that runs out for longer. The waves come
    `period` seconds apart, give or take, and fill the loop a whole number of times."""
    waves = max(int(round(n / s.RATE / p["period"])), 1)
    seconds = n / s.RATE
    t = np.arange(n) / s.RATE
    out = np.zeros((2, n))
    body, foam, fizz = (np.zeros(n) for _ in range(3))
    for i in range(waves):
        at = (i + rng.uniform(-0.3, 0.3)) * seconds / waves
        size = rng.uniform(0.35, 1.0)
        rise = p["rise"] * rng.uniform(0.6, 1.5)
        run = rng.uniform(0.7, 1.4)                              # no two waves break or run out alike
        since = (t - at + seconds / 2) % seconds - seconds / 2   # seconds from the break of this wave, round the loop
        body += size * np.where(since < 0, np.exp(since / rise), np.exp(-since / (run * p["body_fall"])))
        foam += size ** 1.5 * np.where(since < 0, np.exp(since / (rise * 0.35)), np.exp(-since / (run * p["foam_fall"])))
        late = since - p["foam_fall"] * 0.6
        fizz += size * np.where(late < 0, np.exp(late / 0.5), np.exp(-late / p["fizz_fall"]))
    for side in range(2):
        out[side] = (s.db(p["body_db"]) * body * s.noise(n, p["body"], rng)
                     + s.db(p["foam_db"]) * foam * s.noise(n, p["foam"], rng)
                     + s.db(p["fizz_db"]) * fizz * s.noise(n, p["fizz"], rng)
                     + s.db(p["rest_db"]) * s.noise(n, p["body"], rng))
    return out / np.sqrt(np.mean(out ** 2))


def drop_kernels(p, rng):
    """The small sounds that a drop makes on a surface: a click of noise, and the tones of what it falls on."""
    out = []
    for _ in range(p["kinds"]):
        n = s.count(p["seconds"])
        t = np.arange(n) / s.RATE
        hz = np.exp(rng.uniform(np.log(p["tone_hz"][0]), np.log(p["tone_hz"][1])))
        tone = np.sin(2 * np.pi * hz * (t + p["rise"] * t * t)) * np.exp(-6.91 * t / p["tone_fall"])
        click = rng.normal(size=n) * np.exp(-6.91 * t / p["click_fall"])
        click = s.round_filter(np.pad(click, (0, n)), p["click_hz"][0], p["click_hz"][1], 1)[:n]
        out.append((p["tone"] * tone + p["click"] * click) * s.ease(n, 0.0002, p["seconds"] / 3))
    return out


def rain(n, p, rng):
    """Rain on one surface: the drops near by one at a time, and the hiss of the many far ones."""
    out = np.zeros((2, n))
    gust = s.db(-p["gust_db"] * (1.0 - s.slow(n, 6.0, 0.0, 1.0, rng)))   # it comes in sheets
    near = drop_kernels(p, rng)
    for side in range(2):
        drops = s.grains(n, p["rate"], near, rng, p["spread"])
        out[side] = gust * (s.unit(drops) * s.db(p["drops_db"]) + s.db(p["hiss_db"]) * s.noise(n, p["hiss"], rng))
    return out / np.sqrt(np.mean(out ** 2))


def cricket(p, rng):
    """One call of a bell cricket: a tone that trembles, swelling over the call."""
    n = s.count(p["call"])
    t = np.arange(n) / s.RATE
    tremble = (0.5 - 0.5 * np.cos(2 * np.pi * p["tremble_hz"] * t)) ** 1.5
    tone = np.sin(2 * np.pi * p["hz"] * t) + 0.12 * np.sin(4 * np.pi * p["hz"] * t)
    return tone * tremble * s.ease(n, p["call"] * 0.45, p["call"] * 0.35)


def cicada(seconds, hz, p, rng):
    """One song of a cicada: "miiin, min, min, miiin", a buzz of clicks in a narrow band, in syllables that grow shorter,
    and a last long one that sinks and dies away."""
    n = s.count(seconds)
    t = np.arange(n) / s.RATE
    last = seconds - 1.6
    phase = np.cumsum(p["syllable_hz"] * (0.6 + 0.6 * np.minimum(t / last, 1.0))) / s.RATE
    syllables = 0.35 + 0.65 * np.sin(np.pi * (phase % 1.0)) ** 0.8
    syllables = np.where(t < last, syllables, 0.9)
    sink = np.where(t < last, 1.0, 1.0 - 0.10 * (t - last) / 1.6)
    buzz = s.sweep(n, hz * sink * (0.96 + 0.04 * syllables), 0.16, rng, 0.08, hz * 0.7, hz * 1.4)
    beat = 0.45 + 0.55 * np.cos(2 * np.pi * p["beat_hz"] * t) ** 2          # the drums of its body, too fast to count
    return buzz * beat * syllables * s.ease(n, 0.8, 1.6)


def rumble(seconds, p, rng):
    """A long low roar in several rolls, each lower than the one before."""
    n = s.count(seconds)
    out = np.zeros((2, n))
    for i in range(p["rolls"]):
        at = 0.0 if i == 0 else rng.uniform(0.15, seconds * 0.5)
        roll = seconds - at
        high = p["high_hz"] * rng.uniform(0.35, 1.0) * (1.0 - 0.6 * at / seconds)
        curve = [[20, -8], [45, 0], [high, -6], [high * 4, -34], [16000, -80]]
        x = s.burst(roll, curve, rng.uniform(*p["attack"]), p["fall"] * rng.uniform(0.6, 1.0), rng)
        shake = 0.45 + 0.55 * np.abs(s.slow(len(x), 0.35, -1.0, 1.0, rng))
        s.lay(out, x * shake, at, 1.0 if i == 0 else rng.uniform(0.35, 0.9), rng.uniform(-0.7, 0.7))
    return out


def crack(seconds, p, rng):
    """Wood that breaks: a snap of noise and the dull tones of the piece."""
    hz = np.exp(rng.uniform(np.log(p["hz"][0]), np.log(p["hz"][1])))
    modes = [[hz * r * rng.uniform(0.97, 1.03), p["ring"] / r ** 0.7, 1.0 / r] for r in (1.0, 1.72, 2.6, 3.9, 5.3)]
    snap = s.burst(seconds, [[200, -12], [900, 0], [4000, -4], [14000, -24]], 0.0005, p["snap"], rng)
    return s.struck(seconds, modes) + p["noise"] * snap


def drum(seconds, hz, p, rng):
    """A skin over a barrel: its tones at the ratios of a round membrane, the lowest falling a little as it is struck."""
    n = s.count(seconds)
    t = np.arange(n) / s.RATE
    bend = t + p["bend"] * 0.03 * (1.0 - np.exp(-t / 0.03))
    out = np.zeros(n)
    for ratio, gain in ((1.0, 1.0), (1.59, 0.55), (2.14, 0.35), (2.65, 0.2), (3.16, 0.12)):
        out += gain * np.sin(2 * np.pi * hz * ratio * bend) * np.exp(-6.91 * t / (p["ring"] / ratio))
    return out + p["stick"] * s.burst(seconds, [[300, -6], [1500, 0], [9000, -18]], 0.0005, 0.03, rng)


def paper(seconds, p, rng):
    """Paper that moves: hundreds of tiny creases, more of them while it moves fast."""
    n = s.count(seconds)
    t = np.linspace(0.0, 1.0, n)
    speed = np.zeros(n)
    for at, width, size in p["moves"]:
        speed += size * np.exp(-0.5 * ((t - at) / width) ** 2)
    k = s.count(0.004)
    kernels = [s.round_filter(np.pad(rng.normal(size=k) * np.exp(-6.91 * np.arange(k) / k), (0, k)), lo, lo * 3.0, 1)
               for lo in (1100.0, 1900.0, 3000.0, 4600.0)]
    creases = s.unit(s.grains(n, p["creases"], kernels, rng, 0.7, speed + 1e-4))
    air = s.noise(n, [[200, -14], [900, -3], [3500, 0], [9000, -10], [18000, -26]], rng)
    return s.round_filter(creases * np.sqrt(speed) + p["air"] * air * speed, None, p["high_hz"]) * s.ease(n, 0.004, 0.03)


def bubble(low, high, rng):
    """A bubble rings, and rises as it comes up."""
    n = s.count(rng.uniform(0.02, 0.07))
    t = np.arange(n) / s.RATE
    hz = np.exp(rng.uniform(np.log(low), np.log(high)))
    return np.sin(2 * np.pi * hz * (t + 3.0 * t * t)) * np.exp(-5.0 * np.arange(n) / n) * s.ease(n, 0.002, 0.004)


def gull_cry(length, base, p, rng):
    """One cry of a gull: a tone that jumps up and slides down, its overtones shaped by a throat."""
    n = s.count(length)
    u = np.arange(n) / n
    slide = base * (0.72 + 0.42 * np.sin(np.pi * np.minimum(u * 2.4, 1.0) / 2) - 0.42 * np.maximum(u - 0.35, 0.0))
    phase = 2 * np.pi * np.cumsum(slide * (1 + 0.012 * s.slow(n, 0.02, -1, 1, rng))) / s.RATE
    cry = np.zeros(n)
    for k in range(1, 9):
        throat = np.exp(-0.5 * ((slide * k - p["throat_hz"]) / 900.0) ** 2) + 0.15 / k
        cry += throat * np.sin(k * phase)
    cry += 0.15 * s.noise(n, [[800, -20], [2500, 0], [6000, -10], [12000, -30]], rng)
    return cry * s.ease(n, 0.03, length * 0.45)


def rope(seconds, p, rng):
    """A rope drawn over itself: a rasp whose strands catch one after another, faster in the middle of the pull."""
    n = s.count(seconds)
    t = np.arange(n) / s.RATE
    out = np.zeros(n)
    for at, length, rate, gain in p["pulls"]:
        m = s.count(length)
        u = np.arange(m) / m
        speed = np.sin(np.pi * u) ** 0.7
        catch = np.zeros(m)                                        # a strand catches, lets go, and the next one catches
        place = 0.0
        while place < m - 1:
            wait = s.RATE / (rate * (0.4 + 0.6 * speed[int(place)])) * rng.uniform(0.4, 1.7)
            span = np.arange(int(place), min(int(place + wait) + 1, m))
            catch[span] = rng.uniform(0.4, 1.0) * np.exp(-2.0 * (span - place) / wait)
            place += wait
        catch = s.round_filter(catch, None, 900.0, 1) + 0.15        # the friction under the catches goes on
        rasp = s.noise(m, [[120, -10], [500, 0], [1600, -3], [5000, -14], [16000, -34]], rng)
        s.lay(out, rasp * catch * speed, at, gain)
    for at, gain in p["knocks"]:
        s.lay(out, s.struck(0.12, [[140, 0.09, 1.0], [260, 0.06, 0.5]])
              + 0.6 * s.burst(0.12, [[150, 0], [900, -6], [5000, -26]], 0.004, 0.08, rng), at, gain)
    return out * s.ease(len(t), 0.005, 0.03)


def whistle(seconds, notes, p, rng):
    """A horn or a steam whistle: the tones of `notes`, rich in overtones, swelling in and falling a little at the end."""
    n = s.count(seconds)
    t = np.arange(n) / s.RATE
    out = np.zeros(n)
    env = s.ease(n, p["rise"], p["fall"])
    for hz in notes:
        bend = hz * (1.0 - 0.03 * (1.0 - env)) * (1.0 + 0.002 * s.slow(n, 0.3, -1, 1, rng))
        phase = 2 * np.pi * np.cumsum(bend) / s.RATE
        for k in range(1, 22):
            formant = np.exp(-0.5 * (np.log2(hz * k / p["throat_hz"]) / 1.1) ** 2)
            out += (formant + 0.12) / k ** p["slope"] * np.sin(k * phase + k * k * 0.7) * env ** (1.0 + 0.12 * k)
    breath = s.noise(n, [[100, -10], [400, 0], [2000, -10], [9000, -30]], rng) * env
    return s.unit(out) + p["breath"] * breath


# ---- the ambience of the moments --------------------------------------------------------------------------------------

@recipe
def amb_noon(p, rng):
    n = s.count(p["seconds"])
    out = s.db(p["sea_db"]) * sea(n, p["sea"], rng) + s.db(p["wind_db"]) * wind(n, p["wind"], rng)
    choir = np.zeros((2, n))
    for _ in range(p["cicada"]["count"]):
        pan, gain, at = rng.uniform(-0.9, 0.9), rng.uniform(0.35, 1.0), rng.uniform(0.0, 6.0)
        pitch = p["cicada"]["hz"] * rng.uniform(0.9, 1.1)
        while at < p["seconds"] - 3.0:
            song = cicada(rng.uniform(*p["cicada"]["song"]), pitch, p["cicada"], rng)
            s.lay(choir, song, at, gain, pan, loop=True)
            at += len(song) / s.RATE + rng.uniform(1.0, 4.0)
    return out + s.db(p["cicada_db"]) * choir / np.sqrt(np.mean(choir ** 2))


@recipe
def amb_evening(p, rng):
    n = s.count(p["seconds"])
    out = s.db(p["sea_db"]) * sea(n, p["sea"], rng) + s.db(p["wind_db"]) * wind(n, p["wind"], rng)
    # bunting: small cloths that slap, in runs, when the wind takes them
    k = s.count(0.05)
    t = np.arange(k) / s.RATE
    slaps = [s.round_filter(np.pad(rng.normal(size=k) * np.exp(-6.91 * t / fall), (0, k)), lo, lo * 5, 1)
             for lo, fall in ((180.0, 0.045), (320.0, 0.03), (520.0, 0.02))]
    for side in range(2):
        runs = np.clip(s.slow(n, p["bunting"]["run"], -0.7, 1.0, rng), 0.0, 1.0) ** 2
        flutter = 0.5 + 0.5 * np.cos(2 * np.pi * round(p["bunting"]["hz"] * p["seconds"]) * np.arange(n) / n
                                      + s.slow(n, 0.5, -6.0, 6.0, rng))         # it beats now faster, now slower
        cloth = s.grains(n, p["bunting"]["rate"], slaps, rng, 0.6, runs * flutter ** 3 + 1e-6)
        out[side] += s.db(p["bunting_db"]) * s.unit(cloth)
    # crickets in the grass above, each at a place and with a pause of its own
    calls = np.zeros((2, n))
    for _ in range(p["crickets"]["count"]):
        own = dict(p["crickets"], hz=p["crickets"]["hz"] * rng.uniform(0.94, 1.06))
        pan, gain, at = rng.uniform(-0.9, 0.9), rng.uniform(0.3, 1.0), rng.uniform(0, 2)
        while at < p["seconds"] - 0.5:
            s.lay(calls, cricket(own, rng), at, gain, pan, loop=True)
            at += own["call"] + rng.uniform(*own["pause"])
    return out + s.db(p["crickets_db"]) * calls / np.sqrt(np.mean(calls ** 2))


def drips(n, p, rng):
    """Water that falls from the eaves, each spout at a place and a beat of its own: what the ear follows in the rain."""
    out = np.zeros((2, n))
    for _ in range(p["spouts"]):
        pan, gain, beat = rng.uniform(-0.9, 0.9), rng.uniform(0.3, 1.0), rng.uniform(*p["every"])
        pitch = rng.uniform(*p["hz"])
        at = rng.uniform(0.0, beat)
        while at < n / s.RATE:
            drop = bubble(pitch * 0.9, pitch * 1.1, rng)
            s.lay(out, drop, at, gain * rng.uniform(0.5, 1.0), pan, loop=True)
            at += beat * rng.uniform(0.75, 1.3)
    return out / np.sqrt(np.mean(out ** 2))


@recipe
def amb_night(p, rng):
    n = s.count(p["seconds"])
    return (s.db(p["drips_db"]) * drips(n, p["drips"], rng) + s.db(p["stone_db"]) * rain(n, p["stone"], rng) + s.db(p["wood_db"]) * rain(n, p["wood"], rng)
            + s.db(p["wind_db"]) * wind(n, p["wind"], rng) + s.db(p["sea_db"]) * sea(n, p["sea"], rng))


# ---- heard from their places ------------------------------------------------------------------------------------------

@recipe
def quay_sea(p, rng):
    """Water against a quay wall: slaps, and the gurgle of the air it traps."""
    n = s.count(p["seconds"])
    out = s.db(p["swell_db"]) * s.mono(sea(n, p["sea"], rng))
    slaps = np.zeros(n)
    at = 0.3
    while at < p["seconds"]:
        size = rng.uniform(0.15, 1.0)
        length = rng.uniform(0.5, 1.0)
        s.lay(slaps, s.burst(length, [[60, -8], [180, 0], [600, -4], [1500, -14], [4000, -26], [9000, -48]],
                             rng.uniform(0.06, 0.16), length, rng), at,
              size, loop=True)
        for _ in range(rng.poisson(p["bubbles"] * size)):
            s.lay(slaps, bubble(260.0, 1100.0, rng), at + rng.uniform(0.05, 0.9), size * rng.uniform(0.1, 0.5), loop=True)
        at += rng.uniform(*p["every"])
    return out + s.unit(slaps)


@recipe
def rock_sea(p, rng):
    """The sea on rock: the wave breaks with a thud and falls back as spray."""
    return s.mono(sea(s.count(p["seconds"]), p["sea"], rng))


@recipe
def gulls_fish(p, rng):
    """Gulls over the drying fish: short mews to one another, now and then a long cry, and still between them."""
    n = s.count(p["seconds"])
    out = np.zeros(n)
    voices = [(rng.uniform(*p["hz"]), rng.uniform(0.35, 1.0)) for _ in range(p["birds"])]
    at = 0.4
    while at < p["seconds"] - 1.0:
        base, gain = voices[rng.integers(len(voices))]
        if rng.random() < p["long"]:
            s.lay(out, gull_cry(rng.uniform(0.6, 0.85), base, p, rng), at, gain, loop=True)
        else:
            for _ in range(rng.integers(2, 5)):
                length = rng.uniform(0.12, 0.2)
                s.lay(out, gull_cry(length, base * rng.uniform(0.86, 0.96), p, rng), at, 0.6 * gain, loop=True)
                at += length + rng.uniform(0.04, 0.12)
        at += rng.uniform(*p["every"])
    return s.unit(out) + s.db(p["air_db"]) * s.noise(n, [[150, -10], [500, 0], [2000, -8], [9000, -30]], rng)


@recipe
def pot_boil(p, rng):
    """A pot that simmers: many small bubbles, now and then a large one under the broth, and the steam."""
    n = s.count(p["seconds"])
    out = np.zeros(n)
    busy = s.slow(n, 1.6, 0.4, 1.0, rng)
    for low, high, rate, gain in p["bubbles"]:
        for _ in range(rng.poisson(rate * p["seconds"])):
            at = rng.uniform(0.0, p["seconds"])
            s.lay(out, bubble(low, high, rng), at, gain * rng.uniform(0.3, 1.0) * busy[int(at * s.RATE)], loop=True)
    return s.unit(out) + s.db(p["steam_db"]) * s.noise(n, [[800, -26], [3000, -6], [7000, 0], [14000, -10]], rng)


@recipe
def windmills(p, rng):
    """Paper windmills: each blade flutters as it passes the stick, every wheel at a pace of its own, all faster in a gust."""
    n = s.count(p["seconds"])
    t = np.arange(n) / n
    gust = s.slow(n, p["gust_seconds"], 0.0, 1.0, rng)
    swing = np.cumsum(gust - gust.mean()) / s.RATE                 # comes back to nothing at the end: the loop has no seam
    out = np.zeros(n)
    for _ in range(p["wheels"]):
        turns = round(rng.uniform(*p["turns"]) * p["seconds"])
        blade = (4 * (turns * t + 0.5 * swing) + rng.uniform()) % 1.0
        rasp = s.noise(n, [[400, -14], [1500, -2], [3500, 0], [8000, -9], [14000, -24]], rng)
        out += rng.uniform(0.4, 1.0) * rasp * (0.08 + np.exp(-blade / 0.16) * np.minimum(blade / 0.03, 1.0))
    return s.unit(out * s.db(-p["range_db"] * (1.0 - gust)))


def static(n, p, rng):
    """A radio with no station: hiss with the crackle of the storm and two faint whistles that wander."""
    out = s.noise(n, p["hiss"], rng) * s.slow(n, 1.5, 0.4, 1.0, rng)
    k = s.count(0.006)
    pops = [rng.normal(size=k) * np.exp(-6.91 * np.arange(k) / k / f) for f in (0.3, 0.7, 1.0)]
    out += s.db(p["crackle_db"]) * s.unit(s.grains(n, p["crackle_rate"], pops, rng, 1.2))
    for _ in range(2):
        cycles = np.round(rng.uniform(600, 1500) * n / s.RATE)      # whole cycles: the loop closes
        drift = 40.0 * s.slow(n, 2.0, -1.0, 1.0, rng)                       # radians: the tone wanders by tens of hertz
        comes = np.clip(s.slow(n, 3.0, -0.6, 1.0, rng), 0.0, 1.0)            # and goes: a tone that stays is only a nuisance
        out += s.db(p["whistle_db"]) * comes * np.sin(2 * np.pi * cycles * np.arange(n) / n + drift)
    return out


def speaker(x, p):
    """What a small loudspeaker lets through: a narrow band, a box that hums, and a little of its own dirt."""
    narrow = s.unit(s.round_filter(x, p["low_hz"], p["high_hz"], 2))
    box = s.unit(s.round_filter(x, p["box_hz"] * 0.85, p["box_hz"] * 1.18, 2))
    return np.tanh(p["drive"] * (narrow + p["box"] * box)) / p["drive"]


def chime(n, p):
    """The call before a warning: four rising notes, then a rest, as a town's loudspeaker gives."""
    out = np.zeros(n)
    at = 0.4
    while at + 4 * p["note"] + p["rest"] <= n / s.RATE + 1e-6:
        for i, hz in enumerate(p["notes"]):
            tone = s.struck(p["ring"], [[hz, p["ring"], 1.0], [hz * 2.0, p["ring"] * 0.6, 0.3], [hz * 3.01, 0.5, 0.12]])
            s.lay(out, tone * s.ease(len(tone), 0.006, 0.1), at + i * p["note"], loop=True)
        at += 4 * p["note"] + p["rest"]
    return out


@recipe
def radio_noise(p, rng):
    n = s.count(p["seconds"])
    return speaker(static(n, p["static"], rng), p["speaker"])


@recipe
def radio_clear(p, rng):
    n = s.count(p["seconds"])
    carrier = s.db(p["noise_db"]) * static(n, p["static"], rng)
    return speaker(s.unit(chime(n, p["chime"])) + carrier, p["speaker"])


@recipe
def radio_evening(p, rng):
    """The call half lost in the noise: the station fades in and out."""
    n = s.count(p["seconds"])
    fade = s.slow(n, 2.5, 0.0, 1.0, rng)
    return speaker(s.unit(chime(n, p["chime"])) * fade + s.db(p["noise_db"]) * static(n, p["static"], rng) * (1.2 - 0.7 * fade),
                   p["speaker"])


@recipe
def song_quay(p, rng):
    """One voice on an open vowel: each note glides from the one before, trembles once it is held, and its overtones are
    shaped by the resonances of a throat. The last notes of the list are silence: the song comes round again."""
    v = p["voice"]
    beat = 60.0 / p["tempo"]
    n = s.count(sum(note[1] for note in p["notes"]) * beat)
    pitch, gain = np.zeros(n), np.zeros(n)
    at, last = 0, 0.0
    for half, beats in p["notes"]:
        end = min(at + s.count(beats * beat), n)
        t = np.arange(end - at) / s.RATE
        if half > -99:
            held = np.clip((t - v["vibrato_after"]) / 0.4, 0.0, 1.0)
            pitch[at:end] = half + (last - half) * np.exp(-t / v["glide"]) + 12 * v["vibrato"] * 1.44 * held * np.sin(2 * np.pi * v["vibrato_hz"] * t)
            gain[at:end] = s.ease(end - at, 0.07, 0.10) * 0.65 + 0.35
            last = half
        else:
            pitch[at:end] = last
        at = end
    gain = np.convolve(gain, np.hanning(s.count(0.06)) / np.sum(np.hanning(s.count(0.06))), "same")  # no edge at a breath
    hz = p["base_hz"] * 2.0 ** (pitch / 12.0)
    phase = 2 * np.pi * np.cumsum(hz) / s.RATE
    out = np.zeros(n)
    for k in range(1, 14):
        shape = sum(a * np.exp(-0.5 * ((hz * k - f) / w) ** 2) for f, a, w in v["formants"])
        out += (shape + 0.08) / k ** v["slope"] * np.sin(k * phase)
    breath = s.db(v["breath_db"]) * s.noise(n, [[300, -20], [1500, -4], [5000, 0], [12000, -12]], rng)
    return s.mono(s.room((s.unit(out) + breath) * gain, 1.1, p["wet"], 4000.0, rng, loop=True))


@recipe
def song_drum(p, rng):
    """The drum beside the singer, one round of its strokes: a stick on a skin over a barrel, in the open air."""
    beat = 60.0 / p["tempo"]
    n = s.count(p["beats"] * beat)
    out = np.zeros(n)
    for at, strength in p["strokes"]:
        s.lay(out, drum(1.4, p["hz"] * rng.uniform(0.99, 1.01), p["drum"], rng), at * beat, strength * rng.uniform(0.92, 1.0), loop=True)
    return s.mono(s.room(s.unit(out), 0.9, p["wet"], 3500.0, rng, loop=True))


@recipe
def festival_music(p, rng):
    """The festival's drums from a loudspeaker on a pole: a large drum, a small one and a hand bell, two bars and their
    answer, with the small unevenness of hands."""
    beat = 60.0 / p["tempo"]
    n = s.count(p["bars"] * 4 * beat)
    out = np.zeros(n)
    for bar in range(p["bars"]):
        pattern = p["patterns"][p["order"][bar % len(p["order"])]]
        for name, row in pattern.items():
            for i, hit in enumerate(row):
                if hit == ".":
                    continue
                at = (bar * 4 + i * 4.0 / len(row)) * beat + 0.02 + rng.normal(0, 0.006)
                gain = (1.0 if hit == "X" else 0.5) * rng.uniform(0.88, 1.0)
                if name == "large":
                    x = drum(1.2, p["large_hz"] * rng.uniform(0.985, 1.015), p["drum"], rng)
                elif name == "small":
                    x = 0.55 * drum(0.4, p["small_hz"] * rng.uniform(0.98, 1.02), dict(p["drum"], ring=0.16, stick=0.9), rng)
                else:
                    x = 0.22 * s.struck(0.5, [[2350, 0.45, 1.0], [3310, 0.3, 0.8], [5120, 0.2, 0.5], [6870, 0.12, 0.3]])
                s.lay(out, x, at, gain, loop=True)
    horn = speaker(s.unit(out) + 0.01 * s.noise(n, [[100, 0], [8000, -10]], rng), p["speaker"])
    return s.mono(s.room(horn, 0.9, p["wet"], 3500.0, rng, loop=True))


@recipe
def ferry_engine(p, rng):
    """A small diesel at rest: a low knock at each stroke, no two quite alike, and the water it stirs."""
    n = s.count(p["seconds"])
    strokes = int(round(p["seconds"] * p["strokes_hz"]))
    out = np.zeros(n)
    for i in range(strokes):
        knock = s.struck(0.2, [[p["hz"], 0.16, 1.0], [p["hz"] * 2.02, 0.1, 0.7], [p["hz"] * 3.6, 0.06, 0.35], [410, 0.03, 0.2]])
        knock += 0.8 * s.burst(0.2, [[80, 0], [500, -6], [3000, -22]], 0.003, 0.06, rng)
        s.lay(out, knock, (i + rng.normal(0, 0.06)) * p["seconds"] / strokes + 0.05,
              (1.0 if i % 4 == 0 else 0.72) * rng.uniform(0.85, 1.0), loop=True)
    wash = s.noise(n, [[100, -8], [350, 0], [1500, -10], [8000, -30]], rng) * s.slow(n, 1.2, 0.5, 1.0, rng)
    return s.unit(out) + s.db(p["wash_db"]) * wash


# ---- played once: the world --------------------------------------------------------------------------------------------

@recipe
def bell(p, rng):
    """The church bell: the tones that a founder tunes (hum, prime, tierce, quint, nominal), each as a close pair, so
    that it beats slowly."""
    modes = []
    for ratio, fall, gain in p["tones"]:
        modes.append([p["hz"] * ratio, fall, gain])                 # the pair is uneven: the tone breathes, never goes out
        modes.append([p["hz"] * ratio + p["beat"] * rng.uniform(0.5, 1.5), fall, gain * 0.3])
    strike = s.struck(p["seconds"], modes)
    strike[:s.count(0.12)] += 0.25 * s.burst(0.12, [[400, -8], [2000, 0], [7000, -14]], 0.001, 0.06, rng)
    out = np.zeros(s.count(p["seconds"] + p["every"] * (p["strokes"] - 1)))
    for i in range(p["strokes"]):
        s.lay(out, strike, i * p["every"], rng.uniform(0.85, 1.0))
    return s.room(out, 2.2, p["wet"], 2600.0, rng)


@recipe
def thunder(p, rng):
    far = rumble(p["seconds"], p, rng)
    for at, gain in p["claps"]:                                    # the near end of the flash is heard first, as a tear
        clap = s.burst(1.2, [[60, -4], [200, 0], [900, -5], [3000, -8], [9000, -34]], 0.012, 0.7, rng)
        s.lay(far, clap * (0.5 + 0.5 * np.abs(s.slow(len(clap), 0.06, -1, 1, rng))), at, gain, rng.uniform(-0.4, 0.4))
    return s.room(far, 2.5, 0.5, 700.0, rng) * s.ease(far.shape[-1] + s.count(2.5) + s.count(0.012), 0.02, 1.5)


@recipe
def gulls(p, rng):
    """Two or three gulls, each with a few cries."""
    out = np.zeros((2, s.count(p["seconds"])))
    for _ in range(p["birds"]):
        pan, gain, base = rng.uniform(-0.8, 0.8), rng.uniform(0.4, 1.0), rng.uniform(*p["hz"])
        at = rng.uniform(0.0, 1.2)
        for call in range(rng.integers(3, 7)):
            length = rng.uniform(0.22, 0.42) if call else rng.uniform(0.5, 0.75)
            if at + length > p["seconds"]:
                break
            s.lay(out, gull_cry(length, base, p, rng), at, gain, pan)
            at += length + rng.uniform(0.05, 0.16)
    return s.room(out, 1.4, p["wet"], 4500.0, rng)


@recipe
def ferry_horn(p, rng):
    return s.room(whistle(p["seconds"], p["notes"], p, rng), 2.8, p["wet"], 1400.0, rng)


@recipe
def boat_horn(p, rng):
    """A small boat's horn, twice, thin and far off in the storm."""
    out = np.zeros(s.count(p["at"][-1] + p["seconds"]))
    for at in p["at"]:
        s.lay(out, whistle(p["seconds"], p["notes"], p, rng), at)
    return s.room(out, 2.5, p["wet"], 1800.0, rng)


@recipe
def waves(p, rng):
    """The waves on the black screen: a stretch of sea that comes up out of silence and goes back into it."""
    n = s.count(p["seconds"])
    return sea(n, p["sea"], rng) * s.ease(n, p["rise"], p["fall"])


@recipe
def surge(p, rng):
    """The sea over the quay: a roar that climbs, the blow, crates and planks, then the water running off."""
    n = s.count(p["seconds"])
    t = np.arange(n) / s.RATE
    hit = p["hit"]
    rise = np.where(t < hit, np.exp((t - hit) / p["rise"]), np.exp(-(t - hit) / p["fall"]))
    foam = np.where(t < hit, np.exp((t - hit) / (p["rise"] * 0.4)), np.exp(-(t - hit) / (p["fall"] * 1.7)))
    out = np.zeros((2, n))
    for side in range(2):
        out[side] = rise * s.noise(n, p["low"], rng) + s.db(p["foam_db"]) * foam * s.noise(n, p["foam"], rng)
    low = rumble(p["seconds"] - hit, dict(rolls=3, high_hz=90.0, attack=[0.01, 0.05], fall=2.5), rng)
    s.lay(out, s.mono(low), hit, 0.8)
    s.lay(out, s.burst(1.0, [[40, 0], [200, -1], [900, -6], [4000, -18], [12000, -40]], 0.015, 0.6, rng), hit, p["blow"])
    for _ in range(p["planks"]):
        at = hit + abs(rng.normal(0.25, 0.7))
        s.lay(out, crack(0.5, p["crack"], rng), at, rng.uniform(0.6, 1.6), rng.uniform(-0.8, 0.8))
    return out * s.ease(n, 0.3, 1.5)


@recipe
def stair_collapse(p, rng):
    """Stone that gives way: a crack, blocks that fall one on another, the small stones after them, and dust."""
    n = s.count(p["seconds"])
    out = np.zeros((2, n))
    s.lay(out, crack(0.4, dict(hz=[300, 420], ring=0.12, snap=0.09, noise=1.6), rng), 0.0, 0.8)
    for _ in range(p["blocks"]):
        at = rng.gamma(2.2, 0.33) + 0.12
        size = rng.uniform(0.3, 1.0)
        hz = 58.0 / size ** 0.5
        thud = s.struck(0.5, [[hz, 0.35, 1.0], [hz * 2.3, 0.18, 0.6], [hz * 4.1, 0.08, 0.4]])
        thud += 0.9 * s.burst(0.5, [[80, -4], [350, 0], [1500, -6], [6000, -18]], 0.001, 0.22 * size + 0.05, rng)
        s.lay(out, thud, at, size, rng.uniform(-0.6, 0.6))
    k = s.count(0.02)
    pebbles = [s.struck(0.02, [[hz, 0.005, 1.0], [hz * 1.9, 0.003, 0.6]]) for hz in np.exp(rng.uniform(6.6, 8.2, 14))]
    t = np.arange(n) / s.RATE
    fall = np.where(t < 0.5, t / 0.5, np.exp(-(t - 0.5) / p["pebbles_fall"]))
    for side in range(2):
        small = s.grains(n, p["pebbles"], pebbles, rng, 0.9, fall + 1e-6)
        dust = s.noise(n, [[60, -4], [250, 0], [2000, -14], [9000, -30]], rng) * fall
        out[side] += 0.35 * small[:n] + p["dust"] * dust
    return s.room(out, 1.1, p["wet"], 2500.0, rng) * s.ease(n + s.count(1.1) + s.count(0.012), 0.0, 0.8)


@recipe
def lighthouse_out(p, rng):
    """The great lamp fails: the hum of its motor winds down, a switch falls, the glass ticks as it cools."""
    n = s.count(p["seconds"])
    t = np.arange(n) / s.RATE
    down = np.where(t < p["at"], 1.0, np.exp(-(t - p["at"]) / p["wind_down"]))
    phase = 2 * np.pi * np.cumsum(p["hz"] * (0.25 + 0.75 * down)) / s.RATE
    out = sum(np.sin(k * phase) / k ** 1.1 for k in (1, 2, 3, 4, 6, 8)) * down ** 1.3
    s.lay(out, 2.2 * s.struck(0.4, [[95, 0.3, 1.0], [310, 0.12, 0.6], [1250, 0.05, 0.4]])
          + 1.2 * s.burst(0.4, [[300, -3], [1800, 0], [8000, -16]], 0.0005, 0.05, rng), p["at"])
    at = p["at"] + 0.9
    while at < p["seconds"] - 0.3:
        hz = rng.uniform(2600, 4200)
        s.lay(out, s.struck(0.08, [[hz, 0.05, 1.0], [hz * 1.6, 0.03, 0.5]]), at, rng.uniform(0.08, 0.22))
        at += rng.uniform(0.25, 0.8)
    return s.room(out * s.ease(n, 0.2, 0.4), 1.8, p["wet"], 2800.0, rng)


@recipe
def boat_crash(p, rng):
    """A wooden boat on the rocks: the blow, planks that break, and the wave that lifts it again."""
    n = s.count(p["seconds"])
    out = np.zeros((2, n))
    for at, size in p["blows"]:
        blow = s.struck(0.9, [[48, 0.7, 1.0], [77, 0.45, 0.8], [131, 0.25, 0.5]])
        s.lay(out, blow + 0.7 * s.burst(0.9, [[60, 0], [300, -3], [1500, -14]], 0.002, 0.35, rng), at, 1.5 * size)
        for _ in range(int(p["planks"] * size)):
            s.lay(out, crack(0.6, p["crack"], rng), at + rng.exponential(0.22), rng.uniform(0.2, 0.8), rng.uniform(-0.5, 0.5))
    wash = sea(n, p["sea"], rng) * s.ease(n, 2.0, 1.6)
    return s.room(out + s.db(p["wash_db"]) * wash, 1.6, p["wet"], 2200.0, rng) * s.ease(n + s.count(1.6) + s.count(0.012), 0, 1.0)


# ---- played once: the hands -------------------------------------------------------------------------------------------

@recipe
def shutter(p, rng):
    """The instant camera: the button, the shutter's two clicks, then the motor that rolls the print out."""
    out = np.zeros(s.count(p["seconds"]))
    for at, gain, hz in p["clicks"]:
        click = s.struck(0.06, [[hz, 0.03, 1.0], [hz * 1.83, 0.02, 0.7], [hz * 3.2, 0.012, 0.5]])
        s.lay(out, click + 0.9 * s.burst(0.06, [[500, -8], [2500, 0], [9000, -6], [18000, -20]], 0.0003, 0.02, rng), at, gain)
    n = s.count(p["motor_seconds"])
    t = np.arange(n) / n
    speed = p["motor_hz"] * (0.55 + 0.45 * np.minimum(t / 0.12, 1.0)) * (1.0 - 0.15 * np.sin(np.pi * t)) * (1 + 0.03 * np.sin(2 * np.pi * 9 * t))
    phase = 2 * np.pi * np.cumsum(speed * (1 + 0.01 * s.slow(n, 0.04, -1, 1, rng))) / s.RATE
    gears = sum(g * np.sin(k * phase + 0.4 * np.sin(phase / 7)) for k, g in ((1, 1.0), (2, 0.7), (3, 0.45), (5, 0.4), (9, 0.2)))
    teeth = s.noise(n, [[600, -12], [2200, 0], [6000, -6], [14000, -22]], rng) * (0.45 + 0.55 * np.maximum(np.sin(phase / 2), 0) ** 3)
    s.lay(out, (s.unit(gears) + 0.4 * teeth) * (1 + 0.35 * np.sin(2 * np.pi * 18 * p["motor_seconds"] * t)) * s.ease(n, 0.03, 0.05), p["motor_at"], p["motor"])
    slide = paper(p["motor_seconds"], dict(moves=[[0.55, 0.3, 1.0]], creases=900, air=0.6, high_hz=7000.0), rng)
    s.lay(out, slide, p["motor_at"] + 0.04, p["print"])
    return s.round_filter(out, 180.0, 13000.0, 1)


def breath(seconds, p, rng, back):
    """Air drawn past the ears while a soft chord opens; `back`: the same run the other way."""
    n = s.count(seconds)
    u = np.arange(n) / n
    u = u[::-1] if back else u
    centre = p["low_hz"] * (p["high_hz"] / p["low_hz"]) ** (u ** 1.3)
    env = np.sin(np.pi * u ** 1.6) ** 1.5
    out = np.stack([s.sweep(n, centre * w, 0.45, rng) * env for w in (0.94, 1.06)])
    chord = sum(np.sin(2 * np.pi * hz * np.arange(n) / s.RATE + i) / (i + 1.5) for i, hz in enumerate(p["chord"]))
    out = out / np.sqrt(np.mean(out ** 2)) + p["tone"] * chord * env ** 1.5
    return s.room(out, 1.2, p["wet"], 5000.0, rng) * s.ease(n + s.count(1.2) + s.count(0.012), 0.02, 0.5)


@recipe
def enter_photo(p, rng):
    return breath(p["seconds"], p, rng, False)


@recipe
def back_to_night(p, rng):
    return breath(p["seconds"], p, rng, True)


@recipe
def viewfinder_match(p, rng):
    """Two pieces of glass that touch, a fifth apart."""
    out = np.zeros(s.count(p["seconds"]))
    for at, hz, gain in p["notes"]:
        tone = s.struck(p["ring"], [[hz, p["ring"], 1.0], [hz * 2.76, p["ring"] * 0.45, 0.25], [hz * 5.4, p["ring"] * 0.2, 0.08]])
        s.lay(out, tone * s.ease(len(tone), 0.004, 0.05), at, gain)
    return s.room(out, 1.3, p["wet"], 6000.0, rng)


@recipe
def page_turn(p, rng):
    return paper(p["seconds"], p, rng)


@recipe
def photo_hand(p, rng):
    """A few stiff prints spread one after another: each edge slips off the next with a tick."""
    out = paper(p["seconds"], p, rng) * p["slide"]
    for at in p["ticks"]:
        s.lay(out, s.struck(0.05, [[620, 0.025, 1.0], [1480, 0.014, 0.7], [2900, 0.008, 0.6]])
              + 0.7 * s.burst(0.05, [[800, -6], [3000, 0], [10000, -12]], 0.0004, 0.016, rng), at, rng.uniform(0.7, 1.0))
    return out


@recipe
def photo_show(p, rng):
    return photo_hand(p, rng)


@recipe
def pencil(p, rng):
    """Strokes of a pencil on paper: each a rasp as long as the stroke, brighter as the hand is faster."""
    out = np.zeros(s.count(p["seconds"]))
    at = 0.02
    while at < p["seconds"] - 0.25:
        length = rng.uniform(*p["stroke"])
        n = s.count(length)
        u = np.arange(n) / n
        grit = s.noise(n, [[250, -16], [1200, -4], [3200, 0], [7000, -5], [16000, -24]], rng)
        rough = 0.35 + 0.65 * np.clip(s.noise(n, [[20, 0], [150, 0], [400, -30]], rng) * 0.6 + 0.5, 0, 1.5)
        table = s.noise(n, [[150, -10], [300, 0], [700, -4], [1500, -24]], rng)      # the desk under the paper sounds along
        hand = np.sin(np.pi * u ** rng.uniform(0.6, 1.5)) ** 0.8
        s.lay(out, (grit * rough + 0.4 * table) * hand, at, rng.uniform(0.5, 1.0))
        s.lay(out, s.struck(0.04, [[380, 0.03, 1.0], [900, 0.015, 0.5]]), at, 1.2)
        at += length + rng.uniform(*p["gap"])
    return out


@recipe
def untie(p, rng):
    return rope(p["seconds"], p, rng)


@recipe
def tie(p, rng):
    return rope(p["seconds"], p, rng)


@recipe
def door(p, rng):
    """An old door: the latch, a hinge that sticks and slips while it swings, and the leaf against its stop."""
    out = np.zeros(s.count(p["seconds"]))
    latch = s.struck(0.12, [[850, 0.06, 1.0], [1730, 0.04, 0.7], [240, 0.08, 0.8]])
    s.lay(out, latch + 0.6 * s.burst(0.12, [[400, -6], [2500, 0], [9000, -16]], 0.0005, 0.03, rng), 0.0, 0.8)
    s.lay(out, latch, 0.09, 0.45)
    n = s.count(p["swing"])
    u = np.arange(n) / n
    rate = p["creak_hz"] * (0.45 + 0.55 * np.sin(np.pi * u ** 0.8)) * (1 + 0.3 * s.slow(n, 0.12, -1, 1, rng))
    phase = np.cumsum(rate) / s.RATE
    slip = np.diff(np.floor(phase), prepend=0.0) * rng.uniform(0.6, 1.0, n)     # one impulse at each slip of the hinge
    wood = s.struck(0.06, [[hz, fall, gain] for hz, fall, gain in p["wood"]])
    creak = np.convolve(slip, wood)[:n] * np.sin(np.pi * u) ** 0.6 * np.clip(s.slow(n, 0.35, -0.4, 1.2, rng), 0.05, 1.0)   # it stalls
    s.lay(out, s.unit(creak), 0.22, p["creak"])
    stop = s.struck(0.4, [[88, 0.25, 1.0], [171, 0.15, 0.7], [330, 0.08, 0.4]])
    s.lay(out, stop + 0.5 * s.burst(0.4, [[80, 0], [600, -8], [4000, -26]], 0.002, 0.1, rng), 0.22 + p["swing"], 1.1)
    return s.room(out, 0.5, p["wet"], 3000.0, rng)


# ---- footsteps: a loafer with a thick sole and a low heel. One WAV holds 8 steps of a walk and 8 of a run, each in a slot
# of the same length (sound/Steps.h) -------------------------------------------------------------------------------------

def blow(n, seconds, modes, rng):
    """One contact of the sole: a push of half a sine, `seconds` long, on a body of `modes` [hz, fall, gain]. The longer the
    push, the fewer highs it has: a heel on stone is over in 2 ms, on grass in 12."""
    m = max(s.count(seconds * rng.uniform(0.85, 1.15)), 4)
    push = np.sin(np.pi * np.arange(m) / m) ** 2
    own = [[hz * rng.uniform(0.94, 1.06), fall * rng.uniform(0.85, 1.15), gain * rng.uniform(0.7, 1.3)] for hz, fall, gain in modes]
    return np.convolve(push / push.sum(), s.struck(n / s.RATE, own))[:n]


def press(n, at, rise, fall):
    """How hard the sole presses over time: up in `rise` seconds from `at`, away in `fall`."""
    t = np.arange(n) / s.RATE - at
    return np.where(t < 0, 0.0, np.minimum(t / rise, 1.0) * np.exp(-np.maximum(t - rise, 0.0) / fall))


def loafer(p, rng, run):
    """One step. A walk: the heel, the sole rolling down, the flat ball. A run: the two nearly at once, and harder."""
    n = s.count(p["slot"])
    late = rng.uniform(*(p["ball_run"] if run else p["ball_walk"]))
    heel_at, ball_at = 0.003, 0.003 + late
    harder = 0.8 if run else 1.0                                     # a harder blow is a shorter one
    heel, ball = np.zeros(n), np.zeros(n)
    shoe = p["shoe"] + p["ground"]
    s.lay(heel, blow(n, p["heel_push"] * harder, shoe, rng), heel_at)
    s.lay(ball, blow(n, p["ball_push"] * harder, shoe, rng), ball_at, p["ball"] * rng.uniform(0.8, 1.2))
    out = s.unit(heel + ball)
    # what lies between the sole and the ground: grit, blades, grains or water, moved while the sole presses
    weight = press(n, heel_at, 0.003, p["heel_rub"]) + p["ball_rub_gain"] * press(n, ball_at, 0.008, p["ball_rub"])
    if p["grains_db"] > -60.0:
        kernels = drop_kernels(p["grain"], rng)
        out = out + s.db(p["grains_db"]) * s.unit(s.grains(n, p["grain"]["rate"], kernels, rng, p["grain"]["spread"], weight + 1e-9))
    rub = s.noise(n, p["rub"], rng) * weight
    out = out + s.db(p["rub_db"]) * s.unit(rub)
    for _ in range(rng.poisson(p.get("bubbles", 0.0))):              # mud and puddles let go of the sole
        s.lay(out, bubble(240.0, 900.0, rng), ball_at + rng.uniform(0.02, 0.12), rng.uniform(0.4, 1.4))
    return out * rng.uniform(0.85, 1.0)


def steps(p, rng):
    """Eight walked, eight run, with the first answer of the walls beside the way and nothing at the end of a slot."""
    slot = s.count(p["slot"])
    out = np.zeros(slot * 2 * p["steps"])
    for i in range(2 * p["steps"]):
        one = loafer(p, rng, i >= p["steps"])
        one = s.mono(s.room(one, p["room_seconds"], p["room"], 3500.0, rng, before=0.006))[:slot]
        out[i * slot:(i + 1) * slot] = one * s.ease(slot, 0.0, 0.08)
    return out


for _name in ("step_stone", "step_stone_wet", "step_wood", "step_wood_wet", "step_grass", "step_earth", "step_sand", "step_mud"):
    RECIPES[_name] = steps
