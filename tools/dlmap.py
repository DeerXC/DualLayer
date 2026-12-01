"""dlmap.py - the one entry of the map tool of DualLayer (docs/BUILD.md, The map tool).

    python tools/dlmap.py check [--full]     the plan, the cards and the lint; --full also builds the scenes and the overview and holds them to their checks (about 2 minutes)
    python tools/dlmap.py plan               the numbers of the plan, its loops and its checks
    python tools/dlmap.py cards              the cards, the favours, the ways home and their checks
    python tools/dlmap.py sheet              the two sheets of the plan (town_plan.png, town_levels.png)
    python tools/dlmap.py view NAME ...      pictures in A and in B: a scene of a puzzle (t2 t4 t5 w3 e3 n3), a view of the town (overview quay ...) or of the street (street water)
    python tools/dlmap.py export [--out FILE]  the study as the file that the game loads (data/town.dlt, version 6), held to the rules of the game's parser
    python tools/dlmap.py play [--at NODE]   exports it to build/dlmap/play/ and starts the game on it (the real renderer, body and collision; the real town is not touched)
    python tools/dlmap.py lint               code that nothing reads (dead functions, unused imports and locals, dead branches)
    python tools/dlmap.py clean              forgets the town that was kept between runs

The town of the scenes takes a minute to build; it is kept in build/dlmap/ and used again until a file of the tool changes. Exit code 0 when everything passed, 1 when a check
failed, 2 when the command is wrong. Pictures go to docs/images/study/ (`--out DIR` for another place).
"""
import argparse
import hashlib
import os
import pickle
import shutil
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(TOOLS)
STUDY = os.path.join(TOOLS, "layout", "study")
CACHE = os.path.join(REPO, "build", "dlmap")
PLAY = os.path.join(CACHE, "play")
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
        if name in ("lint.py", "town_map.py", "checks.py", "dlt.py", "study_export.py"):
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


def export_town(args):
    """The study as a `dlt.TownFile` (the town and, unless asked not to, the things of the six puzzle scenes), and where it was written to. Returns (town, path, summary)."""
    import dlt
    import puzzle_view as pv
    import study_export as se
    base = kept_world()
    world = base if args.no_scenes else pv.all_scenes_world(base)
    t = time.time()
    town = se.make_town(world, args.state, args.at, args.layer, not args.no_marker)
    path = args.out or os.path.join(PLAY, "data", "town.dlt")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    size = town.write(path)
    summary = dlt.read(path)                                   # held to the rules of the game's parser, as the game would be
    print("%s: %d polygons (%d overlay, %d water), %d materials, %d places, %d lamps, %.1f MB, in %.0f s" % (
        os.path.relpath(path, REPO), summary["polygons"], summary["kinds"][dlt.OVERLAY], summary["kinds"][dlt.WATER], len(summary["materials"]), len(summary["places"]), summary["lamps"],
        size / 1e6, time.time() - t))
    return town, path, summary


def cmd_export(args):
    export_town(args)
    return 0


def find_exe(wanted):
    if wanted:
        return wanted if os.path.isfile(wanted) else None
    for config in ("Release", "Debug"):                        # the Release build starts in seconds; the Debug build checks every step of the standard library
        path = os.path.join(REPO, "build", "x64", config, "DualLayer.exe")
        if os.path.isfile(path):
            return path
    return None


def cmd_play(args):
    args.out = None
    town, path, _ = export_town(args)
    play = os.path.dirname(os.path.dirname(path))
    for name in ("shaders", "config"):                         # the game reads them from its working directory
        src = os.path.join(REPO, name)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(play, name), dirs_exist_ok=True)
        else:
            print("warning: %s is not in the repository: the game will not find it" % name)
    os.makedirs(os.path.join(play, "logs"), exist_ok=True)
    exe = find_exe(args.exe)
    where = town.places[[p[0] for p in town.places].index(mg.NODES[args.at][0])]
    print("the body starts at %s (%.0f, %.0f, %.0f) in %s; Tab switches the moment, E the lantern, M the map; the log is build/dlmap/play/logs/dual.log" % (where[0], where[1], where[2], where[3], args.layer.upper()))
    if args.no_launch:
        return 0
    if exe is None or not sys.platform.startswith("win"):
        print("start it by hand from build/dlmap/play:  DualLayer.exe   (build it first: tools\\check.ps1 -Fast, or msbuild DualLayer.vcxproj /p:Configuration=Release /p:Platform=x64)")
        return 0 if sys.platform.startswith("win") is False else 2
    subprocess.Popen([exe], cwd=play)
    print("started %s" % os.path.relpath(exe, REPO))
    return 0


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
    row("lint", bad, None, "nothing dead" if not bad else "%d finding(s)" % len(bad))
    if args.full:
        import dlt
        import puzzle_view as pv
        import study_export as se
        import town_view as tv
        t = time.time()
        status = pv.run_check()
        row("scenes", ["a scene does not agree with its card"] if status else [], None, "%.0f s" % (time.time() - t))
        t = time.time()
        status = tv.run_views(["overview"], run_check=True)
        row("overview", ["the overview fails a check"] if status else [], None, "%.0f s" % (time.time() - t))
        t = time.time()
        bad = []
        world = pv.all_scenes_world(kept_world())
        for state in ("b0", "b1"):
            town = se.make_town(world, state, "q", "A", True)
            try:
                info = dlt.read(town.to_bytes())
            except dlt.DltError as e:
                bad.append("%s: %s" % (state, e))
                continue
            if info["polygons"] < 200000 or len(info["places"]) != len(mg.NODES) or not info["triangles_only"] or info["kinds"][dlt.SOLID] == 0:
                bad.append("%s: the file is not the town that was meant (%d polygons, %d places)" % (state, info["polygons"], len(info["places"])))
        row("export", bad, None, "the game's file, b0 and b1, read back as the game reads it: %.0f s" % (time.time() - t))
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
    for name, fn, help_ in (("export", cmd_export, "the study as the file that the game loads"), ("play", cmd_play, "export it and start the game on it")):
        p = sub.add_parser(name, help=help_)
        p.add_argument("--out", help="export: where to write the file (default build/dlmap/play/data/town.dlt)")
        p.add_argument("--state", choices=("b0", "b1"), default="b0", help="the puzzle scenes in B: b0 the ruin before the act, b1 after it")
        p.add_argument("--at", default="q", help="the place of the plan (map_graph.py NODES) where the body starts")
        p.add_argument("--layer", choices=("A", "B"), default="A", help="the moment it starts in")
        p.add_argument("--no-scenes", action="store_true", help="the town without the things of the puzzles")
        p.add_argument("--no-marker", action="store_true", help="no marker beside the start (the game may then have no first step)")
        if name == "play":
            p.add_argument("--exe", help="the game (default build/x64/Release/DualLayer.exe, else Debug)")
            p.add_argument("--no-launch", action="store_true", help="write what the game needs and stop")
        p.set_defaults(fn=fn)
    sub.add_parser("lint", help="dead code").set_defaults(fn=cmd_lint)
    sub.add_parser("clean", help="forgets the kept town").set_defaults(fn=cmd_clean)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
