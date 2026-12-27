"""animals.py - bakes the cats and the gull of art/animals into data/animals/NAME.dls, the skin files that the people have too (tools/skin/cook.py).

    python tools/art/animals.py [cat_red ...]

One to two minutes for each. Every file has the same joints of scene/Animals.h in their order, so that a pose fits any of them; those that an animal has not
carry nothing. Needs numpy and scikit-image.
"""
import argparse
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "art" / "animals"), str(ROOT / "tools" / "skin")]
import cat  # noqa: E402
import cook  # noqa: E402
import gull  # noqa: E402
from form import Skin, any_of, wing  # noqa: E402

JOINTS = ["body", "head", "folded", "legs", "left_inner", "left_outer", "right_inner", "right_outer", "tail1", "tail2", "tail3", "tail4",
          "left_ear", "right_ear", "left_eye", "right_eye", "lids", "leg", "paw"]
SHADE = 0.6  # the colour where the light does not reach, of the lit one


class Body:
    """Pieces of skin, each with its points' normals and joints, gathered by colour."""

    def __init__(self, joints):
        self.rest = {j: joints.get(j, ("body", joints["body"][1])) for j in JOINTS}
        self.points, self.faces, self.count = [], {}, 0

    def add(self, mesh, weights, tones):
        """tones: the ground colour, then those of the fields that the mesh was painted with; None: what is there is taken away."""
        v, n, f, tone = mesh
        for k, colour in enumerate(tones):
            if colour and (tone == k - 1).any():
                self.faces.setdefault(colour, []).append(f[tone == k - 1] + self.count)
        self.points.append(np.hstack([v, n, weights]))
        self.count += len(v)

    def skin(self, form, triangles, ground, colours=(), blend=0.012, within=None):
        """colours: a field and the colour of where it is less than 0, each over those before it."""
        mesh = form.mesh(triangles, [field for field, _ in colours], within)
        self.add(mesh, form.hold(mesh[0], JOINTS, blend), [ground] + [c for _, c in colours])

    def sheet(self, rows, triangles, side, joint, above, below, colours):
        for ground, (v, n, f, tone) in zip((above, below), wing(rows, triangles, [field for field, _ in colours])):
            mirrored = np.array([side, 1.0, 1.0])
            self.add((v * mirrored, n * mirrored, f if side > 0 else f[:, [0, 2, 1]], tone), held(len(v), joint), [ground] + [c for _, c in colours])

    def write(self, path):
        p = np.vstack(self.points)
        parts, materials, first = [], [], 0
        order = []
        for colour, faces in self.faces.items():
            faces = np.vstack(faces)
            base = np.array([(int(colour[i:i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4)])
            m = cook.read_material({"pbrMetallicRoughness": {"baseColorFactor": [*base, 1.0]}}, {})
            m["toon"].update(mtoon=True, shade=list(SHADE * base))
            parts.append({"material": len(materials), "first": first, "count": faces.size})
            materials.append(m)
            first += faces.size
            order.append(faces)
        used, index = np.unique(np.vstack(order), return_inverse=True)
        p = p[used]
        n = p[:, 3:6] / np.maximum(np.linalg.norm(p[:, 3:6], axis=1, keepdims=True), 1e-9)
        ids = np.argsort(-p[:, 6:], axis=1)[:, :4]
        share = np.take_along_axis(p[:, 6:], ids, axis=1)
        share = cook.quantize_weights(share / share.sum(axis=1, keepdims=True))
        ids[share == 0] = 0
        t = np.cross(n, np.where(np.abs(n[:, 1:2]) < 0.9, (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)))
        t = np.hstack([t / np.linalg.norm(t, axis=1, keepdims=True), np.ones((len(t), 1))])
        joints = []
        for name in JOINTS:
            parent, at = self.rest[name]
            local, inverse = np.vstack([np.eye(3), at]), np.vstack([np.eye(3), -np.asarray(at, float)])
            if name != "body":
                local[3] -= self.rest[parent][1]
            joints.append({"name": name, "parent": -1 if name == "body" else JOINTS.index(parent), "local": local, "inverse": inverse})
        cook.write_dls({"joints": joints, "materials": materials, "parts": parts, "positions": p[:, :3], "normals": n, "tangents": t, "uvs": np.zeros((len(p), 2)),
                        "joint_ids": ids.astype(np.uint8), "weights": share, "indices": index.reshape(-1).astype(np.uint32), "face_joint": -1, "face_centre": (0, 0, 0),
                        "expressions": [], "springs": [], "colliders": [], "look": {"type": 0, "offset": (0, 0, 0), "maps": [(90.0, 10.0)] * 4}}, path, [])
        return len(index.reshape(-1)) // 3, len(parts)


def held(count, joint):
    """The weights of `count` points that go with one joint."""
    weights = np.zeros((count, len(JOINTS)))
    weights[:, JOINTS.index(joint)] = 1.0
    return weights


def make_cat(name):
    rests, shares, ground, stripes, white, inner, nose, iris, dark = cat.CATS[name]
    at, joints, masses, line, whites, back = rests()
    h = cat.Head(at, shares)
    joints.update(body=(None, (0, 0, 0)), lids=("head", tuple(cat.eye_at(h, 0.0))))
    for s, side in ((-1.0, "left"), (1.0, "right")):
        joints[side + "_eye"] = ("head", tuple(cat.eye_at(h, s)))
        joints[side + "_ear"] = ("head", tuple(h.at + (s * .052 * h.ears[0], .040, -.010)))
    body = Body(joints)
    bands, tip = cat.rings(line)
    coat = [(any_of(*back, cat.brow(h)), stripes), (any_of(cat.muzzle(h), *whites), white)] if stripes else []
    paw = [m for m in masses if m[0] in ("leg", "paw")]  # a skin of its own that goes into the breast: joined to the other paw it would pull that along
    whole = Skin([m for m in masses if m[0] not in ("leg", "paw")] + cat.face(h))
    body.skin(whole, 5600, ground, coat + [(cat.ears(h), inner), (cat.hole(h), None), (cat.snout(h, -.0015), None)], 0.016)
    fine, reach = Skin(whole.masses, .0016), np.array((.044, .034, .034))  # the same surface once more, finer: no seam is seen between the two
    middle, edge = h.at + (0, -.0370, .0660 + h.snout), cat.snout(h)
    body.skin(fine, 2200, ground, coat + [(cat.hole(h), None), (lambda p: -edge(p), None)], 0.016, (middle - reach, middle + reach))
    if paw:
        body.skin(Skin(paw), 420, ground, [(any_of(*whites[1:]), white)])
    body.skin(cat.mouth(h, whole), 360, cat.MOUTH if stripes else inner)
    for piece, colour in ((cat.nose(h, whole), nose), (cat.whiskers(h, whole), white or cat.SLIT)):
        body.add(piece, held(len(piece[0]), "head"), [colour])
    body.skin(Skin(cat.ways(line)), 900, ground, [(bands, stripes), (tip, stripes)] if stripes else [], 0.045)
    for s in cat.SIDES:
        body.skin(cat.eye(h, s), 460, iris, [(cat.shade(h, s), dark), (cat.pupil(h, s), cat.PUPIL), (cat.gleams(h, s), cat.GLEAM)])
        edge = cat.lids(h, s, whole)
        body.add(edge, held(len(edge[0]), "head"), [ground, cat.PUPIL if stripes else cat.LINE, white or ground])
        lid = cat.lid(h, s, whole)
        body.add(lid, held(len(lid[0]), "lids"), [ground, cat.PUPIL if stripes else cat.SLIT])
    return body


def make_gull(_):
    body = Body(gull.JOINTS)
    body.skin(Skin(gull.masses()), 2800, gull.WHITE, [(gull.mantle, gull.GREY)])
    body.skin(Skin(gull.BILL, .0025), 300, gull.YELLOW, [(gull.RED_SPOT, gull.RED)])
    for s in gull.SIDES:
        side = "left" if s < 0 else "right"
        body.skin(gull.eye(s), 200, gull.RING, [(gull.iris(s), gull.IRIS), (gull.pupil(s), gull.PUPIL)])
        body.skin(Skin(gull.leg(s), .0022), 420, gull.YELLOW)
        body.skin(Skin(gull.folded(s), .0035), 700, gull.GREY, [(gull.crescent, gull.WHITE), (gull.primaries, gull.BLACK)])
        body.sheet(gull.INNER, 360, s, side + "_inner", gull.GREY, gull.PALE, [(gull.trailing(gull.INNER, .016), gull.WHITE)])
        body.sheet(gull.OUTER, 520, s, side + "_outer", gull.GREY, gull.PALE, [(gull.trailing(gull.OUTER, .012), gull.WHITE), (gull.tip, gull.BLACK), (gull.mirror, gull.WHITE)])
    return body


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    names = [*cat.CATS, "gull"]
    parser.add_argument("names", nargs="*", metavar="NAME", help="of " + ", ".join(names))
    args = parser.parse_args()
    out = ROOT / "data" / "animals"
    out.mkdir(exist_ok=True)
    for name in args.names or names:
        triangles, draws = (make_gull if name == "gull" else make_cat)(name).write(out / (name + ".dls"))
        print("animals: %s, %d triangles, %d draws" % (name, triangles, draws))


if __name__ == "__main__":
    main()
