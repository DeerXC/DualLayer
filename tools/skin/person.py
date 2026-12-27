"""person.py - a person put together from VRoid files that exist: the body and clothes of one, the hair of another, a face and a build
of their own (docs/DESIGN.md 6.7).

Use:    python tools/skin/person.py NAME [NAME ...] --files FOLDER_OF_THE_VRM [--out build/cast] [--no-clips]
Reads:  data/character/NAME.toml, which says all of it, and the files of data/motion it names under `clips`.
Writes: OUT/NAME.dls with its pictures (cook.py) and OUT/NAME.dla (keyed.py).

The cut of the clothes and of the hair stays that of the ready templates. What is ours is the colour, the print, the face, the build and
small cloths. The order is fixed: first what the file is made of (cuts, clothes, hair), then its form (face, build), then its colours, then the marks
in the order of the look, because a mark is painted by where a point of the finished figure lies.
"""
import argparse
import copy
import functools
import pathlib
import sys

import numpy as np

import bands
import build
import cast
import clips
import cook
import dress
import dynamics
import features
import keyed
import kin
import painted
import parting
import rig
import wear
import wig

ROOT = pathlib.Path(__file__).resolve().parents[2]
MARKS = {"crosses": painted.crosses, "flowers": painted.flowers, "stripes": painted.stripes, "collar": painted.collar,
         "blush": painted.blush, "freckles": painted.freckles, "plaster": painted.plaster, "beard": painted.beard,
         "band": bands.band, "apron": bands.apron}
TABLES = {"files", "take", "cut", "kin", "face", "build", "rest", "colours", "dye", "mark", "motion"}


def without(cooked, gone):
    """Leaves out the triangles for which gone(name of the material, their corners (n, 3, 3)) is true."""
    corners = cooked["positions"][cooked["indices"].reshape(-1, 3)].astype(float)
    kept = np.ones(len(corners), bool)
    for p in cooked["parts"]:
        run = slice(p["first"] // 3, (p["first"] + p["count"]) // 3)
        kept[run] = ~np.broadcast_to(gone(cooked["materials"][p["material"]]["name"], corners[run]), run.stop - run.start)
    dress.keep_only(cooked, kept)


def put_together(look, read):
    """Body, clothes and hair. `read(file)`: a figure of its own, cooked from that file."""
    files = look["files"]
    cooked, images = read(files["body"])
    for c in look.get("cut", []):                                   # a cloth ends at this height
        parting.leave_out(cooked, parting.part_at(cooked, parting.part_of(cooked, c["cloth"]), c["under"], "gone"))
    off = files.get("off", [])
    without(cooked, lambda name, _: any(o in name for o in off))
    for t in look.get("take", []):
        other, pictures = read(t["file"])
        dress.take(cooked, images, other, pictures, t["cloth"], name=t["name"], sole=t.get("sole", False))
    if "feet_under" in files:                                       # the feet of the body, where a shoe hides them
        without(cooked, lambda name, p: ("Body_00_SKIN" in name) & (p[:, :, 1].max(1) <= files["feet_under"]))
    wig.wear(cooked, images, *read(files["hair"]))
    return cooked, images


def form(cooked, look, read):
    kin.mix(cooked, [(read(name)[0], share) for name, share in look["kin"]["faces"]])
    if not look["files"].get("lashes", True):
        without(cooked, lambda name, _: "FaceEyelash" in name)
    features.shape(cooked, features.Face(**look["face"]))
    build.reform(cooked, build.Build(**look["build"]))
    cook.rest_face(cooked, look.get("rest", {}))


def colour(cooked, images, look):
    seen = set()
    for m in cooked["materials"]:                                   # a picture that two share becomes two, to be dyed apart
        if m["image"] in seen:
            images.append(images[m["image"]])
            m["image"] = len(images) - 1
        seen.add(m["image"])
    for d in look["dye"]:
        wear.redye(cooked, images, [{**d, "colour": list(dress.rgb(d["colour"]))}])
        for m in cooked["materials"]:
            if d["cloth"] in m["name"]:
                m["factor"] = [1.0] * 4
                m["toon"].update(shade_image=m["image"], **shade_of(m["name"]))
    c = look["colours"]
    for m in cooked["materials"]:
        if "_SKIN" in m["name"]:                                    # its shade goes toward red
            m["factor"] = [*c["skin"], 1.0]
            m["toon"]["shade"] = [s * k for s, k in zip(c["skin"], (0.88, 0.72, 0.72))]
        if "EyeWhite" in m["name"]:
            cook.paint_ramp(images, m["image"], [[0.62, 0.64, 0.72], [0.92, 0.92, 0.95]])
    painted.iris(cooked, images, *c["iris"])
    if "years" in c:
        painted.age(cooked, images, c["years"], c.get("line", [0.70, 0.54, 0.50]))


def shade_of(name):
    """The dyed picture times this is the shade: hair and cloth cool, what is drawn on the face without a shade."""
    if "HAIR" in name:
        return {"shade": [0.52, 0.50, 0.58], "emissive": [0.0] * 3 if "Back" in name else [0.10] * 3}
    return {"shade": [1.0] * 3 if "FACE" in name or "EYE" in name else [0.52, 0.47, 0.56]}


def no_locks(cooked, images, over_mouth):
    """The loose locks before the ears off, below a height over the mouth (a share of the face's); the hair of the nape stays."""
    f = painted.Features(cooked)
    low = f.mouth + over_mouth * f.high
    without(cooked, lambda name, p: ("_HAIR" in name) & (p[:, :, 1].min(1) < low) & (p[:, :, 2].max(1) > -0.10 * f.high))


MARKS["no_locks"] = no_locks


def make(look, read):
    """The figure of a look: (cooked, images)."""
    if set(look) - TABLES:
        raise ValueError("person: no such table: %s" % ", ".join(sorted(set(look) - TABLES)))
    cooked, images = put_together(look, read)
    form(cooked, look, read)
    colour(cooked, images, look)
    for mark in look.get("mark", []):
        MARKS[mark["kind"]](cooked, images, **{k: v for k, v in mark.items() if k != "kind"})
    cook.close_uncut(cooked, images)
    cook.check_bind(cooked)
    return cooked, images


def write(cooked, images, out):
    """OUT.dls and the pictures a material names."""
    out.parent.mkdir(parents=True, exist_ok=True)
    for old in out.parent.glob(out.stem + "_[0-9]*.*"):
        old.unlink()
    used = {m["image"] for m in cooked["materials"]}
    used |= {v for m in cooked["materials"] for k, v in m["toon"].items() if k.endswith("_image")}
    paths = [out.with_name("%s_%d.%s" % (out.stem, n, ext)) for n, (_, ext) in enumerate(images)]
    for n in sorted(used - {-1}):
        paths[n].write_bytes(images[n][0])
    cook.write_dls(cooked, out, [p.relative_to(ROOT).as_posix() for p in paths])


def write_clips(look, out):
    """The motions of others, solved for this body: `clips`, a list of [file of data/motion, names]; a later one wins."""
    motion = {}
    for file, names in look["motion"]["clips"]:
        keys = keyed.read_motion(ROOT / "data/motion" / (file + ".toml"))
        motion.update((name, keys[name]) for name in names.split(","))
    bones = rig.Rig(cook.read_dls(out)["joints"])
    done = keyed.cook_motion(bones, motion, dynamics.Body(bones))
    clips.write_dla([(name, clip) for name, clip, _ in done], out.with_suffix(".dla"))
    print("person: %s has %s" % (out.stem, ", ".join(name for name, _, _ in done)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("names", nargs="+", metavar="NAME", help="data/character/NAME.toml")
    ap.add_argument("--files", required=True, type=pathlib.Path, help="the folder of the VRoid files (.vrm)")
    ap.add_argument("--out", type=pathlib.Path, default=pathlib.Path("build/cast"))
    ap.add_argument("--no-clips", action="store_true", help="the figure alone")
    args = ap.parse_args()
    cooked_once = functools.lru_cache(None)(lambda file: cook.cook(args.files / file))
    for name in args.names:
        look, out = cook.look_tables(ROOT / "data/character" / (name + ".toml")), (ROOT / args.out / (name + ".dls")).resolve()
        cooked, images = make(look, lambda file: copy.deepcopy(cooked_once(file)))
        write(cooked, images, out)
        print("person: %s, %.2f m, %d triangles, %d joints" % (
            name, np.ptp(cooked["positions"][:, 1]), len(cooked["indices"]) // 3, len(cooked["joints"])))
        if not args.no_clips:
            write_clips(look, out)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, cook.CookError, keyed.KeyFileError, clips.ClipError) as e:
        sys.exit("person: %s" % e)
