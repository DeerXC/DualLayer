"""same.py - proves that a refactor changed no output: the town file byte for byte, and the hand-made art triangle for triangle.

    python tools/same.py save                 # before the change: keep data/town.dlt and every art/*_baked/*.glb in build/same
    python tools/same.py check [DIR ...]      # after it: the town file against the kept one, and each .glb of DIR (default: the art/*_baked
                                              # folders) against the kept .glb of the same name

The art is compared as a set of triangles for each moment, role, colour and sides, not in the file's order: Blender's order of objects and of the
triangles of a cap is not stable, while the triangles themselves must be equal (to 0.1 mm). Each triangle keeps its winding (it is turned to start at its
least corner, never reflected), so a face that flips is a difference. A preview export (no texture coordinates) compares with a baked one: only the
positions are compared.
"""
import filecmp
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
KEPT = ROOT / "build" / "same"
TOWN = ROOT / "data" / "town.dlt"
sys.path.insert(0, str(ROOT / "tools" / "map"))
from town import art  # noqa: E402  (tools/map/town/art.py: the cooker's own reader of the .glb)


def baked_glbs():
    return sorted(ROOT.glob("art/*_baked/*.glb"))


def save():
    if KEPT.exists():
        shutil.rmtree(KEPT)
    KEPT.mkdir(parents=True)
    shutil.copy2(TOWN, KEPT / TOWN.name)
    for glb in baked_glbs():
        shutil.copy2(glb, KEPT / glb.name)
    print("same: kept %s and %d .glb in %s" % (TOWN.name, len(baked_glbs()), KEPT.relative_to(ROOT)))


def triangles(path):
    """{(moment, role, albedo, both): sorted (n, 9) array of triangles, each started at its least corner}."""
    groups = {}
    for m in art.piece(path):
        t = np.round(m.positions[m.indices].astype(np.float64), 4)                 # (n, 3 corners, 3)
        keys = t[:, :, 0] * 1e8 + t[:, :, 1] * 1e4 + t[:, :, 2]                    # an order of the corners, to start each triangle at its least
        start = np.argmin(keys, axis=1)
        turned = np.stack([t[np.arange(len(t)), (start + k) % 3] for k in range(3)], axis=1).reshape(len(t), 9)
        key = (m.moment, m.role, tuple(np.round(m.albedo, 4)), m.both)
        groups.setdefault(key, []).append(turned)
    return {k: np.unique(np.concatenate(v), axis=0) if len(v) else v for k, v in groups.items()}


def same_art(old, new):
    """The differences of two .glb, as lines (none: the same)."""
    a, b = triangles(old), triangles(new)
    out = []
    for key in sorted(set(a) | set(b), key=str):
        ta, tb = a.get(key, np.zeros((0, 9))), b.get(key, np.zeros((0, 9)))
        if ta.shape != tb.shape or not np.allclose(ta, tb, atol=1e-4):
            sa, sb = {tuple(r) for r in ta}, {tuple(r) for r in tb}
            out.append("  moment %s role %s colour %s: %d triangles only before, %d only after" % (key[0], key[1], key[2], len(sa - sb), len(sb - sa)))
    return out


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
        diff = same_art(kept, glb)
        print(("same: %s triangle for triangle" % glb.name) if not diff else ("DIFF: %s\n" % glb.name + "\n".join(diff)))
        ok = ok and not diff
    return ok


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "save":
        save()
    elif len(sys.argv) >= 2 and sys.argv[1] == "check":
        if not KEPT.is_dir():
            sys.exit("same: nothing kept; run `python tools/same.py save` before the change")
        sys.exit(0 if check(sys.argv[2:]) else 1)
    else:
        sys.exit(__doc__)
