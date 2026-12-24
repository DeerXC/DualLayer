"""same.py - proves that a refactor changed no output: the town file byte for byte, and the hand-made art triangle for triangle.

    python tools/same.py save                 # before the change: keep data/town.dlt and every .glb and .png of art/*_baked in build/same
    python tools/same.py check [DIR ...]      # after it: the town file against the kept one, and each .glb of DIR (default: the art/*_baked
                                              # folders) against the kept .glb of the same name
    python tools/same.py frame save           # before a change of the renderer: the Release exe draws fixed views (tools/shots.py game_shots)
    python tools/same.py frame check          # after it: the same views again, pixel for pixel against the kept pictures

The art is compared as a set of triangles for each role, colour and sides, not in the file's order: Blender's order of objects and of the
triangles of a cap is not stable, while the triangles themselves must be equal (to 0.1 mm). Each triangle keeps its winding (it is turned to start at its
least corner, never reflected), so a face that flips is a difference. A preview export (no texture coordinates) compares with a baked one: only the
positions are compared. The marks that place the plants on a piece are compared as well. The prototypes of the plants have a reader and a look of their
own (town/plants.py): their .glb is compared byte for byte. Read as the game's town reads them, the .glb show nothing of their nodes of moment B, so a change
there is not seen. The occlusion maps are compared only without a DIR, pixel for pixel; a difference is said and does not fail the check, because the bake
samples its light. A piece that is no longer written is a difference, again only without a DIR.

A frame is the picture of the game at frame 120 of a run whose time goes in fixed steps (--shots), at three views of tools/perf.ps1 (the one into
the grass is left out) in the evening and in the storm night. The GPU draws the same commands to the same bytes on the same machine and driver, so a
refactor of the renderer must give a difference of 0; the check prints the largest difference of a channel and how many pixels differ. What a view does
not show (the ripple of a switch) is not covered.
"""
import filecmp
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
KEPT = ROOT / "build" / "same"
TOWN = ROOT / "data" / "town.dlt"
PLANTS = "plants.glb"
sys.path.insert(0, str(ROOT / "tools" / "map"))
from town import art  # noqa: E402  (tools/map/town/art.py: the cooker's own reader of the .glb)


def baked_glbs():
    return sorted(ROOT.glob("art/*_baked/*.glb"))


def baked_maps():
    return sorted(ROOT.glob("art/*_baked/*.png"))


def save():
    KEPT.mkdir(parents=True, exist_ok=True)
    for old in [KEPT / TOWN.name, *KEPT.glob("*.glb"), *KEPT.glob("*.png")]:       # not the folder: the kept frames stay
        old.unlink(missing_ok=True)
    shutil.copy2(TOWN, KEPT / TOWN.name)
    for made in baked_glbs() + baked_maps():
        shutil.copy2(made, KEPT / made.name)
    print("same: kept %s and %d .glb in %s" % (TOWN.name, len(baked_glbs()), KEPT.relative_to(ROOT)))


def triangles(path):
    """{(role, albedo, both): sorted (n, 9) array of triangles, each started at its least corner}."""
    groups = {}
    for m in art.piece(path):
        t = np.round(m.positions[m.indices].astype(np.float64), 4)                 # (n, 3 corners, 3)
        keys = t[:, :, 0] * 1e8 + t[:, :, 1] * 1e4 + t[:, :, 2]                    # an order of the corners, to start each triangle at its least
        start = np.argmin(keys, axis=1)
        turned = np.stack([t[np.arange(len(t)), (start + k) % 3] for k in range(3)], axis=1).reshape(len(t), 9)
        key = (m.role, tuple(np.round(m.albedo, 4)), m.both)
        groups.setdefault(key, []).append(turned)
    return {k: np.unique(np.concatenate(v), axis=0) if len(v) else v for k, v in groups.items()}


def plant_marks(path):
    """The plants that stand on the piece, as town/art.py marks reads them for a folder: sorted (kind, front, place, size)."""
    extras = [node.get("extras", {}) for node in art.read_glb(path)[0]["nodes"]]
    return sorted((e["plant"], str(e["front"]), *(round(float(v), 4) for v in e["place"]), round(float(e["size"]), 4))
                  for e in extras if "plant" in e and e["moment"] != "B")


def same_art(old, new):
    """The differences of two .glb, as lines (none: the same)."""
    a, b = triangles(old), triangles(new)
    out = []
    for key in sorted(set(a) | set(b), key=str):
        ta, tb = a.get(key, np.zeros((0, 9))), b.get(key, np.zeros((0, 9)))
        if ta.shape != tb.shape or not np.allclose(ta, tb, atol=1e-4):
            sa, sb = {tuple(r) for r in ta}, {tuple(r) for r in tb}
            out.append("  role %s colour %s: %d triangles only before, %d only after" % (key[0], key[1], len(sa - sb), len(sb - sa)))
    before, after = plant_marks(old), plant_marks(new)
    if before != after:
        out.append("  plants: %d marks only before, %d only after" % (len(set(before) - set(after)), len(set(after) - set(before))))
    return out


def say_map(kept, new):
    """One line on an occlusion map that is not the kept one, byte for byte."""
    if not new.is_file() or filecmp.cmp(kept, new, shallow=False):
        return
    from PIL import Image

    a, b = (np.asarray(Image.open(p).convert("RGB"), dtype=np.int16) for p in (kept, new))
    if a.shape != b.shape:
        print("map: %s has another size" % new.name)
    else:
        diff = np.abs(a - b).max(axis=2)
        print("map: %s: %d pixels differ, by at most %d of 255" % (new.name, int(np.count_nonzero(diff)), int(diff.max())))


def check(dirs):
    ok = True
    if filecmp.cmp(KEPT / TOWN.name, TOWN, shallow=False):
        print("same: %s byte for byte" % TOWN.name)
    else:
        print("DIFF: %s differs from the kept one" % TOWN.name)
        ok = False
    glbs = sorted(g for d in dirs for g in Path(d).glob("*.glb")) if dirs else baked_glbs()
    for glb in glbs:
        kept = KEPT / glb.name
        if not kept.is_file():
            print("DIFF: %s has no kept .glb" % glb.name)
            ok = False
            continue
        if glb.name == PLANTS:
            equal = filecmp.cmp(kept, glb, shallow=False)
            print("%s: %s byte for byte" % ("same" if equal else "DIFF", glb.name))
            ok = ok and equal
            continue
        diff = same_art(kept, glb)
        print(("same: %s triangle for triangle" % glb.name) if not diff else ("DIFF: %s\n" % glb.name + "\n".join(diff)))
        ok = ok and not diff
    if not dirs:
        for name in sorted({p.name for p in KEPT.glob("*.glb")} - {g.name for g in glbs}):
            print("DIFF: %s was kept and is not there any more" % name)
            ok = False
        for made in baked_maps():
            if (KEPT / made.name).is_file():
                say_map(KEPT / made.name, made)
    return ok


# name, --start (feet x y z, yaw, pitch); views of tools/perf.ps1, each in A (the evening) and in B (the storm night)
VIEWS = [("first", []), ("lighthouse", "1.4 37.3 14 3.18 -0.35".split()), ("church", "-33 24.8 4 1.79 -0.15".split())]


def shoot(folder):
    """Draws every view in the evening and in the storm night into folder/frame_<view>_<A|B>.png; False when a picture is missing."""
    from shots import EXE, game_shots

    if not EXE.is_file():
        print("same: no Release exe (%s): build Release first" % EXE)
        return False
    folder.mkdir(parents=True, exist_ok=True)
    jobs = [(folder / ("frame_%s_%s.png" % (name, layer)), layer, start) for name, start in VIEWS for layer in ("A", "B")]
    missing = game_shots(jobs, folder / "frames.txt")
    for out in missing:
        print("DIFF: %s was not written (logs/dual.log says why)" % out.name)
    return not missing


def frame_check():
    from PIL import Image

    ok = shoot(ROOT / "build" / "same" / "frames_new")
    for kept in sorted((KEPT / "frames").glob("frame_*.png")):
        new = KEPT / "frames_new" / kept.name
        if not new.is_file():
            ok = False
            continue
        a = np.asarray(Image.open(kept).convert("RGB"), dtype=np.int16)
        b = np.asarray(Image.open(new).convert("RGB"), dtype=np.int16)
        if a.shape != b.shape:
            print("DIFF: %s has another size" % kept.name)
            ok = False
            continue
        diff = np.abs(a - b)
        pixels = int(np.count_nonzero(diff.max(axis=2)))
        print(("same: %s pixel for pixel" % kept.name) if pixels == 0 else
              ("DIFF: %s: %d pixels differ, by at most %d of 255" % (kept.name, pixels, int(diff.max()))))
        ok = ok and pixels == 0
    return ok


if __name__ == "__main__":
    if sys.argv[1:3] == ["frame", "save"]:
        sys.exit(0 if shoot(KEPT / "frames") else 1)
    elif sys.argv[1:3] == ["frame", "check"]:
        if not (KEPT / "frames").is_dir():
            sys.exit("same: no kept frames; run `python tools/same.py frame save` before the change")
        sys.exit(0 if frame_check() else 1)
    elif len(sys.argv) >= 2 and sys.argv[1] == "save":
        save()
    elif len(sys.argv) >= 2 and sys.argv[1] == "check":
        if not (KEPT / TOWN.name).is_file():
            sys.exit("same: nothing kept; run `python tools/same.py save` before the change")
        sys.exit(0 if check(sys.argv[2:]) else 1)
    else:
        sys.exit(__doc__)
