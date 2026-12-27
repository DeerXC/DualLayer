"""cat.py - three cats (docs/DESIGN.md 6.5), each with a way to rest of its own: one sits, one is a loaf with its paws under it, one lies with its paws out.
Their masses, tails, faces and coats. UNITS: metres, the floor at y 0, +z where it looks.

How each rests is measured on photographs: the line of the back, the fold of the haunch, where the paws are. The shares are those of a kitten: the head as
wide as the body, the legs short. The face is that of a grown cat with larger eyes: almonds, a muzzle of two pads that stands out, a small chin. The eyes are
balls that turn in the head behind an opening in the skin; the lid is the skin that is missing there, and turns up from under the cheek: so a cat looks
aside, blinks and dozes."""
import numpy as np

from form import Skin, any_of, ball, bar, paint, tube

SIDES = (-1.0, 1.0)
EYE_BALL = .0268              # the radius of the ball of the eye
AROUND = 56                   # points along the edge of an eye's opening

# The faces by their shares. Measured on photographs, of the width of the head: an eye 0.17 to 0.19 wide, 1.5 of its widths between the two, the muzzle 0.43.
# skull: half its width, height and depth (seen from ahead a head without its ears is 1.0 to 1.15 times as wide as it is high; its top is
# an arch from ear to ear, and the forehead a dome over the bridge of the nose); eye: from the middle of the skull; out: degrees the opening
# faces to the side; wide, up, down: half the opening,
# and how far it reaches over and under its line; tilt: the outer corner over the inner one, a share of the width; point: over 1 its corners are drawn out;
# pupil: half its width and height; pads: the two of the whiskers; snout: metres the muzzle stands out; cheeks: how broad; ears: how far apart, high, broad;
# blaze: the white runs up the bridge of the nose
BROAD = dict(skull=(.0785, .0690, .0660), eye=(.0355, .0030, .0415), out=16, wide=.0195, up=.0142, down=.0126, tilt=.08, point=1.12, pupil=(.0086, .0126),
             pads=(.0186, .0160), snout=.006, cheeks=.94, ears=(1.12, .84, 1.10), blaze=False)
EVEN = dict(skull=(.0740, .0700, .0660), eye=(.0340, .0030, .0420), out=15, wide=.0205, up=.0150, down=.0125, tilt=.15, point=1.16, pupil=(.0092, .0132),
            pads=(.0160, .0132), snout=.008, cheeks=.88, ears=(1.0, 1.0, 1.0), blaze=True)
SLIM = dict(skull=(.0705, .0610, .0660), eye=(.0338, .0070, .0430), out=14, wide=.0208, up=.0140, down=.0112, tilt=.21, point=1.24, pupil=(.0080, .0124),
            pads=(.0170, .0136), snout=.008, cheeks=.83, ears=(1.0, 1.15, 1.0), blaze=False)
PUPIL, GLEAM, LINE, SLIT = "1c1b1e", "ffffff", "141317", "77727f"  # of the black one: the edge round its eyes, and the slit of the shut ones
MOUTH = "5b3a34"  # softer than the line round the eyes, so that these are seen first


def ways(rings):
    """The masses of a tail: four parts along the line, a joint each. It grows thinner to its end and stays on the ground."""
    thin = np.linspace(1.0, .74, len(rings))
    rings = [(x, y - w * (1 - k), z, w * k, h * k) for (x, y, z, w, h), k in zip(rings, thin)]
    cuts = (0, 4), (3, 6), (5, 8), (7, len(rings))
    return [("tail%d" % (k + 1), tube(rings[a:b], fine=4), .008, False) for k, (a, b) in enumerate(cuts)]


def sits():
    m = [("body", tube([(0, .078, -.112, .074, .078), (0, .122, -.104, .084, .084), (0, .162, -.080, .086, .086), (0, .194, -.040, .083, .082),
                        (0, .222, .008, .076, .073), (0, .252, .042, .065, .061), (0, .285, .062, .056, .052)]), 0.0, False),
         ("body", ball((0, .205, .070), (.062, .070, .060), pitch=-12), .040, False)]                                 # the breast
    for s in SIDES:
        leg, paw = ("leg", "paw") if s > 0 else ("body", "body")
        m += [("body", ball((s * .068, .078, -.076), (.050, .082, .100), pitch=16), .036, False),                     # the haunch: thigh and calf in one fold
              ("body", tube([(s * .080, .022, -.080, .020, .020), (s * .082, .018, -.020, .022, .0175), (s * .080, .018, .022, .0240, .0175)]), .014, False),
              (leg, tube([(s * .037, .185, .070, .028, .034), (s * .034, .145, .078, .0260, .0275), (s * .033, .108, .083, .0240, .0245)]), .020, False),
              (paw, tube([(s * .033, .108, .083, .0240, .0245), (s * .032, .068, .088, .0225, .0225), (s * .031, .026, .094, .0225, .0205)]), .006, False),
              (paw, ball((s * .031, .0180, .120), (.0270, .0180, .0310)), .012, False)]
    tail = [(0, .070, -.140, .026, .026), (0, .040, -.198, .0245, .0245), (.022, .0255, -.229, .024, .024), (.055, .0235, -.239, .0235, .0235),
            (.098, .023, -.222, .023, .023), (.135, .023, -.178, .023, .023), (.150, .023, -.132, .023, .023), (.153, .0225, -.092, .0225, .0225),
            (.150, .022, -.045, .022, .022), (.138, .021, -.002, .021, .021), (.118, .018, .026, .017, .017)]
    joints = dict(head=("body", (0, .262, .058)), leg=("body", (.036, .180, .068)), paw=("leg", (.033, .108, .083)), tail1=("body", (0, .050, -.170)), tail2=("tail1", (.055, .022, -.236)),
                  tail3=("tail2", (.135, .0215, -.176)), tail4=("tail3", (.152, .021, -.095)))
    white = [tube([(0, .300, .124, .025, .030), (0, .252, .124, .031, .036), (0, .214, .128, .035, .036), (0, .182, .124, .022, .028), (0, .158, .112, .005, .020)]),
             *[ball((s * .031, .0100, .1120), (.036, .038, .0480)) for s in SIDES], *[ball((s * .0800, .0100, .0300), (.032, .029, .0300)) for s in SIDES]]
    back = [bar(at, along, out, .017, 82) for at, along, out in (((0, .10, -.10), (0, 1, -.15), (0, .25, -1)), ((0, .135, -.09), (0, 1, .12), (0, .45, -1)),
                                                               ((0, .165, -.065), (0, 1, .5), (0, .7, -1)), ((0, .190, -.03), (0, .75, 1), (0, 1, -.75)),
                                                               ((0, .22, .015), (0, .8, 1), (0, 1, -.8)))]
    return (0, .342, .090), joints, m, tail, white, back


def loaf():
    m = [("body", tube([(0, .078, -.160, .076, .072), (0, .092, -.115, .094, .088), (0, .099, -.055, .100, .095), (0, .099, .000, .097, .093),
                        (0, .100, .050, .093, .092), (0, .132, .078, .074, .078), (0, .180, .088, .056, .050)]), 0.0, False)]
    for s in SIDES:
        m += [("body", ball((s * .068, .062, -.085), (.048, .060, .082)), .036, False),                               # the haunch
              ("body", ball((s * .038, .0190, .106), (.0290, .0190, .036), yaw=-s * 12), .012, False)]                    # a paw folded under the breast
    tail = [(0, .066, -.180, .026, .026), (.018, .036, -.222, .0245, .0245), (.050, .026, -.236, .024, .024), (.090, .0245, -.218, .0235, .0235),
            (.118, .024, -.178, .023, .023), (.130, .024, -.130, .023, .023), (.132, .0235, -.085, .023, .023), (.129, .023, -.040, .0225, .0225),
            (.122, .0225, .005, .022, .022), (.108, .0215, .048, .021, .021), (.086, .0185, .078, .0175, .0175)]
    joints = dict(head=("body", (0, .165, .082)), tail1=("body", (0, .050, -.200)), tail2=("tail1", (.090, .0245, -.218)),
                  tail3=("tail2", (.130, .024, -.130)), tail4=("tail3", (.129, .023, -.040)))
    return (0, .234, .114), joints, m, tail, [], []


def lies():
    m = [("body", tube([(0, .074, -.205, .068, .068), (0, .086, -.150, .084, .081), (0, .092, -.070, .084, .085), (0, .096, .010, .079, .083),
                        (0, .100, .062, .071, .075), (0, .128, .088, .061, .058), (0, .165, .100, .053, .048)]), 0.0, False)]
    for s in SIDES:
        leg = "leg" if s > 0 else "body"
        m += [("body", ball((s * .066, .062, -.130), (.046, .060, .088)), .036, False),                               # the haunch
              ("body", ball((s * .092, .0180, -.050), (.0230, .0180, .0400)), .014, False),
              (leg, tube([(s * .046, .034, .050, .030, .032), (s * .042, .025, .110, .0240, .0235), (s * .037, .021, .160, .0225, .0195)]), .020, False),
              (leg, ball((s * .035, .0185, .186), (.0270, .0185, .0310)), .012, False)]
    tail = [(0, .066, -.225, .026, .026), (.004, .038, -.275, .0245, .0245), (.020, .026, -.310, .024, .024), (.052, .0240, -.330, .0235, .0235),
            (.092, .0235, -.325, .023, .023), (.126, .0230, -.298, .0225, .0225), (.148, .0225, -.258, .0225, .0225), (.158, .0225, -.212, .022, .022),
            (.160, .0220, -.165, .0215, .0215), (.156, .0205, -.120, .0205, .0205), (.146, .0175, -.088, .0170, .0170)]
    joints = dict(head=("body", (0, .155, .092)), leg=("body", (.046, .036, .056)), tail1=("body", (0, .045, -.245)), tail2=("tail1", (.052, .024, -.330)),
                  tail3=("tail2", (.126, .023, -.298)), tail4=("tail3", (.158, .0225, -.212)))
    white = [tube([(0, .186, .160, .025, .030), (0, .138, .146, .032, .036), (0, .102, .136, .033, .034), (0, .070, .125, .008, .020)]),
             *[ball((s * .035, .0100, .1800), (.036, .036, .0440)) for s in SIDES], *[ball((s * .094, .0060, -.0300), (.032, .028, .0300)) for s in SIDES]]
    back = [bar((0, .07, z), (0, 0, 1), (0, 1, 0), .017, 78) for z in (-.185, -.135, -.085, -.035, .015)]
    return (0, .226, .128), joints, m, tail, white, back


class Head:
    """Where the middle of a skull is, and the shares of its face."""

    def __init__(self, at, shares):
        self.at = np.array(at, float)
        self.__dict__.update(shares)
        self.rise = self.skull[1] - .0570  # how much higher the crown is than the line the ears and the stripes are drawn on


def skull(h, *rings):
    """A tube on the head."""
    return tube([(*(h.at + (x, y, z)), *size) for x, y, z, *size in rings])


def ear(h, s, *rings):
    """A tube along an ear, from its root up."""
    apart, high, broad = h.ears
    return skull(h, *[(s * x * apart, h.rise + .030 + (y - .030) * high, z, a * broad, b) for x, y, z, a, b in rings])


def bump(h, at, size, **turned):
    """A ball on the head."""
    return ball(h.at + at, size, **turned)


def face(h):
    k, out = h.cheeks, h.snout
    wide, high = h.pads
    m = [("head", bump(h, (0, .009, -.002), h.skull), .026, False),
         ("head", bump(h, (0, h.skull[1] - .0290, .0190), (.0440, .0330, .0400)), .028, False)]                                                 # the dome of the forehead
    for s in SIDES:
        side = "left_ear" if s < 0 else "right_ear"
        m += [("head", bump(h, (s * .046, -.010, .008), (.0440 * k, .0370 * k, .0470)), .026, False),                      # the cheekbone
              ("head", bump(h, (s * .042 * h.skull[0] / .0740, .016, -.004), (.0290, .0340, .0400)), .026, False),                       # the temple, one line from the ear to the cheek
              ("head", skull(h, (s * .050, -.020, .004, .026, .024), (s * .066 * k, -.023, -.003, .0190, .0180), (s * .075 * k, -.028, -.008, .0120, .0115)), .030, False),  # the tuft of the cheek
              ("head", ball(eye_at(h, s), (EYE_BALL + .0012,) * 3), .014, False),                                      # the lids over the ball
              ("head", bump(h, (s * .0205, -.0265, .0490 + .7 * out), (.0150, .0150, .0160)), .023, False),                         # the side of the nose, from the eye to the pad
              (side, ear(h, s, (.0405, .030, .008, .0380, .0200), (.0550, .067, .010, .0275, .0130), (.0690, .103, .010, .0060, .0050)), .018, False)]
    m += [("head", skull(h, (0, .004, .0530, .0145, .0115), (0, -.013, .0660 + .7 * out, .0115, .0108), (0, -.0215, .0740 + out, .0098, .0085)), .018, False),  # the bridge of the nose
          ("head", skull(h, (0, -.0380, .0100, .0275, .0180), (0, -.0455, .0400 + .4 * out, .0205, .0135), (0, -.0500, .0570 + out, .0125, .0090)), .012, False),  # the jaw
          ("head", skull(h, (0, -.0220, .0705 + out, .0105, .0090), (0, -.0310, .0690 + out, .0110, .0090), (0, -.0390, .0655 + out, .0110, .0090)), .012, False)]  # the lip: one easy line in profile from the nose to the mouth
    m += [("head", bump(h, (s * .80 * wide, -.0375, .0600 + out), (wide, high, .0175)), .012, False) for s in SIDES]              # the two pads of the whiskers, round and full
    m += [("head", bump(h, (0, -.0530, .0585 + out), (.0145, .0090, .0110)), .008, False),                                        # the chin, a small ball under them
          ("head", skull(h, (0, -.0240, .0808 + out, .0020, .0020), (0, -.0320, .0790 + out, .0022, .0022), (0, -.0390, .0762 + out, .0022, .0022), (0, -.0440, .0730 + out, .0020, .0020)), .003, True)]  # the groove from the nose down
    for s in SIDES:
        m += [(None, ear(h, s, (.0510, .046, .0285, .0110, .0080), (.0530, .056, .0262, .0170, .0090), (.0560, .068, .0232, .0160, .0095), (.0605, .080, .0212, .0105, .0085), (.0665, .096, .0150, .0025, .0045)), .005, True)]
    return m


def eye_at(h, s):
    x, y, z = h.eye
    return h.at + (s * x, y, z)


def eye(h, s):
    return Skin([("left_eye" if s < 0 else "right_eye", ball(eye_at(h, s), (EYE_BALL,) * 3), 0.0, False)], step=.002)


def looks(h, s, u, v):
    """The way from the middle of an eye to the place u out and v up on it, metres along the ball from where its opening faces."""
    a, b = np.radians(h.out) + np.asarray(u) / EYE_BALL, np.asarray(v) / EYE_BALL
    return np.stack([s * np.sin(a) * np.cos(b), np.sin(b), np.cos(a) * np.cos(b)], axis=-1)


def opening(h, more=0.0):
    """The edge of an eye's opening as places (u, v), `more` metres wider all round (one number, or one for each place): an almond, the inner corner low,
    its upper edge highest near the nose and its lower edge lowest away from it."""
    f = np.arange(AROUND) * 2 * np.pi / AROUND
    c, d = np.cos(f), np.sin(f)
    high = np.where(d > 0, h.up * (1 - .14 * c), h.down * (1 + .16 * c)) * np.sign(d) * np.abs(d) ** h.point
    line = np.stack([h.wide * c, high + h.tilt * h.wide * c], axis=1)
    along = np.roll(line, -1, axis=0) - np.roll(line, 1, axis=0)
    away = np.stack([along[:, 1], -along[:, 0]], axis=1)
    return line + away / np.linalg.norm(away, axis=1, keepdims=True) * np.reshape(more, (-1, 1))


def hole(h):
    """Where the skin of the head is taken away for the eyes: under the edge that `lids` lays round them."""
    def field(p):
        best = np.full(len(p), 1.0)
        for s in SIDES:
            d = p - eye_at(h, s)
            far = np.linalg.norm(d, axis=1)
            d = d / far[:, None]
            u = (np.arctan2(s * d[:, 0], d[:, 2]) - np.radians(h.out)) * EYE_BALL
            v = np.arcsin(np.clip(d[:, 1], -1, 1)) * EYE_BALL
            line = opening(h, .0036)
            middle = line.mean(axis=0)
            q, a = np.stack([u, v], axis=1) - middle, line - middle
            turn = np.arctan2(a[:, 1], a[:, 0])
            order = np.argsort(turn)
            edge = np.interp(np.arctan2(q[:, 1], q[:, 0]), turn[order], np.linalg.norm(a, axis=1)[order], period=2 * np.pi)
            best = np.minimum(best, np.where((far < 1.25 * EYE_BALL) & (d[:, 2] > 0), np.linalg.norm(q, axis=1) - edge, 1.0))
        return best
    return field


def outside(h, s, head, way):
    """How far from the middle of an eye each `way` comes out of the skin of `head`."""
    far = np.linspace(EYE_BALL + .0002, EYE_BALL * 1.8, 160)
    value = head.field((eye_at(h, s) + way[:, None] * far[None, :, None]).reshape(-1, 3)).reshape(len(way), -1)
    return far[np.maximum(np.argmax(value > 0, axis=1), 1)]


def strips(rows, around):
    """The triangles between rows of points, each closed in a ring."""
    f = [t for r in range(rows - 1) for k in range(around) for a, b in ((r * around + k, r * around + (k + 1) % around),)
         for t in ((a, a + around, b + around), (a, b + around, b))]
    return np.array(f)


def outward(v, n, f):
    """The triangles with their front where their normals point."""
    e = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    turned = np.einsum("ij,ij->i", e, n[f].sum(axis=1)) < 0
    f[turned] = f[turned][:, [0, 2, 1]]
    return f


def lids(h, s, head):
    """The edge of the skin round an eye, laid on the surface of `head`: smooth at any distance, where the skin of the whole is cut coarser. Colour 1: where
    it lies in the white of the muzzle; colour 0: the dark line, broad along the upper lid and drawn out at both corners, as a cat has it."""
    c, d = np.cos(np.arange(AROUND) * 2 * np.pi / AROUND), np.sin(np.arange(AROUND) * 2 * np.pi / AROUND)
    dark = .0010 + .0021 * np.clip(d + .25, 0, 1) ** .7 + .0016 * np.clip(c, -.35, 1) ** 8
    points = [eye_at(h, s) + looks(h, s, *opening(h).T) * (EYE_BALL + .0002)]
    for more, high in ((0.0, .0004), (dark, .0004), (np.maximum(dark + .0016, .0048), .0004), (.0074, -.0010)):
        way = looks(h, s, *opening(h, more).T)
        points.append(eye_at(h, s) + way * (outside(h, s, head, way) + high)[:, None])
    v, f = np.vstack(points), strips(len(points), AROUND)
    line, skin = f[:4 * AROUND], f[4 * AROUND:]
    v, skin, tone = paint(v, skin, [muzzle(h)])
    f, tone = np.vstack([line, skin]), np.concatenate([np.zeros(len(line), int), np.where(tone == 0, 1, -1)])
    n = head.normal(v)
    return v, n, outward(v, n, f), tone


def lid(h, s, head):
    """The lid as it is shut: the skin of `head` over the opening and its dark line. The joint turns it down under the cheek. It closes from below, as the
    cheeks of a contented cat push the eye shut: an upper lid half down looks cross at any shape. Colour 0: the slit, from corner to corner, which hangs a
    little and runs out to a point at both ends."""
    line = opening(h)
    middle, rows = line.mean(axis=0), ((.02, .0016), (.5, .0016), (.88, .0018))
    # the outer rows lie over the dark line and the ring of `lids`: a shut eye shows its slit alone
    places = [(middle + k * (line - middle), high) for k, high in rows]
    turn = np.arange(AROUND) * 2 * np.pi / AROUND
    over = .0026 * np.clip(np.sin(turn), 0, 1) + .0020 * np.clip(-np.cos(turn), 0, 1)     # farther above and to the nose: covered before it is quite shut
    places += [(opening(h, .0022), .0020), (opening(h, .0054 + over), .0020), (opening(h, .0078 + over), -.0012)]
    points = []
    for place, high in places:
        way = looks(h, s, *place[::2].T)
        points.append(eye_at(h, s) + way * (outside(h, s, head, way) + high)[:, None])
    v, f = np.vstack(points), strips(len(points), AROUND // 2)
    n = head.normal(v)
    u = np.linspace(-1.12, 1.12, 17)
    low = h.tilt * h.wide * u - .0050 * (1 - (u / 1.12) ** 2) - .0010
    half = .0013 * np.sqrt(np.clip(1 - (u / 1.12) ** 2, 0, 1)) + .00005
    slit = []
    for side in (half, -half):
        way = looks(h, s, h.wide * u, low + side)
        slit.append(eye_at(h, s) + way * (outside(h, s, head, way) + .0029)[:, None])
    p, first, count = np.vstack(slit), len(v), len(u)
    g = np.array([t for k in range(count - 1) for t in ((k, k + 1, count + k + 1), (k, count + k + 1, count + k))]) + first
    v, n = np.vstack([v, p]), np.vstack([n, head.normal(p)])
    f, tone = np.vstack([f, g]), np.concatenate([np.full(len(f), -1), np.zeros(len(g), int)])
    return v, n, outward(v, n, f), tone


def on_eye(h, s, x, y, size):
    """A round spot on the ball of the eye; x and y in degrees from straight ahead."""
    a, b = np.radians([x, y])
    way = np.array([np.sin(a) * np.cos(b), np.sin(b), np.cos(a) * np.cos(b)])
    return ball(eye_at(h, s) + EYE_BALL * way, size if np.ndim(size) else (size,) * 3)


def pupil(h, s):
    wide, high = h.pupil
    return on_eye(h, s, s * 4, 0, (wide, high, .02))


def shade(h, s):
    """The upper part of the iris, in the shade of the lid."""
    top = eye_at(h, s)[1] + .42 * h.up
    return lambda p: top + 6.0 * (p[:, 0] - eye_at(h, s)[0]) ** 2 - p[:, 1]


def gleams(h, s):
    """The light of the sky in the eye, on the same side in both, and what the ground gives back across from it."""
    wide, high = h.pupil
    k = np.degrees(1.0 / EYE_BALL)
    return any_of(on_eye(h, s, s * 4 + .62 * wide * k, .50 * high * k, .30 * high + .0009), on_eye(h, s, s * 4 - .55 * wide * k, -.52 * high * k, .0031))


def ears(h):
    return any_of(*[ear(h, s, (.0510, .047, .0285, .0100, .0092), (.0530, .056, .0262, .0157, .0104), (.0560, .068, .0227, .0147, .0110), (.0605, .080, .0207, .0093, .0098), (.0660, .094, .0150, .0024, .0055)) for s in SIDES])


def front(h, head, x, y):
    """How far before the middle of the skull the skin of `head` lies at x, y: the first of it that is met from ahead."""
    z = np.linspace(.13, .0, 521)
    return z[np.argmax(head.field(h.at + np.stack([np.full(521, x), np.full(521, y), z], axis=1)) < 0)]


def snout(h, more=0.0):
    """The part of the head that is cut finer than the rest: the pads, the nose and the chin, `more` metres larger all round."""
    return bump(h, (0, -.0370, .0660 + h.snout), (.0400 + more, .0300 + more, .0300 + more))


def mouth(h, head):
    """Laid on the skin of `head`: a short line down the groove, and from its foot a shallow cup to each side that holds a pad from below, its end a little
    higher than its beginning: content, and no wider than the pads. One line across both cheeks is a drawn smile; two that only fall look stern."""
    wide = h.pads[0]

    def on(x, y, thick):
        return (x, y, front(h, head, x, y) + .0001, thick, thick)
    lines = [[on(0, y, .0009) for y in np.linspace(-.0275, -.0425, 9)]]
    for s in SIDES:
        way = [on(s * 1.30 * wide * q, -.0425 - .0040 * np.sin(np.pi * q) + .0016 * q, t)
               for q, t in zip(np.linspace(.12, 1, 8), (.0010, .0011, .0011, .0011, .0010, .0009, .0007, .0004))]
        lines.append([on(0, -.0425, .0009)] + way)
    return Skin([("head", skull(h, *line), .001, False) for line in lines], step=.0008)


def whiskers(h, head):
    """Three to a side, thin blades of two faces that hang a little: the points, normals and triangles."""
    v, f = [], []
    wide, high = h.pads
    for s in SIDES:
        for row, (up, out, rise) in enumerate(((.25, 1.00, .10), (-.05, 1.12, -.02), (-.35, 1.02, -.14))):
            x, y = s * 1.15 * wide, -.0375 + up * high
            root = np.array([x, y, front(h, head, x, y) - .0010])
            way = np.array([s * .94, rise, -.16])
            count = 6
            for k in range(count):
                q = k / (count - 1)
                at = root + .058 * out * q * way + np.array([0, -.006 * q * q, -.010 * q * q])
                half = np.array([0, .00075 * (1 - q) + .00008, 0])
                v += [at + half, at - half]
                if k:
                    n = len(v)
                    f += [(n - 4, n - 3, n - 2), (n - 3, n - 1, n - 2), (n - 4, n - 2, n - 3), (n - 3, n - 2, n - 1)]
    v = np.array(v) + h.at
    return v, np.tile((0.0, .6, .8), (len(v), 1)), np.array(f), np.full(len(f), -1)


# the edge of the nose, its right half from the middle of the top to its foot: broad wings, and a stem that runs down into the groove
NOSE = ((0, -.0182), (.0040, -.0180), (.0074, -.0186), (.0090, -.0203), (.0082, -.0221), (.0052, -.0234), (.0030, -.0253), (.0018, -.0275), (0, -.0284))


def nose(h, head):
    """The nose, laid on the skin of `head`, as the skin of the whole is too coarse for its corners."""
    half = np.array(NOSE)
    line = np.vstack([half, half[-2:0:-1] * (-1, 1)])
    for _ in range(2):  # its corners rounded: each edge cut at a quarter from both ends
        line = np.stack([.75 * line + .25 * np.roll(line, -1, axis=0), .25 * line + .75 * np.roll(line, -1, axis=0)], axis=1).reshape(-1, 2)
    middle, count = np.array((0, -.0212)), len(line)
    along = np.roll(line, -1, axis=0) - np.roll(line, 1, axis=0)
    out = np.hstack([np.stack([-along[:, 1], along[:, 0]], axis=1), np.zeros((count, 1))])
    out *= np.sign(np.einsum("ij,ij->", out[:, :2], line - middle))
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    rows = ((1.0, -.0008, 1.0), (.90, .0014, .7), (.60, .0026, .25), (.02, .0029, 0.0))  # the share of the line, how high it stands, how far its normal leans out
    v = np.array([(*q, front(h, head, *q) + high) for k, high, _ in rows for q in middle + k * (line - middle)]) + h.at
    n = head.normal(v) + np.vstack([lean * out for _, _, lean in rows])
    f = outward(v, n, strips(len(rows), count))
    return v, n / np.linalg.norm(n, axis=1, keepdims=True), f, np.full(len(f), -1)


def muzzle(h):
    """The white of the face: over both pads and the chin, and with a blaze in a line that grows thin up the bridge of the nose."""
    wide = h.pads[0]
    over = [(.058, .0006), (.036, .0036), (.012, .0062), (-.010, .0105), (-.019, .0170)] if h.blaze else [(-.009, .0006), (-.013, .0085), (-.018, .0165)]
    bridge = over + [(-.026, wide + .0130), (-.036, wide + .0165), (-.046, wide + .0150), (-.056, .0300), (-.068, .0240), (-.080, .0230)]
    up, across = np.array(bridge[::-1]).T
    fine = np.linspace(up[0], up[-1], 257)
    across = np.array([np.interp(np.linspace(y - .005, y + .005, 11), up, across).mean() for y in fine])  # its corners rounded
    up = fine

    def field(p):  # seen from the front alone: a line across the skin where it turns away stays clean
        x, y, z = (p - h.at).T
        side, back = np.abs(x) - np.interp(y, up, across, left=0.0, right=-.01) + .010, np.interp(y, (-.066, -.044), (.012, .024)) - z + .010
        return np.maximum(np.hypot(np.maximum(side, 0), np.maximum(back, 0)), np.minimum(np.maximum(side, back), 0)) - .010  # its corner on the cheek is round
    return field


def brow(h):
    return any_of(*[skull(h, (x, .072 + h.rise, .010, .0060, .02), (.90 * x, .058 + h.rise, .046, .0062, .02), (.72 * x, .036 + .7 * h.rise, .070, .0015, .02)) for x in (-.026, 0, .026)],
                  *[skull(h, (s * 1.13 * h.skull[0], y, .000, .016, .0045), (s * .94 * h.skull[0], y - .004, .044, .016, .0012)) for s in SIDES for y in (-.014, -.034)])


def rings(line):
    """The bands of a tail and its dark end, across its line."""
    at = [np.array(r[:3]) for r in line]
    bands = [ball(at[k], (.030, .030, .0065), yaw=np.degrees(np.arctan2(*(at[k + 1] - at[k - 1])[[0, 2]]))) for k in (2, 4, 6)]
    return any_of(*bands), any_of(*[ball(p, (.030,) * 3) for p in at[-2:]])


# name: how it rests, its face, the ground colour, the stripes, the white, inside the ear, the nose, the iris and its shade
CATS = dict(cat_red=(sits, BROAD, "d58a47", "b86f34", "f6eddc", "e8b09a", "bd8279", "9fb63c", "6f8a2a"),
            cat_grey=(lies, EVEN, "8d8a88", "6d6a69", "f0ece4", "d3a8a0", "b58886", "dfa638", "a8722a"),
            cat_black=(loaf, SLIM, "3a3940", None, None, "84707a", "7d6468", "d9c93e", "9c9a2c"))
