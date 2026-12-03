"""dlmap.py - the one entry of the map tool of DualLayer (docs/BUILD.md, The map tool).

    python tools/dlmap.py check [--full]     the plan, the cards, the street, the lint and that data/town.dlt is built from the map as it is (about 5 s); --full also builds
                                             the scenes and the overview and holds them to their checks (about 3 minutes)
    python tools/dlmap.py island             the island on paper (island_spec.py): its checks, findings for the author, its plan and the harbour of slice a
    python tools/dlmap.py plan               the numbers of the plan, its loops and its checks
    python tools/dlmap.py cards              the cards, the favours, the ways home and their checks
    python tools/dlmap.py street             the street of houses in volumes (house_study.py) and its checks
    python tools/dlmap.py sheet              the two sheets of the plan (town_plan.png, town_levels.png)
    python tools/dlmap.py view NAME ...      pictures in A and in B: a scene of a puzzle (t2 t4 t5 w3 e3 n3), a view of the town (overview quay ...) or of the street (street water)
    python tools/dlmap.py build              the town of the game, data/town.dlt, made from the map and read back by the rules of the game's parser (about 2 minutes)
    python tools/dlmap.py play               builds it when the map changed since, and starts the game on it (build/x64/Release, else Debug)
    python tools/dlmap.py shots [KEY ...]    the town from every place of the plan at the height of the eye, A and B, on one sheet (build/dlmap/shots.png; minutes)
    python tools/dlmap.py geometry           the faults of the geometry: holes, floaters, flicker, ways, lips, counted and placed (about 2 minutes)
    python tools/dlmap.py lint               code that nothing reads (dead functions, unused imports and locals, dead branches)
    python tools/dlmap.py clean              forgets the town that was kept between runs

The town of the scenes takes a minute to build; it is kept in build/dlmap/ and used again until a file of the tool changes. Exit code 0 when everything passed, 1 when a check
failed, 2 when the command is wrong. Pictures go to docs/images/map/ (`--out DIR` for another place).
"""
import argparse
import hashlib
import os
import pickle
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(TOOLS)
MAP = os.path.join(TOOLS, "map")
CACHE = os.path.join(REPO, "build", "dlmap")
TOWN_FILE = os.path.join(REPO, "data", "town.dlt")
TOWN_SOURCE = os.path.join(REPO, "data", "town.source")     # the hash of the map that data/town.dlt was built from (one line beside it)
# Neither file is in git: the town is built from the map (it is to the map what an exe is to the source). A fresh clone runs
# `python tools/dlmap.py build` once (tools/check.ps1 does it when the town is missing or older than the map).
IMAGES = os.path.join(REPO, "docs", "images", "map")
LINTED = [MAP, os.path.join(TOOLS, "dlmap.py")]
sys.path.insert(0, MAP)

import lint as lint_  # noqa: E402
import map_graph as mg  # noqa: E402
import puzzle_cards as pc  # noqa: E402


# ------------------------------------------------------------------------------------------------------------------------------------- the town that is kept
NOT_THE_TOWN = ("lint.py", "town_map.py", "island_spec.py", "island_paper.py", "checks.py", "street_check.py", "shots.py", "geometry.py")   # files of the tool that do not change what the town is


def source_hash(names=None):
    """A hash of the files that decide what the town is (a change of one is a new town). Line ends are made LF first, so that a checkout on Windows
    and one on Linux give the same hash. `names`: the files of tools/map to take (default: all that make the town)."""
    h = hashlib.sha1()
    names = names or sorted(f for f in os.listdir(MAP) if f.endswith(".py") and f not in NOT_THE_TOWN)
    for name in names:
        h.update(name.encode())
        h.update(open(os.path.join(MAP, name), "rb").read().replace(b"\r\n", b"\n"))
    for rel in (os.path.join("config", "default.ini"), os.path.join("src", "scene", "Ledger.h")):
        path = os.path.join(REPO, rel)
        if os.path.isfile(path):
            h.update(open(path, "rb").read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:12]


def world_hash():
    """The hash of the files that the kept world depends on (not the writer of the file of the game)."""
    return source_hash(sorted(f for f in os.listdir(MAP) if f.endswith(".py") and f not in NOT_THE_TOWN + ("dlt.py", "town_export.py")))


def kept_world():
    """The town without the things of the puzzles: from build/dlmap when it is there and current, else built (about a minute) and kept."""
    import puzzle_view as pv
    path = os.path.join(CACHE, "world-%s.pkl" % world_hash())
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
def cmd_island(args):
    import island_paper
    return island_paper.run(args.out)


def cmd_plan(args):
    return mg.run()


def cmd_cards(args):
    return pc.run()


def cmd_sheet(args):
    import town_map
    return town_map.run(args.out)


def cmd_street(args):
    import street_check
    return street_check.run()


def cmd_shots(args):
    import puzzle_view as pv
    import shots
    from PIL import Image
    keys = args.keys or list(mg.NODES)
    unknown = [k for k in keys if k not in mg.NODES]
    if unknown:
        print("no such place: %s (the places of the plan: %s)" % (", ".join(unknown), " ".join(mg.NODES)))
        return 2
    out = args.out or os.path.join(CACHE, "shots.png")                # a picture to look at, not a document: kept out of git
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    world = pv.all_scenes_world(kept_world())
    im, missing = shots.sheet(world, keys, args.jobs)
    if args.before:
        im = shots.side_by_side(Image.open(args.before).convert("RGB"), im)
    im.save(out)
    print("%s: %d places%s" % (os.path.relpath(out, REPO), len(keys), "; no floor at the level of the place: " + ", ".join("%s (%s)" % m for m in missing) if missing else ""))
    return 0


def cmd_geometry(args):
    import geometry
    import puzzle_view as pv
    t = time.time()
    found = geometry.measure(pv.all_scenes_world(kept_world()), print)
    print()
    print("\n".join(geometry.report(found, args.top)))
    c = geometry.counts(found)
    rec = geometry.recorded()
    if args.record:
        geometry.record(c)
        print("recorded in %s" % os.path.relpath(geometry.RECORD, REPO))
    elif rec is not None:
        for w in geometry.worse(c, rec):
            print("WORSE than recorded:", w)
    print("in %.0f s" % (time.time() - t))
    return 0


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


def build_town(args):
    """Writes the town of the game (data/town.dlt, or --out) from the map and the six puzzle scenes, and reads it back by the rules of the game's parser. Returns the summary of what was read."""
    import dlt
    import puzzle_view as pv
    import town_export as se
    world = pv.all_scenes_world(kept_world())
    t = time.time()
    town = se.make_town(world, args.state, args.at, args.layer)
    path = args.out or TOWN_FILE
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    size = town.write(path)
    summary = dlt.read(path)
    if path == TOWN_FILE:                                     # the hash says "the town of the game, from the map as it is": not a town made for a look at one place
        if args.state == "b0" and args.at is None and args.layer == "B":
            with open(TOWN_SOURCE, "w", encoding="utf-8", newline="\n") as f:
                f.write(source_hash() + "\n")
        elif os.path.isfile(TOWN_SOURCE):
            os.remove(TOWN_SOURCE)
            print("data/town.dlt is a town for a look (--state, --at or --layer): build it again before a commit")
    print("%s: %d polygons (%d overlay, %d water), %d materials, %d places, %d lamps, %d thing(s), %.1f MB, in %.0f s" % (
        os.path.relpath(path, REPO), summary["polygons"], summary["kinds"][dlt.OVERLAY], summary["kinds"][dlt.WATER], len(summary["materials"]), len(summary["places"]), summary["lamps"],
        len(summary["things"]), size / 1e6, time.time() - t))
    return summary


def cmd_build(args):
    if args.if_stale and not stale():
        print("data/town.dlt is built from the map as it is")
        return 0
    build_town(args)
    return 0


def stale():
    """True when data/town.dlt is missing, or was not built from the map as it is now (data/town.source holds the hash it was built from)."""
    if not (os.path.isfile(TOWN_FILE) and os.path.isfile(TOWN_SOURCE)):
        return True
    return open(TOWN_SOURCE, encoding="utf-8").read().strip() != source_hash()


def find_exe(wanted):
    if wanted:
        return wanted if os.path.isfile(wanted) else None
    for config in ("Release", "Debug"):                        # the Release build bakes the town in a second; the Debug build checks every step of the standard library
        path = os.path.join(REPO, "build", "x64", config, "DualLayer.exe")
        if os.path.isfile(path):
            return path
    return None


def cmd_play(args):
    if args.rebuild or args.at or args.layer != "B" or args.state != "b0" or stale():
        build_town(args)
    else:
        print("data/town.dlt is built from the map as it is: not built again (--rebuild to force)")
    exe = find_exe(args.exe)
    if exe is None or not sys.platform.startswith("win"):
        print("start the game from the repository folder: build\\x64\\Release\\DualLayer.exe (build it with tools\\check.ps1 -Fast)")
        return 2 if sys.platform.startswith("win") else 0
    subprocess.Popen([exe], cwd=REPO)                         # the working directory has shaders/, config/ and data/ (as under the debugger)
    print("started %s; the log is logs/dual.log" % os.path.relpath(exe, REPO))
    return 0


def cmd_check(args):
    rows, failed_any = [], False

    def row(name, failed, total, note=""):
        nonlocal failed_any
        failed_any |= bool(failed)
        rows.append((name, "%d checks" % total if total is not None else "", "FAIL" if failed else "OK", note))
        for f in failed:
            print("  FAIL (%s): %s" % (name, f))

    import island_paper
    island = island_paper.check_island()
    row("island", island.failed, island.total, "the island on paper (island_spec.py); %d finding(s) for the author: dlmap island" % len(island.found))
    failed, total = mg.check_plan()
    row("plan", failed, total, "the large town, until slice (a) replaces it")
    failed, total, _, _ = pc.check_cards()
    lost = os.path.isfile(os.path.join(REPO, "config", "default.ini")) and not pc.READ_CONFIG       # the cards did not find the repository from where they are
    row("cards", failed + (["puzzle_cards.py did not read config/default.ini of the repository"] if lost else []), total,
        "the ledger and the jump read from the repository" if pc.READ_CONFIG else "the defaults (no config/default.ini)")
    import town_view
    clash = town_view.way_conflicts()
    row("ways", ["%s and %s come together at (%.0f, %.0f), %.1f m apart in height" % (c[2], c[3], c[4], c[5], c[0]) for c in clash], None,
        "every way meets another only at a place of the plan" if not clash else "%d pair(s) of ways run into each other" % len(clash))
    import street_check
    street = street_check.check_street()
    row("street", street.failed, street.total)
    bad = lint_.lint(LINTED)
    row("lint", bad, None, "nothing dead" if not bad else "%d finding(s)" % len(bad))
    old = stale()
    row("town file", ["data/town.dlt is missing or was not built from the map as it is: python tools/dlmap.py build"] if old else [], None,
        "data/town.dlt is built from the map as it is" if not old else "missing or out of date")
    if args.full:
        import dlt
        import puzzle_view as pv
        import town_export as se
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
            town = se.make_town(world, state)
            try:
                info = dlt.read(town.to_bytes())
            except dlt.DltError as e:
                bad.append("%s: %s" % (state, e))
                continue
            if info["polygons"] < 200000 or len(info["places"]) != len(mg.NODES) or not info["triangles_only"] or info["kinds"][dlt.SOLID] == 0 or info["things"] != ["sea gate"]:
                bad.append("%s: the file is not the town that was meant (%d polygons, %d places)" % (state, info["polygons"], len(info["places"])))
        row("export", bad, None, "the game's file, b0 and b1, read back as the game reads it: %.0f s" % (time.time() - t))
        import geometry
        t = time.time()
        c = geometry.counts(geometry.measure(world))
        rec = geometry.recorded()
        bad = geometry.worse(c, rec) if rec is not None else ["no record: python tools/dlmap.py geometry --record"]
        row("geometry", bad, None, " ".join("%s %d" % (k, sum(c[k].values())) for k in geometry.KINDS) + " (%.0f s; none above the record)" % (time.time() - t))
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
    p = sub.add_parser("island", help="the island on paper: its checks, its findings, its plan and the harbour of slice a")
    p.add_argument("--out")
    p.set_defaults(fn=cmd_island)
    sub.add_parser("plan", help="the plan and its checks").set_defaults(fn=cmd_plan)
    sub.add_parser("cards", help="the puzzle cards and their checks").set_defaults(fn=cmd_cards)
    sub.add_parser("street", help="the street of houses in volumes and its checks").set_defaults(fn=cmd_street)
    p = sub.add_parser("shots", help="the town from every place at the height of the eye, A and B, on one sheet")
    p.add_argument("keys", nargs="*", help="places of the plan (map_graph.py NODES); all of them when none is given")
    p.add_argument("--out", help="the sheet (default build/dlmap/shots.png)")
    p.add_argument("--before", help="a sheet of an earlier run: drawn on the left of this one")
    p.add_argument("--jobs", type=int, help="processes that draw (default: the processors less one)")
    p.set_defaults(fn=cmd_shots)
    p = sub.add_parser("geometry", help="the faults of the geometry, counted and placed")
    p.add_argument("--top", type=int, default=6, help="clusters shown for each kind")
    p.add_argument("--record", action="store_true", help="write these counts as the record that check --full holds the town to")
    p.set_defaults(fn=cmd_geometry)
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
    for name, fn, help_ in (("build", cmd_build, "the town of the game from the map (data/town.dlt)"), ("play", cmd_play, "build it when needed and start the game")):
        p = sub.add_parser(name, help=help_)
        p.add_argument("--state", choices=("b0", "b1"), default="b0", help="the puzzle scenes in B: b0 the ruin before the act, b1 after it")
        p.add_argument("--at", help="start at this place of the plan (map_graph.py NODES) instead of the first frame on the quay")
        p.add_argument("--layer", choices=("A", "B"), default="B", help="the moment it starts in (B, as the game)")
        p.add_argument("--out", help="write the file here and not to data/town.dlt" if name == "build" else argparse.SUPPRESS)
        if name == "build":
            p.add_argument("--if-stale", action="store_true", help="only when the map changed since data/town.dlt was built (tools/check.ps1)")
        if name == "play":
            p.add_argument("--rebuild", action="store_true", help="build even when data/town.dlt is current")
            p.add_argument("--exe", help="the game (default build/x64/Release/DualLayer.exe, else Debug)")
        p.set_defaults(fn=fn)
    sub.add_parser("lint", help="dead code").set_defaults(fn=cmd_lint)
    sub.add_parser("clean", help="forgets the kept town").set_defaults(fn=cmd_clean)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
