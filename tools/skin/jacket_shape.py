"""jacket_shape.py - the maths of the student's jacket (jacket_cut.py, jacket_fit.py; docs/DESIGN.md 6.7), without Blender.

A piece of cloth is a grid of points, rows by columns. Where a grid goes round the body or the arm, its last column is the
neighbour of its first. The pattern's numbers are in data/character/student_jacket.toml; metres, x her left, y back, z up.
"""
import pathlib
import tomllib

import numpy as np

PATTERN = pathlib.Path(__file__).resolve().parents[2] / "data" / "character" / "student_jacket.toml"


def pattern():
    """The numbers of the pattern."""
    with open(PATTERN, "rb") as file:
        return tomllib.load(file)


def smooth(x, a, b):
    """0 below a, 1 above b, and between them a curve that starts and ends level."""
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def along(x, table):
    """The value at x of a table [[x, value], ...], linear between its rows."""
    at, value = np.array(table, float).T
    return np.interp(x, at, value)


def spline(points, n):
    """The Catmull-Rom curve through the points: n places on it, evenly along its length."""
    points = np.asarray(points, float)
    before = 2 * points[0] - points[1]
    after = 2 * points[-1] - points[-2]
    knots = np.vstack([before, points, after])
    curve = []
    for i in range(1, len(knots) - 2):
        a, b, c, d = knots[i - 1:i + 3]
        for t in np.linspace(0, 1, 24, endpoint=False):
            curve.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    curve = np.array(curve + [points[-1]])
    length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(curve, axis=0), axis=1))]
    even = np.linspace(0, length[-1], n)
    return np.stack([np.interp(even, length, curve[:, k]) for k in range(points.shape[1])], 1)


def fill(grid, known, times):
    """The places not `known` filled as smoothly as their surroundings allow: each becomes the mean of its four neighbours,
    `times` over (Laplace's equation, solved by repetition). Round in the columns, mirrored at the first and last row."""
    out = np.where(known, grid, np.mean(grid[known]))
    for _ in range(times):
        up = np.vstack([out[1:2], out[:-1]])
        down = np.vstack([out[1:], out[-2:-1]])
        out = np.where(known, grid, (up + down + np.roll(out, 1, 1) + np.roll(out, -1, 1)) / 4)
    return out


def blur(grid, times, slope):
    """Each point moved halfway to the mean of its neighbours, `times` over. Past the first and last row the grid goes on with
    its `slope`, or level without it."""
    for _ in range(times):
        first = 2 * grid[:1] - grid[1:2] if slope else grid[:1]
        last = 2 * grid[-1:] - grid[-2:-1] if slope else grid[-1:]
        up = np.vstack([first, grid[:-1]])
        down = np.vstack([grid[1:], last])
        mean = (up + down + np.roll(grid, 1, 1) + np.roll(grid, -1, 1)) / 4
        grid = 0.5 * grid + 0.5 * mean
    return grid


def neighbours(grid):
    """For the rows between the first and the last: the sum of each point's four neighbours."""
    return grid[2:] + grid[:-2] + np.roll(grid, 1, 1)[1:-1] + np.roll(grid, -1, 1)[1:-1]


def ease(grid, times):
    """As blur, but the first and the last row stay where they are."""
    grid = grid.copy()
    for _ in range(times):
        grid[1:-1] = 0.5 * grid[1:-1] + 0.125 * neighbours(grid)
    return grid


def down_the_rows(grid):
    """The length of the cloth from the first row to each point, down its column."""
    steps = np.linalg.norm(np.diff(grid, axis=0), axis=2)
    return np.vstack([np.zeros((1, grid.shape[1])), np.cumsum(steps, 0)])


def sample(grid, row, column):
    """The value between four places of a grid that is round in its columns; `row` must be below the last."""
    r, c = int(row), int(column) % grid.shape[1]
    beside = (c + 1) % grid.shape[1]
    v, u = row - r, column % 1
    upper = grid[r, c] * (1 - u) + grid[r, beside] * u
    lower = grid[r + 1, c] * (1 - u) + grid[r + 1, beside] * u
    return upper * (1 - v) + lower * v


def oval(y, z, armhole, grow=0.0):
    """The armhole seen from the side: below 0 inside, 0 on it, above 0 outside. `grow` metres make it larger."""
    across = (y - armhole["y"]) / (armhole["ry"] + grow)
    up = (z - armhole["z"]) / (armhole["rz"] + grow)
    return (across ** 2 + up ** 2) ** 0.5 - 1


def opening(p):
    """The outline of the neck's opening in the front view, (n, 2): up her right edge, over the neck, down her left."""
    return np.vstack([spline(p["right"], 60), p["above"], spline(p["left"], 60)[::-1]])


def outside(x, z, outline):
    """The distance of a place from a closed outline: above 0 outside, below 0 inside."""
    p = np.array([x, z])
    a = outline
    b = np.roll(outline, -1, 0)
    edge = b - a
    square = np.maximum((edge * edge).sum(1), 1e-12)
    t = np.clip(((p - a) * edge).sum(1) / square, 0, 1)
    distance = np.min(np.linalg.norm(a + t[:, None] * edge - p, axis=1))
    # a level ray to the right crosses the outline an odd number of times from inside
    crossed = (a[:, 1] > z) != (b[:, 1] > z)
    rise = np.where(b[:, 1] == a[:, 1], 1e-9, b[:, 1] - a[:, 1])
    at = a[:, 0] + (z - a[:, 1]) / rise * edge[:, 0]
    inside = np.sum(crossed & (x < at)) % 2
    return -distance if inside else distance


def seam_share(z, armhole):
    """How much of the upper arm's turn a point on the armhole takes: more on the shoulder than under the arm. The trunk and the
    sleeve both use it, so the seam stays closed."""
    up = np.clip((z - (armhole["z"] - armhole["rz"])) / (2 * armhole["rz"]), 0, 1)
    under, over = armhole["share_under"], armhole["share_over"]
    return under + (over - under) * smooth(up, 0.15, 0.95)


def trunk_share(points, armhole):
    """How much of the upper arm's turn the trunk's points take: the seam's share on the armhole, none 34 mm away from it."""
    y, z = points[:, 1] - armhole["y"], points[:, 2] - armhole["z"]
    radius = np.sqrt(y ** 2 + z ** 2) + 1e-9
    edge = 1 / np.sqrt((y / radius / armhole["ry"]) ** 2 + (z / radius / armhole["rz"]) ** 2)
    beside = smooth(abs(points[:, 0]), 0.070, 0.118)                # none near the middle of the body
    return seam_share(points[:, 2], armhole) * (1 - smooth(radius - edge, -0.001, 0.034)) * beside
