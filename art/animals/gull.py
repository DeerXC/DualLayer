"""gull.py - a gull (docs/DESIGN.md 6.5): body and head under one skin, bill, eyes, legs, the folded wings and the open ones. UNITS: metres, standing on
y 0, +z where it looks. The proportions are measured on photographs; LONG is the bill's tip to the tail's. The two pairs of wings are never seen whole
together: src/scene/Animals.h Unfold."""
import numpy as np

from form import Skin, ball, tube

LONG = .53
SIDES = (-1.0, 1.0)
JOINTS = dict(body=(None, (0, .21, 0)), head=("body", (0, .325, .108)), folded=("body", (0, .25, -.02)), legs=("body", (0, .150, .004)),
              left_inner=("body", (-.040, .285, .050)), left_outer=("left_inner", (-.300, .292, .060)),
              right_inner=("body", (.040, .285, .050)), right_outer=("right_inner", (.300, .292, .060)))
# the outline from the side that was measured, of LONG: x back from the bill's tip, y up from the soles; without the legs. BILL_TIP: where x 0 is
OUTLINE = [(0, .66), (.127, .686), (.154, .726), (.237, .763), (.30, .735), (.342, .66), (.351, .61), (.44, .605), (.57, .555), (.70, .47), (.85, .35), (.92, .32),
           (1.105, .244), (1.0, .23), (.936, .184), (.81, .20), (.62, .21), (.44, .21), (.31, .245), (.186, .35), (.123, .478), (.118, .56), (.145, .616), (.118, .65)]
BILL_TIP = .245


def masses():
    m = [("body", tube([(0, .125, -.235, .026, .014), (0, .147, -.180, .038, .036), (0, .181, -.105, .062, .066), (0, .203, -.030, .076, .090),
                        (0, .228, .045, .075, .093), (0, .272, .103, .060, .071), (0, .322, .117, .046, .050)]), 0.0, False),
         ("body", tube([(0, .138, -.200, .032, .014), (0, .124, -.250, .039, .0085), (0, .117, -.287, .042, .0060)]), .014, False)]
    m += [("body", ball((s * .032, .128, .004), (.018, .030, .026)), .040, False) for s in SIDES]   # the feathers over the leg
    m += [("head", ball((0, .3690, .118), (.0345, .0360, .0560), pitch=4), .034, False),
          ("head", ball((0, .3570, .158), (.0200, .0195, .0240)), .016, False)]
    return m


BILL = [("head", tube([(0, .3570, .172, .0120, .0135), (0, .3560, .200, .0100, .0122), (0, .3540, .221, .0088, .0128), (0, .3505, .235, .0055, .0108),
                       (0, .3430, .2430, .0030, .0055)]), 0.0, False)]
RED_SPOT = ball((0, .3440, .2230), (.012, .0065, .0070))


def eye(s):
    return Skin([("head", ball((s * .0290, .3745, .1400), (.0065, .0088, .0088), yaw=s * 10), 0.0, False)], step=.0016)


def iris(s):
    return ball((s * .0350, .3745, .1405), (.0080, .0079, .0079), yaw=s * 10)


def pupil(s):
    return ball((s * .0360, .3745, .1405), (.0080, .0050, .0050), yaw=s * 10)


def leg(s):
    x = s * .033
    m = [("legs", tube([(x, .130, .004, .0070, .0070), (x, .094, -.006, .0062, .0068), (x, .087, -.007, .0075, .0078), (x, .078, -.005, .0058, .0064),
                        (x, .014, .004, .0058, .0064)]), 0.0, False)]
    for turn in (-1.0, 0.0, 1.0):
        m.append(("legs", tube([(x, .0075, .004, .0058, .0058), (x + .027 * turn, .0050, .072 - .008 * abs(turn), .0040, .0042)]), .003, False))
    m.append(("legs", tube([(x, .0055, .008, .0050, .0026), (x, .0040, .034, .0150, .0022), (x, .0036, .062, .0250, .0020)]), .002, False))
    return m


def folded(s):
    return [("folded", tube([(s * .040, .293, .058, .016, .026), (s * .055, .285, .030, .020, .040), (s * .061, .262, -.015, .021, .053),
                             (s * .058, .233, -.070, .019, .054), (s * .044, .205, -.126, .016, .042), (s * .026, .174, -.200, .011, .020)]), 0.0, False),
            ("folded", tube([(s * .032, .180, -.165, .010, .020), (s * .019, .152, -.250, .0080, .0135), (s * .005, .131, -.342, .0040, .0045)]), .006, False)]


# from the shoulder to the wrist, and from it to the tip: x, y, the front edge, the back edge, how thick
INNER = [(.030, .285, .092, -.080, .040), (.100, .291, .098, -.076, .034), (.200, .294, .122, -.060, .027), (.305, .292, .136, -.052, .020)]
OUTER = [(.295, .292, .136, -.052, .020), (.340, .291, .124, -.056, .017), (.400, .289, .088, -.070, .013), (.470, .286, .040, -.094, .010),
         (.540, .282, -.004, -.110, .008), (.605, .278, -.046, -.126, .006), (.645, .276, -.084, -.122, .004)]


def mantle(p):
    """The grey of the back between the wings: over a line that rises to the shoulders, behind the neck and before the rump."""
    return np.maximum(np.maximum(p[:, 2] - .052, -.150 - p[:, 2]), .200 + .52 * (p[:, 2] + .09) - p[:, 1])


def crescent(p):
    """Where the grey ends on the folded wing: the white tips of the long feathers next to the body, a line that bends."""
    return p[:, 2] + .195 + 3.0 * np.minimum(p[:, 1] - .165, 0.0) ** 2 / .05


def primaries(p):
    return p[:, 2] + .213 + .35 * (p[:, 1] - .165)


def trailing(rows, wide):
    """The white edge behind an open wing."""
    r = np.asarray(rows)
    return lambda p: p[:, 2] - np.interp(np.abs(p[:, 0]), r[:, 0], r[:, 3]) - wide


def tip(p):
    """The black of the hand: more of it at the front edge."""
    return .500 - np.abs(p[:, 0]) - .9 * (p[:, 2] + .03)


def mirror(p):
    """The white spot in the black, near the tip."""
    return ball((0, 0, 0), (.020, .05, .016))(np.stack([np.abs(p[:, 0]) - .610, np.zeros(len(p)), p[:, 2] + .082], axis=1))


WHITE, GREY, PALE, BLACK, YELLOW, RED, IRIS, PUPIL, RING = "f1efe8", "93a1b2", "98a5b3", "30333b", "eab040", "c8452e", "efe2a4", "1c1b1e", "b87a45"
