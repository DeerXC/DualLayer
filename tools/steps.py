"""steps.py - the runner of a check: a list of steps, each a program and the marks that it must leave. tools/check.py holds the list.

A step ends in one of six ways:
    OK        every mark is there
    WARN      only a mark is missing that warns
    FAILED    a mark is missing, or the program stood still
    TOO SLOW  the program was still at work at the end of its time: no answer
    NOT RUN   what it needs failed or is not there: no answer either
    SKIPPED   not asked for, or nothing that it reads has changed since it was OK
The check has passed when no step is FAILED, TOO SLOW or NOT RUN.

Beside each other: a step begins as soon as what it needs is done, no other step of its lane runs, and its memory is free. One that waits for memory alone keeps
                   those behind it in the list waiting too: the small ones took the memory again and again, and the longest step began last.
Skipped:           a step says which files it reads and makes. A hash of their contents, of the step's command and of the check's own files is kept when it was OK.
                   The same hash again: the same answer. WHY contents: a checkout or an unzipped file has any date. A step that names no file is never skipped.
                   The compiler and the driver are not in the hash: -Again after a change of them.
Saved meanwhile:   a file that a step reads was saved while it ran, so nobody knows which contents it saw: OK becomes WARN, or FAILED for a `strict` step.
"""
import hashlib
import json
import platform
import re
import shutil
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import running
from running import ROOT, text_of

CHECK = ROOT / "build" / "check"            # a folder for each step: what it printed, its log, its reports
GREEN = CHECK / "green.json"                # name of a step -> the hash it was OK with
OK, WARN, FAILED, SLOW, NOT_RUN, SKIPPED = "OK", "WARN", "FAILED", "TOO SLOW", "NOT RUN", "SKIPPED"
BAD = (FAILED, SLOW, NOT_RUN)
OUT_OF_SIGHT = 60    # UNITS: s, after which a game that runs outside the job of its step (Step.grows) has taken its memory
UNCHANGED = "nothing that it reads has changed since it passed"
SAVED = "a file that it reads was saved while it ran: run it again"


@dataclass
class Mark:
    """One thing that a step must leave. `test` gets what the step left and answers "" or what is wrong."""
    title: str
    test: Callable
    warns: bool = False


@dataclass
class Step:
    name: str
    command: list = field(default_factory=list)     # the program and its words, from the root of the repository
    marks: list = field(default_factory=list)
    needs: tuple = ()                               # names of steps that must be OK before
    do: Callable = None                             # in place of a command: a function that gives a Result
    lane: str = ""                                  # steps of one lane run one after another
    memory: float = 0.5                             # UNITS: GB that it takes at most (the table of a check tells what it took)
    still: int = running.STILL                      # UNITS: s
    limit: int = running.LIMIT                      # UNITS: s
    frames: bool = False                            # a run of the game: only its log and its reports are signs of life
    grows: tuple = ()                               # files under the root that grow while it works, for a program that starts the game by itself
    env: dict = field(default_factory=dict)         # variables of its own
    first: bool = False                             # goes before the others where the processor is short
    reads: tuple = ()                               # patterns of files under the root
    makes: tuple = ()                               # files that later steps use: gone or changed, the step runs again
    brings: str = ""                                # a file that is laid into its folder as save.txt
    always: bool = False                            # never skipped as unchanged
    strict: bool = False                            # what it makes is used by others: a file saved while it runs fails it
    skip: str = ""                                  # why it is not asked for


@dataclass
class Result:
    state: str
    detail: str = ""
    seconds: float = 0.0
    began: float = 0.0                              # UNITS: s, on the clock of time.monotonic; 0: it did not run
    memory: float = 0.0                             # UNITS: GB, the most that it held
    lines: list = field(default_factory=list)       # shown under the row
    saved: bool = False                             # a file that it reads was saved while it ran


@dataclass
class Left:
    """What a step left: read by its marks."""
    folder: Path
    run: running.Run
    out: str        # what it printed
    log: str        # the log of the game
    said: str       # the reports of a played run


# ---- marks

def ends(code=0):
    return Mark("exit code %s" % (code if code < 256 else hex(code)), lambda left: "" if left.run.code == code else "exit code %d" % left.run.code)


def has(title, where, pattern, least=1, most=None, warns=False):
    """`pattern` stands at least `least` and at most `most` times in `where`: out, log or said (Left)."""
    def test(left):
        found = re.findall("(?m)" + pattern, getattr(left, where))
        return "" if len(found) >= least and (most is None or len(found) <= most) else "found %d times" % len(found)
    return Mark(title, test, warns)


def none(title, where, pattern, warns=False):
    """No line of `where` has `pattern`; the first that has it is told."""
    def test(left):
        lines = [line.strip() for line in getattr(left, where).splitlines() if re.search(pattern, line)]
        return "%d line(s), first: %s" % (len(lines), lines[0]) if lines else ""
    return Mark(title, test, warns)


def report(label, pattern, title="", warns=False):
    """The report `label` of a played run holds `pattern`."""
    def test(left):
        states = re.findall(r"(?m)^\d+ %s \| (.*)$" % re.escape(label), left.said)
        return "no such report" if not states else "" if re.search(pattern, states[0]) else "the state says: " + states[0].strip()
    return Mark(title or "report " + label, test, warns)


def written(name):
    """The file `name` of the step's folder is there. The folder is emptied before the run, so it is this run's."""
    return Mark("writes " + name, lambda left: "" if running.size_of(left.folder / name) > 0 else "not written")


# ---- one step

def folder_of(name):
    return CHECK / re.sub(r"\W+", "_", name).strip("_")


def judge(step, left):
    """The answer of a program that has run."""
    wrong = [(mark, said) for mark, said in ((mark, mark.test(left)) for mark in step.marks) if said]
    why = running.why_stopped(left.run, step.still, left.log or left.out)
    state = OK
    if wrong:
        state = WARN if all(mark.warns for mark, _ in wrong) else FAILED
    if left.run.stopped:
        state = SLOW if left.run.stopped == "too slow" else FAILED
    elif state == FAILED and left.run.code == running.TOO_SLOW:
        state = SLOW
    lines = ["%s: %s" % (mark.title, said) for mark, said in wrong] + ([why] if why else [])
    if state in BAD:
        lines += [line.rstrip() for line in left.out.splitlines() if line.strip()][-15:] + ["all of it: " + str(left.folder.relative_to(ROOT))]
    detail = "%d mark(s)" % len(step.marks) if not lines else why or lines[0]
    return Result(state, detail, left.run.seconds, memory=left.run.memory, lines=lines if len(lines) > 1 else [])


def run_step(step, held=None):
    """Runs one step whatever it needs; never raises. `held`: takes the GB that it holds now, by its name."""
    began = time.monotonic()
    try:
        if step.do:
            result = step.do()
        else:
            folder = folder_of(step.name)
            if folder.is_dir():
                shutil.rmtree(folder)                                   # only what THIS run writes may count
            folder.mkdir(parents=True)
            if step.brings:
                shutil.copy(ROOT / step.brings, folder / "save.txt")
            out, log, said = folder / "out.txt", folder / "log.txt", folder / "reports.txt"
            signs = (log, said) if step.frames else ()
            if step.grows:
                signs = (out, *(ROOT / p for p in step.grows))

            def look(gb):
                if held is not None:
                    held[step.name] = step.memory if step.grows and time.monotonic() - began > OUT_OF_SIGHT else gb
            run = running.watched(step.command, out, signs, step.still, step.limit, step.first, look, step.env)
            result = judge(step, Left(folder, run, text_of(out), text_of(log), text_of(said)))
    except OSError as error:                                            # the program or a file that it needs is not there
        result = Result(NOT_RUN, str(error))
    result.began, result.seconds = began, time.monotonic() - began
    return result


# ---- what has not changed

digests = {}        # (path, date, size) -> digest, of this check: a file that three steps read is read once


def digest(path):
    stat = path.stat()
    key = (path, stat.st_mtime_ns, stat.st_size)
    if key not in digests:
        digests[key] = hashlib.sha256(path.read_bytes()).hexdigest()
    return digests[key]


def hash_of(step, made=True):
    """The hash of all that decides the answer of `step`; "" when there is none: no files are named, or one that it makes or is brought is gone.
    `made` False: without what it makes, to see whether what it reads stayed the same while it ran."""
    brought = (step.brings,) * bool(step.brings)
    if not step.reads or any(not (ROOT / name).is_file() for name in brought + step.makes * made):
        return ""
    own = [ROOT / "tools" / name for name in ("check.py", "steps.py", "running.py")]
    read = [p for pattern in step.reads + brought for p in ROOT.glob(pattern) if p.is_file() and "__pycache__" not in p.parts]
    made = [ROOT / name for name in step.makes] if made else []
    whole = hashlib.sha256(json.dumps([step.command, step.env, platform.node(), platform.python_version()]).encode())
    for path in own + sorted(set(read)) + made:
        whole.update(("%s %s\n" % (path.relative_to(ROOT).as_posix(), digest(path))).encode())
    return whole.hexdigest()


def greens():
    try:
        return json.loads(GREEN.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}           # never OK here


def is_green(step):
    now = "" if step.always else hash_of(step)
    return bool(now) and greens().get(step.name) == now


def keep_green(step):
    known = greens()
    known[step.name] = hash_of(step)
    CHECK.mkdir(parents=True, exist_ok=True)
    GREEN.write_text(json.dumps(known, indent=1), encoding="utf-8", newline="\n")


# ---- all steps

def fits(step, others, held):
    """Whether there is memory for `step` beside `others`: what is free now, less what each of them will still take (`held`: the GB that it has). WHY now: what
    was free when the check began says nothing five minutes later. Alone a step always runs: a computer short of memory is slow, not stuck."""
    return not others or step.memory + sum(max(0.0, o.memory - held.get(o.name, 0.0)) for o in others) <= running.free_memory()


def run_all(steps, again=False, tell=lambda step, result: None):
    """Runs the steps, those beside each other that can be; {name: Result} in the order of the list. `tell` is called as each one ends.
    `again`: skip nothing."""
    held = {}                   # GB that each step at work holds, by its name
    names = [step.name for step in steps]
    done, waiting, at_work = {}, list(steps), {}
    short = False               # a step of this round waits for memory

    def finish(step, result):
        done[step.name] = result
        tell(step, result)

    def begin(step):
        """Ends the step at once, or begins it; False when it has to wait."""
        nonlocal short
        others = [s for s, _ in at_work.values()]
        needs = [name for name in step.needs if name in names]          # a step that is not on the list was not asked for
        if any(name not in done for name in needs):
            return False
        failed = [name for name in needs if done[name].state in BAD]
        if step.skip:
            finish(step, Result(SKIPPED, step.skip))
        elif failed:
            finish(step, Result(NOT_RUN, "needs: " + ", ".join(failed)))
        elif step.lane and any(step.lane == o.lane for o in others):
            return False
        elif short or not fits(step, others, held):
            short = True
            return False
        elif not again and is_green(step):
            finish(step, Result(SKIPPED, UNCHANGED))
        else:
            at_work[pool.submit(run_step, step, held)] = (step, hash_of(step, made=False))
        return True

    with ThreadPoolExecutor(max(1, len(steps))) as pool:
        try:
            while waiting or at_work:
                before, short = len(waiting), False
                for step in list(waiting):
                    if begin(step):
                        waiting.remove(step)
                if len(waiting) < before:
                    continue                                                # a step that ended at once may be what another one needs
                if not at_work:
                    raise ValueError("these steps need each other: " + ", ".join(step.name for step in waiting))
                ended = ()
                while not ended:                                        # WHY a second at a time: Windows gives no Ctrl+C to a wait without an end
                    ended = wait(at_work, 1, FIRST_COMPLETED)[0]
                for future in ended:
                    step, read = at_work.pop(future)
                    result = future.result()
                    if read and read != hash_of(step, made=False):
                        result.saved = True
                        if result.state in (OK, WARN):
                            result.state, result.detail = FAILED if step.strict else WARN, SAVED
                    elif read and result.state == OK and not step.always:
                        keep_green(step)
                    finish(step, result)
        except BaseException:                                           # Ctrl+C, or a fault of the check itself
            running.halt.set()                                          # the pool waits for its programs: they are stopped
            raise
    return {name: done[name] for name in names}
