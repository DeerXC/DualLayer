"""Step 1: the plan of the island's rock (docs/DESIGN.md 7.13): what the later steps need of the ground, and the blocks.

The hill breaks along beds of uneven thickness that all rise the same way. Each bed is followed along its line of height wherever the ground is steep, and cut into blocks about
one and a half times as long as the bed is thick; each stands out as far as the ways and the houses let it. A line is cut at a grid of 12 m and every part draws its chances from its own
place, so a change of the ground moves the blocks there and no others. The blocks of placed.tsv were set by hand and take the place of those of the rule near them.
"""
import pickle
import sys

import numpy as np
import shapely
from scipy.ndimage import distance_transform_edt, gaussian_filter, label, maximum, minimum
from shapely.geometry import LineString
from shapely.ops import split, unary_union
from skimage.measure import find_contours

from common import ROOT, WORK, Plan

sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'tools' / 'map')]
from island import land, terrain as T, world  # noqa: E402
from island.parts import clearance  # noqa: E402

ROCK = land.ROCK


def write_plan():
    t, blds = world.build_world()
    room = clearance.Clearance(t, blds)
    H = t['Hc']
    # (a step of the terraces is drawn as their wall; a bank among them that no wall stands before is rock)
    lines = shapely.union_all([LineString(np.asarray(w['p'])[:, :2]) for w in t['terrace_walls'] + t['cut_walls']])
    walled = t['terraced'] & (shapely.distance(lines, shapely.points(T.GX, T.GY)) < ROCK['terrace'])
    may = t['land'] & ~t['hole'] & ~walled
    gy, gx = np.gradient(gaussian_filter(H, 0.8 / T.RES), T.RES)
    steep = (np.degrees(np.arctan(np.hypot(gx, gy))) > ROCK['steep']) & may
    lab, n = label(steep)
    ids = np.arange(1, n + 1)
    tall = np.asarray(maximum(H, lab, ids)) - np.asarray(minimum(H, lab, ids)) > ROCK['drop']
    steep &= np.isin(lab, ids[tall])
    way = (distance_transform_edt(~t['lane']) * T.RES).astype(np.float32)
    WORK.mkdir(parents=True, exist_ok=True)
    with open(WORK / 'plan.pkl', 'wb') as f:
        pickle.dump(dict(H=H, X0=T.X0, Y0=T.Y0, RES=T.RES, clear=room.clear.astype(np.float32), low=room.low, step=room.step, way=way, may=may, steep=steep, blocks=None,
                         walls=[(np.array(w['p'])[:, :2], float(np.max(w['top']))) for w in t['cut_walls']]), f)


def blocks(D):
    """The blocks as rows: the middle of the front (x, y), the way it looks (x, y), its foot and top, its length and depth, its lean and tilt in degrees, the seed of its corners."""
    H, res = D.H, D.RES
    gy, gx = np.gradient(gaussian_filter(H, 1.6 / res), res)
    tan = np.hypot(*np.gradient(gaussian_filter(H, 0.8 / res), res))
    blurred, steep = gaussian_filter(H, 0.9 / res), D.steep.astype(float)
    row, col = np.indices(H.shape)
    lift = -(ROCK['dip'][0] * (D.X0 + col * res) + ROCK['dip'][1] * (D.Y0 + row * res))          # the level of a point is its height and this
    x0, y0 = D.X0 - 5.0, D.Y0 - 8.0
    grid = unary_union([LineString([(x, -200), (x, 200)]) for x in np.arange(x0, 150, ROCK['square']) + 0.013] + [LineString([(-200, y), (200, y)]) for y in np.arange(y0, 150, ROCK['square']) + 0.017])
    order, out = np.random.default_rng(ROCK['seed']), []
    foot, k = ROCK['from_'], 0
    while foot < ROCK['to']:
        bed = ROCK['beds'][k % len(ROCK['beds'])] * order.uniform(0.9, 1.12)
        k += 1
        for rc in find_contours(blurred + lift, foot + 0.5 * bed):
            if len(rc) < 4:
                continue
            whole = LineString(np.stack([D.X0 + rc[:, 1] * res, D.Y0 + rc[:, 0] * res], 1)).simplify(0.15)
            for line in split(whole, grid).geoms:
                mid = np.array(line.interpolate(0.5, normalized=True).coords[0])
                rng = np.random.default_rng([ROCK['seed'], k, *(np.floor((mid - (x0, y0)) / ROCK['square']).astype(int) + 20)])
                along = -rng.uniform(0, bed)
                while along < line.length:
                    long = float(np.clip(bed * rng.uniform(1.0, 1.9), 1.2, 4.2))
                    middle = along + long / 2
                    along += long * rng.uniform(0.88, 1.0)
                    if 0.0 <= middle <= line.length:
                        block = one_block(D, line, middle, long, foot, bed, dict(gx=gx, gy=gy, tan=tan, lift=lift, steep=steep), rng)
                        if block:
                            out.append(block)
        foot += bed
    return np.array(out)


def one_block(D, line, middle, long, foot, bed, fields, rng):
    """The block whose middle lies `middle` m along the line, or None where it finds no steep ground or no room."""
    p = np.array(line.interpolate(middle).coords[0])
    here = p[None]
    near = np.array([line.interpolate(min(max(middle + u * long, 0), line.length)).coords[0] for u in (-0.4, -0.2, 0, 0.2, 0.4)])
    if (D.at(fields['steep'], near) > 0.5).mean() < 0.5:
        return None
    g = np.array([D.at(fields['gx'], here)[0], D.at(fields['gy'], here)[0]])
    if np.hypot(*g) < 0.3:
        return None
    turn = np.radians(rng.uniform(-13, 13))
    out = np.array([[np.cos(turn), -np.sin(turn)], [np.sin(turn), np.cos(turn)]]) @ (-g / np.hypot(*g))      # down the slope, a little aside
    side = np.array([-out[1], out[0]])
    bottom = foot - float(D.at(fields['lift'], here)[0])
    top = bottom + bed
    run = bed / max(float(D.at(fields['tan'], here)[0]), 0.4)                    # how far the ground goes back over the height of the bed
    want = min(0.38 * run, 0.9) + rng.uniform(0.0, 0.18) * bed * 0.8 + rng.choice([0, 0, 0.25])
    outward = np.arange(want, -1.6, -0.06)
    reach = []
    for u in (-0.38, 0, 0.38):                                                  # as far out as it may stand
        e = p + side * u * long + out * outward[:, None]
        ok = (D.free(e, bottom + 0.25 * bed) > 0.05) & (D.free(e, top - 0.1) > 0.05)
        reach.append(outward[ok.argmax()] if ok.any() else -9.0)
    reach = np.sort(reach)[1]
    if reach < -1.5:
        return None
    if reach < want - 0.05:
        reach -= rng.uniform(0, 0.25) * min(1.0, bed)                           # beside a way not all in one plane
    front = p + out * reach
    if float(D.at(D.H, (front - out * 0.2)[None])[0]) > top + 0.15:             # all of it in the ground
        return None
    behind = D.at(D.H, p - out * np.array([[0.3], [1.2], [2.2]]))
    top = min(top + rng.uniform(-0.12, 0.2), behind.max() + 0.35)
    if top - bottom < 0.5:
        return None
    lean = rng.choice([24.0, 14.0, -4.0, -6.0, 6.0]) * min(1.0, 1.6 / bed)
    return (*front, *out, bottom - 1.0, top, long + 0.35, max(2.2, bed), lean, rng.uniform(-7, 7), int(rng.integers(1 << 30)))


def with_placed(rows, placed):
    """The blocks set by hand and those of the rule that stand clear of them."""
    def middle(b):
        return b[:, :2] - b[:, 2:4] * b[:, 7:8] / 2
    apart = np.linalg.norm(middle(rows)[:, None] - middle(placed)[None], axis=2)
    beside = np.minimum(rows[:, None, 5], placed[None, :, 5]) - np.maximum(rows[:, None, 4], placed[None, :, 4]) > 0.3
    return np.r_[rows[~((apart < 2.4) & beside).any(1)], placed]


if __name__ == '__main__':
    write_plan()
    D = Plan()
    rows = with_placed(blocks(D), np.loadtxt(ROOT / 'art' / 'rock' / 'placed.tsv', delimiter='\t'))
    D.blocks = rows
    with open(WORK / 'plan.pkl', 'wb') as f:
        pickle.dump(D.__dict__, f)
    print('rock plan: %d blocks' % len(rows))
