"""portraits.py - the faces of a talk (docs/DESIGN.md 3.11): a cooked character photographed by the game itself.

    python tools/skin/portraits.py nagi build/skin/player.dls          # data/portraits/nagi_neutral.png and the other three
    python tools/skin/portraits.py sora build/skin/sora.dls --sheet build/art/sora.jpg      # and the four side by side

The figure stands on the quay at noon with the sea behind her; the camera goes round to her face and close (a played run,
src/app/Script.h). A face is VRoid's own expressions, by the shares in data/character/portraits.toml, added to the vertices of a
copy of the file for good (cook.rest_face). Beside a portrait taken in VRoid it has the
game's light, hair and cloth, and is taken again by one command when any of them changes.
"""
import argparse
import pathlib
import subprocess
import sys
import tomllib

import numpy as np
from PIL import Image

import clips
import cook

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from running import QUIET  # noqa: E402

EXE = ROOT / "build/x64/Release/DualLayer.exe"
SHARES = ROOT / "data/character/portraits.toml"
OUT = ROOT / "data/portraits"
WORK = ROOT / "build/portraits"
HERS = ROOT / "build/skin/player.dla"
FACES = ("neutral", "smile", "surprise", "sorrow")
WINDOW = 1600                       # pixels: the picture is cut from the middle of it
SIDE = 384                          # pixels of a portrait: three times what the card shows at 1080 lines


def with_face(source, shares, out):
    """A copy of the cooked file `source`, with its motion, whose face at rest is moved by `shares` of its expressions."""
    data = bytearray(source.read_bytes())
    cooked = cook.read_dls(source)
    known = np.zeros(1, cook.VERTEX)                                # the vertices are found by the first of them
    known["p"], known["n"] = cooked["positions"][0], cooked["normals"][0]
    at = data.find(known.tobytes()[:24])
    vertices = np.ndarray(len(cooked["positions"]), cook.VERTEX, data, at)
    if not np.array_equal(vertices["p"], cooked["positions"].astype(np.float32)):
        raise SystemExit("portraits: %s is not laid out as cook.py writes it" % source)
    cook.rest_face(cooked, shares)
    vertices["p"] = cooked["positions"]
    out.write_bytes(data)
    # in the traveller's place the game asks for every motion of the traveller: those the person has not are Nagi's, never shown here
    motion = {**dict(clips.read_dla(HERS)), **dict(clips.read_dla(source.with_suffix(".dla")))}
    if "stand" in motion:
        motion["idle_l"] = motion["idle_r"] = motion["stand"]
    clips.write_dla(list(motion.items()), out.with_suffix(".dla"))


def shoot(skin, person, picture, outlined):
    """One picture of the game, `outlined` for Nagi alone: `person` holds the place and the ways of the camera (portraits.toml)."""
    steps = ["5 click 800 800", "8 wheel 8", "12 look %d %d" % tuple(person["look"]), "%d picture %s" % (person["frame"], picture.as_posix()),
             "%d close" % (person["frame"] + 2)]
    script = WORK / "play.txt"
    script.write_text("\n".join(steps) + "\n", encoding="utf-8")
    command = [str(EXE), "--start", *[str(v) for v in person["start"]], "--light", "noon", "--moment", "noon", "--play", str(script),
               str(WORK / "play.out"), "--size", "%dx%d" % (WINDOW, WINDOW), "--player-skin", str(skin.relative_to(ROOT))] + ["--no-outline"] * (not outlined)
    if subprocess.run(command, cwd=ROOT, timeout=120, **QUIET).returncode != 0 or not picture.is_file():
        raise SystemExit("portraits: the game made no picture (logs/dual.log)")
    if "base pose" in (ROOT / "logs/dual.log").read_text(encoding="utf-8", errors="replace"):
        raise SystemExit("portraits: the motion was refused, the person stood in the base pose (logs/dual.log)")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("name", help="the person, as data/people.tsv names them")
    parser.add_argument("skin", type=pathlib.Path, help="the cooked character, its motion (.dla) beside it")
    parser.add_argument("--out", type=pathlib.Path, default=OUT, help="another folder than data/portraits, for a figure that is still on trial")
    parser.add_argument("--sheet", type=pathlib.Path, help="the four side by side, to look at")
    args = parser.parse_args()
    person = tomllib.loads(SHARES.read_text(encoding="utf-8"))[args.name]
    WORK.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    left, top, side = person["cut"]
    made = []
    for face in FACES:
        skin = WORK / (args.name + ".dls")
        with_face(args.skin.resolve(), person[face], skin)
        whole = WORK / ("%s_%s.png" % (args.name, face))
        whole.unlink(missing_ok=True)
        shoot(skin, person, whole, args.name == "nagi")
        picture = Image.open(whole).convert("RGB").crop((left, top, left + side, top + side))
        picture = picture.resize((SIDE, SIDE), Image.LANCZOS)
        picture.save(args.out / ("%s_%s.png" % (args.name, face)))
        made.append(picture)
    if args.sheet:
        sheet = Image.new("RGB", (SIDE * len(made), SIDE))
        for k, picture in enumerate(made):
            sheet.paste(picture, (SIDE * k, 0))
        sheet.save(args.sheet, quality=92)


if __name__ == "__main__":
    main()
