"""shots.py - a piece of the hand-made art as the game shows it (DESIGN 6.9, docs/BUILD.md "Making a piece of the harbour"): the Release exe draws each
view of the piece in the evening and in the storm night, and the pictures are laid out as one sheet, a row for each view, the evening on the left.

    python tools/shots.py hut                              # the views of spec.ART ... views["hut"]
    python tools/shots.py terrain                          # a study of the whole map (spec.STUDY_VIEWS)
    python tools/shots.py hut --start -21 2.6 -27 -0.98    # one view from this start instead (feet x, height, island y, yaw, [pitch])

The pictures and the sheet go to build/art/PIECE/ (shot_VIEW_evening.png, shot_VIEW_night.png, shots.jpg). The exe draws data/town.dlt, so the piece is baked
first (tools/harbour.ps1 -Only PIECE -Shots does both). Frame 120 of a run in fixed steps: the body has landed and the camera has settled.

All the pictures come from one run of the exe (--shots, src/app/CommandLine.h), whose window is never shown: the author keeps the screen and the focus while it
draws. tools/same.py frame and tools/views.py shoot through game_shots too.
"""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
EXE = ROOT / "build" / "x64" / "Release" / "DualLayer.exe"
FRAMES = "120"
MOMENTS = ("evening", "night")       # each view of a piece, left to right
ROW_HEIGHT = 540                     # each picture's height on the sheet
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "map")]
import running  # noqa: E402
from island import spec  # noqa: E402


def views_of(piece):
    """[(name, start)] of a piece from spec.ART, or of a study of the whole map from spec.STUDY_VIEWS; a start is the numbers of --start, empty for
    the town's own first frame."""
    for area in spec.ART.values():
        if piece in area.get("views", {}):
            return list(area["views"][piece])
    if piece in spec.STUDY_VIEWS:
        return list(spec.STUDY_VIEWS[piece])
    raise SystemExit("shots: %s has no views in spec.ART or spec.STUDY_VIEWS (give --start)" % piece)


def game_shots(jobs, listing, size=None):
    """Draws [(out, moment, start)] in one run of the exe (--shots, the list written to `listing`); a moment is the name of a scenery or FROM>TO, a
    start is the numbers of --start, empty for the town's own; `size` is "WxH", None for the size of the config. Returns the outs the exe did not
    write (logs/dual.log says why)."""
    lines = []
    for out, moment, start in jobs:
        out.unlink(missing_ok=True)
        lines.append(" ".join([str(out), moment, FRAMES] + ["%g" % float(v) for v in start]))
    listing.write_text("\n".join(lines) + "\n", encoding="utf-8")
    command = [str(EXE), "--shots", str(listing)] + (["--size", size] if size else [])
    run = running.watched(command, listing.with_suffix(".out"), (ROOT / "logs" / "dual.log",))
    if run.stopped:
        print("shots: the game " + running.why_stopped(run, running.STILL, running.text_of(ROOT / "logs" / "dual.log")))
    return [out for out, _, _ in jobs if not out.is_file()]


def sheet(rows, out):
    """The pictures as one sheet: a row for each view (MOMENTS), its name over it."""
    tiles = []
    for name, paths in rows:
        ims = [Image.open(p).convert("RGB") for p in paths]
        tiles.append((name, [im.resize((im.width * ROW_HEIGHT // im.height, ROW_HEIGHT)) for im in ims]))
    width = max(sum(im.width + 8 for im in ims) for _, ims in tiles)
    page = Image.new("RGB", (width, len(tiles) * (ROW_HEIGHT + 30)), "white")
    draw = ImageDraw.Draw(page)
    for k, (name, ims) in enumerate(tiles):
        y = k * (ROW_HEIGHT + 30)
        draw.text((6, y + 8), "%s   %s" % (name, " | ".join(MOMENTS)), fill="black")
        x = 0
        for im in ims:
            page.paste(im, (x, y + 30))
            x += im.width + 8
    page.save(out, quality=88)


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("piece")
    p.add_argument("--start", type=float, nargs="+", help="feet x, height, island y, yaw, [pitch]")
    a = p.parse_args()
    if a.start is not None and len(a.start) not in (4, 5):
        raise SystemExit("shots: --start takes 4 or 5 numbers")
    if not EXE.is_file():
        raise SystemExit("shots: no Release exe (%s): build Release first" % EXE)
    views = [("start", tuple(a.start))] if a.start else views_of(a.piece)
    folder = ROOT / "build" / "art" / a.piece
    folder.mkdir(parents=True, exist_ok=True)
    rows, jobs = [], []
    for name, start in views:
        paths = [folder / ("shot_%s_%s.png" % (name, moment)) for moment in MOMENTS]
        jobs += [(path, moment, start) for path, moment in zip(paths, MOMENTS)]
        rows.append((name, paths))
    missing = game_shots(jobs, folder / "shots.txt")
    for path in missing:
        print("shots: %s was not written (logs/dual.log says why)" % path.name)
    if missing:
        return 1
    out = folder / "shots.jpg"
    sheet(rows, out)
    print("shots: %s (%d views, %s)" % (out.relative_to(ROOT).as_posix(), len(rows), " | ".join(MOMENTS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
