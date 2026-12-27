"""cat.py - three cats (docs/DESIGN.md 6.5), each with a way to rest of its own: one sits, one is a loaf with its paws under it, one lies with its paws out.
Their masses, tails, faces and coats. UNITS: metres, the floor at y 0, +z where it looks.

How each rests is measured on photographs: the line of the back, the fold of the haunch, where the paws are. The shares are those of a kitten: the head as
wide as the body, the eyes large, round and low in the face, the muzzle short, the legs short. The eyes are balls that turn in the head, behind lids that are
half balls round the same points: so a cat looks aside, blinks and dozes, and the dark edge of the lid draws the shut eye."""
import numpy as np

from form import Skin, any_of, ball, bar, tube

SIDES = (-1.0, 1.0)
EYE, EYE_BALL, LID = (.0375, -.0040, .0438), .0268, .0281  # from the middle of the skull; the radius of the ball and of the lid
PUPIL, GLEAM = "1c1b1e", "ffffff"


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
    white = [tube([(0, .240, .132, .030, .022), (0, .214, .132, .036, .036), (0, .182, .124, .022, .028), (0, .158, .112, .005, .020)]),
             *[ball((s * .031, .0100, .1120), (.036, .038, .0480)) for s in SIDES], *[ball((s * .0800, .0100, .0300), (.032, .029, .0300)) for s in SIDES]]
    back = [bar(at, along, out, .017, 82) for at, along, out in (((0, .10, -.10), (0, 1, -.15), (0, .25, -1)), ((0, .135, -.09), (0, 1, .12), (0, .45, -1)),
                                                               ((0, .165, -.065), (0, 1, .5), (0, .7, -1)), ((0, .190, -.03), (0, .75, 1), (0, 1, -.75)),
                                                               ((0, .22, .015), (0, .8, 1), (0, 1, -.8)))]
    return (0, .334, .088), joints, m, tail, white, back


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
    return (0, .226, .112), joints, m, tail, [], []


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
    white = [tube([(0, .130, .150, .032, .022), (0, .102, .138, .034, .030), (0, .070, .125, .008, .020)]),
             *[ball((s * .035, .0100, .1800), (.036, .036, .0440)) for s in SIDES], *[ball((s * .094, .0060, -.0300), (.032, .028, .0300)) for s in SIDES]]
    back = [bar((0, .07, z), (0, 0, 1), (0, 1, 0), .017, 78) for z in (-.185, -.135, -.085, -.035, .015)]
    return (0, .218, .126), joints, m, tail, white, back


def skull(h, *rings):
    """A tube on the head."""
    return tube([(x + h[0], y + h[1], z + h[2], *size) for x, y, z, *size in rings])


def bump(h, at, size, **turned):
    """A ball on the head."""
    return ball([a + b for a, b in zip(at, h)], size, **turned)


def face(h):
    m = [("head", bump(h, (0, 0, 0), (.0850, .0660, .0690)), .026, False)]
    for s in SIDES:
        ear = "left_ear" if s < 0 else "right_ear"
        m += [("head", bump(h, (s * .046, -.021, .012), (.0480, .0410, .0500)), .024, False),                              # the cheek
              ("head", bump(h, (s * .0115, -.0290, .0640), (.0170, .0135, .0160)), .012, False),                           # the pad of the whiskers
              (ear, skull(h, (s * .048, .030, -.010, .0380, .0220), (s * .062, .067, -.014, .0265, .0140), (s * .076, .103, -.020, .0060, .0050)), .014, False)]
    m += [("head", skull(h, (0, .006, .058, .0160, .0130), (0, -.0175, .0740, .0095, .0080)), .018, False),              # the short bridge of the nose
          ("head", bump(h, (0, -.0420, .0530), (.0140, .0095, .0140)), .012, False)]
    for s in SIDES:
        m += [(None, skull(h, (s * .052, .036, .0140, .0215, .0140), (s * .0635, .066, .0010, .0150, .0095), (s * .0735, .091, -.0090, .0035, .0035)), .005, True)]
    return m


def eye_at(h, s):
    return np.array([s * EYE[0], EYE[1], EYE[2]]) + h


def eye(h, s):
    return Skin([("left_eye" if s < 0 else "right_eye", ball(eye_at(h, s), (EYE_BALL,) * 3), 0.0, False)], step=.003)


def on_eye(h, s, x, y, size):
    """A round spot on the ball of the eye; x and y in degrees from straight ahead."""
    a, b = np.radians([x, y])
    way = np.array([np.sin(a) * np.cos(b), np.sin(b), np.cos(a) * np.cos(b)])
    return ball(eye_at(h, s) + EYE_BALL * way, (size,) * 3)


def pupil(h, s):
    return on_eye(h, s, s * 2, 0, .0142)


def gleam(h, s):
    """The light of the sky in the eye, on the same side in both."""
    return on_eye(h, s, s * 2 + 13, 13, .0060)


def lid(h, s):
    """The lid: a half ball that looks ahead; the joint turns it down and back into the head. Colour 0: its dark edge.
    It closes from below, as the cheeks of a contented cat push the eye shut, and its edge is an arch: an upper lid half down looks cross at any shape."""
    turns, sides = np.array([0, 25, 45, 60, 72, 81, 92]) / 92, 28
    way = []
    for k in turns:
        for a in np.arange(sides) * 2 * np.pi / sides:
            t = np.radians(k * (92 + 34 * max(0.0, np.sin(a)) ** 1.5 - 12 * max(0.0, -np.sin(a))))
            way.append((np.sin(t) * np.cos(a), np.sin(t) * np.sin(a), np.cos(t)))
    way = np.array(way)
    f, tone = [], []
    for r in range(len(turns) - 1):
        for k in range(sides):
            j = (k + 1) % sides
            for t in ((r * sides + k, (r + 1) * sides + k, (r + 1) * sides + j), (r * sides + k, (r + 1) * sides + j, r * sides + j)):
                if r > 0 or t[0] % sides != t[2] % sides:
                    f.append(t)
                    tone.append(0 if r == len(turns) - 2 else -1)
    return eye_at(h, s) + LID * way, way, np.array(f), np.array(tone)


def ears(h):
    return any_of(*[skull(h, (s * .052, .036, .0150, .0200, .0160), (s * .0635, .066, .0000, .0135, .0110), (s * .0725, .088, -.0080, .0035, .0040)) for s in SIDES])


def mouth(h, head):
    """Two short lines from the nose out under the pads, laid on the surface of `head`, a field."""
    def on(x, y):
        z = np.linspace(.12, .0, 481)
        inside = head(np.stack([np.full(481, x), np.full(481, y), z], axis=1) + h) < 0
        return (x, y, z[np.argmax(inside)], .0017, .0017)
    lines = [[on(0, -.0220), on(0, -.0275), on(s * .0045, -.0335), on(s * .0110, -.0350), on(s * .0165, -.0320)] for s in SIDES]
    return Skin([("head", skull(h, *line), .001, False) for line in lines], step=.0012)


def nose(h):
    return bump(h, (0, -.0165, .0830), (.0085, .0055, .0100))


def muzzle(h):
    return bump(h, (0, -.0350, .0620), (.0360, .0230, .0340))


def brow(h):
    return any_of(*[skull(h, (x, .072, .010, .0060, .02), (.90 * x, .058, .046, .0062, .02), (.72 * x, .036, .070, .0015, .02)) for x in (-.026, 0, .026)],
                  *[skull(h, (s * .094, y, .000, .016, .0045), (s * .078, y - .004, .044, .016, .0012)) for s in SIDES for y in (-.014, -.034)])


def rings(line):
    """The bands of a tail and its dark end, across its line."""
    at = [np.array(r[:3]) for r in line]
    bands = [ball(at[k], (.030, .030, .0065), yaw=np.degrees(np.arctan2(*(at[k + 1] - at[k - 1])[[0, 2]]))) for k in (2, 4, 6)]
    return any_of(*bands), any_of(*[ball(p, (.030,) * 3) for p in at[-2:]])


# name: how it rests, the ground colour, the stripes, the white, inside the ear, the nose, the iris
CATS = dict(cat_red=(sits, "d58a47", "b86f34", "f6eddc", "e8b09a", "d0786e", "8fae3e"),
            cat_grey=(lies, "8d8a88", "6d6a69", "f0ece4", "d3a8a0", "d0786e", "d9a93a"),
            cat_black=(loaf, "3a3940", None, None, "84707a", "9a666c", "e0c040"))
