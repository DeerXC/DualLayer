"""writing.py - words by hand on the papers that are read from close by (docs/DESIGN.md 6.14).

A letter is taken from the font of the game as the line a pen would draw: its black shape is thinned to one pixel, the lines are followed from end to end,
and they are drawn again as ribbons whose width swells and thins. Each hand bends the letters in its own way (Hand). So the words can be read and corrected
as text, and two of the same letter are never alike. Rejected: the font as it is, whose letters are too even for a hand; bars in place of words, which said
from close by that nothing is written there.
UNITS: metres; x to the right of the reader, y up the sheet.
"""
import functools
import pathlib
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import label
from skimage.morphology import skeletonize

FONT = pathlib.Path(__file__).resolve().parents[2] / "third_party" / "zenmarugothic" / "ZenMaruGothic-Medium.ttf"
EM = 160                 # UNITS: pixels of the picture that a letter is thinned in


@dataclass
class Hand:
    size: float          # UNITS: metres of a letter
    pen: float           # UNITS: metres, how wide the line is
    lean: float = 0.0    # how far a letter leans to the right, of its height
    loose: float = 0.03  # how far a letter strays from its place and its size, of its size
    turn: float = 2.0    # UNITS: degrees, how far it is turned
    swell: float = 0.25  # how much thicker a line is where the pen is pressed
    space: float = 0.94  # from one letter to the next, of the size


@functools.lru_cache(maxsize=None)
def strokes_of(letter):
    """The lines of a letter, each an array of points in a square of side 1, the origin at its lower left."""
    font = ImageFont.truetype(str(FONT), EM)
    picture = Image.new("L", (EM + 40, EM + 40))
    left = 20 + 0.5 * (EM - font.getlength(letter))
    ImageDraw.Draw(picture).text((left, 20 + 0.88 * EM), letter, font=font, fill=255, anchor="ls")
    black = np.asarray(picture) > 127
    thin = skeletonize(black)
    parts, count = label(thin, np.ones((3, 3)))
    dots = [np.argwhere(parts == k + 1) for k in range(count) if (parts == k + 1).sum() < 8]            # a full stop of a colon: a point of the pen
    for dot in dots:
        thin[tuple(dot.T)] = False
    points = {tuple(p) for p in np.argwhere(thin)}
    around = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]

    def beside(p):
        near = [(p[0] + a, p[1] + b) for a, b in around if (p[0] + a, p[1] + b) in points]
        # a corner that is also reached over a side is one step and not two
        return [q for q in near if p[0] == q[0] or p[1] == q[1] or not ((p[0], q[1]) in points or (q[0], p[1]) in points)]
    knots = {p for p in points if len(beside(p)) != 2}
    lines, used = [], set()
    for start in sorted(knots) + sorted(points - knots):
        for step in beside(start):
            if (start, step) in used or (start not in knots and start in {q for line in lines for q in line}):
                continue
            line = [start, step]
            used |= {(start, step), (step, start)}
            while line[-1] not in knots and line[-1] != start:
                following = [q for q in beside(line[-1]) if (line[-1], q) not in used]
                if not following:
                    break
                used |= {(line[-1], following[0]), (following[0], line[-1])}
                line.append(following[0])
            lines.append(line)
    out = [np.array([[(m[1] - 20) / EM + d, 1.0 - (m[0] - 20) / EM] for d in (-0.01, 0.0, 0.01)]) for m in (dot.mean(axis=0) for dot in dots)]
    for line in joined([np.array(line, float) for line in lines if len(line) > 5 or len(lines) == 1]):
        closed = len(line) > 8 and np.allclose(line[0], line[-1])
        for _ in range(4):                                                    # the steps of the pixels away
            inner = 0.25 * line[:-2] + 0.5 * line[1:-1] + 0.25 * line[2:]
            line = np.vstack([line[:1], inner, line[-1:]])
        keep = np.linspace(0, len(line) - 1, max(3, int(len(line) / 9) + 1)).round().astype(int)
        line = line[keep]
        if closed:
            line[-1] = line[0]
        out.append(np.stack([(line[:, 1] - 20) / EM, 1.0 - (line[:, 0] - 20) / EM], axis=1))
    return out


def joined(lines):
    """At a crossing the pen goes on: the two ends that lie most nearly in one line become one."""
    lines = list(lines)
    while True:
        best = None
        for i, a in enumerate(lines):
            for j in range(i + 1, len(lines)):
                b = lines[j]
                for p in (a, a[::-1]):
                    for q in (b, b[::-1]):
                        if np.abs(p[-1] - q[0]).max() > 2.0 or np.allclose(a[0], a[-1]) or np.allclose(b[0], b[-1]):
                            continue
                        u, v = p[-1] - p[max(0, len(p) - 12)], q[min(len(q) - 1, 11)] - q[0]
                        straight = u @ v / max(1e-9, np.linalg.norm(u) * np.linalg.norm(v))
                        if straight > 0.80 and (best is None or straight > best[0]):
                            best = straight, i, j, np.vstack([p, q[1:]])
        if best is None:
            return lines
        lines = [line for k, line in enumerate(lines) if k not in best[1:3]] + [best[3]]


def written(rows, hand, at=(0.0, 0.0), down=False, gap=1.45, seed=1):
    """The lines of `rows` of text as (points, half widths). `at`: the upper left corner of the block, or its upper right one when it is written `down`, a row
    after another to the left. `gap`: from row to row, of the size."""
    rng = np.random.default_rng(seed)
    out = []
    for r, row in enumerate(rows):
        along = 0.0
        for letter in row:
            half = 0.55 if letter.isascii() and not down else 1.0
            if not letter.isspace():
                size = hand.size * (1.0 + hand.loose * rng.uniform(-1.5, 1.5))
                turn = np.radians(hand.turn * rng.uniform(-1, 1))
                ca, sa = np.cos(turn), np.sin(turn)
                stray = hand.size * hand.loose * rng.uniform(-1, 1, 2)
                if down:
                    corner = np.array([at[0] - hand.size * (1.0 + gap * r), at[1] - along - hand.size])
                    if letter in "。、":
                        corner = corner + hand.size * np.array([0.6, 0.55])
                else:
                    corner = np.array([at[0] + along - 0.5 * (1.0 - half) * hand.size, at[1] - hand.size * (1.0 + gap * r)])
                lines = strokes_of(letter)
                fine = np.clip(5.0 / sum(np.linalg.norm(np.diff(q, axis=0), axis=1).sum() for q in lines), 0.55, 1.0)        # many strokes are written with a lighter hand
                for line in lines:
                    p = (line - 0.5) * size
                    p[:, 0] += hand.lean * p[:, 1]
                    p = p @ np.array([[ca, sa], [-sa, ca]]) + corner + 0.5 * hand.size + stray
                    p += 0.35 * hand.loose * hand.size * np.stack([np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, 4), rng.uniform(-1, 1, 4)) for _ in range(2)], axis=1)
                    t = np.linspace(0, 1, len(p))
                    wide = 0.5 * hand.pen * fine * (1.0 + hand.swell * (1.0 - 1.9 * t) * rng.uniform(0.6, 1.2))
                    out.append((p, np.maximum(wide, 0.28 * hand.pen * fine)))
            along += hand.size * hand.space * half * (0.5 if letter in "、。" and not down else 1.0)
    return out


def ribbons(lines, on, lift=0.0009):
    """Flat ribbons along `lines` with round ends, over the surface `on(x, y)` -> z by `lift`: points and triangles."""
    V, F = [], []
    for points, wide in lines:
        n = len(points)
        way = np.gradient(points, axis=0)
        way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)
        side = np.stack([-way[:, 1], way[:, 0]], axis=1)
        rows = [(points[i] + side[i] * wide[i], points[i] - side[i] * wide[i]) for i in range(n)]
        first = len(V)
        for a, b in rows:
            V += [a, b]
        F += [t for i in range(n - 1) for t in ((first + 2 * i, first + 2 * i + 1, first + 2 * i + 3), (first + 2 * i, first + 2 * i + 3, first + 2 * i + 2))]
        for i, s in ((0, -1.0), (n - 1, 1.0)):                                # a round end: a fan of four
            a, b = first + 2 * i, first + 2 * i + 1
            arc = [points[i] + wide[i] * (np.cos(t) * side[i] + s * np.sin(t) * way[i]) for t in np.linspace(0, np.pi, 5)[1:-1]]
            ring = [a] + list(range(len(V), len(V) + len(arc))) + [b]
            V += arc
            F += [(ring[0], ring[k], ring[k + 1]) for k in range(1, len(ring) - 1)]
    V = np.array(V)
    return np.column_stack([V, [on(x, y) + lift for x, y in V]]), np.array(F)
