"""The built island, kept between two programs (docs/BUILD.md, Checks).

To build the island takes about 16 s, and the tests and the tables of a check asked for it 25 times. It is the same every time, so the first who builds it writes it to
build/dlmap/world.pickle and the others read it, in a twentieth of a second. Everyone gets an island of their own: a test may change it.

What is kept counts only under the key it was written with: the hash of every file that decides what the town is, and the versions of the libraries that computed it.
`dlmap.py build` never reads it: a town is made of an island that was just built, and that one is kept. tests/test_island.py holds a fresh island against the kept one.
"""
import functools
import hashlib
import os
import pickle
import sys

import numpy
import scipy
import shapely

MAP = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(MAP))
CACHE = os.path.join(REPO, "build", "dlmap")
WORLD = os.path.join(CACHE, "world.pickle")
TOWN_FILE = os.path.join(REPO, "data", "town.dlt")
TOWN_SOURCE = os.path.join(REPO, "data", "town.source")     # the hash of the plan that data/town.dlt was built from (one line beside it)
# Neither file is in git: the town is built from the plan (it is to the plan what an exe is to the source). A fresh clone runs
# `python tools/dlmap.py build` once (tools/check.ps1 does it when the town is missing or older than the plan).
TOWN_DIRS = ("", "island", os.path.join("island", "parts"), os.path.join("island", "solids"), "town")      # the folders of the tool whose files decide what the town is
NOT_THE_TOWN = ("lint.py", "checks.py", "sense.py", "area.py", "moved.py", "kept.py")   # files of the tool that do not change what the town is (the preview folder is not hashed at all)
OPENING = os.path.join(REPO, "data", "opening.tsv")


def source_hash():
    """A hash of the files that decide what the town is (a change of one is a new town). Line ends are made LF first, so that a checkout on Windows and one on Linux give the same
    hash."""
    h = hashlib.sha1()
    for folder in TOWN_DIRS:
        for name in sorted(f for f in os.listdir(os.path.join(MAP, folder)) if f.endswith(".py") and f not in NOT_THE_TOWN):
            h.update((folder.replace(os.sep, "/") + "/" + name).encode())
            h.update(open(os.path.join(MAP, folder, name), "rb").read().replace(b"\r\n", b"\n"))
    with open(OPENING, encoding="utf-8") as f:                   # the still crowd before the stage leaves free the places of the people who move (island/parts/stage.py in_the_opening)
        h.update("".join(line.rstrip() + "\n" for line in f if line.rstrip().endswith(("\tafloat", "\taudience"))).encode())
    art = os.path.join(REPO, "art")                              # the hand-made art the town cooks (spec.ART): the .glb and occlusion map of each piece, binary
    for top, dirs, files in sorted(os.walk(art)) if os.path.isdir(art) else ():
        dirs.sort()
        for name in sorted(f for f in files if f.endswith((".glb", ".png"))):
            h.update(os.path.relpath(os.path.join(top, name), art).replace(os.sep, "/").encode())
            h.update(open(os.path.join(top, name), "rb").read())
    h.update(open(os.path.join(REPO, "data", "close.dlc"), "rb").read())       # the town names its meshes by their place in it (island/parts/pieces.py)
    return h.hexdigest()[:12]


def stale():
    """True when data/town.dlt is missing, or was not built from the plan as it is now."""
    if not (os.path.isfile(TOWN_FILE) and os.path.isfile(TOWN_SOURCE)):
        return True
    return open(TOWN_SOURCE, encoding="utf-8").read().strip() != source_hash()


@functools.lru_cache(maxsize=1)
def key():
    """What the kept island must have been written with. Asked once in a program: its code was loaded once, too."""
    return source_hash(), sys.version, numpy.__version__, scipy.__version__, shapely.__version__


def world(fresh=False):
    """(t, blds) of island/world.py build_world, the caller's own: the kept one, or with `fresh` one that is built now and kept."""
    if not fresh:
        try:
            with open(WORLD, "rb") as f:
                if pickle.load(f) == key():
                    return pickle.load(f)
        except (OSError, EOFError, pickle.UnpicklingError, AttributeError, ImportError):
            pass                                                # not there, half a file or of code that is gone: it is built
    from island import world as world_
    now = key()                                                 # before the build: a file saved while it runs leaves the island out of date
    built = world_.build_world()
    os.makedirs(CACHE, exist_ok=True)
    own = "%s.%d" % (WORLD, os.getpid())                        # WHY a file of its own first: the tests run side by side, and none may read half an island
    with open(own, "wb") as f:
        pickle.dump(now, f, pickle.HIGHEST_PROTOCOL)
        pickle.dump(built, f, pickle.HIGHEST_PROTOCOL)
    try:
        os.replace(own, WORLD)
    except OSError:                                             # another one reads the old file at this moment: the next build keeps it
        os.remove(own)
    return built
