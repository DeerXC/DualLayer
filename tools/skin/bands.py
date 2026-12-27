"""bands.py - small cloths that no template has, laid on a figure of person.py: a band wound round the head or the waist, a waist apron.

Each is a sheet that follows what lies under it: the reach of the body and its clothes is measured all round (or across the front), made
smooth, and the cloth lies a few millimetres outside it.
"""
import copy
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import cook
import dress
from painted import Features, flat, packed

AROUND = 72                         # points round a band
FONT = "C:/Windows/Fonts/YuGothB.ttc"        # the trade mark on an apron


def vertices(cooked, *cloths):
    return np.unique(np.concatenate([dress.of_material(cooked, c).reshape(-1) for c in cloths]))


def outward(place, normal, tri):
    """The triangles turned so that they face the way of their normals."""
    a, b, c = (place[tri[:, k]] for k in range(3))
    wrong = (np.cross(b - a, c - a) * normal[tri[:, 0]]).sum(1) < 0
    return np.where(wrong[:, None], tri[:, [0, 2, 1]], tri)


def grid(rows, columns):
    """The triangles of a sheet of `rows` x `columns` points."""
    a = (np.arange(columns - 1)[None] + columns * np.arange(rows - 1)[:, None]).ravel()
    return np.concatenate((np.stack((a, a + 1, a + columns + 1), 1), np.stack((a, a + columns + 1, a + columns), 1)))


def add_cloth(cooked, images, name, picture, place, normal, uv, weights, tri):
    images.append(packed(np.dstack((picture, np.full(picture.shape[:2], 255.0)))))
    here = len(images) - 1
    m = copy.deepcopy(next(m for m in cooked["materials"] if "CLOTH" in m["name"]))
    m["toon"].update(shade_image=here, normal_image=-1, emissive_image=-1, emissive=[0.0] * 3, matcap_image=-1, matcap=[0.0] * 3,
                     outline_image=-1, mask_image=-1, shade=[0.5, 0.46, 0.56], shift=-0.1)
    m.update(name=name + "_CLOTH", image=here, factor=[1.0] * 4, alpha=cook.OPAQUE, double=True, body=False)
    cooked["materials"].append(m)
    dress.append(cooked, len(cooked["materials"]) - 1, place, normal, uv, weights, outward(place, normal, tri))


class Round:
    """How far things reach from an upright axis, by the angle, in a band of heights that may lean forward (`slope`)."""

    def __init__(self, low, high, slope, within):
        self.low, self.high, self.slope, self.within, self.depth = low, high, slope, within, 0.0
        self.turns = np.linspace(0, 2 * math.pi, AROUND + 1)

    def level(self, p):
        return p[:, 1] - self.slope * (p[:, 2] - self.depth)

    def polar(self, p):
        return np.arctan2(p[:, 0], p[:, 2] - self.depth), np.hypot(p[:, 0], p[:, 2] - self.depth)

    def inside(self, p):
        level = self.level(p)
        return (level > self.low - 0.01) & (level < self.high + 0.01) & (np.abs(p[:, 0]) < self.within)

    def reach(self, p, wide):
        """The farthest point within `wide` degrees of each angle; 0 where there is none."""
        angle, far = self.polar(p[self.inside(p)])
        return np.array([far[np.abs(np.angle(np.exp(1j * (angle - t)))) < math.radians(wide)].max(initial=0) for t in self.turns[:-1]])

    def at(self, angle, reach):
        return np.interp(angle % (2 * math.pi), self.turns, np.append(reach, reach[0]))


def band(cooked, images, name, on, colour, low=None, high=None, over_eyes=None, tall=None, tilt=0.0, within=0.3, clear=0.002, thick=0.004,
         stripe=None, folds=0.0, joint=None, off_skin=None, tuck=None):
    """A band wound round the cloths `on`, between the heights `low` and `high` (metres), or `tall` metres from `over_eyes` (a share of the
    face's height) up. `stripe`: [from, to, colour], shares of the band. `folds`: how dark its twisted folds are. `joint`: the one it goes with; without
    it, each point goes with what it lies on. `off_skin`: a head band, no farther from the skin than this, which holds down the hair.
    `tuck`: [cloth, metres], a shirt that goes in under the band and falls over it."""
    if over_eyes is not None:
        f = Features(cooked)
        low = f.eye[1] + over_eyes * f.high
        high = low + tall
    places = cooked["positions"].astype(float)
    under = vertices(cooked, *on)
    r = Round(low, high, math.tan(math.radians(tilt)), within)
    some = places[under]
    some = some[(some[:, 1] > low) & (some[:, 1] < high)][:, 2]
    r.depth = 0.5 * (np.percentile(some, 1) + np.percentile(some, 99))
    reach = r.reach(places[under], 9)
    if off_skin is not None:
        skin = r.reach(places[vertices(cooked, "Body_00_SKIN")], 14)
        most = skin + off_skin * (0.35 + 0.65 * np.abs(np.cos(r.turns[:-1])))
        reach = np.where(skin > 0, np.minimum(reach, most), reach)
    reach = np.where(reach > 0, reach, np.median(reach))
    reach = np.max([np.roll(reach, k) for k in (-1, 0, 1)], 0)
    for _ in range(4):
        reach = (np.roll(reach, 1) + 2 * reach + np.roll(reach, -1)) / 4
    if off_skin is not None:
        hold_down(cooked, r, reach)
    if tuck is not None:
        tuck_in(cooked, r, reach, *tuck)

    # across the band: its upper and lower edges are rounded and turn in toward the body
    across = [(0.03, -thick - 0.006), (0, 0), (0.06, 0.6 * thick), (0.5, thick), (0.94, 0.6 * thick), (1, 0), (0.97, -thick - 0.006)]
    place, uv = [], []
    for up, out in across:
        far = np.append(reach, reach[0]) + clear + out
        z = r.depth + far * np.cos(r.turns)
        place.append(np.stack((far * np.sin(r.turns), low + up * (high - low) + r.slope * (z - r.depth), z), 1))
        uv.append(np.stack((r.turns / (2 * math.pi), np.full(AROUND + 1, 1 - up)), 1))
    place, uv = np.concatenate(place), np.concatenate(uv)
    normal = (place - (0, 0, r.depth)) * (1, 0, 1)
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    weights = np.zeros((len(place), len(cooked["joints"])))
    if joint is not None:
        weights[:, dress.number(cooked)[joint]] = 1
    else:
        close = under[r.inside(places[under])]
        close = close[((place[:, None] - places[close][None]) ** 2).sum(2).argmin(1)]
        for k in range(4):
            np.add.at(weights, (np.arange(len(place)), cooked["joint_ids"][close, k]), cooked["weights"][close, k] / 255)
    add_cloth(cooked, images, name, band_picture(colour, stripe, folds), place, normal, uv, weights, grid(len(across), AROUND + 1))


def band_picture(colour, stripe, folds):
    picture = flat(64 * 512, colour).reshape(64, 512, 3)
    if stripe is not None:
        picture[int(64 * stripe[0]):int(64 * stripe[1])] = dress.rgb(stripe[2])
    turn, down = np.meshgrid(np.linspace(0, 2 * math.pi, 512), np.linspace(0, 1, 64))
    return picture * (1 - folds * np.clip(np.sin(9 * down + 2.2 * np.sin(3 * turn) + 7 * turn) * 3 - 1.6, 0, 1))[..., None]


def pull(cooked, k, r, share):
    """Brings the vertices `k` toward the axis of `r`: `share` of the way they are from it."""
    cooked["positions"][k, 0] *= share
    cooked["positions"][k, 2] = r.depth + (cooked["positions"][k, 2] - r.depth) * share


def hold_down(cooked, r, reach):
    """The locks that would come through the band go under it; a tail behind the head stays out."""
    k = vertices(cooked, "_HAIR")
    p = cooked["positions"][k].astype(float)
    level, (angle, far) = r.level(p), r.polar(p)
    limit = r.at(angle, reach) - 0.004
    near = np.clip(1 - np.maximum(np.maximum(r.low - level, level - r.high), 0) / 0.022, 0, 1)
    tail = (p[:, 2] < r.depth - 0.02) & (far > limit + 0.03)
    held = (far > limit) & (far < limit + 0.06) & ~tail
    pull(cooked, k, r, np.where(held, 1 - near * (1 - limit / np.maximum(far, 1e-6)), 1))


def tuck_in(cooked, r, reach, cloth, falls):
    k = vertices(cooked, cloth)
    p = cooked["positions"][k].astype(float)
    angle, far = r.polar(p)
    limit = r.at(angle, reach) - 0.002
    free = np.sqrt(np.clip((p[:, 1] - r.high + 0.012) / falls, 0, 1))
    held = (np.abs(p[:, 0]) < r.within + 0.05) & (far > limit)
    pull(cooked, k, r, np.where(held, limit + (far - limit) * free, far) / np.maximum(far, 1e-6))


def apron(cooked, images, low, high, half, colour, hem, crest=None):
    """A waist apron: a sheet 2 x `half` metres wide over the front of the hips and thighs, a band of the colour `hem` along its top, and a
    trade mark (one letter in a ring) dyed out of the cloth."""
    columns, rows = 25, 24
    body = cooked["positions"][vertices(cooked, "Bottoms", "Tops")].astype(float)
    body = body[np.abs(body[:, 0]) < 0.3]
    across, down = np.linspace(-1, 1, columns), np.linspace(high, low, rows)
    middle = np.median(body[(body[:, 1] > high - 0.05) & (body[:, 1] < high)][:, 2])
    front = np.zeros((rows, columns))
    for i, y in enumerate(down):
        near = body[np.abs(body[:, 1] - y) < 0.03]
        for j, x in enumerate(across * half):
            front[i, j] = near[np.abs(near[:, 0] - x) < 0.035][:, 2].max(initial=middle)
    front = np.maximum(front, front.max(1, keepdims=True) - 0.075 * np.abs(across) ** 2.5 - 0.008)      # it does not sink between the legs
    for i in range(1, rows):
        front[i] = np.maximum(front[i], front[i - 1] - 0.0015)      # and hangs straight from the belly
    for _ in range(3):
        front[:, 1:-1] = (front[:, :-2] + 2 * front[:, 1:-1] + front[:, 2:]) / 4
    front += 0.010 + 0.004 * np.sin(across * 9 + 0.6) * np.linspace(0, 1, rows)[:, None]
    place = np.stack((np.repeat((across * half)[None], rows, 0), np.repeat(down[:, None], columns, 1), front), 2).reshape(-1, 3)
    slope = np.gradient(front, across * half, axis=1)
    normal = np.stack((-slope, np.zeros_like(slope), np.ones_like(slope)), 2).reshape(-1, 3)
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    uv = np.stack(np.meshgrid((1 - across) / 2, np.linspace(0, 1, rows)), 2).reshape(-1, 2)      # read from in front: the wearer's left is at the right
    picture = flat(256 * 256, colour).reshape(256, 256, 3)
    picture[:int(256 * 0.075)] = dress.rgb(hem)
    if crest is not None:
        mark = crest_mask(crest, (high - low) / half)
        picture = picture * (1 - mark) + dress.rgb(hem) * mark
    add_cloth(cooked, images, "Apron", picture, place, normal, uv, apron_weights(cooked, place, low, high, half), grid(rows, columns))


def crest_mask(letter, tall):
    """A letter in a ring, round on an apron `tall` times as high as half its width."""
    ring = Image.new("L", (400, 400))
    draw = ImageDraw.Draw(ring)
    draw.ellipse((20, 20, 380, 380), outline=255, width=22)
    draw.text((200, 196), letter, font=ImageFont.truetype(FONT, 230), fill=255, anchor="mm")
    ring = ring.resize((int(62 * tall), 124), Image.LANCZOS)
    sheet = Image.new("L", (256, 256))
    sheet.paste(ring, (128 - ring.width // 2, 128 - ring.height // 2))
    return np.asarray(sheet)[..., None] / 255.0


def apron_weights(cooked, place, low, high, half):
    """With the hips at the top, more and more with the thighs below, each side with its own."""
    slot, weights = dress.number(cooked), np.zeros((len(place), len(cooked["joints"])))
    legs = 0.8 * np.clip((high - place[:, 1]) / (0.5 * (high - low)), 0, 1)
    left = np.sign(cook.bind_globals(cooked["joints"])[slot["leftUpperLeg"]][3][0])
    side = np.clip(place[:, 0] / half * 1.2, -1, 1) * left
    weights[:, slot["hips"]] = 1 - legs
    weights[:, slot["leftUpperLeg"]] = legs * (0.5 + 0.5 * side)
    weights[:, slot["rightUpperLeg"]] = legs * (0.5 - 0.5 * side)
    return weights
