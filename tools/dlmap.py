"""dlmap.py - the one entry of the map tool of DualLayer (docs/BUILD.md, The map tool).

    python tools/dlmap.py check               the paper gate on the island (docs/DESIGN.md 7.10), the paper plan, the lint, the town file and the audit of sense;
                                              `check files island` those tables alone (tools/check.py runs them side by side)
    python tools/dlmap.py build               the town of the game, data/town.dlt, made from the island and read back by the rules of the game's parser; prints what moved since the build before
    python tools/dlmap.py moved               lists what moved on the island between the last two builds, by district (tools/map/moved.py)
    python tools/dlmap.py play                builds it when the plan changed since, and starts the game on it (build/x64/Release, else Debug)
    python tools/dlmap.py plan                the net of ways (build/dlmap/net.png)
    python tools/dlmap.py numbers             the numbers and tables that docs/DESIGN.md quotes, measured on the island
    python tools/dlmap.py shot [NAME ...]     pictures of the island from named places (a study with the software renderer, not the game; `shot list` names them)
    python tools/dlmap.py export-area NAME [X0 Y0 X1 Y1] the blockout of an area of the island as glTF (build/art/NAME_blockout.glb), to model over in Blender (docs/ARCHITECTURE.md, Hand-made art)
    python tools/dlmap.py lint                code that nothing reads (dead functions, unused imports and locals, dead branches)
    python tools/dlmap.py clean               forgets the pictures kept in build/dlmap

The town is built from the files of tools/map (the island) and the .glb and .png of art/; data/town.source holds the hash it was built from. Exit code 0
when everything passed, 1 when a check failed, 2 when the command is wrong.
"""
import argparse
import hashlib
import os
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(TOOLS)
MAP = os.path.join(TOOLS, "map")
CACHE = os.path.join(REPO, "build", "dlmap")
TOWN_FILE = os.path.join(REPO, "data", "town.dlt")
MOVED_DIR = os.path.join(REPO, "build", "moved")   # the snapshots of the last two builds of data/town.dlt (moved.py)
TOWN_SOURCE = os.path.join(REPO, "data", "town.source")     # the hash of the plan that data/town.dlt was built from (one line beside it)
# Neither file is in git: the town is built from the plan (it is to the plan what an exe is to the source). A fresh clone runs
# `python tools/dlmap.py build` once (tools/check.ps1 does it when the town is missing or older than the plan).
TOWN_DIRS = ("", "island", os.path.join("island", "parts"), os.path.join("island", "solids"), "town")      # the folders of the tool whose files decide what the town is
LINTED = [os.path.join(MAP, d) for d in TOWN_DIRS] + [os.path.join(MAP, "preview"), os.path.join(MAP, "plan"), os.path.join(TOOLS, "dlmap.py"), os.path.join(TOOLS, "shots.py")]   # shots.py reads the views of the spec
sys.path.insert(0, MAP)

import lint as lint_  # noqa: E402

OPENING = os.path.join(REPO, "data", "opening.tsv")
NOT_THE_TOWN = ("lint.py", "checks.py", "sense.py", "area.py", "moved.py")   # files of the tool that do not change what the town is (the preview folder is not hashed at all)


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


# ------------------------------------------------------------------------------------------------------------------------------------- the commands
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


def _island():
    from island import world
    t0 = time.time()
    t, blds = world.build_world()
    print("island built: %d ways, %d buildings (%.1f s)" % (len(t["ways"]), len(blds), time.time() - t0))
    return t, blds


def cmd_numbers(args):
    """Prints the numbers and the tables that docs/DESIGN.md quotes, measured on the built island."""
    from island import numbers
    t, blds = _island()
    n, rows, loops = numbers.measure(t, blds)
    for k, v in n.items():
        print("%-14s %s" % (k, v))
    print("\n".join([""] + rows + [""] + loops))
    return 0


def cmd_plan(args):
    from preview import plan
    t, blds = _island()
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, "net.png")
    plan.draw(t, blds, path)
    print(os.path.relpath(path, REPO))
    return 0


def cmd_shot(args):
    from preview import shots
    if args.names == ["list"]:
        print("\n".join(shots.NAMES))
        return 0
    t, blds = _island()
    os.makedirs(CACHE, exist_ok=True)
    for name in args.names or ["firstB", "firstA", "aerialA"]:
        path = os.path.join(CACHE, "v_%s.png" % name)
        secs = shots.shot(t, blds, name, path, small=not args.large)
        print("%s (%.0f s)" % (os.path.relpath(path, REPO), secs))
    return 0


def build_town(args):
    """Writes the town of the game (data/town.dlt, or --out) from the plan and reads it back by the rules of the game's parser. Returns the summary of what was read."""
    import dlt
    import town as town_
    t = time.time()
    path = args.out or TOWN_FILE
    source = source_hash()                                      # before the build: a file saved while it runs leaves the town out of date
    snap = {} if path == TOWN_FILE else None                    # only the town of the game is compared with the one before it
    town = town_.make_town(snap)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    size = town.write(path)
    summary = dlt.read(path)
    if path == TOWN_FILE:
        from town import homes_tsv, slice_csv
        slice_csv.write(os.path.join(os.path.dirname(path), "slice.csv"), town.finds)
        homes_tsv.write_doors(os.path.join(os.path.dirname(path), "doors.tsv"), town.homes)
        with open(TOWN_SOURCE, "w", encoding="utf-8", newline="\n") as f:
            f.write(source + "\n")
    print("%s: %d polygons (%d terrain, %d water), %d materials, %d places, %d lamps, %d thing(s), %d plants, %.2f MB, in %.1f s" % (
        os.path.relpath(path, REPO), summary["polygons"], summary["kinds"][dlt.TERRAIN], summary["kinds"][dlt.WATER], len(summary["materials"]), len(summary["places"]), summary["lamps"],
        len(summary["things"]), len(summary["plants"]), size / 1e6, time.time() - t))
    if snap is not None:
        import moved
        snap["source"] = source
        old = moved.save(snap, MOVED_DIR)
        print(moved.summary(old, snap) if old else "moved since the last build: no build before this one to compare with (build/moved)")
    return summary


def cmd_build(args):
    if args.if_stale and not stale():
        print("data/town.dlt is built from the plan as it is")
        return 0
    build_town(args)
    return 0


def cmd_moved(args):
    """Every thing that moved and every cell drawn differently between the last two builds of data/town.dlt, by district."""
    import moved
    last, before = os.path.join(MOVED_DIR, "last.json"), os.path.join(MOVED_DIR, "before.json")
    if not os.path.isfile(before):
        print("moved: two builds are needed (python tools/dlmap.py build, twice); build/moved has %s" % ("one" if os.path.isfile(last) else "none"))
        return 1
    old, new = moved.load(before), moved.load(last)
    print("from the build of %s to the build of %s:" % (old["source"], new["source"]))
    print("\n".join(moved.listing(old, new)))
    return 0


def cmd_export_area(args):
    """Writes the blockout of the area X0..X1, Y0..Y1 (metres, the island's axes) of the town as built now, for Blender (town/area.py). Without a
    box, an area of hand-made art takes its own (spec.ART `area`)."""
    import town as town_
    from town import area
    from island import spec
    box = [args.x0, args.y0, args.x1, args.y1]
    if box.count(None) == 4 and args.name in spec.ART:
        box = list(spec.ART[args.name]["area"])
    if None in box:
        print("export-area: give X0 Y0 X1 Y1, or the name of an area of spec.ART (%s)" % ", ".join(spec.ART))
        return 1
    town = town_.make_town()
    data, summary = area.export(town, *box)
    path = args.out or os.path.join(REPO, "build", "art", args.name + "_blockout.glb")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    for name, n in summary.items():
        print("  %-28s %6d triangles" % (name, n))
    print("%s: %.2f MB" % (os.path.relpath(path, REPO), len(data) / 1e6))
    return 0


def find_exe(wanted):
    if wanted:
        return wanted if os.path.isfile(wanted) else None
    for config in ("Release", "Debug"):                        # the Release build bakes the town in a second; the Debug build checks every step of the standard library
        path = os.path.join(REPO, "build", "x64", config, "DualLayer.exe")
        if os.path.isfile(path):
            return path
    return None


def cmd_play(args):
    if args.rebuild or stale():
        build_town(args)
    else:
        print("data/town.dlt is built from the plan as it is: not built again (--rebuild to force)")
    exe = find_exe(args.exe)
    if exe is None or not sys.platform.startswith("win"):
        print("start the game from the repository folder: build\\x64\\Release\\DualLayer.exe (build it with tools\\check.ps1 -Fast)")
        return 2 if sys.platform.startswith("win") else 0
    subprocess.Popen([exe, "--moment", "evening"], cwd=REPO)         # --moment: the town's own start, not the story's; the working directory has shaders/, config/ and data/ (as under the debugger)
    print("started %s; the log is logs/dual.log" % os.path.relpath(exe, REPO))
    return 0


def cmd_sense(args):
    """The audit of sense on the town file as it is built (island/sense.py): what could not exist or be used."""
    import dlt
    from island import sense, spec, world
    t, blds = _island()
    lines, count = sense.findings(dlt.read(TOWN_FILE, geometry=True), t, blds, world.shared(t, blds).plan, spec.WATER_Z)
    print("\n".join(lines))
    print("%d findings (%s)" % (sum(count.values()), ", ".join("%d %s" % (n, k) for k, n in count.items())))
    return 0


TABLES = ("files", "island", "plan", "sense")


def cmd_check(args):
    """The tables of the check, or those that are named: tools/check.py runs each as a program of its own, side by side."""
    from island import checks
    rows, failed_any, began = [], False, time.time()
    wanted = args.tables or TABLES
    if set(wanted) - set(TABLES):
        raise SystemExit("dlmap check: the tables are " + ", ".join(TABLES))

    def row(name, failed, total, note=""):
        nonlocal failed_any, began
        failed_any |= bool(failed)
        rows.append((name, "%d checks" % total if total is not None else "", "FAIL" if failed else "OK", "%4.0f s" % (time.time() - began), note))
        began = time.time()
        for f in failed:
            print("  FAIL (%s): %s" % (name, f))
    old = stale()
    if "files" in wanted:
        bad_lint = lint_.lint(LINTED)
        row("lint", bad_lint, None, "nothing dead" if not bad_lint else "%d finding(s)" % len(bad_lint))
        row("town file", ["data/town.dlt is missing or was not built from the island as it is: python tools/dlmap.py build"] if old else [], None,
            "data/town.dlt is built from the island as it is" if not old else "missing or out of date")
    if set(wanted) - {"files"}:
        t, blds = _island()
    if "island" in wanted:
        import town as town_
        results, info = checks.run(t, blds, art=town_.art_triangles())
        lines, bad = checks.report(results)
        print("\n".join(lines))
        row("island", ["%s %s" % (n, d) for n, ok, d in results if not ok and not checks.known_open(checks.KNOWN_OPEN, n, d)], len(results),
            "the paper gate of DESIGN 7.10; %d known open; %s" % (sum(1 for _, ok, _d in results if not ok) - bad, info["coverage"]))
    if "plan" in wanted:
        from plan import checks as plan_checks, harbour as plan_harbour
        pres, pinfo = plan_checks.run(plan_harbour.slice_plan((t, blds)))
        row("slice plan", ["%s %s" % (n_, d_) for n_, ok, d_ in pres if not ok and not checks.known_open(plan_checks.KNOWN_OPEN, n_, d_)], len(pres),
            "the paper plan of the harbour and the market (docs/DESIGN.md 7.12): %d things to find, %d loops; %d known open" % (
                pinfo["harbour: things to find"] + pinfo["market: things to find"], pinfo["loops"], sum(1 for n_, ok, d_ in pres if not ok and checks.known_open(plan_checks.KNOWN_OPEN, n_, d_))))
    if "sense" in wanted and old:                                            # the audit of sense reads the town file: only one built from this island
        row("sense", ["not looked at: data/town.dlt is missing or out of date"], None, "python tools/dlmap.py build")
    elif "sense" in wanted:
        import dlt
        from island import sense, spec, world
        _lines, count = sense.findings(dlt.read(TOWN_FILE, geometry=True), t, blds, world.shared(t, blds).plan, spec.WATER_Z)
        row("sense", ["%d findings of the rule '%s': python tools/dlmap.py sense" % (count[k], k) for k in sense.GATE if count[k]], None,
            "nothing drawn in the air, no line with a free end, no layer over a floor (island/sense.py); open: " + (", ".join("%d %s" % (n, k) for k, n in count.items() if k not in sense.GATE and n) or "none"))
    width = max(len(r[0]) for r in rows)
    print()
    for name, n, verdict, seconds, note in rows:
        print("[%-4s] %-*s %-11s %s  %s" % (verdict, width, name, n, seconds, note))
    return 1 if failed_any else 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="dlmap", description="the map tool of DualLayer", epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("check", help="the paper gate on the island, the paper plan, the lint, the town file and the audit of sense")
    p.add_argument("tables", nargs="*", metavar="TABLE", help="these alone: " + ", ".join(TABLES))
    p.set_defaults(fn=cmd_check)
    sub.add_parser("sense", help="the audit of sense: what stands on nothing, hangs on nothing or is no stair (the town file must be built)").set_defaults(fn=cmd_sense)
    sub.add_parser("moved", help="what moved on the island between the last two builds, by district").set_defaults(fn=cmd_moved)
    sub.add_parser("numbers", help="the numbers and tables that docs/DESIGN.md quotes").set_defaults(fn=cmd_numbers)
    sub.add_parser("plan", help="the net of ways (build/dlmap/net.png)").set_defaults(fn=cmd_plan)
    p = sub.add_parser("shot", help="pictures of the island from named places (a study)")
    p.add_argument("names", nargs="*", help="firstB firstA aerialA ... (shot list names them)")
    p.add_argument("--large", action="store_true", help="1600 x 900 with supersampling (800 x 450 otherwise)")
    p.set_defaults(fn=cmd_shot)
    for name, fn, help_ in (("build", cmd_build, "the town of the game from the plan (data/town.dlt)"), ("play", cmd_play, "build it when needed and start the game")):
        p = sub.add_parser(name, help=help_)
        p.add_argument("--out", help="write the file here and not to data/town.dlt" if name == "build" else argparse.SUPPRESS)
        if name == "build":
            p.add_argument("--if-stale", action="store_true", help="only when the plan changed since data/town.dlt was built (tools/check.ps1)")
        else:
            p.add_argument("--rebuild", action="store_true", help="build the town even when it is current")
            p.add_argument("--exe", help="the game to start (default build/x64/Release, else Debug)")
        p.set_defaults(fn=fn)
    p = sub.add_parser("export-area", help="the blockout of an area as glTF, to model over in Blender (docs/ARCHITECTURE.md, Hand-made art)")
    p.add_argument("name", help="the name of the piece (the file is build/art/NAME_blockout.glb)")
    for k in ("x0", "y0", "x1", "y1"):
        p.add_argument(k, type=float, nargs="?", help="the area, in metres on the island's axes (default: spec.ART's for an area of art)")
    p.add_argument("--out", help="write the file here instead")
    p.set_defaults(fn=cmd_export_area)
    sub.add_parser("lint", help="code that nothing reads").set_defaults(fn=cmd_lint)
    sub.add_parser("clean", help="forget the pictures kept in build/dlmap").set_defaults(fn=cmd_clean)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
