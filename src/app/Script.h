// Script.h - the steps of a played run (--play SCRIPT OUT, main.cpp): keys pressed and let go, a resize, a report of
// the state and the close, each at a frame of a run whose time goes in fixed steps of 1/60 s.
// WHY: the check (tools/check.ps1) used to start the game in a shown window, bring it to the front and press real keys; a key typed
//      by the person at the computer went into the test, and the test's keys into whatever had the focus. A played run
//      is hidden and reads its keys from the script (input::IsDown), so the computer stays free while it runs, and the
//      fixed step makes two runs walk the same metres.
// Format:  one step a line, `FRAME WHAT ...`; `#` starts a comment, empty lines are skipped:
//            FRAME down KEY       the key goes down (held until an `up`)
//            FRAME up KEY         the key comes up
//            FRAME tap KEY        down at FRAME, up 6 frames (0.1 s) later
//            FRAME look DX DY     the mouse moves by so many counts (only while the window holds it: after a click)
//            FRAME wheel N        the wheel turns by N notches (+ away from the user)
//            FRAME pad BUTTONS LX LY RX RY   the controller from then on: the held buttons as a number (core/Gamepad.h Button) and the
//                                 two sticks, -1 .. 1; 0 0 0 0 0 lets go of it
//            FRAME click X Y      the left button at a pixel of the client area
//            FRAME resize W H     the client area of the window becomes W x H pixels
//            FRAME put X Y Z YAW PITCH   her feet there, turned and looking so (metres and radians, as --start): a run
//                                 through the whole story need not walk across the island
//            FRAME walk FILE              from then on W is held and she is turned along the way of FILE (printed by test_route night);
//                                 the log says when she is there, or where she stands still
//            FRAME wait            the script's clock stands from here until the game lets her walk: a scene may grow or shrink, and the
//                                 steps after it need no new numbers. Not before a key that a scene waits for. After 30 s it goes on, and the log says so as an error
//            FRAME report LABEL   one line `FRAME LABEL | state` is written to OUT (the state is the title bar's text)
//            FRAME costs LABEL    one line `FRAME LABEL costs | parts` is written to OUT: the milliseconds of the GPU and the CPU, as
//                                 --perf has them (tools/perf.ps1), of a page or a scene that only a run
//                                 reaches; the median of the last 240 frames, so it stands that long first
//            FRAME picture FILE   the picture of that frame is written to FILE (PNG): a strip of a motion in one run
//            FRAME trace FILE     from then on every frame writes her joints in the world to FILE (Gpu::TracePlayer): a motion as
//                                 the game shows it, with every layer over the clips (tools/skin/review.py measures it)
//            FRAME deed NUMBER LOOPS_A_SECOND  what her hands do (render/Deeds.h), with no scene for it: the crank and the ladder until deed 0 0
//            FRAME eye X Y Z X Y Z SECONDS   the view goes in SECONDS (0: a cut) from where it is to this eye, looking at the second
//                                 point, and stays: the camera of a film of the game (tools/film.py)
//            FRAME overlay N      0: from then on no words, prompts or menu over the picture; 1: they are back
//            FRAME speech N       1: from then on a talk comes letter by letter, as in the game; before, each line is whole at once, so a key
//                                 of the script goes on to the next line whatever the speed of speech is
//            FRAME close          the window is closed as by its close button
//          The log says `--play: frame N` every 60 frames: a run that says nothing more stands still (tools/running.py).
//          KEY: a letter or digit, SPACE, TAB, SHIFT, CONTROL, ESCAPE, LEFT, RIGHT, UP, DOWN, F1 to F12, or MOUSELEFT and
//               MOUSERIGHT, the buttons of the mouse.
// Pure:    no Windows call; the key names become the virtual-key codes of winuser.h (tests/test_script.cpp).
#pragma once

#include <algorithm>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>

namespace dl::script
{

/// How many frames a `tap` holds its key: 0.1 s, longer than one frame so that the game sees it down.
inline constexpr int kTapFrames = 6;

struct Step
{
    enum class Kind
    {
        Down,
        Up,
        Resize,
        Look,
        Wheel,
        Click,
        Put,
        Walk,
        Wait,
        Report,
        Costs,
        Picture,
        Trace,
        Eye,
        Deed,
        Speech,
        Overlay,
        Pad,
        Close
    };
    int frame = 0;
    Kind kind = Kind::Down;
    int key = 0;       ///< Down, Up: the virtual-key code
    int width = 0;     ///< Resize; Look: dx; Wheel: the notches; Click: x; Overlay: 0 or 1; Pad: the held buttons
    int height = 0;    ///< Resize; Look: dy; Click: y
    float place[7] = {}; ///< Pad: the two sticks; Deed: which (render/Deeds.h), loops a second; Put: x, y, z, yaw, pitch; Eye: the eye, the point looked at, the seconds
    std::string label; ///< Report: its label; Picture, Walk: its file
};

/// The virtual-key code of a key name (see the format above), or 0 for a name that is not known.
inline int KeyCode(const std::string& name)
{
    if (name.size() == 1)
    {
        const char c = name[0];
        if (c >= 'a' && c <= 'z')
        {
            return c - 'a' + 'A'; // the codes of the letters are their capitals
        }
        if ((c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9'))
        {
            return c;
        }
        return 0;
    }
    struct Named
    {
        const char* name;
        int code;
    };
    static const Named kNamed[] = {{"SPACE", 0x20}, {"TAB", 0x09},  {"SHIFT", 0x10}, {"CONTROL", 0x11}, {"ESCAPE", 0x1B},
                                   {"LEFT", 0x25},  {"UP", 0x26},   {"RIGHT", 0x27}, {"DOWN", 0x28},
                                   {"MOUSELEFT", 0x01}, {"MOUSERIGHT", 0x02}};
    for (const Named& n : kNamed)
    {
        if (name == n.name)
        {
            return n.code;
        }
    }
    if (name.size() >= 2 && name[0] == 'F')
    {
        const int number = std::atoi(name.c_str() + 1);
        if (number >= 1 && number <= 12 && name == "F" + std::to_string(number))
        {
            return 0x70 + number - 1; // VK_F1 is 0x70
        }
    }
    return 0;
}

/// The next `count` numbers of `words` into `out`; false when there are fewer.
inline bool Numbers(std::istringstream& words, float* out, int count)
{
    for (int i = 0; i < count; ++i)
    {
        if (!(words >> out[i]))
        {
            return false;
        }
    }
    return true;
}

/// Reads the steps of `text` (the whole file), sorted by frame (steps of one frame keep their order). False, with the
/// line in `error`, at the first line that cannot be read.
inline bool Parse(const std::string& text, std::vector<Step>& steps, std::string& error)
{
    steps.clear();
    std::istringstream in(text);
    std::string line;
    int number = 0;
    while (std::getline(in, line))
    {
        ++number;
        const std::size_t hash = line.find('#');
        if (hash != std::string::npos)
        {
            line.erase(hash);
        }
        std::istringstream words(line);
        int frame = 0;
        std::string what;
        if (!(words >> frame))
        {
            if (line.find_first_not_of(" \t\r") == std::string::npos)
            {
                continue; // an empty line
            }
            error = "line " + std::to_string(number) + ": no frame";
            return false;
        }
        if (frame < 0 || !(words >> what))
        {
            error = "line " + std::to_string(number) + ": a frame of 0 or more, then what happens";
            return false;
        }
        Step step;
        step.frame = frame;
        if (what == "down" || what == "up" || what == "tap")
        {
            std::string name;
            words >> name;
            step.key = KeyCode(name);
            if (step.key == 0)
            {
                error = "line " + std::to_string(number) + ": no key called '" + name + "'";
                return false;
            }
            step.kind = what == "up" ? Step::Kind::Up : Step::Kind::Down;
            steps.push_back(step);
            if (what == "tap")
            {
                step.kind = Step::Kind::Up;
                step.frame = frame + kTapFrames;
                steps.push_back(step);
            }
        }
        else if (what == "look" || what == "wheel" || what == "click")
        {
            step.kind = what == "look" ? Step::Kind::Look : what == "wheel" ? Step::Kind::Wheel : Step::Kind::Click;
            if (!(words >> step.width) || (what != "wheel" && !(words >> step.height)))
            {
                error = "line " + std::to_string(number) + ": " + (what == "look" ? "look DX DY" : what == "wheel" ? "wheel N" : "click X Y");
                return false;
            }
            steps.push_back(step);
        }
        else if (what == "resize")
        {
            step.kind = Step::Kind::Resize;
            if (!(words >> step.width >> step.height) || step.width < 64 || step.height < 64)
            {
                error = "line " + std::to_string(number) + ": resize W H, each 64 or more";
                return false;
            }
            steps.push_back(step);
        }
        else if (what == "put")
        {
            step.kind = Step::Kind::Put;
            if (!Numbers(words, step.place, 5))
            {
                error = "line " + std::to_string(number) + ": put X Y Z YAW PITCH";
                return false;
            }
            steps.push_back(step);
        }
        else if (what == "deed")
        {
            step.kind = Step::Kind::Deed;
            if (!Numbers(words, step.place, 2) || step.place[0] < 0.0f || step.place[0] > 9.0f)
            {
                error = "line " + std::to_string(number) + ": deed NUMBER LOOPS_A_SECOND, the number 0 to 9";
                return false;
            }
            steps.push_back(step);
        }
        else if (what == "eye")
        {
            step.kind = Step::Kind::Eye;
            if (!Numbers(words, step.place, 7) || step.place[6] < 0.0f)
            {
                error = "line " + std::to_string(number) + ": eye X Y Z X Y Z SECONDS";
                return false;
            }
            steps.push_back(step);
        }
        else if (what == "pad")
        {
            step.kind = Step::Kind::Pad;
            if (!(words >> step.width >> step.place[0] >> step.place[1] >> step.place[2] >> step.place[3]) || step.width < 0 || step.width > 0xFFFF)
            {
                error = "line " + std::to_string(number) + ": pad BUTTONS LX LY RX RY";
                return false;
            }
            steps.push_back(step);
        }
        else if (what == "overlay" || what == "speech")
        {
            step.kind = what == "overlay" ? Step::Kind::Overlay : Step::Kind::Speech;
            if (!(words >> step.width) || step.width < 0 || step.width > 1)
            {
                error = "line " + std::to_string(number) + ": " + what + " 0 or 1";
                return false;
            }
            steps.push_back(step);
        }
        else if (what == "report" || what == "costs" || what == "picture" || what == "walk" || what == "trace")
        {
            step.kind = what == "report" ? Step::Kind::Report
                        : what == "costs" ? Step::Kind::Costs
                        : what == "walk" ? Step::Kind::Walk
                        : what == "trace" ? Step::Kind::Trace
                                          : Step::Kind::Picture;
            std::getline(words >> std::ws, step.label);
            while (!step.label.empty() && (step.label.back() == '\r' || step.label.back() == ' '))
            {
                step.label.pop_back();
            }
            if (step.label.empty())
            {
                error = "line " + std::to_string(number) + (what == "report" || what == "costs" ? ": " + what + " LABEL" : ": " + what + " FILE");
                return false;
            }
            steps.push_back(step);
        }
        else if (what == "wait")
        {
            step.kind = Step::Kind::Wait;
            steps.push_back(step);
        }
        else if (what == "close")
        {
            step.kind = Step::Kind::Close;
            steps.push_back(step);
        }
        else
        {
            error = "line " + std::to_string(number) + ": nothing called '" + what + "'";
            return false;
        }
    }
    std::stable_sort(steps.begin(), steps.end(), [](const Step& a, const Step& b) { return a.frame < b.frame; });
    if (steps.empty() || steps.back().kind != Step::Kind::Close)
    {
        error = "the last step must be a close: a played run that never closes never ends";
        return false;
    }
    return true;
}

/// Reads the file `path` with Parse.
inline bool Load(const std::string& path, std::vector<Step>& steps, std::string& error)
{
    std::ifstream file(path, std::ios::binary);
    if (!file)
    {
        error = "cannot be read";
        return false;
    }
    std::ostringstream all;
    all << file.rdbuf();
    return Parse(all.str(), steps, error);
}

} // namespace dl::script
