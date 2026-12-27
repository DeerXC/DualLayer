"""features.py - the features of a VRoid face moved one by one, after kin.py has mixed it (docs/DESIGN.md 6.7).

The moves are one smooth way of the space round the face, so skin, lashes, eyes and teeth go together and nothing tears. The offsets of
the expressions are taken through the same way: a blink still shuts an eye that was made larger. Toward the seam with the body the way
fades to nothing. Lengths are shares of the face's height, angles degrees; 1 (or 0 for a shift) leaves a feature as it is.
"""
import dataclasses

import numpy as np

import dress
import kin

FADE = 0.03                         # metres from the seam with the body in which the way fades in
SEAM = 0.0005                       # metres: a point of the body this near to the face is on the seam


@dataclasses.dataclass
class Face:
    """[face] of a look."""
    eye: tuple = (1.0, 1.0)         # width and height
    eye_up: float = 0.0
    gap: float = 0.0                # each eye away from the nose
    tilt: float = 0.0               # above 0: the outer corner up
    iris: float = 1.0
    brow: tuple = (1.0, 1.0)        # length and thickness
    brow_up: float = 0.0
    brow_tilt: float = 0.0          # above 0: the outer end up
    brow_bend: float = 1.0          # of its arch; 0: straight
    nose: float = 1.0
    nose_up: float = 0.0
    mouth: float = 1.0
    mouth_up: float = 0.0
    jaw: float = 0.0                # above 0: wider
    chin: float = 0.0               # above 0: lower, a longer face
    chin_wide: float = 0.0
    cheek: float = 0.0              # above 0: fuller


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def nearest(points, others):
    return np.sqrt(((points[:, None] - others[None]) ** 2).sum(2)).min(1)


def middle(points):
    return (points.max(0) + points.min(0)) / 2


class Way:
    """Where each point near the face goes."""

    def __init__(self, cooked, face):
        def of(name):
            return cooked["positions"][kin.points(cooked, name)].astype(float)
        self.face, skin, white, mouth = face, of("Face_00_SKIN"), of("EyeWhite"), of("FaceMouth")
        self.high, self.wide = np.ptp(skin[:, 1]), skin[:, 0].max()
        self.eyes = [(side, middle(white[white[:, 0] * side > 0])) for side in (-1, 1)]
        self.half = np.ptp(white[white[:, 0] > 0], axis=0) / 2
        self.eye_y = self.eyes[0][1][1]
        self.mouth_y = np.median(mouth[mouth[:, 2] > np.percentile(mouth[:, 2], 80)][:, 1])
        between = skin[(skin[:, 1] < self.eye_y) & (skin[:, 1] > self.mouth_y)]
        self.tip = between[between[:, 2].argmax()]                  # of the nose
        self.chin_y = skin[(np.abs(skin[:, 0]) < 0.01) & (skin[:, 2] > 0.3 * skin[:, 2].max())][:, 1].min()
        body = cooked["positions"][np.unique(dress.of_material(cooked, "Body_00_SKIN"))].astype(float)
        self.seam = skin[nearest(skin, body[body[:, 1] > skin[:, 1].min() - 0.01]) < SEAM]

    def __call__(self, p):
        f, high, q = self.face, self.high, p.copy()
        x, y, z = p.T
        ahead = smooth((z + 0.03) / 0.06)                           # 0 at the back of the head
        down = smooth((self.eye_y - 0.10 * high - y) / (self.eye_y - 0.10 * high - self.chin_y))     # 0 under the eyes, 1 at the chin
        q[:, 0] += x * (f.jaw * down * (1 - 0.35 * down) * 1.5 + f.chin_wide * down ** 4)
        q[:, 1] -= f.chin * high * down
        level = np.exp(-((y - (self.eye_y + self.mouth_y) / 2) / (0.13 * high)) ** 2)
        q[:, 0] += x * f.cheek * level * smooth(np.abs(x) / (0.7 * self.wide))
        near = np.exp(-((x / (0.085 * high)) ** 2 + ((y - self.tip[1]) / (0.10 * high)) ** 2)) * ahead
        q[:, 0] += x * (f.nose - 1) * near
        q[:, 1] += f.nose_up * high * near
        q[:, 2] += (f.nose - 1) * 0.05 * high * near * smooth((z - self.tip[2] + 0.03) / 0.03)
        near = np.exp(-((x / (0.24 * high)) ** 4 + ((y - self.mouth_y) / (0.09 * high)) ** 2)) * ahead
        q[:, 0] += x * (f.mouth - 1) * near
        q[:, 1] += f.mouth_up * high * near
        for side, at in self.eyes:
            dx, dy = x - at[0], y - at[1]
            off = np.sqrt((dx / self.half[0]) ** 2 + (dy / self.half[1]) ** 2)
            near = (1 - smooth((off - 1.15) / 1.1)) * ahead * (x * side > -0.002)
            turn = np.radians(f.tilt) * side
            q[:, 0] += near * (dx * (f.eye[0] - 1) - turn * dy + side * f.gap * high)
            q[:, 1] += near * (dy * (f.eye[1] - 1) + turn * dx + f.eye_up * high)
        return q


def on_face(cooked, *names):
    """The vertices of the materials whose name holds one of `names`, a run for each part."""
    runs = []
    for p in cooked["parts"]:
        if any(n in cooked["materials"][p["material"]]["name"] for n in names):
            runs.append(np.unique(cooked["indices"][p["first"]:p["first"] + p["count"]]))
    return runs


def shape(cooked, face):
    """Moves the features of `cooked` as `face` (a Face) says."""
    way, places = Way(cooked, face), cooked["positions"]
    own = np.unique(np.concatenate(on_face(cooked, "_FACE", "_EYE", "Face_00_SKIN")))
    row = np.full(len(places), -1)
    row[own] = np.arange(len(own))
    here = places[own].astype(float)
    fade = smooth(nearest(here, way.seam) / FADE) if len(way.seam) else np.ones(len(own))
    done = here + (way(here) - here) * fade[:, None]
    for v in on_face(cooked, "EyeIris", "EyeHighlight"):            # each about its own middle
        for side in (-1, 1):
            k = row[v[places[v, 0] * side > 0]]
            at = middle(done[k])
            done[k, :2] = at[:2] + (done[k, :2] - at[:2]) * face.iris
    for v in on_face(cooked, "Brow"):
        for side in (-1, 1):
            shape_brow(done, row[v[places[v, 0] * side > 0]], side, face, way.high)
    for e in cooked["expressions"]:
        if e["moves"]:
            carry_expression(e, row, here, way, fade)
    places[own] = done


def shape_brow(done, k, side, face, high):
    """A brow is a band about a bent line: the line is bent, turned and lifted, the band made thicker about it."""
    at = middle(done[k])
    x = done[k, 0] - at[0]
    line = np.polyval(np.polyfit(x, done[k, 1], 2), x)
    level = line.mean()
    done[k, 1] = level + (line - level) * face.brow_bend + (done[k, 1] - line) * face.brow[1] + face.brow_up * high + np.tan(np.radians(face.brow_tilt)) * side * x
    done[k, 0] = at[0] + x * face.brow[0]


def carry_expression(e, row, here, way, fade):
    """The offset d of a point p becomes way(p + d) - way(p)."""
    v, d = np.array([m[0] for m in e["moves"]]), np.array([m[1] for m in e["moves"]], float)
    on = row[v] >= 0
    k = row[v[on]]
    end, start = here[k] + d[on], here[k]
    new = d.copy()
    new[on] = d[on] + ((way(end) - end) - (way(start) - start)) * fade[k, None]
    e["moves"] = [(int(i), [float(x) for x in m]) for i, m in zip(v, new)]
