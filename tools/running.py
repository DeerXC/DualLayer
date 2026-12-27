"""running.py - one program run without a window and watched until it ends: used by check.py, playthrough.py and every tool that starts the game.

Hang:    a program that stands still is stopped. The game lives by its frames: it writes a line into its log every 60 of them in a played run
         (src/app/TownSession.cpp). Any other program lives by what it prints and by the processor time that it and its children take.
         WHY not a time for the whole run: a limit near the usual time failed right runs on a busy computer, and one far from it waits half an hour for a hang.
Slow:    a program that still moves at the end of `limit` is stopped too, and that is another answer: nothing is known of what it checks.
Alone:   nothing that a program started outlives it. It runs in a job object of Windows, and closing the job ends every process in it, also when this tool
         itself is ended. WHY: a game left behind once held the log against every run after it. Rejected: taskkill /T, which misses the child of a process that is
         gone already. Not held: what a Python of the Microsoft Store starts by itself, as Windows puts that outside the job; so a tool in Python starts the
         game through this file, and then the game has a job of its own.
Quiet:   no console window, no busy pointer, and no box of Windows that waits for OK when a program crashes or a DLL is missing.
"""
import ctypes
import os
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STILL = 120          # UNITS: s without a sign of life. The longest silence of a right run is a first start that compiles the shaders, about 20 s
LIMIT = 1800         # UNITS: s for one program
AT_WORK = 1.0        # UNITS: s of processor time that count as a sign of life: a program that only waits and looks takes less in STILL seconds
SLEPT = 10           # UNITS: s between two looks: the computer was asleep, and that time counts for no limit
TOO_SLOW = 75        # the exit code of a program of programs (tests/run_tests.ps1, playthrough.py) when all that is wrong with it had no time to end. WHY 75:
                     # a test gives 1 or 2, abort() 3, a crash a number far above
FIRST = 0x8000        # ABOVE_NORMAL_PRIORITY_CLASS: for a step that the others wait for, among some sixty compilers.
                     # WHY none is below normal: on a processor with fast and slow cores Windows then keeps it on the slow ones even when nothing else is at work,
                     # and it takes twice as long (Core i5-14600KF, six builds of the island side by side: 20 s, below normal 41 s)

# The Python for a step. WHY not sys.executable in a virtual environment: that is a small program that starts the real one, and the Python of the
# Microsoft Store is then started by Windows itself, outside the job: its work looks like a hang and it outlives its step. So the real one is started
# at once, and the variable that the small program would set tells it whose packages it has.
PYTHON = sys.executable
if sys.prefix != sys.base_prefix:
    PYTHON = str(Path(sys.base_prefix) / "python.exe")
    os.environ["__PYVENV_LAUNCHER__"] = sys.executable

halt = threading.Event()    # set when the check breaks off: every watched program is stopped

kernel = ctypes.WinDLL("kernel32")
kernel.SetErrorMode(0x0001 | 0x0002)                        # SEM_FAILCRITICALERRORS, SEM_NOGPFAULTERRORBOX: a child takes them over
kernel.CreateJobObjectW.restype = ctypes.c_void_p           # a handle has 64 bits, and ctypes takes 32 for granted
# the options of subprocess for a program that nobody watches; 0x80 is STARTF_FORCEOFFFEEDBACK
QUIET = dict(creationflags=subprocess.CREATE_NO_WINDOW, startupinfo=subprocess.STARTUPINFO(dwFlags=0x80))


@dataclass
class Run:
    """How a program ended."""
    code: int = 0
    pid: int = 0
    at: float = 0.0         # UNITS: s, when it began, as the dates of files
    seconds: float = 0.0
    memory: float = 0.0     # UNITS: GB, the most that all its processes held at once
    stopped: str = ""       # why it was stopped: "stood still" or "too slow"; empty: it ended by itself


class Job:
    """A program and all that it starts, as one thing."""

    def __init__(self, program):
        self.program, self.handle = program, ctypes.c_void_p(kernel.CreateJobObjectW(None, None))
        limits = (ctypes.c_uint32 * 36)()                   # JOBOBJECT_EXTENDED_LIMIT_INFORMATION, 144 bytes; the fifth word is LimitFlags
        limits[4] = 0x2000                                  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        kernel.SetInformationJobObject(self.handle, 9, limits, ctypes.sizeof(limits))
        kernel.AssignProcessToJobObject(self.handle, ctypes.c_void_p(int(program._handle)))

    def processor_time(self):
        """UNITS: s, of all its processes, those that have ended too."""
        used = (ctypes.c_int64 * 6)()                       # JOBOBJECT_BASIC_ACCOUNTING_INFORMATION begins with the user and the kernel time, 100 ns each
        kernel.QueryInformationJobObject(self.handle, 1, used, ctypes.sizeof(used), None)
        return (used[0] + used[1]) / 1e7

    def most_memory(self):
        """UNITS: GB, the most that all its processes have held at once."""
        limits = (ctypes.c_uint64 * 18)()                   # JOBOBJECT_EXTENDED_LIMIT_INFORMATION again: PeakJobMemoryUsed is its last word
        kernel.QueryInformationJobObject(self.handle, 9, limits, ctypes.sizeof(limits), None)
        return limits[17] / 2 ** 30

    def memory(self):
        """UNITS: GB that all its processes hold now."""
        used = (ctypes.c_uint64 * 2)()                      # JOBOBJECT_MEMORY_USAGE_INFORMATION: JobMemory and its peak
        kernel.QueryInformationJobObject(self.handle, 28, used, ctypes.sizeof(used), None)
        return used[0] / 2 ** 30

    def end(self):
        kernel.TerminateJobObject(self.handle, 1)
        counts = (ctypes.c_uint32 * 12)()                   # the same record: the word 10 is ActiveProcesses
        for _ in range(100):                                # WHY wait: Windows ends them a moment later, and until then they hold their files
            kernel.QueryInformationJobObject(self.handle, 1, counts, ctypes.sizeof(counts), None)
            if counts[10] == 0:
                break
            time.sleep(0.05)
        kernel.CloseHandle(self.handle)
        self.program.wait()


def text_of(path):
    path = Path(path)
    return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""


def size_of(path):
    """-1 when it is not there. WHY the size and not the text: a file that its program keeps for itself still has a size."""
    try:
        return os.path.getsize(path)
    except OSError:
        return -1


def watched(command, out, frames=(), still=STILL, limit=LIMIT, first=False, look=None, env=()):
    """Runs `command` in the root of the repository, what it prints into the file `out`. `frames`: the files of a run of the game that grow while its
    frames come, its only sign of life. `look` is called ten times a second with the GB that the program holds. `env`: variables of its own."""
    options = dict(QUIET)
    if first:
        options["creationflags"] |= FIRST
    env = dict(os.environ, **dict(env),
               PYTHONUNBUFFERED="1",                        # Python keeps what it prints to a file for itself, and it would come late or never
               _MSPDBSRV_ENDPOINT_="check%d" % time.monotonic_ns())     # the compilers of two builds share a server for the .pdb, which ends with the first one
    began = seen = moved = time.monotonic()
    sizes, used, run = None, 0.0, Run(at=time.time())
    with open(out, "wb") as said:
        program = subprocess.Popen(command, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=said, stderr=subprocess.STDOUT, env=env, **options)
        run.pid = program.pid
        job = Job(program)
        try:
            while program.poll() is None:
                now = time.monotonic()
                if now - seen > SLEPT:
                    began, moved = began + now - seen, moved + now - seen
                sizes_now = [size_of(p) for p in (frames or (out,))]
                used_now = used if frames else job.processor_time()
                if sizes_now != sizes or used_now - used > AT_WORK:
                    sizes, used, moved = sizes_now, used_now, now
                seen = now
                if now - moved > still or now - began > limit or halt.is_set():
                    run.stopped = "stood still" if now - moved > still else "too slow"
                    break
                if look:
                    look(job.memory())
                time.sleep(0.1)
        finally:
            run.memory = job.most_memory()
            job.end()
    run.code, run.seconds = program.returncode, time.monotonic() - began
    return run


def why_stopped(run, still, log=""):
    """The words for a run that was stopped, with the last thing it said."""
    if not run.stopped:
        return ""
    last = [line for line in log.splitlines() if line.strip()][-1:]
    how = "stood still for %d s and was stopped" % still if run.stopped == "stood still" else "TOO SLOW: still at work after %.0f s and stopped" % run.seconds
    return how + (", last said: " + last[0].strip() if last else ", said nothing")


class MemoryStatus(ctypes.Structure):
    """MEMORYSTATUSEX of the Windows API."""
    _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [
        (name, ctypes.c_uint64) for name in ("total", "free", "total_page", "free_page", "total_virtual", "free_virtual", "extended")]


def free_memory():
    """UNITS: GB of memory that a program can still have. WHY the less of two: a program is refused when the page file has no room for what it asks for, even while
    memory is free (docs/ARCHITECTURE.md, The full check)."""
    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    kernel.GlobalMemoryStatusEx(ctypes.byref(status))
    return min(status.free, status.free_page) / 2 ** 30
