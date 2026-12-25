"""map_checks.py - the checks of the map, side by side: `dlmap check` and each file of tools/map/tests as a program of its own.

    python tools/map_checks.py              # all of them; what fails is printed whole, and the seconds of each
    python tools/map_checks.py art parts    # these test files alone (test_art.py, test_parts.py)

WHY: one after the other they took over 5 minutes on one core, with the game's own checks waiting behind them. They read the town file and write
nothing beside it, so tools/check.ps1 lets them run while the game is built and played. A failing test alone: python -m unittest -v, in tools/map/tests.
"""
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / "tools" / "map" / "tests"
SIDE = 4                                    # at a time: each holds the whole island (some hundred MB), and the game is played meanwhile


def run(job):
    name, command = job
    began = time.monotonic()
    done = subprocess.run([sys.executable, "-W", "ignore::ResourceWarning", *command], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return name, done.returncode, done.stdout + done.stderr, time.monotonic() - began


def main():
    jobs = [("dlmap check", ["tools/dlmap.py", "check"])]
    # WHY every file by its name on the disk: a list kept here would miss the next one
    jobs += [(p.stem, ["-m", "unittest", "discover", "-s", str(TESTS), "-p", p.name]) for p in sorted(TESTS.glob("test_*.py"))]
    if sys.argv[1:]:
        asked = ["test_" + name for name in sys.argv[1:]]
        lost = [name for name in asked if name not in [j[0] for j in jobs]]
        if lost:
            raise SystemExit("map_checks: no file " + ", ".join(lost))
        jobs = [j for j in jobs if j[0] in asked]
    began, bad = time.monotonic(), 0
    with ThreadPoolExecutor(SIDE) as pool:
        for name, code, said, seconds in pool.map(run, jobs):
            bad += code != 0
            if code or name == "dlmap check":
                print(said.rstrip())
            print("[%s] %-14s %4.0f s" % ("FAIL" if code else "OK", name, seconds), flush=True)
    print("map checks: %d of %d passed, %.0f s" % (len(jobs) - bad, len(jobs), time.monotonic() - began))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
