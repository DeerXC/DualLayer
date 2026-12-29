"""playthrough.py - the whole game played once, from the title to the title again, in one run of the Release exe (docs/BUILD.md, Checks).

    python tools/playthrough.py                    # the run, a line for each part of it, and the menus
    python tools/playthrough.py --only aerial      # one part alone (several: aerial,stair), from a save of its own: about half a minute
    python tools/playthrough.py --pictures 180     # and a picture every 180 frames and before each key, laid out as sheets

tools/check.py plays the story through this file and nowhere else. The parts are the scripts of tests/play_*.txt, put one after another on
one clock, so the run shows that the game can be finished; each part has its marks (PARTS): what it must leave in the save, the log and the reports.
A part that fails takes the parts behind it along, as the save they need is not there. So each of those is played again alone, from the save that
it expects (save_before), and only what fails there too is a fault of its own.
Rejected: a run for each part, side by side, because no run would then go from one part into the next.
The parts that go on from a save of their own (SIDE) are played meanwhile, one after another.
The run is hidden, takes 3 to 4 minutes, and is written to build/check/playthrough/.
"""
import argparse
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import running
from running import QUIET, ROOT, text_of

EXE = ROOT / "build" / "x64" / "Release" / "DualLayer.exe"
ROUTE = ROOT / "build" / "tests" / "test_route.exe"
CHECK = ROOT / "build" / "check"            # where the scripts look for the ways of tests/ways.tsv
OUT = CHECK / "playthrough"

GALLERY = "-2.14 58.4 11.34 2.705 -0.3"     # where a game that goes on from a save starts: feet, yaw, pitch
RADIO_ROOM = "3.5 5.0 -18.0 3.14 0"           # where the thread before it ends
GAP = 120                                   # frames between two parts: a put settles
BEFORE_KEY = 3                              # frames before a key: the picture of what the player sees when it is pressed


@dataclass
class Part:
    """One script of tests/ and its marks."""
    name: str
    script: str
    title: str                              # what its line says
    first: int = 0                          # the first frame of the script that belongs to the one run
    start: str = ""                         # where she is put first in the one run; empty: where the part before left her
    alone: tuple = ("--story",)             # the options of the part played alone
    chapter: str = ""                       # the chapter whose save it goes on from (data/chapters), for a part beside the one run
    save: dict = field(default_factory=dict)    # field of the save -> the words it must hold
    never: dict = field(default_factory=dict)   # field of the save -> the words it must not hold
    log: list = field(default_factory=list)     # (pattern, the fewest, the most or None) lines of the log
    reports: list = field(default_factory=list) # (label, pattern of the state)
    files: list = field(default_factory=list)   # written beside the save


WALKED = "walked there in"
PARTS = [
    Part("opening", "play_opening", "the title, the first photo, the names and the evening remembered, played", 60, alone=("--title",),
         save=dict(photos="N1", moved="door_lantern:noon:eaves", flags="names_copied remembered"),   # hung by her own hands, in the first noon
         log=[("story: a new game", 1, None), ("the tin box is open", 1, None), ("the lantern hung under the eaves", 1, 1), ("seen in the night: lantern_saved", 1, 1),
              ("the opening: the evening she remembers", 1, 1), ("the opening is over", 1, 1)],
         reports=[("title", r"\| title"), ("box", "moment night"), ("noon1", "moment noon"), ("quay", "opening 1 festival"), ("stage", "opening 2 festival"), ("lintel", "opening 3 festival"),
                  ("home", "opening 4 festival"), ("carried", "opening 5 festival"), ("dark", "opening 5 festival"), ("surge", "opening 5 festival"), ("fallen", "opening 6"), ("night", "moment night")]),
    Part("aerial", "play_aerial", "the aerial's thread, start to end", 5490, start="-36.95 24.6 2.85 0 0", chapter="first_thread",
         save=dict(flags="aerial names_copied remembered", facts="shelter_radio radio_noise suzu_heard aerial_bent bunting_tied aerial_askew kochi_noise", photos="N1 E2 N2"),
         # the photos (docs/DESIGN.md 12.1): drawn as she reads the board, and again in the night after the line was tied elsewhere at noon
         log=[(WALKED, 4, 7), ("in vain: bunting_line_late", 1, 1), ("seen in the night: aerial_saved", 1, 1), ("said at .* by aji", 2, None), ("log paper clear: read", 1, None), ("the photos show the world as it is", 2, None)]),
    # E1 is entered after the change: Suzu is off the stage by then, so her dress cannot be seen there (data/clues.tsv)
    Part("sea_watch", "play_sea_watch", "the sea watch, start to end", 300, start=RADIO_ROOM,
         save=dict(flags="sea_watch", facts="suzu_letters suzu_practice suzu_sea sea_from_square", talked="suzu:noon", photos="N3 N6 E1"),
         never=dict(facts="stage_dress"), log=[(WALKED, 2, 2), ("E1 shown to suzu", 1, None), ("N6 shown to suzu", 1, None)]),
    Part("stair", "play_stair", "the stair, start to end", 290,
         save=dict(flags="aerial sea_watch stair", facts="broken_prop stone_arch lintel_crack gou_timber handcart_stone", talked="gou:noon", photos="N4"), log=[(WALKED, 2, 2)]),
    Part("family", "play_family", "the family's clues, played", 290,
         save=dict(facts="teru_studio spare_key chalk_drawings sora_place", talked="teru:evening", photos="E3")),
    Part("ending", "play_ending", "the finale and the ending, start to end", 290, save=dict(flags="sora"),
         # both figures play the scene that is keyed for two: cooked files that the repository does not hold (tools/skin/keyed.py)
         log=[(WALKED, 3, 3), ("link gallery_down", 1, 1), ("link gallery_up", 1, 1), ("nagi plays the scene embrace", 1, None), ("sora plays the scene embrace", 1, None)],
         reports=[("finale", "finale 1"), ("ending", "ending 1"), ("calm", "ending 4"), ("photo", "ending 6"), ("title", r"\| title")], files=["last_photo.png"]),
]
# the pause, the title again and two chapters; a chapter is played on no save, so none may be there at its end
MENUS = Part("menus", "play_menus", "the pause and the chapters, played", alone=("--title",), log=[("story: goes on from the save", 1, None)],
             reports=[("chapter", "moment night"), ("paused", r"\| pause"), ("from settings", r"\| pause"), ("played on", r"light full \| moment night *$"),
                      ("title again", r"\| title"), ("evening", "moment evening"), ("finale", "finale 1")])

# what the one run has no room for, each from a chapter's save
FAVOURS = Part("favours", "play_favours", "the small favours and Teru's lamp, played", chapter="free_part",
               save=dict(flags="awning candles teru_light", photos="N5 N6 E3"),
               log=[("seen in the night: %s_saved" % flag, 1, 1) for flag in ("awning", "candles", "teru_light")])
LOOSE = Part("loose", "play_loose", "the line left loose at noon, played", chapter="first_thread", save=dict(photos="N2"), never=dict(flags="aerial"),
             log=[("in vain: bunting_line_loose", 1, 1)])
LEE = Part("lee", "play_lee", "the awning's rope on the lee side, played", chapter="free_part", save=dict(photos="N5 E2", facts="evening_wind"), never=dict(flags="awning"),
           log=[("in vain: awning_rope_lee", 1, 1)])
CRATE = Part("crate", "play_crate", "the crate of apples under the lintel, played", chapter="first_thread", save=dict(photos="N4"), never=dict(flags="stair"),
             log=[("in vain: apple_crate_late", 1, 1)])
SKIP = Part("skip", "play_skip", "the evening remembered, passed over from the pause", log=[("the opening: the evening she remembers", 1, 1), ("the opening is over", 1, 1)],
            reports=[("remembered", "opening 0"), ("quay", "opening 1 festival"), ("night", "moment night"), ("after", "moment night")])
STAYS = Part("stays", "play_stays", "the way down asked for before the box and before the photo", alone=("--title",),
             log=[("she stays on the lighthouse: the box is shut", 1, 1), ("she stays on the lighthouse: no photo is entered yet", 1, 1), ("link lamp_down", 1, 1)],
             reports=[("shut", "moment night"), ("open", "moment night"), ("noon", "moment noon")])
SIDE = [LOOSE, LEE, CRATE, FAVOURS, MENUS, SKIP, STAYS]


def rows(path):
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")]


def script_of(part):
    return [(int(line.split(" ", 1)[0]), line.split(" ", 1)[1]) for line in rows(ROOT / "tests" / (part.script + ".txt"))]


def chained(parts):
    """[(frame, step)] of the parts on one clock; a report `part NAME` begins each."""
    steps, at = [], 0
    for part in parts:
        steps.append((at + 5, "report part " + part.name))
        if part.start:
            steps.append((at + 10, "put " + part.start))
        shift = at + GAP - part.first
        steps += [(frame + shift, step) for frame, step in script_of(part) if step != "close" and frame >= part.first]
        at = steps[-1][0]
    return steps + [(at + GAP, "close")]


def pictured(steps, every):
    """`steps` with a picture every `every` frames and before each key."""
    frames = set(range(every, steps[-1][0], every)) | {f - BEFORE_KEY for f, step in steps if step.startswith("tap")}
    return sorted(steps + [(f, "picture build/check/playthrough/%05d.png" % f) for f in frames], key=lambda s: s[0])


def fields(save):
    """The lines `field = word word` of a save."""
    return {name: words.split() for name, words in re.findall(r"(?m)^(\w+) =(.*)$", save)}


def save_before(part):
    """The save that a game has when it comes to `part`: that of a chapter (data/chapters), with the marks of the parts since."""
    if part is SKIP:
        return "[day]\nversion = 1\nflags = names_copied\nfacts =\ntalked =\nphotos = N1\nmoved =\nend = 1\n"
    if part.chapter:
        return (ROOT / "data" / "chapters" / (part.chapter + ".txt")).read_text(encoding="utf-8")
    names = [p.name for p in PARTS]
    if part.name not in names or names.index(part.name) < names.index("sea_watch"):
        return ""
    held = (ROOT / "data" / "chapters" / "free_part.txt").read_text(encoding="utf-8")
    for before in PARTS[names.index("sea_watch"):names.index(part.name)]:
        for name, words in before.save.items():
            both = sorted(set(fields(held)[name]) | set(words.split()))
            held = re.sub(r"(?m)^%s =.*$" % name, "%s = %s" % (name, " ".join(both)), held)
    return held


def play(folder, options, steps, save=""):
    """Plays `steps` in `folder`: (how it ended, log, reports, save, the seconds from the start to the first sight of a save, or None)."""
    folder.mkdir(parents=True, exist_ok=True)
    script, said, kept, log = folder / "script.txt", folder / "reports.txt", folder / "save.txt", folder / "log.txt"
    for old in (said, kept, log, folder / "last_photo.png"):
        old.unlink(missing_ok=True)
    script.write_text("".join("%d %s\n" % s for s in steps), encoding="ascii", newline="\n")
    if save:
        kept.write_text(save, encoding="utf-8", newline="\n")
    began, saved = time.monotonic(), []

    def look(_held):
        if not saved and kept.is_file():
            saved.append(time.monotonic() - began)

    run = running.watched([str(EXE), *options, "--save", str(kept), "--play", str(script), str(said), "--log", str(log)], folder / "out.txt", (log, said), look=look)
    return run, text_of(log), text_of(said), text_of(kept), saved[0] if saved else None


def end_of(run, log):
    """What is wrong with the end of a run: [] when it closed by itself with 0. A run that was stopped says how far it came."""
    if run.stopped:
        seen = re.findall(r"--play: (frame \d+|report .*)$", log, re.M)
        return [running.why_stopped(run, running.STILL, log) + ("; it came to: " + seen[-1] if seen else "")]
    return ["exit code %d" % run.code] if run.code else []


def held_up(log):
    """Where the walks of `log` stopped short: the way, the place and the point of the way that was not reached."""
    out, way = [], "a way"
    for line in log.splitlines():
        begins, stands = re.search(r"--play: walks (.+)", line), re.search(r"--play: (she stands still .+)", line)
        way = begins[1] if begins else way
        if stands:
            out.append("%s: %s" % (Path(way).stem, stands[1]))
    return out


def missing(part, log, said, save, folder):
    """What `part` did not leave; `log` and `said` are its own stretch of the run."""
    held = fields(save)
    out = ["%s %s" % (name, word) for name, words in part.save.items() for word in words.split() if word not in held.get(name, [])]
    out += ["%s without %s" % (name, word) for name, words in part.never.items() for word in words.split() if word in held.get(name, [])]
    for pattern, least, most in part.log:
        n = len(re.findall(pattern, log))
        if n < least or (most is not None and n > most):
            out.append('"%s" %d times, not %s' % (pattern, n, least if most == least else "%d or more" % least))
    out += ["the report " + label for label, state in part.reports if not re.search(r"(?m)^\d+ %s \|.*%s" % (re.escape(label), state), said)]
    out += [name for name in part.files if not (folder / name).is_file()]
    out += ["no error: " + line.strip() for line in log.splitlines() if "[ERROR]" in line] + unsaid(log)
    return held_up(log) + out if out else []            # a walk that stops short of its end is a fault only when something is missing for it


def words():
    """data/beats.tsv as {(sequence, shot of a row `seen` or ""): (its beat, its lines)}: what is shown at once and what waits for its picture."""
    parts, now = {}, None
    for row in rows(ROOT / "data" / "beats.tsv"):
        name, beat, wait, act, arg, *rest = row.split("\t") + [""] * 8
        if now is None or now[0] != name or wait == "seen":
            now = (name, arg if wait == "seen" else "")
        lines = parts.setdefault(now, (beat, []))[1]
        if act == "line":
            lines.append(rest[2])
    return parts


def unsaid(log):
    """The lines that the log says have begun and that never stood on the screen. WHY: a result was logged as seen and let go of again before its
    word came, and the run passed without the only line that says where Suzu is."""
    out, parts = [], words()
    for begun in re.finditer(r"(?:seen now|in passing): (\w+)(?:, (\w+))?", log):
        shot = "" if begun[2] in (None, "unseen") else begun[2]
        after = log[begun.end():]
        out += ["%s %s begun, its line %d never shown" % (begun[1], shot, k + 1) for k, line in enumerate(parts.get((begun[1], shot), ("", []))[1])
                if not re.search(r"said at [\d.]+ by \w+: %s\s*$" % re.escape(line), after, re.M)]
    return out


def unheard(logs):
    """The lines of the results (beat 12 of data/beats.tsv) that no run has shown."""
    return ["%s, line %d" % (" ".join(part).strip(), k + 1) for part, (beat, lines) in words().items() if beat == "12"
            for k, line in enumerate(lines) if not any(": " + line in log for log in logs)]


def told_at(log, label):
    """The second of the run at which the report `label` came (the clock of the log's lines), or None."""
    line = re.search(r"(?m)^\[ *([\d.]+)\].*--play: report %s$" % re.escape(label), log)
    return float(line[1]) if line else None


def stretch(text, part, log):
    """The lines of `text` from the report `part NAME` up to the next part's; "" when the run did not come so far."""
    head = r"--play: report part %s\b" if log else r"(?m)^\d+ part %s \|"
    begin = re.search(head % part, text)
    if not begin:
        return ""
    end = re.search(head % r"\w+", text[begin.end():])
    return text[begin.start():begin.end() + end.start() if end else len(text)]


def sheets(steps):
    """Six pictures a sheet, each under its frame, its time and the key that is pressed next."""
    from PIL import Image, ImageDraw

    keys = {f - BEFORE_KEY: step[4:] for f, step in steps if step.startswith("tap")}
    pictures = sorted(OUT.glob("[0-9]*.png"))
    for i in range(0, len(pictures), 6):
        page = Image.new("RGB", (1600, 3 * 470))
        draw = ImageDraw.Draw(page)
        for k, path in enumerate(pictures[i:i + 6]):
            frame, x, y = int(path.stem), (k % 2) * 800, (k // 2) * 470
            key = "   next key: " + keys[frame] if frame in keys else ""
            draw.text((x + 4, y + 4), "%d   %d:%02d%s" % (frame, frame // 3600, frame // 60 % 60, key), fill="white")
            page.paste(Image.open(path).convert("RGB").resize((796, 448), Image.LANCZOS), (x, y + 20))
        page.save(OUT / ("sheet_%02d.jpg" % (i // 6)), quality=90)
    return (len(pictures) + 5) // 6


def ways():
    """Writes the ways that the scripts walk, along the map as it is now (tests/ways.tsv); the names of those that are not found."""
    def one(row):
        name, moment, ends = row.split("\t")
        found = subprocess.run([str(ROUTE), moment] + ends.split(), cwd=ROOT, capture_output=True, text=True, **QUIET)
        (CHECK / name).write_text(found.stdout, encoding="ascii", newline="\n")
        return "" if found.returncode == 0 and found.stdout else name

    CHECK.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        return [name for name in pool.map(one, rows(ROOT / "tests" / "ways.tsv")) if name]


def verdict(title, wrong, note):
    """One line, read by tools/check.py; its first word."""
    state = "OK" if not wrong else "TOO SLOW" if wrong[0].startswith("TOO SLOW") else "FAIL"
    print("[%s] %s  %s" % (state, title, "missing: " + "; ".join(wrong) if wrong else note), flush=True)
    return state


def exit_code(told):
    """0 when every part is OK, running.TOO_SLOW when what is wrong had no time to end, else 1."""
    return 1 if "FAIL" in told else running.TOO_SLOW if "TOO SLOW" in told else 0


def alone(part):
    """Plays one part by itself; what is missing, and the seconds."""
    began = time.monotonic()
    folder = OUT / part.name
    begins = [(10, "put " + part.start)] if part.start else []  # where the part before left her: a save goes on from the gallery
    run, log, said, save, _ = play(folder, part.alone, begins + script_of(part), save_before(part))
    wrong = end_of(run, log) + missing(part, log, said, save, folder)
    if part is MENUS and save:
        wrong.append("no save before the first return")
    return wrong, time.monotonic() - began


def whole(every):
    """The one run through all parts; what is missing of each, by its name."""
    steps = chained(PARTS)
    if every:
        steps = pictured(steps, every)
    run, log, said, save, saved = play(OUT, ("--title",), steps)
    if every:
        print("playthrough: %d sheets in %s" % (sheets(steps), OUT.relative_to(ROOT)))
    wrong = {part.name: missing(part, stretch(log, part.name, True), stretch(said, part.name, False), save, OUT) for part in PARTS}
    before = log.split("--play: report part %s" % PARTS[0].name)[0] # the start of the game, before any part
    wrong[PARTS[0].name] += ["no error: " + line.strip() for line in before.splitlines() if "[ERROR]" in line]
    noon = told_at(log, "noon1") # the first photo: the way back from it writes the first save
    if saved is not None and noon is not None and saved < noon:
        wrong[PARTS[0].name].append("no save before the first return")
    last = PARTS[-1]    # what the game has and a part played alone does not get: it would go another way there
    more = set(fields(save).get("flags", [])) - set(fields(save_before(last))["flags"]) - set(last.save["flags"].split()) - {"lantern"} # she may go back without hanging it
    if more:
        wrong[last.name].append("save_before (data/chapters/free_part.txt) without the flags " + " ".join(sorted(more)))
    if end_of(run, log):
        reached = [part.name for part in PARTS if stretch(said, part.name, False)] or [PARTS[0].name]
        wrong[reached[-1]] = end_of(run, log) + wrong[reached[-1]]
    return wrong, steps[-1][0]


def main():
    parser = argparse.ArgumentParser(description="the whole game played once")
    parser.add_argument("--only", default="", metavar="PARTS", help="these parts alone: " + ", ".join(p.name for p in PARTS + SIDE))
    parser.add_argument("--pictures", type=int, default=0, metavar="EVERY", help="a picture every so many frames (60 a second) and before each key")
    args = parser.parse_args()
    known = {p.name: p for p in PARTS + SIDE}
    asked = [name for name in args.only.split(",") if name]
    if [name for name in asked if name not in known]:
        raise SystemExit("playthrough: the parts are " + ", ".join(known))
    for exe in (EXE, ROUTE):
        if not exe.is_file():
            raise SystemExit("playthrough: no %s (tools\\check.ps1 builds it)" % exe.relative_to(ROOT))
    shutil.rmtree(OUT, ignore_errors=True)
    lost = ways()
    told = [verdict("the ways of the played runs", ["a way for " + name for name in lost], "found on the map as it is")]

    beside, all_of_it = {}, not asked
    if not asked:
        began = time.monotonic()
        with ThreadPoolExecutor(1) as pool:
            beside = {part.name: pool.submit(alone, part) for part in SIDE}
            wrong, frames = whole(args.pictures)
        broken = [part for part in PARTS if wrong[part.name]]
        print("   the whole game in one run: %d frames, %.0f s%s" % (frames, time.monotonic() - began, "" if not broken else ", broken in: " + broken[0].name), flush=True)
        for part in PARTS:
            if part not in broken:
                verdict(part.title, [], "in the one run")
        if broken:
            told.append(verdict(broken[0].title, wrong[broken[0].name], ""))
        asked = [part.name for part in broken[1:]] + [part.name for part in SIDE]
    for name in asked:
        wrong_alone, seconds = beside[name].result() if name in beside else alone(known[name])
        told.append(verdict(known[name].title, wrong_alone, "alone, %.0f s" % seconds))
    if all_of_it and (silent := unheard([text_of(log) for log in OUT.rglob("log.txt")])):
        told.append(verdict("every line of a result is shown in some run", silent, ""))
    if set(told) != {"OK"}:
        print("   one part again: python tools/playthrough.py --only NAME (%s)" % ", ".join(known))
    return exit_code(told)


if __name__ == "__main__":
    sys.exit(main())
