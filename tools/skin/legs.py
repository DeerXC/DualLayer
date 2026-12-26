"""legs.py - the girth of a figure's legs and how thin the tights are along them, set in its look (data/character/NAME.toml [legs];
docs/DESIGN.md 6.7).

    [legs]
    girth = [[0.12, 1.0], [0.68, 0.90], [1.15, 1.06], [1.75, 1.0]]
    thin = [[0.1, 0.0, 0.0], [0.6, 0.2, 0.2], [1.3, 0.6, 0.4]]

Each pair is a place along the leg (0 the ankle's joint, 1 the knee's, 2 the hip's) and how thick the leg is there, as a share of what
VRoid made. Between two places the share goes over softly (a smoothstep, flat at each), below the first and above the last it stays.
`thin`: a place, then how far the tights are stretched there (0 .. 1, the mask's G, tights.py), ahead and behind.
WHY here and not with VRoid's sliders: they move a leg as a whole, and a new export would change the model the clips, the skirt and the
strap were fitted to. Only the body's skin moves, sideways from the line of the bones (a thigh never
inward): the joints, the height, the feet and the texture stay.

    bare = "build/skin/bare.png"
    drawn = ["Bottoms"]
`bare`: the body's picture without the legwear, in place of the file's own. `drawn`: the leg as it is drawn by hand below (the kneecap,
the hollow behind it, the calf low inside and high outside, their shade and red, the tights' stretch) in place of `thin`; the materials
named lie on the leg and move with it.
"""
import io

import numpy as np
from PIL import Image

import cast

SIDES = ("left", "right")
OUTWARD = 1.6  # times: what a thicker thigh gains on its outer side for what it leaves on the inner one


def joint_places(cooked):
    """name -> its place at rest in the model's space (the inverse of its inverse bind matrix, row vectors)."""
    out = {}
    for j in cooked["joints"]:
        m = np.asarray(j["inverse"], float)
        out[j["name"]] = -m[3] @ np.linalg.inv(m[:3])
    return out


def places_along(cooked):
    """For every vertex its place along the leg, 0 .. 2 and on over the hip, by its height at rest."""
    at = joint_places(cooked)
    hip, knee, ankle = (np.mean([at[side + n][1] for side in SIDES]) for n in ("UpperLeg", "LowerLeg", "Foot"))
    y = np.asarray(cooked["positions"], float)[:, 1]
    return np.where(y < knee, (y - ankle) / (knee - ankle), 1 + (y - knee) / (hip - knee))


def paint_thin(cooked, images, thin, mask):
    """The tights' mask (H, W, 3) with its G painted by `thin` where the tights are; what VRoid thinned stays at least so thin."""
    at, ahead, behind = np.asarray(thin, float).T
    if len(at) < 2 or np.any(np.diff(at) <= 0) or min(ahead.min(), behind.min()) < 0 or max(ahead.max(), behind.max()) > 1:
        raise ValueError("[legs] thin: at least two rows, their places growing, each stretch 0 .. 1")
    values = np.column_stack((places_along(cooked), np.asarray(cooked["normals"], float)[:, 2]))
    name = next(m["name"] for m in cooked["materials"] if m["body"])
    r, c, v, size = cast.on_surface(cooked, images, name, values)
    if size != mask.shape[:2]:
        raise ValueError("[legs] thin: the mask and the body's texture are of two sizes")
    front = cast.smooth(-0.6, 0.6, v[:, 1])
    drawn = lambda row: np.interp(v[:, 0], at, row)
    out = mask.copy()
    g = np.round(255 * (drawn(behind) * (1 - front) + drawn(ahead) * front)).astype(np.uint8)
    out[r, c, 1] = np.maximum(mask[r, c, 1], np.where(mask[r, c, 0] > 0, g, 0))
    return out


def share_at(places, girth):
    """(the thickness at each of `places` along the leg, its slope there)."""
    at, thick = np.asarray(girth, float).T
    if len(at) < 2 or np.any(np.diff(at) <= 0) or thick.min() < 0.7 or thick.max() > 1.3:
        raise ValueError("[legs] girth: at least two pairs, their places growing, each thickness 0.7 .. 1.3")
    places = np.clip(places, at[0], at[-1])
    k = np.clip(np.searchsorted(at, places, side="right") - 1, 0, len(at) - 2)
    wide = at[k + 1] - at[k]
    t = (places - at[k]) / wide
    step = thick[k + 1] - thick[k]
    return thick[k] + step * t * t * (3 - 2 * t), step * 6 * t * (1 - t) / wide


def bump(t, at, wide):
    return np.exp(-0.5 * ((t - at) / wide) ** 2)


# The drawn leg ([legs] drawn): what no slider and no girth gives, by the place on the leg t (as above) and the way from the
# bone's line, a unit vector's two parts: ahead, and out to the leg's outer side.
def form(t, ahead, out):
    """Metres to move the skin away from the bone's line, and how far the whole section goes ahead there."""
    f, k, o, i, side = np.maximum(ahead, 0), np.maximum(-ahead, 0), np.maximum(out, 0), np.maximum(-out, 0), np.abs(out)
    thigh = 0.008 * bump(t, 1.52, .26) * f + 0.008 * bump(t, 1.62, .30) * o + 0.007 * bump(t, 1.72, .24) * i + 0.007 * bump(t, 1.48, .27) * k
    knee = (0.0052 * bump(t, 1.03, .17) * side ** 1.5 + 0.0020 * bump(t, 1.16, .12) * f      # hardly narrower than above and below
            + 0.0026 * bump(t, 1.00, .060) * f ** 2 + 0.0030 * bump(t, 0.87, .070) * f       # the cap, and the step under it
            - 0.0045 * bump(t, 1.00, .075) * k)                                              # the hollow behind
    calf = (0.0070 * bump(t, 0.70, .17) * k + 0.0018 * bump(t, 0.66, .15) * i + 0.0016 * bump(t, 0.90, .06) * side
            + 0.0014 * bump(t, 1.17, .07) * o + 0.0012 * bump(t, 0.76, .16) * o)             # low inside, high outside
    ankle = -0.0030 * bump(t, 0.20, .13) * (0.5 + 0.5 * side)
    return thigh + knee + calf + ankle, 0.009 * bump(t, 0.52, .28)


def stretch(t, ahead, out):
    """How far the tights' threads are drawn apart, 0 .. 1: most on the thigh ahead and on the kneecap, least at the ankle and in the folds."""
    f, k = np.maximum(ahead, 0), np.maximum(-ahead, 0)
    along = np.interp(t, [0.0, 0.25, 0.55, 0.72, 0.88, 1.0, 1.14, 1.4, 1.8], [0.02, 0.06, 0.16, 0.20, 0.20, 0.34, 0.42, 0.66, 0.74])
    v = along * (0.62 + 0.38 * f) + 0.30 * bump(t, 1.01, .055) * f ** 2
    return np.clip(v - 0.09 * bump(t, 0.89, .045) * f - 0.20 * bump(t, 1.0, .05) * k, 0, 1)


def light_left(t, ahead, out):
    """What of the light is left on the skin: less under the kneecap, on its two sides, behind the knee, between the legs."""
    f, k = np.maximum(ahead, 0), np.maximum(-ahead, 0)
    d = (0.27 * bump(t, 0.895, .036) * f ** 2 + 0.23 * bump(t, 0.985, .070) * bump(np.abs(out), 0.66, .18) * (ahead > 0)
         + 0.12 * bump(t, 1.10, .036) * f)
    return np.clip(1 - d - 0.16 * bump(t, 1.0, .050) * k ** 2 - 0.22 * bump(t, 1.75, .30) * np.maximum(-out, 0) ** 3, 0, 1)


def blush(t, ahead, out):
    """The share of the skin's own red: on the kneecap, a little on the thigh's outer side."""
    return 0.26 * bump(t, 1.0, .085) * np.maximum(ahead, 0) + 0.05 * bump(t, 1.5, .3) * np.maximum(out, 0)


RED = (0.62, 0.40, 0.37)            # linear: the colour `blush` goes toward


def around(cooked, p, t):
    """For the points p (n, 3) at the places t: the ways ahead and out from the bone's line, and the distance from it."""
    at = joint_places(cooked)
    line = np.array([np.abs(at["left" + n]) * (1, 0, 0) + at["left" + n] * (0, 1, 1) for n in ("Foot", "LowerLeg", "UpperLeg")])
    aside = np.abs(p[:, 0]) - np.interp(t, [0, 1, 2], line[:, 0])
    ahead = p[:, 2] - np.interp(t, [0, 1, 2], line[:, 2])
    far = np.hypot(aside, ahead) + 1e-9
    return ahead / far, aside / far, far


def draw_form(cooked, parts):
    """Moves the skin of the legs, and whatever lies on it in the materials named by `parts`, by `form`."""
    vertices = np.unique(np.concatenate([cooked["indices"][q["first"]:q["first"] + q["count"]] for q in cooked["parts"]
                                         if cooked["materials"][q["material"]]["body"]
                                         or any(n in cooked["materials"][q["material"]]["name"] for n in parts)]))
    t = places_along(cooked)[vertices]
    on = (t > 0.05) & (np.abs(cooked["positions"][vertices, 0]) < 0.25)
    vertices, t = vertices[on], t[on]
    p = np.asarray(cooked["positions"], float)[vertices]
    ahead, out, _ = around(cooked, p, t)
    away, forward = form(t, ahead, out)
    p[:, 0] += np.sign(p[:, 0]) * out * away
    p[:, 2] += ahead * away + forward
    cooked["positions"][vertices] = p
    return len(vertices)


def draw_skin(cooked, images, mask):
    """Paints `light_left` and `blush` into the body's picture; the mask (H, W, 3) with `stretch` in its G where the tights are."""
    body = next(m for m in cooked["materials"] if m["body"])
    r, c, v, size = cast.on_surface(cooked, images, body["name"], np.asarray(cooked["positions"], float))
    if size != mask.shape[:2]:
        raise ValueError("[legs] drawn: the mask and the body's texture are of two sizes")
    at = joint_places(cooked)
    hip, knee, ankle = (at["left" + n][1] for n in ("UpperLeg", "LowerLeg", "Foot"))
    y = v[:, 1]
    t = np.where(y < knee, (y - ankle) / (knee - ankle), 1 + (y - knee) / (hip - knee))
    on = (mask[r, c, 0] > 0) & (np.abs(v[:, 0]) < 0.25) & (y < hip + 0.1)
    r, c, t = r[on], c[on], t[on]
    ahead, out, _ = around(cooked, v[on], t)
    new = mask.copy()
    new[r, c, 1] = np.round(255 * stretch(t, ahead, out)).astype(np.uint8)
    skin = cast.picture(images, body["image"])[..., :3].copy()
    colour = (skin[r, c] / 255.0) ** 2.2
    red = blush(t, ahead, out)[:, None]
    colour = (colour * (1 - red) + np.array(RED) * red) * light_left(t, ahead, out)[:, None]
    skin[r, c] = np.round(255 * np.clip(colour, 0, 1) ** (1 / 2.2)).astype(np.uint8)
    data = io.BytesIO()
    Image.fromarray(cast.past_seams(cooked, body["name"], skin, 6)).save(data, "PNG")
    images[body["image"]] = (data.getvalue(), "png")
    return new


def shape(cooked, girth):
    """Moves the vertices of the body's skin that hang on the legs; the number of them."""
    places = joint_places(cooked)
    names = [j["name"] for j in cooked["joints"]]
    body = np.unique(np.concatenate([cooked["indices"][p["first"]:p["first"] + p["count"]] for p in cooked["parts"]
                                     if cooked["materials"][p["material"]]["body"]]))
    weights = np.asarray(cooked["weights"], float)[body]
    weights = weights / np.maximum(weights.sum(1, keepdims=True), 1e-9)
    joints = np.asarray(cooked["joint_ids"])[body]
    moved = 0
    for side in SIDES:
        hip, knee, ankle = (places[side + n] for n in ("UpperLeg", "LowerLeg", "Foot"))
        own = [names.index(side + n) for n in ("UpperLeg", "LowerLeg", "Foot")]
        held = (weights * np.isin(joints, own)).sum(1)              # 1 on the leg, less where the hip takes over: no step there
        here = held > 0
        v, held = body[here], held[here]
        p = np.asarray(cooked["positions"], float)[v]
        n = np.asarray(cooked["normals"], float)[v]
        low = p[:, 1] < knee[1]
        shin = (p[:, 1] - ankle[1]) / (knee[1] - ankle[1])
        thigh = 1 + (p[:, 1] - knee[1]) / (hip[1] - knee[1])
        along = np.where(low, shin, thigh)
        rise = np.where(low, knee[1] - ankle[1], hip[1] - knee[1])  # metres of height to one of `along`
        t = np.clip(along - (~low), 0, 1)[:, None]
        axis = np.where(low[:, None], ankle + (knee - ankle) * t, knee + (hip - knee) * t)
        thick, slope = share_at(along, girth)
        thick, slope = 1 + (thick - 1) * held, slope * held / rise
        out = p - axis
        out[:, 1] = 0
        # a thigh grows ahead, behind and outward, never toward the other one: in a step they pass with 2 mm between them
        aside = out[:, 0] * np.sign(hip[0])
        share = np.where(~low & (thick > 1), np.where(aside < 0, 0, OUTWARD), 1)
        wide = np.column_stack((1 + (thick - 1) * share, np.ones(len(v)), thick))        # the stretch along x, y and z ..
        rises = np.column_stack((slope * share, np.zeros(len(v)), slope))                # .. and how it changes with the height
        new = p + out * (wide - 1)
        turned = n / wide                                           # the normal of a surface stretched sideways, by more or less with the height
        turned[:, 1] -= (rises * out * turned).sum(1)
        for k, vertex in enumerate(v):
            cooked["positions"][vertex] = new[k]
            cooked["normals"][vertex] = turned[k] / np.linalg.norm(turned[k])
        moved += int((np.abs(thick - 1) > 1e-4).sum())
    return moved
