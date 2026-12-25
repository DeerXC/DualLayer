"""stand_in.py - in place of the game for tools/tests/test_check.py: it reads the script of a played run (src/app/Script.h), keeps the few states that
tests/play_pier.txt changes, and writes the reports and the log as the game does. No window, no GPU, no town.

    python tools/tests/stand_in.py [--hang FRAME] [--layer-error] [--child FILE] --play SCRIPT OUT --log FILE

--hang: no frame comes after this one.  --layer-error: the log holds an error of the Direct3D debug layer.  --child: leaves a program behind and writes
its number to FILE.
"""
import subprocess
import sys
import time

WALK = 0.07         # UNITS: m a frame, W and D together


def option(name, count=1):
    """The words after `name`, None without it."""
    return sys.argv[sys.argv.index(name) + 1:][:count] if name in sys.argv else None


def main():
    script, out = option("--play", 2)
    hang = int(option("--hang")[0]) if option("--hang") else None
    steps = [line.split(" ", 2) for line in open(script, encoding="utf-8").read().splitlines() if line and not line.startswith("#")]
    keys, fly, collide, shows_map, size, z = set(), False, True, False, "1600 x 900", -30.0
    with open(option("--log")[0], "w", encoding="utf-8", buffering=1) as log, open(out, "w", encoding="utf-8", buffering=1) as reports:
        log.write("[   0.001] [INFO ] [Device] feature level 11_1, debug layer ON\n[   0.002] [INFO ] [Models] shadow map: 2048 x 2048\n")
        if "--layer-error" in sys.argv:
            log.write("[   0.003] [ERROR] [D3D11] ID3D11DeviceContext::Draw: a wrong call\n")
        if option("--child"):
            child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
            open(option("--child")[0], "w").write(str(child.pid))
        for frame in range(int(steps[-1][0]) + 1):
            if frame == hang:
                time.sleep(60)
            if frame and frame % 300 == 0:
                log.write("[   1.000] [INFO ] [Main] --play: frame %d\n" % frame)
            for _, what, *rest in [s for s in steps if int(s[0]) == frame]:
                word = rest[0] if rest else ""
                if what == "down":
                    keys.add(word)
                elif what == "up":
                    keys.discard(word)
                elif what == "resize":
                    size = word.replace(" ", " x ")
                elif what == "tap":
                    fly, collide, shows_map = fly != (word == "F"), collide != (word == "N"), shows_map != (word == "M")
                    if word == "F9":
                        log.write("[   2.000] [INFO ] [Main] recovered (1)\n")
                elif what == "report":
                    words = ["NVIDIA", size, "layer A", "pier", "body 9.0 2.6 %.1f" % z, "fly" if fly else "walk", "collide" if collide else "noclip", "holding nothing", "knows 0", "light full"]
                    reports.write("%d %s | %s\n" % (frame, word, " | ".join(words + ["map"] * shows_map)))
            z += WALK if {"W", "D"} <= keys else 0.0
        log.write("[   3.000] [INFO ] [Main] shutdown\n")


if __name__ == "__main__":
    main()
