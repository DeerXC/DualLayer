"""dress.py - clothes of other VRoid files put on a cooked figure (cook.py, [dress] of the look; docs/DESIGN.md 6.7).

The files lie beside the figure's own and are only read. Every VRoid figure hangs on the same joints, so a garment is carried over by
them: each vertex goes from its joints as its own file binds them to the joints of the same names as this figure binds them, by the
shares it hangs on them with. The cut stays VRoid's; its length, colours and drawn lines are numbers of the look.
What it does, in this order:
    off, keep       the figure's own clothes that go, and the boxes in which its skin stays; skin under cloth is never seen
    [[dress.crop]]  the upper half of a dress whose skirt is worn (skirt.py makes that anew)
    [[dress.take]]  a part of another file (`cloth`), called `name`; `skin`: a piece of the other body for a wider neck, which joins the
                    figure's own skin, as VRoid's bodies share one mesh and one layout of the picture
    [[dress.belt]]  a sash laid round anew, level and outside of all that lies under it
    [[dress.bow]]   the tie of the skirt, in a bow on the sash; its two ends swing
    [[dress.sleeve]] VRoid's round sleeves become the flat bags of a kimono, which the game hangs from the arms (render/Sleeve.h)
    [[dress.paint]] a new picture from the place of every texel on the figure at rest, so a line runs on across the seams of the picture
"""
import io
import math

import numpy as np
from PIL import Image, ImageFilter

import cast
import parting
from carry import quantized

BELT = 64                       # columns of a sash
SLEEVE = 0.075                  # metres: the radius of an arm in a wide sleeve as the hair feels it
RINGS = 9                       # rows of triangles from the rim of a sleeve's lining to its tip
LONG = 3.0                      # an arrow feather and the gap after it, to its width
FLAT = 0.48                     # metres: the side of a sleeve as it lies in the empty lower half of the picture
TIED = "Ribbon"                 # the springs of the ends of a bow (app/Cast.cpp OpenToTheAir)
TIE = 0.125                     # the share of a sash's picture that is kept for the bow on it
LAP = 0.10                      # metres: how round the front of the skirt is under them
SOLE = 0.16                     # metres: a shoe is set on the ground by what is lower than this


def bound(joint):
    """The joint as its mesh is bound to it, 4 x 4 for row vectors."""
    m = np.eye(4)
    m[:, :3] = joint["inverse"]
    return np.linalg.inv(m)


def number(cooked):
    return {j["name"]: k for k, j in enumerate(cooked["joints"])}


def of_material(cooked, name):
    """The triangles (n, 3) of the parts whose material's name holds `name`."""
    return cast.triangles(cooked, name)[0]


def boxed(cooked, tri, boxes):
    """Which triangles have their middle in one of `boxes`: (least and most of the distance to the side, least and most of the height)."""
    middle = cooked["positions"][tri].mean(1)
    side, up = np.abs(middle[:, 0]), middle[:, 1]
    return np.any([(side >= a) & (side <= b) & (up >= c) & (up <= d) for a, b, c, d in boxes], axis=0)


def keep_only(cooked, kept):
    """Leaves the triangles `kept` (a mask), and no vertex, part or material that nothing uses."""
    tri = cooked["indices"].reshape(-1, 3)
    parts, runs, first = [], [], 0
    for part in cooked["parts"]:
        run = np.arange(part["first"] // 3, (part["first"] + part["count"]) // 3)
        run = run[kept[run]]
        if len(run):
            parts.append({**part, "first": first, "count": 3 * len(run)})
            runs.append(tri[run])
            first += 3 * len(run)
    cooked["parts"] = parts
    cooked["indices"] = np.concatenate(runs).reshape(-1)
    parting.drop(cooked, np.setdiff1d(np.arange(len(cooked["positions"])), cooked["indices"]))
    used = sorted({p["material"] for p in parts})
    for part in parts:
        part["material"] = used.index(part["material"])
    cooked["materials"] = [cooked["materials"][k] for k in used]


def undress(cooked, off, keep):
    """Takes off the materials `off` and the skin outside the boxes `keep`."""
    tri = cooked["indices"].reshape(-1, 3)
    kept = np.ones(len(tri), bool)
    for name in off:
        cast.triangles(cooked, name)                                # an unknown name is an error
    for part in cooked["parts"]:
        run = slice(part["first"] // 3, (part["first"] + part["count"]) // 3)
        material = cooked["materials"][part["material"]]
        if any(name in material["name"] for name in off):
            kept[run] = False
        elif material["body"]:
            kept[run] = boxed(cooked, tri[run], keep) | (cooked["positions"][tri[run]].mean(1)[:, 1] > 1.40)    # and the scalp
    keep_only(cooked, kept)


def carried(cooked, other, vertices):
    """The vertices of `other` on this figure's joints: places, normals, weights (n, joints)."""
    slot, here = number(cooked), [bound(j) for j in cooked["joints"]]
    heir = []
    for j in other["joints"]:                                       # a joint that this figure lacks gives its share to the one it hangs from
        while j["name"] not in slot:
            j = other["joints"][j["parent"]]
        heir.append(slot[j["name"]])
    ways = []
    for j in other["joints"]:
        m = np.eye(4)
        m[:, :3] = j["inverse"]
        ways.append(m @ here[slot[j["name"]]] if j["name"] in slot else None)
    for k, j in enumerate(other["joints"]):
        if ways[k] is None:
            ways[k] = ways[j["parent"]]
    ids, share = other["joint_ids"][vertices], other["weights"][vertices] / 255.0
    way = (np.array(ways)[ids] * share[..., None, None]).sum(1)
    place = np.einsum("ni,nij->nj", np.c_[other["positions"][vertices], np.ones(len(vertices))], way)[:, :3]
    normal = np.einsum("ni,nij->nj", other["normals"][vertices], way[:, :3, :3])
    weights = np.zeros((len(vertices), len(slot)))
    for k in range(4):
        np.add.at(weights, (np.arange(len(vertices)), np.array(heir)[ids[:, k]]), share[:, k])
    return place, normal / np.linalg.norm(normal, axis=1, keepdims=True), weights


def append(cooked, material, place, normal, uv, weights, tri):
    """New vertices and triangles as the last run of `material`, whose part they join if it has one."""
    import cook
    ids, share = quantized(weights)
    index = (tri.reshape(-1) + len(cooked["positions"])).astype(np.uint32)
    more = {"positions": place, "normals": normal, "uvs": uv, "joint_ids": ids, "weights": share, "tangents": cook.tangents(place, normal, uv, tri.reshape(-1))}
    for key, rows in more.items():
        cooked[key] = np.concatenate((cooked[key], rows.astype(cooked[key].dtype)))
    part = next((p for p in cooked["parts"] if p["material"] == material), None)
    if part is None:
        part = {"material": material, "first": len(cooked["indices"]), "count": 0}
        cooked["parts"].append(part)
    end = part["first"] + part["count"]
    cooked["indices"] = np.concatenate((cooked["indices"][:end], index, cooked["indices"][end:]))
    part["count"] += len(index)
    for p in cooked["parts"]:
        p["first"] += len(index) if p is not part and p["first"] >= end else 0


def take(cooked, images, other, pictures, cloth, name="", within=None, skin=False, sole=False, **_):
    """[[dress.take]]: a part of another file. `within`: boxes as those of `keep`.
    `sole`: it is a shoe, whose sole goes to the ground."""
    tri = of_material(other, cloth)
    own = np.unique(tri)
    place, normal, weights = carried(cooked, other, own)
    tri = np.searchsorted(own, tri)
    if sole:
        place[:, 1] -= place[:, 1].min() * np.clip(1 - place[:, 1] / SOLE, 0, 1)
    if within is not None:
        middle = place[tri].mean(1)
        side, up = np.abs(middle[:, 0]), middle[:, 1]
        tri = tri[np.any([(side >= a) & (side <= b) & (up >= c) & (up <= d) for a, b, c, d in within], axis=0)]
    if skin:                                                        # what this body has is not drawn twice
        mine = cooked["positions"][of_material(cooked, "Body_00_SKIN")].mean(1)
        middle = place[tri].mean(1)
        tri = tri[np.array([((mine - m) ** 2).sum(1).min() > 1e-6 for m in middle])]
        material = next(k for k, m in enumerate(cooked["materials"]) if m["body"])
    else:
        source = other["materials"][cast.triangles(other, cloth)[1][0]]
        images.append(pictures[source["image"]])
        toon = {**source["toon"], "shade_image": len(images) - 1, "normal_image": -1, "emissive_image": -1, "emissive": [0.0, 0.0, 0.0],
                "matcap_image": -1, "matcap": [0.0, 0.0, 0.0], "outline_image": -1, "mask_image": -1}
        cooked["materials"].append({**source, "name": name, "image": len(images) - 1, "toon": toon})
        material = len(cooked["materials"]) - 1
    used, tri = np.unique(tri, return_inverse=True)
    append(cooked, material, place[used], normal[used], other["uvs"][own][used], weights[used], tri.reshape(-1, 3))
    return "%s: %d triangles of %s" % (name or "skin", len(tri.reshape(-1, 3)), cloth)


def smooth_normals(cooked, vertices, tri):
    """New normals of `vertices` after they have moved; those on one place, on the two sides of a seam of the picture, share one."""
    place = cooked["positions"].astype(float)
    face = np.cross(place[tri[:, 1]] - place[tri[:, 0]], place[tri[:, 2]] - place[tri[:, 0]])
    _, same = np.unique(np.round(place[vertices], 5), axis=0, return_inverse=True)
    total = np.zeros((same.max() + 1, 3))
    at = np.searchsorted(vertices, tri)
    for k in range(3):
        np.add.at(total, same.ravel()[at[:, k]], face)
    new = total[same.ravel()]
    new /= np.maximum(np.linalg.norm(new, axis=1, keepdims=True), 1e-12)
    old = cooked["normals"][vertices]
    cooked["normals"][vertices] = np.where((new * old).sum(1, keepdims=True) < 0, -new, new)


def crop(cooked, cloth, above):
    """[[dress.crop]]: what of `cloth` lies over the height `above` is cut off."""
    name = cooked["materials"][cast.triangles(cooked, cloth)[1][0]]["name"]
    kept = np.ones(len(cooked["indices"]) // 3, bool)
    for part in cooked["parts"]:
        if cooked["materials"][part["material"]]["name"] == name:
            run = slice(part["first"] // 3, (part["first"] + part["count"]) // 3)
            kept[run] = cooked["positions"][cooked["indices"].reshape(-1, 3)[run]].mean(1)[:, 1] < above
    keep_only(cooked, kept)
    return "%s: cut off over %.2f m" % (cloth, above)


def belt(cooked, cloth, low, high, clear, on):
    """[[dress.belt]]: a band of its own in the place of the sash `cloth`, from `low` to `high`, `clear` metres outside of what lies under it:
    the old sash and the cloths `on`. WHY not the old mesh: its edges ran up and down and in and out of both, and its few triangles bent every
    line painted on it. The way out is nearly the same at every height, as a wound sash is stiff; its edges turn in, which gives it a thickness."""
    old = np.unique(of_material(cooked, cloth))
    own = cooked["positions"][old].astype(float)
    middle = 0.5 * (own[:, 2].min() + own[:, 2].max())
    under = np.concatenate([own] + [cooked["positions"][np.unique(of_material(cooked, c))].astype(float) for c in on])
    under = under[(np.abs(under[:, 0]) < 0.18) & (under[:, 1] > low - 0.03) & (under[:, 1] < high + 0.01)]
    turns = np.linspace(0, 2 * math.pi, BELT + 1)
    a, r = np.arctan2(under[:, 0], under[:, 2] - middle), np.hypot(under[:, 0], under[:, 2] - middle)
    near = np.abs(np.angle(np.exp(1j * (a[None] - turns[:-1, None])))) < math.radians(12)
    levels = np.linspace(low, high, 5)
    wide = np.array([np.where(near & (np.abs(under[:, 1] - y) < 0.03), r[None], 0).max(1) for y in levels])
    wide = 0.3 * np.where(wide > 0, wide, wide.max(0)) + 0.7 * wide.max(0)
    for _ in range(3):
        wide = (np.roll(wide, 1, 1) + 2 * wide + np.roll(wide, -1, 1)) / 4
    # from the lower edge to the upper: the share of the height, and how far in from the face of it
    way = np.array([[0.015, 0.012], [0.0, 0.004], [0.03, 0.0007], [0.08, 0.0]] + [[k, 0.0] for k in (0.2, 0.35, 0.5, 0.65, 0.8, 0.92)]
                   + [[0.97, 0.0007], [1.0, 0.004], [0.985, 0.012]])
    place, uv = [], []
    for k, (t, deep) in enumerate(way):
        out = np.array([np.interp(low + t * (high - low), levels, w) for w in wide.T]) + clear - deep
        out = np.append(out, out[0])
        place.append(np.stack((out * np.sin(turns), np.full(BELT + 1, low + t * (high - low)), middle + out * np.cos(turns)), 1))
        uv.append(np.stack((turns / (2 * math.pi), np.full(BELT + 1, 1 - k / (len(way) - 1))), 1))
    place, uv = np.concatenate(place), np.concatenate(uv)
    # as the four nearest of the old sash hang
    far = ((place[:, None] - own[None]) ** 2).sum(2)
    dense = np.zeros((len(place), len(cooked["joints"])))
    for one in np.argsort(far, axis=1)[:, :4].T:
        for k in range(4):
            np.add.at(dense, (np.arange(len(place)), cooked["joint_ids"][old[one], k]), cooked["weights"][old[one], k] / 1020.0)
    ids, share = quantized(dense)
    first = len(cooked["positions"])
    more = {"positions": place, "normals": place - [0, 1, 0] * place, "tangents": np.zeros((len(place), 4)), "uvs": uv, "joint_ids": ids, "weights": share}
    more["normals"] /= np.linalg.norm(more["normals"], axis=1, keepdims=True)
    for key, value in more.items():
        cooked[key] = np.concatenate((cooked[key], value.astype(cooked[key].dtype)))
    a = first + (np.arange(BELT)[None] + (BELT + 1) * np.arange(len(way) - 1)[:, None]).ravel()
    tri = np.concatenate((np.stack((a, a + 1, a + BELT + 2), 1), np.stack((a, a + BELT + 2, a + BELT + 1), 1)))
    flat = of_material(cooked, cloth)
    if (np.cross(*(cooked["positions"][flat][:, k] - cooked["positions"][flat][:, 0] for k in (1, 2))) * cooked["normals"][flat[:, 0]]).sum() < 0:
        tri = tri[:, ::-1]                                          # wound as the file winds its triangles
    replace(cooked, cloth, tri)
    v = np.arange(first, first + len(place))
    smooth_normals(cooked, v, tri)
    import cook
    cooked["tangents"][v] = cook.tangents(cooked["positions"], cooked["normals"], cooked["uvs"], tri.reshape(-1))[v]
    keep_only(cooked, np.ones(len(cooked["indices"]) // 3, bool))
    return "%s: a band from %.2f to %.2f m" % (cloth, low, high)


def ribbon(path, across, wide, thick=0.003):
    """A band of cloth along the points `path`, `wide` metres at each, square to it along `across`: its corners row by row, four a row, their
    normals, its triangles, and for each corner (how far along it, how far across it). The two sides share no corner: each is lit as flat."""
    path, across = np.asarray(path, float), np.asarray(across, float) / np.linalg.norm(across)
    face = np.cross(np.gradient(path, axis=0), across)
    face /= np.linalg.norm(face, axis=1, keepdims=True)
    half = 0.5 * np.broadcast_to(np.asarray(wide, float), len(path))[:, None] * across
    rows = np.stack([path + s * half + n * face * thick / 2 for n in (1, -1) for s in (-n, n)], 1)
    normals = np.stack((face, face, -face, -face), 1)
    n = len(path)
    tri = [t for r in range(n - 1) for c in range(4) for a, b in [(4 * r + c, 4 * r + (c + 1) % 4)] for t in ((a, b, b + 4), (a, b + 4, a + 4))]
    where = np.stack((np.repeat(np.linspace(0, 1, n), 4), np.tile([0.0, 1.0, 1.0, 0.0], n)), 1)
    return rows.reshape(-1, 3), normals.reshape(-1, 3), np.array(tri), where


def bow(cooked, cloth, at, size, tail, wide, lean):
    """[[dress.bow]]: a bow on the band `cloth`, at `at` = [across, height]; its loops `size` metres long, its two ends `tail`, all of it `wide`
    metres wide. The ends hang along the skirt, `lean` metres out for each down, on springs of a name of their own (TIED), a chain for each, and
    lie on a capsule in the place of the skirt. Its picture is the strip of the band's that is kept for it (paint, tie)."""
    import cook
    tri = of_material(cooked, cloth)
    band = np.unique(tri)
    own = cooked["positions"][band].astype(float)
    front = own[:, 2] > 0.5 * (own[:, 2].min() + own[:, 2].max())
    near = band[front][np.argsort(((own[front][:, :2] - at) ** 2).sum(1))[:4]]
    normal = cooked["normals"][near].mean(0).astype(float) * [1, 0, 1]
    normal /= np.linalg.norm(normal)
    knot = np.array([at[0], at[1], cooked["positions"][near][:, 2].max() + 0.012])
    up = np.array([0.0, 1.0, 0.0])
    right = np.cross(up, normal)
    turn = np.linspace(0, math.pi * 2, 15)
    parts = []                                                      # (ribbon, the chain it hangs on)
    for s in (-1, 1):
        parts.append((ribbon([knot + right * s * size * 0.5 * (1 - math.cos(a)) + normal * 0.013 * math.sin(a) - up * size * 0.10 * (1 - math.cos(a)) for a in turn],
                             up + right * s * 0.16, [wide * (0.65 + 0.75 * math.sin(a / 2)) for a in turn]), None))
    parts.append((ribbon([knot + up * 0.55 * wide * math.cos(a) + normal * (0.012 * math.sin(a) + 0.004) for a in turn], right, wide * 0.7), None))
    joint = int(cooked["joint_ids"][near[0], 0])
    out = np.array([0.0, -1.0, 0.0]) + normal * lean
    middle = knot - normal * 0.002
    for s in (-1, 1):
        long = tail * (1.0 if s < 0 else 0.84)
        down = np.linspace(0, 1, 13)
        path = [middle + right * s * (0.012 + 0.045 * d) + out * long * d for d in down]
        ways = [path[4 * k] for k in range(4)]
        chain, parent = [], joint
        for k in range(3):                                          # a joint at every third of it, the next one its child
            head = np.eye(4)
            head[3, :3] = ways[k]
            local = head @ np.linalg.inv(bound(cooked["joints"][parent]))
            cooked["joints"].append({"parent": parent, "name": "Ribbon_%s_%d" % ("rl"[s > 0], k), "local": local[:, :3], "inverse": np.linalg.inv(head)[:, :3]})
            parent = len(cooked["joints"]) - 1
            chain.append({"joint": parent, "tail": [float(x) for x in ways[k + 1] - ways[k]], "hit_radius": 0.004, "stiffness": 0.10,
                          "gravity_power": 0.25, "gravity_dir": [0.0, -1.0, 0.0], "drag": 0.10})
        cooked["springs"].append({"name": TIED, "centre": 0, "colliders": [len(cooked["colliders"])], "joints": chain})
        parts.append((ribbon(path, right + up * s * 0.08, wide * (0.8 + 0.4 * down)), [c["joint"] for c in chain]))
    inward = np.linalg.inv(bound(cooked["joints"][joint]))
    ends = [np.append(middle + out * way - normal * (LAP + 0.005), 1) @ inward for way in (0.02, tail * 1.15)]
    cooked["colliders"].append({"joint": joint, "shape": cook.CAPSULE, "offset": [float(x) for x in ends[0][:3]],
                                "tail": [float(x) for x in ends[1][:3]], "radius": LAP})
    first = len(cooked["positions"])
    cooked["uvs"][band, 1] *= 1 - TIE
    more, tris = {k: [] for k in ("positions", "normals", "tangents", "uvs", "joint_ids", "weights")}, []
    for (p, n, tri_, where), hangs in parts:
        tris.append(tri_ + first + sum(len(x) for x in more["positions"]))
        ids, share = np.repeat(cooked["joint_ids"][near[:1]], len(p), 0), np.repeat(cooked["weights"][near[:1]], len(p), 0)
        if hangs:
            dense = np.zeros((len(p), len(cooked["joints"])))
            for k, row in enumerate(np.clip(where[:, 0] * 3 - 0.5, 0, 2)):
                low = min(int(row), 1)
                dense[k, hangs[low]], dense[k, hangs[low + 1]] = 1 - (row - low), row - low
            ids, share = quantized(dense)
        for key, value in zip(more, (p, n, np.zeros((len(p), 4)), np.stack((0.02 + 0.9 * where[:, 0], 1 - TIE * (0.85 - 0.7 * where[:, 1])), 1), ids, share)):
            more[key].append(value)
    for key, value in more.items():
        cooked[key] = np.concatenate((cooked[key], np.concatenate(value).astype(cooked[key].dtype)))
    new = np.concatenate(tris)
    wound = lambda t: (np.cross(*(cooked["positions"][t][:, k] - cooked["positions"][t][:, 0] for k in (1, 2))) * cooked["normals"][t].sum(1)).sum()
    if wound(new) * wound(tri) < 0:
        new = new[:, ::-1]                                          # as the file winds its triangles
    replace(cooked, cloth, np.concatenate((tri, new)))
    v = np.arange(first, len(cooked["positions"]))
    cooked["tangents"][v] = cook.tangents(cooked["positions"], cooked["normals"], cooked["uvs"], new.reshape(-1))[v]
    return "%s: a bow of %d triangles" % (cloth, len(new))


def arrows(place, size):
    """How much of the light colour of a pattern of arrow feathers lies at each `place`. WHY the columns go down and not along the arm: a kimono's
    sleeve is a straight width of the same cloth as its body, with the yarn hanging. So the columns of both are counted on from the middle."""
    side = np.abs(place[..., 0])
    down = np.where(side > 0.19, place[..., 2] + 1.0, place[..., 1])
    column = np.floor(side / size + 0.5)
    inside = np.abs(side / size + 0.5 - column - 0.5) * 2           # 0 at the shaft, 1 at the edge of the column
    way = np.where(column % 2 == 0, 1, -1) * down / (size * LONG) + inside * 0.5 / LONG * 1.2 + 0.5 * (column % 2)
    return cover((0.25 - np.abs(way % 1.0 - 0.5)) * size * LONG, 0.0008) * cover((0.94 - inside) * size / 2, 0.0008)


def mouths(cooked, cloth):
    """The covers of the sleeves' ends: VRoid closes a wide sleeve by triangles that all meet in one point round the hand. Returns those
    triangles and the vertices that lie on the two points."""
    tri = of_material(cooked, cloth)
    place = cooked["positions"].astype(float)
    _, same = np.unique(np.round(place, 5), axis=0, return_inverse=True)
    corners = same.ravel()[tri]
    out = np.abs(place[tri][..., 0]).max()
    far = np.abs(place[tri].mean(1)[:, 0]) > 0.75 * out
    ends = np.nonzero(np.bincount(corners[far].ravel()) >= 12)[0]
    if len(ends) != 2:
        raise ValueError("%s has no covers in its two sleeves" % cloth)
    fan = tri[np.isin(corners, ends).any(1)]
    return fan, np.unique(fan)[np.isin(same.ravel()[np.unique(fan)], ends)]


def split(cooked, cloth, chosen):
    """Every edge of `cloth` between two vertices of the mask `chosen` is halved: finer cloth there, and no gap to the rest."""
    tri = of_material(cooked, cloth)
    edges = np.sort(np.concatenate((tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]])), axis=1)
    edges = np.unique(edges[chosen[edges].all(1)], axis=0)
    first = len(cooked["positions"])
    middle = {tuple(e): first + k for k, e in enumerate(edges.tolist())}
    dense = np.zeros((len(edges), len(cooked["joints"])))
    for end in (0, 1):
        for k in range(4):
            np.add.at(dense, (np.arange(len(edges)), cooked["joint_ids"][edges[:, end], k]), cooked["weights"][edges[:, end], k] / 510.0)
    ids, share = quantized(dense)
    for key in ("positions", "normals", "tangents", "uvs", "joint_ids", "weights"):
        more = {"joint_ids": ids, "weights": share}.get(key)
        more = 0.5 * (cooked[key][edges[:, 0]].astype(float) + cooked[key][edges[:, 1]]) if more is None else more
        cooked[key] = np.concatenate((cooked[key], more.astype(cooked[key].dtype)))
    out = []
    for a, b, c in tri.tolist():
        for _ in range(3):                                          # turned until the edges that are halved come first
            ab, bc, ca = (middle.get((min(e), max(e))) for e in ((a, b), (b, c), (c, a)))
            if (ab is not None and ca is None) or (ab is None) == (bc is None) == (ca is None):
                break
            a, b, c = b, c, a
        if ab is None:
            out.append((a, b, c))
        elif bc is None:
            out += [(a, ab, c), (ab, b, c)]
        elif ca is None:
            out += [(ab, b, bc), (a, ab, bc), (a, bc, c)]
        else:
            out += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
    replace(cooked, cloth, np.array(out))


def replace(cooked, cloth, tri):
    """`tri` in the place of the triangles of `cloth`, as the last run."""
    name = cooked["materials"][cast.triangles(cooked, cloth)[1][0]]["name"]
    part = next(p for p in cooked["parts"] if cooked["materials"][p["material"]]["name"] == name)
    cooked["indices"] = np.delete(cooked["indices"], np.arange(part["first"], part["first"] + part["count"]))
    for p in cooked["parts"]:
        p["first"] -= part["count"] if p["first"] > part["first"] else 0
    part["first"], part["count"] = len(cooked["indices"]), tri.size
    cooked["indices"] = np.concatenate((cooked["indices"], tri.reshape(-1).astype(np.uint32)))


def last(cooked, chosen):
    """The vertices of the mask `chosen` moved to the end: the game reads the cloth it moves as one run."""
    order = np.concatenate((np.nonzero(~chosen)[0], np.nonzero(chosen)[0]))
    new = np.empty(len(order), np.int64)
    new[order] = np.arange(len(order))
    for key in ("positions", "normals", "tangents", "uvs", "joint_ids", "weights"):
        cooked[key] = cooked[key][order]
    cooked["indices"] = new[cooked["indices"]].astype(np.uint32)
    for expression in cooked["expressions"]:
        expression["moves"] = [(int(new[v]), d) for v, d in expression["moves"]]


def rings(cooked, cloth, tri, ends):
    """The triangles of the lining, each from the rim to the tip, are cut across into RINGS rows, and go to the end of `tri`. WHY: only a
    vertex goes with the cloth, and one long triangle stood through the sleeve where that was bent. The number of new vertices."""
    inside = np.isin(tri, ends).any(1)
    fan = np.array([np.roll(t, -k) for t, k in zip(tri[inside], np.isin(tri[inside], ends).argmax(1))])
    ways = np.unique(np.concatenate((fan[:, [1, 0]], fan[:, [2, 0]])), axis=0)
    first = len(cooked["positions"])
    rows = {}                                                       # from the rim: its own vertex, those between, the tip
    for n, (rim, tip) in enumerate(ways.tolist()):
        rows[rim, tip] = [rim, *range(first + n * (RINGS - 1), first + (n + 1) * (RINGS - 1)), tip]
    t = np.tile(np.arange(1, RINGS) / RINGS, len(ways))[:, None]
    a, b = np.repeat(ways[:, 0], RINGS - 1), np.repeat(ways[:, 1], RINGS - 1)
    more = {key: cooked[key][a] * (1 - t) + cooked[key][b] * t for key in ("positions", "normals", "tangents", "uvs")}
    more["joint_ids"], more["weights"] = cooked["joint_ids"][a], cooked["weights"][a]                    # both ends are wholly the sleeve's
    for key, value in more.items():
        cooked[key] = np.concatenate((cooked[key], value.astype(cooked[key].dtype)))
    out = []
    for tip, one, other in fan.tolist():
        l, r = rows[one, tip], rows[other, tip]
        out += [q for k in range(RINGS - 1) for q in ((l[k + 1], l[k], r[k]), (l[k + 1], r[k], r[k + 1]))] + [(tip, l[-2], r[-2])]
    replace(cooked, cloth, np.concatenate((tri[~inside], np.array(out))))
    return len(t)


def sleeves(cooked, cloth, start, eases, drop, over, thick, deep):
    """[[dress.sleeve]]: VRoid's sleeve is a tube that widens to a round mouth. A kimono's is a flat bag. From `start` metres out on the arm,
    over `eases`, each cross-section is laid out anew: from `over` metres over the arm's axis to `drop` under it (the way the
    figure's back lies at rest), half as thick as `thick` says, at the arm and at the lower edge. The cover of the mouth is drawn
    `deep` metres in toward the elbow, so that it is the inside and the arm comes out of it. The vertices go to the end and hang on
    a joint and a spring of a name of their own for each side, by which the game finds them (render/Sleeve.h)."""
    import cook
    fan, ends = mouths(cooked, cloth)
    cooked["linings"] = [np.roll(uv, -k, 0) for uv, k in zip(cooked["uvs"][fan], np.isin(fan, ends).argmax(1))]    # the tip first
    pole = np.zeros(len(cooked["positions"]), bool)
    pole[ends] = True
    own = np.zeros(len(pole), bool)
    own[np.unique(of_material(cooked, cloth))] = True
    split(cooked, cloth, own & ~pole & (np.abs(cooked["positions"][:, 0]) > start - 0.02))
    own = np.zeros(len(cooked["positions"]), bool)
    own[np.unique(of_material(cooked, cloth))] = True
    chosen = own & (np.abs(cooked["positions"][:, 0]) > start)
    last(cooked, chosen)
    tri = of_material(cooked, cloth)
    v = np.nonzero(np.arange(len(chosen)) >= len(chosen) - chosen.sum())[0]
    fan, ends = mouths(cooked, cloth)
    slot = number(cooked)
    place = cooked["positions"].astype(float)
    elbows = {side: bound(cooked["joints"][slot[side + "LowerArm"]])[3, :3] for side in ("left", "right")}
    dense = np.zeros((len(v), len(cooked["joints"]) + 2))
    for k in range(4):
        np.add.at(dense, (np.arange(len(v)), cooked["joint_ids"][v, k]), cooked["weights"][v, k] / 255.0)
    for n, side in enumerate(("left", "right")):
        elbow = elbows[side]
        mine = v[(np.sign(place[v, 0]) == np.sign(elbow[0])) & ~np.isin(v, ends)]
        out, up, back = np.abs(place[mine, 0]), place[mine, 1], elbow[2] - place[mine, 2]
        steps = [x for x in np.linspace(start, out.max(), 24) if (np.abs(out - x) < 0.02).any()]
        edge = [[f(q[np.abs(out - x) < 0.02]) for x in steps] for q, f in ((up, np.min), (up, np.max), (back, np.min), (back, np.max))]
        low, high, ahead, behind = (np.interp(out, steps, np.array(e)) for e in edge)
        s, c = (up - 0.5 * (low + high)) / (0.5 * (high - low)), (back - 0.5 * (ahead + behind)) / (0.5 * (behind - ahead))
        far = np.maximum(np.hypot(s, c), 1e-6)
        s, c, far = s / far, c / far, np.where(far > 0.93, 1.0, np.minimum(far, 1.0))
        t = np.clip((out - start) / eases, 0, 1)
        t = t * t * (3 - 2 * t)
        down = np.clip((0.5 * (1 + far * c) - 0.08) / 0.84, 0, 1)       # the edges run straight, whatever ring a vertex is of
        flat = np.interp(down, (0.0, 0.3, 1.0), (thick[0], thick[0], thick[1])) * np.sign(s) * np.abs(s) ** 0.6 * far
        place[mine, 1] += t * (elbow[1] + flat - up)
        place[mine, 2] = elbow[2] - (back + t * (-over + down * (drop + over) - back))
        point = v[(np.sign(place[v, 0]) == np.sign(elbow[0])) & np.isin(v, ends)]
        place[point] = [np.sign(elbow[0]) * (out.max() - deep), elbow[1], elbow[2]]
        every = np.concatenate((mine, point))
        at = np.searchsorted(v, every)
        free = np.maximum(np.concatenate((t, np.ones(len(point)))), 1.5 / 255)
        head = bound(cooked["joints"][slot[side + "LowerArm"]])
        new = len(cooked["joints"])
        cooked["joints"].append({"parent": slot[side + "LowerArm"], "name": "Sleeve_" + side, "local": np.vstack((np.eye(3), np.zeros(3))),
                                 "inverse": np.linalg.inv(head)[:, :3]})
        tail = np.array([0.0, 0.0, -drop]) @ np.linalg.inv(head[:3, :3])
        cooked["springs"].append({"name": "Sleeve" + side.capitalize(), "centre": 0, "colliders": [], "joints": [
            {"joint": new, "tail": [float(x) for x in tail], "hit_radius": 0.0, "stiffness": 1.0, "gravity_power": 0.0,
             "gravity_dir": [0.0, -1.0, 0.0], "drag": 0.5}]})
        for name in ("UpperArm", "LowerArm"):                       # the hair lies on the sleeve and does not hang through it
            arm = cooked["joints"][slot[side + name]]
            end = bound(cooked["joints"][slot[side + ("LowerArm" if name == "UpperArm" else "Hand")]])[3]
            tail = (end @ np.linalg.inv(bound(arm)))[:3]
            for s in cooked["springs"]:
                if s["name"] == "Hair":
                    s["colliders"] = [*s["colliders"], len(cooked["colliders"])]
            cooked["colliders"].append({"joint": slot[side + name], "shape": cook.CAPSULE, "offset": [0.0, 0.0, 0.0], "tail": [float(x) for x in tail],
                                        "radius": SLEEVE})
        dense[at] *= (1 - free)[:, None]
        dense[at, new] = free
    cooked["positions"][:] = place
    # three for the arms, as the fourth is the sleeve's own; the bytes of a free share are kept over 0
    own = dense[:, -2:].copy()
    dense[:, -2:] = 0
    order = np.argsort(-dense, axis=1)
    np.put_along_axis(dense, order[:, 3:], 0.0, 1)
    dense *= ((1 - own.sum(1)) / np.maximum(dense.sum(1), 1e-9))[:, None]
    dense[:, -2:] = own
    cooked["joint_ids"][v], cooked["weights"][v] = quantized(dense)
    v = np.arange(v[0], v[0] + len(v) + rings(cooked, cloth, tri, ends))
    place = cooked["positions"].astype(float)
    tri = of_material(cooked, cloth)
    inside = np.zeros(len(tri), bool)
    inside[-len(cooked["linings"]) * (2 * RINGS - 1):] = True
    cloths = tri[~inside & np.isin(tri, v).any(1)]
    smooth_normals(cooked, np.unique(cloths), cloths)
    alone = np.setdiff1d(np.unique(tri[inside]), np.unique(tri[~inside]))
    lining = tri[inside]
    face = np.cross(place[lining[:, 1]] - place[lining[:, 0]], place[lining[:, 2]] - place[lining[:, 0]])
    total = np.zeros((len(place), 3))
    for k in range(3):
        np.add.at(total, lining[:, k], face)
    cooked["normals"][alone] = total[alone] / np.maximum(np.linalg.norm(total[alone], axis=1, keepdims=True), 1e-12)
    uv = cooked["uvs"]
    used = tri[np.isin(tri, v).any(1)]
    cooked["tangents"][v] = cook.tangents(cooked["positions"], cooked["normals"], uv, used.reshape(-1))[v]
    spread(cooked, cloth, start)
    return "%s: two sleeves of %d vertices, %.2f m deep" % (cloth, len(v), drop)


def spread(cooked, cloth, start):
    """The two sides of the sleeves laid flat in the lower half of the picture, left over right as they are alike. WHY: in the template a
    sleeve has a strip of 0.2 of the height, drawn out over its depth, and an edge painted on it was a saw."""
    import cook
    tri = of_material(cooked, cloth)
    place = cooked["positions"].astype(float)
    own = (np.abs(place[tri][..., 0]) > start).all(1)
    own[-len(cooked["linings"]) * (2 * RINGS - 1):] = False         # the inside keeps its place
    face = np.cross(place[tri[:, 1]] - place[tri[:, 0]], place[tri[:, 2]] - place[tri[:, 0]])
    turned = (face * cooked["normals"][tri[:, 0]]).sum(1) < 0
    under = (face[:, 1] < 0) ^ turned
    patch = np.where(own, 1 + under, 0)
    count = len(place)
    new, seen, more = tri.copy(), {}, []
    for n, (row, p) in enumerate(zip(tri.tolist(), patch.tolist())):
        if p:
            for c, v in enumerate(row):
                if (v, p) not in seen:
                    seen[v, p] = count + len(more)
                    more.append((v, p))
                new[n, c] = seen[v, p]
    old, p = np.array(more).T
    for key in ("positions", "normals", "tangents", "uvs", "joint_ids", "weights"):
        cooked[key] = np.concatenate((cooked[key], cooked[key][old]))
    at = np.arange(count, count + len(old))
    across = (np.abs(place[old, 0]) - start) / FLAT
    down = (place[old, 2].max() - place[old, 2]) / FLAT
    cooked["uvs"][at] = np.stack((0.005 + 0.5 * (p - 1) + 0.49 * across, 0.505 + 0.49 * down), 1)
    replace(cooked, cloth, new)
    cooked["tangents"][at] = cook.tangents(cooked["positions"], cooked["normals"], cooked["uvs"], new.reshape(-1))[at]
    parting.drop(cooked, np.setdiff1d(old, new))


# ---- the pictures

def rgb(colour):
    return np.array([int(colour[k:k + 2], 16) for k in (0, 2, 4)], float)


def cover(distance, soft=0.0015):
    """1 where `distance` is over 0, with an edge `soft` metres wide."""
    return np.clip(distance / soft + 0.5, 0, 1)


def lay(picture, colour, share):
    return picture * (1 - share[..., None]) + rgb(colour) * share[..., None]


def light(picture, size, amount):
    """The drawn folds of a picture alone: its light over the soft mean of it."""
    grey = Image.fromarray(picture[..., :3]).resize((size, size), Image.LANCZOS).convert("L")
    near = np.asarray(grey.filter(ImageFilter.GaussianBlur(size / 22))).astype(float) + 8
    return np.clip(1 + amount * ((np.asarray(grey).astype(float) + 8) / near - 1), 0.86, 1.08)


def png(picture):
    data = io.BytesIO()
    Image.fromarray(picture).save(data, "PNG")
    return data.getvalue()


def slopes(share, amount):
    """The normal map of drawn folds: what is drawn lighter stands higher. Green points up the picture, as glTF has it."""
    soft = np.exp(-(np.arange(-4, 5) / 1.6) ** 2 / 2)
    high = share.astype(float)
    for axis in (0, 1):
        high = sum(w * np.roll(high, k, axis) for w, k in zip(soft / soft.sum(), range(-4, 5)))
    down, right = np.gradient(high * amount * 100)
    n = np.dstack((-right, down, np.ones_like(high)))
    return np.round((n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5) * 255).astype(np.uint8)


def silk(size=128):
    """The lit sphere of a soft silk, looked up by the way a surface is turned to the eye: threads run round the body, so the gleam is a
    band drawn out sideways under the light from above, and the far edges catch a little of the sky."""
    y, x = np.mgrid[1:-1:size * 1j, -1:1:size * 1j]
    band = np.exp(-((y - 0.42 + 0.25 * x * x) / 0.20) ** 2) * np.exp(-(x / 0.75) ** 2)
    edge = np.clip((np.hypot(x, y) - 0.72) / 0.28, 0, 1) ** 2 * np.clip(0.55 + 0.45 * y, 0, 1)
    return np.repeat(np.round(255 * np.clip(band + 0.15 * edge, 0, 1) ** (1 / 2.2)).astype(np.uint8)[..., None], 3, 2)


def paint(cooked, images, load, cloth, size, colour, folds=None, cuffs=(), line=None, under=None, lining=None, wraps=(), drape=0.0, weave=0.0, relief=0.0, sheen=None, pattern=None, lower=None, tie=None):
    """[[dress.paint]]: `colour` (sRGB, hex) all over, and over it
    cuffs = [[at, colour], ..]                         from so far out on the arm, metres, each a band to the mouth of the sleeve
    line = [thick, colour]                             a line round the middle, for a sash
    folds = [file, cloth, amount]                      the folds drawn on the same template of another file
    under = [file, cloth, colour]                      where that template's picture is cut out at the neck: the collar worn under
    lining = [colour, share]                           the inside of the sleeves, darker by that share at its depth
    wraps = [share, ..]                                the heights at which a wound sash lies over its last turn
    drape = amount                                     the soft folds of a hanging sleeve, from the arm down, deeper toward its lower edge
    pattern = [colour, size, share]                    arrow feathers `size` metres wide
    lower = [height, colour]                           the lower share of a sash in another colour: the band of the skirt
    tie = [colour, colour]                             the cloth of the bow on a sash, and of the line along its two edges
    weave = amount                                     the stripes of the yarn, tone in tone, along the arm's cloth as it lies on the loom
    relief = amount                                    the drawn folds as a normal map too, so that they turn with the light
    sheen = [r, g, b]                                  the gleam of silk, a lit sphere's picture times this colour (linear)"""
    index = cooked["materials"][cast.triangles(cooked, cloth)[1][0]]["image"]
    old = Image.open(io.BytesIO(images[index][0])).convert("RGBA").resize((size, size), Image.LANCZOS)
    tri = of_material(cooked, cloth)
    place = np.full((size, size, 3), np.nan)
    for r, c, v in cast.raster(cooked["uvs"][tri] * size, cooked["positions"][tri].astype(float), (size, size)):
        place[r, c] = v
    if tie:
        place[int((1 - TIE) * size):] = np.nan                      # the bow, which hangs below the sash
    seen = ~np.isnan(place[..., 0])
    place = np.nan_to_num(place)
    side, up = np.abs(place[..., 0]), place[..., 1]
    out = np.ones((size, size, 3)) * rgb(colour)
    if pattern:
        out = lay(out, pattern[0], pattern[2] * arrows(place, pattern[1]))
    if lower:
        edge = up[seen].min() + lower[0] * np.ptp(up[seen])
        out = lay(out, lower[1], cover(edge - up, 0.0008))
    for at, tint in cuffs:
        out = lay(out, tint, cover(side - at))
    if line:
        out = lay(out, line[1], cover(line[0] - np.abs(up - up[seen].min() - (line[2] if len(line) > 2 else 0.5) * np.ptp(up[seen]))))
    share = np.ones((size, size))
    for k, at in enumerate(wraps):
        low, tall = up[seen].min(), np.ptp(up[seen])
        turn = np.arctan2(place[..., 0], place[..., 2])
        over = up - low - tall * (at + 0.025 * np.sin(turn + 2.1 * k))
        share = share * (1 - 0.30 * np.exp(-np.abs(over) / 0.0035) * (over < 0)) * (1 + 0.10 * np.exp(-np.abs(over) / 0.0030) * (over >= 0))
    if folds:
        other, pictures = load(folds[0])
        share = light(cast.picture(pictures, other["materials"][cast.triangles(other, folds[1])[1][0]]["image"]), size, folds[2])
        share[int(0.46 * size):] = 1                                # below lies the other half of that robe
    if drape:
        # rays from the shoulder's end of the sleeve, uneven as folds are: three waves whose lengths share no measure
        down = np.clip(-place[..., 2] / 0.35, 0, 1)
        ray = (side - 0.16) / (0.6 + 0.4 * down)
        wave = (np.sin(ray * 71) + 0.7 * np.sin(ray * 113 + 1.3) + 0.5 * np.sin(ray * 43 + 0.4)) / 2.2
        share = share * (1 + drape * np.where(wave < 0, 1.4, 0.5) * wave * np.sqrt(down) * np.clip((side - 0.2) / 0.08, 0, 1))
    if weave:
        share = share * (1 + weave * np.sin(2 * math.pi * side / 0.011) * np.where(np.sin(2 * math.pi * side / 0.044) > 0, 1, 0.3))
    if under:
        other, pictures = load(under[0])
        hole = Image.fromarray(cast.picture(pictures, other["materials"][cast.triangles(other, under[1])[1][0]]["image"])[..., 3])
        v, u = np.mgrid[0:size, 0:size] / size
        # softened before it is cut: the drawn edge is a stair of small steps
        soft = np.asarray(hole.resize((size, size), Image.LANCZOS).filter(ImageFilter.GaussianBlur(size / 200))).astype(float) / 255
        near = (np.abs(u - 0.5) < 0.05) & (v > 0.19) & (v < 0.36)
        hole = np.clip((0.55 - soft) * 8 + 0.5, 0, 1) * near
        out = lay(out, under[2], hole)
        share = share * (1 - hole) + hole * (1 - 0.22 * np.clip(soft / 0.45, 0, 1))         # the robe lies over it and shades it
    if lining:
        # WHY the gaps too: they lie in the picture as the teeth of a saw, and beside a tip a texel of the gap is seen
        teeth = [uv * size for uv in cooked["linings"]]
        gaps = [np.stack((tip, foot, tip + foot - other)) for tip, *feet in teeth for foot, other in (feet, feet[::-1])]
        depth = [[1, 0, 0]] * len(teeth) + [[1, 0, 1]] * len(gaps)
        for r, c, v in cast.raster(teeth + gaps, np.array(depth, float)[..., None], (size, size)):
            out[r, c] = rgb(lining[0]) * (1 - lining[1] * np.clip(v * 1.6, 0, 1))
            share[r, c] = 1
    if tie:
        across = np.abs((np.arange(size) + 0.5) / size - 1 + TIE / 2) / (0.35 * TIE)            # 0 along its middle, 1 at its edge
        strip = np.arange(size) > (1 - TIE) * size
        out[strip] = lay(np.ones((size, size, 3)) * rgb(tie[0]), tie[1], cover((np.abs(across - 0.82) < 0.10)[:, None] * 0.004 - 0.002 + np.zeros((size, size))))[strip]
        share[strip] = 1
    out = np.clip(out * share[..., None], 0, 255)
    out = cast.past_seams(cooked, cloth, out, 6)
    data = io.BytesIO()
    alpha = np.array(old)[..., 3]
    alpha[0 if line else size // 2:] = 255                          # below lie the sides of the sleeves (spread)
    Image.fromarray(np.dstack((out, alpha))).save(data, "PNG")
    images[index] = (data.getvalue(), "png")
    for m in cooked["materials"]:
        if m["image"] == index and relief:
            m["toon"]["normal_image"], m["toon"]["normal_scale"] = len(images), 1.0
        if m["image"] == index and sheen:
            m["toon"]["matcap_image"], m["toon"]["matcap"] = len(images) + bool(relief), list(sheen)
    if relief:
        images.append((png(slopes(share, relief * size / 1024)), "png"))
    if sheen:
        images.append((png(silk()), "png"))


def add(cooked, images, table, load):
    """Dresses the figure by the table [dress]; `load`: (cooked, images) of a file beside the figure's own. Returns the lines to print."""
    unknown = set(table) - {"off", "keep", "crop", "take", "belt", "bow", "sleeve", "paint"}
    if unknown:
        raise ValueError("[dress]: no such key: " + ", ".join(sorted(unknown)))
    undress(cooked, table["off"], table["keep"])
    lines = [crop(cooked, **t) for t in table.get("crop", [])]
    for t in table.get("take", []):
        other, pictures = load(t["file"], t.get("scale", 1.0))
        lines.append(take(cooked, images, other, pictures, **t))
    lines += [belt(cooked, **t) for t in table.get("belt", [])]
    lines += [bow(cooked, **t) for t in table.get("bow", [])]
    lines += [sleeves(cooked, **t) for t in table.get("sleeve", [])]
    for t in table.get("paint", []):
        paint(cooked, images, load, **t)
    cooked.pop("linings", None)
    return lines
