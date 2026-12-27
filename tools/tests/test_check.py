"""Tests of the check itself (tools/check.py, steps.py, running.py, playthrough.py): a fault is made on purpose, and the check must see it. The game is
tools/tests/stand_in.py, so nothing is built and no GPU is needed. From the project root: python -m unittest discover -s tools/tests
"""
import argparse
import ctypes
import os
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import affected_tests  # noqa: E402
import check  # noqa: E402
import playthrough  # noqa: E402
import running  # noqa: E402
import steps  # noqa: E402
from steps import Step  # noqa: E402

STAND_IN = Path(__file__).resolve().parent / "stand_in.py"
ALL = argparse.Namespace(quick=False, fast=False, skip_build=False, skip_smoke=False)


def alive(pid):
    # UNITS: ms, of waiting. WHY 5000: Windows counts a process out of its job a moment before its handle says that it has ended
    handle = ctypes.windll.kernel32.OpenProcess(0x00100000, False, pid)             # SYNCHRONIZE
    if not handle:
        return False
    ended = ctypes.windll.kernel32.WaitForSingleObject(handle, 5000) == 0
    ctypes.windll.kernel32.CloseHandle(handle)
    return not ended


class WithFolder(unittest.TestCase):
    """A folder of its own in build/ in place of build/check."""

    def setUp(self):
        (running.ROOT / "build").mkdir(exist_ok=True)
        self.folder = Path(tempfile.mkdtemp(prefix="test_check_", dir=running.ROOT / "build"))
        self.kept = steps.CHECK, steps.GREEN
        steps.CHECK, steps.GREEN = self.folder, self.folder / "green.json"

    def tearDown(self):
        steps.CHECK, steps.GREEN = self.kept
        shutil.rmtree(self.folder)


class Faults(WithFolder):
    """The start on the pier, with the marks that the check asks for."""

    def pier(self, *words, script=None):
        step, = [s for s in check.steps_of(ALL, None, "msbuild", "cl") if s.name == "start on the pier"]
        step.command = [running.PYTHON, str(STAND_IN), *words, *step.command[1:]]
        if script:
            path = self.folder / "script.txt"
            path.write_text(script, encoding="utf-8")
            step.command[step.command.index("tests/play_pier.txt")] = str(path)
        return step

    def test_a_right_run_passes(self):
        result = steps.run_step(self.pier())
        self.assertEqual((result.state, result.lines), (steps.OK, []), result.detail)

    def test_a_key_taken_out(self):
        script = (running.ROOT / "tests" / "play_pier.txt").read_text(encoding="utf-8")
        result = steps.run_step(self.pier(script=script.replace("336 tap F\n", "")))
        self.assertEqual(result.state, steps.FAILED)
        self.assertIn("F -> fly: the state says:", result.detail)
        result = steps.run_step(self.pier(script=script.replace("120 down D\n", "")))
        self.assertIn("W+D walks along the pier: 0.0 m walked", result.detail)

    def test_a_mark_that_cannot_come(self):
        step = self.pier()
        step.marks.append(steps.has("a line of no game", "log", "the moon is made of cheese"))
        result = steps.run_step(step)
        self.assertEqual((result.state, result.detail), (steps.FAILED, "a line of no game: found 0 times"))

    def test_a_program_that_hangs(self):
        step = self.pier("--hang", "700")
        step.still = 10                                             # UNITS: s; a busy computer starts Python in 2 or 3
        result = steps.run_step(step)
        self.assertEqual(result.state, steps.FAILED)
        self.assertIn("stood still for 10 s", result.detail)
        self.assertIn("--play: frame 660", result.detail)
        self.assertLess(result.seconds, 50)

    def test_a_file_that_grows_is_a_sign_of_life(self):
        # the watched program is silent and takes no time, as playthrough.py while the game runs outside its job
        grows = self.folder / "grows.txt"
        text = "import time\nfor _ in range(24):\n    open(r'%s', 'a').write('frame'); time.sleep(0.5)" % grows
        step = Step("grows", [running.PYTHON, "-c", text], [steps.ends()], still=6, grows=(str(grows),))
        self.assertEqual(steps.run_step(step).state, steps.OK)
        step.grows = ()
        self.assertIn("stood still for 6 s", steps.run_step(step).detail)

    def test_an_error_of_the_debug_layer(self):
        result = steps.run_step(self.pier("--layer-error"))
        self.assertEqual(result.state, steps.FAILED)
        self.assertIn("no error of the D3D11 debug layer: 1 line(s)", result.detail)

    def test_a_mark_that_only_warns(self):
        step = self.pier()
        step.marks.append(steps.none("no word of a map", "said", "map", warns=True))
        self.assertEqual(steps.run_step(step).state, steps.WARN)

    def test_no_child_outlives_its_step(self):
        # as tests/run_tests.ps1 would leave a compiler: ping is there on every Windows and lasts a minute
        leaves = "(Start-Process ping -ArgumentList '-n 60 127.0.0.1' -NoNewWindow -PassThru).Id"
        self.assertEqual(steps.run_step(Step("leaves one", ["powershell", "-NoProfile", "-Command", leaves], [steps.ends()])).state, steps.OK)
        self.assertFalse(alive(int((self.folder / "leaves_one" / "out.txt").read_text().split()[0])))


class Answers(WithFolder):
    """How a step ends, and what the others do then."""

    def python(self, name, text, **more):
        return Step(name, [running.PYTHON, "-c", text], [steps.ends()], **more)

    def test_too_slow_is_not_failed(self):
        step = self.python("slow", "import time\nwhile True: print('at work'); time.sleep(0.1)", still=60, limit=1)
        self.assertEqual(steps.run_step(step).state, steps.SLOW)

    def test_a_program_of_programs_that_had_no_time(self):
        for code, state in ((running.TOO_SLOW, steps.SLOW), (1, steps.FAILED)):
            self.assertEqual(steps.run_step(self.python("many", "print('TOO SLOW'); raise SystemExit(%d)" % code)).state, state)

    def test_time_asleep_counts_for_no_limit(self):
        with mock.patch.object(running, "SLEPT", 0.5):              # each look sleeps longer than that, so all of the 3 s are sleep
            run = running.watched([running.PYTHON, "-c", "import time; time.sleep(3)"], self.folder / "out.txt", still=1, limit=1, look=lambda _held: time.sleep(0.7))
        self.assertEqual((run.code, run.stopped), (0, ""))

    def test_a_step_tells_when_it_ran_and_what_it_held(self):
        began = time.monotonic()
        result = steps.run_step(self.python("holds", "import time\nheld = bytearray(300 << 20); time.sleep(1)"))
        self.assertGreaterEqual(result.began, began)
        self.assertTrue(0.25 < result.memory < 0.6, result.memory)      # UNITS: GB, 300 MB and Python itself

    def test_silent_work_is_no_hang(self):
        step = self.python("silent", "import time\nend = time.time() + 12\nwhile time.time() < end: pass", still=10)
        self.assertEqual(steps.run_step(step).state, steps.OK)

    def test_what_did_not_run(self):
        rows = steps.run_all([Step("gone", ["no_such_program.exe"], [steps.ends()]), self.python("after", "", needs=("gone",)), self.python("beside", "")])
        self.assertEqual([r.state for r in rows.values()], [steps.NOT_RUN, steps.NOT_RUN, steps.OK])
        self.assertEqual(rows["after"].detail, "needs: gone")

    def test_a_lane_is_one_after_another(self):
        spans = {}

        def nap(name):
            def do():
                began = time.monotonic()
                time.sleep(1)
                spans[name] = (began, time.monotonic())
                return steps.Result(steps.OK)
            return do
        steps.run_all([Step("a", do=nap("a"), lane="x", memory=0), Step("b", do=nap("b"), lane="x", memory=0), Step("c", do=nap("c"), memory=0)])
        self.assertGreaterEqual(spans["b"][0], spans["a"][1])
        self.assertLess(spans["c"][0], spans["a"][1])

    def test_the_small_ones_do_not_overtake_a_big_one(self):
        began = []

        def nap(name, seconds):
            def do():
                began.append(name)
                time.sleep(seconds)
                return steps.Result(steps.OK)
            return do
        with mock.patch.object(running, "free_memory", lambda: 4.0):
            steps.run_all([Step("first", do=nap("first", 1), memory=2), Step("big", do=nap("big", 0), memory=3), Step("small", do=nap("small", 0), memory=1)])
        self.assertEqual(began[:2], ["first", "big"])

    def test_memory_that_is_freed_meanwhile_is_used(self):
        free, spans = [3.0], {}

        def nap(name):
            def do():
                spans[name] = time.monotonic()
                time.sleep(3)
                return steps.Result(steps.OK)
            return do

        def later():                                                # another program ends a moment after the check began
            time.sleep(1)
            free[0] = 9.0
            return steps.Result(steps.OK)
        with mock.patch.object(running, "free_memory", lambda: free[0]):
            steps.run_all([Step("later", do=later, memory=0), Step("a", do=nap("a"), memory=2), Step("b", do=nap("b"), memory=2)])
        self.assertTrue(0.5 < spans["b"] - spans["a"] < 2.9, spans)

    def test_what_a_running_step_will_still_take_is_kept_for_it(self):
        big, small = Step("big", memory=3), Step("small", memory=2)
        with mock.patch.object(running, "free_memory", lambda: 4.0):
            self.assertFalse(steps.fits(small, [big], {}))          # it may still take its 3 GB
            self.assertTrue(steps.fits(small, [big], {"big": 2.5})) # it has most of them, and they are no longer free

    def test_skipped_only_when_nothing_changed(self):
        read = self.folder / "read.txt"
        name = read.relative_to(running.ROOT).as_posix()

        def state(text="", **more):
            return steps.run_all([self.python("reads", text, reads=(name,))], **more)["reads"].state
        read.write_text("one")
        self.assertEqual([state(), state(), state(again=True)], [steps.OK, steps.SKIPPED, steps.OK])
        os.utime(read, (1, 1))
        self.assertEqual(state(), steps.SKIPPED)                    # another date, the same contents
        read.write_text("two")
        self.assertEqual([state(), state()], [steps.OK, steps.SKIPPED])
        self.assertEqual([state("raise SystemExit(1)"), state("raise SystemExit(1)")], [steps.FAILED, steps.FAILED])

    def test_a_file_saved_while_its_step_runs(self):
        read = self.folder / "read.txt"
        name = read.relative_to(running.ROOT).as_posix()
        read.write_text("one")
        save = "open(%r, 'a').write('x')" % str(read)
        for strict, state in ((False, steps.WARN), (True, steps.FAILED)):
            result = steps.run_all([self.python("reads", save, reads=(name,), strict=strict)])["reads"]
            self.assertEqual((result.state, result.detail), (state, steps.SAVED))
            self.assertFalse(check.may_commit({"reads": result}))
        self.assertFalse(steps.GREEN.exists())
        self.assertTrue(check.may_commit({"warns": steps.Result(steps.WARN)}))
        self.assertEqual([s.name for s in check.steps_of(ALL, None, "msbuild", "cl") if s.strict], ["build Debug", "build Release"])

    def test_what_is_brought_counts(self):
        save = self.folder / "save.txt"
        step = self.python("goes on", "", reads=("tools/check.py",), brings=save.relative_to(running.ROOT).as_posix())
        self.assertEqual(steps.run_all([step])["goes on"].state, steps.NOT_RUN)     # it is not there
        for text in ("one", "two"):
            save.write_text(text)
            self.assertEqual([steps.run_all([step])["goes on"].state for _ in range(2)], [steps.OK, steps.SKIPPED])

    def test_an_incremental_step_is_never_skipped(self):
        step = self.python("builds", "", reads=("tools/check.py",), always=True)
        self.assertEqual([steps.run_all([step])["builds"].state for _ in range(2)], [steps.OK, steps.OK])

    def test_a_fault_of_the_check_leaves_no_program(self):
        def tell(step, result):
            raise ValueError("a fault of the check")
        self.addCleanup(running.halt.clear)
        began = time.monotonic()
        with self.assertRaisesRegex(ValueError, "a fault"):
            steps.run_all([self.python("long", "import time; time.sleep(60)"), self.python("short", "")], tell=tell)
        self.assertLess(time.monotonic() - began, 40)

    def test_a_few_steps_commit_nothing(self):
        with mock.patch.object(sys, "argv", ["check.py", "--only", "glyphs", "--commit", "fix: a thing"]), self.assertRaisesRegex(SystemExit, "whole check"):
            check.main()

    def test_a_file_that_was_made_and_is_gone(self):
        made = self.folder / "made.txt"
        name = made.relative_to(running.ROOT).as_posix()
        step = self.python("makes", "open(%r, 'w').write('x')" % str(made), reads=("tools/check.py",), makes=(name,))
        self.assertEqual([steps.run_all([step])["makes"].state for _ in range(2)], [steps.OK, steps.SKIPPED])
        made.unlink()
        self.assertEqual(steps.run_all([step])["makes"].state, steps.OK)

    def test_the_list_holds_together(self):
        names = [step.name for step in check.steps_of(ALL, None, "msbuild", "cl")]
        self.assertEqual(len(names), len(set(names)))
        for step in check.steps_of(ALL, None, "msbuild", "cl"):
            self.assertLessEqual(set(step.needs), set(names), step.name)

    def test_the_tests_are_run_as_they_were_built(self):
        built, run = (next(s for s in check.steps_of(ALL, None, "", "") if s.name == name) for name in ("logic tests, built", "logic tests"))
        self.assertIn(built.name, run.needs)
        self.assertEqual((set(built.command) - set(run.command), set(run.command) - set(built.command)), ({"-BuildOnly"}, {"-Built"}))
        self.assertEqual(len(built.makes), len(list((running.ROOT / "tests").glob("test_*.cpp"))))
        self.assertLessEqual(set(built.makes), set(run.reads))          # an exe that is another one is run again

    def test_the_options_leave_out_what_they_say(self):
        def left_out(changed=None, **options):
            return [s for s in check.steps_of(argparse.Namespace(**{**vars(ALL), **options}), changed, "", "") if s.skip]
        games = {s.name for s in check.steps_of(ALL, None, "", "") if s.frames} | {"the story, walked"}
        self.assertEqual(len(games), 11)
        self.assertEqual({s.name for s in left_out()}, {"way finder"})
        self.assertEqual({s.name for s in left_out(skip_smoke=True)}, games | {"way finder"})
        self.assertEqual({s.name for s in left_out(skip_build=True)}, {"build Debug", "build Release", "beside the exe, Debug", "beside the exe, Release", "way finder"})
        self.assertLessEqual(games, {s.name for s in left_out(["tests/test_sea.cpp"], quick=True)})
        self.assertEqual({s.name[:4] for s in left_out(["src/main.cpp"], quick=True)}, {"map "})
        self.assertEqual(left_out(["tools/map/dlt.py"], quick=True), [])

    def test_a_change_of_words_walks_no_story(self):
        story = [{s.name: s.skip for s in check.steps_of(ALL, changed, "", "")}["the story, walked"] for changed in (None, ["docs/DESIGN.md"], ["docs/DESIGN.md", "src/main.cpp"])]
        self.assertEqual([bool(why) for why in story], [False, True, False])


class Story(unittest.TestCase):
    LOG = ("[   1.0] [INFO ] [Main] --play: walks build/check/way_hall.txt\n[   2.0] [INFO ] [Main] --play: walked there in 90 frames\n"
           "[   3.0] [INFO ] [Main] --play: walks build/check/way_lighthouse.txt\n[   4.0] [WARN ] [Main] --play: she stands still at 1.00 2.00 3.00, before point 7 of 40\n")

    def test_a_walk_says_where_it_stopped(self):
        part = playthrough.Part("p", "", "", log=[(playthrough.WALKED, 2, 2)])
        wrong = playthrough.missing(part, self.LOG, "", "", Path())
        self.assertEqual(wrong[0], "way_lighthouse: she stands still at 1.00 2.00 3.00, before point 7 of 40")
        self.assertEqual(len(wrong), 2)

    def test_a_run_that_was_stopped_says_how_far_it_came(self):
        end, = playthrough.end_of(running.Run(1, stopped="stood still"), "[   9.0] [INFO ] [Main] --play: frame 1200\n")
        self.assertIn("it came to: frame 1200", end)

    def test_the_exit_code_tells_slow_from_wrong(self):
        self.assertEqual([playthrough.exit_code(told) for told in (["OK"], ["OK", "TOO SLOW"], ["TOO SLOW", "FAIL"])], [0, running.TOO_SLOW, 1])
        script = (running.ROOT / "tests" / "run_tests.ps1").read_text(encoding="utf-8")
        self.assertIn("{ %d }" % running.TOO_SLOW, script)


class TableOfTests(unittest.TestCase):
    """tests/run_tests.ps1 refuses such a table before it builds; here it is told without Visual Studio."""

    def test_a_test_without_a_row(self):
        self.assertEqual(affected_tests.without_row(), [])
        with tempfile.TemporaryDirectory() as folder:
            for name in ("test_town.cpp", "test_forgotten.cpp"):
                (Path(folder) / name).touch()
            self.assertEqual(affected_tests.without_row(Path(folder)), ["test_forgotten.cpp"])


if __name__ == "__main__":
    unittest.main()
