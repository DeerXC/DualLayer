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
"""
import numpy as np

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
