"""The sea gate stone by stone and plate by plate (docs/DESIGN.md 8.8; numbers in spec.SEA_GATE and spec.GATE_WORK, what stops a body in solids/gate.py): two piers of coursed stone, a leaf of planks
in an iron frame between guides, and over each pier one axle with two wheels: from the large one the chain that holds the leaf, from the small one the chain of its counterweight, which so sinks less than
the leaf rises. The harbour master turns both from the winch at the foot of the quay's pier. What moves is made once for each place of the leaf (`moving_of`, spec.GATE_RAISED). Nothing here is read by a body or by the camera."""
import math

import numpy as np

from .. import shade, spec
from ..geo import seeded
from ..solids import gate
from .flights import unit
from .quayside import bar, block_face, courses, torus, weed_fringe, wheel
from .stonework import Heap, along_row

G, W = spec.SEA_GATE, spec.GATE_WORK
X, H = spec.SEA_GATE_X, G['pier']['half']
UP, NORTH, EAST = np.eye(3)[::-1]
AXES = np.eye(3)
TONES = spec.QUAYSIDE['tones']


def ends():
    """(y of the pier's middle, the way from it to the opening) of the mole's pier and of the quay's."""
    return [(spec.GATE_Y[0], 1.0), (spec.GATE_Y[1], -1.0)]


def from_axis(x, y, z):
    return np.array([X + x, y, z])


# ---------------------------------------------------------------------------------------------------- small iron
def rivet(heap, p, look, r=0.018):
    """A rivet's head: a low dome of six faces."""
    look = np.asarray(look, float)
    e = unit(np.cross(look, (0.3, 0.5, 0.81)))
    f = np.cross(look, e)
    rim = [e * math.cos(v) + f * math.sin(v) for v in np.arange(7) * np.pi / 3]
    tris = [[p + a * r, p + b * r, p + look * r * 0.7] for a, b in zip(rim, rim[1:])]
    heap.add(tris, [[unit(a + look * 0.5), unit(b + look * 0.5), look] for a, b in zip(rim, rim[1:])], 'iron', 1.15)


def rivets(heap, a, b, look, step=0.16, r=0.018):
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = max(1, int(np.linalg.norm(b - a) / step))
    for k in range(n + 1):
        rivet(heap, a + (b - a) * (k + 0.5) / (n + 1), look, r)


def flat_bar(heap, a, b, look, wide, thick, tone=1.0, family='iron'):
    """A flat bar from a to b, its broad side toward `look`."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = unit(b - a)
    look = unit(np.asarray(look, float) - d * float(np.dot(look, d)))
    heap.box(((a + b) / 2, np.array([d, np.cross(look, d), look])), (float(np.linalg.norm(b - a)), wide, thick), family, tone, 0.006)


def lathe(heap, c, axis, profile, family, tone=1.0, n=28):
    """The body that `profile`, (radius, along the axis) from point to point, sweeps round `axis`; every length of it is flat."""
    axis = unit(axis)
    e = unit(np.cross(axis, (0, 0, 1.0) if abs(axis[2]) < 0.9 else (1.0, 0, 0)))
    f = np.cross(axis, e)
    way = [e * math.cos(v) + f * math.sin(v) for v in np.linspace(0, 2 * np.pi, n + 1)]
    for (r0, h0), (r1, h1) in zip(profile, profile[1:]):
        k = unit(np.array([h1 - h0, r0 - r1]))
        heap.sheet([[c + o * r + axis * h for o in way] for r, h in ((r0, h0), (r1, h1))], [[o * k[0] + axis * k[1] for o in way]] * 2, family, tone)


def pulley(heap, c, r, turn=0.0):
    """A wheel for a chain, its axle along x: a rim with a groove, six arms, a hub."""
    t, d = 0.055, 0.05
    lathe(heap, c, EAST, [(r - 0.10, -t), (r + d, -t), (r + d, -t + 0.02), (r, 0.0), (r + d, t - 0.02), (r + d, t), (r - 0.10, t), (r - 0.10, -t)], 'iron', 1.25)
    lathe(heap, c, EAST, [(0.0, -0.12), (0.12, -0.12), (0.12, 0.12), (0.0, 0.12)], 'iron', 1.1, 12)
    for v in np.arange(6) * np.pi / 3 + turn:
        o = NORTH * math.cos(v) + UP * math.sin(v)
        flat_bar(heap, c + o * 0.1, c + o * (r - 0.09), EAST, 0.085, 0.05, 1.15)


def links(heap, path, family='iron'):
    """A chain along `path`: links, each turned a quarter from the last."""
    k = W['chain']
    path = np.asarray(path, float)
    along = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    n = max(1, round(along[-1] / k['pitch']))
    place = lambda s: np.array([np.interp(s, along, path[:, i]) for i in range(3)])
    for i in range(n):
        s = (i + 0.5) * along[-1] / n
        d = unit(place(s + 0.02) - place(s - 0.02))
        a = unit(np.cross(d, EAST) if i % 2 else np.cross(d, np.cross(d, EAST)))
        b, c = np.cross(d, a), place(s)
        p, m = [], []
        for v in np.linspace(0, 2 * np.pi, 9):
            mid = d * (math.cos(v) * k['wide'] + math.copysign(k['pitch'] * 0.5 - k['wide'] * 0.35, math.cos(v))) + a * math.sin(v) * k['wide']
            o = unit(d * math.cos(v) + a * math.sin(v))
            p.append([c + mid + (o * math.cos(w) + b * math.sin(w)) * k['r'] for w in np.linspace(0, 2 * np.pi, 5)])
            m.append([o * math.cos(w) + b * math.sin(w) for w in np.linspace(0, 2 * np.pi, 5)])
        heap.sheet(p, m, family, 1.1 if i % 2 else 0.95)


# ---------------------------------------------------------------------------------------------------- the stone
def gate_pier(heap, y, inn, rng):
    """A pier: courses with long and short stones at the corners, wider below the line of the quay, a string course, a cap of four slabs over a moulding."""
    k, p = W['stone'], G['pier']
    wide = lambda z: H + (k['foot_out'] if z < k['foot'] else 0.0)
    levels = [*courses(p['base'], k['foot'], k['course'], rng), *courses(k['foot'], k['string'], k['course'], rng)[1:], *courses(k['string'] + k['string_t'], p['top'], k['course'], rng)]
    for i, (z0, z1) in enumerate(zip(levels, levels[1:])):
        if abs(z0 - k['string']) < 1e-6:
            continue
        h = wide(z0)
        damp = float(np.interp((z0 + z1) / 2, *k['damp']))
        weedy = lambda: spec.QUAY_STONE['weed'] + (rng.uniform(*k['wet']) if z0 > 0 else 0.0)
        family = lambda: 'quay_wet' if z1 <= weedy() + 0.12 else 'quay_face_b' if rng.random() < k['other'] else 'quay_face'
        size = lambda sx, sy: k['quoin'] if (i + (sx * sy > 0)) % 2 else k['quoin'][::-1]      # the corner stones, long one way and then the other
        for sx in (-1, 1):
            for sy in (-1, 1):
                a, b = size(sx, sy)
                heap.box(((X + sx * (h + k['proud'] - a / 2), y + sy * (h + k['proud'] - b / 2), (z0 + z1) / 2), AXES), (a, b, z1 - z0 - 0.012), family(), float(rng.choice(TONES)) * damp, 0.028)
        for axis, out, along in ((0, EAST, NORTH), (1, NORTH, EAST)):
            for s in (-1, 1):                                                        # and what they leave of each side
                corner = (lambda e: size(s, e)[1]) if axis == 0 else (lambda e: size(e, s)[0])
                line = lambda u: ((np.array([X, y, 0.0]) + along * u + out * s * h)[:2], out[:2] * s)
                block_face(heap, line, -h - k['proud'] + corner(-1), h + k['proud'] - corner(1), [z0, z1], weedy(), [v * damp for v in TONES], rng, k['long'], k['relief'])
    for z0, z1, h in ((p['base'], k['foot'], wide(0.0)), (k['foot'], p['top'], H)):  # the bed of the joints
        for out, along in ((EAST, NORTH), (-EAST, NORTH), (NORTH, EAST), (-NORTH, EAST)):
            c = np.array([X, y, 0.0]) + out * (h - 0.004)
            heap.face([c + along * s + UP * z for s, z in ((-h, z0), (h, z0), (h, z1), (-h, z1))], out, 'quay_face_b', 0.72)
    for z, t, over, tone in ((k['foot'] + 0.02, 0.10, k['foot_out'] + 0.03, 0.97), (k['string'] + k['string_t'] / 2, k['string_t'], 0.10, 1.0), (p['top'] - 0.09, 0.18, 0.12, 0.95)):
        for sx in (-1, 1):
            for sy in (-1, 1):
                w = H + over
                heap.box(((X + sx * w / 2, y + sy * w / 2, z), AXES), (w - 0.006, w - 0.006, t), 'quay_edge', tone * float(rng.choice(TONES)), 0.035)
    w = H + G['cap']['over']
    for sx in (-1, 1):
        for sy in (-1, 1):
            heap.box(((X + sx * w / 2, y + sy * w / 2, p['top'] + G['cap']['t'] / 2), AXES), (w - 0.008, w - 0.008, G['cap']['t']), 'quay_edge', 1.05 * float(rng.choice(TONES)), 0.05)
    foot = wide(0.0)
    for out, along in ((EAST, NORTH), (-EAST, NORTH), (NORTH, EAST), (-NORTH, EAST)):
        weed_fringe(heap, lambda s: ((np.array([X, y, 0.0]) + along * s + out * (foot + 0.045))[:2], along[:2], out[:2]), -foot, foot, rng)


def staff(heap, y, inn):
    """The tide staff on the quay's pier: a white board with a black mark every ten centimetres, a longer one every half metre, seen from the quay."""
    a, b, wide = W['staff']['z'][0], W['staff']['z'][1], 0.2
    c = from_axis(H + W['stone']['foot_out'] + 0.06, y + inn * W['staff']['y'], 0.0)
    heap.box((c + UP * (a + b) / 2, AXES), (0.04, wide, b - a), 'enamel', 1.0, 0.008)
    for z in (0.75, 1.7, 2.9):                                                       # straps that hold it to the stone
        heap.box((c + UP * z - EAST * 0.05, AXES), (0.16, wide + 0.07, 0.05), 'iron', 1.1, 0.008)
    for k in range(1, int(round((b - a) / 0.1))):
        long = 0.16 if k % 5 == 0 else 0.08
        z = a + 0.1 * k
        heap.face([c + (0.022, s * 0.5 * long - 0.5 * (0.16 - long), 0) + UP * (z + d) for s, d in ((-1, -0.018), (1, -0.018), (1, 0.018), (-1, 0.018))], EAST, 'iron', 0.9)


# ---------------------------------------------------------------------------------------------------- the leaf and its guides
def guide(heap, y, inn, top):
    """The channel in which a side of the leaf runs: two angles bolted to the pier from under the water to `top`."""
    face = y + inn * H
    for s in (-1, 1):
        heap.box((from_axis(s * 0.235, face + inn * 0.09, (G['pier']['base'] + top) / 2), AXES), (0.035, 0.18, top - G['pier']['base']), 'painted', 1.0, 0.006)
        heap.box((from_axis(s * 0.31, face + inn * 0.045, (G['pier']['base'] + top) / 2), AXES), (0.15, 0.03, top - G['pier']['base']), 'painted', 0.95, 0.006)
        heap.box((from_axis(s * 0.53, face + inn * 0.09, top - 0.06), AXES), (0.58, 0.16, 0.05), 'painted', 1.1, 0.008)           # its head tied to the girder beside it
        rivets(heap, from_axis(s * 0.335, face + inn * 0.06, 0.2), from_axis(s * 0.335, face + inn * 0.06, G['pier']['top'] - 0.3), NORTH * inn, 0.42, 0.024)
        for z, long in ((6.1, 0.9), (4.0, 0.6), (2.3, 0.8)):                         # rust run down the stone from a bolt
            heap.face([from_axis(s * u, face + inn * 0.042, h) for u, h in ((0.385, z), (0.47, z), (0.445, z - long * 0.6), (0.42, z - long))], NORTH * inn, 'rust', 1.0)


def draw_leaf(heap, raised):
    """The leaf: planks one over the other from side to side, which a swell cannot pass, in a frame of iron with three beams across them on both faces, and posts between the beams on the harbour's side.
    A strip of rubber seals its foot. Up to the line of the tide the wood is dark with an uneven edge; rust runs from the feet of the posts, and the rest of the wood is clean."""
    q, k, rng = gate.leaf(raised), W['leaf'], seeded('the leaf of the sea gate')
    y0, y1, z0, z1 = q.y0, q.y1, q.z0, q.z1
    mid, long, t = (y0 + y1) / 2, y1 - y0, k['planks']['t'] / 2
    n = round((z1 - z0 - k['seal']) / k['planks']['high'])
    lines = np.linspace(z0 + k['seal'], z1 - 0.05, n + 1)
    tones = (0.95, 0.75, 1.0, 0.85, 0.7, 0.95, 0.8)                                 # far apart: boards of one pale tone read as lit panes at night
    for i, (low, high) in enumerate(zip(lines, lines[1:])):
        heap.box((from_axis(0, mid, (low + high) / 2), AXES), (2 * t, long - 0.2, high - low - 0.012), 'baulk', tones[i % len(tones)], 0.018)
    heap.box((from_axis(0, mid, (z0 + z1) / 2), AXES), (2 * t - 0.05, long - 0.2, z1 - z0 - 0.1), 'baulk', 0.6)         # what is seen through the joints
    heap.box((from_axis(0, mid, z0 + 0.5 * k['seal']), AXES), (0.24, long - 0.06, k['seal'] + 0.03), 'rubber', 1.0, 0.02)
    tide, stray = k['tide']
    ys = np.linspace(y0 + 0.1, y1 - 0.1, 40)
    edge = z0 + tide + np.convolve(rng.uniform(-stray, stray, len(ys) + 4), np.ones(5) / 5 * 1.6, 'valid')
    for f in (-1, 1):                                                                # the wood that the tide wets
        for a, b, za, zb in zip(ys, ys[1:], edge, edge[1:]):
            heap.face([from_axis(f * (t + 0.004), y, z) for y, z in ((a, z0 + k['seal']), (b, z0 + k['seal']), (b, zb), (a, za))], EAST * f, 'baulk_wet', 1.0)
    for y, s in ((y0, 1.0), (y1, -1.0)):                                             # the stiles, which run in the guides
        heap.box((from_axis(0, y + s * 0.10, (z0 + z1) / 2), AXES), (0.24, 0.2, z1 - z0), 'painted', 1.0, 0.012)
    for f in (-1, 1):
        for h in k['beams']:
            z = z0 + h
            heap.box((from_axis(f * (t + 0.04), mid, z), AXES), (0.08, long - 0.36, k['beam']), 'painted', 1.0, 0.012)
            heap.box((from_axis(f * (t + 0.07), mid, z + k['beam'] / 2 - 0.02), AXES), (0.14, long - 0.36, 0.04), 'painted', 1.1, 0.008)
            rivets(heap, from_axis(f * (t + 0.08), y0 + 0.3, z - 0.03), from_axis(f * (t + 0.08), y1 - 0.3, z - 0.03), EAST * f, 0.4, 0.022)
    for share in k['posts']:
        y = y0 + share * long
        for low, high in zip(k['beams'], k['beams'][1:]):
            a, b = z0 + low + k['beam'] / 2, z0 + high - k['beam'] / 2
            heap.box((from_axis(t + 0.03, y, (a + b) / 2), AXES), (0.06, 0.16, b - a), 'painted', 1.05, 0.012)
        for h, down in ((k['beams'][1], 0.34), (k['beams'][2], 0.5)):                # rust from under a beam beside its post
            z = z0 + h - k['beam'] / 2
            heap.face([from_axis(t + 0.006, y + dy, z - dz) for dy, dz in ((0.10, 0.0), (0.18, 0.0), (0.16, down * 0.6), (0.13, down))], EAST, 'rust', 0.9)
    x, r = W['wheel']['lift'].values()
    for y, inn in ends():                                                            # the bracket that the chain holds, on the harbour's side of the leaf, so the wheel turns clear of it
        c, z = gate.axle_y(y, inn) + inn * (r + 0.02), z0 + k['held']
        heap.box((from_axis(t + 0.02, c, z), AXES), (0.04, 0.5, 0.36), 'painted', 1.1, 0.01)
        for dy in (-0.09, 0.09):
            flat_bar(heap, from_axis(0.09, c + dy, z - 0.06), from_axis(x + 0.06, c + dy, z + 0.1), NORTH, 0.2, 0.03, 1.2, 'painted')
        bar(heap, from_axis(x, c - 0.14, z + 0.08), from_axis(x, c + 0.14, z + 0.08), 0.03, 'iron', 1.1, 8)
        torus(heap, from_axis(x, c, z + 0.18), EAST, UP, 0.08, 0.024, 'iron', 1.1, 12, 6)


# ---------------------------------------------------------------------------------------------------- what lifts it
def hoist(heap, y, inn, raised):
    """The two wheels of a pier on their axle, turned as far as the leaf is `raised`, the chain up from the leaf and the chain down to the counterweight."""
    k, c, xw = W['wheel'], gate.axle_y(y, inn), gate.weight_x() - X
    (x, r), z, small = k['lift'].values(), k['z'], k['weight']
    bar(heap, from_axis(x - 0.16, c, z), from_axis(xw + 0.16, c, z), 0.055, 'iron', 1.2, 10)
    turned = 0.25 + inn * gate.axle_turn(raised)
    pulley(heap, from_axis(x, c, z), r, turned)
    pulley(heap, from_axis(xw, c, z), small, turned)
    arc = lambda x, r, a, b: [from_axis(x, c + inn * (r + 0.02) * math.cos(v), z + (r + 0.02) * math.sin(v)) for v in np.linspace(a, b, 14)]
    links(heap, [from_axis(x, c + inn * (r + 0.02), gate.leaf(raised).z0 + W['leaf']['held'] + 0.26), *arc(x, r, 0.0, 0.85 * np.pi)])
    links(heap, [*arc(xw, small, 0.15 * np.pi, np.pi), from_axis(xw, c - inn * (small + 0.02), gate.weights(raised)[0].z1 + 0.14)])


def counterweight(heap, b):
    """A counterweight: cast slabs on two rods."""
    x, y, hx, hy = (b.x0 + b.x1) / 2 - X, (b.y0 + b.y1) / 2, (b.x1 - b.x0) / 2, (b.y1 - b.y0) / 2
    n = 5
    t = (b.z1 - b.z0) / n
    for k in range(n):
        heap.box((from_axis(x, y, b.z0 + (k + 0.5) * t), AXES), (2 * hx - 0.03 * (k % 2), 2 * hy - 0.03 * (k % 2), t - 0.012), 'iron', 1.25 if k % 2 else 1.4, 0.03)
    torus(heap, from_axis(x, y, b.z1 + 0.07), EAST, UP, 0.07, 0.022, 'iron', 1.1, 12, 6)
    for s in (-1, 1):
        bar(heap, from_axis(x, y + s * (hy - 0.12), b.z0 - 0.05), from_axis(x, y + s * (hy - 0.12), b.z1 + 0.07), 0.03, 'iron', 1.0, 6)


def weight_rails(heap, b):
    """The two rails on the pier between which a counterweight, a body of solids/gate.py, runs."""
    y, hy = (b.y0 + b.y1) / 2, (b.y1 - b.y0) / 2
    for s in (-1, 1):
        rail = from_axis(H + 0.12, y + s * (hy + 0.09), 0)
        z0, z1 = W['weight_rail']
        heap.box((rail + UP * (z0 + z1) / 2, AXES), (0.06, 0.05, z1 - z0), 'iron', 1.0, 0.006)
        heap.box((rail + UP * (z0 + 0.03) - EAST * 0.04, AXES), (0.2, 0.18, 0.06), 'iron', 1.15, 0.012)             # its shoe on the ledge of the pier's foot
        for z in np.linspace(z0 + 0.35, z1 - 0.2, 5):
            heap.box((rail + UP * z - EAST * 0.05, AXES), (0.08, 0.16, 0.12), 'iron', 1.1, 0.01)


def rungs(heap, y, inn):
    """Iron rungs up the landward side of the quay's pier to its cap."""
    face, x = y - inn * H, W['rungs']['x']
    for z in np.arange(W['rungs']['z'], G['pier']['top'] - 0.35, 0.33):
        for s in (-1, 1):
            bar(heap, from_axis(x + s * 0.2, face, z), from_axis(x + s * 0.2, face - inn * 0.17, z), 0.014, 'iron', 1.0, 5)
        bar(heap, from_axis(x - 0.2, face - inn * 0.17, z), from_axis(x + 0.2, face - inn * 0.17, z), 0.014, 'iron', 1.1, 5)


def shafts(out):
    """The middles of the winch's two shafts: the drum's, and over it the crank's. `out`: the way from the quay's pier to the land."""
    k = W['winch']
    c = from_axis(k['x'], spec.GATE_Y[1] + out * (H + k['out']), k['z'])
    return c, c + np.array([0, out * 0.10, 0.47])


def crank(heap, raised):
    """The crank on the shaft of the small wheel, turned as far as the leaf is `raised`: the rope runs from the axle's drum to the winch's, whose wheel the small one turns (W winch gears)."""
    k, out = W['winch'], -ends()[1][1]
    pin = shafts(out)[1] + EAST * 0.56
    v = k['rest'] + gate.axle_turn(raised) * k['drums'] * k['gears'][0] / k['gears'][1]
    arm = pin + NORTH * out * 0.36 * math.cos(v) + UP * 0.36 * math.sin(v)
    heap.box((pin, AXES), (0.06, 0.1, 0.1), 'iron', 1.2, 0.015)
    flat_bar(heap, pin, arm, EAST, 0.055, 0.03, 1.2)
    bar(heap, arm, arm + EAST * 0.27, 0.028, 'deck', 1.1, 8)


def gate_winch(heap, y, inn):
    """The winch at the foot of the quay's pier, on its landward side: two cheeks of iron bolted to the stone, between them the drum with its wheel, over it the shaft of the small wheel, whose crank is `crank`'s. Its
    rope runs up the pier, over the edge of the cap to the axle, and from there to the axle of the mole's pier, so both sides of the leaf rise as one."""
    k, z = W['winch'], W['wheel']['z']
    out = -inn
    face = y + out * H
    c, pin = shafts(out)
    for s in (-1, 1):
        x = k['x'] + s * 0.34
        wall = lambda h: from_axis(x, face + out * 0.05, k['z'] + h)
        heap.box((wall(0.27), AXES), (0.2, 0.06, 1.1), 'painted', 1.0, 0.012)                    # the plate on the stone
        for h in (-0.2, 0.2, 0.74):
            for dx in (-0.065, 0.065):
                rivet(heap, wall(h) + (dx, out * 0.03, 0), NORTH * out, 0.024)
        for a, b in ((wall(0.0), c + (s * 0.34, out * 0.07, 0)), (wall(-0.68) + (0, out * W['stone']['foot_out'], 0), c + (s * 0.34, out * 0.04, -0.02)), (wall(0.52), pin + (s * 0.34, out * 0.06, 0.02)), (c + (s * 0.34, 0, 0), pin + (s * 0.34, 0, 0))):
            heap.beam(a, b, (0.06, 0.09), 'painted', 1.05, 0.012)
        heap.box((wall(-0.68) + (0, out * (W['stone']['foot_out'] - 0.01), 0), AXES), (0.18, 0.05, 0.24), 'painted', 1.05, 0.012)      # and the shoe of the strut
        for q in (c, pin):                                                                       # the bearings
            heap.box((q + (s * 0.34, 0, 0), AXES), (0.1, 0.15, 0.15), 'iron', 1.25, 0.02)
    bar(heap, c - EAST * 0.42, c + EAST * 0.42, 0.03, 'iron', 1.1, 8)
    bar(heap, c - EAST * 0.26, c + EAST * 0.16, 0.11, 'rope', 0.9, 14)
    for d in np.arange(-0.24, 0.16, 0.052):                                                      # the turns of the rope on the drum
        torus(heap, c + EAST * d, (1.0, 0.02, 0), UP, 0.12, 0.026, 'rope', 0.92 + 0.1 * (d > 0), 14, 5)
    wheel(heap, c + EAST * 0.22, EAST, 0.36, k['gears'][0], None)
    wheel(heap, pin + EAST * 0.22, EAST, 0.08, k['gears'][1], None)
    bar(heap, pin - EAST * 0.4, pin + EAST * 0.56, 0.026, 'iron', 1.1, 8)
    lip, top, x = face + out * (G['cap']['over'] + 0.05), G['pier']['top'] + G['cap']['t'], k['line']
    near, far = (gate.axle_y(*e) for e in reversed(ends()))
    for d, up in ((-0.07, -0.14), (0.07, 0.14)):
        over = from_axis(x + d, lip, top + 0.19)
        bar(heap, c + (x - k['x'] + d - 0.18, out * 0.13 * np.sign(d), 0), over, 0.018, 'rope', 0.95, 5)
        bar(heap, over, from_axis(x + d, near, z + up), 0.018, 'rope', 0.95, 5)
        bar(heap, from_axis(x + d, near, z + up), from_axis(x + d, far, z + up), 0.016, 'rope', 0.95, 5)      # and across to the other axle
    for c in (near, far):
        lathe(heap, from_axis(x, c, z), EAST, [(0.0, -0.14), (0.2, -0.14), (0.2, -0.11), (0.13, -0.09), (0.13, 0.09), (0.2, 0.11), (0.2, 0.14), (0.0, 0.14)], 'iron', 1.2, 14)
    bar(heap, from_axis(x - 0.2, lip, top + 0.1), from_axis(x + 0.2, lip, top + 0.1), 0.075, 'iron', 1.2, 12)
    for s in (-1, 1):
        heap.box((from_axis(x + s * 0.22, lip - out * 0.1, top + 0.07), AXES), (0.04, 0.3, 0.16), 'iron', 1.05, 0.01)


def harbour_light(heap, p):
    """The iron of a harbour light on its post (its glass is lights')."""
    k = W['light']
    bar(heap, p, p + UP * 0.12, 0.16, 'iron', 1.2, 10)
    bar(heap, p + UP * 0.12, p + UP * k['post'], 0.05, 'iron', 1.1, 8)
    lathe(heap, p + UP * k['post'], UP, [(0.0, 0.0), (0.19, 0.0), (0.19, 0.05), (0.0, 0.05)], 'iron', 1.1, 12)
    lathe(heap, p + UP * (k['post'] + 0.05 + k['glass']), UP, [(0.0, 0.0), (0.22, 0.0), (0.22, 0.04), (0.06, 0.2), (0.05, 0.28), (0.0, 0.3)], 'iron', 1.1, 12)
    for v in np.arange(4) * np.pi / 2 + 0.4:
        o = np.array([math.cos(v), math.sin(v), 0]) * 0.165
        bar(heap, p + o + UP * (k['post'] + 0.05), p + o + UP * (k['post'] + 0.05 + k['glass']), 0.012, 'iron', 1.0, 4)


def light_spots():
    """The foot of the post of each harbour light, on the cap of its pier."""
    x, off = W['light']['at']
    return [from_axis(x, y - inn * off, G['pier']['top'] + G['cap']['t']) for y, inn in ends()]


def light_glass(mesh):
    """The glass of the two lights, in the warm accent of all that shines."""
    k = W['light']
    with mesh.part('lit', False):
        for x, y, z in light_spots():
            mesh.cyl((x, y), 0.14, 0.14, z + k['post'] + 0.05, z + k['post'] + 0.05 + k['glass'], (1.0, 0.8, 0.45), n=10, e=1.0)


def signal_spots():
    """The foot of the glass of each lamp of the harbour's signal, the lowest first."""
    k, (y, inn) = W['signal'], ends()[1]
    x, off = k['at']
    return [from_axis(x, y - inn * off, G['pier']['top'] + G['cap']['t'] + k['low'] + i * k['step']) for i in range(3)]


def signal_mast(heap):
    """The iron of the harbour's signal on the quay's pier: a post with two stays and, one over the other, three lamps under their hoods (their glass is signal_glass's)."""
    k, spots = W['signal'], signal_spots()
    foot = np.array([*spots[0][:2], G['pier']['top'] + G['cap']['t']])
    back = foot - EAST * (k['r'] + 0.07)                                             # the post stands behind the lamps, so their glass is whole from the harbour
    head = spots[-1][2] + k['glass'] + 0.2
    heap.box((back + UP * 0.03, AXES), (0.34, 0.34, 0.06), 'iron', 1.1, 0.012)
    bar(heap, back, np.array([*back[:2], head]), 0.045, 'iron', 1.1, 8)
    for s in (-1, 1):
        bar(heap, back + UP * 0.05 + NORTH * s * 0.32, back + UP * 1.3, 0.02, 'iron', 1.05, 6)
    for p in spots:
        lathe(heap, p - UP * 0.05, UP, [(0.0, 0.0), (k['r'] + 0.03, 0.0), (k['r'] + 0.03, 0.05), (0.0, 0.05)], 'iron', 1.1, 12)
        lathe(heap, p + UP * k['glass'], UP, [(0.0, 0.0), (k['r'] + 0.07, 0.0), (k['r'] + 0.07, 0.03), (0.07, 0.15), (0.0, 0.17)], 'iron', 1.1, 12)
        for h in (-0.03, k['glass'] + 0.03):
            bar(heap, p + UP * h, np.array([*back[:2], p[2] + h]), 0.022, 'iron', 1.0, 6)


def signal_glass(mesh, lens):
    """The glass of the three lamps: the bright band of the `lens`, or the rims over and under it, a little narrower. Its colour and whether it shines are the material's (town/__init__.py of_the_night)."""
    k = W['signal']
    a, b, r = k['glass'] * (1 - k['core']) / 2, k['glass'] * (1 + k['core']) / 2, k['r']
    for x, y, z in signal_spots():
        for low, high, r0, r1 in ([(a, b, r, r)] if lens else [(0.0, a, 0.82 * r, r), (b, k['glass'], r, 0.82 * r)]):
            mesh.cyl((x, y), r0, r1, z + low, z + high, k['red'][lens], n=12)


# ---------------------------------------------------------------------------------------------------- the painted iron on the caps
def legs(heap, y, inn):
    """The iron legs that carry the axle on a pier's cap: two frames between the wheels, their foot plates bolted to the stone."""
    c, z, top = gate.axle_y(y, inn), W['wheel']['z'], G['pier']['top'] + G['cap']['t']
    feet = (y + inn * 1.24, y - inn * 0.55)
    for x in W['frames']:
        for foot in feet:
            flat_bar(heap, from_axis(x, foot, top + 0.04), from_axis(x, c, z), EAST, 0.15, 0.08, 1.05, 'painted')
            heap.box((from_axis(x, foot, top + 0.025), AXES), (0.26, 0.34, 0.05), 'painted', 1.1, 0.012)
            for dx in (-0.09, 0.09):
                for dy in (-0.12, 0.12):
                    rivet(heap, from_axis(x + dx, foot + dy, top + 0.05), UP, 0.024)
        up = 0.45
        flat_bar(heap, *(from_axis(x, foot + (c - foot) * up, top + (z - top) * up) for foot in feet), EAST, 0.11, 0.06, 1.1, 'painted')
        heap.box((from_axis(x, c, z), AXES), (0.13, 0.30, 0.26), 'painted', 1.25, 0.03)


def bow_girders(heap):
    """The two girders from cap to cap, one on each side of the leaf's way up, so no tie crosses it: a web of plate that bows upward, stiffened and riveted, between two flanges; on the sea side a walk of
    planks with a rail."""
    top, k = G['pier']['top'] + G['cap']['t'], W['girder']
    y0, y1 = spec.GATE_Y[0] + 0.6, spec.GATE_Y[1] - 0.6
    ys = np.linspace(y0, y1, 4 * k['panels'] + 1)
    low = top + 0.06
    crown = lambda y: low + k['end'] + (k['mid'] - k['end']) * (1 - ((y - (y0 + y1) / 2) / ((y1 - y0) / 2)) ** 2)
    for x in (-k['x'], k['x']):
        for f in (-1, 1):
            heap.sheet([[from_axis(x + f * 0.012, y, z(y)) for y in ys] for z in (lambda y: low, crown)], [[EAST * f] * len(ys)] * 2, 'painted', 0.92)
            rivets(heap, from_axis(x + f * 0.012, y0, low + 0.09), from_axis(x + f * 0.012, y1, low + 0.09), EAST * f, 0.17, 0.016)
            for y in np.arange(y0 + 0.08, y1, 0.17):
                rivet(heap, from_axis(x + f * 0.012, y, crown(y) - 0.09), EAST * f, 0.016)
        heap.box((from_axis(x, (y0 + y1) / 2, low), AXES), (0.24, y1 - y0, 0.04), 'painted', 1.1, 0.008)
        for a, b in zip(ys, ys[1:]):
            flat_bar(heap, from_axis(x, a, crown(a)), from_axis(x, b, crown(b)), UP, 0.24, 0.04, 1.2, 'painted')
        for y in ys[::4]:
            heap.box((from_axis(x, y, (low + crown(y)) / 2), AXES), (0.2, 0.05, crown(y) - low - 0.03), 'painted', 1.05, 0.006)
            for f in (-1, 1):                                                        # rust that runs down from the foot of a stiffener
                heap.face([from_axis(x + f * 0.013, y + dy, low + dz) for dy, dz in ((0.03, 0.03), (0.13, 0.03), (0.10, 0.14), (0.03, 0.24))], EAST * f, 'rust', 0.8)
        for y in (y0 + 0.3, y1 - 0.3):                                               # the shoes on the stone
            heap.box((from_axis(x, y, top + 0.02), AXES), (0.4, 0.5, 0.05), 'painted', 1.0, 0.012)
    walk = -k['x'] - 0.12 - k['walk']                                                # on the sea side: the small wheels stand on the other
    rng = seeded('the walk over the sea gate')
    y = y0
    while y < y1 - 0.1:
        d = rng.uniform(0.18, 0.25)
        heap.box((from_axis(walk + k['walk'] / 2 + rng.uniform(-0.02, 0.02), y + d / 2, low + 0.10), AXES), (k['walk'], d - 0.015, 0.045), 'deck', float(rng.choice((0.8, 0.9, 1.0))), 0.006)
        y += d
    for y in ys[::4]:
        flat_bar(heap, from_axis(-k['x'], y, low - 0.02), from_axis(walk, y, low + 0.04), UP, 0.07, 0.05, 1.0, 'painted')
        bar(heap, from_axis(walk + 0.03, y, low + 0.05), from_axis(walk + 0.03, y, low + 1.05), 0.022, 'painted', 1.0, 6)
    bar(heap, from_axis(walk + 0.03, y0, low + 1.05), from_axis(walk + 0.03, y1, low + 1.05), 0.02, 'painted', 1.1, 6)


# ---------------------------------------------------------------------------------------------------- between the pier and the quay
def wing_stones(heap, rng):
    """The stones that close the hole between the quay's pier and the end of the quay, and the rail before the winch."""
    k = W['wing']
    top = spec.QUAY_Z + spec.QUAY_STONE['lip']
    for x0, x1, y0, y1 in gate.wing_floor():
        rows = np.linspace(y0, y1, 1 + max(1, round((y1 - y0) / 0.8)))
        for r0, r1 in zip(rows, rows[1:]):
            cuts = x0 + along_row(x1 - x0, (0.8, 1.2), rng)
            for a, b in zip(cuts, cuts[1:]):
                heap.box((((a + b) / 2, (r0 + r1) / 2, top - 0.13), AXES), (b - a - 0.012, r1 - r0 - 0.012, 0.26), 'quay_edge', float(rng.choice(TONES)), 0.03)
    x0, x1, y0, y1 = gate.wing_floor()[0]
    levels = courses(spec.QUAY_STONE['foot'], top - 0.26, spec.QUAYSIDE['face']['course'], rng)
    block_face(heap, lambda s: (np.array([s, y0 + 0.06]), np.array([0, -1.0])), x0, x1, levels, spec.QUAY_STONE['weed'], TONES, rng, (0.6, 1.0), (0.012, 0.04))
    heap.face([(x0, y0 + 0.064, spec.QUAY_STONE['foot']), (x1, y0 + 0.064, spec.QUAY_STONE['foot']), (x1, y0 + 0.064, top - 0.2), (x0, y0 + 0.064, top - 0.2)], (0, -1.0, 0), 'quay_face_b', 0.72)
    weed_fringe(heap, lambda s: (np.array([s, y0 + 0.02]), EAST[:2], np.array([0, -1.0])), x0, x1, rng)
    for (ax, ay), (bx, by) in gate.rail_lines():
        a, b = np.array([ax, ay, spec.QUAY_Z]), np.array([bx, by, spec.QUAY_Z])
        n = max(1, round(np.linalg.norm(b - a) / 1.15))
        for i in range(n + 1):
            p = a + (b - a) * i / n
            bar(heap, p - UP * 0.2, p + UP * k['rail'], 0.03, 'iron', 1.1, 7)
            rivet(heap, p + UP * k['rail'], UP, 0.05)
        for z in (0.5, k['rail'] - 0.06):
            bar(heap, a + UP * z, b + UP * z, 0.02, 'iron', 1.05, 6)


def drawn_of(heap):
    """What a heap holds as triangles, normals, shades of the corners, family and tone of each, as quayside.quayside_of."""
    tris, normals, dims, family, tone = heap.arrays()
    return tris, normals, shade.own_shade(tris, normals, W['shade']) * dims, family, tone


def seagate_of():
    """What of the gate stands still, as drawn_of gives it."""
    heap, rng = Heap(), seeded('the sea gate')
    for (y, inn), weight in zip(ends(), gate.weights(0.0)):
        gate_pier(heap, y, inn, rng)
        guide(heap, y, inn, W['guide_top'])
        legs(heap, y, inn)
        weight_rails(heap, weight)
    for p in light_spots():
        harbour_light(heap, p)
    signal_mast(heap)
    bow_girders(heap)
    y, inn = ends()[1]
    staff(heap, y, inn)
    rungs(heap, y, inn)
    gate_winch(heap, y, inn)
    wing_stones(heap, rng)
    return drawn_of(heap)


def moving_of(raised):
    """What of the gate moves, as drawn_of gives it, with the leaf `raised` over its sill: the leaf, the wheels on their axles, the chains, the counterweights and the crank."""
    heap = Heap()
    draw_leaf(heap, raised)
    for (y, inn), weight in zip(ends(), gate.weights(raised)):
        hoist(heap, y, inn, raised)
        counterweight(heap, weight)
    crank(heap, raised)
    return drawn_of(heap)
