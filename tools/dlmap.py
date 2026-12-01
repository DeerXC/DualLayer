"""dlmap.py - the one entry of the map tool of DualLayer (docs/BUILD.md, The map tool).

    python tools/dlmap.py check [--full]     the plan, the cards and the lint; --full also builds the scenes and the overview and holds them to their checks (about 2 minutes)
    python tools/dlmap.py plan               the numbers of the plan, its loops and its checks
    python tools/dlmap.py cards              the cards, the favours, the ways home and their checks
    python tools/dlmap.py sheet              the two sheets of the plan (town_plan.png, town_levels.png)
    python tools/dlmap.py view NAME ...      pictures in A and in B: a scene of a puzzle (t2 t4 t5 w3 e3 n3), a view of the town (overview quay ...) or of the street (street water)
    python tools/dlmap.py lint               code that nothing reads (dead functions, unused imports and locals, dead branches)
    python tools/dlmap.py clean              forgets the town that was kept between runs

The town of the scenes takes a minute to build; it is kept in build/dlmap/ and used again until a file of the tool changes. Exit code 0 when everything passed, 1 when a check
failed, 2 when the command is wrong. Pictures go to docs/images/study/ (`--out DIR` for another place).
"""
import argparse
import hashlib
import os
import pickle
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(TOOLS)
STUDY = os.path.join(TOOLS, "layout", "study")
CACHE = os.path.join(REPO, "build", "dlmap")
IMAGES = os.path.join(REPO, "docs", "images", "study")
LINTED = [STUDY, os.path.join(TOOLS, "dlmap.py")]
sys.path.insert(0, STUDY)

import lint as lint_  # noqa: E402
import map_graph as mg  # noqa: E402
import puzzle_cards as pc  # noqa: E402


# ------------------------------------------------------------------------------------------------------------------------------------- the town that is kept
def source_hash():
    """A hash of the files of the tool that decide what the town is (a change of one is a new town)."""
    h = hashlib.sha1()
    for name in sorted(f for f in os.listdir(STUDY) if f.endswith(".py")):
        if name in ("lint.py", "town_map.py", "checks.py"):
            continue
        h.update(name.encode())
        h.update(open(os.path.join(STUDY, name), "rb").read())
    for rel in (os.path.join("config", "default.ini"), os.path.join("src", "scene", "Ledger.h")):
        path = os.path.join(REPO, rel)
        if os.path.isfile(path):
            h.update(open(path, "rb").read())
    return h.hexdigest()[:12]


def kept_world():
    """The town without the things of the puzzles: from build/dlmap when it is there and current, else built (about a minute) and kept."""
    import puzzle_view as pv
    path = os.path.join(CACHE, "world-%s.pkl" % source_hash())
    if os.path.isfile(path):
        try:
            with open(path, "rb") as f:
                world = pickle.load(f)
            print("the town of the last run is used (build/dlmap)", flush=True)
            return world
        except Exception as e:                       # a file that does not load is a file to build again
            print("the kept town does not load (%s): built again" % type(e).__name__, flush=True)
    t = time.time()
    world = pv.base_world()
    print("the town is built in %.0f s: %d triangles" % (time.time() - t, len(world.S.tris)), flush=True)
    os.makedirs(CACHE, exist_ok=True)
    for old in os.listdir(CACHE):
        if old.startswith("world-"):
            os.remove(os.path.join(CACHE, old))
    sys.setrecursionlimit(100000)
    with open(path, "wb") as f:
        pickle.dump(world, f, protocol=4)
    return world


# ------------------------------------------------------------------------------------------------------------------------------------- the commands
def cmd_plan(args):
    return mg.run()


def cmd_cards(args):
    return pc.run()


def cmd_sheet(args):
    import town_map
    return town_map.run(args.out)


def cmd_lint(args):
    bad = lint_.lint(LINTED)
    print("\n".join(bad) if bad else "nothing dead")
    return 1 if bad else 0


def cmd_clean(args):
    n = 0
    if os.path.isdir(CACHE):
        for f in os.listdir(CACHE):
            os.remove(os.path.join(CACHE, f))
            n += 1
    print("%d file(s) removed from build/dlmap" % n)
    return 0


def cmd_view(args):
    import house_study as hs
    import puzzle_view as pv
    import town_view as tv
    scenes = [n for n in args.names if n in pv.SCENES]
    views = [n for n in args.names if n in tv.VIEWS]
    streets = [n for n in args.names if n in hs.VIEWS]
    unknown = [n for n in args.names if n not in pv.SCENES and n not in tv.VIEWS and n not in hs.VIEWS]
    if unknown or not args.names:
        print("no such scene or view: %s\nscenes of the puzzles: %s\nviews of the town:       %s\nviews of the street:    %s" %
              (", ".join(unknown) or "(none given)", " ".join(pv.SCENES), " ".join(tv.VIEWS), " ".join(hs.VIEWS)))
        return 2
    size = (640, 360) if args.small else (1280, 720)
    out = args.out or IMAGES
    status = 0
    if scenes:
        base = None if args.detail else kept_world()
        status |= pv.run_scenes(scenes, out, ss=args.ss, size=size, base=base, detail=args.detail)
    if views:
        status |= tv.run_views(views, out, ss=args.ss)
    if streets:
        status |= hs.run_views(streets, out, ss=args.ss)
    return status


def cmd_check(args):
    rows, failed_any = [], False

    def row(name, failed, total, note=""):
        nonlocal failed_any
        failed_any |= bool(failed)
        rows.append((name, "%d checks" % total if total is not None else "", "FAIL" if failed else "OK", note))
        for f in failed:
            print("  FAIL (%s): %s" % (name, f))

    failed, total = mg.check_plan()
    row("plan", failed, total)
    failed, total, _, _ = pc.check_cards()
    row("cards", failed, total, "the ledger and the jump read from the repository" if pc.READ_CONFIG else "the defaults (no config/default.ini)")
    bad = lint_.lint(LINTED)
    for b in bad:
        print("  FAIL (lint): " + b)
    row("lint", bad, None, "nothing dead" if not bad else "%d finding(s)" % len(bad))
    if args.full:
        import puzzle_view as pv
        import town_view as tv
        t = time.time()
        status = pv.run_check()
        row("scenes", ["a scene does not agree with its card"] if status else [], None, "%.0f s" % (time.time() - t))
        t = time.time()
        status = tv.run_views(["overview"], run_check=True)
        row("overview", ["the overview fails a check"] if status else [], None, "%.0f s" % (time.time() - t))
    width = max(len(r[0]) for r in rows)
    print()
    for name, n, verdict, note in rows:
        print("[%-4s] %-*s %-11s %s" % (verdict, width, name, n, note))
    return 1 if failed_any else 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="dlmap", description="the map tool of DualLayer", epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("check", help="the plan, the cards and the lint (--full: and the scenes and the overview)")
    p.add_argument("--full", action="store_true")
    p.set_defaults(fn=cmd_check)
    sub.add_parser("plan", help="the plan and its checks").set_defaults(fn=cmd_plan)
    sub.add_parser("cards", help="the puzzle cards and their checks").set_defaults(fn=cmd_cards)
    p = sub.add_parser("sheet", help="the two sheets of the plan")
    p.add_argument("--out")
    p.set_defaults(fn=cmd_sheet)
    p = sub.add_parser("view", help="pictures of a puzzle scene or a view of the town, in A and in B")
    p.add_argument("names", nargs="*")
    p.add_argument("--out")
    p.add_argument("--ss", type=int, default=1, choices=(1, 2), help="supersampling: 1 (the default) or 2")
    p.add_argument("--small", action="store_true", help="640 x 360 for the scenes")
    p.add_argument("--detail", action="store_true", help="the houses near the camera of a scene whole (a minute more for each, and the town is not kept)")
    p.set_defaults(fn=cmd_view)
    sub.add_parser("lint", help="dead code").set_defaults(fn=cmd_lint)
    sub.add_parser("clean", help="forgets the kept town").set_defaults(fn=cmd_clean)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
